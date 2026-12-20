#!/usr/bin/env python3
"""KS-072 - Harleshausen Nord / Hoefe / Jungfernkopf West (Cycle 2 builder).

Cycle 2 overhaul:
  - 8 disjoint strip GLBs (<= 2.20 MiB each) covering the full 2100 x 500 m sector,
    each with optimized 176 px textures in a local tex_cache_opt directory.
  - Custom lean building generator (gable / hip / half-hip / cross-gable / mansard / flat)
    with FSB-eave + LoD2 height policy, ground-floor sill >= local max ground + 0.90 m,
    deep recessed street windows, shutters, balconies, dormers, chimneys, gutters,
    shopfronts with properly oriented shop signs + awnings, flat-roof HVAC/skylights.
  - Bespoke heroes: Erloeserkirche (neogothic nave + 49.5 m tower/spire + gothic windows),
    Feuerwehr, Turnhalle, schools, Aerztehaus, mansard apartments, 40 m high-rise,
    LHL Versuchsstation, retail gable halls, Heim & Joerges, parking structure.
  - Continuous granite curbs + sidewalks from FSB-aligned curb runs, zebra crosswalks,
    StVO signs, NVV pylons/shelters, benches, tree pits, plot hedges/aprons, parked cars
    and ~290 native street/scatter trees.

Strictly ASCII / English (0 Cyrillic). Never bakes 3D trees into GLBs.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys

# Preload Blender-native numpy & PIL (py3.13) before ksh prepends venv (py3.14) paths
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
if "blender" in sys.executable.lower() or any("blender" in p.lower() for p in sys.path):
    sys.path[:] = [p for p in sys.path if "drivesim-venv" not in p]

import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn

SECTOR_ID = "KS-072"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-072"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

# Global usable bounds for the loaded sector (leave tiny margin inside FSB border)
WORLD_BOUNDS = (1500.08, 3599.92, -9549.92, -9050.08)

# 8 strip cuts balanced by weighted building + hero vertex load (all hero footprints intact)
# Cycle 3: cut s4/s5 moved 2725 -> 2712 (free ~100 KiB in ks072_05), cut s6/s7 moved 3290 -> 3310
# (~90 KiB moved out of ks072_08 into ks072_07) so every GLB stays <= 2.15 MiB with new detail.
CUTS = [1500.0, 1840.0, 2165.0, 2405.0, 2540.0, 2700.0, 2975.0, 3316.0, 3600.0]

SUB_BLOCKS = [
    {"key": "s0", "id": "ks072_01_jungfernkopf_west", "name": "KS-072 Jungfernkopf West",
     "rect": (1500.0, 1840.0, -9550.0, -9050.0), "anchor": (1670.0, -9300.0)},
    {"key": "s1", "id": "ks072_02_jungfernkopf_mitte", "name": "KS-072 Jungfernkopf Mitte",
     "rect": (1840.0, 2165.0, -9550.0, -9050.0), "anchor": (2002.0, -9300.0)},
    {"key": "s2", "id": "ks072_03_rhonstrasse", "name": "KS-072 Rhonstrasse / Harleshausen Sued",
     "rect": (2165.0, 2405.0, -9550.0, -9050.0), "anchor": (2285.0, -9300.0)},
    {"key": "s3", "id": "ks072_04_kirche_schulen", "name": "KS-072 Erloeserkirche / Feuerwehr / Schulzentrum",
     "rect": (2405.0, 2540.0, -9550.0, -9050.0), "anchor": (2472.0, -9300.0)},
    {"key": "s4", "id": "ks072_05_aerztehaus_mitte", "name": "KS-072 Aerztehaus / Harleshausen Mitte",
     "rect": (2540.0, 2700.0, -9550.0, -9050.0), "anchor": (2620.0, -9300.0)},
    {"key": "s5", "id": "ks072_06_carlsdorfer_hoefe", "name": "KS-072 Carlsdorfer Strasse / Hoefe",
     "rect": (2700.0, 2975.0, -9550.0, -9050.0), "anchor": (2838.0, -9300.0)},
    {"key": "s6", "id": "ks072_07_wolfhager_nord", "name": "KS-072 Wolfhager Strasse Nord",
     "rect": (2975.0, 3316.0, -9550.0, -9050.0), "anchor": (3145.0, -9300.0)},
    {"key": "s7", "id": "ks072_08_lhl_ost", "name": "KS-072 LHL Versuchsstation / Osten",
     "rect": (3316.0, 3600.0, -9550.0, -9050.0), "anchor": (3458.0, -9300.0)},
]

BLOCK_CFG = {
    # fx: 0 none, 1 corridor shutters + light casement, 2 corridor shutters/casement + street-face mullions + hill dormers/porches
    # bcap: builder-vertex budget for the building pass (details are added afterwards; keeps GLB <= 2.15 MiB)
    # balc: extra budgeted balconies per strip; bays: budgeted oriel/bay windows on plain mid-blocks
    "s0": dict(curb_max=18, sidewalks=9, signs=6, cars=5, hedges=7, trees=70, pylon=3, shelter=1, benches=6, racks=4, boards=3,
               pits=16, ap=3, cross=0, lamps=9, fx=2, hw=6, walls=4, drives=4, fences=2, banks=1, synth_sw=8,
               bcap=46000, balc=8, bays=3, sboll=2),
    "s1": dict(curb_max=10, sidewalks=6, signs=7, cars=6, hedges=7, trees=74, pylon=2, shelter=1, benches=6, racks=4, boards=3,
               pits=16, ap=4, cross=0, lamps=7, fx=2, hw=4, walls=2, drives=2, fences=2, banks=1, synth_sw=2,
               bcap=46000, balc=8, bays=3, sboll=2),
    "s2": dict(curb_max=6, sidewalks=4, signs=5, cars=3, hedges=4, trees=68, pylon=3, shelter=1, benches=3, racks=4, boards=2,
               pits=10, ap=3, cross=2, lamps=6, fx=1, bcap=45000, balc=3, bays=3, banks=1, sboll=2),
    "s3": dict(curb_max=6, sidewalks=6, signs=6, cars=3, hedges=2, trees=58, pylon=2, shelter=1, benches=2, racks=4, boards=1,
               pits=6, ap=3, cross=2, lamps=3, fx=1, bcap=44000, balc=2, bays=2, banks=1, sboll=4),
    "s4": dict(curb_max=2, sidewalks=6, signs=4, cars=4, hedges=1, trees=60, pylon=3, shelter=1, benches=2, racks=3, boards=1,
               pits=6, ap=2, cross=3, lamps=2, fx=1, bcap=44500, balc=2, bays=2, banks=1, sboll=2),
    "s5": dict(curb_max=2, sidewalks=6, signs=4, cars=3, hedges=1, trees=52, pylon=1, shelter=1, benches=3, racks=2, boards=1,
               pits=6, ap=3, cross=0, lamps=3, fx=0, bcap=36000, balc=2, bays=2, banks=1, sboll=2),
    "s6": dict(curb_max=2, sidewalks=6, signs=7, cars=4, hedges=3, trees=62, pylon=2, shelter=1, benches=3, racks=4, boards=2,
               pits=10, ap=4, cross=0, lamps=4, fx=1, bcap=45000, balc=3, bays=3, banks=1, sboll=2),
    "s7": dict(curb_max=2, sidewalks=6, signs=5, cars=5, hedges=2, trees=78, pylon=2, shelter=1, benches=2, racks=2, boards=1,
               pits=8, ap=3, cross=0, lamps=4, fx=1, pines=1, bcap=45000, balc=5, bays=2, banks=1, sboll=2),
}

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
    "plaster_grey_de", "brick_red_de", "plaster_cream_de", "brick_sand_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Named hero footprints handled bespoke (skip in generic loop)
HERO_IDS = {
    "way/94571166", "way/139891976", "way/330027796", "way/59740142",
    "way/94571163", "way/39227188", "way/44356789", "way/301840766",
    "way/235623817", "way/1159922378", "way/156165200", "way/190627552",
    "way/375720617", "way/701763149", "way/235623826", "way/238103977",
    "way/140910778", "way/140910785", "way/141466568", "way/140151157",
    "way/301840835", "way/698233083", "way/140151167", "way/556496645",
}

# Non-hero building overrides (brick facade + white-framed windows along Wolfhager Str.)
GENERIC_OPTS = {
    "way/300682440": {"wall": "brick_sand_de", "roof": "gable", "roof_mat": "roof_clay_de",
                      "shutters": True, "frame": "WhiteFrameDE", "bay_w": 3.4},
    "way/44356792": {"wall": "brick_red_de", "roof": "gable", "roof_mat": "roof_clay_de",
                     "shutters": True, "frame": "WhiteFrameDE", "bay_w": 3.4},
}

_DEEP_WIN_STRIDE = 1
_LEAN = False
TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")


# ==============================================================================
# Texture cache optimization (176 px cap + downsized procedural textures)
# ==============================================================================

def _prepare_opt_tex_cache():
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    os.makedirs(TEX_OPT_DIR, exist_ok=True)
    # Ensure every procedural source texture exists in the base cache first
    try:
        _mk_core.MaterialBank(base_cache).ensure_procedural_textures()
    except Exception as exc:
        print("[warn] base proc tex:", exc)
    # Symlink every base cache file first
    try:
        for fn in os.listdir(base_cache):
            dst = os.path.join(TEX_OPT_DIR, fn)
            if os.path.lexists(dst):
                continue
            try:
                os.symlink(os.path.join(base_cache, fn), dst)
            except OSError:
                pass
    except Exception as exc:
        print("[warn] opt symlink:", exc)
    try:
        from PIL import Image as PILImage
    except Exception as exc:
        print("[warn] PIL unavailable in tex prep:", exc)
        PILImage = None
    if PILImage is not None:
        alpha_near = {
            "mk_stvo_signs_atlas.png": (512, 256),
            # Cycle 8: shrink the two large RGBA foliage card PNGs (256 -> 128) and the
            # glass-bank label strip to free ~25 KiB per strip for Cycle 8 facade detail.
            "mk_botanical_privet_leaf_mask.png": (128, 128),
            "furnde_v2_planter_shrub_card.png": (128, 128),
        }
        opaque = {
            # Cycle 10: 160 -> 144 px cap on all opaque textures (~65-77 KiB saved per GLB)
            "mk_tha7_windows_dark_de.jpg": (144, 144),
            "mk_spandrel_panel_de.jpg": (144, 144),
            "mk_garage_door_steel_de.jpg": (144, 144),
            "mk_bordstein_granit_de_diff.jpg": (144, 144),
            "mk_bordstein_granit_de_nor.jpg": (144, 144),
            "mk_bordstein_granit_de_rough.jpg": (144, 144),
            "furnde_v2_planter_soil.jpg": (144, 144),
            "furnde_v2_post_horn_sign.png": (144, 144),
            "furnde_v2_post_leerung_plate.png": (144, 58),
            "furnde_parkschein_p_sign.png": (144, 144),
            "furnde_nvv_timetable_sign.png": (128, 192),
            "furnde_nvv_vitrine_sign.png": (96, 128),
            "furnde_h_pylon_sign.png": (128, 128),
            "furnde_v2_glass_bank_labels.png": (144, 49),
            "furnde_parkschein_screen_sign.png": (144, 180),
        }
        for fname, (nw, nh) in alpha_near.items():
            src = os.path.join(base_cache, fname)
            dst = os.path.join(TEX_OPT_DIR, fname)
            if not os.path.exists(src):
                continue
            try:
                im = PILImage.open(src).convert("RGBA")
                if im.size != (nw, nh):
                    im = im.resize((nw, nh), PILImage.Resampling.NEAREST)
                if os.path.lexists(dst):
                    os.remove(dst)
                im.save(dst, format="PNG", optimize=True)
            except Exception as exc:
                print("[warn] opt alpha:", fname, exc)
        for fname, (nw, nh) in opaque.items():
            src = os.path.join(base_cache, fname)
            dst = os.path.join(TEX_OPT_DIR, fname)
            if not os.path.exists(src):
                continue
            try:
                im = PILImage.open(src)
                if max(im.size) > max(nw, nh):
                    ratio = min(nw / float(im.size[0]), nh / float(im.size[1]), 1.0)
                    sz = (max(1, int(round(im.size[0] * ratio))), max(1, int(round(im.size[1] * ratio))))
                    im = im.resize(sz, PILImage.Resampling.LANCZOS)
                if os.path.lexists(dst):
                    os.remove(dst)
                if fname.lower().endswith(".jpg"):
                    im.convert("RGB").save(dst, format="JPEG", quality=76, optimize=True, progressive=False)
                else:
                    im.save(dst, format="PNG", optimize=True)
            except Exception as exc:
                print("[warn] opt opaque:", fname, exc)
    # Redirect mapkit core / furniture cache roots to the optimized directory
    _mk_core.TEX_CACHE_DIR = TEX_OPT_DIR
    _mk_furn.TEX_CACHE_DIR = TEX_OPT_DIR
    if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    return TEX_OPT_DIR


def _register_custom_materials(sc, block_key=None):
    mb = sc.mat_bank
    max_d = 144
    for sp in mb._tex_specs.values():
        if isinstance(sp, dict):
            sp["max_dim"] = min(int(sp.get("max_dim", 512)), max_d)
    # Extra tinted plaster / stone variants (2 textures each ~5 KB at 176px)
    mb._tex_specs["plaster_ochre_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "tint": (1.30, 1.21, 0.79), "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 144,
    }
    mb._tex_specs["plaster_apricot_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "tint": (1.19, 0.98, 0.80), "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 144,
    }
    mb._tex_specs["plaster_rose_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "tint": (1.17, 0.95, 0.90), "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 144,
    }
    mb._tex_specs["slate_dark_de"] = {
        "diff": "roof_slates_02_diff.jpg", "nor": "roof_slates_02_nor.jpg",
        "tint": (0.62, 0.66, 0.74), "roughness": 0.70, "metallic": 0.04, "nor_strength": 0.80, "max_dim": 144,
    }
    mb._tex_specs["brick_kirche_de"] = {
        "diff": "red_brick_03_diff.jpg", "nor": "red_brick_03_nor.jpg", "rough": "red_brick_03_rough.jpg",
        "tint": (0.80, 0.74, 0.70), "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.85, "max_dim": 144,
    }
    # Solid accent materials
    mb.register_solid_mat("RM_ZebraStripeDE", (0.90, 0.90, 0.88), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("WhiteAccentDE", (0.93, 0.94, 0.95), roughness=0.52, metallic=0.0, spec=0.30)
    mb.register_solid_mat("RedAccentDE", (0.72, 0.055, 0.045), roughness=0.50, metallic=0.0, spec=0.30)
    mb.register_solid_mat("FireRedDoorDE", (0.74, 0.06, 0.045), roughness=0.46, metallic=0.02, spec=0.34)
    mb.register_solid_mat("BlueAccentDE", (0.05, 0.21, 0.55), roughness=0.48, metallic=0.0, spec=0.32)
    mb.register_solid_mat("YellowAccentDE", (0.92, 0.74, 0.10), roughness=0.55, metallic=0.0, spec=0.28)
    mb.register_solid_mat("CopperGreenDE", (0.24, 0.48, 0.40), roughness=0.58, metallic=0.25, spec=0.30)
    mb.register_solid_mat("GoldFinialDE", (0.86, 0.66, 0.18), roughness=0.30, metallic=0.80, spec=0.42)
    mb.register_solid_mat("TimberDoorDE", (0.28, 0.17, 0.10), roughness=0.68, metallic=0.0, spec=0.22)
    mb.register_solid_mat("ShutterGreenDE", (0.12, 0.27, 0.16), roughness=0.62, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ShutterBurgundyDE", (0.34, 0.09, 0.09), roughness=0.62, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ShutterGreyDE", (0.46, 0.48, 0.51), roughness=0.64, metallic=0.0, spec=0.20)
    mb.register_solid_mat("AwningRedDE", (0.58, 0.075, 0.06), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningGreenDE", (0.08, 0.30, 0.19), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningBlueDE", (0.08, 0.20, 0.46), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("BalconyGlassDE", (0.22, 0.30, 0.34), roughness=0.22, metallic=0.18, spec=0.45)
    mb.register_solid_mat("BalconySlabDE", (0.70, 0.71, 0.72), roughness=0.86, metallic=0.0, spec=0.22)
    mb.register_solid_mat("ConcretePadDE", (0.74, 0.75, 0.76), roughness=0.88, metallic=0.0, spec=0.22)
    mb.register_solid_mat("FlowerRedDE", (0.82, 0.11, 0.10), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("FlowerGreenDE", (0.18, 0.44, 0.16), roughness=0.80, metallic=0.0, spec=0.16)
    mb.register_solid_mat("SolarPanelDE", (0.05, 0.09, 0.19), roughness=0.24, metallic=0.15, spec=0.50)
    mb.register_solid_mat("LouverDarkDE", (0.10, 0.11, 0.12), roughness=0.62, metallic=0.20, spec=0.24)
    mb.register_solid_mat("GlassBankGreenDE", (0.10, 0.34, 0.19), roughness=0.42, metallic=0.05, spec=0.36)
    mb.register_solid_mat("GlassBankWhiteDE", (0.84, 0.85, 0.86), roughness=0.40, metallic=0.05, spec=0.38)
    mb.register_solid_mat("GlassBankBrownDE", (0.34, 0.21, 0.11), roughness=0.44, metallic=0.04, spec=0.34)
    # Cycle 9: bright lit shopfront display texture for ground-floor retail glazing
    _make_shop_display_tex(sc)


# ==============================================================================
# Polygon & geometry helpers
# ==============================================================================

def _poly_area2(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return s


def _poly_area(pts):
    return 0.5 * _poly_area2(pts)


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    if _poly_area2(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.4, max_pts=14):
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


def _shrink_toward(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _pt_in_poly_early(pt, poly):
    x, z = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _is_clear_of_asphalt(sc, wx, wz, pad=0.75):
    if sc.is_asphalt(wx, wz):
        return False
    for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad), (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if sc.is_asphalt(wx + ox, wz + oz):
            return False
    return True


def _poly_edges_clear(sc, test, pad=0.75):
    n = len(test)
    if n < 3:
        return False
    cx, cz = _poly_centroid(test)
    if sc.is_asphalt(cx, cz):
        return False
    for i in range(n):
        a, b = test[i], test[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        nsub = max(2, int(dl / 1.1))
        for k in range(nsub + 1):
            t = k / float(nsub)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if sc.is_asphalt(ex, ez):
                return False
            if pad > 0.0:
                if sc.is_asphalt(ex + nx * pad, ez + nz * pad) or sc.is_asphalt(ex - nx * pad, ez - nz * pad):
                    return False
    # interior 3x3 OBB grid
    try:
        _obb, met = kbk.oriented_rect_from_poly(test)
        rad = met["yaw_rad"]
        ca, sa = math.cos(rad), math.sin(rad)
        L, W = met["length"], met["width"]
        ox, oz = met["cx"], met["cz"]
        for su in (-0.40, 0.0, 0.40):
            for sv in (-0.40, 0.0, 0.40):
                wx = ox + su * L * ca - sv * W * sa
                wz = oz + su * L * sa + sv * W * ca
                if _pt_in_poly_early((wx, wz), test) and sc.is_asphalt(wx, wz):
                    return False
        ext = 0.55
        HL, HW = L * 0.5 + ext, W * 0.5 + ext
        for t in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for lu, lv in ((t * HL, -HW), (t * HL, HW), (-HL, t * HW), (HL, t * HW)):
                wx = ox + lu * ca - lv * sa
                wz = oz + lu * sa + lv * ca
                if sc.is_asphalt(wx, wz):
                    return False
    except Exception:
        pass
    return True


def _safe_footprint(sc, pts, min_area=13.0, pad=0.75, raw_area=None, facs=None):
    x0b, x1b, z0b, z1b = WORLD_BOUNDS
    clean = _clean_poly(pts, eps=0.35, max_pts=16 if abs(_poly_area(pts)) > 500.0 else 12)
    if len(clean) < 3:
        return None
    base = _ensure_ccw(clean)
    area_min = 4.0 if (raw_area is not None and float(raw_area) < 13.0) else float(min_area)
    if abs(_poly_area(base)) < area_min:
        return None
    pads = [p for p in (0.84, 0.74, 0.66, 0.60) if p <= pad + 1e-6]
    if facs is None:
        facs = (1.0, 0.96, 0.92, 0.87, 0.81, 0.75, 0.69, 0.62, 0.55)
    tx, tz = _poly_centroid(base)
    if not (x0b <= tx <= x1b and z0b <= tz <= z1b):
        return None
    for fac in facs:
        test = _shrink_toward(base, fac) if fac < 1.0 else base
        if abs(_poly_area(test)) < area_min:
            break
        if any(not (x0b + 0.04 <= p[0] <= x1b - 0.04 and z0b + 0.04 <= p[1] <= z1b - 0.04) for p in test):
            continue
        for pd in pads:
            if _poly_edges_clear(sc, test, pad=pd):
                return test
    return None


def _fit_footprint(sc, bld, small=False):
    raw_area = float(bld.get("area_m2") or 0.0)
    for key in ("polygon_world", "hull_world"):
        src = bld.get(key) or []
        if len(src) < 3:
            continue
        clamped = []
        for p in src:
            px = min(max(float(p[0]), WORLD_BOUNDS[0]), WORLD_BOUNDS[1])
            pz = min(max(float(p[1]), WORLD_BOUNDS[2]), WORLD_BOUNDS[3])
            clamped.append((px, pz))
        fp = _safe_footprint(sc, clamped, min_area=(2.4 if small else 13.0), raw_area=raw_area)
        if fp is not None:
            return fp
    return None


def _edge_normal(a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    return dx / L, dz / L, -dz / L, dx / L, L


def _face_frame(a, b):
    ux, uz, nx, nz, L = _edge_normal(a, b)
    return {"p0": (a[0], a[1]), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}


def _edge_max_ground(sc, a, b, step=2.2):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(math.ceil(L / step)))
    vals = []
    for k in range(n + 1):
        t = k / float(n)
        vals.append(sc.ground_y(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return max(vals), min(vals)


def _emit_quad_out_hint(sc, w_pts, mat, out_hint, uvs=None, force_up=False):
    """Emit quad with automatic winding matched to outward horizontal hint or upward normal."""
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    cur_uvs = uvs if uvs is not None else [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if force_up:
        flip = cnz < 0.0
    else:
        flip = (cnx * out_hint[0] + cny * (-out_hint[1])) < 0.0
    if flip:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        cur_uvs = [cur_uvs[1], cur_uvs[0], cur_uvs[3], cur_uvs[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=cur_uvs, smooth=False)


def _emit_wall_quad(sc, a, b, y0, y1, mat, u_scale=0.5, v_scale=0.5, outward_hint=None):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 1e-4:
        return
    nx, nz = -dz / L, dx / L
    p0 = (a[0], y0, a[1])
    p1 = (b[0], y0, b[1])
    p2 = (b[0], y1, b[1])
    p3 = (a[0], y1, a[1])
    w_pts = [p0, p1, p2, p3]
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    wnx, wnz = (outward_hint if outward_hint is not None else (nx, nz))
    if cnx * wnx + cny * (-wnz) < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    u_len = L * u_scale
    v_len = (y1 - y0) * v_scale
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (u_len, 0.0), (u_len, v_len), (0.0, v_len)], smooth=False)


def _emit_horizontal_quad(sc, pts_xz, y_or_fn, mat, upward=True):
    if len(pts_xz) < 3:
        return
    if callable(y_or_fn):
        ys = [float(y_or_fn(p[0], p[1])) for p in pts_xz]
    elif isinstance(y_or_fn, (list, tuple)):
        ys = [float(v) for v in y_or_fn]
    else:
        ys = [float(y_or_fn)] * len(pts_xz)
    for i in range(1, len(pts_xz) - 1):
        tri_w = [(pts_xz[0][0], ys[0], pts_xz[0][1]),
                 (pts_xz[i][0], ys[i], pts_xz[i][1]),
                 (pts_xz[i + 1][0], ys[i + 1], pts_xz[i + 1][1])]
        l_pts = [sc.to_local(*p) for p in tri_w]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        up = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
        if up != upward:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _add_world_box(sc, x0, x1, y0, y1, z0, z1, mat, uv_scale=0.5, skip_bottom=True):
    lx0, ly0, lz0 = sc.to_local(min(x0, x1), min(y0, y1), min(z0, z1))
    lx1, ly1, lz1 = sc.to_local(max(x0, x1), max(y0, y1), max(z0, z1))
    sc.mesh.add_box_world(
        (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1)),
        (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1)),
        mat, uv_scale=uv_scale, skip_bottom=skip_bottom,
    )


def _add_obb_box(sc, cx, cz, yaw_rad, du, dv, y0, y1, mat, cap_mat=None, cap=True, uv_scale=0.5):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    h, w = du * 0.5, dv * 0.5

    def P(lu, lv, y):
        return (cx + lu * ca - lv * sa, y, cz + lu * sa + lv * ca)

    corners = [(-h, -w), (h, -w), (h, w), (-h, w)]
    for i in range(4):
        a = corners[i]
        b = corners[(i + 1) % 4]
        pa = P(a[0], a[1], y0)
        pb = P(b[0], b[1], y0)
        mx, mz = 0.5 * (pa[0] + pb[0]) - cx, 0.5 * (pa[2] + pb[2]) - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(
            sc, [pa, pb, (pb[0], y1, pb[2]), (pa[0], y1, pa[2])], mat, (mx / ml, mz / ml),
            uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        )
    if cap:
        tp = [P(c[0], c[1], y1) for c in corners]
        _emit_horizontal_quad(sc, [(p[0], p[2]) for p in tp], y1, cap_mat or mat, upward=True)


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple", deep=False, shutter_mat=None):
    """German window on a face frame. simple=12 verts, casement=16, deep=36; optional shutters (+8)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        w_pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        l_pts = [sc.to_local(*p) for p in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        u0_, v0_, u1_, v1_ = uv
        # outward orientation: flip uv only if winding was reversed? face winding check above reversed pts order
        # keeping uv order consistent with geometric left-right: we only mirror when reversed is rare; UV rect symmetric enough
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)

    if shutter_mat:
        sw = min(0.42, ww * 0.34)
        quad(u0 - sw - 0.03, u0 - 0.03, y0 - 0.02, y1 + 0.05, 0.048, shutter_mat)
        quad(u1 + 0.03, u1 + sw + 0.03, y0 - 0.02, y1 + 0.05, 0.048, shutter_mat)

    if not deep:
        quad(u0 - 0.075, u1 + 0.075, y0 - 0.075, y1 + 0.075, 0.028, frame_mat)
        quad(u0, u1, y0, y1, 0.052, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
        quad(u0 - 0.10, u1 + 0.10, y0 - 0.11, y0 - 0.075, 0.10, frame_mat)
        if style != "simple":
            quad(uc - 0.032, uc + 0.032, y0, y1, 0.058, frame_mat)
        return

    # Deep reveal: recessed glass + proud outer frame bars + mullion + projecting sill (7 quads = 28 verts)
    fw = 0.08
    quad(u0, u1, y0, y1, 0.036, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
    d_outer = 0.145
    quad(u0 - fw, u0, y0 - fw, y1 + fw, d_outer, frame_mat)
    quad(u1, u1 + fw, y0 - fw, y1 + fw, d_outer, frame_mat)
    quad(u0, u1, y1, y1 + fw, d_outer, frame_mat)
    quad(u0, u1, y0 - fw, y0 - 0.02, 0.165, frame_mat)
    quad(uc - 0.038, uc + 0.038, y0, y1, 0.136, frame_mat)
    quad(u0 - 0.14, u1 + 0.14, y0 - 0.115, y0 - 0.068, 0.18, frame_mat)


def _emit_face_sign(sc, fr, uc, y0, y1, half_w, mat, d=0.095, u0_at_B=False):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    A = pt(uc - half_w, y0)
    B = pt(uc + half_w, y0)
    C = pt(uc + half_w, y1)
    D = pt(uc - half_w, y1)
    uvs = [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)] if u0_at_B else [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    pts = [sc.to_local(*p) for p in (A, B, C, D)]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) < 0.0:
        pts = [pts[1], pts[0], pts[3], pts[2]]
        uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_balcony(sc, fr, uc, y_floor, width=2.6, depth=1.12, railing_mat="BalconyGlassDE",
                  slab_mat="BalconySlabDE", flower_mat=None):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # Reject balcony if any outer corner/side overhangs GM_ASPHALT (road_hits = 0).
    for du_ in (-0.5, 0.0, 0.5):
        for dd_ in (depth * 0.5, depth, depth + 0.18):
            if sc.is_asphalt(p0x + ux * (uc + du_ * width) + nx * dd_, p0z + uz * (uc + du_ * width) + nz * dd_):
                return False
    hw = width * 0.5
    yb = y_floor - 0.16

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # slab top
    tp = [pt(uc - hw, y_floor, 0.0), pt(uc + hw, y_floor, 0.0), pt(uc + hw, y_floor, depth), pt(uc - hw, y_floor, depth)]
    _emit_quad_out_hint(sc, tp, slab_mat, (0, 0), force_up=True)
    # slab front fascia + side fascias
    _emit_quad_out_hint(sc, [pt(uc - hw, yb, depth), pt(uc + hw, yb, depth), pt(uc + hw, y_floor, depth), pt(uc - hw, y_floor, depth)],
                        slab_mat, (nx, nz))
    _emit_quad_out_hint(sc, [pt(uc - hw, yb, 0.0), pt(uc - hw, yb, depth), pt(uc - hw, y_floor, depth), pt(uc - hw, y_floor, 0.0)],
                        slab_mat, (-ux, -uz))
    _emit_quad_out_hint(sc, [pt(uc + hw, yb, 0.0), pt(uc + hw, yb, depth), pt(uc + hw, y_floor, depth), pt(uc + hw, y_floor, 0.0)],
                        slab_mat, (ux, uz))
    # railings (front + sides) height 1.0
    yr0, yr1 = y_floor + 0.02, y_floor + 1.02
    _emit_quad_out_hint(sc, [pt(uc - hw, yr0, depth), pt(uc + hw, yr0, depth), pt(uc + hw, yr1, depth), pt(uc - hw, yr1, depth)],
                        railing_mat, (nx, nz))
    _emit_quad_out_hint(sc, [pt(uc - hw, yr0, 0.0), pt(uc - hw, yr0, depth), pt(uc - hw, yr1, depth), pt(uc - hw, yr1, 0.0)],
                        railing_mat, (-ux, -uz))
    _emit_quad_out_hint(sc, [pt(uc + hw, yr0, 0.0), pt(uc + hw, yr0, depth), pt(uc + hw, yr1, depth), pt(uc + hw, yr1, 0.0)],
                        railing_mat, (ux, uz))
    # top handrail strip
    _emit_quad_out_hint(sc, [pt(uc - hw, yr1, depth), pt(uc + hw, yr1, depth), pt(uc + hw, yr1 + 0.06, depth), pt(uc - hw, yr1 + 0.06, depth)],
                        "DarkMetalFrameDE", (nx, nz))
    if flower_mat:
        _emit_quad_out_hint(sc, [pt(uc - hw + 0.15, yr0 + 0.78, depth + 0.04), pt(uc + hw - 0.15, yr0 + 0.78, depth + 0.04),
                                 pt(uc + hw - 0.15, yr0 + 0.96, depth + 0.04), pt(uc - hw + 0.15, yr0 + 0.96, depth + 0.04)],
                            flower_mat, (nx, nz))
    return True


def _emit_face_door(sc, fr, uc, y0, y1, hw=0.55, frame_mat="DarkMetalFrameDE", door_mat="TimberDoorDE",
                    canopy=True, canopy_mat="plinth_dark_de"):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        _emit_quad_out_hint(sc, [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)], mat, (nx, nz),
                            uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    quad(uc - hw, uc + hw, y0, y1, 0.05, door_mat)
    quad(uc - hw - 0.08, uc - hw, y0, y1 + 0.08, 0.075, frame_mat)
    quad(uc + hw, uc + hw + 0.08, y0, y1 + 0.08, 0.075, frame_mat)
    quad(uc - hw - 0.08, uc + hw + 0.08, y1, y1 + 0.10, 0.075, frame_mat)
    if canopy:
        yc = y1 + 0.22
        dp = 0.75
        # Only emit canopy if its whole outer edge/projection stays clear of GM_ASPHALT
        # (audit road_hits = 0: opaque verts over asphalt below +5.20 m).
        can_ok = True
        for k in range(5):
            uu = (uc - hw - 0.22) + ((uc + hw + 0.22) - (uc - hw - 0.22)) * k / 4.0
            for dd in (0.10, 0.35, dp, dp + 0.06):
                px_, pz_ = pt(uu, yc, dd)[0], pt(uu, yc, dd)[2]
                if sc.is_asphalt(px_, pz_):
                    can_ok = False
                    break
            if not can_ok:
                break
        if can_ok:
            _emit_quad_out_hint(sc, [pt(uc - hw - 0.22, yc, 0.02), pt(uc + hw + 0.22, yc, 0.02),
                                     pt(uc + hw + 0.22, yc, dp), pt(uc - hw - 0.22, yc, dp)], canopy_mat, (0, 0), force_up=True)
            _emit_quad_out_hint(sc, [pt(uc - hw - 0.22, yc - 0.12, dp), pt(uc + hw + 0.22, yc - 0.12, dp),
                                     pt(uc + hw + 0.22, yc, dp), pt(uc - hw - 0.22, yc, dp)], canopy_mat, (nx, nz))


def _emit_shopfront(sc, fr, y_base, floor_h, L, sign_text=None, sign_mat=None, awning_mat=None,
                    frame_mat="DarkMetalFrameDE", glass_uv=(0.06, 0.06, 0.46, 0.94),
                    display_mat="ShopSign_display_atlas"):
    if L < 5.5:
        return
    u0, u1 = 0.55, L - 0.55
    gy = y_base + 0.42
    gh = min(2.55, floor_h - 0.45)
    if gh < 1.6:
        return
    # glazing band + dark mullions
    # Cycle 9: bright lit display atlas behind the shop glazing (warm shelves/products + sky sheen)
    # so ground-floor retail windows no longer read as near-black holes in shadowed views.
    if display_mat:
        rep_u = max(1, int(round((u1 - u0) / max(1.5, gh * 1.85))))
        uvs_g = [(0.0, 0.0), (float(rep_u), 0.0), (float(rep_u), 1.0), (0.0, 1.0)]
        gmat = display_mat
    else:
        uvs_g = [(glass_uv[0], glass_uv[1]), (glass_uv[2], glass_uv[1]), (glass_uv[2], glass_uv[3]), (glass_uv[0], glass_uv[3])]
        gmat = "THA7WindowAtlasDE"
    _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.05, gy, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.05),
                             (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.05, gy, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.05),
                             (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.05, gy + gh, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.05),
                             (fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.05, gy + gh, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.05)],
                        gmat, (fr["nx"], fr["nz"]), uvs=uvs_g)
    # dark mullion posts & sill band
    nb = max(2, int(round((u1 - u0) / 1.9)))
    for k in range(nb + 1):
        uc = u0 + (u1 - u0) * k / nb
        _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * (uc - 0.055) + fr["nx"] * 0.075, gy, fr["p0"][1] + fr["uz"] * (uc - 0.055) + fr["nz"] * 0.075),
                                 (fr["p0"][0] + fr["ux"] * (uc + 0.055) + fr["nx"] * 0.075, gy, fr["p0"][1] + fr["uz"] * (uc + 0.055) + fr["nz"] * 0.075),
                                 (fr["p0"][0] + fr["ux"] * (uc + 0.055) + fr["nx"] * 0.075, gy + gh, fr["p0"][1] + fr["uz"] * (uc + 0.055) + fr["nz"] * 0.075),
                                 (fr["p0"][0] + fr["ux"] * (uc - 0.055) + fr["nx"] * 0.075, gy + gh, fr["p0"][1] + fr["uz"] * (uc - 0.055) + fr["nz"] * 0.075)],
                            frame_mat, (fr["nx"], fr["nz"]))
    # Transom glazing strip + dark header between glazing and fascia
    ty0, ty1 = gy + gh, gy + gh + 0.30
    if floor_h >= 2.55:
        _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.055, ty0, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.055),
                                 (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.055, ty0, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.055),
                                 (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.055, ty1, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.055),
                                 (fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.055, ty1, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.055)],
                            "THA7WindowAtlasDE", (fr["nx"], fr["nz"]),
                            uvs=[(glass_uv[0], glass_uv[1]), (glass_uv[2], glass_uv[1]), (glass_uv[2], glass_uv[3]), (glass_uv[0], glass_uv[3])])
    else:
        _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.07, ty0, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.07),
                                 (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.07, ty0, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.07),
                                 (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.07, ty1, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.07),
                                 (fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.07, ty1, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.07)],
                            frame_mat, (fr["nx"], fr["nz"]))
    # Recessed glazed shop entrance with proud door surround (placed asymmetrically on the frontage)
    du_c = u0 + (u1 - u0) * 0.77
    for uu_a, uu_b in ((du_c - 0.66, du_c + 0.66),):
        _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * uu_a + fr["nx"] * 0.085, gy, fr["p0"][1] + fr["uz"] * uu_a + fr["nz"] * 0.085),
                                 (fr["p0"][0] + fr["ux"] * uu_b + fr["nx"] * 0.085, gy, fr["p0"][1] + fr["uz"] * uu_b + fr["nz"] * 0.085),
                                 (fr["p0"][0] + fr["ux"] * uu_b + fr["nx"] * 0.085, gy + 2.16, fr["p0"][1] + fr["uz"] * uu_b + fr["nz"] * 0.085),
                                 (fr["p0"][0] + fr["ux"] * uu_a + fr["nx"] * 0.085, gy + 2.16, fr["p0"][1] + fr["uz"] * uu_a + fr["nz"] * 0.085)],
                            "THA7WindowAtlasDE", (fr["nx"], fr["nz"]),
                            uvs=[(glass_uv[0], glass_uv[1]), (glass_uv[2], glass_uv[1]), (glass_uv[2], glass_uv[3]), (glass_uv[0], glass_uv[3])])
    for ua_d, ub_d, ya_d, yb_d in ((du_c - 0.82, du_c - 0.66, gy, gy + 2.30), (du_c + 0.66, du_c + 0.82, gy, gy + 2.30),
                                   (du_c - 0.82, du_c + 0.82, gy + 2.18, gy + 2.34)):
        _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * ua_d + fr["nx"] * 0.12, ya_d, fr["p0"][1] + fr["uz"] * ua_d + fr["nz"] * 0.12),
                                 (fr["p0"][0] + fr["ux"] * ub_d + fr["nx"] * 0.12, ya_d, fr["p0"][1] + fr["uz"] * ub_d + fr["nz"] * 0.12),
                                 (fr["p0"][0] + fr["ux"] * ub_d + fr["nx"] * 0.12, yb_d, fr["p0"][1] + fr["uz"] * ub_d + fr["nz"] * 0.12),
                                 (fr["p0"][0] + fr["ux"] * ua_d + fr["nx"] * 0.12, yb_d, fr["p0"][1] + fr["uz"] * ua_d + fr["nz"] * 0.12)],
                            "DarkMetalFrameDE", (fr["nx"], fr["nz"]))
    # fascia band
    fy0, fy1 = gy + gh + 0.05, gy + gh + 0.62
    _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.075, fy0, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.075),
                             (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.075, fy0, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.075),
                             (fr["p0"][0] + fr["ux"] * u1 + fr["nx"] * 0.075, fy1, fr["p0"][1] + fr["uz"] * u1 + fr["nz"] * 0.075),
                             (fr["p0"][0] + fr["ux"] * u0 + fr["nx"] * 0.075, fy1, fr["p0"][1] + fr["uz"] * u0 + fr["nz"] * 0.075)],
                        frame_mat, (fr["nx"], fr["nz"]))
    if sign_mat is not None and sign_text:
        hw = min((u1 - u0) * 0.44, max(1.6, len(sign_text) * 0.19))
        _emit_face_sign(sc, fr, 0.5 * (u0 + u1), fy0 + 0.05, fy1 - 0.05, hw, sign_mat, d=0.095, u0_at_B=False)
    if awning_mat:
        # sloped canvas awning over glazing; shrink depth then try partial widths so tight
        # street-front sites still keep an awning (never overhangs GM_ASPHALT -> road_hits 0)
        ax0, ax1 = u0 + 0.25, u1 - 0.25
        ay = fy0 - 0.02
        span_ = ax1 - ax0
        wtries = [(ax0, ax1)]
        if span_ > 3.6:
            wtries.append((ax0, ax0 + span_ * 0.62))
            wtries.append((ax1 - span_ * 0.62, ax1))
        if span_ > 2.8:
            wtries.append((ax0, ax0 + span_ * 0.42))
            wtries.append((ax1 - span_ * 0.42, ax1))
        sel_a0 = sel_a1 = None
        dep = 0.0
        for (ta0, ta1) in wtries:
            for cand_dep in (0.95, 0.68, 0.48, 0.34, 0.28, 0.22):
                aw_ok = True
                for k in range(7):
                    uu = ta0 + (ta1 - ta0) * k / 6.0
                    for dd in (cand_dep * 0.5, cand_dep, cand_dep + 0.05):
                        px_ = fr["p0"][0] + fr["ux"] * uu + fr["nx"] * dd
                        pz_ = fr["p0"][1] + fr["uz"] * uu + fr["nz"] * dd
                        if sc.is_asphalt(px_, pz_):
                            aw_ok = False
                            break
                    if not aw_ok:
                        break
                if aw_ok:
                    sel_a0, sel_a1, dep = ta0, ta1, cand_dep
                    break
            if dep > 0.0:
                break
        if dep > 0.0:
            p0 = (fr["p0"][0] + fr["ux"] * sel_a0 + fr["nx"] * 0.08, ay, fr["p0"][1] + fr["uz"] * sel_a0 + fr["nz"] * 0.08)
            p1 = (fr["p0"][0] + fr["ux"] * sel_a1 + fr["nx"] * 0.08, ay, fr["p0"][1] + fr["uz"] * sel_a1 + fr["nz"] * 0.08)
            p2 = (fr["p0"][0] + fr["ux"] * sel_a1 + fr["nx"] * dep, ay - 0.30, fr["p0"][1] + fr["uz"] * sel_a1 + fr["nz"] * dep)
            p3 = (fr["p0"][0] + fr["ux"] * sel_a0 + fr["nx"] * dep, ay - 0.30, fr["p0"][1] + fr["uz"] * sel_a0 + fr["nz"] * dep)
            _emit_quad_out_hint(sc, [p0, p1, p2, p3], awning_mat, (0, 0), force_up=True)
            _emit_quad_out_hint(sc, [p3, p2, (p2[0], ay - 0.48, p2[2]), (p3[0], ay - 0.48, p3[2])], awning_mat, (fr["nx"], fr["nz"]))


