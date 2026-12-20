#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-070 -- Nordshausen / Klosterkirche (Tier 3) Cycle 2 Builder.

Splits KS-070 ([400, 2600] x [-3500, -2500]) into 7 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  1. ks070_west_forest_hill         x 400..1550,  z -3500..-2500: Habichtswald forested hillside,
                                    Schwaelmer Haus (482,-2790, Fachwerk upgrade), Pfadfinder huts,
                                    dense native woodland (~300 trees), hillside homes, curbs, bus stops.
  2. ks070_northwest_village        x 1550..1930, z -3150..-2500: Felchenstrasse / Buehlchenweg / Korbacher
                                    Strasse north-west residential fabric, Buehlchenweg bus stop,
                                    parking bay + cars, sidewalks, hedges, street trees.
  3. ks070_klosterkirche_core       x 1930..2300, z -3150..-2500: HERO Klosterkirche Nordshausen with deep
                                    recessed Gothic windows, sandstone portal + lantern, 4 tower clocks,
                                    churchyard low stone wall + gate piers + iron gates + paved walks +
                                    gravestones + notice board + lindens; Ev. Gemeindehaus, Buergerhaus,
                                    Freiwillige Feuerwehr (red framed sectional GarageDoorSteelDE bays),
                                    Nordshausen Linde hero linden, village shops (Doenche Apotheke,
                                    Meyers Cafe, La Piazza, Knittel & Knittel), Linde bus stops, zebra.
  4. ks070_southwest_gaenseweide    x 1550..1930, z -3500..-3150: Gaenseweide / Dornlaenderweg / Buehlchenweg
                                    south-west residential fabric, Gabriels Boddel Shop, Blumen Geidies,
                                    Dornlaenderweg + Buehlchenweg (south) bus stops, parking bay, sidewalks.
  5. ks070_southeast_korbacher      x 1930..2300, z -3500..-3150: Perfect Archery, Heilpraxis,
                                    Friseurteam Schlett, Naturkost Quer Beet, Gutes vom Land,
                                    KLOSTERKIRCHE BUS STOP (pylons 2290.2,-3150.9 & 2297.3,-3158.2 +
                                    glass shelter 2278,-3154), Obere Bornwiesenstrasse stops, parking bay.
  6. ks070_east_hallenbad           x 2300..2600, z -3150..-2500: HERO UPGRADE Hallenbad Sued (blue glass
                                    curtain band, ribbon glazing, roof skylights, cantilevered entrance
                                    canopy + columns, roof HVAC, HALLENBAD SUED sign), TSV 1891 Kassel,
                                    schools/kita, parking bays with cars, Hallenbad Sued bus stop.
  7. ks070_east_south               x 2300..2600, z -3500..-3150: Tennisverein, Pflanzenhof Nordshausen
                                    garden centre, Aenderungsschneiderei, Obere Bornwiesenstr / Korbacher
                                    Strasse east residential rows, parking bays, sidewalks, hedges.

Uses lightweight terrain-conforming building shells (buried skirt, true OSM LoD2 footprints, OBB gable/hip
or flat roofs) with budgeted framed THA7 windows, plus bespoke hero geometry. Strictly ASCII / English.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Pre-import Blender's native numpy & PIL before ksh prepends venv site-packages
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
from mapkit import MapScene, furniture_de
from mapkit import smooth_road_edge_y
from mapkit.architecture import (
    _ensure_ccw_xz, _face_frame, _face_pt, _emit_face_quad, _emit_face_box,
)
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
import kassel_builder_kit as kbk

SECTOR_ID = "KS-070"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-070"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

FRAME_MATS = ["WhiteFrameDE", "K070WhiteFrame", "WhiteFrameDE", "DarkMetalFrameDE"]

# Per-block caches / registries (cleared at the start of each block)
_ASPH_CACHE = {}
_SIDEWALK_PTS = []
_SW_GRID = {}
_SW_CELL = 4.0
_BLD_GRID = {}
_BLD_CELL = 14.0


def _add_sw_point(x, z):
    _SIDEWALK_PTS.append((x, z))
    gx = int(math.floor(x / _SW_CELL))
    gz = int(math.floor(z / _SW_CELL))
    for cx in (gx - 1, gx, gx + 1):
        for cz in (gz - 1, gz, gz + 1):
            _SW_GRID.setdefault((cx, cz), []).append((x, z))


def _too_close_to_sidewalk(scene, x, z, min_d=1.25):
    gx = int(math.floor(x / _SW_CELL))
    gz = int(math.floor(z / _SW_CELL))
    for cx in (gx - 1, gx, gx + 1):
        for cz in (gz - 1, gz, gz + 1):
            for sx, sz in _SW_GRID.get((cx, cz), ()):
                if abs(sx - x) < min_d and abs(sz - z) < min_d:
                    if (sx - x) * (sx - x) + (sz - z) * (sz - z) < min_d * min_d:
                        return True
    return False


def rebuild_bld_grid(scene):
    """Index building collision AABBs into a 14 m grid for fast proximity tests."""
    _BLD_GRID.clear()
    for box in scene.collision_boxes:
        if box.get("kind") in ("building", "structure"):
            a = box.get("aabb")
            if not a:
                continue
            gx0 = int(math.floor((a[0] - 1.2) / _BLD_CELL))
            gx1 = int(math.floor((a[1] + 1.2) / _BLD_CELL))
            gz0 = int(math.floor((a[2] - 1.2) / _BLD_CELL))
            gz1 = int(math.floor((a[3] + 1.2) / _BLD_CELL))
            rec = (a[0], a[1], a[2], a[3])
            for gx in range(gx0, gx1 + 1):
                for gz in range(gz0, gz1 + 1):
                    _BLD_GRID.setdefault((gx, gz), []).append(rec)


def is_asph(scene, x, z):
    key = (int(round(float(x) * 8.0)), int(round(float(z) * 8.0)))
    v = _ASPH_CACHE.get(key)
    if v is None:
        v = bool(scene.is_asphalt(float(x), float(z)))
        _ASPH_CACHE[key] = v
    return v


# ---------------------------------------------------------------------------
# Material registration
# ---------------------------------------------------------------------------

def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("SandstoneBuffDE", (0.52, 0.43, 0.31), 0.84, 0.0, 0.22),
        ("K070SandstoneTrim", (0.23, 0.165, 0.098), 0.86, 0.0, 0.20),
        ("K070SandstoneMoss", (0.045, 0.068, 0.028), 0.95, 0.0, 0.12),
        ("K070SandstoneDamp", (0.090, 0.076, 0.054), 0.94, 0.0, 0.14),
        ("K070SandstoneDampMid", (0.150, 0.126, 0.088), 0.93, 0.0, 0.15),
        ("RM_EVBayBlueDE", (0.08, 0.30, 0.76), 0.70, 0.0, 0.24),
        ("RM_DisabledBayBlueDE", (0.07, 0.32, 0.70), 0.70, 0.0, 0.24),
        ("K070GraniteGrey", (0.125, 0.125, 0.132), 0.82, 0.0, 0.18),
        ("K070WallCream", (0.68, 0.62, 0.50), 0.86, 0.0, 0.20),
        ("K070StoneSill", (0.55, 0.52, 0.47), 0.84, 0.0, 0.18),
        ("K070BrickSand", (0.58, 0.45, 0.34), 0.84, 0.0, 0.22),
        ("K070HallenbadSand", (0.48, 0.42, 0.33), 0.84, 0.0, 0.22),
        ("K070LotEdging", (0.24, 0.24, 0.235), 0.84, 0.0, 0.20),
        ("K070LotLawn", (0.16, 0.32, 0.12), 0.94, 0.0, 0.12),
        ("K070SoilDark", (0.10, 0.08, 0.055), 0.95, 0.0, 0.10),
        ("K070TactileYellow", (0.78, 0.59, 0.10), 0.78, 0.0, 0.24),
        ("K070SlabRampDE", (0.30, 0.30, 0.295), 0.86, 0.0, 0.18),
        ("K070FlowerRed", (0.64, 0.13, 0.14), 0.84, 0.0, 0.18),
        ("K070FlowerYellow", (0.82, 0.64, 0.14), 0.84, 0.0, 0.18),
        ("K070FlowerPink", (0.72, 0.34, 0.48), 0.84, 0.0, 0.18),
        ("K070GraveMoss", (0.34, 0.36, 0.30), 0.92, 0.0, 0.14),
        ("K070IronCross", (0.09, 0.10, 0.11), 0.55, 0.55, 0.36),
        ("K070BalconyConcrete", (0.62, 0.62, 0.60), 0.86, 0.0, 0.18),
        ("K070BalconyRail", (0.24, 0.26, 0.29), 0.38, 0.60, 0.36),
        ("K070GothicLead", (0.17, 0.19, 0.22), 0.62, 0.35, 0.32),
        ("K070DarkTimber", (0.22, 0.15, 0.10), 0.84, 0.0, 0.20),
        ("K070ShopGreen", (0.10, 0.32, 0.18), 0.80, 0.0, 0.24),
        ("K070ShopRed", (0.48, 0.10, 0.08), 0.80, 0.0, 0.24),
        ("K070ShopBlue", (0.08, 0.18, 0.42), 0.80, 0.0, 0.24),
        ("K070ShopWarm", (0.72, 0.50, 0.12), 0.80, 0.0, 0.24),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("K070HallenbadBlue", (0.16, 0.42, 0.62), 0.42, 0.15, 0.40),
        ("K070RoofLight", (0.66, 0.68, 0.70), 0.55, 0.30, 0.30),
        ("RM_WhiteStripeDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
        ("RM_ZebraWhiteDE", (0.92, 0.92, 0.89), 0.62, 0.0, 0.30),
        ("RM_AnchorHidden", (0.45, 0.45, 0.45), 0.90, 0.0, 0.10),
        # Free solid architectural palette (0 texture bytes)
        ("K070WhiteFrame", (0.90, 0.90, 0.88), 0.42, 0.02, 0.34),
        ("K070PlinthDark", (0.34, 0.35, 0.37), 0.86, 0.0, 0.20),
        ("K070DoorTimber", (0.24, 0.16, 0.10), 0.82, 0.0, 0.20),
        ("K070Chimney", (0.46, 0.24, 0.18), 0.85, 0.0, 0.18),
        ("K070WallWarm", (0.80, 0.70, 0.58), 0.84, 0.0, 0.22),
        ("K070WallGrey", (0.63, 0.65, 0.67), 0.84, 0.0, 0.22),
        ("K070WallOchre", (0.80, 0.67, 0.42), 0.84, 0.0, 0.22),
        ("K070WallSage", (0.66, 0.70, 0.63), 0.84, 0.0, 0.22),
        ("K070WallRose", (0.76, 0.63, 0.58), 0.84, 0.0, 0.22),
        ("K070WallSlateBlue", (0.55, 0.62, 0.68), 0.84, 0.0, 0.22),
        ("K070FachwerkCream", (0.86, 0.80, 0.66), 0.84, 0.0, 0.22),
        ("K070BrickRed", (0.55, 0.27, 0.21), 0.86, 0.0, 0.20),
        ("K070AwnRed", (0.58, 0.14, 0.12), 0.80, 0.0, 0.22),
        ("K070AwnGreen", (0.12, 0.34, 0.18), 0.80, 0.0, 0.22),
        ("K070AwnBlue", (0.10, 0.24, 0.46), 0.80, 0.0, 0.22),
        ("K070AwnWarm", (0.50, 0.30, 0.12), 0.80, 0.0, 0.22),
        ("K070AwnBurgundy", (0.42, 0.10, 0.16), 0.80, 0.0, 0.22),
        ("K070AwnTeal", (0.08, 0.36, 0.35), 0.80, 0.0, 0.22),
        ("K070SteelGrey", (0.55, 0.57, 0.60), 0.35, 0.70, 0.40),
        ("K070GraveStone", (0.23, 0.22, 0.19), 0.88, 0.0, 0.18),
        ("K070GraveDark", (0.060, 0.063, 0.072), 0.76, 0.0, 0.24),
        ("K070ClockFace", (0.08, 0.10, 0.13), 0.55, 0.10, 0.35),
        ("K070GoldDial", (0.78, 0.60, 0.20), 0.40, 0.70, 0.45),
        ("K070GateIron", (0.10, 0.11, 0.13), 0.48, 0.60, 0.40),
        ("K070LanternWarm", (0.90, 0.68, 0.28), 0.45, 0.05, 0.35),
        ("K070GreenhouseFrame", (0.82, 0.84, 0.84), 0.50, 0.30, 0.35),
        ("K070RoofEdge", (0.28, 0.29, 0.31), 0.75, 0.10, 0.24),
        ("K070DormerWall", (0.82, 0.78, 0.70), 0.84, 0.0, 0.22),
        ("K070TimetableSteel", (0.075, 0.082, 0.095), 0.38, 0.46, 0.40),
        ("K070BinSteel", (0.068, 0.075, 0.088), 0.40, 0.44, 0.40),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Cycle 4: weathered warm Hessian sandstone ashlar for Klosterkirche (darker mortar shadow,
    # warm quarry tint; reuses stone_wall_de textures with zero extra texture bytes)
    try:
        ts = mb._tex_specs
        if "stone_wall_de" in ts:
            ts["stone_wall_de"]["tint"] = (0.64, 0.57, 0.47)
            ts["stone_wall_de"]["roughness"] = 0.91
            ts["stone_wall_de"]["nor_strength"] = 0.88
        ts["K070RoofAgedClay"] = {
            "diff": "clay_roof_tiles_02_diff.jpg", "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg", "tint": (0.68, 0.53, 0.45),
            "roughness": 0.83, "metallic": 0.0, "nor_strength": 0.85, "max_dim": 512,
        }
        ts["K070RoofTerracotta"] = {
            "diff": "clay_roof_tiles_02_diff.jpg", "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg", "tint": (1.00, 0.67, 0.50),
            "roughness": 0.80, "metallic": 0.0, "nor_strength": 0.85, "max_dim": 512,
        }
        ts["K070RoofWeatheredSlate"] = {
            "diff": "roof_slates_02_diff.jpg", "nor": "roof_slates_02_nor.jpg",
            "rough": None, "tint": (0.66, 0.71, 0.79),
            "roughness": 0.74, "metallic": 0.03, "nor_strength": 0.80, "max_dim": 512,
        }
    except Exception:
        pass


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
    # Mapkit convention: shoelace area2 < 0 gives outward normal (-uz, ux)
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def clean_poly(pts, eps=0.25, max_pts=8):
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


def clip_poly_rect(pts, x0, x1, z0, z1):
    """Sutherland-Hodgman clip of world XZ polygon to axis-aligned rect [x0,x1]x[z0,z1]."""
    def clip_edge(poly, inside, intersect):
        out = []
        n = len(poly)
        if n == 0:
            return out
        for i in range(n):
            a = poly[i]
            b = poly[(i + 1) % n]
            ina, inb = inside(a), inside(b)
            if ina:
                out.append(a)
            if ina != inb:
                out.append(intersect(a, b))
        return out

    def ix_x(val):
        return lambda a, b: (val, a[1] + (b[1] - a[1]) * (val - a[0]) / ((b[0] - a[0]) if abs(b[0] - a[0]) > 1e-9 else 1e-9))
    def ix_z(val):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (val - a[1]) / ((b[1] - a[1]) if abs(b[1] - a[1]) > 1e-9 else 1e-9), val)
    poly = [tuple(p) for p in pts]
    poly = clip_edge(poly, lambda p: p[0] >= x0, ix_x(x0))
    poly = clip_edge(poly, lambda p: p[0] <= x1, ix_x(x1))
    poly = clip_edge(poly, lambda p: p[1] >= z0, ix_z(z0))
    poly = clip_edge(poly, lambda p: p[1] <= z1, ix_z(z1))
    return poly


def _poly_asphalt_clear(scene, poly, margin=0.40):
    """Check polygon vertices, dense edge samples, and radial interior grid clear of GM_ASPHALT."""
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
            x = cx + (p[0] - cx) * f
            z = cz + (p[1] - cz) * f
            pts_test.append((x, z))
    for x, z in pts_test:
        if is_asph(scene, x, z):
            return False
        if margin > 0:
            for k in range(4):
                ang = k * math.pi / 2.0
                if is_asph(scene, x + margin * math.cos(ang), z + margin * math.sin(ang)):
                    return False
    return True


def safe_footprint(scene, pts, min_area=18.0, clip_rect=None):
    if clip_rect is not None:
        pts = clip_poly_rect(pts, clip_rect[0], clip_rect[1], clip_rect[2], clip_rect[3])
        if len(pts) < 3:
            return None
    pts = ensure_ccw(clean_poly(pts))
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.97, 0.93, 0.88, 0.82, 0.76, 0.70, 0.62):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        if _poly_asphalt_clear(scene, test, margin=0.40):
            return test
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def obj_box(scene, cx, cy, cz, sx, sy, sz, mat):
    add_world_box(scene, cx - sx * 0.5, cy - sy * 0.5, cz - sz * 0.5,
                  cx + sx * 0.5, cy + sy * 0.5, cz + sz * 0.5, mat)


def _quad_out(scene, pts_w, mat, hint=None, uvs=None, uv_m=2.0):
    loc = [scene.to_local(*p) for p in pts_w]
    a, b, c = loc[0], loc[1], loc[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if hint is not None and (n[0] * hint[0] + n[1] * hint[1] + n[2] * hint[2]) < 0.0:
        loc = [loc[0], loc[3], loc[2], loc[1]]
        if uvs is not None:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    if uvs is None:
        u = math.dist(pts_w[0], pts_w[1]) / float(uv_m)
        v = math.dist(pts_w[0], pts_w[3]) / float(uv_m)
        uvs = [(0.0, 0.0), (u, 0.0), (u, v), (0.0, v)]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _tri_out(scene, pts_w, mat, hint=None, uvs=None, uv_m=2.0):
    loc = [scene.to_local(*p) for p in pts_w]
    a, b, c = loc[0], loc[1], loc[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if hint is not None and (n[0] * hint[0] + n[1] * hint[1] + n[2] * hint[2]) < 0.0:
        loc = [loc[0], loc[2], loc[1]]
        if uvs is not None:
            uvs = [uvs[0], uvs[2], uvs[1]]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_roof_slope(scene, e0, e1, r1, r0, mat, uv_m=2.0):
    """World-meter scaled roof slope quad: U runs along eave/ridge, V runs up the slope (tile courses).
    Prevents rotated/stretched clay & slate tile UVs on large gable/hip roofs."""
    loc = [scene.to_local(*p) for p in (e0, e1, r1, r0)]
    a, b, c = loc[0], loc[1], loc[2]
    ex1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ex2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (ex1[1] * ex2[2] - ex1[2] * ex2[1], ex1[2] * ex2[0] - ex1[0] * ex2[2], ex1[0] * ex2[1] - ex1[1] * ex2[0])
    L_e = math.dist(e0, e1)
    L_s = math.dist(e0, r0)
    u = L_e / float(uv_m)
    v = L_s / float(uv_m)
    if n[2] < 0.0:
        loc = [loc[0], loc[3], loc[2], loc[1]]
        uvs = [(0.0, 0.0), (0.0, v), (u, v), (u, 0.0)]
    else:
        uvs = [(0.0, 0.0), (u, 0.0), (u, v), (0.0, v)]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_roof_tri(scene, e0, e1, apex, mat, uv_m=2.0):
    """World-meter scaled roof triangle (gable end / hip end): U along eave, V up slope."""
    loc = [scene.to_local(*p) for p in (e0, e1, apex)]
    a, b, c = loc[0], loc[1], loc[2]
    ex1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ex2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (ex1[1] * ex2[2] - ex1[2] * ex2[1], ex1[2] * ex2[0] - ex1[0] * ex2[2], ex1[0] * ex2[1] - ex1[1] * ex2[0])
    u = math.dist(e0, e1) / float(uv_m)
    v = math.dist(e0, apex) / float(uv_m)
    if n[2] < 0.0:
        loc = [loc[0], loc[2], loc[1]]
        uvs = [(0.0, 0.0), (0.5 * u, v), (u, 0.0)]
    else:
        uvs = [(0.0, 0.0), (u, 0.0), (0.5 * u, v)]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def emit_box_frame(scene, fr, u0, u1, y0, y1, d0, d1, mat, outer=True, inner=False,
                   top=True, bottom=True, sides=True):
    """Oriented box attached to facade frame (u0..u1, y0..y1, d0..d1)."""
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    if d1 < d0:
        d0, d1 = d1, d0
    uvm = 2.0
    def P(u, y, d):
        return _face_pt(fr, u, y, d)
    if outer:
        _emit_face_quad(scene, fr, u0, u1, y0, y1, d1, mat)
    if inner:
        _emit_face_quad(scene, fr, u0, u1, y0, y1, d0, mat)
    if top:
        _quad_out(scene, [P(u0, y1, d0), P(u1, y1, d0), P(u1, y1, d1), P(u0, y1, d1)], mat, hint=(0.0, 0.0, 1.0), uv_m=uvm)
    if bottom:
        _quad_out(scene, [P(u0, y0, d0), P(u1, y0, d0), P(u1, y0, d1), P(u0, y0, d1)], mat, hint=(0.0, 0.0, -1.0), uv_m=uvm)
    if sides:
        tx, ty = fr["ux"], -fr["uz"]
        _quad_out(scene, [P(u0, y0, d0), P(u0, y0, d1), P(u0, y1, d1), P(u0, y1, d0)], mat, hint=(-tx, -ty, 0.0), uv_m=uvm)
        _quad_out(scene, [P(u1, y0, d0), P(u1, y0, d1), P(u1, y1, d1), P(u1, y1, d0)], mat, hint=(tx, ty, 0.0), uv_m=uvm)


# ---------------------------------------------------------------------------
# Terrain-conforming ground ribbons (churchyard paths, fire-station apron)
# ---------------------------------------------------------------------------

def emit_ground_ribbon(scene, pts, width=1.8, mat="cobble_cool_de", lift=0.052, skirt=0.14, step=1.8):
    """Emit a terrain-following paved ribbon with buried side skirts (strictly off asphalt)."""
    if len(pts) < 2:
        return False
    # resample polyline
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = cum[-1]
    if tot < 1.2:
        return False
    n = max(1, int(round(tot / float(step))))
    stations = []
    for k in range(n + 1):
        s = tot * k / n
        for i in range(len(pts) - 1):
            if cum[i] <= s <= cum[i + 1] or i == len(pts) - 2:
                t = max(0.0, min(1.0, (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])))
                stations.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                                 pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                break
    # edge offsets
    edges = []
    hw = width * 0.5
    for i, (x, z) in enumerate(stations):
        i0 = max(0, i - 1)
        i1 = min(len(stations) - 1, i + 1)
        dx, dz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        p_l = (x - nx * hw, z - nz * hw)
        p_r = (x + nx * hw, z + nz * hw)
        # validate clear of asphalt incl edges
        for px, pz in ((x, z), p_l, p_r):
            if is_asph(scene, px, pz):
                return False
            for q in (0.18,):
                for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
                    if is_asph(scene, px + q * math.cos(ang), pz + q * math.sin(ang)):
                        return False
        edges.append((x, z, p_l, p_r, nx, nz))
    # emit top strip + side skirts
    for i in range(len(edges) - 1):
        x0, z0, l0, r0, nx0, nz0 = edges[i]
        x1, z1, l1, r1, nx1, nz1 = edges[i + 1]
        yl0 = float(scene.fsb.hgt_at(*l0)) + lift
        yr0 = float(scene.fsb.hgt_at(*r0)) + lift
        yl1 = float(scene.fsb.hgt_at(*l1)) + lift
        yr1 = float(scene.fsb.hgt_at(*r1)) + lift
        _quad_out(scene, [(l0[0], yl0, l0[1]), (r0[0], yr0, r0[1]), (r1[0], yr1, r1[1]), (l1[0], yl1, l1[1])],
                  mat, hint=(0.0, 0.0, 1.0), uv_m=1.5)
        # left & right skirts down to buried base
        for pA0, yA0, pA1, yA1, hx, hz in (
            (l0, yl0, l1, yl1, -nx0, -nz0),
            (r0, yr0, r1, yr1, nx0, nz0),
        ):
            yb0 = float(scene.fsb.hgt_at(*pA0)) - skirt
            yb1 = float(scene.fsb.hgt_at(*pA1)) - skirt
            _quad_out(scene, [(pA0[0], yb0, pA0[1]), (pA1[0], yb1, pA1[1]),
                              (pA1[0], yA1, pA1[1]), (pA0[0], yA0, pA0[1])],
                      mat, hint=(hx, -hz, 0.0), uv_m=1.5)
    # end caps
    for idx_e, sgn in ((0, -1.0), (-1, 1.0)):
        x, z, l, r, nx, nz = edges[idx_e]
        i0 = 0 if idx_e == 0 else len(edges) - 2
        dx = edges[i0 + 1][0] - edges[i0][0]
        dz = edges[i0 + 1][1] - edges[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        hx, hz = sgn * dx / tl, sgn * dz / tl
        yl = float(scene.fsb.hgt_at(*l)) + lift
        yr = float(scene.fsb.hgt_at(*r)) + lift
        ybl = float(scene.fsb.hgt_at(*l)) - skirt
        ybr = float(scene.fsb.hgt_at(*r)) - skirt
        _quad_out(scene, [(l[0], ybl, l[1]), (r[0], ybr, r[1]), (r[0], yr, r[1]), (l[0], yl, l[1])],
                  mat, hint=(hx, -hz, 0.0), uv_m=1.5)
    return True


# ---------------------------------------------------------------------------
# Lean terrain-conforming building shell (true footprint + OBB gable/hip/flat roof)
# ---------------------------------------------------------------------------

GEN_WALLS = ["plaster_cream_de", "K070WallWarm", "K070WallOchre", "plaster_cream_de",
             "K070WallGrey", "K070WallSage", "K070WallRose", "K070WallSlateBlue",
             "K070BrickSand", "plaster_warm_de"]


def classify_height(bld, idx):
    h = float(bld.get("height_m") or 10.65)
    bt = (bld.get("building_type") or "").lower()
    nm0 = (bld.get("name") or "").lower()
    if "hallenbad" in nm0:
        return 10.2
    if "tennisverein" in nm0:
        return 3.9
    if "pfadfinder" in nm0:
        return 3.4
    if "feuerwehr" in nm0:
        return 8.4
    if "schwaelmer" in nm0:
        return 9.4
    if "perfect archery" in nm0:
        return 4.3
    if "buergerhaus" in nm0:
        return 8.4
    if "gemeindehaus" in nm0:
        return 7.8
    if "heilpraxis" in nm0:
        return 8.2
    if "tsv" in nm0:
        return 6.8
    if str(bld.get("id", "")).startswith("Building_DE"):
        return max(3.4, min(24.0, h))
    if bt in ("house", "detached", "semidetached_house", "terrace", "residential"):
        return 7.4 if h > 8.5 else max(5.6, h)
    if bt in ("apartments",):
        return 10.8 if h > 9.0 else h
    if bt in ("garage", "garages", "hut", "carport", "shed"):
        return 3.1
    if bt in ("school", "kindergarten"):
        return 7.4 if h > 9.0 else h
    if bt in ("fire_station",):
        return 8.4
    if bt in ("church",):
        return 10.5
    area = float(bld.get("area_m2") or 0)
    if h > 10.0:
        if area < 80:
            return 6.8
        if area < 170:
            return 8.2
        if area < 400:
            return 9.2
        return 9.8
    return max(3.4, h)


class LeanBld:
    pass


def classify_style(bld, idx):
    nm = (bld.get("name") or "").lower()
    sl = (bld.get("shop_name") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    bid = str(bld.get("id") or "")
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h_total = classify_height(bld, idx)
    tier = 1
    wall = None
    roof = None
    roof_mat = None
    if nm and "pfadfinder" not in nm:
        tier = 2
    if sl or bid in SHOP_INFO:
        tier = 2
    if area >= 300.0 or bt in ("public", "school", "kindergarten", "fire_station", "retail"):
        tier = 2
    if "hallenbad" in nm:
        wall, roof, roof_mat = "ConcreteLightDE", "flat", "K070RoofLight"
    elif "schwaelmer" in nm:
        wall, roof, roof_mat = "K070FachwerkCream", "gable", "roof_slate_de"
    elif "pfadfinder" in nm:
        wall, roof, roof_mat = "K070DarkTimber", "gable", "roof_clay_de"
    elif "feuerwehr" in nm:
        wall, roof, roof_mat = "plaster_cream_de", "gable", "roof_clay_de"
    elif "buergerhaus" in nm:
        wall, roof, roof_mat = "K070WallWarm", "hip", "roof_clay_de"
    elif "gemeindehaus" in nm:
        wall, roof, roof_mat = "plaster_cream_de", "gable", "roof_slate_de"
    elif "heilpraxis" in nm:
        wall, roof, roof_mat = "plaster_cream_de", "hip", "roof_slate_de"
    elif "perfect archery" in nm or "archery" in sl:
        wall, roof, roof_mat = "ConcreteLightDE", "flat", "K070RoofLight"
    elif "tsv" in nm:
        wall, roof, roof_mat = "ConcreteLightDE", "flat", "K070RoofLight"
    elif "tennisverein" in nm:
        wall, roof, roof_mat = "plaster_cream_de", "flat", "K070RoofLight"
    elif bid == "Building_DEHE06180000uWZs" or "pflanzenhof" in nm or "planzenhof" in sl:
        wall, roof, roof_mat = "K070WallWarm", "flat", "K070RoofLight"
    elif bt in ("garage", "garages", "carport", "shed", "greenhouse"):
        wall, roof, roof_mat = "K070WallGrey", "flat", "K070RoofLight"
        tier = max(tier, 1)
    elif bt == "hut":
        wall, roof, roof_mat = "K070DarkTimber", "gable", "roof_clay_de"

    if wall is None:
        # wall palette
        if bt in ("apartments", "residential") or h_total >= 10.5:
            wall = ["K070WallWarm", "plaster_cream_de", "K070WallOchre", "K070WallGrey"][idx % 4]
        elif "brick" in (bld.get("building_material") or "").lower() or "brick" in (bld.get("building_colour") or "").lower():
            wall = "K070BrickSand" if idx % 2 == 0 else "K070BrickRed"
        else:
            wall = GEN_WALLS[idx % len(GEN_WALLS)]

    if roof is None:
        if "flat" in rshape:
            roof, roof_mat = "flat", "K070RoofLight"
        elif bt in ("garage", "garages", "carport", "shed", "greenhouse", "hut"):
            roof, roof_mat = "flat", "K070RoofLight"
        elif h_total <= 3.4 and area < 120:
            roof, roof_mat = "flat", "K070RoofLight"
        elif "hip" in rshape:
            roof = "hip"
            roof_mat = "roof_slate_de" if any(k in rcol for k in ("slate", "grey", "gray", "black", "anthra")) else "roof_clay_de"
        elif "gable" in rshape or "pitch" in rshape or "half" in rshape:
            roof = "gable"
            roof_mat = "roof_slate_de" if any(k in rcol for k in ("slate", "grey", "gray", "black", "anthra")) else "roof_clay_de"
        elif (area > 520 and h_total < 10.0) or (bt in ("school", "kindergarten") and area > 420):
            roof, roof_mat = "flat", "K070RoofLight"
        else:
            if idx % 11 == 0 or (idx % 8 == 0 and area > 90 and area < 200):
                roof = "hip"
            elif idx % 17 == 0 and area > 110:
                roof, roof_mat = "flat", "K070RoofLight"
            else:
                roof = "gable"
            if roof != "flat":
                roof_mat = "roof_slate_de" if (idx % 3 == 0) else "roof_clay_de"
    # Cycle 4: consolidated roof palette (base clay + slate PBR only) to reclaim 130-300 KiB headroom
    # so all 7 GLBs stay <= 2.15 MiB with crisp 512px/384px textures and world-scaled tile UVs.
    return wall, roof, roof_mat, tier, h_total


SHOP_INFO = {
    "way/368672307": [
        {"target": (1917.3, -3042.5), "text": "Doenche Apotheke", "bg": (160, 28, 32), "fg": (250, 248, 242), "awn": "K070AwnRed"},
        {"target": (1931.2, -3041.2), "text": "Meyers Cafe", "bg": (98, 58, 32), "fg": (248, 238, 216), "awn": "K070AwnWarm"},
    ],
    "way/368672288": [
        {"target": (1993.3, -3094.3), "text": "La Piazza", "bg": (24, 86, 46), "fg": (250, 246, 232), "awn": "K070AwnBurgundy"},
    ],
    "way/368537525": [
        {"target": (1994.1, -3054.9), "text": "Knittel & Knittel", "bg": (28, 58, 112), "fg": (248, 248, 244), "awn": "K070AwnBlue"},
        {"target": (1983.8, -3054.5), "text": "Buergerhaus", "bg": (86, 40, 28), "fg": (248, 236, 212), "awn": None},
    ],
    "way/231411483": [
        {"target": (1916.3, -3206.2), "text": "Gabriels Boddel Shop", "bg": (112, 24, 34), "fg": (250, 242, 224), "awn": "K070AwnBurgundy"},
    ],
    "way/789302172": [
        {"target": (1669.0, -3208.0), "text": "Blumen Geidies", "bg": (30, 94, 56), "fg": (250, 246, 230), "awn": "K070AwnGreen"},
    ],
    "way/368540317": [
        {"target": (2185.2, -3226.0), "text": "Friseurteam Schlett", "bg": (146, 36, 44), "fg": (250, 248, 244), "awn": "K070AwnBurgundy"},
    ],
    "way/368540322": [
        {"target": (2211.3, -3226.3), "text": "Naturkost Quer Beet", "bg": (36, 104, 54), "fg": (250, 246, 230), "awn": "K070AwnGreen"},
    ],
    "way/368540318": [
        {"target": (2191.8, -3241.2), "text": "Gutes vom Land", "bg": (152, 110, 38), "fg": (44, 34, 20), "awn": "K070AwnWarm"},
    ],
    "Building_DEHE06180000vhzX": [
        {"target": (2434.9, -3391.7), "text": "Aenderungsschneiderei", "bg": (46, 58, 84), "fg": (248, 246, 242), "awn": None},
    ],
    "Building_DEHE06180000uWZs": [
        {"target": (2598.9, -3400.8), "text": "Pflanzenhof Nordshausen", "bg": (26, 88, 46), "fg": (248, 246, 232), "awn": "K070AwnGreen"},
    ],
    "way/418970177": [
        {"target": (2076.5, -3326.8), "text": "PERFECT ARCHERY", "bg": (22, 60, 38), "fg": (248, 246, 236), "awn": None},
    ],
}


def _obb_from_fp(fp):
    """Minimum-area oriented bounding rectangle around footprint points."""
    best = None
    n = len(fp)
    for i in range(n):
        x0, z0 = fp[i]
        x1, z1 = fp[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in fp]
        vs = [p[0] * vx + p[1] * vz for p in fp]
        u0, u1 = min(us), max(us)
        v0, v1 = min(vs), max(vs)
        lu, lv = u1 - u0, v1 - v0
        ar = lu * lv
        if best is None or ar < best["ar"]:
            cu = 0.5 * (u0 + u1)
            cv = 0.5 * (v0 + v1)
            cx = cu * ux + cv * vx
            cz = cu * uz + cv * vz
            if lu >= lv:
                best = {"ar": ar, "cx": cx, "cz": cz, "ux": ux, "uz": uz, "vx": vx, "vz": vz, "lu": lu, "lv": lv}
            else:
                best = {"ar": ar, "cx": cx, "cz": cz, "ux": vx, "uz": vz, "vx": ux, "vz": uz, "lu": lv, "lv": lu}
    return best


def build_shell(scene, bld, idx, block_id, clip_rect=None):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint(scene, poly, min_area=18.0, clip_rect=clip_rect)
    if fp is None:
        return None
    fp = ensure_ccw(fp)
    n = len(fp)
    cx, cz = poly_centroid(fp)
    area = abs(poly_signed_area(fp))
    # Cycle 3: deterministic per-building style index so seam-split pieces share identical wall/roof treatment
    style_idx = sum((i + 1) * ord(c) for i, c in enumerate(str(bld.get("id") or bld.get("name") or ""))) % 9973
    wall_mat, roof_style, roof_mat, tier, h_total = classify_style(bld, style_idx)
    fsb = scene.fsb
    # Ground minimum over footprint samples
    ys = [float(fsb.hgt_at(p[0], p[1])) for p in fp] + [float(fsb.hgt_at(cx, cz))]
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        ys.append(float(fsb.hgt_at(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))))
    gmin = min(ys)
    y_bot = gmin - 1.35
    obb = _obb_from_fp(fp) if n >= 4 else None
    if roof_style in ("gable", "hip") and (obb is None or min(obb["lu"], obb["lv"]) < 2.6):
        roof_style, roof_mat = "flat", "K070RoofLight"

    if roof_style == "flat":
        roof_h = 0.0
        y_eave = gmin + max(2.35, h_total - 0.30)
        y_ridge = y_eave
    else:
        lv = obb["lv"]
        roof_h = min(3.3, max(1.35, lv * 0.32))
        y_eave = gmin + max(2.5, h_total - roof_h)
        roof_h = max(1.2, gmin + h_total - y_eave)
        y_ridge = y_eave + roof_h

    lb = LeanBld()
    lb.scene = scene
    lb.name = f"{block_id}_b{idx:03d}"
    lb.fp = fp
    lb.n_edges = n
    lb.cx, lb.cz = cx, cz
    lb.area = area
    lb.gmin = gmin
    lb.y_bot = y_bot
    lb.y_eave = y_eave
    lb.y_ridge = y_ridge
    lb.roof_style = roof_style
    lb.roof_mat = roof_mat
    lb.wall_mat = wall_mat
    lb.tier = tier
    lb.h_total = h_total
    lb.obb = obb
    lb.rec = bld
    lb.shop_face = None
    lb.shop_faces = set()
    lb.has_windows = False
    lb.faces = []
    for i in range(n):
        p0 = fp[i]
        p1 = fp[(i + 1) % n]
        fr = _face_frame(p0, p1, y_bot, y_eave)
        lb.faces.append(fr)
    lb.main_edge = max(range(n), key=lambda i: lb.faces[i]["L"])
    lb.second_edge = sorted(range(n), key=lambda i: -lb.faces[i]["L"])[1] if n > 1 else lb.main_edge

    # Walls (single buried quad per true OSM footprint edge)
    for fr in lb.faces:
        _emit_face_quad(scene, fr, 0.0, fr["L"], y_bot, y_eave, 0.0, wall_mat)

    # Cycle 3: subtle corner quoin / downspout trim on tier-2 & tall gabled houses (vertical pipe at a corner)
    if (tier >= 2 or (roof_style == "gable" and area >= 85.0 and style_idx % 3 == 0)) and n >= 3:
        fr0 = lb.faces[0]
        L0 = fr0["L"]
        if L0 >= 3.0:
            # vertical 3-sided downspout riser + top hopper + bottom shoe at right edge of main face
            uc_pipe = max(0.35, L0 - 0.35)
            pipe_mat = "K070SteelGrey" if tier >= 2 else "K070PlinthDark"
            _emit_face_quad(scene, fr0, uc_pipe - 0.065, uc_pipe + 0.095, gmin + 0.18, y_eave - 0.12, 0.12, pipe_mat)
            # hopper box near eave
            emit_box_frame(scene, fr0, uc_pipe - 0.14, uc_pipe + 0.16, y_eave - 0.34, y_eave - 0.10, 0.0, 0.20, pipe_mat,
                           outer=True, inner=False, top=True, bottom=True, sides=True)

    # Roof
    if roof_style in ("gable", "hip"):
        ux, uz, vx, vz = obb["ux"], obb["uz"], obb["vx"], obb["vz"]
        ocx, ocz = obb["cx"], obb["cz"]
        ov = 0.22
        hlu = obb["lu"] * 0.5 + ov
        hlv = obb["lv"] * 0.5 + ov
        def wp(su, sv, y):
            return (ocx + ux * su + vx * sv, y, ocz + uz * su + vz * sv)
        A0 = wp(-hlu, -hlv, y_eave); A1 = wp(-hlu, hlv, y_eave)
        B0 = wp(hlu, -hlv, y_eave); B1 = wp(hlu, hlv, y_eave)
        if roof_style == "gable":
            r0 = wp(-hlu, 0.0, y_ridge); r1 = wp(hlu, 0.0, y_ridge)
        else:
            half = max(0.0, (2.0 * hlu - 2.0 * hlv * 0.62) * 0.5)
            if half < 0.45:
                half = 0.0
            r0 = wp(-half, 0.0, y_ridge); r1 = wp(half, 0.0, y_ridge)
        up = (0.0, 0.0, 1.0)
        # Cycle 4: world-meter scaled roof slopes (U along eave = tile columns, V up slope = courses)
        _emit_roof_slope(scene, A0, B0, r1, r0, roof_mat, uv_m=2.0)
        _emit_roof_slope(scene, A1, B1, r1, r0, roof_mat, uv_m=2.0)
        if roof_style == "gable":
            # gable triangles (wall material)
            _tri_out(scene, [A0, A1, r0], wall_mat, hint=(-ux, uz, 0.0))
            _tri_out(scene, [B0, B1, r1], wall_mat, hint=(ux, -uz, 0.0))
        else:
            _emit_roof_tri(scene, A0, A1, r0, roof_mat, uv_m=2.0)
            _emit_roof_tri(scene, B0, B1, r1, roof_mat, uv_m=2.0)
    else:
        # flat roof deck fan inside parapet top (eave) 0.22 m below wall top
        deck_y = y_eave - 0.22
        c_loc = scene.to_local(cx, deck_y, cz)
        c_idx = scene.mesh.add_vert(*c_loc)
        edge_idx = [scene.mesh.add_vert(*scene.to_local(p[0], deck_y, p[1])) for p in fp]
        inv = 1.0 / 2.0
        for i in range(n):
            j = (i + 1) % n
            p0 = fp[i]; p1 = fp[j]
            e1 = (p1[0] - p0[0], p1[1] - p0[1])
            e2 = (cx - p0[0], cz - p0[1])
            # upward normal check in local coordinates (local z is up)
            l0 = scene.to_local(p0[0], deck_y, p0[1]); l1 = scene.to_local(p1[0], deck_y, p1[1])
            ex = (l1[0] - l0[0], l1[1] - l0[1])
            ey = (c_loc[0] - l0[0], c_loc[1] - l0[1])
            if ex[0] * ey[1] - ex[1] * ey[0] >= 0:
                ids = (c_idx, edge_idx[i], edge_idx[j])
            else:
                ids = (c_idx, edge_idx[j], edge_idx[i])
            uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
            scene.mesh.add_face(ids, "K070RoofEdge" if roof_mat == "K070RoofLight" else roof_mat, uvs=uvs, smooth=False)

    # Rich plinth band on tier 2
    if tier >= 2:
        for fr in lb.faces:
            if fr["L"] >= 2.8:
                _emit_face_quad(scene, fr, 0.0, fr["L"], gmin - 0.12, gmin + 0.52, 0.035, "K070PlinthDark")

    # Cycle 3: subtle stone drip cornice / header band under eaves on tier-2 and tall gabled houses
    if roof_style in ("gable", "hip") and (tier >= 2 or (area >= 75.0 and h_total >= 7.2 and style_idx % 2 == 0)):
        band_mat = "K070StoneSill" if (tier >= 2 or style_idx % 3 == 0) else "K070PlinthDark"
        for fr in lb.faces:
            if fr["L"] >= 3.2:
                _emit_face_quad(scene, fr, 0.0, fr["L"], y_eave - 0.20, y_eave - 0.06, 0.055, band_mat)

    # Cycle 3: usable attic/gable-face window + chimney stack on suitable gable houses
    if roof_style == "gable" and obb is not None and area >= 55.0 and min(obb["lu"], obb["lv"]) >= 4.2:
        # find the two short gable-end faces (normal along obb u axis)
        ux, uz = obb["ux"], obb["uz"]
        gb_faces = []
        for fr in lb.faces:
            if fr["L"] >= 3.4 and abs(fr["nx"] * ux + fr["nz"] * uz) > 0.75:
                gb_faces.append(fr)
        if gb_faces:
            frg = gb_faces[0]
            Lg = frg["L"]
            gh_avail = lb.y_ridge - y_eave
            if gh_avail >= 1.25:
                gww = 0.74
                gwh = min(0.92, gh_avail * 0.52)
                gy0 = y_eave + (gh_avail - gwh) * 0.46
                ucg = Lg * 0.5
                emit_lean_window(scene, frg, ucg, gy0, gww, gwh, FRAME_MATS[(style_idx + 1) % len(FRAME_MATS)], rich=False)

    # Collision box (footprint OBB)
    if obb is not None:
        scene.register_collision_box(lb.name, "building", obb["cx"], obb["cz"], obb["lu"], obb["lv"],
                                     math.degrees(math.atan2(obb["uz"], obb["ux"])),
                                     gmin, h_total, footprint_xz=[[round(float(p[0]), 2), round(float(p[1]), 2)] for p in fp])
    else:
        scene.register_collision_box(lb.name, "building", cx, cz, max(2.0, area ** 0.5), max(2.0, area ** 0.5),
                                     0.0, gmin, h_total, footprint_xz=[[round(float(p[0]), 2), round(float(p[1]), 2)] for p in fp])

    # Chimney for pitched roofs (approx 1/3 of buildings + all tier 2)
    if roof_style in ("gable", "hip") and obb is not None and (tier >= 2 or style_idx % 3 == 0) and area < 420:
        ux, uz = obb["ux"], obb["uz"]
        off = (0.28 if style_idx % 2 == 0 else -0.28) * obb["lu"] * 0.5
        mx = obb["cx"] + ux * off
        mz = obb["cz"] + uz * off
        top = y_ridge + 0.78
        base = y_ridge - 0.85
        add_world_box(scene, mx - 0.28, base, mz - 0.28, mx + 0.28, top, mz + 0.28, "K070Chimney")
        add_world_box(scene, mx - 0.36, top, mz - 0.36, mx + 0.36, top + 0.11, mz + 0.36, "K070PlinthDark")

    return lb


# ---------------------------------------------------------------------------
# Windows / doors / shopfronts / wall signs (budgeted in pass 2)
# ---------------------------------------------------------------------------

def emit_lean_window(scene, fr, uc, y0, ww, wh, frame_mat, rich=False, reveal=False, sill_mat="K070StoneSill"):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    if reveal:
        # Compact true recessed window reveal: dark shadow recess, inset glass, four frame returns,
        # projecting stone sill (front + top), stone lintel, mullion + transom (~44 verts vs 12 rich).
        d_rev = 0.020
        _emit_face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y0 - 0.06, y1 + 0.06, d_rev, "K070PlinthDark")
        # inset glass plane (creates visible depth against proud wall surround)
        _emit_face_quad(scene, fr, u0 + 0.07, u1 - 0.07, y0 + 0.07, y1 - 0.07, d_rev + 0.018,
                        "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.44, 0.94))
        # frame returns around the inset glass
        _emit_face_quad(scene, fr, u0 - 0.02, u1 + 0.02, y1 - 0.07, y1 + 0.03, 0.045, frame_mat)
        _emit_face_quad(scene, fr, u0 - 0.02, u1 + 0.02, y0 - 0.03, y0 + 0.07, 0.045, frame_mat)
        _emit_face_quad(scene, fr, u0 - 0.02, u0 + 0.07, y0 + 0.07, y1 - 0.07, 0.045, frame_mat)
        _emit_face_quad(scene, fr, u1 - 0.07, u1 + 0.02, y0 + 0.07, y1 - 0.07, 0.045, frame_mat)
        # mullion + transom
        um = 0.5 * (u0 + u1)
        _emit_face_quad(scene, fr, um - 0.028, um + 0.028, y0 + 0.07, y1 - 0.07, 0.052, frame_mat)
        ym = y0 + wh * 0.62
        _emit_face_quad(scene, fr, u0 + 0.07, u1 - 0.07, ym - 0.028, ym + 0.028, 0.052, frame_mat)
        # projecting stone sill: front face + top face (16 verts)
        _emit_face_quad(scene, fr, u0 - 0.15, u1 + 0.15, y0 - 0.13, y0 - 0.01, 0.155, sill_mat)
        p0 = _face_pt(fr, u0 - 0.15, y0 - 0.01, 0.0)
        p1 = _face_pt(fr, u1 + 0.15, y0 - 0.01, 0.0)
        p2 = _face_pt(fr, u1 + 0.15, y0 - 0.01, 0.155)
        p3 = _face_pt(fr, u0 - 0.15, y0 - 0.01, 0.155)
        _quad_out(scene, [p0, p1, p2, p3], sill_mat, hint=(0.0, 0.0, 1.0), uv_m=2.0)
        # lintel header front face
        _emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y1 + 0.015, y1 + 0.115, 0.105, sill_mat)
        # subtle side cheeks of sill front return (2 quads -> 8 verts)
        for ue, sgn in ((u0 - 0.15, -1.0), (u1 + 0.15, 1.0)):
            q0 = _face_pt(fr, ue, y0 - 0.13, 0.0)
            q1 = _face_pt(fr, ue, y0 - 0.13, 0.155)
            q2 = _face_pt(fr, ue, y0 - 0.01, 0.155)
            q3 = _face_pt(fr, ue, y0 - 0.01, 0.0)
            _quad_out(scene, [q0, q1, q2, q3], sill_mat,
                      hint=(fr["ux"] * sgn, -fr["uz"] * sgn, 0.0), uv_m=2.0)
        return
    _emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.07, y1 + 0.07, 0.026, frame_mat)
    _emit_face_quad(scene, fr, u0, u1, y0, y1, 0.046, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.44, 0.94))
    if rich:
        um = 0.5 * (u0 + u1)
        _emit_face_quad(scene, fr, um - 0.032, um + 0.032, y0, y1, 0.058, frame_mat)
        ym = y0 + wh * 0.62
        _emit_face_quad(scene, fr, u0, u1, ym - 0.032, ym + 0.032, 0.058, frame_mat)
        # projecting 3D sill
        p0 = _face_pt(fr, u0 - 0.10, y0 - 0.07, 0.026)
        p1 = _face_pt(fr, u1 + 0.10, y0 - 0.07, 0.026)
        p2 = _face_pt(fr, u1 + 0.10, y0 - 0.07, 0.12)
        p3 = _face_pt(fr, u0 - 0.10, y0 - 0.07, 0.12)
        _quad_out(scene, [p0, p1, p2, p3], sill_mat, hint=(0.0, 0.0, 1.0), uv_m=2.0)


def emit_lean_door(scene, fr, uc, y0, w=1.04, h=2.08, frame_mat="DarkMetalFrameDE", door_mat="K070DoorTimber", portal=False):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    if portal:
        # Rich recessed stone portal (tier-2 / entrances): dark shadow surround, inset door leaf,
        # glazed transom, stone lintel & projecting threshold step (~48 verts)
        _emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y0 - 0.02, y0 + h + 0.12, 0.028, "K070PlinthDark")
        _emit_face_quad(scene, fr, u0, u1, y0, y0 + h, 0.050, "K070GothicLead")
        _emit_face_quad(scene, fr, u0 + 0.05, u1 - 0.05, y0 + 0.04, y0 + h - 0.04, 0.060, door_mat)
        um = 0.5 * (u0 + u1)
        _emit_face_quad(scene, fr, um - 0.016, um + 0.016, y0 + 0.04, y0 + h - 0.04, 0.066, "K070PlinthDark")
        if h >= 1.95 and (u1 - u0) >= 1.10:
            tm = min(0.30, (u1 - u0) * 0.28)
            _emit_face_quad(scene, fr, u0 + tm, u1 - tm, y0 + h - 0.40, y0 + h - 0.10, 0.066, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.44, 0.94))
        _emit_face_quad(scene, fr, u0 - 0.16, u1 + 0.16, y0 + h + 0.10, y0 + h + 0.22, 0.135, "K070StoneSill")
        p0 = _face_pt(fr, u0 - 0.18, y0 - 0.04, 0.0)
        p1 = _face_pt(fr, u1 + 0.18, y0 - 0.04, 0.0)
        p2 = _face_pt(fr, u1 + 0.18, y0 - 0.04, 0.36)
        p3 = _face_pt(fr, u0 - 0.18, y0 - 0.04, 0.36)
        _quad_out(scene, [p0, p1, p2, p3], "K070StoneSill", hint=(0.0, 0.0, 1.0), uv_m=1.5)
        return
    # Lean door: outer dark surround + inset shadow gap + door leaf (3 quads)
    _emit_face_quad(scene, fr, u0 - 0.09, u1 + 0.09, y0 - 0.02, y0 + h + 0.09, 0.028, frame_mat)
    _emit_face_quad(scene, fr, u0 - 0.01, u1 + 0.01, y0, y0 + h + 0.01, 0.045, "K070PlinthDark")
    _emit_face_quad(scene, fr, u0, u1, y0, y0 + h, 0.054, door_mat)


def _make_sign_key(scene, text, bg, fg):
    return scene.mat_bank.make_shop_sign_tex(text[:26], bg_rgb=tuple(bg), fg_rgb=tuple(fg))


def add_shop_facade(scene, lb, face_idx, spec, awn_mat=None, glazing_only=False):
    fr = lb.faces[face_idx]
    L = fr["L"]
    margin = min(1.15, max(0.55, L * 0.065))
    u0, u1 = margin, L - margin
    if u1 - u0 < 3.2:
        return False
    g = lb.gmin
    y_eave = lb.y_eave
    # Fascia band position
    y_f1 = min(y_eave - 0.25, g + 3.05)
    if y_f1 - g < 2.8:
        y_f1 = g + 2.78
    y_f0 = y_f1 - 0.62
    y_g0 = g + 0.36
    y_g1 = y_f0 - 0.03
    if y_g1 - y_g0 < 1.35:
        y_g1 = max(y_g0 + 1.35, y_g1)
        y_f0 = y_g1 + 0.03
        y_f1 = y_f0 + 0.62
    # Kickplate
    _emit_face_quad(scene, fr, u0, u1, g - 0.06, y_g0, 0.032, "K070PlinthDark")
    # Glazing
    _emit_face_quad(scene, fr, u0 + 0.12, u1 - 0.12, y_g0, y_g1, 0.046, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Vertical mullions + transom
    n_m = max(2, int(round((u1 - u0) / 1.9)))
    for k in range(n_m + 1):
        um = u0 + 0.12 + (u1 - u0 - 0.24) * k / float(n_m)
        _emit_face_quad(scene, fr, um - 0.048, um + 0.048, y_g0, y_g1, 0.062, "DarkMetalFrameDE")
    if y_g1 - y_g0 > 1.8:
        yt = y_g0 + 1.45
        _emit_face_quad(scene, fr, u0 + 0.12, u1 - 0.12, yt - 0.035, yt + 0.035, 0.064, "DarkMetalFrameDE")
    # Sign fascia board
    key = _make_sign_key(scene, spec["text"], spec["bg"], spec.get("fg", (248, 246, 238)))
    _emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y_f0, y_f1, 0.115, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Fascia trim rails top/bottom
    _emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y_f0 - 0.05, y_f0, 0.17, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y_f1, y_f1 + 0.05, 0.17, "DarkMetalFrameDE")
    # Awning
    if awn_mat:
        drop = 0.48
        d_out = 1.05
        P = _face_pt
        pts = [P(fr, u0 + 0.02, y_f0 - 0.05, 0.045), P(fr, u1 - 0.02, y_f0 - 0.05, 0.045),
               P(fr, u1 - 0.02, y_f0 - 0.05 - drop, d_out), P(fr, u0 + 0.02, y_f0 - 0.05 - drop, d_out)]
        _quad_out(scene, pts, awn_mat, hint=(fr["nx"], -fr["nz"], 0.8), uv_m=1.5)
    return True


def add_wall_sign(scene, lb, face_idx, text, bg, fg, w=2.8, h=0.62, uc=None, yc=None):
    fr = lb.faces[face_idx]
    L = fr["L"]
    if uc is None:
        uc = L * 0.5
    if yc is None:
        yc = lb.gmin + 3.35
    if uc - w * 0.5 < 0.2 or uc + w * 0.5 > L - 0.2:
        w = max(1.2, L - 0.6)
        uc = L * 0.5
    key = _make_sign_key(scene, text, bg, fg)
    _emit_face_quad(scene, fr, uc - w * 0.5, uc + w * 0.5, yc - h * 0.5, yc + h * 0.5, 0.115, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    _emit_face_quad(scene, fr, uc - w * 0.5 - 0.06, uc + w * 0.5 + 0.06, yc - h * 0.5 - 0.05, yc + h * 0.5 + 0.05, 0.065, "DarkMetalFrameDE")
    return key


def pick_face_towards(lb, tx, tz, min_len=5.5):
    best = None
    best_score = -1e9
    for i, fr in enumerate(lb.faces):
        if fr["L"] < min_len:
            continue
        mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
        mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
        dx, dz = tx - mx, tz - mz
        d = math.hypot(dx, dz) or 1.0
        dot = (dx * fr["nx"] + dz * fr["nz"]) / d
        score = dot - 0.0015 * d + 0.02 * min(fr["L"], 20.0)
        if score > best_score:
            best_score = score
            best = i
    return best


def pick_face_to_street(scene, lb, min_len=7.0):
    best = None
    best_d = 1e9
    for i, fr in enumerate(lb.faces):
        if fr["L"] < min_len:
            continue
        mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
        mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
        for d in (3.0, 4.5, 6.0, 8.0, 10.0, 13.0):
            if is_asph(scene, mx + fr["nx"] * d, mz + fr["nz"] * d):
                if d < best_d:
                    best_d = d
                    best = i
                break
    if best is None:
        return pick_face_towards(lb, lb.cx + (lb.faces[lb.main_edge]["nx"]) * 20.0,
                                 lb.cz + (lb.faces[lb.main_edge]["nz"]) * 20.0, min_len=4.5)
    return best


def pick_shop_face(lb, used, target, min_len=5.0):
    best = None
    best_score = -1e9
    for i, fr in enumerate(lb.faces):
        if i in used or fr["L"] < min_len:
            continue
        mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
        mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
        dx, dz = target[0] - mx, target[1] - mz
        d = math.hypot(dx, dz) or 1.0
        dot = (dx * fr["nx"] + dz * fr["nz"]) / d
        score = dot - 0.0015 * d + 0.025 * min(fr["L"], 22.0)
        if score > best_score:
            best_score = score
            best = i
    return best


# ---------------------------------------------------------------------------
# HERO: Klosterkirche Nordshausen (bespoke, Cycle 2 deep stone detail)
# ---------------------------------------------------------------------------

def emit_arch_window(scene, fr, uc, w, y0, h, trim_mat, arch_h=None, louvre=False):
    """Deep Gothic pointed lancet: recessed glass + projecting sandstone jambs/arch/sill + tracery."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return _face_pt(fr, u, y, d)

    u0, u1 = uc - w * 0.5, uc + w * 0.5
    ym = y0 + h * 0.70
    y1 = y0 + h
    d_glass = 0.05
    d_trim = 0.30
    glass_mat = "THA7WindowAtlasDE"
    # Deep shadow reveal (dark lead border behind outer stone frame)
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0 + 0.03, y1, 0.045, "K070GothicLead")
    # Lower rectangular glass with lead tracery
    _emit_face_quad(scene, fr, u0 + 0.17, u1 - 0.17, y0 + 0.14, ym, d_glass + 0.012, glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95))
    apex = ((u0 + u1) * 0.5, y1 - 0.16)
    scene.mesh.add_tri_world(
        scene.to_local(*P(u0 + 0.17, ym, d_glass + 0.012)),
        scene.to_local(*P(u1 - 0.17, ym, d_glass + 0.012)),
        scene.to_local(*P(apex[0], apex[1], d_glass + 0.012)),
        glass_mat, uvs=[(0.2, 0.1), (0.8, 0.1), (0.5, 0.9)],
    )
    # Projecting sandstone jamb boxes (true 30 cm depth)
    for sa, sb in ((u0 - 0.04, u0 + 0.15), (u1 - 0.15, u1 + 0.04)):
        emit_box_frame(scene, fr, sa, sb, y0, ym, 0.0, d_trim, trim_mat)
    # Pointed arch voussoir blocks (two sloped outer strips projecting 30 cm)
    for sgn, sa, sb in ((-1.0, u0 - 0.04, u0 + 0.15), (1.0, u1 + 0.04, u1 - 0.15)):
        pa_b = P(sa, ym, d_trim); pb_b = P(sb, ym + 0.02, d_trim)
        pa_t = P(uc, y1 + 0.06, d_trim); pb_t = P(uc, y1 + 0.14, d_trim)
        _quad_out(scene, [pa_b, pb_b, pb_t, pa_t], trim_mat, hint=(nx, -nz, 0.0), uv_m=2.0)
        # inner reveal sloped shadow strip
        _quad_out(scene, [P(sa, ym, 0.06), P(uc, y1 - 0.02, 0.06), P(uc, y1 + 0.06, d_trim), P(sa, ym, d_trim)],
                  "K070GothicLead", hint=(nx, -nz, -0.2), uv_m=2.0)
    # Top hood molding
    emit_box_frame(scene, fr, uc - 0.14, uc + 0.14, y1 + 0.06, y1 + 0.22, 0.0, 0.38, trim_mat)
    # Stone mullion + transom bars (paired/triple lancet Gothic tracery)
    um = (u0 + u1) * 0.5
    emit_box_frame(scene, fr, um - 0.072, um + 0.072, y0 + 0.12, ym, 0.04, 0.36, trim_mat, top=False, bottom=False)
    emit_box_frame(scene, fr, u0 + 0.14, u1 - 0.14, ym - 0.07, ym + 0.07, 0.04, 0.34, trim_mat, top=True, bottom=True)
    if w >= 1.55:
        # twin inner lancet mullions + pointed sub-arches + quatrefoil oculus in the head
        for frac in (0.33, 0.67):
            us = u0 + w * frac
            emit_box_frame(scene, fr, us - 0.056, us + 0.056, y0 + 0.14, ym + 0.10, 0.04, 0.30, trim_mat, top=False, bottom=False)
            # sloped sub-arch voussoir from each mullion to the central pointed head
            pa_b = P(us + 0.056 * (1 if frac < 0.5 else -1), ym + 0.08, 0.29)
            pb_b = P(us - 0.056 * (1 if frac < 0.5 else -1), ym + 0.08, 0.29)
            pc_t = P(uc, y1 - 0.04, 0.29)
            pd_t = P(uc if frac < 0.5 else uc, y1 - 0.04, 0.29)
            _quad_out(scene, [pa_b, pb_b, pc_t, pd_t], trim_mat, hint=(nx, -nz, 0.0), uv_m=2.0)
        # tracery oculus diamond ring in pointed head
        r_oc = min(0.26, w * 0.15)
        y_oc = y1 - 0.56
        for k in range(6):
            a0 = 2 * math.pi * k / 6.0
            a1 = 2 * math.pi * (k + 1) / 6.0
            oa = P(uc + math.cos(a0) * r_oc, y_oc + math.sin(a0) * r_oc * 1.1, 0.25)
            ob = P(uc + math.cos(a1) * r_oc, y_oc + math.sin(a1) * r_oc * 1.1, 0.25)
            ia = P(uc + math.cos(a0) * r_oc * 0.62, y_oc + math.sin(a0) * r_oc * 0.62 * 1.1, 0.28)
            ib = P(uc + math.cos(a1) * r_oc * 0.62, y_oc + math.sin(a1) * r_oc * 0.62 * 1.1, 0.28)
            _quad_out(scene, [oa, ob, ib, ia], trim_mat, hint=(nx, -nz, 0.0), uv_m=2.0)
        _emit_face_quad(scene, fr, uc - r_oc * 0.58, uc + r_oc * 0.58, y_oc - r_oc * 0.58, y_oc + r_oc * 0.58, 0.055, "K070GothicLead")
    # Deep projecting sill with molded drip edge
    emit_box_frame(scene, fr, u0 - 0.22, u1 + 0.22, y0 - 0.20, y0 - 0.04, 0.0, 0.42, trim_mat)
    emit_box_frame(scene, fr, u0 - 0.28, u1 + 0.28, y0 - 0.28, y0 - 0.20, 0.0, 0.48, trim_mat, top=False, bottom=True)
    if louvre:
        for k in range(4):
            yl = y0 + h * (0.24 + 0.13 * k)
            _emit_face_quad(scene, fr, u0 + 0.18, u1 - 0.18, yl, yl + 0.11, 0.20, "K070GothicLead")


def _emit_box_on_face(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    scene.mesh.add_quad_auto_uv(P(u0, y0, d1), P(u1, y0, d1), P(u1, y1, d1), P(u0, y1, d1), mat, uv_scale=2.0)
    scene.mesh.add_quad_auto_uv(P(u0, y1, d0), P(u1, y1, d0), P(u1, y1, d1), P(u0, y1, d1), mat, uv_scale=2.0, force_up=True)
    scene.mesh.add_quad_auto_uv(P(u1, y0, d1), P(u1, y0, d0), P(u1, y1, d0), P(u1, y1, d1), mat, uv_scale=2.0)
    scene.mesh.add_quad_auto_uv(P(u0, y0, d0), P(u0, y0, d1), P(u0, y1, d1), P(u0, y1, d0), mat, uv_scale=2.0)


def _emit_face_band(scene, fr, u0, u1, y0, y1, d, mat):
    _emit_face_quad(scene, fr, u0, u1, y0, y1, d, mat)
    p_top_a = _face_pt(fr, u0, y1, 0.0)
    p_top_b = _face_pt(fr, u1, y1, 0.0)
    p_top_c = _face_pt(fr, u1, y1, d)
    p_top_d = _face_pt(fr, u0, y1, d)
    _quad_out(scene, [p_top_a, p_top_b, p_top_c, p_top_d], mat, hint=(0.0, 0.0, 1.0), uv_m=2.0)


def _rect_faces(corners_ccw):
    pts = list(corners_ccw)
    n = len(pts)
    area2 = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        area2 += x0 * z1 - x1 * z0
    if area2 > 0:
        pts = list(reversed(pts))
    faces = []
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        faces.append({"p0": (x0, z0), "ux": ux, "uz": uz, "nx": -uz, "nz": ux, "L": L, "y_base": 0.0, "y_top": 10.0})
    return faces


def outward_faces(corners):
    faces = _rect_faces(corners)
    cx = sum(p[0] for p in corners) / len(corners)
    cz = sum(p[1] for p in corners) / len(corners)
    for fr in faces:
        mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
        mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
        if (mx - cx) * fr["nx"] + (mz - cz) * fr["nz"] < 0:
            x1 = fr["p0"][0] + fr["ux"] * fr["L"]
            z1 = fr["p0"][1] + fr["uz"] * fr["L"]
            fr["p0"] = (x1, z1)
            fr["ux"], fr["uz"] = -fr["ux"], -fr["uz"]
            fr["nx"], fr["nz"] = -fr["nx"], -fr["nz"]
    return faces


def _emit_tri_plane_x(scene, x_plane, zc, y_base, half_w_z, h_tri, mat, out_dir_x, inset=0.0, height_scale=1.0):
    zb0 = zc - half_w_z * (1.0 - inset)
    zb1 = zc + half_w_z * (1.0 - inset)
    yt = y_base + h_tri * height_scale
    p0 = scene.to_local(x_plane, y_base, zb0)
    p1 = scene.to_local(x_plane, y_base, zb1)
    p2 = scene.to_local(x_plane, yt, zc)
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    nx_ = e1[1] * e2[2] - e1[2] * e2[1]
    # Cycle 4: world-meter UVs (2.0 m repeat) so sandstone ashlar courses do not shrink on gables
    _u = half_w_z
    _v = h_tri * 0.5
    if nx_ * out_dir_x >= 0:
        scene.mesh.add_tri_world(p0, p1, p2, mat, uvs=[(0, 0), (_u, 0), (_u * 0.5, _v)])
    else:
        scene.mesh.add_tri_world(p1, p0, p2, mat, uvs=[(0, 0), (_u, 0), (_u * 0.5, _v)])


def _emit_rose_oculus(scene, fr, uc, yc, radius, mat):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    segs = 12
    ringO, ringI, ringC = [], [], []
    for k in range(segs + 1):
        a = 2 * math.pi * k / segs
        cu, sy = math.cos(a), math.sin(a)
        ringO.append(scene.to_local(p0x + ux * (uc + cu * radius) + nx * 0.15, yc + sy * radius, p0z + uz * (uc + cu * radius) + nz * 0.15))
        ringI.append(scene.to_local(p0x + ux * (uc + cu * radius * 0.72) + nx * 0.16, yc + sy * radius * 0.72, p0z + uz * (uc + cu * radius * 0.72) + nz * 0.16))
        ringC.append(scene.to_local(p0x + ux * (uc + cu * radius * 0.70) + nx * 0.05, yc + sy * radius * 0.70, p0z + uz * (uc + cu * radius * 0.70) + nz * 0.05))
    for k in range(segs):
        scene.mesh.add_quad_auto_uv(ringO[k], ringO[k + 1], ringI[k + 1], ringI[k], mat, uv_scale=2.0)
        scene.mesh.add_tri_world(ringC[k], ringC[k + 1], scene.to_local(p0x + ux * uc + nx * 0.05, yc, p0z + uz * uc + nz * 0.05),
                                 "THA7WindowAtlasDE", uvs=[(0.3, 0.3), (0.7, 0.3), (0.5, 0.7)])


def _emit_clock_face(scene, fr, uc, yc, radius=0.66):
    """Church tower clock dial: sandstone ring, dark face, gold ticks & hands."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    segs = 12
    for k in range(segs):
        a0 = 2 * math.pi * k / segs
        a1 = 2 * math.pi * (k + 1) / segs
        # stone ring (proud)
        o0 = P(uc + math.cos(a0) * radius, yc + math.sin(a0) * radius, 0.18)
        o1 = P(uc + math.cos(a1) * radius, yc + math.sin(a1) * radius, 0.18)
        i0 = P(uc + math.cos(a0) * radius * 0.80, yc + math.sin(a0) * radius * 0.80, 0.20)
        i1 = P(uc + math.cos(a1) * radius * 0.80, yc + math.sin(a1) * radius * 0.80, 0.20)
        _quad_out(scene, [o0, o1, i1, i0], "K070SandstoneTrim", hint=(nx, -nz, 0.0), uv_m=2.0)
        # dark dial face (slightly behind ring)
        f0 = P(uc + math.cos(a0) * radius * 0.79, yc + math.sin(a0) * radius * 0.79, 0.10)
        f1 = P(uc + math.cos(a1) * radius * 0.79, yc + math.sin(a1) * radius * 0.79, 0.10)
        _tri_out(scene, [P(uc, yc, 0.10), f0, f1], "K070ClockFace", hint=(nx, -nz, 0.0))
        # outer edge of ring (visible from oblique angle)
        o0b = P(uc + math.cos(a0) * radius, yc + math.sin(a0) * radius, 0.0)
        o1b = P(uc + math.cos(a1) * radius, yc + math.sin(a1) * radius, 0.0)
        _quad_out(scene, [o0, o1, o1b, o0b], "K070SandstoneTrim", hint=(math.cos(a0 + 0.26), -math.sin(a0 + 0.26), 0.0), uv_m=2.0)
    # Gold hour ticks
    for k in range(12):
        a = 2 * math.pi * k / 12.0
        ca, sa = math.cos(a), math.sin(a)
        r_in, r_out = radius * 0.56, radius * 0.72
        w = 0.045 if k % 3 == 0 else 0.028
        pu, pv = -sa * w, ca * w
        p0 = P(uc + ca * r_in + pu, yc + sa * r_in + pv, 0.125)
        p1 = P(uc + ca * r_in - pu, yc + sa * r_in - pv, 0.125)
        p2 = P(uc + ca * r_out - pu, yc + sa * r_out - pv, 0.125)
        p3 = P(uc + ca * r_out + pu, yc + sa * r_out + pv, 0.125)
        _quad_out(scene, [p0, p1, p2, p3], "K070GoldDial", hint=(nx, -nz, 0.0), uv_m=2.0)
    # Hands (10:10-ish)
    for ang_deg, rlen, wid in ((-58.0, 0.34, 0.065), (58.0, 0.50, 0.045)):
        a = math.radians(-ang_deg + 90.0)
        ca, sa = math.cos(a), math.sin(a)
        pu, pv = -sa * wid, ca * wid
        p0 = P(uc + pu, yc + pv, 0.14)
        p1 = P(uc - pu, yc - pv, 0.14)
        p2 = P(uc + ca * rlen - pu, yc + sa * rlen - pv, 0.14)
        p3 = P(uc + ca * rlen + pu, yc + sa * rlen + pv, 0.14)
        _quad_out(scene, [p0, p1, p2, p3], "K070GoldDial", hint=(nx, -nz, 0.0), uv_m=2.0)
    # Center hub
    hub = P(uc, yc, 0.15)
    for k in range(6):
        a0 = 2 * math.pi * k / 6.0
        a1 = 2 * math.pi * (k + 1) / 6.0
        _tri_out(scene, [hub, P(uc + math.cos(a0) * 0.085, yc + math.sin(a0) * 0.085, 0.15),
                         P(uc + math.cos(a1) * 0.085, yc + math.sin(a1) * 0.085, 0.15)],
                 "K070GoldDial", hint=(nx, -nz, 0.0))


def _emit_tower_shaft(scene, corners, y_top, y_base_top, y_buried, wall_mat, trim, lead):
    faces = outward_faces(corners)
    for fr in faces:
        _emit_face_quad(scene, fr, 0.0, fr["L"], y_buried, y_top, 0.0, wall_mat)
    return faces


def _emit_saddle_roof_x(scene, cx, cz, length_x, half_w_z, y_eave, y_ridge, mat, gable_mat="stone_wall_de"):
    x0, x1 = cx - length_x * 0.5, cx + length_x * 0.5
    z0, z1 = cz - half_w_z, cz + half_w_z
    # Cycle 4: world-meter tile UVs (U along eave/ridge, V up slope) via _emit_roof_slope
    for za in (z0, z1):
        e0 = (x0 - 0.25, y_eave, za)
        e1 = (x1 + 0.25, y_eave, za)
        r0 = (x0 - 0.25, y_ridge, cz)
        r1 = (x1 + 0.25, y_ridge, cz)
        _emit_roof_slope(scene, e0, e1, r1, r0, mat, uv_m=2.0)
    for xp, out_dir in ((x0, -1.0), (x1, 1.0)):
        _emit_tri_plane_x(scene, xp, cz, y_eave, half_w_z, y_ridge - y_eave, gable_mat, out_dir)


def _emit_spire_oct(scene, cx, cz, y_base, radius, height, mat):
    top = scene.to_local(cx, y_base + height, cz)
    ring = []
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8.0
        ring.append(scene.to_local(cx + math.cos(a) * radius, y_base, cz + math.sin(a) * radius))
    for k in range(8):
        p0 = ring[k]
        p1 = ring[(k + 1) % 8]
        midx = (p0[0] + p1[0]) * 0.5 - top[0]
        midy = (p0[1] + p1[1]) * 0.5 - top[1]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (top[0] - p0[0], top[1] - p0[1], top[2] - p0[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        if nx_ * midx + ny_ * midy >= 0:
            scene.mesh.add_tri_world(p0, p1, top, mat, uvs=[(0, 0), (1, 0), (0.5, 1)])
        else:
            scene.mesh.add_tri_world(p1, p0, top, mat, uvs=[(0, 0), (1, 0), (0.5, 1)])


def _emit_portal_arch(scene, fr, uc, w, y0, h, trim_mat, door_mat):
    """Enriched Gothic west portal: timber double doors, iron strap hinges, layered arch stones."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return _face_pt(fr, u, y, d)
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    ym = y0 + h * 0.72
    # Deep dark recess backing
    _emit_face_quad(scene, fr, u0 + 0.06, u1 - 0.06, y0, ym, 0.04, "K070GothicLead")
    # Timber double door leaves (two leaves with center seam)
    dum = uc
    _emit_face_quad(scene, fr, u0 + 0.24, dum - 0.03, y0, ym, 0.075, "K070DoorTimber")
    _emit_face_quad(scene, fr, dum + 0.03, u1 - 0.24, y0, ym, 0.075, "K070DoorTimber")
    # Tympanum triangle above door
    scene.mesh.add_tri_world(
        scene.to_local(*P(u0 + 0.24, ym, 0.075)),
        scene.to_local(*P(u1 - 0.24, ym, 0.075)),
        scene.to_local(*P(uc, y0 + h - 0.16, 0.075)),
        "K070DoorTimber", uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)],
    )
    # Vertical plank seams
    for k in range(1, 6):
        uu = u0 + 0.24 + (u1 - u0 - 0.48) * k / 6.0
        if abs(uu - dum) < 0.05:
            continue
        _emit_face_quad(scene, fr, uu - 0.018, uu + 0.018, y0 + 0.05, ym - 0.05, 0.082, "K070GothicLead")
    # Iron strap hinges (2 bands per leaf)
    for yb in (y0 + 0.55, y0 + h * 0.46):
        _emit_face_quad(scene, fr, u0 + 0.26, dum - 0.06, yb, yb + 0.09, 0.09, "K070GateIron")
        _emit_face_quad(scene, fr, dum + 0.06, u1 - 0.26, yb, yb + 0.09, 0.09, "K070GateIron")
    # Pull rings (small diamond boxes)
    for ur in (dum - 0.24, dum + 0.24):
        _emit_face_quad(scene, fr, ur - 0.07, ur + 0.07, y0 + 1.12, y0 + 1.26, 0.095, "K070GoldDial")
    # Layered stone voussoirs / jambs (2 rings projecting 0.26 / 0.16)
    for off, th, dd in ((0.0, 0.28, 0.34), (0.28, 0.26, 0.24)):
        for sa, sb in ((u0 - off, u0 - off + th), (u1 + off - th, u1 + off)):
            emit_box_frame(scene, fr, sa, sb, y0, ym, 0.0, dd, trim_mat)
        _quad_out(scene, [P(u0 - off, ym, dd), P(u1 + off, ym, dd),
                          P(u1 + off - th, ym + h * 0.12, dd), P(u0 - off + th, ym + h * 0.12, dd)],
                  trim_mat, hint=(nx, -nz, 0.0), uv_m=2.0)
        # inner arch ring segment
        _quad_out(scene, [P(u0 - off + th, ym, dd), P(uc, y0 + h + 0.12, dd),
                          P(uc, y0 + h + 0.36, dd), P(u0 - off + th, ym + h * 0.16, dd)],
                  trim_mat, hint=(nx, -nz, -0.1), uv_m=2.0)
        _quad_out(scene, [P(uc, y0 + h + 0.12, dd), P(u1 + off - th, ym, dd),
                          P(u1 + off - th, ym + h * 0.16, dd), P(uc, y0 + h + 0.36, dd)],
                  trim_mat, hint=(nx, -nz, -0.1), uv_m=2.0)
    # Cycle 4: third stepped outer order + engaged colonnette shafts with capitals
    off, th, dd = 0.54, 0.22, 0.17
    for sa, sb in ((u0 - off, u0 - off + th), (u1 + off - th, u1 + off)):
        emit_box_frame(scene, fr, sa, sb, y0, ym, 0.0, dd, trim_mat)
    _quad_out(scene, [P(u0 - off, ym, dd), P(u1 + off, ym, dd),
                      P(u1 + off - th, ym + h * 0.13, dd), P(u0 - off + th, ym + h * 0.13, dd)],
              trim_mat, hint=(nx, -nz, 0.0), uv_m=2.0)
    _quad_out(scene, [P(u0 - off + th, ym, dd), P(uc, y0 + h + 0.14, dd),
                      P(uc, y0 + h + 0.42, dd), P(u0 - off + th, ym + h * 0.17, dd)],
              trim_mat, hint=(nx, -nz, -0.1), uv_m=2.0)
    _quad_out(scene, [P(uc, y0 + h + 0.14, dd), P(u1 + off - th, ym, dd),
                      P(u1 + off - th, ym + h * 0.17, dd), P(uc, y0 + h + 0.42, dd)],
              trim_mat, hint=(nx, -nz, -0.1), uv_m=2.0)
    # engaged jamb shafts & capitals flanking the portal (2 per side)
    for su_j in (u0 - 0.34, u1 + 0.34):
        emit_box_frame(scene, fr, su_j - 0.10, su_j + 0.10, y0, ym, 0.0, 0.38, trim_mat, top=False, bottom=False)
        emit_box_frame(scene, fr, su_j - 0.15, su_j + 0.15, y0 - 0.02, y0 + 0.14, 0.0, 0.42, trim_mat)
        emit_box_frame(scene, fr, su_j - 0.15, su_j + 0.15, ym - 0.14, ym, 0.0, 0.44, trim_mat)
    # Gable hood molding above portal
    for sign in (-1.0, 1.0):
        sa = P(uc + sign * 1.05, y0 + h + 0.95, 0.30) if sign < 0 else P(uc, y0 + h + 2.30, 0.30)
        if sign < 0:
            pts = [P(u0 - 0.98, y0 + h + 1.00, 0.30), P(uc, y0 + h + 2.35, 0.30),
                   P(uc, y0 + h + 2.66, 0.30), P(u0 - 0.80, y0 + h + 1.24, 0.30)]
        else:
            pts = [P(uc, y0 + h + 2.35, 0.30), P(u1 + 0.98, y0 + h + 1.00, 0.30),
                   P(u1 + 0.80, y0 + h + 1.24, 0.30), P(uc, y0 + h + 2.66, 0.30)]
        _quad_out(scene, pts, trim_mat, hint=(nx, -nz, 0.0), uv_m=2.0)
    # Small gable niche cross
    _emit_face_quad(scene, fr, uc - 0.045, uc + 0.045, y0 + h + 1.15, y0 + h + 1.72, 0.32, "K070GoldDial")
    _emit_face_quad(scene, fr, uc - 0.20, uc + 0.20, y0 + h + 1.36, y0 + h + 1.45, 0.32, "K070GoldDial")


def add_klosterkirche(scene, ch_rec):
    """Bespoke Klosterkirche Nordshausen with Cycle 2 deep windows, clocks, portal lantern."""
    poly = ch_rec["polygon_world"]
    fp = ensure_ccw([(float(p[0]), float(p[1])) for p in poly[:-1]][:4])
    if len(fp) != 4:
        fp = ensure_ccw([(float(p[0]), float(p[1])) for p in poly])
        if len(fp) > 4:
            fp = fp[:4]
    bh = scene.add_building(
        footprint_xz=fp, floors=1, floor_h=8.25, roof="gable",
        roof_mat="roof_slate_de", wall_mat="stone_wall_de", plinth_h=0.75,
        mask=False, collider=True, name="klosterkirche_nave",
    )
    gmin = bh.ground_y_min
    ptop = bh.plinth_top_y
    eave = bh.eave_y
    ridge = eave + bh.roof_h
    trim = "K070SandstoneTrim"
    lead = "K070GothicLead"
    # "0" = north long (n=(-0.12,-0.99)), "2" = south long (n=(0.12,0.99)), "1" = west, "3" = east
    fn, fs, fw, fe = bh.faces["0"], bh.faces["2"], bh.faces["1"], bh.faces["3"]

    # Plinth course band + eave cornice + string courses + damp/moss lower ashlar weathering
    for fr in (fn, fs, fw, fe):
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.0, L, ptop - 0.78, ptop + 0.55, 0.10, trim)
        _emit_face_quad(scene, fr, 0.0, L, ptop - 0.70, ptop - 0.18, 0.108, "K070SandstoneDamp")
        _emit_face_quad(scene, fr, 0.0, L, ptop - 0.18, ptop + 0.04, 0.106, "K070SandstoneDampMid")
        _emit_face_quad(scene, fr, 0.0, L, eave - 0.30, eave + 0.24, 0.15, trim)
        _emit_face_quad(scene, fr, 0.0, L, ptop + 3.35, ptop + 3.58, 0.09, trim)
        _emit_face_quad(scene, fr, 0.0, L, ptop + 0.58, ptop + 0.90, 0.075, "K070SandstoneMoss")
        # irregular damp/moss course patches along lower wall
        for kp in range(4):
            up = L * (0.10 + 0.24 * kp + 0.03 * (kp % 2))
            ww = 0.95 + 0.35 * (kp % 3)
            if up + ww < L - 0.4:
                _emit_face_quad(scene, fr, up, up + ww, ptop + 0.06, ptop + 0.34, 0.095, "K070SandstoneDamp")
                if kp % 2 == 0:
                    _emit_face_quad(scene, fr, up + ww * 0.2, up + ww * 0.75, ptop + 0.32, ptop + 0.62, 0.092, "K070SandstoneMoss")

    # Nave: 5-bay Gothic windows + deep buttresses on North (0) and South (2)
    for fr in (fn, fs):
        L = fr["L"]
        b_u = [7.0, 12.05, 17.1, 22.15, 27.2, 32.15]
        for bu in b_u:
            emit_box_frame(scene, fr, bu - 0.44, bu + 0.44, gmin - 1.2, eave - 0.95, 0.0, 0.70, "stone_wall_de")
            emit_box_frame(scene, fr, bu - 0.46, bu + 0.46, ptop - 0.70, ptop + 0.20, 0.0, 0.71, "K070SandstoneDamp")
            emit_box_frame(scene, fr, bu - 0.50, bu + 0.50, eave - 1.02, eave - 0.78, 0.0, 0.80, trim)
            emit_box_frame(scene, fr, bu - 0.38, bu + 0.38, eave - 0.78, eave - 0.12, 0.0, 0.58, trim)
        for bay in range(5):
            uc = 0.5 * (b_u[bay] + b_u[bay + 1])
            emit_arch_window(scene, fr, uc, w=1.80, y0=ptop + 1.35, h=5.15, trim_mat=trim)

    # East wall: 3-lancet Gothic east window + stepped gable + rose oculus
    Le = fe["L"]
    emit_arch_window(scene, fe, Le * 0.5, w=2.60, y0=ptop + 1.55, h=4.85, trim_mat=trim)
    emit_arch_window(scene, fe, Le * 0.5 - 1.95, w=0.88, y0=ptop + 2.15, h=3.55, trim_mat=trim)
    emit_arch_window(scene, fe, Le * 0.5 + 1.95, w=0.88, y0=ptop + 2.15, h=3.55, trim_mat=trim)
    _emit_rose_oculus(scene, fe, Le * 0.5, ridge - 0.85, 0.55, trim)

    # Wide West tower
    midw = (fw["p0"][0] + fw["ux"] * fw["L"] * 0.5, fw["p0"][1] + fw["uz"] * fw["L"] * 0.5)
    t_ux, t_uz = fw["ux"], fw["uz"]
    w_nx, w_nz = fw["nx"], fw["nz"]
    tw_wide = 8.0
    tw_deep = 5.8
    w_c = 2.5
    Cx = midw[0] + w_nx * w_c
    Cz = midw[1] + w_nz * w_c
    tx0, tz0 = Cx, Cz
    tw_x = tw_deep
    corners_t = [
        (Cx - t_ux * tw_wide * 0.5 - w_nx * tw_deep * 0.5, Cz - t_uz * tw_wide * 0.5 - w_nz * tw_deep * 0.5),
        (Cx + t_ux * tw_wide * 0.5 - w_nx * tw_deep * 0.5, Cz + t_uz * tw_wide * 0.5 - w_nz * tw_deep * 0.5),
        (Cx + t_ux * tw_wide * 0.5 + w_nx * tw_deep * 0.5, Cz + t_uz * tw_wide * 0.5 + w_nz * tw_deep * 0.5),
        (Cx - t_ux * tw_wide * 0.5 + w_nx * tw_deep * 0.5, Cz - t_uz * tw_wide * 0.5 + w_nz * tw_deep * 0.5),
    ]
    t_ys = []
    for k in range(len(corners_t)):
        a = corners_t[k]
        b = corners_t[(k + 1) % len(corners_t)]
        t_ys.append(float(scene.fsb.hgt_at(a[0], a[1])))
        t_ys.append(float(scene.fsb.hgt_at(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))))
    t_ys.append(float(scene.fsb.hgt_at(Cx, Cz)))
    tgmin = min(t_ys) - 0.35
    t_base_top = tgmin + 0.72
    tower_y_base = tgmin - 1.8
    tower_y_top = t_base_top + 14.4
    t_faces = _emit_tower_shaft(scene, corners_t, tower_y_top, t_base_top, tower_y_base, "stone_wall_de", trim, lead)
    for fr_t in t_faces:
        Lt = fr_t["L"]
        _emit_face_quad(scene, fr_t, 0.0, Lt, t_base_top - 0.66, t_base_top - 0.16, 0.075, "K070SandstoneDamp")
        _emit_face_quad(scene, fr_t, 0.0, Lt, t_base_top - 0.16, t_base_top + 0.04, 0.073, "K070SandstoneDampMid")
        _emit_face_quad(scene, fr_t, 0.0, Lt, t_base_top - 0.12, t_base_top + 0.14, 0.07, "K070SandstoneMoss")

    belfry_y0 = tower_y_top - 3.05
    belfry_h = 2.25
    for fr_t in t_faces:
        Lt = fr_t["L"]
        emit_arch_window(scene, fr_t, Lt * 0.5 - 0.74, w=0.94, y0=belfry_y0, h=belfry_h, trim_mat=trim, louvre=True)
        emit_arch_window(scene, fr_t, Lt * 0.5 + 0.74, w=0.94, y0=belfry_y0, h=belfry_h, trim_mat=trim, louvre=True)
        _emit_face_band(scene, fr_t, 0.0, Lt, tower_y_top - 3.24, tower_y_top - 3.0, 0.14, trim)
        _emit_face_band(scene, fr_t, 0.0, Lt, tower_y_top - 0.26, tower_y_top + 0.20, 0.22, trim)
        _emit_face_band(scene, fr_t, 0.0, Lt, t_base_top - 0.14, t_base_top + 0.28, 0.11, trim)
        _emit_face_band(scene, fr_t, 0.0, Lt, t_base_top + 6.0, t_base_top + 6.24, 0.10, trim)
        if Lt > 4.0:
            emit_arch_window(scene, fr_t, Lt * 0.5, w=0.66, y0=t_base_top + 3.85, h=1.90, trim_mat=trim)
    # 4 Tower clocks
    for fr_t in t_faces:
        _emit_clock_face(scene, fr_t, fr_t["L"] * 0.5, tower_y_top - 5.35, radius=0.66)
    # Corner sandstone quoins
    for ci in range(4):
        cxq, czq = corners_t[ci]
        obj_box(scene, cxq, (tgmin + tower_y_top) * 0.5, czq, 0.58, tower_y_top - tgmin + 0.4, 0.58, trim)

    # Staffelgiebel (stepped gable) parapets on West & East tower faces
    for dir_x, base_x in ((-1.0, tx0 - tw_x * 0.5), (1.0, tx0 + tw_x * 0.5)):
        peak_y = tower_y_top + 3.15
        n_steps = 4
        step_w = tw_wide / n_steps
        for s_i in range(n_steps):
            for sgn in (-1.0, 1.0):
                if sgn < 0 and s_i == n_steps - 1:
                    continue
                z_in = tz0 + sgn * (tw_wide * 0.5 - s_i * step_w) if sgn > 0 else tz0 - (tw_wide * 0.5 - s_i * step_w)
                z_out = tz0 + sgn * (tw_wide * 0.5 - (s_i + 1) * step_w) if sgn > 0 else tz0 - (tw_wide * 0.5 - (s_i + 1) * step_w)
                zc = 0.5 * (z_in + z_out)
                h_st = (peak_y - tower_y_top) * (s_i + 1) / float(n_steps + 1)
                obj_box(scene, base_x + dir_x * 0.22, tower_y_top + h_st * 0.5, zc, 0.44, h_st, abs(z_out - z_in) + 0.03, "stone_wall_de")
                obj_box(scene, base_x + dir_x * 0.22, tower_y_top + h_st + 0.07, zc, 0.54, 0.14, abs(z_out - z_in) + 0.12, trim)
        _emit_tri_plane_x(scene, base_x + dir_x * 0.01, tz0, tower_y_top, tw_wide * 0.5, peak_y - tower_y_top, "stone_wall_de", dir_x)
        _emit_tri_plane_x(scene, base_x + dir_x * 0.02, tz0, tower_y_top, tw_wide * 0.5, peak_y - tower_y_top, trim, -dir_x, inset=0.22, height_scale=0.72)

    tower_ridge_y = tower_y_top + 3.1
    _emit_saddle_roof_x(scene, tx0, tz0, tw_x + 0.15, tw_wide * 0.5, tower_y_top + 0.1, tower_ridge_y, "roof_slate_de", gable_mat="stone_wall_de")

    # Dachreiter ridge turret + octagonal spire + finial ball + cross
    dr_y0 = tower_ridge_y - 0.2
    dr_y_top = dr_y0 + 2.7
    obj_box(scene, tx0, (dr_y0 + dr_y_top) * 0.5, tz0, 1.05, dr_y_top - dr_y0, 1.05, lead)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        dx, dz = math.cos(a), math.sin(a)
        for k in range(3):
            yc = dr_y0 + 0.55 + k * 0.55
            add_world_box(scene, tx0 + dx * 0.54 - abs(dz) * 0.24, yc - 0.07, tz0 + dz * 0.54 - abs(dx) * 0.24,
                          tx0 + dx * 0.54 + abs(dz) * 0.24, yc + 0.07, tz0 + dz * 0.54 + abs(dx) * 0.24, trim)
    spire_h = 5.2
    _emit_spire_oct(scene, tx0, tz0, dr_y_top, 0.84, spire_h, lead)
    loc_f = scene.to_local(tx0, dr_y_top + spire_h, tz0)
    scene.mesh.add_cylinder_world(loc_f[0], loc_f[1], dr_y_top + spire_h - scene.anchor_y,
                                  dr_y_top + spire_h + 0.55 - scene.anchor_y, 0.048, trim, segs=8, cap_top=True)
    obj_box(scene, tx0, dr_y_top + spire_h + 0.96, tz0, 0.80, 0.10, 0.10, "K070GoldDial")
    obj_box(scene, tx0, dr_y_top + spire_h + 0.96, tz0, 0.10, 0.70, 0.10, "K070GoldDial")

    # West portal + steps + warm portal lantern
    w_face = t_faces[0]
    for fr_t in t_faces:
        if fr_t["nx"] < -0.5:
            w_face = fr_t
            break
    pw, ph = 1.95, 2.95
    pc_u = w_face["L"] * 0.5
    _emit_portal_arch(scene, w_face, pc_u, pw, t_base_top + 0.06, ph, trim, "K070DoorTimber")
    wx_w = w_face["p0"][0] + w_face["ux"] * pc_u + w_face["nx"] * 1.0
    wz_w = w_face["p0"][1] + w_face["uz"] * pc_u + w_face["nz"] * 1.0
    for k in range(3):
        step_y = t_base_top + 0.06 - k * 0.22
        obj_box(scene, wx_w + w_face["nx"] * k * 0.36, step_y - 0.48, wz_w + w_face["nz"] * k * 0.36,
                abs(w_face["uz"]) * 2.9 + abs(w_face["ux"]) * 0.44, 1.26, abs(w_face["ux"]) * 2.9 + abs(w_face["uz"]) * 0.44, "granite_de")
    # Portal lantern to the south side of the west doorway
    lu = pc_u + 1.75
    ly = t_base_top + 2.72
    P = _face_pt
    arm_a = P(w_face, lu, ly, 0.0)
    arm_b = P(w_face, lu, ly, 0.62)
    # bracket arm
    _quad_out(scene, [(arm_a[0], ly - 0.05, arm_a[2]), (arm_b[0], ly - 0.05, arm_b[2]),
                      (arm_b[0], ly + 0.05, arm_b[2]), (arm_a[0], ly + 0.05, arm_a[2])],
              lead, hint=(w_face["ux"], -w_face["uz"], 0.0), uv_m=1.5)
    lx_w = arm_b[0]
    lz_w = arm_b[2]
    # lantern body: lead cap/ring + warm glass panels
    obj_box(scene, lx_w, ly - 0.04, lz_w, 0.34, 0.06, 0.34, lead)
    obj_box(scene, lx_w, ly - 0.40, lz_w, 0.29, 0.34, 0.29, "K070LanternWarm")
    obj_box(scene, lx_w, ly - 0.66, lz_w, 0.34, 0.05, 0.34, lead)
    obj_box(scene, lx_w, ly + 0.12, lz_w, 0.24, 0.20, 0.24, lead)

    # Collision box for tower
    t_yaw = math.degrees(math.atan2(t_uz, t_ux))
    scene.register_collision_box("klosterkirche_tower", "building", tx0, tz0, tw_wide + 0.4, tw_deep + 0.4, t_yaw,
                                 tgmin, tower_y_top - tgmin + 6.5, footprint_xz=list(corners_t))
    return bh


# ---------------------------------------------------------------------------
# Churchyard: low stone wall, gate piers, iron gates, paths, gravestones, board
# ---------------------------------------------------------------------------

def emit_stone_wall_run(scene, p0, p1, height=0.95, thick=0.40, mat="stone_wall_de"):
    """Low sandstone churchyard wall following terrain, in ~2.2 m sections with cap slabs."""
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.6:
        return
    dx, dz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = -dz, dx
    nseg = max(1, int(math.ceil(L / 3.0)))
    for i in range(nseg):
        sa = L * i / nseg
        sb = L * (i + 1) / nseg
        ax, az = x0 + dx * sa, z0 + dz * sa
        bx, bz = x0 + dx * sb, z0 + dz * sb
        # sample ground at all 4 base corners
        ys = [float(scene.fsb.hgt_at(ax + nx * thick * 0.5, az + nz * thick * 0.5)),
              float(scene.fsb.hgt_at(ax - nx * thick * 0.5, az - nz * thick * 0.5)),
              float(scene.fsb.hgt_at(bx + nx * thick * 0.5, bz + nz * thick * 0.5)),
              float(scene.fsb.hgt_at(bx - nx * thick * 0.5, bz - nz * thick * 0.5)),
              float(scene.fsb.hgt_at(ax, az)), float(scene.fsb.hgt_at(bx, bz))]
        gmin_s = min(ys)
        gmax_s = max(ys)
        y_base = gmin_s - 0.55
        y_top = gmax_s + height
        # 4 corners of segment
        c = []
        for px, pz, g in ((ax + nx * thick * 0.5, az + nz * thick * 0.5, gmin_s),
                          (bx + nx * thick * 0.5, bz + nz * thick * 0.5, gmin_s),
                          (bx - nx * thick * 0.5, bz - nz * thick * 0.5, gmin_s),
                          (ax - nx * thick * 0.5, az - nz * thick * 0.5, gmin_s)):
            c.append((px, pz))
        # sides
        up = (0.0, 0.0, 1.0)
        # +n side
        _quad_out(scene, [(c[0][0], y_base, c[0][1]), (c[1][0], y_base, c[1][1]),
                          (c[1][0], y_top, c[1][1]), (c[0][0], y_top, c[0][1])], mat, hint=(nx, -nz, 0.0), uv_m=2.0)
        # -n side
        _quad_out(scene, [(c[3][0], y_base, c[3][1]), (c[2][0], y_base, c[2][1]),
                          (c[2][0], y_top, c[2][1]), (c[3][0], y_top, c[3][1])], mat, hint=(-nx, nz, 0.0), uv_m=2.0)
        # end caps
        _quad_out(scene, [(c[3][0], y_base, c[3][1]), (c[0][0], y_base, c[0][1]),
                          (c[0][0], y_top, c[0][1]), (c[3][0], y_top, c[3][1])], mat, hint=(-dx, dz, 0.0), uv_m=2.0)
        _quad_out(scene, [(c[1][0], y_base, c[1][1]), (c[2][0], y_base, c[2][1]),
                          (c[2][0], y_top, c[2][1]), (c[1][0], y_top, c[1][1])], mat, hint=(dx, -dz, 0.0), uv_m=2.0)
        # top body cap
        _quad_out(scene, [(c[0][0], y_top, c[0][1]), (c[1][0], y_top, c[1][1]),
                          (c[2][0], y_top, c[2][1]), (c[3][0], y_top, c[3][1])], mat, hint=up, uv_m=2.0)
        # projecting sandstone coping slab
        cap_o = thick * 0.5 + 0.07
        cc = [(ax + nx * cap_o, az + nz * cap_o), (bx + nx * cap_o, bz + nz * cap_o),
              (bx - nx * cap_o, bz - nz * cap_o), (ax - nx * cap_o, az - nz * cap_o)]
        yc0 = y_top
        yc1 = y_top + 0.09
        _quad_out(scene, [(cc[0][0], yc1, cc[0][1]), (cc[1][0], yc1, cc[1][1]),
                          (cc[2][0], yc1, cc[2][1]), (cc[3][0], yc1, cc[3][1])], "K070SandstoneTrim", hint=up, uv_m=2.0)
        for a_i, b_i, hx, hz in ((0, 1, nx, -nz), (3, 2, -nx, nz)):
            _quad_out(scene, [(cc[a_i][0], yc0, cc[a_i][1]), (cc[b_i][0], yc0, cc[b_i][1]),
                              (cc[b_i][0], yc1, cc[b_i][1]), (cc[a_i][0], yc1, cc[a_i][1])],
                      "K070SandstoneTrim", hint=(hx, hz, 0.0), uv_m=2.0)
        _quad_out(scene, [(cc[3][0], yc0, cc[3][1]), (cc[0][0], yc0, cc[0][1]),
                          (cc[0][0], yc1, cc[0][1]), (cc[3][0], yc1, cc[3][1])], "K070SandstoneTrim", hint=(-dx, dz, 0.0), uv_m=2.0)
        _quad_out(scene, [(cc[1][0], yc0, cc[1][1]), (cc[2][0], yc0, cc[2][1]),
                          (cc[2][0], yc1, cc[2][1]), (cc[1][0], yc1, cc[1][1])], "K070SandstoneTrim", hint=(dx, -dz, 0.0), uv_m=2.0)


def emit_gate_pier(scene, x, z, size=0.62, height=1.78, cap_h=0.24):
    g = float(scene.fsb.hgt_at(x, z))
    hw = size * 0.5
    y_base = g - 0.55
    y_top = g + height
    # shaft
    emit_box_frame_axis(scene, x, z, hw, y_base, y_top, "K070SandstoneTrim")
    # cap slab + pyramid
    cw = hw + 0.10
    add_world_box(scene, x - cw, y_top, z - cw, x + cw, y_top + 0.10, z + cw, "K070SandstoneTrim", skip_bottom=True)
    yp = y_top + 0.10
    top_pt = (x, yp + cap_h, z)
    cor = [(x - cw, yp, z - cw), (x + cw, yp, z - cw), (x + cw, yp, z + cw), (x - cw, yp, z + cw)]
    for i in range(4):
        a, b = cor[i], cor[(i + 1) % 4]
        mx, mz = 0.5 * (a[0] + b[0]) - x, 0.5 * (a[2] + b[2]) - z
        _tri_out(scene, [a, b, top_pt], "K070SandstoneTrim", hint=(mx, -mz, 0.5))
    # stone finial ball
    obj_box(scene, x, yp + cap_h + 0.12, z, 0.22, 0.24, 0.22, "K070SandstoneTrim")


def emit_box_frame_axis(scene, cx, cz, hw, y0, y1, mat):
    """Axis-aligned block (cx,cz center, half width hw) without bottom face."""
    add_world_box(scene, cx - hw, y0, cz - hw, cx + hw, y1, cz + hw, mat, skip_bottom=True)


def emit_iron_gate_leaf(scene, hinge_xz, dir_xz, width=1.15, height=1.55, open_ang_deg=55.0, side=1.0):
    """Wrought iron churchyard gate leaf drawn as vertical bars + horizontal rails."""
    hx, hz = hinge_xz
    ux, uz = dir_xz
    L = math.hypot(ux, uz) or 1.0
    ux, uz = ux / L, uz / L
    a = math.radians(open_ang_deg * side)
    ca, sa = math.cos(a), math.sin(a)
    # rotate direction around Y (world xz)
    rx = ux * ca - uz * sa
    rz = ux * sa + uz * ca
    g = float(scene.fsb.hgt_at(hx, hz))
    y0 = g + 0.14
    y1 = g + height
    mat = "K070GateIron"
    p0 = (hx, hz)
    p1 = (hx + rx * width, hz + rz * width)
    th = 0.018
    # horizontal rails (bottom, mid, top)
    for y in (y0, y0 + height * 0.45, y1 - 0.07):
        _quad_out(scene, [(p0[0], y, p0[1]), (p1[0], y, p1[1]),
                          (p1[0], y + 0.07, p1[1]), (p0[0], y + 0.07, p0[1])],
                  mat, hint=(-rz, rx, 0.0), uv_m=1.0)
    # vertical bars (5)
    nb = 5
    for k in range(nb + 1):
        t = k / float(nb)
        bx = p0[0] + (p1[0] - p0[0]) * t
        bz = p0[1] + (p1[1] - p0[1]) * t
        tx, tz = -rz * 0.026, rx * 0.026
        _quad_out(scene, [(bx - tx, y0, bz - tz), (bx + tx, y0, bz + tz),
                          (bx + tx, y1 + (0.08 if k % 2 == 0 else 0.0), bz + tz),
                          (bx - tx, y1 + (0.08 if k % 2 == 0 else 0.0), bz - tz)],
                  mat, hint=(-rz, rx, 0.0), uv_m=1.0)


def emit_gravestone(scene, x, z, h=0.94, w=0.58, th=0.16, mat="K070GraveStone", style="arch", cross=False,
                    cross_mat="K070IronCross"):
    g = float(scene.fsb.hgt_at(x, z))
    hw, ht = w * 0.5, th * 0.5
    y0 = g - 0.38
    y1 = g + h
    add_world_box(scene, x - hw, y0, z - ht, x + hw, y1, z + ht, mat, skip_bottom=True)
    # slightly wider base plinth
    add_world_box(scene, x - hw - 0.05, g - 0.30, z - ht - 0.05, x + hw + 0.05, g + 0.14, z + ht + 0.05,
                  "K070GraveDark", skip_bottom=True)
    # front panel inset (south-facing +z or toward path)
    yp0 = g + h * 0.30
    yp1 = g + h * 0.78
    _quad_out(scene, [(x - hw * 0.70, yp0, z + ht + 0.008), (x + hw * 0.70, yp0, z + ht + 0.008),
                      (x + hw * 0.70, yp1, z + ht + 0.008), (x - hw * 0.70, yp1, z + ht + 0.008)],
              "K070GraveDark", hint=(0.0, -1.0, 0.0), uv_m=1.0)
    if style == "arch":
        # shallow carved arched cap block (cross relief only on wider/high stones to save verts)
        add_world_box(scene, x - hw * 0.72, y1, z - ht, x + hw * 0.72, y1 + 0.16, z + ht, mat, skip_bottom=True)
        if w >= 0.80 or cross:
            _quad_out(scene, [(x - 0.040, g + h * 0.40, z + ht + 0.016), (x + 0.040, g + h * 0.40, z + ht + 0.016),
                              (x + 0.040, g + h * 0.84, z + ht + 0.016), (x - 0.040, g + h * 0.84, z + ht + 0.016)],
                      "K070SandstoneTrim", hint=(0.0, -1.0, 0.0), uv_m=1.0)
            _quad_out(scene, [(x - 0.15, g + h * 0.60, z + ht + 0.016), (x + 0.15, g + h * 0.60, z + ht + 0.016),
                              (x + 0.15, g + h * 0.68, z + ht + 0.016), (x - 0.15, g + h * 0.68, z + ht + 0.016)],
                      "K070SandstoneTrim", hint=(0.0, -1.0, 0.0), uv_m=1.0)
    if cross:
        # Cycle 4: slender sculpted wrought-iron cemetery cross on stepped stone plinth
        cy = g + h + (0.24 if style == "arch" else 0.10)
        add_world_box(scene, x - 0.115, cy - 0.02, z - 0.115, x + 0.115, cy + 0.13, z + 0.115, "K070GraveDark", skip_bottom=True)
        add_world_box(scene, x - 0.032, cy + 0.10, z - 0.032, x + 0.032, cy + 0.68, z + 0.032, cross_mat, skip_bottom=True)
        add_world_box(scene, x - 0.20, cy + 0.36, z - 0.032, x + 0.20, cy + 0.425, z + 0.032, cross_mat, skip_bottom=True)
        # small decorative finial diamond at cross top
        add_world_box(scene, x - 0.048, cy + 0.68, z - 0.048, x + 0.048, cy + 0.78, z + 0.048, cross_mat, skip_bottom=True)


def add_churchyard(scene):
    """Klosterkirche churchyard: low stone wall, piers, iron gates, paved walks, gravestones, notice board."""
    # 1) Low stone wall along south frontage facing the road (z = -3071.35), gate gap 2200.7..2205.3
    for a, b in (((2189.3, -3071.35), (2200.15, -3071.35)), ((2205.85, -3071.35), (2219.4, -3071.35))):
        emit_stone_wall_run(scene, a, b, height=0.92, thick=0.40)
    # short returns
    emit_stone_wall_run(scene, (2189.3, -3071.35), (2189.3, -3075.4), height=0.92, thick=0.40)
    emit_stone_wall_run(scene, (2219.4, -3071.35), (2219.4, -3085.2), height=0.92, thick=0.40)
    # rear north churchyard wall with small gap
    emit_stone_wall_run(scene, (2189.3, -3106.1), (2202.6, -3106.1), height=0.88, thick=0.38)
    emit_stone_wall_run(scene, (2205.8, -3106.1), (2219.4, -3106.1), height=0.88, thick=0.38)
    emit_stone_wall_run(scene, (2189.3, -3095.8), (2189.3, -3106.1), height=0.88, thick=0.38)
    emit_stone_wall_run(scene, (2219.4, -3085.2), (2219.4, -3106.1), height=0.88, thick=0.38)
    # 2) Gate piers south main gate + rear gap piers
    emit_gate_pier(scene, 2200.15, -3071.35, size=0.64, height=1.80)
    emit_gate_pier(scene, 2205.85, -3071.35, size=0.64, height=1.80)
    emit_gate_pier(scene, 2202.6, -3106.1, size=0.50, height=1.28, cap_h=0.18)
    emit_gate_pier(scene, 2205.8, -3106.1, size=0.50, height=1.28, cap_h=0.18)
    # 3) Open wrought-iron gate leaves on main gate
    emit_iron_gate_leaf(scene, (2200.47, -3071.65), (1.0, 0.0), width=1.18, height=1.60, open_ang_deg=62.0, side=1.0)
    emit_iron_gate_leaf(scene, (2205.53, -3071.65), (-1.0, 0.0), width=1.18, height=1.60, open_ang_deg=62.0, side=1.0)
    # 4) Paved walks (terrain conforming, off-asphalt validated) — Cycle 4: added west-portal approach,
    #    south forecourt apron & north transverse walk linking the grave rows
    emit_ground_ribbon(scene, [(2171.6, -3074.2), (2196.0, -3074.2), (2218.4, -3074.2)], width=1.85, mat="cobble_cool_de", lift=0.055, step=2.6)
    emit_ground_ribbon(scene, [(2203.0, -3072.0), (2203.0, -3074.3)], width=2.5, mat="cobble_cool_de", lift=0.058, step=1.4)
    emit_ground_ribbon(scene, [(2172.0, -3078.6), (2172.2, -3082.4)], width=1.90, mat="cobble_cool_de", lift=0.055, step=2.2)
    emit_ground_ribbon(scene, [(2214.6, -3075.4), (2214.6, -3094.6)], width=1.55, mat="cobble_cool_de", lift=0.055, step=2.8)
    emit_ground_ribbon(scene, [(2213.9, -3095.2), (2192.5, -3095.2)], width=1.30, mat="cobble_cool_de", lift=0.050, step=2.8)
    emit_ground_ribbon(scene, [(2190.2, -3075.2), (2190.2, -3079.2), (2176.2, -3079.2)], width=1.35, mat="cobble_cool_de", lift=0.052, step=2.4)
    emit_ground_ribbon(scene, [(2176.2, -3079.2), (2174.4, -3082.4)], width=1.30, mat="cobble_cool_de", lift=0.054, step=2.0)
    emit_ground_ribbon(scene, [(2189.6, -3100.0), (2190.0, -3096.0), (2212.0, -3096.0)], width=1.15, mat="cobble_cool_de", lift=0.050, step=2.6)
    # 5) Gravestone rows in the north churchyard (x 2192..2216, z -3104..-3097.5)
    grave_mats = ["K070GraveStone", "K070GraveMoss", "K070GraveStone", "K070SandstoneTrim", "K070GraveDark", "K070GraveMoss"]
    gi = 0
    for row_i, zr in enumerate((-3103.9, -3100.8, -3097.7)):
        x = 2192.2 + 0.0 * row_i
        n_in_row = 9 if row_i < 2 else 7
        for k in range(n_in_row):
            gx = x + k * 2.42 + (0.55 if row_i == 1 else 0.0)
            if gx > 2217.2:
                continue
            if is_asph(scene, gx, zr):
                continue
            hh = 0.82 + 0.14 * ((gi * 7) % 3)
            style = "arch" if gi % 3 != 0 else "rect"
            emit_gravestone(scene, gx, zr, h=hh, w=0.58, th=0.16, mat=grave_mats[gi % len(grave_mats)],
                            style=style, cross=(gi % 4 == 0))
            gi += 1
    # 5b) Cycle 5: sculpted sandstone memorial cross near south-west churchyard corner + large family headstones
    def _emit_memorial_cross(scene, mx_, mz_, h_tot=2.55):
        g0 = float(scene.fsb.hgt_at(mx_, mz_))
        # stepped sandstone plinth (2 tiers) + tapered shaft + moulded cross arms + orb finial
        obj_box(scene, mx_, g0 + 0.12, mz_, 0.86, 0.34, 0.86, "K070SandstoneTrim")
        obj_box(scene, mx_, g0 + 0.40, mz_, 0.62, 0.28, 0.62, "K070SandstoneTrim")
        obj_box(scene, mx_, g0 + 0.56, mz_, 0.40, 0.12, 0.40, "K070GraveDark")
        obj_box(scene, mx_, g0 + 0.54 + (h_tot - 0.54) * 0.5, mz_, 0.22, h_tot - 0.54, 0.22, "K070SandstoneTrim")
        y_arm = g0 + 0.54 + (h_tot - 0.54) * 0.66
        obj_box(scene, mx_, y_arm, mz_, 1.08, 0.22, 0.24, "K070SandstoneTrim")
        obj_box(scene, mx_, g0 + h_tot + 0.04, mz_, 0.20, 0.20, 0.20, "K070GoldDial")
        # small verdigris/iron wreath ring relief on shaft front (south face)
        for k in range(6):
            a0 = 2 * math.pi * k / 6.0
            ax_ = mx_ + math.cos(a0) * 0.20
            ay_ = g0 + 1.55 + math.sin(a0) * 0.20
            obj_box(scene, ax_, ay_, mz_ + 0.115, 0.07, 0.07, 0.03, "K070SandstoneMoss")
    _emit_memorial_cross(scene, 2195.6, -3075.9, 2.55)
    # two large double-width family headstones flanking the south-west corner
    emit_gravestone(scene, 2191.8, -3077.2, h=1.22, w=0.96, th=0.19, mat="K070GraveStone", style="arch", cross=False)
    emit_gravestone(scene, 2198.9, -3077.0, h=1.14, w=0.88, th=0.19, mat="K070GraveMoss", style="rect", cross=True)
    # 6) Church notice board on two timber posts near south gate
    bx, bz = 2211.2, -3072.45
    gb = float(scene.fsb.hgt_at(bx, bz))
    for sx in (-0.72, 0.72):
        obj_box(scene, bx + sx, gb + 0.78, bz, 0.11, 1.95, 0.11, "K070DarkTimber")
    key = scene.mat_bank.make_shop_sign_tex("Klosterkirche Nordshausen", bg_rgb=(238, 230, 208), fg_rgb=(52, 38, 26))
    # board panel facing south (+z)
    _quad_out(scene, [(bx - 0.80, gb + 1.02, bz + 0.07), (bx + 0.80, gb + 1.02, bz + 0.07),
                      (bx + 0.80, gb + 1.80, bz + 0.07), (bx - 0.80, gb + 1.80, bz + 0.07)],
              key, hint=(0.0, -1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    obj_box(scene, bx, gb + 1.90, bz, 1.86, 0.07, 0.34, "K070DarkTimber")
    # second small info board on north path
    ix, iz = 2218.0, -3093.3
    gi2 = float(scene.fsb.hgt_at(ix, iz))
    obj_box(scene, ix, gi2 + 0.75, iz, 0.11, 1.85, 0.11, "K070DarkTimber")
    key2 = scene.mat_bank.make_shop_sign_tex("Ev. Kirchengemeinde", bg_rgb=(44, 62, 46), fg_rgb=(244, 240, 228))
    _quad_out(scene, [(ix - 0.58, gi2 + 1.05, iz + 0.07), (ix + 0.58, gi2 + 1.05, iz + 0.07),
                      (ix + 0.58, gi2 + 1.64, iz + 0.07), (ix - 0.58, gi2 + 1.64, iz + 0.07)],
              key2, hint=(0.0, -1.0, 0.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------------------
# HERO UPGRADE: Hallenbad Sued (blue glass band, skylights, canopy, HVAC)
# ---------------------------------------------------------------------------

def emit_planted_island(scene, x0, x1, z0, z1, seed=11, lawn=True, tree_xz=None):
    """Cycle 4: kerbed planted parking-lot island: granite curb + dark soil rim + lawn top
    (buried skirts, terrain conforming, strictly off asphalt: all vertices off GM_ASPHALT)."""
    if x1 - x0 < 1.4 or z1 - z0 < 1.4:
        return False
    # validate all corners & interior grid off asphalt
    for ix in range(4):
        for iz in range(4):
            px = x0 + (x1 - x0) * ix / 3.0
            pz = z0 + (z1 - z0) * iz / 3.0
            for dx, dz in ((0, 0), (0.10, 0), (-0.10, 0), (0, 0.10), (0, -0.10)):
                if is_asph(scene, px + dx, pz + dz):
                    return False
    fsb = scene.fsb
    gs = []
    for ix in range(3):
        for iz in range(3):
            gs.append(float(fsb.surface_y(x0 + (x1 - x0) * ix / 2.0, z0 + (z1 - z0) * iz / 2.0, mode="max_ground")))
    g_lo = min(gs)
    g_hi = max(gs)
    if g_hi - g_lo > 0.30:
        return False
    y_top = g_hi + 0.135
    y_skirt = g_lo - 0.22
    curb_t = 0.17
    inner = 0.42
    # helper conform grid y for top faces
    def gtop(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) + 0.135
    def emit_ring_quad(pts_xz, y_off, face_hint, mat, is_top=False, uv_m=1.0):
        pts = []
        for px, pz in pts_xz:
            gy = gtop(px, pz) if is_top else y_off(px, pz)
            pts.append((px, gy, pz))
        _quad_out(scene, pts, mat, hint=face_hint, uv_m=uv_m)
    def outer_face(ax, az, bx, bz, nx, nz, y0, y1, mat):
        # subdivide long edges into 2.0 m strips for terrain conformity
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 2.0)))
        for k in range(n):
            t0, t1 = k / float(n), (k + 1) / float(n)
            p0 = (ax + (bx - ax) * t0, az + (bz - az) * t0)
            p1 = (ax + (bx - ax) * t1, az + (bz - az) * t1)
            b0 = float(fsb.surface_y(p0[0], p0[1], mode="max_ground")) - 0.24
            b1 = float(fsb.surface_y(p1[0], p1[1], mode="max_ground")) - 0.24
            _quad_out(scene, [(p0[0], b0, p0[1]), (p1[0], b1, p1[1]), (p1[0], y1(p1[0], p1[1]), p1[1]), (p0[0], y1(p0[0], p0[1]), p0[1])],
                      mat, hint=(nx, -nz, 0.0), uv_m=1.0)
    def y_top_sub(px, pz):
        return gtop(px, pz)
    def y_bot_sub(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) - 0.24
    # outer curb ring (4 sides, subdivided) with projecting granite kerb
    sides = [((x0, z0), (x1, z0), 0.0, -1.0), ((x1, z0), (x1, z1), 1.0, 0.0),
             ((x1, z1), (x0, z1), 0.0, 1.0), ((x0, z1), (x0, z0), -1.0, 0.0)]
    for a, b, nx, nz in sides:
        outer_face(a[0], a[1], b[0], b[1], nx, nz, y_bot_sub, y_top_sub, "K070LotEdging")
    # curb top ring (granite 0.17 m wide) subdivided
    ix0, ix1, iz0, iz1 = x0 + curb_t, x1 - curb_t, z0 + curb_t, z1 - curb_t
    def strip_top(ax, az, bx, bz, cx, cz, dx, dz, mat):
        L1 = math.hypot(bx - ax, bz - az); L2 = math.hypot(dx - cx, dz - cz)
        n = max(1, int(math.ceil(max(L1, L2) / 2.0)))
        for k in range(n):
            t0, t1 = k / float(n), (k + 1) / float(n)
            p00 = (ax + (bx - ax) * t0, az + (bz - az) * t0)
            p10 = (ax + (bx - ax) * t1, az + (bz - az) * t1)
            p11 = (cx + (dx - cx) * t1, cz + (dz - cz) * t1)
            p01 = (cx + (dx - cx) * t0, cz + (dz - cz) * t0)
            _quad_out(scene, [(p00[0], gtop(*p00), p00[1]), (p10[0], gtop(*p10), p10[1]),
                              (p11[0], gtop(*p11), p11[1]), (p01[0], gtop(*p01), p01[1])],
                      mat, hint=(0.0, 0.0, 1.0), uv_m=1.0)
    strip_top(x0, z0, x1, z0, x1, z0 + curb_t, x0, z0 + curb_t, "K070LotEdging")
    strip_top(x0, z1, x1, z1, x1, z1 - curb_t, x0, z1 - curb_t, "K070LotEdging")
    strip_top(x0, z0, x0, z1, x0 + curb_t, z1, x0 + curb_t, z0, "K070LotEdging")
    strip_top(x1, z0, x1, z1, x1 - curb_t, z1, x1 - curb_t, z0, "K070LotEdging")
    # inner curb vertical face (between curb top +0.135 and recessed soil +0.085)
    def y_curb_top(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) + 0.135
    def y_soil_lip(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) + 0.085
    for sx in (ix0, ix1):
        n = max(1, int(math.ceil((iz1 - iz0) / 2.0)))
        for k in range(n):
            za = iz0 + (iz1 - iz0) * k / float(n); zb = iz0 + (iz1 - iz0) * (k + 1) / float(n)
            hx = 1.0 if sx == ix0 else -1.0
            _quad_out(scene, [(sx, y_soil_lip(sx, za), za), (sx, y_soil_lip(sx, zb), zb),
                              (sx, y_curb_top(sx, zb), zb), (sx, y_curb_top(sx, za), za)],
                      "K070LotEdging", hint=(hx, 0.0, 0.0), uv_m=1.0)
    for sz in (iz0, iz1):
        n = max(1, int(math.ceil((ix1 - ix0) / 2.0)))
        for k in range(n):
            xa = ix0 + (ix1 - ix0) * k / float(n); xb = ix0 + (ix1 - ix0) * (k + 1) / float(n)
            hz = 1.0 if sz == iz0 else -1.0
            _quad_out(scene, [(xa, y_soil_lip(xa, sz), sz), (xb, y_soil_lip(xb, sz), sz),
                              (xb, y_curb_top(xb, sz), sz), (xa, y_curb_top(xa, sz), sz)],
                      "K070LotEdging", hint=(0.0, hz, 0.0), uv_m=1.0)
    # inner raised bed face (soil, slightly lower than curb) + recessed lawn/soil top
    def y_inner_top(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) + 0.085
    def y_soil_sub(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) + 0.02
    in_sides = [((ix0, iz0), (ix1, iz0), 0.0, 1.0), ((ix1, iz0), (ix1, iz1), -1.0, 0.0),
                ((ix1, iz1), (ix0, iz1), 0.0, -1.0), ((ix0, iz1), (ix0, iz0), 1.0, 0.0)]
    for a, b, nx, nz in in_sides:
        outer_face(a[0], a[1], b[0], b[1], nx, nz, y_soil_sub, y_inner_top, "K070SoilDark")
    # inner bed top: lawn with soil border strip
    pad_soil = 0.22
    lx0, lx1, lz0, lz1 = ix0 + pad_soil, ix1 - pad_soil, iz0 + pad_soil, iz1 - pad_soil
    nx_s = max(2, int(math.ceil((ix1 - ix0) / 1.8)))
    nz_s = max(2, int(math.ceil((iz1 - iz0) / 1.8)))
    for i in range(nx_s):
        for j in range(nz_s):
            xa = ix0 + (ix1 - ix0) * i / nx_s; xb = ix0 + (ix1 - ix0) * (i + 1) / nx_s
            za = iz0 + (iz1 - iz0) * j / nz_s; zb = iz0 + (iz1 - iz0) * (j + 1) / nz_s
            # choose soil rim or lawn interior
            cxm, czm = 0.5 * (xa + xb), 0.5 * (za + zb)
            is_edge = (i == 0 or j == 0 or i == nx_s - 1 or j == nz_s - 1)
            mat = "K070SoilDark" if (is_edge and not lawn) else ("K070LotLawn" if lawn else "K070SoilDark")
            if lawn and is_edge:
                mat = "K070SoilDark"
            ya = float(fsb.surface_y(xa, za, mode="max_ground")) + (0.085 if mat == "K070LotLawn" else 0.055)
            yb = float(fsb.surface_y(xb, za, mode="max_ground")) + (0.085 if mat == "K070LotLawn" else 0.055)
            yc = float(fsb.surface_y(xb, zb, mode="max_ground")) + (0.085 if mat == "K070LotLawn" else 0.055)
            yd = float(fsb.surface_y(xa, zb, mode="max_ground")) + (0.085 if mat == "K070LotLawn" else 0.055)
            _quad_out(scene, [(xa, ya, za), (xb, yb, za), (xb, yc, zb), (xa, yd, zb)],
                      mat, hint=(0.0, 0.0, 1.0), uv_m=1.5)
    # Baumscheibe tree pit (granite frame + recessed dark soil) around optional shade tree
    if tree_xz is not None:
        tx, tz = float(tree_xz[0]), float(tree_xz[1])
        half_p, ew_p = 0.72, 0.11
        fy = float(fsb.surface_y(tx, tz, mode="max_ground")) + 0.105
        sy = fy - 0.035
        # granite frame top (4 strips)
        ox0, ox1 = tx - half_p - ew_p, tx + half_p + ew_p
        oz0, oz1 = tz - half_p - ew_p, tz + half_p + ew_p
        ix0p, ix1p, iz0p, iz1p = tx - half_p, tx + half_p, tz - half_p, tz + half_p
        for p00, p10, p11, p01 in (
            ((ox0, oz0), (ox1, oz0), (ox1, iz0p), (ox0, iz0p)),
            ((ox0, iz1p), (ox1, iz1p), (ox1, oz1), (ox0, oz1)),
            ((ox0, iz0p), (ix0p, iz0p), (ix0p, iz1p), (ox0, iz1p)),
            ((ix1p, iz0p), (ox1, iz0p), (ox1, iz1p), (ix1p, iz1p)),
        ):
            _quad_out(scene, [(p00[0], fy, p00[1]), (p10[0], fy, p10[1]), (p11[0], fy, p11[1]), (p01[0], fy, p01[1])],
                      "K070LotEdging", hint=(0.0, 0.0, 1.0), uv_m=1.0)
        # dark soil centre
        _quad_out(scene, [(ix0p, sy, iz0p), (ix1p, sy, iz0p), (ix1p, sy, iz1p), (ix0p, sy, iz1p)],
                  "K070SoilDark", hint=(0.0, 0.0, 1.0), uv_m=1.0)
    return True


def emit_lot_shrub_cluster(scene, cx, cz, radius=0.75, height=0.95, seed=7, n_cards=14):
    """Compact organic alphaMode=MASK shrub cluster (grounded leaf cards, 0 blocky prisms)."""
    fsb = scene.fsb
    rng = random.Random(int(seed))
    for k in range(n_cards):
        ang = rng.uniform(0.0, math.tau)
        rr = radius * rng.uniform(0.15, 0.75)
        px = cx + math.cos(ang) * rr
        pz = cz + math.sin(ang) * rr
        if is_asph(scene, px, pz):
            continue
        gy = float(fsb.surface_y(px, pz, mode="max_ground"))
        h_c = height * rng.uniform(0.72, 1.08)
        yaw = rng.uniform(0.0, math.tau)
        tilt = rng.uniform(0.25, 1.15)
        ux, uz = math.cos(yaw), math.sin(yaw)
        half_w = 0.44 * rng.uniform(0.85, 1.12)
        half_h = h_c * 0.54
        c_local = scene.to_local(px, gy + h_c * 0.50, pz)
        # card plane: horizontal U, tilted vertical V (in local Blender X,Y,Zup)
        u_vec = (ux, -uz, 0.0)
        v_vec = (-uz * tilt * 0.35, -ux * tilt * 0.35, 1.0)
        vl = math.sqrt(sum(c * c for c in v_vec)) or 1.0
        v_vec = tuple(c / vl for c in v_vec)
        mat_c = "BotanicalLeafMaskDE" if (k % 3 != 0) else "BotanicalLeafDarkDE"
        scene.add_foliage_card(c_local, u_vec, v_vec, half_w, half_h, mat_name=mat_c)
    return True


def add_hallenbad_sued(scene, bld):
    poly = bld.get("polygon_world") or []
    raw = [(float(p[0]), float(p[1])) for p in poly]
    if len(raw) > 1 and math.hypot(raw[0][0] - raw[-1][0], raw[0][1] - raw[-1][1]) < 1e-6:
        raw = raw[:-1]
    fp = ensure_ccw(clean_poly(raw, max_pts=8))
    # clip to EN rect
    fp = ensure_ccw(clip_poly_rect(fp, 2300.0, 2600.0, -3150.0, -2500.0))
    bh = scene.add_building(
        footprint_xz=fp, floors=2, floor_h=4.60, roof="flat", roof_mat="K070RoofLight",
        wall_mat="ConcreteLightDE", plinth_h=0.70, mask=False, collider=True, name="hallenbad_sued_shell",
    )
    gmin = bh.ground_y_min
    ptop = bh.plinth_top_y
    eave = bh.eave_y
    deck_y = eave + 0.18
    white = "K070WhiteFrame"
    blue = "K070HallenbadBlue"
    steel = "K070SteelGrey"
    # Identify faces
    main_n = None  # long north face (towards parking/road)
    main_s = None
    main_w = None
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        if fr["L"] < 6.0:
            continue
        nx, nz = fr["nx"], fr["nz"]
        if nz < -0.8 and fr["L"] > 40:
            main_n = fr
        elif nz > 0.8 and fr["L"] > 35:
            main_s = fr
        elif nx < -0.8 and fr["L"] > 25:
            main_w = fr

    # 1) Blue glass curtain band wrapping all faces
    yb0 = eave - 3.45
    yb1 = eave - 0.45
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        L = fr["L"]
        if L < 3.5:
            continue
        _emit_face_quad(scene, fr, 0.35, L - 0.35, yb0, yb1, 0.065, blue)
        # top & bottom white spandrel rails
        _emit_face_quad(scene, fr, 0.2, L - 0.2, yb0 - 0.10, yb0 + 0.04, 0.11, white)
        _emit_face_quad(scene, fr, 0.2, L - 0.2, yb1 - 0.04, yb1 + 0.12, 0.11, white)
        # mid transom
        ym = 0.5 * (yb0 + yb1)
        _emit_face_quad(scene, fr, 0.35, L - 0.35, ym - 0.045, ym + 0.045, 0.085, white)
        # vertical mullions every ~2.7 m
        nm = max(2, int(round((L - 0.7) / 2.7)))
        for k in range(nm + 1):
            um = 0.35 + (L - 0.7) * k / float(nm)
            _emit_face_quad(scene, fr, um - 0.055, um + 0.055, yb0, yb1, 0.095, white)

    # 2) Lower-wall tall ribbon glazing in bays on long faces
    def ribbon_bays(fr, y0, y1, bay_w=7.6, gap=1.9, skip_u=None):
        L = fr["L"]
        n_b = max(1, int((L - 2.4) / (bay_w + gap)))
        span = n_b * bay_w + (n_b - 1) * gap
        start = 0.5 * (L - span)
        for b in range(n_b):
            u0 = start + b * (bay_w + gap)
            u1 = u0 + bay_w
            if skip_u and not (u1 < skip_u[0] or u0 > skip_u[1]):
                continue
            _emit_face_quad(scene, fr, u0, u1, y0, y1, 0.052, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            # white frame surrounds + vertical mullions
            _emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.10, y0, 0.095, white)
            _emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y1, y1 + 0.10, 0.095, white)
            _emit_face_quad(scene, fr, u0 - 0.08, u0, y0, y1, 0.095, white)
            _emit_face_quad(scene, fr, u1, u1 + 0.08, y0, y1, 0.095, white)
            nm = max(2, int(round((u1 - u0) / 1.55)))
            for k in range(1, nm):
                um = u0 + (u1 - u0) * k / float(nm)
                _emit_face_quad(scene, fr, um - 0.04, um + 0.04, y0, y1, 0.10, white)
            ym = 0.5 * (y0 + y1)
            _emit_face_quad(scene, fr, u0, u1, ym - 0.04, ym + 0.04, 0.10, white)

    if main_s is not None:
        ribbon_bays(main_s, gmin + 1.35, gmin + 4.55, bay_w=8.2, gap=2.2)
    if main_w is not None:
        ribbon_bays(main_w, gmin + 1.35, gmin + 4.55, bay_w=7.0, gap=2.4)
    if main_n is not None:
        # main_n spans facing parking; entrance centered at u_center ~ L/2
        Ln = main_n["L"]
        uc_ent = Ln * 0.50
        ent_u0, ent_u1 = uc_ent - 5.4, uc_ent + 5.4
        ribbon_bays(main_n, gmin + 1.35, gmin + 4.55, bay_w=7.2, gap=2.1, skip_u=(ent_u0 - 1.4, ent_u1 + 1.4))
        # Entrance glazing + doors
        y_door0 = gmin + 0.30
        y_door1 = gmin + 3.05
        _emit_face_quad(scene, main_n, ent_u0, ent_u1, y_door0, y_door1, 0.055, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_quad(scene, main_n, ent_u0 - 0.12, ent_u1 + 0.12, gmin - 0.05, y_door0, 0.06, "K070PlinthDark")
        for k in range(7):
            um = ent_u0 + (ent_u1 - ent_u0) * k / 6.0
            _emit_face_quad(scene, main_n, um - 0.055, um + 0.055, y_door0, y_door1, 0.085, white)
        for ym_t in (gmin + 0.90, gmin + 2.25, y_door1):
            _emit_face_quad(scene, main_n, ent_u0, ent_u1, ym_t - 0.05, ym_t + 0.05, 0.085, white)
        # Entrance sign board under canopy
        key = scene.mat_bank.make_shop_sign_tex("HALLENBAD SUED", bg_rgb=(18, 76, 124), fg_rgb=(245, 248, 252))
        _emit_face_quad(scene, main_n, ent_u0 + 0.5, ent_u1 - 0.5, gmin + 3.25, gmin + 3.95, 0.125, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _emit_face_quad(scene, main_n, ent_u0 + 0.42, ent_u1 - 0.42, gmin + 3.19, gmin + 4.01, 0.075, "DarkMetalFrameDE")
        # 3) Cantilevered entrance canopy + steel columns
        c_u0, c_u1 = uc_ent - 6.6, uc_ent + 6.6
        cy0 = gmin + 4.35
        cy1 = gmin + 4.68
        emit_box_frame(scene, main_n, c_u0, c_u1, cy0, cy1, -0.05, 4.75, steel)
        # white fascia edge on canopy front
        _emit_face_quad(scene, main_n, c_u0, c_u1, cy0, cy1, 4.78, white)
        # columns at depth 4.25
        for cu in (c_u0 + 0.85, 0.5 * (c_u0 + c_u1), c_u1 - 0.85):
            wpos = _face_pt(main_n, cu, 0.0, 4.25)
            cg = float(scene.fsb.hgt_at(wpos[0], wpos[2]))
            loc_c = scene.to_local(wpos[0], cg - 0.35, wpos[2])
            scene.mesh.add_cylinder_world(loc_c[0], loc_c[1], (cg - 0.35) - scene.anchor_y, cy0 - scene.anchor_y,
                                          0.19, steel, segs=10, cap_top=False)
        # glazed wind screen beside canopy entrance
        for cu in (c_u0 + 0.20, c_u1 - 0.20):
            pass
    # 3b) Cycle 4: pale sandstone stringcourses + mullioned secondary rear/side glazing on all faces
    sand = "K070HallenbadSand"
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        L = fr["L"]
        if L < 3.2:
            continue
        # pale sandstone stringcourses (mid-band + upper shadow reveal + plinth cap)
        _emit_face_quad(scene, fr, 0.0, L, ptop - 0.10, ptop + 0.16, 0.085, sand)
        _emit_face_quad(scene, fr, 0.0, L, eave - 0.78, eave - 0.54, 0.105, sand)
        _emit_face_quad(scene, fr, 0.0, L, eave - 0.94, eave - 0.84, 0.065, "K070PlinthDark")
        # upper-storey mullioned window ribbon (secondary elevations get real glazing)
        if fr is main_n:
            continue
        n_b = max(1, int((L - 3.0) / 8.4))
        span = n_b * 5.8 + (n_b - 1) * 2.0
        st = 0.5 * (L - span)
        for b in range(n_b):
            u0 = st + b * (5.8 + 2.0)
            u1 = u0 + 5.8
            wy0 = ptop + 5.35
            wy1 = min(eave - 1.05, wy0 + 1.85)
            if wy1 - wy0 < 1.1:
                continue
            _emit_face_quad(scene, fr, u0, u1, wy0, wy1, 0.05, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, wy0 - 0.09, wy0, 0.09, white)
            _emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, wy1, wy1 + 0.09, 0.09, white)
            _emit_face_quad(scene, fr, u0 - 0.07, u0, wy0, wy1, 0.09, white)
            _emit_face_quad(scene, fr, u1, u1 + 0.07, wy0, wy1, 0.09, white)
            for k in range(1, 4):
                um = u0 + (u1 - u0) * k / 4.0
                _emit_face_quad(scene, fr, um - 0.035, um + 0.035, wy0, wy1, 0.095, white)
            ym = 0.5 * (wy0 + wy1)
            _emit_face_quad(scene, fr, u0, u1, ym - 0.035, ym + 0.035, 0.095, white)
        # upper clerestory strip on side/rear faces (long faces only)
        if L > 14.0 and fr is not main_s:
            _emit_face_quad(scene, fr, 0.6, L - 0.6, eave - 1.62, eave - 1.08, 0.06, "K070HallenbadBlue")
            _emit_face_quad(scene, fr, 0.55, L - 0.55, eave - 1.70, eave - 1.58, 0.10, white)
            _emit_face_quad(scene, fr, 0.55, L - 0.55, eave - 1.12, eave - 1.00, 0.10, white)
            nmc = max(3, int((L - 1.2) / 3.0))
            for k in range(nmc + 1):
                um = 0.6 + (L - 1.2) * k / float(nmc)
                _emit_face_quad(scene, fr, um - 0.045, um + 0.045, eave - 1.58, eave - 1.12, 0.105, white)
    # 4) Roof skylights (two long raised glass ridge strips on main roof deck)
    # main roof rectangle spans x 2550..2590, z -2956..-2933 (safe interior of deck)
    for zc in (-2954.0, -2936.5):
        x0s, x1s = 2551.5, 2590.5
        z0s, z1s = zc - 1.25, zc + 1.25
        ycurb = deck_y + 0.34
        # raised curb frame box
        add_world_box(scene, x0s, deck_y - 0.05, z0s, x1s, ycurb, z0s + 0.16, white, skip_bottom=True)
        add_world_box(scene, x0s, deck_y - 0.05, z1s - 0.16, x1s, ycurb, z1s, white, skip_bottom=True)
        add_world_box(scene, x0s, deck_y - 0.05, z0s, x0s + 0.16, ycurb, z1s, white, skip_bottom=True)
        add_world_box(scene, x1s - 0.16, deck_y - 0.05, z0s, x1s, ycurb, z1s, white, skip_bottom=True)
        # glass top
        _quad_out(scene, [(x0s + 0.16, ycurb + 0.01, z0s + 0.16), (x1s - 0.16, ycurb + 0.01, z0s + 0.16),
                          (x1s - 0.16, ycurb + 0.01, z1s - 0.16), (x0s + 0.16, ycurb + 0.01, z1s - 0.16)],
                  "THA7WindowAtlasDE", hint=(0.0, 0.0, 1.0), uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.45), (0.05, 0.45)])
        # white cross mullions
        for k in range(1, 12):
            xm = x0s + (x1s - x0s) * k / 12.0
            add_world_box(scene, xm - 0.045, ycurb, z0s, xm + 0.045, ycurb + 0.06, z1s, white, skip_bottom=True)
    # 5) Rooftop HVAC units
    for hx, hz, hsx, hsz in ((2581.0, -2948.5, 2.4, 1.6), (2584.5, -2942.5, 2.0, 1.4), (2578.0, -2931.5, 1.8, 1.3)):
        add_world_box(scene, hx - hsx * 0.5, deck_y - 0.0, hz - hsz * 0.5, hx + hsx * 0.5, deck_y + 1.15, hz + hsz * 0.5,
                      steel, skip_bottom=True)
        add_world_box(scene, hx - hsx * 0.5 - 0.08, deck_y + 1.15, hz - hsz * 0.5 - 0.08,
                      hx + hsx * 0.5 + 0.08, deck_y + 1.24, hz + hsz * 0.5 + 0.08, "K070RoofEdge", skip_bottom=True)
    return bh


# ---------------------------------------------------------------------------
# HERO UPGRADES: Feuerwehr red doors, Schwaelmer Haus Fachwerk, Pfadfinder
# ---------------------------------------------------------------------------

def upgrade_feuerwehr(scene, lb):
    """Red steel-framed sectional GarageDoorSteelDE bays + FEUERWEHR sign + apron."""
    # street-facing long face (towards Korbacher Str / west)
    face_idx = pick_face_towards(lb, 1965.0, -3031.5, min_len=7.0)
    fr = lb.faces[face_idx]
    L = fr["L"]
    g = lb.gmin
    red = "K070ShopRed"
    margin = 0.55
    door_h = 3.30
    n_doors = 3
    avail = L - 2.0 * margin
    pier = 0.36
    dw = (avail - (n_doors + 1) * pier) / float(n_doors)
    if dw < 2.0:
        n_doors = 2
        dw = (avail - (n_doors + 1) * pier) / float(n_doors)
    y_b0 = g + 0.16
    y_t0 = g + door_h
    for k in range(n_doors):
        u0 = margin + pier + k * (dw + pier)
        u1 = u0 + dw
        # ribbed steel sectional door (non-emissive GarageDoorSteelDE)
        _emit_face_quad(scene, fr, u0, u1, y_b0, y_t0, 0.060, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
        # red steel surround frame (jambs + header)
        emit_box_frame(scene, fr, u0 - 0.16, u0, g - 0.15, y_t0 + 0.32, 0.0, 0.16, red)
        emit_box_frame(scene, fr, u1, u1 + 0.16, g - 0.15, y_t0 + 0.32, 0.0, 0.16, red)
        emit_box_frame(scene, fr, u0 - 0.05, u1 + 0.05, y_t0, y_t0 + 0.30, 0.0, 0.18, red)
        # small vision slit (dark glass strip) near top of each door
        _emit_face_quad(scene, fr, u0 + dw * 0.18, u1 - dw * 0.18, y_t0 - 0.72, y_t0 - 0.46, 0.072, "THA7WindowAtlasDE", uv_rect=(0.1, 0.4, 0.4, 0.6))
    # red header beam across whole bay front
    emit_box_frame(scene, fr, margin - 0.15, L - margin + 0.15, y_t0 + 0.30, y_t0 + 0.62, 0.0, 0.22, red)
    # red pilasters at bay ends
    emit_box_frame(scene, fr, margin - 0.15, margin + 0.12, g - 0.15, y_t0 + 0.30, 0.0, 0.18, red)
    emit_box_frame(scene, fr, L - margin - 0.12, L - margin + 0.15, g - 0.15, y_t0 + 0.30, 0.0, 0.18, red)
    # FEUERWEHR sign board centered above doors
    add_wall_sign(scene, lb, face_idx, "FREIWILLIGE FEUERWEHR", (158, 24, 20), (250, 248, 242),
                  w=min(6.4, L * 0.55), h=0.72, uc=0.5 * L, yc=y_t0 + 1.20)
    # Amber beacon housing on pier corner
    px = _face_pt(fr, L - margin - 0.15, y_t0 + 0.95, 0.24)
    obj_box(scene, px[0], px[1], px[2], 0.18, 0.26, 0.18, "K070LanternWarm")
    # Concrete apron in front of bay (terrain conforming, clear of asphalt)
    mid = _face_pt(fr, 0.5 * L, 0.0, 0.0)
    a0 = _face_pt(fr, 0.7, 0.0, 3.3)
    a1 = _face_pt(fr, L - 0.7, 0.0, 3.3)
    emit_ground_ribbon(scene, [(a0[0], a0[2]), (a1[0], a1[2])], width=5.8, mat="cobble_cool_de", lift=0.050, step=2.2)
    # Red side personnel door + sign on another face
    for j, frj in enumerate(lb.faces):
        if j == face_idx or frj["L"] < 4.5:
            continue
        _emit_face_quad(scene, frj, 0.5, 1.55, g + 0.20, g + 2.25, 0.04, "K070ShopRed")
        break


def upgrade_schwaelmer(scene, lb):
    """Timber Fachwerk framing on all 4 walls + gables, shutters, flower boxes, sign, dormer."""
    tim = "K070DarkTimber"
    g = lb.gmin
    y_eave = lb.y_eave
    floors = 2
    y_mid = g + max(2.7, (y_eave - g) * 0.50)
    for fi, fr in enumerate(lb.faces):
        L = fr["L"]
        # horizontal beams: sill, floor girt, top plate
        _emit_face_quad(scene, fr, 0.0, L, g + 0.08, g + 0.34, 0.075, tim)
        _emit_face_quad(scene, fr, 0.0, L, y_mid - 0.15, y_mid + 0.15, 0.075, tim)
        _emit_face_quad(scene, fr, 0.0, L, y_eave - 0.34, y_eave - 0.06, 0.075, tim)
        # corner posts
        for u0, u1 in ((0.04, 0.24), (L - 0.24, L - 0.04)):
            _emit_face_quad(scene, fr, u0, u1, g + 0.2, y_eave - 0.2, 0.078, tim)
        # vertical studs
        n_st = max(3, int(round(L / 2.15)))
        stud_us = [0.24 + (L - 0.48) * k / float(n_st) for k in range(1, n_st)]
        for u in stud_us:
            _emit_face_quad(scene, fr, u - 0.095, u + 0.095, g + 0.28, y_eave - 0.25, 0.076, tim)
        # diagonal braces in ground and upper panels (alternate)
        for fl_i, (ya, yb) in enumerate(((g + 0.34, y_mid - 0.15), (y_mid + 0.15, y_eave - 0.34))):
            u_left, u_right = 0.26, stud_us[0] - 0.10 if stud_us else L * 0.35
            if fl_i == 1:
                u_left, u_right = stud_us[-1] + 0.10 if stud_us else L * 0.65, L - 0.26
            if u_right - u_left > 0.55:
                if fl_i % 2 == 0:
                    pa0 = _face_pt(fr, u_left + 0.08, ya, 0.072); pb0 = _face_pt(fr, u_right - 0.08, yb, 0.072)
                else:
                    pa0 = _face_pt(fr, u_left + 0.08, yb, 0.072); pb0 = _face_pt(fr, u_right - 0.08, ya, 0.072)
                # slanted quad as parallelogram 0.17 wide horizontally
                w_off = 0.15
                if pa0[1] < pb0[1]:
                    pts = [(pa0[0], pa0[1], pa0[2]), (pa0[0] + (pb0[0] - pa0[0]) * 0.12 + (fr["ux"]) * w_off, pa0[1] + (pb0[1] - pa0[1]) * 0.12, pa0[2] + (pb0[2] - pa0[2]) * 0.12 + (fr["uz"]) * w_off),
                           pb0, (pa0[0] + (pb0[0] - pa0[0]) * 0.88 - (fr["ux"]) * w_off, pa0[1] + (pb0[1] - pa0[1]) * 0.88, pa0[2] + (pb0[2] - pa0[2]) * 0.88 - (fr["uz"]) * w_off)]
                else:
                    pts = [(pa0[0], pa0[1], pa0[2]), (pa0[0] + (pb0[0] - pa0[0]) * 0.12 - (fr["ux"]) * w_off, pa0[1] + (pb0[1] - pa0[1]) * 0.12, pa0[2] + (pb0[2] - pa0[2]) * 0.12 - (fr["uz"]) * w_off),
                           pb0, (pa0[0] + (pb0[0] - pa0[0]) * 0.88 + (fr["ux"]) * w_off, pa0[1] + (pb0[1] - pa0[1]) * 0.88, pa0[2] + (pb0[2] - pa0[2]) * 0.88 + (fr["uz"]) * w_off)]
                _quad_out(scene, [pts[0], pts[1], pts[2], pts[3]], tim, hint=(fr["nx"], -fr["nz"], 0.0), uv_m=1.5)
    # Main face: entry door + wall sign + flower boxes + shutters
    mf = lb.main_edge
    fr = lb.faces[mf]
    L = fr["L"]
    emit_lean_door(scene, fr, L * 0.22, g + 0.16, w=1.12, h=2.15, frame_mat=tim, door_mat="K070DoorTimber")
    add_wall_sign(scene, lb, mf, "Schwaelmer Haus", (62, 42, 24), (244, 234, 210), w=3.2, h=0.62, uc=L * 0.62, yc=g + 3.45)
    # Flower boxes beneath upper windows on main face
    for bu in (L * 0.30, L * 0.60):
        p0 = _face_pt(fr, bu - 0.75, g + 3.05, 0.08)
        p1 = _face_pt(fr, bu + 0.75, g + 3.05, 0.08)
        p2 = _face_pt(fr, bu + 0.75, g + 3.05, 0.36)
        p3 = _face_pt(fr, bu - 0.75, g + 3.05, 0.36)
        _quad_out(scene, [p0, p1, p2, p3], "K070DarkTimber", hint=(0.0, 0.0, 1.0), uv_m=1.0)
        q0 = _face_pt(fr, bu - 0.70, g + 3.07, 0.12)
        q1 = _face_pt(fr, bu + 0.70, g + 3.07, 0.12)
        q2 = _face_pt(fr, bu + 0.70, g + 3.07, 0.34)
        q3 = _face_pt(fr, bu - 0.70, g + 3.07, 0.34)
        _quad_out(scene, [q0, q1, q2, q3], "K070ShopRed", hint=(0.0, 0.0, 1.0), uv_m=1.0)
    # Gable bargeboard & gable timber cross
    if lb.obb is not None:
        ux, uz, vx, vz = lb.obb["ux"], lb.obb["uz"], lb.obb["vx"], lb.obb["vz"]
        ocx, ocz = lb.obb["cx"], lb.obb["cz"]
        hlu = lb.obb["lu"] * 0.5 + 0.20
        hlv = lb.obb["lv"] * 0.5 + 0.20
        for sgn in (-1.0, 1.0):
            gx = ocx + ux * hlu * sgn
            gz = ocz + uz * hlu * sgn
            # vertex at gable peak & base
            apex = (gx, lb.y_ridge, gz)
            b0 = (gx, y_eave, gz - 0.22)
            b1 = (gx, y_eave, gz + 0.22)
            # cross-mullion in gable triangle
            _quad_out(scene, [(gx + sgn * 0.02 * ux, y_eave + 0.1, gz - 0.075), (gx + sgn * 0.02 * ux, y_eave + 0.1, gz + 0.075),
                              (gx + sgn * 0.02 * ux, lb.y_ridge - 0.25, gz + 0.075), (gx + sgn * 0.02 * ux, lb.y_ridge - 0.25, gz - 0.075)],
                      tim, hint=(ux * sgn, -uz * sgn, 0.0), uv_m=1.0)


def upgrade_pfadfinder(scene, lb):
    """Dark timber scout huts: small window + door + timber porch posts."""
    fr = lb.faces[lb.main_edge]
    L = fr["L"]
    g = lb.gmin
    emit_lean_door(scene, fr, L * 0.5, g + 0.15, w=0.95, h=1.98, frame_mat="K070DarkTimber", door_mat="K070DoorTimber")
    if L > 5.0:
        emit_lean_window(scene, fr, L * 0.24, g + 1.35, 0.78, 0.85, "K070DarkTimber", rich=False)
        emit_lean_window(scene, fr, L * 0.76, g + 1.35, 0.78, 0.85, "K070DarkTimber", rich=False)


# ---------------------------------------------------------------------------
# Cycle 3 facade upgrades: balconies, pitched-roof dormers, deep reveals
# ---------------------------------------------------------------------------

def emit_balcony_solid(scene, fr, uc, y_slab, width=2.35, depth=0.92):
    """Compact projecting stacked apartment balcony (~84 verts): concrete deck + 5 faces,
    front steel railing with vertical baluster bars, return side rails and corbel brackets."""
    hw = width * 0.5
    u0, u1 = uc - hw, uc + hw
    slab_y0, slab_y1 = y_slab - 0.14, y_slab + 0.03
    conc = "K070BalconyConcrete"
    rail = "K070BalconyRail"

    def P(u, y, d):
        return _face_pt(fr, u, y, d)
    # concrete deck: top, bottom, front, left, right
    _quad_out(scene, [P(u0, slab_y1, 0.0), P(u1, slab_y1, 0.0), P(u1, slab_y1, depth), P(u0, slab_y1, depth)],
              conc, hint=(0.0, 0.0, 1.0), uv_m=2.0)
    _quad_out(scene, [P(u0, slab_y0, 0.0), P(u1, slab_y0, 0.0), P(u1, slab_y0, depth), P(u0, slab_y0, depth)],
              conc, hint=(0.0, 0.0, -1.0), uv_m=2.0)
    _quad_out(scene, [P(u0, slab_y0, depth), P(u1, slab_y0, depth), P(u1, slab_y1, depth), P(u0, slab_y1, depth)],
              conc, hint=(fr["nx"], -fr["nz"], 0.0), uv_m=2.0)
    _quad_out(scene, [P(u0, slab_y0, 0.0), P(u0, slab_y0, depth), P(u0, slab_y1, depth), P(u0, slab_y1, 0.0)],
              conc, hint=(-fr["ux"], fr["uz"], 0.0), uv_m=2.0)
    _quad_out(scene, [P(u1, slab_y0, 0.0), P(u1, slab_y0, depth), P(u1, slab_y1, depth), P(u1, slab_y1, 0.0)],
              conc, hint=(fr["ux"], -fr["uz"], 0.0), uv_m=2.0)
    # railing: front top rail (outer, top, inner) + bottom rail + side rails
    yr0 = slab_y1
    rh = 0.045
    d_rail = depth - 0.035
    # top rail front + top + inner faces
    _quad_out(scene, [P(u0, yr0 + 0.94, depth), P(u1, yr0 + 0.94, depth), P(u1, yr0 + 1.00, depth), P(u0, yr0 + 1.00, depth)],
              rail, hint=(fr["nx"], -fr["nz"], 0.0), uv_m=1.5)
    _quad_out(scene, [P(u0, yr0 + 1.00, d_rail), P(u1, yr0 + 1.00, d_rail), P(u1, yr0 + 1.00, depth), P(u0, yr0 + 1.00, depth)],
              rail, hint=(0.0, 0.0, 1.0), uv_m=1.5)
    _quad_out(scene, [P(u0, yr0 + 0.94, d_rail), P(u1, yr0 + 0.94, d_rail), P(u1, yr0 + 1.00, d_rail), P(u0, yr0 + 1.00, d_rail)],
              rail, hint=(-fr["nx"], fr["nz"], 0.0), uv_m=1.5)
    # bottom rail front
    _quad_out(scene, [P(u0, yr0 + 0.05, depth), P(u1, yr0 + 0.05, depth), P(u1, yr0 + 0.11, depth), P(u0, yr0 + 0.11, depth)],
              rail, hint=(fr["nx"], -fr["nz"], 0.0), uv_m=1.5)
    # vertical baluster bars: outer front face quads + alternating slats
    nb = max(5, int(round(width / 0.28)))
    for k in range(nb + 1):
        ub = u0 + (u1 - u0) * k / float(nb)
        _quad_out(scene, [P(ub - 0.024, yr0 + 0.11, depth), P(ub + 0.024, yr0 + 0.11, depth),
                          P(ub + 0.024, yr0 + 0.94, depth), P(ub - 0.024, yr0 + 0.94, depth)],
                  rail, hint=(fr["nx"], -fr["nz"], 0.0), uv_m=1.5)
    # side return rails (left & right)
    for ue, sgn in ((u0, -1.0), (u1, 1.0)):
        for ya, yb in ((yr0 + 0.90, yr0 + 1.00), (yr0 + 0.06, yr0 + 0.14)):
            _quad_out(scene, [P(ue, ya, 0.02), P(ue, ya, depth), P(ue, yb, depth), P(ue, yb, 0.02)],
                      rail, hint=(fr["ux"] * sgn, -fr["uz"] * sgn, 0.0), uv_m=1.5)


def emit_gable_dormer(scene, lb, fr, uc, dw=1.42, dd=1.55):
    """Pitched-roof dormer (Dachgaube) sitting on a gable slope: front wall, side cheeks, gable roof & window."""
    if lb.obb is None:
        return
    g = lb.gmin
    y0d = lb.y_eave + 0.12
    gh = lb.y_ridge - lb.y_eave
    if gh < 1.45:
        return
    dw = max(1.02, min(1.72, float(dw)))
    dd = max(1.30, min(1.78, float(dd)))
    y1d = min(y0d + 1.18, lb.y_ridge - 0.55)
    if y1d - y0d < 0.62:
        return
    apex_y = min(y1d + 0.52, lb.y_ridge - 0.12)
    if apex_y - y1d < 0.24:
        return
    wall = "K070DormerWall"
    roof_mat = lb.roof_mat
    P = _face_pt
    # front face of dormer offset dd outward
    p_lo_l = P(fr, uc - dw * 0.5, y0d, dd)
    p_lo_r = P(fr, uc + dw * 0.5, y0d, dd)
    p_hi_l = P(fr, uc - dw * 0.5, y1d, dd)
    p_hi_r = P(fr, uc + dw * 0.5, y1d, dd)
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    # front face quad
    _quad_out(scene, [p_lo_l, p_lo_r, p_hi_r, p_hi_l], wall, hint=(nx, -nz, 0.0), uv_m=2.0)
    # gable triangle front
    apex = P(fr, uc, apex_y, dd)
    _tri_out(scene, [p_hi_l, p_hi_r, apex], wall, hint=(nx, -nz, 0.0), uv_m=2.0)
    # side cheeks (from main wall plane d=0 to front d=dd), triangles following main slope approx
    for sgn, pe_l, pe_r in ((-1.0, p_lo_l, p_hi_l), (1.0, p_lo_r, p_hi_r)):
        qb0 = P(fr, uc + sgn * dw * 0.5, y0d, 0.0)
        qb1 = P(fr, uc + sgn * dw * 0.5, min(y1d + 0.25, lb.y_ridge - 0.12), 0.0)
        qa = P(fr, uc + sgn * dw * 0.5, apex_y, dd)
        side_h = (ux * sgn, -uz * sgn, 0.0)
        _tri_out(scene, [pe_l, pe_r, qa], wall, hint=side_h, uv_m=2.0)
        _quad_out(scene, [qb0, qb1, pe_r, pe_l], wall, hint=side_h, uv_m=2.0)
    # pitched dormer roof (two slopes over front gable)
    ov = 0.18
    ra_l = P(fr, uc - dw * 0.5 - ov, y1d - 0.02, dd + 0.16)
    ra_r = P(fr, uc + dw * 0.5 + ov, y1d - 0.02, dd + 0.16)
    rb_l = P(fr, uc - dw * 0.5 - ov, y1d - 0.02, -0.35)
    rb_r = P(fr, uc + dw * 0.5 + ov, y1d - 0.02, -0.35)
    ap_b = P(fr, uc, apex_y + 0.06, -0.35)
    ap_f = P(fr, uc, apex_y + 0.06, dd + 0.16)
    _quad_out(scene, [ra_l, ap_f, ap_b, rb_l], roof_mat, hint=(-ux - nx * 0.5, uz - nz * 0.5, 0.8), uv_m=2.0)
    _quad_out(scene, [ra_r, rb_r, ap_b, ap_f], roof_mat, hint=(ux - nx * 0.5, -uz - nz * 0.5, 0.8), uv_m=2.0)
    # dormer front window (recessed reveal look, slim)
    fr_d = dict(fr)
    fr_d["p0"] = (fr["p0"][0] + nx * dd, fr["p0"][1] + nz * dd)
    wh = min(0.84, y1d - y0d - 0.28)
    ww_d = max(0.62, min(0.90, dw * 0.58))
    if wh >= 0.48:
        emit_lean_window(scene, fr_d, uc, y0d + 0.20, ww_d, wh, FRAME_MATS[1], rich=False, reveal=False)


# ---------------------------------------------------------------------------
# Curbs / sidewalks (chunked, transactional, pre-validated smooth profiles)
# ---------------------------------------------------------------------------

def _clip_seg_rect(a, b, x0, x1, z0, z1):
    t0, t1 = 0.0, 1.0
    dx, dz = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dz, a[1] - z0), (dz, z1 - a[1])):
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
    if t1 - t0 < 0.02:
        return None
    return ((a[0] + dx * t0, a[1] + dz * t0), (a[0] + dx * t1, a[1] + dz * t1))


def street_runs_in_rect(gt, rect):
    x0, x1, z0, z1 = rect
    runs = []
    for s in gt["osm"].get("streets", []):
        hw = (s.get("highway") or "").lower()
        if hw not in ("residential", "tertiary", "unclassified", "living_street"):
            continue
        gw = [(float(p[0]), float(p[1])) for p in (s.get("geometry_world") or [])]
        if len(gw) < 2:
            continue
        cur = []
        for i in range(len(gw) - 1):
            seg = _clip_seg_rect(gw[i], gw[i + 1], x0 + 2.8, x1 - 2.8, z0 + 2.8, z1 - 2.8)
            if seg is None:
                if len(cur) >= 2:
                    runs.append((s.get("name") or "", hw, cur))
                cur = []
            else:
                if cur and math.hypot(cur[-1][0] - seg[0][0], cur[-1][1] - seg[0][1]) < 0.05:
                    cur.append(seg[1])
                else:
                    if len(cur) >= 2:
                        runs.append((s.get("name") or "", hw, cur))
                    cur = [seg[0], seg[1]]
        if len(cur) >= 2:
            runs.append((s.get("name") or "", hw, cur))
    out = []
    for nm, hw, pts in runs:
        L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
        if L >= 12.0:
            # resample to ~6 m stations for stable offsets
            cum = [0.0]
            for i in range(1, len(pts)):
                cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
            n = max(2, int(round(L / 6.0)))
            rs = []
            for k in range(n + 1):
                s_t = L * k / n
                for i in range(len(pts) - 1):
                    if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                        t = max(0.0, min(1.0, (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])))
                        rs.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                        break
            out.append((nm, hw, rs, L))
    out.sort(key=lambda t: -t[3])
    return out


def _offset_polyline(pts, off):
    res = []
    n = len(pts)
    for i, (x, z) in enumerate(pts):
        nx = nz = 0.0
        if i > 0:
            dx, dz = x - pts[i - 1][0], z - pts[i - 1][1]
            L = math.hypot(dx, dz) or 1.0
            nx += -dz / L; nz += dx / L
        if i < n - 1:
            dx, dz = pts[i + 1][0] - x, pts[i + 1][1] - z
            L = math.hypot(dx, dz) or 1.0
            nx += -dz / L; nz += dx / L
        L = math.hypot(nx, nz) or 1.0
        res.append((x + off * nx / L, z + off * nz / L))
    return res


def _subline(pts, s0, s1, step=4.0):
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = cum[-1]
    s0 = max(0.0, s0)
    s1 = min(tot, s1)
    if s1 - s0 < 11.0:
        return []
    def at(s):
        for i in range(len(pts) - 1):
            if cum[i] <= s <= cum[i + 1] or i == len(pts) - 2:
                t = max(0.0, min(1.0, (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])))
                return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        return pts[-1]
    n = max(2, int(round((s1 - s0) / float(step))))
    return [at(s0 + (s1 - s0) * k / n) for k in range(n + 1)]


def _near_building(scene, x, z, pad=0.85):
    gx = int(math.floor(x / _BLD_CELL))
    gz = int(math.floor(z / _BLD_CELL))
    for cx in (gx - 1, gx, gx + 1):
        for cz in (gz - 1, gz, gz + 1):
            for bx0, bx1, bz0, bz1 in _BLD_GRID.get((cx, cz), ()):
                if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
                    return True
    return False


def _profile_smooth_ok(pts, y_top, max_step=0.022, max_curv=0.042):
    n = len(pts)
    if n < 2:
        return False
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = cum[-1]
    nb = int(math.ceil(tot / 1.0))
    by = []
    for b in range(nb):
        smin = b * 1.0
        smax = min(tot, smin + 1.0)
        if smax - smin < 0.25:
            continue
        ys = []
        for s in (smin + 0.05, 0.5 * (smin + smax), smax - 0.05):
            for i in range(n - 1):
                if cum[i] <= s <= cum[i + 1]:
                    t = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                    ys.append(y_top[i] + (y_top[i + 1] - y_top[i]) * t)
                    break
        if ys:
            by.append(sum(ys) / len(ys))
    for k in range(len(by) - 1):
        if abs(by[k + 1] - by[k]) > max_step:
            return False
    for k in range(1, len(by) - 1):
        d2 = abs((by[k + 1] - by[k]) - (by[k] - by[k - 1]))
        if d2 > max_curv:
            return False
    return True


def _check_new_curbs(scene, v0, f0):
    """Exact audit-equivalent check on newly emitted BordsteinGranitDE curb-top geometry."""
    mesh = scene.mesh
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z

    def wpt(vi):
        lx, ly, lz = mesh.verts[vi]
        return (lx + ax, lz + ay, -ly + az)

    tris = []
    for fi in range(f0, len(mesh.faces)):
        if mesh.face_mats[fi] != "BordsteinGranitDE":
            continue
        f = mesh.faces[fi]
        if len(f) == 4:
            tlist = ((f[0], f[1], f[2]), (f[0], f[2], f[3]))
        elif len(f) == 3:
            tlist = (f,)
        else:
            continue
        for (a, b, c) in tlist:
            p0, p1, p2 = wpt(a), wpt(b), wpt(c)
            yspan = max(p0[1], p1[1], p2[1]) - min(p0[1], p1[1], p2[1])
            if yspan > 0.45:
                continue
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            n = (e1[1] * e2[2] - e1[2] * e2[1],
                 e1[2] * e2[0] - e1[0] * e2[2],
                 e1[0] * e2[1] - e1[1] * e2[0])
            nl = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
            if n[1] / nl <= 0.78:
                continue
            cx = (p0[0] + p1[0] + p2[0]) / 3.0
            cy = (p0[1] + p1[1] + p2[1]) / 3.0
            cz = (p0[2] + p1[2] + p2[2]) / 3.0
            tris.append((cx, cy, cz))
    if len(tris) < 4:
        return True
    mx = sum(t[0] for t in tris) / len(tris)
    mz = sum(t[2] for t in tris) / len(tris)
    sxx = sum((t[0] - mx) ** 2 for t in tris)
    szz = sum((t[2] - mz) ** 2 for t in tris)
    sxz = sum((t[0] - mx) * (t[2] - mz) for t in tris)
    tr = sxx + szz
    det = sxx * szz - sxz * sxz
    disc = math.sqrt(max(0.0, tr * tr - 4.0 * det))
    lam = 0.5 * (tr + disc)
    vx, vz = lam - szz, sxz
    if abs(vx) < 1e-9 and abs(vz) < 1e-9:
        vx, vz = sxz, lam - sxx
    vl = math.hypot(vx, vz) or 1.0
    vx /= vl
    vz /= vl
    us = [(t[0] - mx) * vx + (t[2] - mz) * vz for t in tris]
    u0 = min(us)
    span_u = max(us) - u0
    if span_u < 3.0:
        return True
    nb = int(math.ceil(span_u / 1.0)) + 1
    bins = [[] for _ in range(nb)]
    for t, u in zip(tris, us):
        b = int(math.floor((u - u0) / 1.0))
        if 0 <= b < nb:
            bins[b].append(t[1])
    ys = []
    for vals in bins:
        if not vals:
            continue
        vals.sort()
        ys.append(vals[len(vals) // 2])
    for k in range(len(ys) - 1):
        if abs(ys[k + 1] - ys[k]) > 0.024:
            return False
    for k in range(1, len(ys) - 1):
        d2 = abs((ys[k + 1] - ys[k]) - (ys[k] - ys[k - 1]))
        if d2 > 0.046:
            return False
    return True


def _densify_1m(pts, step=1.0):
    if len(pts) < 2:
        return []
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = cum[-1]
    if tot < 2.0:
        return []
    n = max(2, int(round(tot / float(step))))
    out = []
    for k in range(n + 1):
        s_t = tot * k / n
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                t = max(0.0, min(1.0, (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])))
                out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                            pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                break
    return out


def _audit_bins_ok(pts, y_vals, max_step=0.030, max_curv=0.055):
    """Emulate audit 1.0 m centroid bins: station spacing ~1 m -> step == slope * 1 m."""
    n = len(pts)
    if n < 2:
        return False
    by = []
    for i in range(n - 1):
        mx = 0.5 * (pts[i][0] + pts[i + 1][0])
        mz = 0.5 * (pts[i][1] + pts[i + 1][1])
        my = 0.5 * (y_vals[i] + y_vals[i + 1])
        by.append((mx, mz, my))
    # sort by projected distance along first->last direction
    dx = pts[-1][0] - pts[0][0]
    dz = pts[-1][1] - pts[0][1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    by.sort(key=lambda t: t[0] * ux + t[1] * uz)
    ys = [t[2] for t in by]
    for k in range(len(ys) - 1):
        if abs(ys[k + 1] - ys[k]) > max_step:
            return False
    for k in range(1, len(ys) - 1):
        d2 = abs((ys[k + 1] - ys[k]) - (ys[k] - ys[k - 1]))
        if d2 > max_curv:
            return False
    return True


def add_safe_sidewalk_short(scene, pts, side, width=1.85, paver="concrete_block_de"):
    """Short terrain-following connector curb/paver ribbon for closing junction gaps (6-11 m).
    Strictly pre-validated against asphalt, buildings, smooth grade & audit-equivalent curb step/curvature."""
    if len(pts) < 2:
        return False
    pts = _densify_1m(pts, step=1.0)
    if len(pts) < 3:
        return False
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        nsub = max(1, int(math.ceil(L / 0.8)))
        for k in range(nsub + 1):
            t = k / float(nsub)
            x = a[0] + dx * t
            z = a[1] + dz * t
            for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
                if is_asph(scene, x + 0.20 * math.cos(ang), z + 0.20 * math.sin(ang)):
                    return False
            if _near_building(scene, x, z, pad=0.55):
                return False
            for d in (0.16, 0.41, width * 0.5, width, width + 0.25):
                px = x + nx * side * d
                pz = z + nz * side * d
                if is_asph(scene, px, pz) or _near_building(scene, px, pz, pad=0.45):
                    return False
                for q in (-0.15, 0.15):
                    if is_asph(scene, px + nx * side * q, pz + nz * side * q):
                        return False
    try:
        prof = smooth_road_edge_y(scene.fsb, pts, sigma_m=2.2, max_curv=0.020, curb_h=0.12)
    except Exception:
        return False
    if float(prof.get("max_curv", 1.0)) > 0.0215:
        return False
    p_xz = [(float(p[0]), float(p[1])) for p in prof["pts_xz"]]
    y_top = [float(v) for v in prof["y_top"]]
    if max(y_top) - min(y_top) > 0.36:
        return False
    if not _audit_bins_ok(p_xz, y_top, max_step=0.034, max_curv=0.064):
        return False
    if _too_close_to_sidewalk(scene, p_xz[0][0], p_xz[0][1], min_d=0.80) or _too_close_to_sidewalk(scene, p_xz[-1][0], p_xz[-1][1], min_d=0.80):
        return False
    mesh = scene.mesh
    snap = (len(mesh.verts), len(mesh.faces), len(mesh.face_mats), len(mesh.face_uvs), len(mesh.face_smooth), len(scene.curb_profiles))
    try:
        prof2 = scene.add_sidewalk(pts, side=side, width=width, curb_h=0.12, paver=paver,
                                   sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
    except Exception as e:
        return False
    ok = True
    if float(prof2.get("max_curv", 1.0)) > 0.0215:
        ok = False
    p2 = [(float(p[0]), float(p[1])) for p in prof2["pts_xz"]]
    if ok:
        for px, pz in p2:
            if is_asph(scene, px, pz):
                ok = False
                break
    if ok and not _check_new_curbs(scene, snap[0], snap[1]):
        ok = False
    if not ok:
        del mesh.verts[snap[0]:]
        del mesh.faces[snap[1]:]
        del mesh.face_mats[snap[2]:]
        del mesh.face_uvs[snap[3]:]
        del mesh.face_smooth[snap[4]:]
        del scene.curb_profiles[snap[5]:]
        return False
    for px, pz in p2:
        _add_sw_point(px, pz)
    return True


def make_connector_sidewalks(scene, gt, rect, max_conn=6, vert_budget=None, name_prio=()):
    """Search short terrain-following connector sidewalk/curb runs closing gaps between existing
    chunked ribbons along named streets."""
    runs = street_runs_in_rect(gt, rect)

    def _norm_name(nm):
        low = (nm or "").lower()
        for a, b in (("\u00df", "ss"), ("\u00e4", "ae"), ("\u00f6", "oe"), ("\u00fc", "ue")):
            low = low.replace(a, b)
        return low
    prio_set = set(_norm_name(p) for p in name_prio)
    runs.sort(key=lambda t: (0 if _norm_name(t[0]) in prio_set else 1, -t[3]))
    x0, x1, z0, z1 = rect
    made = 0
    for nm, hw, pts, L0 in runs:
        if made >= max_conn:
            break
        if vert_budget is not None and len(scene.mesh.verts) + 320 > vert_budget:
            break
        s_try = 2.0
        while s_try < L0 - 6.0 and made < max_conn:
            placed = False
            for clen in (11.0, 9.0, 7.0, 5.5):
                sub = _subline(pts, s_try, s_try + clen, step=3.5)
                if len(sub) < 3:
                    continue
                for side in (1, -1):
                    for off in (3.0, 3.4, 3.8, 4.4, 5.0, 5.6, 6.0):
                        cand = _offset_polyline(sub, side * off)
                        if not all(x0 + 1.2 <= p[0] <= x1 - 1.2 and z0 + 1.2 <= p[1] <= z1 - 1.2 for p in cand):
                            continue
                        # cheap clearance screen
                        bad = False
                        for p in cand:
                            for k in range(4):
                                ang = k * math.pi * 0.5
                                if is_asph(scene, p[0] + 0.22 * math.cos(ang), p[1] + 0.22 * math.sin(ang)):
                                    bad = True
                                    break
                            if bad or _near_building(scene, p[0], p[1], pad=0.65):
                                bad = True
                                break
                            if _too_close_to_sidewalk(scene, p[0], p[1], min_d=1.0):
                                bad = True
                                break
                        if bad:
                            continue
                        # require endpoint proximity to an existing ribbon (or both ends of a standalone stub) to bridge a real gap
                        near_e0 = _too_close_to_sidewalk(scene, cand[0][0], cand[0][1], min_d=14.0)
                        near_e1 = _too_close_to_sidewalk(scene, cand[-1][0], cand[-1][1], min_d=14.0)
                        if not (near_e0 or near_e1):
                            continue
                        ys = [float(scene.fsb.hgt_at(p[0], p[1])) for p in cand]
                        if max(ys) - min(ys) > 0.34:
                            continue
                        if add_safe_sidewalk_short(scene, cand, side, width=1.85):
                            made += 1
                            placed = True
                            s_try += clen + 1.2
                            break
                    if placed:
                        break
                if placed:
                    break
            if not placed:
                s_try += 4.0
    return made


def add_safe_sidewalk(scene, pts, side, width, paver="concrete_block_de"):
    """Pre-validate smooth profile & clearances, then call mapkit add_sidewalk transactionally."""
    if len(pts) < 3:
        return False
    pts = _densify_1m(pts, step=1.0)
    if len(pts) < 3:
        return False
    # 1) Clearance check: edge pts, curb/gutter, paver band off asphalt with margin; clear of buildings
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        nsub = max(1, int(math.ceil(L / 0.8)))
        for k in range(nsub + 1):
            t = k / float(nsub)
            x = a[0] + dx * t
            z = a[1] + dz * t
            # edge point itself clear with 0.22m pad in all directions
            for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
                if is_asph(scene, x + 0.22 * math.cos(ang), z + 0.22 * math.sin(ang)):
                    return False
            if _near_building(scene, x, z, pad=0.65):
                return False
            # side band samples
            for d in (0.16, 0.41, width * 0.5, width, width + 0.28):
                px = x + nx * side * d
                pz = z + nz * side * d
                if is_asph(scene, px, pz):
                    return False
                if _near_building(scene, px, pz, pad=0.5):
                    return False
                for q in (-0.16, 0.16):
                    if is_asph(scene, px + nx * side * q, pz + nz * side * q):
                        return False
    # 2) Pre-validate profile via smooth_road_edge_y
    try:
        prof = smooth_road_edge_y(scene.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
    except Exception:
        return False
    if float(prof.get("max_curv", 1.0)) > 0.0155:
        return False
    p_xz = [(float(p[0]), float(p[1])) for p in prof["pts_xz"]]
    y_top = [float(v) for v in prof["y_top"]]
    if max(y_top) - min(y_top) > 0.34:
        return False
    # avoid touching/end-welding other ribbons (audit welds vertices within 0.15 m across components)
    if _too_close_to_sidewalk(scene, p_xz[0][0], p_xz[0][1], min_d=0.85) or _too_close_to_sidewalk(scene, p_xz[-1][0], p_xz[-1][1], min_d=0.85):
        return False
    # 3) Transactional add_sidewalk
    mesh = scene.mesh
    snap = (len(mesh.verts), len(mesh.faces), len(mesh.face_mats), len(mesh.face_uvs), len(mesh.face_smooth), len(scene.curb_profiles))
    try:
        prof2 = scene.add_sidewalk(pts, side=side, width=width, curb_h=0.12, paver=paver,
                                   sett_gutter=0.25, curb_style="granite_de", guard_asphalt=True)
    except Exception as e:
        print("  sidewalk warn:", e)
        return False
    ok = True
    if float(prof2.get("max_curv", 1.0)) > 0.0155:
        ok = False
    p2 = [(float(p[0]), float(p[1])) for p in prof2["pts_xz"]]
    if ok:
        for px, pz in p2:
            if is_asph(scene, px, pz):
                ok = False
                break
    if ok and not _check_new_curbs(scene, snap[0], snap[1]):
        ok = False
    if not ok:
        del mesh.verts[snap[0]:]
        del mesh.faces[snap[1]:]
        del mesh.face_mats[snap[2]:]
        del mesh.face_uvs[snap[3]:]
        del mesh.face_smooth[snap[4]:]
        del scene.curb_profiles[snap[5]:]
        return False
    # register accepted points for hedge/tree avoidance
    for px, pz in p2:
        _add_sw_point(px, pz)
    return True




def make_sidewalks_and_curbs(scene, gt, rect, max_runs=14, name_prio=(), vert_hard_cap=None):
    runs = street_runs_in_rect(gt, rect)

    def _norm_name(nm):
        low = (nm or "").lower()
        for a, b in (("\u00df", "ss"), ("\u00e4", "ae"), ("\u00f6", "oe"), ("\u00fc", "ue")):
            low = low.replace(a, b)
        return low
    prio_set = set(_norm_name(p) for p in name_prio)
    runs.sort(key=lambda t: (0 if _norm_name(t[0]) in prio_set else 1, -t[3]))
    made = 0
    widths = (2.2, 1.85)
    for nm, hw, pts, L0 in runs:
        if made >= max_runs:
            break
        s = 0.0
        while s < L0 - 12.0 and made < max_runs:
            chunk = min(22.0, L0 - s)
            placed = False
            for clen in ((chunk, 20.0, 14.0) if chunk > 21.0 else (chunk, 14.0)):
                sub = _subline(pts, s, s + clen, step=4.0)
                if len(sub) < 3:
                    continue
                for side in (1, -1):
                    for width in widths:
                        for off in (3.0, 3.6, 4.2, 4.8, 5.4, 6.2):
                            cand = _offset_polyline(sub, side * off)
                            x0, x1, z0, z1 = rect
                            if not all(x0 + 1.4 <= p[0] <= x1 - 1.4 and z0 + 1.4 <= p[1] <= z1 - 1.4 for p in cand):
                                continue
                            # avoid duplicate parallel overlap
                            dup = False
                            for p in cand[::2]:
                                if _too_close_to_sidewalk(scene, p[0], p[1], min_d=1.6):
                                    dup = True
                                    break
                            if dup:
                                continue
                            ys = [float(scene.fsb.hgt_at(p[0], p[1])) for p in cand]
                            if max(ys) - min(ys) > 0.40:
                                continue
                            if add_safe_sidewalk(scene, cand, side, width):
                                made += 1
                                placed = True
                                break
                        if placed:
                            break
                    if placed:
                        break
                if placed:
                    s += clen + 1.5
                    break
            if not placed:
                s += 7.0
    return made


# ---------------------------------------------------------------------------
# Parking bays, cars, trees, props, hedges, lamps
# ---------------------------------------------------------------------------

def add_parking_bay_safe(scene, corners, bays=2, angle_deg=90, surface="cobble_cool_de",
                         with_cars=True, car_colors=None, max_relief=0.36):
    xs = [p[0] for p in corners]
    zs = [p[1] for p in corners]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    if x1 - x0 < 2.6 or z1 - z0 < 2.6:
        return False
    # sample grid + 0.5m border for asphalt
    ys = []
    for ix in range(9):
        for iz in range(6):
            x = x0 + (x1 - x0) * ix / 8.0
            z = z0 + (z1 - z0) * iz / 5.0
            for dx, dz in ((0, 0), (0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)):
                if is_asph(scene, x + dx, z + dz):
                    return False
            if _near_building(scene, x, z, pad=0.45):
                return False
            ys.append(float(scene.fsb.hgt_at(x, z)))
    if max(ys) - min(ys) > max_relief:
        return False
    # check bay geometry sizes
    e_lens = sorted([math.hypot(corners[(i + 1) % 4][0] - corners[i][0], corners[(i + 1) % 4][1] - corners[i][1]) for i in range(4)], reverse=True)
    L_u, L_v = e_lens[0], e_lens[1]
    if int(angle_deg) == 0:
        if L_u < 4.9 * bays or L_v < 2.55:
            return False
    else:
        if L_u / float(max(1, bays)) < 2.3 or L_v < 4.5:
            return False
    try:
        scene.add_parking_bay(corners, bays=bays, angle_deg=angle_deg, surface=surface,
                              with_cars=with_cars, car_colors=car_colors)
    except Exception as e:
        print("  bay warn:", e)
        return False
    return True


def find_clear_bay(scene, cx, cz, search_r=26.0, length=6.0, depth=5.4, bays=2, angle_deg=90, max_relief=0.30):
    """Scan around (cx,cz) for a flat asphalt-free rectangle and add a parking bay with lean cars."""
    for radial in range(0, int(search_r) + 1, 4):
        for ang_i in range(8 if radial > 0 else 1):
            ang = ang_i * math.pi / 4.0
            x = cx + radial * math.cos(ang)
            z = cz + radial * math.sin(ang)
            for orient in (0, 1):
                if orient == 0:
                    corners = [(x - length * 0.5, z - depth * 0.5), (x + length * 0.5, z - depth * 0.5),
                               (x + length * 0.5, z + depth * 0.5), (x - length * 0.5, z + depth * 0.5)]
                else:
                    corners = [(x - depth * 0.5, z - length * 0.5), (x + depth * 0.5, z - length * 0.5),
                               (x + depth * 0.5, z + length * 0.5), (x - depth * 0.5, z + length * 0.5)]
                if add_parking_bay_safe(scene, corners, bays=bays, angle_deg=angle_deg, with_cars=False, max_relief=max_relief):
                    # place lean flush-seated cars on the new bay
                    e_lens = sorted([(math.hypot(corners[(i + 1) % 4][0] - corners[i][0], corners[(i + 1) % 4][1] - corners[i][1]), i) for i in range(4)], reverse=True)
                    L_u, long_i = e_lens[0]
                    L_v = e_lens[1][0]
                    a0 = corners[long_i]; a1 = corners[(long_i + 1) % 4]; b0 = corners[(long_i + 3) % 4]
                    ux_b, uz_b = (a1[0] - a0[0]) / (L_u or 1.0), (a1[1] - a0[1]) / (L_u or 1.0)
                    vx_b, vz_b = (b0[0] - a0[0]) / (L_v or 1.0), (b0[1] - a0[1]) / (L_v or 1.0)
                    cols = [(192, 194, 198), (34, 38, 46), (134, 36, 34), (36, 68, 122), (210, 206, 196), (60, 84, 62)]
                    styles_c = ("sedan", "wagon", "van", "sedan", "wagon")
                    for bi_c in range(max(1, int(bays))):
                        if len(scene.mesh.verts) + 300 > 44000:
                            break
                        u_mid = (bi_c + 0.5) * (L_u / max(1, int(bays)))
                        v_mid = 0.5 * L_v
                        wx_c = a0[0] + ux_b * u_mid + vx_b * v_mid
                        wz_c = a0[1] + uz_b * u_mid + vz_b * v_mid
                        wy_bay = float(scene.fsb.surface_y(wx_c, wz_c, mode="max_ground")) + 0.022
                        if int(angle_deg) == 90:
                            yaw_w = math.atan2(vz_b, vx_b)
                        elif int(angle_deg) == 45:
                            yaw_w = math.atan2(uz_b + vz_b, ux_b + vx_b)
                        else:
                            yaw_w = math.atan2(uz_b, ux_b)
                        add_lean_parked_car(scene, wx_c, wz_c, math.degrees(yaw_w), style=styles_c[bi_c % len(styles_c)],
                                            color=cols[bi_c % len(cols)], base_y_override=wy_bay)
                    return True
    return False


def add_tree_safe(scene, xz, species="linden", scale=0.85, yaw=25.0):
    try:
        if not is_asph(scene, xz[0], xz[1]):
            scene.add_tree(xz, species=species, scale=scale, yaw_deg=yaw)
            return True
    except Exception as e:
        print("tree warn:", e)
    return False


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        print("prop warn:", e)
        return None


def _clear_spot(scene, pos_xz, clear_r=1.5, max_relief=0.35):
    wx, wz = pos_xz
    fsb = scene.fsb

    def is_clear(x, z):
        if is_asph(scene, x, z):
            return False
        for r in (clear_r * 0.5, clear_r):
            for k in range(8):
                a = k * math.pi / 4.0
                if is_asph(scene, x + r * math.cos(a), z + r * math.sin(a)):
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
    for r in (1.2, 2.0, 3.0, 4.2, 5.5, 7.0):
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


def emit_flower_bed(scene, cx, cz, yaw_deg=0.0, length=2.6, depth=1.05, seed=3):
    """Roadside low flower bed / shrub border: dark soil earth bed + mixed K070FlowerRed/Yellow/Pink
    low-poly petal domes & alpha-mask leaf clusters, strictly off asphalt & grounded."""
    spot = _clear_spot(scene, (cx, cz), clear_r=1.4, max_relief=0.28)
    if spot is None:
        return False
    cx, cz = spot
    if _near_building(scene, cx, cz, pad=1.5):
        return False
    for k in range(8):
        ang = k * math.pi / 4.0
        if _near_building(scene, cx + 1.1 * math.cos(ang), cz + 1.1 * math.sin(ang), pad=0.75):
            return False
    fsb = scene.fsb
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)
    # validate rectangle corners & grid off asphalt
    for ix in range(5):
        for iz in range(3):
            lx = (ix / 4.0 - 0.5) * length; lz = (iz / 2.0 - 0.5) * depth
            px = cx + lx * ca - lz * sa; pz = cz + lx * sa + lz * ca
            for dx, dz in ((0, 0), (0.12, 0), (-0.12, 0), (0, 0.12), (0, -0.12)):
                if is_asph(scene, px + dx, pz + dz):
                    return False
    # soil bed quad conformed (4x2 grid)
    def y_bed(px, pz):
        return float(fsb.surface_y(px, pz, mode="max_ground")) + 0.068
    for ix in range(4):
        for iz in range(2):
            def wpt(u, v):
                lx = (u - 0.5) * length; lz = (v - 0.5) * depth
                return (cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
            p00 = wpt(ix / 4.0, iz / 2.0); p10 = wpt((ix + 1) / 4.0, iz / 2.0)
            p11 = wpt((ix + 1) / 4.0, (iz + 1) / 2.0); p01 = wpt(ix / 4.0, (iz + 1) / 2.0)
            _quad_out(scene, [(p00[0], y_bed(*p00), p00[1]), (p10[0], y_bed(*p10), p10[1]),
                              (p11[0], y_bed(*p11), p11[1]), (p01[0], y_bed(*p01), p01[1])],
                      "K070SoilDark", hint=(0.0, 0.0, 1.0), uv_m=1.0)
    # low kerb edging strips (4 sides, flush at +0.10)
    for (u0, v0, u1, v1, nx, nz) in ((0.0, 0.0, 1.0, 0.0, 0.0, -1.0), (1.0, 0.0, 1.0, 1.0, 1.0, 0.0),
                                     (1.0, 1.0, 0.0, 1.0, 0.0, 1.0), (0.0, 1.0, 0.0, 0.0, -1.0, 0.0)):
        lx0 = (u0 - 0.5) * length; lz0 = (v0 - 0.5) * depth
        lx1 = (u1 - 0.5) * length; lz1 = (v1 - 0.5) * depth
        pA = (cx + lx0 * ca - lz0 * sa, cz + lx0 * sa + lz0 * ca)
        pB = (cx + lx1 * ca - lz1 * sa, cz + lx1 * sa + lz1 * ca)
        yA = y_bed(*pA) + 0.035; yB = y_bed(*pB) + 0.035
        yAb = float(fsb.surface_y(pA[0], pA[1], mode="max_ground")) - 0.12
        yBb = float(fsb.surface_y(pB[0], pB[1], mode="max_ground")) - 0.12
        hx, hz = nx * ca - nz * sa, nx * sa + nz * ca
        _quad_out(scene, [(pA[0], yAb, pA[1]), (pB[0], yBb, pB[1]), (pB[0], yB, pB[1]), (pA[0], yA, pA[1])],
                  "K070SoilDark", hint=(hx, -hz, 0.0), uv_m=1.0)
    # flower clumps: colored low-poly domes + leaf cards
    rng = random.Random(int(seed) * 17 + 5)
    clusters = max(3, int(length * 1.45))
    fl_mats = ["K070FlowerRed", "K070FlowerYellow", "K070FlowerPink"]
    for i in range(clusters):
        u = (i + 0.5) / clusters * 0.82 + 0.09
        lx = (u - 0.5) * length + rng.uniform(-0.12, 0.12)
        lz = rng.uniform(-0.26, 0.26) * depth
        px = cx + lx * ca - lz * sa; pz = cz + lx * sa + lz * ca
        if is_asph(scene, px, pz):
            continue
        gy = y_bed(px, pz)
        rx = rng.uniform(0.16, 0.26); rz = rng.uniform(0.14, 0.22); hh = rng.uniform(0.13, 0.22)
        # 6-sided flower cushion (fan + cap)
        segs = 6
        ring = []
        for k in range(segs):
            ang = math.tau * k / segs
            ring.append((px + math.cos(ang) * rx, gy + hh * 0.45, pz + math.sin(ang) * rz))
        apex = (px, gy + hh, pz)
        ctr_b = (px, gy, pz)
        mat_f = fl_mats[(i + seed) % len(fl_mats)]
        for k in range(segs):
            kn = (k + 1) % segs
            rdx = 0.5 * (ring[k][0] + ring[kn][0]) - px
            rdz = 0.5 * (ring[k][2] + ring[kn][2]) - pz
            _tri_out(scene, [apex, ring[k], ring[kn]], mat_f, hint=(rdx, -rdz, 0.35), uv_m=1.0)
            _tri_out(scene, [ctr_b, ring[kn], ring[k]], mat_f, hint=(rdx, -rdz, -0.30), uv_m=1.0)
        # 1-2 upright leaf cards per clump for lush green base
        for ck in range(1 if i % 2 == 0 else 2):
            yawc = rng.uniform(0.0, math.tau)
            ux, uz = math.cos(yawc), math.sin(yawc)
            c_local = scene.to_local(px + rng.uniform(-0.10, 0.10), gy + 0.24, pz + rng.uniform(-0.10, 0.10))
            scene.add_foliage_card(c_local, (ux, -uz, 0.0), (-uz * 0.22, -ux * 0.22, 1.0), 0.30, 0.27,
                                   mat_name="BotanicalLeafMaskDE")
    return True


def add_short_hedge(scene, seg, height=1.10, width=0.78, seed=42, clear_m=1.7, avoid_bld=True):
    """Add short decorative alpha-MASK hedge runs strictly clear of asphalt/buildings."""
    x0, z0 = seg[0]
    x1, z1 = seg[-1]
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.0:
        return 0
    if L > 12.5:
        x1 = x0 + (x1 - x0) * (12.5 / L)
        z1 = z0 + (z1 - z0) * (12.5 / L)
        L = 12.5
    n = max(4, int(math.ceil(L / 0.8)))
    run, runs = [], []
    for i in range(n + 1):
        t = i / float(n)
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        ok = not is_asph(scene, x, z)
        if ok:
            for rr in (clear_m * 0.5, clear_m):
                for k in range(8):
                    a = k * math.pi / 4.0
                    if is_asph(scene, x + rr * math.cos(a), z + rr * math.sin(a)):
                        ok = False
                        break
                if not ok:
                    break
        if ok and avoid_bld and _near_building(scene, x, z, pad=0.4):
            ok = False
        if ok and _too_close_to_sidewalk(scene, x, z, min_d=0.9):
            ok = False
        if ok:
            run.append((x, z))
        else:
            if len(run) >= 3:
                runs.append(run)
            run = []
    if len(run) >= 3:
        runs.append(run)
    made = 0
    for ri, r in enumerate(runs):
        a, b = r[0], r[-1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 2.4:
            continue
        if d > 12.5:
            b = (a[0] + (b[0] - a[0]) * (12.5 / d), a[1] + (b[1] - a[1]) * (12.5 / d))
        add_prop_safe(scene.add_hedge, [a, b], height=height, width=width,
                      style="privet_trimmed", seed=seed + ri)
        made += 1
    return made


def place_hedges(scene, rect, seed_base=300, target=4, extra_segs=None, max_verts=None):
    x0, x1, z0, z1 = rect
    made = 0
    cands = list(extra_segs or [])
    # randomly generate candidate frontage segments until target reached
    rng = random.Random(seed_base)
    for _ in range(120):
        if made >= target:
            break
        cx = rng.uniform(x0 + 8.0, x1 - 8.0)
        cz = rng.uniform(z0 + 8.0, z1 - 8.0)
        ang = rng.uniform(0.0, math.pi)
        ln = rng.uniform(7.0, 11.0)
        p0 = (cx - math.cos(ang) * ln * 0.5, cz - math.sin(ang) * ln * 0.5)
        p1 = (cx + math.cos(ang) * ln * 0.5, cz + math.sin(ang) * ln * 0.5)
        cands.append((p0, p1))
    for i, seg in enumerate(cands):
        if made >= target:
            break
        if made > 0 and max_verts is not None and len(scene.mesh.verts) + 1250 > max_verts:
            break
        made += add_short_hedge(scene, seg, height=1.10 + 0.08 * (i % 3), width=0.80, seed=seed_base + i * 3)
    # Guarantee at least one alpha-MASK hedge exists (required by verify_scene)
    if "BotanicalLeafMaskDE" not in scene.mesh.face_mats:
        for _ in range(400):
            cx = rng.uniform(x0 + 6.0, x1 - 6.0)
            cz = rng.uniform(z0 + 6.0, z1 - 6.0)
            if is_asph(scene, cx, cz) or _near_building(scene, cx, cz, pad=1.6):
                continue
            okline = True
            for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
                px, pz = cx - 1.5 + 3.0 * t, cz
                if is_asph(scene, px, pz):
                    okline = False
                    break
            if okline:
                add_prop_safe(scene.add_hedge, [(cx - 1.5, cz), (cx + 1.5, cz)], height=1.0, width=0.7,
                              style="privet_trimmed", seed=seed_base + 999)
                break
    return made


def add_stvo_sign_clean(scene, pos_xz, yaw=0.0, code="Z205", height=2.2, clear_r=1.2):
    """Grounded German StVO sign with clean pole, plate, back, rim & grounded clamps."""
    if code not in _STVO_ATLAS_UV:
        code = "Z274-30"
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=0.6)
    if spot is None:
        return None
    wx, wz = spot
    fsb = scene.fsb
    gmin = float(min(fsb.hgt_at(wx, wz),
                     *[float(fsb.hgt_at(wx + 0.45 * math.cos(k * math.pi / 4.0), wz + 0.45 * math.sin(k * math.pi / 4.0))) for k in range(8)]))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "K070SteelGrey", segs=8, cap_top=True)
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
    for dz in (-0.14, 0.14):
        zc = plate_cz + dz
        lmin = (min(lx - 0.05, lx - 0.05), min(ly - 0.05, ly - 0.05), zc - 0.02)
        lmax = (max(lx + 0.05, lx + 0.05), max(ly + 0.05, ly + 0.05), zc + 0.02)
        scene.mesh.add_box_world(lmin, lmax, "K070SteelGrey")
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def add_safe_lamp_row(scene, pts, spacing=36.0, style="de_galv_led", height=8.2, side_off=0.0):
    pts = [tuple(map(float, p[:2])) for p in pts]
    if len(pts) < 2:
        return 0
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-3:
        return 0
    n_l = max(1, int(math.floor(total / float(spacing))))
    placed = 0
    for k in range(n_l + 1):
        s_t = k * (total / max(1, n_l))
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                wx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                wz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                spot = _clear_spot(scene, (wx, wz), clear_r=1.45, max_relief=0.75)
                if spot is not None:
                    before = len(scene.lamp_positions)
                    try:
                        scene.add_lamp_row([spot, (spot[0] + 0.05, spot[1])], spacing=1000.0,
                                           style=style, min_dedup_m=11.0, height=height)
                    except Exception as e:
                        print("lamp warn:", e)
                    if len(scene.lamp_positions) > before:
                        placed += 1
                break
    return placed


def place_trees(scene, rect, target=65, seed=70070, inset=8.0, spacing=9.8,
                fixed=(), weights=(("linden", 30), ("oak", 24), ("birch", 20), ("conifer", 26))):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    # building AABBs (pad 2.3)
    bboxes = []
    for box in scene.collision_boxes:
        if box.get("kind") in ("building", "structure"):
            a = box.get("aabb")
            if a:
                bboxes.append((a[0] - 2.3, a[1] + 2.3, a[2] - 2.3, a[3] + 2.3))
    sp_names = [w[0] for w in weights]
    sp_cum = []
    acc = 0
    for w in weights:
        acc += w[1]
        sp_cum.append(acc)

    def pick_species():
        r = rng.uniform(0, acc)
        for nm, c in zip(sp_names, sp_cum):
            if r <= c:
                return nm
        return sp_names[-1]

    def scale_for(sp):
        if sp == "conifer":
            return rng.uniform(0.64, 1.08)
        if sp == "linden":
            return rng.uniform(0.64, 1.02)
        if sp == "birch":
            return rng.uniform(0.72, 1.04)
        return rng.uniform(0.72, 1.06)

    def try_tree(x, z, sp, scv):
        if not (x0 + inset <= x <= x1 - inset and z0 + inset <= z <= z1 - inset):
            return False
        if is_asph(scene, x, z):
            return False
        for k in range(8):
            a = k * math.pi / 4.0
            if is_asph(scene, x + 1.85 * math.cos(a), z + 1.85 * math.sin(a)):
                return False
        for bx0, bx1, bz0, bz1 in bboxes:
            if bx0 <= x <= bx1 and bz0 <= z <= bz1:
                return False
        if _too_close_to_sidewalk(scene, x, z, min_d=1.55):
            return False
        for px, pz in placed:
            if math.hypot(x - px, z - pz) < spacing:
                return False
        placed.append((x, z))
        add_tree_safe(scene, (x, z), species=sp, scale=scv, yaw=rng.uniform(0, 360))
        return True

    for tx, tz, sp, scv in fixed:
        try_tree(tx, tz, sp, scv)
    tries = 0
    max_tries = max(120, target * 9)
    while len(placed) < target and tries < max_tries:
        tries += 1
        x = rng.uniform(x0 + inset, x1 - inset)
        z = rng.uniform(z0 + inset, z1 - inset)
        sp = pick_species()
        try_tree(x, z, sp, scale_for(sp))
    return len(placed)


def add_world_box_safe(scene, x0, y0, z0, x1, y1, z1, mat):
    add_world_box(scene, x0, y0, z0, x1, y1, z1, mat)


def add_standalone_car_safe(scene, pos, yaw=0.0, style="sedan", color=(160, 164, 170)):
    wx, wz = pos
    L = 4.95 if style == "van" else (4.62 if style == "wagon" else 4.46)
    W = 1.94 if style == "van" else (1.80 if style == "wagon" else 1.78)
    r_clear = 2.55
    if is_asph(scene, wx, wz) or _near_building(scene, wx, wz, pad=2.2):
        return False
    for k in range(12):
        a = k * math.pi / 6.0
        for rr in (1.2, 1.9, r_clear):
            if is_asph(scene, wx + rr * math.cos(a), wz + rr * math.sin(a)):
                return False
    ys = [float(scene.fsb.hgt_at(wx, wz))]
    r_foot = 0.5 * L * 0.75
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(float(scene.fsb.hgt_at(wx + r_foot * math.cos(a), wz + r_foot * math.sin(a))))
        ys.append(float(scene.fsb.hgt_at(wx + 1.1 * math.cos(a), wz + 1.1 * math.sin(a))))
    gmin = min(ys)
    if ys[0] - gmin > 0.028:
        return False
    # Cycle 3: lean compact sculpted car (~240 verts vs 1112)
    try:
        add_lean_parked_car(scene, wx, wz, yaw, style=style, color=color)
        return True
    except Exception as e:
        print("car warn:", e)
        return False


def add_bus_stop(scene, pylon_pos, yaw=0.0, shelter_pos=None, shelter_yaw=0.1, bays=1,
                 bench_pos=None, planter_pos=None):
    out = 0
    for pp in (pylon_pos if isinstance(pylon_pos, list) else [pylon_pos]):
        if pp is None:
            continue
        # NVV pylon feet sit flush on local terrain (no artificial float)
        r = add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pp, clear_r=1.25, max_relief=0.6, foot_r=0.4, yaw=yaw)
        if r is not None:
            out += 1
    if shelter_pos is not None:
        # Cycle 3: enriched NVV burgundy/glass shelter with curved roof, timber bench & backlit timetable vitrine.
        # Search nearby clear, flat, collider-free placement and seat base_y on min ground under footprint.
        # NOTE: coll_free checks ONLY building/structure boxes (small props like pylons/signs may legally sit on the
        # pavement edge beside a shelter; the shelter's own 0.35m pad overhang is tolerated next to building walls).
        fsb = scene.fsb
        bays_i = max(1, int(bays))
        L_s = bays_i * 2.25
        D_s = 2.0
        bld_boxes = []
        for bx in scene.collision_boxes:
            if bx.get("kind") in ("building", "structure"):
                a = bx.get("aabb")
                if a:
                    bld_boxes.append(a)

        def _sh_xy(px, pz, su, sv, yaw_deg):
            yr = math.radians(yaw_deg)
            ca, sa = math.cos(yr), math.sin(yr)
            # bus shelter local u extends along local +X; open front local +Y faces world (-sin, -cos)
            x = px + su * ca - sv * sa
            z = pz - su * sa - sv * ca
            return x, z

        def coll_free(px, pz, yaw_deg):
            for su in (-L_s * 0.5, -L_s * 0.25, 0.0, L_s * 0.25, L_s * 0.5):
                for sv in (-D_s * 0.5, 0.0, D_s * 0.5):
                    x, z = _sh_xy(px, pz, su, sv, yaw_deg)
                    for a in bld_boxes:
                        if a[0] - 0.02 <= x <= a[1] + 0.02 and a[2] - 0.02 <= z <= a[3] + 0.02:
                            return False
            return True

        def valid_sh(px, pz, yaw_deg):
            ys_v = []
            for su in (-L_s * 0.5, -L_s * 0.25, 0.0, L_s * 0.25, L_s * 0.5):
                for sv in (-D_s * 0.5 - 0.1, 0.0, D_s * 0.5 + 0.1):
                    x, z = _sh_xy(px, pz, su, sv, yaw_deg)
                    for dx, dz in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)):
                        if is_asph(scene, x + dx, z + dz):
                            return None
                    ys_v.append(float(fsb.surface_y(x, z, mode="max_ground")))
            if max(ys_v) - min(ys_v) > 0.55:
                return None
            if not coll_free(px, pz, yaw_deg):
                return None
            return min(ys_v) - 0.04

        placed_sh = None
        yaw0 = float(shelter_yaw)
        for rad_i in (0.0, 0.6, 1.2, 1.8, 2.5, 3.2, 4.0, 5.0):
            if placed_sh is not None:
                break
            for ang_i in range(1 if rad_i == 0.0 else 12):
                ang = ang_i * math.pi / 6.0
                px = shelter_pos[0] + rad_i * math.cos(ang)
                pz = shelter_pos[1] + rad_i * math.sin(ang)
                for dyaw in (0.0, 15.0, -15.0, 30.0, -30.0, 45.0, -45.0, 90.0, -90.0, 180.0):
                    yw_try = yaw0 + dyaw
                    by = valid_sh(px, pz, yw_try)
                    if by is not None:
                        placed_sh = (px, pz, yw_try, by)
                        break
                if placed_sh is not None:
                    break
        if placed_sh is not None:
            px, pz, yw_s, base_y_s = placed_sh
            ok_s = add_prop_safe(furniture_de.add_baunatal_bus_shelter, scene, (px, pz), float(yw_s),
                                 base_y=base_y_s, bays=bays_i, with_vitrine=True, with_bin=True)
            if ok_s is None:
                add_prop_safe(scene.add_bus_shelter, (px, pz), yw_s, bays=bays_i, style="de_glass_dark")
            out += 1
        else:
            sp = _clear_spot(scene, shelter_pos, clear_r=2.3, max_relief=0.7)
            if sp is not None:
                try:
                    fsb2 = scene.fsb
                    gy_l = [float(fsb2.surface_y(sp[0] + su, sp[1] + sv, mode="max_ground"))
                            for su in (-L_s * 0.5, 0.0, L_s * 0.5) for sv in (-D_s * 0.5, 0.0, D_s * 0.5)]
                    add_prop_safe(furniture_de.add_baunatal_bus_shelter, scene, sp, float(yaw0),
                                  base_y=min(gy_l) - 0.04, bays=bays_i, with_vitrine=True, with_bin=True)
                except Exception:
                    add_prop_safe(scene.add_bus_shelter, sp, yaw0, bays=bays_i, style="de_glass_dark")
                out += 1
    if bench_pos is not None:
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, bench_pos, clear_r=1.6, max_relief=0.4,
                             foot_r=1.0, embed=0.10, yaw=0.4, length=1.8)
    if planter_pos is not None:
        for k, pp in enumerate(planter_pos):
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pp, clear_r=1.5, max_relief=0.32,
                                 foot_r=1.0, embed=0.10, yaw=0.3 * k, radius=0.72, height=0.58,
                                 with_shrub=True, seed=41 + k)
    return out


# ---------------------------------------------------------------------------
# Cycle 3 streetscape furniture: timetable boards, waste bins, bike racks,
# info totems, flush-seated lean parked cars
# ---------------------------------------------------------------------------

def add_timetable_board(scene, wx, wz, yaw=0.0, title="NVV Fahrplan"):
    """Freestanding double-sided NVV timetable display case on two steel posts (grounded)."""
    spot = _clear_spot(scene, (wx, wz), clear_r=1.1, max_relief=0.42)
    if spot is None:
        return False
    wx, wz = spot
    gy = _grounded_base_y(scene, spot, foot_r=0.75, embed=0.12)
    # ensure NVV textured materials are registered/bound
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    a = math.radians(float(yaw))
    ca, sa = math.cos(a), math.sin(a)
    # local +X -> (ca, -sa) world ; local +Y -> (-sa, -ca) world (same as ItemMesh.emit)
    def L2W(lx, ly, lz):
        return (wx + lx * ca - ly * sa, gy + lz, wz - lx * sa - ly * ca)
    # two grounded galvanized posts (thin cylinders, buried 0.22 m)
    for sx in (-0.36, 0.36):
        xw, _, zw = L2W(sx, 0.0, 0.0)
        lx, ly, lz = scene.to_local(xw, gy, zw)
        scene.mesh.add_cylinder_world(lx, ly, lz - 0.22, lz + 2.16, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    # cabinet body (oriented thin box via 6 quads using L2W)
    bw, bd = 0.86, 0.10
    cab_verts = [L2W(-bw * 0.5, -bd * 0.5, 0.0), L2W(bw * 0.5, -bd * 0.5, 0.0), L2W(bw * 0.5, bd * 0.5, 0.0), L2W(-bw * 0.5, bd * 0.5, 0.0)]
    def box_quad_y(y0, y1, mat):
        # 4 sides
        p_b = [(v[0], gy + y0, v[2]) for v in cab_verts]
        p_t = [(v[0], gy + y1, v[2]) for v in cab_verts]
        for i in range(4):
            j = (i + 1) % 4
            cx_ = (p_b[i][0] + p_b[j][0]) * 0.5 - wx
            cz_ = (p_b[i][2] + p_b[j][2]) * 0.5 - wz
            _quad_out(scene, [p_b[i], p_b[j], p_t[j], p_t[i]], mat, hint=(cx_, 0.0, cz_), uv_m=1.2)
        _quad_out(scene, [p_t[0], p_t[1], p_t[2], p_t[3]], mat, hint=(0.0, 1.0, 0.0), uv_m=1.2)
        _quad_out(scene, [p_b[3], p_b[2], p_b[1], p_b[0]], mat, hint=(0.0, -1.0, 0.0), uv_m=1.2)
    box_quad_y(1.10, 2.08, "K070TimetableSteel")
    # small cap / hood above cabinet
    box_quad_y(2.08, 2.15, "K070TimetableSteel")
    # timetable sheet faces front & back (+Y/-Y in local)
    nx_w, nz_w = -sa, -ca
    for sgn in (1.0, -1.0):
        off_y = sgn * 0.056
        p0 = L2W(-0.37, off_y, 1.17)
        p1 = L2W(0.37, off_y, 1.17)
        p2 = L2W(0.37, off_y, 2.01)
        p3 = L2W(-0.37, off_y, 2.01)
        _quad_out(scene, [p0, p1, p2, p3], "FurnDE_NVV_Timetable",
                  hint=(nx_w * sgn, -nz_w * sgn, 0.0),
                  uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    scene.prop_anchors.append({
        "kind": "nvv_timetable_board", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.22,
    })
    try:
        scene.register_collision_box(f"{scene.name}_ttboard_{len(scene.collision_boxes)+1:02d}",
                                     "nvv_timetable_board", wx, wz, 0.92, 0.24, float(yaw), gy, 2.16)
    except Exception:
        pass
    return True


def add_waste_bin(scene, wx, wz, yaw=0.0):
    """German cylindrical street waste bin on dark steel post with red rim (grounded)."""
    spot = _clear_spot(scene, (wx, wz), clear_r=0.65, max_relief=0.38)
    if spot is None:
        return False
    wx, wz = spot
    gy = _grounded_base_y(scene, spot, foot_r=0.45, embed=0.10)
    lx, ly, lz = scene.to_local(wx, gy, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz - 0.14, lz + 0.46, 0.038, "GalvSteelDE", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.44, lz + 1.02, 0.145, "K070BinSteel", segs=10, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, lz + 1.02, lz + 1.07, 0.158, "K070ShopRed", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, lz + 1.07, lz + 1.10, 0.11, "K070BinSteel", segs=10, cap_top=True)
    scene.prop_anchors.append({
        "kind": "waste_bin", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.14,
    })
    try:
        scene.register_collision_box(f"{scene.name}_bin_{len(scene.collision_boxes)+1:02d}",
                                     "waste_bin", wx, wz, 0.32, 0.32, float(yaw), gy, 1.10)
    except Exception:
        pass
    return True


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, hoops=3, pitch=0.78):
    """Galvanized U-hoop bicycle rack (Fahrradstaender) with buried legs & top bar."""
    spot = _clear_spot(scene, (wx, wz), clear_r=1.2, max_relief=0.32)
    if spot is None:
        return False
    wx, wz = spot
    gy = float(scene.fsb.hgt_at(wx, wz))
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)
    total_l = (hoops - 1) * pitch + 0.66
    for k in range(hoops):
        off = (k - (hoops - 1) * 0.5) * pitch
        px = wx + off * ca
        pz = wz - off * sa
        for sgn in (-1.0, 1.0):
            # hoop plane perpendicular to array line along local +Y -> (-sa, -ca)
            qx = px - sgn * 0.30 * sa
            qz = pz - sgn * 0.30 * ca
            lx, ly, lz = scene.to_local(qx, gy, qz)
            scene.mesh.add_cylinder_world(lx, ly, lz - 0.28, lz + 0.80, 0.024, "GalvSteelDE", segs=6, cap_top=True)
        # top bar connecting the 2 legs (4-sided square tube along hoop plane)
        t0 = (px + 0.30 * sa, gy + 0.80, pz + 0.30 * ca)
        t1 = (px - 0.30 * sa, gy + 0.80, pz - 0.30 * ca)
        ctr = (0.5 * (t0[0] + t1[0]), 0.5 * (t0[1] + t1[1]), 0.5 * (t0[2] + t1[2]))
        dirx, dirz = (t1[0] - t0[0]), (t1[2] - t0[2])
        Lbar = math.hypot(dirx, dirz) or 1.0
        ux_b, uz_b = dirx / Lbar, dirz / Lbar
        nx_b, nz_b = -uz_b, ux_b
        pts_ring = [(nx_b * 0.03, 0.03, nz_b * 0.03), (nx_b * 0.03, -0.03, nz_b * 0.03), (-nx_b * 0.03, -0.03, -nz_b * 0.03), (-nx_b * 0.03, 0.03, -nz_b * 0.03)]
        for i in range(4):
            j = (i + 1) % 4
            a0 = (t0[0] + pts_ring[i][0], t0[1] + pts_ring[i][1], t0[2] + pts_ring[i][2])
            a1 = (t0[0] + pts_ring[j][0], t0[1] + pts_ring[j][1], t0[2] + pts_ring[j][2])
            b0 = (t1[0] + pts_ring[i][0], t1[1] + pts_ring[i][1], t1[2] + pts_ring[i][2])
            b1 = (t1[0] + pts_ring[j][0], t1[1] + pts_ring[j][1], t1[2] + pts_ring[j][2])
            cx_ = (a0[0] + a1[0] + b0[0] + b1[0]) * 0.25 - ctr[0]
            cy_ = (a0[1] + a1[1] + b0[1] + b1[1]) * 0.25 - ctr[1]
            cz_ = (a0[2] + a1[2] + b0[2] + b1[2]) * 0.25 - ctr[2]
            _quad_out(scene, [a0, a1, b1, b0], "GalvSteelDE", hint=(cx_, cy_, cz_), uv_m=1.0)
    scene.prop_anchors.append({
        "kind": "bike_rack", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.28,
    })
    try:
        scene.register_collision_box(f"{scene.name}_bikerack_{len(scene.collision_boxes)+1:02d}",
                                     "bike_rack", wx, wz, total_l, 0.66, float(yaw_deg) + 90.0, gy, 0.86)
    except Exception:
        pass
    return True


def add_info_totem(scene, wx, wz, yaw=0.0, text="HALLENBAD SUED", bg=(18, 76, 124)):
    """Stainless-steel pedestrian info / wayfinding totem with double-sided header sign (grounded)."""
    spot = _clear_spot(scene, (wx, wz), clear_r=0.75, max_relief=0.35)
    if spot is None:
        return False
    wx, wz = spot
    gy = _grounded_base_y(scene, spot, foot_r=0.45, embed=0.15)
    lx, ly, lz = scene.to_local(wx, gy, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz - 0.18, lz + 2.35, 0.055, "GalvSteelDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, lz - 0.10, lz + 0.12, 0.095, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
    # sign plate box (oriented)
    key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=tuple(bg), fg_rgb=(246, 248, 250))
    a = math.radians(float(yaw))
    ca, sa = math.cos(a), math.sin(a)
    def L2W(sx, sy, h):
        # sx across plate local +X ; sy along plate normal local +Y
        return (wx + sx * ca - sy * sa, gy + h, wz - sx * sa - sy * ca)
    hw, hh, hd = 0.44, 0.30, 0.035
    yc = 1.86
    for sgn in (1.0, -1.0):
        off = sgn * hd
        p0 = L2W(-hw, off, yc - hh)
        p1 = L2W(hw, off, yc - hh)
        p2 = L2W(hw, off, yc + hh)
        p3 = L2W(-hw, off, yc + hh)
        nx_w, nz_w = -sa * sgn, -ca * sgn
        _quad_out(scene, [p0, p1, p2, p3], key, hint=(nx_w, -nz_w, 0.0), uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    scene.prop_anchors.append({
        "kind": "info_totem", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.18,
    })
    return True


def add_lean_bench(scene, wx, wz, yaw_deg=0.0, length=1.80, depth=0.56):
    """Compact German slatted park bench (~85 verts vs 1344 mapkit): 4 steel tube legs, timber seat
    and tilted backrest, strictly grounded/embedded on clear flat ground."""
    spot = _clear_spot(scene, (wx, wz), clear_r=1.25, max_relief=0.36)
    if spot is None:
        return False
    wx, wz = spot
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)

    def L2W(lx, ly):
        return (wx + lx * ca - ly * sa, wz - lx * sa - ly * ca)

    hw = length * 0.5
    d_front = -depth * 0.45
    d_back = depth * 0.38
    pts_g = [L2W(0.0, 0.0), L2W(-hw * 0.9, d_front), L2W(hw * 0.9, d_front),
             L2W(-hw * 0.9, d_back), L2W(hw * 0.9, d_back)]
    gy = min(float(scene.fsb.hgt_at(x, z)) for x, z in pts_g) - 0.05

    def P3(lx, ly, h):
        x, z = L2W(lx, ly)
        return (x, gy + h, z)

    # 4 galvanized steel legs (front legs to seat, rear legs up to backrest)
    for lx in (-hw + 0.16, hw - 0.16):
        xf, zf = L2W(lx, d_front + 0.02)
        cl = scene.to_local(xf, gy, zf)
        scene.mesh.add_cylinder_world(cl[0], cl[1], cl[2] - 0.14, cl[2] + 0.46, 0.026, "K070SteelGrey", segs=6, cap_top=True)
        xb, zb = L2W(lx, d_back - 0.02)
        cb = scene.to_local(xb, gy, zb)
        scene.mesh.add_cylinder_world(cb[0], cb[1], cb[2] - 0.14, cb[2] + 0.84, 0.026, "K070SteelGrey", segs=6, cap_top=True)
    wood = "K070DarkTimber"
    # seat top
    _quad_out(scene, [P3(-hw, d_front, 0.46), P3(hw, d_front, 0.46), P3(hw, d_back, 0.46), P3(-hw, d_back, 0.46)],
              wood, hint=(0.0, 0.0, 1.0), uv_m=1.0)
    # seat front edge
    _quad_out(scene, [P3(-hw, d_front, 0.41), P3(hw, d_front, 0.41), P3(hw, d_front, 0.46), P3(-hw, d_front, 0.46)],
              wood, hint=(0.0, -1.0, 0.0), uv_m=1.0)
    # seat rear edge
    _quad_out(scene, [P3(-hw, d_back, 0.41), P3(hw, d_back, 0.41), P3(hw, d_back, 0.46), P3(-hw, d_back, 0.46)],
              wood, hint=(0.0, 1.0, 0.0), uv_m=1.0)
    # backrest front face (slightly raked)
    bk_y = d_back + 0.06
    _quad_out(scene, [P3(-hw, bk_y, 0.50), P3(hw, bk_y, 0.50), P3(hw, bk_y + 0.05, 0.86), P3(-hw, bk_y + 0.05, 0.86)],
              wood, hint=(0.0, -1.0, 0.0), uv_m=1.0)
    # backrest top cap
    _quad_out(scene, [P3(-hw, bk_y + 0.02, 0.86), P3(hw, bk_y + 0.02, 0.86), P3(hw, bk_y + 0.07, 0.86), P3(-hw, bk_y + 0.07, 0.86)],
              wood, hint=(0.0, 0.0, 1.0), uv_m=1.0)
    # backrest rear face
    _quad_out(scene, [P3(-hw, bk_y + 0.07, 0.50), P3(hw, bk_y + 0.07, 0.50), P3(hw, bk_y + 0.07, 0.86), P3(-hw, bk_y + 0.07, 0.86)],
              wood, hint=(0.0, 1.0, 0.0), uv_m=1.0)
    scene.prop_anchors.append({
        "kind": "lean_bench", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.14,
    })
    try:
        scene.register_collision_box(f"{scene.name}_bench_{len(scene.collision_boxes)+1:02d}",
                                     "german_park_bench", wx, wz, float(length), 0.62, float(yaw_deg), gy, 0.92)
    except Exception:
        pass
    return True


def add_lean_parked_car(scene, wx, wz, yaw_deg, style="sedan", color=(176, 180, 186),
                        base_y_override=None, register_collider=True):
    """Compact sculpted German car (~240 verts vs 1112 for mapkit car): tapered loft hull,
    dark THA7 greenhouse + painted roof/pillars, bumpers, headlights/taillights, 4 octagonal wheels
    seated flush on the ground or parking bay surface (zero wheel sink)."""
    wx, wz = float(wx), float(wz)
    sl = str(style).lower()
    if sl == "van":
        L, W, belt, roof_z = 4.85, 1.90, 0.96, 1.88
        r_w = 0.34
        stations = [(-2.40, 0.78, 0.34), (-2.18, 0.92, 0.94), (-0.80, 0.96, 1.02), (0.60, 0.96, 1.02), (1.25, 0.94, 0.98), (2.02, 0.88, 0.86), (2.38, 0.78, 0.72)]
        glass_x = 2.0
        wheel_x = (-1.52, 1.52)
    elif sl == "wagon":
        L, W, belt, roof_z = 4.62, 1.82, 0.86, 1.48
        r_w = 0.32
        stations = [(-2.30, 0.72, 0.30), (-2.08, 0.86, 0.84), (-0.70, 0.90, 0.92), (0.55, 0.90, 0.92), (1.32, 0.88, 0.86), (2.00, 0.82, 0.76), (2.28, 0.72, 0.64)]
        glass_x = 1.85
        wheel_x = (-1.42, 1.44)
    else:
        L, W, belt, roof_z = 4.42, 1.78, 0.84, 1.42
        r_w = 0.31
        stations = [(-2.18, 0.70, 0.29), (-2.00, 0.84, 0.82), (-0.95, 0.88, 0.90), (0.45, 0.88, 0.90), (1.15, 0.86, 0.84), (1.80, 0.80, 0.72), (2.16, 0.70, 0.62)]
        glass_x = 1.45
        wheel_x = (-1.35, 1.36)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def gnd_q(x, z):
        if base_y_override is not None:
            return float(base_y_override)
        try:
            return float(scene.ground_y(x, z))
        except Exception:
            return float(scene.fsb.surface_y(x, z, mode="max_ground"))
    yg = gnd_q(wx, wz)
    if base_y_override is None:
        cg = yg
        foot_min = yg
        for lx_g in (-L * 0.38, 0.0, L * 0.38):
            for lz_g in (-W * 0.42, W * 0.42):
                x = wx + lx_g * ca - lz_g * sa
                z = wz + lx_g * sa + lz_g * ca
                foot_min = min(foot_min, gnd_q(x, z))
        # Seat tires flush at the centre ground; clamp to <= 0.028 m below centre ground so mapkit's
        # wheel-sink gate (gy - bottom_y <= 0.04) passes on gently sloping kerbsides.
        yg = max(foot_min, cg - 0.028) + 0.004
    else:
        yg += 0.003

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, yg + y, wz + lx * sa + lz * ca)

    def quad(pts, mat, uv=(0.0, 0.0, 1.0, 1.0), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    paint = scene.mat_bank.register_car_paint((color[0] / 255.0, color[1] / 255.0, color[2] / 255.0))
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)
    # lower body loft rings — stations carry the deck/hood/trunk profile height `ty`;
    # sill sits low (~0.30 m), a mid character line at 60%, deck edge inset to 0.88 half-width.
    rings = []
    for (sx, hw_b, ty) in stations:
        y_sill = min(0.30, max(0.18, ty - 0.10)) if sl != "van" else min(0.34, max(0.22, ty - 0.12))
        y_mid = y_sill + (ty - y_sill) * 0.58
        rings.append({
            "b_l": (sx, y_sill, hw_b * 0.94), "b_r": (sx, y_sill, -hw_b * 0.94),
            "s_l": (sx, y_mid, hw_b), "s_r": (sx, y_mid, -hw_b),
            "t_l": (sx, ty, hw_b * 0.88), "t_r": (sx, ty, -hw_b * 0.88),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mx = 0.5 * (stations[i][0] + stations[i + 1][0])
        for ka, kb in (("b_l", "s_l"), ("s_l", "t_l"), ("t_r", "s_r"), ("s_r", "b_r")):
            quad((r0[ka], r1[ka], r1[kb], r0[kb]), paint, exp_c=(mx, 0.45, 0.0))
        # top deck / hood / trunk quad across the car width (upward normal)
        quad((r0["t_l"], r1["t_l"], r1["t_r"], r0["t_r"]), paint, up=True)
    # end caps (front & rear fascias with dark lower bumper strip)
    for r_end, sx_e, exp_s in ((rings[0], stations[0][0] - 0.22, -1.0), (rings[-1], stations[-1][0] + 0.22, 1.0)):
        ec = (sx_e, 0.45, 0.0)
        for ka, kb in (("b_l", "s_l"), ("s_l", "t_l"), ("t_l", "t_r"), ("t_r", "s_r"), ("s_r", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_e, r_end[kb][1], r_end[kb][2] * 0.86), (sx_e, r_end[ka][1], r_end[ka][2] * 0.86)),
                 paint if not (ka == "b_l" and kb == "s_l") else "plinth_dark_de", exp_c=ec)
    # greenhouse (glass) + roof + pillars
    gx0, gx1 = -glass_x, glass_x
    gb_y = max(belt + 0.03, 0.89 if sl == "sedan" else (belt + 0.02))
    cab_w = W * 0.39
    roof_hw = cab_w * 0.86
    # side glass quads (rear taper + middle + front taper)
    gl_stations = [(gx0, cab_w * 0.80, roof_z - 0.10), (gx0 + 0.42, roof_hw, roof_z), (gx1 - 0.58, roof_hw, roof_z), (gx1, cab_w * 0.78, roof_z - 0.08)]
    for i in range(len(gl_stations) - 1):
        xa, hwa, za = gl_stations[i]
        xb, hwb, zb = gl_stations[i + 1]
        mx = 0.5 * (xa + xb)
        # left side (z>0) and right side (z<0)
        for sgn in (1.0, -1.0):
            quad(((xa, gb_y, sgn * hwa), (xb, gb_y, sgn * hwb), (xb, zb, sgn * (hwb * 0.86)), (xa, za, sgn * (hwa * 0.86))),
                 "THA7WindowAtlasDE", exp_c=(mx, 1.2, sgn * 0.8))
        # roof strip
        quad(((xa, za, hwa * 0.86), (xa, za, -hwa * 0.86), (xb, zb, -hwb * 0.86), (xb, zb, hwb * 0.86)), paint, up=True)
    # windshield & rear glass
    xa, hwa, za = gl_stations[0]
    xb, hwb, zb = gl_stations[1]
    quad(((xa, za, hwa * 0.86), (xa, za, -hwa * 0.86), (xb, zb, -hwb * 0.86), (xb, zb, hwb * 0.86)), "THA7WindowAtlasDE", exp_c=(xa - 1.0, 1.2, 0.0))
    xa, hwa, za = gl_stations[-2]
    xb, hwb, zb = gl_stations[-1]
    quad(((xa, za, hwa * 0.86), (xa, za, -hwa * 0.86), (xb, zb, -hwb * 0.86), (xb, zb, hwb * 0.86)), "THA7WindowAtlasDE", exp_c=(xb + 1.0, 1.2, 0.0))
    # A/B/C pillars
    for xp, hp in ((gl_stations[1][0], roof_hw), (0.5 * (gl_stations[1][0] + gl_stations[2][0]), roof_hw), (gl_stations[2][0], roof_hw)):
        for sgn in (1.0, -1.0):
            quad(((xp - 0.055, gb_y, sgn * hp), (xp + 0.055, gb_y, sgn * hp), (xp + 0.055, roof_z, sgn * hp * 0.86), (xp - 0.055, roof_z, sgn * hp * 0.86)), paint, exp_c=(xp, 1.2, sgn * hp))
    # bumpers + lights
    for sgn_e in (-1.0, 1.0):
        xe = sgn_e * (L * 0.5 - 0.02)
        for ya, yb_ in ((0.28, 0.48),):
            for z0, z1 in ((W * 0.42, -W * 0.42),):
                quad(((xe, ya, z0), (xe, yb_, z0), (xe, yb_, z1), (xe, ya, z1)), "plinth_dark_de", exp_c=(xe + sgn_e, 0.4, 0.0))
        for sgn_s in (-1.0, 1.0):
            zc = sgn_s * W * 0.30
            mat_l = "GalvSteelDE" if sgn_e > 0 else "K070ShopRed"
            y_l0, y_l1 = (0.54, 0.68) if sgn_e > 0 else (0.60, 0.74)
            quad(((xe + sgn_e * 0.03, y_l0, zc + 0.17), (xe + sgn_e * 0.03, y_l1, zc + 0.17), (xe + sgn_e * 0.03, y_l1, zc - 0.17), (xe + sgn_e * 0.03, y_l0, zc - 0.17)), mat_l, exp_c=(xe + sgn_e, 0.6, 0.0))
    # 4 octagonal wheels (Cycle 4: shared ring vertices -> ~160 fewer verts/car, 0 visual loss)
    segs = 8
    mesh = scene.mesh
    for wlx in wheel_x:
        for sgn_s in (-1.0, 1.0):
            z_w = sgn_s * (W * 0.5 - 0.03)
            zw = z_w + sgn_s * 0.06
            ol = [WL(wlx + math.cos(math.tau * k / segs) * r_w, r_w + math.sin(math.tau * k / segs) * r_w, zw) for k in range(segs)]
            il = [WL(wlx + math.cos(math.tau * k / segs) * r_w, r_w + math.sin(math.tau * k / segs) * r_w, z_w - sgn_s * 0.10) for k in range(segs)]
            oi = [mesh.add_vert(*p) for p in ol]
            ii = [mesh.add_vert(*p) for p in il]
            for k in range(segs):
                kn = (k + 1) % segs
                ang_m = math.tau * (k + 0.5) / segs
                exp_loc = (math.cos(ang_m), -math.sin(ang_m), 0.0)
                p0, p1, p2 = mesh.verts[oi[k]], mesh.verts[oi[kn]], mesh.verts[ii[kn]]
                e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
                e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
                nx_ = e1[1] * e2[2] - e1[2] * e2[1]
                ny_ = e1[2] * e2[0] - e1[0] * e2[2]
                nz_ = e1[0] * e2[1] - e1[1] * e2[0]
                if nx_ * exp_loc[0] + ny_ * exp_loc[1] + nz_ * exp_loc[2] >= 0.0:
                    mesh.add_face([oi[k], oi[kn], ii[kn], ii[k]], "CarTireDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
                else:
                    mesh.add_face([oi[k], ii[k], ii[kn], oi[kn]], "CarTireDE", uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)])
            # outer tire face fan (shared outer ring) + hub rim
            ci = mesh.add_vert(*WL(wlx, r_w, zw))
            exp_side = (0.0, -sgn_s, 0.0)
            for k in range(segs):
                kn = (k + 1) % segs
                p0, p1, p2 = mesh.verts[ci], mesh.verts[oi[k]], mesh.verts[oi[kn]]
                e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
                e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
                nx_ = e1[1] * e2[2] - e1[2] * e2[1]
                ny_ = e1[2] * e2[0] - e1[0] * e2[2]
                nz_ = e1[0] * e2[1] - e1[1] * e2[0]
                if nx_ * exp_side[0] + ny_ * exp_side[1] + nz_ * exp_side[2] >= 0.0:
                    mesh.add_face([ci, oi[k], oi[kn]], "CarTireDE", uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
                else:
                    mesh.add_face([ci, oi[kn], oi[k]], "CarTireDE", uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)])
            rim = []
            for k in range(4):
                ang = math.tau * k / 4.0 + math.pi * 0.25
                rim.append((wlx + math.cos(ang) * r_w * 0.52, r_w + math.sin(ang) * r_w * 0.52, zw + sgn_s * 0.012))
            rl = [WL(*pp) for pp in rim]
            if sgn_s < 0:
                mesh.add_face([mesh.add_vert(*p) for p in (rl[0], rl[1], rl[2], rl[3])], "CarRimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            else:
                mesh.add_face([mesh.add_vert(*p) for p in (rl[3], rl[2], rl[1], rl[0])], "CarRimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    scene.prop_anchors.append({
        "kind": f"car_{sl}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3), "anchor_y": round(yg, 3), "bottom_y": round(yg, 3),
        "embed_m": 0.0, "overridden_base": base_y_override is not None,
    })
    if register_collider:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L, W, float(yaw_deg), yg, roof_z,
        )
    return True


# ---------------------------------------------------------------------------
# Physics cleanup & grounding finalization
# ---------------------------------------------------------------------------

def _is_rm_mat(name):
    low = name.lower()
    return name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb_mat(low):
    if any(k in low for k in ("stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk")):
        return False
    return any(k in low for k in ("curb", "kerb", "bordstein", "gutter"))


_FACADE_EXEMPT = (
    "window", "frame", "glass", "sign", "shop", "trim", "roof", "door", "shutter", "timber",
    "gold", "awning", "lead", "chimney", "clock", "sandstone", "lantern", "gate", "iron",
    "cop", "dormer", "gable", "plinth", "sill", "balcony", "railing", "reveal", "timetable",
    "subsign", "nvv", "panel", "louvre", "louver", "blind", "wastebin", "bike", "totem",
)


def finalize_clean_physics(scene):
    """1) WhiteStripeDE -> RM_WhiteStripeDE; 2) prune opaque asphalt-intruding faces; 3) drop floating
    stray components (exempting facade attachments); 4) trim collision boxes grazing GM_ASPHALT."""
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh
    # Cycle 4 material consolidation: remap low-count PBR materials to matched zero-byte architectural
    # solids to reclaim 90-190 KiB texture headroom per GLB (all 7 GLBs <= 2.15 MiB).
    _mat_remap = {
        "WhiteStripeDE": "RM_WhiteStripeDE",
        "granite_de": "K070GraniteGrey",
        "plaster_warm_de": "K070WallWarm",
        "concrete_conc": "K070WallGrey",
        "brick_sand_de": "K070WallWarm",
        "brick_red_de": "K070BrickRed",
    }
    for fi, m in enumerate(mesh.face_mats):
        if m in _mat_remap:
            mesh.face_mats[fi] = _mat_remap[m]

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

    # 3) Drop disconnected floating stray components (skip facade attachments / named tokens)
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
    comp_face_mats = {}
    for fi, f in enumerate(mesh.faces):
        mn = mesh.face_mats[fi]
        r = find(f[0])
        comp_face_mats.setdefault(r, set()).add(mn)
        for vi in f:
            v_mat.setdefault(vi, mn)
    drop_roots = set()
    for r, vids in comp_verts.items():
        if len(vids) < 3:
            continue
        mats = set(v_mat.get(i, "") for i in vids[:24]) | comp_face_mats.get(r, set())
        is_rm_stripe = any((m or "").startswith("RM_") for m in mats)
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
        gap = lo_w[1] - gmin
        if is_rm_stripe:
            if gap > 0.05:
                drop_roots.add(r)
            continue
        if gap <= 0.30:
            continue
        xs = [mesh.verts[i][0] for i in vids]
        ys = [mesh.verts[i][1] for i in vids]
        zs = [mesh.verts[i][2] for i in vids]
        span_xz = max(max(xs) - min(xs), max(ys) - min(ys))
        comp_h = max(zs) - min(zs)
        mstr = " ".join(mats).lower()
        if any(k in mstr for k in _FACADE_EXEMPT):
            continue
        if any(k in mstr for k in ("botanicalleaf", "foliage", "leafmask")):
            if gap <= 2.4 and comp_h <= 2.4 and span_xz <= 3.5:
                continue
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
        for fi, f in enumerate(mesh.faces):
            if v_root.get(f[0]) in drop_roots:
                dropped_c += 1
                continue
            nf.append(f)
            nm.append(mesh.face_mats[fi])
            nu.append(mesh.face_uvs[fi])
            ns.append(mesh.face_smooth[fi])
        mesh.faces, mesh.face_mats, mesh.face_uvs, mesh.face_smooth = nf, nm, nu, ns
        print(f"  [physics] {scene.name}: dropped {dropped_c} faces from {len(drop_roots)} floating components")

    # 4) Trim collision boxes grazing asphalt
    trimmed = 0
    for box in scene.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        for scale in (1.0, 0.90, 0.80, 0.70, 0.60, 0.50, 0.40):
            rad = math.radians(float(box["yawDeg"]))
            ca, sa = math.cos(rad), math.sin(rad)
            L_s, W_s = L * scale, W * scale
            hit = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * L_s * ca - sv * W_s * sa
                    wz = cz + su * L_s * sa + sv * W_s * ca
                    if is_asph(scene, wx, wz):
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
# HERO shell: Klosterkirche wrapper for N2
# ---------------------------------------------------------------------------

def add_klosterkirche_block(scene, ch_rec):
    bh = add_klosterkirche(scene, ch_rec)
    add_churchyard(scene)
    # Churchyard benches + planters (grounded)
    add_lean_bench(scene, 2190.2, -3073.0, yaw_deg=0.2, length=1.8)
    add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (2217.8, -3071.9), clear_r=1.4, max_relief=0.32,
                         foot_r=1.0, embed=0.10, yaw=0.0, radius=0.68, height=0.56, with_shrub=True, seed=17)
    return bh


def is_shed_pre(lb):
    bt = (lb.rec.get("building_type") or "").lower()
    return ("garage" in bt or "shed" in bt) and lb.area < 70.0


def emit_zebra_at(scene, mx, mz, tx, tz, mat="RM_ZebraWhiteDE"):
    """German zebra crossing (Fussgaengerueberweg): 0.50 m white bars parallel to traffic,
    conforming road-surface decal quads sampled vertex-exact to live FSB GM_ASPHALT at +0.018 m."""
    L = math.hypot(tx, tz)
    if L < 1e-3:
        return 0
    tx /= L
    tz /= L
    nx, nz = -tz, tx
    spans = []
    cur = None
    for k in range(-120, 121):
        s = k * 0.1
        px = mx + nx * s
        pz = mz + nz * s
        a = fsb_has_asph(scene, px, pz)
        if a and cur is None:
            cur = [s, s]
        elif a and cur is not None:
            cur[1] = s
        elif (not a) and cur is not None:
            spans.append(tuple(cur))
            cur = None
    if cur is not None:
        spans.append(tuple(cur))
    span = None
    for a, b in spans:
        if a <= 0.05 <= b:
            span = (a, b)
            break
    if span is None:
        return 0
    a, b = span
    w = b - a
    if w < 2.8 or w > 10.8:
        return 0
    usable = w - 2.0 * 0.42
    if usable < 1.2:
        return 0
    nb = max(2, int(usable / 0.95))
    pitch = usable / float(nb)
    bar_half_n = 0.25
    bar_half_t = 1.80
    count = 0

    def road_y(x, z):
        try:
            return float(scene.fsb.surface_y(x, z, mode="road"))
        except Exception:
            return float(scene.fsb.hgt_at(x, z))

    for i in range(nb):
        uc = a + 0.42 + pitch * (i + 0.5)
        if uc - bar_half_n < a + 0.06 or uc + bar_half_n > b - 0.06:
            continue
        half_t = bar_half_t
        ok = True
        for du, dv in ((-bar_half_n, -half_t), (bar_half_n, -half_t),
                       (bar_half_n, half_t), (-bar_half_n, half_t),
                       (-bar_half_n, 0.0), (bar_half_n, 0.0)):
            px = mx + nx * (uc + du) + tx * dv
            pz = mz + nz * (uc + du) + tz * dv
            if not fsb_has_asph(scene, px, pz):
                ok = False
                break
        if not ok:
            half_t = 1.25
            ok = True
            for du, dv in ((-bar_half_n, -half_t), (bar_half_n, -half_t),
                           (bar_half_n, half_t), (-bar_half_n, half_t),
                           (-bar_half_n, 0.0), (bar_half_n, 0.0)):
                px = mx + nx * (uc + du) + tx * dv
                pz = mz + nz * (uc + du) + tz * dv
                if not fsb_has_asph(scene, px, pz):
                    ok = False
                    break
            if not ok:
                continue
        # subdivide each bar into 2 longitudinal strips conforming to road crown/slope
        for t0, t1 in ((-half_t, 0.0), (0.0, half_t)):
            corners = []
            for du, dv in ((-bar_half_n, t0), (bar_half_n, t0), (bar_half_n, t1), (-bar_half_n, t1)):
                px = mx + nx * (uc + du) + tx * dv
                pz = mz + nz * (uc + du) + tz * dv
                corners.append((px, road_y(px, pz) + 0.018, pz))
            _quad_out(scene, corners, mat, hint=(0.0, 1.0, 0.0), uv_m=2.0)
        count += 1
    # Cycle 4: dropped-kerb ramps + yellow tactile paving pads on both zebra approaches
    n_ramps = 0
    for sgn in (-1.0, 1.0):
        if emit_zebra_curb_ramp(scene, mx, mz, tx, tz, nx, nz, a, b, road_y, sgn):
            n_ramps += 1
    if n_ramps:
        print(f"    zebra ramps +{n_ramps} at ({mx:.1f},{mz:.1f})")
    return count


def emit_zebra_curb_ramp(scene, mx, mz, tx, tz, nx, nz, a, b, road_y, sgn, half_t=1.55):
    """Cycle 4: dropped-kerb concrete ramp apron (K070SlabRampDE) from the GM_ASPHALT edge up to
    sidewalk level + flush yellow tactile paving pad (K070TactileYellow); terrain-conforming with
    buried skirts, strictly off GM_ASPHALT (zero road_hits, zero levitation)."""
    mid = 0.5 * (a + b)
    nv = 3
    dvs = [-half_t + 2.0 * half_t * (k / float(nv)) for k in range(nv + 1)]
    edges = []
    for dv in dvs:
        s = mid
        ok_e = False
        for _ in range(180):
            px = mx + nx * s + tx * dv
            pz = mz + nz * s + tz * dv
            if not fsb_has_asph(scene, px, pz):
                ok_e = True
                break
            s += sgn * 0.04
        if not ok_e:
            return False
        # last on-asphalt lateral position
        s_on = s - sgn * 0.04
        edges.append(s_on)
    ds = [0.07, 0.19, 0.40, 0.95]
    grid = []
    for i, (dv, s_on) in enumerate(zip(dvs, edges)):
        ex = mx + nx * s_on + tx * dv
        ez = mz + nz * s_on + tz * dv
        ry = road_y(ex, ez)
        ox = mx + nx * (s_on + sgn * ds[-1]) + tx * dv
        oz = mz + nz * (s_on + sgn * ds[-1]) + tz * dv
        gy_out = float(scene.fsb.surface_y(ox, oz, mode="max_ground")) + 0.048
        y_in = ry + 0.030
        row = []
        for di, d in enumerate(ds):
            px = mx + nx * (s_on + sgn * d) + tx * dv
            pz = mz + nz * (s_on + sgn * d) + tz * dv
            d_use = d
            if fsb_has_asph(scene, px, pz):
                for dd in (0.05, 0.10, 0.16, 0.22):
                    px2 = mx + nx * (s_on + sgn * (d + dd)) + tx * dv
                    pz2 = mz + nz * (s_on + sgn * (d + dd)) + tz * dv
                    if not fsb_has_asph(scene, px2, pz2):
                        px, pz, d_use = px2, pz2, d + dd
                        break
            if fsb_has_asph(scene, px, pz):
                return False
            f = (d_use - ds[0]) / (ds[-1] - ds[0])
            y_lin = y_in + (gy_out - y_in) * f
            gmax = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
            y = max(y_lin, gmax + 0.046 if di >= 2 else gmax + 0.030)
            row.append((px, y, pz, d_use))
        grid.append(row)
    # top surface strips
    for i in range(nv):
        for j in range(len(ds) - 1):
            p00 = grid[i][j]; p10 = grid[i + 1][j]; p11 = grid[i + 1][j + 1]; p01 = grid[i][j + 1]
            _quad_out(scene, [(p00[0], p00[1], p00[2]), (p10[0], p10[1], p10[2]),
                              (p11[0], p11[1], p11[2]), (p01[0], p01[1], p01[2])],
                      "K070SlabRampDE", hint=(0.0, 0.0, 1.0), uv_m=1.2)
    # buried side & outer skirts to guarantee grounding
    def skirt_quad(pa, pb):
        ya_b = float(scene.fsb.surface_y(pa[0], pa[2], mode="max_ground")) - 0.20
        yb_b = float(scene.fsb.surface_y(pb[0], pb[2], mode="max_ground")) - 0.20
        _quad_out(scene, [(pa[0], ya_b, pa[2]), (pb[0], yb_b, pb[2]), (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                  "K070SlabRampDE", hint=(-sgn * nx * 0.0 + tx * 0.0, -0.5, -sgn * 0.0 + 0.0), uv_m=1.2)
    # front outer face (at d=0.95, facing outward away from road)
    for i in range(nv):
        pa = grid[i][-1]; pb = grid[i + 1][-1]
        ya_b = float(scene.fsb.surface_y(pa[0], pa[2], mode="max_ground")) - 0.20
        yb_b = float(scene.fsb.surface_y(pb[0], pb[2], mode="max_ground")) - 0.20
        _quad_out(scene, [(pa[0], ya_b, pa[2]), (pb[0], yb_b, pb[2]), (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                  "K070SlabRampDE", hint=(sgn * nx, -sgn * nz, 0.0), uv_m=1.2)
    # lateral side faces (i=0 and i=nv)
    for i, hsgn in ((0, -1.0), (nv, 1.0)):
        for j in range(len(ds) - 1):
            pa = grid[i][j]; pb = grid[i][j + 1]
            ya_b = float(scene.fsb.surface_y(pa[0], pa[2], mode="max_ground")) - 0.20
            yb_b = float(scene.fsb.surface_y(pb[0], pb[2], mode="max_ground")) - 0.20
            _quad_out(scene, [(pa[0], ya_b, pa[2]), (pb[0], yb_b, pb[2]), (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                      "K070SlabRampDE", hint=(hsgn * tx, -hsgn * tz, 0.0), uv_m=1.2)
    # yellow tactile paving pad (Blindenleitstreifen) flush at outer ramp landing d=0.54..0.90
    half_pad_t = 1.05
    d_pad0, d_pad1 = 0.54, 0.90
    pt_grid = []
    for k in range(3):
        dv = -half_pad_t + 2.0 * half_pad_t * (k / 2.0)
        # find nearest edge corresponding lateral dv (linear interp of edges at same dv)
        # compute edge directly
        s = mid
        for _ in range(180):
            px = mx + nx * s + tx * dv
            pz = mz + nz * s + tz * dv
            if not fsb_has_asph(scene, px, pz):
                break
            s += sgn * 0.04
        s_on = s - sgn * 0.04
        pr = []
        for d in (d_pad0, d_pad1):
            px = mx + nx * (s_on + sgn * d) + tx * dv
            pz = mz + nz * (s_on + sgn * d) + tz * dv
            if fsb_has_asph(scene, px, pz):
                return True
            g = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
            pr.append((px, g + 0.062, pz, g))
        pt_grid.append(pr)
    for k in range(2):
        a0, a1 = pt_grid[k]; b0, b1 = pt_grid[k + 1]
        _quad_out(scene, [(a0[0], a0[1], a0[2]), (b0[0], b0[1], b0[2]), (b1[0], b1[1], b1[2]), (a1[0], a1[1], a1[2])],
                  "K070TactileYellow", hint=(0.0, 0.0, 1.0), uv_m=0.5)
        # buried thin edge skirts around pad so it is grounded
        for pa, pb, hint in ((a0, a1, (-tx, tz)), (b0, b1, (tx, -tz))):
            _quad_out(scene, [(pa[0], pa[3] - 0.10, pa[2]), (pb[0], pb[3] - 0.10, pb[2]),
                              (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                      "K070TactileYellow", hint=(hint[0], hint[1], 0.0), uv_m=0.5)
        for pa, pb, hint in ((a0, b0, (-sgn * nx, sgn * nz)), (a1, b1, (sgn * nx, -sgn * nz))):
            _quad_out(scene, [(pa[0], pa[3] - 0.10, pa[2]), (pb[0], pb[3] - 0.10, pb[2]),
                              (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                      "K070TactileYellow", hint=(hint[0], hint[1], 0.0), uv_m=0.5)
    return True


def fsb_has_asph(scene, px, pz):
    try:
        return bool(scene.fsb.has_asphalt(px, pz))
    except Exception:
        return is_asph(scene, px, pz)


# ---------------------------------------------------------------------------
# Block builder
# ---------------------------------------------------------------------------

def ok_cand(b, min_area=22.0):
    bt = (b.get("building_type") or "").lower()
    if bt in ("garage", "garages", "hut", "carport", "shed") and not b.get("name") and float(b.get("area_m2") or 0) < 90.0:
        return False
    return float(b.get("area_m2") or 0) >= min_area


def keep_key_cand(b):
    named = 1 if (b.get("name") or b.get("shop_name")) else 0
    shop = 1 if b.get("id") in SHOP_INFO else 0
    lod2 = 1 if str(b.get("id", "")).startswith("Building_DE") else 0
    return (shop, named, lod2, float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0))


def dedupe_candidates(cands):
    """Collapse duplicate GT rows sharing identical footprint vertices to the single best representative."""
    best = {}
    order = []
    for b in cands:
        poly = b.get("polygon_world") or b.get("hull_world") or []
        if poly:
            sig = tuple(sorted((round(float(p[0]), 1), round(float(p[1]), 1)) for p in poly))
        else:
            sig = (round(float(b.get("cx") or 0.0), 1), round(float(b.get("cz") or 0.0), 1))
        if sig not in best:
            best[sig] = b
            order.append(sig)
        elif keep_key_cand(b) > keep_key_cand(best[sig]):
            best[sig] = b
    out = [best[s] for s in order]
    out.sort(key=prio_key)
    n_drop = len(cands) - len(out)
    return out, n_drop


def prio_key(b):
    nm = 1 if (b.get("name") or b.get("shop_name") or b.get("id") in SHOP_INFO) else 0
    lod2 = 1 if str(b.get("id", "")).startswith("Building_DE") else 0
    return (0 if nm else 1, -lod2, -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0)))


def build_scene_for_block(sb, gt, cands, church_rec):
    _ASPH_CACHE.clear()
    _SIDEWALK_PTS.clear()
    _SW_GRID.clear()
    _BLD_GRID.clear()
    k = sb["key"]
    x0, x1, z0, z1 = sb["rect"]
    rect = (x0, x1, z0, z1)
    anc_x = round((x0 + x1) * 0.5, 2)
    anc_z = round((z0 + z1) * 0.5, 2)
    diag = math.hypot(x1 - x0, z1 - z0)
    radius = round(diag * 0.62 + 80.0, 1)
    scene = MapScene(name=sb["id"], tiles=gt["sector"]["tiles"], anchor_xz=(anc_x, anc_z), radius=radius)
    register_mats(scene)
    vert_cap = sb.get("vert_cap", 32000)
    prop_reserve = sb.get("prop_reserve", 8500)
    lbs = []
    special = {}

    # 1) Hallenbad Sued hero shell (+ blue glass / skylights / canopy) for EN
    n_extra_blds = 0
    if k == "EN":
        hb_rec = next((b for b in cands if b.get("id") == "way/102200013"), None)
        if hb_rec is not None:
            add_hallenbad_sued(scene, hb_rec)
            special["hallenbad"] = True
            n_extra_blds += 1
    # 2) Klosterkirche hero + churchyard for N2
    if k == "N2" and church_rec is not None:
        add_klosterkirche_block(scene, church_rec)
        special["church"] = True

    # 3) Build all candidate shells (lean builder)
    idx = 0
    for b in cands:
        bid = b.get("id")
        if k == "EN" and bid == "way/102200013":
            continue
        if church_rec is not None and bid == church_rec.get("id"):
            continue
        lb = build_shell(scene, b, idx, sb["id"], clip_rect=rect)
        idx += 1
        if lb is None:
            continue
        lbs.append(lb)
        if b.get("_seam_clone"):
            continue
        nm = (b.get("name") or "").lower()
        if "feuerwehr" in nm and bid == "way/368537526":
            upgrade_feuerwehr(scene, lb)
        elif "schwaelmer" in nm:
            upgrade_schwaelmer(scene, lb)
        elif "pfadfinder" in nm:
            upgrade_pfadfinder(scene, lb)
    rebuild_bld_grid(scene)
    n_blds = len(lbs) + n_extra_blds

    # 4) Pass 2: shopfronts, wall signs, windows, doors (budgeted)
    sign_only_ids = {
        "way/661274623": ("HEILPRAXIS", (44, 86, 74), (248, 246, 238)),
        "Building_DEHE06180000uYFW": ("TSV 1891 KASSEL", (24, 62, 122), (248, 246, 236)),
        "Building_DEHE06180000Xffn": ("TENNISVEREIN", (32, 92, 54), (246, 244, 232)),
        "way/122059115": ("EV. GEMEINDEHAUS", (72, 56, 40), (246, 240, 228)),
    }
    order = sorted(range(len(lbs)), key=lambda i: (0 if lbs[i].tier >= 2 else 1, -lbs[i].area))
    # Pre-assign shop faces & emit shopfronts/signs for tier-2 buildings (small vert cost)
    shop_used = {}
    for lb in lbs:
        if lb.rec.get("_seam_clone"):
            # seam continuation piece: skip duplicate shop signs/shopfronts/hero upgrades
            continue
        bid = str(lb.rec.get("id") or "")
        if bid in SHOP_INFO:
            used = shop_used.setdefault(id(lb), set())
            for spec in SHOP_INFO[bid]:
                fi = pick_shop_face(lb, used, spec["target"], min_len=4.8)
                if fi is None:
                    fi = pick_face_towards(lb, spec["target"][0], spec["target"][1], min_len=4.5)
                if fi is None:
                    continue
                used.add(fi)
                lb.shop_faces.add(fi)
                if add_shop_facade(scene, lb, fi, spec, awn_mat=spec.get("awn")):
                    lb.shop_face = fi if lb.shop_face is None else lb.shop_face
        if bid in sign_only_ids:
            txt, bg, fg = sign_only_ids[bid]
            fi = pick_face_to_street(scene, lb, min_len=5.5)
            if fi is not None:
                add_wall_sign(scene, lb, fi, txt, bg, fg, w=3.0, h=0.64, yc=lb.gmin + min(lb.y_eave - lb.gmin - 0.5, 3.4))
                lb.shop_faces.add(fi) if lb.area < 80 else None
        if "feuerwehr" in (lb.rec.get("name") or "").lower():
            pass  # sign already placed by upgrade_feuerwehr

    # Reserve minimum 1 main-face window per building (8 verts)
    pass2_cap = sb.get("pass2_cap", vert_cap - prop_reserve)
    print(f"[{sb['id']}] shells={n_blds} verts_after_shells_bespoke={len(scene.mesh.verts)} pass2_cap={pass2_cap}")
    detail_feature_log = {"reveal_blds": 0, "reveal_wins": 0, "balconies": 0, "dormers": 0}
    for oi, bi in enumerate(order):
        lb = lbs[bi]
        reserve = 8 * (n_blds - oi - 1) + 180
        cap = pass2_cap - reserve
        # choose window config
        g = lb.gmin
        y_top = lb.y_eave - (0.30 if lb.roof_style == "flat" else 0.32)
        floor_h = max(2.55, min(3.2, (y_top - (g + 0.42)) / 2.0)) if lb.h_total >= 6.4 else 3.0
        nfl = max(1, min(4, int(round((y_top - (g + 0.42)) / floor_h))))
        is_flat_roof = lb.roof_style == "flat"
        frame_mat = FRAME_MATS[bi % len(FRAME_MATS)]
        is_apart = (lb.rec.get("building_type") or "").lower() == "apartments"
        # Cycle 3 architectural richness policy:
        #  - tier-2 and apartments: recessed reveals, stone sills, portals, balconies/dormers
        #  - tall / representative gabled houses: recessed reveals on main face + dormers where budget allows
        use_reveal_class = (lb.tier >= 2 or is_apart or (lb.roof_style == "gable" and lb.area >= 78.0 and lb.h_total >= 7.4))
        _bt_l = (lb.rec.get("building_type") or "").lower()
        want_balcony = (not is_shed_pre(lb)) and (is_apart or (lb.tier >= 2 and lb.roof_style == "gable" and lb.h_total >= 8.4 and lb.area >= 145.0 and (bi % 2 == 0 or _bt_l in ("residential", "house"))))
        want_dormer = (not is_shed_pre(lb)) and lb.roof_style == "gable" and lb.obb is not None and lb.area >= 82.0 and (lb.y_ridge - lb.y_eave) >= 1.75 and (bi % 2 == 0 or lb.tier >= 2)
        # skip windows for tiny sheds/garages except 1 small on main face
        is_shed = is_shed_pre(lb)
        did_reveal_bld = False
        balcony_us = []
        # --- Balconies on main face (projecting stacked decks) ---
        if want_balcony and lb.faces[lb.main_edge]["L"] >= 5.0 and nfl >= 2:
            fr_m = lb.faces[lb.main_edge]
            Lm = fr_m["L"]
            if Lm >= 9.5 and lb.area >= 175.0 and (is_apart or _bt_l == "apartments"):
                balcony_us = [Lm * 0.28, Lm * 0.72]
            elif Lm >= 8.5 and lb.area >= 190.0:
                balcony_us = [Lm * 0.32]
            else:
                balcony_us = [Lm * 0.5]
            y_base_b = g + (0.62 if lb.tier >= 2 else 0.42)
            fh_b = max(2.3, (y_top - y_base_b) / float(max(1, nfl)))
            for uc_b in list(balcony_us):
                for fl_b in range(1, nfl):
                    if len(scene.mesh.verts) + 150 > cap and detail_feature_log["balconies"] > 0:
                        break
                    y_sl = y_base_b + fl_b * fh_b - 0.10
                    bw_b = 2.50 if len(balcony_us) == 1 else 2.15
                    emit_balcony_solid(scene, fr_m, uc_b, y_sl, width=bw_b, depth=0.92)
                    detail_feature_log["balconies"] += 1
        # --- Pitched-roof dormers on main slope (Dachgauben) ---
        if want_dormer:
            fr_m = lb.faces[lb.main_edge]
            Lm = fr_m["L"]
            if Lm >= 6.2:
                d_us = [Lm * 0.30, Lm * 0.70] if (Lm >= 11.5 and detail_feature_log["dormers"] < 2) else [Lm * 0.5]
                for di_k, du in enumerate(d_us):
                    if len(scene.mesh.verts) + 110 > cap and detail_feature_log["dormers"] > 0:
                        break
                    dw_d = 1.18 + 0.13 * ((bi + di_k * 2) % 4)
                    dd_d = 1.42 + 0.08 * ((bi + di_k) % 3)
                    emit_gable_dormer(scene, lb, fr_m, du, dw=dw_d, dd=dd_d)
                    detail_feature_log["dormers"] += 1
        if lb.tier >= 2:
            max_bays_main, max_bays_other = 4, 3
        else:
            max_bays_main, max_bays_other = 2, (2 if lb.area >= 115 else 1)
        emitted = 0
        faces_order = [lb.main_edge] + [i for i in range(lb.n_edges) if i != lb.main_edge]
        if is_shed:
            faces_order = [lb.main_edge]
        for fi in faces_order:
            fr = lb.faces[fi]
            L = fr["L"]
            if L < 3.0:
                continue
            is_main = (fi == lb.main_edge)
            mb = max_bays_main if is_main else max_bays_other
            if is_shed:
                mb = 1
            bays = max(1, min(mb, int(round(max(1.0, L - 1.5) / (3.1 if lb.tier >= 2 else 4.2)))))
            if lb.tier < 2 and not is_main and lb.area < 60:
                bays = 1
            # elevation bands
            y_base = g + (0.62 if lb.tier >= 2 else 0.42)
            span_y = y_top - y_base
            fh = span_y / float(max(1, nfl))
            margin = min(0.85, L * 0.11)
            span_u = max(0.4, L - 2.0 * margin)
            bw = span_u / float(bays)
            ww = min(1.32 if lb.tier >= 2 else 1.22, bw * 0.52)
            wh = min(1.42 if lb.tier >= 2 else 1.30, fh * (0.52 if not is_shed else 0.40))
            if ww < 0.45 or wh < 0.42:
                continue
            rich_win = (lb.tier >= 2)
            skip_ground = (fi in lb.shop_faces)
            face_reveal = use_reveal_class and (not is_shed) and (is_main or lb.tier >= 2 or is_apart) and (ww >= 0.62 and wh >= 0.70)
            # emit windows floor by floor
            for fl in range(nfl):
                if skip_ground and fl == 0:
                    continue
                if is_flat_roof and fl == nfl - 1 and lb.h_total < 4.2:
                    pass
                cy = y_base + fl * fh + fh * 0.52
                y0 = max(y_base + 0.12, cy - wh * 0.5)
                y1 = min(y_top - 0.08, cy + wh * 0.5)
                if y1 - y0 < 0.42:
                    continue
                for b_i in range(bays):
                    uc = margin + (b_i + 0.5) * bw
                    # behind balcony decks: tall glazed balcony door instead of standard window
                    if balcony_us and is_main and fl >= 1 and any(abs(uc - ub) < 1.35 for ub in balcony_us):
                        if len(scene.mesh.verts) + 16 + reserve <= cap:
                            _emit_face_quad(scene, fr, uc - 0.52, uc + 0.52, y0 - 0.12, min(y1 + 0.24, y_top - 0.06), 0.040, frame_mat)
                            _emit_face_quad(scene, fr, uc - 0.44, uc + 0.44, y0 - 0.04, min(y1 + 0.16, y_top - 0.12), 0.052,
                                            "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.44, 0.94))
                            emitted += 1
                        continue
                    use_rv = face_reveal and (len(scene.mesh.verts) + (40 if (is_main or fl == 0 or lb.tier >= 2) else 8) + reserve <= cap)
                    cost_each = 40 if use_rv else (12 if rich_win else 8)
                    if emitted > 0 and len(scene.mesh.verts) + cost_each + reserve > cap:
                        if use_rv and len(scene.mesh.verts) + 8 + reserve <= cap:
                            use_rv = False
                            cost_each = 8
                        else:
                            continue
                    # door slot on main/second face ground floor of tier 2 / some tier1: replace center bay
                    if fl == 0 and b_i == (bays // 2) and (lb.tier >= 2 or bi % 2 == 0) and not is_shed and L >= 4.6:
                        if fi == (lb.second_edge if lb.tier >= 2 else lb.main_edge) or (fi == lb.main_edge and bays % 2 == 1):
                            if len(scene.mesh.verts) + 8 + reserve > cap and emitted > 0:
                                pass
                            else:
                                use_portal = (lb.tier >= 2 and len(scene.mesh.verts) + 56 + reserve <= cap)
                                emit_lean_door(scene, fr, uc, g + 0.14, w=min(1.04, ww * 0.86), h=min(2.08, fh * 0.74),
                                               frame_mat=frame_mat, door_mat="K070DoorTimber", portal=use_portal)
                                emitted += 1
                                continue
                    emit_lean_window(scene, fr, uc, y0, ww, y1 - y0, frame_mat, rich=(rich_win and not use_rv), reveal=use_rv)
                    if use_rv:
                        detail_feature_log["reveal_wins"] += 1
                        did_reveal_bld = True
                    emitted += 1
        if did_reveal_bld:
            detail_feature_log["reveal_blds"] += 1
        if emitted == 0:
            # guarantee at least one window on main face
            fr = lb.faces[lb.main_edge]
            L = fr["L"]
            emit_lean_window(scene, fr, L * 0.5, g + 1.15, 1.0, 1.15, frame_mat, rich=False)
            lb.has_windows = True
        else:
            lb.has_windows = True
    print(f"[{sb['id']}] after_windows verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} details={detail_feature_log}")

    # 5) Streetscape: sidewalks + curbs
    n_sw = make_sidewalks_and_curbs(scene, gt, rect, max_runs=sb.get("sw_runs", 12), name_prio=sb.get("sw_prio", ()))
    # Cycle 3: short terrain-following connector sidewalks bridging junction gaps
    n_conn = 0
    if sb.get("connectors"):
        n_conn = make_connector_sidewalks(scene, gt, rect, max_conn=sb.get("connectors", 0),
                                          vert_budget=vert_cap - 2400, name_prio=sb.get("sw_prio", ()))
    n_sw += n_conn
    print(f"[{sb['id']}] sidewalks/curbs={n_sw} (connectors={n_conn}) verts={len(scene.mesh.verts)}")

    # 6) Streetscape props (essential transit + lighting first, then furniture, then parking & hedges)
    vert_budget = vert_cap - 500
    def can_add(cost):
        return len(scene.mesh.verts) + cost <= vert_budget

    # --- Crosswalks (German RM_ZebraWhiteDE bars flush +0.012..+0.018 m on live GM_ASPHALT)
    n_zeb = 0
    for cw in sb.get("crosswalks", []):
        # accept both old ((mx,mz),(tx,tz)) and new ((mx,mz,tx,tz),width) specs
        if len(cw) == 2 and isinstance(cw[0], (tuple, list)):
            (mx, mz), (tx, tz) = cw[0], cw[1]
            n_zeb += emit_zebra_at(scene, mx, mz, tx, tz)
        elif len(cw) >= 4:
            n_zeb += emit_zebra_at(scene, cw[0], cw[1], cw[2], cw[3])
        else:
            add_prop_safe(scene.add_crosswalk, cw[0], cw[1], width=cw[2] if len(cw) > 2 else 3.0, style="zebra")
            n_zeb += 1
    print(f"[{sb['id']}] zebra_bars={n_zeb}")

    # --- Bus stops (NVV pylons + glass shelters + stop furniture)
    n_nvv_shelters = 0
    for bs in sb.get("bus_stops", []):
        pys = bs.get("py") or []
        need = 950 * len(pys) + (3200 if bs.get("shelter") else 0) + (700 if bs.get("bench") else 0) + 300 * len(bs.get("planters") or [])
        if can_add(need):
            n_nvv_shelters += add_bus_stop(scene, pys, yaw=bs.get("yaw", 0.0),
                                           shelter_pos=bs.get("shelter"), shelter_yaw=bs.get("sh_yaw", 0.1),
                                           bays=bs.get("bays", 1), bench_pos=bs.get("bench"), planter_pos=bs.get("planters"))
        else:
            # degrade gracefully: pylons first, then shelter if it still fits
            for pp in pys:
                if can_add(950):
                    add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pp, clear_r=1.25, max_relief=0.6, foot_r=0.4, yaw=bs.get("yaw", 0.0))
            if bs.get("shelter") and can_add(2800):
                n_nvv_shelters += add_bus_stop(scene, None, shelter_pos=bs.get("shelter"), shelter_yaw=bs.get("sh_yaw", 0.1), bays=bs.get("bays", 1))
    print(f"[{sb['id']}] shelters_nvv={n_nvv_shelters}")

    # --- Cycle 3 transit accessories: NVV timetable boards, benches, waste bins
    n_ttboards = 0
    for tb in sb.get("timetable_boards", []):
        if not can_add(210):
            break
        if add_timetable_board(scene, tb[0], tb[1], yaw=tb[2] if len(tb) > 2 else 0.0):
            n_ttboards += 1
    n_bins = 0
    for bb in sb.get("waste_bins", []):
        if not can_add(380):
            break
        if add_waste_bin(scene, bb[0], bb[1], yaw=bb[2] if len(bb) > 2 else 0.0):
            n_bins += 1
    print(f"[{sb['id']}] timetable_boards={n_ttboards} waste_bins={n_bins}")

    # --- Lamps along main streets
    for row in sb.get("lamps", []):
        if not can_add(1500):
            break
        add_safe_lamp_row(scene, row["pts"], spacing=row.get("spacing", 36.0), style="de_galv_led", height=8.2)

    # --- Cycle 4: planted parking-lot kerbed islands (granite curb + soil + lawn + shrubs + tree pits)
    n_islands = 0
    for isl in sb.get("islands", []):
        if not can_add(1400):
            break
        if emit_planted_island(scene, isl[0], isl[1], isl[2], isl[3], seed=sb.get("seed", 300) + n_islands,
                               tree_xz=(isl[5] if len(isl) > 5 else None)):
            n_islands += 1
            for sc_sh in isl[4] if len(isl) > 4 else ():
                emit_lot_shrub_cluster(scene, sc_sh[0], sc_sh[1], radius=0.78, height=1.02, seed=int(sc_sh[0] * 7) % 97)
    # --- Cycle 4: extra Hallenbad lot lamps (safe, clear of bays/props)
    n_lot_lamps = 0
    for lp in sb.get("lot_lamps", []):
        if not can_add(200):
            break
        before_l = len(scene.lamp_positions)
        add_safe_lamp_row(scene, [tuple(lp), (lp[0] + 0.05, lp[1])], spacing=1000.0, style="de_galv_led", height=8.2)
        if len(scene.lamp_positions) > before_l:
            n_lot_lamps += 1
    # --- Cycle 4: roadside flower beds (low alpha-mask shrub + flower clusters along village kerbs)
    n_flower_beds = 0
    for fb in sb.get("flower_beds", []):
        if not can_add(620):
            break
        if emit_flower_bed(scene, fb[0], fb[1], fb[2] if len(fb) > 2 else 0.0):
            n_flower_beds += 1
    if n_islands or n_lot_lamps or n_flower_beds:
        print(f"[{sb['id']}] cycle4 islands={n_islands} lot_lamps={n_lot_lamps} flower_beds={n_flower_beds}")

    # --- StVO signs
    for sg in sb.get("signs", []):
        if not can_add(160):
            break
        add_stvo_sign_clean(scene, sg[0], yaw=sg[1], code=sg[2], height=2.2, clear_r=1.15)

    # --- Benches / planters / bollards / post boxes
    for bench in sb.get("benches", []):
        if not can_add(240):
            break
        add_lean_bench(scene, bench[0][0], bench[0][1], yaw_deg=bench[1])
    for pl in sb.get("planters", []):
        if not can_add(340):
            break
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pl[0], clear_r=1.5, max_relief=0.32,
                             foot_r=1.0, embed=0.10, yaw=pl[1], radius=0.72, height=0.58,
                             with_shrub=True, seed=int(abs(pl[0][0])) % 89)
    for bo in sb.get("bollards", []):
        if not can_add(480):
            break
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, bo, clear_r=1.0, max_relief=0.45, foot_r=0.3, yaw=0.0, style="drop_post")
    for pb in sb.get("post_boxes", []):
        if not can_add(850):
            break
        add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, pb, clear_r=1.35, max_relief=0.35, foot_r=0.5, yaw=0.0)

    # --- Cycle 3 extra lot/transit furniture (bike racks, parking meters, info totems, bollards, benches)
    for br in sb.get("bike_racks", []):
        if not can_add(950):
            break
        if isinstance(br[0], (tuple, list)):
            bx_b, bz_b = br[0][0], br[0][1]
            byaw_b = br[1] if len(br) > 1 else 0.0
            bhoops_b = br[2] if len(br) > 2 else 3
        else:
            bx_b, bz_b = br[0], br[1]
            byaw_b = br[2] if len(br) > 2 else 0.0
            bhoops_b = br[3] if len(br) > 3 else 3
        add_bike_rack(scene, bx_b, bz_b, yaw_deg=byaw_b, hoops=bhoops_b)
    for mt in sb.get("meters", []):
        if not can_add(850):
            break
        add_prop_off_asphalt(scene, furniture_de.add_parking_meter_de, mt[0], clear_r=1.0, max_relief=0.35,
                             foot_r=0.4, yaw=mt[1] if len(mt) > 1 else 0.0)
    for tt in sb.get("totems", []):
        if not can_add(150):
            break
        if isinstance(tt[0], (tuple, list)):
            tx_t, tz_t = tt[0][0], tt[0][1]
            tyaw_t = tt[1] if len(tt) > 1 else 0.0
            txt_t = tt[2] if len(tt) > 2 else "HALLENBAD SUED"
            bg_t = tt[3] if len(tt) > 3 else (18, 76, 124)
        else:
            tx_t, tz_t = tt[0], tt[1]
            tyaw_t = tt[2] if len(tt) > 2 else 0.0
            txt_t = tt[3] if len(tt) > 3 else "HALLENBAD SUED"
            bg_t = tt[4] if len(tt) > 4 else (18, 76, 124)
        add_info_totem(scene, tx_t, tz_t, yaw=tyaw_t, text=txt_t, bg=bg_t)
    for eb in sb.get("extra_benches", []):
        if not can_add(240):
            break
        add_lean_bench(scene, eb[0][0], eb[0][1], yaw_deg=eb[1])
    for xb in sb.get("extra_bollards", []):
        if not can_add(150):
            break
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, xb[0], clear_r=0.85, max_relief=0.35,
                             foot_r=0.3, yaw=0.0, style=xb[1] if len(xb) > 1 else "urban_bollard")

    # --- Parking bays & cars (after essential transit/lighting/furniture)
    # Cycle 3: strip bays with lean compact cars (~240 verts vs 1112) + painted stall stripes
    n_bays_ok = 0
    for bay in sb.get("bays", []):
        if not can_add(620):
            break
        corners = bay["corners"]
        # validate bay surface strictly clear (same grid rules as add_parking_bay_safe)
        xs_c = [p[0] for p in corners]; zs_c = [p[1] for p in corners]
        bx0, bx1, bz0, bz1 = min(xs_c), max(xs_c), min(zs_c), max(zs_c)
        if bx1 - bx0 < 2.6 or bz1 - bz0 < 2.6:
            continue
        e_lens = sorted([(math.hypot(corners[(i + 1) % 4][0] - corners[i][0], corners[(i + 1) % 4][1] - corners[i][1]), i) for i in range(4)], reverse=True)
        L_u, long_i = e_lens[0]
        L_v = e_lens[1][0]
        nb = max(1, int(bay.get("bays", 2)))
        ang_p = int(bay.get("angle", 90))
        if ang_p == 0:
            if L_u < 4.9 * nb or L_v < 2.55:
                continue
        else:
            if L_u / float(nb) < 2.3 or L_v < 4.5:
                continue
        ys_b = []
        bay_ok = True
        for ix in range(9):
            for iz in range(6):
                x = bx0 + (bx1 - bx0) * ix / 8.0
                z = bz0 + (bz1 - bz0) * iz / 5.0
                for dx, dz in ((0, 0), (0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)):
                    if is_asph(scene, x + dx, z + dz) or _near_building(scene, x, z + dz, pad=0.45):
                        bay_ok = False
                        break
                if not bay_ok:
                    break
                ys_b.append(float(scene.fsb.hgt_at(x, z)))
            if not bay_ok:
                break
        if not bay_ok or (ys_b and max(ys_b) - min(ys_b) > 0.36):
            continue
        try:
            scene.add_parking_bay(corners, bays=nb, angle_deg=ang_p, surface="cobble_cool_de", with_cars=False)
        except Exception as e:
            print("  bay warn:", e)
            continue
        n_bays_ok += 1
        a0 = corners[long_i]; a1 = corners[(long_i + 1) % 4]; b0 = corners[(long_i + 3) % 4]
        ux_b, uz_b = (a1[0] - a0[0]) / (L_u or 1.0), (a1[1] - a0[1]) / (L_u or 1.0)
        vx_b, vz_b = (b0[0] - a0[0]) / (L_v or 1.0), (b0[1] - a0[1]) / (L_v or 1.0)
        cols = bay.get("colors") or [(192, 194, 198), (34, 38, 46), (134, 36, 34), (36, 68, 122), (210, 206, 196), (60, 84, 62)]
        styles_c = ("sedan", "wagon", "sedan", "van", "wagon")
        for bi_c in range(nb):
            if not can_add(300):
                break
            u_mid = (bi_c + 0.5) * (L_u / nb)
            v_mid = 0.5 * L_v
            wx_c = a0[0] + ux_b * u_mid + vx_b * v_mid
            wz_c = a0[1] + uz_b * u_mid + vz_b * v_mid
            # bay surface y_fn = fsb + 0.020; seat tires flush 0.002 above bay
            wy_bay = float(scene.fsb.surface_y(wx_c, wz_c, mode="max_ground")) + 0.022
            if ang_p == 90:
                yaw_w = math.atan2(vz_b, vx_b)
            elif ang_p == 45:
                yaw_w = math.atan2(uz_b + vz_b, ux_b + vx_b)
            else:
                yaw_w = math.atan2(uz_b, ux_b)
            yaw_deg_c = math.degrees(yaw_w)
            add_lean_parked_car(scene, wx_c, wz_c, yaw_deg_c, style=styles_c[(bi_c + n_bays_ok) % len(styles_c)],
                                color=cols[bi_c % len(cols)], base_y_override=wy_bay)
    for fb in sb.get("find_bays", []):
        if not can_add(1600):
            break
        find_clear_bay(scene, fb[0], fb[1], search_r=fb[2] if len(fb) > 2 else 24.0,
                       length=5.7, depth=5.5, bays=2, angle_deg=90, max_relief=0.30)
    # Cycle 3 lean standalone cars (street-side & lot)
    for car in sb.get("lean_cars", []):
        if not can_add(320):
            break
        wx_c, wz_c, yaw_c, col_c = car[0][0], car[0][1], car[1], (car[2] if len(car) > 2 else (160, 164, 170))
        stl_c = car[3] if len(car) > 3 else "sedan"
        # clearance: off asphalt & off buildings
        if is_asph(scene, wx_c, wz_c) or _near_building(scene, wx_c, wz_c, pad=1.5):
            continue
        ok_c = True
        for ang_i in range(8):
            a_c = ang_i * math.pi / 4.0
            for rr in (1.1, 2.0):
                if is_asph(scene, wx_c + rr * math.cos(a_c), wz_c + rr * math.sin(a_c)):
                    ok_c = False
                    break
            if not ok_c:
                break
        if not ok_c:
            continue
        add_lean_parked_car(scene, wx_c, wz_c, yaw_c, style=stl_c, color=col_c)
    for car in sb.get("cars", []):
        if not can_add(300):
            break
        add_standalone_car_safe(scene, car[0], yaw=car[1], style=car[2] if len(car) > 2 else "sedan",
                                color=car[3] if len(car) > 3 else (160, 164, 170))

    # --- Hedges (alpha MASK guaranteed in every GLB)
    place_hedges(scene, rect, seed_base=sb.get("seed", 300), target=sb.get("hedge_target", 4),
                 extra_segs=sb.get("hedges", []), max_verts=vert_budget + 900)

    # --- Trees (native manifest only, 0 GLB tris)
    n_trees = place_trees(scene, rect, target=sb.get("trees", 65), seed=sb.get("seed", 70070) + 71,
                          inset=sb.get("tree_inset", 8.0), spacing=sb.get("tree_spacing", 9.8),
                          fixed=sb.get("fixed_trees", ()))

    print(f"[{sb['id']}] final verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} "
          f"blds={n_blds} curbs={n_sw} trees={n_trees}")

    # flush deferred BuildingHandle faces (church nave / hallenbad shell)
    for bld in scene.building_records:
        try:
            bld.flush_faces()
        except Exception:
            pass
    finalize_clean_physics(scene)
    return scene, n_blds, n_sw, n_trees


# ---------------------------------------------------------------------------
# Block-specific landscape / streetscape configuration
# ---------------------------------------------------------------------------

def block_configs():
    """Cycle 3 block configuration: increased detail budgets, junction connector sidewalks, validated
    flush zebra crossings, enriched NVV shelters + transit accessories, expanded Hallenbad Sued lot."""
    return [
        {
            "key": "W", "id": "ks070_west_forest_hill", "name": "KS-070 West Habichtswald Forest Hillside",
            "rect": (400.0, 1550.0, -3500.0, -2500.0),
            "vert_cap": 44000, "pass2_cap": 12800, "prop_reserve": 3200, "sw_runs": 8, "connectors": 3,
            "sw_prio": ("Korbacher Strasse", "Hohefeldstrasse", "Pangesweg", "Nordhaeuser Strasse"),
            "bays": [
                {"corners": [(470.0, -2778.0), (476.0, -2778.0), (476.0, -2782.6), (470.0, -2782.6)], "bays": 2, "angle": 90},
                {"corners": [(722.94, -3474.70), (718.33, -3477.52), (719.71, -3479.78), (724.32, -3476.97)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(966.45, -2994.60), (961.71, -2992.01), (960.44, -2994.33), (965.17, -2996.93)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(959.43, -2990.76), (954.70, -2988.16), (953.42, -2990.48), (958.16, -2993.08)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(959.34, -2974.28), (954.61, -2971.69), (953.33, -2974.01), (958.07, -2976.61)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
                {"corners": [(952.33, -2970.44), (947.59, -2967.84), (946.32, -2970.16), (951.05, -2972.76)], "bays": 1, "angle": 0, "colors": [(210, 206, 196)]},
                {"corners": [(944.66, -2965.22), (940.28, -2962.06), (938.73, -2964.21), (943.11, -2967.36)], "bays": 1, "angle": 0, "colors": [(60, 84, 62)]},
            ],
            "crosswalks": [(1180.9, -3040.9, -0.9944, 0.1061)],
            "find_bays": [(1445.0, -3410.0, 28.0), (1180.0, -3050.0, 30.0)],
            "cars": [],
            "lean_cars": [((1355.1, -3068.1), 172.2, (40, 64, 110), "sedan")],
            "bus_stops": [
                {"py": [(1389.64, -3430.0), (1389.5, -3454.0)], "yaw": 1.2,
                 "shelter": (1386.0, -3430.0), "sh_yaw": 355.0, "bays": 1,
                 "bench": None, "planters": None},
            ],
            "timetable_boards": [(1390.5, -3432.0, 1.2)],
            "waste_bins": [(1388.5, -3433.5, 0.0)],
            "extra_benches": [((1390.5, -3427.5), 0.4)],
            "benches": [((1520.0, -2760.0), 0.4)],
            "planters": [((482.0, -2805.0), 0.0), ((548.0, -3094.0), 0.5)],
            "bollards": [],
            "post_boxes": [],
            "lamps": [                 {"pts": [(600.0, -2893.0), (700.0, -2901.0), (800.0, -2916.0), (900.0, -2938.0)], "spacing": 52.0},                 {"pts": [(1400.0, -3425.0), (1460.0, -3403.0), (1520.0, -3365.0)], "spacing": 50.0},             ],
            "signs": [((1410.0, -3426.0), 1.2, "Z274-30"), ((410.0, -2915.0), 0.1, "Z274-30")],
            "hedges": [((470.0, -2802.0), (482.0, -2807.0)), ((560.0, -3093.0), (570.0, -3093.0)),
                       ((405.0, -3086.0), (410.0, -3098.0))],
            "hedge_target": 3,
            "flower_beds": [(1385.5, -3060.19, 172.2), (1359.68, -3071.79, 172.2), (1407.24, -3078.32, 172.2)],
            "trees": 300, "seed": 70070, "tree_spacing": 10.3, "tree_inset": 10.0,
            "fixed_trees": [                 (1018, -2960, "conifer", 0.95), (1030, -2998, "oak", 0.95), (1006, -2984, "linden", 0.90),                 (672, -2512, "conifer", 1.0), (692, -2542, "oak", 0.94), (660, -2538, "linden", 0.90),                 (1440, -3410, "linden", 0.90), (1410, -3436, "oak", 0.92), (1442, -3446, "birch", 0.88),                 (1216, -3070, "linden", 0.90), (1192, -3058, "oak", 0.92), (1232, -3052, "birch", 0.88),                 (1404, -3226, "linden", 0.90), (1398, -3254, "linden", 0.86),                 (496, -2812, "linden", 1.0), (472, -2772, "oak", 0.95), (570, -3096, "linden", 0.88),                 (546, -3116, "conifer", 0.95),             ],
            "weights": (("conifer", 44), ("oak", 28), ("linden", 18), ("birch", 10)),
        },
        {
            "key": "N1", "id": "ks070_northwest_village", "name": "KS-070 North-West Felchenstrasse Village",
            "rect": (1550.0, 1930.0, -3150.0, -2500.0),
            "vert_cap": 52000, "pass2_cap": 27200, "prop_reserve": 8000, "sw_runs": 11, "connectors": 6,
            "sw_prio": ("Korbacher Strasse", "Felchenstrasse", "Buehlchenweg", "Hohefeldstrasse", "Am Unteren Kruemmershof"),
            "bays": [
                {"corners": [(1740.3, -2963.8), (1745.9, -2963.8), (1745.9, -2969.4), (1740.3, -2969.4)], "bays": 2, "angle": 90},
                {"corners": [(1703.11, -2838.35), (1699.30, -2834.52), (1697.42, -2836.39), (1701.23, -2840.22)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(1859.73, -3045.28), (1864.72, -3043.22), (1863.70, -3040.77), (1858.71, -3042.83)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(1878.95, -2804.21), (1881.87, -2799.67), (1879.64, -2798.24), (1876.72, -2802.78)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(1898.10, -2792.40), (1902.90, -2794.87), (1904.11, -2792.52), (1899.31, -2790.04)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
            ],
            "crosswalks": [(1814.9, -3078.7, 0.8024, 0.5968), (1748.0, -2937.0, 0.9817, 0.1902)],
            "find_bays": [(1830.0, -2880.0, 24.0), (1700.0, -2850.0, 26.0)],
            "cars": [],
            "lean_cars": [((1793.5, -2675.1), -9.7, (170, 173, 178), "wagon")],
            "bus_stops": [
                {"py": [(1822.5, -3082.0)], "yaw": 0.2, "shelter": (1824.5, -3077.5), "sh_yaw": 165.0, "bays": 1,
                 "bench": None, "planters": [(1830.0, -3084.0)]},
            ],
            "timetable_boards": [(1822.5, -3080.5, 0.2)],
            "waste_bins": [(1821.5, -3078.5, 0.0)],
            "extra_benches": [((1824.0, -3082.0), 0.4)],
            "benches": [((1760.0, -2860.0), 0.5)],
            "planters": [((1700.0, -2950.0), 0.0), ((1789.32, -3018.12), 0.4)],
            "bollards": [(1819.0, -3078.0), (1828.5, -3076.5)],
            "post_boxes": [],
            "lamps": [                 {"pts": [(1570.0, -2770.0), (1620.0, -2782.0), (1682.0, -2830.0)], "spacing": 46.0},                 {"pts": [(1600.0, -2980.0), (1680.0, -3010.0), (1760.0, -3040.0)], "spacing": 50.0},                 {"pts": [(1840.0, -2970.0), (1880.0, -3010.0), (1900.0, -3070.0)], "spacing": 50.0},             ],
            "signs": [((1580.0, -2830.0), 1.57, "Z274-30"), ((1701.0, -2966.0), 0.0, "Z274-30")],
            "hedges": [((1660.0, -2860.0), (1674.0, -2858.0)), ((1750.0, -2920.0), (1764.0, -2922.0)),
                       ((1800.0, -3000.0), (1814.0, -3002.0)), ((1620.0, -3050.0), (1632.0, -3048.0))],
            "hedge_target": 3,
            "flower_beds": [(1681.4, -2820.69, 31.2), (1749.73, -2810.95, -9.0), (1815.21, -2822.02, -12.4)],
            "trees": 72, "seed": 70071, "tree_spacing": 9.6, "tree_inset": 9.0,
            "fixed_trees": [                 (1570, -2760, "oak", 0.95), (1610, -2778, "linden", 0.90), (1648, -2806, "birch", 0.88),                 (1688, -2846, "linden", 0.90), (1712, -2886, "oak", 0.92), (1746, -2928, "linden", 0.90),                 (1782, -2936, "linden", 0.90), (1836, -2918, "birch", 0.88), (1880, -2912, "linden", 0.88),             ],
        },
        {
            "key": "N2", "id": "ks070_klosterkirche_core", "name": "KS-070 Klosterkirche Nordshausen Village Core",
            "rect": (1930.0, 2300.0, -3150.0, -2500.0),
            "vert_cap": 53000, "pass2_cap": 26100, "prop_reserve": 9500, "sw_runs": 13, "connectors": 5,
            "dedupe": True,
            "sw_prio": ("Korbacher Strasse", "Am Klosterhof", "Felchenstrasse", "Am Muehlenwinkel", "Klosterwiese"),
            "bays": [
                {"corners": [(2112.18, -2928.47), (2107.23, -2930.61), (2108.28, -2933.05), (2113.24, -2930.90)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(2099.43, -2919.17), (2094.48, -2921.32), (2095.53, -2923.75), (2100.49, -2921.60)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(2104.53, -2930.91), (2099.57, -2933.06), (2100.63, -2935.49), (2105.58, -2933.35)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(2092.09, -2922.35), (2087.14, -2924.50), (2088.19, -2926.93), (2093.15, -2924.79)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
                {"corners": [(2097.19, -2934.10), (2092.23, -2936.25), (2093.29, -2938.68), (2098.24, -2936.53)], "bays": 1, "angle": 0, "colors": [(210, 206, 196)]},
                {"corners": [(2084.75, -2925.54), (2079.80, -2927.69), (2080.86, -2930.12), (2085.81, -2927.97)], "bays": 1, "angle": 0, "colors": [(60, 84, 62)]},
            ],
            "crosswalks": [(1972.8, -3046.9, 0.7035, -0.7107)],
            "find_bays": [],
            "cars": [],
            "lean_cars": [((1985.8, -2921.3), 88.5, (42, 72, 128), "sedan"),
                          ((1979.7, -2894.1), 88.5, (148, 32, 30), "wagon")],
            "bus_stops": [
                {"py": [(1988.1, -3061.5), (1992.0, -3082.5)], "yaw": 0.2,
                 "shelter": (1991.0, -3064.0), "sh_yaw": 80.0, "bays": 2,
                 "bench": None, "planters": [(1999.5, -3058.0), (1968.0, -3050.5)]},
            ],
            "timetable_boards": [(1993.5, -3067.0, 0.2)],
            "waste_bins": [(1994.5, -3064.5, 0.0)],
            "benches": [((1962.2, -3020.4), 0.6), ((2212.2, -3054.2), 1.57), ((1994.5, -3069.0), 0.4)],
            "planters": [((1958.0, -3026.0), 0.0), ((2212.5, -3057.0), 0.5)],
            "bollards": [(1966.5, -3047.5), (1977.5, -3044.0)],
            "post_boxes": [(1999.5, -3056.0)],
            "lamps": [                 {"pts": [(1860.0, -3020.0), (1930.0, -3038.0), (1990.0, -3070.0), (2030.0, -3108.0)], "spacing": 42.0},                 {"pts": [(2020.0, -2960.0), (2060.0, -2942.0), (2108.0, -2924.0)], "spacing": 46.0},                 {"pts": [(2120.0, -2770.0), (2168.0, -2750.0), (2206.0, -2786.0)], "spacing": 52.0},             ],
            "signs": [((1966.0, -3049.5), 0.0, "Z205"), ((1979.0, -3042.5), 3.14, "Z205"),
                      ((1996.5, -3070.0), 0.0, "Z274-30"), ((2104.0, -2928.0), 0.0, "Z350"),
                      ((2199.5, -3070.5), 0.0, "Z350")],
            "hedges": [((2176.0, -3098.0), (2176.0, -3110.0)), ((2000.0, -3100.0), (2014.0, -3102.0)),
                       ((2130.0, -2905.0), (2144.0, -2908.0)), ((2060.0, -2790.0), (2072.0, -2794.0))],
            "hedge_target": 2,
            "flower_beds": [(1944.28, -2941.29, -37.0), (1932.27, -2915.45, -27.2)],
            "trees": 70, "seed": 70072, "tree_spacing": 9.6, "tree_inset": 8.5,
            "fixed_trees": [                 (1962.2, -3020.4, "linden", 1.75),                 (2190.8, -3094.6, "linden", 1.05), (2216.8, -3093.4, "linden", 0.95),                 (2191.0, -3076.6, "linden", 0.92), (2217.6, -3083.0, "linden", 0.92),                 (1930, -2960, "linden", 0.90), (1976, -2986, "linden", 0.90), (2006, -2966, "birch", 0.88),                 (2046, -2932, "linden", 0.90), (2078, -2956, "oak", 0.92), (2128, -2898, "linden", 0.90),                 (2152, -2926, "birch", 0.88), (2196, -2904, "linden", 0.88), (2230, -2872, "linden", 0.90),                 (2262, -2840, "birch", 0.88), (2206, -2786, "linden", 0.90), (2168, -2750, "linden", 0.88),             ],
        },
        {
            "key": "S1", "id": "ks070_southwest_gaenseweide", "name": "KS-070 South-West Gaenseweide / Dornlaenderweg",
            "rect": (1550.0, 1930.0, -3500.0, -3150.0),
            "vert_cap": 53000, "pass2_cap": 26600, "prop_reserve": 8200, "sw_runs": 12, "connectors": 6,
            "sw_prio": ("Gaenseweide", "Dornlaenderweg", "Buehlchenweg", "Hinter der Pforte", "Hohefeldstrasse", "Im Feldbach"),
            "bays": [
                {"corners": [(1779.0, -3296.8), (1785.0, -3296.8), (1785.0, -3291.2), (1779.0, -3291.2)], "bays": 2, "angle": 90},
                {"corners": [(1854.51, -3162.84), (1849.33, -3161.31), (1848.58, -3163.86), (1853.76, -3165.38)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(1816.98, -3163.47), (1811.80, -3161.95), (1811.05, -3164.49), (1816.23, -3166.01)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(1659.65, -3492.09), (1659.38, -3486.70), (1656.74, -3486.83), (1657.01, -3492.22)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(1669.04, -3487.62), (1668.77, -3482.22), (1666.13, -3482.35), (1666.40, -3487.75)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
                {"corners": [(1659.26, -3484.10), (1658.99, -3478.71), (1656.34, -3478.84), (1656.61, -3484.23)], "bays": 1, "angle": 0, "colors": [(210, 206, 196)]},
                {"corners": [(1670.24, -3479.55), (1669.97, -3474.15), (1667.33, -3474.28), (1667.60, -3479.68)], "bays": 1, "angle": 0, "colors": [(60, 84, 62)]},
            ],
            "crosswalks": [(1648.4, -3265.4, 0.7065, 0.7077), (1886.4, -3432.7, -0.8465, -0.5323),
                           (1918.8, -3343.9, -0.1702, 0.9854)],
            "find_bays": [(1810.0, -3380.0, 26.0), (1680.0, -3290.0, 26.0)],
            "cars": [],
            "lean_cars": [((1612.6, -3285.4), 29.8, (190, 192, 190), "van"),
                          ((1647.9, -3259.9), 45.0, (128, 32, 30), "sedan")],
            "bus_stops": [
                {"py": [(1654.0, -3278.5), (1714.1, -3152.3)], "yaw": 0.4,
                 "shelter": (1656.0, -3274.0), "sh_yaw": 140.0, "bays": 1,
                 "bench": None, "planters": [(1662.7, -3274.07)]},
            ],
            "timetable_boards": [(1652.5, -3272.5, 0.4)],
            "waste_bins": [(1653.5, -3276.0, 0.0)],
            "extra_benches": [((1652.0, -3274.5), 0.4)],
            "benches": [((1800.46, -3313.49), 0.4)],
            "planters": [((1705.0, -3240.0), 0.3)],
            "bollards": [(1659.5, -3275.5), (1716.5, -3154.0)],
            "post_boxes": [(1789.31, -3314.06)],
            "lamps": [                 {"pts": [(1600.0, -3180.0), (1660.0, -3210.0), (1720.0, -3240.0)], "spacing": 46.0},                 {"pts": [(1700.0, -3468.0), (1768.0, -3463.0), (1830.0, -3456.0)], "spacing": 50.0},                 {"pts": [(1820.0, -3320.0), (1860.0, -3380.0), (1880.0, -3440.0)], "spacing": 52.0},             ],
            "signs": [((1650.0, -3282.0), 0.0, "Z274-30"), ((1710.0, -3156.0), 0.0, "Z274-30"),
                      ((1786.27, -3371.0), 0.5, "Z274-30")],
            "hedges": [((1832.0, -3310.0), (1844.0, -3312.0)), ((1790.0, -3450.0), (1802.0, -3452.0)),
                       ((1680.0, -3350.0), (1692.0, -3348.0)), ((1750.0, -3230.0), (1762.0, -3228.0))],
            "hedge_target": 3,
            "flower_beds": [(1593.13, -3309.72, 29.8), (1564.81, -3309.55, 33.7), (1606.2, -3284.26, 29.8)],
            "trees": 74, "seed": 70073, "tree_spacing": 9.6, "tree_inset": 9.0,
            "fixed_trees": [                 (1750, -3172, "linden", 0.88), (1786, -3166, "birch", 0.86), (1850, -3238, "linden", 0.88),                 (1900, -3296, "linden", 0.86), (1660, -3200, "linden", 0.90), (1700, -3380, "oak", 0.92),                 (1800, -3420, "birch", 0.88), (1870, -3470, "linden", 0.88),             ],
        },
        {
            "key": "S2", "id": "ks070_southeast_korbacher", "name": "KS-070 South-East Korbacher / Klosterkirche Stop",
            "rect": (1930.0, 2300.0, -3500.0, -3150.0),
            "vert_cap": 53000, "pass2_cap": 24500, "prop_reserve": 9200, "sw_runs": 13, "connectors": 6,
            "sw_prio": ("Korbacher Strasse", "Obere Bornwiesenstrasse", "Gaenseweide", "Am Klosterhof",
                        "In den Steinern", "Hinter der Pforte", "Grubenrain"),
            "bays": [
                {"corners": [(2251.1, -3463.9), (2256.7, -3463.9), (2256.7, -3469.5), (2251.1, -3469.5)], "bays": 2, "angle": 90},
                {"corners": [(2165.0, -3245.8), (2171.0, -3245.8), (2171.0, -3240.2), (2165.0, -3240.2)], "bays": 2, "angle": 90},
                {"corners": [(2080.46, -3302.84), (2076.47, -3306.48), (2078.26, -3308.43), (2082.25, -3304.79)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(2264.14, -3284.72), (2265.11, -3290.03), (2267.72, -3289.56), (2266.75, -3284.24)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(2080.37, -3193.66), (2085.74, -3193.11), (2085.47, -3190.47), (2080.10, -3191.03)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(2225.30, -3478.25), (2219.99, -3479.26), (2220.49, -3481.86), (2225.79, -3480.85)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
                {"corners": [(2254.22, -3161.92), (2253.26, -3156.61), (2250.65, -3157.08), (2251.61, -3162.39)], "bays": 1, "angle": 0, "colors": [(210, 206, 196)]},
                {"corners": [(2244.77, -3163.62), (2243.81, -3158.31), (2241.21, -3158.78), (2242.16, -3164.09)], "bays": 1, "angle": 0, "colors": [(60, 84, 62)]},
            ],
            "crosswalks": [(2130.8, -3185.0, 0.4841, -0.8750), (2201.3, -3274.7, -0.5443, -0.8389),
                           (2279.5, -3160.6, -0.8974, -0.4412)],
            "find_bays": [(2040.0, -3420.0, 26.0), (2160.0, -3320.0, 28.0)],
            "cars": [],
            "lean_cars": [((2218.1, -3270.7), -31.2, (148, 152, 158), "sedan"),
                          ((2241.2, -3284.7), -31.2, (42, 72, 128), "wagon")],
            "bus_stops": [
                # KLOSTERKIRCHE BUS STOP: enriched NVV burgundy/glass 2-bay shelter facing Obere Bornwiesenstr.
                {"py": [(2290.23, -3150.9), (2297.28, -3158.21)], "yaw": 0.6,
                 "shelter": (2278.5, -3156.0), "sh_yaw": 355.0, "bays": 2,
                 "bench": None, "planters": None},
                {"py": [(2161.21, -3232.4), (2183.78, -3239.44)], "yaw": 0.3,
                 "planters": [(2185.5, -3241.0)]},
            ],
            "timetable_boards": [(2282.0, -3153.0, 0.6)],
            "waste_bins": [(2276.4, -3158.8, 0.0)],
            "extra_benches": [((2272.5, -3159.0), 0.6)],
            "benches": [((2110.0, -3360.0), 0.4)],
            "planters": [((2068.0, -3318.0), 0.4), ((1930.0, -3400.0), 0.2), ((2204.4, -3258.6), 0.0)],
            "bollards": [(2032.0, -3316.0), (2124.0, -3312.0)],
            "post_boxes": [(2026.0, -3312.0)],
            "lamps": [                 {"pts": [(1880.0, -3436.0), (1938.0, -3400.0), (2000.0, -3358.0), (2044.0, -3328.0), (2086.0, -3290.0)], "spacing": 46.0},                 {"pts": [(2178.0, -3242.0), (2150.0, -3288.0), (2120.0, -3330.0)], "spacing": 46.0},                 {"pts": [(2210.0, -3440.0), (2250.0, -3410.0), (2280.0, -3360.0)], "spacing": 52.0},             ],
            "signs": [((2167.46, -3226.0), 1.57, "Z274-30"), ((1988.0, -3372.0), 0.5, "Z274-30"),
                      ((2101.4, -3311.0), 0.0, "Z205"), ((2284.5, -3150.5), 0.5, "Z274-30")],
            "hedges": [((1988.0, -3378.0), (2000.0, -3384.0)), ((2084.0, -3242.0), (2098.0, -3240.0)),
                       ((2140.0, -3274.0), (2148.0, -3264.0)), ((2050.0, -3410.0), (2064.0, -3412.0))],
            "hedge_target": 2,
            "flower_beds": [(2256.32, -3307.9, -31.2)],
            "trees": 74, "seed": 70074, "tree_spacing": 9.6, "tree_inset": 9.0,
            "fixed_trees": [                 (1984, -3344, "linden", 0.90), (2026, -3378, "birch", 0.86), (2100, -3318, "linden", 0.86),                 (2162, -3246, "linden", 0.88), (2206, -3272, "oak", 0.90), (2060, -3464, "linden", 0.88),                 (2116, -3486, "birch", 0.86), (2236, -3420, "linden", 0.88), (2270, -3180, "linden", 0.90),             ],
        },
        {
            "key": "EN", "id": "ks070_east_hallenbad", "name": "KS-070 East Hallenbad Sued / TSV Sports",
            "rect": (2300.0, 2600.0, -3150.0, -2500.0),
            "vert_cap": 56000, "pass2_cap": 18100, "prop_reserve": 9400, "sw_runs": 11, "connectors": 4,
            "dedupe": True,
            "sw_prio": ("Korbacher Strasse", "Klosterwiese", "Heinrich-Plett-Strasse",
                        "Dietrich-Bonhoeffer-Strasse", "Obere Bornwiesenstrasse", "Wallensteinstrasse"),
            "crosswalks": [(2335.3, -3093.9, -0.5392, 0.8422), (2563.0, -3002.1, -0.0025, -1.0),
                           (2450.0, -3084.8, -0.9117, -0.4109)],
            # Hallenbad Sued expanded parking lot: west row, island row, entrance forecourt + existing 3 bays = 18 parked cars
            "bays": [
                {"corners": [(2537.9, -2963.9), (2543.5, -2963.9), (2543.5, -2969.5), (2537.9, -2969.5)], "bays": 2, "angle": 90,
                 "colors": [(188, 190, 194), (34, 38, 46)]},
                {"corners": [(2522.2, -2942.2), (2527.8, -2942.2), (2527.8, -2947.8), (2522.2, -2947.8)], "bays": 2, "angle": 90,
                 "colors": [(36, 70, 124), (210, 206, 196)]},
                {"corners": [(2500.0, -2900.0), (2506.0, -2900.0), (2506.0, -2905.2), (2500.0, -2905.2)], "bays": 2, "angle": 90,
                 "colors": [(196, 198, 202), (128, 30, 32)]},
                {"corners": [(2538.4, -2962.2), (2543.4, -2962.2), (2543.4, -2956.4), (2538.4, -2956.4)], "bays": 2, "angle": 90,
                 "colors": [(188, 190, 194), (34, 38, 46)]},
                {"corners": [(2538.4, -2955.8), (2543.4, -2955.8), (2543.4, -2950.0), (2538.4, -2950.0)], "bays": 2, "angle": 90,
                 "colors": [(134, 36, 34), (178, 180, 184)]},
                {"corners": [(2522.2, -2961.4), (2527.6, -2961.4), (2527.6, -2955.6), (2522.2, -2955.6)], "bays": 2, "angle": 90,
                 "colors": [(188, 190, 194), (60, 84, 62)]},
                {"corners": [(2548.0, -2971.4), (2560.6, -2971.4), (2560.6, -2966.2), (2548.0, -2966.2)], "bays": 2, "angle": 90,
                 "colors": [(188, 190, 194), (36, 68, 122)]},
                # Cycle 4: 2 extra perpendicular 2-bay lot islands (14 -> 18 flush cars) + 4 kerbside bays
                {"corners": [(2492.8, -2927.8), (2492.8, -2922.2), (2487.2, -2922.2), (2487.2, -2927.8)], "bays": 2, "angle": 90,
                 "colors": [(198, 200, 204), (128, 32, 30)]},
                {"corners": [(2492.8, -2945.8), (2492.8, -2940.2), (2487.2, -2940.2), (2487.2, -2945.8)], "bays": 2, "angle": 90,
                 "colors": [(40, 72, 128), (210, 206, 196)]},
                {"corners": [(2510.36, -2996.86), (2515.76, -2996.70), (2515.68, -2994.05), (2510.29, -2994.21)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(2510.08, -2987.27), (2515.47, -2987.11), (2515.40, -2984.46), (2510.00, -2984.62)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(2518.36, -2996.62), (2523.76, -2996.46), (2523.68, -2993.81), (2518.28, -2993.97)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(2533.70, -2997.06), (2539.08, -2997.42), (2539.26, -2994.78), (2533.88, -2994.41)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
            ],
            "find_bays": [(2360.0, -3060.0, 24.0)],
            # Cycle 4: 3 kerbed planted islands in Hallenbad Sued lot (curb + lawn + shrubs + Baumscheibe tree pits)
            # (x0, x1, z0, z1, shrub_clusters, tree_xz)
            "islands": [
                (2492.2, 2495.8, -2968.4, -2953.6, [(2494.0, -2958.2), (2494.0, -2965.0)], (2493.9, -2961.0)),
                (2517.6, 2528.4, -2937.2, -2934.0, [(2520.2, -2935.6), (2525.8, -2935.6)], (2523.0, -2935.6)),
                (2517.6, 2528.4, -2971.0, -2967.8, [(2520.2, -2969.4), (2525.8, -2969.4)], (2523.0, -2969.4)),
            ],
            "lot_lamps": [(2496.5, -2918.0), (2496.5, -2951.0), (2530.0, -2949.0)],
            "flower_beds": [(2545.15, -3049.2, -103.6), (2568.94, -3032.18, -103.8)],
            "cars": [],
            "lean_cars": [((2568.5, -3000.8), -103.6, (156, 158, 164), "wagon"),
                          ((2567.0, -3027.6), -103.8, (150, 36, 34), "sedan")],
            "bus_stops": [
                {"py": [(2590.47, -2997.48)], "yaw": 0.4, "shelter": (2590.0, -2995.0), "sh_yaw": 200.0, "bays": 2,
                 "bench": None, "planters": None},
            ],
            "timetable_boards": [(2585.5, -2999.0, 0.2)],
            "waste_bins": [(2586.0, -2998.6, 0.0)],
            "extra_benches": [((2586.0, -3001.0), 0.4)],
            "benches": [((2529.4, -2579.4), 0.2)],
            "planters": [((2356.5, -2936.0), 0.0), ((2490.0, -2830.0), 0.3), ((2560.0, -2690.0), 0.2)],
            "bollards": [(2595.5, -2994.2), (2597.0, -2996.5)],
            "post_boxes": [(2420.0, -2970.0)],
            "bike_racks": [((2549.5, -2964.6), 0.0, 3), ((2553.3, -2964.6), 0.0, 3), ((2557.1, -2964.6), 0.0, 3),
                           ((2527.0, -2964.0), 0.0, 3)],
            "meters": [((2537.3, -2961.2), 0.0)],
            "totems": [((2560.8, -2964.6), 0.0, "HALLENBAD SUED", (18, 76, 124)),
                       ((2579.0, -2964.6), 0.0, "SCHWIMMHALLE", (18, 76, 124))],
            "extra_bollards": [((2516.9, -2932.0), "urban_bollard"), ((2516.9, -2930.4), "urban_bollard")],
            "lamps": [                 {"pts": [(2320.0, -2940.0), (2380.0, -2960.0), (2450.0, -2982.0), (2520.0, -2992.0)], "spacing": 46.0},                 {"pts": [(2540.0, -2570.0), (2530.0, -2640.0), (2526.0, -2710.0)], "spacing": 52.0},                 {"pts": [(2340.0, -3060.0), (2400.0, -3080.0), (2470.0, -3088.0)], "spacing": 52.0},             ],
            "signs": [((2595.0, -2997.5), 0.0, "Z205"), ((2320.0, -2982.0), 1.57, "Z274-30"),
                      ((2528.0, -2966.0), 1.57, "Z274-30"), ((2562.0, -2966.5), 0.0, "Z205")],
            "hedges": [((2348.0, -2972.0), (2360.0, -2976.0)), ((2500.0, -2910.0), (2514.0, -2914.0)),
                       ((2518.0, -2606.0), (2532.0, -2606.0)), ((2440.0, -3020.0), (2454.0, -3024.0))],
            "hedge_target": 2,
            "trees": 62, "seed": 70075, "tree_spacing": 9.8, "tree_inset": 9.0,
            "fixed_trees": [                 (2492, -2896, "linden", 0.90), (2470, -2874, "birch", 0.88), (2516, -2642, "linden", 0.90),                 (2504, -2690, "oak", 0.92), (2522, -2756, "linden", 0.88), (2416, -3018, "linden", 0.88),                 (2364, -3060, "linden", 0.86), (2340, -3110, "birch", 0.86), (2530, -2830, "linden", 0.90),                 (2493.9, -2961.0, "linden", 0.95), (2523.0, -2935.6, "linden", 0.92), (2523.0, -2969.4, "linden", 0.94),             ],
        },
        {
            "key": "ES", "id": "ks070_east_south", "name": "KS-070 East South Tennis / Pflanzenhof",
            "rect": (2300.0, 2600.0, -3500.0, -3150.0),
            "vert_cap": 53000, "pass2_cap": 28000, "prop_reserve": 8600, "sw_runs": 10, "connectors": 4,
            "dedupe": True,
            "sw_prio": ("Korbacher Strasse", "Obere Bornwiesenstrasse", "Am Steingarten",
                        "Eichenrodstrasse", "Im Flatich", "In den Steinern", "Wallensteinstrasse"),
            "bays": [
                {"corners": [(2325.04, -3249.78), (2326.12, -3255.08), (2328.71, -3254.55), (2327.64, -3249.26)], "bays": 1, "angle": 0, "colors": [(188, 190, 194)]},
                {"corners": [(2326.89, -3259.12), (2327.91, -3264.42), (2330.51, -3263.92), (2329.49, -3258.61)], "bays": 1, "angle": 0, "colors": [(34, 38, 46)]},
                {"corners": [(2329.16, -3270.90), (2330.19, -3276.20), (2332.79, -3275.70), (2331.76, -3270.40)], "bays": 1, "angle": 0, "colors": [(134, 36, 34)]},
                {"corners": [(2330.68, -3278.75), (2331.70, -3284.06), (2334.31, -3283.55), (2333.28, -3278.25)], "bays": 1, "angle": 0, "colors": [(36, 68, 122)]},
                {"corners": [(2332.20, -3286.61), (2333.22, -3291.91), (2335.82, -3291.41), (2334.80, -3286.11)], "bays": 1, "angle": 0, "colors": [(210, 206, 196)]},
                {"corners": [(2333.71, -3294.46), (2334.74, -3299.77), (2337.34, -3299.26), (2336.32, -3293.96)], "bays": 1, "angle": 0, "colors": [(60, 84, 62)]},
            ],
            "crosswalks": [(2427.1, -3374.7, 0.9794, -0.2018), (2419.0, -3293.3, 0.6982, -0.7159)],
            "find_bays": [(2470.0, -3360.0, 26.0), (2550.0, -3290.0, 26.0), (2370.0, -3420.0, 24.0)],
            "cars": [],
            "lean_cars": [((2370.7, -3367.6), -10.4, (168, 170, 174), "sedan"),
                          ((2398.7, -3365.4), -11.6, (128, 32, 30), "wagon")],
            "bus_stops": [],
            "benches": [((2378.8, -3303.3), 0.2)],
            "planters": [((2400.0, -3420.0), 0.0), ((2560.0, -3350.0), 0.4), ((2470.0, -3250.0), 0.2)],
            "bollards": [(2405.0, -3414.0), (2407.0, -3415.5)],
            "post_boxes": [],
            "lamps": [                 {"pts": [(2320.0, -3260.0), (2400.0, -3300.0), (2470.0, -3340.0)], "spacing": 52.0},                 {"pts": [(2540.0, -3420.0), (2532.0, -3470.0)], "spacing": 42.0},                 {"pts": [(2340.0, -3460.0), (2400.0, -3480.0), (2460.0, -3490.0)], "spacing": 52.0},             ],
            "signs": [((2536.0, -3418.0), 0.0, "Z274-30"), ((2437.9, -3389.3), 1.57, "Z274-30"),
                      ((2410.0, -3410.0), 0.0, "Z205")],
            "hedges": [((2440.0, -3404.0), (2452.0, -3408.0)), ((2470.0, -3430.0), (2484.0, -3432.0)),
                       ((2560.0, -3260.0), (2572.0, -3266.0)), ((2360.0, -3220.0), (2374.0, -3222.0))],
            "hedge_target": 3,
            "flower_beds": [(2305.05, -3320.21, -31.7), (2317.59, -3345.58, -31.7), (2343.43, -3360.84, -31.7)],
            "trees": 66, "seed": 70076, "tree_spacing": 9.8, "tree_inset": 9.0,
            "fixed_trees": [                 (2516, -3348, "linden", 0.88), (2564, -3382, "linden", 0.86), (2524, -3440, "oak", 0.90),                 (2350, -3300, "linden", 0.90), (2390, -3360, "birch", 0.88), (2480, -3480, "linden", 0.88),                 (2580, -3460, "linden", 0.86), (2420, -3200, "linden", 0.88),             ],
        },
    ]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = gt["sector"]["tiles"]
    subblocks = block_configs()

    by_key = {sb["key"]: [] for sb in subblocks}
    for b in gt["buildings"]:
        if not ok_cand(b):
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                by_key[sb["key"]].append(b)
                break
    # Cycle 3 seam stitching: buildings straddling a block boundary were clipped on the home side only,
    # leaving an open wall/notch at the seam. Append a clipped piece into each adjacent block when the
    # overlapping area is large enough to merit its own shell (SKIP the two hand-built hero structures,
    # which are bespoke single-block assets). build_shell() already clips to each block's rect.
    seam_min_area = {"W": 55.0, "N1": 40.0, "N2": 65.0, "S1": 45.0, "S2": 50.0, "EN": 40.0, "ES": 45.0}
    r_by_key = {sb["key"]: sb["rect"] for sb in subblocks}
    hero_ids = {"way/102200013"}
    for b in gt["buildings"]:
        if not ok_cand(b) or b.get("id") in hero_ids:
            continue
        poly = b.get("polygon_world") or b.get("hull_world") or []
        if len(poly) < 3:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        home = None
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                home = sb["key"]
                break
        if home is None:
            continue
        for sb in subblocks:
            k2 = sb["key"]
            if k2 == home:
                continue
            x0, x1, z0, z1 = sb["rect"]
            clipped = clip_poly_rect(poly, x0 + 0.05, x1 - 0.05, z0 + 0.05, z1 - 0.05)
            if len(clipped) >= 3 and abs(poly_signed_area(clipped)) >= seam_min_area.get(k2, 50.0):
                b2 = dict(b)
                b2["_seam_clone"] = True
                by_key[k2].append(b2)
    for k in by_key:
        by_key[k].sort(key=prio_key)
    church_rec = None
    for b in gt["buildings"]:
        if (b.get("name") or "") == "Klosterkirche":
            church_rec = b
            break

    registered_specs = []
    summary_rows = []
    for sb in subblocks:
        k = sb["key"]
        x0, x1, z0, z1 = sb["rect"]
        cands = [b for b in by_key[k] if not (church_rec is not None and b.get("id") == church_rec.get("id"))]
        # Cycle 3: deduplicate multiple GT rows sharing the exact same footprint polygon (keep highest-priority row)
        if sb.get("dedupe"):
            cands, n_dupes = dedupe_candidates(cands)
            print(f"[{sb['id']}] deduplicated {n_dupes} duplicate building candidates -> {len(cands)} unique")
        scene, n_blds, n_sw, n_trees = build_scene_for_block(sb, gt, cands, church_rec)
        if k == "N2" and church_rec is not None:
            n_blds += 1  # bespoke Klosterkirche
        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, report = scene.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False)
        hg = report.get("hard_gates") or {}
        print(f"[{sb['id']}] ok={ok} blds={n_blds}/{len(cands)} verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} "
              f"size={hg.get('size_mib')} road_hits={hg.get('road_hits')} lev={hg.get('max_levitation_m')} "
              f"curbs={n_sw} trees={len(report.get('tree_instances') or [])}")
        if not ok:
            print("  FAILURES:", hg.get("errors") or report.get("errors"))
        summary_rows.append((sb["id"], n_blds, len(cands), scene.mesh.triangle_count(), hg.get("size_mib"), ok))
        registered_specs.append({
            "scene": scene,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("Registered KS-070:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if isinstance(res, dict) and k in res})
    print("SUMMARY:", summary_rows)


if __name__ == "__main__":
    main()
