#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-098 -- Wolfsanger Sued / Sandershausen Edge (Tier 3) Cycle 3 Builder.

Splits KS-098 ([10400, 11800] x [-8800, -7800]) into 6 lean, strictly disjoint sub-block GLBs
(each <= 2.20 MiB, shared PBR palette <= 256 px textures, lean bump-framed fenestration):
  1. ks098_w1_fuchs       -- [10400,10715] x [-8400,-7800]: Sandershausen West, Autoservice Fuchs,
                             Wuest Fahrzeuge, bespoke stone chapel (bright verdigris copper spire,
                             sandstone quoins/window surrounds, cleared west approach),
                             Spiekershaeuser / Hauptstrasse / Hannoversche Str corners, curbs, stops, cars, trees.
  2. ks098_w2_mitte       -- [10715,10850] x [-8400,-7800]: Sandershausen Mitte, Zahnarztpraxis,
                             Spiekershaeuser Strasse bus shelter + pylons, curbs, hedges, parked cars, mixed trees.
  3. ks098_w3_nord        -- [10850,11000] x [-8400,-7800]: Sandershausen Nord, 18.4 m apartment block,
                             Fuldablick bus stop on the road shoulder (engine clearTrees vista),
                             4-storey blocks, Fuldablick + Am Dachsacker curbs, cars, trees.
  4. ks098_e1_gewerbe_w   -- [11000,11190] x [-8400,-7800]: East commercial strip, 23.7 m + 18.3 m towers,
                             Alte Strasse hall cluster, mixed trees.
  5. ks098_e2_gewerbe_o   -- [11190,11800] x [-8400,-7800]: East logistics park, bespoke clipped
                             white hall (way/189261644), 1462 m2 hall, 19.2 m tower, openinverter shed.
  6. ks098_n_fulda        -- [10400,11800] x [-8800,-8400]: Fulda floodplain, Fuldaschleuse Wolfsanger
                             (light-grey concrete weir platform avoiding the access road, west-bank
                             stepped viewing apron, raised lock chamber walls with bright yellow/white
                             safety railings, steel lifting-gantry towers over head & tail mitre gates,
                             4 tall red/white maritime signal masts, weir footbridge, light-grey pier
                             copings, aerated white weir nappe, pump house).
                             NO opaque river-wide water sheets over the Fulda river -- the live engine
                             water surface (COVER_WATER cells at z -8543..-8487) renders reflections
                             upstream/downstream around the three piers.

All in-bounds LoD2/OSM footprints >= 10 m2 are covered (edge-clipped to the sector bbox, cliff-split
at x=11000; small sheds/garages built as single-storey flat-roof utility volumes).
All native trees are registered with true mixed species (oak / linden / birch / conifer).
Strictly ASCII / English.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Pre-import Blender's native numpy & PIL (py3.13) before ksh prepends venv (py3.14) site-packages
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
from mapkit import MapScene, w2b, b2w, furniture_de
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn
from mapkit.terrain_math import is_asphalt as _tm_is_asphalt
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
import kassel_builder_kit as kbk

SECTOR_ID = "KS-098"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-098"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

# Shared compact wall palette: 3 textured plasters + zero-texture solid pastels
WALL_PBR = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"]
WALL_SOLID = [
    "PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
    "SandstoneBuffDE", "ConcreteLightDE",
]
SHOP_NAMES = [
    "BACKEREI", "APOTHEKE", "BLUMENHAUS", "AUTOTEILE",
    "WERKSTATT", "REIFEN", "KONDITOREI", "DROGERIE", "CAFE", "SPORT",
]
VALID_TREES = ("oak", "linden", "birch", "conifer")
_BLOCK_TEX_CACHE = None


def _prepare_block_tex_cache(block_key, tight=True):
    """Select a KS-098-local optimized texture cache (Cycle 4: shared compact texture/signage plan).
    - Alpha PNGs pre-resized with NEAREST (crisp 0/255 alpha, tiny PNG) so the GLB compactor does not
      antialias them into 3-4x larger PNGs: STVO atlas 512x256, leaf mask & shrub card 256x256.
    - Opaque furniture signage PNG/JPEG pre-shrunk (160-192 px) to save 20-30 KiB per block.
    - All other base cache files symlinked; Poly Haven PBR caps handled by register_mats(tex_max=...).
    Must be called BEFORE MapScene(...) so MaterialBank + furniture_de bind to this cache."""
    global _BLOCK_TEX_CACHE
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    target_dir = base_cache
    if tight:
        tight_dir = os.path.join(SDIR, "build", "tex_cache_opt")
        os.makedirs(tight_dir, exist_ok=True)
        from PIL import Image as _PILIm
        opt_alpha = {
            "mk_stvo_signs_atlas.png": (512, 256),
            "mk_botanical_privet_leaf_mask.png": (160, 160),
            "furnde_v2_planter_shrub_card.png": (160, 160),
        }
        opt_png = {
            "furnde_h_pylon_sign.png": (160, 160),
            "furnde_nvv_timetable_sign.png": (144, 216),
            "furnde_nvv_sub_sign.png": (192, 54),
            "furnde_nvv_vitrine_sign.png": (144, 192),
            "furnde_v2_post_leerung_plate.png": (192, 77),
            "furnde_v2_post_horn_sign.png": (144, 144),
            "furnde_parkschein_screen_sign.png": (144, 180),
            "furnde_v2_glass_bank_labels.png": (192, 64),
        }
        opt_jpg = {
            "furnde_timber.jpg": (160, 160),
            "furnde_v2_planter_soil.jpg": (144, 144),
            "mk_bordstein_granit_de_diff.jpg": (144, 144),
            "mk_bordstein_granit_de_nor.jpg": (144, 144),
            "mk_bordstein_granit_de_rough.jpg": (144, 144),
        }
        cached_names = set(opt_alpha) | set(opt_png) | set(opt_jpg)
        for fname, (nw, nh) in opt_alpha.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(tight_dir, fname)
            if os.path.exists(src_p):
                try:
                    im = _PILIm.open(src_p).convert("RGBA")
                    if im.size != (nw, nh):
                        im = im.resize((nw, nh), _PILIm.Resampling.NEAREST)
                    im.save(dst_p, format="PNG", optimize=True)
                except Exception as e:
                    print("[tex] alpha warn:", fname, e)
        for fname, (nw, nh) in opt_png.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(tight_dir, fname)
            if os.path.exists(src_p):
                try:
                    im = _PILIm.open(src_p).convert("RGB")
                    if max(im.size) > max(nw, nh):
                        im = im.resize((nw, nh), _PILIm.Resampling.LANCZOS)
                    im.save(dst_p, format="PNG", optimize=True)
                except Exception as e:
                    print("[tex] png warn:", fname, e)
        for fname, (nw, nh) in opt_jpg.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(tight_dir, fname)
            if os.path.exists(src_p):
                try:
                    im = _PILIm.open(src_p).convert("RGB")
                    if max(im.size) > max(nw, nh):
                        im = im.resize((nw, nh), _PILIm.Resampling.LANCZOS)
                    im.save(dst_p, format="JPEG", quality=82, optimize=True, progressive=False, subsampling=2)
                except Exception as e:
                    print("[tex] jpg warn:", fname, e)
        try:
            for fn in os.listdir(base_cache):
                if fn in cached_names:
                    continue
                src_p = os.path.join(base_cache, fn)
                dst_p = os.path.join(tight_dir, fn)
                if not os.path.exists(dst_p):
                    try:
                        os.symlink(src_p, dst_p)
                    except FileExistsError:
                        pass
        except Exception as e:
            print("[tex] symlink warn:", e)
        # Cycle 5: compact 96x128 RGBA riparian reed/sedge blade card (alpha MASK) for lock shoreline
        try:
            from PIL import ImageDraw as _PILImDraw
            rng_r = random.Random(9825)
            rw, rh = 96, 128
            rim = _PILIm.new("RGBA", (rw, rh), (0, 0, 0, 0))
            rdr = _PILImDraw.Draw(rim)
            blades = 18
            for b_i in range(blades):
                bx = rng_r.uniform(12, rw - 12)
                bh_ = rng_r.uniform(rh * 0.55, rh * 0.96)
                lean = rng_r.uniform(-22.0, 22.0)
                g = rng_r.randint(64, 128)
                col = (int(g * 0.62), g, int(g * 0.36), 255) if b_i % 5 else (132, 122, 62, 255)
                pts_l = []
                for k in range(7):
                    u_ = k / 6.0
                    xx = bx + lean * (u_ ** 1.6) + 4.0 * math.sin(u_ * 3.4 + b_i)
                    yy = rh - 2.0 - bh_ * u_
                    pts_l.append((xx, yy))
                wbase = rng_r.uniform(2.6, 4.4)
                for k in range(len(pts_l) - 1):
                    wcur = max(1, int(round(wbase * (1.0 - 0.72 * k / 6.0))))
                    rdr.line([pts_l[k], pts_l[k + 1]], fill=col, width=wcur)
                if b_i % 4 == 0:
                    ex, ey = pts_l[-1]
                    rdr.ellipse([ex - 2, ey - 5, ex + 2, ey + 2], fill=(146, 128, 68, 255))
            rim.save(os.path.join(tight_dir, "ks098_reed_sedge_mask.png"), format="PNG", optimize=True)
        except Exception as e:
            print("[tex] reed warn:", e)
        target_dir = tight_dir
    _BLOCK_TEX_CACHE = target_dir
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != target_dir:
        _mk_core.TEX_CACHE_DIR = target_dir
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != target_dir:
        _mk_furn.TEX_CACHE_DIR = target_dir
    if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    return target_dir


def register_mats(scene, tex_max=176):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RoofMetalLightDE", (0.64, 0.66, 0.68), 0.55, 0.35, 0.30),
        ("LockWaterDE", (0.08, 0.17, 0.21), 0.14, 0.0, 0.45),
        ("LockGateSteelDE", (0.15, 0.24, 0.20), 0.52, 0.35, 0.30),
        ("CopperPatinaDE", (0.43, 0.71, 0.61), 0.64, 0.12, 0.25),
        ("CopperLightPatinaDE", (0.58, 0.85, 0.73), 0.58, 0.15, 0.28),
        ("GoldFinialDE", (0.88, 0.72, 0.28), 0.42, 0.55, 0.40),
        ("SafetyYellowDE", (0.96, 0.74, 0.07), 0.42, 0.12, 0.32),
        ("WhiteEnamelDE", (0.93, 0.94, 0.94), 0.48, 0.05, 0.30),
        ("WeirFoamDE", (0.93, 0.95, 0.97), 0.78, 0.0, 0.20),
        ("WeirFoamBrightDE", (0.985, 0.990, 0.995), 0.72, 0.0, 0.24),
        ("WeirFoamShadeDE", (0.74, 0.82, 0.87), 0.58, 0.0, 0.30),
        ("TimberDarkDE", (0.14, 0.09, 0.055), 0.82, 0.0, 0.20),
        ("RedSteelDE", (0.74, 0.11, 0.085), 0.52, 0.22, 0.34),
        ("SignalGreenDE", (0.08, 0.66, 0.30), 0.42, 0.10, 0.38),
        ("DialNavyDE", (0.035, 0.060, 0.105), 0.52, 0.18, 0.34),
        ("RM_WhiteStripeDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
        ("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.25),
        ("CarRimDE", (0.70, 0.72, 0.75), 0.28, 0.82, 0.45),
        ("ZincDarkDE", (0.13, 0.16, 0.20), 0.38, 0.62, 0.42),
        ("ClockGoldDE", (0.96, 0.66, 0.06), 0.40, 0.30, 0.36),
        ("WeirFoamTroughDE", (0.12, 0.25, 0.29), 0.48, 0.0, 0.36),
        ("WeirFoamMidDE", (0.58, 0.76, 0.82), 0.65, 0.0, 0.28),
        ("HoistChainDE", (0.075, 0.085, 0.095), 0.46, 0.68, 0.42),
        ("WinchGearDE", (0.66, 0.34, 0.08), 0.50, 0.42, 0.34),
        ("MossyBasaltDE", (0.15, 0.18, 0.14), 0.92, 0.0, 0.12),
        ("RockBasaltWetDE", (0.09, 0.11, 0.12), 0.52, 0.0, 0.34),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Cycle 4 smart texture cap: 160 px on tight blocks, 176 px on roomy blocks (was 256).
    try:
        _cap = int(tex_max)
        for _k, _sp in list(mb._tex_specs.items()):
            _sp["max_dim"] = min(int(_sp.get("max_dim", 256)), _cap)
    except Exception as e:
        print("tex limit warn:", e)
    # Cycle 5: riparian reed/sedge alpha-MASK botanical card material (local generated PNG)
    try:
        import bpy
        _reed_tex = os.path.join(_BLOCK_TEX_CACHE or "", "ks098_reed_sedge_mask.png")
        mb._proc_files["ReedFoliageMaskDE"] = _reed_tex
        _orig_get = mb.get

        def _ks_get(name, _orig=_orig_get, _mb=mb, _tex=_reed_tex):
            if name == "ReedFoliageMaskDE":
                if name in bpy.data.materials:
                    return bpy.data.materials[name]
                mat = bpy.data.materials.new(name=name)
                mat.use_nodes = True
                mat.use_backface_culling = False
                if hasattr(mat, "blend_method"):
                    mat.blend_method = "CLIP"
                if hasattr(mat, "alpha_threshold"):
                    mat.alpha_threshold = 0.40
                nt = mat.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Roughness"].default_value = 0.82
                bsdf.inputs["Metallic"].default_value = 0.0
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = bpy.data.images.load(_tex, check_existing=True)
                tex.image.colorspace_settings.name = "sRGB"
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                gt = nt.nodes.new("ShaderNodeMath")
                gt.operation = "GREATER_THAN"
                gt.inputs[1].default_value = 0.40
                nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
                nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
                _mb._blender_mats[name] = name
                return mat
            return _orig(name)

        mb.get = _ks_get
    except Exception as _e:
        print("reed mat warn:", _e)


# ---------------------------------------------------------------------------
# Polygon / footprint helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def clean_poly(pts, eps=0.25, max_pts=10):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def oriented_rect(pts):
    """Approximate a polygon by its principal-axis bounding rectangle."""
    n = len(pts)
    if n < 3:
        return None
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - cx) ** 2 for p in pts) / n
    szz = sum((p[1] - cz) ** 2 for p in pts) / n
    sxz = sum((p[0] - cx) * (p[1] - cz) for p in pts) / n
    ang = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux
    us = [(p[0] - cx) * ux + (p[1] - cz) * uz for p in pts]
    vs = [(p[0] - cx) * vx + (p[1] - cz) * vz for p in pts]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    corners = []
    for (u, v) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
        corners.append((cx + u * ux + v * vx, cz + u * uz + v * vz))
    return ensure_ccw(corners)


def _convex_hull(pts):
    ps = sorted(set((round(float(p[0]), 3), round(float(p[1]), 3)) for p in pts))
    if len(ps) <= 2:
        return ps

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for p in ps:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0.0:
            lo.pop()
        lo.append(p)
    hi = []
    for p in reversed(ps):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0.0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def min_area_rect(pts):
    """Minimum-area enclosing oriented rectangle (rotating calipers over hull edges).
    Returns (corners_ccw, meta) or (None, None)."""
    h = _convex_hull(pts)
    if len(h) < 3:
        return None, None
    best = None
    nh = len(h)
    for i in range(nh):
        ax, az = h[i]
        bx, bz = h[(i + 1) % nh]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1e-6:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in h]
        vs = [p[0] * vx + p[1] * vz for p in h]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best[0] - 1e-6:
            best = (area, ux, uz, vx, vz, u0, u1, v0, v1)
    if best is None:
        return None, None
    area, ux, uz, vx, vz, u0, u1, v0, v1 = best
    corners = []
    for (u, v) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
        corners.append((u * ux + v * vx, u * uz + v * vz))
    ccw = ensure_ccw(corners)
    lu, lv = u1 - u0, v1 - v0
    if lu >= lv:
        meta = {"L": lu, "W": lv, "yaw_deg": math.degrees(math.atan2(uz, ux))}
    else:
        meta = {"L": lv, "W": lu, "yaw_deg": math.degrees(math.atan2(vz, vx))}
    meta["area"] = area
    return ccw, meta


def rect_pts(cx, cz, L, W, yaw_deg=0.0):
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)
    hl, hw = 0.5 * float(L), 0.5 * float(W)
    pts = []
    for iu, iv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts.append((cx + iu * hl * ca - iv * hw * sa, cz + iu * hl * sa + iv * hw * ca))
    return ensure_ccw(pts)


def _poly_asphalt_clear(scene, poly, margin=0.35):
    cx, cz = poly_centroid(poly)
    pts_test = [(cx, cz)]
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        for t in (0.0, 0.25, 0.5, 0.75):
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            pts_test.append((x, z))
            pts_test.append((x + (cx - x) * 0.06, z + (cz - z) * 0.06))
    for p in poly:
        for f in (0.15, 0.35, 0.55, 0.75):
            pts_test.append((cx + (p[0] - cx) * f, cz + (p[1] - cz) * f))
    for x, z in pts_test:
        if scene.is_asphalt(x, z):
            return False
        if margin > 0:
            for k in range(4):
                ang = k * math.pi / 2.0
                if scene.is_asphalt(x + margin * math.cos(ang), z + margin * math.sin(ang)):
                    return False
    return True


def _poly_in_bounds(poly, bounds, margin=0.3):
    if bounds is None:
        return True
    x0, x1, z0, z1 = bounds
    for x, z in poly:
        if x < x0 + margin or x > x1 - margin or z < z0 + margin or z > z1 - margin:
            return False
    return True


def clip_poly_axis(pts, axis, val, keep_ge=True):
    """Sutherland-Hodgman half-plane clip of polygon against axis=val."""
    out = []
    n = len(pts)
    if n < 3:
        return []
    def inside(p):
        return (p[axis] >= val) if keep_ge else (p[axis] <= val)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        ia, ib = inside(a), inside(b)
        if ia:
            out.append(a)
        if ia != ib:
            den = b[axis] - a[axis]
            if abs(den) > 1e-12:
                t = (val - a[axis]) / den
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def point_in_poly(x, z, poly):
    n = len(poly)
    if n < 3:
        return False
    ins = False
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            ins = not ins
        j = i
    return ins


def in_avoid_polys(x, z, avoid_polys, pad=0.0):
    if not avoid_polys:
        return False
    for poly in avoid_polys:
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        if min(xs) - pad <= x <= max(xs) + pad and min(zs) - pad <= z <= max(zs) + pad:
            if point_in_poly(x, z, poly):
                return True
    return False


def clip_seg_rect(a, b, rx0, rx1, rz0, rz1):
    """Liang-Barsky clip of segment a-b to rectangle; returns (p0,p1) or None."""
    x0, z0 = a
    x1, z1 = b
    dx, dz = x1 - x0, z1 - z0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - rx0), (dx, rx1 - x0), (-dz, z0 - rz0), (dz, rz1 - z0)):
        if abs(p) < 1e-12:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return None
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return None
                if r < t1:
                    t1 = r
    if t1 <= t0:
        return None
    return (x0 + dx * t0, z0 + dz * t0), (x0 + dx * t1, z0 + dz * t1)


def safe_footprint(scene, pts, min_area=16.0, bounds=None, max_pts=10, margin=0.30):
    pts = ensure_ccw(clean_poly(pts, max_pts=max_pts))
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.97, 0.93, 0.88, 0.82, 0.76, 0.70, 0.62, 0.55):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        if not _poly_in_bounds(test, bounds, margin=0.22):
            continue
        if _poly_asphalt_clear(scene, test, margin=margin):
            return test
    return None


def _collision_box_hits_asphalt(scene, box):
    cx, cz = float(box["cx"]), float(box["cz"])
    L, W = float(box["length"]), float(box["width"])
    rad = math.radians(float(box["yawDeg"]))
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.44, 0.0, 0.44):
        for sv in (-0.44, 0.0, 0.44):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if _tm_is_asphalt(scene.fsb, wx, wz):
                return True
    return False


# ---------------------------------------------------------------------------
# Lightweight 3D proud-framed German windows & low-level world emitters
# ---------------------------------------------------------------------------

def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple", with_sill=False):
    """Compact proud-framed German window: shared-vertex picture-frame ring (8 verts, 4 quads)
    around a glass pane (4 verts) + optional mullion (4) / sill (4) => 12-20 verts total
    (was 24-28 with duplicated corner verts)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def face_mat_quad(pts, mat, uvs):
        # orient outward (+n)
        a, b, c, d_ = pts
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d_[0] - a[0], d_[1] - a[1], d_[2] - a[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            order = (pts[0], pts[1], pts[2], pts[3])
            uv = uvs
        else:
            order = (pts[1], pts[0], pts[3], pts[2])
            uv = [uvs[1], uvs[0], uvs[3], uvs[2]]
        idxs = [scene.mesh.add_vert(*q) for q in order]
        scene.mesh.add_face(idxs, mat, uvs=uv)

    # Glass pane behind the proud frame (4 verts)
    face_mat_quad([pt(u0, y0, 0.03), pt(u1, y0, 0.03), pt(u1, y1, 0.03), pt(u0, y1, 0.03)],
                  "THA7WindowAtlasDE", [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    fw = 0.085
    fd = 0.075
    g = 0.02
    # Picture-frame ring: 8 shared verts, 4 quads
    o0 = pt(u0 - g, y0 - g, fd)
    o1 = pt(u1 + g, y0 - g, fd)
    o2 = pt(u1 + g, y1 + g, fd)
    o3 = pt(u0 - g, y1 + g, fd)
    i0 = pt(u0 + fw, y0 + fw, fd)
    i1 = pt(u1 - fw, y0 + fw, fd)
    i2 = pt(u1 - fw, y1 - fw, fd)
    i3 = pt(u0 + fw, y1 - fw, fd)
    idx = [scene.mesh.add_vert(*q) for q in (o0, o1, o2, o3, i0, i1, i2, i3)]

    def add_ring_face(a, b, c, d_):
        la, lb, lc, ld = scene.mesh.verts[idx[a]], scene.mesh.verts[idx[b]], scene.mesh.verts[idx[c]], scene.mesh.verts[idx[d_]]
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            scene.mesh.add_face((idx[a], idx[b], idx[c], idx[d_]), frame_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        else:
            scene.mesh.add_face((idx[b], idx[a], idx[d_], idx[c]), frame_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    add_ring_face(0, 1, 5, 4)
    add_ring_face(1, 2, 6, 5)
    add_ring_face(2, 3, 7, 6)
    add_ring_face(3, 0, 4, 7)
    if style != "simple":
        face_mat_quad([pt(uc - 0.035, y0 + fw, 0.062), pt(uc + 0.035, y0 + fw, 0.062),
                       pt(uc + 0.035, y1 - fw, 0.062), pt(uc - 0.035, y1 - fw, 0.062)],
                      frame_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    if with_sill:
        face_mat_quad([pt(u0 - 0.07, y0 - 0.10, 0.135), pt(u1 + 0.07, y0 - 0.10, 0.135),
                       pt(u1 + 0.07, y0 - 0.055, 0.135), pt(u0 - 0.07, y0 - 0.055, 0.135)],
                      frame_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])


def emit_sticker_window(scene, fr, uc, wy0, ww, wh, frame_mat):
    """2-quad bump-framed window (8 verts) for secondary facades."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    quad(u0 - 0.08, u1 + 0.08, y0 - 0.07, y1 + 0.07, 0.022, frame_mat, (0.0, 0.0, 1.0, 1.0))
    quad(u0, u1, y0, y1, 0.045, "THA7WindowAtlasDE", (0.05, 0.05, 0.45, 0.95))


def emit_world_quad(scene, pts_w, mat, out_w=None, uv_scale=1.0):
    """Emit a quad given 4 world points, oriented so its normal matches world hint `out_w`."""
    locs = [scene.to_local(float(p[0]), float(p[1]), float(p[2])) for p in pts_w]
    if out_w is not None:
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        ol = (out_w[0], -out_w[2], out_w[1])
        if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
    uvm = scene.mesh.uv_meters * max(0.05, float(uv_scale))
    wu = math.sqrt(sum((locs[1][i] - locs[0][i]) ** 2 for i in range(3))) / uvm
    wv = math.sqrt(sum((locs[3][i] - locs[0][i]) ** 2 for i in range(3))) / uvm
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (wu, 0.0), (wu, wv), (0.0, wv)], smooth=False)


def add_wbox(scene, x0, x1, z0, z1, y0, y1, mat, skip_bottom=False):
    add_wbox_m(scene, min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), min(y0, y1), max(y0, y1), mat, skip_bottom=skip_bottom)


def add_wbox_m(scene, x0, x1, z0, z1, y0, y1, mat, skip_bottom=False):
    a = (x0, y0, z0)
    b = (x1, y0, z0)
    c = (x1, y0, z1)
    d = (x0, y0, z1)
    at = (x0, y1, z0)
    bt = (x1, y1, z0)
    ct = (x1, y1, z1)
    dt = (x0, y1, z1)
    emit_world_quad(scene, [at, dt, ct, bt], mat, out_w=(0.0, 1.0, 0.0))
    if not skip_bottom:
        emit_world_quad(scene, [a, b, c, d], mat, out_w=(0.0, -1.0, 0.0))
    emit_world_quad(scene, [a, b, bt, at], mat, out_w=(0.0, 0.0, -1.0))
    emit_world_quad(scene, [d, c, ct, dt], mat, out_w=(0.0, 0.0, 1.0))
    emit_world_quad(scene, [d, a, at, dt], mat, out_w=(-1.0, 0.0, 0.0))
    emit_world_quad(scene, [b, c, ct, bt], mat, out_w=(1.0, 0.0, 0.0))


def add_obb(scene, cx, cz, yaw, L, W, y0, y1, mat, skip_bottom=False):
    """Oriented box: length L along yaw direction (cos,sin), width W across, y0..y1 vertical."""
    dx, dz = math.cos(yaw), math.sin(yaw)
    ex, ez = -dz, dx
    hl, hw = L * 0.5, W * 0.5

    def P(i, j, y):
        return (cx + dx * i * hl + ex * j * hw, y, cz + dz * i * hl + ez * j * hw)

    b = {(i, j): P(i, j, y0) for i in (-1, 1) for j in (-1, 1)}
    t = {(i, j): P(i, j, y1) for i in (-1, 1) for j in (-1, 1)}
    emit_world_quad(scene, [t[(-1, -1)], t[(1, -1)], t[(1, 1)], t[(-1, 1)]], mat, out_w=(0.0, 1.0, 0.0))
    if not skip_bottom:
        emit_world_quad(scene, [b[(-1, -1)], b[(1, -1)], b[(1, 1)], b[(-1, 1)]], mat, out_w=(0.0, -1.0, 0.0))
    emit_world_quad(scene, [b[(-1, -1)], b[(1, -1)], t[(1, -1)], t[(-1, -1)]], mat, out_w=(ex, 0.0, ez))
    emit_world_quad(scene, [b[(-1, 1)], b[(1, 1)], t[(1, 1)], t[(-1, 1)]], mat, out_w=(-ex, 0.0, -ez))
    emit_world_quad(scene, [b[(1, -1)], b[(1, 1)], t[(1, 1)], t[(1, -1)]], mat, out_w=(dx, 0.0, dz))
    emit_world_quad(scene, [b[(-1, -1)], b[(-1, 1)], t[(-1, 1)], t[(-1, -1)]], mat, out_w=(-dx, 0.0, -dz))