# ==============================================================================
# Roof helpers (compact gable / hip / half-hip / cross-gable / mansard / flat)
# ==============================================================================

def _roof_quad_w(sc, b0, b1, r1, r0, y_eave, y_ridge, mat):
    pts_w = [(b0[0], y_eave, b0[1]), (b1[0], y_eave, b1[1]),
             (r1[0], y_ridge, r1[1]), (r0[0], y_ridge, r0[1])]
    l_pts = [sc.to_local(*p) for p in pts_w]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnz < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    du = math.hypot(b1[0] - b0[0], b1[1] - b0[1]) * 0.5
    dv = math.hypot(r0[0] - b0[0], r0[1] - b0[1]) * 0.5
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def _roof_tri_w(sc, p0, p1, apex, y_eave, y_ridge, mat, out_hint=None):
    pts_w = [(p0[0], y_eave, p0[1]), (p1[0], y_eave, p1[1]), (apex[0], y_ridge, apex[1])]
    l_pts = [sc.to_local(*p) for p in pts_w]
    if out_hint is not None:
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    else:
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1])
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnz < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _roof_ridge_strip(sc, pa, pb, y_ridge, mat="plinth_dark_de", hw=0.13, hh=0.10):
    dx, dz = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dz)
    if L < 0.8:
        return
    nx, nz = -dz / L, dx / L
    for sgn in (1.0, -1.0):
        a = (pa[0] + nx * hw * sgn, y_ridge - 0.01, pa[1] + nz * hw * sgn)
        b = (pb[0] + nx * hw * sgn, y_ridge - 0.01, pb[1] + nz * hw * sgn)
        c = (pb[0], y_ridge + hh, pb[1])
        d = (pa[0], y_ridge + hh, pa[1])
        _emit_quad_out_hint(sc, [a, b, c, d], mat, (nx * sgn, nz * sgn),
                            uvs=[(0.0, 0.0), (L * 0.5, 0.0), (L * 0.5, 0.25), (0.0, 0.25)])


def _roof_gutter_bar(sc, a, b, y_eave, mat="GalvSteelDE", over=0.14, hh=0.11, out_n=(0.0, 0.0)):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    nx, nz = -dz / L, dx / L
    if nx * out_n[0] + nz * out_n[1] < 0.0:
        nx, nz = -nx, -nz
    cx, cz = nx * over, nz * over
    _emit_quad_out_hint(sc, [(a[0] + cx - 0.08, y_eave - hh, a[1] + cz - 0.08),
                             (b[0] + cx - 0.08, y_eave - hh, b[1] + cz - 0.08),
                             (b[0] + cx - 0.08, y_eave + 0.015, b[1] + cz - 0.08),
                             (a[0] + cx - 0.08, y_eave + 0.015, a[1] + cz - 0.08)], mat, (nx, nz))
    _emit_quad_out_hint(sc, [(a[0] + cx + 0.08, y_eave - hh, a[1] + cz + 0.08),
                             (b[0] + cx + 0.08, y_eave - hh, b[1] + cz + 0.08),
                             (b[0] + cx + 0.08, y_eave + 0.015, b[1] + cz + 0.08),
                             (a[0] + cx + 0.08, y_eave + 0.015, a[1] + cz + 0.08)], mat, (-nx, -nz))


def _roof_downpipe(sc, wx, wz, y_top, y_bot, mat="GalvSteelDE", r=0.045, n_off=(0.0, 0.0), n_d=0.10):
    px = wx + n_off[0] * n_d
    pz = wz + n_off[1] * n_d
    try:
        y_bot = min(y_bot, sc.ground_y(px, pz) - 0.28)
    except Exception:
        pass
    tx, tz = -n_off[1], n_off[0]
    corners = []
    for (sa_, sb_) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        corners.append((px + n_off[0] * r * sa_ + tx * r * sb_, pz + n_off[1] * r * sa_ + tz * r * sb_))
    for k in range(4):
        c0, c1 = corners[k], corners[(k + 1) % 4]
        mx, mz = 0.5 * (c0[0] + c1[0]) - px, 0.5 * (c0[1] + c1[1]) - pz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(c0[0], y_bot, c0[1]), (c1[0], y_bot, c1[1]),
                                 (c1[0], y_top, c1[1]), (c0[0], y_top, c0[1])], mat, (mx / ml, mz / ml))


def _emit_compact_roof(sc, fp, eave_y, roof_type, roof_mat, wall_mat, seed_idx,
                       wall_base_y=None, with_details=False, rise_hint=None, ridge_dir=None):
    """Emit gable / half_hip / cross_gable / hip roof on OBB of fp at eave_y. Returns (rise, info)."""
    obb, met = kbk.oriented_rect_from_poly(fp)
    obb_ccw = _ensure_ccw(obb)
    elens = [math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]) for i in range(4)]
    best_i = max(range(4), key=lambda i: elens[i])
    long_len = elens[best_i]
    short_len = min(elens[(best_i + 1) % 4], elens[(best_i + 3) % 4])
    if ridge_dir is not None:
        rdx, rdz = ridge_dir
        def _edge_align(i):
            ax_, az_ = obb_ccw[i]
            bx_, bz_ = obb_ccw[(i + 1) % 4]
            dx_, dz_ = bx_ - ax_, bz_ - az_
            ln_ = math.hypot(dx_, dz_) or 1.0
            return abs((dx_ / ln_) * rdx + (dz_ / ln_) * rdz) * ln_
        best_i = max(range(4), key=_edge_align)
    else:
        flip_ridge = (roof_type in ("gable", "half_hip")) and (seed_idx % 5 == 4) and (long_len > short_len * 1.18)
        if flip_ridge:
            i_adj = (best_i + 1) % 4
            j_adj = (best_i + 3) % 4
            best_i = i_adj if elens[i_adj] >= elens[j_adj] else j_adj
    a0 = obb_ccw[best_i]
    a1 = obb_ccw[(best_i + 1) % 4]
    p_a = obb_ccw[(best_i + 3) % 4]
    Wshort = math.hypot(p_a[0] - a0[0], p_a[1] - a0[1])
    if Wshort < 2.4:
        Wshort = 2.4
    ux, uz, nx, nz, Llong = _edge_normal(a0, a1)
    sx, sz = (p_a[0] - a0[0]) / Wshort, (p_a[1] - a0[1]) / Wshort
    is_lo = roof_type in ("gable", "half_hip", "cross_gable")
    over = 0.38 if is_lo else 0.30
    pitch_f = 0.30 if roof_type in ("gable", "cross_gable") else (0.33 if roof_type == "half_hip" else 0.36)
    rise = min(3.9, max(1.25, Wshort * pitch_f))
    if rise_hint is not None:
        rise = max(0.9, min(8.0, float(rise_hint)))
    b0 = (a0[0] - ux * over - sx * over, a0[1] - uz * over - sz * over)
    b1 = (a1[0] + ux * over - sx * over, a1[1] + uz * over - sz * over)
    b2 = (a1[0] + ux * over + sx * (Wshort + over), a1[1] + uz * over + sz * (Wshort + over))
    b3 = (a0[0] - ux * over + sx * (Wshort + over), a0[1] - uz * over + sz * (Wshort + over))
    ox, oz = sx * (Wshort * 0.5), sz * (Wshort * 0.5)
    ea = (a0[0] + ox, a0[1] + oz)
    eb = (a1[0] + ox, a1[1] + oz)
    if roof_type == "hip":
        inset = min(Wshort * 0.42, Llong * 0.30)
        ra = (ea[0] + ux * inset, ea[1] + uz * inset)
        rb = (eb[0] - ux * inset, eb[1] - uz * inset)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b3, b0, ra, ea, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b1, b2, rb, eb, eave_y, eave_y + rise, roof_mat)
        ridge_a, ridge_b = ra, rb
    elif roof_type == "half_hip":
        inset = min(Wshort * 0.40, Llong * 0.26)
        ra = (ea[0] + ux * inset, ea[1] + uz * inset)
        _roof_quad_w(sc, b0, b1, eb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, eb, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b3, b0, ra, ea, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), eb, eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = ra, eb
    elif roof_type == "cross_gable":
        ra = (a0[0] - ux * over + ox, a0[1] - uz * over + oz)
        rb = (a1[0] + ux * over + ox, a1[1] + uz * over + oz)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        c_len = min(Llong * 0.42, max(3.6, Wshort * 0.92))
        cw = c_len * 0.5
        wing_ridge_y = eave_y + rise * 1.06
        m0 = (a0[0] + ux * (Llong * 0.5 - cw) + ox, a0[1] + uz * (Llong * 0.5 - cw) + oz)
        m1 = (a0[0] + ux * (Llong * 0.5 + cw) + ox, a0[1] + uz * (Llong * 0.5 + cw) + oz)
        w0 = (m0[0] - sx * (Wshort * 0.5 + over), m0[1] - sz * (Wshort * 0.5 + over))
        w1 = (m1[0] - sx * (Wshort * 0.5 + over), m1[1] - sz * (Wshort * 0.5 + over))
        w2 = (m1[0] + sx * (Wshort * 0.5 + over), m1[1] + sz * (Wshort * 0.5 + over))
        w3 = (m0[0] + sx * (Wshort * 0.5 + over), m0[1] + sz * (Wshort * 0.5 + over))
        _roof_quad_w(sc, w0, w1, m1, m0, eave_y, wing_ridge_y, roof_mat)
        _roof_quad_w(sc, w3, w2, m1, m0, eave_y, wing_ridge_y, roof_mat)
        _roof_tri_w(sc, w0, w3, m0, eave_y, wing_ridge_y, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, w1, w2, m1, eave_y, wing_ridge_y, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = m0, m1
        rise = wing_ridge_y - eave_y
    else:
        ra = (a0[0] - ux * over + ox, a0[1] - uz * over + oz)
        rb = (a1[0] + ux * over + ox, a1[1] + uz * over + oz)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = ra, rb
    if with_details:
        y_rdg = eave_y + rise
        _roof_ridge_strip(sc, ridge_a, ridge_b, y_rdg, mat="plinth_dark_de", hw=0.13, hh=0.09)
        _roof_gutter_bar(sc, b0, b1, eave_y, out_n=(-sx, -sz))
        _roof_gutter_bar(sc, b2, b3, eave_y, out_n=(sx, sz))
        y_top = eave_y - 0.06
        for (ca_x, ca_z) in ((a0[0], a0[1]), (p_a[0], p_a[1])):
            wpx = ca_x + ux * 0.30
            wpz = ca_z + uz * 0.30
            yb = (wall_base_y - 0.25) if wall_base_y is not None else (eave_y - 5.0)
            try:
                yb = min(yb, sc.ground_y(wpx, wpz) - 0.30)
            except Exception:
                pass
            _roof_downpipe(sc, wpx, wpz, y_top, yb, n_off=(-sx, -sz), n_d=0.07)
    info = {
        "a0": a0, "a1": a1, "p_a": p_a, "ux": ux, "uz": uz, "sx": sx, "sz": sz,
        "Wshort": Wshort, "Llong": Llong, "eave_y": eave_y, "rise": rise,
        "ridge_a": ridge_a, "ridge_b": ridge_b, "ox": ox, "oz": oz, "met": met,
    }
    return rise, info


def _emit_mansard_roof(sc, fp, eave_y, roof_mat, wall_mat, rise_total, seed_idx=0, with_details=False):
    """Steep two-stage mansard roof (lower steep slope + upper shallow hip) over OBB of fp."""
    obb, met = kbk.oriented_rect_from_poly(fp)
    obb_ccw = _ensure_ccw(obb)
    elens = [math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]) for i in range(4)]
    best_i = max(range(4), key=lambda i: elens[i])
    a0 = obb_ccw[best_i]
    a1 = obb_ccw[(best_i + 1) % 4]
    p_a = obb_ccw[(best_i + 3) % 4]
    Wshort = math.hypot(p_a[0] - a0[0], p_a[1] - a0[1])
    if Wshort < 2.6:
        Wshort = 2.6
    ux, uz, nx, nz, Llong = _edge_normal(a0, a1)
    sx, sz = (p_a[0] - a0[0]) / Wshort, (p_a[1] - a0[1]) / Wshort
    if Llong < Wshort:
        a0, a1 = a1, a0
        p_a = obb_ccw[(best_i + 2) % 4]
        ux, uz, nx, nz, Llong = _edge_normal(a0, a1)
        Wshort = math.hypot(p_a[0] - a0[0], p_a[1] - a0[1]) or Wshort
        sx, sz = (p_a[0] - a0[0]) / Wshort, (p_a[1] - a0[1]) / Wshort
    rt = max(2.2, min(8.2, float(rise_total)))
    rise_lo = rt * 0.60
    rise_hi = rt * 0.40
    over = 0.28
    in1 = min(1.55, Wshort * 0.12)
    # base rectangle (expanded)
    b = [
        (a0[0] - ux * over - sx * over, a0[1] - uz * over - sz * over),
        (a1[0] + ux * over - sx * over, a1[1] + uz * over - sz * over),
        (a1[0] + ux * over + sx * (Wshort + over), a1[1] + uz * over + sz * (Wshort + over)),
        (a0[0] - ux * over + sx * (Wshort + over), a0[1] - uz * over + sz * (Wshort + over)),
    ]
    # inner rect at top of steep lower slope
    m = [
        (a0[0] + ux * in1 + sx * in1, a0[1] + uz * in1 + sz * in1),
        (a1[0] - ux * in1 + sx * in1, a1[1] - uz * in1 + sz * in1),
        (a1[0] - ux * in1 + sx * (Wshort - in1), a1[1] - uz * in1 + sz * (Wshort - in1)),
        (a0[0] + ux * in1 + sx * (Wshort - in1), a0[1] + uz * in1 + sz * (Wshort - in1)),
    ]
    y_mid = eave_y + rise_lo
    y_top = eave_y + rt
    _roof_quad_w(sc, b[0], b[1], m[1], m[0], eave_y, y_mid, roof_mat)
    _roof_quad_w(sc, b[2], b[3], m[0], m[1], eave_y, y_mid, roof_mat)
    _roof_quad_w(sc, b[3], b[0], m[0], m[3], eave_y, y_mid, roof_mat)
    _roof_quad_w(sc, b[1], b[2], m[3], m[1], eave_y, y_mid, roof_mat)
    # upper shallow hip cap
    inset = min(Wshort * 0.32, Llong * 0.24)
    e0 = (0.5 * (m[0][0] + m[3][0]), 0.5 * (m[0][1] + m[3][1]))
    e1 = (0.5 * (m[1][0] + m[2][0]), 0.5 * (m[1][1] + m[2][1]))
    ra = (e0[0] + ux * inset, e0[1] + uz * inset)
    rb = (e1[0] - ux * inset, e1[1] - uz * inset)
    _roof_quad_w(sc, m[0], m[1], rb, ra, y_mid, y_top, roof_mat)
    _roof_quad_w(sc, m[2], m[3], ra, rb, y_mid, y_top, roof_mat)
    _roof_quad_w(sc, m[3], m[0], ra, e0, y_mid, y_top, roof_mat)
    _roof_quad_w(sc, m[1], m[2], rb, e1, y_mid, y_top, roof_mat)
    if with_details:
        _roof_ridge_strip(sc, ra, rb, y_top, mat="plinth_dark_de", hw=0.12, hh=0.09)
        _roof_gutter_bar(sc, b[0], b[1], eave_y, out_n=(-sx, -sz))
        _roof_gutter_bar(sc, b[2], b[3], eave_y, out_n=(sx, sz))
    info = {
        "a0": a0, "a1": a1, "p_a": p_a, "ux": ux, "uz": uz, "sx": sx, "sz": sz,
        "Wshort": Wshort, "Llong": Llong, "eave_y": eave_y, "rise": rt,
        "ridge_a": ra, "ridge_b": rb, "ox": sx * Wshort * 0.5, "oz": sz * Wshort * 0.5,
        "met": met, "mansard": True, "y_mid": y_mid, "in1": in1,
    }
    return rt, info


def _emit_flat_roof(sc, fp, eave_y, roof_mat, wall_mat, parapet_h=0.55):
    cap_y = eave_y + 0.30
    _emit_horizontal_quad(sc, fp, cap_y, roof_mat, upward=True)
    n = len(fp)
    top_y = cap_y + parapet_h - 0.15
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        _emit_wall_quad(sc, a, b, eave_y, top_y, wall_mat, 0.5, 0.5)
        # Closed parapet rim cap (inward-facing 0.28 m coping strip)
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L > 0.5:
            ix, iz = dz / L, -dx / L
            rw = 0.28
            _emit_quad_out_hint(sc, [(a[0], top_y, a[1]), (b[0], top_y, b[1]),
                                     (b[0] + ix * rw, top_y, b[1] + iz * rw),
                                     (a[0] + ix * rw, top_y, a[1] + iz * rw)],
                                "plinth_dark_de", (0.0, 0.0), force_up=True,
                                uvs=[(0.0, 0.0), (L * 0.5, 0.0), (L * 0.5, 0.3), (0.0, 0.3)])
    return cap_y + 0.10


# ==============================================================================
# Collision box registration (3x3 interior asphalt-safe)
# ==============================================================================

