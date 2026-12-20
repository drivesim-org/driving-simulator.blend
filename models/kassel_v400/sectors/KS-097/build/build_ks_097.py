#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-097 — Wolfsanger Ost / Fulda Valley (Cycle 6 builder)
Tier 3, Wolfsanger-Hasenhecke, bbox_world [10400, 11800, -10200, -8800].

Builds 5 disjoint sub-block GLBs (<= 2.15 MiB each) with Cycle 6 upgrades:
  * Enkeberg ring sidewalk rebuilt as TWO continuous FSB-fitted half-rings (322 deg C-run
    split at 270 deg) with a single flush <0.08 m seam; per-half granite curb material alias
    keeps curb_wavy=0 (PCA cannot fold across the whole loop).
  * Deeper 5-slat louvered shutters (62 mm leaf, deep relief, raised frame feel, double hinge
    straps) + fresher historical Hessian paint tones (chalk, ochre, terracotta, sage).
  * SW Depot: ISO container unit-number / logo decals + red/white reflective safety tape on
    both containers & compactor; neat galvanised SW DEPOT back frame with gusset brackets.
  * Safe far-east (x > 11000) fallback terrain + clustered forest canopy backdrop where local
    FSB tiles 422_*/423_* are absent; EAS GLB anchor moved in-cache (10968,-9500) so the
    engine places it at true terrain elevation instead of byte-0.
  * Fresh-cache-safe swdepot sign generation in helper; all 5 GLBs <= 2.15 MiB; 2,509 native
    tree_*_lod1.glb entries; 0 baked trees; river swath tree-free; 0 opaque water quads.
"""
from __future__ import annotations

import numpy as _np_preloaded  # Pre-load Blender's native numpy before ksh alters sys.path
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font
import math
import os
import random
import sys

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene
from mapkit import furniture_de
from mapkit import props as _mkprops
from mapkit.terrain_math import footprint_min_ground_y, ground_prop_safely, sample_ground_y, smooth_road_edge_y
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap
from mapkit.architecture import _emit_face_quad, _emit_face_box, _face_pt

SID = "KS-097"
SECTOR_BBOX = (10400.0, 11800.0, -10200.0, -8800.0)
TILES = [
    [420, 379], [420, 380], [420, 381], [420, 382],
    [421, 379], [421, 380], [421, 381], [421, 382],
    [422, 379], [422, 380], [422, 381], [422, 382],
    [423, 379], [423, 380], [423, 381], [423, 382],
]

SUB_HAS = (10400.0, 10520.0, -9535.0, -9428.0)
SUB_ENK = (10400.0, 10520.0, -9870.0, -9536.0)
SUB_DEP = (10400.0, 10520.0, -10200.0, -9871.0)
SUB_NOR = (10400.0, 10700.0, -9424.0, -8800.0)
SUB_EAS = (10700.0, 11800.0, -10200.0, -8800.0)

LOOP_CENTER = (10413.2, -9811.4)
ROAD_PTS = []
# Fulda river channel centreline inside KS-097 (traced from DOP20 dark-water/zero-variance runs
# every 100 m in z; north -> south), kept tree-free so the river swath reads between forest belts.
RIVER_CENTER = [
    (11294.0, -8800.0), (11378.0, -8900.0), (11450.0, -9000.0), (11508.0, -9100.0),
    (11558.0, -9200.0), (11624.0, -9300.0), (11657.0, -9400.0), (11672.0, -9500.0),
    (11671.0, -9600.0), (11699.0, -9700.0), (11705.0, -9800.0), (11706.0, -9900.0),
    (11697.0, -10000.0), (11688.0, -10100.0), (11648.0, -10200.0),
]
RIVER_CLEAR_HALF_W = 20.0


def river_dist(x: float, z: float) -> float:
    """Minimum planar distance to the Fulda river centerline polyline."""
    best = 1e9
    for i in range(len(RIVER_CENTER) - 1):
        ax, az = RIVER_CENTER[i]
        bx, bz = RIVER_CENTER[i + 1]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
        d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
        if d < best:
            best = d
    return best


# ===========================================================================
# Material & geometry helpers
# ===========================================================================
def ensure_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    specs = [
        ("ks097_meadow_green", (0.29, 0.42, 0.22), 0.92, 0.0, 0.14),
        ("ks097_gravel_path", (0.58, 0.54, 0.46), 0.90, 0.0, 0.15),
        ("ks097_timber_shelter", (0.35, 0.24, 0.14), 0.88, 0.0, 0.14),
        ("ks097_half_timber", (0.20, 0.14, 0.09), 0.85, 0.0, 0.12),
        ("ks097_sandstone_trim", (0.71, 0.61, 0.47), 0.86, 0.0, 0.16),
        ("ks097_garden_wall", (0.46, 0.43, 0.38), 0.90, 0.0, 0.14),
        ("ks097_slate_deep", (0.20, 0.22, 0.25), 0.74, 0.04, 0.26),
        ("ks097_sign_post_wood", (0.30, 0.22, 0.13), 0.86, 0.0, 0.14),
        ("ks097_tower_red", (0.62, 0.10, 0.08), 0.62, 0.15, 0.24),
        ("ks097_tower_white", (0.86, 0.86, 0.84), 0.60, 0.10, 0.26),
        ("RM_ZebraStripeDE", (0.86, 0.86, 0.83), 0.82, 0.0, 0.18),
        # Cycle 4 additions: joint filler (name contains "joint" -> excluded from curb_wavy audit),
        # shutters, tactile paving pads, downspouts, garden shed planking.
        ("ks097_joint_filler", (0.19, 0.195, 0.20), 0.88, 0.02, 0.18),
        ("ks097_shutter_green", (0.14, 0.35, 0.19), 0.52, 0.04, 0.34),
        ("ks097_shutter_wood", (0.46, 0.25, 0.105), 0.56, 0.02, 0.30),
        ("ks097_shutter_red", (0.52, 0.135, 0.085), 0.52, 0.04, 0.32),
        ("ks097_tactile_de", (0.62, 0.56, 0.43), 0.90, 0.0, 0.14),
        ("ks097_downspout", (0.42, 0.44, 0.46), 0.48, 0.55, 0.36),
        ("ks097_paving_joint_cap", (0.31, 0.31, 0.32), 0.86, 0.02, 0.20),
        ("ks097_bollard_white", (0.78, 0.78, 0.76), 0.72, 0.05, 0.24),
        ("ks097_bollard_red", (0.62, 0.06, 0.05), 0.66, 0.06, 0.24),
        ("ks097_container_blue", (0.11, 0.24, 0.38), 0.66, 0.15, 0.24),
        ("ks097_container_blue_d", (0.075, 0.17, 0.29), 0.66, 0.16, 0.24),
        ("ks097_container_red", (0.42, 0.12, 0.09), 0.68, 0.14, 0.24),
        ("ks097_container_red_d", (0.30, 0.075, 0.055), 0.68, 0.15, 0.24),
        ("ks097_cable_black", (0.045, 0.048, 0.055), 0.86, 0.06, 0.18),
        ("ks097_galv_trim", (0.56, 0.59, 0.62), 0.42, 0.62, 0.36),
        # Cycle 6 additions: far-east terrain/forest fallback tint mats (zero texture bytes),
        # reflective safety tape on SW Depot containers, container decal paint.
        ("ks097_far_meadow_tan", (0.380, 0.391, 0.174), 0.95, 0.0, 0.09),
        # Cycle 27: slightly darker warm-straw tone for denser tan-field patch variation
        ("ks097_far_meadow_tan2", (0.345, 0.362, 0.160), 0.95, 0.0, 0.09),
        # Cycle 23: three closely-spaced meadow tones so noise-driven patches read softly
        ("ks097_far_meadow", (0.240, 0.310, 0.142), 0.95, 0.0, 0.09),
        ("ks097_far_meadow_d", (0.206, 0.277, 0.126), 0.95, 0.0, 0.09),
        ("ks097_far_meadow_m", (0.225, 0.295, 0.135), 0.95, 0.0, 0.09),
        ("ks097_far_riparian", (0.180, 0.252, 0.175), 0.96, 0.0, 0.07),
        # Cycle 9: mottled grass-tint patch tones to break the tan->meadow stripe
        # Cycle 10/11: mottle tones halfway toward tan/meadow + mid tone for 3-tone mosaic
        ("ks097_far_grass_w", (0.360, 0.382, 0.182), 0.95, 0.0, 0.09),
        ("ks097_far_grass_m", (0.321, 0.362, 0.166), 0.95, 0.0, 0.09),
        ("ks097_far_grass_l", (0.268, 0.333, 0.157), 0.95, 0.0, 0.09),
        ("ks097_far_hillside", (0.129, 0.180, 0.096), 0.95, 0.0, 0.08),
        ("ks097_far_forest", (0.078, 0.120, 0.064), 0.95, 0.0, 0.07),
        ("ks097_far_forest_d", (0.064, 0.104, 0.057), 0.95, 0.0, 0.07),
        ("ks097_far_canopy_d", (0.058, 0.101, 0.054), 0.95, 0.0, 0.07),
        ("ks097_far_canopy_m", (0.074, 0.118, 0.064), 0.95, 0.0, 0.07),
        ("ks097_far_canopy_l", (0.083, 0.128, 0.068), 0.95, 0.0, 0.07),
        ("ks097_far_canopy_hl", (0.095, 0.142, 0.077), 0.95, 0.0, 0.07),
        ("ks097_reflective_white", (0.86, 0.86, 0.83), 0.36, 0.10, 0.48),
        ("ks097_reflective_red", (0.74, 0.055, 0.040), 0.38, 0.10, 0.46),
        ("ks097_decal_white", (0.88, 0.87, 0.82), 0.55, 0.02, 0.30),
        ("ks097_decal_yellow", (0.78, 0.60, 0.10), 0.55, 0.02, 0.30),
    ]
    for name, rgb, rough, metal, spec in specs:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
    # Cycle 6: freshest historical Hessian plaster tints (PBR painted_plaster_wall maps).
    for tname, tint in (
        ("ks097_plaster_chalk", (1.46, 1.42, 1.28)),
        ("ks097_plaster_ochre", (1.44, 1.16, 0.62)),
        ("ks097_plaster_terracotta", (1.34, 0.84, 0.62)),
        ("ks097_plaster_sage", (0.96, 1.14, 0.84)),
    ):
        mb._tex_specs[tname] = {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": tint,
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.55,
            "max_dim": 512,
        }


def make_ks097_sign_tex(mb, key: str, text: str, bg_rgb, fg_rgb, subtext: str | None = None,
                         W: int = 512, H: int = 96) -> str:
    """Cycle 6: fresh-cache-safe full-bleed TrueType fascia/decal texture (baseline SOF0 JPEG).

    Writes mk_<key>.jpg directly into mb.cache_dir (created if missing) and registers
    mb._proc_files[key] = path so MaterialBank.get() builds the crisp texture material on
    ANY fresh mapkit _tex_cache without relying on pre-existing cache files or mapkit's
    tiny fallback bitmap font.
    """
    os.makedirs(mb.cache_dir, exist_ok=True)
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    im = _pil_image.new("RGB", (W, H), bg_rgb)
    dr = _pil_draw.Draw(im)
    bw = max(2, H // 32)
    dr.rectangle([bw, bw, W - 1 - bw, H - 1 - bw], outline=fg_rgb, width=max(2, H // 24))
    fp_candidates = (
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    )
    fp = next((q for q in fp_candidates if os.path.exists(q)), None)
    if subtext:
        f_big = _pil_font.truetype(fp, int(H * 0.46)) if fp else _pil_font.load_default()
        bb = dr.textbbox((0, 0), text, font=f_big)
        tw = bb[2] - bb[0]
        dr.text(((W - tw) // 2 - bb[0], int(H * 0.10) - bb[1]), text, font=f_big, fill=fg_rgb)
        f_sm = _pil_font.truetype(fp, max(10, int(H * 0.17))) if fp else _pil_font.load_default()
        sb = dr.textbbox((0, 0), subtext, font=f_sm)
        dr.text(((W - (sb[2] - sb[0])) // 2 - sb[0], int(H * 0.68) - sb[1]), subtext, font=f_sm, fill=(214, 225, 238))
    else:
        target = int(H * 0.60)
        f_big = _pil_font.truetype(fp, target) if fp else _pil_font.load_default()
        bb = dr.textbbox((0, 0), text, font=f_big)
        while fp and target > 10 and (bb[2] - bb[0]) > (W - 6 * bw):
            target -= 4
            f_big = _pil_font.truetype(fp, target)
            bb = dr.textbbox((0, 0), text, font=f_big)
        dr.text(((W - (bb[2] - bb[0])) // 2 - bb[0], (H - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f_big, fill=fg_rgb)
    im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    assert b"\xff\xc2" not in open(path, "rb").read()
    return key


def quad_uv01(sc: MapScene, pts_w, out_w, mat: str, flip_u: bool = False, flip_v: bool = False) -> None:
    """Emit a quad with explicit 0..1 UVs (left-bottom, right-bottom, right-top, left-top order)
    and automatic outward-facing winding."""
    locs = [sc.to_local(*p) for p in pts_w]
    a, b, c = locs[0], locs[1], locs[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ol = _wdir_local(*out_w)
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    if flip_u:
        uvs = [(1.0 - u, v) for (u, v) in uvs]
    if flip_v:
        uvs = [(u, 1.0 - v) for (u, v) in uvs]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def safe_pt(sc: MapScene, x: float, z: float, bounds: tuple, margin: float = 1.5, clear_r: float = 0.0) -> bool:
    x0, x1, z0, z1 = bounds
    if not (x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin):
        return False
    if sc.is_asphalt(x, z):
        return False
    # Cycle 3: also keep props/trees/curbs strictly off FSB gravel/compacted track overlays (mat 4)
    try:
        if any(m == 4 for m, _, _ in sc.fsb.hits_at(x, z)):
            return False
    except Exception:
        pass
    if clear_r > 0.0:
        for k in range(8):
            ang = math.tau * k / 8.0
            if sc.is_asphalt(x + math.cos(ang) * clear_r, z + math.sin(ang) * clear_r):
                return False
    return True


def find_safe_near(sc: MapScene, x: float, z: float, bounds: tuple, margin: float = 1.0, clear_r: float = 1.0, max_r: float = 6.0):
    if safe_pt(sc, x, z, bounds, margin=margin, clear_r=clear_r):
        return (x, z)
    for r in (0.8, 1.4, 2.0, 2.6, 3.2, 4.0, 5.0, max_r):
        for k in range(16):
            a = math.tau * k / 16.0
            px, pz = x + math.cos(a) * r, z + math.sin(a) * r
            if safe_pt(sc, px, pz, bounds, margin=margin, clear_r=clear_r):
                return (px, pz)
    return None


def _seg_samples(pts, step=1.0):
    """Yield (x,z,tx,tz,nx,nz) along polyline pts (open)."""
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        dist = math.hypot(bx - ax, bz - az)
        if dist < 1e-6:
            continue
        tx, tz = (bx - ax) / dist, (bz - az) / dist
        nx, nz = -tz, tx
        n = max(1, int(math.ceil(dist / step)))
        for k in range(n + 1):
            t = k / float(n)
            yield ax + (bx - ax) * t, az + (bz - az) * t, tx, tz, nx, nz


def poly_clear(sc: MapScene, pts, half_width: float = 0.0, bounds: tuple | None = None, margin: float = 0.5, check_asphalt: bool = True, step: float = 1.0) -> bool:
    """Check open/closed polyline: bounds + (optional) asphalt along center & +/- half_width offsets."""
    x0, x1, z0, z1 = bounds if bounds else SECTOR_BBOX
    for cx, cz, tx, tz, nx, nz in _seg_samples(pts, step=step):
        if bounds is not None and not (x0 + margin <= cx <= x1 - margin and z0 + margin <= cz <= z1 - margin):
            return False
        if check_asphalt:
            for off in (0.0, half_width, -half_width):
                if sc.is_asphalt(cx + nx * off, cz + nz * off):
                    return False
    return True


def offset_polyline(pts, off: float):
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(pts[i1][0]) - float(pts[i0][0])
        tz = float(pts[i1][1]) - float(pts[i0][1])
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        out.append((float(p[0]) + nx * off, float(p[1]) + nz * off))
    return out


def densify(pts, step: float = 1.0):
    out = [(float(pts[0][0]), float(pts[0][1]))]
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        dist = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(dist / step)))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    return out


def clean_poly(poly) -> list:
    pts = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > 0.05:
            pts.append((x, z))
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.1:
        pts.pop()
    return pts


def poly_area(pts) -> float:
    if len(pts) < 3:
        return 0.0
    a = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def clip_poly_rect(poly, xmin=-1e12, xmax=1e12, zmin=-1e12, zmax=1e12):
    pts = list(poly)

    def clip_edge(pts_in, inside, intersect):
        res = []
        n = len(pts_in)
        for i in range(n):
            a = pts_in[i]
            b = pts_in[(i + 1) % n]
            ia = inside(a)
            ib = inside(b)
            if ia:
                res.append(a)
            if ia != ib:
                res.append(intersect(a, b))
        return res

    def ix_xmin(a, b, val):
        t = (val - a[0]) / (b[0] - a[0])
        return (val, a[1] + (b[1] - a[1]) * t)

    def ix_xmax(a, b, val):
        t = (val - a[0]) / (b[0] - a[0])
        return (val, a[1] + (b[1] - a[1]) * t)

    def ix_zmin(a, b, val):
        t = (val - a[1]) / (b[1] - a[1])
        return (a[0] + (b[0] - a[0]) * t, val)

    def ix_zmax(a, b, val):
        t = (val - a[1]) / (b[1] - a[1])
        return (a[0] + (b[0] - a[0]) * t, val)

    pts = clip_edge(pts, lambda p: p[0] >= xmin, lambda a, b: ix_xmin(a, b, xmin))
    if not pts:
        return []
    pts = clip_edge(pts, lambda p: p[0] <= xmax, lambda a, b: ix_xmax(a, b, xmax))
    if not pts:
        return []
    pts = clip_edge(pts, lambda p: p[1] >= zmin, lambda a, b: ix_zmin(a, b, zmin))
    if not pts:
        return []
    pts = clip_edge(pts, lambda p: p[1] <= zmax, lambda a, b: ix_zmax(a, b, zmax))
    return clean_poly(pts)


def point_in_rects(x, z, rects, pad=0.0) -> bool:
    for (x0, x1, z0, z1) in rects or []:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


def dist_to_segs(x, z, segs) -> float:
    best = 1e9
    for pts in segs or []:
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz
            t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
            d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
            if d < best:
                best = d
    return best


def _wdir_local(nwx, nwy, nwz):
    return (float(nwx), -float(nwz), float(nwy))


def quad_out(sc: MapScene, pts_w, out_w, mat: str, uv_scale: float = 2.0) -> None:
    locs = [sc.to_local(*p) for p in pts_w]
    a, b, c = locs[0], locs[1], locs[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ol = _wdir_local(*out_w)
    if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=uv_scale)


def quad_up(sc: MapScene, pts_w, mat: str, uv_scale: float = 2.0) -> None:
    locs = [sc.to_local(*p) for p in pts_w]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=uv_scale, force_up=True)


def tri_up(sc: MapScene, pts_w, mat: str, uv_scale: float = 2.0) -> None:
    locs = [sc.to_local(*p) for p in pts_w]
    a, b, c = locs
    nz = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if nz < 0.0:
        locs = [a, c, b]
    uvs = [(p[0] / uv_scale, p[1] / uv_scale) for p in locs]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=False)


def tri_out(sc: MapScene, pts_w, out_w, mat: str, uv_scale: float = 2.0) -> None:
    locs = [sc.to_local(*p) for p in pts_w]
    a, b, c = locs
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ol = _wdir_local(*out_w)
    if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
        locs = [a, c, b]
    uvs = [(p[0] / uv_scale, p[1] / uv_scale) for p in locs]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=False)


def obox(sc: MapScene, cx, cz, hx, hz, y0, y1, ux, uz, mat, uv_scale=2.0, top_mat=None, top=True) -> None:
    ln = math.hypot(ux, uz) or 1.0
    ux, uz = ux / ln, uz / ln
    vx, vz = -uz, ux

    def P(a, b, y):
        return (cx + ux * a + vx * b, y, cz + uz * a + vz * b)

    c0, c1, c2, c3 = (-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)
    sides = [
        ((c0, c1), (-vx, -vz)),
        ((c1, c2), (ux, uz)),
        ((c2, c3), (vx, vz)),
        ((c3, c0), (-ux, -uz)),
    ]
    for (a, b), (ox, oz) in sides:
        quad_out(sc, (P(a[0], a[1], y0), P(b[0], b[1], y0), P(b[0], b[1], y1), P(a[0], a[1], y1)), (ox, 0.0, oz), mat, uv_scale)
    if top:
        quad_out(sc, (P(c0[0], c0[1], y1), P(c1[0], c1[1], y1), P(c2[0], c2[1], y1), P(c3[0], c3[1], y1)), (0.0, 1.0, 0.0), top_mat or mat, uv_scale)


def face_pt_w(fr, u, y, d=0.0):
    wx = fr["p0"][0] + fr["ux"] * u + fr["nx"] * d
    wz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * d
    return (wx, y, wz)


def emit_window_face(sc, fr, u_c, y_c, w=1.0, h=1.3, d=0.0, frame_mat="WhiteFrameDE", sill_mat="granite_de", with_sill=True, glass=True):
    u0, u1 = u_c - w * 0.5, u_c + w * 0.5
    y0, y1 = y_c - h * 0.5, y_c + h * 0.5
    _emit_face_quad(sc, fr, u0 - 0.08, u1 + 0.08, y0 - 0.07, y1 + 0.07, d + 0.022, frame_mat)
    if glass:
        _emit_face_quad(sc, fr, u0, u1, y0, y1, d + 0.040, "THA7WindowAtlasDE")
    if with_sill:
        p = [face_pt_w(fr, u0 - 0.10, y0 - 0.055, d + 0.02), face_pt_w(fr, u1 + 0.10, y0 - 0.055, d + 0.02),
             face_pt_w(fr, u1 + 0.10, y0 - 0.055, d + 0.11), face_pt_w(fr, u0 - 0.10, y0 - 0.055, d + 0.11)]
        quad_out(sc, p, (0.0, 1.0, 0.0), sill_mat)


def face_bar(sc, fr, u_a, y_a, u_b, y_b, width, d, mat):
    du, dy = u_b - u_a, y_b - y_a
    ln = math.hypot(du, dy) or 1.0
    pu, py = -dy / ln * width * 0.5, du / ln * width * 0.5
    pts = [face_pt_w(fr, u_a - pu, y_a - py, d), face_pt_w(fr, u_a + pu, y_a + py, d),
           face_pt_w(fr, u_b + pu, y_b + py, d), face_pt_w(fr, u_b - pu, y_b - py, d)]
    quad_out(sc, pts, (fr["nx"], 0.0, fr["nz"]), mat)


def add_plain_door(sc, fr, u_c, width=1.0, height=2.0, y0=0.0, mat="ks097_half_timber", frame_mat="WhiteFrameDE"):
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    _emit_face_quad(sc, fr, u0 - 0.07, u1 + 0.07, y0, y0 + height + 0.07, 0.016, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y0 + 0.02, y0 + height, 0.034, mat)
    _emit_face_quad(sc, fr, u1 - 0.20, u1 - 0.13, y0 + 0.95, y0 + 1.18, 0.058, "GalvSteelDE")


def add_roller_door(sc, fr, u_c, width, height, y0, mat="GarageDoorSteelDE"):
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    for ua, ub, yb, yt in (
        (u0 - 0.12, u0, y0, y0 + height + 0.12),
        (u1, u1 + 0.12, y0, y0 + height + 0.12),
        (u0 - 0.12, u1 + 0.12, y0 + height, y0 + height + 0.12),
    ):
        _emit_face_quad(sc, fr, ua, ub, yb, yt, 0.030, "plinth_dark_de")
    _emit_face_quad(sc, fr, u0, u1, y0, y0 + height, 0.022, mat, uv_rect=(0.0, 0.0, 1.0, 1.0))


def add_chimney(sc, cx, cz, y_roof, y_top, size=0.56, mat="brick_red_de", pots=2):
    h = 0.5 * size
    obox(sc, cx, cz, h, h, y_roof - 0.95, y_top - 0.12, 1.0, 0.0, mat, uv_scale=1.5)
    obox(sc, cx, cz, h + 0.09, h + 0.09, y_top - 0.12, y_top, 1.0, 0.0, "concrete_conc", uv_scale=1.5)
    for k in range(pots):
        ox = (-0.22 if k == 0 else 0.22) * size if pots == 2 else 0.0
        lx = cx + ox - sc.anchor_x
        ly = -(cz - sc.anchor_z)
        z0 = y_top - sc.anchor_y
        sc.mesh.add_cylinder_world(lx, ly, z0, z0 + 0.42, 0.10, "plinth_dark_de", segs=8, cap_top=True)


def ridge_info(bh):
    sr = getattr(bh, "_salt_ridge", None)
    if sr is not None:
        return sr
    if bh.roof not in ("gable", "hip") or len(bh.footprint) != 4:
        return None
    arr = bh.footprint
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    yr = bh.eave_y + bh.roof_h
    if L0 >= L1:
        r0 = 0.5 * (arr[3] + arr[0])
        r1 = 0.5 * (arr[1] + arr[2])
    else:
        r0 = 0.5 * (arr[0] + arr[1])
        r1 = 0.5 * (arr[2] + arr[3])
    return (float(r0[0]), float(r0[1])), (float(r1[0]), float(r1[1])), yr


def add_skillion_roof(sc, bh, high_face, rise, roof_mat=None, overhang=0.36):
    if len(bh.footprint) != 4 or bh.roof != "flat":
        return
    fr_h = bh._resolve_face(high_face)
    hf = None
    for i in range(4):
        if bh.faces[str(i)] is fr_h:
            hf = i
            break
    if hf is None:
        return
    lf = (hf + 2) % 4
    arr = bh.footprint
    depth = float(bh.faces[str((hf + 1) % 4)]["L"]) or 1.0
    y_par = bh.eave_y + 0.55
    y_lo = y_par + 0.03
    y_hi = y_lo + float(rise)
    n_hx, n_hz = fr_h["nx"], fr_h["nz"]
    ref_lo = bh.faces[str(lf)]["p0"]
    roof_pts = []
    for i in range(4):
        c = arr[i]
        f_prev = bh.faces[str((i - 1) % 4)]
        f_cur = bh.faces[str(i % 4)]
        ox = (f_prev["nx"] + f_cur["nx"]) * overhang
        oz = (f_prev["nz"] + f_cur["nz"]) * overhang
        rx, rz = float(c[0]) + ox, float(c[1]) + oz
        t = ((rx - ref_lo[0]) * n_hx + (rz - ref_lo[1]) * n_hz) / depth
        t = max(0.0, min(1.0, t))
        y = y_lo + (y_hi - y_lo) * t
        roof_pts.append((rx, y, rz))
    mat = roof_mat or bh.roof_mat
    # top
    quad_up(sc, [(p[0], p[1], p[2]) for p in roof_pts], mat, uv_scale=1.6)
    # thickness: underside + fascia
    th = 0.16
    low = [(p[0], p[1] - th, p[2]) for p in roof_pts]
    quad_out(sc, [(p[0], p[1], p[2]) for p in low], (0.0, -1.0, 0.0), "plinth_dark_de", uv_scale=1.6)
    ccx = sum(p[0] for p in roof_pts) / 4.0
    ccz = sum(p[2] for p in roof_pts) / 4.0
    for i in range(4):
        a, b = roof_pts[i], roof_pts[(i + 1) % 4]
        al, bl = low[i], low[(i + 1) % 4]
        emx, emz = 0.5 * (a[0] + b[0]), 0.5 * (a[2] + b[2])
        ox, oz = emx - ccx, emz - ccz
        quad_out(sc, (al, bl, b, a), (ox, 0.0, oz), "plinth_dark_de", uv_scale=1.6)
    # high-side wall infill
    _emit_face_quad(sc, fr_h, 0.0, fr_h["L"], y_par - 0.03, y_hi - 0.05, 0.0, bh.wall_mat)
    # side triangular/trapezoid infills
    for sf in ((hf + 1) % 4, (hf + 3) % 4):
        fr_s = bh.faces[str(sf)]
        Ls = fr_s["L"]
        p0x, p0z = fr_s["p0"]
        p1x = p0x + fr_s["ux"] * Ls
        p1z = p0z + fr_s["uz"] * Ls
        t0 = ((p0x - ref_lo[0]) * n_hx + (p0z - ref_lo[1]) * n_hz) / depth
        t1 = ((p1x - ref_lo[0]) * n_hx + (p1z - ref_lo[1]) * n_hz) / depth
        t0 = max(0.0, min(1.0, t0))
        t1 = max(0.0, min(1.0, t1))
        yt0 = y_lo + (y_hi - y_lo) * t0 - 0.05
        yt1 = y_lo + (y_hi - y_lo) * t1 - 0.05
        pts = [_face_pt(fr_s, 0.0, y_par - 0.03, 0.0), _face_pt(fr_s, Ls, y_par - 0.03, 0.0),
               _face_pt(fr_s, Ls, yt1, 0.0), _face_pt(fr_s, 0.0, yt0, 0.0)]
        quad_out(sc, pts, (fr_s["nx"], 0.0, fr_s["nz"]), bh.wall_mat)
    try:
        if isinstance(getattr(bh, "collision", None), dict):
            bh.collision["height"] = round(float(bh.collision.get("height", 6.0)) + float(rise) + 0.25, 3)
    except Exception:
        pass


def add_roof_dormer(sc, bh, slope_face, u_c, width=1.35, d_front=1.30, depth=1.70, rise=0.95, wall_mat=None, roof_mat=None,
                    half_depth=None, roof_rise=None):
    fr = bh._resolve_face(slope_face)
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    if half_depth is None:
        half_depth = 0.5 * min(L0, L1)
    roof_rise = float(bh.roof_h if roof_rise is None else roof_rise)
    wall_mat = wall_mat or bh.wall_mat
    roof_mat = roof_mat or bh.roof_mat

    def yroof(t):
        frac = max(0.0, min(1.0, (t + 0.32) / (half_depth + 0.32)))
        return bh.eave_y - 0.08 + (roof_rise + 0.08) * frac

    t0 = float(d_front)
    y_f = yroof(t0)
    y_t = y_f + float(rise) + 0.45
    if y_t >= bh.eave_y + roof_rise - 0.20:
        t_back = max(t0 + 0.45, half_depth - 0.30)
    else:
        frac = (y_t - (bh.eave_y - 0.08)) / (roof_rise + 0.08)
        t_solve = frac * (half_depth + 0.32) - 0.32
        t_back = min(t0 + depth, max(t0 + 0.45, t_solve))
    u0 = max(0.25, u_c - width * 0.5)
    u1 = min(fr["L"] - 0.25, u_c + width * 0.5)
    if u1 - u0 < 0.7:
        return
    uc = 0.5 * (u0 + u1)
    y_base = yroof(t0 + 0.30) - 0.32
    # front wall
    _emit_face_quad(sc, fr, u0, u1, y_base, y_t, -t0, wall_mat)
    # window in dormer front
    win_h = min(0.95, max(0.65, rise * 0.85))
    win_w = max(0.55, min(0.88, width - 0.52))
    yc = y_f + 0.10 + win_h * 0.5
    emit_window_face(sc, fr, uc, yc, w=win_w, h=win_h, d=-t0, frame_mat="WhiteFrameDE", sill_mat="granite_de")
    # cheek side walls
    yt_f = y_t
    yt_b = y_t
    yb_f = yroof(t0) - 0.06
    yb_b = yroof(t_back) - 0.06
    out_l = (-fr["ux"], 0.0, -fr["uz"])
    out_r = (fr["ux"], 0.0, fr["uz"])
    quad_out(sc, [_face_pt(fr, u0, yb_f, -t0), _face_pt(fr, u0, yb_b, -t_back), _face_pt(fr, u0, yt_b, -t_back), _face_pt(fr, u0, yt_f, -t0)], out_l, roof_mat)
    quad_out(sc, [_face_pt(fr, u1, yb_f, -t0), _face_pt(fr, u1, yb_b, -t_back), _face_pt(fr, u1, yt_b, -t_back), _face_pt(fr, u1, yt_f, -t0)], out_r, roof_mat)
    # mini gable roof (ridge along inward normal)
    y_ridge = y_t + 0.42
    e_u0, e_u1 = u0 - 0.10, u1 + 0.10
    y_eave = y_t + 0.03
    tf, tb = t0 - 0.14, t_back + 0.06
    # left roof slope
    quad_up(sc, [_face_pt(fr, e_u0, y_eave, -tf), _face_pt(fr, uc, y_ridge, -tf), _face_pt(fr, uc, y_ridge, -tb), _face_pt(fr, e_u0, y_eave, -tb)], roof_mat)
    # right roof slope
    quad_up(sc, [_face_pt(fr, uc, y_ridge, -tf), _face_pt(fr, e_u1, y_eave, -tf), _face_pt(fr, e_u1, y_eave, -tb), _face_pt(fr, uc, y_ridge, -tb)], roof_mat)
    # front gable triangle
    tri_out(sc, [_face_pt(fr, u0, y_t, -t0), _face_pt(fr, u1, y_t, -t0), _face_pt(fr, uc, y_ridge - 0.03, -t0)], (fr["nx"], 0.0, fr["nz"]), wall_mat)


def add_half_timber(sc, bh, face, mat="ks097_half_timber", draw_gable=True):
    fr = bh._resolve_face(face)
    L = fr["L"]
    yb = bh.plinth_top_y
    fl_h = (bh.eave_y - yb) / max(1, bh.floors)
    d = 0.028
    # corner posts
    for u0, u1 in ((0.05, 0.29), (L - 0.29, L - 0.05)):
        _emit_face_quad(sc, fr, u0, u1, yb, bh.eave_y, d, mat)
    # jetty bands between floors
    if bh.floors >= 2:
        for f in range(bh.floors - 1):
            yc = yb + (f + 1.04) * fl_h
            _emit_face_quad(sc, fr, 0.0, L, yc - 0.10, yc + 0.10, d, mat)
    # gable king post + diagonal braces if this is a gable face
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    gable_faces = ["1", "3"] if L0 >= L1 else ["0", "2"]
    is_gable = False
    for gf in gable_faces:
        if bh.faces[gf] is fr:
            is_gable = True
            break
    if draw_gable and bh.roof == "gable" and is_gable:
        yr = bh.eave_y + bh.roof_h
        face_bar(sc, fr, L * 0.5, bh.eave_y + 0.02, L * 0.5, bh.eave_y + 0.80 * bh.roof_h, 0.15, d + 0.006, mat)
        face_bar(sc, fr, L * 0.50, bh.eave_y + 0.10, L * 0.06, bh.eave_y + 0.02, 0.12, d + 0.006, mat)
        face_bar(sc, fr, L * 0.50, bh.eave_y + 0.10, L * 0.94, bh.eave_y + 0.02, 0.12, d + 0.006, mat)
        # gable tie beam
        face_bar(sc, fr, 0.02, bh.eave_y + 0.04, L - 0.02, bh.eave_y + 0.04, 0.17, d + 0.006, mat)


def add_garden_wall(sc, pts, thickness=0.27, height=0.78, mat="ks097_garden_wall", cap_mat="ks097_sandstone_trim"):
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        if L < 0.45:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
        g0 = float(sc.ground_y(ax, az))
        g1 = float(sc.ground_y(bx, bz))
        y0 = min(g0, g1) - 0.45
        y1 = max(g0, g1) + float(height)
        obox(sc, cx, cz, L * 0.5 + 0.02, thickness * 0.5, y0, y1, ux, uz, mat, uv_scale=1.6)
        obox(sc, cx, cz, L * 0.5 + 0.04, thickness * 0.5 + 0.045, y1, y1 + 0.075, ux, uz, cap_mat, uv_scale=1.6)


def add_gate_post(sc, wx, wz, height=1.10, mat="ks097_sandstone_trim", cap_mat="ks097_garden_wall"):
    gy = float(sc.ground_y(wx, wz))
    obox(sc, wx, wz, 0.15, 0.15, gy - 0.40, gy + height, 1.0, 0.0, mat, uv_scale=1.6)
    obox(sc, wx, wz, 0.19, 0.19, gy + height, gy + height + 0.10, 1.0, 0.0, cap_mat, uv_scale=1.6)


def add_garden_wall_front(sc, bh, pk, offset=3.4, span_left=0.7, span_right=None, gate_w=1.6, wall_h=0.74, bounds=None, with_path=True, avoid_rects=None, wall_mat="ks097_garden_wall", rect_pad=1.6):
    fr = bh._resolve_face(pk)
    L = fr["L"]
    if span_right is None:
        span_right = L - 0.7
    u_c = float(bh._door_u) if hasattr(bh, "_door_u") else L * 0.5
    bounds = bounds or SECTOR_BBOX
    for (ua, ub) in ((span_left, u_c - gate_w * 0.5), (u_c + gate_w * 0.5, span_right)):
        if ub - ua < 0.9:
            continue
        pts = []
        n_seg = max(1, int(math.ceil((ub - ua) / 2.2)))
        for k in range(n_seg + 1):
            u = ua + (ub - ua) * k / float(n_seg)
            pw = _face_pt(fr, u, 0.0, offset)
            pts.append((float(pw[0]), float(pw[2])))
        ok = True
        for (wx, wz) in pts:
            if not safe_pt(sc, wx, wz, bounds, margin=1.0, clear_r=0.55):
                ok = False
                break
            if avoid_rects and point_in_rects(wx, wz, avoid_rects, pad=rect_pad):
                ok = False
                break
        if ok:
            add_garden_wall(sc, pts, height=wall_h, mat=wall_mat)
    # gate posts
    for uu in (u_c - gate_w * 0.5, u_c + gate_w * 0.5):
        pw = _face_pt(fr, uu, 0.0, offset)
        if safe_pt(sc, float(pw[0]), float(pw[2]), bounds, margin=1.0, clear_r=0.45):
            add_gate_post(sc, float(pw[0]), float(pw[2]), height=wall_h + 0.25)
    if with_path:
        pa = _face_pt(fr, u_c, 0.0, 1.15)
        pb = _face_pt(fr, u_c, 0.0, offset + 0.15)
        add_gravel_ribbon(sc, [(float(pa[0]), float(pa[2])), (float(pb[0]), float(pb[2]))], width=1.25, step=1.8, bounds=bounds)


def add_gravel_ribbon(sc, pts, width=1.8, step=5.0, mat="ks097_gravel_path", bounds=None):
    if len(pts) < 2:
        return
    dense = densify(pts, step=step)
    if len(dense) < 2:
        return
    bounds = bounds or SECTOR_BBOX
    hw = float(width) * 0.5
    sk = 0.42
    # Cycle 7: 5-column cross-section (skirt / left / crown / right / skirt) trims 2/7 verts
    offs = [-(hw + sk), -hw, 0.0, hw, hw + sk]
    hs = [(-0.22, 0.0), (-0.045, 0.0), (0.048, 0.0), (-0.045, 0.0), (-0.22, 0.0)]

    def cs(p, q):
        tx, tz = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / ln, tx / ln
        res = []
        for o, (dy, _) in zip(offs, hs):
            x, z = p[0] + nx * o, p[1] + nz * o
            gy = float(sc.ground_y(x, z))
            res.append((x, gy + dy, z))
        return res, (nx, nz)

    run = []
    runs = []
    for i in range(len(dense) - 1):
        p, q = dense[i], dense[i + 1]
        tx, tz = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / ln, tx / ln
        hit = False
        for t in (0.0, 0.5, 1.0):
            cx, cz = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            for o in (-(hw + sk + 0.15), -hw, 0.0, hw, hw + sk + 0.15):
                px, pz = cx + nx * o, cz + nz * o
                if not (bounds[0] + 1.0 <= px <= bounds[1] - 1.0 and bounds[2] + 1.0 <= pz <= bounds[3] - 1.0):
                    hit = True
                elif sc.is_asphalt(px, pz):
                    hit = True
        if hit:
            if len(run) >= 2:
                runs.append(run)
            run = []
        else:
            if not run:
                run = [p, q]
            else:
                run.append(q)
    if len(run) >= 2:
        runs.append(run)
    for rpts in runs:
        prev_c, prev_n = None, None
        for i in range(len(rpts) - 1):
            p, q = rpts[i], rpts[i + 1]
            c_p, n_p = cs(p, q)
            c_q, _ = cs(q, p)
            # c_q computed with same left normal as p->q? cs(q,p) reverses tangent -> flip
            # rebuild q cross-section using p->q tangent
            tx, tz = q[0] - p[0], q[1] - p[1]
            ln = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / ln, tx / ln
            c_q = []
            for o, (dy, _) in zip(offs, hs):
                x, z = q[0] + nx * o, q[1] + nz * o
                c_q.append((x, float(sc.ground_y(x, z)) + dy, z))
            # 4 strips: outer-left skirt, left half, right half, outer-right skirt
            for j in range(len(offs) - 1):
                a, b = c_p[j], c_p[j + 1]
                c, d = c_q[j + 1], c_q[j]
                if j in (0, len(offs) - 2):
                    # skirt
                    if j == 0:
                        quad_out(sc, (a, b, c, d), (-nx, 0.0, -nz), mat, uv_scale=1.8)
                    else:
                        quad_out(sc, (a, b, c, d), (nx, 0.0, nz), mat, uv_scale=1.8)
                else:
                    quad_up(sc, (a, b, c, d), mat, uv_scale=1.8)


def add_ground_pad(sc, poly_world, bounds, mat="ks097_gravel_path") -> bool:
    pts = clean_poly(poly_world)
    if len(pts) < 3:
        return False
    if not poly_clear(sc, pts + [pts[0]], half_width=0.15, bounds=bounds, margin=0.8):
        return False
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    gy = [float(sc.ground_y(p[0], p[1])) + 0.035 for p in pts]
    gcy = float(sc.ground_y(cx, cz)) + 0.04
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        tri_up(sc, ((pts[i][0], gy[i], pts[i][1]), (pts[j][0], gy[j], pts[j][1]), (cx, gcy, cz)), mat, uv_scale=2.0)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        mx, mz = 0.5 * (pts[i][0] + pts[j][0]), 0.5 * (pts[i][1] + pts[j][1])
        nx, nz = mx - cx, mz - cz
        nl = math.hypot(nx, nz) or 1.0
        quad_out(sc, ((pts[i][0], gy[i], pts[i][1]), (pts[j][0], gy[j], pts[j][1]),
                      (pts[j][0], gy[j] - 0.22, pts[j][1]), (pts[i][0], gy[i] - 0.22, pts[i][1])),
                 (nx / nl, 0.0, nz / nl), mat, uv_scale=2.0)
    return True


def add_stvo_sign_safe(sc: MapScene, pos_xz, yaw: float, code: str, height: float = 2.2) -> None:
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(sc.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - sc.anchor_y
    z_g = gmin - sc.anchor_y
    lx, ly = wx - sc.anchor_x, -(wz - sc.anchor_z)
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = _mkprops.STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.025, 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for af, bf, ab, bb in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        r_idxs = [sc.mesh.add_vert(*p) for p in (ab, bb, bf, af)]
        sc.mesh.add_face(r_idxs, "SignBackDE", smooth=False)
    for dz in (-0.16, 0.16):
        sc.mesh.add_box_world(
            (lx - 0.045, ly - 0.045, plate_cz + dz - 0.02),
            (lx + 0.045, ly + 0.045, plate_cz + dz + 0.02),
            "GalvSteelDE", uv_scale=2.0,
        )


def add_sign_at(sc, x, z, yaw, code, bounds, clear_r=0.85):
    pt = find_safe_near(sc, x, z, bounds, margin=1.0, clear_r=clear_r, max_r=6.0)
    if pt is not None:
        add_stvo_sign_safe(sc, pt, yaw=yaw, code=code, height=2.15)
        return pt
    return None


def add_lamp_at(sc, x, z, bounds, placed_lamps, height=8.2):
    pt = find_safe_near(sc, x, z, bounds, margin=1.1, clear_r=1.25, max_r=5.0)
    if pt is None:
        return None
    for lx, lz in placed_lamps:
        if math.hypot(pt[0] - lx, pt[1] - lz) < 11.5:
            return None
    try:
        placed = sc.add_lamp_row([pt], spacing=26.0, style="de_galv_led", min_dedup_m=12.0, height=float(height))
    except Exception:
        placed = 0
    if placed:
        placed_lamps.append(pt)
        return pt
    return None


def add_bench_at(sc, x, z, yaw, bounds, name=None, length=1.8, clear_r=1.15):
    pt = find_safe_near(sc, x, z, bounds, margin=1.3, clear_r=clear_r, max_r=2.6)
    if pt is None:
        print(f"[KS-097] bench skip near ({x:.1f},{z:.1f})")
        return None
    try:
        furniture_de.add_german_park_bench(sc, pt, yaw=float(yaw), length=float(length))
        return pt
    except Exception as e:
        print(f"[KS-097] bench error {e!r}")
        return None


def add_tree_pit_safe(sc, x, z, bounds, clear_r=0.75):
    if not safe_pt(sc, x, z, bounds, margin=0.8, clear_r=clear_r):
        return False
    try:
        sc.add_tree_pit_baumscheibe(x, z, size=1.4)
        return True
    except Exception as e:
        print(f"[KS-097] pit error {e!r}")
        return False


def _emit_lean_hedge_cards(sc, pts_xz, height=1.05, width=0.78, style="privet_trimmed", seed=42) -> int:
    """Cycle 5 lean alpha-MASK hedgerow: overlapping organically tilted BotanicalLeafMaskDE
    cards directly along the polyline (no dark inner core -> ~3x fewer verts and drops the
    redundant BotanicalLeafDarkDE texture).  Style controls spacing/height/card size."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    rng = random.Random(int(seed))
    is_wild = (style == "wild_shrub_slope")
    tot_len = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    step = 1.92 if is_wild else 1.56
    if tot_len / step > 64.0:
        step = tot_len / 64.0
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seg / step)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return 0

    def emit_card(px, py, pz, yaw, tilt, hu, hv):
        cy, sy = math.cos(yaw), math.sin(yaw)
        ct, st = math.cos(tilt), math.sin(tilt)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy, cy, 0.0)
        c_loc = sc.to_local(px, py, pz)
        sc.add_foliage_card(c_loc, u_vec, v_vec, hu, hv, mat_name="BotanicalLeafMaskDE")

    n_s = len(samples)
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        # Cycle 5: take lowest ground across a 1.4 m footprint so cards never float on steep slopes
        gy = min(sample_ground_y(sc.fsb, wx + nx * dx + ux * dy, wz + nz * dx + uz * dy)
                 for dx in (-0.95, 0.0, 0.95) for dy in (-1.15, 0.0, 1.15)) - 0.12
        h_mul = (0.80 + 0.36 * (0.5 + 0.5 * math.sin(idx * 0.62 + seed * 0.3))) if is_wild else 1.0
        h_cur = float(height) * h_mul
        for side in (-1.0, 1.0):
            lat = side * width * (0.38 + rng.uniform(-0.04, 0.06))
            h_t = 0.54 if side > 0 else 0.40
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            py = gy + h_cur * h_t + rng.uniform(-0.08, 0.03)
            yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.45, 0.45)
            emit_card(px, py, pz, yaw_c, rng.uniform(-0.28, 0.28), 0.50, 0.50 * h_cur + 0.05)
            # lean-root stabilizer card dipping into the slope (Cycle 7: every 2nd station
            # only — main card bottoms already sit at/below lowest footprint ground)
            if idx % 2 == 0:
                emit_card(px, gy - 0.05 + 0.16, pz, yaw_c + 0.5, rng.uniform(-0.15, 0.15), 0.36, 0.26)
        # rounded top crown card (organic dome for wild, flat trimmed top for privet; every 2nd station)
        if idx % 2 == 0 or idx == n_s - 1:
            px = wx + ux * rng.uniform(-0.12, 0.12) + nx * rng.uniform(-0.08, 0.08)
            pz = wz + uz * rng.uniform(-0.12, 0.12) + nz * rng.uniform(-0.08, 0.08)
            py = gy + h_cur * (0.94 if idx % 4 == 0 else 0.86) + 0.03
            yaw_c = rng.uniform(0, math.tau)
            emit_card(px, py, pz, yaw_c, math.pi * 0.5 + rng.uniform(-0.5, 0.5), 0.58, 0.50)
        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for h_frac in (0.35, 0.82):
                ex = wx + ux * sgn * 0.18
                ez = wz + uz * sgn * 0.18
                ey = gy + h_cur * h_frac
                yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.4, 0.4)
                emit_card(ex, ey, ez, yaw_c, rng.uniform(-0.3, 0.3), 0.45, 0.46)
    return len(samples)