def add_seg_box(scene, x0, z0, x1, z1, thick, y0, y1, mat, ext=0.0, skip_bottom=False):
    L = math.hypot(x1 - x0, z1 - z0) + 2.0 * ext
    if L < 0.05:
        return
    yaw = math.atan2(z1 - z0, x1 - x0)
    add_obb(scene, 0.5 * (x0 + x1), 0.5 * (z0 + z1), yaw, L, thick, y0, y1, mat, skip_bottom=skip_bottom)


def add_spire(scene, cx, cz, y_base, y_tip, radius, mat, segs=8, yaw=0.0):
    ring = []
    for i in range(segs):
        a = yaw + 2.0 * math.pi * i / segs
        ring.append((cx + math.cos(a) * radius, y_base, cz + math.sin(a) * radius))
    apex = (cx, y_tip, cz)
    for i in range(segs):
        pa = ring[i]
        pb = ring[(i + 1) % segs]
        la = scene.to_local(*pa)
        lb = scene.to_local(*pb)
        lc = scene.to_local(*apex)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        mid = ((pa[0] + pb[0]) * 0.5 - cx, 0.0, (pa[2] + pb[2]) * 0.5 - cz)
        ol = (mid[0], -mid[2], 0.0)
        if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] >= 0.0:
            pts = (la, lb, lc)
        else:
            pts = (lb, la, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def emit_door_bay(scene, fr, uc, w, h, y0, mat="GarageDoorSteelDE", frame_mat="DarkMetalFrameDE", depth=0.06):
    """Industrial roller/loading door panel proud on a building face."""
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y1 = y0 + h
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, m, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        ua, va, ub, vb = uv
        scene.mesh.add_face(idxs, m, uvs=[(ua, va), (ub, va), (ub, vb), (ua, vb)])

    quad(u0, u1, y0, y1, depth, mat)
    fw = 0.16
    fd = depth + 0.08
    quad(u0 - fw, u0, y0, y1 + fw, fd, frame_mat)
    quad(u1, u1 + fw, y0, y1 + fw, fd, frame_mat)
    quad(u0 - fw, u1 + fw, y1, y1 + fw, fd, frame_mat)


# ---------------------------------------------------------------------------
# Lean LoD2/OSM building builder (shared compact PBR palette)
# ---------------------------------------------------------------------------

def _strip_roof_downspouts(scene, nf_pre, n_edges):
    """Cycle 5: remove mapkit's default 2 corner downspout boxes (12 GalvSteelDE quads emitted right
    after the pitched roof, before the n_edges cornice band) to free vertex budget for visible
    street / biome / fenestration upgrades (e2 trim + sidewalks + parked cars)."""
    m = scene.mesh
    nf = len(m.faces)
    a = nf - int(n_edges) - 12
    b = nf - int(n_edges)
    if a < int(nf_pre) or b <= a or b > nf:
        return
    bm = m.face_mats[a:b]
    if len(bm) == 12 and all(str(x) == "GalvSteelDE" for x in bm):
        del m.faces[a:b]
        del m.face_mats[a:b]
        del m.face_uvs[a:b]
        del m.face_smooth[a:b]


def build_lean_building(scene, bld, idx, block_id, block_code, bounds=None, vert_cap=42000):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    area0 = abs(poly_signed_area(poly)) if len(poly) >= 3 else 0.0
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    shop_name = bld.get("shop_name") or ""
    nl = (name + " " + shop_name).lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    bmat = (bld.get("building_material") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()

    if len(poly) < 3 or area0 < 10.0:
        return None
    is_small = (area0 < 28.0) or (btype in ("garages", "garage", "carport", "greenhouse", "shed") and area0 < 95.0)

    clip_b = bounds
    if clip_b is None:
        clip_b = (10400.25, 11799.75, -8799.75, -7800.25)
    x0b, x1b, z0b, z1b = [float(v) for v in clip_b]

    work_poly = ensure_ccw(clean_poly(poly, max_pts=10))
    xs = [p[0] for p in work_poly]
    # FSB terrain cliff at x=11000: clip footprint to one side so it never straddles the missing tile edge
    if xs and min(xs) < 11000.0 < max(xs):
        if x0b >= 10999.0:
            work_poly = clip_poly_axis(work_poly, 0, 11006.5, keep_ge=True)
            x0b = max(x0b, 11006.0)
        else:
            work_poly = clip_poly_axis(work_poly, 0, 10993.5, keep_ge=False)
            x1b = min(x1b, 10994.0)
        clip_b = (x0b, x1b, z0b, z1b)
    if len(work_poly) < 3:
        return None
    xs = [p[0] for p in work_poly]
    zs = [p[1] for p in work_poly]
    # Sector-edge clipping (handles footprints crossing x=10400/11800 or z=-8800/-7800)
    if min(xs) < x0b + 0.20 or max(xs) > x1b - 0.20 or min(zs) < z0b + 0.20 or max(zs) > z1b - 0.20:
        work_poly = clip_poly_axis(work_poly, 0, x0b + 0.35, keep_ge=True)
        work_poly = clip_poly_axis(work_poly, 0, x1b - 0.35, keep_ge=False)
        work_poly = clip_poly_axis(work_poly, 1, z0b + 0.35, keep_ge=True)
        work_poly = clip_poly_axis(work_poly, 1, z1b - 0.35, keep_ge=False)
    if len(work_poly) < 3 or abs(poly_signed_area(work_poly)) < 10.2:
        return None

    def _shift_in(poly_pts, max_shift=7.5):
        xs_ = [p[0] for p in poly_pts]
        zs_ = [p[1] for p in poly_pts]
        dx = dz = 0.0
        if min(xs_) < x0b + 0.24:
            dx = x0b + 0.24 - min(xs_)
        elif max(xs_) > x1b - 0.24:
            dx = x1b - 0.24 - max(xs_)
        if min(zs_) < z0b + 0.24:
            dz = z0b + 0.24 - min(zs_)
        elif max(zs_) > z1b - 0.24:
            dz = z1b - 0.24 - max(zs_)
        if abs(dx) > max_shift or abs(dz) > max_shift:
            return poly_pts
        return [(p[0] + dx, p[1] + dz) for p in poly_pts]

    # Cycle 4: fit nearly-rectangular LoD2 footprints (fill >= 0.80) with their exact minimum-area
    # oriented rectangle so mapkit builds TRUE pitched gable/hip roofs + 4-side fenestration instead
    # of grey flat-roof boxes. Irregular / L-shaped complexes keep their original polygon.
    fp = None
    rect4 = False
    mr, mr_meta = min_area_rect(work_poly)
    mr_fill = (abs(poly_signed_area(work_poly)) / mr_meta["area"]) if (mr is not None and mr_meta and mr_meta["area"] > 1e-3) else 0.0
    if mr is not None and mr_meta is not None and mr_fill >= 0.80:
        sc_area = math.sqrt(max(0.05, min(1.0, abs(poly_signed_area(work_poly)) / mr_meta["area"])))
        for fac, msh in ((sc_area, 7.5), (min(0.96, sc_area), 7.5), (0.88, 7.5), (0.80, 10.0)):
            cand = _shift_in(shrink_toward_centroid(mr, fac), max_shift=msh)
            fp = safe_footprint(scene, cand, min_area=10.2, bounds=clip_b, max_pts=4, margin=0.26)
            if fp is not None and len(fp) == 4:
                rect4 = True
                break
            fp = None
    if fp is None:
        # Preserve original polygon (handles L-shapes like way/660496094 next to roads); fall back to oriented rect
        direct = clean_poly(work_poly, max_pts=10)
        for cand in (direct, shrink_toward_centroid(direct, 0.85)):
            fp = safe_footprint(scene, _shift_in(cand), min_area=10.2, bounds=clip_b, max_pts=10, margin=0.28)
            if fp is not None:
                break
    if fp is None:
        r = oriented_rect(work_poly)
        if r is not None:
            for fac, msh in ((0.94, 7.5), (0.82, 10.0), (0.68, 12.0)):
                fp = safe_footprint(scene, _shift_in(shrink_toward_centroid(r, fac), max_shift=msh),
                                    min_area=10.2, bounds=clip_b, max_pts=8, margin=0.24)
                if fp is not None:
                    break
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    area = abs(poly_signed_area(fp))
    if area < 10.2:
        return None

    # ---- Compact single-storey utility sheds / garages (LoD2 footprints 10..28 m2 or small garages) ----
    if is_small or area < 28.0:
        shed_h = min(3.4, max(2.35, h_total))
        shed_wall = ["plaster_grey_de", "plaster_cream_de", "plaster_warm_de", "ConcreteLightDE"][idx % 4]
        shed_roof = ("roof_metal_de" if idx % 2 == 0 else "roof_slate_de")
        # Cycle 4: rectangular street-facing sheds/garages get true pitched gable roofs + pane windows
        # (or a roller door) on their two longest faces so they no longer read as bare grey boxes.
        use_gable = rect4 and n_edges == 4
        if use_gable:
            L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            rh_est = min(3.6, max(1.6, min(L0, L1) * 0.30))
            sh_floor_h = round(max(1.95, min(2.85, (shed_h - 0.30) - rh_est)), 3)
        else:
            sh_floor_h = round(shed_h - 0.15, 3)
        _nf0 = len(scene.mesh.faces)
        bld_h = scene.add_building(
            footprint_xz=fp, floors=1, floor_h=sh_floor_h,
            roof=("gable" if use_gable else "flat"), roof_mat=shed_roof, wall_mat=shed_wall,
            plinth_h=0.18, mask=False, collider=(area >= 16.0),
            name=f"{block_id}_s{idx:03d}",
        )
        if use_gable:
            _strip_roof_downspouts(scene, _nf0, len(fp))
        if getattr(bld_h, "collision", None) is not None and _collision_box_hits_asphalt(scene, bld_h.collision):
            for i in range(len(scene.collision_boxes) - 1, -1, -1):
                if scene.collision_boxes[i].get("id") == bld_h.collision.get("id"):
                    scene.collision_boxes.pop(i)
                    break
            bld_h.collision = None
        try:
            el = sorted([(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
            eave_h = max(1.6, bld_h.eave_y - bld_h.plinth_top_y)
            if el and el[0][1] >= 3.0 and area >= 13.0 and idx % 2 == 0:
                # roller garage door on the longest face
                fr0 = bld_h.faces[str(el[0][0])]
                emit_door_bay(scene, fr0, fr0["L"] * 0.5, min(2.05, fr0["L"] * 0.48), min(1.95, eave_h - 0.28),
                              bld_h.plinth_top_y, depth=0.045)
            elif el and el[0][1] >= 3.0 and area >= 11.0:
                # small framed pane window + door strip on the longest face (tool shed / greenhouse)
                fr0 = bld_h.faces[str(el[0][0])]
                ww_s = min(1.05, fr0["L"] * 0.30)
                wh_s = min(1.05, eave_h - 0.85)
                if wh_s >= 0.55:
                    emit_fast_window(scene, fr0, fr0["L"] * 0.34, bld_h.plinth_top_y + 0.86, ww_s, wh_s,
                                     "WhiteFrameDE", style="simple", with_sill=True)
                    emit_door_bay(scene, fr0, fr0["L"] * 0.76, min(0.92, fr0["L"] * 0.24), min(1.95, eave_h - 0.20),
                                  bld_h.plinth_top_y, mat="TimberDarkDE", frame_mat="WhiteFrameDE", depth=0.035)
            # second face: compact pane window so side elevations are never blank
            if len(el) > 1 and el[1][1] >= 3.2 and area >= 13.0:
                fr1 = bld_h.faces[str(el[1][0])]
                wh_s = min(0.95, eave_h - 0.90)
                if wh_s >= 0.5:
                    emit_fast_window(scene, fr1, fr1["L"] * (0.5 if idx % 3 else 0.32), bld_h.plinth_top_y + 0.92,
                                     min(0.95, fr1["L"] * 0.32), wh_s, "WhiteFrameDE", style="simple", with_sill=True)
        except Exception:
            pass
        return {"handle": bld_h, "fp": fp, "area": area}

    east = block_code in ("e1", "e2")
    # ---------------- material / roof selection (shared compact palette) ----------------
    if "openinverter" in nl:
        wall_mat, roof, roof_mat = "plaster_grey_de", "gable", "roof_metal_de"
        floors, floor_h, roof_add = 1, 4.6, 2.2
    elif "fuchs" in nl:
        wall_mat, roof, roof_mat = "plaster_cream_de", ("gable" if n_edges == 4 else "flat"), "roof_slate_de"
        floors, floor_h, roof_add = 2, 3.45, min(3.3, max(1.6, 14.0 * 0.30))
    elif "wuest" in nl:
        wall_mat, roof, roof_mat = "plaster_grey_de", ("gable" if n_edges == 4 else "flat"), "roof_metal_de"
        floors, floor_h, roof_add = 2, 3.45, min(3.3, max(1.6, 14.0 * 0.30))
    elif "zahnarzt" in nl:
        wall_mat, roof, roof_mat = "plaster_cream_de", ("hip" if n_edges == 4 else "flat"), "roof_clay_de"
        floors, floor_h, roof_add = 2, 2.95, 1.9
    elif east and (area >= 420.0 or btype in ("commercial", "retail", "industrial", "supermarket", "warehouse")):
        wall_mat = ["plaster_cream_de", "plaster_grey_de", "ConcreteLightDE", "PlasterSageDE"][idx % 4]
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 3 != 0 else "roof_slate_de"
        roof_add, floor_h = 0.55, (3.5 if h_total > 11 else 3.1)
        floors = max(1, min(7, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.75, (h_total - 0.65 - roof_add) / floors)
    elif btype in ("apartments",) or h_total >= 14.5:
        wall_mat = ["plaster_warm_de", "plaster_cream_de", "plaster_grey_de", "PlasterOchreDE"][idx % 4]
        if "flat" in rshape or h_total >= 17.0:
            roof, roof_mat = "flat", ("roof_slate_de" if idx % 2 == 0 else "roof_metal_de")
        elif n_edges == 4 and ("hip" in rshape or idx % 3 == 0):
            roof, roof_mat = "hip", ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
        elif n_edges == 4:
            roof, roof_mat = "gable", ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
        else:
            roof, roof_mat = "flat", ("roof_slate_de" if idx % 2 == 0 else "roof_metal_de")
    elif btype in ("garage", "garages", "carport", "greenhouse", "shed"):
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    else:
        # Sandershausen detached / semi-detached village houses (mix textured plaster + warm solid pastels,
        # never a monotone grey-green box: Cycle 4 palette rotation with ochre/rose/slate-blue accents).
        if "brick" in bmat or "red" in bcol:
            wall_mat = "plaster_warm_de"
        elif "grey" in bcol or "gray" in bcol:
            wall_mat = "plaster_grey_de"
        else:
            r = idx % 9
            if r < 4:
                wall_mat = WALL_PBR[r % 3]
            elif r == 4:
                wall_mat = "PlasterOchreDE"
            elif r == 5:
                wall_mat = "plaster_cream_de"
            elif r == 6:
                wall_mat = "PlasterRoseDE"
            elif r == 7:
                wall_mat = "plaster_warm_de"
            else:
                wall_mat = "PlasterSlateBlueDE" if idx % 18 == 8 else "plaster_cream_de"
        if "hip" in rshape:
            roof, roof_mat = ("hip" if n_edges == 4 else "flat"), ("roof_slate_de" if ("slate" in rcol or "grey" in rcol) else "roof_clay_de")
        elif n_edges != 4:
            roof, roof_mat = "flat", "roof_metal_de"
        else:
            roof = "hip" if idx % 6 == 0 else "gable"
            roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"

    # Floor / height calibration
    if roof == "flat":
        roof_add = float(roof_add) if "roof_add" in locals() and roof in ("flat",) and floor_h in (3.5, 3.1) else 0.55
        if "openinverter" in nl or "fuchs" in nl or "wuest" in nl:
            pass
        else:
            floor_h = 3.2 if h_total > 15 else 2.95
            floors = max(1, min(9, int(round((h_total - 0.65 - roof_add) / floor_h))))
            floor_h = max(2.65, (h_total - 0.65 - roof_add) / floors)
    else:
        if n_edges == 4:
            L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short_span = min(L0, L1)
            roof_add = min(3.7, max(1.6, short_span * 0.30)) if roof == "gable" else min(3.5, max(1.5, short_span * 0.28))
        else:
            roof_add = 2.0
        if "openinverter" in nl or "fuchs" in nl or "wuest" in nl or "zahnarzt" in nl:
            pass
        else:
            floor_h = 2.95 if h_total > 8 else 2.8
            floors = max(1, min(6, int(round((h_total - 0.65 - roof_add) / floor_h))))
            floor_h = max(2.55, (h_total - 0.65 - roof_add) / floors)

    _nf0 = len(scene.mesh.faces)
    bld_h = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )
    if roof in ("gable", "hip") and n_edges == 4:
        _strip_roof_downspouts(scene, _nf0, n_edges)
    if getattr(bld_h, "collision", None) is not None and _collision_box_hits_asphalt(scene, bld_h.collision):
        for i in range(len(scene.collision_boxes) - 1, -1, -1):
            if scene.collision_boxes[i].get("id") == bld_h.collision.get("id"):
                scene.collision_boxes.pop(i)
                break
        bld_h.collision = None

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    is_retail = ("fuchs" in nl or "wuest" in nl or "openinverter" in nl or btype in ("commercial", "retail"))
    has_shop = bool(shop_name) or (is_retail and edge_lens[0][1] >= 9.0 and h_total >= 6.0)
    if has_shop and edge_lens[0][1] >= 8.0:
        if "fuchs" in nl:
            sn = "AUTOSERVICE FUCHS"
        elif "wuest" in nl:
            sn = "WUEST FAHRZEUGE"
        elif "openinverter" in nl:
            sn = "OPENINVERTER"
        else:
            sn = (shop_name or name or SHOP_NAMES[(idx * 5 + 2) % len(SHOP_NAMES)])[:20]
        aw = (34, 96, 54) if "fuchs" in nl else ((28, 68, 128) if idx % 2 == 0 else (152, 34, 34))
        try:
            bld_h.add_shopfront(
                str(main_edge), ground_h=min(3.6, floor_h * 1.05), sign_text=sn,
                awning_color=aw if idx % 2 == 0 else None,
                frame_mat="DarkMetalFrameDE", margin_ratio=0.07,
            )
        except Exception:
            has_shop = False

    # Lean proud-framed 3D windows on the main face; 2-quad bump frames on secondary faces.
    # Cycle 4: EVERY floor of every face is fenestrated (no blank 3rd-floor / blank side walls).
    frame_mat = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"][idx % 3]
    if wall_mat == "PlasterSlateBlueDE":
        frame_mat = "WhiteFrameDE"
    is_small_b = area < 220.0
    # Cycle 5: Fuldablick corridor frontage (visible right-side gable in sv_commons_01) gets balanced multi-bay windows
    is_fulda_view = (block_code == "w3" and -8358.0 <= cz <= -8330.0 and 10908.0 <= cx <= 11000.0 and area >= 110.0)
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < (3.2 if is_small_b else 3.8):
            continue
        is_main = (ei == main_edge)
        if is_fulda_view and not is_main:
            bay_w = 5.6
            nb_cap = 2 if idx % 3 == 0 else 3
        elif area >= 900.0:
            bay_w = (12.5 if block_code == "e2" else 10.5) if is_main else (17.0 if block_code == "e2" else 15.0)
            nb_cap = (3 if block_code == "e2" else 4) if is_main else 2
        elif area >= 350.0:
            bay_w = (9.2 if block_code == "e2" else 7.6) if is_main else (13.0 if block_code == "e2" else 11.0)
            nb_cap = 3 if is_main else 2
        else:
            bay_w = (6.6 if block_code == "e2" else 5.2) if is_main else (11.0 if block_code == "e2" else 9.4)
            nb_cap = 3 if is_main else (2 if area >= 170.0 else 1)
        u_off = 0.80
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(nb_cap, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and is_main) else 0
        fl_end = floors
        if fl_end <= start_fl:
            continue
        ww = min(1.42 if is_main else 1.24, bay_w * 0.46)
        wh = min(1.50, floor_h - 1.08)
        if wh < 0.7:
            continue
        wy_base = 0.88
        wstyle = "casement" if (is_main and idx % 2 == 0) else "simple"
        for fl in range(start_fl, fl_end):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_h.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if is_main:
                    emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                                     style=(wstyle if fl == start_fl else "simple"),
                                     with_sill=(fl == start_fl and b == 0))
                else:
                    emit_sticker_window(scene, fr, uc, wy0, ww, wh, frame_mat)

    # Simple 2-quad entry door on a secondary facade (cap at ~1 per 2 houses so vertex budget stays lean)
    if (not has_shop) and floors >= 1 and second_edge != main_edge and edge_lens[1][1] >= 6.0 and area >= 90.0 and area < 900.0 and idx % 2 == 0:
        fr_d = bld_h.faces[str(second_edge)]
        uc = fr_d["L"] * 0.5
        d0, d1 = uc - 0.55, uc + 0.55
        yd0, yd1 = bld_h.plinth_top_y, bld_h.plinth_top_y + 2.12
        p0x, p0z = fr_d["p0"]
        ux, uz, nx, nz = fr_d["ux"], fr_d["uz"], fr_d["nx"], fr_d["nz"]

        def _dq(u_a, y_a, u_b, y_b, d=0.05, mat="DarkMetalFrameDE"):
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
            scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

        try:
            _dq(d0 - 0.09, yd0, d1 + 0.09, yd1 + 0.10, 0.038, "WhiteFrameDE")
            _dq(d0, yd0, d1, yd1, 0.055, "DarkMetalFrameDE")
        except Exception:
            pass

    # Balconies on taller apartment blocks (cheap two-bar rail)
    if floors >= 3 and area >= 260.0 and (btype == "apartments" or h_total >= 15.0):
        fr_m = bld_h.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for fl in range(1, min(floors, 3)):
            wy_b = bld_h.plinth_top_y + fl * floor_h
            uc = L_m * 0.5
            wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.62
            wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.62
            add_obb(scene, wx_b, wz_b, yaw_f, 2.4, 1.2, wy_b - 0.12, wy_b, "concrete_conc", skip_bottom=True)
            wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.12
            wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.12
            add_obb(scene, wx_r, wz_r, yaw_f, 2.4, 0.06, wy_b + 0.82, wy_b + 1.02, "GalvSteelDE", skip_bottom=True)

    # Lightweight roof clutter: HVAC unit on flat roofs, chimney on gable/hip houses
    roof_top = bld_h.eave_y + (0.16 if roof == "flat" else max(0.8, roof_add))
    if roof == "flat" and area > 200 and idx % 3 == 0 and not scene.is_asphalt(cx, cz):
        add_wbox(scene, cx - 1.5, cx + 1.5, cz - 1.2, cz + 1.2, roof_top, roof_top + 1.3, "plaster_grey_de", skip_bottom=True)
    elif roof in ("gable", "hip") and idx % 4 == 0 and area < 900.0 and not scene.is_asphalt(cx, cz):
        add_wbox(scene, cx - 0.32, cx + 0.32, cz - 0.32, cz + 0.32,
                 bld_h.eave_y + roof_add * 0.25, bld_h.eave_y + roof_add + 0.65, "plaster_grey_de", skip_bottom=True)

    return {"handle": bld_h, "fp": fp, "area": area}


# ---------------------------------------------------------------------------
# Bespoke landmarks
# ---------------------------------------------------------------------------

def build_chapel_wolfsanger(scene, poly_world, bounds=None):
    """Bespoke Sandershausen stone chapel inside the real OSM/LoD2 footprint (way/180719202):
    gable-roofed nave (yaw 10 deg), north sacristy wing, stone buttresses with sandstone cap stones,
    tall arched windows with warm sandstone surrounds & sills, timber portal with sandstone archival
    surround and granite steps, octagonal stone bell turret with sandstone quoins, louvres, clock
    medallion, bright oxidized-verdigris ribbed copper spire, gilded finial + cross."""
    grd = float(scene.fsb.hgt_at(10524.0, -8046.0))
    # Main nave footprint (checked inside the LoD2 polygon)
    nave_fp = rect_pts(10523.5, -8046.5, 21.8, 10.6, 10.0)
    nave = scene.add_building(
        footprint_xz=nave_fp, floors=1, floor_h=7.55,
        roof="gable", roof_mat="roof_slate_de", wall_mat="stone_wall_de",
        plinth_h=0.85, mask=False, collider=True, name="ks098_chapel_nave",
    )
    face_lens = sorted([(i, nave.faces[str(i)]["L"]) for i in range(4)], key=lambda t: -t[1])
    long_faces = [face_lens[0][0], face_lens[1][0]]
    end_faces = [face_lens[2][0], face_lens[3][0]]

    def _face_quad(fr, ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        la = scene.to_local(p0x + ux * ua + nx * d, ya, p0z + uz * ua + nz * d)
        lb = scene.to_local(p0x + ux * ub + nx * d, ya, p0z + uz * ub + nz * d)
        lc = scene.to_local(p0x + ux * ub + nx * d, yb, p0z + uz * ub + nz * d)
        ld = scene.to_local(p0x + ux * ua + nx * d, yb, p0z + uz * ua + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        ua_, va_, ub_, vb_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(ua_, va_), (ub_, va_), (ub_, vb_), (ua_, vb_)])

    # Tall arched windows with warm sandstone surrounds & sills on both long nave walls + buttresses with stone caps
    for ei in long_faces:
        fr = nave.faces[str(ei)]
        L = fr["L"]
        wy0 = nave.plinth_top_y + 1.55
        ww, wh = 1.05, 2.95
        for frac in (0.18, 0.38, 0.59, 0.81):
            uc = L * frac
            emit_fast_window(scene, fr, uc, wy0, ww, wh, "WhiteFrameDE", style="casement")
            # sandstone surround (jamb strips + projecting sill + lintel hood)
            _face_quad(fr, uc - ww * 0.5 - 0.20, uc - ww * 0.5, wy0 - 0.14, wy0 + wh + 0.24, 0.055, "SandstoneBuffDE")
            _face_quad(fr, uc + ww * 0.5, uc + ww * 0.5 + 0.20, wy0 - 0.14, wy0 + wh + 0.24, 0.055, "SandstoneBuffDE")
            _face_quad(fr, uc - ww * 0.5, uc + ww * 0.5, wy0 + wh, wy0 + wh + 0.24, 0.060, "SandstoneBuffDE")
            _face_quad(fr, uc - ww * 0.5 - 0.26, uc + ww * 0.5 + 0.26, wy0 - 0.22, wy0 - 0.10, 0.115, "SandstoneBuffDE")
        # buttresses with sloped sandstone cap stones
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        for frac in (0.06, 0.28, 0.49, 0.70, 0.93):
            bx = p0x + ux * (L * frac) + nx * 0.26
            bz = p0z + uz * (L * frac) + nz * 0.26
            add_obb(scene, bx, bz, math.atan2(uz, ux), 0.68, 0.64, nave.ground_y_min - 0.4,
                    nave.eave_y - 0.72, "stone_wall_de")
            add_obb(scene, bx, bz, math.atan2(uz, ux), 0.72, 0.74, nave.eave_y - 0.72,
                    nave.eave_y - 0.14, "SandstoneBuffDE", skip_bottom=True)
        # sandstone eave band / cornice along entire nave wall
        _face_quad(fr, 0.0, L, nave.eave_y - 0.32, nave.eave_y + 0.02, 0.085, "SandstoneBuffDE")
        # Cycle 4/5: bold dark-zinc half-round eave gutter under the slate overhang + hopper-head downspouts
        g_out = 0.48
        ga = (p0x + ux * 0.30 + nx * g_out, p0z + uz * 0.30 + nz * g_out)
        gb = (p0x + ux * (L - 0.30) + nx * g_out, p0z + uz * (L - 0.30) + nz * g_out)
        add_seg_box(scene, ga[0], ga[1], gb[0], gb[1], 0.20, nave.eave_y - 0.15, nave.eave_y + 0.05,
                    "ZincDarkDE", skip_bottom=True)
        # bright gold-brass fascia hanger clips + brackets every ~2.6 m (high-contrast gutter line)
        for k in range(9):
            uu = 0.8 + (L - 1.6) * k / 8.0
            bxp = p0x + ux * uu + nx * (g_out - 0.16)
            bzp = p0z + uz * uu + nz * (g_out - 0.16)
            add_obb(scene, bxp, bzp, math.atan2(uz, ux), 0.12, 0.36, nave.eave_y - 0.14, nave.eave_y - 0.04,
                    "ZincDarkDE", skip_bottom=True)
            add_obb(scene, p0x + ux * uu + nx * (g_out + 0.02), p0z + uz * uu + nz * (g_out + 0.02),
                    math.atan2(uz, ux), 0.07, 0.26, nave.eave_y - 0.13, nave.eave_y + 0.01, "ClockGoldDE", skip_bottom=True)
        # bold dark-zinc downspouts at both ends of each long wall with conical hopper heads + shoes
        for uu_d in (L * 0.055, L * 0.945):
            dx_ = p0x + ux * uu_d + nx * 0.16
            dz_ = p0z + uz * uu_d + nz * 0.16
            add_obb(scene, dx_, dz_, 0.0, 0.135, 0.135, nave.ground_y_min - 0.35, nave.eave_y - 0.10, "ZincDarkDE")
            # flared conical hopper head under the gutter outlet
            add_obb(scene, dx_, dz_, 0.0, 0.27, 0.27, nave.eave_y - 0.40, nave.eave_y - 0.08, "ZincDarkDE", skip_bottom=True)
            add_obb(scene, dx_, dz_, 0.0, 0.23, 0.23, nave.eave_y - 0.46, nave.eave_y - 0.38, "ClockGoldDE", skip_bottom=True)
            add_obb(scene, dx_ + nx * 0.08, dz_ + nz * 0.08, 0.0, 0.155, 0.32, nave.ground_y_min - 0.35,
                    nave.ground_y_min + 0.24, "ZincDarkDE")
            for yy in (nave.plinth_top_y + 0.4, nave.plinth_top_y + 2.9, nave.eave_y - 1.8):
                add_obb(scene, p0x + ux * uu_d + nx * 0.10, p0z + uz * uu_d + nz * 0.10, 0.0,
                        0.07, 0.23, yy, yy + 0.13, "ZincDarkDE", skip_bottom=True)

    # Warm sandstone corner quoins on all four nave corners (alternating long/short blocks)
    for ei in range(4):
        fr = nave.faces[str(ei)]
        L = fr["L"]
        for u_end, sgn in ((0.0, 1.0), (L, -1.0)):
            y_cur = nave.ground_y_min + 0.2
            step = 0
            while y_cur < nave.eave_y - 0.55:
                bh = 0.44 if step % 2 == 0 else 0.34
                bw = 0.62 if step % 2 == 0 else 0.42
                ua = u_end if sgn > 0 else u_end - bw
                ub = u_end + bw if sgn > 0 else u_end
                _face_quad(fr, ua, ub, y_cur, y_cur + bh, 0.045, "SandstoneBuffDE")
                y_cur += bh + 0.20
                step += 1

    # Portal (dark timber double door + warm sandstone archival surround) on the end nearest the village road (SW)
    target = (10513.0, -8048.0)
    ei_portal = min(end_faces, key=lambda i: math.hypot(
        0.5 * (nave.faces[str(i)]["p0"][0] + nave.faces[str(i)]["p0"][0] + nave.faces[str(i)]["ux"] * nave.faces[str(i)]["L"]) - target[0],
        0.5 * (nave.faces[str(i)]["p0"][1] + nave.faces[str(i)]["p0"][1] + nave.faces[str(i)]["uz"] * nave.faces[str(i)]["L"]) - target[1]))
    fr = nave.faces[str(ei_portal)]
    L = fr["L"]
    uc = L * 0.5
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    door_w, door_h = 1.95, 2.85
    yd0 = nave.plinth_top_y - 0.05
    fw = 0.28
    _face_quad(fr, uc - door_w * 0.5 - fw, uc + door_w * 0.5 + fw, yd0, yd0 + door_h + fw, 0.09, "SandstoneBuffDE")
    _face_quad(fr, uc - door_w * 0.5, uc + door_w * 0.5, yd0, yd0 + door_h, 0.12, "TimberDarkDE")
    _face_quad(fr, uc - 0.035, uc + 0.035, yd0, yd0 + door_h, 0.135, "SandstoneBuffDE")
    # gable apex sandstone cross + round medallion above portal
    _face_quad(fr, uc - 0.42, uc + 0.42, nave.eave_y + 1.15, nave.eave_y + 1.98, 0.06, "SandstoneBuffDE")
    _face_quad(fr, uc - 0.16, uc + 0.16, nave.eave_y + 0.72, nave.eave_y + 2.55, 0.065, "SandstoneBuffDE")

    def _face_poly_world(pts_uyd, d_off, mat):
        """Emit a convex polygon on a face frame given [(u, y), ...] at outward offset d_off."""
        world = [(p0x + ux * u + nx * d_off, y, p0z + uz * u + nz * d_off) for (u, y) in pts_uyd]
        locs = [scene.to_local(*q) for q in world]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        order = locs if (cnx * nx + cny * (-nz) >= 0.0) else list(reversed(locs))
        idxs = [scene.mesh.add_vert(*q) for q in order]
        scene.mesh.add_face(idxs, mat, uvs=[(0.5 + 0.5 * math.cos(k * 2.0 * math.pi / len(order)),
                                             0.5 + 0.5 * math.sin(k * 2.0 * math.pi / len(order))) for k in range(len(order))])

    # Cycle 4: carved sandstone rose window with dark glazing & gold tracery on the portal gable
    ros_u = uc
    ros_y = nave.eave_y - 1.92
    for (rad_, dd, mm, nseg) in ((0.98, 0.050, "SandstoneBuffDE", 12), (0.80, 0.068, "DialNavyDE", 12),
                                 (0.70, 0.082, "DialNavyDE", 12)):
        if mm == "DialNavyDE" and rad_ < 0.75:
            continue
        poly = [(ros_u + rad_ * math.cos(2.0 * math.pi * k / nseg), ros_y + rad_ * math.sin(2.0 * math.pi * k / nseg))
                for k in range(nseg)]
        _face_poly_world(poly, dd, mm)
    # gold ring + 8 radial spokes + hub of the rose window
    for k in range(8):
        ang = k * math.pi / 4.0
        cx1 = ros_u + math.cos(ang) * 0.74
        cy1 = ros_y + math.sin(ang) * 0.74
        cx0 = ros_u + math.cos(ang) * 0.16
        cy0 = ros_y + math.sin(ang) * 0.16
        tx_v, ty_v = -math.sin(ang), math.cos(ang)
        hw_ = 0.035
        quad_s = [(cx0 + tx_v * hw_, cy0 + ty_v * hw_), (cx1 + tx_v * hw_, cy1 + ty_v * hw_),
                  (cx1 - tx_v * hw_, cy1 - ty_v * hw_), (cx0 - tx_v * hw_, cy0 - ty_v * hw_)]
        _face_poly_world(quad_s, 0.094, "ClockGoldDE")
    _face_poly_world([(ros_u + 0.15 * math.cos(k * math.pi / 3.0), ros_y + 0.15 * math.sin(k * math.pi / 3.0)) for k in range(6)],
                     0.100, "ClockGoldDE")
    # gold outer rose-window ring (16-gon) for bold gable legibility
    for k in range(16):
        a0 = 2.0 * math.pi * k / 16.0
        a1 = 2.0 * math.pi * (k + 1) / 16.0
        _face_poly_world([(ros_u + 0.83 * math.cos(a0), ros_y + 0.83 * math.sin(a0)),
                          (ros_u + 0.83 * math.cos(a1), ros_y + 0.83 * math.sin(a1)),
                          (ros_u + 0.74 * math.cos(a1), ros_y + 0.74 * math.sin(a1)),
                          (ros_u + 0.74 * math.cos(a0), ros_y + 0.74 * math.sin(a0))], 0.096, "ClockGoldDE")

    # projecting sandstone portal hood + 3 granite steps + wrought-iron lantern in front of portal
    _face_quad(fr, uc - door_w * 0.5 - 0.42, uc + door_w * 0.5 + 0.42, yd0 + door_h + fw, yd0 + door_h + fw + 0.30, 0.22, "SandstoneBuffDE")
    for k in range(3):
        sx = p0x + ux * uc + nx * (0.75 + 0.52 * k)
        sz = p0z + uz * uc + nz * (0.75 + 0.52 * k)
        add_obb(scene, sx, sz, math.atan2(uz, ux), 3.25, 1.10, nave.ground_y_min - 0.25, nave.ground_y_min + 0.42 - 0.17 * k,
                "granite_de" if k != 0 else "SandstoneBuffDE", skip_bottom=True)
    # wrought-iron bracket lantern beside the portal (reads in verify_chapel_portal)
    lan_u = uc - door_w * 0.5 - 0.95
    lan_bx = p0x + ux * lan_u + nx * 0.18
    lan_bz = p0z + uz * lan_u + nz * 0.18
    lan_tx = p0x + ux * lan_u + nx * 0.62
    lan_tz = p0z + uz * lan_u + nz * 0.62
    lan_y = yd0 + 2.42
    add_obb(scene, lan_bx, lan_bz, math.atan2(uz, ux), 0.09, 0.45, lan_y + 0.30, lan_y + 0.38, "TimberDarkDE", skip_bottom=True)
    add_obb(scene, lan_tx, lan_tz, 0.0, 0.075, 0.075, lan_y + 0.14, lan_y + 0.38, "TimberDarkDE", skip_bottom=True)
    add_obb(scene, lan_tx, lan_tz, 0.0, 0.28, 0.28, lan_y - 0.26, lan_y + 0.16, "ClockGoldDE", skip_bottom=True)
    add_obb(scene, lan_tx, lan_tz, 0.0, 0.36, 0.36, lan_y + 0.14, lan_y + 0.25, "TimberDarkDE", skip_bottom=True)
    add_obb(scene, lan_tx, lan_tz, 0.0, 0.36, 0.36, lan_y - 0.34, lan_y - 0.24, "TimberDarkDE", skip_bottom=True)
    for (lx_, lz_) in ((0.15, 0.15), (-0.15, 0.15), (0.15, -0.15), (-0.15, -0.15)):
        add_obb(scene, lan_tx + lx_, lan_tz + lz_, 0.0, 0.055, 0.055, lan_y - 0.24, lan_y + 0.14, "TimberDarkDE", skip_bottom=True)

    # North sacristy / chancel wing (smaller gable volume with sandstone eave band)
    sac_fp = rect_pts(10519.2, -8040.6, 5.4, 4.0, 10.0)
    try:
        sac = scene.add_building(
            footprint_xz=sac_fp, floors=1, floor_h=3.4,
            roof="gable", roof_mat="roof_slate_de", wall_mat="stone_wall_de",
            plinth_h=0.6, mask=False, collider=True, name="ks098_chapel_sacristy",
        )
        for ei_s in range(len(sac_fp)):
            fr_s = sac.faces[str(ei_s)]
            _face_quad(fr_s, 0.0, fr_s["L"], sac.eave_y - 0.26, sac.eave_y + 0.02, 0.075, "SandstoneBuffDE")
            # small hipped-roof dormer/lancet window on the broadest sacristy wall
            if ei_s == 0:
                emit_fast_window(scene, fr_s, fr_s["L"] * 0.5, sac.plinth_top_y + 1.15, 0.72, 1.55,
                                 "WhiteFrameDE", style="casement")
                ucs = fr_s["L"] * 0.5
                _face_quad(fr_s, ucs - 0.52, ucs + 0.52, sac.plinth_top_y + 1.35, sac.plinth_top_y + 1.55, 0.052, "SandstoneBuffDE")
                _face_quad(fr_s, ucs - 0.48, ucs + 0.48, sac.plinth_top_y + 0.96, sac.plinth_top_y + 1.10, 0.085, "SandstoneBuffDE")
        try:
            sac.flush_faces()
        except Exception:
            pass
    except Exception as e:
        print("  [chapel] sacristy warn:", e)

    # Octagonal stone bell turret on the nave ridge toward the west end
    tcx, tcz = 10517.2, -8047.4
    t_rad = 1.58
    y_bot = nave.ground_y_min - 0.55
    y_turret_base = nave.eave_y - 1.2
    y_turret_top = nave.eave_y + 3.95
    loc = scene.to_local(tcx, y_bot, tcz)
    scene.mesh.add_cylinder_world(loc[0], loc[1], y_bot - scene.anchor_y, y_turret_top - scene.anchor_y,
                                  t_rad, "stone_wall_de", segs=8, cap_top=False)
    # warm sandstone belt courses at turret base & top + projecting cornice
    scene.mesh.add_cylinder_world(loc[0], loc[1], (nave.eave_y - 0.35) - scene.anchor_y, (nave.eave_y + 0.10) - scene.anchor_y,
                                  t_rad + 0.14, "SandstoneBuffDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(loc[0], loc[1], (y_turret_top - 0.52) - scene.anchor_y, (y_turret_top - 0.20) - scene.anchor_y,
                                  t_rad + 0.11, "SandstoneBuffDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(loc[0], loc[1], (y_turret_top - 0.30) - scene.anchor_y, y_turret_top - scene.anchor_y,
                                  t_rad + 0.26, "granite_de", segs=8, cap_top=True)
    # sandstone corner pilaster strips on 8 faces
    for k in range(8):
        a = k * math.pi / 4.0
        px = tcx + math.cos(a) * (t_rad + 0.02)
        pz = tcz + math.sin(a) * (t_rad + 0.02)
        add_obb(scene, px, pz, a, 0.26, 0.20, nave.eave_y - 0.2, y_turret_top - 0.18, "SandstoneBuffDE")
    # louvres on 4 cardinal faces with sandstone framing
    for k in range(4):
        a = k * math.pi * 0.5
        lx = tcx + math.cos(a) * (t_rad + 0.02)
        lz = tcz + math.sin(a) * (t_rad + 0.02)
        add_obb(scene, lx, lz, a + math.pi * 0.5, 1.08, 0.14, y_turret_top - 2.75, y_turret_top - 1.05, "SandstoneBuffDE")
        add_obb(scene, lx + math.cos(a) * 0.06, lz + math.sin(a) * 0.06, a + math.pi * 0.5, 0.84, 0.10,
                y_turret_top - 2.58, y_turret_top - 1.22, "TimberDarkDE")
    # Cycle 4/5: enlarged carved sandstone clock medallion with navy dial, bold gold ring, ticks & hands
    a_med = math.radians(135.0)
    mx_m = tcx + math.cos(a_med) * (t_rad + 0.10)
    mz_m = tcz + math.sin(a_med) * (t_rad + 0.10)
    add_obb(scene, mx_m, mz_m, a_med + math.pi * 0.5, 1.42, 0.15, y_turret_top - 1.20, y_turret_top + 0.06, "SandstoneBuffDE")
    # dial face normal direction & in-plane axes (facing outward radially along a_med)
    dnx, dnz = math.cos(a_med), math.sin(a_med)
    dtx, dtz = -math.sin(a_med), math.cos(a_med)
    d_cx = mx_m + dnx * 0.092
    d_cz = mz_m + dnz * 0.092
    d_cy = y_turret_top - 0.565

    def _dial_poly(pts_rt, d_off, mat):
        # pts_rt: [(right, up), ...] in dial plane
        world = [(d_cx + dtx * r_ + dnx * d_off, d_cy + up_, d_cz + dtz * r_ + dnz * d_off) for (r_, up_) in pts_rt]
        locs = [scene.to_local(*q) for q in world]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        order = locs if (cnx * dnx + cny * (-dnz) >= 0.0) else list(reversed(locs))
        idxs = [scene.mesh.add_vert(*q) for q in order]
        scene.mesh.add_face(idxs, mat, uvs=[(0.5, 0.5)] * len(order))

    _dial_poly([(0.56 * math.cos(2.0 * math.pi * k / 16.0), 0.56 * math.sin(2.0 * math.pi * k / 16.0)) for k in range(16)],
               0.006, "DialNavyDE")
    # bold gold outer ring (16-gon annulus as thin trapezoids) + 12 hour ticks + hub + clock hands
    for k in range(16):
        a0 = 2.0 * math.pi * k / 16.0
        a1 = 2.0 * math.pi * (k + 1) / 16.0
        _dial_poly([(0.55 * math.cos(a0), 0.55 * math.sin(a0)), (0.55 * math.cos(a1), 0.55 * math.sin(a1)),
                    (0.44 * math.cos(a1), 0.44 * math.sin(a1)), (0.44 * math.cos(a0), 0.44 * math.sin(a0))],
                   0.016, "ClockGoldDE")
    for k in range(12):
        ang = k * math.pi / 6.0
        ca_, sa_ = math.cos(ang), math.sin(ang)
        r_a, r_b = (0.27, 0.43) if k % 3 == 0 else (0.33, 0.43)
        hw_ = 0.034 if k % 3 == 0 else 0.021
        _dial_poly([(ca_ * r_a - sa_ * hw_, sa_ * r_a + ca_ * hw_), (ca_ * r_b - sa_ * hw_, sa_ * r_b + ca_ * hw_),
                    (ca_ * r_b + sa_ * hw_, sa_ * r_b - ca_ * hw_), (ca_ * r_a + sa_ * hw_, sa_ * r_a - ca_ * hw_)],
                   0.014, "ClockGoldDE")
    # minute hand (toward ~2 o'clock) + shorter hour hand (toward ~10 o'clock) + hub
    for (ang_h, ln_h, wd_h) in ((math.radians(62.0), 0.42, 0.030), (math.radians(152.0), 0.29, 0.040)):
        ca_, sa_ = math.cos(ang_h), math.sin(ang_h)
        _dial_poly([(-sa_ * wd_h, ca_ * wd_h), (ca_ * ln_h - sa_ * wd_h, sa_ * ln_h + ca_ * wd_h),
                    (ca_ * ln_h + sa_ * wd_h, sa_ * ln_h - ca_ * wd_h), (sa_ * wd_h, -ca_ * wd_h)],
                   0.022, "ClockGoldDE")
    _dial_poly([(0.075 * math.cos(2.0 * math.pi * k / 8.0), 0.075 * math.sin(2.0 * math.pi * k / 8.0)) for k in range(8)],
               0.026, "ClockGoldDE")
    # ribbed bright verdigris copper spire (thicker silhouette against sky)
    y_spire = y_turret_top + 5.25
    add_spire(scene, tcx, tcz, y_turret_top, y_spire, t_rad + 0.46, "CopperPatinaDE", segs=8, yaw=math.pi / 8.0)
    # standing-seam copper ribs along the 8 spire hips (lighter oxidized patina highlights)
    for k in range(8):
        a = math.pi / 8.0 + k * math.pi / 4.0
        r0 = t_rad + 0.50
        bx0 = tcx + math.cos(a) * r0
        bz0 = tcz + math.sin(a) * r0
        mx_r = tcx + math.cos(a) * r0 * 0.52
        mz_r = tcz + math.sin(a) * r0 * 0.52
        add_seg_box(scene, bx0, bz0, mx_r, mz_r, 0.085, y_turret_top + 0.10, y_turret_top + 0.16, "CopperLightPatinaDE", skip_bottom=True)
        # sloped raised rib via thin tapered boxes stepping up the spire
        for st in range(3):
            f0 = (st + 0.15) / 3.0
            f1 = (st + 0.95) / 3.0
            ax = tcx + math.cos(a) * r0 * (1.0 - f0)
            az = tcz + math.sin(a) * r0 * (1.0 - f0)
            bx = tcx + math.cos(a) * r0 * (1.0 - f1)
            bz = tcz + math.sin(a) * r0 * (1.0 - f1)
            ya = y_turret_top + (y_spire - y_turret_top) * f0
            yb = y_turret_top + (y_spire - y_turret_top) * f1
            add_seg_box(scene, ax, az, bx, bz, 0.075, ya, yb, "CopperLightPatinaDE", skip_bottom=True)
    # gilded finial + cross at spire tip
    add_obb(scene, tcx, tcz, 0.0, 0.11, 0.11, y_spire - 0.85, y_spire + 1.55, "GoldFinialDE")
    add_obb(scene, tcx, tcz, 0.75, 0.78, 0.10, y_spire + 0.96, y_spire + 1.09, "GoldFinialDE")
    print(f"  [chapel] nave ground={nave.ground_y_min:.2f} eave={nave.eave_y:.2f} spire_tip={y_spire + 1.55:.2f}")
    try:
        nave.flush_faces()
    except Exception:
        pass
    return {"fp": nave_fp, "ground": grd}


def add_slim_tower(scene, cx, cz, w, h, mat="ConcreteLightDE", cap_mat="roof_metal_de", name="tower"):
    """Slim industrial tower / elevator with concrete shaft, cap and ladder rail."""
    fp = rect_pts(cx, cz, w, w, 0.0)
    fp = safe_footprint(scene, fp, min_area=10.0, max_pts=6)
    if fp is None:
        return None
    floors = max(1, int(round((h - 0.6) / 3.25)))
    floor_h = max(2.7, (h - 0.6) / floors)
    bh = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
        roof="flat", roof_mat=cap_mat, wall_mat=mat,
        plinth_h=0.6, mask=False, collider=True, name=name,
    )
    # roof cap + antenna
    cxg, czg = poly_centroid(fp)
    yt = bh.eave_y + 0.25
    add_wbox(scene, cxg - w * 0.32, cxg + w * 0.32, czg - w * 0.32, czg + w * 0.32, yt, yt + 1.25, cap_mat, skip_bottom=True)
    add_obb(scene, cxg, czg, 0.0, 0.09, 0.09, yt + 1.2, yt + 3.4, "GalvSteelDE")
    fr = bh.faces["0"]
    emit_sticker_window(scene, fr, fr["L"] * 0.5, bh.plinth_top_y + 2.0, 0.9, 1.2, "DarkMetalFrameDE")
    fr = bh.faces["2"]
    emit_sticker_window(scene, fr, fr["L"] * 0.5, bh.plinth_top_y + floor_h * max(1, floors - 2), 0.9, 1.2, "DarkMetalFrameDE")
    try:
        bh.flush_faces()
    except Exception:
        pass
    return {"fp": fp}


def build_huge_hall(scene, bounds=None):
    """Bespoke clipped white logistics hall (way/189261644): flat roof, loading docks,
    ribbon windows, roof monitors, HVAC."""
    fp = [(11623.5, -7801.0), (11799.5, -7801.0), (11799.5, -7831.0), (11716.2, -7904.7)]
    fp = ensure_ccw(fp)
    if not _poly_in_bounds(fp, bounds, margin=0.5):
        return None
    bh = scene.add_building(
        footprint_xz=fp, floors=2, floor_h=2.9,
        roof="flat", roof_mat="roof_metal_de", wall_mat="plaster_grey_de",
        plinth_h=0.45, mask=False, collider=True, name="ks098_huge_hall",
    )
    n_edges = len(fp)
    eave = bh.eave_y
    target = (11670.1, -7852.85)
    best_ei, best_d = 0, 1e9
    for i in range(n_edges):
        fr = bh.faces[str(i)]
        px, pz = fr["p0"]
        mx = px + fr["ux"] * fr["L"] * 0.5
        mz = pz + fr["uz"] * fr["L"] * 0.5
        dd = math.hypot(mx - target[0], mz - target[1])
        if dd < best_d:
            best_d, best_ei = dd, i
    fr_sw = bh.faces[str(best_ei)]
    L_sw = fr_sw["L"]
    # Loading docks on SW diagonal face
    for frac in (0.16, 0.36, 0.56, 0.76, 0.90):
        emit_door_bay(scene, fr_sw, L_sw * frac, 4.0, 3.1, bh.plinth_top_y - 0.35, depth=0.07)
    for frac in (0.36, 0.76):
        uc = L_sw * frac
        pxa = fr_sw["p0"][0] + fr_sw["ux"] * uc + fr_sw["nx"] * 0.72
        pza = fr_sw["p0"][1] + fr_sw["uz"] * uc + fr_sw["nz"] * 0.72
        yaw_d = math.atan2(fr_sw["uz"], fr_sw["ux"])
        add_obb(scene, pxa, pza, yaw_d, 6.6, 1.5, eave - 1.05, eave - 0.87, "roof_metal_de", skip_bottom=True)
    # Upper ribbon windows on all faces (bump frames)
    for i in range(n_edges):
        fr = bh.faces[str(i)]
        L = fr["L"]
        if L < 12.0:
            continue
        nb = max(2, min(6, int(L / 14.0)))
        uc_off = 3.0
        usable = max(2.0, L - 2.0 * uc_off)
        for b in range(nb):
            uc = uc_off + usable * (b + 0.5) / nb
            emit_sticker_window(scene, fr, uc, eave - 1.55, 2.2, 1.05, "DarkMetalFrameDE")
    # Roof monitors aligned with SW diagonal
    diag_yaw = math.atan2(fr_sw["uz"], fr_sw["ux"])
    roof_y = eave + 0.16
    for (mx, mz, ml) in ((11742.0, -7842.0, 24.0), (11772.0, -7812.0, 20.0)):
        add_obb(scene, mx, mz, diag_yaw, ml, 1.9, roof_y, roof_y + 0.95, "ConcreteLightDE", skip_bottom=True)
        add_obb(scene, mx, mz, diag_yaw, ml + 0.4, 2.15, roof_y + 0.95, roof_y + 1.05, "roof_metal_de", skip_bottom=True)
    add_wbox(scene, 11758.0, 11764.0, -7820.0, -7815.0, roof_y, roof_y + 1.3, "plaster_grey_de", skip_bottom=True)
    add_wbox(scene, 11778.0, 11784.0, -7826.0, -7821.0, roof_y, roof_y + 1.3, "plaster_grey_de", skip_bottom=True)
    try:
        bh.flush_faces()
    except Exception:
        pass
    return {"fp": fp, "area": abs(poly_signed_area(fp))}


def build_fulda_lock(scene):
    """Bespoke Fuldaschleuse Wolfsanger on real FSB terrain (x 10840..10990).
    NO river-wide opaque water sheet: the live engine COVER_WATER cells (z -8543..-8487)
    render reflective water upstream & downstream around the three weir piers."""
    fsb = scene.fsb

    # ---- 1. Weir head concrete platform (stepped to stay clear of access road asphalt at NE) ----
    yb = 134.0
    # main slab (x 10864..10932, z -8652..-8624) + east step (x 10932..10942, z -8644..-8624)
    add_wbox_m(scene, 10864.0, 10932.0, -8652.0, -8624.0, yb, 136.30, "concrete_conc")
    add_wbox_m(scene, 10932.0, 10942.0, -8644.0, -8624.0, yb, 136.30, "concrete_conc")
    # light-grey weathered coping deck + raised crest walkway
    add_wbox_m(scene, 10863.4, 10932.6, -8652.6, -8623.4, 136.30, 136.42, "ConcreteLightDE", skip_bottom=True)
    add_wbox_m(scene, 10931.4, 10942.6, -8644.6, -8623.4, 136.30, 136.42, "ConcreteLightDE", skip_bottom=True)
    add_wbox_m(scene, 10875.0, 10930.0, -8650.0, -8630.0, 136.42, 137.05, "ConcreteLightDE", skip_bottom=True)
    add_wbox_m(scene, 10874.2, 10930.8, -8650.8, -8629.2, 137.05, 137.18, "granite_de", skip_bottom=True)
    # 4 descending steps on the south side down toward lock head
    for k in range(4):
        top_y = 136.30 - k * 0.26
        z0 = -8624.0 + k * 0.62
        add_wbox_m(scene, 10890.0, 10914.0, z0, z0 + 0.65, yb, top_y, "ConcreteLightDE", skip_bottom=True)
    # bright yellow safety handrail with white mid-rail + posts along north, west, east edges of platform
    yr0, yr1 = 137.18, 137.18 + 1.02
    for (xa, za, xb, zb) in (
        (10864.4, -8652.4, 10931.8, -8652.4),   # north edge (main slab)
        (10931.8, -8644.2, 10941.6, -8644.2),   # north edge (east step)
        (10941.6, -8644.2, 10941.6, -8624.4),   # east step east edge
        (10864.4, -8652.4, 10864.4, -8624.4),   # west edge
        (10864.4, -8624.4, 10941.6, -8624.4),   # south edge (with gap for steps at x 10890..10914)
    ):
        if za == -8624.4 and zb == -8624.4:
            for (xa2, xb2) in ((10864.4, 10890.0), (10914.0, 10941.6)):
                add_seg_box(scene, xa2, -8624.4, xb2, -8624.4, 0.085, yr0 + 0.93, yr1, "SafetyYellowDE", skip_bottom=True)
                add_seg_box(scene, xa2, -8624.4, xb2, -8624.4, 0.055, yr0 + 0.46, yr0 + 0.52, "WhiteEnamelDE", skip_bottom=True)
                for k in range(max(2, int((xb2 - xa2) / 4.2)) + 1):
                    px = xa2 + (xb2 - xa2) * k / float(max(1, int((xb2 - xa2) / 4.2)))
                    add_obb(scene, px, -8624.4, 0.0, 0.085, 0.085, 135.8, yr1, "SafetyYellowDE", skip_bottom=True)
            continue
        add_seg_box(scene, xa, za, xb, zb, 0.085, yr0 + 0.93, yr1, "SafetyYellowDE", skip_bottom=True)
        add_seg_box(scene, xa, za, xb, zb, 0.055, yr0 + 0.46, yr0 + 0.52, "WhiteEnamelDE", skip_bottom=True)
        n_posts = max(2, int(math.hypot(xb - xa, zb - za) / 4.2))
        for k in range(n_posts + 1):
            t = k / float(n_posts)
            px, pz = xa + (xb - xa) * t, za + (zb - za) * t
            add_obb(scene, px, pz, 0.0, 0.085, 0.085, 135.8, yr1, "SafetyYellowDE", skip_bottom=True)
    # 86 bright yellow curb blocks along the south edge in front of platform
    add_wbox_m(scene, 10864.0, 10932.0, -8624.05, -8623.75, 135.85, 136.14, "SafetyYellowDE", skip_bottom=True)

    # ---- 1b. Tall red-and-white maritime signal masts (Schleusensignale) — Cycle 4: thicker, bolder ----
    def add_signal_mast(mx, mz, y_base, y_top, arm_yaw_deg=0.0):
        # concrete pedestal + alternating white enamel / bold red steel bands (1.25 m each, 0.26 m square)
        add_obb(scene, mx, mz, 0.0, 0.52, 0.52, y_base - 0.5, y_base + 0.42, "ConcreteLightDE", skip_bottom=True)
        y = y_base + 0.42
        band = 0
        while y < y_top:
            y2 = min(y_top, y + 1.26)
            mat = "RedSteelDE" if band % 2 == 0 else "WhiteEnamelDE"
            add_obb(scene, mx, mz, 0.0, 0.26, 0.26, y, y2, mat, skip_bottom=(band > 0))
            y = y2
            band += 1
        # large signal board housing near top + twin red/green round lights + white disc
        ay = math.radians(arm_yaw_deg)
        ax, az = -math.sin(ay), -math.cos(ay)
        add_obb(scene, mx + ax * 0.60, mz + az * 0.60, ay, 0.16, 1.30, y_top - 1.22, y_top - 0.34, "WhiteEnamelDE", skip_bottom=True)
        add_obb(scene, mx + ax * 0.94, mz + az * 0.94, ay, 0.10, 0.50, y_top - 1.14, y_top - 0.50, "RedSteelDE", skip_bottom=True)
        add_obb(scene, mx + ax * 0.94, mz + az * 0.94, ay, 0.10, 0.50, y_top - 1.85, y_top - 1.21, "SignalGreenDE", skip_bottom=True)
        add_obb(scene, mx + ax * 1.02, mz + az * 1.02, ay, 0.06, 0.24, y_top - 0.94, y_top - 0.70, "WhiteEnamelDE", skip_bottom=True)
        add_obb(scene, mx + ax * 1.02, mz + az * 1.02, ay, 0.06, 0.24, y_top - 1.65, y_top - 1.41, "WhiteEnamelDE", skip_bottom=True)
        # yellow identification plate mid-mast + top crossbar antenna
        add_obb(scene, mx + ax * 0.20, mz + az * 0.20, ay, 0.08, 0.62, y_base + 2.2, y_base + 2.75, "SafetyYellowDE", skip_bottom=True)
        add_obb(scene, mx, mz, ay, 0.78, 0.085, y_top + 0.02, y_top + 0.16, "GalvSteelDE", skip_bottom=True)
        add_obb(scene, mx, mz, 0.0, 0.06, 0.06, y_top + 0.1, y_top + 0.78, "GalvSteelDE", skip_bottom=True)
        add_obb(scene, mx, mz, 0.0, 0.16, 0.16, y_top + 0.76, y_top + 0.90, "RedSteelDE", skip_bottom=True)

    # 2 masts at the head platform corners + 2 flanking the lock tail entrance
    add_signal_mast(10866.4, -8650.4, 135.6, 144.7, 55.0)
    add_signal_mast(10938.8, -8634.6, 135.6, 144.7, 215.0)
    add_signal_mast(10879.0, -8552.1, 133.4, 142.4, 60.0)
    add_signal_mast(10893.0, -8547.9, 133.4, 142.4, 220.0)

    # ---- 2. Lock chamber: head (10908,-8624) to tail (10886,-8550) in real terrain ----
    Hx, Hz = 10908.0, -8624.0
    Tx, Tz = 10886.0, -8550.0
    L = math.hypot(Tx - Hx, Tz - Hz)
    ux, uz = (Tx - Hx) / L, (Tz - Hz) / L
    px, pz = -uz, ux
    y_wall_bot = 132.35
    y_wall_top = 136.15
    inner_half = 4.05
    wall_t = 1.05
    off = inner_half + wall_t * 0.5
    for sgn in (-1.0, 1.0):
        wx0 = Hx + px * off * sgn
        wz0 = Hz + pz * off * sgn
        wx1 = Tx + px * off * sgn
        wz1 = Tz + pz * off * sgn
        add_seg_box(scene, wx0, wz0, wx1, wz1, wall_t, y_wall_bot, y_wall_top, "concrete_conc")
        # light-grey concrete coping + weathered granite lip
        add_seg_box(scene, wx0, wz0, wx1, wz1, wall_t + 0.22, y_wall_top, y_wall_top + 0.10, "ConcreteLightDE", skip_bottom=True)
        add_seg_box(scene, wx0, wz0, wx1, wz1, wall_t + 0.10, y_wall_top + 0.10, y_wall_top + 0.19, "granite_de", skip_bottom=True)
        # bright yellow/white safety railing along the full chamber wall coping
        rx_o = off + wall_t * 0.42
        ra0x = Hx + px * rx_o * sgn
        ra0z = Hz + pz * rx_o * sgn
        ra1x = Tx + px * rx_o * sgn
        ra1z = Tz + pz * rx_o * sgn
        y_rail0 = y_wall_top + 0.19
        add_seg_box(scene, ra0x, ra0z, ra1x, ra1z, 0.075, y_rail0 + 0.88, y_rail0 + 0.98, "SafetyYellowDE", skip_bottom=True)
        add_seg_box(scene, ra0x, ra0z, ra1x, ra1z, 0.050, y_rail0 + 0.44, y_rail0 + 0.49, "WhiteEnamelDE", skip_bottom=True)
        n_rp = 13
        for k in range(n_rp + 1):
            t = k / float(n_rp)
            rx = ra0x + (ra1x - ra0x) * t
            rz = ra0z + (ra1z - ra0z) * t
            add_obb(scene, rx, rz, 0.0, 0.065, 0.065, y_rail0, y_rail0 + 0.98, "SafetyYellowDE", skip_bottom=True)
        # dark cast-iron mooring bollards on outer coping
        for t in (0.15, 0.38, 0.62, 0.85):
            bx = Hx + (Tx - Hx) * t + px * off * sgn
            bz = Hz + (Tz - Hz) * t + pz * off * sgn
            add_obb(scene, bx, bz, 0.0, 0.26, 0.26, y_wall_top + 0.19, y_wall_top + 0.58, "plinth_dark_de", skip_bottom=True)

    # chamber water surface strictly inside the lock walls (NOT over the Fulda river)
    y_ch_water = 134.68
    c1 = (Hx - ux * 0.2 - px * inner_half, Hz - uz * 0.2 - pz * inner_half)
    c2 = (Hx - ux * 0.2 + px * inner_half, Hz - uz * 0.2 + pz * inner_half)
    c3 = (Tx + ux * 2.2 + px * inner_half, Tz + uz * 2.2 + pz * inner_half)
    c4 = (Tx + ux * 2.2 - px * inner_half, Tz + uz * 2.2 - pz * inner_half)
    emit_world_quad(scene, [(c1[0], y_ch_water, c1[1]), (c2[0], y_ch_water, c2[1]),
                            (c3[0], y_ch_water, c3[1]), (c4[0], y_ch_water, c4[1])],
                    "LockWaterDE", out_w=(0.0, 1.0, 0.0))

    # ---- 3. Twin steel mitre gates + tall steel lifting-gantry towers with counterweights ----
    def add_gate_gantry(cx, cz, label):
        # H-frame steel portal spanning the chamber: 2 heavy columns + haunched cross girder + sheaves + weights
        half_span = off + wall_t * 0.5 + 0.75
        pL = (cx - px * half_span, cz - pz * half_span)
        pR = (cx + px * half_span, cz + pz * half_span)
        y_col_bot = 132.9
        y_col_top = 142.3
        for (gx, gz) in (pL, pR):
            add_obb(scene, gx, gz, 0.0, 0.60, 0.60, y_col_bot, y_col_top, "GalvSteelDE")
            add_obb(scene, gx, gz, 0.0, 0.78, 0.78, y_col_bot, 136.2, "concrete_conc")
            # bright white/red hazard collar + base plate on each column for 80 m contrast
            add_obb(scene, gx, gz, 0.0, 0.68, 0.68, 136.2, 138.4, "WhiteEnamelDE", skip_bottom=True)
            add_obb(scene, gx, gz, 0.0, 0.70, 0.70, 137.1, 137.6, "RedSteelDE", skip_bottom=True)
            add_obb(scene, gx, gz, 0.0, 0.76, 0.76, y_col_top - 0.55, y_col_top - 0.22, "SafetyYellowDE", skip_bottom=True)
            # diagonal brace to portal beam
            bxm = gx + (cx - gx) * 0.42
            bzm = gz + (cz - gz) * 0.42
            add_seg_box(scene, gx, gz, bxm, bzm, 0.20, 139.8, 140.06, "GalvSteelDE", skip_bottom=True)
            # large hanging counterweight blocks (bright yellow base + white top hazard bands)
            for wi, wy0 in enumerate((136.9, 138.15)):
                wmat = "SafetyYellowDE" if wi == 0 else "WhiteEnamelDE"
                add_obb(scene, gx - ux * 0.62, gz - uz * 0.62, 0.0, 0.88, 0.58, wy0, wy0 + 1.12, wmat, skip_bottom=True)
                add_obb(scene, gx - ux * 0.62, gz - uz * 0.62, 0.0, 0.92, 0.62, wy0 + 0.42, wy0 + 0.64,
                        "RedSteelDE" if wi == 0 else "SafetyYellowDE", skip_bottom=True)
            add_obb(scene, gx - ux * 0.62, gz - uz * 0.62, 0.0, 0.11, 0.11, y_col_top - 1.25, y_col_top + 0.05, "GalvSteelDE", skip_bottom=True)
        # heavy cross girder over the chamber (two chords + web)
        add_seg_box(scene, pL[0], pL[1], pR[0], pR[1], 0.80, y_col_top - 1.00, y_col_top - 0.24, "GalvSteelDE", skip_bottom=True)
        add_seg_box(scene, pL[0], pL[1], pR[0], pR[1], 0.42, y_col_top - 0.26, y_col_top + 0.18, "SafetyYellowDE", skip_bottom=True)
        # red/white hazard tips on girder ends
        for (ex, ez) in (pL, pR):
            add_obb(scene, ex, ez, 0.0, 1.05, 1.05, y_col_top - 0.28, y_col_top + 0.22, "RedSteelDE", skip_bottom=True)
        # twin hoist sheaves / gearboxes above the gate apex
        for sgn_w in (-1.65, 1.65):
            wx_s = cx + px * sgn_w
            wz_s = cz + pz * sgn_w
            add_obb(scene, wx_s, wz_s, math.atan2(pz, px), 0.44, 0.92, y_col_top - 1.58, y_col_top - 0.92, "RedSteelDE", skip_bottom=True)
            add_obb(scene, wx_s, wz_s, math.atan2(pz, px), 0.62, 0.62, y_col_top - 0.98, y_col_top - 0.54, "WhiteEnamelDE", skip_bottom=True)
        # Cycle 5: industrial winch gearboxes, grooved capstan drums + hanging steel hoist chains
        for col_i, (gx, gz) in enumerate((pL, pR)):
            in_s = 1.0 if col_i == 0 else -1.0
            wx_g = gx + px * in_s * 0.46
            wz_g = gz + pz * in_s * 0.46
            add_obb(scene, wx_g, wz_g, math.atan2(pz, px), 0.56, 0.74, y_col_top - 1.92, y_col_top - 0.98, "WinchGearDE", skip_bottom=True)
            add_obb(scene, wx_g, wz_g, math.atan2(pz, px), 0.66, 0.84, y_col_top - 1.02, y_col_top - 0.86, "GalvSteelDE", skip_bottom=True)
            # vertical winch capstan drum (10-sided cylinder) beside the gearbox
            try:
                ldrum = scene.to_local(wx_g + px * in_s * 0.42, y_col_top - 1.62, wz_g + pz * in_s * 0.42)
                scene.mesh.add_cylinder_world(ldrum[0], ldrum[1], (y_col_top - 1.62) - scene.anchor_y,
                                              (y_col_top - 1.00) - scene.anchor_y, 0.23, "WinchGearDE", segs=10, cap_top=True)
                scene.mesh.add_cylinder_world(ldrum[0], ldrum[1], (y_col_top - 1.56) - scene.anchor_y,
                                              (y_col_top - 1.42) - scene.anchor_y, 0.27, "HoistChainDE", segs=10, cap_top=False)
            except Exception:
                pass
            # alternating steel hoist chain links hanging down the chamber-side column face
            chx = gx + px * in_s * 0.36
            chz = gz + pz * in_s * 0.36
            for li in range(6):
                ly_ = y_col_top - 1.15 - li * 0.34
                yyaw = math.atan2(pz, px) if li % 2 == 0 else (math.atan2(pz, px) + math.pi * 0.5)
                add_obb(scene, chx, chz, yyaw, 0.115, 0.19, ly_ - 0.20, ly_ + 0.20, "HoistChainDE", skip_bottom=True)
        # hoist chains dropped from the twin apex sheaves down into the lock chamber
        for sgn_w in (-1.65, 1.65):
            wx_s = cx + px * sgn_w
            wz_s = cz + pz * sgn_w
            for li in range(5):
                ly_ = y_col_top - 1.02 - li * 0.34
                yyaw = math.atan2(pz, px) if li % 2 == 0 else (math.atan2(pz, px) + math.pi * 0.5)
                add_obb(scene, wx_s, wz_s, yyaw, 0.105, 0.18, ly_ - 0.20, ly_ + 0.20, "HoistChainDE", skip_bottom=True)
        # central hoist cable / chain drop + overhead walkway rail
        add_seg_box(scene, cx, cz, cx, cz, 0.09, 136.4, y_col_top - 0.9, "plinth_dark_de", skip_bottom=True)
        add_seg_box(scene, pL[0], pL[1], pR[0], pR[1], 0.07, y_col_top + 0.96, y_col_top + 1.06, "SafetyYellowDE", skip_bottom=True)
        for q_ in (0.08, 0.5, 0.92):
            qx = pL[0] + (pR[0] - pL[0]) * q_
            qz = pL[1] + (pR[1] - pL[1]) * q_
            add_obb(scene, qx, qz, 0.0, 0.085, 0.085, y_col_top + 0.16, y_col_top + 1.06, "SafetyYellowDE", skip_bottom=True)

    def add_mitre_gate(cx, cz, apex_sign):
        g_half = inner_half + 0.25
        ax_m = cx + ux * apex_sign * 3.2
        az_m = cz + uz * apex_sign * 3.2
        for sgn in (-1.0, 1.0):
            hx = cx + px * g_half * sgn
            hz = cz + pz * g_half * sgn
            add_seg_box(scene, hx, hz, ax_m, az_m, 0.56, 132.9, y_wall_top - 0.06, "LockGateSteelDE")
            # bright white/yellow top rib along gate edge
            add_seg_box(scene, hx, hz, ax_m, az_m, 0.12, y_wall_top - 0.06, y_wall_top + 0.08, "WhiteEnamelDE", skip_bottom=True)
            add_seg_box(scene, hx, hz, ax_m, az_m, 0.075, y_wall_top + 0.96, y_wall_top + 1.08, "SafetyYellowDE", skip_bottom=True)
            for t in (0.34, 0.72):
                rx = hx + (ax_m - hx) * t
                rz = hz + (az_m - hz) * t
                add_obb(scene, rx, rz, 0.0, 0.08, 0.08, y_wall_top - 0.05, y_wall_top + 1.05, "GalvSteelDE", skip_bottom=True)

    add_mitre_gate(Hx + ux * 4.6, Hz + uz * 4.6, +1.0)
    add_mitre_gate(Tx - ux * 4.6, Tz - uz * 4.6, -1.0)
    add_gate_gantry(Hx + ux * 4.6, Hz + uz * 4.6, "head")
    add_gate_gantry(Tx - ux * 4.6, Tz - uz * 4.6, "tail")

    # ---- 4. Service footbridge across the tail gate (galvanized deck, yellow rail, clear of gantry) ----
    bgx = Tx - ux * 4.6
    bgz = Tz - uz * 4.6
    # shift footbridge to tail side beyond tail gantry so both read clearly
    bgx = Tx + ux * 3.2
    bgz = Tz + uz * 3.2
    b0 = (bgx - px * 5.85, bgz - pz * 5.85)
    b1 = (bgx + px * 5.85, bgz + pz * 5.85)
    y_bridge = y_wall_top + 0.17
    add_seg_box(scene, b0[0], b0[1], b1[0], b1[1], 1.46, y_bridge - 0.14, y_bridge, "ConcreteLightDE")
    for sgn in (-1.0, 1.0):
        ox, oz = ux * 0.64 * sgn, uz * 0.64 * sgn
        add_seg_box(scene, b0[0] + ox, b0[1] + oz, b1[0] + ox, b1[1] + oz, 0.075,
                    y_bridge + 0.90, y_bridge + 1.00, "SafetyYellowDE", skip_bottom=True)
        add_seg_box(scene, b0[0] + ox, b0[1] + oz, b1[0] + ox, b1[1] + oz, 0.050,
                    y_bridge + 0.46, y_bridge + 0.52, "WhiteEnamelDE", skip_bottom=True)
        for t in (0.03, 0.30, 0.60, 0.92, 1.0):
            rx = b0[0] + (b1[0] - b0[0]) * t + ox
            rz = b0[1] + (b1[1] - b0[1]) * t + oz
            add_obb(scene, rx, rz, 0.0, 0.07, 0.07, y_bridge - 0.02, y_bridge + 0.99, "SafetyYellowDE", skip_bottom=True)

    # ---- 5. Weir piers, steel crest panels & white aerated nappe INSIDE the live river channel (z -8542..-8486) ----
    pier_bot = 132.2
    pier_top = 134.58
    for pxc in (10918.0, 10946.0, 10974.0):
        add_wbox_m(scene, pxc - 1.22, pxc + 1.22, -8542.0, -8486.0, pier_bot, pier_top, "concrete_conc")
        # weathered light-grey concrete pier coping cap
        add_wbox_m(scene, pxc - 1.34, pxc + 1.34, -8543.0, -8485.0, pier_top, pier_top + 0.14, "ConcreteLightDE", skip_bottom=True)
        add_wbox_m(scene, pxc - 1.20, pxc + 1.20, -8543.2, -8484.8, pier_top + 0.14, pier_top + 0.22, "granite_de", skip_bottom=True)
        # yellow/white hazard bollards on the pier nose & tail
        for (bz, bmat) in ((-8540.5, "SafetyYellowDE"), (-8487.5, "SafetyYellowDE")):
            add_obb(scene, pxc, bz, 0.0, 0.22, 0.22, pier_top + 0.22, pier_top + 0.86, bmat, skip_bottom=True)
    # steel weir crest panels spanning between the piers: dark steel deck + narrow bright white
    # crest nosing lip only at the downstream edge (Cycle 4b: no broad flat white top slab)
    for (xa, xb) in ((10919.22, 10944.78), (10947.22, 10972.78)):
        add_wbox_m(scene, xa, xb, -8521.0, -8509.2, 132.95, 134.05, "LockGateSteelDE")
        add_wbox_m(scene, xa, xb, -8509.6, -8508.6, 134.05, 134.24, "WhiteEnamelDE", skip_bottom=True)
        # steel crest deck ribs across the top (dark channel beams for contrast)
        for zr_ in (-8518.4, -8515.8, -8513.2, -8510.8):
            add_wbox_m(scene, xa + 0.3, xb - 0.3, zr_ - 0.22, zr_ + 0.22, 134.05, 134.13, "GalvSteelDE", skip_bottom=True)
    # Cycle 4: turbulent whitewater weir nappe — NO flat white slabs. The aerated nappe is built
    # from ~34 narrow, wavy, staggered foam streaks (4.2..9 m long along x, 0.4..1.3 m wide along z,
    # varying white / foam / pale-blue-grey shades + wavelets) with live engine river water clearly
    # visible between every streak. Each streak is a separate component with span_xz > 4 m,
    # comp_h < 0.35 m, nv < 400 -> exempt from levitation audit and never covers the river.
    _foam_rng = random.Random(9817)

    def emit_foam_strip(x0, x1, zc, w, y, mat, nseg=3, zig=0.30, dy=0.045, seed=0, tilt=0.0):
        """Organic whitewater foam streak: narrow irregular ribbon (per-node width + lateral/vertical
        wobble + end-to-end tilt across the flow) with live river water visible on both sides."""
        rng = random.Random(seed * 131 + 7)
        n = max(2, int(nseg))
        top_pts, bot_pts = [], []
        w_mod = 1.0
        for i in range(n + 1):
            t = i / float(n)
            x = x0 + (x1 - x0) * t
            zj = tilt * (t - 0.5) + (0.0 if i in (0, n) else rng.uniform(-zig, zig))
            yj = rng.uniform(-dy, dy)
            w_mod = max(0.45, min(1.65, w_mod * rng.uniform(0.78, 1.22)))
            ww = w * w_mod * (0.70 + 0.34 * math.sin(t * math.pi + seed * 0.9))
            top_pts.append((x, y + yj, zc + zj - ww * 0.5))
            bot_pts.append((x, y + yj - 0.012, zc + zj + ww * 0.5))
        idx_t = [scene.mesh.add_vert(*scene.to_local(*p)) for p in top_pts]
        idx_b = [scene.mesh.add_vert(*scene.to_local(*p)) for p in bot_pts]
        for i in range(n):
            la = scene.mesh.verts[idx_t[i]]
            lb = scene.mesh.verts[idx_b[i]]
            lc = scene.mesh.verts[idx_b[i + 1]]
            ld = scene.mesh.verts[idx_t[i + 1]]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            if e1[1] * e2[2] - e1[2] * e2[1] >= 0.0:
                scene.mesh.add_face((idx_t[i], idx_b[i], idx_b[i + 1], idx_t[i + 1]), mat,
                                    uvs=[(0, 0), (0, w), (1, w), (1, 0)], smooth=True)
            else:
                scene.mesh.add_face((idx_b[i], idx_t[i], idx_t[i + 1], idx_b[i + 1]), mat,
                                    uvs=[(0, w), (0, 0), (1, 0), (1, w)], smooth=True)

    # Per-bay foam streaking (bay1 x 10919.6..10944.4, bay2 x 10947.6..10972.4), downstream is +z.
    # Cycle 5: volumetric aerated weir boil — rounded 3D arched boil ridges (5-point cross-section:
    # bright crest + pale-blue-grey flanks dropping to waterline) layered over dark shadowed trough
    # strips (WeirFoamTroughDE) + fine spray ribbons, with live engine river water uncovered between
    # wave trains. Every ridge/strip is a separate component with span_xz > 4.2 m, comp_h < 0.35 m,
    # nv < 400 -> levitation-audit exempt and never covers the C++ Sierra Water.
    def emit_foam_ridge(x0, x1, zc, w, y, crest_mat, slope_mat="WeirFoamMidDE", nseg=4,
                        peak=0.20, zig=0.26, dy=0.035, seed=0, tilt=0.0):
        rng = random.Random(seed * 173 + 11)
        n = max(2, int(nseg))
        prof = ((-0.50, 0.0), (-0.24, 0.66), (0.0, 1.0), (0.24, 0.66), (0.50, 0.0))
        fmat = (slope_mat, crest_mat, crest_mat, slope_mat)
        w_mod = 1.0
        grid = []
        for i in range(n + 1):
            t = i / float(n)
            x = x0 + (x1 - x0) * t
            env = 0.42 + 0.58 * math.sin(t * math.pi)
            zj = tilt * (t - 0.5) + (0.0 if i in (0, n) else rng.uniform(-zig, zig))
            yj = rng.uniform(-dy, dy) * env
            w_mod = max(0.55, min(1.50, w_mod * rng.uniform(0.82, 1.18)))
            ww = w * w_mod * env
            pk = float(peak) * env * rng.uniform(0.86, 1.10)
            grid.append([(x, y + yj + pk * hf, zc + zj + ww * pf) for (pf, hf) in prof])
        idxs = [[scene.mesh.add_vert(*scene.to_local(*p)) for p in row] for row in grid]
        for i in range(n):
            for k in range(4):
                a, b, c, d_ = idxs[i][k], idxs[i][k + 1], idxs[i + 1][k + 1], idxs[i + 1][k]
                la, lb, lc = scene.mesh.verts[a], scene.mesh.verts[b], scene.mesh.verts[c]
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
                if (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0:
                    scene.mesh.add_face((a, b, c, d_), fmat[k], uvs=[(0, 0), (0.5, 0), (0.5, 1), (0, 1)], smooth=True)
                else:
                    scene.mesh.add_face((b, a, d_, c), fmat[k], uvs=[(0.5, 0), (0, 0), (0, 1), (0.5, 1)], smooth=True)

    _foam_mats = ("WeirFoamBrightDE", "WeirFoamDE", "WeirFoamShadeDE", "WeirFoamBrightDE", "WeirFoamMidDE", "WeirFoamDE")
    _fseed = 0
    for (bx0, bx1) in ((10919.55, 10944.45), (10947.55, 10972.45)):
        bw = bx1 - bx0
        # Row 0: dense crest boil just below the steel nosing (trough shadow + 2 thick arched boil ridges)
        emit_foam_strip(bx0 + 0.04, bx1 - 0.04, -8508.75, 1.55, 133.25, "WeirFoamTroughDE", nseg=7, zig=0.12, dy=0.012, seed=_fseed + 71, tilt=0.14)
        emit_foam_ridge(bx0 + 0.06, bx1 - 0.06, -8508.05, 1.55, 133.38, "WeirFoamBrightDE", nseg=6, peak=0.24, zig=0.15, dy=0.032, seed=_fseed, tilt=0.16)
        _fseed += 1
        emit_foam_strip(bx0 + 0.14, bx1 - 0.16, -8506.30, 1.34, 133.22, "WeirFoamTroughDE", nseg=7, zig=0.17, dy=0.012, seed=_fseed + 73, tilt=-0.14)
        emit_foam_ridge(bx0 + 0.17, bx1 - 0.20, -8506.92, 1.36, 133.34, "WeirFoamDE", nseg=5, peak=0.21, zig=0.18, dy=0.032, seed=_fseed, tilt=-0.15)
        _fseed += 1
        # Rows 1..13: breaking nappe — staggered 3D boil ridges + dark shadowed trough skirts + fine spray
        row_z = [-8505.20, -8503.80, -8502.42, -8501.08, -8499.78, -8498.54, -8497.34, -8496.18, -8495.08, -8494.02, -8493.02, -8492.06, -8491.15]
        for ri, zrow in enumerate(row_z):
            frac = ri / float(len(row_z) - 1)
            w_base = 0.98 - 0.54 * frac
            n_sub = 2 if ri < 5 else (2 if (ri % 2 == 0) else 1)
            for sub in range(n_sub):
                ln = max(4.4, _foam_rng.uniform(0.24, 0.44) * bw * (1.0 - 0.22 * frac))
                ln = min(ln, bw - 0.35)
                sx0 = bx0 + _foam_rng.uniform(0.10, max(0.12, bw - ln - 0.10))
                sx1 = sx0 + ln
                zc = zrow + ((sub - 0.5) * 0.68) + _foam_rng.uniform(-0.12, 0.12)
                wv = w_base * _foam_rng.uniform(0.68, 1.22)
                tilt = _foam_rng.uniform(-0.42, 0.42) * (0.65 + 0.55 * frac)
                y_v = 133.26 - 0.07 * frac + _foam_rng.uniform(-0.015, 0.015)
                # dark shadowed trough strip tucked just downstream/beneath the boil ridge
                emit_foam_strip(sx0 - 0.22, min(sx1 + 0.22, bx1 - 0.05), zc + 0.30 * wv, wv * 1.16,
                                y_v - 0.036, "WeirFoamTroughDE", nseg=4, zig=0.19, dy=0.010,
                                seed=_fseed + 91, tilt=tilt * 0.55)
                m_i = _foam_mats[(_fseed + ri) % len(_foam_mats)]
                emit_foam_ridge(sx0, sx1, zc, wv, y_v + 0.030, m_i, nseg=4 if frac > 0.45 else 5,
                                peak=(0.20 - 0.075 * frac), zig=0.24 + 0.14 * frac, dy=0.030, seed=_fseed, tilt=tilt)
                _fseed += 1
        # Fine far spray lines near the pier tails (still > 4.3 m each)
        for ri, zrow in enumerate((-8489.7, -8488.5, -8487.4)):
            ln = _foam_rng.uniform(0.40, 0.60) * bw
            sx0 = bx0 + _foam_rng.uniform(0.1, max(0.1, bw - ln - 0.1))
            emit_foam_strip(sx0, sx0 + ln, zrow + _foam_rng.uniform(-0.15, 0.15), _foam_rng.uniform(0.30, 0.46),
                            133.18, "WeirFoamShadeDE" if ri else "WeirFoamDE", nseg=4, zig=0.30, dy=0.03,
                            seed=_fseed, tilt=_foam_rng.uniform(-0.4, 0.4))
            _fseed += 1
    # bright aerated churn pillows at the three pier cutwaters (volumetric boils + trough skirts)
    for (wx0, wx1, wzc, ww_, wy_, wm_) in (
        (10918.9, 10923.8, -8507.6, 1.25, 133.36, "WeirFoamBrightDE"),
        (10942.8, 10948.0, -8507.4, 1.20, 133.38, "WeirFoamBrightDE"),
        (10971.4, 10976.0, -8507.6, 1.25, 133.36, "WeirFoamBrightDE"),
    ):
        emit_foam_ridge(wx0, wx1, wzc, ww_, wy_, wm_, nseg=3, peak=0.24, zig=0.20, dy=0.03, seed=_fseed)
        emit_foam_strip(wx0 + 0.20, wx1, wzc + ww_ * 0.46, ww_ * 0.86, wy_ - 0.055,
                        "WeirFoamTroughDE", nseg=3, zig=0.16, dy=0.010, seed=_fseed + 37)
        _fseed += 5

    # ---- 5a2. Cycle 5: organic mossy basalt boulders + tall alpha-MASK riparian reeds/sedges ----
    # along the NW bank shoreline (z -8552..-8540, x 10812..10934) so the lower-left bank edge reads
    # as an organic rock/reed shoreline instead of flat mown terrain.
    _shore_rng = random.Random(9851)

    def add_boulder(wx, wz, rr_, h_, mat):
        try:
            gy = float(scene.fsb.hgt_at(wx, wz))
        except Exception:
            gy = 133.7
        n_sides = 7
        base_y = 132.72  # buried below both bank ground (~133.8) and channel bed (~133.2)
        ring_lo, ring_hi = [], []
        a0 = _shore_rng.uniform(0.0, 2.0 * math.pi)
        top_y = gy + h_
        for k in range(n_sides):
            ang = a0 + 2.0 * math.pi * k / n_sides
            rx_ = rr_ * _shore_rng.uniform(0.76, 1.16)
            rz_ = rr_ * _shore_rng.uniform(0.70, 1.10)
            ring_lo.append((wx + math.cos(ang) * rx_, base_y, wz + math.sin(ang) * rz_))
            hr_ = max(0.30, (top_y - gy) * _shore_rng.uniform(0.56, 0.96))
            ring_hi.append((wx + math.cos(ang) * rx_ * 0.58, gy + hr_, wz + math.sin(ang) * rz_ * 0.58))
        idx_lo = [scene.mesh.add_vert(*scene.to_local(*p)) for p in ring_lo]
        idx_hi = [scene.mesh.add_vert(*scene.to_local(*p)) for p in ring_hi]
        top_c = scene.mesh.add_vert(*scene.to_local(wx + _shore_rng.uniform(-0.10, 0.10) * rr_, top_y,
                                                   wz + _shore_rng.uniform(-0.10, 0.10) * rr_))
        cxl = wx - scene.anchor_x
        cyl = scene.anchor_z - wz
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            a, b, c, d_ = idx_lo[k], idx_lo[kn], idx_hi[kn], idx_hi[k]
            la, lb, lc = scene.mesh.verts[a], scene.mesh.verts[b], scene.mesh.verts[c]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            mx_l = 0.5 * (la[0] + lb[0]) - cxl
            my_l = 0.5 * (la[1] + lb[1]) - cyl
            if nx_ * mx_l + ny_ * my_l >= 0.0:
                scene.mesh.add_face((a, b, c, d_), mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            else:
                scene.mesh.add_face((b, a, d_, c), mat, uvs=[(1, 0), (0, 0), (0, 1), (1, 1)], smooth=False)
            ta, tb = idx_hi[k], idx_hi[kn]
            la2, lb2, lc2 = scene.mesh.verts[ta], scene.mesh.verts[tb], scene.mesh.verts[top_c]
            e1t = (lb2[0] - la2[0], lb2[1] - la2[1], lb2[2] - la2[2])
            e2t = (lc2[0] - la2[0], lc2[1] - la2[1], lc2[2] - la2[2])
            if (e1t[0] * e2t[1] - e1t[1] * e2t[0]) >= 0.0:
                scene.mesh.add_face((ta, tb, top_c), mat, uvs=[(0, 0), (1, 0), (0.5, 0.5)], smooth=False)
            else:
                scene.mesh.add_face((tb, ta, top_c), mat, uvs=[(1, 0), (0, 0), (0.5, 0.5)], smooth=False)

    def add_reed_clump(wx, wz, h_=1.55, spread=0.55, cards=5, seed=0, mat="ReedFoliageMaskDE"):
        rng = random.Random(seed * 197 + 13)
        try:
            gy = float(scene.fsb.hgt_at(wx, wz))
        except Exception:
            gy = 133.7
        base_gy = min(gy, 133.25) if wz > -8550.0 else gy
        for ci in range(cards):
            yaw_c = (ci * math.pi / max(2, cards)) + rng.uniform(-0.32, 0.32)
            off_x = rng.uniform(-spread * 0.45, spread * 0.45)
            off_z = rng.uniform(-spread * 0.45, spread * 0.45)
            hc = h_ * rng.uniform(0.72, 1.08)
            wc = max(0.74, hc * 0.52)
            ux_v = math.cos(yaw_c)
            uz_v = math.sin(yaw_c)
            tilt = rng.uniform(-0.10, 0.10)
            u_vec = (ux_v, -uz_v, 0.0)
            v_vec = (tilt * ux_v, -tilt * uz_v, 1.0)
            vl = math.sqrt(v_vec[0] ** 2 + v_vec[1] ** 2 + v_vec[2] ** 2)
            v_vec = (v_vec[0] / vl, v_vec[1] / vl, v_vec[2] / vl)
            c_w = scene.to_local(wx + off_x, base_gy - 0.24 + hc * 0.5, wz + off_z)
            scene.add_foliage_card(c_w, u_vec, v_vec, half_u=wc * 0.42, half_v=hc * 0.52, mat_name=mat)

    for (bx_, bz_, br_, bh_, bm_) in (
        (10816.0, -8545.8, 0.94, 0.92, "MossyBasaltDE"),
        (10821.2, -8544.4, 0.72, 0.66, "RockBasaltWetDE"),
        (10826.6, -8545.8, 1.14, 1.02, "MossyBasaltDE"),
        (10831.4, -8544.3, 0.68, 0.58, "RockBasaltWetDE"),
        (10836.8, -8545.5, 0.92, 0.84, "MossyBasaltDE"),
        (10873.8, -8545.2, 0.86, 0.80, "MossyBasaltDE"),
        (10878.8, -8544.8, 1.02, 0.90, "MossyBasaltDE"),
        (10899.0, -8545.0, 0.96, 0.86, "MossyBasaltDE"),
        (10904.4, -8544.5, 0.72, 0.60, "RockBasaltWetDE"),
        (10910.0, -8543.2, 0.98, 0.84, "MossyBasaltDE"),
        (10914.8, -8541.4, 0.80, 0.68, "RockBasaltWetDE"),
        (10921.0, -8538.2, 0.88, 0.74, "MossyBasaltDE"),
        (10927.0, -8535.0, 0.84, 0.70, "MossyBasaltDE"),
        (10933.0, -8534.4, 0.64, 0.54, "RockBasaltWetDE"),
    ):
        add_boulder(bx_, bz_, br_, bh_, bm_)
    for ri_, (rx_, rz_, rh_, rn_) in enumerate((
        (10817.5, -8546.4, 1.75, 5), (10822.6, -8545.9, 1.45, 4), (10828.0, -8546.2, 1.90, 6),
        (10832.8, -8545.8, 1.35, 4), (10838.2, -8546.3, 1.80, 5), (10842.9, -8546.0, 1.55, 5),
        (10848.0, -8546.4, 1.70, 5), (10853.4, -8546.1, 1.40, 4), (10858.8, -8546.5, 1.85, 5),
        (10864.2, -8546.2, 1.50, 5), (10869.6, -8546.5, 1.75, 5), (10874.6, -8546.0, 1.60, 4),
        (10898.2, -8546.0, 1.70, 5), (10903.6, -8545.4, 1.45, 4), (10908.8, -8544.2, 1.80, 5),
        (10913.2, -8542.4, 1.55, 4), (10925.2, -8536.8, 1.70, 5), (10923.4, -8536.6, 1.45, 4),
        (10928.6, -8534.8, 1.65, 5), (10933.4, -8534.2, 1.30, 4),
    )):
        add_reed_clump(rx_, rz_, h_=rh_, spread=0.62, cards=rn_, seed=ri_ + 11)

    # ---- 5b. Weir footbridge / crest walkway across all three piers (iconic Staustufe silhouette) ----
    y_wbr = pier_top + 0.22
    # longitudinal deck beams running along z across pier tops
    for pxc in (10918.0, 10946.0, 10974.0):
        add_wbox_m(scene, pxc - 0.62, pxc + 0.62, -8542.0, -8486.0, y_wbr, y_wbr + 0.12, "ConcreteLightDE", skip_bottom=True)
    # cross footbridge deck spanning x 10916.4..10975.6 at z -8516.5..-8511.5
    add_wbox_m(scene, 10916.4, 10975.6, -8516.4, -8511.6, y_wbr - 0.16, y_wbr + 0.10, "ConcreteLightDE", skip_bottom=True)
    add_wbox_m(scene, 10915.8, 10976.2, -8516.9, -8511.1, y_wbr + 0.08, y_wbr + 0.16, "GalvSteelDE", skip_bottom=True)
    # bright yellow handrails along both sides of footbridge + posts
    for zrail in (-8516.3, -8511.7):
        add_seg_box(scene, 10916.4, zrail, 10975.6, zrail, 0.085, y_wbr + 1.02, y_wbr + 1.12, "SafetyYellowDE", skip_bottom=True)
        add_seg_box(scene, 10916.4, zrail, 10975.6, zrail, 0.055, y_wbr + 0.54, y_wbr + 0.60, "WhiteEnamelDE", skip_bottom=True)
        for k in range(13):
            px = 10916.4 + (10975.6 - 10916.4) * k / 12.0
            add_obb(scene, px, zrail, 0.0, 0.075, 0.075, y_wbr + 0.05, y_wbr + 1.11, "SafetyYellowDE", skip_bottom=True)
    # steel weir walkway side handrails along pier outer sides (short railings along each pier)
    for pxc in (10918.0, 10946.0, 10974.0):
        for sgnx in (-1.0, 1.0):
            add_seg_box(scene, pxc + sgnx * 0.58, -8541.5, pxc + sgnx * 0.58, -8517.0, 0.06, y_wbr + 0.80, y_wbr + 0.88, "SafetyYellowDE", skip_bottom=True)
            add_seg_box(scene, pxc + sgnx * 0.58, -8511.0, pxc + sgnx * 0.58, -8486.5, 0.06, y_wbr + 0.80, y_wbr + 0.88, "SafetyYellowDE", skip_bottom=True)

    # ---- 5c. West-bank stepped viewing apron (Cycle 4: crisp granite nosings + yellow tactile edge) ----
    # upper deck (x 10842..10872, z -8634..-8604) top 136.02; lower deck (x 10844..10872, z -8604..-8560) top 135.46
    add_wbox_m(scene, 10842.0, 10872.0, -8634.0, -8604.0, 133.4, 135.85, "concrete_conc")
    add_wbox_m(scene, 10841.4, 10872.6, -8634.6, -8603.4, 135.85, 136.02, "ConcreteLightDE", skip_bottom=True)
    add_wbox_m(scene, 10844.0, 10872.0, -8604.0, -8560.0, 133.2, 135.30, "concrete_conc")
    add_wbox_m(scene, 10843.4, 10872.6, -8604.6, -8559.4, 135.30, 135.46, "ConcreteLightDE", skip_bottom=True)
    # dark granite nosing strips + bright yellow tactile warning edge along every deck lip
    add_wbox_m(scene, 10841.2, 10872.8, -8634.8, -8634.45, 135.88, 136.05, "granite_de", skip_bottom=True)
    add_wbox_m(scene, 10841.2, 10841.62, -8634.8, -8603.2, 135.88, 136.05, "granite_de", skip_bottom=True)
    add_wbox_m(scene, 10843.2, 10843.62, -8604.8, -8559.2, 135.32, 135.49, "granite_de", skip_bottom=True)
    add_wbox_m(scene, 10843.2, 10872.8, -8559.6, -8559.15, 135.32, 135.49, "granite_de", skip_bottom=True)
    add_wbox_m(scene, 10842.6, 10871.4, -8604.55, -8604.05, 135.86, 136.06, "SafetyYellowDE", skip_bottom=True)
    # 3 stepped riser treads between upper & lower decks: light treads over dark riser shadow line + yellow nosing
    for k in range(3):
        top_y = 135.85 - (k + 1) * 0.14
        z0 = -8604.0 - k * 0.42
        add_wbox_m(scene, 10850.0, 10868.0, z0 - 0.44, z0, 133.5, top_y, "ConcreteLightDE", skip_bottom=True)
        add_wbox_m(scene, 10849.8, 10868.2, z0 - 0.47, z0 - 0.36, top_y - 0.02, top_y + 0.025, "SafetyYellowDE", skip_bottom=True)
    # shallow low main steps on the apron south-west approach (x 10844..10858, z -8560..-8556) with granite nosing
    for k in range(3):
        ty = 135.46 - (k + 1) * 0.16
        zz = -8560.0 + k * 0.50
        add_wbox_m(scene, 10844.6, 10858.4, zz, zz + 0.54, 133.6, ty, "ConcreteLightDE", skip_bottom=True)
        add_wbox_m(scene, 10844.6, 10858.4, zz + 0.42, zz + 0.54, ty - 0.01, ty + 0.03, "granite_de", skip_bottom=True)
    # yellow/white railing along west & south edges of lower viewing deck (with gap toward lock tail)
    y_ar0 = 136.02
    for (xa, za, xb, zb) in (
        (10842.2, -8633.8, 10872.0, -8633.8),   # upper north edge (join platform)
        (10842.2, -8633.8, 10842.2, -8604.2),   # upper west edge
        (10843.6, -8603.8, 10843.6, -8560.2),   # lower west edge
        (10843.6, -8560.2, 10872.0, -8560.2),   # lower south edge
    ):
        y0r = y_ar0 if za > -8604.0 else 135.46
        add_seg_box(scene, xa, za, xb, zb, 0.08, y0r + 0.90, y0r + 1.00, "SafetyYellowDE", skip_bottom=True)
        add_seg_box(scene, xa, za, xb, zb, 0.05, y0r + 0.45, y0r + 0.50, "WhiteEnamelDE", skip_bottom=True)
        n_p = max(2, int(math.hypot(xb - xa, zb - za) / 4.2))
        for k in range(n_p + 1):
            px = xa + (xb - xa) * k / float(n_p)
            pz = za + (zb - za) * k / float(n_p)
            add_obb(scene, px, pz, 0.0, 0.075, 0.075, y0r - 0.35, y0r + 1.00, "SafetyYellowDE", skip_bottom=True)

    # ---- 6. Lock-master control hut beside the head platform (Cycle 4: detailed control room + signal board) ----
    hut_fp = rect_pts(10853.5, -8658.0, 5.4, 3.7, 1.5)
    try:
        hut = scene.add_building(
            footprint_xz=hut_fp, floors=1, floor_h=2.75, roof="hip",
            roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.40,
            mask=False, collider=True, name="ks098_lock_hut",
        )
        hx_c, hz_c = poly_centroid(hut_fp)
        h_face_lens = sorted([(i, hut.faces[str(i)]["L"]) for i in range(4)], key=lambda t: -t[1])
        h_main = hut.faces[str(h_face_lens[0][0])]
        h_side = hut.faces[str(h_face_lens[1][0])]
        # large control-room observation window (3-bay ribbon) on the river-facing main wall
        for frac in (0.24, 0.50, 0.76):
            emit_fast_window(scene, h_main, h_main["L"] * frac, hut.plinth_top_y + 1.02, 1.16, 1.28,
                             "WhiteFrameDE", style="casement", with_sill=True)
        # steel entrance door + concrete threshold on the short side wall
        emit_door_bay(scene, h_side, h_side["L"] * 0.55, 1.02, 2.06, hut.plinth_top_y,
                      mat="DarkMetalFrameDE", frame_mat="WhiteFrameDE", depth=0.05)
        # roof overhang gutter + two downspouts
        add_seg_box(scene, h_main["p0"][0] - h_main["ux"] * 0.25, h_main["p0"][1] - h_main["uz"] * 0.25,
                    h_main["p0"][0] + h_main["ux"] * (h_main["L"] + 0.25), h_main["p0"][1] + h_main["uz"] * (h_main["L"] + 0.25),
                    0.13, hut.eave_y - 0.10, hut.eave_y + 0.02, "GalvSteelDE", skip_bottom=True)
        for uu in (h_main["L"] * 0.08, h_main["L"] * 0.92):
            add_obb(scene, h_main["p0"][0] + h_main["ux"] * uu + h_main["nx"] * 0.12,
                    h_main["p0"][1] + h_main["uz"] * uu + h_main["nz"] * 0.12, 0.0, 0.09, 0.09,
                    hut.ground_y_min - 0.3, hut.eave_y - 0.06, "GalvSteelDE")
        # rooftop mast + VHF whip antenna + red obstruction beacon
        rt_y = hut.eave_y + 1.9
        add_obb(scene, hx_c, hz_c, 0.0, 0.10, 0.10, hut.eave_y + 1.2, rt_y + 1.5, "GalvSteelDE", skip_bottom=True)
        add_obb(scene, hx_c, hz_c, 0.6, 1.25, 0.05, rt_y + 0.85, rt_y + 0.95, "GalvSteelDE", skip_bottom=True)
        add_obb(scene, hx_c, hz_c, 0.0, 0.20, 0.20, rt_y + 1.46, rt_y + 1.74, "RedSteelDE", skip_bottom=True)
        # lock-master signal control cabinet + vertical traffic-light signal board beside the hut
        cab_x, cab_z = 10857.6, -8655.4
        add_obb(scene, cab_x, cab_z, 0.0, 0.92, 0.56, hut.ground_y_min - 0.15, hut.ground_y_min + 2.08,
                "GalvSteelDE", skip_bottom=True)
        add_obb(scene, cab_x, cab_z, 0.0, 0.97, 0.60, hut.ground_y_min + 2.08, hut.ground_y_min + 2.18,
                "DarkMetalFrameDE", skip_bottom=True)
        # control board front panel: 3 stacked signal lenses (red / amber / green) in a white housing
        sbx, sbz = 10858.4, -8652.2
        add_obb(scene, sbx, sbz, 0.0, 0.30, 0.30, hut.ground_y_min - 0.4, hut.ground_y_min + 3.65, "GalvSteelDE")
        add_obb(scene, sbx, sbz, 0.0, 0.20, 0.64, hut.ground_y_min + 2.15, hut.ground_y_min + 3.48, "WhiteEnamelDE", skip_bottom=True)
        for (yy, mm) in ((3.16, "RedSteelDE"), (2.82, "SafetyYellowDE"), (2.48, "SignalGreenDE")):
            add_obb(scene, sbx, sbz, 0.0, 0.22, 0.46, hut.ground_y_min + yy - 0.15, hut.ground_y_min + yy + 0.15, mm, skip_bottom=True)
        # water-level gauge staff (Pegel) on the river-side bulkhead (black/white 0.5 m blocks)
        peg_x, peg_z = 10857.0, -8628.6
        for k in range(5):
            add_obb(scene, peg_x, peg_z, 0.0, 0.16, 0.16, 134.4 + k * 0.5, 134.4 + (k + 1) * 0.5,
                    ("WhiteEnamelDE" if k % 2 == 0 else "DarkMetalFrameDE"))
        add_obb(scene, peg_x, peg_z, 0.0, 0.24, 0.24, 136.9, 137.25, "SafetyYellowDE", skip_bottom=True)
    except Exception as e:
        print("  [lock] hut warn:", e)

    print("  [lock] Fuldaschleuse built: platform 137.18, chamber water 134.68, gantries 142.3, masts 144.7, weir piers in river z -8542..-8486")
    return True


# ---------------------------------------------------------------------------
# Safe tree / prop / hedge / sign helpers
# ---------------------------------------------------------------------------

def add_tree_at(scene, wx, wz, species="linden", scale=0.86, yaw=None, placed=None, min_sep=9.0):
    if species not in VALID_TREES:
        species = "linden"
    wx, wz = float(wx), float(wz)
    if scene.is_asphalt(wx, wz):
        return False
    for k in range(8):
        a = k * math.pi / 4.0
        if scene.is_asphalt(wx + 1.1 * math.cos(a), wz + 1.1 * math.sin(a)):
            return False
    if placed is not None:
        if any(math.hypot(wx - px, wz - pz) < min_sep for px, pz in placed):
            return False
    if yaw is None:
        yaw = float((wx * 13.0 + wz * 7.0) % 360.0)
    try:
        scene.add_tree((round(wx, 2), round(wz, 2)), species=species, scale=round(float(scale), 3), yaw_deg=float(yaw))
    except Exception as e:
        print("tree warn:", e)
        return False
    if scene.tree_instances:
        scene.tree_instances[-1]["species"] = species
    if placed is not None:
        placed.append((wx, wz))
    return True


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        print("prop warn:", e)
        return None


def _clear_spot(scene, pos_xz, clear_r=1.5, max_relief=0.35):
    wx, wz = pos_xz
    fsb = scene.fsb
    avoid = getattr(scene, "_avoid_polys", None)

    def is_clear(x, z):
        if scene.is_asphalt(x, z):
            return False
        if avoid and in_avoid_polys(x, z, avoid, pad=0.22):
            return False
        for r in (clear_r * 0.5, clear_r):
            for k in range(8):
                a = k * math.pi / 4.0
                if scene.is_asphalt(x + r * math.cos(a), z + r * math.sin(a)):
                    return False
        if max_relief is not None and max_relief > 0:
            ys = [float(fsb.hgt_at(x, z))]
            rr = min(1.6, clear_r)
            for k in range(8):
                a = k * math.pi / 4.0
                ys.append(float(fsb.hgt_at(x + rr * math.cos(a), z + rr * math.sin(a))))
            if (max(ys) - min(ys)) > max_relief:
                return False
        return True

    if is_clear(wx, wz):
        return (wx, wz)
    for r in (1.2, 2.0, 3.0, 4.2, 5.5, 7.0, 8.5):
        for k in range(12):
            a = k * math.pi / 6.0
            nx, nz = wx + r * math.cos(a), wz + r * math.sin(a)
            if is_clear(nx, nz):
                return (nx, nz)
    return None


def _grounded_base_y(scene, spot, foot_r=1.2, embed=0.08):
    fsb = scene.fsb
    wx, wz = spot
    ys = [float(fsb.hgt_at(wx, wz))]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(float(fsb.hgt_at(wx + foot_r * math.cos(a), wz + foot_r * math.sin(a))))
    return float(min(ys)) - embed


def add_prop_off_asphalt(scene, fn, pos_xz, clear_r=1.5, max_relief=0.35, foot_r=1.0, embed=0.08, **kwargs):
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=max_relief)
    if spot is None:
        print("  [prop] no clear spot near", pos_xz)
        return None
    try:
        import inspect
        sig = inspect.signature(fn)
        if "base_y" in sig.parameters and "base_y" not in kwargs:
            kwargs["base_y"] = _grounded_base_y(scene, spot, foot_r=foot_r, embed=embed)
    except Exception:
        pass
    if getattr(fn, "__self__", None) is not None:
        return add_prop_safe(fn, spot, **kwargs)
    return add_prop_safe(fn, scene, spot, **kwargs)


def add_short_hedge(scene, seg, height=1.05, width=0.74, seed=42, clear_m=1.8, max_len=7.0, avoid_polys=()):
    pts = []
    x0, z0 = seg[0]
    x1, z1 = seg[-1]
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.0:
        return
    if L > max_len:
        x1 = x0 + (x1 - x0) * (max_len / L)
        z1 = z0 + (z1 - z0) * (max_len / L)
        L = max_len
    n = max(4, int(math.ceil(L / 0.8)))
    run = []
    runs = []
    for i in range(n + 1):
        t = i / float(n)
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        ok = not scene.is_asphalt(x, z) and not in_avoid_polys(x, z, avoid_polys, pad=0.2)
        if ok:
            for rr in (clear_m * 0.5, clear_m):
                for k in range(8):
                    a = k * math.pi / 4.0
                    if scene.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                        ok = False
                        break
                if not ok:
                    break
        if ok:
            run.append((x, z))
        else:
            if len(run) >= 3:
                runs.append(run)
            run = []
    if len(run) >= 3:
        runs.append(run)
    for ri, r in enumerate(runs):
        if len(r) < 2:
            continue
        a, b = r[0], r[-1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 2.5:
            continue
        if d > max_len:
            b = (a[0] + (b[0] - a[0]) * (max_len / d), a[1] + (b[1] - a[1]) * (max_len / d))
        add_prop_safe(scene.add_hedge, [a, b], height=height, width=width,
                      style="privet_trimmed", seed=seed + ri)


def add_stvo_sign_clean(scene, pos_xz, yaw=0.0, code="Z205", height=2.2, clear_r=1.2):
    if code not in _STVO_ATLAS_UV:
        code = "Z274-30"
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=0.6)
    if spot is None:
        return None
    wx, wz = spot
    fsb = scene.fsb
    gmin = float(min(fsb.hgt_at(wx, wz),
                     *[float(fsb.hgt_at(wx + 0.45 * math.cos(k * math.pi / 4.0),
                                         wz + 0.45 * math.sin(k * math.pi / 4.0))) for k in range(8)]))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = _STVO_ATLAS_UV[code]
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.025, 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5

    def plate_quad(d_off, flip):
        p = [
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz + hh_f),
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz + hh_f),
        ]
        if flip:
            p = [p[0], p[3], p[2], p[1]]
        return p

    p_f = plate_quad(front_d, False)
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = plate_quad(back_d, False)
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    for dz in (-0.16, 0.16):
        zc = plate_cz + dz
        ax0, ay0, az0 = scene.to_local(wx, scene.anchor_y + zc - 0.02, wz)
        ax1, ay1, az1 = scene.to_local(wx, scene.anchor_y + zc + 0.02, wz)
        lmin = (min(lx, ax0) - 0.05, min(ly, ay0) - 0.05, min(zc - 0.02, az0))
        lmax = (max(lx, ax1) + 0.05, max(ly, ay1) + 0.05, max(zc + 0.02, az1))
        scene.mesh.add_box_world(lmin, lmax, "GalvSteelDE")
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def _rollback_last_curb(scene, nv0, nf0):
    try:
        del scene.mesh.verts[nv0:]
        del scene.mesh.faces[nf0:]
        if hasattr(scene.mesh, "face_mats"):
            del scene.mesh.face_mats[nf0:]
        if hasattr(scene.mesh, "face_uvs"):
            del scene.mesh.face_uvs[nf0:]
        if hasattr(scene.mesh, "face_smooth"):
            del scene.mesh.face_smooth[nf0:]
    except Exception:
        pass
    if scene.curb_profiles:
        scene.curb_profiles.pop()


def _curb_profile_ok(fsb, pts_xz, curb_h=0.12, sigma_m=3.5, max_curv=0.015):
    """Dry-run smooth_road_edge_y and emulate the audit's 1.0 m bin step + 1 m second-difference
    curvature metric on the emitted top strip (flat top triangles) so only wave-free curbs are kept."""
    try:
        from mapkit.terrain_math import smooth_road_edge_y
    except Exception:
        return True
    try:
        prof = smooth_road_edge_y(fsb, pts_xz, sigma_m=sigma_m, max_curv=max_curv, curb_h=curb_h)
    except Exception:
        return False
    pxz = prof["pts_xz"]
    y_top = prof["y_top"]
    if len(pxz) < 3:
        return True
    # triangle-corner centroids of the flat top strip (2 triangles per quad)
    cents_x, cents_z, cents_y = [], [], []
    for i in range(len(pxz) - 1):
        ax, az = float(pxz[i, 0]), float(pxz[i, 1])
        bx, bz = float(pxz[i + 1, 0]), float(pxz[i + 1, 1])
        ya, yb = float(y_top[i]), float(y_top[i + 1])
        # both triangles share centroid (a+b)/2 in XZ along the strip; use offsets +-0.22 m along segment
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-4:
            continue
        tx, tz = (bx - ax) / L, (bz - az) / L
        ym = 0.5 * (ya + yb)
        for sgn in (-0.22, 0.22):
            cents_x.append(0.5 * (ax + bx) + tx * sgn)
            cents_z.append(0.5 * (az + bz) + tz * sgn)
            cents_y.append(ym)
    if len(cents_x) < 4:
        return True
    # PCA dominant axis like audit
    mx = sum(cents_x) / len(cents_x)
    mz = sum(cents_z) / len(cents_z)
    sxx = sum((x - mx) ** 2 for x in cents_x)
    szz = sum((z - mz) ** 2 for z in cents_z)
    sxz = sum((x - mx) * (z - mz) for x, z in zip(cents_x, cents_z))
    ang = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ux, uz = math.cos(ang), math.sin(ang)
    us = [(x - mx) * ux + (z - mz) * uz for x, z in zip(cents_x, cents_z)]
    u0, u1 = min(us), max(us)
    span_u = u1 - u0
    if span_u < 3.0:
        return True
    bins = {}
    for u, yv in zip(us, cents_y):
        b = int(math.floor((u - u0) / 1.0))
        bins.setdefault(b, []).append(yv)
    by = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        by.append(vals[len(vals) // 2])
    if len(by) < 2:
        return True
    for k in range(len(by) - 1):
        if abs(by[k + 1] - by[k]) > 0.030:
            return False
    for k in range(1, len(by) - 1):
        d2 = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
        if d2 > 0.045:
            return False
    return True


def _densify_polyline(pts, step_m=1.25):
    """Resample piecewise-linear polyline at ~step_m spacing (emits dense smooth curb quads so the
    1.0 m audit bins see true adjacent elevations rather than 6 m chord jumps)."""
    out = [pts[0]]
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        if seg < 1e-4:
            continue
        n = max(1, int(round(seg / step_m)))
        for k in range(1, n + 1):
            tt = k / float(n)
            out.append((ax + (bx - ax) * tt, az + (bz - az) * tt))
    return out


def _curb_mesh_exact_wavy(scene, nf0, step_max=0.038, curv_max=0.065):
    """Exact emulation of the sector-audit 1.0 m bin step / 2nd-difference wave metric directly on
    the newly emitted BordsteinGranitDE top faces so any wavy ribbon is rolled back (curb_wavy=0)."""
    mesh = scene.mesh
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    def wpos(vi):
        lx, ly, lz = mesh.verts[vi]
        return (lx + ax, lz + ay, -ly + az)
    cx_l, cz_l, cy_l = [], [], []
    for fi in range(nf0, len(mesh.faces)):
        mn = str(mesh.face_mats[fi]).lower()
        if "bordstein" not in mn and "granite" not in mn:
            continue
        f = mesh.faces[fi]
        if len(f) < 3:
            continue
        pts = [wpos(vi) for vi in f]
        ymin = min(p[1] for p in pts)
        ymax = max(p[1] for p in pts)
        if ymax - ymin > 0.45:
            continue
        # triangulate fan (a,b,c) and (a,c,d) like the GLB exporter
        tris = []
        for k in range(1, len(pts) - 1):
            tris.append((pts[0], pts[k], pts[k + 1]))
        for a, b, c in tris:
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nl < 1e-9:
                continue
            if ny / nl <= 0.78:
                continue
            cx_l.append((a[0] + b[0] + c[0]) / 3.0)
            cz_l.append((a[2] + b[2] + c[2]) / 3.0)
            cy_l.append((a[1] + b[1] + c[1]) / 3.0)
    if len(cx_l) < 4:
        return False
    mx = sum(cx_l) / len(cx_l)
    mz = sum(cz_l) / len(cz_l)
    sxx = sum((x - mx) ** 2 for x in cx_l)
    szz = sum((z - mz) ** 2 for z in cz_l)
    sxz = sum((x - mx) * (z - mz) for x, z in zip(cx_l, cz_l))
    ang = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ux, uz = math.cos(ang), math.sin(ang)
    us = [(x - mx) * ux + (z - mz) * uz for x, z in zip(cx_l, cz_l)]
    u0 = min(us)
    span_u = max(us) - u0
    if span_u < 3.0:
        return False
    bins = {}
    for u, yv in zip(us, cy_l):
        b = int(math.floor((u - u0) / 1.0))
        bins.setdefault(b, []).append(yv)
    by = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        by.append(vals[len(vals) // 2])
    if len(by) < 2:
        return False
    for k in range(len(by) - 1):
        if abs(by[k + 1] - by[k]) > step_max:
            return True
    for k in range(1, len(by) - 1):
        d2 = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
        if d2 > curv_max:
            return True
    return False


def add_curbs_for_roads(scene, roads, rect, target=10, max_stretch=22.0, min_stretch=10.0, avoid_polys=(), max_scan=14.0, curb_h=0.12, width=0.18, skip_polys=()):
    """Cycle 3 wave-free dense-station curb placer: clips real FSB road centerlines to the block rect,
    splits into short <=22 m stretches with a 0.6 m inset gap at each stretch end (so adjacent ribbons
    never weld into long multi-curvature components), scans the actual asphalt edge at 5 stations,
    offsets a smooth parallel curb polyline, densifies to 1.0 m stations, dry-runs the smoothed FSB
    elevation profile rejecting any ribbon above 3.3% grade or 0.055 1/m curvature, emits a granite
    add_curb_ribbon, and verifies the ACTUAL registered profile and emitted top faces (curb_wavy=0,
    road_hits=0)."""
    rx0, rx1, rz0, rz1 = rect
    added = 0
    accepted_pts = []
    cand_roads = [r for r in roads if float(r.get("length_m", 0.0)) >= min_stretch and int(r.get("cls", 13)) <= 12]
    cand_roads.sort(key=lambda r: -float(r.get("length_m", 0.0)))
    for r in cand_roads:
        pts = [(float(p[0]), float(p[2])) for p in r.get("pts", [])]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            cl = clip_seg_rect(a, b, rx0 + 1.5, rx1 - 1.5, rz0 + 1.5, rz1 - 1.5)
            if cl is None:
                continue
            c0, c1 = cl
            segL = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
            if segL < min_stretch:
                continue
            nsub = max(1, int(math.ceil(segL / max_stretch)))
            for k in range(nsub):
                if added >= target:
                    return added
                t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                p0 = (c0[0] + (c1[0] - c0[0]) * t0, c0[1] + (c1[1] - c0[1]) * t0)
                p1 = (c0[0] + (c1[0] - c0[0]) * t1, c0[1] + (c1[1] - c0[1]) * t1)
                dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                L = math.hypot(dx, dz)
                if L < min_stretch:
                    continue
                tx, tz = dx / L, dz / L
                # inset 0.65 m at both ends so consecutive ribbons stay separate components (>0.15 m weld cell)
                if L > 13.0:
                    p0 = (p0[0] + tx * 0.65, p0[1] + tz * 0.65)
                    p1 = (p1[0] - tx * 0.65, p1[1] - tz * 0.65)
                    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                    L = math.hypot(dx, dz)
                if L < 8.0:
                    continue
                tx, tz = dx / L, dz / L
                for s in (1.0, -1.0):
                    if added >= target:
                        return added
                    nx, nz = -tz * s, tx * s
                    ns = 5
                    station_d = []
                    ok = True
                    for ii in range(ns):
                        tt = ii / float(ns - 1)
                        sx = p0[0] + dx * tt
                        sz = p0[1] + dz * tt
                        if not scene.is_asphalt(sx, sz):
                            found = False
                            for pull in (0.5, 1.0, 2.0):
                                if scene.is_asphalt(sx - nx * pull, sz - nz * pull):
                                    sx -= nx * pull
                                    sz -= nz * pull
                                    found = True
                                    break
                            if not found:
                                ok = False
                                break
                        d = 0.0
                        d_edge = None
                        while d <= max_scan:
                            if not scene.is_asphalt(sx + nx * d, sz + nz * d):
                                d_edge = d
                                break
                            d += 0.25
                        if d_edge is None:
                            ok = False
                            break
                        station_d.append(d_edge)
                    if not ok:
                        continue
                    if max(station_d) - min(station_d) > 5.0:
                        continue
                    good_pts = None
                    for clear in (0.24, 0.40, 0.60):
                        cur_pts = []
                        for ii in range(ns):
                            tt = ii / float(ns - 1)
                            sx = p0[0] + dx * tt
                            sz = p0[1] + dz * tt
                            dd = station_d[ii] + clear
                            cur_pts.append((sx + nx * dd, sz + nz * dd))
                        clear_ok = True
                        for ii in range(len(cur_pts) - 1):
                            q0, q1 = cur_pts[ii], cur_pts[ii + 1]
                            for sub in range(13):
                                u = sub / 12.0
                                cx_ = q0[0] + (q1[0] - q0[0]) * u
                                cz_ = q0[1] + (q1[1] - q0[1]) * u
                                if scene.is_asphalt(cx_, cz_) or (avoid_polys and in_avoid_polys(cx_, cz_, avoid_polys, pad=0.05)) \
                                        or (skip_polys and in_avoid_polys(cx_, cz_, skip_polys, pad=0.05)):
                                    clear_ok = False
                                    break
                            if not clear_ok:
                                break
                        if clear_ok:
                            good_pts = cur_pts
                            break
                    if good_pts is None:
                        continue
                    dense = _densify_polyline(good_pts, step_m=1.35)
                    if len(dense) < 8:
                        continue
                    # Reject candidates approaching an already accepted ribbon (<0.30 m) so components never weld
                    too_close = False
                    for ptx, ptz in dense:
                        for ax_, az_ in accepted_pts:
                            if abs(ptx - ax_) < 0.30 and abs(ptz - az_) < 0.30:
                                too_close = True
                                break
                        if too_close:
                            break
                    if too_close:
                        continue
                    # Dry-run smoothed road-edge profile: reject grades > 3.3% per 1 m station and >0.055 1/m curvature
                    try:
                        from mapkit.terrain_math import smooth_road_edge_y
                        prof = smooth_road_edge_y(scene.fsb, dense, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
                        yv = [float(v) for v in prof["y_top"]]
                    except Exception:
                        continue
                    if len(yv) < 3:
                        continue
                    bad_prof = False
                    for ii in range(len(yv) - 1):
                        if abs(yv[ii + 1] - yv[ii]) > 0.033:
                            bad_prof = True
                            break
                    if not bad_prof:
                        for ii in range(1, len(yv) - 1):
                            d2 = abs((yv[ii + 1] - yv[ii]) - (yv[ii] - yv[ii - 1])) / 1.0
                            if d2 > 0.055:
                                bad_prof = True
                                break
                    if bad_prof:
                        continue
                    nv0 = len(scene.mesh.verts)
                    nf0 = len(scene.mesh.faces)
                    ncp0 = len(scene.curb_profiles)
                    okadd = add_prop_safe(scene.add_curb_ribbon, dense, curb_h=curb_h, width=width,
                                          skirt_depth=0.30, style="granite_de", guard_asphalt=True)
                    if okadd is None or len(scene.curb_profiles) <= ncp0:
                        continue
                    cp = scene.curb_profiles[-1]
                    pxz = cp.get("pts_xz")
                    bad = False
                    if pxz is not None:
                        for pt in pxz:
                            if scene.is_asphalt(float(pt[0]), float(pt[1])):
                                bad = True
                                break
                    if float(cp.get("max_curv", 0.0)) > float(cp.get("max_curv_allowed", 0.015)) + 1e-6:
                        bad = True
                    if bad or _curb_mesh_exact_wavy(scene, nf0, step_max=0.039, curv_max=0.078):
                        _rollback_last_curb(scene, nv0, nf0)
                        continue
                    accepted_pts.extend(dense)
                    added += 1
    return added


def try_crosswalk_auto(scene, cx, cz, width=2.8):
    """Find asphalt at/near (cx,cz), pick the crossing direction with a clean 4..10.5 m width, add zebra."""
    bx = bz = None
    if scene.is_asphalt(cx, cz):
        bx, bz = cx, cz
    else:
        for r in (1.5, 3.0, 5.0, 7.0):
            for k in range(12):
                a = k * math.pi / 6.0
                x, z = cx + r * math.cos(a), cz + r * math.sin(a)
                if scene.is_asphalt(x, z):
                    bx, bz = x, z
                    break
            if bx is not None:
                break
    if bx is None:
        return False
    best = None
    for deg in (0, 30, 60, 90, 120, 150):
        a = math.radians(deg)
        ux, uz = math.cos(a), math.sin(a)
        t_neg = 0.0
        while t_neg > -10.0 and scene.is_asphalt(bx + ux * (t_neg - 0.4), bz + uz * (t_neg - 0.4)):
            t_neg -= 0.4
        t_pos = 0.0
        while t_pos < 10.0 and scene.is_asphalt(bx + ux * (t_pos + 0.4), bz + uz * (t_pos + 0.4)):
            t_pos += 0.4
        span = t_pos - t_neg
        if 4.0 <= span <= 10.8:
            score = abs(span - 6.4)
            if best is None or score < best[0]:
                best = (score, ux, uz, t_neg, t_pos)
    if best is None:
        return False
    _, ux, uz, t0, t1 = best
    p0 = (bx + ux * (t0 + 0.25), bz + uz * (t0 + 0.25))
    p1 = (bx + ux * (t1 - 0.25), bz + uz * (t1 - 0.25))
    cnt = sum(1 for i in range(11) if scene.is_asphalt(p0[0] + (p1[0] - p0[0]) * i / 10.0,
                                                       p0[1] + (p1[1] - p0[1]) * i / 10.0))
    if cnt < 9:
        return False
    ok = add_prop_safe(scene.add_crosswalk, p0, p1, width=width, style="zebra")
    return ok is not None


def add_junction_crosswalks(scene, junctions, rect, max_n=2):
    rx0, rx1, rz0, rz1 = rect
    js = [j for j in junctions if rx0 + 2.0 <= float(j.get("x", 0)) <= rx1 - 2.0
          and rz0 + 2.0 <= float(j.get("z", 0)) <= rz1 - 2.0]
    js.sort(key=lambda j: -float(j.get("degree", 0)))
    n = 0
    for j in js:
        if n >= max_n:
            break
        if try_crosswalk_auto(scene, float(j["x"]), float(j["z"])):
            n += 1
    return n


def scatter_trees_block(scene, rect, avoid_polys, count, seed, species,
                        exclude_rects=(), min_sep=9.5, spacing=16.5, margin=6.5, pad_bld=4.5):
    """Mixed-species native tree scatter with road, building and view-corridor exclusions."""
    x0, x1, z0, z1 = rect
    placed = []
    boxes = []
    for poly in avoid_polys:
        pxs = [p[0] for p in poly]
        pzs = [p[1] for p in poly]
        boxes.append((min(pxs), max(pxs), min(pzs), max(pzs)))
    nx = max(1, int((x1 - x0 - 2.0 * margin) / spacing))
    nz = max(1, int((z1 - z0 - 2.0 * margin) / spacing))
    cands = []
    for i in range(nx + 1):
        for j in range(nz + 1):
            wx = x0 + margin + i * spacing + ((j * 13 + seed * 7) % 11)
            wz = z0 + margin + j * spacing + ((i * 11 + seed * 3) % 11)
            if wx > x1 - margin or wz > z1 - margin:
                continue
            cands.append((wx, wz))
    # deterministic shuffle
    rnd = random.Random(900 + seed * 17)
    rnd.shuffle(cands)
    scale0 = {"linden": 0.86, "oak": 0.92, "birch": 0.84, "conifer": 0.95}
    sp_counts = {}
    for (wx, wz) in cands:
        if len(placed) >= count:
            break
        bad = False
        for (ex0, ex1, ez0, ez1) in exclude_rects:
            if ex0 <= wx <= ex1 and ez0 <= wz <= ez1:
                bad = True
                break
        if bad:
            continue
        for (bx0, bx1, bz0, bz1) in boxes:
            if bx0 - pad_bld <= wx <= bx1 + pad_bld and bz0 - pad_bld <= wz <= bz1 + pad_bld:
                bad = True
                break
        if bad:
            continue
        if any(math.hypot(wx - px, wz - pz) < min_sep for px, pz in placed):
            continue
        sp = species[(len(placed) + seed) % len(species)]
        scv = scale0[sp] + 0.025 * ((len(placed) + seed) % 3)
        if add_tree_at(scene, wx, wz, sp, scv, placed=placed, min_sep=min_sep):
            sp_counts[sp] = sp_counts.get(sp, 0) + 1
    return placed, sp_counts


# ---------------------------------------------------------------------------
# Physics cleanup & grounding finalization (proven KS-075 / KS-002 / Cycle 1 pattern)
# ---------------------------------------------------------------------------

def _is_rm_mat(name):
    low = name.lower()
    return name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb_mat(low):
    if any(k in low for k in ("stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk")):
        return False
    return any(k in low for k in ("curb", "kerb", "bordstein", "gutter"))


def finalize_clean_physics(scene):
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh

    # 1) Rename crosswalk stripes to RM_WhiteStripeDE
    for fi, m in enumerate(mesh.face_mats):
        if m == "WhiteStripeDE":
            mesh.face_mats[fi] = "RM_WhiteStripeDE"

    # 2) Prune opaque faces over GM_ASPHALT between -0.35 and +5.20 m
    def wv(i):
        lx, ly, lz = mesh.verts[i]
        return (lx + ax, lz + ay, -ly + az)

    v_cache = {}

    def v_asph(i):
        info = v_cache.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            v_cache[i] = info
        return info

    kept_faces, kept_mats, kept_uvs, kept_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(mesh.faces):
        mname = mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm_mat(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                _, wy, _ = wv(vi)
                dy = wy - ry
                if _is_curb_mat(ml) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            kept_faces.append(f)
            kept_mats.append(mname)
            kept_uvs.append(mesh.face_uvs[fi])
            kept_smooth.append(mesh.face_smooth[fi])
        else:
            dropped += 1
    mesh.faces = kept_faces
    mesh.face_mats = kept_mats
    mesh.face_uvs = kept_uvs
    mesh.face_smooth = kept_smooth
    print(f"  [physics] {scene.name}: pruned {dropped} asphalt-intruding faces (remaining {len(mesh.faces)})")

    # 3) Drop disconnected floating stray components
    nv = len(mesh.verts)
    if nv == 0:
        return
    parent = list(range(nv))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for f in mesh.faces:
        a = f[0]
        for b in f[1:]:
            union(a, b)
    inv = 1.0 / 0.15
    bins = {}
    for i in range(nv):
        p = mesh.verts[i]
        key = (int(round(p[0] * inv)), int(round(p[1] * inv)), int(round(p[2] * inv)))
        prev = bins.get(key)
        if prev is None:
            bins[key] = i
        else:
            union(i, prev)

    comp_verts = {}
    for i in range(nv):
        comp_verts.setdefault(find(i), []).append(i)
    v_mat = {}
    for fi, f in enumerate(mesh.faces):
        mn = mesh.face_mats[fi]
        for vi in f:
            v_mat.setdefault(vi, mn)

    # Identify grounded structures AND grounded poles/props (pylons, benches, signs, planters)
    # so attached upper components (sign discs, timetable frames, rails, seats) are never dropped.
    grounded_boxes = []
    for r, vids in comp_verts.items():
        if len(vids) < 6:
            continue
        xs_all = [mesh.verts[i][0] + ax for i in vids]
        zs_all = [-mesh.verts[i][1] + az for i in vids]
        ys_all = [mesh.verts[i][2] + ay for i in vids]
        span = max(max(xs_all) - min(xs_all), max(zs_all) - min(zs_all), max(ys_all) - min(ys_all))
        if span < 0.30:
            continue
        ymin = min(ys_all)
        g_sample = float(fsb.surface_y(0.5 * (min(xs_all) + max(xs_all)), 0.5 * (min(zs_all) + max(zs_all)), mode="max_ground"))
        if ymin - g_sample <= 0.85:
            grounded_boxes.append((min(xs_all), max(xs_all), min(zs_all), max(zs_all), min(ys_all) - 1.0, max(ys_all) + 1.0))

    def _near_grounded(cxw, cyw, czw):
        for (gx0, gx1, gz0, gz1, gy0, gy1) in grounded_boxes:
            if gx0 - 1.5 <= cxw <= gx1 + 1.5 and gz0 - 1.5 <= czw <= gz1 + 1.5 and gy0 <= cyw <= gy1 + 40.0:
                return True
        return False

    drop_roots = set()
    for r, vids in comp_verts.items():
        if len(vids) < 3:
            continue
        mats = set(v_mat.get(i, "") for i in vids[:24])
        is_rm_stripe = ("RM_WhiteStripeDE" in mats)
        lo_idx = min(vids, key=lambda i: mesh.verts[i][2])
        lo_w = wv(lo_idx)
        ws = [wv(i) for i in vids[::max(1, len(vids) // 10)]]
        gvals = [float(fsb.surface_y(x, z, mode="max_ground")) for x, _, z in ws]
        xs_all = [wv(i)[0] for i in vids]
        zs_all = [wv(i)[2] for i in vids]
        bx0, bx1, bz0, bz1 = min(xs_all), max(xs_all), min(zs_all), max(zs_all)
        for cxq, czq in ((bx0, bz0), (bx1, bz0), (bx0, bz1), (bx1, bz1), (0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1))):
            gvals.append(float(fsb.surface_y(cxq, czq, mode="max_ground")))
        gmin = min(gvals) if gvals else float(fsb.hgt_at(lo_w[0], lo_w[2]))
        gap = (lo_w[1]) - gmin
        if is_rm_stripe:
            if gap > 0.05:
                drop_roots.add(r)
            continue
        if gap <= 0.30:
            continue
        cxm, cym, czm = 0.5 * (bx0 + bx1), 0.5 * (lo_w[1] + max(wv(i)[1] for i in vids)), 0.5 * (bz0 + bz1)
        if _near_grounded(cxm, cym, czm):
            continue
        xs = [mesh.verts[i][0] for i in vids]
        ys = [mesh.verts[i][1] for i in vids]
        zs = [mesh.verts[i][2] for i in vids]
        span_xz = max(max(xs) - min(xs), max(ys) - min(ys))
        comp_h = max(zs) - min(zs)
        mstr = " ".join(mats).lower()
        if any(k in mstr for k in ("catenary", "wire", "cable", "hoist")):
            continue
        if span_xz > 8.0:
            continue
        if (span_xz <= 2.2 and comp_h <= 1.4) or (span_xz <= 0.35 and comp_h <= 0.35):
            drop_roots.add(r)

    if drop_roots:
        v_root = {i: find(i) for i in range(nv)}
        nf, nm, nu, ns = [], [], [], []
        dropped_c = 0
        drop_mat_hist = {}
        for fi, f in enumerate(mesh.faces):
            if v_root.get(f[0]) in drop_roots:
                dropped_c += 1
                mk = mesh.face_mats[fi]
                drop_mat_hist[mk] = drop_mat_hist.get(mk, 0) + 1
                continue
            nf.append(f)
            nm.append(mesh.face_mats[fi])
            nu.append(mesh.face_uvs[fi])
            ns.append(mesh.face_smooth[fi])
        mesh.faces, mesh.face_mats, mesh.face_uvs, mesh.face_smooth = nf, nm, nu, ns
        top_m = sorted(drop_mat_hist.items(), key=lambda t: -t[1])[:5]
        print(f"  [physics] {scene.name}: dropped {dropped_c} faces from {len(drop_roots)} floating components {top_m}")

    # 4) Trim collision boxes grazing asphalt
    trimmed = 0
    for box in scene.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        for scale in (1.0, 0.90, 0.80, 0.70, 0.60):
            rad = math.radians(float(box["yawDeg"]))
            ca, sa = math.cos(rad), math.sin(rad)
            L_s, W_s = L * scale, W * scale
            hit = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * L_s * ca - sv * W_s * sa
                    wz = cz + su * L_s * sa + sv * W_s * ca
                    if _tm_is_asphalt(fsb, wx, wz):
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                if scale < 1.0:
                    box["length"] = round(L_s, 2)
                    box["width"] = round(W_s, 2)
                    hw, hl = 0.5 * W_s, 0.5 * L_s
                    c_, s_ = abs(ca), abs(sa)
                    rx, rz = hl * c_ + hw * s_, hl * s_ + hw * c_
                    box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                    trimmed += 1
                break
    if trimmed:
        print(f"  [physics] {scene.name}: trimmed {trimmed} collision boxes clear of asphalt")


# ---------------------------------------------------------------------------
# Block prop / street detail population
# ---------------------------------------------------------------------------

def add_parked_car_safe(scene, pos, yaw_deg, style="sedan", color=(192, 195, 198), avoid_polys=None):
    """Place a sculpted parked car only after verifying flat FSB ground, zero asphalt overlap and
    zero building intersection; registers its box into avoid_polys so scatter trees stay clear."""
    x, z = float(pos[0]), float(pos[1])
    L, W = (4.95, 1.92) if style == "van" else ((4.62, 1.80) if style == "wagon" else (4.46, 1.78))
    a = math.radians(float(yaw_deg))
    ux, uz = math.cos(a), -math.sin(a)
    vx, vz = math.sin(a), math.cos(a)
    for iu in (-1, -0.5, 0, 0.5, 1):
        for iv in (-1, -0.5, 0, 0.5, 1):
            px = x + ux * (iu * L * 0.5 * 0.92) + vx * (iv * W * 0.5)
            pz = z + uz * (iu * L * 0.5 * 0.92) + vz * (iv * W * 0.5)
            if scene.is_asphalt(px, pz):
                return False
            if avoid_polys and in_avoid_polys(px, pz, avoid_polys, pad=0.15):
                return False
    from mapkit.props import footprint_min_ground_y
    from mapkit.terrain_math import sample_ground_y
    gmin = footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.5 * L * 0.75)
    yg = gmin + 0.004
    vals = []
    gys = [sample_ground_y(scene.fsb, x, z)]
    for iu in (-1, 0, 1):
        for iv in (-1, 0, 1):
            px = x + ux * (iu * L * 0.42) + vx * (iv * W * 0.40)
            pz = z + uz * (iu * L * 0.42) + vz * (iv * W * 0.40)
            vals.append(float(scene.fsb.hgt_at(px, pz)))
            gys.append(sample_ground_y(scene.fsb, px, pz))
    sink = max(0.0, max(gys) - yg)
    gap = yg - min(vals)
    if sink > 0.032 or gap > 0.040 or (max(vals) - min(vals)) > 0.055:
        return False
    try:
        scene.add_parked_car((x, z), float(yaw_deg), style=style, color=color)
    except Exception as e:
        print("  [car] warn:", e)
        return False
    if avoid_polys is not None:
        hx, hz = L * 0.56, W * 0.64
        corners = []
        for iu, iv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            corners.append((x + ux * (iu * hx) + vx * (iv * hz), z + uz * (iu * hx) + vz * (iv * hz)))
        avoid_polys.append(corners)
    return True


def _scan_road_edge(scene, a, b, side=1.0, step=1.35, outside=0.26):
    """Scan the real FSB asphalt edge along a->b on `side` (+1 = left/South for eastward lines)
    and return a list of dicts x,z,ex,ez (baseline offset `outside` beyond true edge, plus raw edge)."""
    ax, az = float(a[0]), float(a[1])
    bx, bz = float(b[0]), float(b[1])
    L = math.hypot(bx - ax, bz - az)
    if L < 8.0:
        return []
    tx, tz = (bx - ax) / L, (bz - az) / L
    nx, nz = -tz * (1.0 if side >= 0 else -1.0), tx * (1.0 if side >= 0 else -1.0)
    ns = max(4, int(round(L / float(step))))
    out = []
    for i in range(ns + 1):
        t = i / float(ns)
        cx_, cz_ = ax + (bx - ax) * t, az + (bz - az) * t
        if not scene.is_asphalt(cx_, cz_):
            found = False
            for pull in (0.4, 0.9, 1.6, 2.6):
                if scene.is_asphalt(cx_ - nx * pull, cz_ - nz * pull):
                    cx_ -= nx * pull
                    cz_ -= nz * pull
                    found = True
                    break
            if not found:
                return []
        d = 0.0
        d_edge = None
        while d <= 13.0:
            if not scene.is_asphalt(cx_ + nx * d, cz_ + nz * d):
                d_edge = d
                break
            d += 0.10
        if d_edge is None:
            return []
        out.append({"x": cx_ + nx * (d_edge + outside), "z": cz_ + nz * (d_edge + outside),
                    "ex": cx_ + nx * d_edge, "ez": cz_ + nz * d_edge})
    return out


def sidewalk_corridor_poly(scene, a, b, side=1.0, width=2.2, step=1.35, outside=0.26, pad=0.35):
    """Polygon covering the road-edge + sidewalk corridor (for skipping overlapping curb ribbons)."""
    st = _scan_road_edge(scene, a, b, side=side, step=step, outside=outside)
    if not st:
        return None
    L = math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
    tx, tz = (float(b[0]) - float(a[0])) / L, (float(b[1]) - float(a[1])) / L
    nx, nz = -tz * (1.0 if side >= 0 else -1.0), tx * (1.0 if side >= 0 else -1.0)
    inner = [(s["ex"] - nx * pad, s["ez"] - nz * pad) for s in st]
    outer = [(s["x"] + nx * (width + pad), s["z"] + nz * (width + pad)) for s in reversed(st)]
    return inner + outer


def add_sidewalk_along_segment(scene, a, b, side=1.0, width=2.2, paver="block_warm_de",
                               step=1.35, outside=0.26, curb_h=0.12, label="sw"):
    """Cycle 4: straight-run kerbed German sidewalk (beveled granite curb + paver strip + buried
    skirt) along a cleaned FSB road edge between world points a=(x,z) and b=(x,z).
    Scans the true asphalt boundary at each ~1.35 m station, offsets `outside` beyond it,
    dry-runs the anti-wave profile, emits scene.add_sidewalk and rolls back unless profile
    curvature + exact top-strip audit metric pass and ZERO vertices touch GM_ASPHALT
    (road_hits=0, curb_wavy=0). Returns (accepted_count, y_top_at_center or None)."""
    st_all = _scan_road_edge(scene, a, b, side=side, step=step, outside=outside)
    if len(st_all) < 6:
        return 0, None
    try:
        from mapkit.terrain_math import smooth_road_edge_y
    except Exception:
        return 0, None
    # Cycle 4/5: profile end-curvature trimming — smooth_road_edge_y clamps curvature at free ends,
    # and steep hillside village roads are evaluated with arc-length scaled slope/curvature thresholds
    # (audit measures 1 m bins: step <= 0.04 m/m, d2 <= 0.08 1/m^2; we keep a safety margin).
    base_ok = None
    sm_ok = None
    prof_ok = None
    for trim in ((0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (7, 7), (8, 8), (4, 7), (7, 4), (6, 9), (9, 6)):
        t0, t1 = trim
        if len(st_all) - t0 - t1 < 5:
            continue
        st = st_all[t0:len(st_all) - t1]
        base = [(s["x"], s["z"]) for s in st]
        sm = []
        for i in range(len(base)):
            i0, i1 = max(0, i - 1), min(len(base) - 1, i + 1)
            mx_ = (base[i0][0] + base[i][0] + base[i1][0]) / 3.0
            mz_ = (base[i0][1] + base[i][1] + base[i1][1]) / 3.0
            if scene.is_asphalt(mx_, mz_):
                mx_, mz_ = base[i][0], base[i][1]
            sm.append((mx_, mz_))
        if any(scene.is_asphalt(qx, qz) for (qx, qz) in sm):
            continue
        try:
            prof = smooth_road_edge_y(scene.fsb, sm, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
        except Exception:
            continue
        yv = [float(v) for v in prof["y_top"]]
        if len(yv) < 4 or float(prof["max_curv"]) > float(prof["max_curv_allowed"]) + 1e-6:
            continue
        dss = [max(0.35, math.hypot(sm[i + 1][0] - sm[i][0], sm[i + 1][1] - sm[i][1])) for i in range(len(sm) - 1)]
        # 1.0 m audit-bin emulation on station y_top values (matches audit curb_wavy 0.04 / 0.08)
        xs_b = [p[0] for p in sm]
        zs_b = [p[1] for p in sm]
        mx_b = sum(xs_b) / len(xs_b)
        mz_b = sum(zs_b) / len(zs_b)
        sxx_b = sum((xx - mx_b) ** 2 for xx in xs_b)
        szz_b = sum((zz - mz_b) ** 2 for zz in zs_b)
        sxz_b = sum((xx - mx_b) * (zz - mz_b) for xx, zz in zip(xs_b, zs_b))
        ang_b = 0.5 * math.atan2(2.0 * sxz_b, sxx_b - szz_b)
        uxb, uzb = math.cos(ang_b), math.sin(ang_b)
        us_b = [(xx - mx_b) * uxb + (zz - mz_b) * uzb for xx, zz in zip(xs_b, zs_b)]
        u0_b = min(us_b)
        bins_b = {}
        for ub_, yb_ in zip(us_b, yv):
            bk = int(math.floor((ub_ - u0_b) / 1.0))
            bins_b.setdefault(bk, []).append(yb_)
        by_b = [sorted(bins_b[bk])[len(bins_b[bk]) // 2] for bk in sorted(bins_b)]
        bad_p = False
        if len(by_b) < 4:
            continue
        for ii in range(len(by_b) - 1):
            if abs(by_b[ii + 1] - by_b[ii]) > 0.0375:
                bad_p = True
                break
        if not bad_p:
            for ii in range(1, len(by_b) - 1):
                if abs((by_b[ii + 1] - by_b[ii]) - (by_b[ii] - by_b[ii - 1])) > 0.074:
                    bad_p = True
                    break
        if bad_p:
            continue
        for ii in range(len(yv) - 1):
            if abs(yv[ii + 1] - yv[ii]) > 0.039 * dss[ii]:
                bad_p = True
                break
        if bad_p:
            continue
        for ii in range(1, len(yv) - 1):
            sl0 = (yv[ii] - yv[ii - 1]) / dss[ii - 1]
            sl1 = (yv[ii + 1] - yv[ii]) / dss[ii]
            curv_m = abs(sl1 - sl0) / (0.5 * (dss[ii - 1] + dss[ii]))
            if curv_m > 0.070:
                bad_p = True
                break
        if bad_p:
            continue
        sm_ok = sm
        prof_ok = prof
        base_ok = st
        break
    if sm_ok is None:
        return 0, None
    sm = sm_ok
    st = base_ok
    nv0, nf0, ncp0 = len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles)
    ok = add_prop_safe(scene.add_sidewalk, sm, side=side, width=float(width), curb_h=curb_h,
                       paver=paver, sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
    if ok is None or len(scene.curb_profiles) <= ncp0:
        if len(scene.mesh.verts) != nv0 or len(scene.mesh.faces) != nf0:
            _rollback_last_curb(scene, nv0, nf0)
        return 0, None
    cp = scene.curb_profiles[-1]
    pxz = cp.get("pts_xz")
    bad = False
    if pxz is not None:
        for pt in pxz:
            if scene.is_asphalt(float(pt[0]), float(pt[1])):
                bad = True
                break
    if float(cp.get("max_curv", 0.0)) > float(cp.get("max_curv_allowed", 0.015)) + 1e-6:
        bad = True
    if bad or _curb_mesh_exact_wavy(scene, nf0, step_max=0.039, curv_max=0.078):
        _rollback_last_curb(scene, nv0, nf0)
        return 0, None
    mid = len(cp["y_top"]) // 2
    try:
        if not hasattr(scene, "_sw_profiles"):
            scene._sw_profiles = {}
        scene._sw_profiles[label] = (cp["pts_xz"], cp["y_top"], float(width))
    except Exception:
        pass
    print(f"  [sidewalk] {label}: {math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1])):.0f} m x {width:.1f} m "
          f"({paver}) stations={len(sm)} curv={float(cp.get('max_curv', 0.0)):.4f} ymid={float(cp['y_top'][mid]):.2f}", flush=True)
    return 1, float(cp["y_top"][mid])


def sw_top_y(scene, label, x, z, default=None):
    """Lookup the exact sidewalk top elevation at the station nearest (x, z) for a stored profile."""
    try:
        pxz, ytop, _w = scene._sw_profiles[label]
        best = min(range(len(pxz)), key=lambda i: (float(pxz[i][0]) - float(x)) ** 2 + (float(pxz[i][1]) - float(z)) ** 2)
        return float(ytop[best])
    except Exception:
        return default


def add_prop_on_sw(scene, fn, pos_xz, base_y, **kwargs):
    """Place a furniture_de prop seated directly on a kerbed sidewalk / layby pad top (0 levitation:
    bottom embedded 3 cm into pavers, supported by grounded sidewalk component)."""
    try:
        if getattr(fn, "__self__", None) is not None:
            return fn(pos_xz, base_y=base_y, **kwargs)
        return fn(scene, pos_xz, base_y=base_y, **kwargs)
    except Exception as e:
        print("  [prop_sw] warn:", e)
        return None


def populate_w1(scene, avoid_polys, roads, junctions, rect):
    sw_skip = []
    sw_defs = [
        ("w1_spieker_road", (10706.0, -7977.0), (10640.0, -7953.0), +1.0, 2.0, "granite_de"),
        # Cycle 5: flat-enough Hannoversche Strasse segments (FSB-profiled, audit-safe)
        ("w1_hannover_S", (10503.7, -7829.8), (10519.0, -7830.0), +1.0, 2.0, "block_warm_de"),
        ("w1_hannover_NW", (10474.2, -7826.5), (10499.5, -7829.5), -1.0, 2.0, "block_warm_de"),
        ("w1_hannover_N2", (10695.4, -7832.3), (10708.2, -7832.5), -1.0, 2.0, "block_warm_de"),
    ]
    for _lab, _a, _b, _sd, _wd, _pv in sw_defs:
        cp = sidewalk_corridor_poly(scene, _a, _b, side=_sd, width=_wd)
        if cp:
            sw_skip.append(cp)
    curbs = add_curbs_for_roads(scene, roads, rect, target=10, avoid_polys=avoid_polys, skip_polys=sw_skip)
    xw = add_junction_crosswalks(scene, junctions, rect, max_n=2)
    sw = 0
    # Cycle 4: straight-run granite-kerbed sidewalk with granite flagstone pavers along gentle village road
    for _lab, _a, _b, _sd, _wd, _pv in sw_defs:
        n_sw, _ = add_sidewalk_along_segment(scene, _a, _b, side=_sd, width=_wd, step=1.65, paver=_pv, label=_lab)
        sw += n_sw
    print(f"  [w1] curbs={curbs} crosswalks={xw} sidewalks={sw}", flush=True)

    # Parked cars on verified roadside pockets (colors reused to keep materials lean)
    ncar = 0
    for pos, yaw, sty, col in [
        ((10452.0, -8074.0), 0.0, "sedan", (192, 195, 198)),
        ((10637.0, -8328.0), 0.0, "van", (84, 96, 110)),
    ]:
        if add_parked_car_safe(scene, pos, yaw, style=sty, color=col, avoid_polys=avoid_polys):
            ncar += 1
    print(f"  [w1] parked_cars={ncar}")

    # NVV stop pylons (yaw in DEGREES: 0 faces -Z, 90 faces -X, 180 faces +Z, 270 faces +X)
    for pos, yaw in [
        ((10692.1, -7838.4), 0.0), ((10701.0, -7828.5), 180.0),
    ]:
        add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.7,
                             foot_r=0.4, yaw=yaw)
    # Benches / planters / bollards / post box (yaw DEGREES)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (10518.0, -8030.0), clear_r=1.8,
                         max_relief=0.6, foot_r=1.2, embed=0.10, yaw=160.0, length=1.8)
    for pos, yaw in [
        ((10693.0, -7840.5), 0.0), ((10708.0, -7958.0), 12.0),
        ((10678.0, -8152.0), 0.0),
    ]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.65,
                             foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0] + pos[1] * 3) % 97)
    for pos in [(10677.0, -7824.5)]:
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, pos, clear_r=1.0, max_relief=0.7,
                             foot_r=0.3, yaw=0.0, style="drop_post")
    add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (10696.0, -7836.0), clear_r=1.4,
                         max_relief=0.6, foot_r=0.5, yaw=0.0)

    # Garden hedges (short, clipped clear of asphalt & buildings)

    # Street lamps
    add_prop_safe(scene.add_lamp_row, [(10524.0, -7826.0), (10600.0, -7827.0), (10676.0, -7828.0)],
                  spacing=38.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)
    add_prop_safe(scene.add_lamp_row, [(10520.0, -8075.0), (10590.0, -8086.0)],
                  spacing=40.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)

    # StVO signs (yaw in RADIANS for add_stvo_sign_clean)
    for pos, yaw, code in [
        ((10679.0, -7842.0), 0.0, "Z205"), ((10694.0, -7824.0), 1.57, "Z274-30"),
        ((10700.0, -7937.0), math.pi, "Z205"),
        ((10680.0, -8154.0), 0.0, "Z205"), ((10556.0, -7944.0), 1.57, "Z215"),
        ((10520.6, -7825.6), 0.0, "Z205"), ((10473.0, -7822.6), 0.0, "Z274-30"),
    ]:
        add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

    sp_cycle = ("linden", "oak", "linden", "birch", "linden", "oak", "birch", "linden", "oak", "birch")
    placed, spc = scatter_trees_block(
        scene, rect, avoid_polys, count=28, seed=1, species=sp_cycle,
        exclude_rects=[(10432.0, 10556.0, -8094.0, -8012.0),   # chapel west/south approach clearing
                       (10550.0, 10605.0, -8092.0, -7996.0)],  # Cycle 4: clears right-edge framing tree in verify_chapel_hero
    )
    # explicit avenue lindens along Hannoversche Str south verge
    for tpos, sp, scv in [((10536.0, -7820.0), "linden", 0.88), ((10624.0, -7822.0), "linden", 0.90),
                          ((10688.0, -7821.0), "linden", 0.86)]:
        if add_tree_at(scene, tpos[0], tpos[1], sp, scv, placed=placed, min_sep=9.5):
            spc[sp] = spc.get(sp, 0) + 1
    print(f"  [w1] trees={len(placed)} {spc}")


def populate_w2(scene, avoid_polys, roads, junctions, rect):
    sw_skip = []
    sw_defs = [
        ("w2_fuldablick_S", (10815.0, -8364.0), (10848.0, -8368.0), +1.0, 2.0, "block_warm_de"),
        ("w2_dachsacker_N", (10787.0, -8300.0), (10837.0, -8306.0), -1.0, 1.7, "block_warm_de"),
        ("w2_spieker_S", (10717.0, -7923.0), (10753.0, -7936.0), +1.0, 2.0, "block_warm_de"),
        # Cycle 5: w2 main-road (Spiekershaeuser / Fuldatal north-south) flat-profile segments
        ("w2_mainstr_N", (10811.3, -7960.8), (10809.5, -7985.0), -1.0, 2.0, "block_warm_de"),
        ("w2_mainstr_E", (10811.0, -7917.6), (10811.2, -7927.1), +1.0, 2.0, "block_warm_de"),
    ]
    for _lab, _a, _b, _sd, _wd, _pv in sw_defs:
        cp = sidewalk_corridor_poly(scene, _a, _b, side=_sd, width=_wd)
        if cp:
            sw_skip.append(cp)
    curbs = add_curbs_for_roads(scene, roads, rect, target=8, avoid_polys=avoid_polys, skip_polys=sw_skip)
    xw = add_junction_crosswalks(scene, junctions, rect, max_n=2)
    if try_crosswalk_auto(scene, 10710.3, -7921.0, width=2.6):
        xw += 1
    sw = 0
    for _lab, _a, _b, _sd, _wd, _pv in sw_defs:
        n_sw, _ = add_sidewalk_along_segment(scene, _a, _b, side=_sd, width=_wd, paver=_pv, label=_lab)
        sw += n_sw
    print(f"  [w2] curbs={curbs} crosswalks={xw} sidewalks={sw}", flush=True)

    # Parked cars (validated flat pockets near Fuldablick / Am Dachsacker)
    ncar = 0
    for pos, yaw, sty, col in [
        ((10742.0, -8274.0), 45.0, "sedan", (192, 195, 198)),
        ((10792.0, -8288.0), 85.0, "wagon", (84, 96, 110)),
    ]:
        if add_parked_car_safe(scene, pos, yaw, style=sty, color=col, avoid_polys=avoid_polys):
            ncar += 1
    print(f"  [w2] parked_cars={ncar}")

    # Spiekershaeuser Strasse stop: 2 pylons (degrees) + glass shelter (back toward hill, opening to road)
    for pos, yaw in [((10731.6, -7935.0), 0.0), ((10729.3, -7922.6), 180.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.7,
                             foot_r=0.4, yaw=yaw)
    add_prop_off_asphalt(scene, scene.add_bus_shelter, (10724.0, -7933.0), clear_r=2.7, max_relief=0.6,
                         yaw=160.0, bays=2, style="de_glass_dark")
    # Around Zahnarztpraxis (10820, -8049)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (10812.0, -8034.0), clear_r=1.8,
                         max_relief=0.7, foot_r=1.2, embed=0.10, yaw=12.0, length=1.8)
    for pos, yaw in [((10826.0, -7968.0), 0.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.7,
                             foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0] + pos[1]) % 91)
    for pos in [(10726.0, -7937.5)]:
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, pos, clear_r=1.0, max_relief=0.7,
                             foot_r=0.3, yaw=0.0, style="drop_post")
    add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (10758.0, -7944.0), clear_r=1.4,
                         max_relief=0.7, foot_r=0.5, yaw=0.0)
    add_prop_off_asphalt(scene, furniture_de.add_glass_recycling_bank, (10734.0, -7952.0), clear_r=1.8,
                         max_relief=0.7, foot_r=0.8, yaw=90.0)

    add_short_hedge(scene, [(10836.0, -8058.0), (10844.0, -8054.0)], height=1.05, width=0.74, seed=110, avoid_polys=avoid_polys)

    add_prop_safe(scene.add_lamp_row, [(10714.0, -7924.0), (10748.0, -7938.0), (10784.0, -7952.0)],
                  spacing=38.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)
    add_prop_safe(scene.add_lamp_row, [(10808.0, -7990.0), (10802.0, -8070.0), (10797.0, -8148.0)],
                  spacing=42.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)

    for pos, yaw, code in [
        ((10700.0, -7937.0), math.pi, "Z205"), ((10724.0, -7926.0), 0.0, "Z350"),
        ((10816.0, -7960.0), math.pi, "Z274-30"), ((10800.0, -8188.0), 0.0, "Z205"),
        ((10746.0, -8344.0), 0.0, "Z205"), ((10796.0, -8060.0), 1.57, "Z101"),
        ((10750.0, -8284.0), 0.0, "Z215"),
        ((10814.6, -7981.0), 0.0, "Z205"),
    ]:
        add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

    sp_cycle = ("linden", "birch", "oak", "linden", "birch", "conifer", "linden", "oak", "birch", "linden")
    placed, spc = scatter_trees_block(
        scene, rect, avoid_polys, count=30, seed=2, species=sp_cycle,
    )
    for tpos, sp, scv in [((10788.0, -7952.0), "linden", 0.86), ((10752.0, -8208.0), "linden", 0.88)]:
        if add_tree_at(scene, tpos[0], tpos[1], sp, scv, placed=placed, min_sep=9.5):
            spc[sp] = spc.get(sp, 0) + 1
    print(f"  [w2] trees={len(placed)} {spc}")


def populate_w3(scene, avoid_polys, roads, junctions, rect):
    # Cycle 4: kerbed Fuldablick bus layby + straight-run granite-curb sidewalks on the stop side
    sw_defs = [
        ("w3_fulda_layby", (10914.0, -8371.4), (10949.0, -8374.7), +1.0, 4.3, "block_warm_de"),
        ("w3_fulda_SW", (10852.0, -8364.9), (10882.0, -8368.2), +1.0, 2.0, "block_warm_de"),
        ("w3_fulda_S_E", (10952.0, -8375.2), (10996.0, -8379.4), +1.0, 2.0, "block_warm_de"),
        # Cycle 5: w3 apartment-road (west flank of 18.4 m apartment block)
        ("w3_apart_W", (10923.2, -7993.7), (10923.8, -8040.7), -1.0, 2.0, "block_warm_de"),
    ]
    sw_skip = []
    for _lab, _a, _b, _sd, _wd, _pv in sw_defs:
        cp = sidewalk_corridor_poly(scene, _a, _b, side=_sd, width=_wd)
        if cp:
            sw_skip.append(cp)
    curbs = add_curbs_for_roads(scene, roads, rect, target=10, avoid_polys=avoid_polys, skip_polys=sw_skip)
    xw = add_junction_crosswalks(scene, junctions, rect, max_n=2)
    if try_crosswalk_auto(scene, 10905.0, -8373.6, width=2.6):
        xw += 1
    sw = 0
    for _lab, _a, _b, _sd, _wd, _pv in sw_defs:
        n_sw, _ = add_sidewalk_along_segment(scene, _a, _b, side=_sd, width=_wd, paver=_pv, label=_lab)
        sw += n_sw
    print(f"  [w3] curbs={curbs} crosswalks={xw} sidewalks={sw}", flush=True)

    # Parked cars (validated flat pockets along Fuldablick north shoulder & village block)
    ncar = 0
    for pos, yaw, sty, col in [
        ((10876.0, -8376.0), 0.0, "sedan", (192, 195, 198)),
        ((10888.0, -8322.0), 0.0, "sedan", (146, 32, 30)),
        ((10852.0, -8320.0), 0.0, "wagon", (64, 70, 78)),
    ]:
        if add_parked_car_safe(scene, pos, yaw, style=sty, color=col, avoid_polys=avoid_polys):
            ncar += 1
    print(f"  [w3] parked_cars={ncar}", flush=True)

    # ---- Bushaltestelle Fuldablick (Cycle 4): authentic Kassel/NVV burgundy-steel curved-glass shelter
    # seated on the kerbed bus layby pad, plus NVV H-pylons, cantilever bench, planters & StVO signs ----
    lay_y = sw_top_y(scene, "w3_fulda_layby", 10927.4, -8369.8, default=138.06)
    add_prop_on_sw(scene, furniture_de.add_baunatal_bus_shelter, (10927.4, -8369.8), lay_y - 0.025,
                   yaw=0.0, bays=2, with_vitrine=True, with_bin=True)
    # two NVV H-stop pylons (degrees yaw; 0 = facing north toward the road & street-view cameras)
    add_prop_on_sw(scene, furniture_de.add_nvv_stop_pylon, (10920.8, -8369.2),
                   sw_top_y(scene, "w3_fulda_layby", 10920.8, -8369.2, default=lay_y) - 0.02, yaw=4.0)
    add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, (10887.5, -8367.4), clear_r=1.1, max_relief=0.4,
                         foot_r=0.4, yaw=57.0)
    add_prop_on_sw(scene, furniture_de.add_german_park_bench, (10938.6, -8368.9),
                   sw_top_y(scene, "w3_fulda_layby", 10938.6, -8368.9, default=lay_y) - 0.02,
                   yaw=180.0, length=1.8)
    add_prop_on_sw(scene, furniture_de.add_hex_concrete_planter, (10916.0, -8369.1),
                   sw_top_y(scene, "w3_fulda_layby", 10916.0, -8369.1, default=lay_y) - 0.02,
                   yaw=0.0, radius=0.72, height=0.58, with_shrub=True, seed=31)
    add_prop_on_sw(scene, furniture_de.add_hex_concrete_planter, (10944.6, -8369.2),
                   sw_top_y(scene, "w3_fulda_layby", 10944.6, -8369.2, default=lay_y) - 0.02,
                   yaw=20.0, radius=0.72, height=0.58, with_shrub=True, seed=37)
    add_stvo_sign_clean(scene, (10917.6, -8370.2), yaw=math.pi, code="Z205", height=2.2, clear_r=1.1)
    add_stvo_sign_clean(scene, (10880.0, -8374.0), yaw=0.0, code="Z205", height=2.2, clear_r=1.1)
    add_stvo_sign_clean(scene, (10946.0, -8370.4), yaw=math.pi, code="Z286", height=2.2, clear_r=1.1)
    add_stvo_sign_clean(scene, (10951.0, -8371.6), yaw=math.pi, code="Z283", height=2.2, clear_r=1.1)

    # Apartment / village green furniture (degrees yaw)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (10910.0, -7964.0), clear_r=1.8,
                         max_relief=0.7, foot_r=1.2, embed=0.10, yaw=18.0, length=1.8)
    for pos, yaw in [((10900.0, -7968.0), 0.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.5, max_relief=0.4,
                             foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0] + pos[1]) % 83)
    for pos in [(10942.4, -8369.6), (10944.2, -8369.6)]:
        add_prop_on_sw(scene, furniture_de.add_stvo_bollard, pos,
                       sw_top_y(scene, "w3_fulda_layby", pos[0], pos[1], default=lay_y) - 0.02,
                       yaw=0.0, style="drop_post")

    add_short_hedge(scene, [(10858.0, -8154.0), (10866.0, -8156.0)], height=1.05, width=0.74, seed=121, avoid_polys=avoid_polys)
    add_short_hedge(scene, [(10858.0, -8002.0), (10865.0, -8005.0)], height=1.05, width=0.74, seed=122, avoid_polys=avoid_polys)
    add_short_hedge(scene, [(10868.0, -8316.0), (10876.0, -8318.0)], height=1.05, width=0.74, seed=123, avoid_polys=avoid_polys)

    add_prop_safe(scene.add_lamp_row, [(10923.0, -7990.0), (10924.0, -8070.0), (10926.0, -8148.0), (10936.0, -8215.0)],
                  spacing=40.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)
    add_prop_safe(scene.add_lamp_row, [(10874.0, -8369.0), (10910.0, -8373.0), (10964.0, -8378.0)],
                  spacing=36.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)

    for pos, yaw, code in [
        ((10898.0, -8379.0), 0.0, "Z205"), ((10918.0, -7988.0), 1.57, "Z274-30"),
        ((10856.0, -8196.0), 0.0, "Z350"), ((10944.0, -8322.0), 0.0, "Z274-30"),
        ((10906.0, -8120.0), math.pi, "Z205"),
        ((10919.5, -8004.0), 0.0, "Z205"), ((10872.5, -8306.0), 0.0, "Z350"),
    ]:
        add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

    # Trees: keep the entire Fuldablick stop vista (x 10850..11080, z -8408..-8315) clear (Cycle 4 extended box)
    sp_cycle = ("linden", "oak", "birch", "linden", "oak", "linden", "conifer", "birch")
    placed, spc = scatter_trees_block(
        scene, rect, avoid_polys, count=22, seed=3, species=sp_cycle,
        exclude_rects=[
            (10850.0, 11080.0, -8408.0, -8315.0),   # Fuldablick hillside vista + bus stop clearing (Cycle 4)
            (10858.0, 10952.0, -8388.0, -8358.0),   # Fuldablick road + stop apron
        ],
    )
    print(f"  [w3] trees={len(placed)} {spc}", flush=True)