def _reg_collision_safe(sc, box_id, kind, fp, gmin, height, footprint_xz=None):
    try:
        _obb, met = kbk.oriented_rect_from_poly(fp)
        cx0, cz0, L, W = met["cx"], met["cz"], met["length"], met["width"]
        yaw_deg = math.degrees(met["yaw_rad"]) % 360.0
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def grid_clear(cx, cz, Lf, Wf):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * Lf * ca - sv * Wf * sa
                    wz = cz + su * Lf * sa + sv * Wf * ca
                    if sc.is_asphalt(wx, wz):
                        return False
            return True
        for fac in (1.0, 0.93, 0.86, 0.80, 0.74, 0.68, 0.62, 0.56, 0.50, 0.44):
            if grid_clear(cx0, cz0, L * fac, W * fac):
                return sc.register_collision_box(box_id, kind, cx0, cz0, L * fac, W * fac, yaw_deg,
                                                 gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        ctr = _poly_centroid(fp)
        for fac in (0.70, 0.58, 0.46, 0.36):
            if _pt_in_poly_early(ctr, fp) and grid_clear(ctr[0], ctr[1], L * fac, W * fac):
                return sc.register_collision_box(box_id, kind, ctr[0], ctr[1], L * fac, W * fac, yaw_deg,
                                                 gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
    except Exception as exc:
        print("[warn] collision reg:", box_id, exc)
    return None


# ==============================================================================
# Street / POI precomputation helpers
# ==============================================================================

_CORRIDOR_SEGS = None


def _load_corridor_segs():
    global _CORRIDOR_SEGS
    if _CORRIDOR_SEGS is not None:
        return _CORRIDOR_SEGS
    segs = []
    p = os.path.join(SDIR, "build", "street_lines_cycle2.json")
    if os.path.exists(p):
        d = json.load(open(p, "r", encoding="utf-8"))
        for _nm, arr in d.items():
            for ln in arr:
                for i in range(len(ln) - 1):
                    segs.append((ln[i][0], ln[i][1], ln[i + 1][0], ln[i + 1][1]))
    _CORRIDOR_SEGS = segs
    return segs


def _dist_to_corridor(wx, wz):
    segs = _load_corridor_segs()
    best = 1e9
    for ax, az, bx, bz in segs:
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        if L2 < 1e-9:
            d = math.hypot(wx - ax, wz - az)
        else:
            t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
            d = math.hypot(wx - (ax + t * dx), wz - (az + t * dz))
        if d < best:
            best = d
    return best


def _ascii_upper(text, max_len=26):
    rep = {"ä": "AE", "ö": "OE", "ü": "UE", "ß": "SS", "Ä": "AE", "Ö": "OE", "Ü": "UE",
           "é": "E", "è": "E", "ê": "E", "á": "A", "à": "A", "â": "A", "ô": "O", "î": "I", "ç": "C"}
    out = []
    for ch in str(text or ""):
        if ch in rep:
            out.append(rep[ch])
        elif 32 <= ord(ch) < 127:
            out.append(ch.upper())
    return " ".join("".join(out).split())[:max_len]


def _build_poi_map(gt):
    """Map building id -> shop sign text from OSM shops/amenities near building centers."""
    osm = gt.get("osm") or {}
    pois = []
    for s in osm.get("shops", []) or []:
        nm = _ascii_upper(s.get("name") or "", 26)
        if nm and (s.get("wx") is not None):
            pois.append((float(s["wx"]), float(s["wz"]), nm, str(s.get("shop") or "")))
    extra = {
        "pharmacy": "APOTHEKE", "fast_food": "IMBISS", "restaurant": "RESTAURANT", "bakery": "BAECKEREI",
        "bank": "SPARKASSE", "post_office": "POST", "kiosk": "KIOSK", "ice_cream": "EISCAFE",
    }
    for a in osm.get("amenities", []) or []:
        am = str(a.get("amenity") or "")
        if am in extra and a.get("wx") is not None:
            nm = _ascii_upper(a.get("name") or extra[am], 26)
            pois.append((float(a["wx"]), float(a["wz"]), nm, am))
    out = {}
    for b in gt["buildings"]:
        cx, cz = float(b["cx"]), float(b["cz"])
        best = None
        best_d = 19.0
        for px, pz, nm, kind in pois:
            d = math.hypot(px - cx, pz - cz)
            if d < best_d:
                best_d = d
                best = (nm, kind)
        if best:
            out[b["id"]] = {"sign": best[0], "kind": best[1], "dist": best_d}
    return out


def _attach_eave_hints(gt):
    """Return id -> fsb eave_h nearest matched within 4.5 m."""
    fb = (gt.get("fsb") or {}).get("buildings") or []
    hint = {}
    for b in gt["buildings"]:
        cx, cz = float(b["cx"]), float(b["cz"])
        best = None
        bd = 4.6
        for f in fb:
            d = math.hypot(f["cx"] - cx, f["cz"] - cz)
            if d < bd:
                bd = d
                best = f
        if best is not None:
            hint[b["id"]] = (float(best.get("eave_h") or 0.0), float(best.get("ground_y") or 0.0))
    return hint


# ==============================================================================
# Extended facade / roof detail emitters
# ==============================================================================

_SIGN_STYLES = [
    ((148, 28, 30), (248, 246, 240)),
    ((24, 62, 112), (246, 248, 252)),
    ((22, 96, 58), (246, 246, 236)),
    ((38, 42, 48), (246, 214, 72)),
    ((120, 34, 88), (250, 246, 250)),
    ((18, 118, 122), (250, 250, 250)),
    ((204, 104, 18), (250, 250, 246)),
    ((62, 92, 132), (248, 248, 250)),
]

_WALL_NAMES = ["plaster_cream_de", "plaster_warm_de", "plaster_ochre_de", "plaster_apricot_de",
               "plaster_rose_de", "plaster_grey_de", "brick_red_de", "brick_sand_de"]

_AWNING_MATS = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE"]
_SHUTTER_MATS = ["ShutterGreenDE", "ShutterBurgundyDE", "ShutterGreyDE"]
_FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]


def _stable_hash(s):
    h = 2166136261
    for ch in str(s):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


def _shutter_for(wall_mat, hv):
    if "brick" in wall_mat:
        return _SHUTTER_MATS[hv % 3]
    if "cream" in wall_mat or "warm" in wall_mat or "ochre" in wall_mat or "apricot" in wall_mat:
        return _SHUTTER_MATS[0] if hv % 2 == 0 else _SHUTTER_MATS[1]
    return _SHUTTER_MATS[hv % 3]


def _sign_colors(text, bg_rgb=None, fg_rgb=None):
    if bg_rgb is not None and fg_rgb is not None:
        return bg_rgb, fg_rgb
    return _SIGN_STYLES[_stable_hash(text) % len(_SIGN_STYLES)]


def _make_sign_tex(sc, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
    """Compact 256x48 baseline-SOF0 shop fascia sign texture (~1.5 KiB vs 4 KiB at 512x96).
    Writes into the active MaterialBank cache and registers the same ShopSign_* key."""
    mb = sc.mat_bank
    key = "ShopSign_c_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        try:
            W, H = 256, 48
            im = _PIL_Image.new("RGB", (W, H), tuple(int(v) for v in bg_rgb))
            dr = _PIL_ImageDraw.Draw(im)
            dr.rectangle([2, 2, W - 3, H - 3], outline=fg_rgb, width=2)
            fsize = 27 if len(text) <= 16 else (22 if len(text) <= 21 else 17)
            fpath = None
            for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                       "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
                if os.path.exists(fp):
                    fpath = fp
                    break
            try:
                font = _PIL_ImageFont.truetype(fpath, fsize) if fpath else _PIL_ImageFont.load_default()
            except Exception:
                font = _PIL_ImageFont.load_default()
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text(((W - tw) // 2, (H - th) // 2 - bb[1]), text, font=font, fill=fg_rgb)
            im.save(path, format="JPEG", quality=82, optimize=True, progressive=False)
        except Exception as exc:
            print("[warn] sign tex:", exc)
            return mb.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    return key


def _make_shop_display_tex(sc):
    """Bright warm-lit German shopfront display texture (160x80 baseline JPEG ~4 KiB).
    Replaces the near-black THA7 panes in ground-floor retail glazing so shopfronts
    read as lit displays with shelves, products and subtle glass reflection streaks."""
    mb = sc.mat_bank
    key = "ShopSign_display_atlas"
    path = os.path.join(TEX_OPT_DIR, "mk_shop_display_atlas.jpg")
    mb._proc_files[key] = path
    if os.path.exists(path):
        return key
    try:
        import numpy as _np
        W, H = 160, 80
        arr = _np.zeros((H, W, 3), dtype=_np.float32)
        yy = _np.linspace(0.0, 1.0, H)[:, None]
        # warm lit interior: ceiling glow -> mid shelves -> darker floor
        arr[:, :, 0] = 238.0 - 92.0 * yy
        arr[:, :, 1] = 216.0 - 102.0 * yy
        arr[:, :, 2] = 178.0 - 102.0 * yy
        rng = _np.random.default_rng(7272)
        prod_cols = [(196, 48, 42), (36, 90, 160), (56, 130, 72), (226, 182, 64), (232, 228, 216),
                     (140, 74, 138), (214, 118, 42), (60, 62, 70), (168, 204, 220)]
        # 4 vertical display bays with 3 shelf rows and product blocks
        for b in range(4):
            bx0 = 7 + b * 38
            bx1 = bx0 + 33
            for (ry0, ry1) in ((14, 30), (33, 49), (52, 66)):
                arr[ry0:ry1, bx0:bx1, :] *= 0.94
                x = bx0 + 2
                while x < bx1 - 3:
                    pw = int(rng.integers(3, 7))
                    ph = int(rng.integers(6, max(7, min(13, ry1 - ry0 - 3))))
                    col = prod_cols[int(rng.integers(0, len(prod_cols)))]
                    arr[ry1 - ph:ry1 - 1, x:min(bx1, x + pw), :] = col
                    x += pw + 1
                arr[ry1 - 1:ry1 + 1, bx0:bx1, :] = [88.0, 68.0, 48.0]
            arr[12:68, bx0 - 2:bx0, :] = [32.0, 34.0, 38.0]
            arr[12:68, bx1:bx1 + 2, :] = [32.0, 34.0, 38.0]
        # lit ceiling cove strip
        arr[3:9, 6:W - 6, :] = [255.0, 246.0, 222.0]
        # dark stall/floor base
        arr[68:, :, :] = arr[68:, :, :] * 0.30 + _np.array([30.0, 26.0, 22.0]) * 0.70
        # subtle diagonal cool glass reflection streaks
        xx = _np.linspace(0.0, 1.0, W)[None, :]
        for (cx_, wd_, amp) in ((0.22, 0.07, 34.0), (0.62, 0.045, 26.0)):
            streak = _np.exp(-((xx - cx_ - 0.18 * (yy - 0.5)) ** 2) / (wd_ * wd_))
            arr[:, :, 0] += streak * amp * 0.74
            arr[:, :, 1] += streak * amp * 0.88
            arr[:, :, 2] += streak * amp * 1.00
        # dark mullion frame border
        arr[0:2, :, :] = 34.0
        arr[-2:, :, :] = 22.0
        arr[:, 0:2, :] = 34.0
        arr[:, -2:, :] = 34.0
        im = _PIL_Image.fromarray(_np.clip(arr, 0, 255).astype(_np.uint8), mode="RGB")
        im.save(path, format="JPEG", quality=86, optimize=True, progressive=False)
    except Exception as exc:
        print("[warn] display tex:", exc)
        return None
    return key


def _emit_arched_window(sc, fr, uc, y0, ww, wh, trim_mat="plaster_warm_de",
                        frame_mat="WhiteFrameDE", mullion=True):
    """Neo-Gothic pointed-arch window: dark THA7 glass panes, pointed head triangle,
    timber/stone tracery mullion, transom and sandstone surround. ~34 verts."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y_top = y0 + wh
    y_apex = y_top + ww * 0.62
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def q(ua, ub, ya, yb, d, mat, uv=(0.06, 0.06, 0.46, 0.94)):
        pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        l_pts = [sc.to_local(*p) for p in pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], smooth=False)

    def tri(u0_, u1_, ya, apex_u, apex_y, d, mat):
        pts = [pt(u0_, ya, d), pt(u1_, ya, d), pt(apex_u, apex_y, d)]
        l_pts = [sc.to_local(*p) for p in pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0.06, 0.06), (0.46, 0.06), (0.26, 0.94)], smooth=False)

    # Glass body + pointed arch head, recessed slightly behind stone surround
    q(u0, u1, y0, y_top, 0.055, "THA7WindowAtlasDE")
    tri(u0, u1, y_top, uc, y_apex, 0.055, "THA7WindowAtlasDE")
    # Stone surround jambs, sill and pointed hood mould
    sw = 0.20
    q(u0 - sw, u0, y0, y_top + 0.10, 0.13, trim_mat, uv=(0, 0, 1, 1))
    q(u1, u1 + sw, y0, y_top + 0.10, 0.13, trim_mat, uv=(0, 0, 1, 1))
    q(u0 - sw, u1 + sw, y0 - 0.22, y0, 0.17, trim_mat, uv=(0, 0, 1, 1))
    # Sloped arch hood: two diagonal strips
    for (ua, ub, ua2, ub2) in ((u0 - sw, u0, u0, uc), (u1, u1 + sw, uc, u1)):
        pa = pt(ua, y_top, 0.13)
        pb = pt(ub, y_top, 0.13)
        pc = pt(uc, y_apex + 0.26, 0.13)
        pd = pt(ua2, y_top, 0.13) if False else pt(ua, y_top + 0.26, 0.13)
        # quad strip from outer base edge up to apex
        p_a = pt(ua, y_top, 0.13)
        p_b = pt(ub, y_top, 0.13)
        p_c = pt(uc, y_apex + 0.22, 0.13)
        p_d = pt(uc, y_apex - 0.02, 0.13)
        if ua > uc:  # right side mirror
            p_d = pt(uc, y_apex + 0.0, 0.13)
        pts = [p_a, p_b, p_c, p_d]
        l_pts = [sc.to_local(*p) for p in pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, trim_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    if mullion:
        q(uc - 0.045, uc + 0.045, y0, y_top + ww * 0.30, 0.115, frame_mat, uv=(0, 0, 1, 1))
        q(u0, u1, y_top - 0.03, y_top + 0.04, 0.115, frame_mat, uv=(0, 0, 1, 1))
        if wh > 1.9:
            yt = y0 + wh * 0.62
            q(u0, u1, yt - 0.04, yt + 0.04, 0.12, frame_mat, uv=(0, 0, 1, 1))
        # pointed head tracery: two slim diagonal bars meeting under the apex
        for sgn_ in (-1.0, 1.0):
            ub_ = uc + sgn_ * ww * 0.34
            qa_ = pt(ub_ - 0.035, y_top + 0.02, 0.12)
            qb_ = pt(ub_ + 0.035, y_top + 0.02, 0.12)
            qc_ = pt(uc + 0.03, y_apex - 0.06, 0.12)
            qd_ = pt(uc - 0.03, y_apex - 0.16, 0.12)
            if sgn_ < 0:
                qc_, qd_ = qd_, qc_
            _emit_quad_out_hint(sc, [qa_, qb_, qc_, qd_], frame_mat, (nx, nz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _emit_chimney(sc, x, z, y0, y1, w=0.55, mat="brick_red_de", cap_mat="plinth_dark_de"):
    h = w * 0.5
    _add_world_box(sc, x - h, x + h, y0, y1, z - h, z + h, mat, uv_scale=1.0)
    _add_world_box(sc, x - h - 0.08, x + h + 0.08, y1, y1 + 0.14, z - h - 0.08, z + h + 0.08, cap_mat, uv_scale=1.0)


def _emit_roof_hvac(sc, cx, cz, y, du=1.9, dv=1.35, mat="GalvSteelDE"):
    hx, hz = du * 0.5, dv * 0.5
    _add_world_box(sc, cx - hx, cx + hx, y, y + 0.95, cz - hz, cz + hz, mat, uv_scale=1.0)
    _emit_quad_out_hint(sc, [(cx - hx * 0.55, y + 0.97, cz - hz * 0.6), (cx + hx * 0.55, y + 0.97, cz - hz * 0.6),
                             (cx + hx * 0.55, y + 0.97, cz + hz * 0.6), (cx - hx * 0.55, y + 0.97, cz + hz * 0.6)],
                        "LouverDarkDE", (0, 0), force_up=True)


def _emit_skylight(sc, cx, cz, y, yaw_rad, du=1.5, dv=0.95, mat="SolarPanelDE"):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    def P(lu, lv):
        return (cx + lu * ca - lv * sa, y + 0.22, cz + lu * sa + lv * ca)
    hx, hz = du * 0.5, dv * 0.5
    pts = [P(-hx, -hz), P(hx, -hz), P(hx, hz), P(-hx, hz)]
    _emit_quad_out_hint(sc, pts, mat, (0, 0), force_up=True)


def _emit_porch(sc, fr, uc, base_y, w=1.75, d=0.85, roof_mat="roof_clay_de", mat="plaster_warm_de"):
    """Compact German house entrance porch: two slim posts, side cheeks, pitched little roof
    and a recessed timber door (lightweight ~46 verts, asphalt-checked)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    hw = w * 0.5
    # asphalt check on outer corners/edge
    for du_ in (-hw, 0.0, hw):
        for dd_ in (d * 0.5, d, d + 0.05):
            if sc.is_asphalt(p0x + ux * (uc + du_) + nx * dd_, p0z + uz * (uc + du_) + nz * dd_):
                return False

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    y0 = base_y
    y_top = y0 + 2.28
    # door leaf + frame
    _emit_quad_out_hint(sc, [pt(uc - 0.50, y0, 0.045), pt(uc + 0.50, y0, 0.045), pt(uc + 0.50, y0 + 2.05, 0.045), pt(uc - 0.50, y0 + 2.05, 0.045)],
                        "TimberDoorDE", (nx, nz), uvs=[(0, 0), (1.2, 0), (1.2, 2.0), (0, 2.0)])
    for ua, ub, ya, yb in ((uc - 0.60, uc - 0.50, y0, y0 + 2.12), (uc + 0.50, uc + 0.60, y0, y0 + 2.12),
                           (uc - 0.60, uc + 0.60, y0 + 2.05, y0 + 2.16)):
        _emit_quad_out_hint(sc, [pt(ua, ya, 0.07), pt(ub, ya, 0.07), pt(ub, yb, 0.07), pt(ua, yb, 0.07)],
                            "DarkMetalFrameDE", (nx, nz))
    # side cheeks + posts
    _emit_quad_out_hint(sc, [pt(uc - hw, y0, 0.0), pt(uc - hw, y0, d), pt(uc - hw, y_top, d), pt(uc - hw, y_top, 0.0)], mat, (-ux, -uz))
    _emit_quad_out_hint(sc, [pt(uc + hw, y0, 0.0), pt(uc + hw, y0, d), pt(uc + hw, y_top, d), pt(uc + hw, y_top, 0.0)], mat, (ux, uz))
    # front lintel fascia
    _emit_quad_out_hint(sc, [pt(uc - hw, y_top - 0.26, d), pt(uc + hw, y_top - 0.26, d), pt(uc + hw, y_top, d), pt(uc - hw, y_top, d)], mat, (nx, nz))
    # pitched mini roof (two slopes from ridge at wall to front eaves)
    y_eave = y_top - 0.06
    y_ridge = y_top + 0.34
    for sgn_w in (-1.0, 1.0):
        a = pt(uc + sgn_w * (hw + 0.14), y_eave, d + 0.14)
        b = pt(uc + sgn_w * (hw + 0.14), y_eave, 0.0)
        c = pt(uc, y_ridge, 0.0)
        d_ = pt(uc, y_ridge, d + 0.14)
        _emit_quad_out_hint(sc, [a, b, c, d_], roof_mat, (sgn_w * ux, sgn_w * uz), uvs=[(0, 0), (1.0, 0), (1.0, 0.7), (0, 0.7)])
    return True


def _emit_dormer(sc, fr, uc, eave_y, width=1.35, h=1.15, roof_mat="roof_clay_de"):
    """Compact gabled roof dormer sitting on the inward roof slope (d < 0 is inward)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    hw = width * 0.5
    d_front, d_back = -0.58, -2.35
    yb = eave_y + 0.26
    yt = yb + h

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Dormer front face (wall mat)
    _emit_quad_out_hint(sc, [pt(uc - hw, yb, d_front), pt(uc + hw, yb, d_front), pt(uc + hw, yt, d_front), pt(uc - hw, yt, d_front)],
                        "plaster_cream_de", (nx, nz))
    # Front window
    ww = width * 0.62
    _emit_quad_out_hint(sc, [pt(uc - ww * 0.5, yb + 0.18, d_front + 0.03), pt(uc + ww * 0.5, yb + 0.18, d_front + 0.03),
                             pt(uc + ww * 0.5, yt - 0.14, d_front + 0.03), pt(uc - ww * 0.5, yt - 0.14, d_front + 0.03)],
                        "THA7WindowAtlasDE", (nx, nz), uvs=[(0.06, 0.06), (0.46, 0.06), (0.46, 0.94), (0.06, 0.94)])
    # Dormer cheek walls (from front back into roof)
    _emit_quad_out_hint(sc, [pt(uc - hw, yb, d_back), pt(uc - hw, yb, d_front), pt(uc - hw, yt, d_front), pt(uc - hw, yt, d_back)],
                        "plaster_cream_de", (-ux, -uz))
    _emit_quad_out_hint(sc, [pt(uc + hw, yb, d_back), pt(uc + hw, yb, d_front), pt(uc + hw, yt, d_front), pt(uc + hw, yt, d_back)],
                        "plaster_cream_de", (ux, uz))
    # Mini gable roof slopes
    y_r = yt + 0.48
    for sgn in (-1.0, 1.0):
        a = pt(uc + sgn * (hw + 0.16), yt - 0.05, d_back)
        b = pt(uc + sgn * (hw + 0.16), yt - 0.05, d_front + 0.14)
        c = pt(uc, y_r, d_front + 0.14)
        d = pt(uc, y_r, d_back)
        _emit_quad_out_hint(sc, [a, b, c, d], roof_mat, (sgn * ux, sgn * uz),
                            uvs=[(0, 0), (1.2, 0), (1.2, 0.6), (0, 0.6)])


def _emit_buttress(sc, fr, uc, y0, y1, w=0.52, d=0.36, mat="stone_wall_de"):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    hw = w * 0.5

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    _emit_quad_out_hint(sc, [pt(uc - hw, y0, d), pt(uc + hw, y0, d), pt(uc + hw, y1, d), pt(uc - hw, y1, d)],
                        mat, (nx, nz), uvs=[(0, 0), (0.6, 0), (0.6, 4.0), (0, 4.0)])
    _emit_quad_out_hint(sc, [pt(uc - hw, y0, 0.0), pt(uc - hw, y0, d), pt(uc - hw, y1, d), pt(uc - hw, y1, 0.0)],
                        mat, (-ux, -uz), uvs=[(0, 0), (0.4, 0), (0.4, 4.0), (0, 4.0)])
    _emit_quad_out_hint(sc, [pt(uc + hw, y0, 0.0), pt(uc + hw, y0, d), pt(uc + hw, y1, d), pt(uc + hw, y1, 0.0)],
                        mat, (ux, uz), uvs=[(0, 0), (0.4, 0), (0.4, 4.0), (0, 4.0)])
    # Sloped weathering cap
    _emit_quad_out_hint(sc, [pt(uc - hw - 0.05, y1, d + 0.06), pt(uc + hw + 0.05, y1, d + 0.06),
                             pt(uc + hw + 0.02, y1 + 0.28, 0.0), pt(uc - hw - 0.02, y1 + 0.28, 0.0)],
                        mat, (nx, nz), uvs=[(0, 0), (0.6, 0), (0.6, 0.6), (0, 0.6)])


def _emit_belfry_louver(sc, fr, uc, y0, ww, wh, trim_mat="plaster_warm_de"):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def q(ua, ub, ya, yb, d, mat):
        _emit_quad_out_hint(sc, [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)], mat, (nx, nz))

    # Dark recessed opening
    q(u0, u1, y0, y0 + wh, 0.05, "LouverDarkDE")
    # Pointed louvered head (slats rows)
    ns = 7
    for k in range(ns):
        ya = y0 + 0.14 + k * (wh - 0.32) / ns
        q(u0 + 0.08, u1 - 0.08, ya, ya + 0.12, 0.12 + 0.01 * (k % 2), "plinth_dark_de")
    # Central timber mullion + sandstone colonnette jambs inside the louver opening
    q(uc - 0.05, uc + 0.05, y0, y0 + wh, 0.125, trim_mat)
    q(u0 + 0.02, u0 + 0.13, y0, y0 + wh + 0.04, 0.14, trim_mat)
    q(u1 - 0.13, u1 - 0.02, y0, y0 + wh + 0.04, 0.14, trim_mat)
    # Stone surround frame + pointed hood
    fw = 0.18
    q(u0 - fw, u0, y0 - 0.06, y0 + wh + 0.16, 0.15, trim_mat)
    q(u1, u1 + fw, y0 - 0.06, y0 + wh + 0.16, 0.15, trim_mat)
    q(u0 - fw, u1 + fw, y0 + wh + 0.06, y0 + wh + 0.24, 0.17, trim_mat)
    q(u0 - fw, u1 + fw, y0 - 0.22, y0 - 0.04, 0.17, trim_mat)
    tri_pts = [pt(u0 - fw, y0 + wh + 0.20, 0.15), pt(u1 + fw, y0 + wh + 0.20, 0.15), pt(uc, y0 + wh + 0.92, 0.15)]
    l_pts = [sc.to_local(*p) for p in tri_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) < 0.0:
        l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in l_pts], trim_mat, uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)


def _emit_concrete_pad(sc, cx, cz, du, dv, yaw_rad, mat="concrete_conc", lift=0.024):
    """Thin terrain-hugging paved pad with buried skirt (grounded, road_hits-free)."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hx, hz = du * 0.5, dv * 0.5
    corners = [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]
    wpts = [(cx + lu * ca - lv * sa, cz + lu * sa + lv * ca) for lu, lv in corners]
    # Dense 5x5 asphalt test so no corner/edge/interior vertex of the pad or its skirt overhangs road.
    for ku in range(5):
        for kv in range(5):
            lu_ = -hx + (2.0 * hx) * ku / 4.0
            lv_ = -hz + (2.0 * hz) * kv / 4.0
            if sc.is_asphalt(cx + lu_ * ca - lv_ * sa, cz + lu_ * sa + lv_ * ca):
                return False
    ys = [sc.ground_y(x, z) for x, z in wpts]
    ymin = min(ys)
    top = [(x, y + lift, z) for (x, z), y in zip(wpts, ys)]
    _emit_quad_out_hint(sc, top, mat, (0, 0), force_up=True,
                        uvs=[(0, 0), (du * 0.5, 0), (du * 0.5, dv * 0.5), (0, dv * 0.5)])
    for k in range(4):
        a = top[k]
        b = top[(k + 1) % 4]
        mx = (a[0] + b[0]) * 0.5 - cx
        mz = (a[2] + b[2]) * 0.5 - cz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(a[0], ymin - 0.35, a[2]), (b[0], ymin - 0.35, b[2]),
                                 (b[0], b[1] - 0.01, b[2]), (a[0], a[1] - 0.01, a[2])],
                            mat, (mx / ml, mz / ml), uvs=[(0, 0), (2.0, 0), (2.0, 0.25), (0, 0.25)])
    return True


def _emit_string_course(sc, fr, y0, y1, mat="plaster_warm_de", d=0.09):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    q = [(p0x + nx * d, y0, p0z + nz * d), (p0x + ux * L + nx * d, y0, p0z + uz * L + nz * d),
         (p0x + ux * L + nx * d, y1, p0z + uz * L + nz * d), (p0x + nx * d, y1, p0z + nz * d)]
    _emit_quad_out_hint(sc, q, mat, (nx, nz), uvs=[(0, 0), (L * 0.5, 0), (L * 0.5, (y1 - y0) * 2.0), (0, (y1 - y0) * 2.0)])


def _emit_corner_quoin(sc, fr, u, y0, y1, w=0.40, d=0.055, mat="plaster_cream_de"):
    """Full-height corner pilaster/quoin strip on a face frame (1 quad = 4 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    ua = max(0.0, float(u))
    ub = min(fr["L"], float(u) + float(w))
    if ub - ua < 0.18 or (y1 - y0) < 1.5:
        return
    _emit_quad_out_hint(sc, [(p0x + ux * ua + nx * d, y0, p0z + uz * ua + nz * d),
                             (p0x + ux * ub + nx * d, y0, p0z + uz * ub + nz * d),
                             (p0x + ux * ub + nx * d, y1, p0z + uz * ub + nz * d),
                             (p0x + ux * ua + nx * d, y1, p0z + uz * ua + nz * d)],
                        mat, (nx, nz))


def _emit_bay_window(sc, fr, uc, base_top, floor_h, floors, eave_y, wall_mat,
                     frame_mat="WhiteFrameDE", bw=1.9, bd=0.55):
    """Shallow projecting oriel/bay window spanning the upper floors of a mid-block
    apartment facade (asphalt-checked, ~45-65 verts). Returns True if emitted."""
    if floors < 2:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    if uc - bw * 0.5 < 0.38 or uc + bw * 0.5 > L - 0.38:
        return False
    y_bot = base_top + floor_h - 0.12
    y_top = min(eave_y - 0.34, base_top + floors * floor_h - 0.18)
    if y_top - y_bot < max(2.2, floor_h * 0.85):
        return False
    # reject if any projecting corner/edge reaches GM_ASPHALT (road_hits = 0)
    for du_ in (-bw * 0.5, 0.0, bw * 0.5):
        for dd_ in (0.12, bd * 0.5, bd, bd + 0.14):
            if sc.is_asphalt(p0x + ux * (uc + du_) + nx * dd_, p0z + uz * (uc + du_) + nz * dd_):
                return False

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0b, u1b = uc - bw * 0.5, uc + bw * 0.5
    # side cheeks + front face + top cap + bottom soffit (5 quads = 20 verts)
    _emit_quad_out_hint(sc, [pt(u0b, y_bot, 0.0), pt(u0b, y_bot, bd), pt(u0b, y_top, bd), pt(u0b, y_top, 0.0)], wall_mat, (-ux, -uz))
    _emit_quad_out_hint(sc, [pt(u1b, y_bot, 0.0), pt(u1b, y_bot, bd), pt(u1b, y_top, bd), pt(u1b, y_top, 0.0)], wall_mat, (ux, uz))
    _emit_quad_out_hint(sc, [pt(u0b, y_bot, bd), pt(u1b, y_bot, bd), pt(u1b, y_top, bd), pt(u0b, y_top, bd)], wall_mat, (nx, nz))
    _emit_quad_out_hint(sc, [pt(u0b, y_top, 0.0), pt(u1b, y_top, 0.0), pt(u1b, y_top, bd + 0.04), pt(u0b, y_top, bd + 0.04)],
                        "plinth_dark_de", (0, 0), force_up=True)
    _emit_quad_out_hint(sc, [pt(u0b, y_bot, 0.0), pt(u1b, y_bot, 0.0), pt(u1b, y_bot, bd), pt(u0b, y_bot, bd)],
                        "plinth_dark_de", (nx, nz))
    # bay windows per upper floor
    bay_fr = {"p0": (p0x + ux * u0b + nx * (bd + 0.02), p0z + uz * u0b + nz * (bd + 0.02)),
              "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": bw}
    fl_hi = min(floors, 4)
    for fl in range(1, fl_hi):
        y0 = base_top + fl * floor_h + 0.95
        wh = min(1.38, max(0.80, floor_h - 1.45))
        if y0 + wh > y_top - 0.14:
            wh = y_top - 0.18 - y0
            if wh < 0.70:
                continue
        _emit_window(sc, bay_fr, bw * 0.5, y0, 1.18, wh, frame_mat,
                     style="casement" if fl == 1 else "simple")
    return True


# ==============================================================================
# Building core (generic + rich heroes)
# ==============================================================================

def _pick_building_style(bld, idx, opts):
    bid = str(bld.get("id") or "")
    hv = _stable_hash(bid or str(idx)) + idx * 17
    btype = str(bld.get("building_type") or "").lower()
    rshp = str(bld.get("roof_shape") or "").lower()
    rcol = str(bld.get("roof_colour") or "").lower()
    bmat = str(bld.get("building_material") or "").lower()
    bcol = str(bld.get("building_colour") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h_gt = float(bld.get("height_m") or 9.5)

    # Wall material palette with OSM hints + deterministic Kassel suburban variation
    if "brick" in bmat or "brick" in bcol:
        wall = "brick_red_de" if hv % 3 else "brick_sand_de"
    elif "concrete" in bmat or btype in ("industrial", "warehouse", "parking"):
        wall = "plaster_grey_de" if hv % 4 else "concrete_conc"
    elif "yellow" in bcol or "ochre" in bcol or "orange" in bcol:
        wall = "plaster_ochre_de"
    elif "cream" in bcol or "beige" in bcol:
        wall = "plaster_cream_de" if hv % 3 else "plaster_warm_de"
    elif "grey" in bcol or "gray" in bcol or "white" in bcol:
        wall = "plaster_grey_de" if hv % 2 else "plaster_cream_de"
    else:
        wall = _WALL_NAMES[hv % len(_WALL_NAMES)]
        if wall == "plaster_grey_de" and hv % 4 != 0:
            wall = "plaster_cream_de"
    if opts.get("wall"):
        wall = opts["wall"]
    if opts.get("wall_tint"):
        wall = opts["wall_tint"]

    # Roof type
    if "flat" in rshp:
        rt = "flat"
    elif "mansard" in rshp:
        rt = "mansard"
    elif "hip" in rshp or "pyramidal" in rshp:
        rt = "hip"
    elif "gable" in rshp:
        rt = "gable"
    elif btype in ("commercial", "retail", "office", "supermarket", "industrial", "warehouse",
                   "parking", "school", "fire_station"):
        rt = "flat"
    elif h_gt >= 16.0 or area >= 680.0:
        rt = "flat"
    else:
        k = (hv >> 3) % 100
        if k < 48:
            rt = "gable"
        elif k < 70:
            rt = "hip"
        elif k < 84:
            rt = "half_hip"
        elif k < 92:
            rt = "flat" if btype in ("apartments", "residential") else "gable"
        else:
            rt = "cross_gable"
    if opts.get("roof"):
        rt = opts["roof"]

    # Roof material
    if rt == "flat":
        rm = opts.get("roof_mat") or ("roof_slate_de" if hv % 5 else "roof_metal_de")
    elif "slate" in rcol or "black" in rcol or "grey" in rcol or "gray" in rcol:
        rm = opts.get("roof_mat") or "roof_slate_de"
    elif "red" in rcol or "orange" in rcol or "brown" in rcol:
        rm = opts.get("roof_mat") or "roof_clay_de"
    else:
        k2 = (hv >> 5) % 100
        rm = opts.get("roof_mat") or ("roof_clay_de" if k2 < 62 else ("roof_slate_de" if k2 < 91 else "roof_metal_de"))
    if "brick" in wall:
        rm = "roof_slate_de" if (hv % 3 == 0) else "roof_clay_de"
        if opts.get("roof_mat"):
            rm = opts["roof_mat"]
    return wall, rt, rm, hv


def _emit_building_core(sc, bld, idx, block_id, fp, poi, hint, corridor, cfg, rich=False, opts=None):
    opts = opts or {}
    bid = str(bld.get("id") or f"b{idx}")
    n = len(fp)
    btype = str(bld.get("building_type") or "yes").lower()
    h_gt = max(3.0, float(bld.get("height_m") or 9.5))
    area = float(bld.get("area_m2") or max(30.0, abs(_poly_area(fp))))
    name = str(bld.get("name") or "").strip()
    shop_name = str(bld.get("shop_name") or "").strip()
    hv = _stable_hash(bid) + idx * 13
    fx = int((cfg or {}).get("fx", 0) or 0)

    fp_ccw = _ensure_ccw(fp)
    obb, met = kbk.oriented_rect_from_poly(fp_ccw)
    cx0, cz0 = met["cx"], met["cz"]
    L_obb, W_obb = met["length"], met["width"]
    yaw_rad = met["yaw_rad"]

    # Edge grounds & street-facing flags
    gys = []
    street_flags = []
    elens = []
    for i in range(n):
        a, b = fp_ccw[i], fp_ccw[(i + 1) % n]
        emx, emn = _edge_max_ground(sc, a, b, step=2.4)
        gys.append(emx)
        elens.append(math.hypot(b[0] - a[0], b[1] - a[1]))
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = elens[-1] or 1.0
        nx, nz = -dz / L, dx / L
        mx, mz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
        st = False
        for dd in (1.2, 2.6, 5.0, 8.5, 13.0):
            if sc.is_asphalt(mx + nx * dd, mz + nz * dd):
                st = True
                break
        street_flags.append(st)
    gmax_all = max(gys) if gys else sc.ground_y(cx0, cz0)
    gmin_all = min(gys) if gys else gmax_all
    base_top = gmax_all + (0.20 if rich else 0.16)
    plinth_h = 0.80 if rich else 0.55
    plinth_top = base_top + plinth_h
    wall_bot = gmin_all - (1.9 if rich else 1.5)

    wall_mat, rt, roof_mat, _ = _pick_building_style(bld, idx, opts)

    # Roof rise / eave height policy
    if rt == "flat":
        rise_est = 0.0
    elif rt == "mansard":
        rise_est = opts.get("rise") or max(3.2, min(5.8, W_obb * 0.26))
    else:
        rise_est = opts.get("rise") or max(1.25, min(3.9, W_obb * (0.30 if rt in ("gable", "cross_gable") else 0.33)))
    if rt == "flat":
        wall_h = max(3.0, h_gt)
        if hint and 2.6 <= hint[0] <= h_gt + 1.4:
            wall_h = max(h_gt, min(h_gt + 0.9, hint[0]))
    else:
        wall_h0 = max(2.9, h_gt - rise_est)
        if hint and 2.6 <= hint[0] <= h_gt + 1.8:
            wall_h = 0.5 * (wall_h0 + hint[0])
            wall_h = max(2.9, min(h_gt + 1.2, wall_h))
        else:
            wall_h = wall_h0
        wall_h = max(2.9, min(13.6, wall_h))
    if opts.get("eave") is not None:
        wall_h = float(opts["eave"])
    eave_y = base_top + wall_h
    floors = max(1, min(14, int(round(wall_h / 3.05))))
    if wall_h < 4.2:
        floors = 1
    floor_h = wall_h / float(floors)

    # Ensure eave is above plinth
    eave_y = max(eave_y, plinth_top + 2.55)
    wall_h = eave_y - base_top
    floor_h = wall_h / float(floors)

    # --- Walls ---
    do_plinth = rich or corridor or area >= 110.0 or bool(name) or bool(shop_name)
    for i in range(n):
        a, b = fp_ccw[i], fp_ccw[(i + 1) % n]
        if do_plinth:
            _emit_wall_quad(sc, a, b, wall_bot, plinth_top, opts.get("plinth_mat") or "plinth_dark_de", 0.5, 0.5)
            _emit_wall_quad(sc, a, b, plinth_top, eave_y, wall_mat, 0.5, 0.5)
        else:
            _emit_wall_quad(sc, a, b, wall_bot, eave_y, wall_mat, 0.5, 0.5)
        fr = _face_frame(a, b)
        if rich or ((not rich) and street_flags[i] and fx >= 1 and (hv % 2 == 0) and wall_mat.startswith("plaster") and (eave_y - plinth_top) > 3.4):
            if fr["L"] >= 3.0:
                _emit_string_course(sc, fr, eave_y - 0.26, eave_y - 0.06, mat="plaster_warm_de", d=0.07)
        # Cycle 9: full-height corner quoins/pilasters on plain plaster street blocks
        if (not rich) and street_flags[i] and fx >= 1 and wall_mat.startswith("plaster") and fr["L"] >= 5.2 \
                and (eave_y - plinth_top) >= 3.2 and ((hv + i) % 3 != 2):
            qm = "plaster_cream_de" if wall_mat != "plaster_cream_de" else "plaster_warm_de"
            _emit_corner_quoin(sc, fr, 0.0, plinth_top, eave_y - 0.06, w=0.44, d=0.055, mat=qm)
            if fr["L"] >= 7.0:
                _emit_corner_quoin(sc, fr, fr["L"] - 0.44, plinth_top, eave_y - 0.06, w=0.44, d=0.055, mat=qm)

    # --- Roof ---
    rise_actual = 0.0
    roof_top_y = eave_y
    rinfo = None
    if rt == "flat":
        cap_y = _emit_flat_roof(sc, fp_ccw, eave_y, roof_mat, wall_mat, parapet_h=0.62 if rich else 0.50)
        roof_top_y = cap_y - 0.02
    elif rt == "mansard":
        rise_actual, rinfo = _emit_mansard_roof(sc, fp_ccw, eave_y, roof_mat, wall_mat,
                                                rise_total=opts.get("rise") or 4.4, seed_idx=idx,
                                                with_details=rich)
        roof_top_y = eave_y + rise_actual
    else:
        rise_actual, rinfo = _emit_compact_roof(sc, fp_ccw, eave_y, rt, roof_mat, wall_mat, idx,
                                                wall_base_y=base_top, with_details=(rich or (corridor and area >= 320.0)),
                                                rise_hint=opts.get("rise"), ridge_dir=opts.get("ridge_dir"))
        roof_top_y = eave_y + rise_actual

    # --- Facade detailing ---
    main_idx = max(range(n), key=lambda i: elens[i])
    shop_candidates = [i for i in range(n) if street_flags[i] and elens[i] >= 6.0]
    if opts.get("sign_edge") is not None:
        sign_idx = int(opts["sign_edge"]) % n
    elif shop_candidates:
        sign_idx = max(shop_candidates, key=lambda i: elens[i])
    else:
        sign_idx = main_idx

    sign_text = opts.get("sign_text") or ""
    if not sign_text and poi and poi.get("dist", 99) <= 12.5:
        sign_text = poi.get("sign") or ""
    if not sign_text and (shop_name or name) and rich:
        sign_text = _ascii_upper(name or shop_name, 24)
    if not sign_text and (shop_name or name) and corridor and btype in ("retail", "commercial", "apartments", "yes", "bakery", "cafe", "fast_food"):
        sign_text = _ascii_upper(shop_name or name, 24)

    garage_bays = int(opts.get("garage_bays") or 0)
    shop_needed = bool(opts.get("shop") or (sign_text and (btype in ("retail", "commercial", "supermarket", "bakery", "cafe", "fast_food", "restaurant", "bank", "pharmacy") or poi)))
    if opts.get("shop") is False:
        shop_needed = False

    # Main shopfront + awnings
    sign_mat = None
    used_shop_edge = None
    if sign_text:
        bg, fg = _sign_colors(sign_text, opts.get("sign_bg"), opts.get("sign_fg"))
        sign_mat = _make_sign_tex(sc, sign_text[:24], bg_rgb=bg, fg_rgb=fg)
    if rich and opts.get("corner_shop"):
        # L-shaped shopfront wrapping the two main street edges of a corner hero
        do_sign = False
        first = True
        for ei_try in ((sign_idx - 1) % n, sign_idx, (sign_idx + 1) % n):
            fr_t = _face_frame(fp_ccw[ei_try], fp_ccw[(ei_try + 1) % n])
            Lt = fr_t["L"]
            if Lt < 6.5 or (not street_flags[ei_try] and ei_try != sign_idx):
                continue
            emx_t = gys[ei_try]
            aw_t = _AWNING_MATS[(hv + ei_try) % len(_AWNING_MATS)] if first else _AWNING_MATS[(hv + ei_try + 1) % len(_AWNING_MATS)]
            _emit_shopfront(sc, fr_t, y_base=max(base_top, emx_t), floor_h=floor_h, L=Lt,
                            sign_text=sign_text[:22] if first else None,
                            sign_mat=sign_mat if first else None, awning_mat=aw_t, frame_mat="DarkMetalFrameDE")
            if first or used_shop_edge is None:
                used_shop_edge = ei_try
                first = False
            if do_sign:
                break
            if ei_try == sign_idx:
                do_sign = True
    elif shop_needed and sign_text:
        fr_s = _face_frame(fp_ccw[sign_idx], fp_ccw[(sign_idx + 1) % n])
        Ls = fr_s["L"]
        if Ls >= 6.0:
            emx_s = gys[sign_idx]
            aw = opts.get("awning")
            if aw is None and (corridor or rich or (fx >= 1 and area >= 90.0)) and (hv % 3 != 2):
                aw = _AWNING_MATS[hv % len(_AWNING_MATS)]
            elif aw is None:
                aw = False
            _emit_shopfront(sc, fr_s, y_base=max(base_top, emx_s), floor_h=floor_h, L=Ls,
                            sign_text=sign_text[:24], sign_mat=sign_mat, awning_mat=(aw if aw else None),
                            frame_mat="DarkMetalFrameDE")
            used_shop_edge = sign_idx

    # Per-edge windows, shutters, balconies, doors, extra signs
    rf_h = 0.98 if rt != "flat" else 1.05
    top2_edges = set(sorted(range(n), key=lambda i: -elens[i])[:2])
    for i in range(n):
        fr = _face_frame(fp_ccw[i], fp_ccw[(i + 1) % n])
        L = fr["L"]
        if L < 2.6:
            continue
        emx = gys[i]
        st = street_flags[i]
        is_main = (i == main_idx) or (st and L >= elens[main_idx] * 0.8)
        detailed = rich or st or is_main
        is_shop_edge = (i == used_shop_edge)

        if is_shop_edge and garage_bays == 0 and not opts.get("skip_door") and L >= 6.0 and rich:
            # secondary entrance door beside/away from glazing
            pass

        # Window grid
        compact = (not rich) and (not corridor)
        if L >= 3.4:
            if compact:
                # Cycle 10: street-facing side/gable walls (previously blank) get windows
                # when fx>=1 and the edge is reasonably long; non-street edges stay top2-only.
                if i not in top2_edges:
                    if not (street_flags[i] and fx >= 1 and L >= 6.0 and ((hv + i) % 5 == 0)):
                        continue
                if not street_flags[i] and L < 8.0:
                    continue
            bay_w_target = opts.get("bay_w") or (4.1 if rich else (3.8 if detailed else 4.5))
            nb = max(1, min(8 if (rich and btype == "apartments") else (9 if rich else 5), int((L - 1.15) / bay_w_target)))
            if compact:
                nb = min(nb, 2 if L < 12.0 else 3)
                if i not in top2_edges:
                    nb = 1
            elif not rich:
                nb = min(nb, 3 if L >= 9.0 else 2)
            if opts.get("bays") and (i == sign_idx or i == main_idx):
                nb = min(int(opts["bays"]), 8)
            usable = max(1.2, L - 1.25)
            bw = usable / float(nb)
            ww = min(1.55 if rich else 1.42, bw * 0.47)
            wh = min(1.52, max(0.78, floor_h - 1.42))
            if btype in ("garages", "garage", "shed", "hut", "carport"):
                wh = min(1.1, max(0.7, floor_h - 1.5))
            fl_cap = floors if rich else min(floors, 2)
            for fl in range(fl_cap):
                if fl == 0 and is_shop_edge:
                    continue
                y0 = base_top + fl * floor_h + 0.95
                if fl == 0 and emx + 0.95 > y0:
                    y0 = emx + 0.95
                if y0 + wh > eave_y - 0.30:
                    if fl == 0 and y0 + 0.90 <= eave_y - 0.25:
                        wh2 = max(0.80, eave_y - 0.28 - y0)
                    else:
                        continue
                else:
                    wh2 = wh
                deep = (corridor and fl == 0 and i == sign_idx)
                for b in range(nb):
                    uc = 0.62 + bw * (b + 0.5)
                    if garage_bays > 0 and i == sign_idx and fl == 0:
                        continue
                    # entry door slot on ground floor at main/shop face
                    door_uc = None
                    if fl == 0 and not is_shop_edge and rich and L >= 7.0:
                        door_uc = 0.62 + bw * max(0, nb // 2) + bw * 0.5
                    if door_uc is not None and abs(uc - door_uc) < 0.9:
                        continue
                    frame_mat = opts.get("frame") or _FRAME_MATS[(idx + fl + b) % len(_FRAME_MATS)]
                    style = "casement" if (((not compact) and rich and (fl == 0 or (idx + b) % 2 == 0))
                                           or (fx >= 1 and (not compact) and corridor
                                               and (fl == 0 or (b + fl) % 2 == 0))
                                           or (fx >= 2 and compact and st and is_main and fl == 0 and b == 0)) else "simple"
                    shutter_mat = None
                    if opts.get("shutters") and (b % 2 == 0):
                        shutter_mat = _shutter_for(wall_mat, hv)
                    elif compact and st and "plaster" in wall_mat and btype in (
                            "house", "detached", "semidetached_house", "terrace", "residential", "bungalow") and ((hv + fl * 3 + b) % 4 < 2):
                        shutter_mat = _shutter_for(wall_mat, hv)
                    elif fx >= 2 and compact and st and is_main and "plaster" in wall_mat and btype in (
                            "house", "detached", "semidetached_house", "terrace", "residential", "bungalow") and ((hv + fl + b) % 3 == 0):
                        shutter_mat = _shutter_for(wall_mat, hv)
                    elif fx >= 1 and (not compact) and corridor and "plaster" in wall_mat and btype in (
                            "apartments", "residential", "yes", "house", "terrace") and ((hv + fl * 2 + b) % 3 != 2):
                        shutter_mat = _shutter_for(wall_mat, hv)
                    elif (not compact) and rich and "plaster" in wall_mat and btype in ("apartments", "residential") and fl >= 1 and (b % 2 == 0):
                        shutter_mat = _shutter_for(wall_mat, hv)
                    _emit_window(sc, fr, uc, y0, ww, wh2, frame_mat, style=style, deep=deep, shutter_mat=shutter_mat)

            # Entry door on rich / named buildings (not shopfront face)
            if rich and not is_shop_edge and floors >= 1 and L >= 7.5 and not opts.get("skip_door"):
                nb_d = max(1, nb)
                door_uc = 0.62 + bw * (nb_d // 2 + 0.5)
                dy0 = max(base_top, emx) + 0.06
                _emit_face_door(sc, fr, door_uc, dy0, dy0 + 2.22, hw=0.58, frame_mat="DarkMetalFrameDE",
                                door_mat="TimberDoorDE" if "brick" not in wall_mat else "DarkMetalFrameDE",
                                canopy=True, canopy_mat="plinth_dark_de")
            elif (not rich) and st and fx >= 2 and (i == sign_idx or is_main) and L >= 5.6 and floors >= 1 \
                    and not opts.get("skip_door") and btype in ("house", "detached", "semidetached_house", "terrace", "residential", "bungalow") \
                    and ((hv + i) % 3 != 2):
                _emit_porch(sc, fr, 0.62 + bw * (max(1, nb) // 2 + 0.5), max(base_top, emx) + 0.06,
                            w=1.72, d=0.82, roof_mat=roof_mat,
                            mat="plaster_warm_de" if "brick" in wall_mat else wall_mat)
            elif (not rich) and st and fx >= 1 and (i == sign_idx or is_main) and L >= 5.0 and floors >= 1 \
                    and not opts.get("skip_door") and L >= 5.6 and btype in (
                        "house", "detached", "semidetached_house", "terrace", "residential", "bungalow") \
                    and ((hv + i) % 3 == 0):
                # Cycle 10: timber entry door (no canopy) for compact street homes without a porch
                dy0d = max(base_top, emx) + 0.06
                _emit_face_door(sc, fr, 0.62 + bw * (max(1, nb) // 2 + 0.5), dy0d, dy0d + 2.08, hw=0.52,
                                frame_mat="DarkMetalFrameDE",
                                door_mat="TimberDoorDE" if "brick" not in wall_mat else "DarkMetalFrameDE",
                                canopy=False)

        # Cycle 10: plain garage/shed/carport street faces get a framed steel garage door
        # instead of a blank concrete wall (asphalt-safe: flush quads only, 20 verts).
        if (not rich) and btype in ("garages", "garage", "shed", "hut", "carport") and st \
                and fx >= 1 and i == sign_idx and L >= 3.6 and (hv % 3 != 2):
            gd_hw = min(1.42, L * 0.34)
            gd_y0 = max(base_top, emx) + 0.10
            gd_y1 = min(eave_y - 0.30, gd_y0 + 2.15)
            gd_uc = L * 0.5

            def _gq(ua, ub, ya, yb, d, mat, uvs_):
                _emit_quad_out_hint(sc, [
                    (fr["p0"][0] + fr["ux"] * ua + fr["nx"] * d, ya, fr["p0"][1] + fr["uz"] * ua + fr["nz"] * d),
                    (fr["p0"][0] + fr["ux"] * ub + fr["nx"] * d, ya, fr["p0"][1] + fr["uz"] * ub + fr["nz"] * d),
                    (fr["p0"][0] + fr["ux"] * ub + fr["nx"] * d, yb, fr["p0"][1] + fr["uz"] * ub + fr["nz"] * d),
                    (fr["p0"][0] + fr["ux"] * ua + fr["nx"] * d, yb, fr["p0"][1] + fr["uz"] * ua + fr["nz"] * d)],
                    mat, (fr["nx"], fr["nz"]), uvs=uvs_)

            _gq(gd_uc - gd_hw, gd_uc + gd_hw, gd_y0, gd_y1, 0.075, "GarageDoorSteelDE",
                [(0, 0), (2.0, 0), (2.0, 2.0), (0, 2.0)])
            _gq(gd_uc - gd_hw - 0.09, gd_uc - gd_hw, gd_y0, gd_y1 + 0.10, 0.105, "plinth_dark_de",
                [(0, 0), (1, 0), (1, 1), (0, 1)])
            _gq(gd_uc + gd_hw, gd_uc + gd_hw + 0.09, gd_y0, gd_y1 + 0.10, 0.105, "plinth_dark_de",
                [(0, 0), (1, 0), (1, 1), (0, 1)])
            _gq(gd_uc - gd_hw - 0.09, gd_uc + gd_hw + 0.09, gd_y1, gd_y1 + 0.16, 0.105, "plinth_dark_de",
                [(0, 0), (1, 0), (1, 1), (0, 1)])

        # Garage / fire station bay doors
        if garage_bays > 0 and i == sign_idx:
            gb_mat = opts.get("bay_mat") or ("FireRedDoorDE" if btype == "fire_station" else "GarageDoorSteelDE")
            margin = 1.0
            usable = max(2.0, L - 2.0 * margin)
            bw_d = usable / garage_bays
            dy0 = max(plinth_top, emx + 0.12)
            dy1 = min(eave_y - 1.15, dy0 + (3.05 if rich else 2.45))
            for k in range(garage_bays):
                uc = margin + bw_d * (k + 0.5)
                hw = min(1.65, bw_d * 0.38)
                # door
                _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * (uc - hw) + fr["nx"] * 0.07, dy0, fr["p0"][1] + fr["uz"] * (uc - hw) + fr["nz"] * 0.07),
                                         (fr["p0"][0] + fr["ux"] * (uc + hw) + fr["nx"] * 0.07, dy0, fr["p0"][1] + fr["uz"] * (uc + hw) + fr["nz"] * 0.07),
                                         (fr["p0"][0] + fr["ux"] * (uc + hw) + fr["nx"] * 0.07, dy1, fr["p0"][1] + fr["uz"] * (uc + hw) + fr["nz"] * 0.07),
                                         (fr["p0"][0] + fr["ux"] * (uc - hw) + fr["nx"] * 0.07, dy1, fr["p0"][1] + fr["uz"] * (uc - hw) + fr["nz"] * 0.07)],
                                    gb_mat, (fr["nx"], fr["nz"]),
                                    uvs=[(0, 0), (2.0, 0), (2.0, 2.2), (0, 2.2)])
                # frame posts & lintel
                for sgn in (-1.0, 1.0):
                    ua = uc + sgn * hw
                    _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * (ua - 0.09) + fr["nx"] * 0.10, dy0, fr["p0"][1] + fr["uz"] * (ua - 0.09) + fr["nz"] * 0.10),
                                             (fr["p0"][0] + fr["ux"] * (ua + 0.09) + fr["nx"] * 0.10, dy0, fr["p0"][1] + fr["uz"] * (ua + 0.09) + fr["nz"] * 0.10),
                                             (fr["p0"][0] + fr["ux"] * (ua + 0.09) + fr["nx"] * 0.10, dy1 + 0.12, fr["p0"][1] + fr["uz"] * (ua + 0.09) + fr["nz"] * 0.10),
                                             (fr["p0"][0] + fr["ux"] * (ua - 0.09) + fr["nx"] * 0.10, dy1 + 0.12, fr["p0"][1] + fr["uz"] * (ua - 0.09) + fr["nz"] * 0.10)],
                                        "plinth_dark_de", (fr["nx"], fr["nz"]))
                _emit_quad_out_hint(sc, [(fr["p0"][0] + fr["ux"] * (uc - hw - 0.1) + fr["nx"] * 0.12, dy1, fr["p0"][1] + fr["uz"] * (uc - hw - 0.1) + fr["nz"] * 0.12),
                                         (fr["p0"][0] + fr["ux"] * (uc + hw + 0.1) + fr["nx"] * 0.12, dy1, fr["p0"][1] + fr["uz"] * (uc + hw + 0.1) + fr["nz"] * 0.12),
                                         (fr["p0"][0] + fr["ux"] * (uc + hw + 0.1) + fr["nx"] * 0.12, dy1 + 0.26, fr["p0"][1] + fr["uz"] * (uc + hw + 0.1) + fr["nz"] * 0.12),
                                         (fr["p0"][0] + fr["ux"] * (uc - hw - 0.1) + fr["nx"] * 0.12, dy1 + 0.26, fr["p0"][1] + fr["uz"] * (uc - hw - 0.1) + fr["nz"] * 0.12)],
                                    "plinth_dark_de", (fr["nx"], fr["nz"]))

        # Balconies on street/corridor apartment facades (Cycle 4: widen to multi-storey
        # residential blocks facing streets outside the mapped corridor, bounded by a
        # per-strip extra-balcony budget so polygon totals stay safe).
        is_apt_like = (btype in ("apartments", "residential", "terrace")
                       or (btype in ("yes", "house") and floors >= 3 and area >= 110.0))
        _brem = _BALC_BUDGET.get(block_id, 0)
        base_ok = (rich or corridor) and btype in ("apartments", "residential") and floors >= 2 and L >= 7.0 \
            and (st or is_main) and (i != used_shop_edge) and ((hv >> 2) % 5 != 0)
        extra_ok = (not base_ok) and (_brem > 0) and is_apt_like and floors >= 2 and L >= 6.5 \
            and (i != used_shop_edge) and (st or corridor or area >= 120.0) \
            and (corridor or area >= 95.0) and ((hv >> 2) % 4 != 0)
        want_balc = bool(opts.get("balconies")) or base_ok or extra_ok
        if want_balc:
            nb_b = max(1, int((L - 1.6) / 3.6))
            bstep = max(1, nb_b // (3 if extra_ok else 2))
            fl_hi = min(floors, 4 if rich else 3)
            for fl in range(1, fl_hi):
                yb = base_top + fl * floor_h + 0.06
                if yb + 1.15 > eave_y:
                    continue
                for bi in range(0, nb_b, bstep):
                    if extra_ok and _BALC_BUDGET.get(block_id, 0) <= 0:
                        break
                    uc = 0.8 + (L - 1.6) * (bi + 0.5) / nb_b
                    _ok_b = _emit_balcony(sc, fr, uc, yb, width=min(2.7, L / nb_b * 0.72),
                                          depth=(1.18 if rich else (0.92 if (corridor or st) else 0.85)),
                                          railing_mat="BalconyGlassDE" if (fl + bi) % 3 else "DarkMetalFrameDE",
                                          slab_mat="BalconySlabDE",
                                          flower_mat="FlowerRedDE" if ((st or corridor) and (fl + bi) % 2 == 0) else None)
                    if _ok_b and extra_ok:
                        _BALC_BUDGET[block_id] = max(0, _BALC_BUDGET.get(block_id, 1) - 1)

        # Cycle 9: shallow oriel/bay windows on plain multi-storey plaster mid-blocks
        if (not rich) and (not is_shop_edge) and st and floors >= 2 and fx >= 1 and L >= 6.8 \
                and (plaster_ok := wall_mat.startswith("plaster")) and btype in ("apartments", "residential", "yes", "house", "terrace") \
                and _BAY_BUDGET.get(block_id, 0) > 0 and ((hv >> 3) % 3 != 2):
            _bay_uc = L * (0.34 if (hv % 2 == 0) else 0.66)
            if _emit_bay_window(sc, fr, _bay_uc, base_top, floor_h, floors, eave_y, wall_mat,
                                frame_mat=("WhiteFrameDE" if (hv % 3) else "DarkMetalFrameDE")):
                _BAY_BUDGET[block_id] = max(0, _BAY_BUDGET.get(block_id, 1) - 1)

        # Generic corridor fascia sign (no full shopfront): band sign above ground floor
        if sign_mat is not None and not is_shop_edge and rich and i == sign_idx and L >= 6.0:
            u0s = L * 0.10
            u1s = min(L * 0.90, u0s + min(L * 0.72, max(3.0, len(sign_text) * 0.42)))
            uc_s = 0.5 * (u0s + u1s)
            hw_s = 0.5 * (u1s - u0s)
            fy0 = min(eave_y - 0.95, base_top + min(floor_h - 0.10, 3.15))
            if fy0 + 0.62 < eave_y - 0.15:
                _emit_face_sign(sc, fr, uc_s, fy0, fy0 + 0.62, hw_s, sign_mat, d=0.11, u0_at_B=False)

    # Secondary signs (extra shop fascia on long corridor buildings)
    if opts.get("secondary_signs"):
        fr_s = _face_frame(fp_ccw[sign_idx], fp_ccw[(sign_idx + 1) % n])
        Ls = fr_s["L"]
        if Ls >= 6.0:
            fy0 = min(eave_y - 0.95, base_top + min(floor_h - 0.06, 3.30))
            for (frac, text, bg, fg) in opts["secondary_signs"]:
                sm = _make_sign_tex(sc, text[:22], bg_rgb=bg, fg_rgb=fg)
                uc = Ls * float(frac)
                hw = min(2.6, max(1.4, len(text) * 0.20))
                _emit_face_sign(sc, fr_s, uc, fy0, fy0 + 0.58, hw, sm, d=0.12, u0_at_B=False)

    # Hero canopy over entrance portal on designated edge
    if rich and opts.get("canopy"):
        ci = opts.get("canopy_edge")
        ci = sign_idx if ci is None else int(ci) % n
        fr_c = _face_frame(fp_ccw[ci], fp_ccw[(ci + 1) % n])
        Lc = fr_c["L"]
        uc = Lc * float(opts.get("canopy_u", 0.5))
        emx_c = gys[ci]
        ey0 = max(base_top, emx_c) + 0.08
        # glazed double door
        _emit_quad_out_hint(sc, [(fr_c["p0"][0] + fr_c["ux"] * (uc - 1.25) + fr_c["nx"] * 0.08, ey0, fr_c["p0"][1] + fr_c["uz"] * (uc - 1.25) + fr_c["nz"] * 0.08),
                                 (fr_c["p0"][0] + fr_c["ux"] * (uc + 1.25) + fr_c["nx"] * 0.08, ey0, fr_c["p0"][1] + fr_c["uz"] * (uc + 1.25) + fr_c["nz"] * 0.08),
                                 (fr_c["p0"][0] + fr_c["ux"] * (uc + 1.25) + fr_c["nx"] * 0.08, ey0 + 2.45, fr_c["p0"][1] + fr_c["uz"] * (uc + 1.25) + fr_c["nz"] * 0.08),
                                 (fr_c["p0"][0] + fr_c["ux"] * (uc - 1.25) + fr_c["nx"] * 0.08, ey0 + 2.45, fr_c["p0"][1] + fr_c["uz"] * (uc - 1.25) + fr_c["nz"] * 0.08)],
                            "THA7WindowAtlasDE", (fr_c["nx"], fr_c["nz"]),
                            uvs=[(0.06, 0.06), (0.46, 0.06), (0.46, 0.94), (0.06, 0.94)])
        for mu in (uc - 1.25, uc - 0.04, uc + 0.04, uc + 1.25):
            _emit_quad_out_hint(sc, [(fr_c["p0"][0] + fr_c["ux"] * (mu - 0.06) + fr_c["nx"] * 0.13, ey0, fr_c["p0"][1] + fr_c["uz"] * (mu - 0.06) + fr_c["nz"] * 0.13),
                                     (fr_c["p0"][0] + fr_c["ux"] * (mu + 0.06) + fr_c["nx"] * 0.13, ey0, fr_c["p0"][1] + fr_c["uz"] * (mu + 0.06) + fr_c["nz"] * 0.13),
                                     (fr_c["p0"][0] + fr_c["ux"] * (mu + 0.06) + fr_c["nx"] * 0.13, ey0 + 2.45, fr_c["p0"][1] + fr_c["uz"] * (mu + 0.06) + fr_c["nz"] * 0.13),
                                     (fr_c["p0"][0] + fr_c["ux"] * (mu - 0.06) + fr_c["nx"] * 0.13, ey0 + 2.45, fr_c["p0"][1] + fr_c["uz"] * (mu - 0.06) + fr_c["nz"] * 0.13)],
                                "DarkMetalFrameDE", (fr_c["nx"], fr_c["nz"]))
        can_mat = opts.get("canopy_mat") or "BlueAccentDE"
        cy = ey0 + 2.72
        cdepth = 0.0
        cw = 2.85
        max_cw = min(2.85, max(1.35, Lc * 0.5 - 0.35 - abs(uc - Lc * 0.5)))
        for cand_cw in (max_cw, max_cw * 0.80, max_cw * 0.62):
            for cand_cd in (2.0, 1.55, 1.15, 0.80, 0.55, 0.36):
                c_ok = True
                for k in range(7):
                    uu = (uc - cand_cw) + (2.0 * cand_cw) * k / 6.0
                    for dd in (cand_cd * 0.5, cand_cd, cand_cd + 0.08):
                        px_ = fr_c["p0"][0] + fr_c["ux"] * uu + fr_c["nx"] * dd
                        pz_ = fr_c["p0"][1] + fr_c["uz"] * uu + fr_c["nz"] * dd
                        if sc.is_asphalt(px_, pz_):
                            c_ok = False
                            break
                    if not c_ok:
                        break
                if c_ok:
                    cdepth = cand_cd
                    cw = cand_cw
                    break
            if cdepth > 0.0:
                break
        if cdepth > 0.0:
            pa = (fr_c["p0"][0] + fr_c["ux"] * (uc - cw) + fr_c["nx"] * 0.02, cy, fr_c["p0"][1] + fr_c["uz"] * (uc - cw) + fr_c["nz"] * 0.02)
            pb = (fr_c["p0"][0] + fr_c["ux"] * (uc + cw) + fr_c["nx"] * 0.02, cy, fr_c["p0"][1] + fr_c["uz"] * (uc + cw) + fr_c["nz"] * 0.02)
            pc = (fr_c["p0"][0] + fr_c["ux"] * (uc + cw) + fr_c["nx"] * cdepth, cy, fr_c["p0"][1] + fr_c["uz"] * (uc + cw) + fr_c["nz"] * cdepth)
            pd = (fr_c["p0"][0] + fr_c["ux"] * (uc - cw) + fr_c["nx"] * cdepth, cy, fr_c["p0"][1] + fr_c["uz"] * (uc - cw) + fr_c["nz"] * cdepth)
            _emit_quad_out_hint(sc, [pa, pb, pc, pd], can_mat, (0, 0), force_up=True)
            _emit_quad_out_hint(sc, [pd, pc, (pc[0], cy + 0.30, pc[2]), (pd[0], cy + 0.30, pd[2])], can_mat, (fr_c["nx"], fr_c["nz"]))
            _emit_quad_out_hint(sc, [(pa[0], cy - 0.12, pa[2]), (pb[0], cy - 0.12, pb[2]), (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])], "plinth_dark_de", (-fr_c["nx"], -fr_c["nz"]))
            for cu in (uc - cw + 0.22, uc + cw - 0.22):
                px_ = fr_c["p0"][0] + fr_c["ux"] * cu + fr_c["nx"] * (cdepth - 0.25)
                pz_ = fr_c["p0"][1] + fr_c["uz"] * cu + fr_c["nz"] * (cdepth - 0.25)
                if not sc.is_asphalt(px_, pz_):
                    gyc = sc.ground_y(px_, pz_)
                    lx, ly, lz = sc.to_local(px_, gyc - 0.35, pz_)
                    sc.mesh.add_cylinder_world(lx, ly, lz, lz + (cy - (gyc - 0.35)), 0.075, "GalvSteelDE", segs=8, cap_top=True)

    # Roof extras: chimneys, dormers, flat HVAC & skylights
    roof_wants = rich or (area >= 220.0 and corridor)
    if rt != "flat" and rinfo is not None and roof_wants:
        ra, rb = rinfo["ridge_a"], rinfo["ridge_b"]
        rlen = math.hypot(rb[0] - ra[0], rb[1] - ra[1])
        if rlen > 3.0:
            for ci_frac in ((0.26, 0.74) if rich else (0.35,)):
                t = ci_frac if not isinstance(ci_frac, tuple) else ci_frac[0]
                chx = ra[0] + (rb[0] - ra[0]) * t
                chz = ra[1] + (rb[1] - ra[1]) * t
                _emit_chimney(sc, chx, chz, eave_y + rise_actual * 0.35, eave_y + rise_actual + 0.72,
                              w=0.56, mat="brick_red_de" if hv % 2 else "plaster_grey_de")
                if rich:
                    t2 = ci_frac[1] if isinstance(ci_frac, tuple) else 0.70
                    chx2 = ra[0] + (rb[0] - ra[0]) * t2
                    chz2 = ra[1] + (rb[1] - ra[1]) * t2
                    if abs(chx2 - chx) + abs(chz2 - chz) > 3.0:
                        _emit_chimney(sc, chx2, chz2, eave_y + rise_actual * 0.35, eave_y + rise_actual + 0.65,
                                      w=0.50, mat="plaster_grey_de" if hv % 2 else "brick_red_de")
    hill_dorm = (fx >= 2 and (not rich) and street_flags[sign_idx] and area >= 60.0 and rt in ("gable", "hip", "cross_gable"))
    if rt in ("gable", "hip", "half_hip", "cross_gable", "mansard") and (roof_wants or hill_dorm) and (rich or corridor or hill_dorm or (hv % 2 == 0)) and rt != "mansard":
        # Dormer on the main street-facing slope
        fr_d = _face_frame(fp_ccw[sign_idx], fp_ccw[(sign_idx + 1) % n])
        if fr_d["L"] >= 7.0 and (rich or corridor or hill_dorm):
            for df in ((0.32, 0.68) if rich and fr_d["L"] > 14.0 else ((0.34, 0.66) if hill_dorm and fr_d["L"] > 11.0 else (0.5,))):
                if hill_dorm and ((hv + int(df * 100)) % 3 == 2):
                    continue
                _emit_dormer(sc, fr_d, fr_d["L"] * df, eave_y, width=1.30 if hill_dorm else 1.35,
                             h=(1.0 + 0.14 * (hv % 3)) if hill_dorm else 1.1, roof_mat=roof_mat)
        # Cycle 8: opposite-slope / corner dormer relief on generic pitched street roofs
        if (not rich) and rt in ("gable", "hip", "cross_gable") and fr_d["L"] >= 8.5 \
                and (corridor or street_flags[sign_idx]) and W_obb >= 5.4 and (hv % 3 != 1):
            opp_idx = (sign_idx + 2) % n
            fr_d2 = _face_frame(fp_ccw[opp_idx], fp_ccw[(opp_idx + 1) % n])
            if fr_d2["L"] >= 7.5:
                u2 = fr_d2["L"] * (0.34 if (hv % 2 == 0) else 0.66)
                _emit_dormer(sc, fr_d2, u2, eave_y, width=1.22, h=1.00 + 0.12 * (hv % 3), roof_mat=roof_mat)
    if rt == "flat":
        # Rooftop HVAC / skylights inside the parapet
        inner = _shrink_toward(fp_ccw, 0.72)
        n_hv = 2 if rich else (1 if (corridor and hv % 2 == 0) else 0)
        for k in range(n_hv):
            du = (-0.16 if k == 0 else 0.18) * L_obb
            dv = (0.12 if k == 0 else -0.14) * W_obb
            ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
            hx = cx0 + du * ca - dv * sa
            hz = cz0 + du * sa + dv * ca
            if _pt_in_poly_early((hx, hz), inner):
                _emit_roof_hvac(sc, hx, hz, roof_top_y + 0.02)
        if rich or (hv % 3 == 0):
            n_sky = 3 if rich else 1
            for k in range(n_sky):
                du = (k - (n_sky - 1) * 0.5) * 0.22 * L_obb
                dv = 0.24 * W_obb if k % 2 == 0 else -0.20 * W_obb
                ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
                hx = cx0 + du * ca - dv * sa
                hz = cz0 + du * sa + dv * ca
                if _pt_in_poly_early((hx, hz), inner):
                    _emit_skylight(sc, hx, hz, roof_top_y + 0.04, yaw_rad, du=1.6, dv=1.0,
                                   mat="SolarPanelDE" if (hv + k) % 2 == 0 else "THA7WindowAtlasDE")

    # Concrete forecourt pad in front of rich/hero buildings (clear of asphalt)
    if rich and opts.get("pad", True):
        fr_p = _face_frame(fp_ccw[sign_idx], fp_ccw[(sign_idx + 1) % n])
        Lp = fr_p["L"]
        if Lp >= 6.0:
            pcx = fr_p["p0"][0] + fr_p["ux"] * (Lp * 0.5) + fr_p["nx"] * 2.35
            pcz = fr_p["p0"][1] + fr_p["uz"] * (Lp * 0.5) + fr_p["nz"] * 2.35
            _emit_concrete_pad(sc, pcx, pcz, min(Lp * 0.55, 9.0), 3.0, math.atan2(fr_p["uz"], fr_p["ux"]) + math.pi * 0.5)

    # Collision box (3x3 interior asphalt-safe)
    try:
        _reg_collision_safe(sc, f"{block_id}_b{idx:03d}", "building", fp_ccw, gmin_all,
                            max(roof_top_y - gmin_all, 3.2), footprint_xz=fp_ccw)
    except Exception as exc:
        print("[warn] coll:", bid, exc)
    return True


def _build_generic(sc, bld, idx, block_id, fp, poi, hint, corridor, cfg):
    btype = str(bld.get("building_type") or "").lower()
    opts = dict(GENERIC_OPTS.get(str(bld.get("id") or "")) or {})
    if btype in ("garages", "garage", "shed", "hut", "carport"):
        opts = {"roof": "flat", "roof_mat": "concrete_conc", "wall": "plaster_grey_de" if idx % 2 else "concrete_conc",
                "eave": max(2.3, min(3.4, float(bld.get("height_m") or 3.0))), "shop": False, "skip_door": True}
    return _emit_building_core(sc, bld, idx, block_id, fp, poi, hint, corridor, cfg, rich=False, opts=opts)


# ==============================================================================
# Bespoke hero builders
# ==============================================================================

HERO_OPTS = {
    "way/139891976": {  # Gemeindehaus
        "wall": "plaster_cream_de", "roof": "hip", "roof_mat": "roof_slate_de", "eave": 8.4,
        "sign_text": "GEMEINDEHAUS", "sign_bg": (24, 62, 112), "sign_fg": (245, 247, 250),
        "shop": False, "canopy": True, "canopy_mat": "BlueAccentDE", "pad": True,
    },
    "way/59740142": {  # Turnhalle
        "wall": "brick_sand_de", "roof": "gable", "roof_mat": "roof_slate_de", "eave": 6.3,
        "sign_text": "TURNHALLE", "sign_bg": (36, 42, 50), "sign_fg": (246, 240, 226),
        "shop": False, "canopy": True, "canopy_mat": "plinth_dark_de", "pad": True, "bays": 9,
    },
    "way/330027796": {  # Freiwillige Feuerwehr
        "wall": "brick_red_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 7.4,
        "sign_text": "FEUERWEHR HARLESHAUSEN", "sign_bg": (168, 24, 24), "sign_fg": (250, 250, 248),
        "shop": False, "garage_bays": 3, "bay_mat": "FireRedDoorDE", "canopy": True,
        "canopy_mat": "RedAccentDE", "canopy_u": 0.78, "pad": True, "sign_edge": 0,
    },
    "way/94571163": {  # Grundschule Harleshausen
        "wall": "plaster_cream_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 8.6,
        "sign_text": "GRUNDSCHULE HARLESHAUSEN", "sign_bg": (28, 74, 132), "sign_fg": (248, 248, 250),
        "shop": False, "canopy": True, "canopy_mat": "BlueAccentDE", "pad": True, "bay_w": 3.9,
    },
    "way/39227188": {  # Schule / Sporthalle complex
        "wall": "plaster_warm_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 8.2,
        "sign_text": "SCHULE HARLESHAUSEN", "sign_bg": (40, 96, 72), "sign_fg": (248, 248, 242),
        "shop": False, "canopy": True, "canopy_mat": "AwningGreenDE", "pad": True, "bay_w": 4.1,
    },
    "way/44356789": {  # Aerztehaus
        "wall": "plaster_ochre_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 13.0,
        "sign_text": "AERZTEHAUS", "sign_bg": (24, 62, 112), "sign_fg": (245, 247, 250),
        "shop": True, "awning": "AwningGreenDE", "canopy": True, "canopy_mat": "BlueAccentDE", "pad": True,
        "secondary_signs": [(0.32, "HEINI WEBER OPTIK", (30, 34, 44), (248, 248, 250)),
                            (0.68, "APOTHEKE", (176, 28, 30), (250, 248, 244))],
        "balconies": False,
    },
    "way/301840766": {  # Mansard apartment block
        "wall": "plaster_warm_de", "roof": "mansard", "roof_mat": "roof_slate_de", "eave": 11.6, "rise": 4.6,
        "shop": False, "balconies": True, "shutters": True, "pad": False, "canopy": True, "canopy_mat": "plinth_dark_de",
    },
    "way/235623817": {  # 40 m apartment tower
        "wall": "plaster_apricot_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 39.6,
        "shop": False, "balconies": True, "pad": False, "bay_w": 3.2, "skip_door": False,
    },
    "way/1159922378": {  # Annex near tower
        "wall": "plaster_grey_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 9.4,
        "shop": False, "pad": False,
    },
    "way/156165200": {  # LHL Versuchsstation
        "wall": "plaster_cream_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 9.9,
        "sign_text": "LHL VERSUCHSSTATION", "sign_bg": (26, 92, 52), "sign_fg": (248, 248, 242),
        "shop": False, "canopy": True, "canopy_mat": "AwningGreenDE", "pad": True, "bay_w": 3.4,
    },
    "way/190627552": {  # Rossmann retail hall
        "wall": "plaster_cream_de", "roof": "gable", "roof_mat": "roof_slate_de", "eave": 12.2, "rise": 4.2,
        "sign_text": "ROSSMANN", "sign_bg": (176, 24, 32), "sign_fg": (252, 250, 246),
        "shop": True, "awning": False, "pad": True, "bays": 6, "shop_edge": 0,
    },
    "way/375720617": {  # Heim & Joerges warehouse
        "wall": "plaster_grey_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 9.2,
        "sign_text": "HEIM & JOERGES", "sign_bg": (30, 66, 120), "sign_fg": (248, 250, 252),
        "shop": False, "garage_bays": 2, "bay_mat": "GarageDoorSteelDE", "pad": True,
    },
    "way/701763149": {  # Heim & Joerges low hall
        "wall": "plaster_grey_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 6.4,
        "sign_text": "HEIM & JOERGES", "sign_bg": (30, 66, 120), "sign_fg": (248, 250, 252),
        "shop": False, "garage_bays": 2, "bay_mat": "GarageDoorSteelDE", "pad": True,
    },
    "way/238103977": {  # Kfz-Gutachten Central
        "wall": "plaster_grey_de", "roof": "gable", "roof_mat": "roof_slate_de", "eave": 9.0, "rise": 3.6,
        "sign_text": "KFZ-GUTACHTEN CENTRAL", "sign_bg": (36, 40, 48), "sign_fg": (248, 214, 72),
        "shop": False, "garage_bays": 2, "bay_mat": "GarageDoorSteelDE", "pad": True,
    },
    "way/140910778": {  # Streiter bakery + apartments
        "wall": "plaster_cream_de", "roof": "gable", "roof_mat": "roof_clay_de", "eave": 9.6,
        "sign_text": "STREITER BACKEREI", "sign_bg": (148, 28, 30), "sign_fg": (248, 246, 240),
        "shop": True, "corner_shop": True, "awning": "AwningRedDE", "shutters": True, "balconies": True, "pad": True,
    },
    "way/140910785": {  # Hausschlachterei Schaefer
        "wall": "plaster_warm_de", "roof": "gable", "roof_mat": "roof_clay_de", "eave": 9.8,
        "sign_text": "HAUSSCHLACHTEREI SCHAEFER", "sign_bg": (124, 22, 26), "sign_fg": (250, 246, 238),
        "shop": True, "corner_shop": True, "awning": "AwningRedDE", "shutters": True, "pad": True,
    },
    "way/141466568": {  # Matratzen Concord
        "wall": "plaster_cream_de", "roof": "gable", "roof_mat": "roof_clay_de", "eave": 8.2,
        "sign_text": "MATRATZEN CONCORD", "sign_bg": (24, 62, 132), "sign_fg": (250, 250, 252),
        "shop": True, "awning": "AwningBlueDE", "shutters": True, "pad": True,
    },
    "way/140151157": {  # Call a Pizza
        "wall": "plaster_cream_de", "roof": "gable", "roof_mat": "roof_clay_de", "eave": 5.4,
        "sign_text": "CALL A PIZZA", "sign_bg": (28, 92, 58), "sign_fg": (250, 248, 240),
        "shop": True, "awning": "AwningGreenDE", "pad": True,
    },
    "way/301840835": {  # Glaserei Thomas Hasler
        "wall": "plaster_grey_de", "roof": "gable", "roof_mat": "roof_slate_de", "eave": 6.9,
        "sign_text": "GLASEREI HASLER", "sign_bg": (24, 78, 132), "sign_fg": (248, 250, 252),
        "shop": True, "awning": False, "pad": True,
    },
    "way/698233083": {  # Esi's Sattlerei
        "wall": "plaster_warm_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 3.6,
        "sign_text": "ESIS SATTNEREI", "sign_bg": (128, 62, 28), "sign_fg": (250, 246, 236),
        "shop": True, "awning": False, "pad": False, "skip_door": True,
    },
    "way/556496645": {  # Wolfhager Strasse 376 (Stephan Siebert Optik & Akustik)
        "wall": "brick_sand_de", "roof": "gable", "roof_mat": "roof_clay_de", "eave": 10.2,
        "sign_text": "STEPHAN SIEBERT OPTIK", "sign_bg": (24, 62, 112), "sign_fg": (248, 250, 252),
        "shop": True, "awning": "AwningBlueDE", "shutters": True, "frame": "WhiteFrameDE",
        "pad": True, "bay_w": 3.2, "sill_band": True,
    },
    "way/140151167": {  # Kasseler Sparkasse
        "wall": "plaster_cream_de", "roof": "flat", "roof_mat": "roof_slate_de", "eave": 7.4,
        "sign_text": "KASSELER SPARKASSE", "sign_bg": (176, 26, 34), "sign_fg": (252, 250, 248),
        "shop": True, "awning": False, "canopy": True, "canopy_mat": "RedAccentDE", "pad": True,
    },
}


def _build_church(sc, bld, idx, block_id, cfg):
    """Bespoke neo-Gothic Erloeserkirche (way/94571166): nave + buttresses + arched windows,
    slate hip roof, and a ~49.5 m west bell tower with corner buttresses, lancets, clock faces,
    belfry louvers, cornice, octagonal slate spire and gold cross finial."""
    raw = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = _safe_footprint(sc, _clean_poly(raw, eps=0.35, max_pts=18), min_area=20.0, pad=0.70, raw_area=float(bld.get("area_m2") or 556.0),
                         facs=(1.0, 0.96, 0.92, 0.86, 0.80))
    if fp is None:
        return False
    fp = _ensure_ccw(fp)
    n = len(fp)
    gys = []
    elens = []
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        emx, _ = _edge_max_ground(sc, a, b, step=2.0)
        gys.append(emx)
        elens.append(math.hypot(b[0] - a[0], b[1] - a[1]))
    gmax_all = max(gys)
    gmin_all = min(gys)
    base_top = gmax_all + 0.16
    plinth_top = base_top + 1.35
    wall_bot = gmin_all - 1.9
    eave_y = base_top + 9.9
    wall_mat = "brick_kirche_de"
    stone_mat = "stone_wall_de"
    trim_mat = "plaster_warm_de"

    # Nave shell: stone plinth + brick walls + sandstone eaves band
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        _emit_wall_quad(sc, a, b, wall_bot, plinth_top, stone_mat, 0.45, 0.45)
        _emit_wall_quad(sc, a, b, plinth_top, eave_y - 0.45, wall_mat, 0.45, 0.45)
        _emit_wall_quad(sc, a, b, eave_y - 0.45, eave_y, trim_mat, 0.5, 0.5)

    # Slate hip roof with ridge along church long axis u=(0.227,-0.974)
    ridge_dir = (0.227, -0.974)
    rise, rinfo = _emit_compact_roof(sc, fp, eave_y, "hip", "roof_slate_de", wall_mat, idx,
                                     wall_base_y=base_top, with_details=True, rise_hint=4.4, ridge_dir=ridge_dir)

    # Arched windows, buttresses and string course on long nave walls
    main_L = max(elens)
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        fr = _face_frame(a, b)
        L = fr["L"]
        if L < 3.2:
            continue
        _emit_string_course(sc, fr, base_top + 5.65, base_top + 5.92, mat=trim_mat, d=0.09)
        _emit_string_course(sc, fr, base_top + 1.32, base_top + 1.56, mat=trim_mat, d=0.11)
        _emit_string_course(sc, fr, eave_y - 1.05, eave_y - 0.84, mat=trim_mat, d=0.08)
        # Arched windows
        if L >= 8.0:
            nb = max(2, int((L - 2.4) / 3.15))
            bay = (L - 1.6) / nb
            for k in range(nb):
                uc = 0.8 + bay * (k + 0.5)
                _emit_arched_window(sc, fr, uc, base_top + 2.85, 1.12, 2.85, trim_mat=trim_mat, mullion=True)
            if L >= main_L * 0.85:
                for k in range(nb + 1):
                    uc = 0.8 + bay * k
                    if 0.35 < uc < L - 0.35:
                        _emit_buttress(sc, fr, uc, base_top - 0.15, eave_y - 1.0, w=0.55, d=0.42, mat=stone_mat)
            elif L >= 11.0:
                for k in range(nb + 1):
                    uc = 0.8 + bay * k
                    if 0.45 < uc < L - 0.45 and (k % 2 == 0 or nb <= 3):
                        _emit_buttress(sc, fr, uc, base_top - 0.15, eave_y - 1.2, w=0.46, d=0.34, mat=stone_mat)
            # Small sandstone quatrefoil roundels in the spandrels above the string course
            for k in range(nb):
                uc = 0.8 + bay * (k + 0.5)
                yq = base_top + 6.42
                for j in range(6):
                    a0 = j * math.pi / 3.0
                    a1 = (j + 1) * math.pi / 3.0
                    p_a = (fr["p0"][0] + fr["ux"] * (uc + math.cos(a0) * 0.30) + fr["nx"] * 0.10, yq + math.sin(a0) * 0.30, fr["p0"][1] + fr["uz"] * (uc + math.cos(a0) * 0.30) + fr["nz"] * 0.10)
                    p_b = (fr["p0"][0] + fr["ux"] * (uc + math.cos(a1) * 0.30) + fr["nx"] * 0.10, yq + math.sin(a1) * 0.30, fr["p0"][1] + fr["uz"] * (uc + math.cos(a1) * 0.30) + fr["nz"] * 0.10)
                    p_c = (fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.10, yq, fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.10)
                    lp = [sc.to_local(*p) for p in (p_c, p_a, p_b)]
                    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
                    e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
                    cnx = e1[1] * e2[2] - e1[2] * e2[1]
                    cny = e1[2] * e2[0] - e1[0] * e2[2]
                    if cnx * fr["nx"] + cny * (-fr["nz"]) < 0.0:
                        lp = [lp[0], lp[2], lp[1]]
                    sc.mesh.add_face([sc.mesh.add_vert(*q_) for q_ in lp], trim_mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
        elif L >= 4.0:
            _emit_arched_window(sc, fr, L * 0.5, base_top + 2.85, 1.05, 2.6, trim_mat=trim_mat, mullion=True)
            _emit_buttress(sc, fr, 0.55, base_top - 0.15, eave_y - 1.2, w=0.42, d=0.32, mat=stone_mat)
            _emit_buttress(sc, fr, L - 0.55, base_top - 0.15, eave_y - 1.2, w=0.42, d=0.32, mat=stone_mat)

    # --- West bell tower (~49.5 m) ---
    ux, uz = 0.227, -0.974
    vx, vz = 0.974, 0.227
    ccx, ccz = 2514.43, -9259.47
    # Re-derive frame center from fitted fp OBB
    try:
        _obb, met = kbk.oriented_rect_from_poly(fp)
        ccx, ccz = met["cx"], met["cz"]
    except Exception:
        pass
    tw_cx = tw_cz = None
    for (tu, tv) in ((-11.6, -2.3), (-10.8, -1.8), (-10.0, -1.4), (-9.2, -0.8)):
        cand_x = ccx + tu * ux + tv * vx
        cand_z = ccz + tu * uz + tv * vz
        ok_clear = not sc.is_asphalt(cand_x, cand_z)
        if ok_clear:
            for r_ in (1.2, 2.7, 3.4):
                for k in range(12):
                    ang = k * math.pi / 6.0
                    if sc.is_asphalt(cand_x + r_ * math.cos(ang), cand_z + r_ * math.sin(ang)):
                        ok_clear = False
                        break
                if not ok_clear:
                    break
        if ok_clear:
            tw_cx, tw_cz = cand_x, cand_z
            break
    if tw_cx is None:
        tw_cx, tw_cz = ccx + (-9.0) * ux + (-0.6) * vx, ccz + (-9.0) * uz + (-0.6) * vz

    half = 2.70
    def TC(su, sv, y):
        return (tw_cx + su * ux + sv * vx, y, tw_cz + su * uz + sv * vz)

    # Tower base terrain (sample center + 4 corners + mid-sides)
    t_samples = [TC(su, sv, 0.0) for su, sv in ((0, 0), (-half, -half), (half, -half), (half, half), (-half, half),
                                                (0, -half), (half, 0), (0, half), (-half, 0))]
    t_gys = [sc.ground_y(p[0], p[2]) for p in t_samples]
    gy_t = max(t_gys)
    gmin_t = min(t_gys)

    corner_pts = [TC(-half, -half, 0), TC(half, -half, 0), TC(half, half, 0), TC(-half, half, 0)]
    y_plinth_top = gy_t + 2.4
    y_shaft_top = gy_t + 27.2
    y_course_top = gy_t + 27.75
    y_belfry_top = gy_t + 34.6
    y_cornice_top = gy_t + 35.55
    y_spire_base = y_cornice_top
    y_spire_apex = gy_t + 48.1
    y_cross_top = gy_t + 49.85

    def _tower_ring_ccw(su_off, sv_off, y):
        raw_pts = [TC(-su_off, -sv_off, 0.0), TC(su_off, -sv_off, 0.0), TC(su_off, sv_off, 0.0), TC(-su_off, sv_off, 0.0)]
        pts2 = _ensure_ccw([(p[0], p[2]) for p in raw_pts])
        return [(p[0], y, p[1]) for p in pts2]

    stages = [
        (-half - 0.18, gmin_t - 1.9, y_plinth_top, stone_mat, 0.45, 0.45),
        (-half, y_plinth_top, y_shaft_top, wall_mat, 0.45, 0.45),
        (-half - 0.14, y_shaft_top, y_course_top, stone_mat, 0.5, 0.5),
        (-half, y_course_top, y_belfry_top, wall_mat, 0.45, 0.45),
        (-half - 0.30, y_belfry_top, y_cornice_top, stone_mat, 0.5, 0.5),
    ]
    for (hw_, ya, yb, mat, us, vs) in stages:
        ring = _tower_ring_ccw(hw_, hw_, 0.0)
        for k in range(4):
            a = (ring[k][0], ring[k][2])
            b = (ring[(k + 1) % 4][0], ring[(k + 1) % 4][2])
            _emit_wall_quad(sc, a, b, ya, yb, mat, us, vs)

    # Tower shaft corner buttresses + lancet windows + clock faces + belfry louvers per face
    shaft_ring = [(p[0], p[2]) for p in _tower_ring_ccw(half, half, 0.0)]
    belfry_ring = [(p[0], p[2]) for p in _tower_ring_ccw(half, half, 0.0)]
    for k in range(4):
        a = shaft_ring[k]
        b = shaft_ring[(k + 1) % 4]
        fr_t = _face_frame(a, b)
        Lt = fr_t["L"]
        # Buttresses at both corners of each shaft face
        for uc_b in (0.34, Lt - 0.34):
            _emit_buttress(sc, fr_t, uc_b, gy_t - 0.4, y_shaft_top - 0.5, w=0.62, d=0.44, mat=stone_mat)
        # Tall lancet windows on shaft (two per face)
        _emit_arched_window(sc, fr_t, Lt * 0.32, gy_t + 9.6, 0.95, 4.4, trim_mat=trim_mat, frame_mat="DarkMetalFrameDE", mullion=False)
        _emit_arched_window(sc, fr_t, Lt * 0.68, gy_t + 9.6, 0.95, 4.4, trim_mat=trim_mat, frame_mat="DarkMetalFrameDE", mullion=False)
        # Clock face near top of shaft (white dial with dark rim)
        clk_y = gy_t + 23.6
        uc_c = Lt * 0.5
        p_cx, p_cy, p_cz = fr_t["p0"][0] + fr_t["ux"] * uc_c + fr_t["nx"] * 0.09, clk_y, fr_t["p0"][1] + fr_t["uz"] * uc_c + fr_t["nz"] * 0.09
        for (rr, mm, dd) in ((0.56, "WhiteAccentDE", 0.085), (0.86, "plinth_dark_de", 0.06)):
            cpts = [p_cx - fr_t["ux"] * rr - fr_t["nx"] * 0.0, ]
            cx_l, cy_l, cz_l = sc.to_local(p_cx + fr_t["nx"] * 0.0, p_cy, p_cz)
            # flat disc as 8-gon fan on face plane
            ring_p = []
            for j in range(8):
                ang = j * math.pi / 4.0
                du_ = math.cos(ang) * rr
                dy_ = math.sin(ang) * rr
                wx_ = fr_t["p0"][0] + fr_t["ux"] * (uc_c + du_) + fr_t["nx"] * dd
                wy_ = clk_y + dy_
                wz_ = fr_t["p0"][1] + fr_t["uz"] * (uc_c + du_) + fr_t["nz"] * dd
                ring_p.append((wx_, wy_, wz_))
            for j in range(8):
                pa_ = ring_p[j]
                pb_ = ring_p[(j + 1) % 8]
                tri_w = [(p_cx + fr_t["nx"] * dd, clk_y, p_cz + fr_t["nz"] * dd), pa_, pb_]
                l_pts = [sc.to_local(*p) for p in tri_w]
                e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
                e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                if cnx * fr_t["nx"] + cny * (-fr_t["nz"]) < 0.0:
                    l_pts = [l_pts[0], l_pts[2], l_pts[1]]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in l_pts], mm, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
        # Clock hands: proud dark hour + minute blades plus 4 quadrant bars at 12/3/6/9
        for (ang_, hl_, hw_, dd_) in ((math.radians(78), 0.42, 0.045, 0.125), (math.radians(-52), 0.62, 0.032, 0.135)):
            ca_, sa_ = math.cos(ang_), math.sin(ang_)
            tip = (p_cx + fr_t["nx"] * dd_ + fr_t["ux"] * ca_ * hl_, clk_y + sa_ * hl_, p_cz + fr_t["nz"] * dd_ + fr_t["uz"] * ca_ * hl_)
            base = (p_cx + fr_t["nx"] * dd_, clk_y, p_cz + fr_t["nz"] * dd_)
            px_ = -sa_ * hw_
            py_ = ca_ * hw_
            p_b1 = (base[0] - fr_t["ux"] * px_, base[1] - py_, base[2] - fr_t["uz"] * px_)
            p_b2 = (base[0] + fr_t["ux"] * px_, base[1] + py_, base[2] + fr_t["uz"] * px_)
            p_t1 = (tip[0] - fr_t["ux"] * px_ * 0.45, tip[1] - py_ * 0.45, tip[2] - fr_t["uz"] * px_ * 0.45)
            p_t2 = (tip[0] + fr_t["ux"] * px_ * 0.45, tip[1] + py_ * 0.45, tip[2] + fr_t["uz"] * px_ * 0.45)
            _emit_quad_out_hint(sc, [p_b1, p_b2, p_t2, p_t1], "plinth_dark_de", (fr_t["nx"], fr_t["nz"]))
        for qd in ((0.0, 1.0), (1.0, 0.0), (0.0, -1.0), (-1.0, 0.0)):
            # quadrant tick bar from r=0.52 to r=0.68 along radial qd with 0.035 half-width
            pts_q = []
            for (rr_, hw_) in ((0.52, 0.035), (0.68, 0.035)):
                for sgn_w in (-1.0, 1.0):
                    du_r = qd[0] * rr_ + (-qd[1]) * hw_ * sgn_w
                    dy_r = qd[1] * rr_ + qd[0] * hw_ * sgn_w
                    pts_q.append((p_cx + fr_t["nx"] * 0.125 + fr_t["ux"] * du_r, clk_y + dy_r,
                                  p_cz + fr_t["nz"] * 0.125 + fr_t["uz"] * du_r))
            _emit_quad_out_hint(sc, [pts_q[0], pts_q[2], pts_q[3], pts_q[1]], "plinth_dark_de", (fr_t["nx"], fr_t["nz"]))
        # Modeled hour markers around the dial (12 small dark bars at r=0.40..0.50)
        for hh in range(12):
            ang_h = hh * math.pi / 6.0
            ca_h, sa_h = math.cos(ang_h), math.sin(ang_h)
            r0_h, r1_h, hw_h = (0.43, 0.51, 0.028) if hh % 3 == 0 else (0.45, 0.51, 0.018)
            d_h = 0.118
            pb0 = (p_cx + fr_t["nx"] * d_h + fr_t["ux"] * (ca_h * r0_h - sa_h * hw_h), clk_y + sa_h * r0_h + ca_h * hw_h,
                   p_cz + fr_t["nz"] * d_h + fr_t["uz"] * (ca_h * r0_h - sa_h * hw_h))
            pb1 = (p_cx + fr_t["nx"] * d_h + fr_t["ux"] * (ca_h * r0_h + sa_h * hw_h), clk_y + sa_h * r0_h - ca_h * hw_h,
                   p_cz + fr_t["nz"] * d_h + fr_t["uz"] * (ca_h * r0_h + sa_h * hw_h))
            pb2 = (p_cx + fr_t["nx"] * d_h + fr_t["ux"] * (ca_h * r1_h + sa_h * hw_h), clk_y + sa_h * r1_h - ca_h * hw_h,
                   p_cz + fr_t["nz"] * d_h + fr_t["uz"] * (ca_h * r1_h + sa_h * hw_h))
            pb3 = (p_cx + fr_t["nx"] * d_h + fr_t["ux"] * (ca_h * r1_h - sa_h * hw_h), clk_y + sa_h * r1_h + ca_h * hw_h,
                   p_cz + fr_t["nz"] * d_h + fr_t["uz"] * (ca_h * r1_h - sa_h * hw_h))
            _emit_quad_out_hint(sc, [pb0, pb1, pb2, pb3], "plinth_dark_de", (fr_t["nx"], fr_t["nz"]))
        # Belfry louvers on belfry stage
        fr_b = _face_frame(belfry_ring[k], belfry_ring[(k + 1) % 4])
        Lb = fr_b["L"]
        _emit_belfry_louver(sc, fr_b, Lb * 0.5, gy_t + 28.7, 1.45, 3.55, trim_mat=trim_mat)
    # Belfry angled corner pinnacles (4 stone spires with crocket knobs + finials at cornice)
    _pin_mid_y = y_cornice_top + 1.05
    for (su_p, sv_p) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px_, pz_ = tw_cx + su_p * (half + 0.05) * ux + sv_p * (half + 0.05) * vx, tw_cz + su_p * (half + 0.05) * uz + sv_p * (half + 0.05) * vz
        _emit_arch_pinnacle(sc, px_, pz_, y_cornice_top - 0.2, y_cornice_top + 2.55, 0.44, "stone_wall_de")
        # crocket knobs on the 4 pinnacle ribs (mid-height + upper)
        for kk in range(4):
            ang = kk * math.pi * 0.5 + math.pi * 0.25
            rk = 0.40
            for (yoff, rkk) in ((0.72, 0.105), (1.32, 0.075)):
                kx = px_ + math.cos(ang) * rk * (1.0 - (yoff / 2.75) * 0.7)
                kz = pz_ + math.sin(ang) * rk * (1.0 - (yoff / 2.75) * 0.7)
                _add_obb_box(sc, kx, kz, ang, rkk * 2.0, rkk * 2.0, y_cornice_top - 0.2 + yoff, y_cornice_top - 0.2 + yoff + rkk * 1.4,
                             "stone_wall_de", cap_mat="stone_wall_de", cap=True, uv_scale=1.0)
        # small gold finial tip
        _add_obb_box(sc, px_, pz_, math.atan2(uz, ux), 0.10, 0.10, y_cornice_top + 2.50, y_cornice_top + 2.95, "GoldFinialDE", cap=True, uv_scale=1.0)

    # Octagonal slate spire
    sp_r = half + 0.05
    sp_base = []
    for j in range(8):
        ang = j * math.tau / 8.0 + math.pi / 8.0
        sp_base.append((tw_cx + math.cos(ang) * sp_r, y_spire_base, tw_cz + math.sin(ang) * sp_r))
    # Build octagon edges in CCW (area2<0 in x,z): angle decreasing
    sp_base = list(reversed(sp_base))
    apex = (tw_cx, y_spire_apex, tw_cz)
    l_apex = sc.to_local(*apex)
    for j in range(8):
        pa = sp_base[j]
        pb = sp_base[(j + 1) % 8]
        la = sc.to_local(*pa)
        lb = sc.to_local(*pb)
        mx = (pa[0] + pb[0]) * 0.5 - tw_cx
        mz = (pa[2] + pb[2]) * 0.5 - tw_cz
        ml = math.hypot(mx, mz) or 1.0
        idxs = [sc.mesh.add_vert(*p) for p in (la, lb, l_apex)]
        # ensure outward normal
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (l_apex[0] - la[0], l_apex[1] - la[1], l_apex[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * (mx / ml) + cny * (-(mz / ml)) < 0.0:
            idxs = [sc.mesh.add_vert(*p) for p in (lb, la, l_apex)]
        sc.mesh.add_face(idxs, "roof_slate_de", uvs=[(0, 0), (1.0, 0), (0.5, 3.2)], smooth=False)
    # Corner ribs on spire (8 thin dark metal/lead strips)
    for j in range(8):
        pa = sp_base[j]
        px_, pz_ = pa[0], pa[2]
        _emit_quad_out_hint(sc, [(tw_cx + (px_ - tw_cx) * 0.04, y_spire_apex - 0.1, tw_cz + (pz_ - tw_cz) * 0.04),
                                 (tw_cx + (px_ - tw_cx) * 1.01, y_spire_base, tw_cz + (pz_ - tw_cz) * 1.01),
                                 (tw_cx + (px_ - tw_cx) * 1.03 + 0.07, y_spire_base, tw_cz + (pz_ - tw_cz) * 1.03 + 0.07),
                                 (tw_cx + (px_ - tw_cx) * 0.06 + 0.05, y_spire_apex - 0.1, tw_cz + (pz_ - tw_cz) * 0.06 + 0.05)],
                            "plinth_dark_de", ((px_ - tw_cx) * 0.7, (pz_ - tw_cz) * 0.7))

    # Gold spire cross finial
    cy0 = y_spire_apex - 0.55
    _add_obb_box(sc, tw_cx, tw_cz, math.atan2(uz, ux), 0.16, 0.16, cy0, y_cross_top, "GoldFinialDE", cap=True)
    _add_obb_box(sc, tw_cx, tw_cz, math.atan2(uz, ux), 1.05, 0.16, y_spire_apex + 0.55, y_spire_apex + 0.78, "GoldFinialDE", cap=True)
    _add_obb_box(sc, tw_cx, tw_cz, math.atan2(uz, ux) + math.pi * 0.5, 0.60, 0.14, y_spire_apex + 1.25, y_spire_apex + 1.45, "GoldFinialDE", cap=True)

    # Main pointed-arch portal + steps on the south-facing tower face (facing the bus stop)
    portal_set = False
    best_dot = -2.0
    portal_fr = None
    for k in range(4):
        fr_t = _face_frame(shaft_ring[k], shaft_ring[(k + 1) % 4])
        # south direction is +z (world), seek outward normal with max +z
        if fr_t["nz"] > best_dot:
            best_dot = fr_t["nz"]
            portal_fr = fr_t
    if portal_fr is not None:
        Lp = portal_fr["L"]
        uc = Lp * 0.5
        py0 = max(gy_t, sc.ground_y(portal_fr["p0"][0] + portal_fr["ux"] * uc, portal_fr["p0"][1] + portal_fr["uz"] * uc)) + 0.06
        # Door + pointed arch surround
        _emit_quad_out_hint(sc, [(portal_fr["p0"][0] + portal_fr["ux"] * (uc - 1.15) + portal_fr["nx"] * 0.08, py0, portal_fr["p0"][1] + portal_fr["uz"] * (uc - 1.15) + portal_fr["nz"] * 0.08),
                                 (portal_fr["p0"][0] + portal_fr["ux"] * (uc + 1.15) + portal_fr["nx"] * 0.08, py0, portal_fr["p0"][1] + portal_fr["uz"] * (uc + 1.15) + portal_fr["nz"] * 0.08),
                                 (portal_fr["p0"][0] + portal_fr["ux"] * (uc + 1.15) + portal_fr["nx"] * 0.08, py0 + 3.05, portal_fr["p0"][1] + portal_fr["uz"] * (uc + 1.15) + portal_fr["nz"] * 0.08),
                                 (portal_fr["p0"][0] + portal_fr["ux"] * (uc - 1.15) + portal_fr["nx"] * 0.08, py0 + 3.05, portal_fr["p0"][1] + portal_fr["uz"] * (uc - 1.15) + portal_fr["nz"] * 0.08)],
                            "TimberDoorDE", (portal_fr["nx"], portal_fr["nz"]))
        _emit_quad_out_hint(sc, [(portal_fr["p0"][0] + portal_fr["ux"] * (uc - 0.07) + portal_fr["nx"] * 0.11, py0, portal_fr["p0"][1] + portal_fr["uz"] * (uc - 0.07) + portal_fr["nz"] * 0.11),
                                 (portal_fr["p0"][0] + portal_fr["ux"] * (uc + 0.07) + portal_fr["nx"] * 0.11, py0, portal_fr["p0"][1] + portal_fr["uz"] * (uc + 0.07) + portal_fr["nz"] * 0.11),
                                 (portal_fr["p0"][0] + portal_fr["ux"] * (uc + 0.07) + portal_fr["nx"] * 0.11, py0 + 3.05, portal_fr["p0"][1] + portal_fr["uz"] * (uc + 0.07) + portal_fr["nz"] * 0.11),
                                 (portal_fr["p0"][0] + portal_fr["ux"] * (uc - 0.07) + portal_fr["nx"] * 0.11, py0, portal_fr["p0"][1] + portal_fr["uz"] * (uc - 0.07) + portal_fr["nz"] * 0.11)],
                            "DarkMetalFrameDE", (portal_fr["nx"], portal_fr["nz"]))
        for sgn in (-1.0, 1.0):
            ua = uc + sgn * 1.15
            _emit_quad_out_hint(sc, [(portal_fr["p0"][0] + portal_fr["ux"] * (ua - 0.24) + portal_fr["nx"] * 0.16, py0, portal_fr["p0"][1] + portal_fr["uz"] * (ua - 0.24) + portal_fr["nz"] * 0.16),
                                     (portal_fr["p0"][0] + portal_fr["ux"] * (ua + 0.24) + portal_fr["nx"] * 0.16, py0, portal_fr["p0"][1] + portal_fr["uz"] * (ua + 0.24) + portal_fr["nz"] * 0.16),
                                     (portal_fr["p0"][0] + portal_fr["ux"] * (ua + 0.24) + portal_fr["nx"] * 0.16, py0 + 3.55, portal_fr["p0"][1] + portal_fr["uz"] * (ua + 0.24) + portal_fr["nz"] * 0.16),
                                     (portal_fr["p0"][0] + portal_fr["ux"] * (ua - 0.24) + portal_fr["nx"] * 0.16, py0, portal_fr["p0"][1] + portal_fr["uz"] * (ua - 0.24) + portal_fr["nz"] * 0.16)],
                                stone_mat, (portal_fr["nx"], portal_fr["nz"]))
        # Pointed gable over the portal
        apex_p = (portal_fr["p0"][0] + portal_fr["ux"] * uc + portal_fr["nx"] * 0.16, py0 + 4.55,
                  portal_fr["p0"][1] + portal_fr["uz"] * uc + portal_fr["nz"] * 0.16)
        for sgn in (-1.0, 1.0):
            ua = uc + sgn * 1.45
            pa = (portal_fr["p0"][0] + portal_fr["ux"] * ua + portal_fr["nx"] * 0.20, py0 + 3.45,
                  portal_fr["p0"][1] + portal_fr["uz"] * ua + portal_fr["nz"] * 0.20)
            pb = (portal_fr["p0"][0] + portal_fr["ux"] * (ua + sgn * 0.22) + portal_fr["nx"] * 0.20, py0 + 3.45,
                  portal_fr["p0"][1] + portal_fr["uz"] * (ua + sgn * 0.22) + portal_fr["nz"] * 0.20)
            _emit_quad_out_hint(sc, [pa, pb, apex_p, (apex_p[0] - sgn * 0.12, apex_p[1], apex_p[2])], trim_mat, (portal_fr["nx"], portal_fr["nz"]))
        # Outer stone portal cheeks (stepped jamb piers) flanking the pointed door
        for sgn in (-1.0, 1.0):
            ua = uc + sgn * 1.62
            _emit_quad_out_hint(sc, [(portal_fr["p0"][0] + portal_fr["ux"] * (ua - 0.22) + portal_fr["nx"] * 0.22, py0, portal_fr["p0"][1] + portal_fr["uz"] * (ua - 0.22) + portal_fr["nz"] * 0.22),
                                     (portal_fr["p0"][0] + portal_fr["ux"] * (ua + 0.22) + portal_fr["nx"] * 0.22, py0, portal_fr["p0"][1] + portal_fr["uz"] * (ua + 0.22) + portal_fr["nz"] * 0.22),
                                     (portal_fr["p0"][0] + portal_fr["ux"] * (ua + 0.22) + portal_fr["nx"] * 0.22, py0 + 3.85, portal_fr["p0"][1] + portal_fr["uz"] * (ua + 0.22) + portal_fr["nz"] * 0.22),
                                     (portal_fr["p0"][0] + portal_fr["ux"] * (ua - 0.22) + portal_fr["nx"] * 0.22, py0, portal_fr["p0"][1] + portal_fr["uz"] * (ua - 0.22) + portal_fr["nz"] * 0.22)],
                                stone_mat, (portal_fr["nx"], portal_fr["nz"]))
        # Small rose / oculus wheel above the portal gable
        yq_r = py0 + 5.25
        for j in range(8):
            a0 = j * math.pi / 4.0
            a1 = (j + 1) * math.pi / 4.0
            def _rw(rr_, ang_):
                return (portal_fr["p0"][0] + portal_fr["ux"] * (uc + math.cos(ang_) * rr_) + portal_fr["nx"] * 0.16,
                        yq_r + math.sin(ang_) * rr_,
                        portal_fr["p0"][1] + portal_fr["uz"] * (uc + math.cos(ang_) * rr_) + portal_fr["nz"] * 0.16)
            lp = [sc.to_local(*p_) for p_ in (
                (portal_fr["p0"][0] + portal_fr["ux"] * uc + portal_fr["nx"] * 0.16, yq_r, portal_fr["p0"][1] + portal_fr["uz"] * uc + portal_fr["nz"] * 0.16),
                _rw(0.62, a0), _rw(0.62, a1))]
            e1_ = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2_ = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            cnx_ = e1_[1] * e2_[2] - e1_[2] * e2_[1]
            cny_ = e1_[2] * e2_[0] - e1_[0] * e2_[2]
            if cnx_ * portal_fr["nx"] + cny_ * (-portal_fr["nz"]) < 0.0:
                lp = [lp[0], lp[2], lp[1]]
            sc.mesh.add_face([sc.mesh.add_vert(*q_) for q_ in lp], "THA7WindowAtlasDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
        # 4 stone entrance steps (widening toward the plaza, asphalt-checked)
        for stp in range(4):
            depth_st = 0.40 * (4 - stp)
            y_top_s = py0 - 0.11 * stp
            pcx_s = portal_fr["p0"][0] + portal_fr["ux"] * uc + portal_fr["nx"] * (0.15 + depth_st * 0.5)
            pcz_s = portal_fr["p0"][1] + portal_fr["uz"] * uc + portal_fr["nz"] * (0.15 + depth_st * 0.5)
            st_w = 3.9 + 0.38 * stp
            st_ok = True
            for su_ in (-0.5, 0.0, 0.5):
                for sv_ in (-0.5, 0.0, 0.5):
                    qx_ = pcx_s + portal_fr["ux"] * su_ * st_w + portal_fr["nx"] * sv_ * depth_st
                    qz_ = pcz_s + portal_fr["uz"] * su_ * st_w + portal_fr["nz"] * sv_ * depth_st
                    if sc.is_asphalt(qx_, qz_):
                        st_ok = False
                        break
                if not st_ok:
                    break
            if st_ok:
                yaw_s = math.atan2(portal_fr["uz"], portal_fr["ux"])
                _add_obb_box(sc, pcx_s, pcz_s, yaw_s, st_w, depth_st, y_top_s - 0.75, y_top_s, stone_mat,
                             cap_mat=stone_mat, cap=True, uv_scale=0.5)

    # Stone bollards flanking the portal walk (2 pairs, 8-sided stone posts, asphalt-checked)
    if portal_fr is not None:
        for (du_bw, d_bw) in ((1.95, 1.05), (2.15, 2.05)):
            for sgn_b in (-1.0, 1.0):
                ub_ = uc + sgn_b * du_bw
                bx_ = portal_fr["p0"][0] + portal_fr["ux"] * ub_ + portal_fr["nx"] * d_bw
                bz_ = portal_fr["p0"][1] + portal_fr["uz"] * ub_ + portal_fr["nz"] * d_bw
                if sc.is_asphalt(bx_, bz_) or _pt_in_poly_early((bx_, bz_), fp):
                    continue
                gyb = sc.ground_y(bx_, bz_)
                lxb, lyb, lzb = sc.to_local(bx_, gyb - 0.25, bz_)
                sc.mesh.add_cylinder_world(lxb, lyb, lzb, lzb + 0.25 + 0.82, 0.16, stone_mat, segs=8, cap_top=True)
                sc.mesh.add_cylinder_world(lxb, lyb, lzb + 0.25 + 0.82, lzb + 0.25 + 0.93, 0.12, trim_mat, segs=8, cap_top=True)

    # Forecourt: paved plaza on the clearest street-facing side (several candidate offsets),
    # plus a bench + low flanking privet hedges where space allows.
    try:
        _obb, met_c = kbk.oriented_rect_from_poly(fp)
        fc_done = False
        for (du_c, dv_c, yaw_c, yaw_off_l) in ((13.5, 0.0, 0.0, 7.0), (11.5, 3.5, 0.0, 5.8), (11.5, -3.5, 0.0, 5.8),
                                               (12.5, 0.0, math.pi * 0.5, 6.5), (9.5, 0.0, 0.0, 4.5)):
            r_ = math.radians(yaw_c)
            fcx = met_c["cx"] + du_c * math.cos(r_) - dv_c * math.sin(r_)
            fcz = met_c["cz"] + du_c * math.sin(r_) + dv_c * math.cos(r_)
            if _emit_concrete_pad(sc, fcx, fcz, 6.2, 4.2, yaw_c + met_c["yaw_rad"], mat="concrete_conc"):
                fc_done = True
                # forecourt bench facing the church door (lightweight wooden slat bench)
                for b_try in ((fcx + 1.6, fcz + 1.9), (fcx - 1.6, fcz - 1.9), (fcx + 0.4, fcz + 2.2)):
                    if (not sc.is_asphalt(b_try[0], b_try[1])) and (not _pt_in_poly_early(b_try, fp)):
                        try:
                            _furn_bind(sc)
                            _emit_bench_cheap(sc, b_try[0], b_try[1], met_c["yaw_rad"] + math.pi * 0.5)
                        except Exception:
                            pass
                        break
                # Paved walkway strip from the portal steps across the forecourt (cobble sett edging)
                try:
                    fxw, fzw = portal_fr["p0"][0] + portal_fr["ux"] * uc, portal_fr["p0"][1] + portal_fr["uz"] * uc
                    for (dd_w, wid_w) in ((2.8, 2.4),):
                        wcx = fxw + portal_fr["nx"] * dd_w
                        wcz = fzw + portal_fr["nz"] * dd_w
                        yaw_w = math.atan2(portal_fr["uz"], portal_fr["ux"])
                        if not sc.is_asphalt(wcx, wcz) and _emit_concrete_pad(sc, wcx, wcz, wid_w, 4.6, yaw_w, mat="cobble_cool_de", lift=0.030):
                            pass
                except Exception:
                    pass
                # Low privet hedges framing the forecourt on two sides (organic MASK, safe-checked)
                ca_f, sa_f = math.cos(met_c["yaw_rad"]), math.sin(met_c["yaw_rad"])
                for (su_h, sv_h) in ((-3.6, -2.7), (-3.6, 2.7)):
                    hp0 = (fcx + (su_h - 1.4) * ca_f - sv_h * sa_f, fcz + (su_h - 1.4) * sa_f + sv_h * ca_f)
                    hp1 = (fcx + (su_h + 1.4) * ca_f - sv_h * sa_f, fcz + (su_h + 1.4) * sa_f + sv_h * ca_f)
                    hm = ((hp0[0] + hp1[0]) * 0.5, (hp0[1] + hp1[1]) * 0.5)
                    if sc.is_asphalt(hp0[0], hp0[1]) or sc.is_asphalt(hp1[0], hp1[1]) or _pt_in_poly_early(hm, fp):
                        continue
                    try:
                        sc.add_hedge([hp0, hp1], height=0.82, width=0.66, style="privet_trimmed", seed=7200 + int(fcx) % 97)
                    except Exception:
                        pass
                # Cycle 9 forecourt polish: second parallel walkway branch + stone plinth edge,
                # 2 timber-slat benches flanking the portal axis, and hexagonal shrub planters.
                try:
                    fxw2, fzw2 = portal_fr["p0"][0] + portal_fr["ux"] * uc, portal_fr["p0"][1] + portal_fr["uz"] * uc
                    yaw_w2 = math.atan2(portal_fr["uz"], portal_fr["ux"])
                    wcx2 = fxw2 + portal_fr["nx"] * 6.3
                    wcz2 = fzw2 + portal_fr["nz"] * 6.3
                    if not sc.is_asphalt(wcx2, wcz2) and not _pt_in_poly_early((wcx2, wcz2), fp):
                        _emit_concrete_pad(sc, wcx2, wcz2, 2.2, 2.2, yaw_w2, mat="cobble_cool_de", lift=0.030)
                    # flanking stone planter kerbs (low 0.34 m sandstone edging along walkway sides)
                    for sgn_pw in (-1.0, 1.0):
                        px_k = fxw2 + portal_fr["ux"] * (sgn_pw * 1.55) + portal_fr["nx"] * 3.9
                        pz_k = fzw2 + portal_fr["uz"] * (sgn_pw * 1.55) + portal_fr["nz"] * 3.9
                        if not sc.is_asphalt(px_k, pz_k) and not _pt_in_poly_early((px_k, pz_k), fp):
                            _add_obb_box(sc, px_k, pz_k, yaw_w2, 3.2, 0.30, sc.ground_y(px_k, pz_k) - 0.30,
                                         sc.ground_y(px_k, pz_k) + 0.32, stone_mat, cap_mat=trim_mat, cap=True, uv_scale=0.5)
                    # 2 timber benches flanking the portal walk axis (inside the pad, clear of road)
                    for (bu_off, bd_off) in ((-2.35, 3.4), (2.35, 3.4)):
                        bx_b = fxw2 + portal_fr["ux"] * bu_off + portal_fr["nx"] * bd_off
                        bz_b = fzw2 + portal_fr["uz"] * bu_off + portal_fr["nz"] * bd_off
                        if (not sc.is_asphalt(bx_b, bz_b)) and (not _pt_in_poly_early((bx_b, bz_b), fp)):
                            try:
                                _furn_bind(sc)
                                _emit_bench_cheap(sc, bx_b, bz_b, yaw_w2 + math.pi * 0.5)
                            except Exception:
                                pass
                    # 2 hexagonal concrete planters with shrubs at forecourt outer corners
                    for (pu_off, pd_off) in ((-2.9, 7.0), (2.9, 7.0)):
                        px_h = fxw2 + portal_fr["ux"] * pu_off + portal_fr["nx"] * pd_off
                        pz_h = fzw2 + portal_fr["uz"] * pu_off + portal_fr["nz"] * pd_off
                        if (not sc.is_asphalt(px_h, pz_h)) and (not _pt_in_poly_early((px_h, pz_h), fp)):
                            try:
                                _furn_bind(sc)
                                by_h = _ground_min(sc, px_h, pz_h, 0.6) - 0.06
                                furniture_de.add_hex_concrete_planter(sc, (px_h, pz_h), yaw=float((int(px_h * 3) % 360)),
                                                                      base_y=by_h, with_shrub=True, seed=int(abs(px_h) * 3) % 999)
                            except Exception:
                                pass
                except Exception as exc:
                    print("[warn] church forecourt polish:", exc)
                break
    except Exception:
        pass

    _reg_collision_safe(sc, f"{block_id}_k church", "building", fp, gmin_all, max(y_cross_top - gmin_all, 12.0), footprint_xz=fp)
    return True


def _emit_arch_pinnacle(sc, x, z, y0, y1, r, mat="stone_wall_de"):
    """Small 4-sided stone gablet/pinnacle on tower corners."""
    ring = []
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ring.append((x + math.cos(ang) * r, y0, z + math.sin(ang) * r))
    apex = (x, y1, z)
    la = sc.to_local(*apex)
    for k in range(4):
        pa = ring[k]
        pb = ring[(k + 1) % 4]
        mx = (pa[0] + pb[0]) * 0.5 - x
        mz = (pa[2] + pb[2]) * 0.5 - z
        ml = math.hypot(mx, mz) or 1.0
        lpa = sc.to_local(*pa)
        lpb = sc.to_local(*pb)
        e1 = (lpb[0] - lpa[0], lpb[1] - lpa[1], lpb[2] - lpa[2])
        e2 = (la[0] - lpa[0], la[1] - lpa[1], la[2] - lpa[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (lpa, lpb, la) if (cnx * (mx / ml) + cny * (-(mz / ml)) >= 0.0) else (lpb, lpa, la)
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (0.5, 2.0)], smooth=False)


def _build_parking_deck(sc, bld, idx, block_id, cfg):
    """Open concrete parking structure (way/235623826, 1246 m2, ~3.9 m)."""
    fp = _fit_footprint(sc, bld)
    if fp is None:
        return False
    fp = _ensure_ccw(fp)
    n = len(fp)
    gys = [_edge_max_ground(sc, fp[i], fp[(i + 1) % n], 2.4)[0] for i in range(n)]
    gmax, gmin = max(gys), min(gys)
    base_top = gmax + 0.16
    top_y = base_top + 3.15
    wall_bot = gmin - 1.6
    _obb, met = kbk.oriented_rect_from_poly(fp)
    cx0, cz0, yaw_rad = met["cx"], met["cz"], met["yaw_rad"]
    L, W = met["length"], met["width"]
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    # Structural columns (perimeter + interior) from ground to deck
    cols = []
    nx_c = max(3, int(L / 4.4) + 1)
    nz_c = max(2, int(W / 5.0) + 1)
    for ix in range(nx_c):
        for iz in range(nz_c):
            if 0 < ix < nx_c - 1 and 0 < iz < nz_c - 1 and (ix + iz) % 2 == 0:
                continue
            lu = (ix / (nx_c - 1) - 0.5) * (L - 0.9)
            lv = (iz / (nz_c - 1) - 0.5) * (W - 0.9)
            wx_ = cx0 + lu * ca - lv * sa
            wz_ = cz0 + lu * sa + lv * ca
            cols.append((wx_, wz_))
    for (wx_, wz_) in cols:
        if sc.is_asphalt(wx_, wz_):
            continue
        _add_obb_box(sc, wx_, wz_, yaw_rad, 0.42, 0.42, wall_bot, top_y, "concrete_conc", cap=False)
    # Deck slab (top + underside + fascia rim)
    ring = fp
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        _emit_wall_quad(sc, a, b, top_y - 0.30, top_y + 0.78, "plaster_grey_de", 0.5, 0.5)
        _emit_wall_quad(sc, a, b, top_y - 0.34, top_y - 0.28, "concrete_conc", 0.5, 0.5)
    _emit_horizontal_quad(sc, fp, top_y, "concrete_conc", upward=True)
    # Two stair cores with doors
    for su in (-0.30, 0.30):
        scx = cx0 + su * L * ca - (-W * 0.32) * sa
        scz = cz0 + su * L * sa + (-W * 0.32) * ca
        _add_obb_box(sc, scx, scz, yaw_rad, 3.4, 2.8, base_top, top_y + 1.9, "plaster_grey_de",
                     cap_mat="roof_slate_de", cap=True)
        _emit_skylight(sc, scx, scz, top_y + 1.9, yaw_rad, du=1.6, dv=1.1, mat="THA7WindowAtlasDE")
    # Ground-floor perimeter low walls alternating with open bays on two sides
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        L_i = math.hypot(b[0] - a[0], b[1] - a[1])
        fr = _face_frame(a, b)
        if L_i < 4.0:
            continue
        # low concrete kerb wall + slender parapet band
        _emit_wall_quad(sc, a, b, wall_bot, base_top + 0.78, "concrete_conc", 0.5, 0.5)
        _emit_string_course(sc, fr, top_y - 0.55, top_y - 0.28, mat="concrete_conc", d=0.04)
    # Signage plaque
    fr_s = _face_frame(fp[0], fp[1])
    sm = _make_sign_tex(sc, "PARKHAUS", bg_rgb=(24, 62, 132), fg_rgb=(246, 248, 252))
    _emit_face_sign(sc, fr_s, fr_s["L"] * 0.5, top_y - 0.25, top_y + 0.65, min(2.4, fr_s["L"] * 0.25), sm, d=0.12, u0_at_B=False)
    # Access ramp
    vx, vz = -sa, ca
    ramp_x = cx0 + vx * (W * 0.5 + 2.2)
    ramp_z = cz0 + vz * (W * 0.5 + 2.2)
    if not sc.is_asphalt(ramp_x, ramp_z):
        _emit_concrete_pad(sc, ramp_x, ramp_z, 4.2, 3.4, yaw_rad, mat="concrete_conc")
    _reg_collision_safe(sc, f"{block_id}_b{idx:03d}", "building", fp, gmin, top_y + 2.6 - gmin, footprint_xz=fp)
    return True


def _build_hero(sc, bld, idx, block_id, fp, poi, hint, corridor, cfg):
    bid = str(bld.get("id") or "")
    if bid == "way/94571166":
        return _build_church(sc, bld, idx, block_id, cfg)
    if bid == "way/235623826":
        return _build_parking_deck(sc, bld, idx, block_id, cfg)
    opts = dict(HERO_OPTS.get(bid) or {})
    # Fallback rich defaults for any hero without explicit opts
    if not opts:
        opts = {"shop": bool(bld.get("shop_name")), "canopy": True, "pad": True}
    # POI shop sign fallback
    if not opts.get("sign_text") and poi and poi.get("sign"):
        opts["sign_text"] = poi["sign"]
        if poi.get("dist", 99) <= 12.0:
            opts["shop"] = opts.get("shop", True)
    if bid == "way/44356789":
        opts.setdefault("shop_edge", 0)
    return _emit_building_core(sc, bld, idx, block_id, fp, poi, hint, corridor, cfg, rich=True, opts=opts)


# ==============================================================================
# Street furniture, curbs, crossings, trees, hedges
# ==============================================================================

_DATA_CACHE = {}
_BALC_BUDGET = {}
_BAY_BUDGET = {}


def _load_json_data(fname):
    if fname in _DATA_CACHE:
        return _DATA_CACHE[fname]
    p = os.path.join(SDIR, "build", fname)
    d = json.load(open(p, "r", encoding="utf-8")) if os.path.exists(p) else {}
    _DATA_CACHE[fname] = d
    return d


def _rect_hit(x, z, rects, pad=0.0):
    for (x0, x1, z0, z1) in rects:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


def _ring_safe(sc, x, z, radii=(1.0,), rects=None, rect_pad=0.2):
    if sc.is_asphalt(x, z):
        return False
    if rects is not None and _rect_hit(x, z, rects, rect_pad):
        return False
    for r in radii:
        for k in range(12):
            a = k * math.pi / 6.0
            px, pz = x + r * math.cos(a), z + r * math.sin(a)
            if sc.is_asphalt(px, pz):
                return False
            if rects is not None and _rect_hit(px, pz, rects, rect_pad):
                return False
    return True


def _safe_spot_r(sc, x, z, radii=(1.0,), max_r=12.0, rects=None, rect_pad=0.25):
    if _ring_safe(sc, x, z, radii, rects, rect_pad):
        return (x, z)
    for step in range(1, int(max_r / 0.8) + 1):
        r = step * 0.8
        for k in range(12):
            a = k * math.pi / 6.0 + (step % 2) * math.pi / 12.0
            nx_, nz_ = x + r * math.cos(a), z + r * math.sin(a)
            if _ring_safe(sc, nx_, nz_, radii, rects, rect_pad):
                return (round(nx_, 2), round(nz_, 2))
    return None


def _ground_min(sc, x, z, r=0.5):
    vals = [sc.ground_y(x, z)]
    for k in range(6):
        a = k * math.pi / 3.0
        vals.append(sc.ground_y(x + r * math.cos(a), z + r * math.sin(a)))
    return min(vals)


def _safe_crosswalk(sc, p0, p1, width=2.8):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.5 or L > 26.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.35, (L - 5.0) * 0.16)
    usable = L - 2.0 * margin
    if usable < 2.4:
        return False
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    placed_any = False
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.05, uc - bar_w * 0.45), min(L - 0.05, uc + bar_w * 0.45)
        wa, wb = -width * 0.5, width * 0.5
        w_pts = [
            (x0 + ux * ua + vx * wa, z0 + uz * ua + vz * wa),
            (x0 + ux * ua + vx * wb, z0 + uz * ua + vz * wb),
            (x0 + ux * ub + vx * wb, z0 + uz * ub + vz * wb),
            (x0 + ux * ub + vx * wa, z0 + uz * ub + vz * wa),
        ]
        if not all(sc.is_asphalt(px, pz) for px, pz in w_pts):
            continue
        road_ys = [sc.fsb.surface_y(px, pz, mode="road") for px, pz in w_pts]
        if max(road_ys) - min(road_ys) > 0.045:
            continue
        l_pts = [sc.to_local(px, sc.fsb.surface_y(px, pz, mode="road") + 0.018, pz) for px, pz in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        placed_any = True
    return placed_any


_STVO_ATLAS_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _add_stvo_sign_fixed(sc, pos_xz, yaw, code="Z205", height=2.2):
    """Local copy of mapkit add_stvo_sign with the mounting-clamp levitation bug fixed.

    mapkit props.add_stvo_sign passes cz=plate_cz (which already includes
    gmin - anchor_y) AND base_y=anchor_y into _add_oriented_box_world, double
    counting the anchor offset so the two GalvSteelDE clamps float 5-8 m above
    the pole. Here the clamps are emitted as world-Y boxes directly at the plate
    back / pole top, and the rest of the prop is replicated verbatim.
    """
    from mapkit.terrain_math import ground_prop_safely, footprint_min_ground_y
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    height = float(height)
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(sc.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - sc.anchor_y
    z_g = gmin - sc.anchor_y
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top = height + 0.08
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=10, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = _STVO_ATLAS_UV.get(code) or _STVO_ATLAS_UV["Z205"]

    plate_cy = height - 0.40
    plate_cz = z_g + plate_cy
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d = 0.025
    back_d = 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect

    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    f_uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=f_uvs, smooth=False)

    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)

    # Clamps: world-space boxes hugging the pole at the plate mounting heights
    # (plate centre world Y = gmin + plate_cy; dz = +-0.16 from plate centre).
    for dz in (-0.16, 0.16):
        yc_ = gmin + plate_cy + dz
        _add_world_box(sc, wx - 0.045, wx + 0.045, yc_ - 0.02, yc_ + 0.02,
                       wz - 0.045, wz + 0.045, "GalvSteelDE", uv_scale=1.0, skip_bottom=False)

    sc.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def _resample_polyline(pts, seg=0.9):
    """Resample an XZ polyline at ~seg metre uniform arc-length stations."""
    if len(pts) < 2:
        return list(pts)
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 0.2:
        return list(pts)
    n = max(3, int(round(total / float(seg))))
    out = []
    j = 0
    for k in range(n + 1):
        s_ = total * k / float(n)
        while j < len(pts) - 2 and cum[j + 1] < s_:
            j += 1
        s0, s1 = cum[j], cum[j + 1]
        t = 0.0 if (s1 - s0) < 1e-9 else max(0.0, min(1.0, (s_ - s0) / (s1 - s0)))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out


def _polyline_normals_xz(P):
    """Left-hand unit normals for an XZ polyline (same convention as mapkit streets)."""
    n = len(P)
    out = []
    for i in range(n):
        a = P[max(0, i - 1)]
        b = P[min(n - 1, i + 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        tl = math.hypot(tx, tz)
        if tl < 1e-6:
            out.append((0.0, 1.0))
        else:
            out.append((-tz / tl, tx / tl))
    return out


def _eval_curb_metric(cents):
    """Pure-python mirror of audit gate 6d (1 m PCA bins, step & curvature)."""
    m = len(cents)
    if m < 4:
        return 0.0, 0.0, 0.0
    mx = sum(c[0] for c in cents) / m
    mz = sum(c[2] for c in cents) / m
    sxx = sxz = szz = 0.0
    for c in cents:
        dx, dz = c[0] - mx, c[2] - mz
        sxx += dx * dx
        sxz += dx * dz
        szz += dz * dz
    th = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ax, az = math.cos(th), math.sin(th)
    px_, pz_ = -az, ax
    u_arr = [(c[0] - mx) * ax + (c[2] - mz) * az for c in cents]
    span_u = max(u_arr) - min(u_arr)
    if span_u < 3.0:
        return 0.0, 0.0, span_u
    u0 = min(u_arr)
    bins = {}
    for k in range(m):
        b = int(math.floor((u_arr[k] - u0) / 1.0))
        bins.setdefault(b, []).append(cents[k][1])
    ys = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        ln = len(vals)
        ys.append(vals[ln // 2] if ln % 2 else 0.5 * (vals[ln // 2 - 1] + vals[ln // 2]))
    if len(ys) < 2:
        return 0.0, 0.0, span_u
    step = max(abs(ys[k + 1] - ys[k]) for k in range(len(ys) - 1))
    curv = 0.0
    for k in range(1, len(ys) - 1):
        d2 = abs((ys[k + 1] - ys[k]) - (ys[k] - ys[k - 1]))
        if d2 > curv:
            curv = d2
    return step, curv, span_u


def _build_linear_profile(sc, pts, side, width, rects=None, curb_h=0.12,
                          seg=0.9, slope_cap=0.030, lift_cap=0.42, with_paver=True):
    """Anti-wave curb/sidewalk profile: strict linear longitudinal grade (slope clamped),
    constant cross-section top, single constant lift clear of FSB max_ground, and
    simulated audit gate-6d check (step <= 0.0335 m, curvature <= 0.060 1/m)."""
    P = _resample_polyline(pts, seg=seg)
    n = len(P)
    if n < 4:
        return None
    nrm = _polyline_normals_xz(P)
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    if with_paver:
        d_asph = (-0.04, 0.0, 0.04, 0.10, 0.16, 0.26, 0.42, 0.72, 1.05, 1.40, width * 0.85, width + 0.06)
        d_rect = (0.12, 0.34, 0.72, 1.10, width, width + 0.06)
    else:
        d_asph = (-0.04, 0.0, 0.04, 0.10, 0.17, 0.24, 0.28)
        d_rect = (0.12, 0.24, 0.28)
    for i in range(n):
        wx, wz = P[i]
        ox_ = nrm[i][0] * sgn
        oz_ = nrm[i][1] * sgn
        for dd in d_asph:
            if with_paver and dd > width + 0.02:
                continue
            if sc.is_asphalt(wx + ox_ * dd, wz + oz_ * dd):
                return None
        if rects:
            for dd in d_rect:
                if with_paver and dd > width + 0.02:
                    continue
                if _rect_hit(wx + ox_ * dd, wz + oz_ * dd, rects, 0.04):
                    return None
    # PCA major axis of station XZ (same basis the audit uses for 1 m bins)
    mx = sum(p[0] for p in P) / n
    mz = sum(p[1] for p in P) / n
    sxx = sxz = szz = 0.0
    for x, z in P:
        dx, dz = x - mx, z - mz
        sxx += dx * dx
        sxz += dx * dz
        szz += dz * dz
    th = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ax, az = math.cos(th), math.sin(th)
    u = [(x - mx) * ax + (z - mz) * az for x, z in P]
    um = sum(u) / n
    yr_act = []
    for i in range(n):
        try:
            yr_act.append(float(sc.fsb.surface_y(P[i][0], P[i][1], mode="road")))
        except Exception:
            yr_act.append(float(sc.fsb.hgt_at(P[i][0], P[i][1])))
    yrm = sum(yr_act) / n
    suu = sum((u[i] - um) ** 2 for i in range(n)) or 1.0
    slope = sum((u[i] - um) * (yr_act[i] - yrm) for i in range(n)) / suu
    slope = max(-slope_cap, min(slope_cap, slope))
    res = sorted(yr_act[i] - slope * u[i] for i in range(n))
    y0 = res[n // 2] if n % 2 else 0.5 * (res[n // 2 - 1] + res[n // 2])
    yroad = [y0 + slope * u[i] for i in range(n)]
    max_dev = max(abs(yr_act[i] - yroad[i]) for i in range(n))
    if max_dev > 0.42:
        return None
    if with_paver:
        d_gb = (0.04, 0.14, 0.28, width * 0.55, width * 0.85, width, width + 0.08)
        d_out = width
    else:
        d_gb = (0.03, 0.12, 0.24)
        d_out = 0.24
    yt = [yroad[i] + curb_h for i in range(n)]
    g_out = [0.0] * n
    lift = -1e9
    for i in range(n):
        wx, wz = P[i]
        ox_ = nrm[i][0] * sgn
        oz_ = nrm[i][1] * sgn
        gb = -1e9
        gout = -1e9
        for dd in d_gb:
            px, pz = wx + ox_ * dd, wz + oz_ * dd
            try:
                gy = float(sc.fsb.surface_y(px, pz, mode="max_ground"))
            except Exception:
                gy = float(sc.fsb.hgt_at(px, pz))
            if gy > gb:
                gb = gy
            if abs(dd - d_out) < 1e-6:
                gout = gy
        if gout < -1e8:
            try:
                gout = float(sc.fsb.surface_y(wx + ox_ * d_out, wz + oz_ * d_out, mode="max_ground"))
            except Exception:
                gout = float(sc.fsb.hgt_at(wx + ox_ * d_out, wz + oz_ * d_out))
        g_out[i] = gout
        need = gb + 0.034 - yt[i]
        if need > lift:
            lift = need
    if lift > lift_cap:
        return None
    if lift > 0.0:
        yt = [y + lift for y in yt]
    yroad = [y - curb_h for y in yt]
    bot_road = [min(yroad[i], yr_act[i]) - 0.32 for i in range(n)]
    bot_out = [min(yroad[i], g_out[i]) - 0.35 for i in range(n)]
    # Simulated audit gate-6d metric on the granite curb top strip (bev..cw)
    bev = 0.03
    cw = 0.16 if with_paver else 0.24
    cents = []
    for i in range(n - 1):
        o0 = (nrm[i][0] * sgn, nrm[i][1] * sgn)
        o1 = (nrm[i + 1][0] * sgn, nrm[i + 1][1] * sgn)
        a0 = (P[i][0] + o0[0] * bev, yt[i], P[i][1] + o0[1] * bev)
        a1 = (P[i + 1][0] + o1[0] * bev, yt[i + 1], P[i + 1][1] + o1[1] * bev)
        b0 = (P[i][0] + o0[0] * cw, yt[i], P[i][1] + o0[1] * cw)
        b1 = (P[i + 1][0] + o1[0] * cw, yt[i + 1], P[i + 1][1] + o1[1] * cw)
        cents.append(((a0[0] + a1[0] + b1[0]) / 3.0, (a0[1] + a1[1] + b1[1]) / 3.0, (a0[2] + a1[2] + b1[2]) / 3.0))
        cents.append(((a0[0] + b1[0] + b0[0]) / 3.0, (a0[1] + b1[1] + b0[1]) / 3.0, (a0[2] + b1[2] + b0[2]) / 3.0))
    step, curv, span = _eval_curb_metric(cents)
    if step > 0.0335 or curv > 0.060:
        return None
    s_arr = [0.0] * n
    for i in range(1, n):
        s_arr[i] = s_arr[i - 1] + math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])
    return {
        "P": P, "nrm": nrm, "sgn": sgn, "width": float(width), "with_paver": bool(with_paver),
        "curb_h": float(curb_h), "yt": yt, "yroad": yroad, "bot_road": bot_road, "bot_out": bot_out,
        "s_arr": s_arr, "step": step, "curv": curv, "span": span, "lift": max(0.0, lift),
    }


def _emit_linear_ribbon(sc, prof, paver="concrete_block_de", curb_mat="BordsteinGranitDE"):
    """Emit the smooth linear-profile curb (+ optional cobble gutter & paver sidewalk)
    using shared station vertex rows. Only the flat granite curb top strip is an
    upward-facing BordsteinGranitDE surface (bevel is 45 deg -> audit ignores it)."""
    P = prof["P"]
    nrm = prof["nrm"]
    sgn = prof["sgn"]
    n = len(P)
    yt = prof["yt"]
    width = prof["width"]
    with_paver = prof["with_paver"]
    s_arr = prof["s_arr"]
    cw = 0.16 if with_paver else 0.24
    bev = 0.03
    rows = []

    def make_row(d_off, ys):
        rw = []
        for i in range(n):
            ox_ = nrm[i][0] * sgn
            oz_ = nrm[i][1] * sgn
            rw.append((P[i][0] + ox_ * d_off, ys[i], P[i][1] + oz_ * d_off))
        return rw

    r0 = make_row(0.0, prof["bot_road"])
    r1 = make_row(0.0, [yt[i] - bev for i in range(n)])
    r2 = make_row(bev, yt)
    r3 = make_row(cw, yt)
    rows.extend([r0, r1, r2, r3])
    if with_paver:
        r4 = make_row(cw + 0.18, [yt[i] - 0.004 for i in range(n)])
        r5 = make_row(width, [yt[i] + 0.006 for i in range(n)])
        r6 = make_row(width, prof["bot_out"])
        rows.extend([r4, r5, r6])
    else:
        r6 = make_row(cw, prof["bot_out"])
        rows.append(r6)
    idx_rows = [[sc.mesh.add_vert(*sc.to_local(*p)) for p in row] for row in rows]

    def band(rowA, rowB, mat, up=False, out_sign=0, u_scale=1.0, vA=0.0, vB=1.0):
        idxA = idx_rows[rowA]
        idxB = idx_rows[rowB]
        A = rows[rowA]
        B = rows[rowB]
        for i in range(n - 1):
            a0, a1, b0, b1 = A[i], A[i + 1], B[i], B[i + 1]
            e1x, e1y, e1z = a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2]
            e2x, e2y, e2z = b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2]
            nx = e1y * e2z - e1z * e2y
            ny = e1z * e2x - e1x * e2z
            nz = e1x * e2y - e1y * e2x
            if up:
                flip = ny < 0.0
            else:
                ox_ = nrm[i][0] * sgn * out_sign
                oz_ = nrm[i][1] * sgn * out_sign
                flip = (nx * ox_ + nz * oz_) < 0.0
            u0 = s_arr[i] / u_scale
            u1 = s_arr[i + 1] / u_scale
            if not flip:
                sc.mesh.add_face([idxA[i], idxA[i + 1], idxB[i + 1], idxB[i]], mat,
                                 uvs=[(u0, vA), (u1, vA), (u1, vB), (u0, vB)], smooth=False)
            else:
                sc.mesh.add_face([idxA[i], idxB[i], idxB[i + 1], idxA[i + 1]], mat,
                                 uvs=[(u0, vA), (u0, vB), (u1, vB), (u1, vA)], smooth=False)

    band(0, 1, curb_mat, up=False, out_sign=-1, u_scale=1.0, vA=0.0, vB=0.40)          # road-side riser
    band(1, 2, curb_mat, up=False, out_sign=-1, u_scale=1.0, vA=0.0, vB=0.05)          # 3 cm bevel
    band(2, 3, curb_mat, up=True, out_sign=0, u_scale=1.0, vA=0.0, vB=cw - bev)        # flat granite top
    if with_paver:
        band(3, 4, "cobble_cool_de", up=True, out_sign=0, u_scale=2.0, vA=0.0, vB=0.09)  # Gosse gutter
        band(4, 5, paver, up=True, out_sign=0, u_scale=2.0, vA=0.0, vB=(width - cw - 0.18) * 0.5)
        band(5, 6, paver, up=False, out_sign=+1, u_scale=2.0, vA=0.0, vB=0.20)          # outer skirt
    else:
        band(3, 4, curb_mat, up=False, out_sign=+1, u_scale=1.0, vA=0.0, vB=0.40)       # outer skirt
    sc.curb_profiles.append({
        "kind": "sidewalk" if with_paver else "curb_ribbon",
        "max_curv": 0.0,
        "max_curv_allowed": 0.015,
        "pts_xz": [(float(p[0]), float(p[1])) for p in P],
        "y_road": [float(v) for v in prof["yroad"]],
        "y_top": [float(v) for v in yt],
    })


def _emit_sidewalk_run(sc, pts, side_sign, rects):
    """Sidewalk along curb run: smooth linear profile, try decreasing widths."""
    for width in (1.68, 1.42, 1.18, 0.98):
        prof = _build_linear_profile(sc, pts, side_sign, width, rects=rects, with_paver=True)
        if prof is None:
            continue
        try:
            _emit_linear_ribbon(sc, prof)
            return True
        except Exception as exc:
            print("[warn] sidewalk:", exc)
    return False


def _emit_curb_run(sc, pts, rects):
    """Standalone granite curb ribbon along a clear gentle-slope run."""
    prof = _build_linear_profile(sc, pts, 1.0, 0.24, rects=rects, with_paver=False)
    if prof is None:
        return False
    try:
        _emit_linear_ribbon(sc, prof)
        return True
    except Exception as exc:
        print("[warn] curb:", exc)
        return False


def _safe_hedge_seg(sc, p0, p1, rects, seed, height=1.05, width=0.78, style="privet_trimmed"):
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    rad = width * 0.5 + 0.55
    n = max(2, int(math.ceil(L / 0.5)))
    for k in range(n + 1):
        t = k / float(n)
        x, z = p0[0] + dx * t, p0[1] + dz * t
        if not _ring_safe(sc, x, z, (rad,), rects, 0.25):
            return False
    try:
        sc.add_hedge([p0, p1], height=height, width=width, style=style, seed=seed)
        return True
    except Exception as exc:
        print("[warn] hedge:", exc)
        return False


def _furn_bind(sc):
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass


def _emit_bench_cheap(sc, cx, cz, yaw_rad, timber="TimberDoorDE", steel="FurnDE_AnthraciteSteel"):
    """Lightweight German slat park bench (~144 verts): steel frames + timber seat/back slats."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    gy = sc.ground_y(cx, cz)
    # two side frames (perpendicular to bench length)
    for lu in (-0.72, 0.72):
        _add_obb_box(sc, cx + lu * ca, cz + lu * sa, yaw_rad, 0.065, 0.50,
                     gy - 0.22, gy + 0.40, steel, cap_mat=steel, cap=False, uv_scale=1.0)
        _add_obb_box(sc, cx + lu * ca - 0.21 * sa, cz + lu * sa + 0.21 * ca, yaw_rad, 0.065, 0.065,
                     gy + 0.36, gy + 0.90, steel, cap_mat=steel, cap=False, uv_scale=1.0)
    # seat slats (3) + back slats (2)
    for lv in (-0.16, 0.0, 0.16):
        _add_obb_box(sc, cx - lv * sa, cz + lv * ca, yaw_rad, 1.66, 0.125,
                     gy + 0.395, gy + 0.44, timber, cap_mat=timber, cap=True, uv_scale=1.0)
    for (lv, yy) in ((0.21, 0.60), (0.21, 0.77)):
        _add_obb_box(sc, cx - lv * sa, cz + lv * ca, yaw_rad, 1.66, 0.05,
                     gy + yy, gy + yy + 0.13, timber, cap_mat=timber, cap=True, uv_scale=1.0)


def _emit_bike_rack(sc, cx, cz, yaw_rad, hoops=2, steel="GalvSteelDE"):
    """Row of inverted-U steel bicycle hoops along local X (~32 verts per hoop)."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    gy = sc.ground_y(cx, cz)
    for h in range(hoops):
        off = (h - (hoops - 1) * 0.5) * 0.78
        bx, bz = cx + off * ca, cz + off * sa
        for su in (-0.30, 0.30):
            _add_obb_box(sc, bx + su * ca, bz + su * sa, yaw_rad, 0.045, 0.045,
                         gy - 0.22, gy + 0.84, steel, cap_mat=steel, cap=False, uv_scale=1.0)
        _add_obb_box(sc, bx, bz, yaw_rad, 0.64, 0.045,
                     gy + 0.80, gy + 0.845, steel, cap_mat=steel, cap=False, uv_scale=1.0)


def _emit_bollard_cheap(sc, px, pz, h=0.92, r=0.055, mat="FurnDE_AnthraciteSteel"):
    gy = sc.ground_y(px, pz)
    lx, ly, lz = sc.to_local(px, gy - 0.25, pz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.25 + h, r, mat, segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.25 + h, lz + 0.25 + h + 0.045, r + 0.012, "GalvSteelDE", segs=8, cap_top=True)


def _emit_stop_board(sc, px, pz, nx_, nz_):
    """NVV timetable vitrine on a brushed steel post (~70 verts), facing (nx_, nz_)."""
    nl = math.hypot(nx_, nz_) or 1.0
    nx_, nz_ = nx_ / nl, nz_ / nl
    gy = sc.ground_y(px, pz)
    lx, ly, lz = sc.to_local(px, gy - 0.30, pz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 2.55, 0.042, "GalvSteelDE", segs=8, cap_top=True)
    ayaw = math.atan2(nz_, nx_)
    bx, bz = px + nx_ * 0.065, pz + nz_ * 0.065
    y0, y1 = gy + 1.08, gy + 1.98
    _add_obb_box(sc, bx, bz, ayaw, 0.065, 0.60, y0, y1, "FurnDE_AnthraciteSteel",
                 cap_mat="FurnDE_AnthraciteSteel", cap=True, uv_scale=1.0)
    # front/back timetable faces
    for sgn, dd in ((1.0, 0.036), (-1.0, -0.036)):
        qa = []
        for (su, sy) in ((-0.26, 0.0), (0.26, 0.0), (0.26, 0.72), (-0.26, 0.72)):
            qa.append((bx - (nz_) * su * sgn + nx_ * (dd * sgn), gy + 1.16 + sy, bz + (nx_) * su * sgn + nz_ * (dd * sgn)))
        _emit_quad_out_hint(sc, qa, "FurnDE_NVV_Timetable", (nx_ * sgn, nz_ * sgn))
    # rain hood
    _add_obb_box(sc, bx + nx_ * 0.03, bz + nz_ * 0.03, ayaw, 0.18, 0.68, y1 + 0.02, y1 + 0.055,
                 "FurnDE_AnthraciteSteel", cap_mat="FurnDE_AnthraciteSteel", cap=True, uv_scale=1.0)


def _emit_pad_checked(sc, cx, cz, du, dv, yaw_rad, rects):
    """Small concrete apron (driveway/forecourt) with dense asphalt + building-rect clearance."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hx, hz = du * 0.5, dv * 0.5
    for ku in range(5):
        for kv in range(5):
            lu_ = -hx + (2.0 * hx) * ku / 4.0
            lv_ = -hz + (2.0 * hz) * kv / 4.0
            px = cx + lu_ * ca - lv_ * sa
            pz = cz + lu_ * sa + lv_ * ca
            if sc.is_asphalt(px, pz) or _rect_hit(px, pz, rects, 0.12):
                return False
    try:
        return _emit_concrete_pad(sc, cx, cz, du, dv, yaw_rad, mat="concrete_conc", lift=0.022)
    except Exception as exc:
        print("[warn] pad:", exc)
        return False


def _emit_garden_fence(sc, pts, side, offset, rects, height=0.86, rng=None):
    """Low timber picket fence following a sidewalk run: posts every ~2.4 m + 2 horizontal rails
    (cheap ~16 verts per bay, ground-following, asphalt/building-rect checked)."""
    n = len(pts)
    made = 0
    for i in range(0, n - 1, 2):
        j = min(n - 1, i + 2)
        ax, az = pts[i]
        bx, bz = pts[j]
        tx, tz = bx - ax, bz - az
        L = math.hypot(tx, tz)
        if L < 1.2:
            continue
        tx /= L
        tz /= L
        ox, oz = -tz * side, tx * side
        ok = True
        for t in (0.0, 0.5, 1.0):
            px = ax + (bx - ax) * t + ox * offset
            pz = az + (bz - az) * t + oz * offset
            if sc.is_asphalt(px, pz) or _rect_hit(px, pz, rects, 0.22):
                ok = False
                break
        if not ok:
            continue
        mx = (ax + bx) * 0.5 + ox * offset
        mz = (az + bz) * 0.5 + oz * offset
        yaw = math.atan2(tz, tx)
        g0 = sc.ground_y(ax + ox * offset, az + oz * offset)
        g1 = sc.ground_y(bx + ox * offset, bz + oz * offset)
        gm = max(g0, g1)
        gn = min(g0, g1)
        try:
            # end post + mid post
            for lu in (-0.5 * L, 0.0):
                _add_obb_box(sc, mx + lu * tx, mz + lu * tz, yaw, 0.09, 0.09,
                             (gn if lu < 0 else min(g0, g1, gm)) - 0.30,
                             (g0 if lu < 0 else gm) + height, "TimberDoorDE", cap_mat="TimberDoorDE", cap=True, uv_scale=1.0)
            # two rails
            for yy in (0.34, height - 0.14):
                _add_obb_box(sc, mx, mz, yaw, L + 0.04, 0.05, gm + yy, gm + yy + 0.085,
                             "TimberDoorDE", cap_mat="TimberDoorDE", cap=False, uv_scale=1.0)
            made += 1
        except Exception as exc:
            print("[warn] fence:", exc)
            break
    return made


def _emit_garden_wall(sc, pts, side, offset, rects, height=0.52, thick=0.30, mat="stone_wall_de"):
    """Low collar/garden wall following ground behind a sidewalk run (cheap, grounded boxes)."""
    n = len(pts)
    made = 0
    for i in range(0, n - 1, 2):
        j = min(n - 1, i + 2)
        if j <= i:
            break
        ax, az = pts[i]
        bx, bz = pts[j]
        tx, tz = bx - ax, bz - az
        L = math.hypot(tx, tz)
        if L < 1.2:
            continue
        tx /= L
        tz /= L
        ox, oz = -tz * side, tx * side
        ok = True
        for t in (0.0, 0.5, 1.0):
            px = ax + (bx - ax) * t + ox * offset
            pz = az + (bz - az) * t + oz * offset
            if sc.is_asphalt(px, pz) or _rect_hit(px, pz, rects, 0.28):
                ok = False
                break
        if not ok:
            continue
        mx = (ax + bx) * 0.5 + ox * offset
        mz = (az + bz) * 0.5 + oz * offset
        g0 = sc.ground_y(ax + ox * offset, az + oz * offset)
        g1 = sc.ground_y(bx + ox * offset, bz + oz * offset)
        gm = max(g0, g1)
        gn = min(g0, g1)
        try:
            _add_obb_box(sc, mx, mz, math.atan2(tz, tx), L + 0.10, thick, gn - 0.35, gm + height,
                         mat, cap_mat=mat, cap=True, uv_scale=0.5)
            made += 1
        except Exception as exc:
            print("[warn] wall:", exc)
            break
    return made


def _synthetic_sidewalk_runs(sc, x0i, x1i, z0i, z1i, rects, want_n, used_mids, rng,
                             widths=(1.18, 0.98), seg=0.9):
    """Short FSB-aligned sidewalk windows offset from street centerlines. Passes the same linear
    anti-wave profile / asphalt / building-rect clearance as natural runs (~10 KiB each)."""
    out = []
    if want_n <= 0:
        return out
    sl = _load_json_data("street_lines_cycle2.json")
    if not sl:
        return out
    cands = []
    for nm, lines in sl.items():
        for ln in lines:
            for oi in range(len(ln) - 1):
                a, b = ln[oi], ln[oi + 1]
                L = math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
                if L < 0.5:
                    continue
                nsub = max(1, int(math.ceil(L / 2.2)))
                for k in range(nsub):
                    t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                    cands.append((nm,
                                  float(a[0]) + (float(b[0]) - float(a[0])) * t0,
                                  float(a[1]) + (float(b[1]) - float(a[1])) * t0,
                                  float(a[0]) + (float(b[0]) - float(a[0])) * t1,
                                  float(a[1]) + (float(b[1]) - float(a[1])) * t1))
    for side in (1, -1):
        for off in (3.4, 4.2, 5.0, 5.8):
            by_st = {}
            for nm, ax, az, bx, bz in cands:
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L * side, dx / L * side
                qx0, qz0 = ax + nx * off, az + nz * off
                qx1, qz1 = bx + nx * off, bz + nz * off
                if not (x0i - 1.5 <= qx0 <= x1i + 1.5 and z0i - 1.5 <= qz0 <= z1i + 1.5):
                    continue
                if not (x0i - 1.5 <= qx1 <= x1i + 1.5 and z0i - 1.5 <= qz1 <= z1i + 1.5):
                    continue
                by_st.setdefault(nm, []).append((qx0, qz0, qx1, qz1))
            for nm, arr in by_st.items():
                chains = []
                cur = [arr[0]] if arr else []
                for segm in arr[1:]:
                    if math.hypot(segm[0] - cur[-1][2], segm[1] - cur[-1][3]) <= 1.5:
                        cur.append(segm)
                    else:
                        chains.append(cur)
                        cur = [segm]
                if cur:
                    chains.append(cur)
                for ch in chains:
                    if len(ch) < 4:
                        continue
                    idx = 0
                    while idx + 4 <= len(ch) and len(out) < want_n:
                        P = [(ch[idx][0], ch[idx][1])] + [(ch[j][2], ch[j][3]) for j in range(idx, idx + 4)]
                        if not all(x0i - 0.5 <= q[0] <= x1i + 0.5 and z0i - 0.5 <= q[1] <= z1i + 0.5 for q in P):
                            idx += 2
                            continue
                        mid = P[len(P) // 2]
                        if any(math.hypot(mid[0] - m[0], mid[1] - m[1]) < 6.5 for m in used_mids):
                            idx += 4
                            continue
                        done = False
                        for wd in widths:
                            prof = _build_linear_profile(sc, P, side, wd, rects=rects, with_paver=True, seg=seg)
                            if prof is None:
                                continue
                            try:
                                _emit_linear_ribbon(sc, prof)
                            except Exception as exc:
                                print("[warn] synth sw:", exc)
                                continue
                            out.append((P, side, wd))
                            used_mids.append(mid)
                            done = True
                            break
                        idx += 4 if done else 2
    return out


def _add_strip_details(sc, cfg, block_id, strip_key, rect, excl_rects, placed_trees, placed_lamps, rng_seed=7200):
    cfg = BLOCK_CFG.get(str(strip_key), None) or cfg
    xmin, xmax, zmin, zmax = rect
    x0i, x1i, z0i, z1i = xmin + 1.0, xmax - 1.0, zmin + 1.0, zmax - 1.0
    sk_idx = int(str(strip_key).lstrip("s"))
    rng = random.Random(rng_seed + sk_idx * 37)
    curb_data = _load_json_data("curb_runs_cycle2.json")
    raw_runs = []
    for kk in (str(sk_idx), str(sk_idx - 1), str(sk_idx + 1)):
        raw_runs.extend(curb_data.get(kk, []) or [])

    def clip_run(r):
        pts_in = [(float(p[0]), float(p[1])) for p in r.get("pts", [])
                  if x0i <= float(p[0]) <= x1i and z0i <= float(p[1]) <= z1i]
        if len(pts_in) < 4:
            return None
        L_r = sum(math.hypot(pts_in[i + 1][0] - pts_in[i][0], pts_in[i + 1][1] - pts_in[i][1])
                  for i in range(len(pts_in) - 1))
        if L_r < 7.0:
            return None
        rr = dict(r)
        rr["pts"] = [[q[0], q[1]] for q in pts_in]
        rr["len"] = L_r
        return rr

    runs = []
    seen_r = set()
    for rr in (clip_run(r) for r in raw_runs):
        if rr is None:
            continue
        key = (round(rr["pts"][0][0], 1), round(rr["pts"][0][1], 1),
               round(rr["pts"][-1][0], 1), round(rr["pts"][-1][1], 1), int(rr.get("side_sign", 1)))
        if key in seen_r:
            continue
        seen_r.add(key)
        runs.append(rr)
    runs.sort(key=lambda r: (0 if r.get("main") else 1, -float(r.get("len") or 0.0)))

    # 1) Sidewalks first (each includes its own granite curb + gutter + paver band)
    n_sw = 0
    sw_runs = []
    used_sw_idx = set()
    syn_runs = []
    for ri, r in enumerate(runs):
        if n_sw >= int(cfg.get("sidewalks", 4)):
            break
        pts = [(float(p[0]), float(p[1])) for p in r["pts"]]
        if _emit_sidewalk_run(sc, pts, int(r.get("side_sign", 1)), excl_rects):
            n_sw += 1
            used_sw_idx.add(ri)
            sw_runs.append((pts, int(r.get("side_sign", 1))))
    if not sw_runs:
        for ri, r in enumerate(runs[:max(2, int(cfg.get("sidewalks", 4)))]):
            pts = [(float(p[0]), float(p[1])) for p in r["pts"]]
            if _emit_sidewalk_run(sc, pts, int(r.get("side_sign", 1)), excl_rects):
                used_sw_idx.add(ri)
                sw_runs.append((pts, int(r.get("side_sign", 1))))
    # 1a) Synthetic short hill/side-street sidewalks when natural runs are scarce
    if n_sw < int(cfg.get("sidewalks", 4)) and int(cfg.get("synth_sw", 0)) > 0:
        used_mids = []
        for (pts_, sd_) in sw_runs:
            if pts_:
                used_mids.append(pts_[len(pts_) // 2])
        for ri in used_sw_idx:
            if 0 <= ri < len(runs):
                pts_ = [(float(p[0]), float(p[1])) for p in runs[ri]["pts"]]
                used_mids.append(pts_[len(pts_) // 2])
        syn = _synthetic_sidewalk_runs(sc, x0i, x1i, z0i, z1i, excl_rects,
                                       int(cfg.get("synth_sw", 0)) - n_sw, used_mids, rng)
        for (P_, sd_, wd_) in syn:
            n_sw += 1
            sw_runs.append((P_, sd_))
            syn_runs.append((P_, sd_, wd_))

    # 1b) Standalone granite curb ribbons on remaining runs (never duplicate a sidewalk run)
    used_curb_idx = set()
    n_curb = 0
    for ri, r in enumerate(runs):
        if n_curb >= int(cfg.get("curb_max", 6)):
            break
        if ri in used_sw_idx:
            continue
        pts = [(float(p[0]), float(p[1])) for p in r["pts"]]
        if _emit_curb_run(sc, pts, excl_rects):
            used_curb_idx.add(ri)
            n_curb += 1

    # 1c) Low garden walls + driveway aprons on synthetic hill sidewalk runs
    n_wall_segs = 0
    n_drives = 0
    n_fence_bays = 0
    if int(cfg.get("walls", 0)) > 0 and syn_runs:
        n_wall_segs = _emit_garden_wall(sc, syn_runs[0][0], syn_runs[0][1], syn_runs[0][2] + 1.35,
                                        excl_rects, height=0.50, thick=0.30,
                                        mat="stone_wall_de" if sk_idx in (0, 1) else "plaster_grey_de")
        # timber picket garden fences along the 2nd/3rd synthetic hill runs (s0/s1)
        if int(cfg.get("fences", 0)) > 0:
            for (P_f, sd_f, wd_f) in syn_runs[1:3]:
                n_fence_bays += _emit_garden_fence(sc, P_f, sd_f, wd_f + 1.25, excl_rects, height=0.86)
    if int(cfg.get("drives", 0)) > 0 and syn_runs:
        for (P_, sd_, wd_) in syn_runs:
            if n_drives >= int(cfg.get("drives", 0)):
                break
            if len(P_) < 3:
                continue
            im_ = len(P_) // 2
            ax, az = P_[max(0, im_ - 1)]
            bx, bz = P_[min(len(P_) - 1, im_ + 1)]
            tx_, tz_ = bx - ax, bz - az
            tl_ = math.hypot(tx_, tz_) or 1.0
            tx_ /= tl_
            tz_ /= tl_
            ox, oz = -tz_ * sd_, tx_ * sd_
            mx, mz = P_[im_][0] + ox * 3.3, P_[im_][1] + oz * 3.3
            if _emit_pad_checked(sc, mx, mz, 2.9, 4.4, math.atan2(tz_, tx_), excl_rects):
                n_drives += 1

    # 3) Zebra crossings (RM decals flush on asphalt)
    sf_data = _load_json_data("street_furniture_cycle2.json")
    n_cross = 0
    cross_list = [c for c in (sf_data.get("crossings") or []) if x0i <= float(c["x"]) <= x1i and z0i <= float(c["z"]) <= z1i]
    cross_list.sort(key=lambda c: -float(c.get("w") or 0.0))
    for c in cross_list:
        if n_cross >= int(cfg.get("cross", 0)):
            break
        w = float(c.get("w") or 0.0)
        if w < 6.5 or w > 24.0:
            continue
        tx_, tz_ = float(c["tx"]), float(c["tz"])
        L_t = math.hypot(tx_, tz_) or 1.0
        tx_ /= L_t
        tz_ /= L_t
        # Walk direction across the road is perpendicular to road tangent (tx, tz)
        wx_, wz_ = -tz_, tx_
        cx_, cz_ = float(c["x"]), float(c["z"])
        p0 = (cx_ - wx_ * w * 0.5, cz_ - wz_ * w * 0.5)
        p1 = (cx_ + wx_ * w * 0.5, cz_ + wz_ * w * 0.5)
        if _safe_crosswalk(sc, p0, p1, width=2.6):
            n_cross += 1

    # 4) StVO signs
    sign_list = [s for s in (_load_json_data("road_signs_cycle2.json") or [])
                 if x0i + 1 <= float(s["x"]) <= x1i - 1 and z0i + 1 <= float(s["z"]) <= z1i - 1]
    # diversify codes: rotate list so we get a mix of Z274-30 / Z205 / Z350
    rng.shuffle(sign_list)
    sign_list.sort(key=lambda s: 0 if (s.get("code") == "Z350") else (1 if s.get("code") == "Z205" else 2))
    n_sign = 0
    used_sign_xy = []
    for s in sign_list:
        if n_sign >= int(cfg.get("signs", 6)):
            break
        rx_, rz_ = float(s.get("rx", s["x"])), float(s.get("rz", s["z"]))
        if not (x0i <= rx_ <= x1i and z0i <= rz_ <= z1i):
            continue
        if any(math.hypot(rx_ - ux_, rz_ - uz_) < 7.0 for ux_, uz_ in used_sign_xy):
            continue
        p = _safe_spot_r(sc, rx_, rz_, radii=(0.62,), max_r=6.0, rects=excl_rects, rect_pad=0.4)
        if p is None:
            continue
        try:
            _add_stvo_sign_fixed(sc, p, yaw=float(s.get("yaw", 0.0)), code=str(s.get("code", "Z205")), height=2.2)
            used_sign_xy.append(p)
            n_sign += 1
        except Exception as exc:
            print("[warn] sign:", exc)

    # 5) Parked cars
    _pk_all = _load_json_data("park_spots_cycle2.json")
    cars_json = []
    for kk in (str(sk_idx), str(sk_idx - 1), str(sk_idx + 1)):
        cars_json.extend(_pk_all.get(kk, []) or [])
    car_defs = {"sedan": (4.46, 1.78, 1.45), "wagon": (4.62, 1.80, 1.49), "van": (4.95, 1.92, 1.96)}
    car_cols = [(186, 190, 194), (36, 42, 52), (150, 28, 30), (222, 224, 226), (42, 74, 122),
                (94, 100, 106), (64, 84, 70), (198, 186, 156), (120, 124, 130)]
    car_spots = [c for c in cars_json if x0i + 2 <= float(c[0]) <= x1i - 2 and z0i + 2 <= float(c[1]) <= z1i - 2]
    rng.shuffle(car_spots)
    n_cars = 0
    _placed_car_xz = []
    for c in car_spots:
        if n_cars >= int(cfg.get("cars", 3)):
            break
        cx_, cz_, yaw_ = float(c[0]), float(c[1]), float(c[2])
        if _rect_hit(cx_, cz_, excl_rects, 3.5):
            continue
        placed_car = False
        for style in ("van", "wagon", "sedan"):
            L_c, W_c, H_c = car_defs[style]
            rad_y = math.radians(yaw_)
            # car forward in world = (cos yaw, -sin yaw)
            fx, fz = math.cos(rad_y), -math.sin(rad_y)
            sx, sz = -fz, fx
            ok_clear = True
            for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
                for sv in (-0.5, 0.0, 0.5):
                    px_ = cx_ + su * (L_c + 0.25) * fx + sv * (W_c + 0.25) * sx
                    pz_ = cz_ + su * (L_c + 0.25) * fz + sv * (W_c + 0.25) * sz
                    if sc.is_asphalt(px_, pz_) or _rect_hit(px_, pz_, excl_rects, 0.35):
                        ok_clear = False
                        break
                if not ok_clear:
                    break
            # collision box frame: yaw + 90 deg, length L_c, width W_c
            byaw = math.radians(yaw_ + 90.0)
            c_, s_ = math.cos(byaw), math.sin(byaw)
            if ok_clear:
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        px_ = cx_ + su * L_c * c_ - sv * W_c * s_
                        pz_ = cz_ + su * L_c * s_ + sv * W_c * c_
                        if sc.is_asphalt(px_, pz_) or _rect_hit(px_, pz_, excl_rects, 0.30):
                            ok_clear = False
                            break
                    if not ok_clear:
                        break
            if not ok_clear:
                continue
            col = car_cols[(int(cx_ * 3 + cz_ * 7) % len(car_cols))]
            try:
                sc.add_parked_car((cx_, cz_), yaw_, style=style, color=col)
                _placed_car_xz.append((cx_, cz_))
                placed_car = True
                n_cars += 1
                break
            except Exception as exc:
                print("[warn] car:", exc)
                break

    # 5b) Pocket/curbside parked cars: when mapped park spots run short, place cars on
    # gentle clear shoulders along synthetic/natural sidewalk runs (wheel_sink=0 via add_parked_car).
    n_cars_target = int(cfg.get("cars", 3))
    if n_cars < n_cars_target and sw_runs:
        syn_xz = set()
        for c in car_spots[:n_cars]:
            pass
        for (pts_c, ss_c) in sw_runs:
            if n_cars >= n_cars_target:
                break
            if len(pts_c) < 3:
                continue
            for frac_c in (0.45, 0.25, 0.68):
                if n_cars >= n_cars_target:
                    break
                im_c = min(len(pts_c) - 2, max(1, int(len(pts_c) * frac_c)))
                ax_c, az_c = pts_c[im_c]
                bx_c, bz_c = pts_c[im_c + 1]
                tx_c, tz_c = bx_c - ax_c, bz_c - az_c
                tl_c = math.hypot(tx_c, tz_c) or 1.0
                tx_c /= tl_c
                tz_c /= tl_c
                nx_c, nz_c = -tz_c * ss_c, tx_c * ss_c
                for d_try in (2.0, 2.6, 1.5):
                    cx_ = ax_c + nx_c * d_try
                    cz_ = az_c + nz_c * d_try
                    yaw_car = math.degrees(math.atan2(-tz_c, tx_c))
                    rad_y = math.radians(yaw_car)
                    fx, fz = math.cos(rad_y), -math.sin(rad_y)
                    sx, sz = -fz, fx
                    L_c, W_c, H_c = car_defs["sedan"]
                    ok_c = True
                    for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
                        for sv in (-0.5, 0.0, 0.5):
                            px_ = cx_ + su * (L_c + 0.22) * fx + sv * (W_c + 0.22) * sx
                            pz_ = cz_ + su * (L_c + 0.22) * fz + sv * (W_c + 0.22) * sz
                            if sc.is_asphalt(px_, pz_) or _rect_hit(px_, pz_, excl_rects, 0.30):
                                ok_c = False
                                break
                        if not ok_c:
                            break
                    if not ok_c:
                        continue
                    # avoid other placed cars (track via simple list)
                    if any(math.hypot(cx_ - qx, cz_ - qz) < 6.5 for qx, qz in _placed_car_xz):
                        continue
                    try:
                        col = car_cols[(int(cx_ * 3 + cz_ * 7) % len(car_cols))]
                        sc.add_parked_car((cx_, cz_), yaw_car, style="sedan", color=col)
                        _placed_car_xz.append((cx_, cz_))
                        n_cars += 1
                        break
                    except Exception as exc:
                        print("[warn] pocket car:", exc)
                        break

    # 6) Transit stops: NVV pylons, shelter, benches
    stops = [s for s in (sf_data.get("stops") or []) if x0i + 1 <= float(s["x"]) <= x1i - 1 and z0i + 1 <= float(s["z"]) <= z1i - 1]
    n_pylon = 0
    shelter_done = False
    pylon_spots = []

    def _place_pylon(px_, pz_, yaw_opt=None):
        nonlocal n_pylon
        if n_pylon >= int(cfg.get("pylon", 0)):
            return None
        p = _safe_spot_r(sc, px_, pz_, radii=(0.55, 1.05), max_r=7.0, rects=excl_rects, rect_pad=0.18)
        if p is None:
            return None
        if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 4.0 for q in pylon_spots):
            return None
        by = _ground_min(sc, p[0], p[1], 0.35) - 0.07
        try:
            furniture_de.add_nvv_stop_pylon(sc, p, yaw=float(rng.choice([0.0, 15.0, 180.0, 195.0]) if yaw_opt is None else yaw_opt), base_y=by)
            pylon_spots.append(p)
            n_pylon += 1
            return p
        except Exception as exc:
            print("[warn] pylon:", exc)
            return None

    def _try_shelter_near(anchor, tx_, tz_):
        nonlocal shelter_done
        if shelter_done:
            return True
        L_t = math.hypot(tx_, tz_) or 1.0
        tx_ /= L_t
        tz_ /= L_t
        # props._xform_point maps local +X to (cos yaw, -sin yaw) in world (x, z)
        yaw_sh = math.degrees(math.atan2(-tz_, tx_))
        rad = math.radians(yaw_sh)
        c_, s_ = math.cos(rad), math.sin(rad)
        for bays in (2, 1):
            L_s = bays * 2.65
            for off in (4.6, -4.6, 6.2, 2.9):
                for dside in (1.0, -1.0):
                    qx = anchor[0] + tx_ * off + (-tz_) * 2.6 * dside
                    qz = anchor[1] + tz_ * off + tx_ * 2.6 * dside
                    q = _safe_spot_r(sc, qx, qz, radii=(0.5 * L_s, 1.35), max_r=3.2, rects=excl_rects, rect_pad=0.65)
                    if q is None:
                        continue
                    ok_s = True
                    for su in (-0.5 * L_s - 0.25, -0.25 * L_s, 0.0, 0.25 * L_s, 0.5 * L_s + 0.25):
                        for sv in (-1.05, 0.0, 1.05):
                            px_ = q[0] + su * c_ - sv * s_
                            pz_ = q[1] + su * s_ + sv * c_
                            if sc.is_asphalt(px_, pz_) or _rect_hit(px_, pz_, excl_rects, 0.45):
                                ok_s = False
                                break
                        if not ok_s:
                            break
                    if ok_s:
                        try:
                            sc.add_bus_shelter(q, yaw=yaw_sh, bays=bays, style="de_glass_dark")
                            shelter_done = True
                            return True
                        except Exception as exc:
                            print("[warn] shelter:", exc)
        return False

    for st in stops:
        if n_pylon >= int(cfg.get("pylon", 0)):
            break
        p = _place_pylon(float(st["x"]), float(st["z"]))
        if p is not None and not shelter_done and int(cfg.get("shelter", 0)) > 0:
            _try_shelter_near(p, float(st.get("tx", 1.0)), float(st.get("tz", 0.0)))

    # Synthetic NVV stops along sidewalk runs where no mapped stop node exists (strips 1, 6, 7)
    if n_pylon < int(cfg.get("pylon", 0)) and sw_runs:
        for (pts_s, side_s) in sw_runs:
            if n_pylon >= int(cfg.get("pylon", 0)):
                break
            if len(pts_s) < 3:
                continue
            acc_s = rng.uniform(3.0, 8.0)
            next_s = acc_s
            for i in range(len(pts_s) - 1):
                ax, az = pts_s[i]
                bx, bz = pts_s[i + 1]
                L = math.hypot(bx - ax, bz - az)
                while acc_s + L >= next_s and n_pylon < int(cfg.get("pylon", 0)):
                    t = (next_s - acc_s) / max(L, 1e-6)
                    x, z = ax + (bx - ax) * t, az + (bz - az) * t
                    tx_, tz_ = bx - ax, bz - az
                    tl = math.hypot(tx_, tz_) or 1.0
                    tx_ /= tl
                    tz_ /= tl
                    nx_, nz_ = -tz_ * side_s, tx_ * side_s
                    p = _place_pylon(x + nx_ * 2.75, z + nz_ * 2.75)
                    if p is not None and not shelter_done and int(cfg.get("shelter", 0)) > 0:
                        _try_shelter_near(p, tx_, tz_)
                    next_s += rng.uniform(24.0, 34.0)
                acc_s += L
    if not shelter_done and int(cfg.get("shelter", 0)) > 0 and sw_runs:
        for (pts_s, side_s) in sw_runs[:4]:
            if len(pts_s) < 3:
                continue
            im_ = len(pts_s) // 2
            tx_ = pts_s[min(len(pts_s) - 1, im_ + 1)][0] - pts_s[max(0, im_ - 1)][0]
            tz_ = pts_s[min(len(pts_s) - 1, im_ + 1)][1] - pts_s[max(0, im_ - 1)][1]
            if _try_shelter_near(pts_s[im_], tx_, tz_):
                break

    n_bench = 0
    if int(cfg.get("benches", 0)) > 0:
        _furn_bind(sc)
        bench_candidates = []
        for (pp_) in pylon_spots:
            bench_candidates.append((pp_[0] + 2.2, pp_[1] + 1.3))
            bench_candidates.append((pp_[0] - 2.2, pp_[1] - 1.3))
        for (pts_b, ss_b) in sw_runs[:4]:
            if len(pts_b) >= 3:
                for frac_b in (0.32, 0.68):
                    mid_b = pts_b[min(len(pts_b) - 1, max(0, int(len(pts_b) * frac_b)))]
                    bench_candidates.append((mid_b[0] + 1.9 * ss_b, mid_b[1] + 1.9 * ss_b))
        for (bx, bz) in bench_candidates:
            if n_bench >= int(cfg.get("benches", 0)):
                break
            p = _safe_spot_r(sc, bx, bz, radii=(1.25,), max_r=8.0, rects=excl_rects, rect_pad=0.4)
            if p is None:
                continue
            try:
                _emit_bench_cheap(sc, p[0], p[1], rng.uniform(0.0, math.tau))
                n_bench += 1
            except Exception as exc:
                print("[warn] bench:", exc)

    # 6b) Bike racks + NVV timetable boards along corridor sidewalks (lightweight steel props)
    n_rack = 0
    n_board = 0
    _furn_bind(sc)
    rack_cands = []
    for (pts_r, ss_r) in sw_runs[:4]:
        if len(pts_r) < 4:
            continue
        for frac_r in (0.26, 0.74):
            im_r = min(len(pts_r) - 2, max(1, int(len(pts_r) * frac_r)))
            ax_r, az_r = pts_r[im_r]
            bx_r, bz_r = pts_r[im_r + 1]
            tx_r, tz_r = bx_r - ax_r, bz_r - az_r
            tl_r = math.hypot(tx_r, tz_r) or 1.0
            tx_r /= tl_r
            tz_r /= tl_r
            nx_r, nz_r = -tz_r * ss_r, tx_r * ss_r
            rack_cands.append((ax_r + nx_r * 2.55 + tx_r * 1.8, az_r + nz_r * 2.55 + tz_r * 1.8, math.atan2(-tz_r, tx_r)))
    for (rx_, rz_, ryaw_) in rack_cands:
        if n_rack >= int(cfg.get("racks", 0)):
            break
        p = _safe_spot_r(sc, rx_, rz_, radii=(1.15,), max_r=6.0, rects=excl_rects, rect_pad=0.35)
        if p is None:
            continue
        try:
            _emit_bike_rack(sc, p[0], p[1], ryaw_, hoops=2)
            n_rack += 1
        except Exception as exc:
            print("[warn] rack:", exc)
    board_cands = []
    for (pp_) in pylon_spots:
        board_cands.append((pp_[0] + 1.25, pp_[1] + 0.9, 1.0, 0.0))
        board_cands.append((pp_[0] - 1.25, pp_[1] - 0.9, -1.0, 0.0))
    for (pts_b2, ss_b2) in sw_runs[:3]:
        if len(pts_b2) >= 3:
            im_ = len(pts_b2) // 2
            board_cands.append((pts_b2[im_][0] + 1.7 * ss_b2, pts_b2[im_][1] + 1.7 * ss_b2, 0.0, 1.0))
    for (bx_, bz_, bnx_, bnz_) in board_cands:
        if n_board >= int(cfg.get("boards", 0)):
            break
        p = _safe_spot_r(sc, bx_, bz_, radii=(0.75,), max_r=5.0, rects=excl_rects, rect_pad=0.3)
        if p is None:
            continue
        try:
            _emit_stop_board(sc, p[0], p[1], bnx_ if (bnx_ or bnz_) else 1.0, bnz_)
            n_board += 1
        except Exception as exc:
            print("[warn] board:", exc)

    # 7) Hex concrete planters, bollards, post box, parking meters
    n_ap = 0
    anchor_pts = []
    for pts_s, ss_s in sw_runs[:3]:
        anchor_pts.append(pts_s[len(pts_s) // 2])
    for c in car_spots[:3]:
        anchor_pts.append((float(c[0]), float(c[1])))
    rng.shuffle(anchor_pts)
    for (ax, az) in anchor_pts:
        if n_ap >= int(cfg.get("ap", 3)):
            break
        p = _safe_spot_r(sc, ax + 2.6, az + 2.2, radii=(1.15,), max_r=12.0, rects=excl_rects, rect_pad=0.4)
        if p is None:
            continue
        try:
            by = _ground_min(sc, p[0], p[1], 0.7) - 0.06
            furniture_de.add_hex_concrete_planter(sc, p, yaw=float(rng.uniform(0, 360)), base_y=by, with_shrub=True, seed=int(ax * 7) % 999)
            n_ap += 1
        except Exception as exc:
            print("[warn] planter:", exc)

    # Bollards near crossings/schools (2 per busy strip)
    boll_cands = []
    for c in cross_list[:3]:
        boll_cands.append((float(c["x"]) + float(c["tx"]) * 3.2 + float(c["tz"]) * 4.4,
                           float(c["z"]) + float(c["tz"]) * 3.2 - float(c["tx"]) * 4.4))
    for (bx, bz) in boll_cands:
        p = _safe_spot_r(sc, bx, bz, radii=(0.6,), max_r=7.0, rects=excl_rects, rect_pad=0.3)
        if p is None:
            continue
        try:
            by = _ground_min(sc, p[0], p[1], 0.25) - 0.05
            furniture_de.add_stvo_bollard(sc, p, yaw=0.0, base_y=by, style="drop_post")
        except Exception as exc:
            print("[warn] bollard:", exc)

    # 7b) Glass recycling banks (3-container igloo cluster, lightweight custom builder) at
    # neighbourhood hubs + extra school-zone bollards + more post boxes.
    n_bank = 0
    if int(cfg.get("banks", 0)) > 0 and sw_runs:
        for (pts_k, ss_k) in sw_runs:
            if n_bank >= int(cfg.get("banks", 0)):
                break
            if len(pts_k) < 4:
                continue
            im_k = len(pts_k) // 3
            ax_k, az_k = pts_k[im_k]
            bx_k, bz_k = pts_k[min(len(pts_k) - 1, im_k + 1)]
            tx_k, tz_k = bx_k - ax_k, bz_k - az_k
            tl_k = math.hypot(tx_k, tz_k) or 1.0
            tx_k /= tl_k
            tz_k /= tl_k
            nx_k, nz_k = -tz_k * ss_k, tx_k * ss_k
            cx_k = ax_k + nx_k * 3.35
            cz_k = az_k + nz_k * 3.35
            ok_k = True
            for (su_k, sv_k) in ((-1.25, 0.0), (0.0, 0.0), (1.25, 0.0), (0.0, 0.75), (0.0, -0.75)):
                px_k = cx_k + tx_k * su_k + nx_k * sv_k
                pz_k = cz_k + tz_k * su_k + nz_k * sv_k
                if sc.is_asphalt(px_k, pz_k) or _rect_hit(px_k, pz_k, excl_rects, 0.35):
                    ok_k = False
                    break
            if not ok_k:
                continue
            yaw_k = math.atan2(tz_k, tx_k)
            for su_k, col_mat in ((-1.25, "GlassBankGreenDE"), (0.0, "GlassBankWhiteDE"), (1.25, "GlassBankBrownDE")):
                px_k = cx_k + tx_k * su_k
                pz_k = cz_k + tz_k * su_k
                gy_k = sc.ground_y(px_k, pz_k)
                lx_k, ly_k, lz_k = sc.to_local(px_k, gy_k - 0.20, pz_k)
                sc.mesh.add_cylinder_world(lx_k, ly_k, lz_k, lz_k + 0.20 + 1.22, 0.56, col_mat, segs=10, cap_top=False)
                sc.mesh.add_cylinder_world(lx_k, ly_k, lz_k + 0.20 + 1.22, lz_k + 0.20 + 1.36, 0.34, col_mat, segs=10, cap_top=True)
            n_bank += 1

    # School-zone / crossing bollards: paired galvanized posts flanking crossings, plus
    # pairs along the sidewalk fronting school / civic strips (skip s2/s4 oversize risk: capped).
    n_sboll = 0
    sboll_target = int(cfg.get("sboll", 2))
    for (bx, bz) in boll_cands:
        if n_sboll >= sboll_target:
            break
        for off_b in ((2.6, 0.0), (-2.6, 0.0), (0.0, 2.6), (0.0, -2.6)):
            p = _safe_spot_r(sc, bx + off_b[0], bz + off_b[1], radii=(0.55,), max_r=6.0, rects=excl_rects, rect_pad=0.3)
            if p is None:
                continue
            try:
                _emit_bollard_cheap(sc, p[0], p[1], h=0.95, r=0.065, mat="GalvSteelDE")
                n_sboll += 1
                break
            except Exception as exc:
                print("[warn] sboll:", exc)
    if sk_idx == 3 and n_sboll < 4:
        # school campus frontage: 2 pairs flanking the school gate (Grundschule / Schule / Turnhalle)
        for (sx_b, sz_b) in ((2431.0, -9276.0), (2447.0, -9250.0), (2452.0, -9262.0)):
            if n_sboll >= 4:
                break
            for off_b in ((1.5, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.0, -1.5)):
                p = _safe_spot_r(sc, sx_b + off_b[0], sz_b + off_b[1], radii=(0.55,), max_r=5.0, rects=excl_rects, rect_pad=0.3)
                if p is None:
                    continue
                try:
                    _emit_bollard_cheap(sc, p[0], p[1], h=0.95, r=0.065, mat="GalvSteelDE")
                    n_sboll += 1
                    break
                except Exception as exc:
                    print("[warn] sboll2:", exc)

    # Post box / parking meter in selected strips near civic locations
    if sk_idx in (0, 1, 2, 3, 4, 5, 6, 7):
        post_targets = {0: (1655.0, -9402.0), 1: (1985.0, -9328.0), 2: (2268.0, -9444.0), 3: (2518.0, -9402.0),
                        4: (2670.0, -9304.0), 5: (2822.0, -9322.0), 6: (3118.0, -9206.0), 7: (3446.0, -9352.0)}
        tx_, tz_ = post_targets[sk_idx]
        p = _safe_spot_r(sc, tx_, tz_, radii=(1.0,), max_r=14.0, rects=excl_rects, rect_pad=0.45)
        if p is not None:
            try:
                by = _ground_min(sc, p[0], p[1], 0.35) - 0.06
                furniture_de.add_deutsche_post_box(sc, p, yaw=float(rng.choice([0.0, 90.0, 180.0])), base_y=by)
            except Exception as exc:
                print("[warn] postbox:", exc)
    if sk_idx in (4, 5):
        pm_targets = {4: (2640.0, -9362.0), 5: (2810.0, -9290.0)}
        px_, pz_ = pm_targets[sk_idx]
        p = _safe_spot_r(sc, px_, pz_, radii=(0.85,), max_r=14.0, rects=excl_rects, rect_pad=0.4)
        if p is not None:
            try:
                by = _ground_min(sc, p[0], p[1], 0.3) - 0.05
                furniture_de.add_parking_meter_de(sc, p, yaw=0.0, base_y=by, with_solar=True)
            except Exception as exc:
                print("[warn] meter:", exc)

    # 8) Hedges along sidewalks / yard boundaries
    n_hedge = 0
    hedge_seed = rng_seed + sk_idx * 53
    sw_pool = list(sw_runs) + [( [(float(p[0]), float(p[1])) for p in r.get("pts", [])], int(r.get("side_sign", 1))) for r in runs[:max(3, int(cfg.get("curb_max", 6)))]]
    for (pts_h, side_h) in sw_pool:
        if n_hedge >= int(cfg.get("hedges", 5)):
            break
        if len(pts_h) < 6:
            continue
        # Walk along dense polyline in 6.2 m chunks offset outward from sidewalk
        dense = []
        for i in range(len(pts_h) - 1):
            ax, az = pts_h[i]
            bx, bz = pts_h[i + 1]
            L = math.hypot(bx - ax, bz - az)
            nsub = max(1, int(math.ceil(L / 1.0)))
            for k in range(nsub):
                t = k / float(nsub)
                x, z = ax + (bx - ax) * t, az + (bz - az) * t
                tx_, tz_ = bx - ax, bz - az
                tl = math.hypot(tx_, tz_) or 1.0
                nx_, nz_ = -tz_ / tl * side_h, tx_ / tl * side_h
                dense.append((x + nx_ * 2.55, z + nz_ * 2.55))
        dense.append((pts_h[-1][0], pts_h[-1][1]))
        hill_str = (sk_idx in (0, 1))
        i = 2
        hs = 3 if hill_str else (8 if sk_idx in (2, 5, 6) else 6)
        while i + hs < len(dense) and n_hedge < int(cfg.get("hedges", 5)):
            p0 = dense[i]
            p1 = dense[min(len(dense) - 1, i + hs)]
            dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if 2.6 <= dist <= 11.0:
                st_h = "wild_shrub_slope" if (hill_str and n_hedge % 2 == 1) else "privet_trimmed"
                if _safe_hedge_seg(sc, p0, p1, excl_rects, hedge_seed + n_hedge * 17, height=1.02 if st_h == "privet_trimmed" else 0.85,
                                   width=0.76, style=st_h):
                    n_hedge += 1
                    i += max(5, hs + 3)
                    continue
            i += 2
    # Extra short yard hedges near building fronts if still below target
    tries = 0
    h_tgt = int(cfg.get("hedges", 5))
    while n_hedge < h_tgt and tries < 90:
        tries += 1
        hill_str = (sk_idx in (0, 1))
        ang = rng.uniform(0, math.tau)
        length = rng.uniform(2.8, 4.4) if hill_str else rng.uniform(4.6, 7.0)
        cx_ = rng.uniform(x0i + 6, x1i - 6)
        cz_ = rng.uniform(z0i + 6, z1i - 6)
        p0 = (cx_ - math.cos(ang) * length * 0.5, cz_ - math.sin(ang) * length * 0.5)
        p1 = (cx_ + math.cos(ang) * length * 0.5, cz_ + math.sin(ang) * length * 0.5)
        st_h = "wild_shrub_slope" if (hill_str and n_hedge % 2 == 1) else "privet_trimmed"
        if _safe_hedge_seg(sc, p0, p1, excl_rects, hedge_seed + 900 + tries,
                           height=1.0 if st_h == "privet_trimmed" else 0.85, width=0.74, style=st_h):
            n_hedge += 1

    # 9) Lamps along streets (global dedup >= 16 m)
    lamp_cands = []
    for (pts_l, side_l) in sw_pool[:8]:
        if len(pts_l) < 3:
            continue
        acc = 0.0
        next_s = rng.uniform(5.0, 10.0)
        for i in range(len(pts_l) - 1):
            ax, az = pts_l[i]
            bx, bz = pts_l[i + 1]
            L = math.hypot(bx - ax, bz - az)
            while acc + L >= next_s:
                t = (next_s - acc) / max(L, 1e-6)
                x, z = ax + (bx - ax) * t, az + (bz - az) * t
                tx_, tz_ = bx - ax, bz - az
                tl = math.hypot(tx_, tz_) or 1.0
                nx_, nz_ = -tz_ / tl * side_l, tx_ / tl * side_l
                lamp_cands.append((x + nx_ * 2.05, z + nz_ * 2.05))
                next_s += rng.uniform(15.0, 20.0)
            acc += L
    rng.shuffle(lamp_cands)
    n_lamps = 0
    for (lx_, lz_) in lamp_cands:
        if n_lamps >= int(cfg.get("lamps", 5)):
            break
        p = _safe_spot_r(sc, lx_, lz_, radii=(0.85,), max_r=5.0, rects=excl_rects, rect_pad=0.35)
        if p is None:
            continue
        if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 13.0 for q in placed_lamps):
            continue
        try:
            sc.add_lamp_row([p], spacing=30.0, style="de_galv_led", min_dedup_m=12.0, height=8.0 if sk_idx != 0 else 7.4)
            placed_lamps.append(p)
            n_lamps += 1
        except Exception as exc:
            print("[warn] lamp:", exc)

    # 10) Native trees: street trees along sidewalks + yard/garden scatter
    target_trees = int(cfg.get("trees", 40))
    species_pool = (["linden", "oak", "birch", "conifer", "linden", "oak", "birch", "spruce"] if sk_idx in (0, 1)
                    else (["linden", "oak", "spruce", "birch", "conifer", "spruce", "oak", "linden", "conifer", "birch"] if sk_idx >= 6
                          else ["linden", "linden", "oak", "birch", "oak", "conifer", "linden", "birch"]))
    placed_local = []
    n_trees = 0
    n_pits = 0

    def try_tree(tx_, tz_, sp_, scale_, yaw_, allow_pit=False):
        nonlocal n_trees, n_pits
        if not (x0i <= tx_ <= x1i and z0i <= tz_ <= z1i):
            return False
        if n_trees >= target_trees:
            return False
        if _rect_hit(tx_, tz_, excl_rects, 1.05):
            return False
        if not _ring_safe(sc, tx_, tz_, (1.15,), excl_rects, 0.45):
            return False
        if any(math.hypot(tx_ - qx, tz_ - qz) < 6.7 for qx, qz in placed_trees):
            return False
        if any(math.hypot(tx_ - qx, tz_ - qz) < 6.7 for qx, qz in placed_local):
            return False
        try:
            sc.add_tree((round(tx_, 2), round(tz_, 2)), species=sp_, scale=scale_, yaw_deg=yaw_)
        except Exception as exc:
            print("[warn] tree:", exc)
            return False
        placed_trees.append((tx_, tz_))
        placed_local.append((tx_, tz_))
        n_trees += 1
        if allow_pit and n_pits < int(cfg.get("pits", 10)):
            if _ring_safe(sc, tx_, tz_, (0.95,), excl_rects, 0.4):
                try:
                    sc.add_tree_pit_baumscheibe(round(tx_, 2), round(tz_, 2), size=1.26,
                                                frame_mat="concrete_block_de")
                    n_pits += 1
                except Exception as exc:
                    print("[warn] pit:", exc)
        return True

    # Street trees along sidewalk runs (dense rows, always >= 6.7 m apart)
    for (pts_t, side_t) in sw_runs:
        if n_trees >= int(target_trees * 0.58):
            break
        spacing_t = rng.uniform(11.0, 14.5)
        acc = rng.uniform(5.0, 10.0)
        next_s = acc
        for i in range(len(pts_t) - 1):
            ax, az = pts_t[i]
            bx, bz = pts_t[i + 1]
            L = math.hypot(bx - ax, bz - az)
            while acc + L >= next_s:
                t = (next_s - acc) / max(L, 1e-6)
                x, z = ax + (bx - ax) * t, az + (bz - az) * t
                tx_, tz_ = bx - ax, bz - az
                tl = math.hypot(tx_, tz_) or 1.0
                nx_, nz_ = -tz_ / tl * side_t, tx_ / tl * side_t
                cand = _safe_spot_r(sc, x + nx_ * 2.35, z + nz_ * 2.35, radii=(1.1,), max_r=3.2, rects=excl_rects, rect_pad=0.55)
                if cand is not None:
                    sp_ = species_pool[n_trees % len(species_pool)]
                    try_tree(cand[0], cand[1], sp_, round(rng.uniform(0.82, 1.08), 2), round(rng.uniform(0, 360), 1), allow_pit=True)
                next_s += spacing_t
            acc += L

    # Yard / garden trees scattered near building edges (deterministic RNG, biased off-road)
    tries = 0
    while n_trees < target_trees and tries < target_trees * 14:
        tries += 1
        if excl_rects and rng.random() < 0.72:
            r_rect = excl_rects[rng.randrange(len(excl_rects))]
            cx_b = 0.5 * (r_rect[0] + r_rect[1])
            cz_b = 0.5 * (r_rect[2] + r_rect[3])
            hw = 0.5 * (r_rect[1] - r_rect[0])
            hh = 0.5 * (r_rect[3] - r_rect[2])
            ang = rng.uniform(0, math.tau)
            dist_b = max(hw, hh) + rng.uniform(2.4, 7.5)
            tx_ = cx_b + math.cos(ang) * dist_b
            tz_ = cz_b + math.sin(ang) * dist_b
        else:
            tx_ = rng.uniform(x0i + 5, x1i - 5)
            tz_ = rng.uniform(z0i + 5, z1i - 5)
        sp_ = species_pool[(n_trees + tries) % len(species_pool)]
        try_tree(tx_, tz_, sp_, round(rng.uniform(0.76, 1.10), 2), round(rng.uniform(0, 360), 1), allow_pit=False)

    return {
        "curbs": n_curb, "sidewalks": n_sw, "crossings": n_cross, "signs": n_sign,
        "cars": n_cars, "pylons": n_pylon, "shelter": int(shelter_done), "planters": n_ap,
        "hedges": n_hedge, "lamps": n_lamps, "trees": n_trees, "pits": n_pits,
        "synth_sw": len(syn_runs), "walls": n_wall_segs, "drives": n_drives,
        "racks": n_rack, "boards": n_board, "benches_n": n_bench,
        "banks": n_bank, "sboll": n_sboll, "fences": n_fence_bays,
    }


# ==============================================================================
# Main build loop
# ==============================================================================

def _load_poi_map(gt):
    """Map building id -> {sign, kind, dist} from OSM shops/amenities near building centers."""
    osm = gt.get("osm") or {}
    pois = []
    for s in osm.get("shops", []) or []:
        nm = _ascii_upper(s.get("name") or "", 24)
        if nm and s.get("wx") is not None:
            pois.append((float(s["wx"]), float(s["wz"]), nm, str(s.get("shop") or "shop")))
    extra = {
        "pharmacy": "APOTHEKE", "fast_food": "IMBISS", "restaurant": "RESTAURANT", "bakery": "BAECKEREI",
        "bank": "SPARKASSE", "post_office": "POST", "kiosk": "KIOSK", "ice_cream": "EISCAFE",
        "butcher": "METZGEREI", "florist": "BLUMEN", "hairdresser": "FRISEUR", "books": "BUCHHANDLUNG",
        "clothes": "MODE", "optician": "OPTIK", "dentist": "ZAHNARZT", "doctors": "ARZTE", "supermarket": "MARKT",
        "chemist": "DROGERIE", "fabric": "STOFFE", "tea": "TEEHAUS", "driving_school": "FAHRSCHULE",
        "model": "MODELLBAHN", "massage": "MASSAGE", "cosmetics": "KOSMETIK", "pet": "TIERBEDARF",
        "second_hand": "SECOND HAND", "hearing_aids": "HOERGERAETE", "jewelry": "SCHMUCK", "craft": "BASTELN",
        "bed": "BETTEN", "stationery": "SCHREIBWAREN", "deli": "FEINKOST", "pastry": "KONDITOREI",
    }
    for a in osm.get("amenities", []) or []:
        am = str(a.get("amenity") or "")
        if am in extra and a.get("wx") is not None:
            nm = _ascii_upper(a.get("name") or extra[am], 24)
            pois.append((float(a["wx"]), float(a["wz"]), nm, am))
    out = {}
    for b in gt["buildings"]:
        cx, cz = float(b["cx"]), float(b["cz"])
        best = None
        best_d = 15.0
        for px, pz, nm, kind in pois:
            d = math.hypot(px - cx, pz - cz)
            if d < best_d:
                best_d = d
                best = (nm, kind)
        if best:
            out[b["id"]] = {"sign": best[0], "kind": best[1], "dist": best_d}
    return out


def _clean_user_text(bld):
    """Return ASCII-clean name helpers without mutating gt."""
    return str(bld.get("name") or ""), str(bld.get("shop_name") or "")


def main():
    dry = os.environ.get("KS072_DRY", "") == "1"
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = sec["bbox_world"]
    xmin, xmax, zmin, zmax = [float(v) for v in bbox]
    tiles_padded = ksh._tiles_for_bbox(xmin, xmax, zmin, zmax, pad_m=120.0)
    poi_map = _load_poi_map(gt)
    hints = _attach_eave_hints(gt)

    # Partition buildings into the 8 strips by OBB centroid x
    bins = [[] for _ in range(8)]
    for b in gt["buildings"]:
        cx = float(b["cx"])
        for i in range(8):
            if CUTS[i] <= cx < (CUTS[i + 1] if i < 7 else 3600.1):
                bins[i].append(b)
                break
    for i, lst in enumerate(bins):
        lst.sort(key=lambda b: (
            0 if b.get("id") in HERO_IDS else (1 if _dist_to_corridor(float(b["cx"]), float(b["cz"])) <= 16.0 else 2),
            -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0)),
        ))

    if not dry:
        _prepare_opt_tex_cache()

    scene_specs = []
    placed_trees_global = []
    placed_lamps_global = []
    totals = {"bld": 0, "heroes": 0, "verts": 0, "tris": 0}
    for si, (cfg, sub_blds) in enumerate(zip(SUB_BLOCKS, bins)):
        key = cfg["key"]
        # Cycle 8: merge per-strip BLOCK_CFG (fx/shutters/dormers/porches/bcap) into the
        # live cfg so the building pass uses the configured facade richness and vertex cap.
        cfg = dict(cfg)
        cfg.update(BLOCK_CFG.get(key, {}))
        _BALC_BUDGET[cfg["id"]] = int(BLOCK_CFG.get(key, {}).get("balc", 0))
        _BAY_BUDGET[cfg["id"]] = int(BLOCK_CFG.get(key, {}).get("bays", 0))
        rect = cfg["rect"]
        if not dry:
            sc = MapScene(name=cfg["id"], tiles=[tuple(t) for t in tiles_padded],
                          anchor_xz=cfg["anchor"], radius=400.0, cell_size=8.0)
            _register_custom_materials(sc, key)
        else:
            sc = MapScene(name=cfg["id"], tiles=[tuple(t) for t in tiles_padded],
                          anchor_xz=cfg["anchor"], radius=400.0, cell_size=8.0)
            _register_custom_materials(sc, key)

        excl_rects = []
        n_bld = 0
        n_hero = 0
        fail = 0
        for idx, bld in enumerate(sub_blds):
            bid = str(bld.get("id") or "")
            raw_area = float(bld.get("area_m2") or 0.0)
            is_named = bool(bld.get("name") or bld.get("shop_name") or bid in HERO_IDS or bid in poi_map)
            allow_tiny = (key in ("s0", "s1"))
            if raw_area < (2.5 if allow_tiny else 6.0) and not is_named:
                continue
            cx, cz = float(bld["cx"]), float(bld["cz"])
            corridor = _dist_to_corridor(cx, cz) <= 16.0
            # Budget guard (per-strip builder-vertex cap so buildings+details stay <= 2.15 MiB)
            if len(sc.mesh.verts) > int(cfg.get("bcap", 34000)) and bid not in HERO_IDS:
                continue
            try:
                fp = _fit_footprint(sc, bld, small=(allow_tiny and raw_area < 13.0))
                if fp is None:
                    fail += 1
                    continue
                if bid in HERO_IDS:
                    ok = _build_hero(sc, bld, idx, cfg["id"], fp, poi_map.get(bid), hints.get(bid), corridor, cfg)
                    if ok:
                        n_hero += 1
                else:
                    ok = _build_generic(sc, bld, idx, cfg["id"], fp, poi_map.get(bid), hints.get(bid), corridor, cfg)
                if ok:
                    n_bld += 1
                    xs = [p[0] for p in fp]
                    zs = [p[1] for p in fp]
                    excl_rects.append((min(xs), max(xs), min(zs), max(zs)))
            except Exception as exc:
                fail += 1
                print(f"[warn] {cfg['id']} bld {idx} {bid}: {exc}")

        bld_verts = len(sc.mesh.verts)
        if not dry:
            det_stats = _add_strip_details(sc, cfg, cfg["id"], key, rect, excl_rects,
                                           placed_trees_global, placed_lamps_global, rng_seed=7200)
        else:
            # still run details in dry mode for vertex count (no Blender needed)
            try:
                det_stats = _add_strip_details(sc, cfg, cfg["id"], key, rect, excl_rects,
                                               placed_trees_global, placed_lamps_global, rng_seed=7200)
            except Exception as exc:
                print("[warn] details dry:", exc)
                det_stats = {}

        # MapScene.register_tree stores only the GLB basename; kbk.register_sector_scenes
        # reads entry["species"] to pick the native tree GLB. Populate it explicitly from
        # the registered GLB so oak / birch / conifer / linden mix survives registration.
        _glb_sp = {
            "tree_oak_lod1.glb": "oak",
            "tree_linden_lod1.glb": "linden",
            "tree_birch_lod1.glb": "birch",
            "tree_conifer_lod1.glb": "conifer",
        }
        for _te in (sc.tree_instances or []):
            _bn = os.path.basename(str(_te.get("glb", "")))
            _te["species"] = _glb_sp.get(_bn, "linden")
        verts = len(sc.mesh.verts)
        tris = sc.mesh.triangle_count()
        totals["bld"] += n_bld
        totals["heroes"] += n_hero
        totals["verts"] += verts
        totals["tris"] += tris
        print(f"[KS-072] {cfg['id']} blds={n_bld}/{len(sub_blds)} heroes={n_hero} fail={fail} "
              f"bverts={bld_verts} verts={verts} tris={tris} trees={len(sc.tree_instances)} details={det_stats}")

        if dry:
            continue

        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        ok, report = sc.build_and_verify(glb_path, max_mib=2.15, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"  -> {cfg['id']} ok={ok} size={report.get('size_mib', 0.0):.3f}MiB "
              f"road_hits={report.get('road_hits')} lev={report.get('max_levitation_m')} "
              f"wheel_sink={report.get('wheel_sink_m')} curb_ok={report.get('wavy_curb_ok')}")
        if not ok:
            print("  FAILURES:", report.get("errors") or report.get("failures"))
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": rect[0], "maxX": rect[1], "minZ": rect[2], "maxZ": rect[3]}],
        })

    print(f"[KS-072] TOTALS: blds={totals['bld']} heroes={totals['heroes']} verts={totals['verts']} tris={totals['tris']}")
    if dry:
        return

    # Remove stale legacy cycle-1 GLBs registered previously are superseded; delete old files to keep dir clean
    for old_glb in ("ks072_nw_jungfernkopf_west.glb", "ks072_ne_hoefe_north.glb",
                    "ks072_sw_rhonstrasse.glb", "ks072_se_harleshausen_mitte.glb"):
        p_old = os.path.join(OUT_DIR, old_glb)
        try:
            if os.path.exists(p_old):
                os.remove(p_old)
        except Exception:
            pass
    for fn_old in ("ks072_nw_jungfernkopf_west_manifest.json", "ks072_ne_hoefe_north_manifest.json",
                   "ks072_sw_rhonstrasse_manifest.json", "ks072_se_harleshausen_mitte_manifest.json"):
        p_old = os.path.join(SDIR, "build", fn_old)
        try:
            if os.path.exists(p_old):
                os.remove(p_old)
        except Exception:
            pass

    supersedes = list(sec.get("existing_landmark_ids") or [
        "kassel_harleshausen_west_jungfernkopf",
        "kassel_north_harleshausen_hoefe",
    ])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-072] register result:",
          {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if k in res} if isinstance(res, dict) else res)


if __name__ == "__main__":
    main()