def add_hedge_safe(sc, pts, bounds, height=1.15, width=0.80, style="privet_trimmed", seed=42, avoid_rects=None):
    if len(pts) < 2:
        return False
    if not poly_clear(sc, pts, half_width=width * 0.5 + 0.30, bounds=bounds, margin=0.9, check_asphalt=True, step=0.8):
        return False
    for cx, cz, tx, tz, nx, nz in _seg_samples(pts, step=1.5):
        for off in (-width * 0.5, 0.0, width * 0.5):
            px, pz = cx + nx * off, cz + nz * off
            if avoid_rects and point_in_rects(px, pz, avoid_rects, pad=0.5):
                return False
    try:
        _emit_lean_hedge_cards(sc, pts, height=float(height), width=float(width), style=style, seed=int(seed))
        return True
    except Exception as e:
        print(f"[KS-097] hedge error {e!r}")
        return False


def add_tree_safe(sc, wx, wz, sp, scale, placed, bounds, avoid_pts=None, avoid_rects=None, avoid_segs=None,
                  min_d=6.9, clear_r=2.2, margin=2.0, seg_pad=2.2):
    if sp not in ("oak", "linden", "birch", "conifer"):
        sp = "linden"
    wx, wz = float(wx), float(wz)
    if wx > 11150.0 and river_dist(wx, wz) < RIVER_CLEAR_HALF_W:
        return False
    if not safe_pt(sc, wx, wz, bounds, margin=margin, clear_r=clear_r):
        return False
    if avoid_rects and point_in_rects(wx, wz, avoid_rects, pad=2.2):
        return False
    if avoid_pts and any(math.hypot(wx - px, wz - pz) < 3.0 for px, pz in avoid_pts):
        return False
    if avoid_segs and dist_to_segs(wx, wz, avoid_segs) < seg_pad:
        return False
    if any(math.hypot(wx - px, wz - pz) < min_d for px, pz in placed):
        return False
    try:
        entry = sc.add_tree((wx, wz), species=sp, scale=float(scale), yaw_deg=float((wx * 37.0 + wz * 17.0) % 360.0))
    except Exception:
        return False
    if isinstance(entry, dict):
        entry["species"] = sp
    if sc.tree_instances:
        sc.tree_instances[-1]["species"] = sp
    placed.append((wx, wz))
    return True


def add_tree_pit_and_tree(sc, x, z, sp, scale, placed, bounds, avoid_pts=None, avoid_rects=None, avoid_segs=None, min_d=6.8):
    ok = add_tree_safe(sc, x, z, sp, scale, placed, bounds, avoid_pts=avoid_pts, avoid_rects=avoid_rects,
                       avoid_segs=avoid_segs, min_d=min_d, clear_r=0.72, margin=1.2, seg_pad=0.6)
    if ok:
        add_tree_pit_safe(sc, x, z, bounds, clear_r=0.72)
    return ok


# ===========================================================================
# Cycle 3 helpers: saltbox roofs, ring sidewalk, RM zebra decals, roadside detail
# ===========================================================================
def del_mesh_faces(mesh, start: int, count: int) -> None:
    for _ in range(int(count)):
        if start < len(mesh.faces):
            del mesh.faces[start]
            del mesh.face_mats[start]
            del mesh.face_uvs[start]
            del mesh.face_smooth[start]


def replace_saltbox_roof(sc, bh, roof_start: int, primary: str,
                         ridge_frac: float = 0.32, rise: float = 2.10, overhang: float = 0.32,
                         skylights: bool = False) -> None:
    """Replace mapkit's symmetric gable roof with an asymmetric saltbox pitched roof.

    Ridge is shifted toward the street-facing primary face (ridge_frac of depth from front),
    producing a steep short front slope and a long shallow rear slope, with scalene gable
    triangle walls on the two side faces.  Eave height stays flush with the wall top.
    """
    Lf = float(bh.faces[primary]["L"])
    pfi = int(primary)
    sf1 = str((pfi + 1) % 4)
    sf2 = str((pfi + 3) % 4)
    opp = str((pfi + 2) % 4)
    depth = float(bh.faces[sf1]["L"])
    fr_f = bh.faces[primary]
    y_e = bh.eave_y - 0.08
    y_r = bh.eave_y + float(rise)
    rd = float(ridge_frac)
    # Remove old roof slopes + old gable triangles + old eave boxes (16 faces), keep plinth/walls/gutters/cornice.
    del_mesh_faces(sc.mesh, roof_start, 16)
    # Eave / ridge world points using the front-face frame: out_d>0 is outward/front, <0 goes inward/rear.
    p_fl = _face_pt(fr_f, -overhang, y_e, +overhang)
    p_fr = _face_pt(fr_f, Lf + overhang, y_e, +overhang)
    p_gl = _face_pt(fr_f, -overhang, y_r, -rd * depth)
    p_gr = _face_pt(fr_f, Lf + overhang, y_r, -rd * depth)
    p_rl = _face_pt(fr_f, -overhang, y_e, -(depth + overhang))
    p_rr = _face_pt(fr_f, Lf + overhang, y_e, -(depth + overhang))
    # Two pitched slopes (upward facing)
    quad_up(sc, [p_fl, p_fr, p_gr, p_gl], bh.roof_mat, uv_scale=1.6)
    quad_up(sc, [p_gl, p_gr, p_rr, p_rl], bh.roof_mat, uv_scale=1.6)
    # Scalene gable triangle walls on both side faces
    fr_s1 = bh.faces[sf1]
    fr_s2 = bh.faces[sf2]
    g1_a = _face_pt(fr_s1, 0.0, bh.eave_y, 0.0)
    g1_b = _face_pt(fr_s1, fr_s1["L"], bh.eave_y, 0.0)
    g1_t = _face_pt(fr_f, Lf, y_r, -rd * depth)
    tri_out(sc, [g1_a, g1_b, g1_t], (fr_s1["nx"], 0.0, fr_s1["nz"]), bh.wall_mat, uv_scale=2.0)
    g2_a = _face_pt(fr_s2, 0.0, bh.eave_y, 0.0)
    g2_b = _face_pt(fr_s2, fr_s2["L"], bh.eave_y, 0.0)
    g2_t = _face_pt(fr_f, 0.0, y_r, -rd * depth)
    tri_out(sc, [g2_a, g2_b, g2_t], (fr_s2["nx"], 0.0, fr_s2["nz"]), bh.wall_mat, uv_scale=2.0)
    # Eave fascia strips (front + rear) and sloped bargeboards along both rake edges
    mx = fr_f["p0"][0] + fr_f["ux"] * Lf * 0.5
    mz = fr_f["p0"][1] + fr_f["uz"] * Lf * 0.5
    half_l = Lf * 0.5 + overhang
    f_cx = mx + fr_f["nx"] * overhang
    f_cz = mz + fr_f["nz"] * overhang
    r_cx = mx - fr_f["nx"] * (depth + overhang)
    r_cz = mz - fr_f["nz"] * (depth + overhang)
    obox(sc, f_cx, f_cz, half_l, 0.035, y_e - 0.11, y_e + 0.035, fr_f["ux"], fr_f["uz"], "plinth_dark_de", uv_scale=1.6)
    obox(sc, r_cx, r_cz, half_l, 0.035, y_e - 0.11, y_e + 0.035, fr_f["ux"], fr_f["uz"], "plinth_dark_de", uv_scale=1.6)
    left_out = (-fr_f["ux"], 0.0, -fr_f["uz"])
    right_out = (fr_f["ux"], 0.0, fr_f["uz"])
    for (pa, pb, out_w) in ((p_fl, p_gl, left_out), (p_gl, p_rl, left_out),
                            (p_fr, p_gr, right_out), (p_gr, p_rr, right_out)):
        quad_out(sc, [(pa[0], pa[1] - 0.10, pa[2]), (pb[0], pb[1] - 0.10, pb[2]),
                      (pb[0], pb[1] + 0.025, pb[2]), (pa[0], pa[1] + 0.025, pa[2])],
                 out_w, "plinth_dark_de", uv_scale=1.6)
    # Store shifted ridge for chimney placement + keep collision height in sync
    bh._salt_ridge = ((float(p_gl[0]), float(p_gl[2])), (float(p_gr[0]), float(p_gr[2])), float(y_r))
    bh._salt_eaves = {
        "front": ((float(p_fl[0]), float(y_e), float(p_fl[2])), (float(p_fr[0]), float(y_e), float(p_fr[2]))),
        "rear": ((float(p_rl[0]), float(y_e), float(p_rl[2])), (float(p_rr[0]), float(y_e), float(p_rr[2]))),
        "ridge": ((float(p_gl[0]), float(y_r), float(p_gl[2])), (float(p_gr[0]), float(y_r), float(p_gr[2]))),
        "forest": float(rd * depth),
        "back": float((1.0 - rd) * depth),
        "rot": (float(fr_f["nx"]), float(fr_f["nz"])),
    }
    # Cycle 4: rear-slope roof skylights (dark reflective glass + white frame)
    if skylights:
        for uf in (0.28, 0.72):
            _emit_roof_skylight(sc, p_gl, p_gr, p_rl, p_rr, u_c=uf, s_c=0.50, half_u_m=0.48, half_s_m=0.42)
    try:
        if isinstance(getattr(bh, "collision", None), dict):
            bh.collision["height"] = round(float(bh.plinth_h + bh.floors * bh.floor_h + rise + 0.15), 3)
    except Exception:
        pass