def populate_e1(scene, avoid_polys, rect):
    for pos, yaw in [((11115.0, -8006.0), 0.0), ((11128.0, -7988.0), 180.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.4,
                             foot_r=0.4, yaw=yaw)
    add_prop_off_asphalt(scene, scene.add_bus_shelter, (11122.0, -7997.0), clear_r=3.1, max_relief=0.4,
                         yaw=180.0, bays=2, style="de_glass_dark")
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (11130.0, -8000.0), clear_r=1.8,
                         max_relief=0.4, foot_r=1.2, embed=0.10, yaw=90.0, length=1.8)
    for pos, yaw in [((11112.0, -8010.0), 0.0), ((11150.0, -8002.0), 12.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.4,
                             foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0] + pos[1]) % 89)
    for pos in [(11114.0, -8012.0), (11118.0, -8014.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, pos, clear_r=1.0, max_relief=0.4,
                             foot_r=0.3, yaw=0.0, style="drop_post")
    add_short_hedge(scene, [(11036.0, -8118.0), (11050.0, -8120.0)], height=1.05, width=0.74, seed=131, avoid_polys=avoid_polys)
    add_short_hedge(scene, [(11050.0, -7996.0), (11058.0, -7998.0)], height=1.05, width=0.74, seed=132, avoid_polys=avoid_polys)
    add_prop_safe(scene.add_lamp_row, [(11104.0, -7836.0), (11144.0, -7846.0)],
                  spacing=38.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)
    for pos, yaw, code in [((11110.0, -8002.0), 0.0, "Z205"), ((11130.0, -7986.0), math.pi, "Z205"),
                           ((11146.0, -8008.0), 0.0, "Z274-30"), ((11120.0, -8260.0), 0.0, "Z286")]:
        add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)
    sp_cycle = ("linden", "birch", "oak", "linden", "conifer", "birch", "linden", "oak")
    placed, spc = scatter_trees_block(scene, rect, avoid_polys, count=22, seed=4, species=sp_cycle)
    print(f"  [e1] trees={len(placed)} {spc}")


def populate_e2(scene, avoid_polys, rect):
    for pos, yaw in [((11169.0, -7845.0), 0.0), ((11340.0, -7920.0), 180.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.4,
                             foot_r=0.4, yaw=yaw)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (11628.4, -8296.0), clear_r=1.8,
                         max_relief=0.4, foot_r=1.2, embed=0.10, yaw=25.0, length=1.8)
    for pos, yaw in [((11440.0, -8212.0), 6.0), ((11560.0, -7990.0), 0.0), ((11640.0, -8274.0), 0.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.4,
                             foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0] + pos[1]) % 79)
    for pos in [(11336.0, -7924.0), (11344.0, -7922.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, pos, clear_r=1.4, max_relief=0.4,
                             foot_r=0.5, yaw=0.0)
    add_short_hedge(scene, [(11320.0, -8064.0), (11334.0, -8068.0)], height=1.05, width=0.74, seed=141, avoid_polys=avoid_polys)
    add_short_hedge(scene, [(11542.0, -8280.0), (11556.0, -8284.0)], height=1.10, width=0.76, seed=142, avoid_polys=avoid_polys)
    add_prop_safe(scene.add_lamp_row, [(11544.0, -7982.0), (11596.0, -7988.0), (11648.0, -8010.0)],
                  spacing=38.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)
    for pos, yaw, code in [((11200.0, -7846.0), 0.0, "Z205"), ((11456.0, -7964.0), 1.57, "Z274-30"),
                           ((11644.0, -8292.0), 0.0, "Z205"), ((11360.0, -8200.0), 0.0, "Z215")]:
        add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)
    sp_cycle = ("linden", "birch", "oak", "conifer", "linden", "birch", "oak", "linden", "conifer")
    placed, spc = scatter_trees_block(
        scene, rect, avoid_polys, count=24, seed=5, species=sp_cycle,
        exclude_rects=[(11600.0, 11800.0, -7912.0, -7800.0)],
    )
    print(f"  [e2] trees={len(placed)} {spc}")