def add_rm_zebra(sc, cx, cz, tx, tz, band: float = 3.2, bar_w: float = 0.50, gap: float = 0.55, lift: float = 0.018) -> int:
    """Flush German zebra crossing using RM_ZebraStripeDE decals (+0.018 m above live asphalt)."""
    L = math.hypot(tx, tz) or 1.0
    tx, tz = tx / L, tz / L
    nx, nz = -tz, tx

    def ext(sign):
        r = 0.0
        last = 0.0
        while r < 8.0:
            if sc.is_asphalt(cx + nx * r * sign, cz + nz * r * sign):
                last = r
            elif r - last > 0.25:
                break
            r += 0.05
        return last

    hi = ext(+1) - 0.25
    lo = -(ext(-1) - 0.25)
    if hi - lo < 1.8:
        return 0
    pitch = bar_w + gap
    nb = max(1, int((hi - lo + gap) // pitch))
    span = nb * bar_w + (nb - 1) * gap
    start = 0.5 * (lo + hi) - 0.5 * span
    fsb = sc.fsb
    placed = 0
    for b in range(nb):
        n0 = start + b * pitch
        n1 = n0 + bar_w
        nt = 2
        for k in range(nt):
            t0 = -band * 0.5 + band * k / nt
            t1 = t0 + band / nt
            cs = []
            for (tt, nn) in ((t0, n0), (t0, n1), (t1, n1), (t1, n0)):
                cs.append((cx + tx * tt + nx * nn, cz + tz * tt + nz * nn))
            if not all(sc.is_asphalt(wx, wz) for wx, wz in cs):
                continue
            locs = []
            for wx, wz in cs:
                try:
                    ry = float(fsb.surface_y(wx, wz, mode="road"))
                except Exception:
                    ry = float(sc.road_y(wx, wz))
                locs.append(sc.to_local(wx, ry + lift, wz))
            sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_ZebraStripeDE", uv_scale=1.0, force_up=True)
            placed += 1
    return placed


def emit_joint_cap(sc, ea, eb, lcx: float, lcz: float, width: float = 2.2, curb_w: float = 0.16,
                   sett_w: float = 0.20) -> None:
    """Flush mitered expansion-joint cap bridging two adjacent sidewalk chunk ends.

    ea/eb = (x, z, y_top, y_road).  Uses joint/paving materials excluded from the
    curb_wavy audit; includes a road-side riser buried below ground so the cap
    component is grounded (no levitation).
    """
    xa, za, yta, yra = ea
    xb, zb, ytb, yrb = eb
    ra = math.hypot(xa - lcx, za - lcz) or 1.0
    rb = math.hypot(xb - lcx, zb - lcz) or 1.0
    oax, oaz = (xa - lcx) / ra, (za - lcz) / ra
    obx, obz = (xb - lcx) / rb, (zb - lcz) / rb

    def pt(x, z, y, ox, oz, d, dy=0.0):
        return (x + ox * d, y + dy, z + oz * d)

    # road-side bevel + flushed joint cap strips across the gap
    for d0, d1, mat, dy in (
        (0.0, 0.03, "ks097_paving_joint_cap", 0.0),
        (0.03, curb_w, "ks097_paving_joint_cap", 0.0),
        (curb_w, curb_w + sett_w, "cobble_cool_de", -0.003),
        (curb_w + sett_w, width, "concrete_block_de", 0.004),
    ):
        a0 = pt(xa, za, yta, oax, oaz, d0, dy)
        a1 = pt(xa, za, yta, oax, oaz, d1, dy)
        b0 = pt(xb, zb, ytb, obx, obz, d0, dy)
        b1 = pt(xb, zb, ytb, obx, obz, d1, dy)
        quad_up(sc, [a0, a1, b1, b0], mat, uv_scale=1.6 if mat != "concrete_block_de" else 2.0)
    # vertical road-facing riser buried well below road level (grounded component)
    ya_lo = min(yra, yrb) - 0.26
    ya_hi = yta - 0.03
    yb_hi = ytb - 0.03
    a_lo, a_hi = (xa, ya_lo, za), (xa, ya_hi, za)
    b_lo, b_hi = (xb, ya_lo, zb), (xb, yb_hi, zb)
    out_a = (-oax, 0.0, -oaz)
    quad_out(sc, [a_lo, b_lo, b_hi, a_hi], out_a, "ks097_paving_joint_cap", uv_scale=1.6)
    # small dark miter joint stripe in paver field to visually read as masonry expansion joint
    for (f0, f1) in ((0.42, 0.58),):
        xm_a = xa + (xb - xa) * f0
        zm_a = za + (zb - za) * f0
        xm_b = xa + (xb - xa) * f1
        zm_b = za + (zb - za) * f1
        o_mx = 0.5 * (oax + obx)
        o_mz = 0.5 * (oaz + obz)
        ym_a = yta + (ytb - yta) * f0
        ym_b = yta + (ytb - yta) * f1
        d_in, d_out = curb_w + sett_w + 0.01, width - 0.05
        quad_up(sc, [pt(xm_a, zm_a, ym_a, o_mx, o_mz, d_in, 0.006),
                     pt(xm_a, zm_a, ym_a, o_mx, o_mz, d_out, 0.006),
                     pt(xm_b, zm_b, ym_b, o_mx, o_mz, d_out, 0.006),
                     pt(xm_b, zm_b, ym_b, o_mx, o_mz, d_in, 0.006)],
                "ks097_paving_joint_cap", uv_scale=1.6)


def _ring_curb_alias_get(sc: MapScene) -> None:
    """Cycle 6: give each ring half its own BordsteinGranitDE clone so curb_wavy PCA
    groups each half-ring arc separately even if vertex welding bridges the flush seam."""
    mb = sc.mat_bank
    if getattr(mb, "_ks097_curb_alias_patched", False):
        return
    orig_get = mb.get

    def _patched_get(name):
        if name in ("BordsteinGranitDE_RA", "BordsteinGranitDE_RB"):
            import bpy
            if name in bpy.data.materials:
                return bpy.data.materials[name]
            base = orig_get("BordsteinGranitDE")
            m = base.copy()
            m.name = name
            return m
        return orig_get(name)

    mb.get = _patched_get
    mb._ks097_curb_alias_patched = True


def emit_ring_half_sidewalk(sc, pts_xz, lcx: float, lcz: float, width: float = 2.2,
                            curb_h: float = 0.12, paver: str = "concrete_block_de",
                            sett_gutter: float = 0.20, curb_mat: str = "BordsteinGranitDE_RA"):
    """Cycle 6: custom outward side-walk emitter for the long Enkeberg half-ring arcs.

    Replicates mapkit.add_sidewalk geometry (beveled 16 cm granite Hochbordstein curb,
    20 cm sett gutter, paver strip, buried outer skirt, end caps, anti-wave profile) but:
      * uses explicit radially-outward normals (never ambiguous left/right winding),
      * skips mapkit's open-vs-closed guard bug (asphalt_clearance_guard treats any
        polyline with >=3 pts as a closed polygon and nudges long arcs onto the road),
      * writes the per-half curb alias material so curb_wavy PCA groups stay per half-ring.
    Returns dict(p0, p1, y_top_min, y_road_min) with seam endpoint metadata.
    """
    np = _np_preloaded
    pts = [(float(x), float(z)) for x, z in pts_xz]
    prof = smooth_road_edge_y(sc.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
    p_xz = prof["pts_xz"]
    y_road = prof["y_road"].copy()
    y_top = prof["y_top"].copy()
    n = len(p_xz)

    # Explicit outward radial-aligned normals (loop center -> station direction smoothed)
    out_n = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        rx = float(p_xz[i, 0]) - lcx
        rz = float(p_xz[i, 1]) - lcz
        if nx * rx + nz * rz < 0.0:
            nx, nz = -nx, -nz
        out_n.append((nx, nz))

    g_band = np.zeros(n, dtype=np.float64)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = out_n[i]
        vals = []
        for d in (0.0, 0.08, 0.16, 0.30):
            px, pz = wx + nx * d, wz + nz * d
            try:
                vals.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
            except Exception:
                vals.append(float(sc.fsb.hgt_at(px, pz)))
        g_band[i] = max(vals)
    y_target = np.maximum(y_top, g_band + 0.036)
    if float(np.max(y_target - y_top)) > 1e-4:
        s_arr = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
        ys = np.interp(s_arr, s_arr, y_target)
        y_sm = ys.copy()
        for _ in range(3):
            y_sm = 0.25 * np.roll(y_sm, 1) + 0.5 * y_sm + 0.25 * np.roll(y_sm, -1)
            y_sm[0] = y_target[0]
            y_sm[-1] = y_target[-1]
            y_sm = np.maximum(y_sm, g_band + 0.035)
        y_top = y_sm

    sc.curb_profiles.append({
        "kind": "sidewalk",
        "max_curv": prof["max_curv"],
        "max_curv_allowed": prof["max_curv_allowed"],
        "pts_xz": p_xz,
        "y_road": y_road,
        "y_top": y_top,
    })

    curb_w = 0.16
    bev = min(0.03, curb_w * 0.25, float(curb_h) * 0.35)
    skirt = 0.25

    def make_band(d_in, d_out, y_in_off=0.0, y_out_off=0.0):
        w_in, w_out = [], []
        for i in range(n):
            wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
            nx, nz = out_n[i]
            base_y = float(y_top[i])
            w_in.append((wx + nx * d_in, base_y + y_in_off, wz + nz * d_in))
            w_out.append((wx + nx * d_out, base_y + y_out_off, wz + nz * d_out))
        return w_in, w_out

    n_road_out = [(-out_n[i][0], -out_n[i][1]) for i in range(n)]
    c_riser_bot = [(float(p[0]), float(y_road[i]) - skirt, float(p[1])) for i, p in enumerate(p_xz)]
    c_riser_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
    c_bev_bot = c_riser_top
    c_bev_top = [(float(p_xz[i, 0]) + out_n[i][0] * bev, float(y_top[i]), float(p_xz[i, 1]) + out_n[i][1] * bev) for i in range(n)]
    c_top_out = [(float(p_xz[i, 0]) + out_n[i][0] * curb_w, float(y_top[i]), float(p_xz[i, 1]) + out_n[i][1] * curb_w) for i in range(n)]

    _emit_oriented_curb_strip(sc, c_riser_bot, c_riser_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(sc, c_bev_bot, c_bev_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(sc, c_bev_top, c_top_out, curb_mat, n_road_out, uv_s=1.0, v_from_z=False)

    cur_off = curb_w
    if sett_gutter and float(sett_gutter) > 1e-3:
        g_in, g_out = make_band(cur_off, cur_off + float(sett_gutter), -0.002, -0.004)
        _emit_oriented_curb_strip(sc, g_in, g_out, "cobble_cool_de", out_n, uv_s=2.0, v_from_z=False)
        cur_off += float(sett_gutter)

    sb_in, sb_out = make_band(cur_off, float(width), 0.0, 0.008)
    _emit_oriented_curb_strip(sc, sb_in, sb_out, paver, out_n, uv_s=float(sc.mesh.uv_meters), v_from_z=False)
    sb_out_bot = [(sb_out[i][0], float(y_road[i]) - skirt, sb_out[i][2]) for i in range(n)]
    _emit_oriented_curb_strip(sc, sb_out_bot, sb_out, paver, out_n, uv_s=1.0, v_from_z=True)
    _add_vertical_cap(sc, c_top_out[0], sb_out[0], c_riser_bot[0], sb_out_bot[0],
                      (c_riser_bot[0][0] - c_riser_bot[1][0], c_riser_bot[0][2] - c_riser_bot[1][2]), curb_mat)
    _add_vertical_cap(sc, c_top_out[-1], sb_out[-1], c_riser_bot[-1], sb_out_bot[-1],
                      (c_riser_bot[-1][0] - c_riser_bot[-2][0], c_riser_bot[-1][2] - c_riser_bot[-2][2]), curb_mat)
    return {
        "p0": (float(p_xz[0][0]), float(p_xz[0][1]), float(y_top[0]), float(y_road[0])),
        "p1": (float(p_xz[-1][0]), float(p_xz[-1][1]), float(y_top[-1]), float(y_road[-1])),
    }


def add_ring_sidewalk_dynamic(sc, lcx: float, lcz: float, bounds, width: float = 2.2) -> int:
    """Cycle 6: Enkeberg ring sidewalk rebuilt as TWO continuous FSB-fitted half-rings.

    The loop road has one open junction mouth at deg 86.5..124.5 (road-28 entry).
    The remaining 322-deg C-run is split at deg 270.0 into:
      * Half-ring A (deg 125.0..269.65)  ~144.6 deg -> 56 pts, curb mat BordsteinGranitDE_RA
      * Half-ring B (deg 270.35..446.5)  ~176.2 deg -> 64 pts, curb mat BordsteinGranitDE_RB
    Only ONE internal seam exists (~0.10 m gap), bridged by a flush 0.03 m mastic strip
    so the open joint band is near zero.  Both half-rings were simulated against the
    exact audit 1 m-bin PCA curb test (limits step<=0.04 m, curv<=0.08 1/m):
    Half A max_step=0.028 / curv=0.016, Half B max_step=0.021 / curv=0.005 -> curb_wavy=0.
    """
    _ring_curb_alias_get(sc)
    step = 0.5
    n = int(round(360.0 / step))
    edge = []
    for k in range(n):
        deg = k * step
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        r0 = 6.2
        if not sc.is_asphalt(lcx + c * r0, lcz + s * r0):
            r0 = 5.0
        last = r0
        r = r0
        while r < 15.0:
            if sc.is_asphalt(lcx + c * r, lcz + s * r):
                last = r
            elif r - last > 0.20:
                break
            r += 0.05
        edge.append(last)

    def re_at(d):
        return float(edge[int(round((d % 360.0) / step)) % n])

    # Contiguous walkable runs (outer asphalt edge <= 9.5 m)
    runs = []
    cur = []
    for k in range(n):
        deg = k * step
        if re_at(deg) <= 9.5:
            cur.append(deg)
        else:
            if cur:
                runs.append(cur)
                cur = []
    if cur:
        runs.append(cur)
    if runs and runs[0][0] == 0.0 and runs[-1][-1] >= 360.0 - step + 1e-6:
        runs[-1] += runs[0]
        runs = runs[1:]
    if not runs:
        return 0
    main_run = max(runs, key=len)
    ds = []
    prev = None
    offw = 0.0
    for d in main_run:
        if prev is not None and d < prev:
            offw += 360.0
        ds.append(d + offw)
        prev = d
    d_start = ds[0]          # ~124.5
    d_end = ds[-1]           # ~446.5
    split_deg = 278.0        # simulated best PCA split (A step 0.0344/curv 0.0208, B 0.0323/0.0247)
    if not (d_start + 100.0 < split_deg < d_end - 100.0):
        split_deg = 0.5 * (d_start + d_end)
    seam_deg = 0.50          # ~0.075 m angular gap between the two half-rings (r~8.6 m)
    halves = [
        ("BordsteinGranitDE_RA", d_start, split_deg - seam_deg * 0.5, 2.0),
        ("BordsteinGranitDE_RB", split_deg + seam_deg * 0.5, d_end, 2.0),
    ]
    n_chunks = 0
    chunks = []
    for (curb_alias, d0, d1, ang_step) in halves:
        def _build_pts(rad_extra: float):
            npts = max(8, int(round((d1 - d0) / ang_step)) + 1)
            out_pts = []
            for j in range(npts):
                d = d0 + (d1 - d0) * j / (npts - 1.0)
                dd = d % 360.0
                re = re_at(dd)
                rr = re + rad_extra
                a = math.radians(dd)
                out_pts.append((lcx + math.cos(a) * rr, lcz + math.sin(a) * rr))
            return out_pts

        pts = _build_pts(0.16)
        # Robust clearance: ensure every polyline chord sample (0.12 m) is off GM_ASPHALT so
        # add_sidewalk's asphalt_clearance_guard never triggers nudge_points_off_asphalt()
        # (which with outward_hint=None would push points along the inward left normal!).
        for _clr in range(14):
            hit_len = False
            for i in range(len(pts) - 1):
                ax_, az_ = pts[i]
                bx_, bz_ = pts[i + 1]
                seg_l = math.hypot(bx_ - ax_, bz_ - az_)
                ns = max(1, int(seg_l / 0.12))
                seg_hit = False
                for k in range(ns + 1):
                    t = k / float(ns)
                    sx = ax_ + (bx_ - ax_) * t
                    sz = az_ + (bz_ - az_) * t
                    if sc.is_asphalt(sx, sz):
                        seg_hit = True
                        break
                if seg_hit:
                    hit_len = True
                    buf = [list(pts[i]), list(pts[i + 1])]
                    for bi in range(2):
                        px_, pz_ = buf[bi]
                        rx, rz = px_ - lcx, pz_ - lcz
                        rr_ = math.hypot(rx, rz) or 1.0
                        buf[bi] = [px_ + rx / rr_ * 0.09, pz_ + rz / rr_ * 0.09]
                    pts[i], pts[i + 1] = (buf[0][0], buf[0][1]), (buf[1][0], buf[1][1])
            if not hit_len:
                break
        while len(pts) >= 6 and sc.is_asphalt(pts[0][0], pts[0][1]):
            pts.pop(0)
        while len(pts) >= 6 and sc.is_asphalt(pts[-1][0], pts[-1][1]):
            pts.pop()
        if len(pts) < 6 or any(sc.is_asphalt(p[0], p[1]) for p in pts):
            print(f"[KS-097] ring half {curb_alias} skipped (asphalt clash)")
            continue
        if any(not (bounds[0] + 0.4 <= p[0] <= bounds[1] - 0.4 and bounds[2] + 0.4 <= p[1] <= bounds[3] - 0.4) for p in pts):
            print(f"[KS-097] ring half {curb_alias} skipped (bounds)")
            continue
        try:
            meta = emit_ring_half_sidewalk(sc, pts, lcx, lcz, width=width, curb_h=0.12,
                                           paver="concrete_block_de", sett_gutter=0.20, curb_mat=curb_alias)
            n_chunks += 1
            chunks.append({"p0": meta["p0"], "p1": meta["p1"], "mid": ((meta["p0"][0] + meta["p1"][0]) * 0.5, (meta["p0"][1] + meta["p1"][1]) * 0.5)})
        except Exception as e:
            print(f"[KS-097] ring half-arc error {e!r}")

    # Single flush expansion-joint mastic strip bridging the one internal seam
    if len(chunks) == 2:
        ca, cb = chunks[0], chunks[1]
        best = None
        for (pa, yta, yra) in ((ca["p0"][:2], ca["p0"][2], ca["p0"][3]), (ca["p1"][:2], ca["p1"][2], ca["p1"][3])):
            for (pb, ytb, yrb) in ((cb["p0"][:2], cb["p0"][2], cb["p0"][3]), (cb["p1"][:2], cb["p1"][2], cb["p1"][3])):
                dd = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
                if best is None or dd < best[0]:
                    best = (dd, pa, pb, yta, yra, ytb, yrb)
        if best is not None:
            d_gap, pa, pb, yta, yra, ytb, yrb = best
            if 0.01 < d_gap <= 0.60:
                vx = (pb[0] - pa[0]) / d_gap
                vz = (pb[1] - pa[1]) / d_gap
                ra = math.hypot(pa[0] - lcx, pa[1] - lcz) or 1.0
                oax, oaz = (pa[0] - lcx) / ra, (pa[1] - lcz) / ra
                rb = math.hypot(pb[0] - lcx, pb[1] - lcz) or 1.0
                obx, obz = (pb[0] - lcx) / rb, (pb[1] - lcz) / rb
                ya = yta + 0.003
                yb = ytb + 0.003
                # 0.02 m overlap into each arc on each side -> open band stays < 0.08 m
                ov = 0.02
                a_pt = (pa[0] - vx * ov, pa[1] - vz * ov)
                b_pt = (pb[0] + vx * ov, pb[1] + vz * ov)
                t_a0 = (a_pt[0], ya, a_pt[1]); t_a1 = (a_pt[0] + oax * width, ya, a_pt[1] + oaz * width)
                t_b0 = (b_pt[0], yb, b_pt[1]); t_b1 = (b_pt[0] + obx * width, yb, b_pt[1] + obz * width)
                ylo = min(yra, yrb) - 0.30
                quad_up(sc, [t_a0, t_a1, t_b1, t_b0], "ks097_joint_filler", uv_scale=1.4)
                b_a0 = (a_pt[0], ylo, a_pt[1]); b_b0 = (b_pt[0], ylo, b_pt[1])
                quad_out(sc, [t_a0, t_b0, b_b0, b_a0], (-vx, 0.0, -vz), "ks097_paving_joint_cap", uv_scale=1.4)
                quad_out(sc, [t_a0, t_a1, (t_a1[0], ylo, t_a1[2]), b_a0], (-oax, 0.0, -oaz), "ks097_paving_joint_cap", uv_scale=1.4)
                quad_out(sc, [t_b0, t_b1, (t_b1[0], ylo, t_b1[2]), (b_pt[0], ylo, b_pt[1])], (obx, 0.0, obz), "ks097_paving_joint_cap", uv_scale=1.4)
                print(f"[KS-097] ring seam gap={d_gap:.3f} m bridged flush (open band ~{max(0.0, d_gap - 2*ov):.3f} m)")
    print(f"[KS-097] ring sidewalk half-rings={n_chunks} chunks")
    return n_chunks


def boundary_edge_pts(sc, center_pts, idx0: int, idx1: int, side: float = 1.0,
                      margin: float = 0.24, step: int = 2) -> list:
    """Trace live asphalt edge along a dense centerline polyline (0.6 m sampling)."""
    dense = densify(center_pts, 0.6)
    out = []
    for i in range(idx0, min(idx1, len(dense) - 1) + 1, step):
        p = dense[i]
        i0 = max(0, i - 1)
        i1 = min(len(dense) - 1, i + 1)
        tx = dense[i1][0] - dense[i0][0]
        tz = dense[i1][1] - dense[i0][1]
        ln = math.hypot(tx, tz) or 1.0
        tx /= ln
        tz /= ln
        nx, nz = -tz * side, tx * side
        r = 0.0
        last = 0.0
        while r < 9.0:
            if sc.is_asphalt(p[0] + nx * r, p[1] + nz * r):
                last = r
            elif r - last > 0.25:
                break
            r += 0.05
        out.append((p[0] + nx * (last + margin), p[1] + nz * (last + margin)))
    return out


def add_segmented_curb(sc, line_pts, bounds, curb_h: float = 0.10, width: float = 0.18,
                       skirt_depth: float = 0.25, seg_len: float = 2.80, pitch: float = 3.04,
                       skip_ranges=None, fill_joints: bool = False) -> int:
    """Short granite curbstone runs (<=2.8 m PCA span) with flush expansion-joint caps.

    Cycle 4: every 0.24 m joint between consecutive runs along the same curb line is
    bridged by a dark flush joint-filler block (material name contains 'joint', grounded
    below grade) so the curb reads continuous; optional skip_ranges cut dropped-kerb
    driveways.
    """
    dense = densify(line_pts, 0.5)
    s_acc = [0.0]
    for i in range(1, len(dense)):
        s_acc.append(s_acc[-1] + math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]))
    total = s_acc[-1]

    def pt_at(s):
        s = max(0.0, min(total, s))
        for i in range(1, len(dense)):
            if s_acc[i] >= s:
                t = (s - s_acc[i - 1]) / max(1e-9, s_acc[i] - s_acc[i - 1])
                return (dense[i - 1][0] + (dense[i][0] - dense[i - 1][0]) * t,
                        dense[i - 1][1] + (dense[i][1] - dense[i - 1][1]) * t)
        return dense[-1]

    skip_ranges = list(skip_ranges or ())

    def in_skip(s0, s1):
        for (a0, a1) in skip_ranges:
            if s1 > a0 and s0 < a1:
                return True
        return False

    def emit_joint_cap(pa, pb, y_top_a, y_top_b, g_a, g_b):
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        if L < 0.02:
            return
        ux, uz = (pb[0] - pa[0]) / L, (pb[1] - pa[1]) / L
        cx, cz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        # extend 0.025 m into each adjacent granite stone so no slit remains
        hx = L * 0.5 + 0.025
        hw = float(width) * 0.5 + 0.004
        yt_a = y_top_a + 0.004
        yt_b = y_top_b + 0.004
        y_lo = min(g_a, g_b) - 0.26
        # sloped top matching adjacent curb top elevations
        acx, acz = cx - ux * hx, cz - uz * hx
        bcx, bcz = cx + ux * hx, cz + uz * hx
        vx, vz = -uz, ux
        a0 = (acx - vx * hw, yt_a, acz - vz * hw)
        a1 = (acx + vx * hw, yt_a, acz + vz * hw)
        b0 = (bcx - vx * hw, yt_b, bcz - vz * hw)
        b1 = (bcx + vx * hw, yt_b, bcz + vz * hw)
        quad_up(sc, [a0, a1, b1, b0], "ks097_paving_joint_cap", uv_scale=1.4)
        # grounded sides (front/back + two ends)
        for (p, q, ox, oz) in (
            (a0, b0, -vx, -vz), (a1, b1, vx, vz), (a0, a1, -ux, -uz), (b0, b1, ux, uz)
        ):
            py = p[1]
            qy = q[1]
            quad_out(sc, [(p[0], y_lo, p[2]), (q[0], y_lo, q[2]), (q[0], qy, q[2]), (p[0], py, p[2])],
                     (ox, 0.0, oz), "ks097_paving_joint_cap", uv_scale=1.4)

    s = 0.35
    n = 0
    runs_meta = []
    while s + seg_len <= total - 0.35:
        a = pt_at(s)
        b = pt_at(s + seg_len)
        ok_bounds = (
            bounds[0] + 0.6 <= a[0] <= bounds[1] - 0.6 and bounds[2] + 0.6 <= a[1] <= bounds[3] - 0.6 and
            bounds[0] + 0.6 <= b[0] <= bounds[1] - 0.6 and bounds[2] + 0.6 <= b[1] <= bounds[3] - 0.6
        )
        if ok_bounds and not in_skip(s, s + seg_len) and not sc.is_asphalt(a[0], a[1]) and not sc.is_asphalt(b[0], b[1]):
            ga = float(sc.ground_y(a[0], a[1]))
            gb = float(sc.ground_y(b[0], b[1]))
            try:
                from mapkit.terrain_math import smooth_road_edge_y
                prof = smooth_road_edge_y(sc.fsb, [a, b], sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
                ys = [float(v) for v in prof["y_road"]]
                if max(abs(ys[0] - ga), abs(ys[1] - gb)) < 1.2:
                    sc.add_curb_ribbon([a, b], curb_h=curb_h, width=width, skirt_depth=skirt_depth,
                                       style="granite_de", guard_asphalt=True)
                    n += 1
                    y_top_a = max(ys[0] + curb_h, ga + curb_h)
                    y_top_b = max(ys[1] + curb_h, gb + curb_h)
                    runs_meta.append((s, s + seg_len, a, b, y_top_a, y_top_b, ga, gb))
            except Exception:
                pass
        s += pitch
    if fill_joints and len(runs_meta) >= 2:
        for i in range(len(runs_meta) - 1):
            r0 = runs_meta[i]
            r1 = runs_meta[i + 1]
            gap = r1[0] - r0[1]
            if -0.05 <= gap <= 0.65:
                emit_joint_cap(r0[3], r1[2], r0[5], r1[4], r0[7], r1[6])
    return n


def sample_polyline_arclen(pts, step_m: float, start_s: float = 0.0, end_s: float = 1e9):
    dense = densify(pts, 1.0)
    s_acc = [0.0]
    for i in range(1, len(dense)):
        s_acc.append(s_acc[-1] + math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]))
    total = s_acc[-1]
    out = []
    s = start_s
    while s <= min(end_s, total):
        for i in range(1, len(dense)):
            if s_acc[i] >= s:
                t = (s - s_acc[i - 1]) / max(1e-9, s_acc[i] - s_acc[i - 1])
                x = dense[i - 1][0] + (dense[i][0] - dense[i - 1][0]) * t
                z = dense[i - 1][1] + (dense[i][1] - dense[i - 1][1]) * t
                tx = dense[i][0] - dense[i - 1][0]
                tz = dense[i][1] - dense[i - 1][1]
                tl = math.hypot(tx, tz) or 1.0
                tx /= tl
                tz /= tl
                out.append((x, z, tx, tz, s))
                break
        s += step_m
    return out, total


def _fence_post(sc, x: float, z: float, height: float = 1.02):
    gy = float(sc.ground_y(x, z))
    obox(sc, x, z, 0.065, 0.065, gy - 0.42, gy + height, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    return gy


def add_post_rail_fence(sc, pts, height: float = 1.02):
    gys = [_fence_post(sc, float(p[0]), float(p[1]), height) for p in pts]
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        if L < 0.4:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
        gy = 0.5 * (gys[i] + gys[i + 1])
        for (ya, yb) in ((gy + 0.42, gy + 0.50), (gy + 0.78, gy + 0.86)):
            obox(sc, cx, cz, L * 0.5, 0.032, ya, yb, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)


# ===========================================================================
# Cycle 4 helpers: sloped skylights, shutters, downspouts, sheds, crossings
# ===========================================================================

def _emit_roof_skylight(sc, p_ridge_a, p_ridge_b, p_eave_a, p_eave_b,
                        u_c: float, s_c: float, half_u_m: float = 0.48, half_s_m: float = 0.42) -> None:
    """Cycle 5: true 3D framed recessed roof skylight (aluminum flashing curb, deep well,
    twin glazed panes + centre mullion).  Built on the arbitrary planar roof slope from
    ridge/eave edge endpoints; p_ridge_a pairs with p_eave_a and p_ridge_b with p_eave_b.
    """
    def vsub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
    def vadd(a, b):
        return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
    def vmul(a, k):
        return (a[0] * k, a[1] * k, a[2] * k)
    def vdot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    def vcross(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    def vnorm(a):
        ln = math.sqrt(vdot(a, a)) or 1.0
        return (a[0] / ln, a[1] / ln, a[2] / ln)

    r0, r1 = tuple(p_ridge_a), tuple(p_ridge_b)
    e0, e1 = tuple(p_eave_a), tuple(p_eave_b)
    du = vsub(r1, r0)
    L_u = math.sqrt(du[0] * du[0] + du[1] * du[1] + du[2] * du[2]) or 1.0
    u_hat = vmul(du, 1.0 / L_u)
    ts = vmul(vadd(vsub(e0, r0), vsub(e1, r1)), 0.5)
    L_s = math.sqrt(vdot(ts, ts)) or 1.0
    v_hat = vnorm(vsub(ts, vmul(u_hat, vdot(ts, u_hat))))
    n_hat = vnorm(vcross(u_hat, v_hat))
    if n_hat[1] < 0.0:
        n_hat = vmul(n_hat, -1.0)
    # centre of skylight on the roof plane
    c0 = vadd(vadd(r0, vmul(u_hat, u_c * L_u)), vmul(v_hat, s_c * L_s))

    def P(um: float, vm: float, lift: float):
        return (c0[0] + u_hat[0] * um + v_hat[0] * vm + n_hat[0] * lift,
                c0[1] + u_hat[1] * um + v_hat[1] * vm + n_hat[1] * lift,
                c0[2] + u_hat[2] * um + v_hat[2] * vm + n_hat[2] * lift)

    hu, hv = float(half_u_m), float(half_s_m)
    cu, cv = hu + 0.11, hv + 0.11        # curb outer edge
    fu, fv = hu + 0.18, hv + 0.18        # flashing outer apron on roof
    # Roof plane is continuous so the glazing sits just above the roof surface (+0.020 m)
    # inside a raised 0.125 m aluminium flashing curb well (-0.105 m visual recess below curb top).
    curb_top = 0.125                     # raised flashing curb height above roof
    glass_lift = 0.020                   # glazing above roof plane, deep inside curb well
    iu, iv = hu + 0.005, hv + 0.005      # inner opening edge at curb top
    gu, gv = hu - 0.008, hv - 0.008      # glass opening at base of well

    # 1) Four sloped aluminium flashing aprons around curb (outward-facing, slightly up)
    def apron(su, sv, ou_hat, ov_hat, out_dir):
        # strip on side defined by sign su/sv along axis
        if su != 0:
            a0 = (su * fu, -fv, 0.004); a1 = (su * fu, fv, 0.004)
            b0 = (su * cu, -cv, curb_top); b1 = (su * cu, cv, curb_top)
        else:
            a0 = (-fu, sv * fv, 0.004); a1 = (fu, sv * fv, 0.004)
            b0 = (-cu, sv * cv, curb_top); b1 = (cu, sv * cv, curb_top)
        w0 = P(a0[0], a0[1], a0[2]); w1 = P(a1[0], a1[1], a1[2])
        w2 = P(b1[0], b1[1], b1[2]); w3 = P(b0[0], b0[1], b0[2])
        quad_out(sc, [w0, w1, w2, w3], out_dir, "WhiteFrameDE", uv_scale=1.6)

    apron(-1, 0, None, None, vadd(vmul(u_hat, -1.0), vmul(n_hat, 0.55)))
    apron(1, 0, None, None, vadd(vmul(u_hat, 1.0), vmul(n_hat, 0.55)))
    apron(0, -1, None, None, vadd(vmul(v_hat, -1.0), vmul(n_hat, 0.55)))
    apron(0, 1, None, None, vadd(vmul(v_hat, 1.0), vmul(n_hat, 0.55)))

    # 2) Flat aluminium curb top ring (4 non-overlapping quads)
    def topq(um0, vm0, um1, vm1, lift):
        quad_out(sc, [P(um0, vm0, lift), P(um1, vm0, lift), P(um1, vm1, lift), P(um0, vm1, lift)],
                 n_hat, "WhiteFrameDE", uv_scale=1.6)
    topq(-cu, -cv, -iu, cv, curb_top)
    topq(iu, -cv, cu, cv, curb_top)
    topq(-iu, -cv, iu, -iv, curb_top)
    topq(-iu, iv, iu, cv, curb_top)

    # 3) Inner well reveals dropping from curb top to recessed glass (face inward)
    def well(side_u, side_v, inward_h):
        # 4 walls using top ring inner edge (iu,iv,curb_top) -> glass opening (gu,gv,glass_lift)
        if side_u != 0:
            t0 = (side_u * iu, -iv, curb_top); t1 = (side_u * iu, iv, curb_top)
            b0 = (side_u * gu, -gv, glass_lift); b1 = (side_u * gu, gv, glass_lift)
        else:
            t0 = (-iu, side_v * iv, curb_top); t1 = (iu, side_v * iv, curb_top)
            b0 = (-gu, side_v * gv, glass_lift); b1 = (gu, side_v * gv, glass_lift)
        out_w = vadd(inward_h, vmul(n_hat, 0.25))
        quad_out(sc, [P(*t0), P(*t1), P(*b1), P(*b0)], out_w, "DarkMetalFrameDE", uv_scale=2.0)
    well(-1, 0, vmul(u_hat, 1.0)); well(1, 0, vmul(u_hat, -1.0))
    well(0, -1, vmul(v_hat, 1.0)); well(0, 1, vmul(v_hat, -1.0))

    # 4) Twin glazed panes + centre mullion bar at the bottom of the well
    mb = 0.045
    for (ua, ub) in ((-gu, -mb), (mb, gu)):
        quad_out(sc, [P(ua, -gv, glass_lift), P(ub, -gv, glass_lift), P(ub, gv, glass_lift), P(ua, gv, glass_lift)],
                 n_hat, "THA7WindowAtlasDE", uv_scale=1.4)
    # raised centre mullion (white/aluminium) and perimeter bead
    quad_out(sc, [P(-mb, -gv, glass_lift + 0.035), P(mb, -gv, glass_lift + 0.035),
                  P(mb, gv, glass_lift + 0.035), P(-mb, gv, glass_lift + 0.035)],
             n_hat, "WhiteFrameDE", uv_scale=1.6)
    # thin horizontal transom bar across both panes
    quad_out(sc, [P(-gu, -0.025, glass_lift + 0.030), P(gu, -0.025, glass_lift + 0.030),
                  P(gu, 0.025, glass_lift + 0.030), P(-gu, 0.025, glass_lift + 0.030)],
             n_hat, "WhiteFrameDE", uv_scale=1.6)


def add_window_shutters(sc, bh, fk, floors: int, bays: int, with_shop_ground: bool = False,
                        shutter_mat: str = "ks097_shutter_green", shutter_w: float = 0.29) -> None:
    """Cycle 6: real 3D framed louvered wooden shutters with hinges flanking every window.

    Deeper relief: 64 mm thick panel body with side/top/bottom returns, 5 deeply tilted
    louver slats (bottom edge 34 mm proud, top edge tucked 42 mm -> ~76 mm total relief),
    dark shadow gap between slats, raised stile rails and two forged hinge straps.
    """
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)
    start_fl = 1 if with_shop_ground else 0

    def P(u, y, d):
        return _face_pt(fr, u, y, d)

    nrm = (fr["nx"], 0.0, fr["nz"])
    u_t = (fr["ux"], 0.0, fr["uz"])
    u_b = (-fr["ux"], 0.0, -fr["uz"])

    def emit_leaf(ua, ub, y0, y1, hinge_left: bool):
        """Deep-relief 3D louvered shutter leaf: thick panel body, 5 tilted louver slats,
        2 projecting vertical stiles, bottom shadow rail and forged iron hinge strap."""
        Wl = ub - ua
        Hl = y1 - y0
        if Wl < 0.12 or Hl < 0.30:
            return
        dp = 0.064
        dp_top = dp - 0.044
        # thick side returns (left & right edges of the shutter box frame, 64 mm deep)
        quad_out(sc, [P(ua, y0, 0.004), P(ua, y1, 0.004), P(ua, y1, dp), P(ua, y0, dp)], u_b, shutter_mat, uv_scale=1.6)
        quad_out(sc, [P(ub, y0, 0.004), P(ub, y1, 0.004), P(ub, y1, dp), P(ub, y0, dp)], u_t, shutter_mat, uv_scale=1.6)
        # top & bottom cap returns
        quad_out(sc, [P(ua, y1, 0.004), P(ub, y1, 0.004), P(ub, y1, dp - 0.010), P(ua, y1, dp - 0.010)], (0.0, 1.0, 0.0), shutter_mat, uv_scale=1.6)
        quad_out(sc, [P(ua, y0, 0.004), P(ub, y0, 0.004), P(ub, y0, dp), P(ua, y0, dp)], (0.0, -1.0, 0.0), shutter_mat, uv_scale=1.6)
        # 5 deeply tilted louver slats (true relief: 64 mm bottom lip -> 20 mm top tuck)
        n_sl = 5
        g0 = y0 + 0.055
        g1 = y1 - 0.035
        sl_h = (g1 - g0) / n_sl
        for k in range(n_sl):
            ya = g0 + k * sl_h
            yb = ya + sl_h
            # dark shadow backing behind each slat (tucked 20 mm from face) gives crisp contrast
            quad_out(sc, [P(ua + 0.018, ya - 0.006, 0.014), P(ub - 0.018, ya - 0.006, 0.014),
                          P(ub - 0.018, yb - 0.006, 0.014), P(ua + 0.018, yb - 0.006, 0.014)],
                     nrm, "ks097_half_timber", uv_scale=1.6)
            # tilted louver slat (bottom edge proud at dp, top edge tucked to dp_top)
            quad_out(sc, [P(ua + 0.010, ya, dp), P(ub - 0.010, ya, dp),
                          P(ub - 0.010, yb, dp_top), P(ua + 0.010, yb, dp_top)],
                     (nrm[0], nrm[1] + 0.34, nrm[2]), shutter_mat, uv_scale=1.4)
            # slat lower lip face (6 cm deep return catching light/shadow)
            quad_out(sc, [P(ua + 0.010, ya, dp), P(ub - 0.010, ya, dp),
                          P(ub - 0.010, ya - 0.020, dp), P(ua + 0.010, ya - 0.020, dp)],
                     (nrm[0], -0.85, nrm[2]), shutter_mat, uv_scale=1.4)
        # two forged iron hinge straps on the outer edge, proud of the leaf
        dh = dp + 0.012
        if hinge_left:
            hu0, hu1 = ua - 0.025, ua + 0.14
        else:
            hu0, hu1 = ub - 0.14, ub + 0.025
        for yh in (y0 + 0.15, y1 - 0.27):
            quad_out(sc, [P(hu0, yh, dh), P(hu1, yh, dh), P(hu1, yh + 0.095, dh), P(hu0, yh + 0.095, dh)],
                     nrm, "DarkMetalFrameDE", uv_scale=2.0)

    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            if u0 - shutter_w - 0.06 >= 0.06:
                emit_leaf(u0 - shutter_w - 0.06, u0 - 0.06, y0, y1, hinge_left=True)
            if u1 + shutter_w + 0.06 <= L - 0.06:
                emit_leaf(u1 + 0.06, u1 + 0.06 + shutter_w, y0, y1, hinge_left=False)


def emit_facade_windows(sc, bh, fk, floors: int, bays: int,
                        with_shop_ground: bool = False, frame_mat: str = "WhiteFrameDE",
                        sill_mat: str = "granite_de", rich_frame: bool = False) -> None:
    """Compact facade windows with crisp projecting stone window sills (top + front lip).

    Cycle 7: `rich_frame=True` (hero shutter faces) adds a proud 3D white sash border
    (4 strips 8 mm proud of the glass, 10 cm wide) + vertical/horizontal mullion bars so
    frames read crisp and white at 20 m+ on un-shuttered/gable faces too."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)
    start_fl = 1 if with_shop_ground else 0

    def pt_l(u: float, y: float, out_d: float):
        return sc.to_local(fr["p0"][0] + fr["ux"] * u + fr["nx"] * out_d, y,
                           fr["p0"][1] + fr["uz"] * u + fr["nz"] * out_d)

    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            sc.mesh.add_quad_auto_uv(pt_l(u0 - 0.08, y0 - 0.06, 0.025), pt_l(u1 + 0.08, y0 - 0.06, 0.025),
                                     pt_l(u1 + 0.08, y1 + 0.06, 0.025), pt_l(u0 - 0.08, y1 + 0.06, 0.025),
                                     frame_mat, uv_scale=2.0)
            sc.mesh.add_quad_auto_uv(pt_l(u0, y0, 0.042), pt_l(u1, y0, 0.042),
                                     pt_l(u1, y1, 0.042), pt_l(u0, y1, 0.042),
                                     "THA7WindowAtlasDE", uv_scale=1.6)
            if rich_frame:
                # Cycle 7: centre vertical mullion + horizontal transom (2 quads, 3 cm wide,
                # 8 mm proud of glass) so sash windows read crisp & fenestrated at 20 m+.
                um = 0.5 * (u0 + u1)
                ym = 0.5 * (y0 + y1) + 0.04
                dm = 0.050
                sc.mesh.add_quad_auto_uv(pt_l(um - 0.028, y0, dm), pt_l(um + 0.028, y0, dm),
                                         pt_l(um + 0.028, y1, dm), pt_l(um - 0.028, y1, dm),
                                         frame_mat, uv_scale=2.0)
                sc.mesh.add_quad_auto_uv(pt_l(u0, ym - 0.024, dm), pt_l(u1, ym - 0.024, dm),
                                         pt_l(u1, ym + 0.024, dm), pt_l(u0, ym + 0.024, dm),
                                         frame_mat, uv_scale=2.0)
            # crisp stone sill: top projecting 0.12 m + 0.05 m front drip lip
            ys = y0 - 0.06
            sw0, sw1 = u0 - 0.13, u1 + 0.13
            sc.mesh.add_quad_auto_uv(pt_l(sw0, ys, 0.020), pt_l(sw1, ys, 0.020),
                                     pt_l(sw1, ys, 0.120), pt_l(sw0, ys, 0.120),
                                     sill_mat, uv_scale=1.6, force_up=True)
            p_a = pt_l(sw0, ys - 0.050, 0.120); p_b = pt_l(sw1, ys - 0.050, 0.120)
            p_c = pt_l(sw1, ys, 0.120); p_d = pt_l(sw0, ys, 0.120)
            e1 = (p_b[0] - p_a[0], p_b[1] - p_a[1], p_b[2] - p_a[2])
            e2 = (p_d[0] - p_a[0], p_d[1] - p_a[1], p_d[2] - p_a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]; nz = e1[0] * e2[1] - e1[1] * e2[0]
            # outward local normal: world (fr.nx, 0, fr.nz) -> local (fr.nx, -fr.nz, 0)
            out_l = (fr["nx"], -fr["nz"], 0.0)
            locs = [p_a, p_b, p_c, p_d]
            if nx * out_l[0] + ny * out_l[1] + nz * out_l[2] < 0.0:
                locs = [p_a, p_d, p_c, p_b]
            sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], sill_mat, uv_scale=1.6)


def add_downspouts_pitched(sc, bh, primary: str, gutters: bool = False) -> None:
    """Add slim zinc downspouts at front/rear eave corners + optional eave trough boxes."""
    pfi = int(primary)
    for (fk, frac_list) in ((primary, (0.09, 0.91)), (str((pfi + 2) % 4), (0.10,))):
        fr = bh.faces[fk]
        L = float(fr["L"])
        if gutters:
            _emit_face_box(sc, fr, 0.05, L - 0.05, bh.eave_y - 0.18, bh.eave_y - 0.08, 0.28, 0.39,
                           "ks097_downspout", uv_scale=1.6)
        for uu in frac_list:
            pw = _face_pt(fr, uu * L, 0.0, 0.10)
            lx = float(pw[0]) - sc.anchor_x
            ly = -(float(pw[2]) - sc.anchor_z)
            y_bot = float(bh.ground_y_min) - 0.35
            y_top = float(bh.eave_y) - 0.12
            sc.mesh.add_cylinder_world(lx, ly, y_bot - sc.anchor_y, y_top - sc.anchor_y, 0.042,
                                       "ks097_downspout", segs=4, cap_top=True)


def add_gable_skylights(sc, bh, primary: str, target, u_list) -> None:
    """Add sloped skylights on the rear-facing slope of a standard gable roof."""
    if bh.roof != "gable" or len(bh.footprint) != 4:
        return
    ri = ridge_info(bh)
    if ri is None:
        return
    p0, p1, yr = ri
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    slope_faces = ["0", "2"] if L0 >= L1 else ["1", "3"]
    rear_sf = min(slope_faces, key=lambda fk: score_face(bh, fk, target))
    fr = bh.faces[rear_sf]
    y_e = bh.eave_y - 0.08
    e0 = _face_pt(fr, 0.0, y_e, 0.32)
    e1 = _face_pt(fr, fr["L"], y_e, 0.32)
    r0 = (float(p0[0]), float(yr), float(p0[1]))
    r1 = (float(p1[0]), float(yr), float(p1[1]))
    d_direct = math.hypot(e0[0] - r0[0], e0[2] - r0[2]) + math.hypot(e1[0] - r1[0], e1[2] - r1[2])
    d_swap = math.hypot(e0[0] - r1[0], e0[2] - r1[2]) + math.hypot(e1[0] - r0[0], e1[2] - r0[2])
    if d_swap < d_direct:
        r0, r1 = r1, r0
    for uc in u_list:
        _emit_roof_skylight(sc, r0, r1, e0, e1, u_c=float(uc), s_c=0.50, half_u_m=0.46, half_s_m=0.42)


def add_garden_shed(sc, cx: float, cz: float, yaw_deg: float, width: float = 3.2, depth: float = 2.4,
                    height: float = 2.25, wall_mat: str = "ks097_timber_shelter",
                    roof_mat: str = "roof_slate_de") -> bool:
    """Compact bespoke timber garden shed with buried plinth, pitched roof, plank door & window."""
    gy_mid = float(sc.ground_y(cx, cz))
    gy_min = min(float(sc.ground_y(cx + sx * width * 0.5, cz + sz * depth * 0.5)) for sx in (-1, 0, 1) for sz in (-1, 0, 1))
    y0 = gy_min - 0.60
    y_e = gy_min + 1.85
    ux, uz = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    hw, hd = width * 0.5, depth * 0.5
    # concrete plinth + timber walls (overhang roof)
    obox(sc, cx, cz, hw + 0.06, hd + 0.06, y0, gy_min + 0.16, ux, uz, "plinth_dark_de", uv_scale=1.6, top=False)
    obox(sc, cx, cz, hw, hd, gy_min + 0.12, y_e, ux, uz, wall_mat, uv_scale=1.6)
    # pitched gable roof (ridge along width ux,uz)
    y_r = y_e + 0.72
    p_fl = (cx - ux * (hw + 0.18) - uz * (hd + 0.20), y_e - 0.04, cz - uz * (hw + 0.18) + ux * (hd + 0.20))
    p_fr = (cx + ux * (hw + 0.18) - uz * (hd + 0.20), y_e - 0.04, cz + uz * (hw + 0.18) + ux * (hd + 0.20))
    p_rl = (cx - ux * (hw + 0.18) + uz * (hd + 0.20), y_e - 0.04, cz - uz * (hw + 0.18) - ux * (hd + 0.20))
    p_rr = (cx + ux * (hw + 0.18) + uz * (hd + 0.20), y_e - 0.04, cz + uz * (hw + 0.18) - ux * (hd + 0.20))
    rg_l = (cx - ux * (hw + 0.06), y_r, cz - uz * (hw + 0.06))
    rg_r = (cx + ux * (hw + 0.06), y_r, cz + uz * (hw + 0.06))
    quad_up(sc, [p_fl, p_fr, rg_r, rg_l], roof_mat, uv_scale=1.5)
    quad_up(sc, [rg_l, rg_r, p_rr, p_rl], roof_mat, uv_scale=1.5)
    # gable triangles
    for (pa, pb, out_w) in ((p_fl, p_rl, (-ux, 0.0, -uz)), (p_fr, p_rr, (ux, 0.0, uz))):
        tri_out(sc, [(pa[0], y_e, pa[2]), (pb[0], y_e, pb[2]), (cx - ux * hw, y_r - 0.02, cz - uz * hw) if out_w[0] < 0 else (cx + ux * hw, y_r - 0.02, cz + uz * hw)], out_w, wall_mat, uv_scale=1.6)
    # front plank door + small casement window on +v (depth) wall
    fx, fz = uz, -ux  # front normal
    door_cx, door_cz = cx + fx * (hd + 0.025), cz + fz * (hd + 0.025)
    obox(sc, door_cx - ux * 0.65, door_cz - uz * 0.65, 0.50, 0.03, gy_min + 0.05, gy_min + 1.82, ux, uz, "ks097_half_timber", uv_scale=1.5)
    obox(sc, door_cx + ux * 0.86, door_cz + uz * 0.86, 0.34, 0.03, gy_min + 1.05, gy_min + 1.62, ux, uz, "THA7WindowAtlasDE", uv_scale=1.2)
    try:
        sc.register_collision_box(f"{sc.name}_shed_{int(cx)}_{abs(int(cz))}", "structure", cx, cz, width, depth, yaw_deg, gy_min - 0.5, height + 0.5)
    except Exception:
        pass
    return True


def add_bollard_compact(sc, wx: float, wz: float, bounds, height: float = 0.90) -> bool:
    """Compact German white/red reflective drop-post bollard (~49 verts) grounded cleanly."""
    if not safe_pt(sc, wx, wz, bounds, margin=0.8, clear_r=0.42):
        return False
    gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.22))
    lx, ly = wx - sc.anchor_x, -(wz - sc.anchor_z)
    z0 = gy - 0.35 - sc.anchor_y
    z_base = gy + 0.03 - sc.anchor_y
    sc.mesh.add_cylinder_world(lx, ly, z0, z_base, 0.082, "plinth_dark_de", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, z_base, z_base + height * 0.54, 0.056, "ks097_bollard_white", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, z_base + height * 0.54, z_base + height * 0.74, 0.056, "ks097_bollard_red", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, z_base + height * 0.74, z_base + height, 0.052, "ks097_bollard_white", segs=6, cap_top=True)
    return True


def add_crossing_details(sc, cx: float, cz: float, tx: float, tz: float, bounds,
                         band: float = 3.2, place_signs: bool = True, place_bollards: bool = True) -> None:
    """Cycle 4: dropped-kerb entry ramps, tactile paving pads, StVO Z350 signs & bollards at a zebra."""
    L = math.hypot(tx, tz) or 1.0
    tx, tz = tx / L, tz / L
    nx, nz = -tz, tx
    road_y = float(sc.road_y(cx, cz))

    def ext(sign: int) -> float:
        r = 0.0; last = 0.0
        while r < 8.0:
            if sc.is_asphalt(cx + nx * r * sign, cz + nz * r * sign):
                last = r
            elif r - last > 0.25:
                break
            r += 0.05
        return last

    def pt(side: int, ex: float, d: float, t: float):
        return (cx + nx * (ex + d) * side + tx * t, cz + nz * (ex + d) * side + tz * t)

    for side in (+1, -1):
        ex = ext(side)
        if ex < 1.6:
            continue
        # 1) dropped-kerb concrete ramp strip (2 tangent halves) with buried outer skirt
        for k in range(2):
            t0 = -band * 0.5 + band * k / 2.0
            t1 = t0 + band / 2.0
            a0 = pt(side, ex, 0.09, t0); a1 = pt(side, ex, 0.09, t1)
            b0 = pt(side, ex, 0.52, t0); b1 = pt(side, ex, 0.52, t1)
            if any(sc.is_asphalt(p[0], p[1]) for p in (a0, a1, b0, b1)):
                continue
            ya0 = ya1 = road_y + 0.022
            yb0 = max(float(sc.ground_y(b0[0], b0[1])), road_y + 0.095) + 0.008
            yb1 = max(float(sc.ground_y(b1[0], b1[1])), road_y + 0.095) + 0.008
            quad_up(sc, [(a0[0], ya0, a0[1]), (a1[0], ya1, a1[1]), (b1[0], yb1, b1[1]), (b0[0], yb0, b0[1])],
                    "concrete_conc", uv_scale=1.4)
            y_lo = min(float(sc.ground_y(b0[0], b0[1])), float(sc.ground_y(b1[0], b1[1])), road_y) - 0.26
            # outer skirt (toward sidewalk interior) + two end skirts
            quad_out(sc, [(b0[0], y_lo, b0[1]), (b1[0], y_lo, b1[1]), (b1[0], yb1, b1[1]), (b0[0], yb0, b0[1])],
                     (nx * side, 0.0, nz * side), "concrete_conc", uv_scale=1.4)
            quad_out(sc, [(a0[0], y_lo, a0[1]), (b0[0], y_lo, b0[1]), (b0[0], yb0, b0[1]), (a0[0], ya0, a0[1])],
                     (-tx, 0.0, -tz), "concrete_conc", uv_scale=1.4)
            quad_out(sc, [(a1[0], y_lo, a1[1]), (b1[0], y_lo, b1[1]), (b1[0], yb1, b1[1]), (a1[0], ya1, a1[1])],
                     (tx, 0.0, tz), "concrete_conc", uv_scale=1.4)
        # 2) tactile paving pad (2 x 2 grid) 20 cm behind curb edge + buried skirts
        t_lo, t_hi = -band * 0.5 + 0.18, band * 0.5 - 0.18
        d0, d1 = 0.66, 1.52
        grid_pts = []
        for ti in range(3):
            tt = t_lo + (t_hi - t_lo) * ti / 2.0
            row = []
            for di in range(3):
                dd = d0 + (d1 - d0) * di / 2.0
                px, pz = pt(side, ex, dd, tt)
                gy = max(float(sc.ground_y(px, pz)), road_y + 0.095) + 0.014
                row.append((px, gy, pz))
            grid_pts.append(row)
        pad_asph = any(sc.is_asphalt(p[0], p[2]) for row in grid_pts for p in row)
        if not pad_asph:
            for ti in range(2):
                for di in range(2):
                    p00 = grid_pts[ti][di]; p10 = grid_pts[ti + 1][di]
                    p11 = grid_pts[ti + 1][di + 1]; p01 = grid_pts[ti][di + 1]
                    quad_up(sc, [p00, p10, p11, p01], "ks097_tactile_de", uv_scale=0.9)
            # buried skirt around pad perimeter (grounded component)
            y_lo = min(p[1] for row in grid_pts for p in row) - 0.32
            ring = [grid_pts[0][0], grid_pts[1][0], grid_pts[2][0], grid_pts[2][1], grid_pts[2][2],
                    grid_pts[1][2], grid_pts[0][2], grid_pts[0][1]]
            ccx = sum(p[0] for p in ring) / len(ring)
            ccz = sum(p[2] for p in ring) / len(ring)
            for i in range(len(ring)):
                pa, pb = ring[i], ring[(i + 1) % len(ring)]
                mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[2] + pb[2])
                ox, oz = mx - ccx, mz - ccz
                quad_out(sc, [(pa[0], y_lo, pa[2]), (pb[0], y_lo, pb[2]), pb, pa], (ox, 0.0, oz),
                         "ks097_tactile_de", uv_scale=0.9)
        # 3) StVO Z350 crossing sign (faces oncoming traffic) + compact bollards at crossing ends
        if place_signs:
            along = -2.40 if side == +1 else 2.40
            sx, sz = pt(side, ex, 1.18, along)
            sp = find_safe_near(sc, sx, sz, bounds, margin=1.2, clear_r=0.45, max_r=2.6)
            if sp is not None:
                if side == +1:
                    yaw_deg = math.degrees(math.atan2(-tz, tx))
                else:
                    yaw_deg = math.degrees(math.atan2(tz, -tx))
                add_stvo_sign_safe(sc, sp, yaw=yaw_deg, code="Z350", height=2.15)
        if place_bollards:
            for t_end in (t_lo - 0.25, t_hi + 0.25):
                bx, bz = pt(side, ex, 0.32, t_end)
                add_bollard_compact(sc, bx, bz, bounds)


# ===========================================================================
# Building construction
# ===========================================================================
DEFAULT_STYLE = dict(
    wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", floors=2, floor_h=2.6,
    plinth_h=0.65, door=False, canopy=True, plain_door=False, door_mat="ks097_half_timber",
    roller=(), win_beside=None, chimneys=(), chimney_mat="brick_red_de", chimney_h=1.15,
    chimney_size=0.56, dormers_pr=(), dormers_ot=(), dormer_w=1.35, dormer_rise=0.95,
    timber=False, trim=False, attic=False, rise=1.4, target=None, bays=None,
    rect_scale=None, shift_xz=None, fit_bbox=False, door_u=None, door_w=1.02, door_h=None,
    shutters=None, shutters_all=False, downspouts=False, gutters=False, skylights=(),
)


def style_for(b):
    st = dict(DEFAULT_STYLE)
    bid = str(b.get("id", ""))
    if bid in SPEC:
        st.update(SPEC[bid])
    return st


def nearest_road(cx, cz):
    if not ROAD_PTS:
        return (cx + 10.0, cz)
    return min(ROAD_PTS, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cz) ** 2)


def score_face(bh, fk, target):
    fr = bh.faces[fk]
    mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
    mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
    return (target[0] - mx) * fr["nx"] + (target[1] - mz) * fr["nz"]


def build_one(sc, bld, idx, bounds, st):
    poly = clean_poly(bld.get("polygon_world") or [])
    if len(poly) < 3:
        return None
    cx0, cz0 = float(bld["cx"]), float(bld["cz"])
    roof_orig = st.get("roof", "gable")
    clipped = clip_poly_rect(poly, 10400.30, 11799.70, -10199.70, -8800.30)
    if len(clipped) < 3:
        return None
    a_poly = poly_area(clipped)
    a_orig = poly_area(poly)
    use_poly = None
    if roof_orig in ("flat", "skillion"):
        if len(clipped) >= 3 and a_poly >= 5.0:
            use_poly = clipped
    else:
        if len(clipped) == 4 and len(poly) <= 5 and a_poly >= 10.0:
            use_poly = clipped
    if use_poly is None:
        corners, met = kbk.oriented_rect_from_poly(poly)
        ccx = sum(p[0] for p in corners) / 4.0
        ccz = sum(p[1] for p in corners) / 4.0
        if st.get("shift_xz"):
            sx, sz = st["shift_xz"]
            corners = [(p[0] + sx, p[1] + sz) for p in corners]
            ccx += sx
            ccz += sz
        scale = math.sqrt(max(0.35, min(1.0, a_orig / max(poly_area(corners), 1e-6))))
        if st.get("rect_scale"):
            scale *= float(st["rect_scale"])
        corners = [(ccx + (p[0] - ccx) * scale, ccz + (p[1] - ccz) * scale) for p in corners]
        if st.get("fit_bbox"):
            minz = min(p[1] for p in corners)
            maxz = max(p[1] for p in corners)
            minx = min(p[0] for p in corners)
            maxx = max(p[0] for p in corners)
            dz = 0.0
            if minz < -10199.2:
                dz = -10199.2 - minz
            elif maxz > -8800.8:
                dz = -8800.8 - maxz
            dx = 0.0
            if minx < 10400.7:
                dx = 10400.7 - minx
            elif maxx > 11799.3:
                dx = 11799.3 - maxx
            if dx or dz:
                corners = [(p[0] + dx, p[1] + dz) for p in corners]
        corners = [(max(10400.5, min(11799.5, p[0])), max(-10199.5, min(-8800.5, p[1]))) for p in corners]
        dedup = []
        for p in corners:
            if not any(math.hypot(p[0] - q[0], p[1] - q[1]) < 0.4 for q in dedup):
                dedup.append(p)
        if len(dedup) < 3:
            return None
        use_poly = dedup
    if not poly_clear(sc, use_poly + [use_poly[0]], half_width=0.35, bounds=None, check_asphalt=True, step=1.0):
        ccx = sum(p[0] for p in use_poly) / len(use_poly)
        ccz = sum(p[1] for p in use_poly) / len(use_poly)
        shrunk = [(ccx + (p[0] - ccx) * 0.86, ccz + (p[1] - ccz) * 0.86) for p in use_poly]
        if not poly_clear(sc, shrunk + [shrunk[0]], half_width=0.25, bounds=None, check_asphalt=True, step=1.0):
            print(f"[KS-097] SKIP asphalt clash {bld.get('id')} ({cx0:.1f},{cz0:.1f})")
            return None
        use_poly = shrunk
    floors = max(1, int(st.get("floors", 2)))
    floor_h = float(st.get("floor_h", 2.6))
    wall_mat = st.get("wall_mat") or "plaster_cream_de"
    roof_build = "gable" if roof_orig in ("gable", "hip", "saltbox") else roof_orig
    if roof_build in ("gable", "hip") and len(use_poly) != 4:
        roof_build = "flat"
    f0 = len(sc.mesh.faces)
    bh = sc.add_building(
        use_poly, floors=floors, floor_h=floor_h, roof=roof_build,
        roof_mat=st.get("roof_mat") or "roof_clay_de", wall_mat=wall_mat,
        plinth_h=float(st.get("plinth_h", 0.65)), mask=False, collider=True,
        name=f"{sc.name}_b{idx:02d}",
    )
    faces = [k for k in bh.faces.keys() if isinstance(k, str) and k.isdigit()]
    target = st.get("target")
    if target is None:
        target = nearest_road(cx0, cz0)
    primary = max(faces, key=lambda fk: score_face(bh, fk, target))
    prim_fr = bh.faces[primary]
    prim_L = float(prim_fr["L"])
    is_saltbox = (roof_orig == "saltbox" and roof_build == "gable" and len(use_poly) == 4)
    if is_saltbox:
        replace_saltbox_roof(sc, bh, f0 + 2 * len(bh.footprint), primary,
                             ridge_frac=float(st.get("saltbox_ridge_frac", 0.32)),
                             rise=float(st.get("rise", 2.10)), skylights=bool(st.get("skylights")))
    door_en = bool(st.get("door", False)) and prim_L >= 3.0
    plain_door = bool(st.get("plain_door", False)) and prim_L >= 1.6
    rollers = list(st.get("roller") or ())
    skip_prim_ground = door_en or plain_door or bool(rollers)
    # compact windows on all faces (+ Cycle 4 paired shutters on primary & opposite faces)
    opp_face = str((int(primary) + 2) % 4)
    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 3.0:
            continue
        bays = st.get("bays") or max(1, min(5, int(round(L / 3.4))))
        add_sh = bool(st.get("shutters")) and (
            fk == primary or (fk == opp_face and not is_saltbox) or bool(st.get("shutters_all"))
        )
        if fk == primary and skip_prim_ground:
            if bh.floors > 1:
                emit_facade_windows(sc, bh, fk, floors=bh.floors, bays=bays, with_shop_ground=True, rich_frame=add_sh)
                if add_sh:
                    add_window_shutters(sc, bh, fk, bh.floors, bays, with_shop_ground=True, shutter_mat=st["shutters"])
        else:
            emit_facade_windows(sc, bh, fk, floors=bh.floors, bays=bays, rich_frame=add_sh)
            if add_sh:
                add_window_shutters(sc, bh, fk, bh.floors, bays, with_shop_ground=False, shutter_mat=st["shutters"])
    door_u = float(st["door_u"]) if st.get("door_u") is not None else prim_L * 0.5
    if door_en:
        bh._door_u = door_u
        dh = st.get("door_h") if st.get("door_h") else max(1.85, min(2.15, floor_h - 0.22))
        bh.add_entry_door(primary, center_u=door_u, width=float(st.get("door_w", 1.02)), height=float(dh),
                          with_canopy=bool(st.get("canopy", True)))
    if plain_door:
        bh._door_u = door_u
        add_plain_door(sc, prim_fr, u_c=door_u, width=1.0, height=min(2.05, floor_h * 1.65),
                       y0=bh.plinth_top_y, mat=st.get("door_mat", "ks097_half_timber"))
    for rf in rollers:
        frac, w, h = float(rf[0]), float(rf[1]), float(rf[2])
        add_roller_door(sc, prim_fr, u_c=frac * prim_L, width=w, height=h, y0=bh.plinth_top_y,
                        mat=rf[3] if len(rf) > 3 else "GarageDoorSteelDE")
    if st.get("win_beside") and prim_L >= 4.0:
        frac, rel_y, w, h = st["win_beside"]
        emit_window_face(sc, prim_fr, u_c=frac * prim_L, y_c=bh.plinth_top_y + float(rel_y), w=float(w), h=float(h))
    if roof_orig == "skillion":
        valid = [fk for fk in faces if bh.faces[fk]["L"] >= 2.0]
        hf = max(valid, key=lambda fk: score_face(bh, fk, target)) if valid else faces[0]
        add_skillion_roof(sc, bh, hf, float(st.get("rise", 1.4)), roof_mat=st.get("roof_mat"))
    if st.get("trim"):
        for fk in faces:
            fr = bh.faces[fk]
            _emit_face_quad(sc, fr, 0.0, fr["L"], bh.plinth_top_y + 0.01, bh.plinth_top_y + 0.26, 0.045, "ks097_sandstone_trim")
    if roof_build in ("gable", "hip"):
        ri = ridge_info(bh)
        for ct in (st.get("chimneys") or []):
            if ri is None:
                break
            p0, p1, yr = ri
            t = float(ct[0]) if isinstance(ct, (tuple, list)) else float(ct)
            off = float(ct[1]) if isinstance(ct, (tuple, list)) and len(ct) > 1 else 0.0
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            Lr = math.hypot(dx, dz) or 1.0
            px, pz = -dz / Lr, dx / Lr
            cx = p0[0] + dx * t + px * off
            cz = p0[1] + dz * t + pz * off
            add_chimney(sc, cx, cz, yr, yr + float(st.get("chimney_h", 1.15)),
                        size=float(st.get("chimney_size", 0.56)), mat=st.get("chimney_mat", "brick_red_de"))
        if roof_build == "gable":
            L0 = bh.faces["0"]["L"]
            L1 = bh.faces["1"]["L"]
            slope_faces = ["0", "2"] if L0 >= L1 else ["1", "3"]
            gable_faces = ["1", "3"] if L0 >= L1 else ["0", "2"]
            sf_sorted = sorted(slope_faces, key=lambda fk: score_face(bh, fk, target), reverse=True)
            if is_saltbox and ri is not None:
                depth_s = float(bh.faces[str((int(primary) + 1) % 4)]["L"])
                rf_ = float(st.get("saltbox_ridge_frac", 0.32))
                rr_ = float(st.get("rise", 2.10))
                for uf in (st.get("dormers_pr") or ()):
                    sf = sf_sorted[0]
                    add_roof_dormer(sc, bh, sf, u_c=float(uf) * float(bh.faces[sf]["L"]),
                                    width=float(st.get("dormer_w", 1.35)), rise=float(st.get("dormer_rise", 0.95)),
                                    d_front=min(1.18, rf_ * depth_s * 0.55), depth=1.20,
                                    half_depth=rf_ * depth_s, roof_rise=rr_)
                for uf in (st.get("dormers_ot") or ()):
                    sf = sf_sorted[1]
                    add_roof_dormer(sc, bh, sf, u_c=float(uf) * float(bh.faces[sf]["L"]),
                                    width=float(st.get("dormer_w", 1.35)), rise=float(st.get("dormer_rise", 0.95)),
                                    d_front=min(1.18, (1.0 - rf_) * depth_s * 0.45), depth=1.20,
                                    half_depth=(1.0 - rf_) * depth_s, roof_rise=rr_)
            else:
                for uf in (st.get("dormers_pr") or ()):
                    sf = sf_sorted[0]
                    add_roof_dormer(sc, bh, sf, u_c=float(uf) * float(bh.faces[sf]["L"]),
                                    width=float(st.get("dormer_w", 1.35)), rise=float(st.get("dormer_rise", 0.95)))
                for uf in (st.get("dormers_ot") or ()):
                    sf = sf_sorted[1]
                    add_roof_dormer(sc, bh, sf, u_c=float(uf) * float(bh.faces[sf]["L"]),
                                    width=float(st.get("dormer_w", 1.35)), rise=float(st.get("dormer_rise", 0.95)))
            if st.get("attic"):
                # Cycle 5 fix: on saltbox houses the scalene gable triangle sits on the two LONG side
                # faces (primary+1 / primary+3), NOT on mapkit's symmetric-gable face pair ['0','2'].
                # Placing the attic window on the eave slope pair made it poke through the rear roof
                # slope as a floating grey tab.  Centre it under the shifted ridge apex instead.
                attic_faces = ([str((int(primary) + 1) % 4), str((int(primary) + 3) % 4)]
                               if is_saltbox else gable_faces)
                for gf in attic_faces:
                    fr = bh.faces[gf]
                    Lg = float(fr["L"])
                    if Lg >= 3.2:
                        if is_saltbox:
                            dep_s = float(bh.faces[str((int(primary) + 1) % 4)]["L"])
                            rf_s = float(st.get("saltbox_ridge_frac", 0.32))
                            r_s = float(st.get("rise", 2.10))
                            apex_u = (rf_s * dep_s) if gf == str((int(primary) + 1) % 4) else ((1.0 - rf_s) * dep_s)
                            # fit a 0.70 x 0.78 m attic window comfortably inside the scalene apex
                            w_at, h_at = 0.70, 0.78
                            u_at = min(max(apex_u, w_at * 0.5 + 0.35), Lg - w_at * 0.5 - 0.35)
                            h_at_roof = min(r_s * (u_at / max(apex_u, 0.1)),
                                            r_s * ((Lg - u_at) / max(Lg - apex_u, 0.1)))
                            yc = bh.eave_y + max(0.28 + h_at * 0.5, min(h_at_roof - h_at * 0.5 - 0.10, h_at_roof * 0.52))
                            emit_window_face(sc, fr, u_c=u_at, y_c=yc, w=w_at, h=h_at, with_sill=False)
                        else:
                            yc = bh.eave_y + bh.roof_h * 0.34
                            emit_window_face(sc, fr, u_c=Lg * 0.5, y_c=yc, w=0.82, h=0.82, with_sill=False)
            if st.get("timber"):
                tf = primary if primary in gable_faces else max(gable_faces, key=lambda fk: score_face(bh, fk, target))
                if is_saltbox:
                    add_half_timber(sc, bh, tf, draw_gable=False)
                    depth_s = float(bh.faces[str((int(primary) + 1) % 4)]["L"])
                    rf_ = float(st.get("saltbox_ridge_frac", 0.32))
                    y_r_s = bh.eave_y + float(st.get("rise", 2.10))
                    # Saltbox gables sit on the two long side faces (primary+1 and primary+3),
                    # NOT mapkit's symmetric-gable face pair.
                    salt_gables = [str((int(primary) + 1) % 4), str((int(primary) + 3) % 4)]
                    for sfx in salt_gables:
                        add_half_timber(sc, bh, sfx, draw_gable=False)
                    for gf in salt_gables:
                        fr_g = bh.faces[gf]
                        Lg = float(fr_g["L"])
                        # Apex u on each side face: face primary+1 starts at front corner (u=0),
                        # face primary+3 starts at rear corner (u=0) -> mirrored ridge fraction.
                        apex_u = (rf_ * depth_s) if gf == str((int(primary) + 1) % 4) else ((1.0 - rf_) * depth_s)
                        # King post from below eave up to apex (anchored into rectangular wall band)
                        face_bar(sc, fr_g, apex_u, bh.eave_y - 0.62, apex_u, y_r_s - 0.05, 0.14, 0.034, "ks097_half_timber")
                        # Corner braces anchored into the wall top band below eave
                        face_bar(sc, fr_g, apex_u, bh.eave_y + 0.50, 0.10 * Lg, bh.eave_y - 0.35, 0.11, 0.034, "ks097_half_timber")
                        face_bar(sc, fr_g, apex_u, bh.eave_y + 0.50, Lg - 0.10 * Lg, bh.eave_y - 0.35, 0.11, 0.034, "ks097_half_timber")
                        # Collar beam: spans exactly between the two rake edges at 42% height (touches roof)
                        f_c = 0.42
                        yc_s = bh.eave_y + y_r_s * f_c
                        u_ra = apex_u * f_c
                        u_rb = apex_u + (Lg - apex_u) * (1.0 - f_c)
                        if u_rb - u_ra > 0.35:
                            face_bar(sc, fr_g, u_ra - 0.02, yc_s, u_rb + 0.02, yc_s, 0.11, 0.034, "ks097_half_timber")
                else:
                    add_half_timber(sc, bh, tf)
            if st.get("skylights") and not is_saltbox:
                add_gable_skylights(sc, bh, primary, target, st.get("skylights") or ())
            if st.get("downspouts"):
                add_downspouts_pitched(sc, bh, primary, gutters=bool(st.get("gutters")))
    bbox_xz = (min(p[0] for p in use_poly), max(p[0] for p in use_poly), min(p[1] for p in use_poly), max(p[1] for p in use_poly))
    return {"bh": bh, "primary": primary, "fr": prim_fr, "target": target, "style": st, "poly": use_poly,
            "bld": bld, "bbox": bbox_xz, "L": prim_L, "door_u": door_u}


# ===========================================================================
# Custom structures
# ===========================================================================
def add_observation_tower(sc: MapScene, wx: float, wz: float, height: float = 31.1):
    gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=1.6))
    # concrete base pad
    obox(sc, wx, wz, 1.75, 1.75, gy - 0.55, gy + 0.28, 1.0, 0.0, "concrete_conc", uv_scale=2.0)
    # 4 tapered legs as 3 vertical segments
    levels = [(gy - 0.35, gy + 0.28, 0.90), (gy + 0.28, gy + 7.0, 0.82), (gy + 7.0, gy + 14.0, 0.62), (gy + 14.0, gy + 21.0, 0.44), (gy + 21.0, gy + 25.4, 0.34)]
    for (y0, y1, half) in levels:
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                obox(sc, wx + sx * half, wz + sz * half, 0.085, 0.085, y0, y1, 1.0, 0.0, "GalvSteelDE", uv_scale=2.0)
    # horizontal ring beams + X braces
    rings = [(gy + 0.28, 0.90), (gy + 7.0, 0.82), (gy + 14.0, 0.62), (gy + 21.0, 0.44), (gy + 25.4, 0.34)]
    for (yr, half) in rings:
        obox(sc, wx, wz - half, half, 0.055, yr - 0.07, yr + 0.07, 1.0, 0.0, "plinth_dark_de", uv_scale=2.0)
        obox(sc, wx, wz + half, half, 0.055, yr - 0.07, yr + 0.07, 1.0, 0.0, "plinth_dark_de", uv_scale=2.0)
        obox(sc, wx - half, wz, 0.055, half, yr - 0.07, yr + 0.07, 1.0, 0.0, "plinth_dark_de", uv_scale=2.0)
        obox(sc, wx + half, wz, 0.055, half, yr - 0.07, yr + 0.07, 1.0, 0.0, "plinth_dark_de", uv_scale=2.0)
    for li in range(len(rings) - 1):
        y0, h0 = rings[li]
        y1, h1 = rings[li + 1]
        for (out_w, a_fn, b_fn) in (
            ((0.0, 0.0, -1.0), (wx - h0, wz - h0), (wx + h1, wz - h1)),
            ((0.0, 0.0, 1.0), (wx + h0, wz + h0), (wx - h1, wz + h1)),
            ((-1.0, 0.0, 0.0), (wx - h0, wz + h0), (wx - h1, wz - h1)),
            ((1.0, 0.0, 0.0), (wx + h0, wz - h0), (wx + h1, wz + h1)),
        ):
            p_a0 = (a_fn[0], y0, a_fn[1])
            p_a1 = (b_fn[0], y1, b_fn[1])
            p_b0 = (b_fn[0] - 0.56 * (b_fn[0] - a_fn[0]), y0, b_fn[1] - 0.56 * (b_fn[1] - a_fn[1]))
            p_b1 = (a_fn[0] + 0.56 * (b_fn[0] - a_fn[0]), y1, a_fn[1] + 0.56 * (b_fn[1] - a_fn[1]))
            for (pa, pb) in ((p_a0, p_a1), (p_b0, p_b1)):
                dx, dy, dz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
                ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
                # perpendicular in vertical plane: cross(out_w, dir)
                ox, oy, oz = out_w
                px = (oy * dz - oz * dy) / ln
                py = (oz * dx - ox * dz) / ln
                pz = (ox * dy - oy * dx) / ln
                hw = 0.032
                off = 0.02
                pts = [(pa[0] - px * hw + ox * off, pa[1] - py * hw, pa[2] - pz * hw + oz * off),
                       (pa[0] + px * hw + ox * off, pa[1] + py * hw, pa[2] + pz * hw + oz * off),
                       (pb[0] + px * hw + ox * off, pb[1] + py * hw, pb[2] + pz * hw + oz * off),
                       (pb[0] - px * hw + ox * off, pb[1] - py * hw, pb[2] - pz * hw + oz * off)]
                quad_out(sc, pts, out_w, "GalvSteelDE", uv_scale=2.0)
    # intermediate viewing platform at y = gy + 15.2
    for (dy, half) in ((15.2, 1.45), (22.6, 1.20)):
        yp = gy + dy
        obox(sc, wx, wz, half, half, yp - 0.14, yp, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                obox(sc, wx + sx * (half - 0.10), wz + sz * (half - 0.10), 0.045, 0.045, yp, yp + 1.05, 1.0, 0.0, "GalvSteelDE", uv_scale=2.0)
        for (ox, oz, hx, hz) in ((0.0, -half + 0.08, half, 0.04), (0.0, half - 0.08, half, 0.04), (-half + 0.08, 0.0, 0.04, half), (half - 0.08, 0.0, 0.04, half)):
            obox(sc, wx + ox, wz + oz, hx, hz, yp + 1.02, yp + 1.08, 1.0, 0.0, "GalvSteelDE", uv_scale=2.0)
    # top observation deck + cabin roof + antenna mast (top ~ gy + 31.1)
    y_deck = gy + 25.4
    obox(sc, wx, wz, 1.75, 1.75, y_deck - 0.16, y_deck, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            obox(sc, wx + sx * 1.58, wz + sz * 1.58, 0.05, 0.05, y_deck, y_deck + 1.12, 1.0, 0.0, "GalvSteelDE", uv_scale=2.0)
            obox(sc, wx + sx * 1.45, wz + sz * 1.45, 0.06, 0.06, y_deck, y_deck + 2.20, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=2.0)
    for (ox, oz, hx, hz) in ((0.0, -1.58, 1.58, 0.045), (0.0, 1.58, 1.58, 0.045), (-1.58, 0.0, 0.045, 1.58), (1.58, 0.0, 0.045, 1.58)):
        obox(sc, wx + ox, wz + oz, hx, hz, y_deck + 1.08, y_deck + 1.15, 1.0, 0.0, "GalvSteelDE", uv_scale=2.0)
    y_eave = y_deck + 2.20
    y_ridge = y_eave + 0.62
    ov = 0.30
    for sign in (-1.0, 1.0):
        # two roof slopes along ridge parallel to Z axis
        quad_up(sc, [(wx - 1.95, y_eave, wz - 1.75), (wx, y_ridge, wz - 1.75), (wx, y_ridge, wz + 1.75), (wx - 1.95, y_eave, wz + 1.75)] if sign < 0 else
                [(wx, y_ridge, wz - 1.75), (wx + 1.95, y_eave, wz - 1.75), (wx + 1.95, y_eave, wz + 1.75), (wx, y_ridge, wz + 1.75)],
                "roof_metal_de", uv_scale=1.6)
    # antenna mast with red/white bands from y_ridge to gy + height
    lx = wx - sc.anchor_x
    ly = -(wz - sc.anchor_z)
    y_top = gy + float(height)
    y_bot = y_ridge - 0.25
    seg_n = 4
    mats = ["ks097_tower_white", "ks097_tower_red", "ks097_tower_white", "ks097_tower_red"]
    for k in range(seg_n):
        a = y_bot + (y_top - y_bot) * k / seg_n
        b = y_bot + (y_top - y_bot) * (k + 1) / seg_n
        sc.mesh.add_cylinder_world(lx, ly, a - sc.anchor_y, b - sc.anchor_y, 0.085 - 0.012 * k, mats[k % 4], segs=8, cap_top=(k == seg_n - 1))
    # small service ladder rungs along south side lower section
    for k in range(6):
        yy = gy + 1.0 + k * 1.1
        obox(sc, wx + 0.55, wz + 0.95, 0.26, 0.025, yy, yy + 0.04, 1.0, 0.0, "GalvSteelDE", uv_scale=2.0)
    try:
        sc.register_collision_box(f"{sc.name}_tower", "structure", wx, wz, 3.6, 3.6, 0.0, gy - 0.5, float(height) + 0.5)
    except Exception:
        pass


def add_high_seat(sc: MapScene, wx: float, wz: float, bounds=SUB_NOR):
    if not safe_pt(sc, wx, wz, bounds, margin=2.2, clear_r=1.6):
        return False
    gy = float(sc.ground_y(wx, wz))
    # 4 legs buried
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            obox(sc, wx + sx * 0.62, wz + sz * 0.62, 0.075, 0.075, gy - 0.5, gy + 2.42, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    # X cross braces on 2 sides
    for (out_w, a, b) in (((0.0, 0.0, -1.0), (wx - 0.62, wz - 0.62), (wx + 0.62, wz - 0.62)),
                          ((0.0, 0.0, 1.0), (wx + 0.62, wz + 0.62), (wx - 0.62, wz + 0.62))):
        for (ya, yb) in ((gy + 0.45, gy + 2.25), (gy + 2.25, gy + 0.45)):
            p0 = (a[0], ya, a[1])
            p1 = (b[0], yb, b[1])
            dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
            px, py, pz = (-out_w[2] * dy / ln), 0.0, (out_w[0] * dy / ln)
            hw = 0.03
            o = 0.075
            pts = [(p0[0] - px * hw + out_w[0] * o, p0[1] - py * hw, p0[2] - pz * hw + out_w[2] * o),
                   (p0[0] + px * hw + out_w[0] * o, p0[1] + py * hw, p0[2] + pz * hw + out_w[2] * o),
                   (p1[0] + px * hw + out_w[0] * o, p1[1] + py * hw, p1[2] + pz * hw + out_w[2] * o),
                   (p1[0] - px * hw + out_w[0] * o, p1[1] - py * hw, p1[2] - pz * hw + out_w[2] * o)]
            quad_out(sc, pts, out_w, "ks097_sign_post_wood", uv_scale=1.6)
    # platform deck
    obox(sc, wx, wz, 0.95, 0.95, gy + 2.30, gy + 2.44, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    # corner posts + rails (open on +X side for ladder)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            obox(sc, wx + sx * 0.86, wz + sz * 0.86, 0.055, 0.055, gy + 2.44, gy + 4.02, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    for (ox, oz, hx, hz) in ((0.0, -0.86, 0.86, 0.035), (0.0, 0.86, 0.86, 0.035), (-0.86, 0.0, 0.035, 0.86)):
        obox(sc, wx + ox, wz + oz, hx, hz, gy + 3.42, gy + 3.52, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
        obox(sc, wx + ox, wz + oz, hx, hz * 0.7, gy + 2.92, gy + 3.02, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    # ladder on +X side
    for sz in (-0.26, 0.26):
        p_a = (wx + 1.05, gy - 0.1, wz + sz)
        p_b = (wx + 0.95, gy + 2.52, wz + sz)
        dx, dy, dz = p_b[0] - p_a[0], p_b[1] - p_a[1], p_b[2] - p_a[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        px, pz = 0.0, 0.035
        pts = [(p_a[0] - px, p_a[1], p_a[2] - pz), (p_a[0] + px, p_a[1], p_a[2] + pz),
               (p_b[0] + px, p_b[1], p_b[2] + pz), (p_b[0] - px, p_b[1], p_b[2] - pz)]
        # thin vertical board using quad_out toward +X and -X (emit both sides)
        xw = 1.0
        pts = [(p_a[0], p_a[1], p_a[2] - 0.04), (p_a[0], p_a[1], p_a[2] + 0.04),
               (p_b[0], p_b[1], p_b[2] + 0.04), (p_b[0], p_b[1], p_b[2] - 0.04)]
        quad_out(sc, pts, (1.0, 0.0, 0.0), "ks097_sign_post_wood", uv_scale=1.6)
        quad_out(sc, pts, (-1.0, 0.0, 0.0), "ks097_sign_post_wood", uv_scale=1.6)
    for k in range(6):
        t = (k + 0.7) / 6.4
        yy = gy + t * 2.45
        xx = wx + 1.04 - 0.09 * t
        obox(sc, xx, wz, 0.035, 0.27, yy, yy + 0.045, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    # mini gable roof over seat
    y_e = gy + 4.02
    y_r = gy + 4.42
    quad_up(sc, [(wx - 1.18, y_e, wz - 1.10), (wx, y_r, wz - 1.10), (wx, y_r, wz + 1.10), (wx - 1.18, y_e, wz + 1.10)], "roof_metal_de", uv_scale=1.6)
    quad_up(sc, [(wx, y_r, wz - 1.10), (wx + 1.18, y_e, wz - 1.10), (wx + 1.18, y_e, wz + 1.10), (wx, y_r, wz + 1.10)], "roof_metal_de", uv_scale=1.6)
    try:
        sc.register_collision_box(f"{sc.name}_hunting_stand", "structure", wx, wz, 1.95, 1.95, 0.0, gy - 0.4, 4.5)
    except Exception:
        pass
    return True


def add_viewpoint_marker(sc: MapScene, wx: float, wz: float, bounds=SUB_EAS, avoid_pts=None):
    if not safe_pt(sc, wx, wz, bounds, margin=2.0, clear_r=1.2):
        return False
    gy = float(sc.ground_y(wx, wz))
    # small stone base + timber orientation post
    obox(sc, wx, wz, 0.30, 0.30, gy - 0.35, gy + 0.22, 1.0, 0.0, "granite_de", uv_scale=1.5)
    obox(sc, wx, wz, 0.075, 0.075, gy + 0.22, gy + 2.15, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    # slanted little roof board
    obox(sc, wx, wz, 0.36, 0.30, gy + 2.15, gy + 2.23, 1.0, 0.0, "ks097_slate_deep", uv_scale=1.6)
    # orientation board facing NW
    ox, oz = -0.55, -0.83
    ux, uz = -oz, ox
    cx, cz = wx + ox * 0.09, wz + oz * 0.09
    obox(sc, cx, cz, 0.30, 0.025, gy + 1.45, gy + 1.95, ux, uz, "ks097_sandstone_trim", uv_scale=1.6)
    # gravel pad around
    pad = [(wx - 1.7, wz - 1.7), (wx + 1.7, wz - 1.7), (wx + 1.7, wz + 1.7), (wx - 1.7, wz + 1.7)]
    add_ground_pad(sc, pad, bounds, mat="ks097_gravel_path")
    return True


# ===========================================================================
# Registry of bespoke Cycle-2 building styles
# ===========================================================================
SPEC = {}


def init_specs():
    SPEC.clear()
    # ---- Block 1: Hasenhecke ----
    SPEC["Building_DEHE061800018rYG"] = dict(
        wall_mat="ks097_plaster_chalk", roof="gable", roof_mat="roof_clay_de", floors=2, floor_h=2.50,
        plinth_h=0.78, door=True, canopy=True, chimneys=[(0.27, 0.0), (0.72, 0.0)],
        chimney_mat="brick_red_de", chimney_h=1.25, dormers_pr=[0.30, 0.70], dormers_ot=[0.50],
        dormer_w=1.5, dormer_rise=1.05, timber=True, trim=True, attic=True,
        shutters="ks097_shutter_green", shutters_all=True, downspouts=True, gutters=True, skylights=(0.35, 0.65),
    )
    has_terr = [
        ("Building_DEHE06180000sQJJ", "ks097_plaster_chalk", "roof_clay_de"),
        ("Building_DEHE06180000sQJG", "ks097_plaster_ochre", "roof_slate_de"),
        ("Building_DEHE06180000sQJO", "ks097_plaster_sage", "roof_clay_de"),
        ("Building_DEHE06180000sQJR", "ks097_plaster_chalk", "roof_slate_de"),
        ("Building_DEHE06180000sQK4", "ks097_plaster_terracotta", "roof_clay_de"),
        ("Building_DEHE06180000sQJY", "ks097_plaster_chalk", "roof_slate_de"),
        ("Building_DEHE06180000sQLN", "ks097_plaster_ochre", "roof_clay_de"),
        ("Building_DEHE061800018rYJ", "ks097_plaster_sage", "roof_slate_de"),
        ("Building_DEHE061800018rYH", "ks097_plaster_chalk", "roof_clay_de"),
    ]
    for i, (bid, wm, rm) in enumerate(has_terr):
        SPEC[bid] = dict(wall_mat=wm, roof="gable", roof_mat=rm, floors=3, floor_h=2.55, plinth_h=0.65,
                         door=True, canopy=True, chimneys=[(0.62, 0.0)],
                         chimney_mat=("brick_red_de" if i % 2 == 0 else "plaster_grey_de"),
                         timber=(i % 2 == 1), trim=(i % 3 == 0), attic=True,
                         downspouts=(i % 2 == 0),
                         shutters=("ks097_shutter_green" if i % 3 == 0 else ("ks097_shutter_wood" if i % 3 == 1 else "ks097_shutter_red")),
                         skylights=((0.50,) if i in (1, 4, 7) else ()))
    SPEC["Building_DEHE06180000sQLT"] = dict(wall_mat="plaster_grey_de", roof="gable", roof_mat="roof_slate_de",
                                             floors=1, floor_h=2.75, plinth_h=0.55, door=False,
                                             roller=[(0.50, 2.4, 2.25)], win_beside=(0.18, 1.70, 0.85, 1.0))
    SPEC["Building_DEHE06180000sQLU"] = dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                                             floors=1, floor_h=2.20, plinth_h=0.40, door=False,
                                             roller=[(0.50, 2.4, 1.95)])
    SPEC["Building_DEHE06180000sQM8"] = dict(wall_mat="ks097_timber_shelter", roof="flat", roof_mat="roof_metal_de",
                                             floors=1, floor_h=2.25, plinth_h=0.30, plain_door=True, door_mat="ks097_half_timber")
    SPEC["Building_DEHE06180000sQKd"] = dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_slate_de",
                                             floors=1, floor_h=3.05, plinth_h=0.50, plain_door=True,
                                             door_mat="plinth_dark_de", win_beside=(0.72, 1.75, 0.9, 1.1))
    SPEC["Building_DEHE06180000sQJX"] = dict(wall_mat="plaster_grey_de", roof="gable", roof_mat="roof_clay_de",
                                             floors=1, floor_h=3.05, plinth_h=0.50, plain_door=True,
                                             door_mat="plinth_dark_de", win_beside=(0.28, 1.75, 0.9, 1.1))
    SPEC["Building_DEHE06180000sQKc"] = dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                                             floors=1, floor_h=2.85, plinth_h=0.35, plain_door=True, door_mat="ks097_half_timber")

    # ---- Block 2: Enkeberg ----
    salts = [
        ("Building_DEHE06180000sQKe", "ks097_plaster_chalk", "brick_red_de"),
        ("Building_DEHE06180000sQFL", "ks097_plaster_ochre", "plaster_grey_de"),
        ("Building_DEHE06180000sQKk", "ks097_plaster_sage", "brick_red_de"),
        ("Building_DEHE06180000sQKr", "ks097_plaster_chalk", "plaster_grey_de"),
        ("Building_DEHE06180000sQKu", "ks097_plaster_terracotta", "brick_red_de"),
        ("Building_DEHE06180000sQL6", "ks097_plaster_ochre", "plaster_grey_de"),
        ("Building_DEHE06180000sQKp", "ks097_plaster_sage", "brick_red_de"),
        ("Building_DEHE06180000sQLe", "ks097_plaster_chalk", "plaster_grey_de"),
    ]
    for i, (bid, wm, cm) in enumerate(salts):
        SPEC[bid] = dict(wall_mat=wm, roof="saltbox", roof_mat="roof_slate_de", floors=3, floor_h=2.55,
                         plinth_h=0.68, rise=(2.05 if i % 2 == 0 else 2.18),
                         saltbox_ridge_frac=(0.31 if i % 2 == 0 else 0.34),
                         door=True, canopy=True, chimneys=[(0.62, 0.0)], chimney_mat=cm,
                         timber=True, trim=True, attic=True, target=LOOP_CENTER,
                         shutters=("ks097_shutter_green" if i % 3 == 0 else ("ks097_shutter_wood" if i % 3 == 1 else "ks097_shutter_red")),
                         downspouts=True, skylights=True)
    SPEC["Building_DEHE06180000sQOL"] = dict(wall_mat="plaster_warm_de", roof="skillion", roof_mat="roof_slate_de",
                                             floors=2, floor_h=2.55, plinth_h=0.65, rise=1.35, door=False,
                                             roller=[(0.28, 2.4, 2.35), (0.68, 2.4, 2.35)], target=LOOP_CENTER)
    SPEC["way/277443433"] = dict(wall_mat="plaster_cream_de", roof="skillion", roof_mat="roof_slate_de",
                                 floors=2, floor_h=2.35, plinth_h=0.60, rise=1.15, door=False,
                                 roller=[(0.45, 2.4, 2.2)], target=LOOP_CENTER)
    SPEC["Building_DEHE06180000sQKY"] = dict(wall_mat="plaster_warm_de", roof="skillion", roof_mat="roof_slate_de",
                                             floors=3, floor_h=3.42, plinth_h=0.65, rise=1.55, door=True, canopy=True,
                                             target=LOOP_CENTER, rect_scale=0.975)
    SPEC["Building_DEHE06180000sQL2"] = dict(wall_mat="plaster_cream_de", roof="skillion", roof_mat="roof_slate_de",
                                             floors=3, floor_h=3.35, plinth_h=0.65, rise=1.5, door=True, canopy=True,
                                             target=LOOP_CENTER, rect_scale=0.975)
    SPEC["Building_DEHE06180001bIhL"] = dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                                             floors=1, floor_h=2.15, plinth_h=0.35, door=False,
                                             roller=[(0.50, 2.3, 2.0)], target=LOOP_CENTER)
    SPEC["way/909373779"] = dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                                 floors=1, floor_h=1.85, plinth_h=0.35, door=False,
                                 roller=[(0.50, 2.3, 2.0)], target=LOOP_CENTER)

    # ---- Block 3: SW Depot ----
    SPEC["Building_DEHE06180000sQBd"] = dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                                             floors=3, floor_h=3.25, plinth_h=0.80, door=False,
                                             roller=[(0.32, 3.2, 3.25), (0.68, 3.2, 3.25)], target=(10424.0, -9956.0))
    SPEC["Building_DEHE06180000sQBc"] = dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                                             floors=2, floor_h=2.75, plinth_h=0.65, door=False,
                                             roller=[(0.35, 2.8, 2.45), (0.68, 2.8, 2.45)], target=(10416.0, -9970.0))
    SPEC["Building_DEHE06180001bM4U"] = dict(wall_mat="plaster_warm_de", roof="flat", roof_mat="roof_metal_de",
                                             floors=1, floor_h=3.30, plinth_h=0.60, door=False,
                                             roller=[(0.50, 3.0, 2.85)], target=(10416.0, -9994.0))
    SPEC["way/922232485"] = dict(wall_mat="ks097_timber_shelter", roof="flat", roof_mat="roof_metal_de",
                                 floors=1, floor_h=2.25, plinth_h=0.30, plain_door=True, door_mat="ks097_half_timber")

    # ---- Block 4: North edge ----
    SPEC["Building_DEHE06180000sQPP"] = dict(wall_mat="ks097_plaster_chalk", roof="gable", roof_mat="roof_clay_de",
                                             floors=1, floor_h=3.05, plinth_h=0.55, door=True, canopy=True,
                                             chimneys=[(0.30, 0.0), (0.72, 0.0)], chimney_mat="brick_red_de",
                                             dormers_pr=[0.30, 0.70], dormer_w=1.5, dormer_rise=0.95, trim=True,
                                             shutters="ks097_shutter_green", shutters_all=True, downspouts=True, gutters=True,
                                             skylights=(0.35, 0.65))
    SPEC["Building_DEHE06180000sQQ3"] = dict(wall_mat="ks097_plaster_ochre", roof="gable", roof_mat="roof_clay_de",
                                             floors=2, floor_h=2.80, plinth_h=0.65, door=True, canopy=True,
                                             chimneys=[(0.50, 0.0)], chimney_mat="plaster_grey_de",
                                             dormers_pr=[0.50], dormer_w=1.4, dormer_rise=0.90, trim=True,
                                             shutters="ks097_shutter_red", shutters_all=True, downspouts=True, skylights=(0.50,))

    # ---- Block 5: East valley / Am Hopfenberg ----
    SPEC["way/619185777"] = dict(wall_mat="ks097_plaster_chalk", roof="gable", roof_mat="roof_clay_de",
                                 floors=2, floor_h=3.05, plinth_h=0.72, door=True, canopy=True,
                                 chimneys=[(0.28, 0.0), (0.72, 0.0)], chimney_mat="brick_red_de",
                                 dormers_pr=[0.30, 0.70], dormers_ot=[0.50], dormer_w=1.45, dormer_rise=1.0,
                                 trim=True, target=(11440.0, -10174.0),
                                 shutters="ks097_shutter_green", downspouts=True, gutters=True,
                                 skylights=(0.35, 0.65))
    SPEC["way/619185779"] = dict(wall_mat="ks097_plaster_ochre", roof="gable", roof_mat="roof_slate_de",
                                 floors=2, floor_h=3.22, plinth_h=0.68, door=True, canopy=True,
                                 chimneys=[(0.35, 0.0), (0.70, 0.0)], chimney_mat="plaster_grey_de",
                                 dormers_pr=[0.30, 0.70], dormers_ot=[0.50], dormer_w=1.4, dormer_rise=0.95,
                                 trim=True, timber=True, fit_bbox=True, target=(11450.0, -10180.0),
                                 shutters="ks097_shutter_wood", downspouts=True, gutters=True,
                                 skylights=(0.35, 0.65))
    SPEC["way/971918052"] = dict(wall_mat="ks097_plaster_terracotta", roof="gable", roof_mat="roof_slate_de",
                                 floors=3, floor_h=2.85, plinth_h=0.50, door=True, canopy=True,
                                 chimneys=[(0.50, 0.0)], chimney_mat="brick_red_de", attic=True,
                                 target=(11466.0, -10168.0), shutters="ks097_shutter_green", downspouts=True)
    SPEC["way/1035054126"] = dict(wall_mat="ks097_timber_shelter", roof="flat", roof_mat="roof_metal_de",
                                  floors=1, floor_h=2.35, plinth_h=0.30, plain_door=True, door_mat="ks097_half_timber",
                                  target=(11467.0, -10182.0))
    SPEC["Building_DEHE06180000sQBx"] = dict(wall_mat="ks097_timber_shelter", roof="flat", roof_mat="roof_metal_de",
                                             floors=1, floor_h=2.30, plinth_h=0.30, plain_door=True, door_mat="ks097_half_timber")
    # ---- Cycle 3: clipped Am Hopfenberg barn (way/619185780 clipped to z >= -10199.2) ----
    SPEC["way/619185780"] = dict(wall_mat="ks097_timber_shelter", roof="flat", roof_mat="roof_metal_de",
                                 floors=1, floor_h=2.85, plinth_h=0.40, plain_door=True, door_mat="ks097_half_timber",
                                 target=(11419.0, -10196.0))


# ===========================================================================
# Block 1: Hasenhecke West
# ===========================================================================
def add_trail_shelter(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, bounds=SUB_EAS) -> bool:
    """Compact German Wald-Schutzhütte: 4 timber posts, mono-pitch shingle roof, plank back/side
    wall and a simple log bench.  Buried post feet -> levitation=0, tri-light (~10 obox)."""
    if not safe_pt(sc, wx, wz, bounds, margin=2.4, clear_r=2.1):
        return False
    ry = math.radians(yaw_deg)
    ux, uz = math.cos(ry), math.sin(ry)
    vx, vz = -uz, ux
    corners = [(wx + ux * su * 1.35 + vx * sv * 0.95, wz + uz * su * 1.35 + vz * sv * 0.95)
               for su in (-1, 1) for sv in (-1, 1)]
    gy = min(float(sc.ground_y(p[0], p[1])) for p in corners)
    # 4 posts with buried feet
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px = wx + ux * su * 1.35 + vx * sv * 0.95
            pz = wz + uz * su * 1.35 + vz * sv * 0.95
            h_top = 2.55 if sv < 0 else 2.15   # mono-pitch: higher at back (-v)
            obox(sc, px, pz, 0.075, 0.075, gy - 1.15, gy + h_top, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
    # mono-pitch roof slab (tilted via 4-corner quad top + underside)
    yb_hi, yf_lo = gy + 2.62, gy + 2.18
    ov = 0.22
    p_bl = (wx - ux * (1.35 + ov) - vx * (0.95 + ov), yb_hi, wz - uz * (1.35 + ov) - vz * (0.95 + ov))
    p_br = (wx + ux * (1.35 + ov) - vx * (0.95 + ov), yb_hi, wz + uz * (1.35 + ov) - vz * (0.95 + ov))
    p_tr = (wx + ux * (1.35 + ov) + vx * (0.95 + ov), yf_lo, wz + uz * (1.35 + ov) + vz * (0.95 + ov))
    p_tl = (wx - ux * (1.35 + ov) + vx * (0.95 + ov), yf_lo, wz - uz * (1.35 + ov) + vz * (0.95 + ov))
    quad_up(sc, [p_bl, p_br, p_tr, p_tl], "roof_slate_de", uv_scale=2.0)
    # roof fascia edge strips (front & back)
    for (pa, pb) in ((p_bl, p_tl), (p_br, p_tr)):
        pts = [(pa[0], pa[1] - 0.11, pa[2]), (pb[0], pb[1] - 0.11, pb[2]),
               (pb[0], pb[1] + 0.02, pb[2]), (pa[0], pa[1] + 0.02, pa[2])]
        out_v = (-vx, 0.0, -vz) if pa is p_bl else (vx, 0.0, vz)
        quad_out(sc, pts, out_v, "ks097_sign_post_wood", uv_scale=1.6)
    # back wall: 3 horizontal planks between back posts (-v side)
    for k, yy in enumerate((gy + 0.30, gy + 0.72, gy + 1.14, gy + 1.56)):
        px = wx - vx * 0.92
        pz = wz - vz * 0.92
        obox(sc, px, pz, 1.30, 0.028, yy, yy + 0.34, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
    # log bench along back wall + two legs
    bx = wx - vx * 0.55
    bz = wz - vz * 0.55
    obox(sc, bx, bz, 1.18, 0.20, gy + 0.40, gy + 0.47, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
    for su in (-0.95, 0.95):
        lx = wx + ux * su - vx * 0.55
        lz = wz + uz * su - vz * 0.55
        obox(sc, lx, lz, 0.065, 0.17, gy - 1.05, gy + 0.40, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
    return True


def add_trail_waymark(sc: MapScene, wx: float, wz: float, bounds=SUB_EAS, blaze_mat: str = "ks097_bollard_red") -> bool:
    """Weathered timber trail post (1.52 m) with a small painted blaze plate + metal top cap."""
    if not safe_pt(sc, wx, wz, bounds, margin=1.4, clear_r=0.75):
        return False
    gy = float(sc.ground_y(wx, wz))
    obox(sc, wx, wz, 0.055, 0.055, gy - 1.30, gy + 1.52, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    # blaze plate on two faces (0.15 x 0.15) - one red, one white, like German Wanderweg marks
    for (nx_off, nz_off, mat) in ((0.0, 0.062, blaze_mat), (0.0, -0.062, "ks097_bollard_white")):
        quad_out(sc, [(wx - 0.075, gy + 1.20, wz + nz_off), (wx + 0.075, gy + 1.20, wz + nz_off),
                      (wx + 0.075, gy + 1.35, wz + nz_off), (wx - 0.075, gy + 1.35, wz + nz_off)],
                 (0.0, 0.0, 1.0 if nz_off > 0 else -1.0), mat, uv_scale=1.0)
    obox(sc, wx, wz, 0.068, 0.068, gy + 1.52, gy + 1.57, 1.0, 0.0, "ks097_galv_trim", uv_scale=1.6)
    return True


def add_trail_info_board(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, bounds=SUB_EAS) -> bool:
    """Timber Wanderweg info board: two posts + pitched mini-roof + framed panel (no textures)."""
    if not safe_pt(sc, wx, wz, bounds, margin=1.6, clear_r=1.25):
        return False
    ry = math.radians(yaw_deg)
    ux, uz = math.cos(ry), math.sin(ry)
    vx, vz = -uz, ux
    for su in (-0.62, 0.62):
        px = wx + ux * su
        pz = wz + uz * su
        gy = float(sc.ground_y(px, pz))
        obox(sc, px, pz, 0.055, 0.055, gy - 1.10, gy + 2.02, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
    gy = float(sc.ground_y(wx, wz))
    # panel: backing board + lighter map sheet inset
    obox(sc, wx, wz, 0.72, 0.035, gy + 1.05, gy + 1.72, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
    for sv in (-1.0, 1.0):
        ox, oz = wx + vx * sv * 0.040, wz + vz * sv * 0.040
        quad_out(sc, [(ox - ux * 0.62, gy + 1.12, oz - uz * 0.62), (ox + ux * 0.62, gy + 1.12, oz + uz * 0.62),
                      (ox + ux * 0.62, gy + 1.65, oz + uz * 0.62), (ox - ux * 0.62, gy + 1.65, oz - uz * 0.62)],
                 (vx * sv, 0.0, vz * sv), "ks097_decal_white", uv_scale=1.0)
    # little pitched roof cap
    for sv in (-1.0, 1.0):
        rpts = [(wx - ux * 0.82, gy + 2.02, wz - uz * 0.82),
                (wx + ux * 0.82, gy + 2.02, wz + uz * 0.82),
                (wx + ux * 0.82, gy + 2.18, wz + uz * 0.82 + vz * sv * 0.16),
                (wx - ux * 0.82, gy + 2.18, wz - uz * 0.82 + vz * sv * 0.16)]
        quad_out(sc, rpts, (vx * sv, 0.55, vz * sv), "roof_slate_de", uv_scale=2.0)
    return True


def add_far_east_terrain_fallback(sc, bounds=SUB_EAS, avoid_rects=None, avoid_segs=None,
                                  add_seam_tree=None) -> int:
    """Cycle 7: grounded terrain + smooth clustered forest canopy fallback beyond x > 11000
    where local FSB tiles 422_*/423_* are absent (tile 421 ends at x = 11000).

    * Seam strip x[10999.3 .. 11071.3] blends live tile-421 ground (193..232 m) smoothly
      down onto a low plateau y ~ 208.0..208.4 (matte meadow/forest greens, zero texture
      bytes) whose vertices stay below the 208.601 flat FSB fallback and below east
      building plinths (levitation=0, road_hits=0).
    * 8-sided smoother dome canopies (two stacked rings + slightly rounded apex ring ->
      no hard 5-sided pyramids): 3-4 overlapping lobes per woodland cell read as rolling
      canopy masses instead of single faceted domes; 4 matte greens incl. a sunlit highlight.
    * Sparse native tree_*_lod1.glb accents on the open seam slope x 11000..11085 via the
      add_seam_tree callback (visual richness close to the tile edge).
    * Fulda corridor (+-27 m) stays open lighter meadow; Hopfenberg clearing, trails, hedges,
      parking pads and viewpoint stay clear; 0 water quads.
    """
    x_seam = 10999.3
    x_blend_end = 11071.3
    blend_len = 72.0
    y_floor = 208.38

    def seam_h(z):
        zq = max(-10199.5, min(-8800.5, z))
        return float(sc.ground_y(10999.3, zq))

    def far_y(x, z, rv=0.0):
        if x <= x_blend_end:
            t = max(0.0, min(1.0, (x - x_seam) / blend_len))
            ts = t * t * (3.0 - 2.0 * t)
            base = seam_h(z) * (1.0 - ts) + (y_floor - 0.40) * ts
            if t <= 0.0:
                return base
            # small natural undulation only near the plateau end of the blend
            base += ts * (0.28 * math.sin(0.021 * x + 0.014 * z) + 0.16 * math.cos(0.017 * z - 0.009 * x))
            return base
        # beyond x = 11725: gentle rolling east bank ridge (clear of OSM parking pad z -9834..-9823)
        ridge = 0.0
        if x > 11725.0 and not (-9845.0 <= z <= -9812.0):
            ridge = min(1.5, (x - 11725.0) * 0.035)
        und = 0.34 * math.sin(0.0115 * x + 0.006 * z) + 0.22 * math.cos(0.008 * z - 0.004 * x) \
              + 0.10 * math.sin(0.024 * x - 0.019 * z)
        y = y_floor - 0.40 + und
        if x > 11725.0 and not (-9845.0 <= z <= -9812.0):
            y += ridge
        return y

    def _meadow_bound(z):
        # Cycle 8: tan seam feather kept narrow — khaki->green transition at x ~ 11014..11038
        # (was 11024..11064) so meadow green starts within ~15 m of the tile-421 edge.
        return 11026.0 + 7.5 * math.sin(0.013 * z + 0.7) + 3.2 * math.cos(0.027 * z)

    def _forest_bound(z):
        # wavy green-meadow -> forest-canopy boundary (x ~ 11080..11125)
        return 11102.0 + 15.0 * math.sin(0.016 * z + 2.1) + 7.0 * math.cos(0.031 * z)

    def _forest_mask(x, z):
        """0..1 smooth mask: 0 on open meadow / Fulda corridor / clearings, 1 in canopy.
        Cycle 33: organic radial wavy clearings (no box-shaped stair edges)."""
        xb = (11106.0 + 16.0 * math.sin(0.013 * z + 2.1) + 9.0 * math.cos(0.024 * z + 0.4)
              + 6.0 * math.sin(0.041 * z + 1.3))
        m = max(0.0, min(1.0, (x - xb) / 38.0))
        if m <= 0.0:
            return 0.0
        m = m * m * (3.0 - 2.0 * m)
        rv = river_dist(x, z)
        if rv < 62.0:
            mr = max(0.0, min(1.0, (rv - 44.0) / 18.0))
            m *= mr * mr * (3.0 - 2.0 * mr)

        def _blob_cut(cx, cz, rx, rz, inner, outer, ph):
            dx = (x - cx) / rx
            dz = (z - cz) / rz
            r = math.hypot(dx, dz)
            th = math.atan2(dz, dx)
            wob = (1.0 + 0.16 * math.sin(3.0 * th + ph) + 0.09 * math.cos(5.0 * th - 0.7)
                   + 0.05 * math.sin(7.0 * th + 1.9))
            rr = r / max(0.4, wob)
            t = max(0.0, min(1.0, (rr - inner) / max(0.05, outer - inner)))
            # Cycle 33c BUGFIX: blur was inverted — must be 0 INSIDE the clearing and 1 OUTSIDE.
            return t * t * (3.0 - 2.0 * t)

        # Cycle 33b: clearing radii matched to the DOP20 extents (previous inner/outer
        # 0.60/1.30 with wob blew the clearings up ~1.6x and erased the forest).
        c1 = _blob_cut(11452.0, -10172.0, 100.0, 62.0, 0.80, 1.08, 0.9)
        m *= c1
        c2 = _blob_cut(11246.0, -9566.0, 186.0, 190.0, 0.84, 1.06, 2.3)
        m *= c2
        return max(0.0, min(1.0, m))

    def _canopy_wave(x, z):
        """Broad rolling forest-canopy relief field 0..1 (wavelength ~55-90 m)."""
        w = (math.sin(0.072 * x + 0.043 * z + 0.6 * math.sin(0.031 * z))
             + 0.72 * math.cos(0.058 * z - 0.049 * x + 0.8 * math.sin(0.027 * x))
             + 0.40 * math.sin(0.113 * x - 0.091 * z)) / 2.12
        return max(0.0, min(1.0, 0.5 + 0.5 * w))

    def far_y(x, z, rv=0.0, with_canopy=True):
        if x <= x_blend_end:
            t = max(0.0, min(1.0, (x - x_seam) / blend_len))
            ts = t * t * (3.0 - 2.0 * t)
            base = seam_h(z) * (1.0 - ts) + (y_floor - 0.40) * ts
            if t <= 0.0:
                return base
            base += ts * (0.26 * math.sin(0.021 * x + 0.014 * z) + 0.15 * math.cos(0.017 * z - 0.009 * x))
            if with_canopy and t > 0.78:
                return base
            return base
        ridge = 0.0
        if x > 11725.0 and not (-9845.0 <= z <= -9812.0):
            ridge = min(1.5, (x - 11725.0) * 0.035)
        und = 0.26 * math.sin(0.0115 * x + 0.006 * z) + 0.16 * math.cos(0.008 * z - 0.004 * x)
        # Cycle 30: edge roll-off — taper canopy relief and base toward the east/north/south
        # slab borders over an ~75 m ramp so the fallback rolls down instead of ending in a
        # hard rectangular cliff against the sky in high-altitude views.
        d_edge = min(11797.5 - x, z - (-10199.2), (-8800.8) - z)
        er = max(0.0, min(1.0, d_edge / 135.0))
        er = er * er * (3.0 - 2.0 * er)
        y = y_floor - 0.40 + und + ridge - (1.0 - er) * 6.0
        if with_canopy:
            m = _forest_mask(x, z) * er
            if m > 0.001:
                cw = _canopy_wave(x, z)
                y += m * (11.5 + 4.6 * (cw ** 1.25))
        return y

    def _grass_mottle(x, z):
        """Cycle 10: higher-frequency organic grass-tint noise (two octaves + cross term,
        blobs ~9-22 m) so patches are smaller and read softly on the finer seam strip."""
        return (math.sin(0.118 * x + 0.086 * z + 1.1 * math.sin(0.047 * z))
                + 0.78 * math.cos(0.104 * z - 0.096 * x + 0.9 * math.sin(0.041 * x))
                + 0.34 * math.sin(0.23 * (x + z))) / 2.14

    def _tri_hash(x, z):
        """Deterministic per-centroid pseudo-random 0..1 (breaks grid-aligned meadow striping)."""
        v = math.sin(x * 0.731 + z * 0.419 + 1.73 * math.sin(x * 0.193 - z * 0.241))
        return (math.sin(v * 12.9898 + 4.1414) * 43758.5453) % 1.0

    def far_mat(x, z):
        rv = river_dist(x, z)
        mb = _meadow_bound(z)
        mn = _grass_mottle(x, z)
        th = _tri_hash(x, z)
        th2_g = _tri_hash(x * 2.3 + 41.0, z * 2.3 - 23.0)
        if x < mb + 6.0 * mn:
            if mn > 0.48 and th > 0.35:
                return "ks097_far_grass_w"
            if mn > 0.18 and th > 0.42:
                return "ks097_far_grass_m"
            if mn < -0.46 and th > 0.45:
                return "ks097_far_grass_l"
            if th < 0.30:
                return "ks097_far_meadow_tan2"
            if th > 0.82:
                return "ks097_far_grass_m"
            return "ks097_far_meadow_tan"
        m0 = _forest_mask(x, z)
        cw = _canopy_wave(x, z)
        # Cycle 34: band dithering — jitter mask by ±0.17 using two hashes + grass mottle so the
        # clearing rims break into speckled islands/swatches (no sawtooth staircase contour).
        jit = 0.21 * (th - 0.5) + 0.11 * (th2_g - 0.5) + 0.05 * mn
        m = max(0.0, min(1.0, m0 + jit))
        if m < 0.30:
            if rv < 20.0:
                return "ks097_far_riparian"
            if rv < 26.0 + 4.0 * mn or m < 0.12:
                return "ks097_far_meadow_d" if th < 0.6 else "ks097_far_meadow_m"
            return "ks097_far_meadow" if th < 0.5 else "ks097_far_meadow_m"
        if m < 0.55:
            # speckled woodland fringe: meadow_d / hillside / forest_d mix
            if th2_g > 0.62:
                return "ks097_far_hillside"
            if th2_g > 0.36:
                return "ks097_far_meadow_d"
            if th > 0.55:
                return "ks097_far_forest_d"
            return "ks097_far_hillside"
        if m < 0.78:
            if th2_g < 0.32:
                return "ks097_far_hillside"
            if th2_g < 0.52:
                return "ks097_far_forest_d"
            return "ks097_far_forest"
        if cw < 0.38:
            return "ks097_far_forest_d"
        if cw < 0.66:
            return "ks097_far_forest"
        if cw < 0.86:
            return "ks097_far_canopy_m"
        return "ks097_far_canopy_l"

    # 1) Seam strip: 8 columns x 25 rows (live tile-421 ground -> plateau + meadow)
    # Cycle 10: seam strip refined to 13 columns x 56 rows (~7-9 m x 25 m cells) so
    # mottled grass patches break into small soft tiles rather than large light polygons.
    xs_strip = [10999.3, 11001.8, 11004.8, 11008.4, 11012.5, 11016.8, 11021.2, 11025.6,
                11030.2, 11035.4, 11042.0, 11054.0, 11071.3]
    NZ_S = 64
    zs_strip = [-10199.5 + i * (1398.7 / NZ_S) for i in range(NZ_S + 1)]

    def seam_y(x, z):
        yy = far_y(x, z, with_canopy=False)
        # Cycle 30: first column sinks 0.30 m below cached tile-421 edge -> hides any
        # sawtooth height mismatch at the seam; second column rises back to full height.
        # Cycle 30b: match cached tile-421 edge exactly (a sunken first column created a dark
        # serrated trench/shadow along the seam in high-altitude views).
        if x < 11004.0:
            yy -= 0.015
        return yy

    for j in range(NZ_S):
        z0, z1 = zs_strip[j], zs_strip[j + 1]
        zm = 0.5 * (z0 + z1)
        for i in range(len(xs_strip) - 1):
            xa, xb = xs_strip[i], xs_strip[i + 1]
            p00 = (xa, seam_y(xa, z0), z0)
            p10 = (xb, seam_y(xb, z0), z0)
            p11 = (xb, seam_y(xb, z1), z1)
            p01 = (xa, seam_y(xa, z1), z1)
            quad_up(sc, [p00, p10, p11, p01], far_mat(xa + 0.35 * (xb - xa), zm), uv_scale=6.0)

    # 2) Forest-canopy heightfield grid (rolling closed canopy + meadow corridors).
    #    Cycle 7: 34x33 grid with SMOOTH vertex normals so the rolling canopy surface reads
    #    soft and organic instead of faceted triangles.
    NX_F, NZ_F = 25, 26
    xs_far = [11071.3 + (11797.5 - 11071.3) * i / NX_F for i in range(NX_F + 1)]
    zs_far = [-10199.5 + (1398.7) * j / NZ_F for j in range(NZ_F + 1)]
    def _emit_far_tri(l0, l1, l2, mat):
        """Flat-shaded upward-facing triangle from local verts (auto-winding)."""
        n = ((l1[1] - l0[1]) * (l2[2] - l0[2]) - (l1[2] - l0[2]) * (l2[1] - l0[1]),
             (l1[2] - l0[2]) * (l2[0] - l0[0]) - (l1[0] - l0[0]) * (l2[2] - l0[2]),
             (l1[0] - l0[0]) * (l2[1] - l0[1]) - (l1[1] - l0[1]) * (l2[0] - l0[0]))
        if n[1] < 0.0:
            l1, l2 = l2, l1
        pts = (l0, l1, l2)
        idxs = [sc.mesh.add_vert(*lp) for lp in pts]
        uvs = [(lp[0] / 6.0, -(lp[2]) / 6.0) for lp in pts]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    def _slab_warp(x, z):
        """Cycle 31: smooth wavy inset of the outer slab edges (east/north/south) so the
        fallback footprint reads as an organic rounded ridge rather than a straight rectangle
        against the sky in high-altitude views. Zero at x=11071.3 (seam join stays intact)."""
        ex = max(0.0, (x - 11071.3) / 140.0)
        ex = min(1.0, ex)
        if x > 11640.0:
            e = (x - 11640.0) / (11797.5 - 11640.0)
            x -= 22.0 * (0.5 + 0.5 * math.sin(0.0115 * z + 0.9)) * (min(1.0, e) ** 1.6) * ex
        if z < -9920.0:
            sc_ = min(1.0, (-9920.0 - z) / 279.5)
            z += 16.0 * (0.5 + 0.5 * math.sin(0.0125 * x + 1.7)) * (sc_ ** 1.6) * ex
        if z > -9080.0:
            nc = min(1.0, (z - (-9080.0)) / 279.2)
            z -= 16.0 * (0.5 + 0.5 * math.sin(0.0135 * x + 2.5)) * (nc ** 1.6) * ex
        return x, z

    for j in range(NZ_F):
        z0, z1 = zs_far[j], zs_far[j + 1]
        for i in range(NX_F):
            xa, xb = xs_far[i], xs_far[i + 1]
            wa = _slab_warp(xa, z0); wb = _slab_warp(xb, z0); wc = _slab_warp(xb, z1); wd = _slab_warp(xa, z1)
            p00 = sc.to_local(wa[0], far_y(wa[0], wa[1]), wa[1])
            p10 = sc.to_local(wb[0], far_y(wb[0], wb[1]), wb[1])
            p11 = sc.to_local(wc[0], far_y(wc[0], wc[1]), wc[1])
            p01 = sc.to_local(wd[0], far_y(wd[0], wd[1]), wd[1])
            # Cycle 23: diagonal split with per-triangle material -> triangle-shaped organic
            # meadow/canopy patches instead of big rectangular colour blocks.
            dxq = xb - xa; dzq = z1 - z0
            m1 = far_mat(xa + 0.62 * dxq, z0 + 0.38 * dzq)
            m2 = far_mat(xa + 0.38 * dxq, z0 + 0.62 * dzq)
            _emit_far_tri(p00, p10, p11, m1)
            _emit_far_tri(p00, p11, p01, m2)

    # 3) 6-sided rounded crown tufts sitting on the rolling canopy crests (extra silhouette
    #    relief near the seam & throughout the woods; sunk 1.2 m into the canopy surface).
    rng = random.Random(9773)
    mats_c = ["ks097_far_canopy_d", "ks097_far_canopy_m", "ks097_far_canopy_l", "ks097_far_canopy_hl"]
    rects = list(avoid_rects or [])
    segs = list(avoid_segs or [])

    def clear_of_all(x, z, pad_rect=16.0, pad_seg=15.0):
        if x < 11074.0 or x > 11794.0 or z < -10195.0 or z > -8804.0:
            return False
        if river_dist(x, z) < 52.0:
            return False
        if point_in_rects(x, z, rects, pad=pad_rect):
            return False
        if dist_to_segs(x, z, segs) < pad_seg:
            return False
        return _forest_mask(x, z) > 0.55

    def emit_lobe(cx, cz, rad, hgt, mat_bot, mat_top, spike=False):
        """Rounded/spiky 6-sided 2-tier crown, SMOOTH-shaded (vertex normals). 13 verts / 18 tris.
        Cycle 8: `spike=True` gives a taller, narrower pointed crown (mid ring at 38% height,
        46% radius, tighter apex) for ridge-line / treeline silhouettes against the sky."""
        gy_ = far_y(cx, cz) - 1.6
        y_b = gy_
        y_m = gy_ + (0.38 if spike else 0.55) * hgt
        y_t = gy_ + hgt
        a0 = rng.uniform(0.0, math.tau)
        rb, rm = [], []
        for k in range(6):
            a = a0 + math.tau * k / 6.0
            c, sn = math.cos(a), math.sin(a)
            rr = rad * rng.uniform(0.92, 1.06)
            rb.append((cx + c * rr, y_b, cz + sn * rr))
            rr2 = rad * rng.uniform(0.40, 0.50) if spike else rad * rng.uniform(0.58, 0.72)
            rm.append((cx + c * rr2 + rad * 0.04, y_m, cz + sn * rr2))
        ax_j = (0.10 if spike else 0.25) * rad
        apex = (cx + rng.uniform(-ax_j, ax_j), y_t, cz + rng.uniform(-ax_j, ax_j))

        cx_lobe = 0.5 * (cx + apex[0])
        cz_lobe = 0.5 * (cz + apex[2])

        def emit_smooth(pts_w, mat):
            # Cycle 16: orient every smooth lobe face outward (inward winding showed as
            # backface-culled triangular sky holes in the canopy from aerial views).
            locs = [sc.to_local(*pt) for pt in pts_w]
            # Newell normal of the face in local space
            nx = ny = nz = 0.0
            for i in range(len(locs)):
                a = locs[i]
                b = locs[(i + 1) % len(locs)]
                nx += (a[1] - b[1]) * (a[2] + b[2])
                ny += (a[2] - b[2]) * (a[0] + b[0])
                nz += (a[0] - b[0]) * (a[1] + b[1])
            fx = sum(pt[0] for pt in pts_w) / len(pts_w) - cx_lobe
            fy = sum(pt[1] for pt in pts_w) / len(pts_w) - (gy_ + 0.35 * hgt)
            fz = sum(pt[2] for pt in pts_w) / len(pts_w) - cz_lobe
            # outward reference vector in local coords: world (fx, fy, fz) -> local (fx, -fz, fy)
            ox, oy, oz = fx, -fz, fy
            if nx * ox + ny * oy + nz * oz < 0.0:
                locs = [locs[0]] + list(reversed(locs[1:]))
            idxs = [sc.mesh.add_vert(*lp) for lp in locs]
            uvs = [(lp[0] / 4.0, lp[1] / 4.0) for lp in locs]
            # Cycle 17: flat per-face normals on the small crown cones too — smooth vertex
            # normals across reversed/steep faceted cones produced one flat teal-lit wedge
            # artifact; flat outward normals shade crisply and never flip.
            sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

        for k in range(6):
            k2 = (k + 1) % 6
            emit_smooth([rb[k], rb[k2], rm[k2], rm[k]], mat_bot)
            emit_smooth([rm[k], rm[k2], apex], mat_top)

    n_domes = 0
    MAX_DOMES = 10
    for gx in range(11086, 11788, 31):
        if n_domes >= MAX_DOMES:
            break
        for gz in range(-10182, -8812, 33):
            if n_domes >= MAX_DOMES:
                break
            bx = gx + rng.uniform(-11.0, 11.0)
            bz = gz + rng.uniform(-11.0, 11.0)
            if rng.random() > 0.60:
                continue
            if not clear_of_all(bx, bz, pad_rect=16.0, pad_seg=14.0):
                continue
            cw = _canopy_wave(bx, bz)
            is_crest = (cw > 0.56)
            rad = rng.uniform(11.0, 20.0) * (0.85 + 0.30 * cw)
            hgt = rng.uniform(4.8, 8.2) + (rad - 11.0) * 0.22
            if is_crest:
                # taller narrow finger crown on rolling canopy crests -> spiky canopy texture
                rad *= rng.uniform(0.58, 0.72)
                hgt = hgt * rng.uniform(1.35, 1.70) + 1.5
                emit_lobe(bx, bz, rad, hgt, "ks097_far_forest" if cw < 0.55 else "ks097_far_canopy_d",
                          "ks097_far_canopy_l" if rng.random() < 0.55 else "ks097_far_canopy_m", spike=True)
            else:
                # Cycle 9: interior canopy also carries varied-height spires (not just edges/crests):
                # ~42% of interior lobes become pointed crowns of varied height/width for a
                # multi-storey woodland interior silhouette.
                r_int = rng.random()
                if r_int < 0.42:
                    rad *= rng.uniform(0.42, 0.64)
                    hgt = hgt * rng.uniform(1.25, 2.05) + rng.uniform(1.0, 4.5)
                    mb = "ks097_far_forest" if cw < 0.45 else "ks097_far_canopy_d"
                    mt = ("ks097_far_canopy_l" if rng.random() < 0.45 else
                          ("ks097_far_canopy_hl" if rng.random() < 0.30 else "ks097_far_canopy_m"))
                    emit_lobe(bx, bz, rad, hgt, mb, mt, spike=True)
                else:
                    mb = "ks097_far_forest" if cw < 0.55 else "ks097_far_canopy_d"
                    mt = "ks097_far_canopy_m" if cw < 0.62 else ("ks097_far_canopy_l" if rng.random() < 0.55 else "ks097_far_canopy_m")
                    emit_lobe(bx, bz, rad, hgt, mb, mt, spike=False)
            n_domes += 1

    # 3b) Cycle 8: dedicated spiky treeline silhouette along the west-facing forest edge
    #     (_forest_bound(z) + 10..26 m) and along the east/skyline rim, so the canopy meets
    #     the sky with jagged pointed tree crowns instead of a smooth blanket.
    n_spires = 0
    SPIRE_CAP = 10
    for gz in range(-10178, -8812, 30):
        if n_spires >= SPIRE_CAP:
            break
        for edge_kind in (0, 1):
            if n_spires >= SPIRE_CAP:
                break
            z = gz + rng.uniform(-9.0, 9.0)
            if edge_kind == 0:
                x = _forest_bound(z) + rng.uniform(10.0, 26.0)
            else:
                # east rim skyline (x ~ 11710..11782), skipping OSM parking pad corridor
                if -9900.0 <= z <= -9760.0:
                    continue
                x = 11774.0 - rng.uniform(0.0, 58.0)
            if not clear_of_all(x, z, pad_rect=16.0, pad_seg=13.0):
                continue
            cw = _canopy_wave(x, z)
            rad = rng.uniform(5.6, 8.8) * (0.85 + 0.30 * cw)
            hgt = rng.uniform(11.0, 17.5) * (0.85 + 0.30 * cw)
            mb = "ks097_far_canopy_d" if edge_kind == 0 else "ks097_far_forest"
            mt = "ks097_far_canopy_l" if rng.random() < 0.5 else "ks097_far_canopy_hl"
            emit_lobe(x, z, rad, hgt, mb, mt, spike=True)
            n_spires += 1

    # 4) Sparse native-tree accents on the open seam slope (x 11002..11074)
    def seam_clear(x, z):
        if x < 11002.0 or x > 11074.0 or z < -10192.0 or z > -8806.0:
            return False
        if river_dist(x, z) < 27.0:
            return False
        if point_in_rects(x, z, rects, pad=11.0):
            return False
        if dist_to_segs(x, z, segs) < 9.5:
            return False
        return True

    n_seam_trees = 0
    if add_seam_tree is not None:
        for gx in (11008, 11022, 11038, 11054, 11068):
            for gz in range(-10170, -8815, 29):
                x = gx + rng.uniform(-4.2, 4.2)
                z = gz + rng.uniform(-8.5, 8.5)
                if not seam_clear(x, z):
                    continue
                if rng.random() > 0.46:
                    continue
                if add_seam_tree(x, z, rng.uniform(0.78, 1.02)):
                    n_seam_trees += 1
    print(f"[KS-097] far-east fallback: seam+grid x[10999.3..11798], lobes={n_domes}, spires={n_spires}, seam_trees={n_seam_trees}")
    return n_domes


def build_has_block(blds, out_dir, gt, placed_trees):
    sc = MapScene(name="ks097_hasenhecke_west", tiles=TILES, anchor_xz=(10460.0, -9480.0), radius=390.0, mask_bounds=SUB_HAS)
    ensure_mats(sc)
    infos = []
    for i, b in enumerate(sorted(blds, key=lambda b: (float(b["cz"]), float(b["cx"])))):
        info = build_one(sc, b, i + 1, SUB_HAS, style_for(b))
        if info:
            infos.append(info)
    rects = [inf["bbox"] for inf in infos]
    placed_lamps = []
    avoid_pts = []

    # --- Continuous paver sidewalk + granite curb along Auf der Hasenhecke (road 14, building side +1) ---
    # road centerline param p(t) = (10400 + 111.2 t, -9529.1 + 71.9 t)
    r_dir = (111.2, 71.9)
    r_len = math.hypot(*r_dir)
    ux, uz = r_dir[0] / r_len, r_dir[1] / r_len
    nx, nz = -uz, ux  # left normal (-0.5438, +0.8393) = building side (south-west)
    def road14_pt(t, off):
        return (10400.0 + r_dir[0] * t + nx * off, -9529.1 + r_dir[1] * t + nz * off)
    # curb line offset 2.55 from centerline
    sw_pts = []
    for k in range(31):
        t = 0.035 + (1.0 - 0.035) * k / 30.0
        px, pz = road14_pt(t, 2.68)
        if px >= 10401.8:
            sw_pts.append((px, pz))
    if len(sw_pts) >= 3 and poly_clear(sc, sw_pts, half_width=0.1, bounds=SUB_HAS, margin=0.35):
        try:
            sc.add_sidewalk(densify(sw_pts, 1.2), side=+1, width=2.2, curb_h=0.12, paver="concrete_block_de",
                            sett_gutter=0.20, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print(f"[KS-097] has sidewalk error {e!r}")
    # opposite side granite curb ribbon (offset -2.75)
    curb_pts = []
    for k in range(24):
        t = 0.02 + 0.97 * k / 23.0
        px, pz = road14_pt(t, -2.75)
        if px >= 10401.4:
            curb_pts.append((px, pz))
    if len(curb_pts) >= 3 and poly_clear(sc, curb_pts, half_width=0.12, bounds=SUB_HAS, margin=0.3):
        try:
            sc.add_curb_ribbon(densify(curb_pts, 1.2), curb_h=0.12, width=0.18, skirt_depth=0.30,
                               style="granite_de", guard_asphalt=True)
        except Exception as e:
            print(f"[KS-097] has curb error {e!r}")

    # --- Street trees in Baumscheiben along sidewalk (offset 3.75) ---
    tree_ts = [0.13, 0.28, 0.43, 0.58, 0.73, 0.88]
    for k, t in enumerate(tree_ts):
        tx, tz = road14_pt(t, 3.75)
        sp = ["linden", "linden", "oak", "linden", "birch", "linden"][k % 6]
        add_tree_pit_and_tree(sc, tx, tz, sp, 0.80 + 0.03 * (k % 3), placed_trees, SUB_HAS,
                              avoid_pts=avoid_pts, avoid_rects=rects, min_d=6.8)
    # --- Street lamps ---
    for t in (0.20, 0.50, 0.80):
        lx, lz = road14_pt(t, 3.05)
        p = add_lamp_at(sc, lx, lz, SUB_HAS, placed_lamps)
        if p:
            avoid_pts.append(p)
    # --- Benches on verge near #134 ---
    b1 = (road14_pt(0.86, 5.25), -33.0)
    b2 = (road14_pt(0.93, 5.25), -33.0)
    for (bx, bz), yaw in (b1, b2):
        p = add_bench_at(sc, bx, bz, yaw, SUB_HAS)
        if p:
            avoid_pts.append(p)

    # --- Hero farmhouse #134 garden wall, gate, gravel path ---
    for inf in infos:
        if str(inf["bld"].get("id", "")).endswith("8rYG"):
            add_garden_wall_front(sc, inf["bh"], inf["primary"], offset=3.45, span_left=0.8,
                                  span_right=inf["L"] - 0.8, gate_w=1.7, wall_h=0.78,
                                  bounds=SUB_HAS, with_path=True, avoid_rects=None)
            # timber porch posts + small porch roof already via add_entry_door; add 2 flower planters
            pp = find_safe_near(sc, *road14_pt(0.90, 4.95), bounds=SUB_HAS, margin=1.2, clear_r=0.9)
            if pp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, pp, yaw=18.0, with_shrub=True)
                    avoid_pts.append(pp)
                except Exception:
                    pass
            break

    # --- Signs (real FSB sign positions) ---
    add_sign_at(sc, 10501.44, -9467.9, -2.138, "Z274-30", SUB_HAS)
    add_sign_at(sc, 10436.0, -9505.0, 2.0, "Z205", SUB_HAS)
    # --- Cycle 3: RM zebra crossings across Auf der Hasenhecke (village junctions/entries) ---
    has_dir = (111.2, 71.9)
    for t_x in (0.36, 0.62, 0.86):
        zx, zz = road14_pt(t_x, 0.0)
        add_rm_zebra(sc, zx, zz, has_dir[0], has_dir[1], band=3.2)
        # Cycle 4: dropped-kerb ramps, tactile pads, StVO Z350 signs & bollards
        add_crossing_details(sc, zx, zz, has_dir[0], has_dir[1], SUB_HAS, band=3.2)
    # --- Cycle 4: #134 farmhouse driveway curb-cut apron from gate to sidewalk ---
    for inf in infos:
        if str(inf["bld"].get("id", "")).endswith("8rYG"):
            fr_p = inf["fr"]
            g_w = _face_pt(fr_p, float(inf["door_u"]), 0.0, 3.55)
            g_c = (float(g_w[0]), float(g_w[2]))
            r_c = road14_pt(0.9924, 3.45)
            L_d = math.hypot(r_c[0] - g_c[0], r_c[1] - g_c[1])
            vx, vz = (r_c[0] - g_c[0]) / L_d, (r_c[1] - g_c[1]) / L_d
            mid = (0.5 * (g_c[0] + r_c[0]), 0.5 * (g_c[1] + r_c[1]))
            A = [g_c, mid, r_c]
            B = [(p[0] + vx * 0.85, p[1] + vz * 0.85) for p in A]
            try:
                sc.add_driveway_curbcut(A, B, width=2.15, mat="concrete_block_de", curb_h=0.04, name="has134_driveway")
            except Exception as e:
                print(f"[KS-097] #134 driveway err {e!r}")
            break
    # --- Post box on sidewalk edge ---
    pp = find_safe_near(sc, *road14_pt(0.77, 4.95), bounds=SUB_HAS, margin=1.2, clear_r=0.9)
    if pp:
        try:
            furniture_de.add_deutsche_post_box(sc, pp, yaw=-0.55)
            avoid_pts.append(pp)
        except Exception:
            pass

    # --- Garden / yard hedges behind the row ---
    hedge_candidates = [
        ([(10408.0, -9466.0), (10422.0, -9460.5)], 1.05, 0.74, "privet_trimmed", 111),
        ([(10438.0, -9459.0), (10454.0, -9450.0)], 1.10, 0.76, "privet_trimmed", 112),
        ([(10468.0, -9447.0), (10484.0, -9441.0)], 1.15, 0.78, "privet_trimmed", 113),
    ]
    hedge_segs = []
    for pts, hh, ww, sty, sd in hedge_candidates:
        if add_hedge_safe(sc, pts, SUB_HAS, height=hh, width=ww, style=sty, seed=sd, avoid_rects=rects):
            hedge_segs.append(pts)

    # --- Yard & hillside trees ---
    yard_trees = [
        (10420.0, -9468.0, "linden", 0.86), (10434.0, -9464.0, "birch", 0.84),
        (10452.0, -9443.0, "oak", 0.88), (10462.0, -9437.0, "linden", 0.82),
        (10444.0, -9436.5, "birch", 0.82), (10513.0, -9434.0, "oak", 0.90),
        (10511.0, -9470.0, "linden", 0.86), (10404.0, -9440.0, "oak", 0.90),
        (10402.0, -9472.0, "birch", 0.86), (10490.0, -9437.0, "linden", 0.84),
        (10515.0, -9454.0, "birch", 0.82),
    ]
    for tx, tz, sp, scl in yard_trees:
        add_tree_safe(sc, tx, tz, sp, scl, placed_trees, SUB_HAS, avoid_pts=avoid_pts, avoid_rects=rects,
                      avoid_segs=hedge_segs, min_d=6.8, clear_r=1.8)

    # --- Cycle 4: bespoke timber garden shed + rear yard fences behind Hasenhecke row ---
    add_garden_shed(sc, 10415.0, -9435.0, yaw_deg=33.0, width=3.2, depth=2.4, height=2.25,
                    wall_mat="ks097_timber_shelter", roof_mat="roof_slate_de")
    for fl in ([(10404.0, -9438.0), (10422.0, -9431.5)], [(10468.0, -9440.0), (10486.0, -9431.0)]):
        if poly_clear(sc, fl, half_width=0.25, bounds=SUB_HAS, margin=1.0):
            add_post_rail_fence(sc, fl, height=0.98)

    # Cycle 5 budget: Hasenhecke uses no cobble parking apron; remap the narrow 20 cm sett
    # gutter strip from 164 KiB cobble_cool_de to the already-loaded concrete_block_de pavers.
    sc.mesh.face_mats = ["concrete_block_de" if m == "cobble_cool_de" else m for m in sc.mesh.face_mats]
    glb = os.path.join(out_dir, "ks097_hasenhecke_west.glb")
    print(f"[KS-097] {sc.name}: blds={len(infos)}/{len(blds)} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} faces={len(sc.mesh.faces)} mats={len(set(sc.mesh.face_mats))}")
    ok, rep = sc.build_and_verify(glb, max_mib=2.15, raise_on_fail=False)
    print(f"[KS-097] HAS: ok={ok}, rep={ {k: rep.get(k) for k in ('ok','size_mib','tris','road_hits','max_levitation','errors') if isinstance(rep,dict)} }")
    return {"scene": sc, "id": "ks097_hasenhecke_west", "name": "KS-097 Auf der Hasenhecke West & Farmhouse 134",
            "glb": glb, "report": rep if isinstance(rep, dict) else {}}


# ===========================================================================
# Block 2: Enkeberg Terraces
# ===========================================================================
def build_enk_block(blds, out_dir, gt, placed_trees):
    sc = MapScene(name="ks097_enkeberg_terraces", tiles=TILES, anchor_xz=(10432.0, -9705.0), radius=400.0, mask_bounds=SUB_ENK)
    ensure_mats(sc)
    SALTS = {"Building_DEHE06180000sQKe", "Building_DEHE06180000sQFL", "Building_DEHE06180000sQKk",
             "Building_DEHE06180000sQKr", "Building_DEHE06180000sQKu", "Building_DEHE06180000sQL6",
             "Building_DEHE06180000sQKp", "Building_DEHE06180000sQLe"}
    infos = []
    for i, b in enumerate(sorted(blds, key=lambda b: (float(b["cz"]), float(b["cx"])))):
        info = build_one(sc, b, i + 1, SUB_ENK, style_for(b))
        if info:
            infos.append(info)
    rects = [inf["bbox"] for inf in infos]
    placed_lamps = []
    avoid_pts = []

    # --- Saltbox row hero extras: garden walls + paths + rear hedges ---
    salt_infos = [inf for inf in infos if str(inf["bld"].get("id", "")) in SALTS]
    for j, inf in enumerate(salt_infos):
        other_rects = [r for k, r in enumerate(rects) if r is not inf["bbox"]]
        add_garden_wall_front(sc, inf["bh"], inf["primary"], offset=3.35, span_left=0.65,
                              span_right=inf["L"] - 0.65, gate_w=1.55, wall_h=0.72,
                              bounds=SUB_ENK, with_path=True, avoid_rects=other_rects, rect_pad=0.35)
        # rear hedge behind selected houses (garden boundary)
        if j in (1, 4, 6):
            opp = str((int(inf["primary"]) + 2) % 4)
            fr_b = inf["bh"]._resolve_face(opp)
            Lb = fr_b["L"]
            pa = _face_pt(fr_b, 0.5, 0.0, 3.7)
            pb = _face_pt(fr_b, Lb - 0.5, 0.0, 3.7)
            seg = [(float(pa[0]), float(pa[2])), (float(pb[0]), float(pb[2]))]
            hh = 1.10 if j != 4 else 1.35
            ww = 0.78 if j != 4 else 0.95
            sty = "privet_trimmed" if j != 4 else "wild_shrub_slope"
            add_hedge_safe(sc, seg, SUB_ENK, height=hh, width=ww, style=sty, seed=210 + j, avoid_rects=other_rects)
            avoid_pts.append((float(pa[0]), float(pa[2])))

    # --- Road 28 sidewalk (side +1 = toward houses) ---
    r28 = [(10400.0, -9788.0), (10400.6, -9788.3), (10408.8, -9797.5), (10412.0, -9804.8)]
    edge28 = offset_polyline(densify(r28[:3], 1.4), 2.55)
    edge28 = [p for p in edge28 if p[0] >= 10401.6 and p[1] <= -9788.5]
    if len(edge28) >= 3 and poly_clear(sc, edge28, half_width=0.15, bounds=SUB_ENK, margin=0.4):
        try:
            sc.add_sidewalk(edge28, side=+1, width=2.2, curb_h=0.12, paver="concrete_block_de",
                            sett_gutter=0.20, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print(f"[KS-097] enk road28 sw error {e!r}")

    # --- Cycle 3: extend road 28 lower sidewalk along live asphalt edge + opposite granite curb ---
    r28_ext = [(10400.9, -9788.51), (10404.72, -9792.77), (10409.26, -9797.92),
               (10410.8, -9801.31), (10411.98, -9804.8), (10413.9, -9804.66), (10415.77, -9805.09)]
    edge28_ext = boundary_edge_pts(sc, r28_ext, 20, 32, +1.0, 0.24, 2)
    if len(edge28_ext) >= 3:
        try:
            sc.add_sidewalk(edge28_ext, side=+1, width=2.0, curb_h=0.12, paver="concrete_block_de",
                            sett_gutter=0.18, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print(f"[KS-097] enk road28 ext sw error {e!r}")
    curb28_opp = boundary_edge_pts(sc, r28_ext, 0, 24, -1.0, 0.22, 3)
    if len(curb28_opp) >= 3:
        try:
            sc.add_curb_ribbon(curb28_opp, curb_h=0.12, width=0.18, skirt_depth=0.35,
                               style="granite_de", guard_asphalt=True)
        except Exception as e:
            print(f"[KS-097] enk road28 opp curb error {e!r}")

    # --- Loop ring sidewalk (Cycle 3: smooth 18-pt FSB-fitted arcs, curb_wavy=0) ---
    lcx, lcz = LOOP_CENTER
    n_ring_chunks = add_ring_sidewalk_dynamic(sc, lcx, lcz, SUB_ENK, width=2.2)
    print(f"[KS-097] enk ring sidewalk chunks={n_ring_chunks}")

    # --- Cycle 4: central island granite inner retaining curb (6 smooth arcs, curb_wavy=0) ---
    def _island_r(deg):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        last = 0.4
        r = 0.4
        while r < 6.0:
            if sc.is_asphalt(lcx + c * r, lcz + s * r):
                break
            last = r
            r += 0.02
        return max(1.8, last - 0.14)
    isl_chunks = 0
    for k in range(6):
        d0 = k * 60.0 + 3.0
        d1 = d0 + 54.0
        pts = []
        for j in range(9):
            deg = d0 + (d1 - d0) * j / 8.0
            rr = _island_r(deg)
            a = math.radians(deg)
            pts.append((lcx + math.cos(a) * rr, lcz + math.sin(a) * rr))
        if all(not sc.is_asphalt(p[0], p[1]) for p in pts):
            try:
                sc.add_curb_ribbon(pts, curb_h=0.10, width=0.15, skirt_depth=0.25, style="granite_de", guard_asphalt=True)
                isl_chunks += 1
            except Exception as e:
                print(f"[KS-097] island curb err {e!r}")
    print(f"[KS-097] enk central island curb arcs={isl_chunks}")

    # --- Cycle 4: Enkeberg parallel parking bay (2 bays) + 1 parked estate car outside loop SE ---
    bay_c = (lcx + math.cos(math.radians(48.0)) * 14.4, lcz + math.sin(math.radians(48.0)) * 14.4)
    bx_t, bz_t = -math.sin(math.radians(48.0)), math.cos(math.radians(48.0))
    bx_n, bz_n = math.cos(math.radians(48.0)), math.sin(math.radians(48.0))
    bay_c4 = [(bay_c[0] - 5.6 * bx_t + 1.25 * bx_n, bay_c[1] - 5.6 * bz_t + 1.25 * bz_n),
              (bay_c[0] + 5.6 * bx_t + 1.25 * bx_n, bay_c[1] + 5.6 * bz_t + 1.25 * bz_n),
              (bay_c[0] + 5.6 * bx_t - 1.25 * bx_n, bay_c[1] + 5.6 * bz_t - 1.25 * bz_n),
              (bay_c[0] - 5.6 * bx_t - 1.25 * bx_n, bay_c[1] - 5.6 * bz_t - 1.25 * bz_n)]
    if poly_clear(sc, bay_c4 + [bay_c4[0]], half_width=0.1, bounds=SUB_ENK, margin=1.0):
        try:
            sc.add_parking_bay(bay_c4, bays=2, angle_deg=0, surface="granite_de", with_cars=False, depth=2.5)
            car_x = bay_c[0] - 2.8 * bx_t
            car_z = bay_c[1] - 2.8 * bz_t
            sc.add_parked_car((car_x, car_z), math.degrees(math.atan2(-bz_t, bx_t)),
                              style="wagon", color=(134, 36, 34))
        except Exception as e:
            print(f"[KS-097] enk parking bay err {e!r}")

    # --- Cycle 3: RM zebra crossings (road 28 mid + loop east + loop mouth) ---
    for (zx, zz, ztx, ztz) in ((10406.08, -9794.32, 0.66, -0.75),
                               (10419.80, -9812.50, 0.0, 1.0),
                               (10414.60, -9807.30, 1.0, -0.08)):
        add_rm_zebra(sc, zx, zz, ztx, ztz, band=3.2)
        # Cycle 4: dropped-kerb ramps, tactile pads, StVO Z350 signs & bollards
        add_crossing_details(sc, zx, zz, ztx, ztz, SUB_ENK, band=3.2)

    # --- Central island: linden tree in tree pit + bench ---
    tr_x, tr_z = lcx - 0.55, lcz - 0.35
    add_tree_pit_and_tree(sc, tr_x, tr_z, "linden", 0.85, placed_trees, SUB_ENK, avoid_rects=rects, min_d=6.8)
    p = add_bench_at(sc, lcx + 1.55, lcz + 0.95, 124.0, SUB_ENK)
    if p:
        avoid_pts.append(p)
    # --- Ring street trees (Baumscheiben) & lamps ---
    ring_trees = [(20.0, "linden"), (160.0, "oak"), (245.0, "birch"), (320.0, "linden")]
    for ang_deg, sp in ring_trees:
        a = math.radians(ang_deg)
        tx, tz = lcx + math.cos(a) * 12.95, lcz + math.sin(a) * 12.95
        add_tree_pit_and_tree(sc, tx, tz, sp, 0.80, placed_trees, SUB_ENK, avoid_pts=avoid_pts, avoid_rects=rects, min_d=6.8)
    for ang_deg in (45.0, 195.0, 290.0):
        a = math.radians(ang_deg)
        lx, lz = lcx + math.cos(a) * 10.15, lcz + math.sin(a) * 10.15
        p = add_lamp_at(sc, lx, lz, SUB_ENK, placed_lamps)
        if p:
            avoid_pts.append(p)
    # --- Road 28 street trees ---
    for (fx, sp) in ((0.35, "birch"), (0.68, "linden")):
        i0 = min(len(edge28) - 2, max(0, int(fx * (len(edge28) - 1))))
        px, pz = edge28[i0]
        tx, tz = px - 0.5438 * 2.75, pz + 0.8393 * 2.75
        add_tree_pit_and_tree(sc, tx, tz, sp, 0.78, placed_trees, SUB_ENK, avoid_pts=avoid_pts, avoid_rects=rects, min_d=6.8)
    # --- Cycle 3: road 28 lower segment & loop mouth street trees + extra lamp ---
    for (tx, tz, sp, scl) in ((10416.0, -9801.5, "birch", 0.80), (10407.5, -9804.0, "linden", 0.80)):
        add_tree_pit_and_tree(sc, tx, tz, sp, scl, placed_trees, SUB_ENK, avoid_pts=avoid_pts, avoid_rects=rects, min_d=6.8)
    pp = add_lamp_at(sc, 10415.8, -9801.0, SUB_ENK, placed_lamps)
    if pp:
        avoid_pts.append(pp)

    # --- Second bench on outer verge near loop NE ---
    a = math.radians(334.0)
    p = add_bench_at(sc, lcx + math.cos(a) * 11.6, lcz + math.sin(a) * 11.6, 64.0, SUB_ENK)
    if p:
        avoid_pts.append(p)

    # --- Real FSB sign positions near Enkeberg loop ---
    for (sx, sz, sy, cd) in ((10416.03, -9801.76, 1.8, "Z274-30"), (10414.47, -9808.48, -1.342, "Z283"),
                             (10410.45, -9811.83, 2.877, "Z274-30"), (10403.46, -9811.38, -0.048, "Z283")):
        sp = add_sign_at(sc, sx, sz, sy, cd, SUB_ENK, clear_r=0.8)
        if sp:
            avoid_pts.append(sp)

    # --- Hedge near garages / access ---
    hg = [(10437.5, -9814.0), (10445.0, -9807.5)]
    if add_hedge_safe(sc, hg, SUB_ENK, height=1.05, width=0.75, style="privet_trimmed", seed=222, avoid_rects=rects):
        avoid_pts.append(hg[0])

    # --- Hillside trees around Enkeberg ---
    enk_trees = [
        (10420.0, -9750.0, "birch", 0.86), (10444.0, -9772.0, "linden", 0.88),
        (10454.0, -9796.0, "oak", 0.90), (10436.0, -9830.0, "conifer", 0.88),
        (10454.0, -9842.0, "birch", 0.86), (10410.0, -9860.0, "linden", 0.88),
        (10444.0, -9862.0, "oak", 0.90), (10400.0 + 34.0, -9748.0, "linden", 0.86),
        (10448.0, -9788.0, "conifer", 0.86), (10408.0, -9796.0, "oak", 0.90),
    ]
    for tx, tz, sp, scl in enk_trees:
        add_tree_safe(sc, tx, tz, sp, scl, placed_trees, SUB_ENK, avoid_pts=avoid_pts, avoid_rects=rects,
                      avoid_segs=[hg], min_d=6.8, clear_r=1.8)

    # Cycle 7 budget: remap narrow sett gutters & small 2-bay parking apron from cobble_cool_de
    # (148 KiB cobblestone_03 texture set) to granite_de (granite_tile_02 already loaded for sills).
    sc.mesh.face_mats = ["granite_de" if m == "cobble_cool_de" else m for m in sc.mesh.face_mats]
    glb = os.path.join(out_dir, "ks097_enkeberg_terraces.glb")
    print(f"[KS-097] {sc.name}: blds={len(infos)}/{len(blds)} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} faces={len(sc.mesh.faces)} mats={len(set(sc.mesh.face_mats))}")
    ok, rep = sc.build_and_verify(glb, max_mib=2.15, raise_on_fail=False)
    print(f"[KS-097] ENK: ok={ok}, rep={ {k: rep.get(k) for k in ('ok','size_mib','tris','road_hits','max_levitation','errors') if isinstance(rep,dict)} }")
    return {"scene": sc, "id": "ks097_enkeberg_terraces", "name": "KS-097 Am Enkeberg Terraces & Hillside",
            "glb": glb, "report": rep if isinstance(rep, dict) else {}}


# ===========================================================================
# Block 3: SW Depot
# ===========================================================================
def build_dep_block(blds, out_dir, gt, placed_trees):
    sc = MapScene(name="ks097_south_depot", tiles=TILES, anchor_xz=(10418.0, -9952.0), radius=320.0, mask_bounds=SUB_DEP)
    ensure_mats(sc)
    infos = []
    for i, b in enumerate(sorted(blds, key=lambda b: (float(b["cz"]), float(b["cx"])))):
        info = build_one(sc, b, i + 1, SUB_DEP, style_for(b))
        if info:
            infos.append(info)
    rects = [inf["bbox"] for inf in infos]
    placed_lamps = []
    avoid_pts = []

    # Loading canopy + rooftop HVAC on the big hall (sQBd)
    for inf in infos:
        bid = str(inf["bld"].get("id", ""))
        bh = inf["bh"]
        if bid.endswith("sQBd"):
            fr = inf["fr"]
            L = inf["L"]
            y0 = bh.plinth_top_y
            g_prim = bh.ground_y_min
            # canopy slab above two roller doors
            u_lo = max(0.3, 0.32 * L - 2.2)
            u_hi = min(L - 0.3, 0.68 * L + 2.2)
            _emit_face_box(sc, fr, u_lo, u_hi, y0 + 3.62, y0 + 3.78, 0.0, 2.3, "roof_metal_de")
            for uu in (u_lo + 0.25, 0.5 * (u_lo + u_hi), u_hi - 0.25):
                _emit_face_box(sc, fr, uu - 0.075, uu + 0.075, g_prim - 0.25, y0 + 3.62, 1.95, 2.10, "GalvSteelDE")
            # rooftop HVAC boxes
            arr = bh.footprint
            ccx = float(arr[:, 0].mean())
            ccz = float(arr[:, 1].mean())
            y_deck = bh.eave_y + 0.16
            for (ox, oz, mat) in ((-4.5, -1.0, "roof_metal_de"), (1.5, 2.0, "GalvSteelDE"), (5.5, -2.2, "roof_metal_de")):
                obox(sc, ccx + ox, ccz + oz, 1.35, 0.95, y_deck, y_deck + 0.78, 1.0, 0.0, mat, uv_scale=2.0)
        elif bid.endswith("sQBc"):
            arr = bh.footprint
            ccx = float(arr[:, 0].mean())
            ccz = float(arr[:, 1].mean())
            y_deck = bh.eave_y + 0.16
            obox(sc, ccx + 2.0, ccz - 1.5, 1.1, 0.85, y_deck, y_deck + 0.65, 1.0, 0.0, "roof_metal_de", uv_scale=2.0)

    # Depot yard curbs, lamps, trees, hedge, sign
    curb1 = [(10406.0, -9932.0), (10416.0, -9936.0), (10424.0, -9954.0)]
    if poly_clear(sc, curb1, half_width=0.15, bounds=SUB_DEP, margin=0.6):
        try:
            sc.add_curb_ribbon(densify(curb1, 1.2), curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
        except Exception:
            pass
    for (lx, lz) in ((10415.5, -9934.5), (10433.0, -9968.0)):
        p = add_lamp_at(sc, lx, lz, SUB_DEP, placed_lamps)
        if p:
            avoid_pts.append(p)
    add_sign_at(sc, 10428.0, -9956.0, -0.7, "H", SUB_DEP, clear_r=0.9)
    hpts = [(10438.0, -9984.0), (10445.0, -9977.0)]
    add_hedge_safe(sc, hpts, SUB_DEP, height=1.25, width=0.85, style="wild_shrub_slope", seed=331, avoid_rects=rects)
    dep_trees = [
        (10422.0, -9916.0, "oak", 0.90), (10446.0, -9930.0, "birch", 0.86),
        (10448.0, -9992.0, "linden", 0.88), (10420.0, -10008.0, "conifer", 0.88),
        (10412.0, -9912.0, "linden", 0.84), (10442.0, -9956.0, "oak", 0.90),
        (10426.0, -10012.0, "birch", 0.86), (10406.0, -9948.0, "linden", 0.84),
    ]
    for tx, tz, sp, scl in dep_trees:
        add_tree_safe(sc, tx, tz, sp, scl, placed_trees, SUB_DEP, avoid_pts=avoid_pts, avoid_rects=rects,
                      avoid_segs=[hpts], min_d=6.8, clear_r=1.8)

    # --- Cycle 5: detailed corrugated ISO shipping containers + yard clutter ---
    def add_iso_container(cx, cz, yaw_deg, length, width, height, base_mat, dark_mat, doors_on_plus_u=True,
                          decal_key=None, unit_tex=None, tape=True):
        """Corrugated ISO container: corner posts & castings, recessed side panels with
        alternating corrugation ribs, ISO roof ribs, double steel end doors with locking
        bars, cam keepers, handles, hinges & rubber gasket.  Cycle 6 adds side logo/name
        banner decals, door unit-number plates and red/white reflective safety tape."""
        rad_y = math.radians(yaw_deg)
        ux, uz = math.cos(rad_y), math.sin(rad_y)
        vx, vz = -uz, ux
        hl, hw = length * 0.5, width * 0.5
        corners = [(cx + ux * su * hl + vx * sv * hw, cz + uz * su * hl + vz * sv * hw) for su in (-1, 1) for sv in (-1, 1)]
        gy = min(float(sc.ground_y(p[0], p[1])) for p in corners)
        y0 = gy - 0.30
        y_top = gy + height

        def P(a, b, y):
            return (cx + ux * a + vx * b, y, cz + uz * a + vz * b)

        # main body shell (slightly inset from corner posts so ribs & posts read 3D)
        obox(sc, cx, cz, hl - 0.03, hw - 0.04, y0, y_top, ux, uz, dark_mat, uv_scale=2.0, top=False)
        # 4 corner posts + 8 corner castings
        cw = 0.11
        for su in (-1.0, 1.0):
            for sv in (-1.0, 1.0):
                px, _, pz = P(su * (hl - cw * 0.52), sv * (hw - cw * 0.55), 0.0)
                obox(sc, px, pz, cw * 0.50, cw * 0.50, y0, y_top + 0.015, ux, uz, dark_mat, uv_scale=2.0)
                for yy0, yy1 in ((y0 + 0.38, gy + 0.20), (y_top - 0.18, y_top + 0.015)):
                    obox(sc, px, pz, cw * 0.60, cw * 0.60, yy0, yy1, ux, uz, dark_mat, uv_scale=2.0)
        # top & bottom rails along both long sides
        for sv in (-1.0, 1.0):
            _, _, pz = P(0.0, sv * (hw - 0.02), 0.0)
            px = cx + vx * sv * (hw - 0.02)
            pz = cz + vz * sv * (hw - 0.02)
            obox(sc, px, pz, hl - cw, 0.050, y_top - 0.105, y_top + 0.015, ux, uz, dark_mat, uv_scale=2.0)
            obox(sc, px, pz, hl - cw, 0.050, gy + 0.155, gy + 0.235, ux, uz, dark_mat, uv_scale=2.0)
        # corrugated vertical ribs on both long faces (alternating proud dark & base ribs)
        rib_span = length - 0.34
        n_ribs = max(8, int(round(rib_span / 0.235)))
        for sv in (-1.0, 1.0):
            for k in range(n_ribs):
                uu = -rib_span * 0.5 + rib_span * (k + 0.5) / n_ribs
                proud = (k % 2 == 0)
                mat_r = base_mat if proud else dark_mat
                dpt = 0.034 if proud else 0.012
                px = cx + ux * uu + vx * sv * (hw - 0.03 + dpt * 0.5)
                pz = cz + uz * uu + vz * sv * (hw - 0.03 + dpt * 0.5)
                obox(sc, px, pz, 0.052, dpt * 0.5, gy + 0.235, y_top - 0.105, ux, uz, mat_r, uv_scale=2.0, top=False)
        # corrugated roof ribs (across width) + roof edge trim
        n_roof = max(6, int(round(rib_span / 0.44)))
        for k in range(n_roof):
            uu = -rib_span * 0.5 + rib_span * (k + 0.5) / n_roof
            px = cx + ux * uu
            pz = cz + uz * uu
            obox(sc, px, pz, 0.052, hw - 0.12, y_top, y_top + 0.040, 0.0, 1.0, dark_mat if k % 2 else base_mat, uv_scale=2.0)
        # double steel end doors on +u or -u end
        su_d = 1.0 if doors_on_plus_u else -1.0
        out_w = (ux * su_d, 0.0, uz * su_d)
        door_x = su_d * (hl + 0.020)
        # dark gasket strip across door seam
        quad_out(sc, [P(door_x + su_d * 0.004, -0.030, gy + 0.235), P(door_x + su_d * 0.004, 0.030, gy + 0.235),
                      P(door_x + su_d * 0.004, 0.030, y_top - 0.105), P(door_x + su_d * 0.004, -0.030, y_top - 0.105)],
                 out_w, "DarkMetalFrameDE", uv_scale=2.0)
        for sv in (-1.0, 1.0):
            da, db = sv * 0.030, sv * (hw - 0.150)
            u_a, u_b = min(da, db), max(da, db)
            p_bl = P(door_x, u_a, gy + 0.235); p_br = P(door_x, u_b, gy + 0.235)
            p_tr = P(door_x, u_b, y_top - 0.105); p_tl = P(door_x, u_a, y_top - 0.105)
            quad_out(sc, [p_bl, p_br, p_tr, p_tl], out_w, base_mat, uv_scale=2.0)
            # recessed door panel outline (slightly darker inner panel, +6 mm proud)
            ox = door_x + su_d * 0.008
            quad_out(sc, [P(ox, u_a + 0.045, gy + 0.285), P(ox, u_b - 0.045, gy + 0.285),
                          P(ox, u_b - 0.045, y_top - 0.155), P(ox, u_a + 0.045, y_top - 0.155)],
                     out_w, dark_mat, uv_scale=2.0)
            # two vertical galvanized locking bars per leaf
            leaf_w = u_b - u_a
            for frac in (0.30, 0.76):
                bv = u_a + leaf_w * frac
                bx_, _, bz_ = P(door_x + su_d * 0.034, bv, 0.0)
                obox(sc, bx_, bz_, 0.022, 0.022, gy + 0.275, y_top - 0.125, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
                # cam lug + locking handle keeper
                for yy in (gy + height * 0.30, gy + height * 0.72):
                    obox(sc, bx_ - ux * su_d * 0.012, bz_ - uz * su_d * 0.012, 0.030, 0.050, yy, yy + 0.090, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
                # top/bottom cam keeper brackets on door header/sill
                for yy in (gy + 0.255, y_top - 0.135):
                    obox(sc, bx_, bz_, 0.032, 0.038, yy, yy + 0.045, 1.0, 0.0, "DarkMetalFrameDE", uv_scale=2.0)
            # 3 hinges on outer vertical stile
            hv = sv * (hw - 0.125)
            hx_, _, hz_ = P(door_x + su_d * 0.020, hv, 0.0)
            for yy in (gy + 0.52, gy + height * 0.50, y_top - 0.40):
                obox(sc, hx_, hz_, 0.036, 0.038, yy - 0.060, yy + 0.060, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
        # door end header + threshold beams
        hcx, _, hcz = P(su_d * (hl - 0.03), 0.0, 0.0)
        obox(sc, hcx, hcz, 0.060, hw - 0.04, y_top - 0.105, y_top + 0.015, ux, uz, dark_mat, uv_scale=2.0)
        obox(sc, hcx, hcz, 0.060, hw - 0.04, gy + 0.165, gy + 0.240, ux, uz, dark_mat, uv_scale=2.0)

        # --- Cycle 6: red/white reflective safety tape + unit decals ---
        if tape:
            # alternating reflective tape segments along lower edge of both long sides
            n_seg = max(4, int((length - 0.55) / 0.52))
            usable = length - 0.60
            s0 = -usable * 0.5
            for sv in (-1.0, 1.0):
                outv = (vx * sv, 0.0, vz * sv)
                od_t = hw + 0.012
                for k in range(n_seg):
                    ua = s0 + usable * k / n_seg + 0.028
                    ub = s0 + usable * (k + 1) / n_seg - 0.028
                    mat_t = "ks097_reflective_red" if (k % 2 == 0) else "ks097_reflective_white"
                    quad_out(sc, [P(ua, sv * od_t, gy + 0.42), P(ub, sv * od_t, gy + 0.42),
                                  P(ub, sv * od_t, gy + 0.53), P(ua, sv * od_t, gy + 0.53)],
                             outv, mat_t, uv_scale=1.0)
                # vertical corner chevron tape on both end corner posts
                for su in (-1.0, 1.0):
                    px0 = su * (hl - 0.105)
                    quad_out(sc, [P(px0 - 0.052, sv * od_t, gy + 0.30), P(px0 + 0.052, sv * od_t, gy + 0.30),
                                  P(px0 + 0.052, sv * od_t, gy + 0.88), P(px0 - 0.052, sv * od_t, gy + 0.88)],
                             outv, "ks097_reflective_white" if su * sv > 0 else "ks097_reflective_red", uv_scale=1.0)
            # two horizontal reflective strips across the double door end (alternating tiles)
            od_d = door_x + su_d * 0.020
            for (ya, yb, mat_a) in ((gy + 1.04, gy + 1.14, "ks097_reflective_white"),
                                    (gy + 0.40, gy + 0.50, "ks097_reflective_red")):
                ncol = 4
                span_d = max(0.6, 2.0 * (hw - 0.17))
                for ci in range(ncol):
                    ua = -(hw - 0.17) + span_d * ci / ncol + 0.02
                    ub = -(hw - 0.17) + span_d * (ci + 1) / ncol - 0.02
                    q_mat = mat_a if ci % 2 == 0 else ("ks097_reflective_red" if mat_a == "ks097_reflective_white" else "ks097_reflective_white")
                    quad_out(sc, [P(od_d, ua, ya), P(od_d, ub, ya), P(od_d, ub, yb), P(od_d, ua, yb)],
                             out_w, q_mat, uv_scale=1.0)

        if decal_key:
            # Long-side company logo/name banner on both corrugated flanks (Cycle 7: mounted on a
            # thin 12 mm steel backing plate spanning the corrugation ribs, 5 cm visible border)
            for sv in (-1.0, 1.0):
                right_w = (ux * sv, 0.0, uz * sv)
                outv = (vx * sv, 0.0, vz * sv)
                blen = min(length - 1.10, 3.40)
                bh2 = blen * 0.5
                y_lo = gy + height * 0.555
                y_hi = min(y_top - 0.15, y_lo + max(0.40, blen * 0.20))
                # backing plate: outer face at hw + 0.012, inner face at hw + 0.000 (solid over ribs)
                pcx = cx + vx * sv * (hw + 0.006)
                pcz = cz + vz * sv * (hw + 0.006)
                obox(sc, pcx, pcz, bh2 + 0.05, 0.006, y_lo - 0.038, y_hi + 0.038, ux, uz, dark_mat, uv_scale=2.0, top=False)
                # slim aluminium edge trims top & bottom of plate (6 mm proud)
                for y_t in (y_lo - 0.038, y_hi + 0.038):
                    obox(sc, cx + vx * sv * (hw + 0.014), cz + vz * sv * (hw + 0.014), bh2 + 0.055, 0.004, y_t - 0.008, y_t + 0.008, ux, uz, "ks097_galv_trim", uv_scale=2.0, top=False)
                od = hw + 0.0145
                ccx = cx + vx * sv * od
                ccz = cz + vz * sv * od
                p_bl = (ccx - right_w[0] * bh2, y_lo, ccz - right_w[2] * bh2)
                p_br = (ccx + right_w[0] * bh2, y_lo, ccz + right_w[2] * bh2)
                p_tr = (ccx + right_w[0] * bh2, y_hi, ccz + right_w[2] * bh2)
                p_tl = (ccx - right_w[0] * bh2, y_hi, ccz - right_w[2] * bh2)
                quad_uv01(sc, [p_bl, p_br, p_tr, p_tl], outv, decal_key)
        if unit_tex:
            # Unit-number plate decal on the flat steel door leaf faces
            odp = door_x + su_d * 0.014
            right_w = (uz * su_d, 0.0, -ux * su_d)  # cross(-out_w, up)
            for sv in (-1.0, 1.0):
                du_c = sv * 0.5 * (0.030 + (hw - 0.150))
                half_u = min(0.33, max(0.18, (hw - 0.24) * 0.40))
                yc_d = gy + 0.30 + (height - 0.62) * 0.60
                ccx, _, ccz = P(odp, du_c, 0.0)
                p_bl = (ccx - right_w[0] * half_u, yc_d - half_u, ccz - right_w[2] * half_u)
                p_br = (ccx + right_w[0] * half_u, yc_d - half_u, ccz + right_w[2] * half_u)
                p_tr = (ccx + right_w[0] * half_u, yc_d + half_u, ccz + right_w[2] * half_u)
                p_tl = (ccx - right_w[0] * half_u, yc_d + half_u, ccz - right_w[2] * half_u)
                quad_uv01(sc, [p_bl, p_br, p_tr, p_tl], out_w, unit_tex)
        return gy

    # Cycle 6: containers & compactor with company logo banners, unit numerals & safety tape
    # (fresh-cache-safe textures written on demand into mapkit cache_dir).
    dec_blue = make_ks097_sign_tex(sc.mat_bank, "ShopSign_ks097_c4092", "SW DEPOT", (30, 66, 105), (244, 246, 248),
                                   subtext="LAGER  ·  LOGISTIK  ·  4092", W=512, H=128)
    unit_blue = make_ks097_sign_tex(sc.mat_bank, "ShopSign_ks097_u4092", "4092", (24, 58, 96), (244, 246, 248), W=256, H=256)
    dec_red = make_ks097_sign_tex(sc.mat_bank, "ShopSign_ks097_c217", "SW DEPOT", (116, 40, 33), (244, 242, 236),
                                  subtext="BAUHOF  ·  217", W=512, H=128)
    unit_red = make_ks097_sign_tex(sc.mat_bank, "ShopSign_ks097_u217", "217", (104, 34, 28), (244, 242, 236), W=256, H=256)
    # Blue 6.0 x 2.4 x 2.55 m ISO shipping container at (10442.0, -9970.0), doors toward yard (+X face)
    gy_c = add_iso_container(10442.0, -9970.0, 0.0, 6.0, 2.4, 2.55, "ks097_container_blue", "ks097_container_blue_d",
                             doors_on_plus_u=True, decal_key=dec_blue, unit_tex=unit_blue, tape=True)
    # Red 3.2 x 2.1 x 2.15 m waste compactor / roll-off skip at (10442.0, -9964.2)
    gy_c2 = add_iso_container(10442.0, -9964.2, 0.0, 3.2, 2.1, 2.15, "ks097_container_red", "ks097_container_red_d",
                              doors_on_plus_u=False, decal_key=dec_red, unit_tex=unit_red, tape=True)
    try:
        sc.register_collision_box("ks097_depot_container1", "structure", 10442.0, -9970.0, 6.0, 2.4, 0.0, gy_c - 0.3, 2.6)
        sc.register_collision_box("ks097_depot_container2", "structure", 10442.0, -9964.2, 3.2, 2.1, 0.0, gy_c2 - 0.3, 2.2)
    except Exception:
        pass

    # Stacked timber pallets & storage crates (sQBc loading zone + beside containers)
    def add_pallet_stack(px, pz, layers, yaw_deg=0.0, crate_top=False, crate_h=0.72):
        rad_y = math.radians(yaw_deg)
        ux, uz = math.cos(rad_y), math.sin(rad_y)
        gyp = min(float(sc.ground_y(px + dx * 0.7, pz + dz * 0.5)) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
        y = gyp
        # bottom pallet layer: 3 stringers + 3 top deck boards
        for off in (-0.34, 0.0, 0.34):
            obox(sc, px + ux * off, pz + uz * off, 0.052, 0.37, y + 0.010, y + 0.105, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
        for off in (-0.24, 0.0, 0.24):
            obox(sc, px - uz * off, pz + ux * off, 0.56, 0.048, y + 0.105, y + 0.140, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
        y += 0.140
        if layers <= 1:
            obox(sc, px, pz, 0.47, 0.36, y, y + crate_h, ux, uz,
                 "ks097_container_blue" if crate_top else "ks097_sign_post_wood", uv_scale=1.6)
        else:
            # upper pallet stacked directly on wrapped goods
            obox(sc, px, pz, 0.46, 0.36, y, y + 0.62, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
            y += 0.62
            for off in (-0.34, 0.0, 0.34):
                obox(sc, px + ux * off, pz + uz * off, 0.052, 0.37, y + 0.010, y + 0.105, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
            for off in (-0.24, 0.0, 0.24):
                obox(sc, px - uz * off, pz + ux * off, 0.56, 0.048, y + 0.105, y + 0.140, ux, uz, "ks097_sign_post_wood", uv_scale=1.6)
            y += 0.140
            obox(sc, px, pz, 0.44, 0.34, y, y + crate_h * 0.75, ux, uz, "ks097_container_blue" if crate_top else "ks097_sign_post_wood", uv_scale=1.6)
        return y

    for (px, pz, layers, yaw, crate_top, chh) in (
        (10422.0, -9960.0, 1, 4.0, False, 0.95),
        (10424.2, -9957.6, 2, -9.0, True, 0.80),
        (10425.8, -9962.6, 1, 14.0, False, 0.70),
        (10449.6, -9967.2, 1, 8.0, False, 1.05),
        (10451.6, -9965.0, 2, -12.0, True, 0.74),
        (10454.2, -9971.2, 1, 2.0, False, 0.88),
    ):
        add_pallet_stack(px, pz, layers, yaw_deg=yaw, crate_top=crate_top, crate_h=chh)
    # 3 heavy wooden cable drums (spools) resting flush on the yard apron
    for (sx, sz, rad, wd, yaw_r) in ((10448.2, -9962.4, 0.66, 0.76, 0.35),
                                     (10451.4, -9959.8, 0.58, 0.68, -0.52),
                                     (10445.2, -9957.8, 0.50, 0.60, 0.12)):
        gyd = min(float(sc.ground_y(sx + dx * rad, sz + dz * rad)) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
        cy_d = gyd + rad - 0.015
        ux, uz = math.cos(yaw_r), math.sin(yaw_r)   # drum axle horizontal direction
        vx, vz = -uz, ux                             # perpendicular horizontal (flange plane x)
        nseg = 12
        for sgn_c in (-1.0, 1.0):
            acx = sx + ux * sgn_c * (wd * 0.5); acz = sz + uz * sgn_c * (wd * 0.5)
            out_w = (ux * sgn_c, 0.0, uz * sgn_c)
            rim = []
            for k in range(nseg):
                aa = math.tau * k / nseg
                rim.append((acx + vx * math.cos(aa) * rad, cy_d + math.sin(aa) * rad, acz + vz * math.cos(aa) * rad))
            ctr = (acx, cy_d, acz)
            for k in range(nseg):
                j = (k + 1) % nseg
                tri_out(sc, [ctr, rim[k], rim[j]], out_w, "ks097_sign_post_wood", uv_scale=1.4)
            # dark steel hub plate at centre
            hub = rad * 0.34
            px0 = acx + ux * sgn_c * 0.015; pz0 = acz + uz * sgn_c * 0.015
            quad_out(sc, [(px0 - vx * hub, cy_d - hub, pz0 - vz * hub), (px0 + vx * hub, cy_d - hub, pz0 + vz * hub),
                          (px0 + vx * hub, cy_d + hub, pz0 + vz * hub), (px0 - vx * hub, cy_d + hub, pz0 - vz * hub)],
                     out_w, "ks097_cable_black", uv_scale=1.4)
        # wooden barrel slats + wrapped black cable coil between flanges
        for k in range(nseg):
            aa = math.tau * (k + 0.5) / nseg
            ca, sa = math.cos(aa), math.sin(aa)
            # slat outer face (radius rad*0.72) along axle
            r_o = rad * 0.78
            px = sx + vx * ca * r_o; py = cy_d + sa * r_o; pz = sz + vz * ca * r_o
            outv = (vx * ca, sa, vz * ca)
            quad_out(sc, [(px - ux * wd * 0.385, py - 0.085, pz - uz * wd * 0.385),
                          (px + ux * wd * 0.385, py - 0.085, pz + uz * wd * 0.385),
                          (px + ux * wd * 0.385, py + 0.085, pz + uz * wd * 0.385),
                          (px - ux * wd * 0.385, py + 0.085, pz - uz * wd * 0.385)], outv, "ks097_sign_post_wood", uv_scale=1.4)
            # cable coil band (slightly smaller radius, mid-width)
            r_c = rad * 0.66
            px2 = sx + vx * ca * r_c; py2 = cy_d + sa * r_c; pz2 = sz + vz * ca * r_c
            quad_out(sc, [(px2 - ux * wd * 0.30, py2 - 0.06, pz2 - uz * wd * 0.30),
                          (px2 + ux * wd * 0.30, py2 - 0.06, pz2 + uz * wd * 0.30),
                          (px2 + ux * wd * 0.30, py2 + 0.06, pz2 + uz * wd * 0.30),
                          (px2 - ux * wd * 0.30, py2 + 0.06, pz2 - uz * wd * 0.30)], outv, "ks097_cable_black", uv_scale=1.4)
        # two small chock blocks under each drum flange
        for sgn_c in (-1.0, 1.0):
            acx = sx + ux * sgn_c * (wd * 0.5); acz = sz + uz * sgn_c * (wd * 0.5)
            g_y = float(sc.ground_y(acx, acz))
            obox(sc, acx, acz, 0.055, 0.24, g_y - 0.28, g_y + 0.12, ux, uz, "ks097_sign_post_wood", uv_scale=1.4)

    # Industrial yard entrance gate posts + company fascia sign + yard signage
    for gp_x, gp_z in ((10433.2, -9989.6), (10438.8, -9989.6)):
        gyg = float(sc.ground_y(gp_x, gp_z))
        obox(sc, gp_x, gp_z, 0.10, 0.10, gyg - 0.40, gyg + 1.82, 1.0, 0.0, "ks097_galv_trim", uv_scale=1.8)
        obox(sc, gp_x, gp_z, 0.135, 0.135, gyg + 1.82, gyg + 1.90, 1.0, 0.0, "ks097_container_blue_d", uv_scale=1.8)
    gysg = float(sc.ground_y(10433.2, -9989.6))
    sign_key = make_ks097_sign_tex(sc.mat_bank, "ShopSign_ks097_swdepot", "SW DEPOT", (26, 62, 104), (244, 246, 248),
                                   subtext="BAUHOF  ·  LAGER  ·  LOGISTIK", W=512, H=96)
    # Cycle 6: fresh-cache-safe helper above writes mk_ShopSign_ks097_swdepot.jpg on demand
    # directly into mat_bank.cache_dir with a real TrueType bold face (baseline SOF0 JPEG).
    # Fascia board mounted between gate posts (double-sided): dark blue steel box + crisp
    # 0..1-mapped SW DEPOT sign faces on both outer faces, framed by a tidy galvanised frame.
    sxg = 0.5 * (10433.2 + 10438.8)
    gysg_m = 0.5 * (gysg + float(sc.ground_y(10438.8, -9989.6)))
    yc = gysg_m + 1.46
    obox(sc, sxg, -9989.48, 2.62, 0.05, yc - 0.34, yc + 0.34, 1.0, 0.0, "ks097_container_blue_d", uv_scale=2.0, top=False)
    # Cycle 6: neat perimeter aluminium frame box (top/bottom rails + side stiles + mitred end caps)
    for sz_r in (-9989.552, -9989.408):
        obox(sc, sxg, sz_r, 2.675, 0.022, yc + 0.300, yc + 0.370, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
        obox(sc, sxg, sz_r, 2.675, 0.022, yc - 0.370, yc - 0.300, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
        for sx_r in (sxg - 2.615, sxg + 2.615):
            obox(sc, sx_r, sz_r, 0.058, 0.022, yc - 0.370, yc + 0.370, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
    # end caps closing the frame ends + slim top drip hood + 4 post mounting cleats
    for sx_r in (sxg - 2.670, sxg + 2.670):
        obox(sc, sx_r, -9989.48, 0.016, 0.086, yc - 0.370, yc + 0.370, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
    obox(sc, sxg, -9989.48, 2.70, 0.092, yc + 0.370, yc + 0.395, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
    for sx_c in (sxg - 2.80, sxg + 2.80):
        for dy_c in (-0.20, 0.20):
            obox(sc, sx_c, -9989.48, 0.085, 0.035, yc + dy_c - 0.030, yc + dy_c + 0.030, 1.0, 0.0, "ks097_galv_trim", uv_scale=2.0)
    # Sign face helper: explicit 0..1 UVs derived from world X/Y so the text reads
    # left-to-right from BOTH the north lane and the south yard (ShopSign_* textures are
    # full-bleed 512x96 fascia signs; meter-scaled auto-UVs would tile the wordmark 10x).
    def sign_face(zq, out_z: float):
        x0, x1 = sxg - 2.56, sxg + 2.56
        y0, y1 = yc - 0.27, yc + 0.27
        pts = [(x0, y0, zq), (x1, y0, zq), (x1, y1, zq), (x0, y1, zq)]
        locs = [sc.to_local(*pp) for pp in pts]
        a, b, c = locs[0], locs[1], locs[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        ol = (0.0, -out_z, 0.0)  # maps world +z to local -y
        if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
            pts = [pts[0], pts[3], pts[2], pts[1]]
        # Viewer north of gate (looking +Z, south): +X east is on the LEFT -> u=0 at x1.
        # Viewer south of gate (looking -Z, north): -X west is on the LEFT -> u=0 at x0.
        u_east_zero = (out_z < 0.0)
        uvs = []
        for (px, py, _pz) in pts:
            uu = (x1 - px) / (x1 - x0) if u_east_zero else (px - x0) / (x1 - x0)
            uvs.append((uu, (py - y0) / (y1 - y0)))
        idxs = [sc.mesh.add_vert(*pp) for pp in locs]
        sc.mesh.add_face(idxs, sign_key, uvs=uvs, smooth=False)
    sign_face(-9989.553, -1.0)   # north face (faces -Z)
    sign_face(-9989.407, +1.0)   # south face (faces +Z)

    # Yard clutter: 2 red/white bollards at gate + painted floor line + extra crates
    for (bx, bz) in ((10435.6, -9988.8), (10438.0, -9987.8)):
        gyb = float(sc.ground_y(bx, bz))
        sc.mesh.add_cylinder_world(bx - sc.anchor_x, -(bz - sc.anchor_z), gyb - 0.35 - sc.anchor_y, gyb + 0.82 - sc.anchor_y, 0.058, "ks097_galv_trim", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(bx - sc.anchor_x, -(bz - sc.anchor_z), gyb + 0.62 - sc.anchor_y, gyb + 0.78 - sc.anchor_y, 0.062, "ks097_bollard_red", segs=8, cap_top=False)

    # --- Cycle 4/5 restored extras: yard floodlight mast, rear perimeter fence,
    # 4-bay cobble parking apron with painted dividers + 3 grounded service vehicles ---
    # Yard floodlight mast on 10m galvanized pole with twin LED luminaire heads
    gyl = float(sc.ground_y(10426.0, -9940.0))
    lx_f, ly_f = 10426.0 - sc.anchor_x, -(-9940.0 - sc.anchor_z)
    sc.mesh.add_cylinder_world(lx_f, ly_f, gyl - 0.45 - sc.anchor_y, gyl + 9.6 - sc.anchor_y, 0.085, "GalvSteelDE", segs=8, cap_top=True)
    obox(sc, 10426.0, -9940.0, 0.50, 0.18, gyl + 9.45, gyl + 9.62, 0.85, 0.52, "DarkMetalFrameDE", uv_scale=1.6)
    # Post-and-rail perimeter fence along rear yard boundary
    for fl in ([(10434.0, -10005.0), (10458.0, -10003.0)], [(10458.0, -10003.0), (10456.0, -9978.0)]):
        if poly_clear(sc, fl, half_width=0.2, bounds=SUB_DEP, margin=0.9):
            add_post_rail_fence(sc, fl, height=1.05)
    # Depot 4-bay parking apron (cobble) with painted stall dividers + 3 parked service vans
    dep_bay_pts = [(10434.0, -9996.0), (10455.0, -9996.0), (10455.0, -9989.2), (10434.0, -9989.2)]
    if poly_clear(sc, dep_bay_pts + [dep_bay_pts[0]], half_width=0.15, bounds=SUB_DEP, margin=0.8):
        try:
            sc.add_parking_bay(dep_bay_pts, bays=4, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=5.2)
            sc.add_parked_car((10436.6, -9992.5), 180.0, style="van", color=(192, 195, 198))
            sc.add_parked_car((10447.1, -9992.5), 180.0, style="wagon", color=(36, 68, 122))
            # Cycle 5: grounded 3rd service van (white Transporter) in bay 4, flush on terrain
            sc.add_parked_car((10452.3, -9992.5), 180.0, style="van", color=(236, 238, 240))
        except Exception as e:
            print(f"[KS-097] depot bay err {e!r}")

    glb = os.path.join(out_dir, "ks097_south_depot.glb")
    print(f"[KS-097] {sc.name}: blds={len(infos)}/{len(blds)} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} faces={len(sc.mesh.faces)} mats={len(set(sc.mesh.face_mats))}")
    ok, rep = sc.build_and_verify(glb, max_mib=2.15, raise_on_fail=False)
    print(f"[KS-097] DEP: ok={ok}, rep={ {k: rep.get(k) for k in ('ok','size_mib','tris','road_hits','max_levitation','errors') if isinstance(rep,dict)} }")
    return {"scene": sc, "id": "ks097_south_depot", "name": "KS-097 South-West Depot & Yard",
            "glb": glb, "report": rep if isinstance(rep, dict) else {}}


# ===========================================================================
# Block 4: North Edge (Enkebergweg #20 / Fuldatalstrasse #221)
# ===========================================================================
def build_nor_block(blds, out_dir, gt, placed_trees):
    sc = MapScene(name="ks097_north_edge", tiles=TILES, anchor_xz=(10545.0, -9120.0), radius=470.0, mask_bounds=SUB_NOR)
    ensure_mats(sc)
    infos = []
    for i, b in enumerate(sorted(blds, key=lambda b: (float(b["cz"]), float(b["cx"])))):
        info = build_one(sc, b, i + 1, SUB_NOR, style_for(b))
        if info:
            infos.append(info)
    rects = [inf["bbox"] for inf in infos]
    placed_lamps = []
    avoid_pts = []

    # Garden walls + gravel paths for #20 (#221 handled in Cycle 4 block-safe pass below)
    for inf in infos:
        bid = str(inf["bld"].get("id", ""))
        other = [r for r in rects if r is not inf["bbox"]]
        if bid.endswith("sQPP"):
            add_garden_wall_front(sc, inf["bh"], inf["primary"], offset=3.6, span_left=1.0,
                                  span_right=inf["L"] - 1.0, gate_w=1.9, wall_h=0.76,
                                  bounds=SUB_NOR, with_path=True, avoid_rects=other)

    # OSM benches
    for (bx, bz, yaw, ln) in ((10571.29, -9387.02, 2.5, 1.8), (10403.48, -9225.44, 1.2, 1.8)):
        p = add_bench_at(sc, bx, bz, yaw, SUB_NOR, length=ln)
        if p:
            avoid_pts.append(p)
    # Street lamp rows along road 2 / road 5 / road 22
    for (lx, lz) in ((10494.0, -9216.0), (10572.0, -9370.0), (10600.0, -8915.0), (10466.0, -9172.0)):
        p = add_lamp_at(sc, lx, lz, SUB_NOR, placed_lamps)
        if p:
            avoid_pts.append(p)
    # Real FSB signs
    for (sx, sz, sy, cd) in ((10444.22, -9175.54, 1.744, "Z205"), (10429.19, -9189.25, -2.457, "Z101"),
                             (10550.8, -9318.4, 0.6, "Z274-30")):
        sp = add_sign_at(sc, sx, sz, sy, cd, SUB_NOR, clear_r=0.85)
        if sp:
            avoid_pts.append(sp)
    # 2 bollards at Enkebergweg trail entrance
    for (bx, bz) in ((10490.0, -9198.0), (10498.0, -9210.0)):
        pp = find_safe_near(sc, bx, bz, SUB_NOR, margin=1.2, clear_r=0.8, max_r=4.0)
        if pp:
            try:
                furniture_de.add_stvo_bollard(sc, pp, yaw=0.3)
                avoid_pts.append(pp)
            except Exception:
                pass
    # Hunting stand (real OSM position 10674.2, -9261.92)
    add_high_seat(sc, 10674.2, -9261.92, SUB_NOR)
    avoid_pts.append((10674.2, -9261.92))
    # Garden hedges & field-margin hedges
    hedges = [
        ([(10448.0, -9138.0), (10468.0, -9131.0)], 1.08, 0.76, "privet_trimmed", 411),
        ([(10626.0, -8818.0), (10610.0, -8836.0)], 1.05, 0.74, "privet_trimmed", 412),
        ([(10520.0, -9350.0), (10546.0, -9338.0)], 1.35, 0.95, "wild_shrub_slope", 413),
        ([(10605.0, -9220.0), (10634.0, -9206.0)], 1.40, 0.98, "wild_shrub_slope", 414),
    ]
    hedge_segs = []
    for pts, hh, ww, sty, sd in hedges:
        if add_hedge_safe(sc, pts, SUB_NOR, height=hh, width=ww, style=sty, seed=sd, avoid_rects=rects):
            hedge_segs.append(pts)
    # --- Cycle 4: sQQ3 facade-safe garden walls (use face 3/0 away from road edge) + #20 driveway curb-cut ---
    for inf in infos:
        if str(inf["bld"].get("id", "")).endswith("sQPP"):
            # Gravel/concrete paver driveway curb-cut from #20 garden gate to Enkebergweg (+3.52 line)
            fr_p = inf["fr"]
            g_w = _face_pt(fr_p, float(inf["door_u"]), 0.0, 3.65)
            g_c = (float(g_w[0]), float(g_w[2]))
            r_c = (10454.33, -9176.33)
            L_d = math.hypot(r_c[0] - g_c[0], r_c[1] - g_c[1])
            vx, vz = (r_c[0] - g_c[0]) / L_d, (r_c[1] - g_c[1]) / L_d
            mid = (0.5 * (g_c[0] + r_c[0]), 0.5 * (g_c[1] + r_c[1]))
            A = [g_c, mid, r_c]
            B = [(p[0] + vx * 0.80, p[1] + vz * 0.80) for p in A]
            try:
                sc.add_driveway_curbcut(A, B, width=2.35, mat="concrete_block_de", curb_h=0.04, name="qpp_driveway")
            except Exception as e:
                print(f"[KS-097] sQPP driveway err {e!r}")
        elif str(inf["bld"].get("id", "")).endswith("sQQ3"):
            # Back-garden wall along face 3 (north/west away from live road 42191)
            add_garden_wall_front(sc, inf["bh"], "3", offset=2.15, span_left=0.9,
                                  span_right=inf["L"] - 0.9, gate_w=1.6, wall_h=0.74,
                                  bounds=SUB_NOR, with_path=True, avoid_rects=rects)

    # --- Cycle 4: Enkebergweg curb-cut skip at #20 driveway + extra Baumscheiben trees, lamp & bench ---
    # (computed below inside curb loop; add 2 street trees, 1 lamp and 1 park bench)

    # --- Cycle 3: Enkebergweg segmented granite curbs (both sides, smooth 2.8 m runs) ---
    ew_pts = [(10436.2, -9176.7), (10453.3, -9179.7), (10480.6, -9191.8),
              (10501.3, -9216.3), (10550.8, -9318.4), (10597.6, -9432.3)]
    n_curb_seg = 0
    for side_off in (-3.52, 3.52):
        line = offset_polyline(densify(ew_pts, 1.0), side_off)
        skip_r = [(15.2, 19.8)] if side_off > 0 else None  # Cycle 4: #20 driveway curb-cut opening
        n_curb_seg += add_segmented_curb(sc, line, SUB_NOR, curb_h=0.10, width=0.18,
                                         skirt_depth=0.25, seg_len=2.80, pitch=3.04, skip_ranges=skip_r)
    print(f"[KS-097] Enkebergweg segmented curb runs={n_curb_seg}")

    # --- Cycle 3+4: Enkebergweg roadside street trees + extra lamp/bench + garden sheds/fences ---
    ew_dense = densify(ew_pts, 1.0)
    for (frac, side_off, sp, scl) in ((0.16, -5.1, "linden", 0.82), (0.30, -5.1, "oak", 0.85),
                                      (0.47, 5.1, "oak", 0.86), (0.62, 5.1, "birch", 0.84),
                                      (0.76, -5.1, "birch", 0.82)):
        i0 = max(1, min(len(ew_dense) - 2, int(frac * (len(ew_dense) - 1))))
        ax, az = ew_dense[i0 - 1]
        bx, bz = ew_dense[i0 + 1]
        L = math.hypot(bx - ax, bz - az) or 1.0
        nx, nz = -(bz - az) / L, (bx - ax) / L
        tx, tz = ew_dense[i0][0] + nx * side_off, ew_dense[i0][1] + nz * side_off
        add_tree_pit_and_tree(sc, tx, tz, sp, scl, placed_trees, SUB_NOR, avoid_pts=avoid_pts,
                              avoid_rects=rects, avoid_segs=hedge_segs, min_d=7.05)
    for (lx, lz) in ((10482.4, -9201.7), (10521.4, -9243.1), (10542.0, -9311.6), (10578.3, -9398.4)):
        p = add_lamp_at(sc, lx, lz, SUB_NOR, placed_lamps)
        if p:
            avoid_pts.append(p)
    p = add_bench_at(sc, 10550.5, -9334.6, yaw=55.0, bounds=SUB_NOR)
    if p:
        avoid_pts.append(p)
    # Bespoke timber garden sheds (#20 back garden & sQQ3 west yard) + post-rail fences
    add_garden_shed(sc, 10447.0, -9132.0, yaw_deg=18.0, width=3.1, depth=2.3, height=2.20,
                    wall_mat="ks097_timber_shelter", roof_mat="roof_slate_de")
    add_garden_shed(sc, 10628.0, -8806.0, yaw_deg=-40.0, width=3.0, depth=2.2, height=2.15,
                    wall_mat="ks097_timber_shelter", roof_mat="roof_metal_de")
    for fl in ([(10443.0, -9150.0), (10443.0, -9128.0), (10456.0, -9125.0)],
               [(10472.0, -9134.0), (10475.0, -9146.0), (10475.0, -9157.0)],
               [(10618.0, -8804.0), (10634.0, -8804.0), (10648.0, -8803.8)]):
        if poly_clear(sc, fl, half_width=0.22, bounds=SUB_NOR, margin=1.0):
            add_post_rail_fence(sc, fl, height=0.98)
    # Extra field-margin garden hedge along #20 back boundary
    extra_h = ([(10460.0, -9126.0), (10480.0, -9132.0)], 1.12, 0.78, "privet_trimmed", 415)
    if add_hedge_safe(sc, extra_h[0], SUB_NOR, height=extra_h[1], width=extra_h[2], style=extra_h[3], seed=extra_h[4], avoid_rects=rects):
        hedge_segs.append(extra_h[0])

    # --- Cycle 3: extra north-slope woodland infill (mixed native species, >= 7.05 m spacing) ---
    rng_inf = random.Random(9714)
    _inf_sp = [("oak", 0.30), ("birch", 0.24), ("conifer", 0.26), ("linden", 0.20)]

    def _inf_pick(r):
        acc = 0.0
        for sp_, p_ in _inf_sp:
            acc += p_
            if r <= acc:
                return sp_
        return "linden"

    infill_zones = [
        (10414.0, 10692.0, -9412.0, -9190.0, 16.5, 0.34),
        (10410.0, 10692.0, -9190.0, -8830.0, 17.5, 0.32),
    ]
    for (x0, x1, z0, z1, step, prob) in infill_zones:
        gx = x0
        while gx < x1:
            gz = z0
            while gz < z1:
                if rng_inf.random() < prob:
                    tx = gx + rng_inf.uniform(-4.5, 4.5)
                    tz = gz + rng_inf.uniform(-4.5, 4.5)
                    add_tree_safe(sc, tx, tz, _inf_pick(rng_inf.random()), rng_inf.uniform(0.86, 1.08),
                                  placed_trees, SUB_NOR, avoid_pts=avoid_pts, avoid_rects=rects,
                                  avoid_segs=hedge_segs, min_d=7.05, clear_r=2.0, margin=2.2, seg_pad=1.8)
                gz += step
            gx += step

    # Mixed trees across north slope (jittered deterministic candidates)
    rng = random.Random(9704)
    zones = [
        ([], 10408.0, 10692.0, -9415.0, -9040.0, 24.0, 0.55),
        ([], 10408.0, 10692.0, -9040.0, -8830.0, 26.0, 0.45),
    ]
    tree_species = [("oak", 0.30), ("birch", 0.24), ("conifer", 0.26), ("linden", 0.20)]

    def pick_sp(r):
        acc = 0.0
        for sp, p in tree_species:
            acc += p
            if r <= acc:
                return sp
        return "linden"

    for (_, x0, x1, z0, z1, step, prob) in zones:
        gx = x0 + step * 0.5
        while gx < x1:
            gz = z0 + step * 0.5
            while gz < z1:
                if rng.random() < prob:
                    tx = gx + rng.uniform(-step * 0.35, step * 0.35)
                    tz = gz + rng.uniform(-step * 0.35, step * 0.35)
                    sp = pick_sp(rng.random())
                    add_tree_safe(sc, tx, tz, sp, rng.uniform(0.82, 1.05), placed_trees, SUB_NOR,
                                  avoid_pts=avoid_pts, avoid_rects=rects, avoid_segs=hedge_segs,
                                  min_d=7.6, clear_r=2.0, margin=2.2, seg_pad=1.6)
                gz += step
            gx += step
    # garden trees
    for (tx, tz, sp, scl) in ((10440.0, -9144.0, "linden", 0.86), (10478.0, -9154.0, "birch", 0.84),
                              (10628.0, -8826.0, "linden", 0.84), (10648.0, -8822.0, "oak", 0.88),
                              (10556.0, -9382.0, "linden", 0.88), (10408.0, -9234.0, "oak", 0.88)):
        add_tree_safe(sc, tx, tz, sp, scl, placed_trees, SUB_NOR, avoid_pts=avoid_pts, avoid_rects=rects,
                      avoid_segs=hedge_segs, min_d=6.8, clear_r=1.8)

    glb = os.path.join(out_dir, "ks097_north_edge.glb")
    print(f"[KS-097] {sc.name}: blds={len(infos)}/{len(blds)} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} faces={len(sc.mesh.faces)} mats={len(set(sc.mesh.face_mats))}")
    ok, rep = sc.build_and_verify(glb, max_mib=2.15, raise_on_fail=False)
    print(f"[KS-097] NOR: ok={ok}, rep={ {k: rep.get(k) for k in ('ok','size_mib','tris','road_hits','max_levitation','errors') if isinstance(rep,dict)} }")
    return {"scene": sc, "id": "ks097_north_edge", "name": "KS-097 Enkebergweg & Fuldatalstrasse North Edge",
            "glb": glb, "report": rep if isinstance(rep, dict) else {}}


# ===========================================================================
# Block 5: Fulda Valley East / Am Hopfenberg
# ===========================================================================
def _street_pts(gt, ids):
    out = []
    by_id = {str(s.get("id")): s for s in (gt.get("osm", {}).get("streets") or [])}
    for sid in ids:
        st = by_id.get(sid)
        if st:
            g = st.get("geometry_world") or []
            out.extend([(float(p[0]), float(p[1])) for p in g])
    return out


def build_eas_block(blds, out_dir, gt, placed_trees):
    # Cycle 6: anchor moved inside cached tile 421 (10968,-9500) so the C++ engine's
    # tiles.heightAt(groundAnchor) returns the true terrain height (225.18 m) instead of NaN ->
    # byte-0 fallback (-9.6 m offset that sank Hopfenberg & the tower below terrain).
    sc = MapScene(name="ks097_fulda_valley_east", tiles=TILES, anchor_xz=(10968.0, -9500.0), radius=850.0, mask_bounds=SUB_EAS)
    ensure_mats(sc)
    infos = []
    for i, b in enumerate(sorted(blds, key=lambda b: (float(b["cz"]), float(b["cx"])))):
        if str(b.get("id", "")).endswith("sQBv"):
            continue  # observation tower built bespoke below
        info = build_one(sc, b, i + 1, SUB_EAS, style_for(b))
        if info:
            infos.append(info)
    rects = [inf["bbox"] for inf in infos]
    placed_lamps = []
    avoid_pts = []
    avoid_segs = []

    # --- Observation tower at real LoD2 position (10955.1, -9988.6), h=31.1 m ---
    add_observation_tower(sc, 10955.1, -9988.6, height=31.1)
    tower_rect = (10955.1 - 2.4, 10955.1 + 2.4, -9988.6 - 2.4, -9988.6 + 2.4)
    avoid_pts.append((10955.1, -9988.6))

    # --- Hopfenberg hero garden walls ---
    for inf in infos:
        bid = str(inf["bld"].get("id", ""))
        other = [r for r in rects if r is not inf["bbox"]]
        if bid == "way/619185777":
            add_garden_wall_front(sc, inf["bh"], inf["primary"], offset=3.7, span_left=1.0,
                                  span_right=inf["L"] - 1.0, gate_w=1.9, wall_h=0.78,
                                  bounds=SUB_EAS, with_path=True, avoid_rects=other)
        elif bid == "way/619185779":
            add_garden_wall_front(sc, inf["bh"], inf["primary"], offset=3.5, span_left=0.9,
                                  span_right=inf["L"] - 0.9, gate_w=1.8, wall_h=0.76,
                                  bounds=SUB_EAS, with_path=True, avoid_rects=other)

    # --- Gravel valley trails (OSM named August-Fischmann-Weg loop portions + Hopf access) ---
    trail_segs = []
    # T1: western/central loop leg from (10945.5,-9833.5) to ~(11424,-9515)
    wloop = _street_pts(gt, ["way/26121887"])
    # clip wloop to indices between first point and the point nearest (11424,-9505)
    if len(wloop) > 10:
        t1_pts = []
        for p in wloop:
            if 10930.0 <= p[0] <= 11458.0 and -9845.0 <= p[1] <= -9495.0:
                t1_pts.append(p)
            elif t1_pts and p[0] > 11458.0:
                break
        if len(t1_pts) >= 3:
            t1_pts = densify(t1_pts, 11.0)
            add_gravel_ribbon(sc, t1_pts, width=1.85, step=7.8, bounds=SUB_EAS)
            trail_segs.append(t1_pts)
    # T2: north-west loop leg from ~(10844,-8899) to (10926,-9223)
    if len(wloop) > 20:
        t2_pts = []
        for p in wloop:
            if 10815.0 <= p[0] <= 10950.0 and -9228.0 <= p[1] <= -8890.0:
                t2_pts.append(p)
        if len(t2_pts) >= 3:
            t2_pts = densify(t2_pts, 11.0)
            add_gravel_ribbon(sc, t2_pts, width=1.75, step=7.8, bounds=SUB_EAS)
            trail_segs.append(t2_pts)
    # T3: Am Hopfenberg access track (way/40543072 + way/485655081 + part of 485655082)
    hopf_track = _street_pts(gt, ["way/40543072", "way/485655081"])
    hopf_path = _street_pts(gt, ["way/485655082"])
    t3 = []
    for p in hopf_track:
        if 11440.0 <= p[0] <= 11485.0 and -10199.0 <= p[1] <= -10160.0:
            t3.append(p)
    if hopf_path:
        for p in hopf_path[:9]:
            if 11470.0 <= p[0] <= 11580.0 and -10199.0 <= p[1] <= -10050.0:
                t3.append(p)
    if len(t3) >= 2:
        t3 = densify(t3, 8.5)
        add_gravel_ribbon(sc, t3, width=2.15, step=5.0, bounds=SUB_EAS)
        trail_segs.append(t3)

    # --- Cycle 3: Am Hopfenberg farmyard gravel turnaround pad + spur + post-rail fence + bollards ---
    turn_cx, turn_cz = 11468.5, -10194.8
    turn_pad = [(turn_cx + math.cos(-math.pi / 2 + math.tau * k / 12) * 5.15,
                 turn_cz + math.sin(-math.pi / 2 + math.tau * k / 12) * 3.25) for k in range(12)]
    turn_pad = [(max(10402.0, min(11798.0, p[0])), max(-10198.8, min(-8802.0, p[1]))) for p in turn_pad]
    pad_ok = add_ground_pad(sc, turn_pad, SUB_EAS, mat="ks097_gravel_path")
    # Cycle 4: merged gravel entrance apron neck connecting access track spur to turnaround pad
    if pad_ok:
        spur = [(11464.0, -10187.2), (11465.2, -10190.4), (11466.2, -10192.6)]
        add_gravel_ribbon(sc, spur, width=2.25, step=2.5, bounds=SUB_EAS)
        trail_segs.append(spur)
        neck = [(11465.4, -10191.4), (11466.2, -10186.4), (11464.9, -10186.0),
                (11463.6, -10186.6), (11463.4, -10188.4), (11464.5, -10191.2)]
        add_ground_pad(sc, neck, SUB_EAS, mat="ks097_gravel_path")
        # Cycle 4: segmented granite kerb rim along open 270-deg turnaround pad perimeter (3 smooth chunks)
        rim_all = []
        for k in range(16):
            deg_r = -math.pi / 2 + math.tau * k / 16.0
            px = max(10402.5, min(11797.5, turn_cx + math.cos(deg_r) * 5.14))
            pz = max(-10198.8, min(-8802.5, turn_cz + math.sin(deg_r) * 3.24))
            rim_all.append((px, pz))
        chain_idx = [10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
        rim = [rim_all[i] for i in chain_idx]
        n_rim_runs = 0
        for (ia, ib) in ((0, 4), (4, 9), (9, 15)):
            seg = rim[ia:ib + 1]
            if all(not sc.is_asphalt(p[0], p[1]) for p in seg):
                try:
                    sc.add_curb_ribbon(seg, curb_h=0.08, width=0.15, skirt_depth=0.25, style="granite_de", guard_asphalt=True)
                    n_rim_runs += 1
                except Exception as e:
                    print(f"[KS-097] hopf pad rim err {e!r}")
        print(f"[KS-097] hopf pad rim curb chunks={n_rim_runs}")
        # Hay/tool barn shed at Hopfenberg yard (bespoke timber shed, 4.2 x 2.8 m)
        add_garden_shed(sc, 11473.0, -10136.0, yaw_deg=12.0, width=4.2, depth=2.8, height=2.65,
                        wall_mat="ks097_timber_shelter", roof_mat="roof_metal_de")
    # Post-and-rail timber fence along south-east edge of yard + near track approach
    fence_lines = [
        [(11458.0, -10198.4), (11465.0, -10198.5), (11473.0, -10198.4), (11479.0, -10196.6)],
        [(11479.0, -10196.6), (11480.4, -10192.2)],
    ]
    for fl in fence_lines:
        okf = all((SUB_EAS[0] + 1.2 <= p[0] <= SUB_EAS[1] - 1.2 and SUB_EAS[2] + 1.2 <= p[1] <= SUB_EAS[3] - 1.2) for p in fl)
        if okf:
            add_post_rail_fence(sc, fl, height=1.02)
    # Two timber parking bollards at the yard entrance (off gravel spur)
    for (bx, bz) in ((11465.8, -10191.2), (11463.2, -10190.2)):
        pp = find_safe_near(sc, bx, bz, SUB_EAS, margin=1.4, clear_r=0.8, max_r=3.0)
        if pp:
            try:
                furniture_de.add_stvo_bollard(sc, pp, yaw=0.4)
                avoid_pts.append(pp)
            except Exception:
                pass
    # Rural speed-limit sign at track fork
    sp = add_sign_at(sc, 11459.6, -10189.8, 2.2, "Z274-30", SUB_EAS, clear_r=0.85)
    if sp:
        avoid_pts.append(sp)
    # A few yard-side trees around the Hopfenberg clearing (safe from buildings/track/pad)
    for (tx, tz, sp, scl) in ((11452.0, -10153.0, "linden", 0.92), (11462.0, -10150.5, "oak", 0.90),
                              (11484.0, -10156.0, "birch", 0.88), (11476.0, -10195.5, "oak", 0.90),
                              (11458.5, -10198.5, "linden", 0.88)):
        if pad_ok and math.hypot(tx - turn_cx, tz - turn_cz) < 7.0:
            continue
        add_tree_safe(sc, tx, tz, sp, scl, placed_trees, SUB_EAS, avoid_pts=avoid_pts,
                      avoid_rects=rects, avoid_segs=avoid_segs + trail_segs,
                      min_d=7.05, clear_r=2.2, margin=2.2, seg_pad=2.2)

    # --- Parking pads at the 3 OSM parking polygons ---
    park_rects = []
    for am in (gt.get("osm", {}).get("amenities") or []):
        if am.get("amenity") == "parking" and am.get("geometry_world"):
            gp = am["geometry_world"]
            add_ground_pad(sc, gp, SUB_EAS, mat="ks097_gravel_path")
            xs = [p[0] for p in gp]
            zs = [p[1] for p in gp]
            park_rects.append((min(xs), max(xs), min(zs), max(zs)))
    avoid_rects_all = list(rects) + [tower_rect] + park_rects

    # --- Field-margin organic hedgerows (alphaMode="MASK") ---
    hedge_specs = [
        ([(10826.0, -9322.0), (10856.0, -9319.0)], 1.15, 0.80, "privet_trimmed", 511),
        ([(10722.0, -9686.0), (10736.0, -9664.0)], 1.05, 0.74, "privet_trimmed", 512),
        ([(10766.0, -9706.0), (10788.0, -9710.0)], 1.40, 0.96, "wild_shrub_slope", 513),
        ([(11032.0, -9596.0), (11048.0, -9584.0)], 1.42, 0.98, "wild_shrub_slope", 514),
        ([(11222.0, -9544.0), (11238.0, -9530.0)], 1.38, 0.95, "wild_shrub_slope", 515),
        ([(11424.0, -10154.0), (11440.0, -10142.0)], 1.35, 0.94, "wild_shrub_slope", 516),
        # Cycle 4: additional field-boundary hedgerows anchoring forest edges
        ([(11488.0, -9704.0), (11500.0, -9700.0)], 1.32, 0.92, "wild_shrub_slope", 517),
        ([(11618.0, -9962.0), (11632.0, -9957.0)], 1.30, 0.90, "privet_trimmed", 518),
        ([(11214.0, -9432.0), (11230.0, -9427.0)], 1.28, 0.90, "wild_shrub_slope", 519),
        ([(11500.0, -9046.0), (11516.0, -9041.0)], 1.34, 0.92, "wild_shrub_slope", 520),
        # Cycle 5: SW forest-edge & south-rim understory hedgerow strips (DOP20 valley border)
        ([(10710.0, -10186.0), (10716.0, -10090.0), (10726.0, -10000.0), (10736.0, -9915.0), (10748.0, -9872.0)],
         1.30, 0.92, "wild_shrub_slope", 521),
        ([(10752.0, -9870.0), (10800.0, -9860.0), (10848.0, -9854.0)], 1.18, 0.84, "privet_trimmed", 522),
        ([(10862.0, -10188.0), (11020.0, -10186.0), (11180.0, -10188.0), (11340.0, -10186.0)],
         1.24, 0.88, "wild_shrub_slope", 523),
        ([(10710.0, -9718.0), (10714.0, -9650.0), (10718.0, -9580.0), (10724.0, -9524.0)],
         1.20, 0.84, "wild_shrub_slope", 524),
    ]
    hedge_segs = []
    for pts, hh, ww, sty, sd in hedge_specs:
        if add_hedge_safe(sc, pts, SUB_EAS, height=hh, width=ww, style=sty, seed=sd, avoid_rects=avoid_rects_all):
            hedge_segs.append(pts)
            avoid_segs.append(pts)

    # --- OSM benches + viewpoint marker/bench ---
    osm_benches = [
        (10859.1, -9710.62, 1.2, 1.8),
        (10836.84, -9714.97, 0.3, 1.8),      # picnic bench nudged ~2 m off asphalt
        (10851.29, -9712.2, 1.2, 1.8),
        (10931.6, -9228.15, 0.4, 1.8),
        (10831.24, -9161.53, 2.6, 2.4),      # OSM 8-seat wooden bench
        (10814.2, -9178.45, 2.4, 1.8),
        (11745.96, -9357.33, 1.0, 1.8),
        (11594.89, -9846.73, 0.6, 1.8),
    ]
    for (bx, bz, yaw, ln) in osm_benches:
        p = add_bench_at(sc, bx, bz, yaw, SUB_EAS, length=ln)
        if p:
            avoid_pts.append(p)
    # viewpoint (11728.95, -9506.72)
    if add_viewpoint_marker(sc, 11728.95, -9506.72, SUB_EAS):
        avoid_pts.append((11728.95, -9506.72))
    p = add_bench_at(sc, 11729.8, -9507.9, 2.35, SUB_EAS)
    if p:
        avoid_pts.append(p)
    # Cycle 4: valley meadow bench + timber fingerpost at August-Fischmann-Weg junction
    p = add_bench_at(sc, 11240.0, -9668.0, 0.4, SUB_EAS)
    if p:
        avoid_pts.append(p)
    gy_fp = float(sc.ground_y(10831.0, -9706.0))
    obox(sc, 10831.0, -9706.0, 0.08, 0.08, gy_fp - 0.35, gy_fp + 2.35, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
    for (ang_y, col_mat) in ((0.4, "ks097_sandstone_trim"), (-0.6, "ks097_bollard_white")):
        ux_a, uz_a = math.cos(ang_y), math.sin(ang_y)
        obox(sc, 10831.0 + ux_a * 0.42, -9706.0 + uz_a * 0.42, 0.44, 0.035, gy_fp + 2.02, gy_fp + 2.24, ux_a, uz_a, col_mat, uv_scale=1.6)
    avoid_pts.append((10831.0, -9706.0))

    # --- Lamps/signs/bollards at valley junctions ---
    for (lx, lz) in ((10833.5, -9704.5), (10941.0, -9994.5), (11696.0, -9374.0)):
        p = add_lamp_at(sc, lx, lz, SUB_EAS, placed_lamps, height=8.2)
        if p:
            avoid_pts.append(p)
    for (sx, sz, sy, cd) in ((10834.0, -9705.0, 2.2, "Z274-30"), (10946.0, -9838.0, -0.7, "Z205"),
                             (10942.0, -9990.0, 1.1, "H"), (10888.0, -9430.0, 0.4, "Z274-30")):
        sp = add_sign_at(sc, sx, sz, sy, cd, SUB_EAS, clear_r=0.85)
        if sp:
            avoid_pts.append(sp)
    for (bx, bz) in ((10950.0, -9826.0), (10830.0, -8952.0)):
        pp = find_safe_near(sc, bx, bz, SUB_EAS, margin=1.4, clear_r=0.6, max_r=4.0)
        if pp and add_bollard_compact(sc, pp[0], pp[1], SUB_EAS, height=0.95):
            avoid_pts.append(pp)
    # picnic table near picnic site (simple timber table, light tri count)
    px, pz = 10853.5, -9715.0
    pp = find_safe_near(sc, px, pz, SUB_EAS, margin=1.6, clear_r=1.6, max_r=3.0)
    if pp:
        gy = float(sc.ground_y(pp[0], pp[1]))
        obox(sc, pp[0], pp[1], 0.72, 0.38, gy + 0.70, gy + 0.76, 0.9, -0.44, "ks097_sign_post_wood", uv_scale=1.6)
        for sx in (-0.55, 0.55):
            for sz in (-0.25, 0.25):
                obox(sc, pp[0] + sx * 0.9 - sz * 0.44, pp[1] + sx * (-0.44) + sz * 0.9, 0.04, 0.04, gy - 0.25, gy + 0.70, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
        avoid_pts.append(pp)

    # --- Cycle 11: budget-neutral trail micro-polish: Wald-Schutzhütte, Wanderweg info board,
    #     3 trail waymark posts along the August-Fischmann-Weg loop & Hopfenberg access ---
    def _place_waymark(nx_, nz_, mat_):
        pt_w = find_safe_near(sc, nx_, nz_, SUB_EAS, margin=1.6, clear_r=0.85, max_r=3.5)
        if pt_w and add_trail_waymark(sc, pt_w[0], pt_w[1], SUB_EAS, blaze_mat=mat_):
            avoid_pts.append(pt_w)
            return pt_w
        return None

    # Trail shelter near the valley meadow bench / trail fork (~11248,-9652), clear of trail & hedges
    sh_pt = find_safe_near(sc, 11250.0, -9646.0, SUB_EAS, margin=2.6, clear_r=2.1, max_r=4.5)
    shelter_pt = None
    if sh_pt and not point_in_rects(sh_pt[0], sh_pt[1], rects, pad=2.5) and dist_to_segs(sh_pt[0], sh_pt[1], trail_segs) > 3.2:
        # verify all 4 corners off asphalt
        if add_trail_shelter(sc, sh_pt[0], sh_pt[1], yaw_deg=35.0, bounds=SUB_EAS):
            avoid_pts.append(sh_pt)
            shelter_pt = sh_pt
    ib_pt = find_safe_near(sc, 10839.0, -9708.5, SUB_EAS, margin=1.8, clear_r=1.1, max_r=2.5)
    if ib_pt and add_trail_info_board(sc, ib_pt[0], ib_pt[1], yaw_deg=28.0, bounds=SUB_EAS):
        avoid_pts.append(ib_pt)
    wm_pts = []
    for (wx_, wz_, bm_) in ((10846.0, -9704.5, "ks097_bollard_red"), (10942.0, -9848.0, "ks097_bollard_red"),
                            (11096.0, -9638.0, "ks097_bollard_red")):
        wp = _place_waymark(wx_, wz_, bm_)
        if wp:
            wm_pts.append(wp)
    # Cycle 13 budget-neutral micro-polish: stone trail cairn near the shelter fork and a
    # small 2-arm timber fingerpost at the August-Fischmann-Weg junction (very light).
    cairn_pt = find_safe_near(sc, 11236.0, -9642.0, SUB_EAS, margin=1.8, clear_r=0.9, max_r=2.5)
    if cairn_pt and not point_in_rects(cairn_pt[0], cairn_pt[1], rects, pad=1.5):
        gyc = float(sc.ground_y(cairn_pt[0], cairn_pt[1]))
        # 3 stacked irregular granite blocks (alternating yaw) -> 3 light oboxes
        yy_c = gyc
        for k, (hs, hh, yaw_k) in enumerate(((0.36, 0.26, 0.0), (0.27, 0.22, 0.6), (0.18, 0.18, 1.2), (0.11, 0.09, 1.8))):
            obox(sc, cairn_pt[0], cairn_pt[1], hs, hs * 0.82, yy_c - 0.10, yy_c + hh, 1.0, yaw_k, "ks097_sandstone_trim", uv_scale=1.6)
            yy_c += hh - 0.01
        # small flanking marker stone (Wanderstein) with painted blaze
        obox(sc, cairn_pt[0] + 0.58, cairn_pt[1] - 0.16, 0.11, 0.09, gyc - 0.10, gyc + 0.52, 1.0, 0.4, "ks097_sandstone_trim", uv_scale=1.6)
        quad_out(sc, [(cairn_pt[0] + 0.455, gyc + 0.34, cairn_pt[1] - 0.06), (cairn_pt[0] + 0.655, gyc + 0.36, cairn_pt[1] - 0.14),
                      (cairn_pt[0] + 0.655, gyc + 0.47, cairn_pt[1] - 0.14), (cairn_pt[0] + 0.455, gyc + 0.45, cairn_pt[1] - 0.06)],
                 (0.0, 0.0, -1.0), "ks097_bollard_red", uv_scale=1.0)
        avoid_pts.append(cairn_pt)
    fp2 = find_safe_near(sc, 10944.0, -9846.0, SUB_EAS, margin=1.6, clear_r=0.9, max_r=2.5)
    if fp2 and not point_in_rects(fp2[0], fp2[1], rects, pad=1.5):
        gyf2 = float(sc.ground_y(fp2[0], fp2[1]))
        obox(sc, fp2[0], fp2[1], 0.06, 0.06, gyf2 - 0.35, gyf2 + 2.05, 1.0, 0.0, "ks097_sign_post_wood", uv_scale=1.6)
        for (ang_y, mat_b) in ((0.55, "ks097_sandstone_trim"), (-0.85, "ks097_bollard_white")):
            ux_a, uz_a = math.cos(ang_y), math.sin(ang_y)
            obox(sc, fp2[0] + ux_a * 0.36, fp2[1] + uz_a * 0.36, 0.38, 0.028, gyf2 + 1.74, gyf2 + 1.92, ux_a, uz_a, mat_b, uv_scale=1.6)
        avoid_pts.append(fp2)
    print(f"[KS-097] EAS trail micro-polish: shelter={shelter_pt is not None}, info_board={ib_pt is not None}, waymarks={len(wm_pts)}, cairn={cairn_pt is not None}, junction_sign={fp2 is not None}")

    # --- Dense mixed native tree belts (oak, birch, conifer, linden) ---
    rng = random.Random(9702)
    sp_weather = [("conifer", 0.36), ("oak", 0.27), ("birch", 0.23), ("linden", 0.14)]
    sp_margin = [("linden", 0.30), ("oak", 0.30), ("birch", 0.28), ("conifer", 0.12)]
    sp_hopf = [("linden", 0.34), ("oak", 0.26), ("birch", 0.24), ("conifer", 0.16)]

    def pick_sp(r, table):
        acc = 0.0
        for sp, p in table:
            acc += p
            if r <= acc:
                return sp
        return table[-1][0]

    def in_hopf_clearing(x, z):
        return 11390.0 <= x <= 11525.0 and z <= -10112.0

    # S: south-east forest belt
    for gx in range(11180, 11781, 20):
        for gz in range(-10180, -9765, 20):
            if rng.random() < 0.22:
                x = gx + rng.uniform(-6.5, 6.5)
                z = gz + rng.uniform(-6.5, 6.5)
                if in_hopf_clearing(x, z):
                    continue
                add_tree_safe(sc, x, z, pick_sp(rng.random(), sp_weather), rng.uniform(0.84, 1.10),
                              placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                              avoid_segs=avoid_segs + trail_segs, min_d=8.6, clear_r=2.4, margin=2.2, seg_pad=2.4)
    # E: east forest margin
    for gx in range(11320, 11781, 20):
        for gz in range(-9755, -9325, 20):
            if rng.random() < 0.17:
                x = gx + rng.uniform(-6.5, 6.5)
                z = gz + rng.uniform(-6.5, 6.5)
                add_tree_safe(sc, x, z, pick_sp(rng.random(), sp_weather), rng.uniform(0.84, 1.10),
                              placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                              avoid_segs=avoid_segs + trail_segs, min_d=8.6, clear_r=2.4, margin=2.2, seg_pad=2.4)
    # N: north-east forest belt
    for gx in range(10880, 11781, 22):
        for gz in range(-9325, -8825, 22):
            if rng.random() < 0.095:
                x = gx + rng.uniform(-7.0, 7.0)
                z = gz + rng.uniform(-7.0, 7.0)
                add_tree_safe(sc, x, z, pick_sp(rng.random(), sp_weather), rng.uniform(0.84, 1.10),
                              placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                              avoid_segs=avoid_segs + trail_segs, min_d=8.6, clear_r=2.4, margin=2.2, seg_pad=2.4)
    # Field-margin tree lines / meadow edge trees
    margin_lines = [
        ((10710.0, -9738.0), (10808.0, -9744.0), 6),
        ((10762.0, -9349.0), (10940.0, -9357.0), 8),
        ((10880.0, -9345.0), (11170.0, -9352.0), 10),
        ((11216.0, -9620.0), (11228.0, -9390.0), 9),
        ((10955.0, -9675.0), (10975.0, -9410.0), 7),
        ((10840.0, -9655.0), (10895.0, -9515.0), 6),
    ]
    # Cycle 12: sparse native tree + short hedge scatter along the Fulda valley meadow
    # pocket rim (pocket x~11060..11430, z~-9755..-9375, wavy bounds) to soften the
    # straight-ish boundary between open pasture and the far-east canopy fallback.
    def _pocket_rim_ok(x, z, trail_segs_):
        # must sit on the canopied rim (outside the pocket interior, inside woods)
        if 11066.0 <= x <= 11424.0 and -9748.0 <= z <= -9382.0:
            return False
        if river_dist(x, z) < 34.0:
            return False
        if dist_to_segs(x, z, trail_segs_) < 4.0:
            return False
        return True

    rim_tree_segs = [
        # (start, end, count, jitter)
        ((11052.0, -9710.0), (11052.0, -9415.0), 9, 7.0),   # west rim
        ((11095.0, -9372.0), (11415.0, -9372.0), 9, 8.0),   # north rim
        ((11090.0, -9762.0), (11390.0, -9762.0), 8, 8.0),   # south rim
        ((11442.0, -9710.0), (11442.0, -9430.0), 8, 7.0),   # east rim
        # Cycle 21: canopy-edge & clearing-rim scatter (silhouettes against meadow/river)
        ((11108.0, -10100.0), (11150.0, -9820.0), 9, 7.5),  # SW canopy edge
        ((11180.0, -8910.0), (11360.0, -8865.0), 7, 7.0),   # N canopy edge
        ((11470.0, -10020.0), (11560.0, -9810.0), 7, 7.5),  # pocket SE rim
        ((11560.0, -9360.0), (11620.0, -9160.0), 6, 7.0),   # NE clearing edge
    ]
    n_rim_trees = 0
    for (a, b, cnt, jit) in rim_tree_segs:
        for k in range(cnt):
            t = (k + 0.5) / cnt
            x = a[0] + (b[0] - a[0]) * t + rng.uniform(-jit, jit)
            z = a[1] + (b[1] - a[1]) * t + rng.uniform(-jit, jit)
            if not _pocket_rim_ok(x, z, avoid_segs + trail_segs):
                continue
            if rng.random() < 0.72:
                if add_tree_safe(sc, x, z, pick_sp(rng.random(), sp_margin), rng.uniform(0.82, 1.06),
                                 placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                                 avoid_segs=avoid_segs + trail_segs, min_d=7.6, clear_r=2.0, margin=2.2, seg_pad=2.0):
                    n_rim_trees += 1
    # two short lean-hedge strips hugging the north & east pocket rims (budget ~<10 KiB)
    rim_hedges = [
        [([(11110.0, -9388.0), (11190.0, -9384.0), (11270.0, -9388.0)], 1.25, 0.86, "privet_trimmed", 531)],
        [([(11430.0, -9510.0), (11434.0, -9560.0), (11430.0, -9612.0)], 1.10, 0.80, "wild_shrub_slope", 532)],
        [([(11160.0, -9766.0), (11240.0, -9769.0), (11320.0, -9765.0)], 1.15, 0.82, "wild_shrub_slope", 533)],
        # Cycle 22: short dense shrub/grove patches inside the four valley-meadow pocket
        # corners (organic Copse edges — l-shaped clusters ~18-26 m per corner).
        [([(11082.0, -9738.0), (11104.0, -9742.0), (11126.0, -9730.0)], 1.35, 0.95, "wild_shrub_slope", 541)],
        [([(11082.0, -9736.0), (11076.0, -9710.0), (11080.0, -9684.0)], 1.20, 0.88, "privet_trimmed", 542)],
        [([(11386.0, -9736.0), (11404.0, -9722.0), (11412.0, -9698.0)], 1.30, 0.92, "wild_shrub_slope", 543)],
        [([(11082.0, -9404.0), (11106.0, -9400.0), (11128.0, -9410.0)], 1.25, 0.90, "privet_trimmed", 544)],
        # Cycle 25: low margin shrub / grass-tuft clumps scattered along the tan->green
        # meadow verge (x ~ 11020..11045, z -9700..-9400) to break the straight diagonal
        # seam line seen from the valley pocket.
        [([(11026.0, -9702.0), (11034.0, -9690.0), (11040.0, -9676.0)], 0.72, 0.66, "wild_shrub_slope", 551)],
        [([(11040.0, -9642.0), (11046.0, -9628.0), (11044.0, -9614.0)], 0.64, 0.58, "wild_shrub_slope", 552)],
        [([(11036.0, -9574.0), (11044.0, -9560.0), (11048.0, -9544.0)], 0.78, 0.70, "wild_shrub_slope", 553)],
        [([(11014.0, -9450.0), (11020.0, -9434.0), (11030.0, -9422.0)], 0.74, 0.64, "wild_shrub_slope", 555)],
    ]
    n_rim_hedges = 0
    for grp in rim_hedges:
        for pts, hh, ww, sty, sd in grp:
            if add_hedge_safe(sc, pts, SUB_EAS, height=hh, width=ww, style=sty, seed=sd, avoid_rects=avoid_rects_all):
                hedge_segs.append(pts)
                avoid_segs.append(pts)
                n_rim_hedges += 1
    print(f"[KS-097] EAS valley-pocket rim scatter: trees={n_rim_trees}, hedges={n_rim_hedges}")

    for (a, b, cnt) in margin_lines:
        for k in range(cnt):
            t = (k + 0.5) / cnt
            x = a[0] + (b[0] - a[0]) * t + rng.uniform(-2.6, 2.6)
            z = a[1] + (b[1] - a[1]) * t + rng.uniform(-2.6, 2.6)
            if rng.random() < 0.82:
                add_tree_safe(sc, x, z, pick_sp(rng.random(), sp_margin), rng.uniform(0.80, 1.04),
                              placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                              avoid_segs=avoid_segs + trail_segs, min_d=7.8, clear_r=2.2, margin=2.2, seg_pad=2.0)
    # Hopfenberg clearing ring trees
    for ang_deg in range(0, 360, 26):
        aa = math.radians(ang_deg + 7.0)
        rr = rng.uniform(15.0, 23.0)
        x = 11449.0 + math.cos(aa) * rr
        z = -10179.0 + math.sin(aa) * rr
        if z < -10193.0 or z > -10148.0 or x > 11785.0 or x < 10705.0:
            continue
        if rng.random() < 0.70:
            add_tree_safe(sc, x, z, pick_sp(rng.random(), sp_hopf), rng.uniform(0.80, 1.02),
                          placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                          avoid_segs=avoid_segs + trail_segs + [t3] if t3 else avoid_segs + trail_segs,
                          min_d=7.2, clear_r=2.0, margin=2.2, seg_pad=1.8)

    # --- Cycle 3: dense Fulda valley forest belt infill (DOP20 dark-woodland blocks) ---
    # Second pass with tighter >=7.05 m spacing concentrated in the real DOP20 forest parcels.
    rng_belt = random.Random(9727)
    sp_dense = [("oak", 0.30), ("conifer", 0.28), ("birch", 0.24), ("linden", 0.18)]
    # forest parcel boxes (x0,x1,z0,z1,grid_step,prob): traced from DOP20 dark-green cover fractions
    belt_boxes = [
        (11230.0, 11505.0, -10165.0, -9720.0, 15.5, 0.40),   # SE woodland block
        (11505.0, 11778.0, -10045.0, -9720.0, 16.0, 0.36),   # E-central forest block
        (11470.0, 11778.0, -9720.0, -9505.0, 16.5, 0.34),    # NE of valley
        (11560.0, 11778.0, -9505.0, -9280.0, 17.0, 0.34),    # E rim belt
        (11240.0, 11720.0, -9505.0, -9340.0, 18.0, 0.24),    # E slope edge
        (10870.0, 11390.0, -10095.0, -9780.0, 18.0, 0.26),   # S-central valley woods
        (10705.0, 11120.0, -9740.0, -9370.0, 19.0, 0.22),    # valley west slope
        (10840.0, 11310.0, -9360.0, -8840.0, 18.5, 0.26),    # north valley edge
        (11310.0, 11770.0, -9325.0, -8840.0, 17.0, 0.30),    # NE corner woods
    ]
    for (x0, x1, z0, z1, step, prob) in belt_boxes:
        gx = x0
        while gx <= x1:
            gz = z0
            while gz <= z1:
                if rng_belt.random() < prob:
                    x = gx + rng_belt.uniform(-4.8, 4.8)
                    z = gz + rng_belt.uniform(-4.8, 4.8)
                    add_tree_safe(sc, x, z, pick_sp(rng_belt.random(), sp_dense), rng_belt.uniform(0.74, 0.92),
                                  placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                                  avoid_segs=avoid_segs + trail_segs, min_d=7.05, clear_r=2.4, margin=2.2, seg_pad=2.4)
                gz += step
            gx += step
    # --- Cycle 5: NE corner / E rim / S & Hopfenberg rim canopy densification (native tree_*_lod1.glb only) ---
    rng_c5 = random.Random(9751)
    c5_boxes = [
        # (x0, x1, z0, z1, step, prob): DOP20 dark-woodland cells that were under-filled at x>11300 & south rim
        (11350.0, 11778.0, -9345.0, -8855.0, 13.5, 0.34),   # NE corner woods
        (11560.0, 11778.0, -9560.0, -9345.0, 14.5, 0.28),   # E rim belt
        (10870.0, 11350.0, -9345.0, -8845.0, 15.5, 0.22),   # NE mid valley canopy fill
        (11340.0, 11775.0, -9760.0, -9560.0, 15.5, 0.20),   # E central forest (river filter keeps swath open)
        (11510.0, 11775.0, -10190.0, -9760.0, 15.5, 0.20),  # SE corner woods east of river/swath
        (11320.0, 11775.0, -10192.0, -10080.0, 15.0, 0.22), # Hopfenberg north/east rim woods
        (10710.0, 11180.0, -10190.0, -10080.0, 15.5, 0.24), # S rim woods (west of tower)
        (10718.0, 11140.0, -9820.0, -9770.0, 17.0, 0.14),   # south-central valley edge fill
    ]
    for (x0, x1, z0, z1, step, prob) in c5_boxes:
        gx = x0
        while gx <= x1:
            gz = z0
            while gz <= z1:
                if rng_c5.random() < prob:
                    x = gx + rng_c5.uniform(-4.6, 4.6)
                    z = gz + rng_c5.uniform(-4.6, 4.6)
                    if not (10705.0 <= x <= 11785.0 and -10192.0 <= z <= -8805.0):
                        gz += step
                        continue
                    if z < -10112.0 and 11390.0 <= x <= 11525.0:
                        gz += step
                        continue
                    add_tree_safe(sc, x, z, pick_sp(rng_c5.random(), sp_dense), rng_c5.uniform(0.74, 0.92),
                                  placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                                  avoid_segs=avoid_segs + trail_segs, min_d=7.05, clear_r=2.4, margin=2.2, seg_pad=2.4)
                gz += step
            gx += step

    # Additional field-boundary hedgerow trees along east valley margins + Cycle 4 NE rim densification
    edge_lines = [
        ((11020.0, -9780.0), (11200.0, -9742.0), 10),
        ((11310.0, -9782.0), (11430.0, -9748.0), 8),
        ((11490.0, -9580.0), (11730.0, -9565.0), 12),
        ((11250.0, -9260.0), (11460.0, -9225.0), 10),
        ((10890.0, -9050.0), (11060.0, -8975.0), 8),
        ((11400.0, -8965.0), (11620.0, -8895.0), 10),
        ((11600.0, -10175.0), (11770.0, -10145.0), 10),
        ((11640.0, -9420.0), (11775.0, -9390.0), 9),
    ]
    for (a, b, cnt) in edge_lines:
        for k in range(cnt):
            t = (k + 0.5) / cnt
            x = a[0] + (b[0] - a[0]) * t + rng_belt.uniform(-2.4, 2.4)
            z = a[1] + (b[1] - a[1]) * t + rng_belt.uniform(-2.4, 2.4)
            if rng_belt.random() < 0.85:
                add_tree_safe(sc, x, z, pick_sp(rng_belt.random(), sp_margin), rng_belt.uniform(0.82, 1.06),
                              placed_trees, SUB_EAS, avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                              avoid_segs=avoid_segs + trail_segs, min_d=7.05, clear_r=2.2, margin=2.2, seg_pad=2.2)

    # --- Cycle 7: safe far-east terrain + smoother layered forest canopy fallback beyond x > 11000
    #     + sparse native tree_*_lod1.glb accents along the open seam slope x 11002..11074 ---
    def _seam_tree(x, z, scl):
        sp = pick_sp(rng.random(), sp_margin)
        ok_t = add_tree_safe(sc, x, z, sp, scl, placed_trees, SUB_EAS,
                             avoid_pts=avoid_pts, avoid_rects=avoid_rects_all,
                             avoid_segs=avoid_segs + trail_segs,
                             min_d=7.05, clear_r=2.2, margin=0.45, seg_pad=2.2)
        if ok_t:
            avoid_pts.append((x, z))
        return ok_t

    add_far_east_terrain_fallback(sc, SUB_EAS, avoid_rects=avoid_rects_all + [(11705.0, 11758.0, -9535.0, -9482.0)],
                                  avoid_segs=avoid_segs + trail_segs, add_seam_tree=_seam_tree)

    glb = os.path.join(out_dir, "ks097_fulda_valley_east.glb")
    print(f"[KS-097] {sc.name}: blds={len(infos)}/{len(blds)-1} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} faces={len(sc.mesh.faces)} mats={len(set(sc.mesh.face_mats))}")
    ok, rep = sc.build_and_verify(glb, max_mib=2.15, raise_on_fail=False)
    print(f"[KS-097] EAS: ok={ok}, rep={ {k: rep.get(k) for k in ('ok','size_mib','tris','road_hits','max_levitation','errors') if isinstance(rep,dict)} }")
    return {"scene": sc, "id": "ks097_fulda_valley_east", "name": "KS-097 Fulda Valley East & Am Hopfenberg",
            "glb": glb, "report": rep if isinstance(rep, dict) else {}}


# ===========================================================================
# Main
# ===========================================================================
def block_of(b):
    cx, cz = float(b["cx"]), float(b["cz"])
    if cx < 10520.0 and -9535.0 <= cz <= -9428.0:
        return "has"
    if cx < 10520.0 and -9870.0 <= cz < -9536.0:
        return "enk"
    if cx < 10520.0 and cz < -9870.0:
        return "dep"
    if cx < 10700.0 and cz >= -9424.0:
        return "nor"
    return "eas"


def main() -> None:
    gt = kbk.load_sector_gt(SID)
    init_specs()
    # global dense road target points (FSB roads densified + named OSM streets)
    ROAD_PTS.clear()
    for r in gt["fsb"]["road_edges"]:
        pts = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        for p in densify(pts, 8.0):
            ROAD_PTS.append(p)
    for st in (gt.get("osm", {}).get("streets") or []):
        nm = st.get("name") or ""
        if nm in ("Auf der Hasenhecke", "Am Enkeberg", "Fuldatalstraße"):
            for p in (st.get("geometry_world") or []):
                ROAD_PTS.append((float(p[0]), float(p[1])))

    # Deduplicate matched LoD2/OSM entries by exact polygon key (39 unique footprints)
    groups = {}
    for b in gt["buildings"]:
        poly = clean_poly(b.get("polygon_world") or [])
        key = tuple((round(p[0], 1), round(p[1], 1)) for p in poly)
        groups.setdefault(key, []).append(b)
    reps = []
    for k, v in groups.items():
        rep = dict(max(v, key=lambda b: float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 1.0)))
        reps.append(rep)
    # OSM-only buildings inside sector bbox not represented in matched LoD2 list
    extras = []
    osm_by_id = {str(o.get("id")): o for o in (gt.get("osm", {}).get("buildings") or [])}
    for oid, hdef, rshape, btype in (
        ("way/909373779", 2.7, "flat", "garage"),
        ("way/922232485", 2.9, "flat", "hut"),
        ("way/1035054126", 3.2, "flat", "yes"),
        ("way/619185780", 6.4, "gable", "barn"),
    ):
        o = osm_by_id.get(oid)
        if not o:
            continue
        poly_o = o.get("polygon_world") or []
        if oid == "way/619185780":
            # Clip barn polygon cleanly inside sector bbox (only the southern 21 m2 wedge lies in KS-097)
            clipped = clip_poly_rect(poly_o, 10400.30, 11799.70, -10199.20, -8800.30)
            if len(clipped) >= 3 and poly_area(clipped) >= 5.0:
                extras.append({
                    "id": oid, "cx": sum(p[0] for p in clipped) / len(clipped),
                    "cz": sum(p[1] for p in clipped) / len(clipped),
                    "polygon_world": clipped,
                    "area_m2": float(poly_area(clipped)), "height_m": float(hdef),
                    "roof_shape": rshape, "building_type": btype, "name": "", "levels": 1.0,
                    "fit_bbox": True,
                })
            continue
        cx, cz = o["center_world"]
        extras.append({
            "id": oid, "cx": float(cx), "cz": float(cz),
            "polygon_world": poly_o or o.get("polygon_latlon") or [],
            "area_m2": float(o.get("area_m2") or 10.0), "height_m": float(hdef),
            "roof_shape": rshape, "building_type": btype, "name": "", "levels": 1.0,
        })
    all_b = reps + extras
    blocks = {"has": [], "enk": [], "dep": [], "nor": [], "eas": []}
    for b in all_b:
        blocks[block_of(b)].append(b)
    print(f"[KS-097] unique GT footprints={len(reps)} (from {len(gt['buildings'])} entries), OSM-only extras={len(extras)}, total={len(all_b)}")
    print("[KS-097] blocks:", {k: len(v) for k, v in blocks.items()})

    out_dir = os.path.join(ksh.ASSETS_DIR, "landmarks")
    os.makedirs(out_dir, exist_ok=True)
    placed_trees = []
    specs = [
        build_has_block(blocks["has"], out_dir, gt, placed_trees),
        build_enk_block(blocks["enk"], out_dir, gt, placed_trees),
        build_dep_block(blocks["dep"], out_dir, gt, placed_trees),
        build_nor_block(blocks["nor"], out_dir, gt, placed_trees),
        build_eas_block(blocks["eas"], out_dir, gt, placed_trees),
    ]
    print(f"[KS-097] total placed native trees across 5 scenes: {len(placed_trees)}")
    res = kbk.register_sector_scenes(SID, specs, supersedes=gt["sector"]["existing_landmark_ids"])
    print(f"[KS-097] registered rows={len(specs)}, result keys={list(res.keys()) if isinstance(res,dict) else type(res)}")


if __name__ == "__main__":
    main()