def populate_n(scene, avoid_polys, rect):
    # Riverside benches / planters / hedges (degrees yaw)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (10566.6, -8703.7), clear_r=1.6,
                         max_relief=0.7, foot_r=1.2, embed=0.10, yaw=20.0, length=1.8)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (10837.0, -8596.0), clear_r=1.6,
                         max_relief=0.7, foot_r=1.2, embed=0.10, yaw=270.0, length=1.8)
    for pos, yaw in [((10574.0, -8720.0), 0.0), ((10548.0, -8660.0), 15.0)]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.7,
                             foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0]) % 83)
    add_short_hedge(scene, [(10610.0, -8640.0), (10622.0, -8636.0)], height=1.05, width=0.74, seed=151, avoid_polys=avoid_polys)
    add_short_hedge(scene, [(10690.0, -8580.0), (10702.0, -8578.0)], height=1.05, width=0.74, seed=152, avoid_polys=avoid_polys)
    add_short_hedge(scene, [(10560.0, -8452.0), (10572.0, -8450.0)], height=1.10, width=0.76, seed=153, avoid_polys=avoid_polys)
    add_stvo_sign_clean(scene, (10890.0, -8368.0), yaw=math.pi, code="Z205", height=2.2, clear_r=1.2)
    add_stvo_sign_clean(scene, (10740.0, -8420.0), yaw=0.6, code="Z350", height=2.2, clear_r=1.2)
    # Mixed meadow / riverside woodland (kept out of live water channel, lock site and Fuldablick vista)
    sp_cycle = ("oak", "linden", "birch", "oak", "conifer", "linden", "birch", "oak", "linden", "conifer")
    placed, spc = scatter_trees_block(
        scene, rect, avoid_polys, count=34, seed=6, species=sp_cycle,
        exclude_rects=[
            (10812.0, 11005.0, -8672.0, -8448.0),   # Fuldaschleuse lock/weir site + west viewing apron
            (10480.0, 10812.0, -8708.0, -8548.0),   # Cycle 4: clears lower-left foreground riverbank trees in verify_lock_hero
            (10820.0, 11080.0, -8408.0, -8315.0),   # Fuldablick stop vista corridor (extended)
            (10400.0, 11000.0, -8558.0, -8472.0),   # live COVER_WATER Fulda channel
        ],
        min_sep=11.0, spacing=17.5,
    )
    print(f"  [n] trees={len(placed)} {spc}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = gt["sector"]["tiles"]
    roads = gt["fsb"].get("roads", [])
    junctions = gt["fsb"].get("junctions", [])
    SEC_BOUNDS = (10400.25, 11799.75, -8799.75, -7800.25)

    subblocks = [
        {
            "key": "w1", "code": "w1", "id": "ks098_w1_fuchs",
            "name": "KS-098 W1 Sandershausen West / Autoservice Fuchs & Chapel",
            "rect": (10400.0, 10715.0, -8400.0, -7800.0),
            "anchor": (10557.5, -8080.0), "radius": 480.0, "verts": 48000,
        },
        {
            "key": "w2", "code": "w2", "id": "ks098_w2_mitte",
            "name": "KS-098 W2 Sandershausen Mitte / Spiekershaeuser Strasse",
            "rect": (10715.0, 10850.0, -8400.0, -7800.0),
            "anchor": (10782.5, -8080.0), "radius": 500.0, "verts": 45000,
        },
        {
            "key": "w3", "code": "w3", "id": "ks098_w3_nord",
            "name": "KS-098 W3 Sandershausen Nord / Fuldablick & Apartment",
            "rect": (10850.0, 11000.0, -8400.0, -7800.0),
            "anchor": (10925.0, -8080.0), "radius": 560.0, "verts": 48000,
        },
        {
            "key": "e1", "code": "e1", "id": "ks098_e1_gewerbe_w",
            "name": "KS-098 E1 Wolfsanger Gewerbe West / Alte Strasse & Towers",
            "rect": (11000.0, 11190.0, -8400.0, -7800.0),
            "anchor": (10990.0, -8280.0), "radius": 700.0, "verts": 48000,
        },
        {
            "key": "e2", "code": "e2", "id": "ks098_e2_gewerbe_o",
            "name": "KS-098 E2 Wolfsanger Gewerbe Ost / Logistics Halls",
            "rect": (11190.0, 11800.0, -8400.0, -7800.0),
            "anchor": (10990.0, -8280.0), "radius": 900.0, "verts": 50000,
        },
        {
            "key": "n", "code": "n", "id": "ks098_n_fulda",
            "name": "KS-098 North Fulda Meadow / Fuldaschleuse Wolfsanger",
            "rect": (10400.0, 11800.0, -8800.0, -8400.0),
            "anchor": (10880.0, -8440.0), "radius": 960.0, "verts": 36000,
        },
    ]

    by_key = {sb["key"]: [] for sb in subblocks}
    total_gt = len(gt["buildings"])
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        if area < 10.0:
            continue
        bid = str(b.get("id") or "")
        if bid in ("way/180719202", "way/189261644"):
            continue  # bespoke chapel / huge hall
        poly = b.get("polygon_world") or b.get("hull_world") or []
        if len(poly) < 3:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if cz < -8400.0:
            by_key["n"].append(b)
        elif cx < 10715.0:
            by_key["w1"].append(b)
        elif cx < 10850.0:
            by_key["w2"].append(b)
        elif cx < 11000.0:
            by_key["w3"].append(b)
        elif cx < 11190.0:
            by_key["e1"].append(b)
        else:
            by_key["e2"].append(b)

    for k, lst in by_key.items():
        lst.sort(key=lambda b: (0 if float(b.get("area_m2") or 0.0) >= 28.0 else 1,
                                0 if (b.get("name") or b.get("shop_name")) else 1,
                                0 if float(b.get("height_m") or 0) >= 15.0 else 1,
                                -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0))))

    registered_specs = []
    total_added = 0
    for sb in subblocks:
        k = sb["key"]
        x0, x1, z0, z1 = sb["rect"]
        anc_x, anc_z = sb["anchor"]
        _prepare_block_tex_cache(k, tight=True)
        scene = MapScene(name=sb["id"], tiles=tiles, anchor_xz=(anc_x, anc_z), radius=sb["radius"])
        register_mats(scene, tex_max=(192 if k == "n" else (144 if k in ("w3", "e2") else 160)))

        avoid_polys = []
        added = 0

        def _add_fp(fp):
            if fp is not None:
                avoid_polys.append([(float(p[0]), float(p[1])) for p in fp])

        # ---- Bespoke landmarks first ----
        if k == "w1":
            chapel = [b for b in gt["buildings"] if str(b.get("id")) == "way/180719202"]
            if chapel:
                try:
                    ch = build_chapel_wolfsanger(scene, chapel[0]["polygon_world"], bounds=(x0, x1, z0, z1))
                    if ch:
                        _add_fp(ch["fp"])
                        added += 2
                except Exception as e:
                    print("  [chapel] warn:", e)
        elif k == "e1":
            for (tx, tz, tw, th, nm) in (
                (11158.5, -8341.9, 4.3, 20.6, "ks098_tower_n0ba"),
                (11163.7, -8346.2, 3.9, 16.2, "ks098_tower_n0bc"),
            ):
                try:
                    bt = add_slim_tower(scene, tx, tz, tw, th, name=nm)
                    if bt:
                        _add_fp(bt["fp"])
                        added += 1
                except Exception as e:
                    print("  [e1 tower] warn:", e)
        elif k == "e2":
            try:
                hh = build_huge_hall(scene, bounds=(x0, x1, z0, z1))
                if hh:
                    _add_fp(hh["fp"])
                    added += 1
            except Exception as e:
                print("  [huge_hall] warn:", e)
        elif k == "n":
            try:
                build_fulda_lock(scene)
                added += 1
            except Exception as e:
                print("  [lock] warn:", e)

        # ---- Generic LoD2/OSM buildings (all >= 10 m2 candidates until soft vertex cap) ----
        idx = 0
        skipped = 0
        for b in by_key[k]:
            if len(scene.mesh.verts) > sb["verts"]:
                skipped += 1
                continue
            bid = str(b.get("id") or "")
            if k == "e1" and bid in ("Building_DEHE06180000N0BA", "Building_DEHE06180000N0BC"):
                continue  # built as bespoke slim towers above
            try:
                res = build_lean_building(scene, b, idx, sb["id"], sb["code"], bounds=SEC_BOUNDS)
                if res is not None:
                    _add_fp(res["fp"])
                    added += 1
                    idx += 1
                else:
                    skipped += 1
            except Exception as e:
                skipped += 1
                print(f"[{sb['id']}] building {b.get('id')} warn: {e}")
        total_added += added
        print(f"[{sb['id']}] buildings added={added}/{len(by_key[k])} skipped={skipped} "
              f"verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} anchor_y={scene.anchor_y:.3f}", flush=True)

        # ---- Props / street detail / trees ----
        try:
            scene._avoid_polys = avoid_polys
        except Exception:
            pass
        if k == "w1":
            populate_w1(scene, avoid_polys, roads, junctions, sb["rect"])
        elif k == "w2":
            populate_w2(scene, avoid_polys, roads, junctions, sb["rect"])
        elif k == "w3":
            populate_w3(scene, avoid_polys, roads, junctions, sb["rect"])
        elif k == "e1":
            populate_e1(scene, avoid_polys, sb["rect"])
        elif k == "e2":
            populate_e2(scene, avoid_polys, sb["rect"])
        elif k == "n":
            populate_n(scene, avoid_polys, sb["rect"])

        for bld in scene.building_records:
            try:
                bld.flush_faces()
            except Exception:
                pass
        finalize_clean_physics(scene)

        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, report = scene.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[{sb['id']}] ok={ok} blds={added}/{len(by_key[k])} verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} "
              f"size={report.get('size_mib')} mats={report.get('material_count')} imgs={report.get('image_count')} "
              f"road_hits={report.get('road_hits')} lev={report.get('max_levitation_m')} "
              f"wavy={report.get('wavy_curb_ok')} sink={report.get('wheel_sink_count')} "
              f"curbs={len(scene.curb_profiles)} trees={len(report.get('tree_instances') or [])}", flush=True)
        if not ok:
            print("  FAILURES:", report.get("errors"), flush=True)

        registered_specs.append({
            "scene": scene,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
        })

    print(f"TOTAL buildings placed: {total_added} (gt total={total_gt})", flush=True)
    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("Registered KS-098:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if isinstance(res, dict) and k in res} if isinstance(res, dict) else res, flush=True)

    # Cycle 3: attach engine `clearTrees` suppression boxes so stock FSB ambient tile trees do not
    # wall off the Fuldablick stop sightlines, chapel west approach, or Fuldaschleuse lock/weir vistas.
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
        clear_map = {
            "ks098_w3_nord": [
                {"minX": 10850.0, "maxX": 11080.0, "minZ": -8408.0, "maxZ": -8315.0},  # Fuldablick stop & hillside vista (Cycle 4 extended)
            ],
            "ks098_w1_fuchs": [
                {"minX": 10432.0, "maxX": 10556.0, "minZ": -8094.0, "maxZ": -8012.0},  # Chapel west/south approach
                {"minX": 10550.0, "maxX": 10605.0, "minZ": -8092.0, "maxZ": -7996.0},  # Cycle 4: chapel east/right-edge framing tree
            ],
            "ks098_n_fulda": [
                {"minX": 10812.0, "maxX": 11005.0, "minZ": -8672.0, "maxZ": -8448.0},  # Lock, weir, west apron, river banks
                {"minX": 10480.0, "maxX": 10812.0, "minZ": -8708.0, "maxZ": -8548.0},  # Cycle 4: clear left-edge foreground riverbank sightline in verify_lock_hero
            ],
        }
        for e in ks_entries:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res2 = ksh.register_sector_entries(SECTOR_ID, ks_entries, supersedes=[])
        print("KS-098 clearTrees patched:", {k: len(v) for k, v in clear_map.items()},
              "total=", res2.get("total_buildings"), "sacred_tha=", res2.get("sacred_tha_intact"), flush=True)
    except Exception as e:
        print("clearTrees patch failed:", e, flush=True)
    # tree species summary in registry
    try:
        import collections
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm = json.load(f)
        ents = [b for b in lm.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
        print("Registry species:", dict(collections.Counter(os.path.basename(str(b.get("glb", ""))) for b in ents if "tree_" in str(b.get("glb", "")))), flush=True)
    except Exception as e:
        print("species summary warn:", e, flush=True)


if __name__ == "__main__":
    main()
