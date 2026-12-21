#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-063 -- Kirchditmold / Tram 4 & Zentrum (Tier 2) Cycle 4 Builder.

13 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  1.  ks063_west_nw            [2400,2570] x [-8250,-7675]   NW residential lanes & hillside
  2.  ks063_west_ne            [2570,2720] x [-8250,-7675]   Riedwiesen stop/stream, NE residential
  3.  ks063_west_sw            [2400,2570] x [-7675,-7100]   SW residential lanes
  4.  ks063_west_se            [2570,2720] x [-7675,-7100]   SE lanes & church west approach
  5.  ks063_north_edeka_w      [2720,3100] x [-8250,-8050]   EDEKA + Getraenkemarkt, Riedelstr. stop, Tankstellen
  6.  ks063_north_edeka_e      [3100,3350] x [-8250,-8050]   NE residential & garden quarter
  7.  ks063_zentrum_nw         [2720,3015] x [-8050,-7750]   Hero Kirche Kirchditmold + churchyard + Gemeindehaus
  8.  ks063_east_north_tram4   [3015,3175] x [-8050,-7750]   Tram 4 Kirche/Kirchplatz stops, Altes Schulhaus, KVG Tram
  9.  ks063_east_mid_n         [3175,3350] x [-8050,-7750]   Harleshaeuser Str. commercial spine & Niva quarter
  10. ks063_zentrum_sw         [2720,2900] x [-7750,-7400]   West village core / Wahlersaeuser lanes
  11. ks063_zentrum_s          [2900,3160] x [-7750,-7400]   Turnhalle, VfL Kassel, village core east
  12. ks063_east_south_tram4   [3160,3350] x [-7750,-7400]   Teichstrasse stop, Altes Pfarrhaus, east lanes
  13. ks063_south_sport        [2720,3350] x [-7400,-7100]   TSG, Herkulesstube, Umspannwerk, sports grounds
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict

try:
    import numpy as _np  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_Draw  # noqa: F401
    from PIL import ImageFont as _PIL_Font  # noqa: F401
except Exception:
    pass

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de, props, streets
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-063"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
OUT_DIR = os.path.join(ASSETS_DIR, "landmarks")

TILES = [[404, 383], [404, 384], [404, 385], [405, 383], [405, 384], [405, 385], [406, 383], [406, 384], [406, 385]]

VM = 35000  # default per-GLB vertex cap (compact shells + shared sign atlas + shared-vertex sidewalks keep <=2.20 MiB at >=448px)
SUB_BLOCKS = [
    {"key": "west_nw", "id": "ks063_west_nw", "name": "KS-063 West North-West Residential",
     "box": (2400.0, 2570.0, -8250.0, -7675.0), "detail_fn": "_details_west_nw"},
    {"key": "west_ne", "id": "ks063_west_ne", "name": "KS-063 West North-East & Riedwiesen Stop",
     "box": (2570.0, 2720.0, -8250.0, -7675.0), "detail_fn": "_details_west_ne"},
    {"key": "west_sw", "id": "ks063_west_sw", "name": "KS-063 West South-West Residential",
     "box": (2400.0, 2570.0, -7675.0, -7100.0), "detail_fn": "_details_west_sw"},
    {"key": "west_se", "id": "ks063_west_se", "name": "KS-063 West South-East Lanes",
     "box": (2570.0, 2720.0, -7675.0, -7100.0), "detail_fn": "_details_west_se"},
    {"key": "north_edeka_w", "id": "ks063_north_edeka_w", "name": "KS-063 North EDEKA & Riedelstrasse",
     "box": (2720.0, 3100.0, -8250.0, -8050.0), "detail_fn": "_details_north_edeka_w"},
    {"key": "north_edeka_e", "id": "ks063_north_edeka_e", "name": "KS-063 North-East Garden Quarter",
     "box": (3100.0, 3350.0, -8250.0, -8050.0), "detail_fn": "_details_north_edeka_e"},
    {"key": "zentrum_nw", "id": "ks063_zentrum_nw", "name": "KS-063 Kirche Kirchditmold & Churchyard",
     "box": (2720.0, 3015.0, -8050.0, -7750.0), "detail_fn": "_details_zentrum_nw"},
    {"key": "east_north_tram4", "id": "ks063_east_north_tram4", "name": "KS-063 Tram 4 Kirchplatz & KVG Tram Car",
     "box": (3015.0, 3175.0, -8050.0, -7750.0), "detail_fn": "_details_east_north"},
    {"key": "east_mid_n", "id": "ks063_east_mid_n", "name": "KS-063 East North Harleshaeuser Quarter",
     "box": (3175.0, 3350.0, -8050.0, -7750.0), "detail_fn": "_details_east_mid_n"},
    {"key": "zentrum_sw", "id": "ks063_zentrum_sw", "name": "KS-063 Zentrum South-West Village Lanes",
     "box": (2720.0, 2900.0, -7750.0, -7400.0), "detail_fn": "_details_zentrum_sw"},
    {"key": "zentrum_s", "id": "ks063_zentrum_s", "name": "KS-063 Zentrum South Turnhalle & VfL",
     "box": (2900.0, 3160.0, -7750.0, -7400.0), "detail_fn": "_details_zentrum_s"},
    {"key": "east_south_tram4", "id": "ks063_east_south_tram4", "name": "KS-063 East South Teichstrasse",
     "box": (3160.0, 3350.0, -7750.0, -7400.0), "detail_fn": "_details_east_south"},
    {"key": "south_sport", "id": "ks063_south_sport", "name": "KS-063 South Sports & School",
     "box": (2720.0, 3350.0, -7400.0, -7100.0), "detail_fn": "_details_south_sport"},
]

# Lean housing palette: 3 Poly Haven plasters + 3 zero-KB solid tints + red brick (only for main streets)
WALL_MATS_LIGHT = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "PlasterOchreDE", "PlasterRoseDE", "PlasterSageDE",
    "plaster_warm_de", "plaster_cream_de", "brick_red_de",
]

# Authentic German/Kirchditmold shopfront signage (pseudo-shopfronts for commercial spines)
SHOP_PSEUDO_NAMES = [
    "BAECKEREI HILDENBRAND", "METZGEREI KRAUSE", "APOTHEKE AM KIRCHPLATZ",
    "BLUMENHAUS FLORA", "KONDITOREI WOLF", "OPTIK SCHMIDTHENN",
    "FRISEUR SALON EVA", "CAFE AM TURM", "BUCHHANDLUNG DIETERICH",
    "SPORT SCHMIDT", "REISEBUERO KASSEL", "MODEHAUS ELKE",
    "RADHAUS NORDE", "HANDARBEITEN KIRCHDITMOLD", "BACKHAUS MARKUS",
    "HEIDEHOF BAUERNMARKT", "SCHMANDDIBBEN", "EDELWEISS TRAVEL",
    "HEINRICH MUELLER EBIKES", "SECONDENZA", "ALBERT BECK", "PRAXIS DR VOGEL",
    "TEXTILPFLEGE REINHARDT", "FUSSORTHOPAEDIE KASSEL", "HOFMANN ELEKTRO",
    "MALERBETRIEB WAGNER", "KANZLEI BECKER", "FITNESS STUDIO KIRCHDITMOLD",
    "STEUERBUERO LINDEN", "TIERARZTPRAXIS AM HANG", "AUTOHAUS NORDKASSEL",
    "WEINHANDLUNG ROTERKOPF",
]
SHOP_PSEUDO = ["BAECKEREI", "APOTHEKE", "BLUMENHAUS", "KONDITOREI", "OPTIK", "FRISEUR", "CAFE", "SPORT", "MODEHAUS", "BUCHHANDLUNG"]

# Brand colours (bg_rgb, fg_rgb) for crisp TrueType shop fascia signs
BRAND_SIGN_COLORS = {
    "EDEKA": ((248, 214, 30), (196, 20, 28)),
    "EDEKA GETRAENKEMARKT": ((248, 214, 30), (196, 20, 28)),
    "NIVA HOME CONCEPT": ((24, 26, 30), (244, 240, 230)),
    "REWE NAHKAUF": ((28, 98, 56), (250, 246, 236)),
    "BACKHAUS MARKUS": ((92, 52, 24), (250, 238, 210)),
    "ALBERT BECK": ((204, 22, 28), (252, 250, 246)),
    "HEIDEHOF BAUERNMARKT": ((36, 86, 42), (248, 244, 224)),
    "COMPUTER EXTRA": ((22, 58, 128), (250, 250, 252)),
    "SCHMANDDIBBEN": ((40, 42, 48), (238, 220, 150)),
    "APEL": ((186, 24, 28), (252, 250, 244)),
    "MELDAU COMPUTER": ((24, 52, 118), (250, 250, 250)),
    "EDELWEISS": ((34, 74, 142), (250, 248, 236)),
    "HEINRICH MUELLER EBIKES": ((26, 28, 32), (238, 196, 40)),
    "ALLTOURS REISECENTER": ((216, 36, 34), (252, 252, 250)),
    "SECONDENZA": ((48, 36, 32), (244, 232, 212)),
    "BAECKEREI HILDENBRAND": ((96, 56, 24), (250, 240, 214)),
    "METZGEREI KRAUSE": ((182, 22, 28), (252, 250, 246)),
    "APOTHEKE AM KIRCHPLATZ": ((186, 20, 24), (252, 250, 246)),
    "BLUMENHAUS FLORA": ((28, 104, 58), (252, 248, 240)),
    "KONDITOREI WOLF": ((242, 232, 212), (88, 48, 28)),
    "OPTIK SCHMIDTHENN": ((24, 42, 86), (250, 252, 252)),
    "FRISEUR SALON EVA": ((112, 34, 76), (250, 244, 246)),
    "CAFE AM TURM": ((52, 34, 24), (244, 224, 176)),
    "BUCHHANDLUNG DIETERICH": ((28, 64, 48), (248, 240, 216)),
    "SPORT SCHMIDT": ((22, 46, 112), (250, 250, 250)),
    "REISEBUERO KASSEL": ((16, 108, 152), (252, 252, 252)),
    "MODEHAUS ELKE": ((34, 30, 36), (242, 224, 198)),
    "RADHAUS NORDE": ((208, 54, 22), (252, 250, 248)),
    "HEIDEHOF": ((36, 86, 42), (248, 244, 224)),
    "KIRCHDITMOLD": ((30, 56, 42), (244, 238, 220)),
}

# filled in build_all: list of (x0,x1,z0,z1) bboxes of GT buildings & the church polygon
_BLD_BOXES: list[tuple[float, float, float, float]] = []
_BLD_POLYS: list[tuple[float, float, float, float, list[tuple[float, float]]]] = []
_GT_POLYS_S: list[tuple[float, float, float, float, list[tuple[float, float]]]] = []
_FSB_BOX_S: list[tuple[float, float, float, float, dict]] = []
_FSB_COV_S: set[int] = set()
_BIG_BLD_POLYS: list[list[tuple[float, float]]] = []
_CHURCH_POLY: list[tuple[float, float]] = []

# Churchyard perimeter polygon (CCW in world XZ) matching the wall enclosure around Kirche Kirchditmold
_CHURCHYARD_POLY: list[tuple[float, float]] = [
    (2964.0, -7847.0), (2978.0, -7844.0), (2994.0, -7839.5), (2996.0, -7838.0),
    (3006.0, -7834.0), (3006.0, -7814.0), (2997.5, -7809.8), (2993.6, -7811.3),
    (2986.0, -7813.5), (2975.0, -7817.0), (2958.5, -7821.0), (2956.6, -7832.5),
    (2956.0, -7840.0),
]


# ---------------------------------------------------------------------------
# Basic helpers
# ---------------------------------------------------------------------------

def _glb_path(eid: str) -> str:
    return os.path.join(OUT_DIR, f"{eid}.glb")


def _poly_signed_area(pts) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    return list(reversed(pts)) if _poly_signed_area(pts) > 0 else list(pts)


def _clean_poly(pts, eps=0.35, max_pts=12):
    cl = []
    for p in pts:
        x, z = float(p[0]), float(p[1])
        if not cl or math.hypot(x - cl[-1][0], z - cl[-1][1]) > eps:
            cl.append((x, z))
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1):
            inside = not inside
    return inside


def _in_church(x, z, pad=0.0):
    if not _CHURCH_POLY:
        return False
    if pad <= 0.0:
        return _point_in_poly(x, z, _CHURCH_POLY)
    for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad), (pad * 0.7, pad * 0.7),
                   (-pad * 0.7, pad * 0.7), (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if _point_in_poly(x + dx, z + dz, _CHURCH_POLY):
            return True
    return False


def _in_bld(x, z, pad=0.35):
    for (x0, x1, z0, z1) in _BLD_BOXES:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    for poly in _BIG_BLD_POLYS:
        if _point_in_poly(x, z, poly):
            return True
        for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
            if _point_in_poly(x + ox, z + oz, poly):
                return True
    return False


def _dist_point_seg(px, pz, a, b):
    ax, az = a
    bx, bz = b
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-12:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def _in_bld_exact(x, z, pad=0.05):
    """Exact rotated-footprint building collision check (avoids AABB overhang blocking sidewalks on curved lanes)."""
    for (x0, x1, z0, z1, poly) in _BLD_POLYS:
        if x < x0 - pad or x > x1 + pad or z < z0 - pad or z > z1 + pad:
            continue
        if pad <= 0.0:
            if _point_in_poly(x, z, poly):
                return True
        else:
            if _point_in_poly(x, z, poly):
                return True
            n = len(poly)
            for i in range(n):
                if _dist_point_seg(x, z, poly[i], poly[(i + 1) % n]) <= pad:
                    return True
    for poly in _BIG_BLD_POLYS:
        if _point_in_poly(x, z, poly):
            return True
        for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
            if _point_in_poly(x + ox, z + oz, poly):
                return True
    return False


def _covers_asphalt(scene: MapScene, x: float, z: float, pad: float = 0.55) -> bool:
    if scene.is_asphalt(x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if scene.is_asphalt(x + ox, z + oz):
            return True
    return False


def _bed_y(sc: MapScene, x: float, z: float, default=None):
    """Exact local bed elevation: asphalt exact, else highest road/paving/sett hit, else ground_y."""
    if sc.is_asphalt(x, z):
        return sc.road_y(x, z)
    hits = sc.fsb.hits_at(x, z)
    ys = [float(y) for m, y, _ in hits if int(m) in (0, 2, 3, 7, 10)]
    if ys:
        return max(ys)
    return sc.ground_y(x, z) if default is None else float(default)


def _has_road(sc: MapScene, x: float, z: float) -> bool:
    for m, _, _ in sc.fsb.hits_at(x, z):
        if int(m) in (0, 2, 3):
            return True
    return False


def _clear_spot(sc: MapScene, wx: float, wz: float, pad=1.0, r_try=3.5, need_bld_clear=True):
    for r in (0.0, 0.8, 1.6, 2.4, r_try):
        for ang in range(0, 360, 45):
            tx = wx + math.cos(math.radians(ang)) * r
            tz = wz + math.sin(math.radians(ang)) * r
            if _covers_asphalt(sc, tx, tz, pad=pad):
                continue
            if need_bld_clear and _in_bld(tx, tz, pad=0.25):
                continue
            if _in_church(tx, tz, pad=0.4):
                continue
            return tx, tz
    return None


# ---------------------------------------------------------------------------
# World-space / oriented geometry helpers
# ---------------------------------------------------------------------------

def _add_box_local_rot(scene: MapScene, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float,
                       yaw_rad: float, mat: str, uv_scale: float | None = None, skip_bottom: bool = False):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return scene.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz); b1 = w2l(hx, -hy, -hz); b2 = w2l(hx, -hy, hz); b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz); t1 = w2l(hx, hy, -hz); t2 = w2l(hx, hy, hz); t3 = w2l(-hx, hy, hz)
    scene.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale)
    if not skip_bottom:
        scene.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _quad_world(sc: MapScene, pts_w, mat, want_normal=None, force_up=False, uv_rect=None, uv_scale=None, smooth=False):
    loc = [sc.to_local(*p) for p in pts_w]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if want_normal is not None:
        lw = (want_normal[0], -want_normal[2], want_normal[1])
        if nx * lw[0] + ny * lw[1] + nz * lw[2] < 0.0:
            loc = loc[::-1]
    elif force_up and nz < 0.0:
        loc = loc[::-1]
    idxs = [sc.mesh.add_vert(*p) for p in loc]
    if uv_rect is not None:
        u0r, v0r, u1r, v1r = uv_rect
        uvs = [(u0r, v0r), (u1r, v0r), (u1r, v1r), (u0r, v1r)]
    else:
        us = uv_scale if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
        w = math.sqrt((loc[1][0] - loc[0][0]) ** 2 + (loc[1][1] - loc[0][1]) ** 2 + (loc[1][2] - loc[0][2]) ** 2) * us
        h = math.sqrt((loc[3][0] - loc[0][0]) ** 2 + (loc[3][1] - loc[0][1]) ** 2 + (loc[3][2] - loc[0][2]) ** 2) * us
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _add_cylinder_world_m(scene: MapScene, wx, wy0, wz, r0, wy1, r1, mat, segs=8):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    cx_l, cz_l = wx - ax, -(wz - az)
    y0_l, y1_l = wy0 - ay, wy1 - ay
    a_pts, b_pts = [], []
    for i in range(segs):
        ang = (i / segs) * 2.0 * math.pi
        a_pts.append((cx_l + r0 * math.cos(ang), cz_l + r0 * math.sin(ang), y0_l))
        b_pts.append((cx_l + r1 * math.cos(ang), cz_l + r1 * math.sin(ang), y1_l))
    for i in range(segs):
        j = (i + 1) % segs
        scene.mesh.add_quad_auto_uv(a_pts[i], a_pts[j], b_pts[j], b_pts[i], mat)
    top_c = (cx_l, cz_l, y1_l)
    for i in range(segs):
        j = (i + 1) % segs
        scene.mesh.add_tri_world(b_pts[i], b_pts[j], top_c, mat)


def _face_from_world(p0, p1, cx0, cz0):
    p0x, p0z = float(p0[0]), float(p0[-1])
    p1x, p1z = float(p1[0]), float(p1[-1])
    dx, dz = p1x - p0x, p1z - p0z
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    mx, mz = (p0x + p1x) * 0.5, (p0z + p1z) * 0.5
    if nx * (mx - cx0) + nz * (mz - cz0) < 0.0:
        p0x, p0z, p1x, p1z = p1x, p1z, p0x, p0z
        ux, uz = -ux, -uz
        nx, nz = -nx, -nz
    return {"p0": (p0x, p0z), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}


def _face_quad(sc: MapScene, fr, u0, u1, y0, y1, d, mat, uv_rect=None, uv_scale=None):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dep):
        return (p0x + ux * u + nx * dep, y, p0z + uz * u + nz * dep)

    la = sc.to_local(*pt(u0, y0, d))
    lb = sc.to_local(*pt(u1, y0, d))
    lc = sc.to_local(*pt(u1, y1, d))
    ld = sc.to_local(*pt(u0, y1, d))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if uv_rect is not None:
        u0r, v0r, u1r, v1r = uv_rect
    else:
        us = uv_scale if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
        w = max(0.01, (u1 - u0) * us)
        h = max(0.01, (y1 - y0) * us)
        u0r, v0r, u1r, v1r = 0.0, 0.0, w, h
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = [(u0r, v0r), (u1r, v0r), (u1r, v1r), (u0r, v1r)]
    else:
        pts = (lb, la, ld, lc)
        uvs = [(u1r, v0r), (u0r, v0r), (u0r, v1r), (u1r, v1r)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs)



def _emit_canopy_fast(sc: MapScene, fr, uc, y, w=1.65, proj=0.85):
    """Slim German residential entrance canopy: sloped top slab + underside + fascia cheeks + 2 brackets (~16 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, yy, dep):
        return (p0x + ux * u + nx * dep, yy, p0z + uz * u + nz * dep)

    u0, u1 = uc - w * 0.5, uc + w * 0.5
    t = 0.075
    wn_up = (nx * 0.85, 1.0, nz * 0.85)
    _quad_world(sc, [pt(u0, y + 0.14, 0.03), pt(u1, y + 0.14, 0.03), pt(u1, y, proj), pt(u0, y, proj)],
                "DarkMetalFrameDE", want_normal=wn_up, uv_scale=0.5)
    _quad_world(sc, [pt(u0, y + 0.14 - t, 0.03), pt(u1, y + 0.14 - t, 0.03), pt(u1, y - t, proj), pt(u0, y - t, proj)],
                "wood_bench_de", want_normal=(nx * 0.85, -1.0, nz * 0.85), uv_scale=0.5)
    _quad_world(sc, [pt(u0, y - t, proj), pt(u1, y - t, proj), pt(u1, y, proj), pt(u0, y, proj)],
                "DarkMetalFrameDE", want_normal=(nx, 0.0, nz), uv_scale=0.5)
    for uu in (u0, u1):
        _quad_world(sc, [pt(uu, y + 0.14, 0.03), pt(uu, y, proj), pt(uu, y - t, proj), pt(uu, y + 0.14 - t, 0.03)],
                    "DarkMetalFrameDE", want_normal=(ux if uu == u0 else -ux, 0.0, uz if uu == u0 else -uz), uv_scale=0.5)

def _emit_window_fast(sc: MapScene, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    # frame backing quad (slightly oversized, proud)
    _face_quad(sc, fr, u0 - 0.075, u1 + 0.075, wy0 - 0.075, wy0 + wh + 0.075, 0.022, frame_mat)
    # glass pane proud of frame
    _face_quad(sc, fr, u0, u1, wy0, wy0 + wh, 0.040, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    if style in ("casement", "main"):
        um = (u0 + u1) * 0.5
        _face_quad(sc, fr, um - 0.032, um + 0.032, wy0, wy0 + wh, 0.050, frame_mat)
    if style == "raffstore":
        _face_quad(sc, fr, u0, u1, wy0 + wh * 0.78, wy0 + wh, 0.052, "RedSteelDE")
    if style == "main":
        _face_quad(sc, fr, u0 - 0.11, u1 + 0.11, wy0 - 0.105, wy0 - 0.062, 0.070, frame_mat)
    elif style == "casement":
        _face_quad(sc, fr, u0 - 0.09, u1 + 0.09, wy0 - 0.10, wy0 - 0.065, 0.062, frame_mat)


def _emit_church_window(sc: MapScene, fr, uc, y0, ww, wh, frame_mat="SandstoneTrimDE"):
    """Tall classicist round-arched window with sandstone surround, mullions & glass."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    arch_h = min(ww * 0.52, 1.25)
    body_h = max(1.0, wh - arch_h)
    # Sandstone vertical surrounds & sill
    _face_quad(sc, fr, u0 - 0.34, u0, y0 - 0.28, y0 + body_h, 0.060, frame_mat)
    _face_quad(sc, fr, u1, u1 + 0.34, y0 - 0.28, y0 + body_h, 0.060, frame_mat)
    _face_quad(sc, fr, u0 - 0.40, u1 + 0.40, y0 - 0.34, y0 - 0.10, 0.085, frame_mat)
    # Glass body
    _face_quad(sc, fr, u0, u1, y0, y0 + body_h, 0.075, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Rounded arch (2 segments) backing + glass
    n_seg = 2
    ang_pts = [math.pi * (i / n_seg) for i in range(n_seg + 1)]
    for pass_i, (d_dep, margin, mat, uvr) in enumerate((
        (0.060, 0.30, frame_mat, None),
        (0.078, 0.0, "THA7WindowAtlasDE", (0.05, 0.05, 0.45, 0.95)),
    )):
        for i in range(n_seg):
            a0, a1 = ang_pts[i], ang_pts[i + 1]
            # endpoints on left/right arcs
            hl0 = math.cos(a0) * (ww * 0.5 + margin)
            hl1 = math.cos(a1) * (ww * 0.5 + margin)
            y_a = y0 + body_h + math.sin(a0) * (arch_h + margin * 0.9)
            y_b = y0 + body_h + math.sin(a1) * (arch_h + margin * 0.9)
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]

            def pt(u, y):
                return (p0x + ux * u + nx * d_dep, y, p0z + uz * u + nz * d_dep)

            pts_w = [pt(uc - hl0, y_a), pt(uc + hl0, y_a), pt(uc + hl1, y_b), pt(uc - hl1, y_b)]
            loc = [sc.to_local(*p) for p in pts_w]
            e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
            e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            if cnx * nx + cny * (-nz) >= 0.0:
                lp, uvs = loc, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
            else:
                lp, uvs = [loc[1], loc[0], loc[3], loc[2]], [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
            if uvr is not None:
                ua, va, ub, vb = uvr
                uvs = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lp], mat, uvs=uvs)
    # Tracery mullion & transom
    um = uc
    _face_quad(sc, fr, um - 0.075, um + 0.075, y0, y0 + body_h + arch_h * 0.62, 0.095, frame_mat)
    _face_quad(sc, fr, u0, u1, y0 + body_h * 0.64, y0 + body_h * 0.64 + 0.16, 0.090, frame_mat)


def _emit_belfry_opening(sc: MapScene, fr, uc, y0, w, h, frame_mat="SandstoneTrimDE"):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    _face_quad(sc, fr, u0 - 0.30, u1 + 0.30, y0 - 0.28, y0 + h + 0.25, 0.055, frame_mat)
    _face_quad(sc, fr, u0, u1, y0, y0 + h, 0.078, "plinth_dark_de")
    n_sl = 6
    for i in range(1, n_sl):
        yy = y0 + h * i / n_sl
        _face_quad(sc, fr, u0 - 0.05, u1 + 0.05, yy - 0.065, yy + 0.065, 0.095, "DarkMetalFrameDE")
    _face_quad(sc, fr, uc - 0.085, uc + 0.085, y0, y0 + h, 0.10, frame_mat)


def _emit_disc_face(sc: MapScene, cx, cy, cz, nx, nz, r, mat, segs=14, d=0.08):
    # horizontal tangent vector t = (-nz, nx) in XZ
    tx, tz = -nz, nx
    nl = (nx, -nz, 0.0)
    center_w = (cx + nx * d, cy, cz + nz * d)
    lc = sc.to_local(*center_w)
    ring = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        wpt = (center_w[0] + tx * math.cos(a) * r, center_w[1] + math.sin(a) * r, center_w[2] + tz * math.cos(a) * r)
        ring.append(sc.to_local(*wpt))
    for i in range(segs):
        j = (i + 1) % segs
        p0, p1 = ring[i], ring[j]
        e1 = (p0[0] - lc[0], p0[1] - lc[1], p0[2] - lc[2])
        e2 = (p1[0] - lc[0], p1[1] - lc[1], p1[2] - lc[2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if n[0] * nl[0] + n[1] * nl[1] + n[2] * nl[2] >= 0.0:
            sc.mesh.add_tri_world(lc, p0, p1, mat)
        else:
            sc.mesh.add_tri_world(lc, p1, p0, mat)


def _emit_clock(sc: MapScene, cx, cy, cz, nx, nz, r=1.25):
    _emit_disc_face(sc, cx, cy, cz, nx, nz, r * 1.13, "DarkMetalFrameDE", segs=16, d=0.055)
    _emit_disc_face(sc, cx, cy, cz, nx, nz, r, "ClockFaceDE", segs=16, d=0.080)
    tx, tz = -nz, nx
    for ang, length, width in ((math.radians(55.0), r * 0.48, 0.11), (math.radians(-30.0), r * 0.70, 0.085)):
        # hand in face plane
        ca, sa = math.cos(ang), math.sin(ang)
        # in-plane perpendicular (toward +Y for angle 0)
        px_perp_x = -sa * tx
        px_perp_z = -sa * tz
        px_perp_y = ca
        hx0 = cx + tx * ca * 0.0 + nx * 0.10
        hz0 = cz + tz * ca * 0.0 + nz * 0.10
        a_w = (hx0 + tx * ca * 0.0, cy + 0.0, hz0)
        b_w = (cx + nx * 0.10 + tx * ca * length, cy + sa * length, cz + nz * 0.10 + tz * ca * length)
        pts = [
            (a_w[0] + px_perp_x * width, a_w[1] + px_perp_y * width, a_w[2] + px_perp_z * width),
            (b_w[0] + px_perp_x * width, b_w[1] + px_perp_y * width, b_w[2] + px_perp_z * width),
            (b_w[0] - px_perp_x * width, b_w[1] - px_perp_y * width, b_w[2] - px_perp_z * width),
            (a_w[0] - px_perp_x * width, a_w[1] - px_perp_y * width, a_w[2] - px_perp_z * width),
        ]
        _quad_world(sc, pts, "ClockHandDE", want_normal=(nx, 0.0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _emit_shopfront_fast(sc: MapScene, fr, y_bot, floor_h, eave_y, sign_text, idx):
    L = fr["L"]
    if L < 4.6:
        return False
    m = max(0.32, min(0.75, L * 0.07))
    u0, u1 = m, L - m
    if u1 - u0 < 3.2:
        return False
    gh = min(3.35, max(2.45, floor_h * 1.08))
    if gh > (eave_y - y_bot) - 0.45:
        gh = max(2.15, (eave_y - y_bot) - 0.45)
    y0 = y_bot + 0.12
    y1 = y_bot + gh - 0.66
    if y1 - y0 < 1.3:
        return False
    fmat = "DarkMetalFrameDE"
    # dark frame backing
    _face_quad(sc, fr, u0 - 0.08, u1 + 0.08, y0 - 0.12, y1 + 0.14, 0.030, fmat)
    npan = max(2, min(5, int(round((u1 - u0) / 2.25))))
    step = (u1 - u0) / npan
    gap = 0.14
    for k in range(npan):
        pa = u0 + k * step + gap * 0.5
        pb = u0 + (k + 1) * step - gap * 0.5
        _face_quad(sc, fr, pa, pb, y0, y1, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        if y1 - y0 > 1.9:
            ym = y0 + (y1 - y0) * 0.72
            _face_quad(sc, fr, pa, pb, ym - 0.045, ym + 0.045, 0.055, fmat)
    # base kickplate
    _face_quad(sc, fr, u0 - 0.06, u1 + 0.06, y_bot - 0.02, y0 - 0.12, 0.060, "plinth_dark_de")
    # fascia with sign texture
    fy0 = y1 + 0.22
    fy1 = min(y_bot + gh + 0.02, fy0 + 0.62)
    if fy1 - fy0 > 0.26 and sign_text:
        key, uvr = _shop_sign_uv_rect(sc, sign_text)
        _face_quad(sc, fr, u0 - 0.10, u1 + 0.10, fy0 - 0.02, fy1 + 0.02, 0.072, fmat)
        if key and uvr:
            _face_quad(sc, fr, u0 - 0.04, u1 + 0.04, fy0 + 0.04, fy1 - 0.04, 0.090, key, uv_rect=uvr)
    # fabric awning (sloped top + front valance)
    if idx % 3 != 2:
        amat = ["RedSteelDE", "AwnGreenDE", "AwnBlueDE", "AwnOchreDE", "AwnCreamDE"][idx % 5]
        aw_y = fy0 + 0.06
        aw_d = 0.90
        aw_drop = 0.36
        aw_u0, aw_u1 = u0 + 0.18, u1 - 0.18
        if aw_u1 - aw_u0 > 1.8 and abs(fr["nx"]) > -2:
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]

            def wp(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            t0 = wp(aw_u0, aw_y, 0.06); t1 = wp(aw_u1, aw_y, 0.06)
            f0 = wp(aw_u0, aw_y - aw_drop, aw_d); f1 = wp(aw_u1, aw_y - aw_drop, aw_d)
            # top surface (double sided via opposite quad? add top + bottom)
            _quad_world(sc, [t0, t1, f1, f0], amat, force_up=True)
            # front valance
            v0 = wp(aw_u0, aw_y - aw_drop - 0.16, aw_d); v1 = wp(aw_u1, aw_y - aw_drop - 0.16, aw_d)
            _quad_world(sc, [v0, v1, f1, f0], amat, want_normal=(nx, 0.0, nz))
    return True


def _add_chimney(sc: MapScene, wx, wz, top_y, mat, h=1.15, sx=0.62, sz=0.62):
    if _covers_asphalt(sc, wx, wz, pad=0.2):
        return
    _add_box_local_rot(sc, wx, top_y - h * 0.5 + 0.25, wz, sx, h, sz, 0.0, mat)
    _add_box_local_rot(sc, wx, top_y + 0.30, wz, sx + 0.16, 0.14, sz + 0.16, 0.0, "plinth_dark_de")


# ---------------------------------------------------------------------------
# Hero Kirche Kirchditmold (classicist Saalkirche by S. L. du Ry, 1792, 43.2 m)
# ---------------------------------------------------------------------------

def _add_kirche_kirchditmold(sc: MapScene, tree_cands: list):
    CX, CZ = 2984.1, -7826.3
    yaw = math.radians(-20.4)
    c, s = math.cos(yaw), math.sin(yaw)

    def W(lx, ly, lz):
        return (CX + lx * c + lz * s, ly, CZ - lx * s + lz * c)

    def lbox(lcx, lcz, y0, y1, sx, sz, mat, uv_scale=None, skip_bottom=False, yaw_off=0.0):
        wx = CX + lcx * c + lcz * s
        wz = CZ - lcx * s + lcz * c
        _add_box_local_rot(sc, wx, 0.5 * (y0 + y1), wz, sx, y1 - y0, sz, yaw + yaw_off, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)

    poly = list(_CHURCH_POLY)
    gy = min(sc.ground_y(px, pz) for px, pz in poly) if poly else sc.ground_y(CX, CZ)
    base = gy - 1.8

    # --- Nave body: local x -11..26.4, z -8.8..8.7
    nx0, nx1, nz0, nz1 = -11.0, 26.4, -8.8, 8.7
    cxn, czn = 0.5 * (nx0 + nx1), 0.5 * (nz0 + nz1)
    Ln, Wn = nx1 - nx0, nz1 - nz0
    eave = gy + 12.6
    ridge_y = gy + 19.2
    lbox(cxn, czn, base, eave, Ln, Wn, "plaster_cream_de", uv_scale=0.25, skip_bottom=True)

    # Sandstone plinth course around nave (proud 0.12m, 1.5m high)
    for sgn, lzz in ((-1, nz0 - 0.02), (1, nz1 + 0.02)):
        lbox(cxn, lzz, gy - 0.5, gy + 1.15, Ln + 0.26, 0.24, "SandstoneTrimDE")
    for lxx in (nx0 - 0.02, nx1 + 0.02):
        lbox(lxx, czn, gy - 0.5, gy + 1.15, 0.24, Wn + 0.26, "SandstoneTrimDE")
    # Eaves cornice band
    lbox(cxn, nz0 - 0.10, eave - 0.48, eave + 0.04, Ln + 0.42, 0.40, "SandstoneTrimDE")
    lbox(cxn, nz1 + 0.10, eave - 0.48, eave + 0.04, Ln + 0.42, 0.40, "SandstoneTrimDE")
    lbox(nx0 - 0.10, czn, eave - 0.48, eave + 0.04, 0.40, Wn + 0.34, "SandstoneTrimDE")
    lbox(nx1 + 0.10, czn, eave - 0.48, eave + 0.04, 0.40, Wn + 0.34, "SandstoneTrimDE")

    # Nave roof slopes with 0.55m overhang
    ov = 0.55
    zN = nz0 - ov
    zS = nz1 + ov
    xW = nx0 - ov
    xE = nx1 + ov
    # slope north (zN -> ridge z=czn)
    _quad_world(sc, [W(xW, eave, zN), W(xE, eave, zN), W(xE, ridge_y, czn), W(xW, ridge_y, czn)], "roof_slate_de", force_up=True, uv_scale=0.35)
    _quad_world(sc, [W(xE, eave, zS), W(xW, eave, zS), W(xW, ridge_y, czn), W(xE, ridge_y, czn)], "roof_slate_de", force_up=True, uv_scale=0.35)
    # gable triangles west & east (plaster)
    for gx, nsign in ((nx0, -1.0), (nx1, 1.0)):
        pL = sc.to_local(*W(gx, eave, nz0))
        pR = sc.to_local(*W(gx, eave, nz1))
        pM = sc.to_local(*W(gx, ridge_y, czn))
        # normal outward along local x: want_normal world = (c*nsign, 0, -s*nsign)
        wn = (c * nsign, 0.0, -s * nsign)
        e1 = (pR[0] - pL[0], pR[1] - pL[1], pR[2] - pL[2])
        e2 = (pM[0] - pL[0], pM[1] - pL[1], pM[2] - pL[2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        lw = (wn[0], -wn[2], wn[1])
        pts = (pL, pR, pM) if (n[0] * lw[0] + n[1] * lw[1] + n[2] * lw[2] >= 0) else (pL, pM, pR)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "plaster_cream_de", uvs=[(0.0, 0.0), (Wn * 0.5, 0.0), (Wn * 0.25, (ridge_y - eave) * 0.5)])
    # roof ridge cap & eave gutters
    lbox(cxn, czn, ridge_y - 0.10, ridge_y + 0.16, Ln + 1.1, 0.34, "GalvSteelDE")
    lbox(cxn, zN, eave - 0.12, eave + 0.02, Ln + 1.0, 0.16, "GalvSteelDE")
    lbox(cxn, zS, eave - 0.12, eave + 0.02, Ln + 1.0, 0.16, "GalvSteelDE")

    # --- Pilasters / buttresses at bay divisions on N & S long walls
    pil_xs = [-10.55, -3.35, 3.85, 11.05, 18.25, 25.9]
    for lx in pil_xs:
        for lzz, sgn in ((nz0, -1.0), (nz1, 1.0)):
            lbox(lx, lzz + sgn * 0.22, gy - 0.2, eave - 0.35, 0.84, 0.48, "SandstoneTrimDE")
            # sloped stone weather cap
            lbox(lx, lzz + sgn * 0.32, eave - 0.42, eave - 0.10, 0.98, 0.66, "SandstoneTrimDE")
    # corner quoins on nave corners
    for lx in (nx0 + 0.1, nx1 - 0.1):
        for lzz in (nz0 + 0.1, nz1 - 0.1):
            lbox(lx, lzz, gy + 0.6, eave - 0.1, 0.78, 0.78, "SandstoneTrimDE")

    # --- Tall classicist round-arched windows on N & S long walls (5 bays)
    win_xs = [-6.95, 0.25, 7.45, 14.65, 21.95]
    fr_n = _face_from_world(W(nx0, 0, nz0), W(nx1, 0, nz0), CX, CZ)
    fr_s = _face_from_world(W(nx0, 0, nz1), W(nx1, 0, nz1), CX, CZ)
    for fr in (fr_n, fr_s):
        for lx in win_xs:
            # u coordinate along face
            p_lx = W(lx, 0, 0)
            u = (p_lx[0] - fr["p0"][0]) * fr["ux"] + (p_lx[2] - fr["p0"][1]) * fr["uz"]
            _emit_church_window(sc, fr, u, gy + 4.35, 2.35, 6.95)
    # East wall large arched window + oculus
    fr_e = _face_from_world(W(nx1, 0, nz0), W(nx1, 0, nz1), CX, CZ)
    _emit_church_window(sc, fr_e, fr_e["L"] * 0.5, gy + 4.6, 3.0, 6.5)
    # small arched upper gable window east
    _emit_church_window(sc, fr_e, fr_e["L"] * 0.5, gy + 12.0, 1.4, 2.6)
    # west gable upper (above nave roof behind tower) skip

    # --- West tower: local x -17.9..-11.0, z -4.5..4.2
    tx0, tx1, tz0, tz1 = -17.9, -11.0, -4.5, 4.2
    tcx, tcz = 0.5 * (tx0 + tx1), 0.5 * (tz0 + tz1)
    tw_x, tw_z = (tx1 - tx0) + 0.22, (tz1 - tz0) + 0.22
    # plinth + shaft
    lbox(tcx, tcz, base, gy + 1.35, tw_x + 0.42, tw_z + 0.42, "SandstoneTrimDE")
    shaft_top = gy + 25.8
    lbox(tcx, tcz, gy + 0.9, shaft_top, tw_x, tw_z, "plaster_cream_de", uv_scale=0.25, skip_bottom=True)
    # sandstone corner quoins full height
    for ox in (-1, 1):
        for oz in (-1, 1):
            lbox(tcx + ox * (tw_x * 0.5 - 0.05), tcz + oz * (tw_z * 0.5 - 0.05), gy + 1.1, shaft_top - 0.2, 0.82, 0.82, "SandstoneTrimDE")
    # string courses / cornices
    for cy_off, hh, ex in ((10.2, 0.48, 0.36), (17.0, 0.44, 0.42), (shaft_top - 0.22, 0.62, 0.55)):
        lbox(tcx, tcz, gy + cy_off - hh * 0.5, gy + cy_off + hh * 0.5, tw_x + ex * 2, tw_z + ex * 2, "SandstoneTrimDE")
    # shaft small arched windows on W/N/S faces
    fr_tw_w = _face_from_world(W(tx0, 0, tz0), W(tx0, 0, tz1), CX, CZ)
    fr_tw_n = _face_from_world(W(tx0, 0, tz0), W(tx1, 0, tz0), CX, CZ)
    fr_tw_s = _face_from_world(W(tx0, 0, tz1), W(tx1, 0, tz1), CX, CZ)
    for fr, uc in ((fr_tw_n, fr_tw_n["L"] * 0.5), (fr_tw_s, fr_tw_s["L"] * 0.5), (fr_tw_w, fr_tw_w["L"] * 0.5)):
        _emit_church_window(sc, fr, uc, gy + 9.0, 1.35, 3.6)
        _emit_church_window(sc, fr, uc, gy + 14.2, 1.45, 4.1)
    # clock dials on W, N, S faces at y = gy + 21.9
    for fr, nx, nz in ((fr_tw_w, fr_tw_w["nx"], fr_tw_w["nz"]),
                       (fr_tw_n, fr_tw_n["nx"], fr_tw_n["nz"]),
                       (fr_tw_s, fr_tw_s["nx"], fr_tw_s["nz"])):
        uc = fr["L"] * 0.5
        px = fr["p0"][0] + fr["ux"] * uc
        pz = fr["p0"][1] + fr["uz"] * uc
        _emit_clock(sc, px, gy + 21.9, pz, nx, nz, r=1.28)
    # louvered belfry openings just below clocks? classicist tower has sound louvers in belfry stage;
    # add narrow louvered windows on shaft upper stage too
    for fr in (fr_tw_w, fr_tw_n, fr_tw_s):
        _emit_belfry_opening(sc, fr, fr["L"] * 0.5, gy + 18.1, 1.3, 2.6)

    # --- Chamfered slate-clad belfry stage (gy+25.8 .. gy+29.9)
    def chamfered_ring(hx, hz, ch, y):
        # 8 vertices around footprint in local frame, CCW
        pts_l = [
            (-hx + ch, -hz), (hx - ch, -hz),  # north flat
            (hx, -hz + ch), (hx, hz - ch),    # east flat
            (hx - ch, hz), (-hx + ch, hz),    # south flat
            (-hx, hz - ch), (-hx, -hz + ch),  # west flat
        ]
        return [W(tcx + lx, y, tcz + lz) for lx, lz in pts_l]

    def emit_ring_band(r0, r1, mat, want_out=True):
        n = len(r0)
        ccl = W(tcx, 0, tcz)
        for i in range(n):
            j = (i + 1) % n
            p0, p1 = r0[i], r0[j]
            p2, p3 = r1[j], r1[i]
            midx = (p0[0] + p1[0]) * 0.5 - ccl[0]
            midz = (p0[2] + p1[2]) * 0.5 - ccl[2]
            _quad_world(sc, [p0, p1, p2, p3], mat, want_normal=(midx, 0.0, midz), uv_scale=0.4)

    y_b0 = shaft_top
    r_b_base = chamfered_ring(tw_x * 0.5 + 0.34, tw_z * 0.5 + 0.34, 1.35, y_b0)
    r_b_base_up = chamfered_ring(tw_x * 0.5 + 0.34, tw_z * 0.5 + 0.34, 1.35, y_b0 + 0.38)
    emit_ring_band(r_b_base, r_b_base_up, "SandstoneTrimDE")
    # top cornice annulus connecting outer cornice ring to belfry base ring
    r_c_top = chamfered_ring(tw_x * 0.5 + 0.34, tw_z * 0.5 + 0.34, 1.35, y_b0 + 0.38)
    y_belf0 = y_b0 + 0.38
    y_belf1 = gy + 29.9
    hx_b0, hz_b0, ch_b0 = tw_x * 0.5 - 0.10, tw_z * 0.5 - 0.10, 1.45
    hx_b1, hz_b1, ch_b1 = tw_x * 0.5 - 0.45, tw_z * 0.5 - 0.45, 1.50
    ring0 = chamfered_ring(hx_b0, hz_b0, ch_b0, y_belf0)
    for i in range(8):
        j = (i + 1) % 8
        _quad_world(sc, [r_c_top[i], r_c_top[j], ring0[j], ring0[i]], "SandstoneTrimDE", force_up=True)
    ring1 = chamfered_ring(hx_b1, hz_b1, ch_b1, y_belf1)
    emit_ring_band(ring0, ring1, "roof_slate_de")
    # belfry top cornice
    r_top0 = chamfered_ring(hx_b1 + 0.34, hz_b1 + 0.34, ch_b1, y_belf1)
    r_top1 = chamfered_ring(hx_b1 + 0.34, hz_b1 + 0.34, ch_b1, y_belf1 + 0.36)
    emit_ring_band(r_top0, r_top1, "SandstoneTrimDE")
    # belfry louver openings on 4 cardinal flat faces (between y_belf0+0.7 .. y_belf1-0.5)
    # N face: local z = -hz; S: +hz; W: -hx; E: +hx
    fr_bn = _face_from_world(W(tcx - hx_b0 + ch_b0, 0, tcz - hz_b0), W(tcx + hx_b0 - ch_b0, 0, tcz - hz_b0), CX + (tcx - tcx) * c, CZ)
    # better compute center point & outward vector from real belfry center
    bc_w = W(tcx, 0, tcz)
    fr_bn = _face_from_world(W(tcx - hx_b0 + ch_b0, 0, tcz - hz_b0), W(tcx + hx_b0 - ch_b0, 0, tcz - hz_b0), bc_w[0], bc_w[2])
    fr_bs = _face_from_world(W(tcx - hx_b0 + ch_b0, 0, tcz + hz_b0), W(tcx + hx_b0 - ch_b0, 0, tcz + hz_b0), bc_w[0], bc_w[2])
    fr_bw = _face_from_world(W(tcx - hx_b0, 0, tcz - hz_b0 + ch_b0), W(tcx - hx_b0, 0, tcz + hz_b0 - ch_b0), bc_w[0], bc_w[2])
    # slightly proud faces at average belfry radius
    for fr in (fr_bn, fr_bs, fr_bw):
        _emit_belfry_opening(sc, fr, fr["L"] * 0.5, y_belf0 + 0.85, min(1.6, fr["L"] * 0.36), 2.45)

    # 4 corner finials around belfry top corners (chamfer corners)
    for lx, lz in ((tcx - hx_b1 + 0.25, tcz - hz_b1 + 0.25), (tcx + hx_b1 - 0.25, tcz - hz_b1 + 0.25),
                   (tcx + hx_b1 - 0.25, tcz + hz_b1 - 0.25), (tcx - hx_b1 + 0.25, tcz + hz_b1 - 0.25)):
        wp = W(lx, 0, lz)
        _add_cylinder_world_m(sc, wp[0], y_belf1 + 0.36, wp[2], 0.32, y_belf1 + 1.35, 0.24, "SandstoneTrimDE", segs=6)
        _add_cylinder_world_m(sc, wp[0], y_belf1 + 1.35, wp[2], 0.24, y_belf1 + 3.1, 0.03, "roof_slate_de", segs=6)

    # --- Octagonal slate spire
    spire_base = y_belf1 + 0.36
    spire_top = gy + 42.05
    spire_h = spire_top - spire_base
    sc_c = W(tcx, 0, tcz)
    # helper octagonal spire (8 segments)
    def oct_pt(rad, ang, yy):
        lx = tcx + rad * math.cos(ang)
        lz = tcz + rad * math.sin(ang)
        return W(lx, yy, lz)

    apex_w = oct_pt(0.0, 0.0, spire_top)
    apex_l = sc.to_local(*apex_w)
    fac_pts = [oct_pt(3.15, (i / 8.0) * 2.0 * math.pi, spire_base) for i in range(8)]
    for i in range(8):
        j = (i + 1) % 8
        p0 = sc.to_local(*fac_pts[i])
        p1 = sc.to_local(*fac_pts[j])
        mx = (fac_pts[i][0] + fac_pts[j][0]) * 0.5 - sc_c[0]
        mz = (fac_pts[i][2] + fac_pts[j][2]) * 0.5 - sc_c[2]
        _quad_world(sc, [fac_pts[i], fac_pts[j], apex_w, apex_w], "roof_slate_de", want_normal=(mx, 0.0, mz), uv_scale=0.4)
    # gold ball + cross finial to 43.2m
    top_w = W(tcx, gy + 43.2, tcz)
    _add_cylinder_world_m(sc, top_w[0], spire_top - 0.15, top_w[2], 0.07, gy + 43.2, 0.055, "GoldCrossDE", segs=8)
    _add_box_local_rot(sc, top_w[0], gy + 42.72, top_w[2], 1.05, 0.12, 0.12, yaw, "GoldCrossDE")
    _add_cylinder_world_m(sc, top_w[0], spire_top - 0.35, top_w[2], 0.24, spire_top + 0.12, 0.20, "GoldCrossDE", segs=8)

    # --- Main west portal (on tower west face)
    fr_w = _face_from_world(W(tx0 - 0.11, 0, tz0), W(tx0 - 0.11, 0, tz1), CX, CZ)
    uc_w = fr_w["L"] * 0.5
    _emit_church_window(sc, fr_w, uc_w, gy + 3.6, 1.7, 2.6)  # small west window above portal
    # portal surround
    u0, u1 = uc_w - 1.15, uc_w + 1.15
    _face_quad(sc, fr_w, u0 - 0.38, u1 + 0.38, gy - 0.10, gy + 4.25, 0.10, "SandstoneTrimDE")
    _face_quad(sc, fr_w, u0, u1, gy + 0.05, gy + 3.55, 0.14, "ChurchDoorDE")
    _face_quad(sc, fr_w, uc_w - 0.05, uc_w + 0.05, gy + 0.05, gy + 3.55, 0.17, "plinth_dark_de")
    _face_quad(sc, fr_w, u0 + 0.18, u1 - 0.18, gy + 1.80, gy + 1.96, 0.17, "SandstoneTrimDE")
    # steps
    for k, wstep in enumerate((2.9, 3.35)):
        lbox(tx0 - 0.25 - k * 0.35, tcz, gy - 0.25 - k * 0.06, gy + 0.14 - k * 0.13, 0.45 + k * 0.25, wstep, "granite_de")

    # --- South nave portal & small sandstone porch
    fr_sp = fr_s
    p_sp = W(7.45, 0, nz1)
    uc_s = (p_sp[0] - fr_sp["p0"][0]) * fr_sp["ux"] + (p_sp[2] - fr_sp["p0"][1]) * fr_sp["uz"]
    # projecting porch box aligned to church axes
    lbox(7.45, nz1 + 0.75, gy - 0.4, gy + 4.35, 3.5, 1.9, "SandstoneTrimDE")
    # porch tiny gable roof
    _quad_world(sc, [W(5.7, gy + 4.35, nz1 + 1.72), W(9.2, gy + 4.35, nz1 + 1.72), W(9.2, gy + 5.75, nz1 + 0.75), W(5.7, gy + 5.75, nz1 + 0.75)], "roof_slate_de", force_up=True, uv_scale=0.4)
    _quad_world(sc, [W(9.2, gy + 4.35, nz1 - 0.2), W(5.7, gy + 4.35, nz1 - 0.2), W(5.7, gy + 5.75, nz1 + 0.75), W(9.2, gy + 5.75, nz1 + 0.75)], "roof_slate_de", force_up=True, uv_scale=0.4)
    # porch gable triangles front/back
    for pz_g, sgn in ((nz1 + 1.72, 1.0), (nz1 - 0.2, -1.0)):
        wn = (s * sgn, 0.0, c * sgn)
        pL = W(5.7, gy + 4.35, pz_g); pR = W(9.2, gy + 4.35, pz_g); pM = W(7.45, gy + 5.75, pz_g)
        _tri_orient(sc, [pL, pR, pM], "SandstoneTrimDE", wn)
    fr_porch = _face_from_world(W(5.7, 0, nz1 + 1.72), W(9.2, 0, nz1 + 1.72), *W(7.45, 0, nz1 + 0.75)[::2])
    _face_quad(sc, fr_porch, 0.72, 2.78, gy + 0.02, gy + 3.15, 0.075, "ChurchDoorDE")

    # --- East tiny sacristy annex (lean-to at SE corner)
    lbox(nx1 + 1.5, nz1 - 1.9, gy - 0.4, gy + 4.0, 3.0, 3.8, "plaster_warm_de")
    _quad_world(sc, [W(nx1, gy + 4.0, nz1 - 3.9), W(nx1 + 3.1, gy + 4.0, nz1 - 3.9), W(nx1 + 3.1, gy + 4.65, nz1 - 0.0), W(nx1, gy + 5.35, nz1 - 0.0)], "roof_slate_de", force_up=True, uv_scale=0.4)

    # --- Collision box for church footprint
    sc.register_collision_box(
        "ks063_kirche_kirchditmold", "building",
        cx=2984.7, cz=-7825.3,
        length=45.8, width=22.2, yaw_deg=-20.4,
        base_y=base, height=45.0, footprint_xz=[list(p) for p in poly],
    )

    # --- Churchyard: low sandstone wall segments WITH wrought-iron railings, cobbled paths, varied headstones, memorial
    wall_lines = [
        [(2964.0, -7847.0), (2978.0, -7844.0), (2994.0, -7839.5)],           # north churchyard wall (to NE gate)
        [(2996.0, -7838.0), (3006.0, -7834.0)],                              # NE wall east of gate
        # curved west boundary following the real FSB road edge (strictly clear of asphalt, 0 dropped faces)
        [(2964.0, -7847.0), (2963.3, -7845.0), (2962.2, -7842.5), (2961.2, -7840.0),
         (2960.1, -7837.5), (2959.1, -7835.3), (2958.0, -7833.4), (2957.55, -7832.5)],
        [(2957.3, -7828.3), (2958.0, -7824.5), (2958.7, -7821.0)],          # west boundary south of gate
        [(2975.0, -7817.0), (2986.0, -7813.5), (2993.6, -7811.3)],           # south enclosure west of gate
        [(2994.0, -7811.0), (2997.5, -7809.8)],                              # short return east of south gate
    ]
    for line in wall_lines:
        for i in range(len(line) - 1):
            ax, az = line[i]
            bx, bz = line[i + 1]
            dist = math.hypot(bx - ax, bz - az)
            if dist < 1.2:
                continue
            nseg = max(1, int(round(dist / 2.95)))
            yaw_w = math.atan2(-(bz - az), bx - ax)
            seg_len = dist / nseg
            for k in range(nseg):
                t = (k + 0.5) / nseg
                qx = ax + (bx - ax) * t
                qz = az + (bz - az) * t
                if _covers_asphalt(sc, qx, qz, pad=0.65) or _in_bld(qx, qz, pad=0.35) or _in_church(qx, qz, pad=0.8):
                    continue
                gy_q = sc.ground_y(qx, qz)
                seg = seg_len - 0.10
                _add_box_local_rot(sc, qx, gy_q + 0.34, qz, seg, 1.05, 0.42, yaw_w, "stone_wall_de")
                _add_box_local_rot(sc, qx, gy_q + 0.90, qz, seg + 0.04, 0.11, 0.52, yaw_w, "SandstoneTrimDE")
                # Wrought-iron railing atop low stone wall: top + mid rails + slim iron pickets every ~1.45m
                _add_box_local_rot(sc, qx, gy_q + 1.62, qz, seg, 0.055, 0.06, yaw_w, "RailIronDE", skip_bottom=True)
                _add_box_local_rot(sc, qx, gy_q + 1.32, qz, seg, 0.035, 0.045, yaw_w, "RailIronDE", skip_bottom=True)
                npk = max(1, int(round(seg / 2.6)))
                for pk in range(npk):
                    px_ = qx + math.cos(yaw_w) * (-seg * 0.5 + seg * (pk + 0.5) / npk)
                    pz_ = qz - math.sin(yaw_w) * (-seg * 0.5 + seg * (pk + 0.5) / npk)
                    # single slim crossed-quad picket (2 faces vs 5 for a box; identical silhouette)
                    for qyaw_ in (yaw_w, yaw_w + math.pi * 0.5):
                        hw_ = 0.018
                        nx_p, nz_p = math.cos(qyaw_), -math.sin(qyaw_)
                        _quad_world(sc, [(px_ - nx_p * hw_, gy_q + 0.88, pz_ - nz_p * hw_), (px_ + nx_p * hw_, gy_q + 0.88, pz_ + nz_p * hw_),
                                         (px_ + nx_p * hw_, gy_q + 1.64, pz_ + nz_p * hw_), (px_ - nx_p * hw_, gy_q + 1.64, pz_ - nz_p * hw_)],
                                    "RailIronDE", uv_scale=1.0)
            # stone piers every ~7m along line + iron lantern finial
            for k in range(0, nseg + 1, (4 if nseg >= 5 else 3)):
                t = k / float(nseg)
                px = ax + (bx - ax) * t
                pz = az + (bz - az) * t
                if _covers_asphalt(sc, px, pz, pad=0.65) or _in_bld(px, pz, pad=0.35) or _in_church(px, pz, pad=0.8):
                    continue
                gy_p = sc.ground_y(px, pz)
                _add_box_local_rot(sc, px, gy_p + 0.68, pz, 0.62, 1.45, 0.62, yaw_w, "SandstoneTrimDE")
                _add_box_local_rot(sc, px, gy_p + 1.42, pz, 0.76, 0.14, 0.76, yaw_w, "SandstoneTrimDE")
                _add_box_local_rot(sc, px, gy_p + 1.62, pz, 0.24, 0.18, 0.24, yaw_w, "RailIronDE")

    # --- Ornamental sandstone gate posts & wrought-iron gates closing each path entry cleanly
    def _gate_post(px, pz, yaw_g):
        gy_p = sc.ground_y(px, pz)
        _add_box_local_rot(sc, px, gy_p + 0.88, pz, 0.60, 1.40, 0.60, yaw_g, "SandstoneTrimDE")
        _add_box_local_rot(sc, px, gy_p + 1.66, pz, 0.78, 0.16, 0.78, yaw_g, "SandstoneTrimDE")
        _add_cylinder_world_m(sc, px, gy_p + 1.74, pz, 0.20, gy_p + 2.05, 0.24, "SandstoneTrimDE", segs=4)
        _add_cylinder_world_m(sc, px, gy_p + 2.05, pz, 0.24, gy_p + 2.38, 0.05, "RailIronDE", segs=4)

    gate_defs = [
        # (x0,z0) post, (x1,z1) post, gate swing direction yaw (deg), open half-angle (deg)
        ((2994.0, -7839.5), (2996.0, -7838.0), 55.0, 18.0),     # NE Kirchplatz entry
        ((2957.56, -7832.5), (2957.26, -7828.3), 0.0, 16.0),    # west road entry (clear of asphalt edge)
        ((2993.6, -7811.3), (2994.0, -7812.5), 104.0, 22.0),    # south path entry
    ]
    for (ga, gb, gyaw, gopen) in gate_defs:
        _gate_post(ga[0], ga[1], math.radians(gyaw))
        _gate_post(gb[0], gb[1], math.radians(gyaw))
        gcx, gcz = (ga[0] + gb[0]) * 0.5, (ga[1] + gb[1]) * 0.5
        glen = math.hypot(gb[0] - ga[0], gb[1] - ga[1]) or 1.0
        gtx, gtz = (gb[0] - ga[0]) / glen, (gb[1] - ga[1]) / glen
        gnx, gnz = -gtz, gtx
        if gnx * (2980.0 - gcx) + gnz * (-7827.0 - gcz) < 0.0:
            gnx, gnz = -gnx, -gnz
        for (hx, hz, sx_, sz_) in ((ga[0], ga[1], gtx, gtz), (gb[0], gb[1], -gtx, -gtz)):
            llen = glen * 0.46
            ca, sa = math.cos(math.radians(gopen)), math.sin(math.radians(gopen))
            dx = sx_ * ca + gnx * sa
            dz = sz_ * ca + gnz * sa
            dl = math.hypot(dx, dz) or 1.0
            dx, dz = dx / dl, dz / dl
            leaf_yaw = math.atan2(-dz, dx)
            lcx = hx + dx * (llen * 0.5 + 0.05)
            lcz = hz + dz * (llen * 0.5 + 0.05)
            gy_l = sc.ground_y(lcx, lcz)
            _add_box_local_rot(sc, lcx, gy_l + 1.42, lcz, llen, 0.06, 0.055, leaf_yaw, "RailIronDE", skip_bottom=True)
            _add_box_local_rot(sc, lcx, gy_l + 0.78, lcz, llen, 0.045, 0.045, leaf_yaw, "RailIronDE", skip_bottom=True)
            _add_box_local_rot(sc, lcx, gy_l + 0.24, lcz, llen, 0.055, 0.055, leaf_yaw, "RailIronDE", skip_bottom=True)
            # slim crossed-quad vertical pickets touching bottom & top rails
            for pk in range(5):
                td = (pk + 0.5) / 5.0
                px_ = hx + dx * (0.05 + llen * td)
                pz_ = hz + dz * (0.05 + llen * td)
                for qy_ in (leaf_yaw, leaf_yaw + math.pi * 0.5):
                    hw_ = 0.016
                    nx_p, nz_p = math.cos(qy_), -math.sin(qy_)
                    _quad_world(sc, [(px_ - nx_p * hw_, gy_l + 0.22, pz_ - nz_p * hw_), (px_ + nx_p * hw_, gy_l + 0.22, pz_ + nz_p * hw_),
                                     (px_ + nx_p * hw_, gy_l + 1.44, pz_ + nz_p * hw_), (px_ - nx_p * hw_, gy_l + 1.44, pz_ - nz_p * hw_)],
                                "RailIronDE", uv_scale=1.0)

    # cobbled churchyard paths (conform to ground, strictly off asphalt; connected network to walls & gates)
    paths = [
        ((2964.5, -7842.0), (2976.0, -7839.5), (2984.0, -7837.0)),
        ((2984.0, -7837.0), (2994.0, -7833.5), (2998.5, -7830.5)),
        ((2963.0, -7833.0), (2968.5, -7826.0)),
        ((2994.0, -7812.5), (3000.5, -7818.5)),
        ((2997.5, -7837.2), (2983.8, -7837.2)),          # NE gate to central path
        ((2958.5, -7830.4), (2963.6, -7832.8)),          # west gate connector
        ((2963.6, -7820.0), (2965.5, -7822.2), (2968.5, -7826.0)),  # SW gate connector
    ]
    for path_pts in paths:
        pts_xz = [(float(p[0]), float(p[1])) for p in path_pts]
        if len(pts_xz) >= 2:
            _add_cobble_path(sc, pts_xz, width=1.55)

    # Mown cemetery lawn + gravel edging + darker soil beds inside walls (stronger contrast against cobble paths)
    for (lx0, lx1, lz0, lz1) in (
        (2960.5, 2982.5, -7851.2, -7842.5),   # north graveyard lawn
        (2958.2, 2971.2, -7841.2, -7812.5),    # west strip lawn
        (2964.2, 2994.2, -7821.6, -7811.8),    # south graveyard lawn
        (2970.2, 2998.2, -7846.1, -7822.4),    # open garden south of nave
    ):
        _emit_lawn_patch(sc, lx0, lx1, lz0, lz1, mat="ShopSign_KS063_MownLawnDE", clip_yard=True, cell=2.4)
    # Dark soil / mulch planting beds under headstone rows + narrow gravel border strips along paths
    for (bx0, bx1, bz0, bz1, bmat, blift) in (
        (2962.4, 2979.4, -7849.9, -7843.5, "SoilMulchDE", 0.041),
        (2958.6, 2964.6, -7840.6, -7829.0, "SoilMulchDE", 0.041),
        (2971.2, 2985.0, -7821.0, -7814.9, "SoilMulchDE", 0.041),
        (2966.3, 2970.8, -7836.1, -7834.1, "SoilMulchDE", 0.041),
        (2986.4, 2991.8, -7842.8, -7840.5, "SoilMulchDE", 0.041),
        # warm gravel borders flanking primary cobble walkway
        (2964.6, 2983.8, -7842.6, -7841.3, "GravelWarmDE", 0.037),
        (2983.6, 2994.4, -7838.3, -7837.0, "GravelWarmDE", 0.037),
    ):
        _emit_lawn_patch(sc, bx0, bx1, bz0, bz1, mat=bmat, lift=blift, clip_yard=True, cell=3.0)

    # --- Varied weathered headstones: engraved/lichen atlas stone bodies, crosses, obelisks, mossy bases
    _stone_mats = ("stone_wall_de", "plinth_dark_de", "SandstoneTrimDE", "GraniteDarkDE")
    _cross_mats = ("stone_wall_de", "GraniteDarkDE", "plinth_dark_de")
    hs_uv_rects = [
        (0.0, 0.5, 0.25, 1.0), (0.25, 0.5, 0.5, 1.0), (0.5, 0.5, 0.75, 1.0), (0.75, 0.5, 1.0, 1.0),
        (0.0, 0.0, 0.25, 0.5), (0.25, 0.0, 0.5, 0.5), (0.5, 0.0, 0.75, 0.5), (0.75, 0.0, 1.0, 0.5),
    ]
    _hs_idx = [0]

    def _add_headstone_face(hx, hz, yr, hw, hh_face, y_center, rect):
        """Proud front-carved inscription/granite plaque (+1.2cm) facing local -z of headstone."""
        nx, nz = math.sin(yr), -math.cos(yr)  # outward front normal for headstone yaw
        cx_ = hx + nx * 0.092
        cz_ = hz + nz * 0.092
        tx_, tz_ = math.cos(yr), math.sin(yr)
        w2, h2 = hw * 0.5, hh_face * 0.5
        fpts = [
            (cx_ - tx_ * w2, y_center - h2, cz_ - tz_ * w2),
            (cx_ + tx_ * w2, y_center - h2, cz_ + tz_ * w2),
            (cx_ + tx_ * w2, y_center + h2, cz_ + tz_ * w2),
            (cx_ - tx_ * w2, y_center + h2, cz_ - tz_ * w2),
        ]
        _quad_world(sc, fpts, "ShopSign_KS063_HeadstoneAtlasDE", want_normal=(nx, 0.0, nz), uv_rect=rect)

    def _add_headstone(hx, hz, hyaw_deg, hh, kind, mat_main):
        gy_h = sc.ground_y(hx, hz)
        yr = math.radians(hyaw_deg)
        # sandstone/mossy base plinth
        _add_box_local_rot(sc, hx, gy_h + 0.09, hz, 0.82, 0.26, 0.40, yr, "SandstoneTrimDE", skip_bottom=True)
        if _hs_idx[0] % 2 == 0:
            _add_box_local_rot(sc, hx, gy_h + 0.24, hz, 0.72, 0.05, 0.42, yr, "MossStoneDE", skip_bottom=True)
        rect = hs_uv_rects[_hs_idx[0] % len(hs_uv_rects)]
        _hs_idx[0] += 1
        if kind == "stele_round":
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.40, hz, 0.64, hh * 0.80, 0.16, yr, mat_main, skip_bottom=True)
            # carved face plate with inscription & lichen
            _add_headstone_face(hx, hz, yr, 0.54, hh * 0.68, gy_h + 0.20 + hh * 0.40, rect)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.88, hz, 0.50, hh * 0.15, 0.19, yr, "SandstoneTrimDE", skip_bottom=True)
        elif kind == "stele_tiered":
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.40, hz, 0.66, hh * 0.80, 0.17, yr, mat_main, skip_bottom=True)
            _add_headstone_face(hx, hz, yr, 0.56, hh * 0.68, gy_h + 0.20 + hh * 0.40, rect)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.88, hz, 0.78, 0.14, 0.26, yr, "SandstoneTrimDE", skip_bottom=True)
        elif kind == "cross_stone":
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.52, hz, 0.58, hh * 1.04, 0.18, yr, "SandstoneTrimDE", skip_bottom=True)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.42, hz, 0.17, hh * 0.50, 0.13, yr, mat_main, skip_bottom=True)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.80, hz, 0.46, 0.14, 0.13, yr, mat_main, skip_bottom=True)
            # weathered relief center medallion
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.52, hz, 0.32, 0.34, 0.15, yr, "MossStoneDE" if _hs_idx[0] % 2 == 0 else mat_main, skip_bottom=True)
        elif kind == "cross_iron":
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.38, hz, 0.54, hh * 0.76, 0.15, yr, mat_main, skip_bottom=True)
            _add_headstone_face(hx, hz, yr, 0.44, hh * 0.58, gy_h + 0.20 + hh * 0.38, rect)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.90, hz, 0.11, hh * 0.44, 0.08, yr, "RailIronDE", skip_bottom=True)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 1.03, hz, 0.34, 0.08, 0.08, yr, "RailIronDE", skip_bottom=True)
        elif kind == "obelisk":
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 1.00, hz, 0.46, hh * 2.00, 0.46, yr, mat_main, skip_bottom=False)
            _add_headstone_face(hx, hz, yr, 0.36, hh * 1.15, gy_h + 0.20 + hh * 0.95, rect)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 2.16, hz, 0.30, 0.22, 0.30, yr, "SandstoneTrimDE", skip_bottom=True)
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 2.42, hz, 0.10, 0.30, 0.10, yr, "GoldCrossDE", skip_bottom=True)
        elif kind == "flat_marker":
            _add_box_local_rot(sc, hx, gy_h + 0.34, hz, 0.60, 0.30, 0.48, yr, mat_main, skip_bottom=True)
            _add_box_local_rot(sc, hx, gy_h + 0.51, hz, 0.52, 0.04, 0.38, yr, "SandstoneTrimDE", skip_bottom=True)
        else:  # plain upright stele
            _add_box_local_rot(sc, hx, gy_h + 0.20 + hh * 0.42, hz, 0.60, hh * 0.84, 0.16, yr, mat_main, skip_bottom=True)
            _add_headstone_face(hx, hz, yr, 0.50, hh * 0.72, gy_h + 0.20 + hh * 0.42, rect)

    head_spots = []
    rng_h = random.Random(6303)
    for row_z in (-7848.5, -7846.4, -7844.3):
        for k in range(0, 14, 3):
            hx = 2964.0 + k * 1.0 + rng_h.uniform(-0.12, 0.12)
            hz = row_z + rng_h.uniform(-0.10, 0.10)
            if not (_covers_asphalt(sc, hx, hz, pad=0.4) or _in_bld(hx, hz, pad=0.3) or _in_church(hx, hz, pad=1.2)):
                head_spots.append((hx, hz, 0.0 + rng_h.uniform(-6, 6), rng_h.uniform(0.74, 1.06)))
    for k in (0, 2, 4):
        hx = 2959.8 + (0.5 if k % 4 else 0.0)
        hz = -7840.0 + k * 2.1
        if not (_covers_asphalt(sc, hx, hz, pad=0.4) or _in_bld(hx, hz, pad=0.3) or _in_church(hx, hz, pad=1.0)):
            head_spots.append((hx, hz, 25.0 + rng_h.uniform(-8, 8), rng_h.uniform(0.72, 1.08)))
    for row_z in (-7820.0, -7817.8, -7815.6):
        for k in range(0, 14, 3):
            hx = 2972.0 + k * 1.05 + rng_h.uniform(-0.12, 0.12)
            hz = row_z + rng_h.uniform(-0.10, 0.10)
            if not (_covers_asphalt(sc, hx, hz, pad=0.4) or _in_bld(hx, hz, pad=0.3) or _in_church(hx, hz, pad=1.1)):
                head_spots.append((hx, hz, 0.0 + rng_h.uniform(-6, 6), rng_h.uniform(0.78, 1.10)))
    # extra mid-plot rows between wall & church (south lawn + north-east corner)
    for (row_z, x_start, n_col, step_x) in ((-7835.0, 2968.4, 4, 1.45), (-7841.6, 2988.5, 3, 1.35)):
        for k in range(n_col):
            hx = x_start + k * step_x + rng_h.uniform(-0.10, 0.10)
            hz = row_z + rng_h.uniform(-0.09, 0.09)
            if not (_covers_asphalt(sc, hx, hz, pad=0.4) or _in_bld(hx, hz, pad=0.3) or _in_church(hx, hz, pad=0.9)):
                head_spots.append((hx, hz, rng_h.uniform(-5, 5), rng_h.uniform(0.72, 1.04)))
    kinds = ["stele_round", "stele_tiered", "cross_stone", "cross_iron", "obelisk", "plain", "stele_round", "cross_stone"]
    for hi, (hx, hz, hyaw, hh) in enumerate(head_spots):
        # Trim redundant middle-row stones to keep ~20 rich, well-spaced monuments so zentrum_nw compacts at 448px jq>=78
        if hi >= 16 and hi % 4 != 0:
            continue
        kind = kinds[(hi * 3 + 1) % len(kinds)]
        mat_main = _stone_mats[(hi * 3 + rng_h.randrange(4)) % len(_stone_mats)]
        if kind == "cross_stone" and rng_h.random() < 0.35:
            _add_headstone(hx, hz, hyaw, hh * 0.86, "plain", _cross_mats[hi % len(_cross_mats)])
        elif kind == "flat_marker":
            _add_headstone(hx, hz, hyaw, hh * 0.72, "flat_marker", _stone_mats[hi % len(_stone_mats)])
        else:
            _add_headstone(hx, hz, hyaw, hh, kind, mat_main)
    # additional dark granite family cross monuments near path junctions
    for (mx_c, mz_c, mh_c, mk_c) in ((2966.2, -7846.2, 1.12, "cross_stone"), (2990.2, -7840.5, 1.20, "obelisk"),
                                     (2964.8, -7816.6, 1.10, "cross_iron"), (2980.0, -7812.0, 1.16, "stele_tiered")):
        if not (_covers_asphalt(sc, mx_c, mz_c, pad=0.6) or _in_bld(mx_c, mz_c, pad=0.35) or _in_church(mx_c, mz_c, pad=1.0)):
            _add_headstone(mx_c, mz_c, 6.0, mh_c, mk_c, "GraniteDarkDE")
    # central memorial obelisk near west entrance
    mx_o, mz_o = 2971.0, -7822.0
    if not (_covers_asphalt(sc, mx_o, mz_o, pad=1.1) or _in_bld(mx_o, mz_o, pad=0.5) or _in_church(mx_o, mz_o, pad=1.2)):
        gy_m = sc.ground_y(mx_o, mz_o)
        _add_box_local_rot(sc, mx_o, gy_m + 0.22, mz_o, 1.65, 0.55, 1.65, yaw, "SandstoneTrimDE")
        _add_box_local_rot(sc, mx_o, gy_m + 1.45, mz_o, 0.95, 2.1, 0.95, yaw, "stone_wall_de")
        _add_box_local_rot(sc, mx_o, gy_m + 2.62, mz_o, 0.72, 0.55, 0.72, yaw, "SandstoneTrimDE")
        _add_box_local_rot(sc, mx_o, gy_m + 3.02, mz_o, 0.30, 0.50, 0.30, yaw, "GoldCrossDE")

    # Denser curated churchyard linden/oak ring (>= 6.8m pairwise; filtered globally against other blocks)
    tree_cands.extend([
        (2994.0, -7809.0, "linden", 1.16, 39.0),
        (2986.5, -7806.6, "oak", 1.25, 33.0),
        (2978.6, -7807.4, "linden", 1.22, 4.0),
        (2971.8, -7811.4, "oak", 1.19, 315.0),
        (2967.1, -7817.8, "linden", 1.16, 256.0),
        (2965.5, -7825.5, "oak", 1.25, 198.0),
        (2971.8, -7839.6, "linden", 1.22, 118.0),
        (2978.6, -7843.6, "oak", 1.19, 110.0),
        (2986.5, -7844.4, "linden", 1.16, 128.0),
        (2994.0, -7842.0, "oak", 1.25, 168.0),
        (2999.9, -7836.7, "linden", 1.22, 222.0),
        (2963.6, -7832.3, "oak", 1.19, 144.0),
        (3005.4, -7832.3, "linden", 1.16, 270.0),
        (2983.1, -7812.6, "oak", 1.25, 341.0),
        (2974.0, -7817.9, "linden", 1.22, 276.0),
        (2988.5, -7837.9, "oak", 1.19, 180.0),
        # denser ring infill (all verified >= 6.75 m from every ring tree & clear of paths/asphalt/buildings)
        (2966.0, -7847.6, "linden", 1.20, 52.0),
        (2998.0, -7855.4, "oak", 1.24, 132.0),
        (2982.0, -7858.0, "linden", 1.18, 212.0),
        (2948.5, -7841.2, "linden", 1.14, 294.0),
        (2954.0, -7826.8, "oak", 1.20, 18.0),
        (2958.0, -7811.2, "linden", 1.16, 98.0),
        (2962.0, -7839.8, "oak", 1.18, 178.0),
        (2990.0, -7858.0, "linden", 1.16, 238.0),
        (2998.0, -7847.6, "oak", 1.17, 310.0),
        (2954.0, -7819.0, "linden", 1.15, 22.0),
    ])



def _add_commons_kiosk(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0):
    """Compact historic Kirchditmold commons garden kiosk / pump-house (plaster walls, clay hip roof, awning, door & serving hatch)."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    L, W, H = 3.05, 2.65, 2.62
    gh = [sc.ground_y(wx + lx * c + lz * s, wz - lx * s + lz * c)
          for lx in (-L * 0.5, 0.0, L * 0.5) for lz in (-W * 0.5, 0.0, W * 0.5)]
    yb = min(gh) - 0.04

    def wp(lx, ly, lz):
        return (wx + lx * c + lz * s, yb + ly, wz - lx * s + lz * c)

    _add_box_local_rot(sc, wx, yb + H * 0.5 + 0.10, wz, L, H + 0.20, W, yaw, "plaster_warm_de", skip_bottom=True)
    # stone plinth skirt + timber base skirt / bench rail wrapping front & sides
    _add_box_local_rot(sc, wx, yb + 0.24, wz, L + 0.12, 0.48, W + 0.12, yaw, "plinth_dark_de", skip_bottom=True)
    _add_box_local_rot(sc, wx, yb + 0.56, wz, L + 0.22, 0.10, W + 0.22, yaw, "TimberFrameBrownDE", skip_bottom=True)
    for _sgnx in (-1.0, 1.0):
        _pb = wp(_sgnx * (L * 0.5 + 0.34), 0.42, 0.0)
        _add_box_local_rot(sc, _pb[0], yb + 0.42, _pb[2], 0.34, 0.07, W - 0.72, yaw, "wood_bench_de")
        for _lz in (-0.76, 0.76):
            _lg = wp(_sgnx * (L * 0.5 + 0.42), 0.22, _lz)
            _add_box_local_rot(sc, _lg[0], yb + 0.22, _lg[2], 0.075, 0.42, 0.085, yaw, "GalvSteelDE", skip_bottom=True)
    # overhanging eave soffit + fascia beam + dark shadow strip
    _add_box_local_rot(sc, wx, yb + H + 0.04, wz, L + 0.86, 0.10, W + 0.86, yaw, "TimberFrameBrownDE")
    _add_box_local_rot(sc, wx, yb + H + 0.13, wz, L + 0.98, 0.13, W + 0.98, yaw, "plinth_dark_de", skip_bottom=True)
    _add_box_local_rot(sc, wx, yb + H + 0.22, wz, L + 0.90, 0.09, W + 0.90, yaw, "TimberFrameBrownDE", skip_bottom=True)
    # hipped dark-clay roof with generous overhang: 4 triangles to apex + ridge ribs + finial
    y_apex = yb + H + 0.26 + 1.28
    ap = (wx, y_apex, wz)
    ov_e = 0.55
    c00 = wp(-L * 0.5 - ov_e, H + 0.26, -W * 0.5 - ov_e)
    c10 = wp(L * 0.5 + ov_e, H + 0.26, -W * 0.5 - ov_e)
    c11 = wp(L * 0.5 + ov_e, H + 0.26, W * 0.5 + ov_e)
    c01 = wp(-L * 0.5 - ov_e, H + 0.26, W * 0.5 + ov_e)
    cmid = (wx, yb + H + 0.26, wz)
    for (pa_, pb_) in ((c00, c10), (c10, c11), (c11, c01), (c01, c00)):
        mx_, mz_ = (pa_[0] + pb_[0]) * 0.5, (pa_[2] + pb_[2]) * 0.5
        nx_, nz_ = mx_ - wx, mz_ - wz
        _tri_orient(sc, [pa_, pb_, ap], "roof_clay_dark_de", (nx_, 0.62, nz_))
        # raised terracotta hip ridge cap (two sloped quads meeting along the hip line from corner to apex)
        hx_, hz_ = ap[0] - pa_[0], ap[2] - pa_[2]
        hl_ = math.hypot(hx_, hz_) or 1.0
        sxh_, szh_ = -hz_ / hl_, hx_ / hl_
        rw_ = 0.105
        t0_ = (pa_[0], pa_[1] + 0.11, pa_[2])
        t1_ = (ap[0], ap[1] + 0.05, ap[2])
        b0L_ = (pa_[0] + sxh_ * rw_, pa_[1] + 0.015, pa_[2] + szh_ * rw_)
        b1L_ = (ap[0] + sxh_ * rw_, ap[1] + 0.015, ap[2] + szh_ * rw_)
        b0R_ = (pa_[0] - sxh_ * rw_, pa_[1] + 0.015, pa_[2] - szh_ * rw_)
        b1R_ = (ap[0] - sxh_ * rw_, ap[1] + 0.015, ap[2] - szh_ * rw_)
        _quad_world(sc, [b0L_, b1L_, t1_, t0_], "roof_clay_amber_de", want_normal=(sxh_, 0.85, szh_), uv_scale=0.5)
        _quad_world(sc, [t0_, t1_, b1R_, b0R_], "roof_clay_amber_de", want_normal=(-sxh_, 0.85, -szh_), uv_scale=0.5)
    _tri_orient(sc, [c00, c10, cmid], "TimberFrameBrownDE", (0, -1, 0))
    _tri_orient(sc, [c10, c11, cmid], "TimberFrameBrownDE", (0, -1, 0))
    _tri_orient(sc, [c11, c01, cmid], "TimberFrameBrownDE", (0, -1, 0))
    _tri_orient(sc, [c01, c00, cmid], "TimberFrameBrownDE", (0, -1, 0))
    # small finial ball at roof apex
    _add_cylinder_world_m(sc, wx, y_apex - 0.05, wz, 0.09, y_apex + 0.22, 0.05, "RailIronDE", segs=5)
    # front facade faces local +Z: serving hatch (dark frame + glass + wooden counter) and door
    zf = W * 0.5 + 0.012
    fn = (s, 0.0, c)
    _quad_world(sc, [wp(-1.02, 1.02, zf), wp(-0.10, 1.02, zf), wp(-0.10, 2.05, zf), wp(-1.02, 2.05, zf)], "DarkMetalFrameDE", want_normal=fn, uv_scale=0.5)
    _quad_world(sc, [wp(-0.94, 1.10, zf + 0.022), wp(-0.18, 1.10, zf + 0.022), wp(-0.18, 1.97, zf + 0.022), wp(-0.94, 1.97, zf + 0.022)], "THA7WindowAtlasDE", want_normal=fn, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # door (left of hatch)
    _quad_world(sc, [wp(0.24, 0.02, zf), wp(1.04, 0.02, zf), wp(1.04, 2.12, zf), wp(0.24, 2.12, zf)], "DarkMetalFrameDE", want_normal=fn, uv_scale=0.5)
    _quad_world(sc, [wp(0.30, 0.05, zf + 0.018), wp(0.98, 0.05, zf + 0.018), wp(0.98, 1.30, zf + 0.018), wp(0.30, 1.30, zf + 0.018)], "ChurchDoorDE", want_normal=fn, uv_scale=0.5)
    _quad_world(sc, [wp(0.34, 1.40, zf + 0.018), wp(0.94, 1.40, zf + 0.018), wp(0.94, 2.04, zf + 0.018), wp(0.34, 2.04, zf + 0.018)], "THA7WindowAtlasDE", want_normal=fn, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # sloped striped awning over the serving hatch
    _quad_world(sc, [wp(-1.08, 2.22, zf), wp(-0.04, 2.22, zf), wp(-0.04, 1.96, zf + 0.62), wp(-1.08, 1.96, zf + 0.62)], "AwnGreenDE", want_normal=(s * 0.4, 1.0, c * 0.4), uv_scale=0.6)
    _quad_world(sc, [wp(-1.08, 2.22, zf), wp(-1.08, 1.96, zf + 0.62), wp(-1.08, 1.82, zf + 0.62), wp(-1.08, 2.10, zf)], "AwnCreamDE", want_normal=(-c, 0.0, s), uv_scale=0.6)
    _quad_world(sc, [wp(-0.04, 2.22, zf), wp(-0.04, 2.10, zf), wp(-0.04, 1.82, zf + 0.62), wp(-0.04, 1.96, zf + 0.62)], "AwnCreamDE", want_normal=(c, 0.0, -s), uv_scale=0.6)
    # mullioned 2x2 casement windows on west (-X), east (+X) and rear (-Z) facades (white frame + dark mullions + sill)
    def _kiosk_window(axis, u_center, w_w=1.05, y0=1.06, y1=2.04, sign=-1.0):
        if axis == "x":
            p_ = -L * 0.5 - 0.012 if sign < 0 else L * 0.5 + 0.012
            n_ = (-c, 0.0, s) if sign < 0 else (c, 0.0, -s)
            dep = -0.022 if sign < 0 else 0.022

            def q(u, y, extra=0.0):
                return wp(p_ + (dep if sign < 0 else -dep) * 0.0 + (sign * (0.028 + extra)), y, u)
        else:
            p_ = W * 0.5 + 0.012 if sign > 0 else -W * 0.5 - 0.012
            n_ = (s, 0.0, c) if sign > 0 else (-s, 0.0, -c)
            if sign > 0:
                def q(u, y, extra=0.0):
                    return wp(u, y, p_ + 0.028 + extra)
            else:
                def q(u, y, extra=0.0):
                    return wp(u, y, p_ - 0.028 - extra)
        _quad_world(sc, [q(u_center - w_w * 0.5 - 0.09, y0 - 0.09), q(u_center + w_w * 0.5 + 0.09, y0 - 0.09),
                         q(u_center + w_w * 0.5 + 0.09, y1 + 0.09), q(u_center - w_w * 0.5 - 0.09, y1 + 0.09)],
                    "WhiteFrameDE", want_normal=n_, uv_scale=0.5)
        _quad_world(sc, [q(u_center - w_w * 0.5, y0), q(u_center + w_w * 0.5, y0),
                         q(u_center + w_w * 0.5, y1), q(u_center - w_w * 0.5, y1)],
                    "THA7WindowAtlasDE", want_normal=n_, uv_rect=(0.05, 0.05, 0.45, 0.95))
        # central vertical mullion + transom bar + stool sill
        _quad_world(sc, [q(u_center - 0.035, y0, 0.012), q(u_center + 0.035, y0, 0.012),
                         q(u_center + 0.035, y1, 0.012), q(u_center - 0.035, y1, 0.012)], "WhiteFrameDE", want_normal=n_, uv_scale=0.5)
        ym_ = (y0 + y1) * 0.5
        _quad_world(sc, [q(u_center - w_w * 0.5, ym_ - 0.032, 0.012), q(u_center + w_w * 0.5, ym_ - 0.032, 0.012),
                         q(u_center + w_w * 0.5, ym_ + 0.032, 0.012), q(u_center - w_w * 0.5, ym_ + 0.032, 0.012)],
                    "WhiteFrameDE", want_normal=n_, uv_scale=0.5)
        _quad_world(sc, [q(u_center - w_w * 0.5 - 0.12, y0 - 0.15, 0.03), q(u_center + w_w * 0.5 + 0.12, y0 - 0.15, 0.03),
                         q(u_center + w_w * 0.5 + 0.12, y0 - 0.07, 0.03), q(u_center - w_w * 0.5 - 0.12, y0 - 0.07, 0.03)],
                    "SandstoneTrimDE", want_normal=(n_[0], 0.4, n_[2]), uv_scale=0.5)
    _kiosk_window("x", 0.0, 1.08, 1.06, 2.04, -1.0)
    _kiosk_window("x", 0.0, 1.08, 1.06, 2.04, 1.0)
    _kiosk_window("z", 0.0, 1.12, 1.06, 2.04, -1.0)
    # painted signboard above the awning / serving hatch: "KIRCHDITMOLD PLATZ"
    _skey, _suvr = _shop_sign_uv_rect(sc, "KIRCHDITMOLD PLATZ")
    _add_box_local_rot(sc, wp(0.0, 2.34, zf + 0.05)[0], yb + 2.34, wp(0.0, 2.34, zf + 0.05)[2], 2.25, 0.40, 0.09, yaw, "DarkMetalFrameDE")
    if _skey and _suvr:
        _quad_world(sc, [wp(-1.07, 2.19, zf + 0.10), wp(1.07, 2.19, zf + 0.10), wp(1.07, 2.49, zf + 0.10), wp(-1.07, 2.49, zf + 0.10)],
                    _skey, want_normal=fn, uv_rect=_suvr)
    # front timber bench under the serving hatch
    _add_box_local_rot(sc, wp(-0.56, 0.42, zf + 0.36)[0], yb + 0.42, wp(-0.56, 0.42, zf + 0.36)[2], 1.12, 0.07, 0.34, yaw, "wood_bench_de")
    for _bx_ in (-1.0, 1.0):
        _add_box_local_rot(sc, wp(-0.56 + _bx_ * 0.46, 0.22, zf + 0.36)[0], yb + 0.22, wp(-0.56 + _bx_ * 0.46, 0.22, zf + 0.36)[2], 0.07, 0.42, 0.30, yaw, "GalvSteelDE")
    # small brick chimney
    _add_box_local_rot(sc, wp(0.72, H + 1.52, -0.35)[0], yb + H + 1.52, wp(0.72, H + 1.52, -0.35)[2], 0.48, 1.25, 0.48, yaw, "ChimneyBrickKSDE", skip_bottom=True)
    _add_box_local_rot(sc, wp(0.72, H + 2.18, -0.35)[0], yb + H + 2.18, wp(0.72, H + 2.18, -0.35)[2], 0.58, 0.10, 0.58, yaw, "concrete_conc", skip_bottom=True)


def _emit_lawn_patch(sc: MapScene, x0, x1, z0, z1, mat="grass", lift=0.032, clip_yard=False, cell=2.2):
    """Subdivided ground-hugging cemetery lawn/soil patch (+lift above local ground, strictly off asphalt) with continuous UVs."""
    nx = max(2, int(math.ceil((x1 - x0) / cell)))
    nz = max(2, int(math.ceil((z1 - z0) / cell)))
    pts = {}
    for ix in range(nx + 1):
        x = x0 + (x1 - x0) * ix / nx
        for iz in range(nz + 1):
            z = z0 + (z1 - z0) * iz / nz
            if sc.is_asphalt(x, z) or _in_bld(x, z, pad=0.10) or _in_church(x, z, pad=0.15):
                pts[(ix, iz)] = None
            elif clip_yard and _CHURCHYARD_POLY and not _point_in_poly(x, z, _CHURCHYARD_POLY):
                pts[(ix, iz)] = None
            else:
                pts[(ix, iz)] = (x, sc.ground_y(x, z) + lift, z)
    us = 1.0 / 7.5  # tile mown lawn/soil every 7.5m so grass blade detail & mowing stripes read at eye level
    for ix in range(nx):
        for iz in range(nz):
            q = [pts[(ix, iz)], pts[(ix + 1, iz)], pts[(ix + 1, iz + 1)], pts[(ix, iz + 1)]]
            if any(p is None for p in q):
                continue
            u0, u1 = (ix * cell) * us, ((ix + 1) * cell) * us
            v0, v1 = (iz * cell) * us, ((iz + 1) * cell) * us
            _quad_world(sc, q, mat, force_up=True, uv_scale=us, uv_rect=(u0, v0, u1, v1))


def _tri_orient(sc: MapScene, pts_w, mat, want_normal):
    loc = [sc.to_local(*p) for p in pts_w]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lw = (want_normal[0], -want_normal[2], want_normal[1])
    if n[0] * lw[0] + n[1] * lw[1] + n[2] * lw[2] < 0.0:
        loc = [loc[0], loc[2], loc[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in loc], mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)])


def _add_cobble_path(sc: MapScene, pts_xz, width=1.5):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    # resample 2.2m
    samp = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 2.2)))
        for k in range(n + 1):
            if i > 0 and k == 0:
                continue
            t = k / float(n)
            samp.append((ax + (bx - ax) * t, az + (bz - az) * t))
    if len(samp) < 2:
        return
    left, right = [], []
    for i, (x, z) in enumerate(samp):
        i0 = max(0, i - 1)
        i1 = min(len(samp) - 1, i + 1)
        tx, tz = samp[i1][0] - samp[i0][0], samp[i1][1] - samp[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        hw = width * 0.5
        lx, lz = x + nx * hw, z + nz * hw
        rx, rz = x - nx * hw, z - nz * hw
        if (_covers_asphalt(sc, lx, lz, pad=0.25) or _covers_asphalt(sc, rx, rz, pad=0.25)
                or _in_bld(lx, lz, pad=0.1) or _in_bld(rx, rz, pad=0.1) or _in_church(lx, lz, pad=0.25) or _in_church(rx, rz, pad=0.25)):
            left.append(None); right.append(None)
            continue
        left.append((lx, sc.ground_y(lx, lz) + 0.045, lz))
        right.append((rx, sc.ground_y(rx, rz) + 0.045, rz))
    for i in range(len(samp) - 1):
        if left[i] is None or left[i + 1] is None:
            continue
        _quad_world(sc, [left[i], right[i], right[i + 1], left[i + 1]], "ShopSign_KS063_CobblePavingDE", force_up=True, uv_scale=0.5)


# ---------------------------------------------------------------------------
# Tram 4: platforms, rails, catenary, crossings, lamps, benches, bollards
# ---------------------------------------------------------------------------

def _add_tram_platform(sc: MapScene, pts_xz, name):
    clean = _ensure_ccw(_clean_poly(pts_xz, eps=0.4, max_pts=10))
    if len(clean) < 3 or abs(_poly_signed_area(clean)) < 8.0:
        return None
    # All perimeter & interior samples must be strictly clear of GM_ASPHALT
    n = len(clean)
    for i in range(n):
        a, b = clean[i], clean[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 0.8)))
        for k in range(ns + 1):
            t = k / float(ns)
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if sc.is_asphalt(x, z):
                return None
    cx, cz = _poly_centroid(clean)
    if sc.is_asphalt(cx, cz):
        return None
    # Fit tilted plane: y_top(x,z) = a + b * t_along + c * t_across using perimeter ground heights + 0.26
    # principal axis along longest edge
    best_i, best_l = 0, 0.0
    for i in range(n):
        a, b = clean[i], clean[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L > best_l:
            best_l, best_i = L, i
    a0, a1 = clean[best_i], clean[(best_i + 1) % n]
    ux, uz = (a1[0] - a0[0]) / best_l, (a1[1] - a0[1]) / best_l
    # linear regression y_ground vs s along u through centroid
    ss, ys = [], []
    for px, pz in clean:
        s = (px - cx) * ux + (pz - cz) * uz
        ss.append(s)
        ys.append(sc.ground_y(px, pz))
    ms = sum(ss) / n; my = sum(ys) / n
    num = sum((ss[i] - ms) * (ys[i] - my) for i in range(n))
    den = sum((ss[i] - ms) ** 2 for i in range(n)) or 1.0
    slope = num / den
    slope = max(-0.055, min(0.055, slope))
    y_mid = my + 0.26
    # clamp so deck stays above ground across all perimeter corners by >= 0.16 and <= 0.45
    for px, pz in clean:
        s = (px - cx) * ux + (pz - cz) * uz
        g = sc.ground_y(px, pz)
        yt = y_mid + slope * s
        if yt < g + 0.16:
            y_mid += (g + 0.16 - yt)
    for px, pz in clean:
        s = (px - cx) * ux + (pz - cz) * uz
        g = sc.ground_y(px, pz)
        yt = y_mid + slope * s
        if yt > g + 0.46:
            # reduce slope toward flat if extreme, else lower slightly
            pass

    def top_y(x, z):
        s = (x - cx) * ux + (z - cz) * uz
        return y_mid + slope * s

    # Deck top (triangle fan) granite tiles
    c_l = sc.to_local(cx, top_y(cx, cz), cz)
    perim_w = []
    for px, pz in clean:
        perim_w.append((px, top_y(px, pz), pz))
    for i in range(n):
        j = (i + 1) % n
        p_l = sc.to_local(*perim_w[i]); q_l = sc.to_local(*perim_w[j])
        # ensure upward
        e1 = (p_l[0] - c_l[0], p_l[1] - c_l[1], p_l[2] - c_l[2])
        e2 = (q_l[0] - c_l[0], q_l[1] - c_l[1], q_l[2] - c_l[2])
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if ny >= 0.0:
            sc.mesh.add_tri_world(c_l, p_l, q_l, "granite_de")
        else:
            sc.mesh.add_tri_world(c_l, q_l, p_l, "granite_de")
    # Perimeter curb skirt (vertical BordsteinGranitDE faces buried into terrain) + top coping strip
    for i in range(n):
        j = (i + 1) % n
        ax, az = clean[i]
        bx, bz = clean[j]
        seg = math.hypot(bx - ax, bz - az) or 1.0
        # outward normal (CCW polygon in x,z where z south? check via centroid)
        nx_o, nz_o = (bz - az) / seg, -(bx - ax) / seg
        mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
        if nx_o * (mx - cx) + nz_o * (mz - cz) < 0.0:
            nx_o, nz_o = -nx_o, -nz_o
        ya, yb = top_y(ax, az), top_y(bx, bz)
        ga, gb = sc.ground_y(ax, az), sc.ground_y(bx, bz)
        # vertical riser down to buried below lowest ground
        p_a_top = (ax, ya, az); p_b_top = (bx, yb, bz)
        p_a_bot = (ax, min(ga, gb) - 0.55, az); p_b_bot = (bx, min(ga, gb) - 0.55, bz)
        _quad_world(sc, [p_a_bot, p_b_bot, p_b_top, p_a_top], "concrete_block_de", want_normal=(nx_o, 0.0, nz_o), uv_scale=1.0)
        # 0.28 m coping strip flush on deck perimeter (ConcreteLightDE)
        ia = (ax - nx_o * 0.02, az - nz_o * 0.02)
        ib = (bx - nx_o * 0.02, bz - nz_o * 0.02)
        oa = (ax - nx_o * 0.30, az - nz_o * 0.30)
        ob = (bx - nx_o * 0.30, bz - nz_o * 0.30)
        _quad_world(sc, [(ia[0], ya + 0.008, ia[1]), (ib[0], yb + 0.008, ib[1]),
                         (ob[0], yb + 0.008, ob[1]), (oa[0], ya + 0.008, oa[1])],
                    "ConcreteLightDE", force_up=True, uv_scale=1.0)

    # Identify track-facing long edge (edge whose midpoint is closest to any tram rail sample)
    rail_pts = _KIND0_RAIL_PTS
    best_edge = None
    best_score = 1e9
    for i in range(n):
        j = (i + 1) % n
        ax, az = clean[i]
        bx, bz = clean[j]
        L = math.hypot(bx - ax, bz - az)
        if L < 8.0:
            continue
        mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
        dmin = 1e9
        for rx, rz in rail_pts:
            d = (rx - mx) ** 2 + (rz - mz) ** 2
            if d < dmin:
                dmin = d
        if dmin < best_score:
            best_score = dmin
            best_edge = (i, j, ax, az, bx, bz, L)
    if best_edge is not None:
        i, j, ax, az, bx, bz, L = best_edge
        seg = L or 1.0
        # inward normal (toward platform interior)
        nx_i, nz_i = -(bz - az) / seg, (bx - ax) / seg
        mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
        if nx_i * (cx - mx) + nz_i * (cz - mz) < 0.0:
            nx_i, nz_i = -nx_i, -nz_i
        # widened yellow tactile band 0.58m wide, 0.38..0.96 m in from track edge
        nsub = max(1, int(math.ceil(L / 2.4)))
        for k in range(nsub):
            t0, t1 = k / nsub, (k + 1) / nsub
            xa, za = ax + (bx - ax) * t0, az + (bz - az) * t0
            xb, zb = ax + (bx - ax) * t1, az + (bz - az) * t1
            p_a_in = (xa + nx_i * 0.40, top_y(xa + nx_i * 0.40, za + nz_i * 0.40) + 0.014, za + nz_i * 0.40)
            p_b_in = (xb + nx_i * 0.40, top_y(xb + nx_i * 0.40, zb + nz_i * 0.40) + 0.014, zb + nz_i * 0.40)
            p_a_out = (xa + nx_i * 0.98, top_y(xa + nx_i * 0.98, za + nz_i * 0.98) + 0.014, za + nz_i * 0.98)
            p_b_out = (xb + nx_i * 0.98, top_y(xb + nx_i * 0.98, zb + nz_i * 0.98) + 0.014, zb + nz_i * 0.98)
            _quad_world(sc, [p_a_in, p_b_in, p_b_out, p_a_out], "PlatformTactileYellowDE", force_up=True, uv_rect=(0.0, 0.0, 4.0, 1.0))
            # thin white safety line at 1.06..1.18 in from edge
            p_a_w0 = (xa + nx_i * 1.06, top_y(xa + nx_i * 1.06, za + nz_i * 1.06) + 0.012, za + nz_i * 1.06)
            p_b_w0 = (xb + nx_i * 1.06, top_y(xb + nx_i * 1.06, zb + nz_i * 1.06) + 0.012, zb + nz_i * 1.06)
            p_a_w1 = (xa + nx_i * 1.18, top_y(xa + nx_i * 1.18, za + nz_i * 1.18) + 0.012, za + nz_i * 1.18)
            p_b_w1 = (xb + nx_i * 1.18, top_y(xb + nx_i * 1.18, zb + nz_i * 1.18) + 0.012, zb + nz_i * 1.18)
            _quad_world(sc, [p_a_w0, p_b_w0, p_b_w1, p_a_w1], "RM_CrosswalkStripeDE", force_up=True, uv_rect=(0.0, 0.0, 1.0, 1.0))
        # subtle reflective glazing sheen strip along platform inner edge (ConcreteLightDE coping already on all edges)
    return {"cx": cx, "cz": cz, "top_y": top_y, "ux": ux, "uz": uz, "slope": slope, "y_mid": y_mid, "edge": best_edge}


def _add_timetable_totem(sc: MapScene, wx: float, wz: float, base_y: float, yaw_deg: float):
    """Compact KVG/Kassel departure timetable totem (twin steel posts + angled vitrine with timetable rows)."""
    yb = float(base_y)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def wp(lx, ly, lz):
        return (wx + lx * c + lz * s, yb + ly, wz - lx * s + lz * c)

    for ox in (-0.24, 0.24):
        p = wp(ox, 0, 0)
        _add_cylinder_world_m(sc, p[0], yb - 0.35, p[2], 0.038, yb + 2.28, 0.034, "DarkMetalFrameDE", segs=6)
        _add_cylinder_world_m(sc, p[0], yb + 0.92, p[2], 0.042, yb + 1.02, 0.042, "TramKVGGreenDE", segs=6)
    # slim dark frame around timetable sheet
    _add_box_local_rot(sc, wx, yb + 1.52, wz, 0.62, 1.32, 0.055, yaw, "DarkMetalFrameDE")
    for sgn, nx_, nz_ in ((-1.0, -s, -c), (1.0, s, c)):
        z_off = 0.032 * sgn
        _quad_world(sc, [wp(-0.27, 0.92, z_off), wp(0.27, 0.92, z_off),
                         wp(0.27, 2.12, z_off), wp(-0.27, 2.12, z_off)],
                    "ShopSign_KS063_AdVitrineDE", want_normal=(nx_, 0.0, nz_), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_platform_waste_bin(sc: MapScene, wx: float, wz: float, base_y: float, yaw_deg: float = 0.0):
    """Compact KVG platform steel-mesh waste bin (dark body + green top collar + chrome rim)."""
    yb = float(base_y)
    p = sc.to_local(wx, yb, wz)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] - 0.18, p[2] + 0.86, 0.21, "DarkMetalFrameDE", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] + 0.86, p[2] + 0.94, 0.23, "TramKVGGreenDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] - 0.18, p[2] + 0.06, 0.23, "plinth_dark_de", segs=6, cap_top=False)


def _add_platform_shelter(sc: MapScene, wx, wz, deck_y, yaw_deg, L=4.6, D=1.55, H=2.50):
    """KVG glass/steel platform shelter with translucent BLEND safety glass, KVG green posts, diag sheen & ad vitrine."""
    wx, wz = float(wx), float(wz)
    yb = deck_y - 0.03
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def wp(lx, ly, lz):
        return (wx + lx * c + lz * s, yb + ly, wz - lx * s + lz * c)

    # 4 corner posts + KVG green collar bands
    for lx in (-L * 0.5 + 0.12, L * 0.5 - 0.12):
        for lz in (-D * 0.5 + 0.10, D * 0.5 - 0.10):
            p = wp(lx, 0.0, lz)
            _add_cylinder_world_m(sc, p[0], yb - 0.32, p[2], 0.060, yb + H, 0.052, "plinth_dark_de", segs=6)
            _add_cylinder_world_m(sc, p[0], yb + 1.10, p[2], 0.065, yb + 1.32, 0.065, "TramKVGGreenDE", segs=6)
    # roof slab (top+bottom+fascia) + KVG green roof drip edge
    r_pts = [wp(-L * 0.5 - 0.26, H + 0.02, -D * 0.5 - 0.30), wp(L * 0.5 + 0.26, H + 0.02, -D * 0.5 - 0.30),
             wp(L * 0.5 + 0.26, H + 0.10, D * 0.5 + 0.24), wp(-L * 0.5 - 0.26, H + 0.10, D * 0.5 + 0.24)]
    _quad_world(sc, r_pts, "GalvSteelDE", force_up=True, uv_scale=0.5)
    _quad_world(sc, [r_pts[0], r_pts[3], r_pts[2], r_pts[1]], "plinth_dark_de", want_normal=(0, -1, 0), uv_scale=0.5)
    for fz, fn in ((-D * 0.5 - 0.305, (-s, 0.0, -c)), (D * 0.5 + 0.245, (s, 0.0, c))):
        _quad_world(sc, [wp(-L * 0.5 - 0.26, H - 0.02, fz), wp(L * 0.5 + 0.26, H - 0.02, fz),
                         wp(L * 0.5 + 0.26, H + 0.02, fz), wp(-L * 0.5 - 0.26, H + 0.02, fz)],
                    "TramKVGGreenDE", want_normal=fn, uv_scale=0.5)
    # Translucent BLEND safety glass (alpha 0.28, doubleSided) — never reads flat/opaque
    glass_m = "BusShelterGlassDE"
    # dark interior back lower kick-wall / info strip so glass reads as transparent shelter against bench
    _quad_world(sc, [wp(-L * 0.5 + 0.16, 0.36, D * 0.5 - 0.14), wp(L * 0.5 - 0.16, 0.36, D * 0.5 - 0.14),
                     wp(L * 0.5 - 0.16, 0.74, D * 0.5 - 0.14), wp(-L * 0.5 + 0.16, 0.74, D * 0.5 - 0.14)],
                "plinth_dark_de", want_normal=(s, 0, c), uv_scale=0.5)
    for k in range(3):
        xa = -L * 0.5 + 0.14 + k * (L - 0.28) / 3.0 + 0.03
        xb = -L * 0.5 + 0.14 + (k + 1) * (L - 0.28) / 3.0 - 0.03
        # double-sided translucent safety glass pane (single plane, doubleSided mat)
        g_p = [wp(xa, 0.74, D * 0.5 - 0.06), wp(xb, 0.74, D * 0.5 - 0.06),
               wp(xb, H - 0.08, D * 0.5 - 0.06), wp(xa, H - 0.08, D * 0.5 - 0.06)]
        _quad_world(sc, g_p, glass_m, want_normal=(s, 0, c), uv_rect=(0.0, 0.0, 1.0, 1.0))
        # subtle slim diagonal sky reflection bar (30% pane width, translucent-style cool white)
        xm0 = xa + (xb - xa) * 0.18
        xm1 = xa + (xb - xa) * 0.32
        sh_p = [wp(xm0, 0.80, D * 0.5 - 0.05), wp(xm1, 0.80, D * 0.5 - 0.05),
                wp(xm1, H - 0.14, D * 0.5 - 0.05), wp(xm0, H - 0.14, D * 0.5 - 0.05)]
        _quad_world(sc, sh_p, "ShelterGlassSheenDE", want_normal=(s, 0, c), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # side glass ends (both ends translucent BLEND)
    _quad_world(sc, [wp(L * 0.5 - 0.08, 0.38, -D * 0.5 + 0.12), wp(L * 0.5 - 0.08, 0.38, D * 0.5 - 0.12),
                     wp(L * 0.5 - 0.08, H - 0.08, D * 0.5 - 0.12), wp(L * 0.5 - 0.08, H - 0.08, -D * 0.5 + 0.12)],
                glass_m, want_normal=(c, 0, -s), uv_rect=(0.0, 0.0, 1.0, 1.0))
    _quad_world(sc, [wp(-L * 0.5 + 0.12, 0.38, D * 0.5 - 0.12), wp(-L * 0.5 + 0.12, 0.38, -D * 0.5 + 0.12),
                     wp(-L * 0.5 + 0.12, H - 0.08, -D * 0.5 + 0.12), wp(-L * 0.5 + 0.12, H - 0.08, D * 0.5 - 0.12)],
                glass_m, want_normal=(-c, 0, s), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # bench inside along back
    _add_fast_bench(sc, *wp(-0.15, 0.0, D * 0.5 - 0.38)[::2], yaw_deg=yaw_deg + 180.0, base_y=deck_y - 0.02, length=min(2.4, L - 2.0))
    # timetable / ad vitrine on flat end (bold red KVG poster + metal frame)
    p_ts = wp(-L * 0.5 + 0.05, 1.05, 0.0)
    _add_box_local_rot(sc, p_ts[0], yb + 1.38, p_ts[2], 0.09, 1.82, 1.06, yaw, "plinth_dark_de")
    ad_key = "ShopSign_KS063_AdVitrineDE"
    c_p = wp(-L * 0.5 - 0.01, 0.0, 0.0)
    ad_out = [
        (c_p[0], yb + 0.56, c_p[2] - 0.46),
        (c_p[0], yb + 0.56, c_p[2] + 0.46),
        (c_p[0], yb + 2.22, c_p[2] + 0.46),
        (c_p[0], yb + 2.22, c_p[2] - 0.46),
    ]
    _quad_world(sc, ad_out, ad_key, want_normal=(-c, 0.0, s), uv_rect=(0.0, 0.0, 1.0, 1.0))
    c_m = wp(-L * 0.5 + 0.105, 0.0, 0.0)
    ad_in = [
        (c_m[0], yb + 0.56, c_m[2] + 0.46),
        (c_m[0], yb + 0.56, c_m[2] - 0.46),
        (c_m[0], yb + 2.22, c_m[2] - 0.46),
        (c_m[0], yb + 2.22, c_m[2] + 0.46),
    ]
    _quad_world(sc, ad_in, ad_key, want_normal=(c, 0.0, -s), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # roof fascia KVG header band with "TRAM 4 KIRCHDITMOLD" poster
    hdr = [
        wp(-L * 0.5 - 0.24, H + 0.02, -D * 0.5 - 0.312),
        wp(L * 0.5 + 0.24, H + 0.02, -D * 0.5 - 0.312),
        wp(L * 0.5 + 0.24, H - 0.06, -D * 0.5 - 0.312),
        wp(-L * 0.5 - 0.24, H - 0.06, -D * 0.5 - 0.312),
    ]
    _quad_world(sc, hdr, "ShopSign_KS063_LedDisplayDE", want_normal=(-s, 0.0, -c), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # glass frame mullions
    for k in range(4):
        xa = -L * 0.5 + 0.14 + k * (L - 0.28) / 3.0
        p_m = wp(xa, 0.0, D * 0.5 - 0.06)
        _add_box_local_rot(sc, p_m[0], yb + 1.25, p_m[2], 0.060, 2.20, 0.060, yaw, "plinth_dark_de")
    # horizontal transom rail across back glass at 1.25m
    for xa, xb in ((-L * 0.5 + 0.12, L * 0.5 - 0.12),):
        p_a = wp(xa, 0.0, D * 0.5 - 0.06)
        p_b = wp(xb, 0.0, D * 0.5 - 0.06)
        _add_box_local_rot(sc, (p_a[0] + p_b[0]) * 0.5, yb + 1.25, (p_a[2] + p_b[2]) * 0.5, L - 0.24, 0.045, 0.045, yaw, "plinth_dark_de", skip_bottom=True)


def _add_departure_display(sc: MapScene, wx, wz, base_y, yaw_deg):
    """Bolder pole-mounted KVG Tram 4 LED departure display (1.34 x 0.72 m double-sided head on twin steel posts)."""
    yb = float(base_y)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    p = sc.to_local(wx, yb, wz)
    # twin galvanized/black support posts with green KVG collar
    for ox in (-0.38, 0.38):
        wp_ = (wx + ox * c, wz - ox * s)
        lp = sc.to_local(wp_[0], yb, wp_[1])
        sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2] - 0.40, lp[2] + 3.08, 0.060, "plinth_dark_de", segs=6, cap_top=True)
        sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2] + 1.36, lp[2] + 1.54, 0.065, "TramKVGGreenDE", segs=6, cap_top=False)
    # solar/battery top cap & dark housing box
    _add_box_local_rot(sc, wx, yb + 3.20, wz, 1.48, 0.72, 0.18, yaw, "plinth_dark_de")
    _add_box_local_rot(sc, wx, yb + 3.60, wz, 1.52, 0.09, 0.46, yaw, "TramKVGGreenDE")

    def wp(lx, ly, lz):
        return (wx + lx * c + lz * s, yb + ly, wz - lx * s + lz * c)

    # front & back LED faces inset into dark bezel
    for sgn, nx_, nz_ in ((-1.0, -s, -c), (1.0, s, c)):
        z_off = 0.095 * sgn
        lx0, lx1 = -0.68, 0.68
        f_pts = [wp(lx0, 2.90, z_off), wp(lx1, 2.90, z_off), wp(lx1, 3.52, z_off), wp(lx0, 3.52, z_off)]
        _quad_world(sc, f_pts, "ShopSign_KS063_LedDisplayDE", want_normal=(nx_, 0.0, nz_), uv_rect=(0.0, 0.0, 1.0, 1.0))


def _add_fast_bench(sc: MapScene, wx, wz, yaw_deg=0.0, base_y=None, length=1.8):
    wx, wz = float(wx), float(wz)
    yb = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def wp(lx, ly, lz):
        return (wx + lx * c + lz * s, yb + ly, wz - lx * s + lz * c)

    hl = length * 0.5
    # two concrete/steel side supports
    for lx in (-hl + 0.16, hl - 0.16):
        _add_box_local_rot(sc, wp(lx, 0, 0)[0], yb + 0.20, wp(lx, 0, 0)[2], 0.08, 0.42, 0.46, yaw, "GalvSteelDE")
    # 3 wooden seat slats
    for k, lz in enumerate((-0.14, 0.0, 0.14)):
        _add_box_local_rot(sc, wp(0, 0, lz)[0], yb + 0.45, wp(0, 0, lz)[2], length, 0.045, 0.115, yaw, "wood_bench_de")
    # back slats (two)
    for k, ly in enumerate((0.64, 0.80)):
        p = wp(0, 0, 0.22 + k * 0.04)
        _add_box_local_rot(sc, p[0], yb + ly, p[2], length, 0.10, 0.045, yaw, "wood_bench_de")
    # back posts
    for lx in (-hl + 0.16, hl - 0.16):
        p = wp(lx, 0, 0.22)
        _add_box_local_rot(sc, p[0], yb + 0.58, p[2], 0.07, 0.66, 0.06, yaw, "GalvSteelDE")


def _add_fast_bollard(sc: MapScene, wx, wz, base_y=None, height=0.92):
    wx, wz = float(wx), float(wz)
    yb = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    p = sc.to_local(wx, yb, wz)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] - 0.20, p[2] + height, 0.062, "plinth_dark_de", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] + height - 0.18, p[2] + height - 0.09, 0.066, "WhiteFrameDE", segs=6, cap_top=False)


def _add_street_lamp(sc: MapScene, wx, wz, height=7.8):
    wx, wz = float(wx), float(wz)
    gvals = []
    for ox, oz in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5), (1.4, 0), (1.4, 0.4), (1.4, -0.4)):
        gvals.append(sc.ground_y(wx + ox, wz + oz))
    gmin = min(gvals)
    p = sc.to_local(wx, gmin, wz)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] - 0.65, p[2] + 0.95, 0.135, "plinth_dark_de", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] + 0.85, p[2] + height, 0.070, "GalvSteelDE", segs=6, cap_top=False)
    _add_box_local_rot(sc, wx + 0.72, gmin + height + 0.01, wz, 1.50, 0.065, 0.075, 0.0, "GalvSteelDE")
    _add_box_local_rot(sc, wx + 1.42, gmin + height - 0.05, wz, 0.50, 0.12, 0.22, 0.0, "plinth_dark_de")


def _add_safe_street_lamps(sc: MapScene, pts_xz, spacing=46.0, height=7.8):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 8.0:
        return
    n_l = max(1, int(round(total / max(8.0, spacing))))
    placed = []
    for k in range(n_l + 1):
        s_t = k * total / n_l
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                break
        spot = _clear_spot(sc, x, z, pad=0.85, r_try=2.8)
        if spot is None:
            continue
        sx, sz = spot
        if any(math.hypot(sx - ox, sz - oz) < 13.0 for ox, oz in placed):
            continue
        placed.append((sx, sz))
        _add_street_lamp(sc, sx, sz, height=height)


def _add_catenary_corridor(scene: MapScene, corridor_pts, side_offset=4.8, wire_h=6.1):
    nodes = []
    for cx, cz in corridor_pts:
        placed = False
        for dx, dz in (
            (-side_offset, 0.0), (side_offset, 0.0), (0.0, -side_offset), (0.0, side_offset),
            (-side_offset - 1.6, 2.2), (side_offset + 1.6, -2.2),
            (-side_offset - 2.6, -3.2), (side_offset + 2.6, 3.2),
        ):
            mx, mz = cx + dx, cz + dz
            if _covers_asphalt(scene, mx, mz, pad=0.55) or _in_bld(mx, mz, pad=0.35) or _in_church(mx, mz, pad=0.7):
                continue
            my = scene.ground_y(mx, mz)
            lx, ly, lz = scene.to_local(mx, my, mz)
            scene.mesh.add_cylinder_world(lx, ly, lz - 0.85, lz + 0.32, 0.20, "concrete_conc", segs=6, cap_top=True)
            scene.mesh.add_cylinder_world(lx, ly, lz + 0.28, lz + 8.3, 0.095, "CatenaryMastGreenDE", segs=6, cap_top=True)
            arm_yaw = math.atan2(cz - mz, cx - mx)
            arm_len = math.hypot(cx - mx, cz - mz) + 0.4
            _add_box_local_rot(scene, (mx + cx) * 0.5, my + 7.9, (mz + cz) * 0.5, arm_len, 0.075, 0.075, arm_yaw, "CatenaryWireSteelDE")
            # diagonal stay rod
            _add_box_local_rot(scene, (mx * 0.72 + cx * 0.28), my + 7.15, (mz * 0.72 + cz * 0.28), arm_len * 0.55, 0.048, 0.048, arm_yaw, "CatenaryWireSteelDE")
            # Ceramic tensioning insulators on cantilever arm (lean: 2 per mast at segs=4 keeps GLB budget healthy)
            ux_arm, uz_arm = (cx - mx) / (arm_len or 1.0), (cz - mz) / (arm_len or 1.0)
            for frac in (0.20, 0.88):
                ix_ = mx + (cx - mx) * frac
                iz_ = mz + (cz - mz) * frac
                _add_cylinder_world_m(scene, ix_, my + 7.74, iz_, 0.10, my + 8.06, 0.10, "CatenaryInsulatorDE", segs=4)
            nodes.append((cx, scene.ground_y(cx, cz) + wire_h, cz))
            placed = True
            break
        if not placed:
            nodes.append((cx, scene.ground_y(cx, cz) + wire_h, cz))
    # Thickened contact wire + parallel messenger wire 0.85m above + vertical droppers & cross-span tie-ins
    for i in range(len(nodes) - 1):
        ax, ay, az = nodes[i]
        bx, by, bz = nodes[i + 1]
        dist_seg = math.hypot(bx - ax, bz - az)
        if dist_seg > 55.0:
            continue
        dx_, dz_ = bx - ax, bz - az
        dl_ = math.hypot(dx_, dz_) or 1.0
        # 1) Lower contact wire (thickened 0.048m vertical & 0.044m horizontal crossed ribbons)
        w0 = scene.to_local(ax, ay, az)
        w1 = scene.to_local(bx, by, bz)
        scene.mesh.add_quad_auto_uv(
            (w0[0], w0[1] - 0.048, w0[2]), (w1[0], w1[1] - 0.048, w1[2]),
            (w1[0], w1[1] + 0.048, w1[2]), (w0[0], w0[1] + 0.048, w0[2]),
            "CatenaryWireSteelDE",
        )
        nx_, nz_ = -dz_ / dl_ * 0.044, dx_ / dl_ * 0.044
        q0 = scene.to_local(ax + nx_, ay, az + nz_)
        q1 = scene.to_local(bx + nx_, by, bz + nz_)
        q2 = scene.to_local(bx - nx_, by, bz - nz_)
        q3 = scene.to_local(ax - nx_, ay, az - nz_)
        scene.mesh.add_quad_auto_uv(q0, q1, q2, q3, "CatenaryWireSteelDE")
        # 2) Messenger wire 0.85m above contact wire (sagging slightly at midpoint)
        m_h = 0.85
        mx_w, mg_y, mz_w = (ax + bx) * 0.5, (ay + by) * 0.5 + m_h - 0.12, (az + bz) * 0.5
        for (pa, pb) in (((ax, ay + m_h, az), (mx_w, mg_y, mz_w)), ((mx_w, mg_y, mz_w), (bx, by + m_h, bz))):
            p0 = scene.to_local(*pa)
            p1 = scene.to_local(*pb)
            scene.mesh.add_quad_auto_uv(
                (p0[0], p0[1] - 0.038, p0[2]), (p1[0], p1[1] - 0.038, p1[2]),
                (p1[0], p1[1] + 0.038, p1[2]), (p0[0], p0[1] + 0.038, p0[2]),
                "CatenaryWireSteelDE",
            )
            rx_, rz_ = -dz_ / dl_ * 0.036, dx_ / dl_ * 0.036
            r0 = scene.to_local(pa[0] + rx_, pa[1], pa[2] + rz_)
            r1 = scene.to_local(pb[0] + rx_, pb[1], pb[2] + rz_)
            r2 = scene.to_local(pb[0] - rx_, pb[1], pb[2] - rz_)
            r3 = scene.to_local(pa[0] - rx_, pa[1], pa[2] - rz_)
            scene.mesh.add_quad_auto_uv(r0, r1, r2, r3, "CatenaryWireSteelDE")
        # 3) Vertical droppers connecting messenger wire to contact wire (~every 11m)
        n_drop = max(1, int(dist_seg / 11.0))
        for kd in range(1, n_drop):
            td = kd / float(n_drop)
            ddx = ax + dx_ * td
            ddz = az + dz_ * td
            dy_c = ay + (by - ay) * td
            dy_m = dy_c + m_h + 0.06 - 0.24 * math.sin(math.pi * td)
            dp0 = scene.to_local(ddx, dy_c, ddz)
            dp1 = scene.to_local(ddx, dy_m, ddz)
            scene.mesh.add_quad_auto_uv(
                (dp0[0], dp0[1], dp0[2] - 0.022), (dp1[0], dp1[1], dp1[2] - 0.022),
                (dp1[0], dp1[1], dp1[2] + 0.022), (dp0[0], dp0[1], dp0[2] + 0.022),
                "CatenaryWireSteelDE",
            )
            scene.mesh.add_quad_auto_uv(
                (dp0[0] - 0.022, dp0[1], dp0[2]), (dp1[0] - 0.022, dp1[1], dp1[2]),
                (dp1[0] + 0.022, dp1[1], dp1[2]), (dp0[0] + 0.022, dp0[1], dp0[2]),
                "CatenaryWireSteelDE",
            )


def _add_tram_rails_rm(sc: MapScene, rails, box):
    """Embedded double tram rails (gauge 1.435m) + dark cobbled rail bed strip (RM_* lift 0.010-0.032m)."""
    x0b, x1b, z0b, z1b = box
    count = 0
    for rail in rails:
        if int(rail.get("kind", 0)) != 0:
            continue
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            p0 = (float(pts[i][0]), float(pts[i][2]))
            p1 = (float(pts[i + 1][0]), float(pts[i + 1][2]))
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz)
            if L < 0.25:
                continue
            n_sub = max(1, int(math.ceil(L / 3.5)))
            tx, tz = dx / L, dz / L
            nx, nz = -tz, tx
            for k in range(n_sub):
                ta, tb = k / float(n_sub), (k + 1) / float(n_sub)
                xa, za = p0[0] + dx * ta, p0[1] + dz * ta
                xb, zb = p0[0] + dx * tb, p0[1] + dz * tb
                mx, mz = (xa + xb) * 0.5, (za + zb) * 0.5
                if not (x0b <= mx < x1b and z0b <= mz < z1b):
                    continue
                # Darker cobbled rail bed strip (1.95m wide, RM_* lift ~0.016m above asphalt -> exempt & in +0.005..0.040 range)
                bhw = 0.98
                bcorners = [
                    (xa + nx * bhw, za + nz * bhw),
                    (xa - nx * bhw, za - nz * bhw),
                    (xb - nx * bhw, zb - nz * bhw),
                    (xb + nx * bhw, zb + nz * bhw),
                ]
                if all(_has_road(sc, qx, qz) for qx, qz in bcorners):
                    ys_b = [_bed_y(sc, qx, qz) + 0.016 for qx, qz in bcorners]
                    # Only emit when all 4 corners are cleanly on GM_ASPHALT & lift uniform
                    if max(ys_b) - min(ys_b) < 0.08:
                        bpts = [(bcorners[j][0], ys_b[j], bcorners[j][1]) for j in range(4)]
                        _quad_world(sc, bpts, "RM_TramRailBedDE", force_up=True, uv_rect=(0.0, 0.0, 2.0, 2.0))
                for side in (-0.7175, 0.7175):
                    rxa, rza = xa + nx * side, za + nz * side
                    rxb, rzb = xb + nx * side, zb + nz * side
                    if not (_has_road(sc, rxa, rza) and _has_road(sc, rxb, rzb)):
                        continue
                    ya = _bed_y(sc, rxa, rza) + 0.026
                    yb = _bed_y(sc, rxb, rzb) + 0.026
                    hw = 0.052
                    a = (rxa + nx * hw, ya, rza + nz * hw)
                    b = (rxa - nx * hw, ya, rza - nz * hw)
                    c = (rxb - nx * hw, yb, rzb - nz * hw)
                    d = (rxb + nx * hw, yb, rzb + nz * hw)
                    _quad_world(sc, [a, b, c, d], "RM_TramRailSteel", force_up=True, uv_rect=(0.0, 0.0, 1.0, 3.0))
                    count += 1
    return count


def _add_safe_crosswalk(sc: MapScene, p0, p1, width=3.0):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.2:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    n_bars = max(3, int(L / 1.0))
    pitch = L / n_bars
    bar_w = min(0.50, pitch * 0.50)
    for b in range(n_bars):
        uc = (b + 0.5) * pitch
        u_a, u_b = uc - bar_w * 0.5, uc + bar_w * 0.5
        nv = max(1, int(math.ceil(width / 1.0)))
        for iv in range(nv):
            va = -width * 0.5 + width * iv / nv
            vb = -width * 0.5 + width * (iv + 1) / nv
            corners = [
                (x0 + ux * u_a + vx * va, z0 + uz * u_a + vz * va),
                (x0 + ux * u_a + vx * vb, z0 + uz * u_a + vz * vb),
                (x0 + ux * u_b + vx * vb, z0 + uz * u_b + vz * vb),
                (x0 + ux * u_b + vx * va, z0 + uz * u_b + vz * va),
            ]
            if not all(_has_road(sc, cx_, cz_) for cx_, cz_ in corners):
                mx_ = sum(c[0] for c in corners) / 4.0
                mz_ = sum(c[1] for c in corners) / 4.0
                if not _has_road(sc, mx_, mz_):
                    continue
                corners = [(mx_ + (cx_ - mx_) * 0.70, mz_ + (cz_ - mz_) * 0.70) for cx_, cz_ in corners]
            ys = [_bed_y(sc, cx_, cz_) + 0.021 for cx_, cz_ in corners]
            pts = [(corners[i][0], ys[i], corners[i][1]) for i in range(4)]
            _quad_world(sc, pts, "RM_CrosswalkStripeDE", force_up=True, uv_rect=(0.0, 0.0, 1.0, 1.0))


_STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z350": (0.00, 0.00, 0.25, 0.50),
}


def _add_stvo(sc: MapScene, x, z, yaw_deg, code="Z205"):
    """Grounded German StVO traffic sign on galvanized pole (single grounded pole + attached atlas plate)."""
    spot = _clear_spot(sc, x, z, pad=0.55, r_try=2.0)
    if spot is None:
        return
    wx, wz = float(spot[0]), float(spot[1])
    gvals = [sc.ground_y(wx + ox, wz + oz) for ox, oz in ((0, 0), (0.35, 0), (-0.35, 0), (0, 0.35), (0, -0.35))]
    gmin = min(gvals)
    p = sc.to_local(wx, gmin, wz)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] - 0.30, p[2] + 2.24, 0.034, "GalvSteelDE", segs=6, cap_top=True)
    # sign plate facing yaw_deg (Blender Z-up convention: 0 = +X East)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    # outward normal in world XZ for yaw: (+cos, -sin)
    nx, nz = c, -s
    tx, tz = s, c  # tangent horizontal across plate
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.62, 0.62)
    cy = gmin + 1.88
    d = 0.032
    # back panel (DarkMetalFrameDE) slightly behind front
    corners_f = [(wx + nx * d - tx * pw * 0.5, cy - ph * 0.5, wz + nz * d - tz * pw * 0.5),
                 (wx + nx * d + tx * pw * 0.5, cy - ph * 0.5, wz + nz * d + tz * pw * 0.5),
                 (wx + nx * d + tx * pw * 0.5, cy + ph * 0.5, wz + nz * d + tz * pw * 0.5),
                 (wx + nx * d - tx * pw * 0.5, cy + ph * 0.5, wz + nz * d - tz * pw * 0.5)]
    corners_b = [(q[0] - nx * 0.045, q[1], q[2] - nz * 0.045) for q in corners_f]
    _quad_world(sc, corners_b, "plinth_dark_de", want_normal=(-nx, 0.0, -nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    _quad_world(sc, [corners_b[0], corners_b[3], corners_b[2], corners_b[1]], "plinth_dark_de", want_normal=(-nx, 0.0, -nz))
    uvr = _STVO_UV.get(code, (0.0, 0.5, 0.25, 1.0))
    _quad_world(sc, corners_f, "StvoSignsAtlasDE", want_normal=(nx, 0.0, nz), uv_rect=uvr)
    # thin side rim
    for i in range(4):
        j = (i + 1) % 4
        q0, q1 = corners_b[i], corners_b[j]
        r0, r1 = corners_f[i], corners_f[j]
        mx = (q0[0] + q1[0]) * 0.5 - wx
        mz = (q0[2] + q1[2]) * 0.5 - wz
        _quad_world(sc, [q0, q1, r1, r0], "plinth_dark_de", want_normal=(mx, 0.0, mz))


# ---------------------------------------------------------------------------
# Buildings
# ---------------------------------------------------------------------------

def _pick_style(bld, idx, corridor, area):
    h = float(bld.get("height_m") or 10.0)
    name = (bld.get("name") or "").strip()
    btype = (bld.get("building_type") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    hist = bool(bld.get("historic"))
    if name == "Altes Schulhaus":
        return "plaster_warm_de", "hip", "roof_slate_de"
    if name == "Gemeindehaus":
        return "plaster_cream_de", "gable", "roof_clay_de"
    if name == "Altes Pfarrhaus":
        return "brick_red_de", "hip", "roof_slate_de"
    if name in ("Edeka", "EDEKA Getraenkemarkt") or "EDEKA" in name or "Edeka" in name:
        return ("plaster_cream_de" if "Getraenk" not in name else "plaster_grey_de"), "flat", "roof_slate_de"
    if name == "Niva Home Concept":
        return "plaster_cream_de", "flat", "roof_slate_de"
    if "Turnhalle" in name:
        return "plaster_warm_de", "gable", "roof_slate_de"
    if name == "Umspannwerk West":
        return "brick_red_de", "flat", "concrete_conc"
    if name == "VfL Kassel":
        return "plaster_warm_de", "flat", "roof_slate_de"
    if "Tankstelle" in name:
        return "plaster_cream_de", "flat", "roof_slate_de"
    if "Scanhaus" in name:
        return "plaster_grey_de", "gable", "roof_slate_de"
    if btype in ("retail", "commercial", "supermarket", "warehouse") and area > 110:
        wall = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"][idx % 3]
        return wall, "flat", ("roof_slate_de" if idx % 2 == 0 else "concrete_conc")
    if btype in ("school", "sports_hall"):
        return ("plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"), "flat", "roof_slate_de"
    if "flat" in rshape or h >= 15.5:
        return ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"][idx % 3], "flat", ("roof_slate_de" if idx % 2 == 0 else "concrete_conc")
    if area < 38.0:
        # Lean rear sheds / outbuildings: warm natural timber / sage / ochre / cream palette (garden sheds, not concrete blocks)
        wall = ["plaster_warm_de", "PlasterSageDE", "PlasterOchreDE", "plaster_cream_de"][idx % 4]
        roof = "flat" if (idx % 5 == 0 or "flat" in rshape) else "gable"
        rmat = ["roof_clay_de", "roof_slate_de", "roof_clay_dark_de", "roof_clay_amber_de"][idx % 4]
        return wall, roof, rmat
    wall = WALL_MATS_LIGHT[(idx * 7 + 3) % len(WALL_MATS_LIGHT)]
    if hist or btype in ("apartments", "residential", "yes", "house", "detached", "semidetached_house", "terrace"):
        wall = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE", "plaster_cream_de", "plaster_warm_de", "PlasterSageDE"][idx % 7]
    # Varied Hessian clay & slate roof tones (same texture image, different baseColorFactor -> 0 extra KB)
    clay_variants = ["roof_clay_de", "roof_clay_dark_de", "roof_clay_amber_de", "roof_clay_de", "roof_clay_dark_de"]
    slate_variants = ["roof_slate_de", "roof_slate_dark_de", "roof_slate_blue_de", "roof_slate_graphite_de", "roof_slate_steel_de", "roof_slate_silver_de", "roof_slate_dark_de"]
    if "hip" in rshape or "mansard" in rshape or "pyramidal" in rshape:
        roof = "hip"
        rmat = slate_variants[idx % len(slate_variants)] if ("slate" in rcol or "grey" in rcol) else clay_variants[idx % len(clay_variants)]
    elif "flat" in rshape:
        roof, rmat = "flat", "concrete_conc"
    else:
        roof = "gable" if idx % 5 != 0 else "hip"
        rmat = clay_variants[idx % len(clay_variants)] if (idx % 3 != 0 and "slate" not in rcol) else slate_variants[idx % len(slate_variants)]
    return wall, roof, rmat


def _emit_balcony_fast(sc: MapScene, fr, uc, wy, ww=2.35, depth=0.78, railing_h=0.98, mat_slab="BalconySlabDE", mat_rail="RailIronDE"):
    """Compact 3D German apartment balcony: concrete slab + projecting metal railing (checked clear of asphalt)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Check outer corners & midpoints strictly clear of asphalt/church
    chk = [wp(uc - ww * 0.5, wy, depth), wp(uc + ww * 0.5, wy, depth),
           wp(uc, wy, depth), wp(uc - ww * 0.5, wy, depth * 0.5), wp(uc + ww * 0.5, wy, depth * 0.5)]
    if any(_covers_asphalt(sc, q[0], q[2], pad=0.18) or _in_church(q[0], q[2], pad=0.15) for q in chk):
        return False
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    th = 0.14
    # Slab: top, bottom, front fascia, 2 side fascia
    a0 = wp(u0, wy, 0.02); a1 = wp(u1, wy, 0.02)
    b0 = wp(u0, wy, depth); b1 = wp(u1, wy, depth)
    a0b = wp(u0, wy - th, 0.02); a1b = wp(u1, wy - th, 0.02)
    b0b = wp(u0, wy - th, depth); b1b = wp(u1, wy - th, depth)
    _quad_world(sc, [a0, a1, b1, b0], mat_slab, force_up=True)
    _quad_world(sc, [b0b, b1b, b1, b0], mat_slab, want_normal=(nx, 0.0, nz))
    _quad_world(sc, [a0b, b0b, b0, a0], mat_slab, want_normal=(-ux, 0.0, -uz))
    _quad_world(sc, [a1b, b1b, b1, a1], mat_slab, want_normal=(ux, 0.0, uz))
    # Railing: top rail bar (front + 2 sides) + solid/glass balustrade front panel + 2 side panels
    ry1 = wy + railing_h
    ry0 = wy + 0.06
    # solid dark metal / glass front panel (1 quad) + top bar (1 quad) + 2 side panels (2 quads)
    f0t = wp(u0, ry1, depth); f1t = wp(u1, ry1, depth)
    f0b = wp(u0, ry0, depth); f1b = wp(u1, ry0, depth)
    _quad_world(sc, [f0b, f1b, f1t, f0t], "BalconyRailPanelDE", want_normal=(nx, 0.0, nz))
    _quad_world(sc, [f0t, f1t, wp(u1, ry1 + 0.055, depth), wp(u0, ry1 + 0.055, depth)], mat_rail, want_normal=(nx, 0.0, nz))
    for ue, sgn in ((u0, -1.0), (u1, 1.0)):
        s0b = wp(ue, ry0, 0.02); s1b = wp(ue, ry0, depth)
        s0t = wp(ue, ry1, 0.02); s1t = wp(ue, ry1, depth)
        _quad_world(sc, [s0b, s1b, s1t, s0t], "BalconyRailPanelDE", want_normal=(ux * sgn, 0.0, uz * sgn))
    return True


def _emit_dormer_fast(sc: MapScene, bh, fr, uc, ww=1.42, hh=1.22, depth_frac=0.36):
    """Compact gabled roof dormer (front wall + glass + tiny pitched roof) on main slope; avoids floating."""
    # Vertical placement: start partway up from eave_y, only if roof_h is tall enough
    if bh.roof_h < 1.6:
        return False
    y_base = bh.eave_y - 0.12
    y_top = y_base + hh
    if y_top > bh.eave_y + bh.roof_h * 0.72:
        y_top = bh.eave_y + bh.roof_h * 0.72
        if y_top - y_base < 0.85:
            return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    dep = 0.52
    # Front wall box: 3 quads (front, 2 sides, plus top gable tri)
    p0 = wp(u0, y_base, dep); p1 = wp(u1, y_base, dep)
    p2 = wp(u1, y_top, dep); p3 = wp(u0, y_top, dep)
    q0 = wp(u0, y_base, 0.0); q1 = wp(u1, y_base, 0.0)
    _quad_world(sc, [p0, p1, p2, p3], bh.wall_mat, want_normal=(nx, 0.0, nz))
    _quad_world(sc, [q0, p0, p3, wp(u0, y_top, 0.0)], bh.wall_mat, want_normal=(-ux, 0.0, -uz))
    _quad_world(sc, [q1, p1, p2, wp(u1, y_top, 0.0)], bh.wall_mat, want_normal=(ux, 0.0, uz))
    # Small dormer window glass + frame (compact 2 quads)
    wu0, wu1 = uc - ww * 0.28, uc + ww * 0.28
    wy0, wy1 = y_base + 0.26, y_top - 0.18
    if wy1 - wy0 > 0.42:
        _quad_world(sc, [wp(wu0 - 0.06, wy0 - 0.06, dep + 0.02), wp(wu1 + 0.06, wy0 - 0.06, dep + 0.02),
                         wp(wu1 + 0.06, wy1 + 0.06, dep + 0.02), wp(wu0 - 0.06, wy1 + 0.06, dep + 0.02)],
                    "WhiteFrameDE", want_normal=(nx, 0.0, nz))
        _quad_world(sc, [wp(wu0, wy0, dep + 0.035), wp(wu1, wy0, dep + 0.035),
                         wp(wu1, wy1, dep + 0.035), wp(wu0, wy1, dep + 0.035)],
                    "THA7WindowAtlasDE", want_normal=(nx, 0.0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Tiny gabled roof: 2 slopes + front gable triangle
    ov = 0.10
    ridge_y = y_top + 0.44
    fl0 = wp(u0 - ov, y_top - 0.06, dep + 0.08)
    fr_0 = wp(u1 + ov, y_top - 0.06, dep + 0.08)
    bk0 = wp(u0 - ov, y_top - 0.06, -0.04)
    bk1 = wp(u1 + ov, y_top - 0.06, -0.04)
    rg0 = wp(uc, ridge_y, dep - dep * depth_frac)
    rg1 = wp(uc, ridge_y, -0.04)
    _quad_world(sc, [fl0, bk0, rg1, rg0], bh.roof_mat, force_up=True)
    _quad_world(sc, [fr_0, bk1, rg1, rg0], bh.roof_mat, force_up=True)
    _tri_orient(sc, [wp(u0 - ov, y_top - 0.05, dep + 0.08), wp(u1 + ov, y_top - 0.05, dep + 0.08), rg0],
                bh.wall_mat, (nx, 0.0, nz))
    return True


def _emit_shop_style(sc: MapScene, fr, y_bot, floor_h, eave_y, sign_text, idx, awning=True):
    """Compact shopfront with crisp TrueType fascia sign & optional awning."""
    L = fr["L"]
    if L < 4.4:
        return False
    m = max(0.30, min(0.70, L * 0.065))
    u0, u1 = m, L - m
    if u1 - u0 < 3.0:
        return False
    gh = min(3.35, max(2.45, floor_h * 1.08))
    if gh > (eave_y - y_bot) - 0.45:
        gh = max(2.15, (eave_y - y_bot) - 0.45)
    y0 = y_bot + 0.12
    y1 = y_bot + gh - 0.66
    if y1 - y0 < 1.3:
        return False
    fmat = "DarkMetalFrameDE"
    # dark frame backing
    _face_quad(sc, fr, u0 - 0.08, u1 + 0.08, y0 - 0.12, y1 + 0.14, 0.030, fmat)
    npan = max(2, min(5, int(round((u1 - u0) / 2.25))))
    step = (u1 - u0) / npan
    gap = 0.14
    for k in range(npan):
        pa = u0 + k * step + gap * 0.5
        pb = u0 + (k + 1) * step - gap * 0.5
        _face_quad(sc, fr, pa, pb, y0, y1, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        if y1 - y0 > 1.9:
            ym = y0 + (y1 - y0) * 0.72
            _face_quad(sc, fr, pa, pb, ym - 0.045, ym + 0.045, 0.055, fmat)
    # base kickplate
    _face_quad(sc, fr, u0 - 0.06, u1 + 0.06, y_bot - 0.02, y0 - 0.12, 0.060, "plinth_dark_de")
    # fascia with sign texture
    fy0 = y1 + 0.22
    fy1 = min(y_bot + gh + 0.02, fy0 + 0.62)
    if fy1 - fy0 > 0.26 and sign_text:
        key, uvr = _shop_sign_uv_rect(sc, sign_text)
        _face_quad(sc, fr, u0 - 0.10, u1 + 0.10, fy0 - 0.02, fy1 + 0.02, 0.072, fmat)
        if key and uvr:
            _face_quad(sc, fr, u0 - 0.04, u1 + 0.04, fy0 + 0.04, fy1 - 0.04, 0.090, key, uv_rect=uvr)
    # fabric awning (sloped top + front valance)
    if awning and idx % 3 != 2:
        amat = ["RedSteelDE", "AwnGreenDE", "AwnBlueDE", "AwnOchreDE", "AwnCreamDE"][idx % 5]
        aw_y = fy0 + 0.06
        aw_d = 0.88
        aw_drop = 0.34
        aw_u0, aw_u1 = u0 + 0.18, u1 - 0.18
        if aw_u1 - aw_u0 > 1.8:
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]

            def wp(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            t0 = wp(aw_u0, aw_y, 0.06); t1 = wp(aw_u1, aw_y, 0.06)
            f0 = wp(aw_u0, aw_y - aw_drop, aw_d); f1 = wp(aw_u1, aw_y - aw_drop, aw_d)
            # Guard awning protrusion against asphalt
            if not any(_covers_asphalt(sc, q[0], q[2], pad=0.12) for q in (f0, f1)):
                _quad_world(sc, [t0, t1, f1, f0], amat, force_up=True)
                v0 = wp(aw_u0, aw_y - aw_drop - 0.16, aw_d); v1 = wp(aw_u1, aw_y - aw_drop - 0.16, aw_d)
                _quad_world(sc, [v0, v1, f1, f0], amat, want_normal=(nx, 0.0, nz))
    return True


class _CompactBuilding:
    """Lightweight building handle compatible with _build_fast_building & detail helpers."""

    def __init__(self, footprint, edges, plinth_top_y, eave_y, roof_h, wall_mat, roof_mat):
        self.footprint = footprint
        self.faces = {str(i): dict(fr) for i, fr in enumerate(edges)}
        self.n_edges = len(edges)
        self.plinth_top_y = plinth_top_y
        self.eave_y = eave_y
        self.roof_h = roof_h
        self.wall_mat = wall_mat
        self.roof_mat = roof_mat

    def flush_faces(self):
        return


def _build_compact_shell(sc: MapScene, fp, floors, floor_h, roof, roof_mat, wall_mat, plinth_h, name,
                         with_plinth=True):
    """Compact grounded German house shell (~36-52 verts vs 116-174 mapkit) with clean gable/hip/flat roof,
    outward wall quads, eaves overhang, plinth band and exact collision box/mask data."""
    import mapkit.architecture as _ak
    pts = _clean_poly(fp, eps=0.2, max_pts=6)
    if len(pts) < 3:
        return None
    # physical CCW (shoelace < 0 in world X,Z with Z south) so edge outward normal is (-uz, ux)
    if _poly_signed_area(pts) > 0.0:
        pts = list(reversed(pts))
    fp_area = abs(_poly_signed_area(pts))
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    gmin = float(_ak.footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=1.0))
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        for px, pz in (a, b, ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)):
            gy = float(_ak.footprint_min_ground_y(sc.fsb, px, pz, footprint_r=0.8))
            if gy < gmin:
                gmin = gy
    base = gmin - 1.8
    plinth_top = gmin + plinth_h
    eave = plinth_top + floors * floor_h
    edges = []
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        edges.append(_face_from_world(a, b, cx, cz))
    Ls = [e["L"] for e in edges]
    short_span = min(Ls[0], Ls[1]) if n == 4 else min(Ls)
    if roof == "flat":
        roof_h = 0.55
    elif roof == "hip":
        roof_h = min(3.4, max(1.5, short_span * 0.28))
    else:
        roof_h = min(3.6, max(1.6, short_span * 0.30))

    # Walls + optional plinth band (buried 1.8m skirt prevents any levitation)
    plinth_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"
    if roof == "flat":
        top_y = eave + roof_h
        for e in edges:
            if with_plinth:
                _face_quad(sc, e, 0.0, e["L"], base, plinth_top, 0.0, plinth_mat)
                _face_quad(sc, e, 0.0, e["L"], plinth_top, eave, 0.0, wall_mat)
            else:
                _face_quad(sc, e, 0.0, e["L"], base, eave, 0.0, wall_mat)
            _face_quad(sc, e, 0.0, e["L"], eave, top_y, 0.0, wall_mat)
        cap = []
        for i in range(n):
            p = pts[i]
            nc = (edges[i]["nx"], edges[i]["nz"])
            npv = (edges[(i - 1) % n]["nx"], edges[(i - 1) % n]["nz"])
            cap.append((p[0] + (nc[0] + npv[0]) * 0.10, top_y + 0.06, p[1] + (nc[1] + npv[1]) * 0.10))
        _quad_world(sc, cap, roof_mat, force_up=True, uv_scale=0.5)
    else:
        for e in edges:
            if with_plinth:
                _face_quad(sc, e, 0.0, e["L"], base, plinth_top, 0.0, plinth_mat)
                _face_quad(sc, e, 0.0, e["L"], plinth_top, eave, 0.0, wall_mat)
            else:
                _face_quad(sc, e, 0.0, e["L"], base, eave, 0.0, wall_mat)

    if roof != "flat":
        ov = 0.30
        y_e = eave - 0.08
        y_r = eave + roof_h
        nrm = [(e["nx"], e["nz"]) for e in edges]
        exp_pts = []
        for i in range(n):
            p = pts[i]
            nc = nrm[i]; npv = nrm[(i - 1) % n]
            exp_pts.append((p[0] + (nc[0] + npv[0]) * ov, p[1] + (nc[1] + npv[1]) * ov))
        L0, L1 = Ls[0], Ls[1]
        if roof == "gable":
            if L0 >= L1:
                long_dir = (edges[0]["ux"], edges[0]["uz"])
                long_edges = (0, 2)
                end_edges = (1, 3)
                r0 = ((pts[3][0] + pts[0][0]) * 0.5 - long_dir[0] * 0.05, (pts[3][1] + pts[0][1]) * 0.5 - long_dir[1] * 0.05)
                r1 = ((pts[1][0] + pts[2][0]) * 0.5 + long_dir[0] * 0.05, (pts[1][1] + pts[2][1]) * 0.5 + long_dir[1] * 0.05)
            else:
                long_dir = (edges[1]["ux"], edges[1]["uz"])
                long_edges = (1, 3)
                end_edges = (0, 2)
                r0 = ((pts[0][0] + pts[1][0]) * 0.5, (pts[0][1] + pts[1][1]) * 0.5)
                r1 = ((pts[2][0] + pts[3][0]) * 0.5, (pts[2][1] + pts[3][1]) * 0.5)
            for li, (ra, rb) in zip(long_edges, ((r0, r1), (r1, r0))):
                j = (li + 1) % n
                _quad_world(sc, [(exp_pts[li][0], y_e, exp_pts[li][1]), (exp_pts[j][0], y_e, exp_pts[j][1]),
                                 (rb[0], y_r, rb[1]), (ra[0], y_r, ra[1])],
                            roof_mat, force_up=True, uv_scale=0.35)
            for gi in end_edges:
                j = (gi + 1) % n
                p_l = (exp_pts[gi][0], eave, exp_pts[gi][1])
                p_r = (exp_pts[j][0], eave, exp_pts[j][1])
                # ridge endpoint nearest each gable end
                if L0 >= L1:
                    apex = r1 if gi == 1 else r0
                else:
                    apex = r0 if gi == 0 else r1
                _tri_orient(sc, [p_l, p_r, (apex[0], y_r, apex[1])], wall_mat, (edges[gi]["nx"], 0.0, edges[gi]["nz"]))
            # slim eave fascia strip on the two long sides
            for li in long_edges:
                j = (li + 1) % n
                _quad_world(sc, [(exp_pts[li][0], y_e - 0.10, exp_pts[li][1]), (exp_pts[j][0], y_e - 0.10, exp_pts[j][1]),
                                 (exp_pts[j][0], y_e + 0.01, exp_pts[j][1]), (exp_pts[li][0], y_e + 0.01, exp_pts[li][1])],
                            "plinth_dark_de", want_normal=(nrm[li][0], 0.0, nrm[li][1]))
            # minimal soffit trim under gable-end overhang (horizontal underside shadow board; skip tiny sheds)
            if fp_area >= 40.0:
                for gi in end_edges:
                    j = (gi + 1) % n
                    _quad_world(sc, [(pts[gi][0], y_e - 0.055, pts[gi][1]), (pts[j][0], y_e - 0.055, pts[j][1]),
                                     (exp_pts[j][0], y_e - 0.055, exp_pts[j][1]), (exp_pts[gi][0], y_e - 0.055, exp_pts[gi][1])],
                                "plinth_dark_de", want_normal=(0.0, -1.0, 0.0), uv_scale=0.5)
        else:
            # clean hip roof (works for both L0>=L1 & L0<L1)
            if L0 >= L1:
                long_edges = (0, 2); end_edges = (1, 3)
                long_len, short_len = L0, L1
                ldir = (edges[0]["ux"], edges[0]["uz"])
            else:
                long_edges = (1, 3); end_edges = (0, 2)
                long_len, short_len = L1, L0
                ldir = (edges[1]["ux"], edges[1]["uz"])
            ecx = sum(p[0] for p in exp_pts) / n
            ecz = sum(p[1] for p in exp_pts) / n
            rhalf = max(0.0, (long_len - short_len) * 0.5 + 0.10)
            if rhalf > 0.10:
                r0 = (ecx - ldir[0] * rhalf, ecz - ldir[1] * rhalf)
                r1 = (ecx + ldir[0] * rhalf, ecz + ldir[1] * rhalf)
                for li, (ra, rb) in zip(long_edges, ((r0, r1), (r1, r0))):
                    j = (li + 1) % n
                    _quad_world(sc, [(exp_pts[li][0], y_e, exp_pts[li][1]), (exp_pts[j][0], y_e, exp_pts[j][1]),
                                     (rb[0], y_r, rb[1]), (ra[0], y_r, ra[1])],
                                roof_mat, force_up=True, uv_scale=0.35)
                # end slopes run from eave corners to the NEAREST ridge endpoint (r0 on edge 3/0 side, r1 on edge 1/2 side)
                for gi, apex, p_b in ((1, r1, exp_pts[2]), (3, r0, exp_pts[0])):
                    p_l = (exp_pts[gi][0], y_e, exp_pts[gi][1])
                    p_r = (p_b[0], y_e, p_b[1])
                    _tri_orient(sc, [p_l, p_r, (apex[0], y_r, apex[1])], roof_mat, (edges[gi]["nx"], 0.0, edges[gi]["nz"]))
            else:
                apex = (ecx, y_r, ecz)
                for li in range(n):
                    j = (li + 1) % n
                    p_l = (exp_pts[li][0], y_e, exp_pts[li][1])
                    p_r = (exp_pts[j][0], y_e, exp_pts[j][1])
                    _tri_orient(sc, [p_l, p_r, apex], roof_mat, (edges[li]["nx"], 0.0, edges[li]["nz"]))

    # exact collision box matching mapkit BuildingHandle._register_collision
    best = None
    for i in range(n):
        dx = pts[(i + 1) % n][0] - pts[i][0]; dz = pts[(i + 1) % n][1] - pts[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in pts]
        pv = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1 = min(pu), max(pu); v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best["area"]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            bx = uc * ux + vc * vx
            bz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                best = {"area": area, "cx": bx, "cz": bz, "length": lu, "width": lv, "yaw": yaw}
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = {"area": area, "cx": bx, "cz": bz, "length": lv, "width": lu, "yaw": yaw}
    if best is not None:
        sc.register_collision_box(
            box_id=name, kind="building",
            cx=best["cx"], cz=best["cz"],
            length=best["length"], width=best["width"], yaw_deg=best["yaw"],
            base_y=gmin, height=(plinth_h + floors * floor_h + roof_h),
            footprint_xz=[list(p) for p in pts],
        )
    return _CompactBuilding(pts, edges, plinth_top, eave, roof_h, wall_mat, roof_mat)


def _build_fast_building(sc: MapScene, b, idx, block_id, corridor, shop_label, shop_pos, bbox):
    # Preserve exact multi-vertex LoD2 footprint for large non-rectangular buildings (e.g. L-shaped Umspannwerk West)
    # instead of shrinking an OBB rect across its courtyard notch (which placed windows over asphalt).
    raw_poly = _clean_poly([(float(p[0]), float(p[1])) for p in (b.get("polygon_world") or [])], eps=0.25, max_pts=16) if b.get("polygon_world") else []
    raw_area = abs(_poly_signed_area(raw_poly)) if len(raw_poly) >= 3 else 0.0
    _is_fsb_syn = bool(b.get("_fsb_only"))
    if _is_fsb_syn:
        # Small uncovered FSB-only outbuildings (sheds/garages 6-40 m2): use exact raw footprint with a low
        # area floor so shrink_rect_clear_of_asphalt's 12 m2 guard does not reject them (they sit on open lawn).
        if len(raw_poly) < 3 or raw_area < 5.0:
            return None
        if _poly_signed_area(raw_poly) > 0.0:
            raw_poly = list(reversed(raw_poly))
        fp = [(max(bbox[0] + 0.82, min(bbox[1] - 0.82, p[0])), max(bbox[2] + 0.82, min(bbox[3] - 0.82, p[1]))) for p in raw_poly]
        area = abs(_poly_signed_area(fp))
        if area < 5.0:
            return None
        # Reject synth outbuildings whose raw footprint grazes live asphalt (0.36 m roof-eave clearance)
        # so finalize_clean_physics never has to drop any road-hit faces.
        _touch = False
        for _i2 in range(len(fp)):
            _a2, _b2 = fp[_i2], fp[(_i2 + 1) % len(fp)]
            _ns2 = max(1, int(math.ceil(math.hypot(_b2[0] - _a2[0], _b2[1] - _a2[1]) / 0.5)))
            for _k2 in range(_ns2 + 1):
                _t2 = _k2 / float(_ns2)
                if _covers_asphalt(sc, _a2[0] + (_b2[0] - _a2[0]) * _t2, _a2[1] + (_b2[1] - _a2[1]) * _t2, pad=0.36):
                    _touch = True
                    break
            if _touch:
                break
        if _touch:
            return None
        # Also reject synth outbuildings that would overlap an ALREADY-BUILT GT footprint or another synth shed:
        # the global FSB scan can't tell which neighbors are GT-covered; after sorting (synth first), GT neighbours
        # are checked here so adjacent garden sheds (e.g. allotment clusters) replace only the uncovered gaps.
        # Also reject synth outbuildings that overlap/abut an adjacent FSB neighbour or a GT building polygon:
        # the global FSB scan accepts adjacent polygons independently (e.g. allotment-house clusters where one
        # member is GT-matched and its neighbour is FSB-only), which caused overlapping shells + budget waste.
        _ovl = False
        _sfp = fp
        _sx0 = min(p[0] for p in _sfp)
        _sx1 = max(p[0] for p in _sfp)
        _sz0 = min(p[1] for p in _sfp)
        _sz1 = max(p[1] for p in _sfp)
        for _bx0, _bx1, _bz0, _bz1, _bb in _FSB_BOX_S:
            _bidx = int(_bb.get("idx", -1))
            if (int(b.get("_fsb_idx", -1)) == _bidx or float(_bb.get("area_m2") or 0.0) < 4.0
                    or (_bidx > int(b.get("_fsb_idx", -1)) and _bidx not in _FSB_COV_S)):
                continue  # only higher-idx duplicate or GT-covered FSB entry forces this shed out
            if _bx1 < _sx0 - 0.15 or _bx0 > _sx1 + 0.15 or _bz1 < _sz0 - 0.15 or _bz0 > _sz1 + 0.15:
                continue
            _op2 = [(float(q[0]), float(q[1])) for q in (_bb.get("poly") or [])]
            if len(_op2) < 3:
                continue
            if _point_in_poly((_sx0 + _sx1) * 0.5, (_sz0 + _sz1) * 0.5, _op2):
                _ovl = True
                break
            for _px3, _pz3 in _sfp:
                if _point_in_poly(_px3, _pz3, _op2):
                    _ovl = True
                    break
                for _oi2 in range(len(_op2)):
                    _oa2, _ob2 = _op2[_oi2], _op2[(_oi2 + 1) % len(_op2)]
                    _dx2, _dz2 = _ob2[0] - _oa2[0], _ob2[1] - _oa2[1]
                    _l22 = _dx2 * _dx2 + _dz2 * _dz2
                    _tt2 = max(0.0, min(1.0, ((_px3 - _oa2[0]) * _dx2 + (_pz3 - _oa2[1]) * _dz2) / (_l22 or 1.0)))
                    if math.hypot(_px3 - (_oa2[0] + _dx2 * _tt2), _pz3 - (_oa2[1] + _dz2 * _tt2)) < 0.35:
                        _ovl = True
                        break
                if _ovl:
                    break
            if _ovl:
                break
        if _ovl:
            return None
        for _gx0, _gx1, _gz0, _gz1, _op in _GT_POLYS_S:
            if (_gx1 < _sx0 - 0.15 or _gx0 > _sx1 + 0.15
                    or _gz1 < _sz0 - 0.15 or _gz0 > _sz1 + 0.15):
                continue
            # bbox-overlapping polygon: reject if any synth corner/edge sample is within ~0.22 m of it
            for _vi3 in range(len(_sfp)):
                _pa3, _pb3 = _sfp[_vi3], _sfp[(_vi3 + 1) % len(_sfp)]
                _ns3 = max(1, int(math.ceil(math.hypot(_pb3[0] - _pa3[0], _pb3[1] - _pa3[1]) / 0.7)))
                for _k3 in range(_ns3 + 1):
                    _t3 = _k3 / float(_ns3)
                    _qx3 = _pa3[0] + (_pb3[0] - _pa3[0]) * _t3
                    _qz3 = _pa3[1] + (_pb3[1] - _pa3[1]) * _t3
                    if _point_in_poly(_qx3, _qz3, _op):
                        _ovl = True
                        break
                    for _oi3 in range(len(_op)):
                        _oa3, _ob3 = _op[_oi3], _op[(_oi3 + 1) % len(_op)]
                        _dx3, _dz3 = _ob3[0] - _oa3[0], _ob3[1] - _oa3[1]
                        _l23 = _dx3 * _dx3 + _dz3 * _dz3
                        _tt3 = max(0.0, min(1.0, ((_qx3 - _oa3[0]) * _dx3 + (_qz3 - _oa3[1]) * _dz3) / (_l23 or 1.0)))
                        if math.hypot(_qx3 - (_oa3[0] + _dx3 * _tt3), _qz3 - (_oa3[1] + _dz3 * _tt3)) < 0.22:
                            _ovl = True
                            break
                    if _ovl:
                        break
                if _ovl:
                    break
            if _ovl:
                break
        if _ovl:
            return None
        _skip_fsb_checks = True
    else:
        _skip_fsb_checks = False
    if len(raw_poly) >= 3 and _poly_signed_area(raw_poly) > 0.0 and not _is_fsb_syn:
        raw_poly = list(reversed(raw_poly))  # physical CCW (shoelace<0 in world X,Z) for consistent outward normals
    _is_named_raw = bool(b.get("name") or b.get("shop_name") or b.get("historic") or b.get("religion"))
    _keep_raw_poly = False
    if len(raw_poly) > 4 and 240.0 <= raw_area <= 4200.0 and not _is_fsb_syn:
        if _is_named_raw or raw_area >= 380.0:
            _keep_raw_poly = True
        else:
            # If the oriented OBB tightly matches the irregular polygon (no L-notch/courtyard cutout) and is <380m2,
            # a compact OBB shell saves ~500 verts while keeping exact footprint proportions & zero asphalt hits.
            try:
                _ct_o, _ = kbk.oriented_rect_from_poly(b["polygon_world"])
                _obt_c = _clean_poly(_ct_o, eps=0.2, max_pts=10)
                if len(_obt_c) == 4 and abs(_poly_signed_area(_obt_c)) / max(raw_area, 1.0) <= 1.15:
                    _keep_raw_poly = False
                else:
                    _keep_raw_poly = True
            except Exception:
                _keep_raw_poly = True
    if _keep_raw_poly:
        # Nudge any vertex/edge touching asphalt (incl. 0.40 m roof-overhang clearance) inward toward centroid
        cx_r = sum(p[0] for p in raw_poly) / len(raw_poly)
        cz_r = sum(p[1] for p in raw_poly) / len(raw_poly)
        fp = list(raw_poly)
        for _pass in range(16):
            need = False
            for vi_, (px_, pz_) in enumerate(fp):
                if _covers_asphalt(sc, px_, pz_, pad=0.40):
                    vx_, vz_ = cx_r - px_, cz_r - pz_
                    vl_ = math.hypot(vx_, vz_) or 1.0
                    fp[vi_] = (px_ + vx_ / vl_ * 0.18, pz_ + vz_ / vl_ * 0.18)
                    need = True
            for i_ in range(len(fp)):
                a_, b_ = fp[i_], fp[(i_ + 1) % len(fp)]
                ns_ = max(1, int(math.ceil(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) / 1.0)))
                for k_ in range(1, ns_):
                    tt_ = k_ / float(ns_)
                    mx_, mz_ = a_[0] + (b_[0] - a_[0]) * tt_, a_[1] + (b_[1] - a_[1]) * tt_
                    if _covers_asphalt(sc, mx_, mz_, pad=0.36):
                        need = True
                        for ei_ in (i_, (i_ + 1) % len(fp)):
                            ex_, ez_ = fp[ei_]
                            vx_, vz_ = cx_r - ex_, cz_r - ez_
                            vl_ = math.hypot(vx_, vz_) or 1.0
                            fp[ei_] = (ex_ + vx_ / vl_ * 0.24, ez_ + vz_ / vl_ * 0.24)
                        break
            if not need:
                break
        fp = [(max(bbox[0] + 0.82, min(bbox[1] - 0.82, p[0])), max(bbox[2] + 0.82, min(bbox[3] - 0.82, p[1]))) for p in fp]
    else:
        if _is_fsb_syn:
            pass  # fp already set from the exact raw FSB footprint above
        elif not _skip_fsb_checks:
            try:
                corners, met = kbk.oriented_rect_from_poly(b["polygon_world"])
            except Exception:
                return None
            fp = kbk.shrink_rect_clear_of_asphalt(sc, corners, bbox, margin_m=0.82)
        else:
            fp = None
        if not _skip_fsb_checks and fp is None:
            # Fallback: rescue via raw_poly (e.g. narrow/irregular footprint whose OBB grazed asphalt)
            if len(raw_poly) >= 4 and abs(_poly_signed_area(raw_poly)) >= 12.0:
                cx_r = sum(p[0] for p in raw_poly) / len(raw_poly)
                cz_r = sum(p[1] for p in raw_poly) / len(raw_poly)
                fp = list(raw_poly)
                for _pass in range(20):
                    need = False
                    for vi_, (px_, pz_) in enumerate(fp):
                        if _covers_asphalt(sc, px_, pz_, pad=0.48):
                            vx_, vz_ = cx_r - px_, cz_r - pz_
                            vl_ = math.hypot(vx_, vz_) or 1.0
                            fp[vi_] = (px_ + vx_ / vl_ * 0.18, pz_ + vz_ / vl_ * 0.18)
                            need = True
                    for i_ in range(len(fp)):
                        a_, b_ = fp[i_], fp[(i_ + 1) % len(fp)]
                        ns_ = max(1, int(math.ceil(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) / 1.0)))
                        for k_ in range(1, ns_):
                            tt_ = k_ / float(ns_)
                            mx_, mz_ = a_[0] + (b_[0] - a_[0]) * tt_, a_[1] + (b_[1] - a_[1]) * tt_
                            if _covers_asphalt(sc, mx_, mz_, pad=0.44):
                                need = True
                                for ei_ in (i_, (i_ + 1) % len(fp)):
                                    ex_, ez_ = fp[ei_]
                                    vx_, vz_ = cx_r - ex_, cz_r - ez_
                                    vl_ = math.hypot(vx_, vz_) or 1.0
                                    fp[ei_] = (ex_ + vx_ / vl_ * 0.26, ez_ + vz_ / vl_ * 0.26)
                                break
                    if not need:
                        break
                fp = [(max(bbox[0] + 0.82, min(bbox[1] - 0.82, p[0])), max(bbox[2] + 0.82, min(bbox[3] - 0.82, p[1]))) for p in fp]
            else:
                return None
    area = abs(_poly_signed_area(fp))
    if area < (5.0 if _is_fsb_syn else 12.0):
        return None
    h_total = max(2.9, float(b.get("height_m") or 9.5))
    btype_h = str(b.get("building_type") or "").lower()
    _named_h = bool(b.get("name") or b.get("shop_name") or b.get("historic") or b.get("religion"))
    _is_lowtype = btype_h in ("garage", "garages", "carport", "shed", "hut", "allotment_house", "roof", "outbuilding")
    if not _named_h:
        if _is_lowtype:
            # LoD2/OSM often lacks levels for outbuildings -> fallback gave 10.65 m mini-towers; clamp to real shed/garage heights
            _cap = {"carport": 2.7, "shed": 2.7, "hut": 2.5, "allotment_house": 2.9}.get(btype_h, 3.2)
            h_total = min(h_total, _cap + min(0.7, area * 0.010))
        elif area < 38.0:
            h_total = min(h_total, 4.4)
    b_eff = dict(b)
    b_eff["height_m"] = h_total
    wall, roof, rmat = _pick_style(b_eff, idx, corridor, area)
    if wall == "brick_red_de" and block_id in ("zentrum_s", "zentrum_nw", "east_north_tram4"):
        # unnamed red-clinker facades in the 3 densest blocks use a warm solid brick tone (saves ~80 KB PBR maps -> 480px jq82)
        wall = "ChimneyBrickKSDE"
    du = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
    dv = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
    short_span = min(du, dv)
    is_shed = (area < 34.0) or _is_lowtype
    if roof == "flat":
        roof_h = 0.55
        fl0 = 3.15 if h_total > 15 else 2.92
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_h) / fl0))))
        floor_h = max(2.65, (h_total - 0.65 - roof_h) / floors)
    elif roof == "hip":
        roof_h = min(3.4, max(1.5, short_span * 0.28))
        fl0 = 2.95 if h_total > 8 else 2.8
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_h) / fl0))))
        floor_h = max(2.55, (h_total - 0.65 - roof_h) / floors)
    else:
        roof_h = min(3.6, max(1.6, short_span * 0.30))
        fl0 = 2.95 if h_total > 8 else 2.8
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_h) / fl0))))
        floor_h = max(2.55, (h_total - 0.65 - roof_h) / floors)
    bay_len = _clean_poly(fp, eps=0.2, max_pts=10)
    is_named = _is_named_raw
    # Use mapkit deep-recessed shell ONLY for named buildings, very large buildings (>=420m2), or true irregular
    # multi-vertex footprints (>4 verts). Compact shells save ~500 verts per building for facades, roofs & parked cars.
    use_mapkit_shell = (is_named or (area >= 420.0) or (len(bay_len) > 4)) and not _is_fsb_syn
    # Verify final footprint strictly clear of asphalt (incl. 0.48 m roof-overhang margin for compact shells)
    def _fp_has_asphalt(poly, pad=0.10):
        n_p = len(poly)
        for ii in range(n_p):
            a_p, b_p = poly[ii], poly[(ii + 1) % n_p]
            ns = max(1, int(math.ceil(math.hypot(b_p[0] - a_p[0], b_p[1] - a_p[1]) / 0.5)))
            for kk in range(ns + 1):
                tt = kk / float(ns)
                px_ = a_p[0] + (b_p[0] - a_p[0]) * tt
                pz_ = a_p[1] + (b_p[1] - a_p[1]) * tt
                if sc.is_asphalt(px_, pz_) or _covers_asphalt(sc, px_, pz_, pad=pad):
                    return True
        return False

    def _fp_overhang_asphalt(poly, ov=0.30, pad=0.06):
        """True if any compact-shell roof-overhang corner (outward bisector of adjacent wall normals x ov) touches GM_ASPHALT."""
        n_p = len(poly)
        if n_p < 3:
            return False
        pcx = sum(q[0] for q in poly) / n_p
        pcz = sum(q[1] for q in poly) / n_p
        for i in range(n_p):
            a = poly[i]
            b = poly[(i + 1) % n_p]
            p_prev = poly[(i - 1) % n_p]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            nx1, nz1 = -dz / L, dx / L
            if nx1 * ((a[0] + b[0]) * 0.5 - pcx) + nz1 * ((a[1] + b[1]) * 0.5 - pcz) < 0.0:
                nx1, nz1 = -nx1, -nz1
            dxp, dzp = a[0] - p_prev[0], a[1] - p_prev[1]
            Lp = math.hypot(dxp, dzp) or 1.0
            nx0, nz0 = -dzp / Lp, dxp / Lp
            if nx0 * ((a[0] + p_prev[0]) * 0.5 - pcx) + nz0 * ((a[1] + p_prev[1]) * 0.5 - pcz) < 0.0:
                nx0, nz0 = -nx0, -nz0
            ex = a[0] + (nx1 + nx0) * ov
            ez = a[1] + (nz1 + nz0) * ov
            if sc.is_asphalt(ex, ez) or _covers_asphalt(sc, ex, ez, pad=pad):
                return True
        return False

    def _shrink_to_clear(poly, sc_list, pad=0.40, ov=0.30):
        cx_ = sum(p[0] for p in poly) / len(poly)
        cz_ = sum(p[1] for p in poly) / len(poly)
        for sc_f in sc_list:
            cand_ = [(cx_ + (p[0] - cx_) * sc_f, cz_ + (p[1] - cz_) * sc_f) for p in poly]
            if abs(_poly_signed_area(cand_)) >= 12.0 and not (_fp_has_asphalt(cand_, pad=pad) or _fp_overhang_asphalt(cand_, ov=ov, pad=0.05)):
                return cand_
        return None

    if not _skip_fsb_checks and (_fp_has_asphalt(bay_len, pad=0.40) or _fp_overhang_asphalt(bay_len, ov=0.32, pad=0.06)) and len(bay_len) > 4:
        # Multi-vertex LoD2 polygon (e.g. L-shaped Umspannwerk West) has 1 corner/allowing 0.32 m roof overhang:
        # nudge only offending vertices inward toward centroid until strictly clear (keeps true LoD2 shape).
        cx_ = sum(p[0] for p in bay_len) / len(bay_len)
        cz_ = sum(p[1] for p in bay_len) / len(bay_len)
        fixed = list(bay_len)
        for _pass in range(14):
            if not (_fp_has_asphalt(fixed, pad=0.40) or _fp_overhang_asphalt(fixed, ov=0.32, pad=0.06)):
                break
            for vi in range(len(fixed)):
                px_, pz_ = fixed[vi]
                if _covers_asphalt(sc, px_, pz_, pad=0.40):
                    vx_, vz_ = cx_ - px_, cz_ - pz_
                    vl_ = math.hypot(vx_, vz_) or 1.0
                    fixed[vi] = (px_ + vx_ / vl_ * 0.18, pz_ + vz_ / vl_ * 0.18)
        if not (_fp_has_asphalt(fixed, pad=0.40) or _fp_overhang_asphalt(fixed, ov=0.32, pad=0.06)):
            bay_len = fixed
        else:
            # Rescue by small centroid shrink so near-road footprints still register with 0 dropped faces
            fixed2 = _shrink_to_clear(bay_len, (0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52), pad=0.38, ov=0.30)
            if fixed2 is None:
                return None
            bay_len = fixed2
    try:
        if use_mapkit_shell:
            # Mapkit pitched roofs have 0.32 m eave overhang -> guard & shrink if needed (never drop building)
            if roof != "flat" and _fp_overhang_asphalt(bay_len, ov=0.30, pad=0.05):
                fixed_m = _shrink_to_clear(bay_len, (0.95, 0.90, 0.85, 0.80, 0.74, 0.68, 0.62, 0.56), pad=0.10, ov=0.32)
                if fixed_m is None:
                    # fall back to compact shell path with tight shrink
                    use_mapkit_shell = False
                else:
                    bay_len = fixed_m
        if use_mapkit_shell:
            bh = sc.add_building(
                footprint_xz=bay_len,
                floors=floors, floor_h=round(floor_h, 3), roof=roof,
                roof_mat=rmat, wall_mat=wall, plinth_h=0.65,
                mask=False, collider=True, name=f"{block_id}_b{idx:03d}",
            )
            bh.flush_faces()
        else:
            if not _skip_fsb_checks and (_fp_has_asphalt(bay_len, pad=0.42) or _fp_overhang_asphalt(bay_len, ov=0.30, pad=0.05)):
                fixed = _shrink_to_clear(bay_len, (0.94, 0.88, 0.80, 0.72, 0.64, 0.56, 0.48, 0.40), pad=0.40, ov=0.30)
                if fixed is None:
                    return None
                bay_len = fixed
            bh = _build_compact_shell(
                sc, bay_len, floors, round(floor_h, 3), roof, rmat, wall, 0.65,
                f"{block_id}_b{idx:03d}",
                with_plinth=(not is_shed and (idx % 2 == 0 if block_id != "zentrum_nw" else idx % 4 == 0)),
            )
            if bh is None:
                return None
    except Exception:
        return None
    ne = len(bh.footprint)
    faces = [bh.faces[str(ei)] for ei in range(ne)]
    edge_lens = [(ei, faces[ei]["L"]) for ei in range(ne)]
    edge_lens.sort(key=lambda t: -t[1])
    main = edge_lens[0][0]
    # Prefer the long street-facing facade as main face (so houses along Wahlershauser, Harleshauser, Kirchplatz
    # & residential lanes show their detailed window/shutter/balcony/half-timber frontage to street & camera views).
    best_road_score = 999.0
    for ei in range(ne):
        fr_e = faces[ei]
        if fr_e["L"] < 4.2:
            continue
        mx_e = fr_e["p0"][0] + fr_e["ux"] * fr_e["L"] * 0.5
        mz_e = fr_e["p0"][1] + fr_e["uz"] * fr_e["L"] * 0.5
        d_hit = 999
        for di in range(1, 9):
            if sc.is_asphalt(mx_e + fr_e["nx"] * di, mz_e + fr_e["nz"] * di):
                d_hit = di
                break
        if d_hit < 999:
            sc_r = d_hit - min(fr_e["L"], 16.0) * 0.045
            if sc_r < best_road_score:
                best_road_score = sc_r
                main = ei
    # choose shop face closest to real shop coordinate if available
    shop_face = main
    if shop_label and shop_pos is not None:
        best_d = 1e18
        for ei in range(ne):
            fr = faces[ei]
            mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
            mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
            vx, vz = shop_pos[0] - mx, shop_pos[1] - mz
            dist = math.hypot(vx, vz)
            facing = vx * fr["nx"] + vz * fr["nz"]
            score = dist - facing * 0.6
            if score < best_d:
                best_d, shop_face = score, ei
    frame_mat = "WhiteFrameDE" if idx % 5 != 0 else "DarkMetalFrameDE"
    # Restored mid-size house facade richness (>= 130 m²) so <155 m² houses still get gable windows/soffits/dormers
    rich = (area >= 130.0) or is_named
    btype = str(b.get("building_type") or "").lower()
    residential = btype in ("house", "detached", "semidetached_house", "terrace", "yes", "residential", "apartments")
    # --- Windows: main face detailed; secondary incl. gable ends on compact houses >= 48 m²
    balc_done = False
    dormer_done = False
    shutter_mat = ["ShutterGreenDE", "ShutterBrownDE"][idx % 2] if residential and idx % 4 == 0 else None
    # Determine gable end edges for pitched roofs so gable-end windows are always prioritized
    e0L, e1L = faces[0]["L"], faces[1]["L"]
    gable_end_edges = (set((0, 2)) if e0L < e1L else set((1, 3))) if (roof == "gable" and ne == 4) else set()
    gable_win_count = 0
    for ei in range(ne):
        fr = faces[ei]
        Lf = fr["L"]
        is_main = (ei == main)
        is_gable_end = (ei in gable_end_edges)
        if is_shed:
            if _is_fsb_syn and block_id in ("east_south_tram4", "east_mid_n", "south_sport"):
                continue  # lean blocks: synth sheds get a framed timber door below instead of a window (holds building budget)
            if not is_main and (Lf < 6.5 or idx % 3 != 0):
                continue
        elif not rich:
            if is_gable_end:
                # Restore gable-end windows on compact houses (>= 48 m²; skip smaller sheds in zentrum_nw to hold 448px)
                if Lf < 3.8 or (block_id == "zentrum_nw" and area < 82.0):
                    continue
            elif not is_main:
                # Secondary/rear faces: avoid blank grey gable/side walls on medium houses facing commons & lanes
                if Lf < 5.4 or (idx % 3 != 0 and not (Lf >= 7.5 and area >= 82.0 and block_id != "east_mid_n")):
                    continue
                if block_id == "zentrum_nw" and area < 82.0:
                    continue
        else:
            if Lf < 4.0:
                continue
        margin = min(0.85, Lf * 0.12)
        usable = max(0.70, Lf - 2.0 * margin)
        if is_shed:
            bay_w = 4.9
            nb = max(1, min(2, int(round(usable / bay_w))))
        elif rich:
            if block_id == "zentrum_nw":
                # leaner rich bay cadence lifts zentrum_nw from 448px jq70 -> jq>=78 while holding 117/117 buildings
                bay_w = 5.25 if is_main else 6.6
                nb = max(1, min(3 if is_main else 2, int(round(usable / bay_w))))
            elif block_id in ("east_mid_n", "east_north_tram4", "zentrum_s"):
                # leaner bay cadence keeps these dense blocks at 480px jq>=78 while retaining full facade detail
                bay_w = 4.35 if is_main else 5.8
                nb = max(1, min(4 if is_main else 2, int(round(usable / bay_w))))
            else:
                bay_w = 3.9 if is_main else 5.2
                nb = max(1, min(5 if is_main else 3, int(round(usable / bay_w))))
        elif is_gable_end and not is_main:
            bay_w = 4.8
            nb = max(1, min(2, int(round(usable / bay_w))))
        else:
            bay_w = 4.4 if is_main else 6.4
            nb = max(1, min(4 if is_main else 2, int(round(usable / bay_w))))
            if block_id == "zentrum_nw":
                # Keep zentrum_nw lean (churchyard + 448px + 3 curbside cars): cap non-rich facades to 2/1 bays
                bay_w = 5.6 if is_main else 7.4
                nb = max(1, min(2 if is_main else 1, int(round(usable / bay_w))))
        ww = min(1.40 if is_main else (1.12 if is_gable_end else 1.18), usable / nb * 0.46)
        wh = min(1.50, floor_h - 1.02)
        if wh < 0.66:
            continue
        start_fl = 1 if (shop_label and ei == shop_face) else 0
        # Sheds keep 1st floor only if <= 2 floors; small rear sheds skip top-floor clutter
        fl_end = floors if not is_shed else min(floors, 1 if area < 24 else 2)
        for fl in range(start_fl, fl_end):
            fy = bh.plinth_top_y + fl * floor_h
            wy0 = fy + 0.86
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(fy + 0.30, bh.eave_y - 0.22 - wh)
            for bidx in range(nb):
                uc = margin + usable * (bidx + 0.5) / nb
                if is_main and rich:
                    if bidx == nb // 2 and fl == max(start_fl, floors - 1):
                        st = "main"
                    elif (bidx + fl + idx) % 5 == 0:
                        st = "raffstore"
                    elif nb >= 3 and bidx in (0, nb - 1):
                        st = "simple"
                    else:
                        st = "casement"
                elif (is_main or is_gable_end) and not is_shed:
                    if bidx == nb // 2 and fl == max(start_fl, fl_end - 1) and idx % 2 == 0:
                        st = "main"
                    elif (bidx + fl) % 4 == 0 and is_main:
                        st = "raffstore"
                    else:
                        st = "simple"
                else:
                    st = "simple"
                _emit_window_fast(sc, fr, uc, wy0, ww, wh, frame_mat, st)
                # Subtle German flower boxes under front windows of focal street-facing residential houses
                if (is_main and residential and not is_shed and area >= 90.0 and fl in (0, 1)
                        and (idx in (11, 20, 54, 65, 68) or idx % 9 == 2) and _room(sc) > 4500):
                    fb_m = "wood_bench_de"
                    fb_gr = "ShutterGreenDE"
                    _face_quad(sc, fr, uc - ww * 0.46, uc + ww * 0.46, wy0 - 0.27, wy0 - 0.09, 0.055, fb_m)
                    _face_quad(sc, fr, uc - ww * 0.44, uc + ww * 0.44, wy0 - 0.09, wy0 - 0.02, 0.062, fb_gr if (idx % 2 == 0) else "RedSteelDE")
                    _face_quad(sc, fr, uc - ww * 0.50, uc + ww * 0.50, wy0 - 0.095, wy0 - 0.06, 0.070, fb_gr)
                if is_gable_end and not is_main:
                    gable_win_count += 1
                # Focal residential entrance canopy on ground floor of street-facing houses (headroom blocks only)
                if (is_main and residential and not is_shed and area >= 88.0 and ne == 4 and fl == 0 and bidx == 0
                        and ((idx % 4 == 2 and block_id in ("west_sw", "west_se", "north_edeka_e", "zentrum_sw"))
                             or (idx % 5 == 2 and block_id in ("east_south_tram4", "south_sport")))):
                    _cx_tip = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 1.02
                    _cz_tip = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 1.02
                    if not _covers_asphalt(sc, _cx_tip, _cz_tip, pad=0.35) and not _in_church(_cx_tip, _cz_tip, pad=0.4):
                        _emit_canopy_fast(sc, fr, uc, bh.plinth_top_y + 2.16, w=min(1.75, usable / nb * 0.62), proj=0.85)
                # Optional German folding shutters on residential main face
                if is_main and shutter_mat and 0 < nb <= 4 and not is_shed and fl >= 0 and bidx < 2:
                    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                    sw_ = min(0.42, ww * 0.44)
                    _face_quad(sc, fr, u0 - sw_ - 0.09, u0 - 0.09, wy0, wy0 + wh, 0.035, shutter_mat)
                    _face_quad(sc, fr, u1 + 0.09, u1 + sw_ + 0.09, wy0, wy0 + wh, 0.035, shutter_mat)
        # Balcony stack on 3+ story apartments (max 1 bay, 2-3 levels)
        if (is_main and not balc_done and not is_shed and floors >= 3 and area >= 72.0
                and btype in ("apartments", "residential", "yes") and idx % 5 == 0 and _room(sc) > 6500):
            bay_c = nb // 2
            uc_b = margin + usable * (bay_c + 0.5) / nb
            bw = min(2.35, usable / nb * 0.78)
            added_any = False
            for fl in range(1, min(floors, 4)):
                fy = bh.plinth_top_y + fl * floor_h
                if _emit_balcony_fast(sc, fr, uc_b, fy + 0.06, ww=bw, depth=0.76, railing_h=0.96):
                    added_any = True
            balc_done = added_any
        # Minimal gable-end upper attic window just below apex on pitched gable houses (every 2nd single-bay gable;
        # skip on zentrum_nw where Kirche + churchyard consume more of the GLB budget)
        if (is_gable_end and roof_h >= 1.7 and area >= 54.0 and ne == 4 and gable_win_count <= 2 and idx % 2 == 0 and block_id != "zentrum_nw"):
            y_g = bh.eave_y + roof_h * 0.22
            _emit_window_fast(sc, fr, Lf * 0.5, y_g, min(0.86, Lf * 0.16), min(0.80, roof_h * 0.34), frame_mat, "simple")
        # Subtle Hessian half-timber (Fachwerk) accents on selected street-facing residential gable/upper facades
        if (is_main and not is_shed and residential and roof == "gable" and area >= 90.0 and len(faces) == 4
                and (idx in (11, 20, 54, 65, 68) or idx % 7 == 3) and _room(sc) > 4200):
            tf = "TimberFrameBrownDE"
            y_t0 = bh.plinth_top_y + floor_h * 0.94
            y_t1 = bh.eave_y - 0.06
            _face_quad(sc, fr, 0.12, Lf - 0.12, y_t0, y_t0 + 0.16, 0.030, tf)
            _face_quad(sc, fr, 0.12, Lf - 0.12, y_t1 - 0.16, y_t1, 0.030, tf)
            for ux_t in (0.18, Lf * 0.33, Lf * 0.67, Lf - 0.18):
                if abs(ux_t - Lf * 0.5) > 1.3:
                    _face_quad(sc, fr, ux_t - 0.085, ux_t + 0.085, bh.plinth_top_y + 0.06, bh.eave_y - 0.05, 0.028, tf)
            if roof_h >= 1.7 and Lf >= 6.0:
                _face_quad(sc, fr, Lf * 0.5 - 0.08, Lf * 0.5 + 0.08, bh.eave_y, bh.eave_y + roof_h * 0.72, 0.030, tf)
        # Small carved gable-end window planter boxes for focal houses
        if is_gable_end and not is_main and gable_win_count >= 1 and idx in (11, 20, 54, 65, 68):
            _face_quad(sc, fr, Lf * 0.5 - 0.55, Lf * 0.5 + 0.55, bh.eave_y + roof_h * 0.22 - 0.26,
                       bh.eave_y + roof_h * 0.22 - 0.10, 0.052, "ShutterGreenDE")
    # Crisp dark eave fascia / shadow band + plinth cap on large halls, schools & sports halls for facade relief
    if (btype in ("sports_hall", "school") or "Turnhalle" in str(b.get("name") or "") or "Schul" in str(b.get("name") or "")) and not is_shed:
        for _ei in range(ne):
            _fr_f = faces[_ei]
            if _fr_f["L"] < 3.5:
                continue
            _face_quad(sc, _fr_f, 0.0, _fr_f["L"], bh.eave_y - 0.42, bh.eave_y - 0.08, 0.075, "plinth_dark_de")
            _face_quad(sc, _fr_f, 0.0, _fr_f["L"], bh.plinth_top_y - 0.12, bh.plinth_top_y + 0.22, 0.065, "GraniteDarkDE")
    # Cycle 9: styled garden outbuildings (recovered FSB-only sheds & small unnamed sheds/garages <= 40 m^2):
    # dark timber plinth skirt, crisp eave fascia band, timber corner posts and a proper framed door/window
    # so they read as garden pavilions/storage sheds rather than plain plaster boxes.
    if is_shed and not (shop_label and shop_face is not None):
        # Full trim (all faces + posts + gable window) for hero commons/neighborhood blocks; lean trim (framed
        # door + plinth strip on the main face only) for tight blocks so building budgets never drop buildings.
        _shed_hi = block_id in ("zentrum_s", "zentrum_sw", "zentrum_nw", "east_north_tram4",
                                "west_nw", "west_ne", "west_sw", "west_se", "north_edeka_w", "north_edeka_e")
        for _ei in range(ne):
            _fr_f = faces[_ei]
            _Lf = _fr_f["L"]
            if _Lf < 2.6:
                continue
            if not _shed_hi and _ei != main:
                continue
            _face_quad(sc, _fr_f, 0.0, _Lf, bh.plinth_top_y - 0.18, bh.plinth_top_y + 0.16, 0.045, "GraniteDarkDE")
            if _shed_hi:
                _face_quad(sc, _fr_f, 0.0, _Lf, bh.eave_y - 0.22, bh.eave_y - 0.04, 0.040, "TimberFrameBrownDE")
                _face_quad(sc, _fr_f, 0.06, 0.17, bh.plinth_top_y + 0.16, bh.eave_y - 0.22, 0.032, "TimberFrameBrownDE")
                _face_quad(sc, _fr_f, _Lf - 0.17, _Lf - 0.06, bh.plinth_top_y + 0.16, bh.eave_y - 0.22, 0.032, "TimberFrameBrownDE")
            if _ei == main:
                # framed timber shed door with glass transom on the front face
                _ud0 = _Lf * (0.34 if idx % 2 == 0 else 0.30)
                _ud1 = _ud0 + min(1.42, _Lf * 0.34)
                _dy0 = bh.plinth_top_y + 0.17
                _dy1 = min(bh.eave_y - 0.26, _dy0 + 2.02)
                if _dy1 - _dy0 > 1.25 and _ud1 - _ud0 > 0.80:
                    _face_quad(sc, _fr_f, _ud0 - 0.08, _ud1 + 0.08, _dy0 - 0.04, _dy1 + 0.08, 0.055, "DarkMetalFrameDE")
                    if _shed_hi:
                        _face_quad(sc, _fr_f, _ud0, _ud1, _dy0, _dy0 + (_dy1 - _dy0) * 0.62, 0.068, "ChurchDoorDE")
                        _face_quad(sc, _fr_f, _ud0, _ud1, _dy0 + (_dy1 - _dy0) * 0.62 + 0.06, _dy1, 0.068, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                        _face_quad(sc, _fr_f, (_ud0 + _ud1) * 0.5 - 0.03, (_ud0 + _ud1) * 0.5 + 0.03, _dy0, _dy1, 0.078, "DarkMetalFrameDE")
                    else:
                        _face_quad(sc, _fr_f, _ud0, _ud1, _dy0, _dy1, 0.068, "ChurchDoorDE")
            elif _shed_hi and _ei in gable_end_edges and _Lf >= 3.2:
                # small dark-framed barn window in the gable end
                _gw = min(0.72, _Lf * 0.18)
                _gh = min(0.66, roof_h * 0.28)
                if roof_h >= 1.5:
                    _gy = bh.eave_y + roof_h * 0.20
                    _face_quad(sc, _fr_f, _Lf * 0.5 - _gw * 0.5 - 0.06, _Lf * 0.5 + _gw * 0.5 + 0.06,
                               _gy - 0.06, _gy + _gh + 0.06, 0.052, "DarkMetalFrameDE")
                    _face_quad(sc, _fr_f, _Lf * 0.5 - _gw * 0.5, _Lf * 0.5 + _gw * 0.5,
                               _gy, _gy + _gh, 0.066, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Shopfront on commercial streets
    if shop_label and shop_face is not None and not is_shed:
        _emit_shop_style(sc, faces[shop_face], bh.plinth_top_y, floor_h, bh.eave_y, shop_label, idx, awning=(idx % 3 != 2))
    # Pitched roof detail: varied chimneys + dormers on gable/hip roofs (restore varied coverage ~every 3rd-4th house)
    if roof in ("gable", "hip"):
        cx_b = sum(p[0] for p in fp) / float(len(fp))
        cz_b = sum(p[1] for p in fp) / float(len(fp))
        _lean_roof = block_id in ("zentrum_nw", "zentrum_s", "east_north_tram4")
        if area > 38 and (idx % 4 == 0 if _lean_roof else idx % 3 == 0):
            top_y = bh.eave_y + roof_h * 0.55
            ch_off_x = (0.65 if idx % 6 == 0 else -0.48) if idx % 2 == 0 else (0.0 if idx % 4 == 0 else 0.52)
            ch_off_z = (0.55 if idx % 8 == 0 else -0.42)
            _ch_mats = ("ChimneyBrickKSDE", "plaster_grey_de", "concrete_conc") if block_id in ("zentrum_s", "zentrum_nw", "east_north_tram4") else ("brick_red_de", "plaster_grey_de", "concrete_conc")
            _add_chimney(sc, cx_b + ch_off_x, cz_b + ch_off_z, top_y,
                         _ch_mats[idx % 3],
                         h=(1.05 if idx % 2 == 0 else 1.32), sx=(0.58 if idx % 3 else 0.72), sz=(0.58 if idx % 3 else 0.68))
        _dormer_mod = 5 if block_id in ("zentrum_nw", "zentrum_s") else (3 if block_id == "east_north_tram4" else 2)
        if (not is_shed and area >= 64.0 and not dormer_done and (idx % _dormer_mod == 1)
                and len(sc.mesh.verts) < 39200 and not (shop_label and shop_face == main)):
            fr_m = None
            if roof == "hip":
                fr_m = faces[main]
            else:
                # gable roofs: dormer must sit on an eave (long) side; fall back to any long eave face >= 6.4 m
                eave_sides = (0, 2) if e0L >= e1L else (1, 3)
                for _es in ([main] + list(eave_sides)):
                    if _es in eave_sides and faces[_es]["L"] >= 6.4:
                        fr_m = faces[_es]
                        break
            if fr_m is not None and fr_m["L"] >= 6.4:
                Lm = fr_m["L"]
                uc_d = Lm * (0.34 if idx % 2 == 0 else 0.66)
                dormer_done = bool(_emit_dormer_fast(sc, bh, fr_m, uc_d, ww=min(1.42, Lm * 0.20), hh=1.22))
    return bh


# ---------------------------------------------------------------------------
# Sidewalk scanning & emitting
# ---------------------------------------------------------------------------

def _resample_polyline(pts_xz, step=3.0):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return []
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1.0:
        return []
    n = max(2, int(round(total / step)) + 1)
    out = []
    for k in range(n):
        s_t = total * k / (n - 1)
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                d = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / d))
                x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                # tangent from neighbor samples
                if k == 0:
                    tx, tz = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
                elif k == n - 1:
                    tx, tz = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
                else:
                    s_prev = total * (k - 1) / (n - 1)
                    s_next = total * (k + 1) / (n - 1)
                    px_prev = _interp_along(pts, cum, s_prev)
                    px_next = _interp_along(pts, cum, s_next)
                    tx, tz = px_next[0] - px_prev[0], px_next[1] - px_prev[1]
                tl = math.hypot(tx, tz) or 1.0
                out.append((x, z, tx / tl, tz / tl))
                break
    return out


def _interp_along(pts, cum, s):
    for i in range(len(pts) - 1):
        if cum[i] <= s <= cum[i + 1] or i == len(pts) - 2:
            d = max(1e-6, cum[i + 1] - cum[i])
            t = max(0.0, min(1.0, (s - cum[i]) / d))
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
    return pts[-1]


def _scan_edge_run(sc: MapScene, poly_xz, side, width=1.22, step=2.0):
    """Slope-adaptive curb & sidewalk run scanner (handles up to 13% grade on Zentgrafenstr./Graustr./Riedelstr.)."""
    samples = _resample_polyline(poly_xz, step=step)
    if len(samples) < 4:
        return []
    st_arr = []
    for (x, z, tx, tz) in samples:
        nx, nz = -tz, tx
        nx *= side; nz *= side
        if not sc.is_asphalt(x, z):
            st_arr.append(None)
            continue
        # Exact asphalt edge along outward normal (0.1m increments, requires 0.35m continuous non-asphalt gap)
        d_edge = None
        d = 0.40
        while d <= 7.8:
            if not sc.is_asphalt(x + nx * d, z + nz * d):
                if all(not sc.is_asphalt(x + nx * (d + g), z + nz * (d + g)) for g in (0.1, 0.2, 0.3)):
                    d_edge = d - 0.05
                    break
            d += 0.10
        if d_edge is None or d_edge < 0.62 or d_edge > 6.4:
            st_arr.append(None)
            continue
        off = d_edge + 0.05
        # Adaptive width: full sidewalk -> narrow sidewalk -> curb-only -> slim curb-only
        chosen = None
        for (sw_w, curb_w) in ((min(width, 1.12), min(width, 1.12)), (0.78, 0.78), (0.46, 0.46), (0.0, 0.30)):
            ok = True
            ws = [0.0, 0.04, 0.12, 0.18 + curb_w]
            if sw_w > 0.5:
                ws += [0.18 + curb_w * 0.55, 0.18 + curb_w + 0.15, 0.18 + curb_w + sw_w]
            for w in ws:
                xq = x + nx * (off + w)
                zq = z + nz * (off + w)
                if sc.is_asphalt(xq, zq) or _in_bld_exact(xq, zq, pad=0.06 if sw_w > 0.0 else 0.04) or _in_church(xq, zq, pad=0.20):
                    ok = False
                    break
            if ok:
                chosen = (sw_w, curb_w)
                break
        if chosen is None:
            st_arr.append(None)
            continue
        sw_w, curb_w = chosen
        xr = x + nx * (d_edge - 0.08)
        zr = z + nz * (d_edge - 0.08)
        y_bed = sc.road_y(xr, zr) if sc.is_asphalt(xr, zr) else sc.ground_y(xr, zr)
        gvals = [sc.ground_y(x + nx * (off + w), z + nz * (off + w)) for w in (0.08, 0.18 + curb_w * 0.55)]
        # subtle height above bed & ground; tighter curb lift 0.115 keeps road_hits=0 & curb_wavy=0
        y_top = max(y_bed + 0.115, max(gvals) + 0.030)
        xc, zc = x + nx * off, z + nz * off
        x2, z2 = x + nx * (off + 0.18), z + nz * (off + 0.18)
        x3, z3 = x + nx * (off + 0.18 + curb_w), z + nz * (off + 0.18 + curb_w)
        x4, z4 = x + nx * (off + 0.18 + curb_w + sw_w), z + nz * (off + 0.18 + curb_w + sw_w)
        st_arr.append({"x": xc, "z": zc, "nx": nx, "nz": nz, "yb": y_bed, "yt": y_top,
                       "sw": sw_w, "cw": curb_w, "x2": x2, "z2": z2, "x3": x3, "z3": z3, "x4": x4, "z4": z4})
    runs = []
    cur = []
    for p in st_arr:
        if p is None:
            if len(cur) >= 4:
                runs.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) >= 4:
        runs.append(cur)
    out_runs = []
    for run in runs:
        L_tot = sum(math.hypot(run[i + 1]["x"] - run[i]["x"], run[i + 1]["z"] - run[i]["z"]) for i in range(len(run) - 1))
        if L_tot < 16.0:
            continue
        sm = [p["yt"] for p in run]
        # 2-pass light smoothing keeps tight stationing on steep grades without rounding peaks away
        for _ in range(2):
            for i in range(1, len(sm) - 1):
                sm[i] = 0.25 * sm[i - 1] + 0.5 * sm[i] + 0.25 * sm[i + 1]
        bad = False
        for i in range(len(run)):
            # ensure sidewalk outer edge never hides below terrain (prevents levitation/step)
            gy_out = sc.ground_y(run[i]["x3"] if run[i]["sw"] <= 0.5 else run[i]["x4"],
                                 run[i]["z3"] if run[i]["sw"] <= 0.5 else run[i]["z4"])
            if sm[i] < gy_out + 0.010:
                sm[i] = gy_out + 0.018
            # smooth clamp against road bed too (curb step <= 0.14m)
            if sm[i] < run[i]["yb"] + 0.095:
                sm[i] = run[i]["yb"] + 0.105
        for i in range(len(run) - 1):
            d = math.hypot(run[i + 1]["x"] - run[i]["x"], run[i + 1]["z"] - run[i]["z"]) or step
            if abs(sm[i + 1] - sm[i]) / d > 0.135:
                bad = True
                break
        if bad:
            continue
        for i, p in enumerate(run):
            p["yts"] = sm[i]
        out_runs.append(run)
    return out_runs


def _add_shared_quad(sc: MapScene, wpts, idxs, mat, want_normal=None, force_up=False, uv_scale=1.0, uvs_world=None):
    """Emit a quad using pre-created shared vertex indices, orienting winding & continuous UVs from world points."""
    loc = [sc.to_local(*p) for p in wpts]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    flip = False
    if want_normal is not None:
        lw = (want_normal[0], -want_normal[2], want_normal[1])
        if n[0] * lw[0] + n[1] * lw[1] + n[2] * lw[2] < 0.0:
            flip = True
    elif force_up and n[1] < 0.0:
        flip = True
    if uvs_world is not None:
        uvs = list(uvs_world)
    else:
        u = math.sqrt((wpts[1][0] - wpts[0][0]) ** 2 + (wpts[1][1] - wpts[0][1]) ** 2 + (wpts[1][2] - wpts[0][2]) ** 2) * uv_scale
        v = math.sqrt((wpts[3][0] - wpts[0][0]) ** 2 + (wpts[3][1] - wpts[0][1]) ** 2 + (wpts[3][2] - wpts[0][2]) ** 2) * uv_scale
        uvs = [(0.0, 0.0), (u, 0.0), (u, v), (0.0, v)]
    if flip:
        idxs = list(reversed(idxs))
        uvs = list(reversed(uvs))
    sc.mesh.add_face(idxs, mat, uvs=uvs)


def _emit_sidewalk_strip(sc: MapScene, run):
    """Shared-vertex contiguous sidewalk/curb emitter (2.5 verts/m vs 8 verts/m naive; same geometry & FSB checks)."""
    if len(run) < 2:
        return
    valid = []
    for i in range(len(run) - 1):
        a, b = run[i], run[i + 1]
        mids = [((a[k] + b[k]) * 0.5) for k in ("x", "z")] + [((a[k] + b[k]) * 0.5) for k in ("x2", "z2")] + [((a[k] + b[k]) * 0.5) for k in ("x3", "z3")] + [((a[k] + b[k]) * 0.5) for k in ("x4", "z4")]
        pts_chk = [(a["x"], a["z"]), (b["x"], b["z"]), (a["x2"], a["z2"]), (b["x2"], b["z2"]),
                   (a["x3"], a["z3"]), (b["x3"], b["z3"]), (a["x4"], a["z4"]), (b["x4"], b["z4"]),
                   (mids[0], mids[1]), (mids[2], mids[3]), (mids[4], mids[5]), (mids[6], mids[7])]
        if any(sc.is_asphalt(px, pz) for px, pz in pts_chk):
            continue
        valid.append(i)
    if not valid:
        return
    # split into contiguous segment groups
    groups = []
    cur = [valid[0]]
    for i in valid[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            groups.append(cur)
            cur = [i]
    groups.append(cur)
    for seg_idxs in groups:
        i0, i1 = seg_idxs[0], seg_idxs[-1] + 1
        sa_len = [0.0]
        for j in range(i0, i1):
            sa_len.append(sa_len[-1] + math.hypot(run[j + 1]["x"] - run[j]["x"], run[j + 1]["z"] - run[j]["z"]))
        st_v = []
        for j in range(i0, i1 + 1):
            p = run[j]
            ya = p["yts"]
            sw_has = p["sw"] > 0.5
            if sw_has:
                x_out, z_out = p["x4"], p["z4"]
                sk_drop = 0.16
                sw_top_dy = 0.008
            else:
                x_out, z_out = p["x3"], p["z3"]
                sk_drop = 0.22
                sw_top_dy = 0.004
            def addv(wx, wy, wz):
                lx, ly, lz = sc.to_local(wx, wy, wz)
                return sc.mesh.add_vert(lx, ly, lz)
            v_bot = addv(p["x"], p["yb"] - 0.20, p["z"])
            v_c0 = addv(p["x"], ya, p["z"])
            v_c1 = addv(p["x2"], ya + 0.002, p["z2"])
            v_out = addv(x_out, ya + sw_top_dy, z_out)
            st_v.append((p, ya, sw_has, x_out, z_out, sw_top_dy, v_bot, v_c0, v_c1, v_out, v_out))
        for k in range(len(st_v) - 1):
            a, b = st_v[k], st_v[k + 1]
            pa, ya, sw_has, axo, azo, ady, abot, ac0, ac1, aout, ask = a
            pb, yb_, sw_has_b, bxo, bzo, bdy, bbot, bc0, bc1, bout, bsk = b
            nxa, nza = pa["nx"], pa["nz"]
            nxb, nzb = pb["nx"], pb["nz"]
            ds = math.hypot(pb["x"] - pa["x"], pb["z"] - pa["z"])
            u0_s, u1_s = sa_len[k], sa_len[k + 1]
            w_top_a = (math.hypot(axo - pa["x2"], azo - pa["z2"])) * 0.9
            w_top_b = (math.hypot(bxo - pb["x2"], bzo - pb["z2"])) * 0.9
            # 1) curb riser (vertical facing road, buried 0.20m) — continuous UVs along strip
            _add_shared_quad(sc,
                             [(pa["x"], ya - 0.18, pa["z"]), (pb["x"], yb_ - 0.18, pb["z"]),
                              (pb["x"], yb_, pb["z"]), (pa["x"], ya, pa["z"])],
                             [abot, bbot, bc0, ac0], "BordsteinGranitDE",
                             want_normal=(-nxa, 0.0, -nza), uv_scale=1.0,
                             uvs_world=[(u0_s, 0.0), (u1_s, 0.0), (u1_s, 0.20), (u0_s, 0.20)])
            # 2) curb top 18 cm granite_de — continuous UVs
            _add_shared_quad(sc,
                             [(pa["x"], ya, pa["z"]), (pb["x"], yb_, pb["z"]),
                              (pb["x2"], yb_ + 0.002, pb["z2"]), (pa["x2"], ya + 0.002, pa["z2"])],
                             [ac0, bc0, bc1, ac1], "granite_de", force_up=True, uv_scale=1.0,
                             uvs_world=[(u0_s, 0.0), (u1_s, 0.0), (u1_s, 0.18), (u0_s, 0.18)])
            # 3) sidewalk / curb ribbon top concrete_block_de — continuous UVs (outer skirt omitted: flush against terrain)
            _add_shared_quad(sc,
                             [(pa["x2"], ya + 0.002, pa["z2"]), (pb["x2"], yb_ + 0.002, pb["z2"]),
                              (bxo, yb_ + bdy, bzo), (axo, ya + ady, azo)],
                             [ac1, bc1, bout, aout], "concrete_block_de", force_up=True, uv_scale=1.0,
                             uvs_world=[(u0_s, 0.0), (u1_s, 0.0), (u1_s, w_top_b), (u0_s, w_top_a)])


# ---------------------------------------------------------------------------
# Tree planning & validation
# ---------------------------------------------------------------------------

_ALL_TREE_POS: list[tuple[float, float]] = []


def _add_planned_trees(sc: MapScene, cands, max_trees=70):
    sc.tree_instances = []
    added = 0
    for cnd in cands:
        if added >= max_trees:
            break
        if len(cnd) >= 5:
            x, z, sp, scl, yaw = cnd
        else:
            x, z = cnd[0], cnd[1]
            sp, scl, yaw = "linden", 1.0, (int(x * 3 + z) % 360)
        if _covers_asphalt(sc, x, z, pad=1.0):
            continue
        if _in_bld(x, z, pad=1.0) or _in_church(x, z, pad=2.2):
            continue
        if any(math.hypot(x - ox, z - oz) < 7.0 for ox, oz in _ALL_TREE_POS):
            continue
        try:
            props.add_tree(sc, (x, z), species=str(sp), scale=float(scl), yaw_deg=float(yaw), y_offset=-0.06)
            _ALL_TREE_POS.append((x, z))
            added += 1
        except Exception:
            continue
    return added


def _generate_block_trees(sc: MapScene, sb, seed, extra_cands=None):
    """Free native tree candidates: street alignments + deterministic garden/park fill."""
    x0, x1, z0, z1 = sb["box"]
    cands = list(extra_cands or [])
    # Street tree rows along OSM named streets inside this block
    try:
        with open(os.path.join(SDIR, "refs", "osm_ground_truth.json"), "r", encoding="utf-8") as f:
            import json as _json
            osm = _json.load(f)
        for s in osm.get("streets", []):
            if not s.get("geometry_world") or s.get("highway") not in ("residential", "tertiary", "secondary", "living_street"):
                continue
            samples = _resample_polyline(s["geometry_world"], step=14.0)
            for j, (x, z, tx, tz) in enumerate(samples):
                if not (x0 + 2.0 < x < x1 - 2.0 and z0 + 2.0 < z < z1 - 2.0):
                    continue
                for sgn in (1.0, -1.0):
                    nx, nz = -tz * sgn, tx * sgn
                    for off in (4.2, 5.4, 6.4):
                        px, pz = x + nx * off, z + nz * off
                        if not _covers_asphalt(sc, px, pz, pad=1.2) and not _in_bld(px, pz, pad=1.2):
                            sp = ["linden", "linden", "oak", "linden", "birch"][(j + int(abs(px))) % 5]
                            cands.append((px, pz, sp, 0.96 + 0.05 * ((j * 3) % 4), (j * 67 + 15) % 360))
                            break
    except Exception:
        pass
    # Deterministic clear-space fill (gardens, hillsides, parks)
    rng = random.Random(seed)
    step = 24.0
    gx = x0 + 6.0
    while gx < x1 - 4.0:
        gz = z0 + 6.0
        while gz < z1 - 4.0:
            px = gx + rng.uniform(-7.0, 7.0)
            pz = gz + rng.uniform(-7.0, 7.0)
            if (x0 + 2.0 < px < x1 - 2.0 and z0 + 2.0 < pz < z1 - 2.0
                    and not _covers_asphalt(sc, px, pz, pad=1.4)
                    and not _in_bld(px, pz, pad=1.6)
                    and not _in_church(px, pz, pad=3.0)
                    and rng.random() < 0.55):
                sp = ["linden", "linden", "oak", "linden", "birch", "oak"][rng.randrange(6)]
                cands.append((px, pz, sp, round(rng.uniform(0.88, 1.16), 2), round(rng.uniform(0, 360), 1)))
            gz += step
        gx += step
    return cands


# ---------------------------------------------------------------------------
# Sub-block details
# ---------------------------------------------------------------------------

def _room(sc: MapScene) -> int:
    return getattr(sc, "_vert_cap", VM) - len(sc.mesh.verts)


def _add_safe_hedge(sc: MapScene, pts_xz, height=1.05, width=0.75, seed=1):
    """Asphalt-guarded organic MASK privet hedge: samples along & beside every segment so no leaf/core vertex hits GM_ASPHALT."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    pad = max(0.55, width * 0.72)

    def seg_clear(a, b):
        ax, az = a
        bx, bz = b
        L = math.hypot(bx - ax, bz - az)
        nx, nz = -(bz - az) / (L or 1.0), (bx - ax) / (L or 1.0)
        ns = max(2, int(math.ceil(L / 0.45)))
        for k in range(ns + 1):
            t = k / float(ns)
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            # check centerline + both lateral edges of hedge core/cards + end caps
            offs = [(0.0, 0.0), (nx * 0.42, nz * 0.42), (-nx * 0.42, -nz * 0.42)]
            if k == 0:
                offs += [(-(bx - ax) / (L or 1.0) * 0.45, -(bz - az) / (L or 1.0) * 0.45)]
            if k == ns:
                offs += [((bx - ax) / (L or 1.0) * 0.45, (bz - az) / (L or 1.0) * 0.45)]
            for ox, oz in offs:
                qx, qz = px + ox, pz + oz
                if _covers_asphalt(sc, qx, qz, pad=pad * 0.55) or _in_bld(qx, qz, pad=0.22) or _in_church(qx, qz, pad=0.35):
                    return False
        return True

    # Split into maximal contiguous clear runs
    runs = []
    cur = []
    for p in pts:
        if _covers_asphalt(sc, p[0], p[1], pad=pad) or _in_bld(p[0], p[1], pad=0.25) or _in_church(p[0], p[1], pad=0.4):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        if cur and not seg_clear(cur[-1], p):
            if len(cur) >= 2:
                runs.append(cur)
            cur = [p]
            continue
        cur.append(p)
    if len(cur) >= 2:
        runs.append(cur)
    for run_pts in runs:
        # trim either end if tight to asphalt/building
        while len(run_pts) >= 2 and not seg_clear(run_pts[0], run_pts[1]):
            run_pts = run_pts[1:]
        while len(run_pts) >= 2 and not seg_clear(run_pts[-2], run_pts[-1]):
            run_pts = run_pts[:-1]
        if len(run_pts) >= 2 and all(seg_clear(run_pts[i], run_pts[i + 1]) for i in range(len(run_pts) - 1)):
            L = sum(math.hypot(run_pts[i + 1][0] - run_pts[i][0], run_pts[i + 1][1] - run_pts[i][1]) for i in range(len(run_pts) - 1))
            if L >= 3.6:
                try:
                    sc.add_hedge(run_pts, height=height, width=width, seed=seed)
                except Exception:
                    pass


def _add_compact_hedge(sc: MapScene, pts_xz, height=0.95, width=0.68, seed=1):
    """Lean asphalt-guarded organic MASK privet hedge for open-lawn commons (8-card cluster every ~0.92m; ~25 verts/m vs 65)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    pad = max(0.55, width * 0.72)

    def seg_clear(a, b):
        ax, az = a
        bx, bz = b
        L = math.hypot(bx - ax, bz - az)
        nx, nz = -(bz - az) / (L or 1.0), (bx - ax) / (L or 1.0)
        ns = max(2, int(math.ceil(L / 0.45)))
        for k in range(ns + 1):
            t = k / float(ns)
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            for ox, oz in ((0.0, 0.0), (nx * 0.42, nz * 0.42), (-nx * 0.42, -nz * 0.42)):
                qx, qz = px + ox, pz + oz
                if _covers_asphalt(sc, qx, qz, pad=pad * 0.55) or _in_bld(qx, qz, pad=0.22) or _in_church(qx, qz, pad=0.35):
                    return False
        return True

    runs = []
    cur = []
    for p in pts:
        if _covers_asphalt(sc, p[0], p[1], pad=pad) or _in_bld(p[0], p[1], pad=0.25) or _in_church(p[0], p[1], pad=0.4):
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        if cur and not seg_clear(cur[-1], p):
            if len(cur) >= 2:
                runs.append(cur)
            cur = [p]
            continue
        cur.append(p)
    if len(cur) >= 2:
        runs.append(cur)
    rng = random.Random(int(seed) * 131 + 7)
    for run_pts in runs:
        if not all(seg_clear(run_pts[i], run_pts[i + 1]) for i in range(len(run_pts) - 1)):
            continue
        # resample every ~0.9m so leaf clusters overlap organically
        samp = [run_pts[0]]
        for i in range(len(run_pts) - 1):
            ax, az = run_pts[i]
            bx, bz = run_pts[i + 1]
            L = math.hypot(bx - ax, bz - az)
            n = max(1, int(math.ceil(L / 0.9)))
            for k in range(1, n + 1):
                samp.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
        if len(samp) < 2:
            continue
        # dark organic core ribbon (3 quads per span: left side, right side, top)
        core_w = width * 0.50
        prev = None
        for i, (wx, wz) in enumerate(samp):
            i0 = max(0, i - 1); i1 = min(len(samp) - 1, i + 1)
            dx, dz = samp[i1][0] - samp[i0][0], samp[i1][1] - samp[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / tl, dx / tl
            gy = sc.ground_y(wx, wz)
            hl = 0.5 * core_w
            yb = gy - 0.14; yt = gy + height * 0.72
            cur = {
                "l0": (wx + nx * hl, yb, wz + nz * hl), "l1": (wx + nx * hl * 0.78, yt, wz + nz * hl * 0.78),
                "r0": (wx - nx * hl, yb, wz - nz * hl), "r1": (wx - nx * hl * 0.78, yt, wz - nz * hl * 0.78),
                "nx": nx, "nz": nz, "gy": gy,
            }
            if prev is not None:
                _quad_world(sc, [prev["l0"], cur["l0"], cur["l1"], prev["l1"]], "BotanicalLeafDarkDE", want_normal=(nx, 0.2, nz), uv_scale=0.6)
                _quad_world(sc, [prev["r0"], cur["r0"], cur["r1"], prev["r1"]], "BotanicalLeafDarkDE", want_normal=(-nx, 0.2, -nz), uv_scale=0.6)
                _quad_world(sc, [prev["l1"], cur["l1"], cur["r1"], prev["r1"]], "BotanicalLeafDarkDE", force_up=True, uv_scale=0.6)
            prev = cur
        # exterior leaf card clusters every sample (8 cards: 2 per side + 2 top + 2 end)
        n_s = len(samp)
        for i, (wx, wz) in enumerate(samp):
            i0 = max(0, i - 1); i1 = min(n_s - 1, i + 1)
            dx, dz = samp[i1][0] - samp[i0][0], samp[i1][1] - samp[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            ux, uz = dx / tl, dz / tl
            nx, nz = -uz, ux
            gy = sc.ground_y(wx, wz)
            for side in (-1.0, 1.0):
                for tier in (0.36, 0.80):
                    lat = side * (0.5 * width + rng.uniform(-0.05, 0.07))
                    px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
                    pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
                    py = gy + height * tier + rng.uniform(-0.05, 0.05)
                    yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.5, 0.5)
                    tilt_c = rng.uniform(-0.34, 0.34)
                    _emit_hedge_card(sc, px, py, pz, yaw_c, tilt_c, 0.58, (i + int(abs(px) * 7)) % 3 != 0)
            for kt, frac in enumerate((-0.26, 0.26)):
                lat = frac * width
                px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
                pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
                py = gy + height - 0.15 * (frac * 2.0) ** 2 + rng.uniform(-0.04, 0.05)
                _emit_hedge_card(sc, px, py, pz, rng.uniform(0, math.tau), math.pi * 0.5 + rng.uniform(-0.5, 0.5), 0.58, True)


def _emit_hedge_card(sc: MapScene, px, py, pz, yaw_rad, tilt_rad, size, mask_mat=True):
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
    u_vec = (cy * ct, sy * ct, st)
    v_vec = (-sy, sy * 0.0 + 0.92, 0.92)
    c_loc = sc.to_local(px, py, pz)
    mat_c = "BotanicalLeafMaskDE" if mask_mat else "BotanicalLeafDarkDE"
    sc.add_foliage_card(c_loc, u_vec, v_vec, size * 0.55, size * 0.52, mat_name=mat_c)


def _details_west_north(sc, sb, tree_cands):
    # Riedwiesen stop platforms are in west_ne box [2570,2720, -8250,-7675]
    _add_safe_street_lamps(sc, [(2550.0, -8080.0), (2650.0, -8090.0), (2685.0, -8000.0)], spacing=52.0, height=7.8)
    if _room(sc) > 500:
        _add_stvo(sc, 2578.0, -8012.0, 110.0, code="Z274-30")
    # Urban street life: 3 parked cars + bike stand + KVG bollards
    _place_parked_cars(sc, [
        (2457.0, -7929.8, 0.0, "sedan", (178, 184, 190)),
        (2498.0, -8053.5, 0.0, "wagon", (52, 62, 78)),
        (2446.0, -7935.0, 90.0, "van", (222, 224, 226)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2462.0, -7936.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=20.0, hoops=2)
    for (bx, bz) in [(2555.0, -8058.0), (2550.0, -7912.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (2440.0, -8180.0, "linden", 1.08, 20.0),
        (2495.0, -8060.0, "oak", 1.12, 95.0),
        (2535.0, -7910.0, "linden", 1.04, 170.0),
        (2460.0, -7960.0, "linden", 1.06, 245.0),
    ])


def _details_west_ne(sc, sb, tree_cands):
    # Riedwiesen stop platforms (trimmed east end strictly clear of asphalt)
    plat_1 = [(2595.5, -7963.5), (2627.8, -7955.85), (2628.0, -7957.35), (2596.0, -7965.8), (2595.8, -7965.2)]
    plat_2 = [(2597.0, -7957.4), (2626.0, -7950.5), (2626.1, -7952.0), (2597.1, -7958.9)]
    pinfo1 = _add_tram_platform(sc, plat_1, "riedwiesen_p1")
    pinfo2 = _add_tram_platform(sc, plat_2, "riedwiesen_p2")
    if pinfo1 is not None and _room(sc) > 1200:
        ty = pinfo1["top_y"](2610.0, -7960.5)
        _add_platform_shelter(sc, 2606.0, -7961.4, ty, yaw_deg=20.0)
        _add_departure_display(sc, 2618.0, -7958.6, pinfo1["top_y"](2618.0, -7958.6) - 0.02, yaw_deg=105.0)
        if _room(sc) > 350:
            _add_timetable_totem(sc, 2601.5, -7961.0, pinfo1["top_y"](2601.5, -7961.0) - 0.02, yaw_deg=20.0)
            _add_platform_waste_bin(sc, 2613.2, -7960.4, pinfo1["top_y"](2613.2, -7960.4) - 0.02, yaw_deg=20.0)
        for (bx_p, bz_p) in [(2597.0, -7963.2), (2625.8, -7956.8)]:
            if _room(sc) > 60 and not _covers_asphalt(sc, bx_p, bz_p, pad=0.25):
                _add_fast_bollard(sc, bx_p, bz_p, base_y=pinfo1["top_y"](bx_p, bz_p) - 0.02, height=0.88)
    if pinfo2 is not None and _room(sc) > 1200:
        ty2 = pinfo2["top_y"](2608.0, -7955.2)
        _add_fast_bench(sc, 2604.0, -7954.6, yaw_deg=25.0, base_y=ty2 - 0.02, length=1.8)
        _add_fast_bench(sc, 2616.0, -7953.1, yaw_deg=25.0, base_y=ty2 - 0.02, length=1.8)
    if _room(sc) > 1200:
        spot = _clear_spot(sc, 2613.0, -7949.0, pad=0.8, r_try=3.0)
        if spot:
            try:
                furniture_de.add_nvv_stop_pylon(sc, spot, yaw=math.radians(35.0), base_y=sc.ground_y(*spot) - 0.02)
            except Exception:
                pass
    _add_safe_crosswalk(sc, (2612.0, -7952.0), (2626.0, -7957.5), width=3.0)
    if _room(sc) > 900:
        _add_stvo(sc, 2624.0, -7960.5, 200.0, code="Z205")
    # hedge along stream verge
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(2590.0, -7966.5), (2600.0, -7964.0), (2610.0, -7961.5)], height=1.05, width=0.75, seed=401)
        except Exception:
            pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(2632.0, -7952.5), (2640.0, -7950.5)], height=1.0, width=0.7, seed=402)
        except Exception:
            pass
    _add_safe_street_lamps(sc, [(2580.0, -7965.0), (2610.0, -7955.0), (2650.0, -7945.0)], spacing=42.0, height=7.8)
    # Riedwiesen curbside parking + KVG bollards & bike rack
    _place_parked_cars(sc, [
        (2605.0, -7945.9, 165.0, "wagon", (148, 42, 38)),
        (2677.2, -8015.8, 0.0, "sedan", (32, 38, 46)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2618.0, -7946.5, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=25.0, hoops=2)
    for (bx, bz) in [(2612.0, -7951.5), (2602.0, -7957.0), (2630.0, -7970.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (2596.0, -7952.0, "linden", 1.10, 20.0),
        (2632.0, -7956.0, "linden", 1.04, 95.0),
        (2588.0, -7970.0, "oak", 1.12, 170.0),
        (2642.0, -7944.0, "linden", 1.02, 245.0),
    ])


def _details_west_sw(sc, sb, tree_cands):
    _add_safe_street_lamps(sc, [(2450.0, -7420.0), (2540.0, -7380.0), (2500.0, -7330.0)], spacing=52.0, height=7.8)
    _add_safe_street_lamps(sc, [(2460.0, -7240.0), (2540.0, -7180.0), (2500.0, -7150.0)], spacing=48.0, height=7.8)
    _add_safe_crosswalk(sc, (2505.0, -7650.0), (2515.0, -7635.0), width=2.8)
    if _room(sc) > 500:
        _add_stvo(sc, 2540.0, -7612.0, 130.0, code="Z274-30")
    for (bx, bz, byaw) in [(2500.0, -7660.0, 40.0), (2555.0, -7450.0, 130.0), (2470.0, -7205.0, 220.0)]:
        if _room(sc) > 400:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=3.0)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(2488.0, -7746.0), (2504.0, -7740.0), (2518.0, -7734.0)], height=1.05, width=0.78, seed=404)
        except Exception:
            pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(2548.0, -7215.0), (2564.0, -7209.0)], height=1.0, width=0.75, seed=405)
        except Exception:
            pass
    if _room(sc) > 700:
        for (px, pz, pyaw) in [(2520.0, -7485.0, 15.0), (2455.0, -7290.0, 205.0)]:
            sp = _clear_spot(sc, px, pz, pad=1.0, r_try=3.0)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    _place_parked_cars(sc, [
        (2528.1, -7599.4, 0.0, "sedan", (176, 180, 186)),
        (2514.0, -7650.0, 90.0, "wagon", (52, 62, 78)),
        (2501.9, -7644.9, 120.0, "sedan", (148, 42, 38)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2545.0, -7618.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=15.0, hoops=2)
    for (bx, bz) in [(2522.0, -7604.0), (2515.0, -7664.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])


def _details_west_se(sc, sb, tree_cands):
    _add_safe_street_lamps(sc, [(2600.0, -7620.0), (2650.0, -7560.0), (2680.0, -7490.0)], spacing=48.0, height=7.8)
    _add_safe_street_lamps(sc, [(2610.0, -7330.0), (2660.0, -7250.0), (2690.0, -7170.0)], spacing=48.0, height=7.8)
    _add_safe_crosswalk(sc, (2635.0, -7644.0), (2625.0, -7626.0), width=2.8)
    for (bx, bz, byaw) in [(2620.0, -7330.0, 10.0), (2650.0, -7520.0, 190.0)]:
        if _room(sc) > 400:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=3.0)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(2618.0, -7410.0), (2634.0, -7405.0)], height=1.02, width=0.75, seed=406)
        except Exception:
            pass
    _place_parked_cars(sc, [
        (2634.0, -7641.5, 0.0, "sedan", (184, 188, 192)),
        (2663.4, -7554.1, 0.0, "wagon", (42, 54, 72)),
        (2622.0, -7645.0, 0.0, "van", (214, 216, 218)),
    ])
    for (bx, bz) in [(2628.0, -7638.0), (2640.0, -7558.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])


def _find_parking_spot(sc: MapScene, cx, cz, radius):
    """Find a flat, clear roadside parking spot near (cx,cz) for a ~4.6x1.8 m car (with Hessian street grade tolerance)."""
    for r in range(0, int(radius) + 1, 6):
        for ang in range(0, 360, 30):
            px = cx + math.cos(math.radians(ang)) * r
            pz = cz + math.sin(math.radians(ang)) * r
            for yaw in range(0, 180, 15):
                rad = math.radians(yaw)
                fx, fz = math.cos(rad), -math.sin(rad)
                lxv, lzv = -math.sin(rad), -math.cos(rad)
                pts = [(px + fx * sx * 2.35 + lxv * sy * 0.95, pz + fz * sx * 2.35 + lzv * sy * 0.95)
                       for sx in (-1, 0, 1) for sy in (-1, 0, 1)]
                if any(_covers_asphalt(sc, qx, qz, pad=0.16) or _in_bld(qx, qz, pad=0.35) or _in_church(qx, qz, pad=0.7)
                       for qx, qz in pts):
                    continue
                has_road = any(sc.fsb.has_asphalt(px + lxv * d * sgn, pz + lzv * d * sgn)
                               for d in (1.6, 2.2, 2.8, 3.4, 4.0) for sgn in (-1.0, 1.0))
                if not has_road:
                    continue
                dy_long = abs(sc.ground_y(px + fx * 1.35, pz + fz * 1.35) - sc.ground_y(px - fx * 1.35, pz - fz * 1.35))
                dy_cross = abs(sc.ground_y(px + lxv * 0.9, pz + lzv * 0.9) - sc.ground_y(px - lxv * 0.9, pz - lzv * 0.9))
                if dy_long > 0.20 or dy_cross > 0.09:
                    continue
                return px, pz, float(yaw)
    return None


_CAR_MATS_READY: set[str] = set()


def _ensure_car_mats(sc: MapScene):
    mb = sc.mat_bank
    if sc.name not in _CAR_MATS_READY:
        try:
            mb.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0, spec=0.18)
            mb.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82, spec=0.55)
        except Exception:
            pass
        _CAR_MATS_READY.add(sc.name)


def _add_compact_parked_car(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, style: str = "sedan", color=(150, 154, 158)):
    """Grounded sculpted German curbside parked car (~280 verts vs mapkit 1,112):
    smooth 6-station lofted body shell, inset cabin greenhouse glass (THA7WindowAtlasDE), A/B/C pillars,
    4 grounded 3D wheels with alloy rims, headlights, taillights, bumpers, grille & mirrors; registers vehicle collider."""
    _ensure_car_mats(sc)
    style = str(style).lower()
    if style == "van":
        L, W, H = 4.92, 1.90, 1.94
        wheel_r, wheel_w, wheel_xf, wheel_xr, belt_z = 0.35, 0.22, 1.48, -1.48, 0.96
        body_secs = [
            (-2.44, 0.76, 0.86, 0.72, 0.30, 1.02, 1.68),
            (-2.18, 0.86, 0.94, 0.80, 0.24, 1.06, 1.90),
            (-0.60, 0.90, 0.96, 0.82, 0.23, 1.08, 1.94),
            (0.75,  0.90, 0.95, 0.81, 0.23, 1.06, 1.91),
            (1.82,  0.86, 0.90, 0.77, 0.25, 0.92, 1.24),
            (2.42,  0.75, 0.82, 0.68, 0.30, 0.74, 0.98),
        ]
        glass_secs = [(-1.98, 0.70, 1.24, 1.72), (-0.55, 0.74, 1.24, 1.80), (0.70, 0.74, 1.24, 1.80), (1.78, 0.69, 1.22, 1.34)]
        pillar_xs = [(-1.85, -1.72), (-0.45, -0.32), (0.65, 0.78)]
        roof_x0, roof_x1, mirror_x = -1.92, 0.78, 1.05
    elif style == "wagon":
        L, W, H = 4.62, 1.80, 1.49
        wheel_r, wheel_w, wheel_xf, wheel_xr, belt_z = 0.32, 0.21, 1.38, -1.32, 0.90
        body_secs = [
            (-2.30, 0.70, 0.80, 0.67, 0.25, 0.75, 0.97),
            (-2.00, 0.81, 0.87, 0.74, 0.21, 0.79, 1.07),
            (-1.15, 0.84, 0.90, 0.74, 0.20, 0.82, 1.41),
            (-0.10, 0.84, 0.90, 0.74, 0.20, 0.83, 1.47),
            (0.65,  0.84, 0.89, 0.74, 0.20, 0.82, 1.42),
            (1.15,  0.83, 0.88, 0.75, 0.21, 0.78, 0.95),
            (2.30,  0.69, 0.78, 0.66, 0.25, 0.66, 0.78),
        ]
        glass_secs = [(-1.76, 0.68, 1.04, 1.34), (-0.20, 0.71, 1.02, 1.39), (0.58, 0.71, 1.00, 1.36), (1.06, 0.68, 0.96, 1.06)]
        pillar_xs = [(-1.78, -1.66), (-0.45, -0.32), (0.55, 0.68)]
        roof_x0, roof_x1, mirror_x = -1.82, 0.64, 0.72
    else:
        L, W, H = 4.46, 1.78, 1.45
        wheel_r, wheel_w, wheel_xf, wheel_xr, belt_z = 0.31, 0.21, 1.34, -1.28, 0.88
        body_secs = [
            (-2.22, 0.68, 0.78, 0.65, 0.26, 0.74, 0.95),
            (-1.92, 0.80, 0.86, 0.73, 0.21, 0.79, 1.04),
            (-1.20, 0.83, 0.89, 0.73, 0.20, 0.83, 1.36),
            (-0.25, 0.83, 0.89, 0.72, 0.20, 0.85, 1.44),
            (0.45,  0.83, 0.89, 0.72, 0.20, 0.84, 1.41),
            (1.02,  0.82, 0.88, 0.74, 0.21, 0.78, 0.93),
            (1.90,  0.79, 0.84, 0.73, 0.22, 0.70, 0.83),
            (2.22,  0.67, 0.75, 0.64, 0.26, 0.58, 0.73),
        ]
        glass_secs = [(-1.54, 0.67, 0.98, 1.28), (0.0, 0.71, 0.96, 1.38), (0.58, 0.71, 0.95, 1.34), (1.04, 0.68, 0.93, 1.04)]
        pillar_xs = [(-1.48, -1.36), (-0.36, -0.24), (0.42, 0.54)]
        roof_x0, roof_x1, mirror_x = -1.22, 0.46, 0.68

    rad = math.radians(float(yaw_deg))
    c_y, s_y = math.cos(rad), math.sin(rad)

    def to_loc(lx: float, ly: float, lz: float):
        wx_ = wx + lx * c_y - ly * s_y
        wz_ = wz - (lx * s_y + ly * c_y)
        return sc.to_local(wx_, yg + float(lz), wz_)

    gh = []
    for lx_ in (-L * 0.46, -wheel_xf, 0.0, -wheel_xr, wheel_xf, L * 0.46):
        for ly_ in (-W * 0.44, 0.0, W * 0.44):
            gh.append(sc.ground_y(wx + lx_ * c_y - ly_ * s_y, wz - (lx_ * s_y + ly_ * c_y)))
    yg = min(gh) + 0.004
    paint = sc.mat_bank.register_car_paint(tuple(float(ch) / 255.0 for ch in color[:3]))

    def ring6(hwb, hwm, hwt, zbot, zmid, ztop):
        return [(-hwb, zbot), (-hwm, zmid), (-hwt, ztop), (hwt, ztop), (hwm, zmid), (hwb, zbot)]

    def add_face_oriented(pts_l, mat, want_n_l=None, smooth=False, uvs=None):
        o = to_loc(0.0, 0.0, 0.0)
        p_l = [to_loc(*q) for q in pts_l]
        let = [sc.mesh.add_vert(*q) for q in p_l]
        if want_n_l is not None:
            nw = to_loc(*want_n_l)
            wl = (nw[0] - o[0], nw[1] - o[1], nw[2] - o[2])
            e1 = (p_l[1][0] - p_l[0][0], p_l[1][1] - p_l[0][1], p_l[1][2] - p_l[0][2])
            e2 = (p_l[2][0] - p_l[0][0], p_l[2][1] - p_l[0][1], p_l[2][2] - p_l[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nx_ * wl[0] + ny_ * wl[1] + nz_ * wl[2] < 0.0:
                return add_face_oriented(pts_l[::-1], mat, want_n_l=None, smooth=smooth, uvs=uvs[::-1] if uvs else None)
        if uvs is None:
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)][:len(let)]
        sc.mesh.add_face(let, mat, uvs=uvs, smooth=smooth)

    # 1) Lofted body shell (skip bottom face; start from ring index 1 around to index 5 on sides, plus top)
    rings = []
    for (lx_, hwb, hwm, hwt, zbot, zmid, ztop) in body_secs:
        pts = ring6(hwb, hwm, hwt, zbot, zmid, ztop)
        cy_ = 0.5 * (ztop + zbot)
        cz_half = 0.5 * (hwb + hwt)
        ids = [sc.mesh.add_vert(*to_loc(lx_, p[0], p[1])) for p in pts]
        rings.append((lx_, pts, ids, cy_, cz_half))
    n_p = 6
    for ri in range(len(rings) - 1):
        lx0, p0, r0, cy0, cz0 = rings[ri]
        lx1, p1, r1, cy1, cz1 = rings[ri + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            if j == 5:  # skip bottom floor
                continue
            a3 = (lx0, p0[j][0], p0[j][1]); b3 = (lx0, p0[jn][0], p0[jn][1])
            c3 = (lx1, p1[jn][0], p1[jn][1]); d3 = (lx1, p1[j][0], p1[j][1])
            nrm_l = (0.0, 0.5 * (p0[j][0] + p1[jn][0]), 0.5 * (p0[j][1] + p1[jn][1]) - cy0)
            ok_pts = [a3, b3, c3, d3]
            # orient against outward normal
            p_l = [to_loc(*q) for q in ok_pts]
            e1 = (p_l[1][0] - p_l[0][0], p_l[1][1] - p_l[0][1], p_l[1][2] - p_l[0][2])
            e2 = (p_l[2][0] - p_l[0][0], p_l[2][1] - p_l[0][1], p_l[2][2] - p_l[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]; ny_ = e1[2] * e2[0] - e1[0] * e2[2]; nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            o0 = to_loc(0, 0, 0); nw = to_loc(*nrm_l)
            wl = (nw[0] - o0[0], nw[1] - o0[1], nw[2] - o0[2])
            if nx_ * wl[0] + ny_ * wl[1] + nz_ * wl[2] >= 0.0:
                idxs = (r0[j], r0[jn], r1[jn], r1[j])
            else:
                idxs = (r0[j], r1[j], r1[jn], r0[jn])
            sc.mesh.add_face(idxs, paint, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    # Front & rear end caps (4 tris each using center vertex)
    for ri_e, sgn_e in ((0, -1.0), (len(rings) - 1, 1.0)):
        lx_e, p_e, ids_e, cy_e, cz_e = rings[ri_e]
        add_face_oriented([(lx_e, -0.50, p_e[0][1]), (lx_e, -0.50, p_e[2][1]), (lx_e, 0.0, p_e[3][1]), (lx_e, 0.50, p_e[2][1])], paint, (sgn_e, 0, 0), smooth=False)
        add_face_oriented([(lx_e, -0.50, p_e[0][1]), (lx_e, 0.0, p_e[3][1]), (lx_e, 0.50, p_e[2][1]), (lx_e, 0.50, p_e[0][1])], paint, (sgn_e, 0, 0), smooth=False)

    # 2) Inset cabin greenhouse glass loft + sloped front/rear windshields (THA7WindowAtlasDE)
    for gi in range(len(glass_secs) - 1):
        lx0, hw0, zb0, zt0 = glass_secs[gi]
        lx1, hw1, zb1, zt1 = glass_secs[gi + 1]
        for sgn_s in (-1.0, 1.0):
            pts_q = [(lx0, sgn_s * hw0 * 0.86, zb0), (lx1, sgn_s * hw1 * 0.86, zb1),
                     (lx1, sgn_s * hw1 * 0.84, zt1), (lx0, sgn_s * hw0 * 0.84, zt0)]
            add_face_oriented(pts_q, "THA7WindowAtlasDE", (0, sgn_s, 0), smooth=True,
                              uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # Front & rear glass end panes
    g0 = glass_secs[0]; g1 = glass_secs[-1]
    add_face_oriented([(g0[0], -g0[1] * 0.84, g0[2]), (g0[0], g0[1] * 0.84, g0[2]), (g0[0], g0[1] * 0.82, g0[3]), (g0[0], -g0[1] * 0.82, g0[3])],
                      "THA7WindowAtlasDE", (-1, 0, 0.2), smooth=True, uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    add_face_oriented([(g1[0], -g1[1] * 0.84, g1[2]), (g1[0], g1[1] * 0.84, g1[2]), (g1[0], g1[1] * 0.82, g1[3]), (g1[0], -g1[1] * 0.82, g1[3])],
                      "THA7WindowAtlasDE", (1, 0, 0.2), smooth=True, uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # Roof panel cap connecting glass top edges
    gz_top = max(g[3] for g in glass_secs) + 0.035
    add_face_oriented([(roof_x0, -0.56, gz_top), (roof_x1, -0.56, gz_top), (roof_x1, 0.56, gz_top), (roof_x0, 0.56, gz_top)],
                      paint, (0, 0, 1), smooth=True)

    # 3) A/B/C pillars (body-colored strips on both sides)
    z_pil = glass_secs[-2][3] + 0.03
    for (px0, px1) in pillar_xs:
        for side in (-1.0, 1.0):
            hw_p = W * 0.5 - 0.085
            add_face_oriented([(px0, side * (hw_p - 0.005), 1.0), (px1, side * (hw_p - 0.005), 1.0),
                               (px1, side * (hw_p - 0.01), z_pil), (px0, side * (hw_p - 0.01), z_pil)], paint, (0, side, 0), smooth=False)

    # 4) 4 grounded 3D wheels with alloy rims (shared ring verts: ~17 verts/wheel)
    for wlx in (wheel_xf, wheel_xr):
        for side in (-1.0, 1.0):
            ly_c = side * (W * 0.5 - 0.09)
            y_in = ly_c - side * (wheel_w * 0.5)
            y_out = ly_c + side * (wheel_w * 0.5)
            zc = wheel_r
            n_s = 8
            ring_in, ring_out = [], []
            for i in range(n_s):
                ang = 2.0 * math.pi * i / n_s
                rx_ = wlx + math.cos(ang) * wheel_r
                rz_ = zc + math.sin(ang) * wheel_r
                ring_in.append(sc.mesh.add_vert(*to_loc(rx_, y_in, rz_)))
                ring_out.append(sc.mesh.add_vert(*to_loc(rx_, y_out, rz_)))
            for i in range(n_s):
                jn = (i + 1) % n_s
                if side > 0:
                    sc.mesh.add_face((ring_in[i], ring_in[jn], ring_out[jn], ring_out[i]), "CarTireDE", uvs=[(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], smooth=True)
                else:
                    sc.mesh.add_face((ring_in[i], ring_out[i], ring_out[jn], ring_in[jn]), "CarTireDE", uvs=[(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], smooth=True)
            rim_r = wheel_r * 0.64
            c_idx = sc.mesh.add_vert(*to_loc(wlx, y_out + side * 0.010, zc))
            rim_ids = [sc.mesh.add_vert(*to_loc(wlx + math.cos(2.0 * math.pi * i / n_s) * rim_r, y_out + side * 0.008, zc + math.sin(2.0 * math.pi * i / n_s) * rim_r)) for i in range(n_s)]
            for i in range(n_s):
                jn = (i + 1) % n_s
                if side > 0:
                    sc.mesh.add_face((c_idx, rim_ids[i], rim_ids[jn]), "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
                else:
                    sc.mesh.add_face((c_idx, rim_ids[jn], rim_ids[i]), "CarRimDE", uvs=[(0.5, 0.5), (1, 0), (0, 0)], smooth=False)

    # 5) Headlights, taillights, grille, bumpers & side mirrors
    fx_ = L * 0.5 - 0.04
    rx_ = -L * 0.5 + 0.04
    for sgn_h in (-1.0, 1.0):
        add_face_oriented([(fx_, sgn_h * 0.44, 0.50), (fx_, sgn_h * 0.68, 0.50), (fx_, sgn_h * 0.66, 0.65), (fx_, sgn_h * 0.42, 0.65)], "GalvSteelDE", (1, sgn_h * 0.3, 0))
        add_face_oriented([(rx_, sgn_h * 0.44, 0.62), (rx_, sgn_h * 0.68, 0.62), (rx_, sgn_h * 0.68, 0.78), (rx_, sgn_h * 0.44, 0.78)], "RedSteelDE", (-1, sgn_h * 0.3, 0))
        add_face_oriented([(mirror_x, sgn_h * (W * 0.5 + 0.02), belt_z + 0.07), (mirror_x + 0.14, sgn_h * (W * 0.5 + 0.15), belt_z + 0.07),
                           (mirror_x + 0.14, sgn_h * (W * 0.5 + 0.15), belt_z + 0.20), (mirror_x, sgn_h * (W * 0.5 + 0.02), belt_z + 0.20)], paint, (0, sgn_h, 0))
    add_face_oriented([(fx_ + 0.01, -0.36, 0.42), (fx_ + 0.01, 0.36, 0.42), (fx_ + 0.01, 0.36, 0.56), (fx_ + 0.01, -0.36, 0.56)], "plinth_dark_de", (1, 0, 0))
    add_face_oriented([(fx_ - 0.02, -W * 0.36, 0.24), (fx_ - 0.02, W * 0.36, 0.24), (fx_ - 0.02, W * 0.36, 0.36), (fx_ - 0.02, -W * 0.36, 0.36)], "plinth_dark_de", (1, 0, 0))
    add_face_oriented([(rx_ + 0.02, -W * 0.36, 0.24), (rx_ + 0.02, W * 0.36, 0.24), (rx_ + 0.02, W * 0.36, 0.36), (rx_ + 0.02, -W * 0.36, 0.36)], "plinth_dark_de", (-1, 0, 0))

    try:
        sc.register_collision_box(
            f"{sc.name}_car_{len(sc.collision_boxes) + 1:02d}",
            "vehicle", wx, wz, L, W, float(yaw_deg) + 90.0, yg, H,
        )
    except Exception:
        pass


def _place_parked_cars(sc: MapScene, spots):
    """Place verified grounded compact sculpted curbside cars (px, pz, yaw_deg, style, (r,g,b))."""
    if getattr(sc, "_cars_placed", False):
        return
    placed = list(getattr(sc, "_placed_car_xz", []))
    for (px, pz, yw, st, col) in spots:
        if len(sc.mesh.verts) >= 46000:
            break
        if sc.is_asphalt(px, pz) or _covers_asphalt(sc, px, pz, pad=0.10) or _in_bld_exact(px, pz, pad=0.30) or _in_church(px, pz, pad=0.65):
            continue
        try:
            _add_compact_parked_car(sc, float(px), float(pz), float(yw), style=st, color=col)
            placed.append((float(px), float(pz)))
        except Exception:
            continue
    sc._placed_car_xz = placed
    sc._cars_placed = True


def _add_kvg_bollard(sc: MapScene, wx: float, wz: float, base_y=None, height: float = 0.92):
    """KVG dark-green street safety bollard with steel collar, white reflective band & concrete foot."""
    if getattr(sc, "_street_life_pre", False):
        return
    wx, wz = float(wx), float(wz)
    yb = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    p = sc.to_local(wx, yb, wz)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] - 0.25, p[2] + 0.06, 0.095, "concrete_conc", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] + 0.05, p[2] + height, 0.058, "TramKVGGreenDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] + height - 0.20, p[2] + height - 0.10, 0.063, "WhiteFrameDE", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(p[0], p[1], p[2] + height - 0.03, p[2] + height + 0.03, 0.068, "TramKVGGreenDE", segs=6, cap_top=True)


def _add_bike_rack(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, hoops: int = 2):
    """Galvanized steel German U-hoop bicycle stand (grounded into terrain/sidewalk, ~38 verts/hoop)."""
    if getattr(sc, "_street_life_pre", False):
        return
    wx, wz = float(wx), float(wz)
    yaw = math.radians(float(yaw_deg))
    c, s = math.cos(yaw), math.sin(yaw)
    gvals = [sc.ground_y(wx + c * ox - s * 0.35, wz - s * ox - c * 0.35) for ox in (-0.45, 0.0, 0.45)]
    yb = min(gvals) - 0.04
    for hi in range(hoops):
        ox = (hi - (hoops - 1) * 0.5) * 0.72
        for side in (-0.36, 0.36):
            px = wx + c * ox + s * side
            pz = wz - s * ox + c * side
            _add_cylinder_world_m(sc, px, yb - 0.15, pz, 0.026, yb + 0.86, 0.026, "GalvSteelDE", segs=5)
        pc = wx + c * ox
        pz_c = wz - s * ox
        _add_box_local_rot(sc, pc, yb + 0.86, pz_c, 0.76, 0.052, 0.052, yaw + math.pi * 0.5, "GalvSteelDE", skip_bottom=True)
        _add_box_local_rot(sc, pc, yb + 0.42, pz_c, 0.72, 0.030, 0.030, yaw + math.pi * 0.5, "GalvSteelDE", skip_bottom=True)


# Curated street life per block placed EARLY (right after curbs, before bespoke hero details consume the vertex budget):
# validated 2026 Cycle 6 spots (0 asphalt overlap, >=0.3m clear of every building collider & churchyard wall, curb-aligned yaw).
_BLOCK_STREET_LIFE = {
    "west_nw": {
        "cars": [(2457.0, -7929.8, 0.0, "sedan", (178, 184, 190)), (2498.0, -8053.5, 0.0, "wagon", (52, 62, 78)),
                 (2446.0, -7935.0, 90.0, "van", (222, 224, 226)), (2539.9, -7925.6, 76.7, "sedan", (146, 42, 38)),
                 (2542.3, -7935.7, 76.7, "wagon", (188, 192, 198)),
                 (2404.0, -8014.0, 0.0, "sedan", (166, 172, 180)), (2404.0, -7898.0, 0.0, "wagon", (58, 68, 84)),
                 (2408.0, -8174.0, 0.0, "sedan", (150, 44, 40))],
        "racks": [((2462.0, -7936.0), 20.0), ((2520.9, -7862.0), 345.6)],
        "benches": [(2425.8, -7898.4, 157.0)],
        "bollards": [(2555.0, -8058.0), (2550.0, -7912.0), (2542.8, -7862.3), (2528.3, -7860.1)],
    },
    "west_ne": {
        "cars": [(2605.0, -7945.9, 165.0, "wagon", (148, 42, 38)), (2677.2, -8015.8, 0.0, "sedan", (32, 38, 46)),
                 (2717.1, -7816.5, 169.2, "sedan", (176, 180, 186)), (2708.0, -7818.3, 169.2, "wagon", (54, 64, 80)),
                 (2582.0, -8054.0, 0.0, "wagon", (176, 180, 186)), (2582.0, -8042.0, 0.0, "sedan", (44, 54, 68))],
        "hedges": [((2590.0, -8000.0), (2606.0, -7994.0), 1.0, 0.72, 451)],
        "racks": [((2618.0, -7946.5), 25.0), ((2616.1, -7838.9), 347.6)],
        "benches": [(2678.0, -7939.9, 256.8)],
        "bollards": [(2612.0, -7951.5), (2602.0, -7957.0), (2630.0, -7970.0), (2677.6, -7825.4), (2693.4, -7821.9)],
    },
    "west_sw": {
        "cars": [(2528.1, -7599.4, 0.0, "sedan", (176, 180, 186)), (2514.0, -7650.0, 90.0, "wagon", (52, 62, 78)),
                 (2501.9, -7644.9, 120.0, "sedan", (148, 42, 38)), (2498.7, -7179.4, 141.7, "sedan", (180, 184, 190)),
                 (2489.4, -7185.6, 148.3, "wagon", (44, 54, 68)),
                 (2444.0, -7667.0, 0.0, "sedan", (170, 176, 184)), (2452.0, -7667.0, 0.0, "wagon", (54, 64, 80)),
                 (2416.0, -7551.0, 0.0, "wagon", (146, 42, 38))],
        "hedges": [((2470.0, -7562.0), (2486.0, -7556.0), 0.95, 0.68, 452),
                   ((2510.0, -7430.0), (2526.0, -7424.0), 0.95, 0.68, 453),
                   ((2470.0, -7228.0), (2486.0, -7222.0), 0.95, 0.68, 454)],
        "racks": [((2545.0, -7618.0), 15.0), ((2524.8, -7158.8), 237.0)],
        "benches": [],
        "bollards": [(2522.0, -7604.0), (2515.0, -7664.0), (2540.8, -7151.4), (2514.2, -7167.3)],
    },
    "west_se": {
        "cars": [(2634.0, -7641.5, 0.0, "sedan", (184, 188, 192)), (2663.4, -7554.1, 0.0, "wagon", (42, 54, 72)),
                 (2622.0, -7645.0, 0.0, "van", (214, 216, 218)), (2621.2, -7572.4, 87.9, "sedan", (150, 44, 40)),
                 (2621.6, -7581.8, 87.9, "wagon", (176, 180, 186)),
                 (2574.0, -7623.0, 15.0, "sedan", (172, 176, 182)), (2574.0, -7159.0, 0.0, "wagon", (56, 66, 82))],
        "hedges": [((2588.0, -7600.0), (2604.0, -7594.0), 0.95, 0.68, 455),
                   ((2592.0, -7500.0), (2608.0, -7495.0), 0.95, 0.68, 456)],
        "racks": [((2630.5, -7654.3), 290.0)],
        "benches": [(2623.3, -7607.5, 267.9)],
        "bollards": [(2628.0, -7638.0), (2640.0, -7558.0), (2628.9, -7617.3), (2624.0, -7628.7)],
    },
    "north_edeka_w": {
        "cars": [(2984.0, -8190.0, 135.0, "wagon", (56, 66, 82)), (2954.3, -8211.1, 105.0, "sedan", (186, 190, 196)),
                 (2936.2, -8208.2, 120.0, "van", (218, 220, 222)), (3004.0, -8182.0, 90.0, "sedan", (146, 42, 38)),
                 (2736.7, -8194.0, 77.3, "sedan", (176, 180, 186)), (2743.4, -8192.5, 77.3, "wagon", (54, 64, 80))],
        "racks": [((2962.0, -8195.0), -15.0)],
        "bollards": [(2972.0, -8199.0), (3008.0, -8168.0), (3038.0, -8150.0)],
    },
    "north_edeka_e": {
        "cars": [(3199.0, -8121.7, 165.0, "sedan", (174, 180, 188)), (3208.0, -8133.9, 0.0, "wagon", (54, 64, 80)),
                 (3254.1, -8106.5, 0.0, "sedan", (150, 44, 40)), (3266.3, -8175.5, 0.0, "van", (216, 218, 220)),
                 (3263.5, -8120.3, 0.0, "sedan", (38, 44, 52)), (3232.9, -8063.0, 75.2, "sedan", (178, 182, 188)),
                 (3108.0, -8218.0, 135.0, "sedan", (176, 180, 186)), (3120.0, -8150.0, 60.0, "van", (214, 216, 218)),
                 (3104.0, -8234.0, 0.0, "sedan", (150, 44, 40))],
        "hedges": [((3240.0, -8040.0), (3256.0, -8034.0), 1.0, 0.72, 457)],
        "racks": [((3229.4, -8071.4), 75.2)],
        "benches": [(3304.6, -8052.3, 75.9)],
        "bollards": [(3212.0, -8108.0), (3248.0, -8112.0), (3222.0, -8074.0), (3310.5, -8049.5)],
    },
    "zentrum_nw": {
        "cars": [(2969.3, -7850.5, 45.0, "sedan", (184, 188, 194)), (2966.0, -7858.0, 0.0, "sedan", (146, 42, 38)),
                 (2833.0, -7791.8, 167.4, "sedan", (176, 180, 186))],
        "racks": [], "bollards": [],
    },
    "east_north_tram4": {
        "cars": [(3163.05, -7782.37, 105.0, "sedan", (54, 64, 80)), (3154.0, -7778.0, 75.0, "wagon", (178, 182, 188)),
                 (3158.0, -7771.07, 105.0, "van", (218, 220, 222)), (3028.0, -7846.1, 65.8, "sedan", (150, 44, 40))],
        "racks": [((3145.0, -7818.0), 65.0)],
        "bollards": [(3152.0, -7807.0), (3065.0, -7832.0)],
    },
    "east_mid_n": {
        "cars": [(3221.0, -7858.4, 105.0, "wagon", (166, 170, 176)), (3223.0, -7897.9, 135.0, "sedan", (52, 62, 78)),
                 (3217.0, -7834.2, 90.0, "van", (220, 222, 224)), (3193.0, -7773.0, 0.0, "sedan", (146, 42, 38)),
                 (3231.0, -7803.0, 30.0, "sedan", (178, 182, 188)), (3229.2, -8049.0, 75.2, "sedan", (172, 176, 182)),
                 (3222.6, -8050.8, 75.2, "wagon", (56, 66, 82)), (3226.7, -8039.7, 75.2, "van", (212, 214, 216))],
        "racks": [((3238.0, -7812.0), 20.0)],
        "bollards": [(3226.0, -7802.0), (3236.0, -7800.0), (3204.0, -7894.0)],
    },
    "zentrum_sw": {
        "cars": [(2816.0, -7614.0, 0.0, "wagon", (72, 82, 96)), (2813.9, -7602.2, 15.0, "sedan", (176, 180, 186)),
                 (2835.0, -7681.0, 0.0, "sedan", (148, 42, 38)), (2890.4, -7492.1, 114.1, "sedan", (182, 186, 190)),
                 (2896.6, -7494.9, 114.1, "wagon", (48, 58, 72)), (2895.5, -7687.5, 15.0, "wagon", (170, 174, 180)),
                 (2864.0, -7678.5, 0.0, "sedan", (148, 42, 38))],
        "racks": [((2822.0, -7606.0), 15.0)],
        "bollards": [(2822.0, -7608.0), (2808.0, -7612.0)],
    },
    "zentrum_s": {
        "cars": [(2934.0, -7601.0, 0.0, "sedan", (54, 64, 80)), (2946.0, -7615.0, 0.0, "wagon", (184, 188, 194)),
                 (2938.0, -7617.0, 0.0, "van", (218, 220, 222)), (2995.8, -7681.0, 78.9, "wagon", (160, 164, 170)),
                 (2990.0, -7686.7, 78.9, "sedan", (146, 42, 38)),
                 (2966.0, -7637.0, 60.0, "wagon", (172, 176, 182)), (2973.5, -7632.5, 60.0, "sedan", (54, 64, 80)),
                 (2961.8, -7576.0, 90.0, "sedan", (176, 180, 186)), (2961.8, -7570.0, 90.0, "wagon", (52, 62, 78)),
                 (2957.4, -7598.8, 0.0, "van", (214, 216, 218))],
        "racks": [((2962.0, -7608.0), 15.0)],
        "bollards": [(2956.0, -7608.0), (2972.0, -7612.0)],
    },
    "east_south_tram4": {
        "cars": [(3271.3, -7645.9, 60.0, "sedan", (176, 180, 186)), (3273.0, -7627.5, 75.0, "wagon", (54, 64, 80)),
                 (3263.1, -7667.7, 0.0, "sedan", (148, 42, 38)), (3176.4, -7732.1, 155.9, "sedan", (180, 184, 190)),
                 (3235.4, -7706.4, 167.8, "wagon", (48, 58, 72))],
        "racks": [((3268.0, -7658.0), 45.0)],
        "bollards": [(3262.0, -7641.0), (3328.0, -7727.0)],
    },
    "south_sport": {
        "cars": [(2985.5, -7314.4, 0.0, "van", (210, 212, 214)), (2971.0, -7307.1, 135.0, "sedan", (52, 62, 78)),
                 (2877.0, -7295.7, 94.8, "sedan", (176, 180, 186)), (2947.7, -7336.4, 86.3, "wagon", (148, 42, 38))],
        "hedges": [((2850.0, -7250.0), (2866.0, -7244.0), 0.95, 0.68, 458),
                   ((3150.0, -7280.0), (3166.0, -7274.0), 0.95, 0.68, 459)],
        "racks": [((2872.0, -7246.0), 20.0), ((3106.5, -7386.1), 166.8)],
        "benches": [(3215.4, -7362.7, 348.0)],
        "bollards": [(2994.0, -7312.0), (2898.0, -7240.0), (2951.4, -7316.5), (3220.0, -7360.0)],
    },
}


def _place_block_street_life(sc: MapScene, key: str):
    """Place curated curbside cars, KVG bollards & bike racks BEFORE heavy details consume the vertex budget."""
    spec = _BLOCK_STREET_LIFE.get(key)
    if not spec:
        return
    _place_parked_cars(sc, spec.get("cars", []))
    sc._cars_placed = True
    for _hspec in spec.get("hedges", []):
        try:
            _add_compact_hedge(sc, [_hspec[0], _hspec[1]], height=_hspec[2], width=_hspec[3], seed=_hspec[4])
        except Exception:
            pass
    for (pos, yaw) in spec.get("racks", []):
        sp = _clear_spot(sc, pos[0], pos[1], pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=yaw, hoops=2)
    for _bspec in spec.get("benches", []):
        try:
            _bx, _bz, _byaw = _bspec
            sp = _clear_spot(sc, _bx, _bz, pad=0.95, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=_byaw, length=1.8)
        except Exception:
            pass
    for (bx, bz) in spec.get("bollards", []):
        sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
        if sp:
            _add_kvg_bollard(sc, sp[0], sp[1])
    sc._street_life_pre = True


def _details_north_edeka_w(sc, sb, tree_cands):
    # Riedelstrasse stop pylon (authentic pole) + bus shelter + Edeka forecourt (block [2720,3100] x [-8250,-8050])
    if _room(sc) > 1100:
        for (px, pz, pyaw) in [(2997.9, -8125.3, 100.0), (3011.6, -8135.5, -80.0)]:
            sp = _clear_spot(sc, px, pz, pad=0.7, r_try=2.0)
            if sp:
                try:
                    furniture_de.add_nvv_stop_pylon(sc, sp, yaw=math.radians(pyaw), base_y=sc.ground_y(*sp) - 0.02)
                except Exception:
                    pass
    if _room(sc) > 800:
        sp = _clear_spot(sc, 3004.0, -8132.0, pad=1.8, r_try=4.0)
        if sp:
            try:
                props.add_bus_shelter(sc, sp, yaw=math.radians(-15.0), bays=2, style="de_glass_dark")
            except Exception:
                pass
    _add_safe_crosswalk(sc, (2995.0, -8154.0), (3012.0, -8159.0), width=3.2)
    _add_safe_crosswalk(sc, (2958.0, -8186.0), (2974.0, -8192.0), width=3.2)
    _add_safe_crosswalk(sc, (2940.0, -8216.0), (2958.0, -8211.0), width=3.2)
    if _room(sc) > 600:
        _add_stvo(sc, 2992.0, -8150.0, 15.0, code="Z205")
        _add_stvo(sc, 2956.0, -8191.0, 120.0, code="Z205")
    _add_safe_street_lamps(sc, [(2930.0, -8220.0), (2995.0, -8205.0), (3055.0, -8185.0), (3088.0, -8152.0)], spacing=46.0, height=8.0)
    _add_safe_street_lamps(sc, [(2878.0, -8168.0), (2920.0, -8112.0), (2980.0, -8090.0), (3060.0, -8082.0)], spacing=50.0, height=7.8)
    # Edeka forecourt planters, post box, recycling bank, parked cars
    if _room(sc) > 700:
        sp = _clear_spot(sc, 2952.0, -8206.0, pad=1.0, r_try=4.0)
        if sp:
            try:
                furniture_de.add_hex_concrete_planter(sc, sp, yaw=0.0, with_shrub=True, seed=631)
            except Exception:
                pass
    if _room(sc) > 700:
        sp = _clear_spot(sc, 3022.0, -8204.0, pad=1.0, r_try=4.0)
        if sp:
            try:
                furniture_de.add_deutsche_post_box(sc, sp, yaw=math.radians(20.0))
            except Exception:
                pass
        sp2 = _clear_spot(sc, 3032.0, -8200.0, pad=1.0, r_try=4.0)
        if sp2:
            try:
                furniture_de.add_glass_recycling_bank(sc, sp2, yaw=math.radians(-30.0))
            except Exception:
                pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(3042.0, -8182.0), (3062.0, -8178.0), (3080.0, -8172.0)], height=1.05, width=0.78, seed=412)
        except Exception:
            pass
    # Edeka / Riedelstrasse curb life: parked cars + KVG bollards + bike rack
    _place_parked_cars(sc, [
        (2984.0, -8190.0, 135.0, "wagon", (56, 66, 82)),
        (2954.3, -8211.1, 105.0, "sedan", (186, 190, 196)),
        (2936.2, -8208.2, 120.0, "van", (218, 220, 222)),
        (3004.0, -8182.0, 90.0, "sedan", (146, 42, 38)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2962.0, -8195.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=-15.0, hoops=2)
    for (bx, bz) in [(2972.0, -8199.0), (3008.0, -8168.0), (3038.0, -8150.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (2945.0, -8212.0, "linden", 1.04, 15.0),
        (3018.0, -8212.0, "linden", 1.02, 85.0),
        (3068.0, -8215.0, "oak", 1.10, 155.0),
        (2888.0, -8172.0, "linden", 1.04, 225.0),
        (3045.0, -8100.0, "linden", 1.02, 295.0),
        (3070.0, -8152.0, "linden", 1.00, 25.0),
        (2920.0, -8110.0, "oak", 1.12, 95.0),
        (2985.0, -8100.0, "linden", 1.04, 165.0),
    ])


def _details_north_edeka_e(sc, sb, tree_cands):
    # North-East garden quarter (block [3100,3350] x [-8250,-8050])
    _add_safe_street_lamps(sc, [(3125.0, -8118.0), (3205.0, -8108.0), (3278.0, -8140.0), (3310.0, -8200.0)], spacing=48.0, height=8.0)
    _add_safe_street_lamps(sc, [(3138.0, -8222.0), (3215.0, -8212.0), (3290.0, -8190.0)], spacing=48.0, height=7.8)
    _add_safe_crosswalk(sc, (3222.0, -8112.0), (3238.0, -8106.0), width=3.0)
    if _room(sc) > 500:
        _add_stvo(sc, 3218.0, -8108.0, 160.0, code="Z274-30")
        _add_stvo(sc, 3302.0, -8178.0, 40.0, code="Z205")
    for (bx, bz, byaw) in [(3172.0, -8152.0, 25.0), (3256.0, -8120.0, 145.0), (3298.0, -8216.0, 265.0)]:
        if _room(sc) > 300:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 650:
        sp = _clear_spot(sc, 3240.0, -8138.0, pad=1.0, r_try=2.5)
        if sp:
            try:
                furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(25.0), with_shrub=True, seed=641)
            except Exception:
                pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(3148.0, -8192.0), (3172.0, -8188.0), (3194.0, -8182.0)], height=1.05, width=0.75, seed=413)
        except Exception:
            pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(3268.0, -8186.0), (3288.0, -8180.0), (3308.0, -8176.0)], height=1.0, width=0.72, seed=414)
        except Exception:
            pass
    _place_parked_cars(sc, [
        (3199.0, -8121.7, 165.0, "sedan", (174, 180, 188)),
        (3208.0, -8133.9, 0.0, "wagon", (54, 64, 80)),
        (3254.1, -8106.5, 0.0, "sedan", (150, 44, 40)),
        (3266.3, -8175.5, 0.0, "van", (216, 218, 220)),
        (3263.5, -8120.3, 0.0, "sedan", (38, 44, 52)),
    ])
    for (bx, bz) in [(3212.0, -8108.0), (3248.0, -8112.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (3130.0, -8205.0, "linden", 1.02, 235.0),
        (3196.0, -8232.0, "linden", 1.06, 55.0),
        (3272.0, -8236.0, "oak", 1.10, 125.0),
        (3322.0, -8188.0, "linden", 1.04, 195.0),
        (3140.0, -8134.0, "linden", 1.02, 265.0),
        (3212.0, -8172.0, "oak", 1.10, 335.0),
        (3300.0, -8132.0, "linden", 1.04, 45.0),
        (3170.0, -8102.0, "linden", 1.00, 115.0),
        (3254.0, -8072.0, "linden", 1.04, 185.0),
        (3320.0, -8078.0, "oak", 1.10, 255.0),
    ])


def _details_zentrum_nw(sc, sb, tree_cands):
    # Bespoke hero Kirche Kirchditmold + churchyard walls/gates/paths/headstones/memorial/linden ring
    _add_kirche_kirchditmold(sc, tree_cands)
    # Curated curbside cars placed immediately after Kirche (room headroom still available) before benches/bollards
    _place_block_street_life(sc, "zentrum_nw")
    # churchyard compact benches & bollards (trim to 4 benches / 1 planter to leave headroom for 448px + parked cars)
    if _room(sc) > 2600:
        for (bx, bz, byaw) in [(2974.0, -7849.5, 20.0), (2990.0, -7845.0, 110.0)]:
            sp = _clear_spot(sc, bx, bz, pad=1.0, r_try=2.5)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    for (bx, bz, byaw) in [(2966.0, -7844.0, 15.0), (2998.0, -7838.0, 100.0), (2959.0, -7826.0, 60.0), (2980.0, -7812.0, 170.0), (2964.0, -7813.0, 40.0)][:2]:
        if _room(sc) > 1550:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.5)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 2200:
        for (px, pz, pyaw) in [(2961.0, -7837.0, 15.0), (2992.0, -7834.0, 195.0), (2982.0, -7807.0, 95.0)][:1]:
            sp = _clear_spot(sc, px, pz, pad=1.1, r_try=2.5)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    for (bx, bz) in [(2962.0, -7842.0), (2968.0, -7840.0), (2988.0, -7835.0), (2998.0, -7831.0), (2960.0, -7822.0), (2963.0, -7817.0)]:
        if _room(sc) > 700:
            sp = _clear_spot(sc, bx, bz, pad=0.35, r_try=1.5)
            if sp:
                _add_fast_bollard(sc, sp[0], sp[1])
    # organic privet hedges around plots (only when enough budget remains after buildings + Kirche + sidewalks)
    if _room(sc) > 3600:
        for pts_h, hh_, ww_, sd_ in (
            ([(2959.5, -7841.5), (2970.0, -7838.5), (2982.0, -7835.0)], 1.08, 0.78, 421),
            ([(2972.0, -7814.0), (2982.0, -7811.0), (2991.0, -7809.5)], 1.05, 0.75, 422),
        )[:1]:
            try:
                _add_safe_hedge(sc, pts_h, height=hh_, width=ww_, seed=sd_)
            except Exception:
                pass
    _add_safe_street_lamps(sc, [(2958.0, -7846.0), (2962.0, -7820.0), (2966.0, -7800.0)], spacing=38.0, height=7.6)
    _add_safe_crosswalk(sc, (2984.0, -7858.0), (3006.0, -7850.0), width=3.0)
    if _room(sc) > 300:
        _add_stvo(sc, 2970.0, -7852.0, 110.0, code="Z101")
    if _room(sc) > 2700:
        sp = _clear_spot(sc, 2948.0, -7811.0, pad=2.2, r_try=4.0)
        if sp:
            try:
                props.add_bus_shelter(sc, sp, yaw=math.radians(80.0), bays=1, style="de_glass_dark")
            except Exception:
                pass
    # Kirche Kirchditmold curbside parked cars (outside churchyard fence) + wine-red KVG bollards
    _place_parked_cars(sc, [
        (3006.9, -7851.8, 135.0, "wagon", (56, 66, 82)),
        (2969.3, -7850.5, 45.0, "sedan", (184, 188, 194)),
        (2966.0, -7858.0, 0.0, "sedan", (146, 42, 38)),
    ])
    tree_cands.extend([
        (2976.0, -7854.0, "linden", 1.12, 15.0),
        (2990.0, -7850.0, "oak", 1.14, 95.0),
        (3004.0, -7844.0, "linden", 1.06, 175.0),
        (2944.0, -7834.0, "linden", 1.06, 255.0),
        (2946.0, -7818.0, "oak", 1.12, 335.0),
    ])


def _details_east_north(sc, sb, tree_cands):
    x0, x1, z0, z1 = sb["box"]
    # Hero Tram 4 Kirche Kirchditmold dual platforms (exact FSB GT polygons)
    plat_a = [(3135.2, -7814.6), (3137.3, -7819.8), (3109.2, -7831.1), (3108.1, -7828.4), (3107.1, -7825.9), (3125.2, -7818.6)]
    plat_b = [(3098.1, -7822.5), (3068.6, -7834.6), (3067.7, -7832.7), (3067.3, -7831.7), (3096.9, -7819.5), (3097.3, -7820.4)]
    pa = _add_tram_platform(sc, plat_a, "kirche_pA")
    pb = _add_tram_platform(sc, plat_b, "kirche_pB")
    # Embedded tram rails across this block
    _add_tram_rails_rm(sc, _RAILS_DATA, sb["box"])
    # Static articulated KVG Kassel Tram 4 car at Kirche Kirchditmold stop (Track A, clear of Platform A)
    _add_kvg_tram4_car(sc, s0=80.0, Ltot=24.0, shift=0.38)
    # KVG platform shelters (now fully inside exact platform polygons) + benches + NVV pylons
    if pa is not None:
        th = 0.24  # platform deck offset above ground matches _add_tram_platform y_mid
        ty = pa["top_y"](3126.6, -7821.07)
        _add_platform_shelter(sc, 3126.6, -7821.07, ty, yaw_deg=157.6, L=4.6, D=1.55, H=2.50)
        _add_fast_bench(sc, 3117.5, -7824.6, yaw_deg=157.6, base_y=pa["top_y"](3117.5, -7824.6) - 0.02, length=1.8)
    if pb is not None:
        tyb = pb["top_y"](3089.2, -7824.4)
        _add_platform_shelter(sc, 3089.2, -7824.4, tyb, yaw_deg=157.6, L=4.2, D=1.30, H=2.50)
        _add_fast_bench(sc, 3087.0, -7827.7, yaw_deg=157.6, base_y=pb["top_y"](3087.0, -7827.7) - 0.02, length=1.8)

    # Bolder pole-mounted KVG LED departure displays inside/at inner edge of Kirchplatz platforms
    if pa is not None:
        _add_departure_display(sc, 3131.2, -7818.2, pa["top_y"](3131.2, -7818.2) - 0.03, yaw_deg=157.6)
        # Crisp departure timetable totem + waste bin + platform edge safety bollards on Platform A
        _add_timetable_totem(sc, 3114.2, -7825.2, pa["top_y"](3114.2, -7825.2) - 0.02, yaw_deg=157.6)
        _add_platform_waste_bin(sc, 3119.4, -7822.8, pa["top_y"](3119.4, -7822.8) - 0.02, yaw_deg=157.6)
        for (bx_p, bz_p) in [(3109.0, -7827.4), (3111.6, -7826.3), (3134.8, -7816.2)]:
            if not _covers_asphalt(sc, bx_p, bz_p, pad=0.25):
                _add_fast_bollard(sc, bx_p, bz_p, base_y=pa["top_y"](bx_p, bz_p) - 0.02, height=0.88)
    # NVV Haltestelle stop pylons around Kirchplatz (deterministic: placed before catenary so they never drop out)
    for (px, pz, pyaw) in [
        (3133.0, -7810.8, 120.0),
        (3078.0, -7821.0, -60.0),
        (3108.0, -7846.0, 25.0),
        (3150.0, -7792.0, 165.0),
    ]:
        sp = _clear_spot(sc, px, pz, pad=0.7, r_try=1.8)
        if sp:
            try:
                furniture_de.add_nvv_stop_pylon(sc, sp, yaw=math.radians(pyaw), base_y=(sc.ground_y(*sp) - 0.02))
            except Exception:
                pass
    if pb is not None:
        _add_departure_display(sc, 3080.0, -7827.9, pb["top_y"](3080.0, -7827.9) - 0.03, yaw_deg=157.6)
        # Timetable totem + waste bin + platform edge safety bollards on Platform B
        _add_timetable_totem(sc, 3074.2, -7831.0, pb["top_y"](3074.2, -7831.0) - 0.02, yaw_deg=157.6)
        _add_platform_waste_bin(sc, 3084.2, -7829.8, pb["top_y"](3084.2, -7829.8) - 0.02, yaw_deg=157.6)
        for (bx_p, bz_p) in [(3068.4, -7832.4), (3071.2, -7831.3), (3096.4, -7820.6)]:
            if not _covers_asphalt(sc, bx_p, bz_p, pad=0.25):
                _add_fast_bollard(sc, bx_p, bz_p, base_y=pb["top_y"](bx_p, bz_p) - 0.02, height=0.88)
    # Catenary masts & wires along Tram 4 curve (includes thickened crossed contact wire)
    corr = [(3028.0, -7855.3), (3056.0, -7844.4), (3084.0, -7833.4), (3112.0, -7822.4), (3134.0, -7813.5),
            (3160.0, -7804.0), (3186.8, -7796.1), (3215.0, -7795.6), (3240.2, -7792.7), (3276.0, -7782.6), (3305.7, -7772.3)]
    _add_catenary_corridor(sc, corr, side_offset=5.0, wire_h=6.2)
    _add_catenary_corridor(sc, [(3038.0, -7848.0), (3090.0, -7827.0), (3144.0, -7806.0), (3195.0, -7791.0), (3250.0, -7785.0), (3298.0, -7766.0)],
                           side_offset=4.6, wire_h=6.1)
    # Kirchplatz planters, bollards, lamps, crossings, signs
    if _room(sc) > 700:
        for (px, pz, pyaw) in [(3112.0, -7810.5, 15.0), (3076.0, -7841.0, 95.0), (3152.0, -7809.0, 195.0)]:
            sp = _clear_spot(sc, px, pz, pad=1.0, r_try=2.2)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    for (bx, bz) in [(3104.0, -7827.0), (3110.0, -7824.5), (3136.0, -7814.0), (3142.0, -7811.5), (3072.0, -7835.0), (3067.0, -7831.0),
                     (3150.0, -7808.0), (3155.0, -7806.0)]:
        if _room(sc) > 60:
            sp = _clear_spot(sc, bx, bz, pad=0.3, r_try=1.4)
            if sp:
                _add_fast_bollard(sc, sp[0], sp[1])
    _add_safe_street_lamps(sc, [(3040.0, -7845.0), (3085.0, -7824.0), (3130.0, -7807.0), (3168.0, -7792.0)], spacing=36.0, height=8.0)
    _add_safe_crosswalk(sc, (3104.0, -7835.0), (3122.0, -7828.0), width=3.2)
    if _room(sc) > 500:
        _add_stvo(sc, 3122.0, -7810.2, 200.0, code="Z350")
        _add_stvo(sc, 3058.0, -7848.0, 20.0, code="Z205")
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(3056.0, -7852.0), (3072.0, -7846.0)], height=1.05, width=0.75, seed=441)
        except Exception:
            pass
    # Kirchplatz curbside cars (away from Tram 4 car & platforms) + KVG bollards + bike racks
    _place_parked_cars(sc, [
        (3163.05, -7782.37, 105.0, "sedan", (54, 64, 80)),
        (3154.0, -7778.0, 75.0, "wagon", (178, 182, 188)),
        (3158.0, -7771.07, 105.0, "van", (218, 220, 222)),
    ])
    sp = _clear_spot(sc, 3145.0, -7818.0, pad=0.9, r_try=2.8)
    if sp:
        _add_bike_rack(sc, sp[0], sp[1], yaw_deg=65.0, hoops=2)

    for (bx, bz) in [(3100.0, -7828.0), (3106.0, -7826.0), (3112.0, -7823.5), (3138.0, -7815.0), (3144.0, -7812.5),
                     (3070.0, -7836.0), (3065.0, -7832.0), (3152.0, -7807.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.35, r_try=1.5)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (3060.0, -7843.0, "linden", 1.06, 15.0),
        (3144.0, -7798.0, "oak", 1.12, 155.0),
        (3168.0, -8032.0, "linden", 1.02, 45.0),
        (3040.0, -8028.0, "linden", 1.06, 115.0),
        (3136.0, -8012.0, "oak", 1.10, 185.0),
    ])


def _details_east_mid_n(sc, sb, tree_cands):
    # East North / Harleshaeuser commercial quarter (block [3175,3350] x [-8050,-7750])
    if _room(sc) > 900:
        for (px, pz, pyaw, by) in [(3225.9, -7814.3, 35.0, None), (3211.4, -7879.4, 145.0, None), (3310.0, -7938.0, 85.0, None)]:
            sp = _clear_spot(sc, px, pz, pad=0.7, r_try=1.8)
            if sp:
                try:
                    furniture_de.add_nvv_stop_pylon(sc, sp, yaw=math.radians(pyaw), base_y=(sc.ground_y(*sp) - 0.02))
                except Exception:
                    pass
    # Harleshaeuser ground shelter near pole
    if _room(sc) > 800:
        sp = _clear_spot(sc, 3220.0, -7866.0, pad=1.6, r_try=3.5)
        if sp:
            try:
                props.add_bus_shelter(sc, sp, yaw=math.radians(-65.0), bays=2, style="de_glass_dark")
            except Exception:
                pass
    if _room(sc) > 650:
        for (px, pz, pyaw) in [(3220.0, -7798.0, 195.0), (3264.0, -7806.0, 25.0), (3218.0, -7946.0, 115.0)]:
            sp = _clear_spot(sc, px, pz, pad=1.0, r_try=2.2)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    for (bx, bz) in [(3222.0, -7808.0), (3230.0, -7806.0), (3208.0, -7874.0), (3220.0, -7872.0), (3274.0, -7802.0), (3282.0, -7800.0)]:
        if _room(sc) > 60:
            sp = _clear_spot(sc, bx, bz, pad=0.3, r_try=1.4)
            if sp:
                _add_fast_bollard(sc, sp[0], sp[1])
    for (bx, bz) in [(3226.0, -7802.0), (3236.0, -7800.0), (3212.0, -7870.0), (3276.0, -7798.0), (3204.0, -7894.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.35, r_try=1.5)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 3238.0, -7812.0, pad=0.8, r_try=2.6)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=20.0, hoops=2)
        sp2 = _clear_spot(sc, 3218.0, -7888.0, pad=0.8, r_try=2.6)
        if sp2:
            _add_bike_rack(sc, sp2[0], sp2[1], yaw_deg=115.0, hoops=2)
    _add_safe_street_lamps(sc, [(3196.0, -7796.0), (3240.0, -7796.0), (3285.0, -7779.0), (3322.0, -7768.0)], spacing=38.0, height=8.0)
    _add_safe_street_lamps(sc, [(3228.0, -7818.0), (3224.0, -7858.0), (3214.0, -7892.0), (3210.0, -7924.0), (3230.0, -8008.0)], spacing=40.0, height=8.0)
    _add_safe_crosswalk(sc, (3228.0, -7808.0), (3242.0, -7803.0), width=3.2)
    _add_safe_crosswalk(sc, (3232.0, -7904.0), (3248.0, -7898.0), width=3.2)
    if _room(sc) > 500:
        _add_stvo(sc, 3226.0, -7805.0, 20.0, code="Z205")
        _add_stvo(sc, 3230.0, -7898.0, 195.0, code="Z205")
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(3242.0, -7800.0), (3258.0, -7796.0)], height=1.0, width=0.72, seed=442)
        except Exception:
            pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(3294.0, -8008.0), (3312.0, -8002.0)], height=1.02, width=0.74, seed=445)
        except Exception:
            pass
    for (bx, bz, byaw) in [(3262.0, -7786.0, 25.0), (3232.0, -7856.0, 115.0), (3284.0, -7938.0, 205.0)]:
        if _room(sc) > 300:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    _place_parked_cars(sc, [
        # Harleshaeuser Strasse commercial spine
        (3221.0, -7858.4, 105.0, "wagon", (166, 170, 176)),
        (3223.0, -7897.9, 135.0, "sedan", (52, 62, 78)),
        (3217.0, -7834.2, 90.0, "van", (220, 222, 224)),
        # Zentgrafenstrasse east
        (3193.0, -7773.0, 0.0, "sedan", (146, 42, 38)),
        (3225.0, -7823.0, 120.0, "wagon", (38, 44, 52)),
        (3231.0, -7803.0, 30.0, "sedan", (178, 182, 188)),
    ])
    tree_cands.extend([
        (3192.0, -7794.0, "linden", 1.06, 225.0),
        (3234.0, -7792.0, "linden", 1.02, 295.0),
        (3272.0, -7782.0, "birch", 1.04, 25.0),
        (3308.0, -7768.0, "linden", 1.08, 95.0),
        (3230.0, -7836.0, "linden", 1.06, 165.0),
        (3262.0, -7888.0, "oak", 1.14, 235.0),
        (3195.0, -7912.0, "linden", 1.04, 305.0),
        (3236.0, -8005.0, "linden", 1.02, 45.0),
        (3180.0, -8068.0, "linden", 1.06, 115.0),
        (3295.0, -7960.0, "birch", 1.02, 185.0),
        (3318.0, -8038.0, "linden", 1.04, 255.0),
    ])


def _details_zentrum_sw(sc, sb, tree_cands):
    # West village lanes / Weimersgasse / Oberbinge / Wahlersaeuser (block [2720,2900] x [-7750,-7400])
    _add_safe_street_lamps(sc, [(2750.0, -7704.0), (2812.0, -7692.0), (2874.0, -7680.0), (2892.0, -7626.0)], spacing=42.0, height=7.8)
    _add_safe_street_lamps(sc, [(2754.0, -7536.0), (2790.0, -7498.0), (2860.0, -7466.0), (2884.0, -7436.0)], spacing=44.0, height=7.8)
    _add_safe_street_lamps(sc, [(2832.0, -7664.0), (2846.0, -7586.0), (2812.0, -7428.0)], spacing=46.0, height=7.8)
    _add_safe_crosswalk(sc, (2806.0, -7700.0), (2808.0, -7684.0), width=2.8)
    if _room(sc) > 500:
        _add_stvo(sc, 2824.0, -7688.0, 250.0, code="Z205")
        _add_stvo(sc, 2852.0, -7510.0, 80.0, code="Z274-30")
    for (bx, bz, byaw) in [(2796.0, -7694.0, 20.0), (2862.0, -7544.0, 100.0), (2772.0, -7472.0, 190.0), (2878.0, -7652.0, 280.0)]:
        if _room(sc) > 300:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 650:
        for (px, pz, pyaw) in [(2872.0, -7686.0, 15.0), (2820.0, -7560.0, 195.0)]:
            sp = _clear_spot(sc, px, pz, pad=1.0, r_try=2.5)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(2738.0, -7612.0), (2752.0, -7604.0)], height=1.02, width=0.72, seed=424)
        except Exception:
            pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(2822.0, -7442.0), (2844.0, -7436.0)], height=1.05, width=0.76, seed=425)
        except Exception:
            pass
    if _room(sc) > 700:
        sp = _clear_spot(sc, 2874.0, -7628.0, pad=0.7, r_try=2.5)
        if sp:
            try:
                furniture_de.add_deutsche_post_box(sc, sp, yaw=math.radians(15.0))
            except Exception:
                pass
    _place_parked_cars(sc, [
        (2816.0, -7614.0, 0.0, "wagon", (72, 82, 96)),
        (2813.9, -7602.2, 15.0, "sedan", (176, 180, 186)),
        (2835.0, -7681.0, 0.0, "sedan", (148, 42, 38)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2822.0, -7606.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=15.0, hoops=2)
    for (bx, bz) in [(2822.0, -7608.0), (2808.0, -7612.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (2872.0, -7610.0, "oak", 1.12, 25.0),
        (2818.0, -7676.0, "linden", 1.04, 95.0),
        (2762.0, -7632.0, "linden", 1.02, 165.0),
        (2846.0, -7570.0, "linden", 1.06, 235.0),
        (2764.0, -7486.0, "oak", 1.10, 305.0),
        (2866.0, -7476.0, "linden", 1.04, 15.0),
        (2812.0, -7426.0, "linden", 1.02, 85.0),
    ])


def _details_zentrum_s(sc, sb, tree_cands):
    # Village core east / Wahlersaeuser / Turnhalle Grundschule / VfL Kassel (block [2900,3160] x [-7750,-7400])
    _add_safe_street_lamps(sc, [(2946.0, -7726.0), (2982.0, -7712.0), (3034.0, -7724.0), (3096.0, -7738.0)], spacing=42.0, height=7.8)
    _add_safe_street_lamps(sc, [(2968.0, -7636.0), (2964.0, -7602.0), (2968.0, -7562.0), (2976.0, -7520.0)], spacing=40.0, height=7.8)
    _add_safe_street_lamps(sc, [(3046.0, -7672.0), (3096.0, -7672.0), (3140.0, -7666.0)], spacing=44.0, height=7.8)
    _add_safe_street_lamps(sc, [(3112.0, -7620.0), (3106.0, -7556.0), (3124.0, -7500.0), (3130.0, -7442.0)], spacing=46.0, height=7.8)
    # real zebra crossing at (2964.1,-7602.9) across Wahlersaeuser
    _add_safe_crosswalk(sc, (2953.0, -7600.0), (2978.0, -7605.0), width=3.0)
    _add_safe_crosswalk(sc, (2994.0, -7666.0), (3012.0, -7661.0), width=3.0)
    if _room(sc) > 500:
        _add_stvo(sc, 2978.0, -7608.0, 260.0, code="Z205")
        _add_stvo(sc, 2952.0, -7650.0, 80.0, code="Z274-30")
        _add_stvo(sc, 3040.0, -7718.0, 15.0, code="Z205")
    for (bx, bz, byaw) in [(2958.0, -7624.0, 15.0), (2970.0, -7650.0, 190.0), (2925.0, -7560.0, 100.0), (2988.0, -7482.0, 260.0), (3138.0, -7728.0, 35.0)]:
        if _room(sc) > 300:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 650:
        for (px, pz, pyaw) in [(2960.0, -7636.0, 15.0), (2984.0, -7556.0, 195.0), (3056.0, -7718.0, 85.0)]:
            sp = _clear_spot(sc, px, pz, pad=1.0, r_try=2.5)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(2952.0, -7616.0), (2956.0, -7628.0)], height=1.0, width=0.75, seed=426)
        except Exception:
            pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(3006.0, -7678.0), (3024.0, -7674.0)], height=1.05, width=0.78, seed=427)
        except Exception:
            pass
    if _room(sc) > 700:
        sp = _clear_spot(sc, 2996.0, -7590.0, pad=0.7, r_try=2.5)
        if sp:
            try:
                furniture_de.add_deutsche_post_box(sc, sp, yaw=math.radians(15.0))
            except Exception:
                pass
    # Wahlershaeuser Strasse foreground curbside cars (visible in comparison_00..04) + VfL / Turnhalle cars
    _place_parked_cars(sc, [
        (2934.0, -7601.0, 0.0, "sedan", (54, 64, 80)),
        (2946.0, -7615.0, 0.0, "wagon", (184, 188, 194)),
        (2938.0, -7617.0, 0.0, "van", (218, 220, 222)),
        (3084.0, -7571.9, 120.0, "sedan", (146, 42, 38)),
        (3093.2, -7569.8, 0.0, "wagon", (172, 176, 182)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2962.0, -7608.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=15.0, hoops=2)
        sp2 = _clear_spot(sc, 3088.0, -7564.0, pad=0.8, r_try=2.5)
        if sp2:
            _add_bike_rack(sc, sp2[0], sp2[1], yaw_deg=75.0, hoops=2)
    for (bx, bz) in [(2956.0, -7608.0), (2972.0, -7612.0), (2948.0, -7624.0), (3078.0, -7568.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    # --- Wahlersaeuser / Rosskatenien commons (open lawn between Wahlersaeuser Str. & apartments) ---
    # Historic commons garden kiosk / pump house with clay hip roof & green awning
    ksp = _clear_spot(sc, 2941.0, -7627.2, pad=1.2, r_try=2.2)
    if ksp:
        try:
            _add_commons_kiosk(sc, ksp[0], ksp[1], yaw_deg=-22.0)
        except Exception:
            pass
    # Cobbled garden walkways threading the lawn between bench(es), kiosk and nearby curbs
    try:
        _add_cobble_path(sc, [(2928.0, -7627.0), (2937.0, -7626.5), (2942.0, -7625.2), (2948.0, -7619.8)], width=1.25)
        _add_cobble_path(sc, [(2944.5, -7633.2), (2938.0, -7632.6), (2933.5, -7630.6)], width=1.15)
        _add_cobble_path(sc, [(2951.0, -7638.5), (2946.0, -7633.8), (2944.5, -7633.2)], width=1.15)
    except Exception:
        pass
    # Park benches facing the open lawn & kiosk
    for (bx, bz, byaw) in [(2946.0, -7622.0, 32.0), (2934.0, -7620.5, 12.0), (2949.0, -7632.0, 205.0)]:
        sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.6)
        if sp:
            _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    # Low privet hedges along garden-plot border
    try:
        _add_compact_hedge(sc, [(2928.0, -7636.0), (2934.0, -7637.5), (2940.0, -7639.0)], height=0.95, width=0.68, seed=428)
    except Exception:
        pass
    try:
        _add_compact_hedge(sc, [(2952.0, -7640.0), (2956.0, -7633.0)], height=0.92, width=0.66, seed=429)
    except Exception:
        pass
    # Two cultivated garden plots (dark mulched soil beds with gravel edging) on the commons lawn
    try:
        _emit_lawn_patch(sc, 2935.5, 2944.5, -7637.2, -7634.0, mat="SoilMulchDE", lift=0.040, cell=1.8)
        _emit_lawn_patch(sc, 2918.5, 2927.0, -7630.2, -7627.4, mat="SoilMulchDE", lift=0.040, cell=1.8)
    except Exception:
        pass
    sp_p = _clear_spot(sc, 2939.5, -7635.4, pad=1.0, r_try=2.6)
    if sp_p:
        try:
            furniture_de.add_hex_concrete_planter(sc, sp_p, yaw=math.radians(18.0), with_shrub=True, seed=631)
        except Exception:
            pass
    tree_cands.extend([
        # broadleaf horse-chestnut / oak cluster lining the commons lawn (foregrounds of commons_02..05)
        (2944.5, -7634.5, "oak", 1.06, 15.0),
        (2933.5, -7632.0, "oak", 1.10, 80.0),
        (2918.0, -7632.0, "oak", 1.10, 140.0),
        (2927.0, -7642.0, "oak", 1.08, 200.0),
        (2906.0, -7642.0, "oak", 1.08, 260.0),
        (2974.0, -7644.0, "linden", 1.04, 15.0),
        (2952.0, -7578.0, "linden", 1.02, 85.0),
        (2946.0, -7540.0, "oak", 1.10, 155.0),
        (2992.0, -7548.0, "linden", 1.06, 225.0),
        (2944.0, -7694.0, "linden", 1.04, 295.0),
        (3054.0, -7696.0, "oak", 1.10, 25.0),
        (3130.0, -7602.0, "linden", 1.02, 95.0),
        (3144.0, -7480.0, "linden", 1.04, 165.0),
        (3036.0, -7462.0, "linden", 1.02, 235.0),
    ])




# ---------------------------------------------------------------------------
# Hero static articulated KVG Kassel Tram 4 car (along Track A at Kirche Kirchditmold stop)
# ---------------------------------------------------------------------------

def _add_kvg_tram4_car(sc: MapScene, s0: float = 80.0, Ltot: float = 24.0, shift: float = 0.38):
    """Sculpted modern Kassel KVG Tram 4 (Bombardier-style low-floor 3-module articulated car):
    smooth curved aerodynamic wrap-around cab nose, individual framed side window bays with mullion pillars,
    large legible LED '4 MATTENBERG' destination header, split-leaf KVG doors, detailed bogie trucks/axles/wheelsets,
    roof HVAC pods with cooling grilles, carbon/steel pantograph contacting catenary wire."""
    r27 = r24 = None
    for rail in _RAILS_DATA:
        if int(rail.get("kind", 0)) != 0:
            continue
        pts = rail.get("pts") or []
        if len(pts) == 23 and abs(float(pts[0][0]) - 3133.9) < 1.0 and abs(float(pts[-1][0]) - 3027.8) < 1.0:
            r27 = pts
        elif len(pts) == 13 and abs(float(pts[0][0]) - 3186.8) < 1.0 and abs(float(pts[-1][0]) - 3133.9) < 1.0:
            r24 = pts
    if r27 is None or r24 is None:
        cl_pts = [
            (3027.8, 210.46, -7855.3), (3032.8, 210.28, -7854.0), (3037.5, 210.16, -7852.3), (3042.5, 209.98, -7850.3),
            (3047.6, 209.80, -7848.3), (3052.7, 209.62, -7846.3), (3057.7, 209.40, -7844.3), (3062.8, 209.20, -7842.3),
            (3067.9, 209.02, -7840.3), (3073.0, 208.85, -7838.3), (3078.0, 208.70, -7836.3), (3083.1, 208.51, -7834.3),
            (3088.2, 208.32, -7832.3), (3093.2, 208.12, -7830.4), (3098.3, 207.96, -7828.4), (3103.4, 207.82, -7826.3),
            (3108.5, 207.68, -7824.2), (3113.6, 207.52, -7822.1), (3118.7, 207.38, -7819.9), (3123.7, 207.18, -7817.7),
            (3128.8, 207.01, -7815.5), (3133.9, 206.82, -7813.3),
        ]
    else:
        cl = []
        for p in list(reversed(r27)) + list(reversed(r24))[1:]:
            pt = (float(p[0]), float(p[1]), float(p[2]))
            if not cl or math.hypot(pt[0] - cl[-1][0], pt[2] - cl[-1][2]) > 0.2:
                cl.append(pt)
        cl_pts = cl
    cl = cl_pts
    cum = [0.0]
    for i in range(1, len(cl)):
        cum.append(cum[-1] + math.hypot(cl[i][0] - cl[i - 1][0], cl[i][2] - cl[i - 1][2]))
    total = cum[-1]

    def interp(s):
        s = max(0.0, min(total, float(s)))
        for i in range(len(cl) - 1):
            if cum[i] <= s <= cum[i + 1]:
                d = cum[i + 1] - cum[i] or 1e-9
                t = (s - cum[i]) / d
                x = cl[i][0] + (cl[i + 1][0] - cl[i][0]) * t
                y = cl[i][1] + (cl[i + 1][1] - cl[i][1]) * t
                z = cl[i][2] + (cl[i + 1][2] - cl[i][2]) * t
                tx = cl[i + 1][0] - cl[i][0]
                tz = cl[i + 1][2] - cl[i][2]
                L = math.hypot(tx, tz) or 1.0
                return x, y, z, tx / L, tz / L
        x, y, z = cl[-1]
        tx = cl[-1][0] - cl[-2][0]; tz = cl[-1][2] - cl[-2][2]
        L = math.hypot(tx, tz) or 1.0
        return x, y, z, tx / L, tz / L

    def frame_at(s, w, dy):
        x, y, z, tx, tz = interp(s)
        nx, nz = -tz, tx
        return (x + nx * (shift + w), y + dy, z + nz * (shift + w))

    halfw = 1.16
    # 3 modules along s: [front cab, bellows, center, bellows, rear cab]
    segs = [
        ("cab_front", s0 + 0.0, s0 + 7.4),
        ("bellows", s0 + 7.4, s0 + 8.05),
        ("center", s0 + 8.05, s0 + 15.95),
        ("bellows", s0 + 15.95, s0 + 16.6),
        ("cab_rear", s0 + 16.6, s0 + Ltot),
    ]
    # vertical profile above rail/ground
    y_floor = 0.30
    y_belt = 1.18
    y_win0 = 1.44
    y_win1 = 2.64
    y_eave = 2.94
    y_roof = 3.22

    def add_side_quad(sa, sb, y0, y1, w, mat, nsign, uv_scale=0.5, smooth=False):
        # Subdivide long quads every ~1.1m so every panel follows the curved track polyline & kinks
        # (single 8m chords bulged past curved glass/gaskets and caused dark poke-through patches).
        nseg = max(1, int(math.ceil(abs(sb - sa) / 1.10)))
        for k_ in range(nseg):
            qa = sa + (sb - sa) * k_ / nseg
            qb = sa + (sb - sa) * (k_ + 1) / nseg
            _, _, _, tx, tz = interp((qa + qb) * 0.5)
            nx, nz = -tz, tx
            wn = (nx * nsign, 0.0, nz * nsign)
            p0 = frame_at(qa, w, y0)
            p1 = frame_at(qb, w, y0)
            p2 = frame_at(qb, w, y1)
            p3 = frame_at(qa, w, y1)
            _quad_world(sc, [p0, p1, p2, p3], mat, want_normal=wn, uv_scale=uv_scale, smooth=smooth)

    def add_end_quad(s, y0, y1, mat="TramKVGWhiteDE", wscale=1.0, nsign=1.0):
        _, _, _, tx, tz = interp(s)
        wn = (tx * nsign, 0.0, tz * nsign)
        p0 = frame_at(s, -halfw * wscale, y0)
        p1 = frame_at(s, halfw * wscale, y0)
        p2 = frame_at(s, halfw * wscale, y1)
        p3 = frame_at(s, -halfw * wscale, y1)
        _quad_world(sc, [p0, p1, p2, p3], mat, want_normal=wn, uv_scale=0.5)

    def add_roof_strip(sa, sb, mat="TramDarkRoofDE", inset=0.0, y_off=0.0):
        nseg = max(1, int(math.ceil(abs(sb - sa) / 1.60)))
        for k_ in range(nseg):
            qa = sa + (sb - sa) * k_ / nseg
            qb = sa + (sb - sa) * (k_ + 1) / nseg
            p0 = frame_at(qa, -halfw + inset, y_roof + y_off)
            p1 = frame_at(qb, -halfw + inset, y_roof + y_off)
            p2 = frame_at(qb, halfw - inset, y_roof + y_off)
            p3 = frame_at(qa, halfw - inset, y_roof + y_off)
            _quad_world(sc, [p0, p1, p2, p3], mat, force_up=True, uv_scale=0.5)

    # 1) Outer shell: bowed sides (3-strip gentle belly curve), white upper body & green lower skirt
    for kind, sa, sb in segs:
        if kind == "bellows":
            for (ya, yb, ins, mat) in ((0.32, 3.06, 0.10, "plinth_dark_de"),
                                        (1.04, 1.20, 0.01, "TramChromeDE"),
                                        (2.04, 2.20, 0.01, "TramChromeDE")):
                for sgn in (-1.0, 1.0):
                    add_side_quad(sa, sb, ya, yb, (halfw - ins) * sgn, mat, sgn)
            add_roof_strip(sa, sb, "TramDarkRoofDE", inset=0.10, y_off=-0.10)
            continue
        for sgn in (-1.0, 1.0):
            # lower green skirt band with subtle curved tuck at bottom
            add_side_quad(sa, sb, 0.12, y_floor, (halfw - 0.07) * sgn, "TramDarkRoofDE", sgn)
            add_side_quad(sa, sb, y_floor, 0.78, (halfw - 0.015) * sgn, "TramKVGGreenDE", sgn)
            add_side_quad(sa, sb, 0.78, y_belt, halfw * sgn, "TramKVGGreenDE", sgn)
            # white upper body (slight tumblehome curve toward roof)
            add_side_quad(sa, sb, y_belt, y_win1, halfw * sgn, "TramKVGWhiteDE", sgn)
            add_side_quad(sa, sb, y_win1, y_eave, (halfw - 0.015) * sgn, "TramKVGWhiteDE", sgn)
            add_side_quad(sa, sb, y_eave, y_roof, (halfw - 0.055) * sgn, "TramKVGWhiteDE", sgn)
            # KVG red accent belt stripe
            add_side_quad(sa, sb, y_belt + 0.01, y_belt + 0.14, (halfw + 0.012) * sgn, "TramKVGRedDE", sgn)
        if kind != "cab_front":
            add_end_quad(sa, y_floor, y_roof, mat="plinth_dark_de", nsign=-1.0)
        if kind != "cab_rear":
            add_end_quad(sb, y_floor, y_roof, mat="plinth_dark_de", nsign=1.0)
        add_roof_strip(sa, sb, "TramDarkRoofDE", inset=0.06)

    # 2) Individual framed side window bays & split-leaf KVG doors (no continuous black band!)
    for kind, sa, sb in segs:
        if kind == "bellows":
            continue
        # KVG double-leaf doors: positioned near module ends like real Kassel Tram 4
        door_specs = []
        if kind == "center":
            door_specs = [(sa + 1.35, 1.32), (sb - 1.35, 1.32)]
        elif kind == "cab_front":
            door_specs = [(sa + 4.85, 1.30)]
        elif kind == "cab_rear":
            door_specs = [(sb - 4.85, 1.30)]
        # collect window bay intervals excluding door spans
        span_edges = [sa + 0.24]
        for dsc, dsw in door_specs:
            span_edges.append(dsc - dsw * 0.5 - 0.10)
            span_edges.append(dsc + dsw * 0.5 + 0.10)
        span_edges.append(sb - 0.24)
        bays = []
        for k in range(0, len(span_edges), 2):
            a, b = span_edges[k], span_edges[k + 1]
            if b - a < 0.24:
                continue
            # split each window zone into individual framed panes (1.12-1.32m wide, 0.14m pillars);
            # narrow zones beside doors become slim single panes so no dark shell gap remains.
            nw = max(1, int(round((b - a) / 1.42)))
            w_each = (b - a - (nw - 1) * 0.16) / nw
            for wi in range(nw):
                pa = a + wi * (w_each + 0.16)
                pb = pa + w_each
                bays.append((pa, pb))
        # Emit individual glass panes with rounded frame border + rubber seal + 3-band sky-reflection gradient.
        # All 3 gradient bands share ONE depth plane (non-overlapping y ranges) and sit 20mm proud of the dark gasket
        # so there is zero z-fighting at 40-60m (Dawn/LateAfternoon) and no floating highlight rectangles.
        for bi, (pa, pb) in enumerate(bays):
            for sgn in (-1.0, 1.0):
                w_glass = (halfw + 0.040) * sgn
                # outer dark rubber frame/gasket (20mm behind glass)
                add_side_quad(pa - 0.045, pb + 0.045, y_win0 - 0.045, y_win1 + 0.045, (halfw + 0.020) * sgn, "plinth_dark_de", sgn)
                # 3-band reflective glass: dark interior lower 42%, cool mid 36%, bright sky glaze upper 22%
                y_h1 = y_win0 + (y_win1 - y_win0) * 0.42
                y_h2 = y_win0 + (y_win1 - y_win0) * 0.76
                add_side_quad(pa, pb, y_win0, y_h1, w_glass, "TramGlassDE", sgn)
                add_side_quad(pa, pb, y_h1, y_h2, w_glass, "TramGlassMidDE", sgn)
                add_side_quad(pa, pb, y_h2, y_win1, w_glass, "TramGlassSheenDE", sgn)
                # slim white inner sash frame border (top & bottom rails, 8mm proud of glass)
                add_side_quad(pa - 0.02, pb + 0.02, y_win0 - 0.08, y_win0 - 0.01, (halfw + 0.048) * sgn, "TramKVGWhiteDE", sgn)
                add_side_quad(pa - 0.02, pb + 0.02, y_win1 + 0.01, y_win1 + 0.08, (halfw + 0.048) * sgn, "TramKVGWhiteDE", sgn)
        # Doors: split-leaf green surround + tall glazed panels + chrome center seam + red hazard cues + step threshold
        for dsc, dsw in door_specs:
            for sgn in (-1.0, 1.0):
                # green outer door surround
                add_side_quad(dsc - dsw * 0.5 - 0.07, dsc + dsw * 0.5 + 0.07, y_floor - 0.04, y_eave - 0.04, (halfw + 0.028) * sgn, "TramKVGGreenDE", sgn)
                # two door leaves glass (left & right leaf separated by 0.04m center pillar) with 3-band sky reflection
                w_dglass = (halfw + 0.044) * sgn
                for leaf_sgn in (-1.0, 1.0):
                    la = dsc + leaf_sgn * 0.035
                    lb = dsc + leaf_sgn * (dsw * 0.5 + 0.01)
                    add_side_quad(min(la, lb), max(la, lb), 1.16, 1.92, w_dglass, "TramGlassDE", sgn)
                    add_side_quad(min(la, lb), max(la, lb), 1.92, 2.38, w_dglass, "TramGlassMidDE", sgn)
                    add_side_quad(min(la, lb), max(la, lb), 2.38, 2.60, w_dglass, "TramGlassSheenDE", sgn)
                # center chrome seam + dark rubber gasket (10mm proud of door glass)
                add_side_quad(dsc - 0.045, dsc + 0.045, y_floor, y_eave - 0.06, (halfw + 0.056) * sgn, "TramChromeDE", sgn)
                add_side_quad(dsc - 0.012, dsc + 0.012, y_floor + 0.04, y_eave - 0.10, (halfw + 0.062) * sgn, "plinth_dark_de", sgn)
                # red door-edge warning cues + yellow bottom threshold step
                add_side_quad(dsc - dsw * 0.5 - 0.09, dsc - dsw * 0.5 - 0.02, y_floor + 0.02, y_eave - 0.08, (halfw + 0.058) * sgn, "TramKVGRedDE", sgn)
                add_side_quad(dsc + dsw * 0.5 + 0.02, dsc + dsw * 0.5 + 0.09, y_floor + 0.02, y_eave - 0.08, (halfw + 0.058) * sgn, "TramKVGRedDE", sgn)
                add_side_quad(dsc - dsw * 0.5, dsc + dsw * 0.5, y_floor - 0.06, y_floor + 0.03, (halfw + 0.050) * sgn, "PlatformTactileYellowDE", sgn)
                # pushbutton dots / door indicator (small bright white/green patch)
                add_side_quad(dsc - dsw * 0.5 - 0.06, dsc - dsw * 0.5 - 0.015, 1.45, 1.62, (halfw + 0.060) * sgn, "TramLightWhiteDE", sgn)

    # 3) Sculpted curved Bombardier-style cab noses at front (s0) and rear (s0 + Ltot)
    for (s_end, s_out, nsign, is_front) in ((s0, -1.0, -1.0, True), (s0 + Ltot, 1.0, 1.0, False)):
        _, _, _, tx, tz = interp(s_end)
        nx, nz = -tz, tx
        wn = (tx * nsign, 0.0, tz * nsign)
        nx_s, nz_s = nx, nz

        def w_pt(s_off_cm, lat, y):  # s_off_cm is offset from s_end in cm along track direction s_out
            return frame_at(s_end + s_out * (s_off_cm * 0.01), lat, y)

        # Cross-section profile: 6 smooth stations from aft cab shoulder -> rounded nose tip -> curved chin
        st_defs = [
            # (ds_m along s_out from s_end, w_at_belt, w_at_roof, w_at_bottom, y_roof, y_belt, y_bottom)
            (0.00, 1.16, 0.82, 1.04, 2.94, 1.20, 0.30),   # cab shoulder join
            (0.18, 1.14, 0.84, 1.02, 2.89, 1.19, 0.28),   # start of curved corner
            (0.36, 1.08, 0.81, 0.96, 2.82, 1.17, 0.26),   # upper cheek curve
            (0.50, 0.98, 0.76, 0.88, 2.74, 1.14, 0.24),   # rounded cheek
            (0.62, 0.84, 0.68, 0.76, 2.66, 1.11, 0.22),   # front corner curve (tucks behind fascia)
            (0.72, 0.62, 0.52, 0.56, 2.56, 1.08, 0.20),   # rounded nose tip shoulder
        ]
        # For each station, build smooth outer shell: green lower fairing, white mid band, red belt stripe, upper glass/frame
        for si in range(len(st_defs) - 1):
            d0, wb0, wr0, wbot0, yr0, ybl0, ybt0 = st_defs[si]
            d1, wb1, wr1, wbot1, yr1, ybl1, ybt1 = st_defs[si + 1]
            # For each side sgn (-1, +1)
            for sgn in (-1.0, 1.0):
                # compute world points at station 0 & 1 for the curved side & wrap-inward front
                p0_bot_out = w_pt(d0 * 100, sgn * wbot0, ybt0)
                p0_bot = w_pt(d0 * 100, sgn * (wb0 * 0.96), ybt0 + 0.30)
                p0_belt = w_pt(d0 * 100, sgn * wb0, ybl0)
                p0_eave = w_pt(d0 * 100, sgn * (wr0 + 0.05), yr0)
                p0_roof = w_pt(d0 * 100, sgn * wr0, yr0 + (0.28 if si == 0 else 0.14))
                p1_bot_out = w_pt(d1 * 100, sgn * wbot1, ybt1)
                p1_bot = w_pt(d1 * 100, sgn * (wb1 * 0.96), ybt1 + 0.30)
                p1_belt = w_pt(d1 * 100, sgn * wb1, ybl1)
                p1_eave = w_pt(d1 * 100, sgn * (wr1 + 0.05), yr1)
                p1_roof = w_pt(d1 * 100, sgn * wr1, yr1 + 0.12)
                # outward-ish normal blends forward direction and side direction as we approach the nose tip
                fwd_frac = min(1.0, (d0 + d1) * 0.5 / 0.95)
                wn_seg = (tx * s_out * fwd_frac * 0.85 + nx_s * sgn * (1.0 - fwd_frac * 0.85),
                          0.0,
                          tz * s_out * fwd_frac * 0.85 + nz_s * sgn * (1.0 - fwd_frac * 0.85))
                # lower red/green bumper fairing (curved): crisp red skirt lower lip + KVG green mid fairing
                _quad_world(sc, [p0_bot_out, p1_bot_out, p1_bot, p0_bot], "TramKVGRedDE" if si >= 3 else "TramKVGGreenDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                # white mid body (belt to eave) — smooth shaded curved fibreglass corner
                _quad_world(sc, [p0_bot, p1_bot, p1_belt, p0_belt], "TramKVGGreenDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                y_g0, y_g1 = 1.50, 2.70
                if si <= 4:
                    # curved wrap-around cab corner glass sits PROUD of the white fibreglass shell
                    # (follows the wall slope from belt width to eave width + 0.035m outward)
                    def _lat_at(d_, wb_, wr_, yr_, ybl_, y_, proud=0.0):
                        tt_ = max(0.0, min(1.0, (y_ - ybl_) / max(0.05, yr_ - ybl_)))
                        return wb_ + (wr_ + 0.05 - wb_) * tt_ + proud
                    # white shell strips above / below glass band
                    _quad_world(sc, [p0_belt, p1_belt,
                                     w_pt(d1 * 100, sgn * _lat_at(d1, wb1, wr1, yr1, ybl1, y_g0), y_g0),
                                     w_pt(d0 * 100, sgn * _lat_at(d0, wb0, wr0, yr0, ybl0, y_g0), y_g0)],
                                "TramKVGWhiteDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                    _quad_world(sc, [w_pt(d0 * 100, sgn * _lat_at(d0, wb0, wr0, yr0, ybl0, y_g1), y_g1),
                                     w_pt(d1 * 100, sgn * _lat_at(d1, wb1, wr1, yr1, ybl1, y_g1), y_g1),
                                     p1_eave, p0_eave],
                                "TramKVGWhiteDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                    # 3-band sky-reflective corner glass (dark interior -> cool mid -> bright sheen)
                    y_b1, y_b2 = 2.02, 2.42
                    for (ya_, yb_, gm_) in ((y_g0, y_b1, "TramGlassDE"), (y_b1, y_b2, "TramGlassMidDE"), (y_b2, y_g1, "TramGlassSheenDE")):
                        _quad_world(sc, [
                            w_pt(d0 * 100, sgn * _lat_at(d0, wb0, wr0, yr0, ybl0, ya_, 0.035), ya_),
                            w_pt(d1 * 100, sgn * _lat_at(d1, wb1, wr1, yr1, ybl1, ya_, 0.035), ya_),
                            w_pt(d1 * 100, sgn * _lat_at(d1, wb1, wr1, yr1, ybl1, yb_, 0.035), yb_),
                            w_pt(d0 * 100, sgn * _lat_at(d0, wb0, wr0, yr0, ybl0, yb_, 0.035), yb_),
                        ], gm_, want_normal=wn_seg, uv_scale=0.5, smooth=True)
                    # slim white corner A-pillar frame ONLY at the rear cab shoulder (si==0)
                    if si == 0:
                        # slim A-pillar trim flush with glass (0.036) and 60mm wide -> no protruding white fin
                        _quad_world(sc, [w_pt(d0 * 100, sgn * (_lat_at(d0, wb0, wr0, yr0, ybl0, y_g1, 0.036)), y_g1),
                                         w_pt(d0 * 100, sgn * (_lat_at(d0, wb0, wr0, yr0, ybl0, y_g1, 0.036) - 0.060), y_g1),
                                         w_pt(d0 * 100, sgn * (_lat_at(d0, wb0, wr0, yr0, ybl0, y_g0, 0.036) - 0.060), y_g0),
                                         w_pt(d0 * 100, sgn * (_lat_at(d0, wb0, wr0, yr0, ybl0, y_g0, 0.036)), y_g0)],
                                    "TramKVGWhiteDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                else:
                    _quad_world(sc, [p0_belt, p1_belt, p1_eave, p0_eave], "TramKVGWhiteDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                # red accent stripe wrapping around nose belt
                ybl0_a = ybl0 + 0.02; ybl0_b = ybl0 + 0.15
                ybl1_a = ybl1 + 0.02; ybl1_b = ybl1 + 0.15
                _quad_world(sc, [w_pt(d0 * 100, sgn * (wb0 + 0.015), ybl0_a), w_pt(d1 * 100, sgn * (wb1 + 0.015), ybl1_a),
                                 w_pt(d1 * 100, sgn * (wb1 + 0.015), ybl1_b), w_pt(d0 * 100, sgn * (wb0 + 0.015), ybl0_b)],
                            "TramKVGRedDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)
                # white roof shoulder with gentle aero dome curve
                _quad_world(sc, [p0_roof, p1_roof, p1_eave, p0_eave], "TramKVGWhiteDE", want_normal=wn_seg, uv_scale=0.5, smooth=True)

        # Front nose fascia (facing forward along s_out) with 5-segment wrap-around panoramic sky-reflective windshield + big LED display
        s_tip = s_end + s_out * 0.98
        w_arc = [(-0.86, 0.52), (-0.56, 0.72), (-0.20, 0.815), (0.20, 0.815), (0.56, 0.72), (0.86, 0.52)]
        # lower apron red/green bumper (0.08..0.46) + white front panel (0.46..1.24) + panoramic windshield (1.24..2.62)
        for ai in range(len(w_arc) - 1):
            la0, z0 = w_arc[ai]; la1, z1 = w_arc[ai + 1]
            s0_arc = s_end + s_out * z0
            s1_arc = s_end + s_out * z1
            pa_b = frame_at(s0_arc, la0, 0.08); pb_b = frame_at(s1_arc, la1, 0.08)
            pa_m = frame_at(s0_arc, la0, 0.44); pb_m = frame_at(s1_arc, la1, 0.44)
            pa_w = frame_at(s0_arc, la0, 1.22); pb_w = frame_at(s1_arc, la1, 1.22)
            n_a = (tx * s_out * 0.75 + nx_s * la0 * 0.35, 0.0, tz * s_out * 0.75 + nz_s * la0 * 0.35)
            n_b = (tx * s_out * 0.75 + nx_s * la1 * 0.35, 0.0, tz * s_out * 0.75 + nz_s * la1 * 0.35)
            n_mid = (n_a[0] + n_b[0], 0.0, n_a[2] + n_b[2])
            _quad_world(sc, [pa_b, pb_b, pb_m, pa_m], "TramKVGRedDE" if ai in (0, 4) else "TramKVGGreenDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            _quad_world(sc, [pa_m, pb_m, pb_w, pa_w], "TramKVGWhiteDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            # wrap-around sloped panoramic windshield (3 vertical bands: deep interior -> cool sky mid -> bright blue sky sheen)
            ws_s0 = s_end + s_out * (z0 - 0.02)
            ws_s1 = s_end + s_out * (z1 - 0.02)
            ws_s0_hi = s_end + s_out * (z0 - 0.34)
            ws_s1_hi = s_end + s_out * (z1 - 0.34)
            # band 1 (lower dark interior 1.24..1.78)
            g_a0 = frame_at(ws_s0, la0 * 0.98, 1.24); g_b0 = frame_at(ws_s1, la1 * 0.98, 1.24)
            m1_a = frame_at(s_end + s_out * (z0 - 0.15), la0 * 0.955, 1.78); m1_b = frame_at(s_end + s_out * (z1 - 0.15), la1 * 0.955, 1.78)
            _quad_world(sc, [g_a0, g_b0, m1_b, m1_a], "TramGlassDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            # band 2 (broad sky-reflection cool mid 1.78..2.26)
            m2_a = frame_at(s_end + s_out * (z0 - 0.25), la0 * 0.94, 2.26); m2_b = frame_at(s_end + s_out * (z1 - 0.25), la1 * 0.94, 2.26)
            _quad_world(sc, [m1_a, m1_b, m2_b, m2_a], "TramGlassMidDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            # band 3 (upper bright sky reflection 2.26..2.62)
            g_b1 = frame_at(ws_s1_hi, la1 * 0.92, 2.62); g_a1 = frame_at(ws_s0_hi, la0 * 0.92, 2.62)
            _quad_world(sc, [m2_a, m2_b, g_b1, g_a1], "TramGlassTopDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            # crisp diagonal sky sheen streak across windshield bands
            if ai in (1, 2, 3):
                sh_off = -0.05 * (1 if ai <= 2 else -1)
                sh_a0 = frame_at(s_end + s_out * (z0 - 0.13 + sh_off), la0 * 0.88, 2.05)
                sh_b0 = frame_at(s_end + s_out * (z1 - 0.13 + sh_off), la1 * 0.88, 2.05)
                sh_b1 = frame_at(s_end + s_out * (z1 - 0.29 + sh_off), la1 * 0.80, 2.58)
                sh_a1 = frame_at(s_end + s_out * (z0 - 0.29 + sh_off), la0 * 0.80, 2.58)
                _quad_world(sc, [sh_a0, sh_b0, sh_b1, sh_a1], "TramGlassTopDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            # white roof brow cap above windshield back to main roof
            brow_a0 = frame_at(ws_s0_hi, la0 * 0.92, 2.66); brow_b0 = frame_at(ws_s1_hi, la1 * 0.92, 2.66)
            brow_b1 = frame_at(s_end + s_out * (-0.02), la1 * 0.84, 2.94); brow_a1 = frame_at(s_end + s_out * (-0.02), la0 * 0.84, 2.94)
            _quad_world(sc, [brow_a0, brow_b0, brow_b1, brow_a1], "TramKVGWhiteDE", want_normal=n_mid, uv_scale=0.5, smooth=True)
            # windshield black rubber gasket border (top & bottom horizontal strips)
            _quad_world(sc, [frame_at(ws_s0, la0 * 1.005, 1.20), frame_at(ws_s1, la1 * 1.005, 1.20),
                             frame_at(ws_s1, la1 * 1.00, 1.27), frame_at(ws_s0, la0 * 1.00, 1.27)],
                        "plinth_dark_de", want_normal=n_mid, uv_scale=0.5)
            _quad_world(sc, [frame_at(ws_s0_hi, la0 * 0.95, 2.60), frame_at(ws_s1_hi, la1 * 0.95, 2.60),
                             frame_at(ws_s1_hi, la1 * 0.94, 2.67), frame_at(ws_s0_hi, la0 * 0.94, 2.67)],
                        "plinth_dark_de", want_normal=n_mid, uv_scale=0.5)
        # Twin windshield wiper blades parked across lower panoramic glass (front & rear)
        for (wa, wb) in ((-0.30, -0.02), (0.02, 0.32)):
            w_s0 = s_end + s_out * 0.755
            w_s1 = s_end + s_out * 0.585
            y_w0_ = 1.38 if wa < 0 else 1.34
            y_w1_ = 2.18 if wa < 0 else 2.28
            _quad_world(sc, [frame_at(w_s0, wa, y_w0_), frame_at(w_s0, wa + 0.038, y_w0_),
                             frame_at(w_s1, wb + 0.038, y_w1_), frame_at(w_s1, wb, y_w1_)],
                        "plinth_dark_de", want_normal=wn, uv_scale=1.0)
        # nose tip centre panel integrated in the fascia arc (no separate protruding cap)
        # Big bold LED destination display header "4 MATTENBERG" above the panoramic windshield on the roof brow
        # (restored C5 proven placement: 2.0 m wide x 0.36 m tall, LED face 25mm proud of its dark bezel so it is never occluded)
        # Roof-cove LED destination display "4 MATTENBERG" rising above the white brow (like the real Kassel
        # Tram 4 roof-mounted destination box) so it is never occluded by the brow/roof shoulder.
        # s_out is -1 at the front cab (so `- s_out * d` moves inward/back); bezel sits 35mm inward of LED face.
        hdr_s0 = s_end + s_out * 0.02
        hdr_s1 = s_end + s_out * (-0.24)
        y_h0, y_h1 = 3.01, 3.41
        _quad_world(sc, [frame_at(hdr_s0 - s_out * 0.035, -0.99, y_h0 - 0.045), frame_at(hdr_s0 - s_out * 0.035, 0.99, y_h0 - 0.045),
                         frame_at(hdr_s1 - s_out * 0.035, 0.93, y_h1 + 0.045), frame_at(hdr_s1 - s_out * 0.035, -0.93, y_h1 + 0.045)],
                    "plinth_dark_de", want_normal=wn, uv_scale=0.5)
        h0 = frame_at(hdr_s0, -0.92, y_h0); h1 = frame_at(hdr_s0, 0.92, y_h0)
        h2 = frame_at(hdr_s1, 0.86, y_h1); h3 = frame_at(hdr_s1, -0.86, y_h1)
        _quad_world(sc, [h0, h1, h2, h3], "ShopSign_KS063_LedDisplayDE", want_normal=wn, uv_rect=(0.0, 0.0, 1.0, 1.0))
        # white fibreglass fairing cheeks blending the roof-cove LED box into the curved roof dome
        for sgn in (-1.0, 1.0):
            wn_ck = (nx_s * sgn, 0.35, nz_s * sgn)
            # sloped cheek from roof shoulder (w 0.74 @ y 2.93) up to LED bezel edge (w 0.99 @ y 3.04)
            _quad_world(sc, [frame_at(hdr_s0 + 0.02, sgn * 0.74, 2.93), frame_at(hdr_s1 - 0.02, sgn * 0.74, 2.93),
                             frame_at(hdr_s1 - s_out * 0.01, sgn * 0.99, y_h0 - 0.03),
                             frame_at(hdr_s0, sgn * 0.99, y_h0 - 0.03)],
                        "TramKVGWhiteDE", want_normal=wn_ck, uv_scale=0.5, smooth=True)
            # lower side return strip along bezel edge (visual thickness)
            _quad_world(sc, [frame_at(hdr_s0 - s_out * 0.035, sgn * 0.99, y_h0 - 0.045),
                             frame_at(hdr_s1 - s_out * 0.035, sgn * 0.93, y_h1 + 0.045),
                             frame_at(hdr_s1, sgn * 0.86, y_h1), frame_at(hdr_s0, sgn * 0.92, y_h0)],
                        "TramDarkRoofDE", want_normal=wn_ck, uv_scale=0.5, smooth=True)
        # streamlined white roof cap sweeping back from the LED top edge into the roof dome
        _quad_world(sc, [frame_at(hdr_s1 - s_out * 0.035, -0.93, y_h1 + 0.045), frame_at(hdr_s1 - s_out * 0.035, 0.93, y_h1 + 0.045),
                         frame_at(hdr_s1 - s_out * 0.36, 0.62, 2.94), frame_at(hdr_s1 - s_out * 0.36, -0.62, 2.94)],
                    "TramKVGWhiteDE", want_normal=(tx * s_out * 0.2, 1.0, tz * s_out * 0.2), uv_scale=0.5, smooth=True)
        # front sloped white lip below LED bevel connecting to windshield brow
        _quad_world(sc, [frame_at(hdr_s0, -0.98, 2.93), frame_at(hdr_s0, 0.98, 2.93),
                         frame_at(hdr_s0 - s_out * 0.02, 0.99, y_h0 - 0.03), frame_at(hdr_s0 - s_out * 0.02, -0.99, y_h0 - 0.03)],
                    "TramKVGWhiteDE", want_normal=(tx * s_out * 0.6, 1.0, tz * s_out * 0.6), uv_scale=0.5, smooth=True)
        # Crisp twin front headlight clusters (or rear red clusters): dark bezel + chrome reflector rim + bright lens + amber indicator strip
        for lx_ in (-0.62, 0.62):
            s_hl = s_end + s_out * 0.785
            # dark bezel housing
            _quad_world(sc, [frame_at(s_hl, lx_ - 0.26, 0.60), frame_at(s_hl, lx_ + 0.26, 0.60),
                             frame_at(s_hl, lx_ + 0.26, 0.98), frame_at(s_hl, lx_ - 0.26, 0.98)],
                        "plinth_dark_de", want_normal=wn, uv_scale=0.5)
            # chrome inner reflector trim
            _quad_world(sc, [frame_at(s_end + s_out * 0.800, lx_ - 0.21, 0.65), frame_at(s_end + s_out * 0.800, lx_ + 0.21, 0.65),
                             frame_at(s_end + s_out * 0.800, lx_ + 0.21, 0.93), frame_at(s_end + s_out * 0.800, lx_ - 0.21, 0.93)],
                        "TramChromeDE", want_normal=wn, uv_scale=1.0)
            # main lamp lens (bright white for front, red for rear)
            _quad_world(sc, [frame_at(s_end + s_out * 0.815, lx_ - 0.17, 0.68), frame_at(s_end + s_out * 0.815, lx_ + 0.17, 0.68),
                             frame_at(s_end + s_out * 0.815, lx_ + 0.17, 0.90), frame_at(s_end + s_out * 0.815, lx_ - 0.17, 0.90)],
                        "TramLightWhiteDE" if is_front else "TramLightRedDE", want_normal=wn, uv_scale=1.0, smooth=True)
            # LED daytime strip across top of cluster (amber/white)
            _quad_world(sc, [frame_at(s_end + s_out * 0.820, lx_ - 0.19, 0.91), frame_at(s_end + s_out * 0.820, lx_ + 0.19, 0.91),
                             frame_at(s_end + s_out * 0.790, lx_ + 0.19, 0.965), frame_at(s_end + s_out * 0.790, lx_ - 0.19, 0.965)],
                        "PlatformTactileYellowDE" if is_front else "TramLightRedDE", want_normal=wn, uv_scale=1.0)
        # lower grille mesh slats + center chrome KVG nose bar
        for gs_i in range(3):
            yg_ = 0.47 + gs_i * 0.052
            _quad_world(sc, [frame_at(s_end + s_out * 0.84, -0.46, yg_), frame_at(s_end + s_out * 0.84, 0.46, yg_),
                             frame_at(s_end + s_out * 0.84, 0.46, yg_ + 0.020), frame_at(s_end + s_out * 0.84, -0.46, yg_ + 0.020)],
                        "plinth_dark_de", want_normal=wn, uv_scale=0.5)
        _quad_world(sc, [frame_at(s_end + s_out * 0.842, -0.48, 0.635), frame_at(s_end + s_out * 0.842, 0.48, 0.635),
                         frame_at(s_end + s_out * 0.832, 0.48, 0.705), frame_at(s_end + s_out * 0.832, -0.48, 0.705)],
                    "TramChromeDE", want_normal=wn, uv_scale=1.0)
        # crisp dark red/black lower bumper rub-rail curving across nose at y=0.10..0.22 + side corner reflectors
        _quad_world(sc, [frame_at(s_end + s_out * 0.86, -0.92, 0.10), frame_at(s_end + s_out * 0.86, 0.92, 0.10),
                         frame_at(s_end + s_out * 0.88, 0.89, 0.22), frame_at(s_end + s_out * 0.88, -0.89, 0.22)],
                    "TramDarkRoofDE", want_normal=wn, uv_scale=0.5, smooth=True)
        for lx_r in (-0.82, 0.82):
            _quad_world(sc, [frame_at(s_end + s_out * 0.65, lx_r - 0.12, 0.24), frame_at(s_end + s_out * 0.65, lx_r + 0.12, 0.24),
                             frame_at(s_end + s_out * 0.65, lx_r + 0.12, 0.36), frame_at(s_end + s_out * 0.65, lx_r - 0.12, 0.36)],
                        "TramLightRedDE", want_normal=wn, uv_scale=1.0)
        # side coupler / rescue coupler chrome block at bottom nose + Scharfenberg socket
        _quad_world(sc, [frame_at(s_end + s_out * 0.92, -0.14, 0.14), frame_at(s_end + s_out * 0.92, 0.14, 0.14),
                         frame_at(s_end + s_out * 0.90, 0.12, 0.34), frame_at(s_end + s_out * 0.90, -0.12, 0.34)],
                    "TramChromeDE", want_normal=wn, uv_scale=1.0)

    # 4) Crisp roof HVAC/equipment pods (box pods with dark louvered intake grilles, hooded intakes & KVG green accent strip)
    pod_specs = [(s0 + 4.0, 2.3, 0.74), (s0 + 10.2, 2.8, 0.78), (s0 + 13.2, 2.1, 0.72), (s0 + 19.9, 2.3, 0.74)]
    for pi_, (sc_p, slen, sw) in enumerate(pod_specs):
        p_c = frame_at(sc_p, 0.0, y_roof + 0.13)
        _, _, _, tx_p, tz_p = interp(sc_p)
        yaw_box = math.atan2(-tz_p, tx_p)
        _add_box_local_rot(sc, p_c[0], p_c[1], p_c[2], slen, 0.24, sw * 2.0, yaw_box, "TramRoofPodDE")
        # 4 bold dark cooling-louver slats across BOTH sides of each roof pod (deep black intake contrast)
        for sgn in (-1.0, 1.0):
            for gl_i, gl_ in enumerate((-0.30, -0.10, 0.10, 0.30)):
                add_side_quad(sc_p + gl_ - 0.085, sc_p + gl_ + 0.085, y_roof + 0.045, y_roof + 0.195,
                              (sw + 0.016) * sgn, "plinth_dark_de", sgn)
        # top hooded air-intake grille slab + roof pod perimeter bumper rail
        add_side_quad(sc_p - slen * 0.34, sc_p + slen * 0.34, y_roof + 0.205, y_roof + 0.252,
                      sw * 0.72, "plinth_dark_de", 1.0)
        add_side_quad(sc_p - slen * 0.34, sc_p + slen * 0.34, y_roof + 0.205, y_roof + 0.252,
                      sw * 0.72, "plinth_dark_de", -1.0)
        # slim chromed roof edge trim rail along pod top
        _add_box_local_rot(sc, p_c[0], p_c[1] + 0.14, p_c[2], slen * 0.86, 0.032, sw * 0.58, yaw_box, "TramChromeDE", skip_bottom=True)

    # 5) Carbon/steel diamond pantograph on center module touching catenary wire (~6.14m above rail)
    s_pan = s0 + 12.0
    px0, py0, pz0, tx, tz = interp(s_pan)
    nx, nz = -tz, tx
    yaw_p = math.atan2(-tz, tx)
    y_roof_surf = py0 + y_roof
    # twin roof mount frames & 4 white ceramic insulators
    for lx_ in (-0.62, 0.62):
        for ds_i in (-0.28, 0.28):
            bx = px0 + nx * (shift + lx_) + tx * ds_i
            bz = pz0 + nz * (shift + lx_) + tz * ds_i
            _add_cylinder_world_m(sc, bx, py0 + y_roof, bz, 0.115, py0 + y_roof + 0.14, 0.095, "TramKVGWhiteDE", segs=6)
            _add_cylinder_world_m(sc, bx, py0 + y_roof + 0.14, bz, 0.095, py0 + y_roof + 0.18, 0.09, "TramInsulatorDE", segs=6)
            _add_cylinder_world_m(sc, bx, py0 + y_roof + 0.18, bz, 0.09, py0 + y_roof + 0.27, 0.08, "TramInsulatorDE", segs=6)
            _add_cylinder_world_m(sc, bx, py0 + y_roof + 0.27, bz, 0.08, py0 + y_roof + 0.38, 0.06, "TramDarkRoofDE", segs=6)
    y_base = py0 + y_roof + 0.38
    y_mid = py0 + 4.86
    y_top = py0 + 6.14
    # lower V arms & upper diamond arms (slim carbon steel bars)
    for lx_ in (-0.52, 0.52):
        bx = px0 + nx * (shift + lx_)
        bz = pz0 + nz * (shift + lx_)
        mx_ = px0 + nx * shift + tx * (-lx_ * 0.85)
        mz_ = pz0 + nz * shift + tz * (-lx_ * 0.85)
        for (p_a0, p_b0, p_c0, p_d0) in ():
            pass
        dx_, dz_ = mx_ - bx, mz_ - bz
        hl = math.hypot(dx_, dz_) or 1.0
        ux_, uz_ = dx_ / hl, dz_ / hl
        w_ = 0.042
        # vertical-plane oriented bar (double-sided crossed quads for crisp edge)
        _quad_world(sc, [(bx - uz_ * w_, y_base, bz + ux_ * w_), (mx_ - uz_ * w_, y_mid, mz_ + ux_ * w_),
                         (mx_ + uz_ * w_, y_mid, mz_ - ux_ * w_), (bx + uz_ * w_, y_base, bz - ux_ * w_)],
                    "TramChromeDE", want_normal=(ux_ * 0.2, 0.0, uz_ * 0.2))
        _quad_world(sc, [(bx - tx * w_, y_base, bz - tz * w_), (mx_ - tx * w_, y_mid, mz_ - tz * w_),
                         (mx_ + tx * w_, y_mid, mz_ + tz * w_), (bx + tx * w_, y_base, bz + tz * w_)],
                    "TramChromeDE", want_normal=(-ux_ * 0.2, 0.0, -uz_ * 0.2))
        # upper arm back to collector bow
        tb_x = px0 + nx * shift + tx * 1.15
        tb_z = pz0 + nz * shift + tz * 1.15
        dx2, dz2 = tb_x - mx_, tb_z - mz_
        hl2 = math.hypot(dx2, dz2) or 1.0
        ux2, uz2 = dx2 / hl2, dz2 / hl2
        _quad_world(sc, [(mx_ - uz2 * w_, y_mid, mz_ + ux2 * w_), (tb_x - uz2 * w_, y_top, tb_z + ux2 * w_),
                         (tb_x + uz2 * w_, y_top, tb_z - ux2 * w_), (mx_ + uz2 * w_, y_mid, mz_ - ux2 * w_)],
                    "TramChromeDE", want_normal=(ux2 * 0.2, 0.0, uz2 * 0.2))
    # horizontal contact collector bow (perpendicular to track, 1.84m wide) + contact strip
    bow_c = (px0 + nx * shift + tx * 1.15, y_top, pz0 + nz * shift + tz * 1.15)
    _add_box_local_rot(sc, bow_c[0], y_top, bow_c[2], 0.16, 0.075, 1.84, yaw_p, "TramChromeDE")
    _add_box_local_rot(sc, bow_c[0], y_top + 0.045, bow_c[2], 0.06, 0.025, 1.58, yaw_p, "plinth_dark_de", skip_bottom=True)
    _add_box_local_rot(sc, px0 + nx * shift, y_mid, pz0 + nz * shift, 0.11, 0.06, 1.12, yaw_p, "TramChromeDE")

    # Traffic life: 4 bogies on the 24 m 3-module low-floor car (matches real 4-bogie Flexity layout & trims ~1.4k verts)
    for s_bog in (s0 + 2.3, s0 + 9.6, s0 + 14.4, s0 + 21.7):
        _, gy_b, _, tx_b, tz_b = interp(s_bog)
        yaw_b = math.atan2(-tz_b, tx_b)
        c_b = frame_at(s_bog, 0.0, 0.0)
        cx_b, cz_b = c_b[0], c_b[2]
        # central bogie bolster & underframe equipment box
        _add_box_local_rot(sc, cx_b, gy_b + 0.14, cz_b, 1.72, 0.26, 1.54, yaw_b, "TramDarkRoofDE")
        # twin side bogie frames (dark steel beam running along track)
        for sgnw in (-1.0, 1.0):
            sf = frame_at(s_bog, sgnw * (halfw - 0.16), 0.0)
            _add_box_local_rot(sc, sf[0], gy_b + 0.25, sf[2], 2.06, 0.16, 0.14, yaw_b, "TramDarkRoofDE")
            # 2 axleboxes + 2 steel flanged wheels per side
            for ds in (-0.58, 0.58):
                ab = frame_at(s_bog + ds, sgnw * (halfw - 0.17), 0.0)
                _add_box_local_rot(sc, ab[0], gy_b + 0.26, ab[2], 0.34, 0.32, 0.22, yaw_b, "TramRoofPodDE")
                # steel flanged wheel (segs=6 keeps round silhouette at street distance while saving verts)
                wc = frame_at(s_bog + ds, sgnw * (halfw - 0.05), 0.0)
                _add_cylinder_world_m(sc, wc[0], gy_b - 0.02, wc[2], 0.40, gy_b + 0.03, 0.41, "TramChromeDE", segs=6)
        # coil spring / suspension pods at primary axle corners (segs=4)
        for sgnw in (-1.0, 1.0):
            for ds in (-0.58, 0.58):
                sp_c = frame_at(s_bog + ds, sgnw * 0.62, 0.0)
                _add_cylinder_world_m(sc, sp_c[0], gy_b + 0.28, sp_c[2], 0.075, gy_b + 0.48, 0.075, "TramInsulatorDE", segs=4)
    # 7) Underfloor battery/electrical boxes between bogies (dark pods)
    for s_uf in (s0 + 6.9, s0 + 16.1):
        uf = frame_at(s_uf, 0.0, 0.0)
        _, _, _, tx_u, tz_u = interp(s_uf)
        yaw_u = math.atan2(-tz_u, tx_u)
        _add_box_local_rot(sc, uf[0], gy_b + 0.18, uf[2], 1.05, 0.28, 1.52, yaw_u + math.pi * 0.5, "TramDarkRoofDE")


def _details_east_south(sc, sb, tree_cands):
    # Teichstrasse / Altes Pfarrhaus / VfL Kassel (block [3160,3350] x [-7750,-7400])
    # small Teichstrasse platform near OSM stop (3333.9,-7719.1) on clear paved strip
    plat_t = [(3338.5, -7725.0), (3341.0, -7722.5), (3332.0, -7714.5), (3329.5, -7717.0)]
    try:
        pt_info = _add_tram_platform(sc, plat_t, "teichstr_p")
    except Exception:
        pt_info = None
    _add_tram_rails_rm(sc, _RAILS_DATA, sb["box"])
    # Catenary along Teichstr branch and Brunnenstrasse / Mergellstrasse east lanes
    _add_catenary_corridor(sc, [(3306.0, -7772.0), (3322.0, -7748.0), (3332.0, -7722.0), (3342.0, -7698.0)], side_offset=4.6, wire_h=6.1)
    _add_catenary_corridor(sc, [(3298.0, -7736.0), (3266.0, -7712.0), (3228.0, -7730.0), (3190.0, -7736.0)], side_offset=4.4, wire_h=6.0)
    if _room(sc) > 1000:
        for (px, pz, pyaw) in [(3330.0, -7710.0, 40.0), (3336.5, -7725.5, 220.0), (3282.0, -7684.0, 130.0), (3226.0, -7646.0, 15.0)]:
            sp = _clear_spot(sc, px, pz, pad=0.7, r_try=2.0)
            if sp:
                try:
                    furniture_de.add_nvv_stop_pylon(sc, sp, yaw=math.radians(pyaw), base_y=sc.ground_y(*sp) - 0.02)
                except Exception:
                    pass
    if _room(sc) > 800:
        sp = _clear_spot(sc, 3326.0, -7716.0, pad=1.6, r_try=3.0)
        if sp:
            try:
                props.add_bus_shelter(sc, sp, yaw=math.radians(45.0), bays=1, style="de_glass_dark")
            except Exception:
                pass
    # Tram 4 Teichstrasse departure display (inside platform if valid, else clean spot)
    if _room(sc) > 600:
        if pt_info is not None:
            _add_departure_display(sc, 3335.5, -7720.2, pt_info["top_y"](3335.5, -7720.2) - 0.02, yaw_deg=45.0)
            if _room(sc) > 350:
                _add_timetable_totem(sc, 3332.6, -7722.4, pt_info["top_y"](3332.6, -7722.4) - 0.02, yaw_deg=45.0)
            if _room(sc) > 250:
                _add_platform_waste_bin(sc, 3336.8, -7723.2, pt_info["top_y"](3336.8, -7723.2) - 0.02, yaw_deg=45.0)
            for (bx_p, bz_p) in [(3330.2, -7716.6), (3339.2, -7723.8)]:
                if _room(sc) > 60 and not _covers_asphalt(sc, bx_p, bz_p, pad=0.25):
                    _add_fast_bollard(sc, bx_p, bz_p, base_y=pt_info["top_y"](bx_p, bz_p) - 0.02, height=0.88)
        else:
            sp_d = _clear_spot(sc, 3331.5, -7712.0, pad=0.6, r_try=2.0)
            if sp_d:
                _add_departure_display(sc, sp_d[0], sp_d[1], sc.ground_y(*sp_d), yaw_deg=45.0)
    _add_safe_street_lamps(sc, [(3235.0, -7738.0), (3180.0, -7718.0), (3224.0, -7656.0), (3284.0, -7648.0)], spacing=44.0, height=7.8)
    _add_safe_street_lamps(sc, [(3295.0, -7680.0), (3330.0, -7640.0), (3310.0, -7560.0), (3220.0, -7495.0)], spacing=46.0, height=7.8)
    _add_safe_street_lamps(sc, [(3240.0, -7696.0), (3264.0, -7600.0), (3272.0, -7524.0)], spacing=48.0, height=7.8)
    _add_safe_crosswalk(sc, (3334.0, -7758.0), (3346.0, -7750.0), width=3.0)
    _add_safe_crosswalk(sc, (3296.0, -7672.0), (3310.0, -7668.0), width=2.8)
    if _room(sc) > 500:
        _add_stvo(sc, 3330.0, -7756.0, 250.0, code="Z205")
        _add_stvo(sc, 3218.0, -7708.0, 30.0, code="Z274-30")
        _add_stvo(sc, 3292.0, -7674.0, 85.0, code="Z205")
    for (bx, bz, byaw) in [(3324.0, -7712.0, 45.0), (3258.0, -7688.0, 130.0), (3180.0, -7700.0, 310.0), (3240.0, -7636.0, 20.0), (3262.0, -7548.0, 110.0)]:
        if _room(sc) > 300:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(3310.0, -7680.0), (3328.0, -7675.0)], height=1.05, width=0.75, seed=443)
        except Exception:
            pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(3250.0, -7744.0), (3268.0, -7740.0)], height=1.0, width=0.72, seed=444)
        except Exception:
            pass
    if _room(sc) > 2200:
        try:
            _add_safe_hedge(sc, [(3296.0, -7604.0), (3312.0, -7598.0)], height=1.02, width=0.72, seed=446)
        except Exception:
            pass
    _place_parked_cars(sc, [
        (3271.3, -7645.9, 60.0, "sedan", (176, 180, 186)),
        (3273.0, -7627.5, 75.0, "wagon", (54, 64, 80)),
        (3263.1, -7667.7, 0.0, "sedan", (148, 42, 38)),
        (3224.0, -7592.0, 0.0, "van", (218, 220, 222)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 3268.0, -7658.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=45.0, hoops=2)
    for (bx, bz) in [(3334.0, -7712.0), (3328.0, -7727.0), (3262.0, -7641.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (3316.0, -7716.0, "linden", 1.05, 15.0),
        (3262.0, -7672.0, "oak", 1.12, 85.0),
        (3290.0, -7610.0, "linden", 1.06, 155.0),
        (3180.0, -7660.0, "linden", 1.02, 225.0),
        (3232.0, -7602.0, "linden", 1.04, 295.0),
        (3270.0, -7550.0, "oak", 1.10, 25.0),
        (3226.0, -7510.0, "linden", 1.06, 95.0),
        (3188.0, -7442.0, "linden", 1.02, 165.0),
        (3322.0, -7472.0, "oak", 1.10, 235.0),
        (3276.0, -7432.0, "linden", 1.04, 305.0),
    ])


def _details_south_sport(sc, sb, tree_cands):
    _add_safe_street_lamps(sc, [(2950.0, -7380.0), (2986.0, -7330.0), (2930.0, -7280.0)], spacing=46.0, height=7.8)
    _add_safe_street_lamps(sc, [(2880.0, -7228.0), (2950.0, -7200.0), (3020.0, -7170.0)], spacing=48.0, height=7.8)
    _add_safe_street_lamps(sc, [(2840.0, -7180.0), (3140.0, -7360.0), (3220.0, -7300.0)], spacing=52.0, height=7.8)
    _add_safe_crosswalk(sc, (2952.0, -7390.0), (2970.0, -7384.0), width=3.0)
    _add_safe_crosswalk(sc, (3020.0, -7168.0), (3038.0, -7162.0), width=3.0)
    if _room(sc) > 500:
        _add_stvo(sc, 2972.0, -7380.0, 0.0, code="Z205")
        _add_stvo(sc, 2880.0, -7232.0, 160.0, code="Z274-30")
    for (bx, bz, byaw) in [(2892.0, -7242.0, 30.0), (2910.0, -7248.0, 210.0), (2942.0, -7358.0, 110.0), (2968.0, -7352.0, 270.0)]:
        if _room(sc) > 300:
            sp = _clear_spot(sc, bx, bz, pad=0.9, r_try=2.8)
            if sp:
                _add_fast_bench(sc, sp[0], sp[1], yaw_deg=byaw, length=1.8)
    if _room(sc) > 650:
        for (px, pz, pyaw) in [(2954.0, -7458.0, 15.0), (2898.0, -7228.0, 195.0)]:
            sp = _clear_spot(sc, px, pz, pad=1.0, r_try=2.5)
            if sp:
                try:
                    furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(pyaw), with_shrub=True, seed=int(px))
                except Exception:
                    pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(2944.0, -7468.0), (2962.0, -7462.0), (2978.0, -7456.0)], height=1.08, width=0.78, seed=431)
        except Exception:
            pass
    if _room(sc) > 2300:
        try:
            _add_safe_hedge(sc, [(2876.0, -7250.0), (2896.0, -7245.0), (2912.0, -7241.0)], height=1.05, width=0.75, seed=432)
        except Exception:
            pass
    _place_parked_cars(sc, [
        (2985.5, -7314.4, 0.0, "van", (210, 212, 214)),
        (2971.0, -7307.1, 135.0, "sedan", (52, 62, 78)),
        (2857.5, -7253.2, 15.0, "wagon", (176, 180, 186)),
        (2865.0, -7271.0, 15.0, "sedan", (148, 42, 38)),
        (2848.0, -7245.0, 15.0, "sedan", (42, 46, 54)),
    ])
    if _room(sc) > 350:
        sp = _clear_spot(sc, 2872.0, -7246.0, pad=0.8, r_try=2.5)
        if sp:
            _add_bike_rack(sc, sp[0], sp[1], yaw_deg=20.0, hoops=2)
        sp2 = _clear_spot(sc, 2978.0, -7318.0, pad=0.8, r_try=2.5)
        if sp2:
            _add_bike_rack(sc, sp2[0], sp2[1], yaw_deg=10.0, hoops=2)
    for (bx, bz) in [(2994.0, -7312.0), (2898.0, -7240.0)]:
        if _room(sc) > 80:
            sp = _clear_spot(sc, bx, bz, pad=0.4, r_try=1.8)
            if sp:
                _add_kvg_bollard(sc, sp[0], sp[1])
    tree_cands.extend([
        (2958.0, -7462.0, "linden", 1.06, 15.0),
        (2995.0, -7445.0, "oak", 1.12, 85.0),
        (2885.0, -7420.0, "linden", 1.04, 155.0),
        (2945.0, -7375.0, "linden", 1.00, 225.0),
        (3005.0, -7340.0, "linden", 1.08, 295.0),
        (2845.0, -7320.0, "birch", 1.02, 25.0),
        (2905.0, -7265.0, "linden", 1.05, 95.0),
        (2968.0, -7215.0, "oak", 1.14, 165.0),
        (2875.0, -7178.0, "linden", 1.04, 235.0),
        (2825.0, -7140.0, "linden", 1.02, 305.0),
        (3110.0, -7320.0, "linden", 1.05, 35.0),
        (3220.0, -7260.0, "oak", 1.12, 105.0),
        (3300.0, -7185.0, "linden", 1.04, 175.0),
        (3050.0, -7185.0, "linden", 1.02, 245.0),
    ])


_DETAIL_FUNCS = {
    "west_nw": _details_west_north,
    "west_ne": _details_west_ne,
    "west_sw": _details_west_sw,
    "west_se": _details_west_se,
    "north_edeka_w": _details_north_edeka_w,
    "north_edeka_e": _details_north_edeka_e,
    "zentrum_nw": _details_zentrum_nw,
    "east_north_tram4": _details_east_north,
    "east_mid_n": _details_east_mid_n,
    "zentrum_sw": _details_zentrum_sw,
    "zentrum_s": _details_zentrum_s,
    "east_south_tram4": _details_east_south,
    "south_sport": _details_south_sport,
}

_RAILS_DATA: list = []
_KIND0_RAIL_PTS: list[tuple[float, float]] = []


# ---------------------------------------------------------------------------
# Physics safety & export
# ---------------------------------------------------------------------------

def finalize_clean_physics(scene: MapScene):
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    verts = scene.mesh.verts

    def wv(i):
        lx, ly, lz = verts[i]
        return (lx + ax, lz + ay, -ly + az)

    def _is_rm(m):
        ml = m.lower()
        return m.startswith("RM_") or ml.startswith("rm_") or "_rm_" in ml

    def _is_curb(ml):
        return any(k in ml for k in ("curb", "kerb", "bordstein", "gutter"))

    vx_info = {}

    def v_asph(i):
        info = vx_info.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if -35.0 <= (wy - fsb.hgt_at(wx, wz)) <= 12.0 and fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            vx_info[i] = info
        return info

    new_faces, new_mats, new_uvs, new_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(scene.mesh.faces):
        mname = scene.mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                wx, wy, wz = wv(vi)
                dy = wy - ry
                if _is_curb(ml) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            new_faces.append(f)
            new_mats.append(mname)
            new_uvs.append(scene.mesh.face_uvs[fi])
            new_smooth.append(scene.mesh.face_smooth[fi])
        else:
            dropped += 1
    scene.mesh.faces = new_faces
    scene.mesh.face_mats = new_mats
    scene.mesh.face_uvs = new_uvs
    scene.mesh.face_smooth = new_smooth
    print(f"  [KS-063 finalize] {scene.name}: dropped {dropped} road-hit faces ({len(new_faces)} remain)", flush=True)


def export_scene(scene: MapScene, out_glb: str, max_mib: float = 2.20):
    import bpy
    import baunatal_core_fsb_utils as fsu

    for bld in scene.building_records:
        bld.flush_faces()

    finalize_clean_physics(scene)

    def _rebuild_obj():
        if bpy.app.background:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        return scene.mesh.to_blender_object(scene.name, scene.mat_bank)

    obj = _rebuild_obj()
    ntris = scene.mesh.triangle_count()
    print(f"  [KS-063 build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {ntris} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in (
        (82, 480), (78, 480),
        (82, 448), (78, 448),
        (74, 480), (70, 480),
        (74, 448), (72, 448), (70, 448), (66, 448),
        (72, 416), (68, 416), (64, 416),
        (66, 384), (62, 384), (58, 384),
        (60, 352), (56, 352), (52, 352),
        (54, 320), (50, 320),
        (46, 288), (42, 288),
        (44, 256), (40, 256),
        (40, 224), (36, 224),
    ):
        try:
            _, fbytes = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [KS-063 build] compacted {os.path.basename(out_glb)}: {fbytes/1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    return True, {
        "ok": True,
        "size_mib": round(os.path.getsize(out_glb) / (1024.0 * 1024.0), 4),
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": [],
        "masks": [],
    }


def _ks_font(size):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            try:
                return _PIL_Font.truetype(fp, int(size))
            except Exception:
                pass
    return _PIL_Font.load_default()


def _ks_draw_centered(dr, box, text, font, fill, stroke=0):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (x0 + x1 - tw) // 2 - bb[0]
    ty = (y0 + y1 - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=fill)


def _ks_save_jpeg(im, path, quality=86):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=2)
    with open(path, "rb") as f:
        assert b"\xff\xc2" not in f.read(), f"SOF2 in {path}"


# ---------------------------------------------------------------------------
# Shared shop-signage texture atlas (1 material + 1 SOF0 JPEG per GLB instead of 1 per sign)
# ---------------------------------------------------------------------------

_SHOP_ATLAS_COLS = 4
_SHOP_ATLAS_ROWS = 8
_SHOP_ATLAS_CELL_W = 256
_SHOP_ATLAS_CELL_H = 64
_SHOP_ATLAS_KEY = "ShopSign_KS063_AtlasDE"


def _ensure_shop_atlas(sc: MapScene, labels):
    """Build one shared 1024x512 baseline SOF0 atlas for all shop fascia signs in this GLB."""
    mb = sc.mat_bank
    if not hasattr(_PIL_Image, "new"):
        return
    uniq = []
    for lab in labels:
        txt = str(lab or "").strip()
        if txt and txt not in uniq:
            uniq.append(txt)
    uniq = uniq[:_SHOP_ATLAS_COLS * _SHOP_ATLAS_ROWS]
    atlas_path = os.path.join(mb.cache_dir, "ks063_shop_atlas.jpg")
    key = _SHOP_ATLAS_KEY
    mb._proc_files[key] = atlas_path
    W = _SHOP_ATLAS_COLS * _SHOP_ATLAS_CELL_W
    n_rows_used = max(1, (len(uniq) + _SHOP_ATLAS_COLS - 1) // _SHOP_ATLAS_COLS)
    H = n_rows_used * _SHOP_ATLAS_CELL_H
    # Always render fresh so pane membership matches this GLB's label list exactly
    if os.path.exists(atlas_path):
        try:
            os.remove(atlas_path)
        except OSError:
            pass
    im = _PIL_Image.new("RGB", (W, H), (26, 32, 40))
    dr = _PIL_Draw.Draw(im)
    cell_map = {}
    for idx, txt in enumerate(uniq):
        col = idx % _SHOP_ATLAS_COLS
        row = idx // _SHOP_ATLAS_COLS
        x0 = col * _SHOP_ATLAS_CELL_W
        y0 = row * _SHOP_ATLAS_CELL_H
        cw, ch = _SHOP_ATLAS_CELL_W, _SHOP_ATLAS_CELL_H
        bg, fg = BRAND_SIGN_COLORS.get(txt, ((26, 32, 40), (244, 242, 236)))
        dr.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=bg)
        dr.rectangle([x0 + 2, y0 + 2, x0 + cw - 3, y0 + ch - 3], outline=fg, width=2)
        n_ch = len(txt)
        fsize = int(ch * (0.58 if n_ch <= 7 else (0.46 if n_ch <= 11 else (0.36 if n_ch <= 16 else 0.27))))
        _ks_draw_centered(dr, (x0 + 6, y0 + 2, x0 + cw - 6, y0 + ch - 2), txt, _ks_font(fsize), fg, stroke=1)
        u0 = x0 / float(W)
        u1 = (x0 + cw) / float(W)
        # PIL y=0 is top -> image UV v=1 at top in Blender image coords (handled by glTF exporter)
        v0 = 1.0 - (y0 + ch) / float(H)
        v1 = 1.0 - y0 / float(H)
        cell_map[txt] = (u0, v0, u1, v1)
    _ks_save_jpeg(im, atlas_path, quality=88)
    sc._shop_atlas_map = cell_map


def _shop_sign_uv_rect(sc: MapScene, text):
    """Return (material_key, uv_rect) for a shop sign from this scene's shared atlas."""
    cell = getattr(sc, "_shop_atlas_map", {}).get(str(text))
    if cell is None:
        return None, None
    return _SHOP_ATLAS_KEY, cell


def _apply_crisp_signs(sc: MapScene):
    """Keep mapkit shop-sign generator from spawning a separate texture per sign; use shared atlas."""
    mb = sc.mat_bank

    def _make(text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236)):
        key, uvr = _shop_sign_uv_rect(sc, str(text))
        return key

    mb.make_shop_sign_tex = _make


def _ensure_tram_ad_mats(sc: MapScene):
    """Generate compact baseline textures for KVG Tram 4 shelter ad vitrine & LED departure display."""
    mb = sc.mat_bank
    if not hasattr(_PIL_Image, "new"):
        return
    # 1) Bold KVG Tram 4 poster / timetable vitrine texture
    key_ad = "ShopSign_KS063_AdVitrineDE"
    path_ad = os.path.join(mb.cache_dir, "ks063_ad_vitrine.jpg")
    mb._proc_files[key_ad] = path_ad
    if not os.path.exists(path_ad):
        W, H = 128, 256
        im = _PIL_Image.new("RGB", (W, H), (232, 236, 240))
        dr = _PIL_Draw.Draw(im)
        # Header red KVG banner
        dr.rectangle([0, 0, W, 74], fill=(182, 26, 34))
        _ks_draw_centered(dr, (4, 8, W - 4, 62), "TRAM 4", _ks_font(32), (252, 250, 246), stroke=1)
        # Route strip
        dr.rectangle([8, 84, W - 8, 112], fill=(26, 52, 40))
        _ks_draw_centered(dr, (10, 86, W - 10, 110), "MATTENBERG", _ks_font(14), (246, 226, 120))
        # Timetable rows
        rows = [("6-8", "10 MIN"), ("8-18", "10 MIN"), ("18-21", "15 MIN"), ("21-1", "20 MIN")]
        y = 122
        for h_txt, freq in rows:
            dr.rectangle([10, y, W - 10, y + 24], fill=(250, 250, 252), outline=(120, 128, 138), width=1)
            _ks_draw_centered(dr, (14, y + 2, 58, y + 22), h_txt, _ks_font(12), (24, 28, 36))
            _ks_draw_centered(dr, (60, y + 2, W - 14, y + 22), freq, _ks_font(12), (182, 26, 34))
            y += 30
        _ks_save_jpeg(im, path_ad, quality=84)
    # 2) LED departure/destination display panel (256x128: bold green route badge "4" + large amber "MATTENBERG")
    key_led = "ShopSign_KS063_LedDisplayDE"
    path_led = os.path.join(mb.cache_dir, "ks063_led_display.jpg")
    mb._proc_files[key_led] = path_led
    # Always regenerate if older version does not contain MATTENBERG layout marker
    W, H = 384, 96
    im = _PIL_Image.new("RGB", (W, H), (8, 10, 14))
    dr = _PIL_Draw.Draw(im)
    dr.rectangle([2, 2, W - 3, H - 3], outline=(130, 136, 144), width=4)
    # bright KVG green route badge "4"
    dr.rectangle([8, 8, 74, 88], fill=(24, 176, 78))
    dr.rectangle([12, 12, 70, 84], outline=(240, 255, 240), width=3)
    _ks_draw_centered(dr, (10, 10, 72, 86), "4", _ks_font(62), (255, 255, 245), stroke=2)
    # large bright amber destination text "MATTENBERG" + secondary line
    _ks_draw_centered(dr, (80, 4, W - 8, 62), "MATTENBERG", _ks_font(34), (255, 228, 70), stroke=1)
    dr.rectangle([84, 64, W - 12, 67], fill=(170, 142, 38))
    _ks_draw_centered(dr, (82, 68, W - 10, 92), "KIRCHDITMOLD 3MIN", _ks_font(17), (255, 208, 72), stroke=0)
    _ks_save_jpeg(im, path_led, quality=92)


def _ensure_churchyard_mats(sc: MapScene):
    """Generate compact baseline JPEGs for weathered inscribed churchyard headstones & mown striped lawn."""
    mb = sc.mat_bank
    if not hasattr(_PIL_Image, "new"):
        return
    # 1) Headstone atlas: 4x2 grid of 128x128 weathered stone variants with carved inscriptions & lichen/moss
    key_hs = "ShopSign_KS063_HeadstoneAtlasDE"
    path_hs = os.path.join(mb.cache_dir, "ks063_headstone_atlas.jpg")
    mb._proc_files[key_hs] = path_hs
    rng = random.Random(6309)
    W, H = 512, 256
    im = _PIL_Image.new("RGB", (W, H), (145, 142, 134))
    dr = _PIL_Draw.Draw(im)
    # 8 stone color palettes: sandstone, limestone, grey granite, dark slate, mossy sandstone, lichen grey, red sandstone, aged marble
    palettes = [
        (176, 158, 128), (188, 184, 172), (124, 126, 128), (68, 72, 78),
        (152, 152, 124), (138, 140, 132), (158, 122, 102), (198, 194, 182),
    ]
    moss_cols = [(78, 102, 56), (96, 114, 66), (62, 86, 48), (118, 124, 84)]
    for idx, base in enumerate(palettes):
        col = idx % 4
        row = idx // 4
        x0, y0 = col * 128, row * 128
        # per-pixel subtle grain/streak variation
        for yy in range(128):
            for xx in range(128):
                # vertical rain streaks + block speckle
                streak = int(10 * math.sin(xx * 0.23 + idx * 1.7) + rng.randint(-14, 14))
                grime = -int(18 * max(0.0, (yy - 76) / 52.0))  # darker damp base
                c = tuple(max(8, min(245, int(ch + streak + grime))) for ch in base)
                im.putpixel((x0 + xx, y0 + yy), c)
        # bottom moss / damp lichen border blobs & upper corner lichen spots
        for _ in range(18):
            mx = x0 + rng.randint(4, 124)
            my = y0 + rng.randint(96, 126)
            r = rng.randint(4, 10)
            mc = moss_cols[rng.randrange(4)]
            dr.ellipse([mx - r, my - int(r * 0.6), mx + r, my + int(r * 0.6)], fill=mc)
        for _ in range(10):
            mx = x0 + rng.choice([rng.randint(4, 24), rng.randint(102, 124)])
            my = y0 + rng.randint(8, 90)
            r = rng.randint(2, 6)
            mc = moss_cols[rng.randrange(4)]
            dr.ellipse([mx - r, my - r, mx + r, my + r], fill=mc)
        # subtle carved cross / gothic pediment mark at top + engraved lettering rows
        ink = tuple(max(0, c - 56) for c in base)
        hi = tuple(min(255, c + 38) for c in base)
        if idx % 3 == 0:
            dr.rectangle([x0 + 60, y0 + 14, x0 + 68, y0 + 42], fill=ink)
            dr.rectangle([x0 + 50, y0 + 23, x0 + 78, y0 + 30], fill=ink)
        elif idx % 3 == 1:
            dr.line([(x0 + 40, y0 + 36), (x0 + 64, y0 + 14), (x0 + 88, y0 + 36)], fill=ink, width=3)
        # engraved inscription lines (faint relief with light lower edge)
        for li in range(4):
            ly = y0 + 50 + li * 15
            lx0 = x0 + 20 + rng.randint(0, 8)
            lx1 = x0 + 108 - rng.randint(0, 12)
            dr.rectangle([lx0, ly, lx1, ly + 3], fill=ink)
            dr.rectangle([lx0, ly + 3, lx1, ly + 4], fill=hi)
        # random darkened vertical water drips
        for _ in range(3):
            dx_ = x0 + rng.randint(16, 110)
            dr.line([(dx_, y0 + rng.randint(6, 36)), (dx_, y0 + rng.randint(70, 118))], fill=tuple(max(0, c - 32) for c in base), width=2)
    _ks_save_jpeg(im, path_hs, quality=86)
    # 2) Mown striped cemetery lawn texture (256x256 tileable, lush green mowing bands + fine blade texture)
    key_pav = "ShopSign_KS063_CobblePavingDE"
    path_pav = os.path.join(mb.cache_dir, "ks063_cobble_paving.jpg")
    mb._proc_files[key_pav] = path_pav
    if not os.path.exists(path_pav):
        WP, HP = 256, 256
        imp = _PIL_Image.new("RGB", (WP, HP), (142, 140, 134))
        drp = _PIL_Draw.Draw(imp)
        rngp = random.Random(6311)
        rh = 16
        for ri in range(HP // rh):
            off = 0 if ri % 2 == 0 else 16
            for ci in range(-1, WP // 32 + 1):
                x0 = ci * 32 + off
                base_v = rngp.randint(-16, 16)
                colp = (max(30, min(220, 142 + base_v)), max(30, min(220, 140 + base_v)), max(28, min(215, 133 + base_v)))
                drp.rectangle([x0 + 1, ri * rh + 1, x0 + 31, (ri + 1) * rh - 1], fill=colp)
                drp.line([(x0 + 1, ri * rh + 1), (x0 + 31, ri * rh + 1)], fill=(min(235, colp[0] + 14), min(235, colp[1] + 14), min(230, colp[2] + 14)), width=1)
                drp.line([(x0 + 1, (ri + 1) * rh - 1), (x0 + 31, (ri + 1) * rh - 1)], fill=(max(20, colp[0] - 22), max(20, colp[1] - 22), max(18, colp[2] - 20)), width=1)
        _ks_save_jpeg(imp, path_pav, quality=86)
    key_lawn = "ShopSign_KS063_MownLawnDE"
    path_lawn = os.path.join(mb.cache_dir, "ks063_mown_lawn.jpg")
    mb._proc_files[key_lawn] = path_lawn
    W2, H2 = 256, 256
    im2 = _PIL_Image.new("RGB", (W2, H2), (62, 112, 44))
    dr2 = _PIL_Draw.Draw(im2)
    rng2 = random.Random(6310)
    for yy in range(H2):
        # subtle mowing stripe bands every 32px
        stripe = 1.0 if ((yy // 32) % 2 == 0) else 0.89
        for xx in range(W2):
            n = rng2.randint(-10, 10) + 6 * math.sin(xx * 0.09) * math.cos(yy * 0.07)
            r = max(18, min(130, int((48 + n * 0.6) * stripe)))
            g = max(34, min(170, int((116 + n) * stripe)))
            b = max(14, min(90, int((40 + n * 0.35) * stripe)))
            im2.putpixel((xx, yy), (r, g, b))
    # fine mown blade strokes
    for _ in range(700):
        bx = rng2.randint(0, W2 - 1); by = rng2.randint(0, H2 - 1)
        col_b = (rng2.randint(42, 86), rng2.randint(104, 152), rng2.randint(32, 62))
        dr2.line([(bx, by), (bx + rng2.randint(-2, 2), by + rng2.randint(2, 5))], fill=col_b, width=1)
    _ks_save_jpeg(im2, path_lawn, quality=84)


def _apply_block_tex_diet(sc: MapScene, keys=("concrete_block_de", "concrete_conc", "concrete_layers_de", "concrete_layers", "brick_red_de")):
    """Per-block texture resolution diet for dense blocks so 480px jq82 holds under 2.12 MiB (0 geom loss):
    - concrete wall / block paving / concrete layers maps 256px (keeps roofs/plasters 512px crisp)
    - brick_red_de 256px keeps a genuine brick texture on named houses (e.g. Altes Pfarrhaus) in east_south_tram4
      and unnamed brick houses in east_mid_n while saving ~70 KB per block (lifts both from jq78 to jq82 at 480px).
    - Cycle 11: also applied to west_nw / west_ne (restores jq82/480 after C10 dormers+cars), south_sport (concrete-only
      diet keeps Umspannwerk brick 512px) and zentrum_nw (granite_de 256px curb/church-step trim ~38 KB headroom).
    """
    mb = sc.mat_bank
    if not hasattr(mb, "_diet_saved"):
        mb._diet_saved = set()
    for key in keys:
        if key in mb._tex_specs and key not in mb._diet_saved:
            mb._diet_saved.add(key)
            mb._tex_specs[key] = dict(mb._tex_specs[key], max_dim=256)


def _register_custom_mats(sc: MapScene):
    mb = sc.mat_bank
    if not hasattr(mb, "_diet_saved"):
        mb._diet_saved = set()
    # Pre-pack the shared 1024x512 StVO sign atlas into a crisp 512x256 binary-alpha baseline PNG
    # (NEAREST keeps hard cutout alpha -> ~8 KB vs 58 KB if Blender re-encodes 98 alpha levels).
    try:
        _stv_src = mb._proc_files.get("StvoSignsAtlasDE")
        if _stv_src and os.path.exists(_stv_src) and hasattr(_PIL_Image, "open"):
            _stv_dst = os.path.join(mb.cache_dir, "ks063_stvo_signs_atlas_512.png")
            _im_stv = _PIL_Image.open(_stv_src).convert("RGBA")
            _ar = _im_stv.split()[3].point(lambda v: 255 if v >= 112 else 0)
            _im_stv.putalpha(_ar)
            if _im_stv.size != (512, 256):
                _im_stv = _im_stv.resize((512, 256), _PIL_Image.Resampling.NEAREST)
            _im_stv.save(_stv_dst, format="PNG", optimize=True, compress_level=9)
            mb._proc_files["StvoSignsAtlasDE"] = _stv_dst
    except Exception:
        pass
    for name, rgb, rough, metal, spec in [
        ("SandstoneTrimDE", (0.62, 0.52, 0.38), 0.82, 0.0, 0.20),
        ("ClockFaceDE", (0.93, 0.90, 0.78), 0.45, 0.05, 0.35),
        ("ClockHandDE", (0.07, 0.07, 0.08), 0.45, 0.6, 0.35),
        ("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.5),
        ("ChurchDoorDE", (0.20, 0.13, 0.08), 0.72, 0.0, 0.24),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("wood_bench_de", (0.52, 0.36, 0.20), 0.78, 0.0, 0.22),
        ("AwnGreenDE", (0.16, 0.38, 0.22), 0.82, 0.0, 0.20),
        ("AwnBlueDE", (0.14, 0.28, 0.52), 0.82, 0.0, 0.20),
        ("AwnOchreDE", (0.72, 0.50, 0.18), 0.82, 0.0, 0.20),
        ("AwnCreamDE", (0.82, 0.78, 0.68), 0.82, 0.0, 0.20),
        ("RM_TramRailSteel", (0.24, 0.25, 0.27), 0.32, 0.88, 0.5),
        ("RM_CrosswalkStripeDE", (0.88, 0.88, 0.86), 0.78, 0.0, 0.22),
        ("CatenaryWireSteelDE", (0.05, 0.05, 0.06), 0.5, 0.7, 0.3),
        ("CatenaryMastGreenDE", (0.17, 0.25, 0.20), 0.55, 0.45, 0.32),
        ("PlatformTactileYellowDE", (0.88, 0.74, 0.10), 0.72, 0.0, 0.25),
        ("RedSteelDE", (0.52, 0.12, 0.12), 0.50, 0.45, 0.35),
        ("RM_TramRailBedDE", (0.105, 0.10, 0.098), 0.88, 0.0, 0.22),
        ("ShutterGreenDE", (0.14, 0.24, 0.16), 0.72, 0.0, 0.24),
        ("ShutterBrownDE", (0.30, 0.19, 0.11), 0.74, 0.0, 0.24),
        ("RailIronDE", (0.045, 0.048, 0.052), 0.42, 0.62, 0.36),
        ("BalconySlabDE", (0.44, 0.44, 0.43), 0.86, 0.0, 0.22),
        ("BalconyRailPanelDE", (0.12, 0.14, 0.16), 0.46, 0.42, 0.34),
        ("GraniteDarkDE", (0.18, 0.18, 0.19), 0.78, 0.0, 0.26),
        ("TramKVGWhiteDE", (0.86, 0.88, 0.89), 0.34, 0.16, 0.52),
        ("TramKVGGreenDE", (0.08, 0.38, 0.22), 0.34, 0.14, 0.50),
        ("TramKVGRedDE", (0.74, 0.10, 0.12), 0.34, 0.14, 0.50),
        ("TramDarkRoofDE", (0.10, 0.11, 0.12), 0.52, 0.28, 0.42),
        ("TramGlassDE", (0.07, 0.11, 0.16), 0.12, 0.22, 0.90),
        ("TramChromeDE", (0.68, 0.70, 0.72), 0.22, 0.85, 0.80),
        ("TramLightWhiteDE", (0.94, 0.94, 0.88), 0.25, 0.05, 0.60),
        ("TramLightRedDE", (0.82, 0.07, 0.06), 0.25, 0.05, 0.55),
        ("TramRoofPodDE", (0.22, 0.24, 0.26), 0.44, 0.38, 0.42),
        ("TramInsulatorDE", (0.86, 0.84, 0.78), 0.28, 0.04, 0.55),
        ("ShelterGlassCrispDE", (0.56, 0.74, 0.82), 0.06, 0.15, 0.95),
        ("ShelterGlassSheenDE", (0.74, 0.84, 0.90), 0.08, 0.18, 0.96),
        ("TramGlassMidDE", (0.25, 0.36, 0.47), 0.10, 0.18, 0.92),
        ("TramGlassSheenDE", (0.52, 0.67, 0.80), 0.08, 0.16, 0.94),
        ("TramGlassTopDE", (0.74, 0.86, 0.95), 0.07, 0.14, 0.95),
        ("SoilMulchDE", (0.19, 0.13, 0.08), 0.95, 0.0, 0.10),
        ("GravelWarmDE", (0.56, 0.52, 0.44), 0.92, 0.0, 0.16),
        ("MossStoneDE", (0.27, 0.33, 0.21), 0.90, 0.0, 0.14),
        ("TimberFrameBrownDE", (0.24, 0.15, 0.09), 0.78, 0.0, 0.22),
        ("CatenaryInsulatorDE", (0.87, 0.85, 0.79), 0.26, 0.04, 0.55),
        ("ChimneyBrickKSDE", (0.50, 0.25, 0.19), 0.86, 0.0, 0.18),
    ]:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Roof-tone material variants sharing the exact same clay/slate texture images (0 extra texture KB):
    # exported via glTF baseColorFactor (ShaderNodeMix MULTIPLY) so clay/slate roofs gain rich Hessian hue variation.
    roof_tones = {
        "roof_clay_dark_de": ("roof_clay_de", (0.62, 0.42, 0.34)),
        "roof_clay_amber_de": ("roof_clay_de", (1.00, 0.96, 0.78)),
        "roof_slate_blue_de": ("roof_slate_de", (0.74, 0.86, 1.00)),
        "roof_slate_dark_de": ("roof_slate_de", (0.60, 0.62, 0.66)),
        "roof_slate_graphite_de": ("roof_slate_de", (0.46, 0.49, 0.54)),
        "roof_slate_steel_de": ("roof_slate_de", (0.64, 0.78, 0.94)),
        "roof_slate_silver_de": ("roof_slate_de", (0.82, 0.86, 0.90)),
    }
    base_get = mb.get

    def _patched_get(name):
        import bpy
        if name in roof_tones and name not in bpy.data.materials:
            base_key, mult = roof_tones[name]
            base_get(base_key)
            mat = mb._build_polyhaven_mat(name, dict(mb._tex_specs[base_key]))
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None and bsdf.inputs.get("Base Color") is not None and bsdf.inputs["Base Color"].links:
                src_node = bsdf.inputs["Base Color"].links[0].from_node
                if src_node.type == "TEX_IMAGE":
                    mix = nt.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs["Factor"].default_value = 1.0
                    mix.inputs[7].default_value = (mult[0], mult[1], mult[2], 1.0)
                    nt.links.new(src_node.outputs["Color"], mix.inputs[6])
                    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            mb._blender_mats[name] = name
            return mat
        if name == "cobble_cool_de":
            return base_get("ShopSign_KS063_CobblePavingDE")
        return base_get(name)

    mb.get = _patched_get


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def _ascii_shop_name(s: str) -> str:
    repl = {"Ä": "AE", "Ö": "OE", "Ü": "UE", "ä": "AE", "ö": "OE", "ü": "UE", "ß": "SS",
            "é": "E", "è": "E", "ê": "E", "á": "A", "à": "A", "ç": "C"}
    up = "".join(repl.get(ch, ch) for ch in str(s)).upper()
    keep = "".join(ch if (ch.isalnum() or ch in " -&") else " " for ch in up)
    return " ".join(keep.split())[:20]


def _scan_sidewalks(gt, bld_boxes):
    """Pre-scan residential/living/tertiary/secondary streets & named lanes for clear curb/sidewalk runs (off GM_ASPHALT)."""
    print("[KS-063] scanning sidewalk runs (all residential lanes + secondary/tertiary)...", flush=True)
    sc = MapScene(name="ks063_scan", tiles=TILES, anchor_xz=(2875.0, -7675.0), radius=900.0)
    allowed_hw = {"residential", "living_street", "tertiary", "secondary"}
    runs = []
    seen_key = set()
    for s in gt["osm"]["streets"]:
        hw = s.get("highway")
        nm = (s.get("name") or "").strip()
        if hw not in allowed_hw and not (hw == "service" and nm):
            continue
        geom = s.get("geometry_world") or []
        if len(geom) < 2 or s.get("length_m", 0) < 10:
            continue
        pts_xz = [(p[0], p[1]) for p in geom]
        # skip tiny pieces mostly outside bbox
        if not any(2405 <= p[0] <= 3345 and -8245 <= p[1] <= -7105 for p in pts_xz):
            continue
        for side in (1, -1):
            for run in _scan_edge_run(sc, pts_xz, side, width=1.22, step=2.0):
                mid = run[len(run) // 2]
                key = (round(mid["x"], 0), round(mid["z"], 0), side)
                if key in seen_key:
                    continue
                seen_key.add(key)
                L = sum(math.hypot(run[i + 1]["x"] - run[i]["x"], run[i + 1]["z"] - run[i]["z"]) for i in range(len(run) - 1))
                if L >= 12.0:
                    runs.append(run)
    runs.sort(key=lambda r: -sum(math.hypot(r[i + 1]["x"] - r[i]["x"], r[i + 1]["z"] - r[i]["z"]) for i in range(len(r) - 1)))
    print(f"[KS-063] sidewalk runs found: {len(runs)} total_len={sum(sum(math.hypot(r[i+1]['x']-r[i]['x'], r[i+1]['z']-r[i]['z']) for i in range(len(r)-1)) for r in runs):.0f}m", flush=True)
    return runs


def build_all():
    import bpy

    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    sec = gt["sector"]
    blds = gt["buildings"]
    # Cycle 8: recover small uncovered FSB-only outbuildings (garden sheds / garages, 6-40 m2) that the engine
    # otherwise draws as raw grey LoD2 proxy boxes (e.g. idx 645/646 flanking the commons kiosk).
    try:
        _gt_polys = [[(float(p[0]), float(p[1])) for p in (b.get("polygon_world") or [])] for b in blds]
        _gt_polys = [p for p in _gt_polys if len(p) >= 3]

        def _pip_s(x_, z_, poly_):
            _ins = False
            _n = len(poly_)
            for _i in range(_n):
                _x1, _z1 = poly_[_i]
                _x2, _z2 = poly_[(_i + 1) % _n]
                if ((_z1 > z_) != (_z2 > z_)) and (_x1 + (_x2 - _x1) * (z_ - _z1) / (_z2 - _z1 + 1e-12) > x_):
                    _ins = not _ins
            return _ins

        def _segd_s(px_, pz_, a_, b_):
            _dx, _dz = b_[0] - a_[0], b_[1] - a_[1]
            _l2 = _dx * _dx + _dz * _dz
            _t = max(0.0, min(1.0, ((px_ - a_[0]) * _dx + (pz_ - a_[1]) * _dz) / (_l2 or 1.0)))
            return math.hypot(px_ - (a_[0] + _dx * _t), pz_ - (a_[1] + _dz * _t))

        _prev_trees = []
        try:
            _lm_prev = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
            for _pe in (_lm_prev.get("buildings") or []):
                if _pe.get("sectorId") == SECTOR_ID and "tree_" in str(_pe.get("id", "")):
                    _prev_trees.append((float(_pe.get("x") or 0.0), float(_pe.get("z") or 0.0)))
        except Exception:
            pass
        _synth_n = 0
        _synth_boxes = []
        _synth_polys = []
        _bex_t = 0.40
        _bcen_t = 0.95
        _bbx0, _bbx1, _bbz0, _bbz1 = bbox[0], bbox[1], bbox[2], bbox[3]
        for _fb in (gt.get("fsb", {}).get("buildings") or []):
            _poly = _fb.get("poly") or []
            if len(_poly) < 3:
                continue
            _xs = [float(p[0]) for p in _poly]; _zs = [float(p[1]) for p in _poly]
            _ar = float(_fb.get("area_m2") or 0.0)
            _eh = float(_fb.get("eave_h") or 0.0)
            if _ar < 6.0 or _ar > 40.0 or _eh < 1.8:
                continue
            if not (_bbx0 + 1.0 <= min(_xs) and max(_xs) <= _bbx1 - 1.0 and _bbz0 + 1.0 <= min(_zs) and max(_zs) <= _bbz1 - 1.0):
                continue
            _cx, _cz = float(_fb.get("cx") or (min(_xs) + max(_xs)) * 0.5), float(_fb.get("cz") or (min(_zs) + max(_zs)) * 0.5)
            _cov = False
            _mind = 99.0
            _sv = [(float(p[0]), float(p[1])) for p in _poly]
            for _gp in _gt_polys:
                if _pip_s(_cx, _cz, _gp):
                    _cov = True
                    break
                for _gi in range(len(_gp)):
                    _gg = _segd_s(_cx, _cz, _gp[_gi], _gp[(_gi + 1) % len(_gp)])
                    if _gg < _mind:
                        _mind = _gg
                if _cov or _mind < _bcen_t:
                    break
                # reject if any synth corner/edge comes within _bex_t m of a GT footprint edge or lies inside it
                for _si in range(len(_sv)):
                    _spx, _spz = _sv[_si]
                    _snx, _snz = _sv[(_si + 1) % len(_sv)]
                    if _pip_s(_spx, _spz, _gp):
                        _cov = True
                        break
                    for _gi in range(len(_gp)):
                        _ga = _gp[_gi]; _gb = _gp[(_gi + 1) % len(_gp)]
                        # sample synth edge at 3 points against GT edge
                        for _tt in (0.0, 0.5, 1.0):
                            if _segd_s(_spx + (_snx - _spx) * _tt, _spz + (_snz - _spz) * _tt, _ga, _gb) < _bex_t:
                                _cov = True
                                break
                        if _cov:
                            break
                    if _cov:
                        break
                if _cov:
                    break
            if _cov or _mind < _bcen_t:
                continue
            if any(min(_xs) - 1.0 <= _tx <= max(_xs) + 1.0 and min(_zs) - 1.0 <= _tz <= max(_zs) + 1.0 for _tx, _tz in _prev_trees):
                continue
            # Reject adjacent/overlapping FSB-only polygons (allotment-house clusters): only keep sheds whose
            # polygon is >= 0.45 m clear of every previously accepted synth shed.
            _ovl2 = False
            for _sp2 in _synth_polys:
                _pmin2 = 99.0
                _sp2_closed = _sp2 + [_sp2[0]]
                for _q1 in _sv:
                    if _pip_s(_q1[0], _q1[1], _sp2):
                        _ovl2 = True
                        break
                    for _k2 in range(len(_sp2)):
                        _dd2 = _segd_s(_q1[0], _q1[1], _sp2[_k2], _sp2[(_k2 + 1) % len(_sp2)])
                        if _dd2 < _pmin2:
                            _pmin2 = _dd2
                if _ovl2 or _pmin2 < 0.45:
                    _ovl2 = True
                    break
                for _q2 in _sp2:
                    if _pip_s(_q2[0], _q2[1], _sv):
                        _ovl2 = True
                        break
                if _ovl2:
                    break
            if _ovl2:
                continue
            if any(_sb[0] - 0.4 <= max(_xs) and _sb[1] + 0.4 >= min(_xs) and _sb[2] - 0.4 <= max(_zs) and _sb[3] + 0.4 >= min(_zs) for _sb in _synth_boxes):
                continue
            _synth_boxes.append((min(_xs), max(_xs), min(_zs), max(_zs)))
            _synth_polys.append(_sv)
            blds.append({
                "id": f"fsb_{int(_fb.get('idx', 0))}", "name": "", "shop_name": "", "historic": False, "religion": False,
                "building_type": ("shed" if _ar < 14.0 else "garage"), "height_m": min(_eh, 4.0),
                "area_m2": _ar, "cx": _cx, "cz": _cz,
                "polygon_world": [[float(p[0]), float(p[1])] for p in _poly],
                "roof_shape": "", "roof_colour": "", "levels": None, "_fsb_only": True,
                "_fsb_idx": int(_fb.get("idx", 0)),
            })
            _synth_n += 1
        print(f"[KS-063] Cycle 11 synth FSB-only sheds/garages recovered: {_synth_n}", flush=True)
        # FSB-only polygon boxes for synth-vs-FSB overlap rejection inside _build_fast_building
        _FSB_BOX_S.clear()
        _FSB_COV_S.clear()
        for _fb2 in (gt.get("fsb", {}).get("buildings") or []):
            _pp2 = _fb2.get("poly") or []
            if len(_pp2) < 3:
                continue
            _fx2 = [float(q[0]) for q in _pp2]; _fz2 = [float(q[1]) for q in _pp2]
            if not (_bbx0 + 0.5 <= min(_fx2) and max(_fx2) <= _bbx1 - 0.5 and _bbz0 + 0.5 <= min(_fz2) and max(_fz2) <= _bbz1 - 0.5):
                continue
            _fcx2, _fcz2 = float(_fb2.get("cx") or (min(_fx2) + max(_fx2)) * 0.5), float(_fb2.get("cz") or (min(_fz2) + max(_fz2)) * 0.5)
            for _gp2 in _gt_polys:
                if _pip_s(_fcx2, _fcz2, _gp2):
                    _FSB_COV_S.add(int(_fb2.get("idx", -1)))
                    break
            _FSB_BOX_S.append((min(_fx2), max(_fx2), min(_fz2), max(_fz2), _fb2))
        # GT-only polygon boxes for synth-vs-GT overlap rejection inside _build_fast_building
        _GT_POLYS_S.clear()
        for _gb in blds:
            if _gb.get("_fsb_only"):
                continue
            _gp = _gb.get("polygon_world") or []
            if len(_gp) < 3:
                continue
            _pl = _clean_poly([(float(p[0]), float(p[1])) for p in _gp], eps=0.2, max_pts=10)
            if len(_pl) < 3:
                continue
            _gxx = [p[0] for p in _pl]; _gzz = [p[1] for p in _pl]
            _GT_POLYS_S.append((min(_gxx), max(_gxx), min(_gzz), max(_gzz), _pl))
    except Exception as _e_syn:
        print(f"[KS-063] synth FSB-only scan skipped: {_e_syn}", flush=True)
    global _BLD_BOXES, _BLD_POLYS, _BIG_BLD_POLYS, _CHURCH_POLY, _RAILS_DATA, _KIND0_RAIL_PTS, _ALL_TREE_POS
    _RAILS_DATA = gt["fsb"].get("tram_rails", [])
    _KIND0_RAIL_PTS = []
    for r in _RAILS_DATA:
        if int(r.get("kind", 0)) == 0:
            for p in (r.get("pts") or []):
                _KIND0_RAIL_PTS.append((float(p[0]), float(p[2])))
    _BLD_BOXES = []
    _BLD_POLYS = []
    _BIG_BLD_POLYS = []
    _CHURCH_POLY = []
    for b in blds:
        poly = b.get("polygon_world") or []
        if not poly:
            continue
        if b.get("name") == "Kirche Kirchditmold":
            pol = [(float(p[0]), float(p[1])) for p in poly]
            if len(pol) > 3 and math.hypot(pol[0][0] - pol[-1][0], pol[0][1] - pol[-1][1]) < 1e-4:
                pol = pol[:-1]
            _CHURCH_POLY = pol
            continue
        xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
        box = (min(xs), max(xs), min(zs), max(zs))
        area_bb = (box[1] - box[0]) * (box[3] - box[2])
        if area_bb > 650.0:
            _BIG_BLD_POLYS.append([(float(p[0]), float(p[1])) for p in poly])
        else:
            _BLD_BOXES.append(box)
            pl = _clean_poly(poly, eps=0.2, max_pts=10)
            if len(pl) >= 3:
                _BLD_POLYS.append((box[0], box[1], box[2], box[3], pl))

    # Map real OSM shop names to nearest buildings
    shop_by_bid = {}
    shop_pos_by_bid = {}
    ascii_by_bid = {}
    for nm_b in blds:
        sn = (nm_b.get("shop_name") or "").strip()
        if sn and nm_b.get("name") != "Kirche Kirchditmold" and not nm_b.get("_fsb_only"):
            shop_by_bid[nm_b["id"]] = _ascii_shop_name(sn)
            shop_pos_by_bid[nm_b["id"]] = (float(nm_b["cx"]), float(nm_b["cz"]))
    used_sign = set(shop_by_bid.values())
    for s in gt["osm"].get("shops", []):
        nm_s = (s.get("name") or "").strip()
        if not nm_s:
            continue
        wx, wz = float(s.get("wx", 0.0)), float(s.get("wz", 0.0))
        best = None
        for b in blds:
            if b.get("name") == "Kirche Kirchditmold" or b["id"] in shop_by_bid or b.get("_fsb_only"):
                continue
            poly = b.get("polygon_world") or []
            if not poly:
                continue
            xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
            if not (min(xs) - 18 <= wx <= max(xs) + 18 and min(zs) - 18 <= wz <= max(zs) + 18):
                continue
            d = math.hypot(b["cx"] - wx, b["cz"] - wz)
            if best is None or d < best[0]:
                best = (d, b)
        if best is not None and best[0] <= 18.0:
            label = _ascii_shop_name(nm_s)
            if label and label not in used_sign:
                used_sign.add(label)
                shop_by_bid[best[1]["id"]] = label
                shop_pos_by_bid[best[1]["id"]] = (wx, wz)
                ascii_by_bid[best[1]["id"]] = label
    print(f"[KS-063] mapped {len(shop_by_bid)} shopfronts: {sorted(shop_by_bid.values())}", flush=True)

    # Partition buildings strictly by 8 sub-block boxes
    by_key = {sb["key"]: [] for sb in SUB_BLOCKS}
    for b in blds:
        if b.get("name") == "Kirche Kirchditmold":
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        area = float(b.get("area_m2") or 0.0)
        btype = str(b.get("building_type") or "").lower()
        name = str(b.get("name") or "").strip()
        if not b.get("_fsb_only"):
            if "garage" in btype and area < 10.0 and not (name or b.get("historic")):
                continue
            if area < 12.0 and not (name or b.get("shop_name") or b.get("historic") or b.get("religion")):
                continue
        for sb in SUB_BLOCKS:
            x0, x1, z0, z1 = sb["box"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                by_key[sb["key"]].append(b)
                break

    for sb in SUB_BLOCKS:
        lst = by_key[sb["key"]]
        lst.sort(key=lambda b: (
            -1 if b.get("_fsb_only") else (0 if (b.get("name") or b.get("shop_name") or b.get("historic") or b.get("religion")
                  or b.get("building_type") in ("church", "sports_hall", "retail", "parish_hall", "school", "warehouse", "industrial", "commercial")) else 1),
            -(float(b.get("area_m2") or 0.0) * 0.75 + float(b.get("height_m") or 0.0) * 6.0),
        ))

    # pre-scan sidewalk runs globally (step 2.0m tight stationing on all 5 main streets)
    sidewalk_runs = _scan_sidewalks(gt, _BLD_BOXES)
    sidewalk_by_block = defaultdict(list)
    for run in sidewalk_runs:
        mid = run[len(run) // 2]
        for sb in SUB_BLOCKS:
            x0, x1, z0, z1 = sb["box"]
            if x0 <= mid["x"] < x1 and z0 <= mid["z"] < z1:
                sidewalk_by_block[sb["key"]].append(run)
                break

    # seed global tree separation list from OTHER sectors' trees near bbox + 12m
    _ALL_TREE_POS = []
    try:
        import json as _json
        lm_now = _json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm_now.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID or str(b.get("id", "")) in set(sec.get("existing_landmark_ids", [])):
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 12 <= tx <= bbox[1] + 12 and bbox[2] - 12 <= tz <= bbox[3] + 12:
                    _ALL_TREE_POS.append((tx, tz))
    except Exception:
        pass

    scene_specs = []
    total_blds = 0
    for sb in SUB_BLOCKS:
        k = sb["key"]
        eid = sb["id"]
        x0, x1, z0, z1 = sb["box"]
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.60 + 130.0, 1)
        lst = by_key[k]
        print(f"[KS-063] Building {k} ({len(lst)} candidates)...", flush=True)
        sc = MapScene(name=eid, tiles=TILES, anchor_xz=(anc_x, anc_z), radius=radius)
        sc._ks_bbox = bbox
        _register_custom_mats(sc)
        if k in ("zentrum_s", "zentrum_nw", "east_north_tram4", "east_south_tram4", "east_mid_n", "west_nw", "west_ne"):
            _apply_block_tex_diet(sc)
        elif k == "south_sport":
            _apply_block_tex_diet(sc, keys=("concrete_block_de", "concrete_conc", "concrete_layers_de", "concrete_layers"))
        if k == "zentrum_nw":
            _apply_block_tex_diet(sc, keys=("granite_de",))
        _apply_crisp_signs(sc)
        _ensure_tram_ad_mats(sc)
        _ensure_churchyard_mats(sc)

        # shared shop-sign atlas built from ONLY the signs assigned to buildings in this block
        corridor = k in ("east_north_tram4", "east_mid_n", "east_south_tram4", "zentrum_sw", "zentrum_s", "zentrum_nw")
        pseudo_by_id = {}
        block_sign_labels = set()
        for idx, b in enumerate(lst):
            sl = shop_by_bid.get(b.get("id"))
            if sl:
                block_sign_labels.add(sl)
            elif corridor and not b.get("name") and b.get("building_type") in ("commercial", "retail", "mixed") and (b.get("area_m2") or 0) >= 60 and idx % 2 == 0:
                plab = SHOP_PSEUDO_NAMES[(idx * 3 + len(k) * 5) % len(SHOP_PSEUDO_NAMES)]
                pseudo_by_id[b.get("id")] = plab
                block_sign_labels.add(plab)
        if k == "zentrum_s":
            block_sign_labels.add("KIRCHDITMOLD PLATZ")
        if block_sign_labels and hasattr(_PIL_Image, "new"):
            _ensure_shop_atlas(sc, sorted(block_sign_labels))

        # 1) buildings up to vertex budget (leave room for hero Kirche/sidewalks/street furniture)
        # Keep south_sport slightly tighter so 448px textures hold comfortably under 2.15 MiB
        blk_vm = 34400 if k == "south_sport" else VM
        bld_cap = blk_vm - 3800
        added = 0
        for idx, b in enumerate(lst):
            if len(sc.mesh.verts) >= bld_cap:
                break
            shop_label = shop_by_bid.get(b.get("id")) or pseudo_by_id.get(b.get("id"))
            shop_pos = shop_pos_by_bid.get(b.get("id"))
            if shop_label is not None and shop_pos is None:
                shop_pos = (b["cx"], b["cz"])
            bh = _build_fast_building(sc, b, idx, k, corridor, shop_label, shop_pos, bbox)
            if bh is not None:
                added += 1
        total_blds += added

        # 2) sidewalks & curbs for this block (shared-vertex strips; cap at generous share of remaining budget)
        sw_verts = 0
        sw_cap = 2000 if k == "zentrum_nw" else (7000 if k in ("east_north_tram4", "zentrum_s") else (8500 if k in ("west_nw", "west_ne", "west_sw", "west_se", "north_edeka_w", "north_edeka_e", "zentrum_sw") else 11000))
        for run in sidewalk_by_block.get(k, []):
            if sw_verts >= sw_cap:
                break
            if len(sc.mesh.verts) > blk_vm - 1500 and k != "zentrum_nw":
                break
            v0 = len(sc.mesh.verts)
            _emit_sidewalk_strip(sc, run)
            sw_verts += len(sc.mesh.verts) - v0

        # 3) bespoke details + trees
        if k != "zentrum_nw":
            # Early urban street life: parked cars + KVG bollards + bike racks (before hero details consume budget).
            # zentrum_nw places its curated cars immediately after Kirche inside _details_zentrum_nw instead.
            _place_block_street_life(sc, k)
        tree_cands = []
        _DETAIL_FUNCS[k](sc, sb, tree_cands)
        tree_cands += _generate_block_trees(sc, sb, seed=6300 + len(scene_specs) * 17)
        ntrees = _add_planned_trees(sc, tree_cands, max_trees=(96 if k == "zentrum_nw" else (90 if k == "zentrum_s" else 80)))

        glb = _glb_path(eid)
        ok, rep = export_scene(sc, glb, max_mib=2.12)
        trees_here = list(getattr(sc, "tree_instances", []) or [])
        size_mib = round(os.path.getsize(glb) / (1024.0 * 1024.0), 3)
        print(f"[KS-063] {eid}: blds={added}/{len(lst)} sw_verts={sw_verts} trees={ntrees} size={size_mib} MiB verts={len(sc.mesh.verts)}", flush=True)
        self_trees = []
        for t in trees_here:
            wx = float(t.get("x", 0.0)); wz = float(t.get("z", 0.0))
            if not (bbox[0] + 0.5 < wx < bbox[1] - 0.5 and bbox[2] + 0.5 < wz < bbox[3] - 0.5):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            sp = str(t.get("species", "linden")).lower()
            ty = float(t.get("y", sc.ground_y(wx, wz) - 0.06))
            self_trees.append({
                "x": round(wx, 2), "z": round(wz, 2), "y": round(ty, 2),
                "species": sp, "yaw_deg": float(t.get("yaw_deg", 0.0)),
                "scale": round(float(t.get("scale", 0.9)), 3),
            })
        scene_specs.append({
            "scene": sc, "id": eid, "name": sb["name"], "glb": glb,
            "report": {
                "ok": True, "size_mib": size_mib,
                "collision_boxes": list(getattr(sc, "collision_boxes", []) or []),
                "tree_instances": self_trees, "masks": [],
            },
            "extra_masks": [],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=sec.get("existing_landmark_ids", []))
    print("[KS-063] register_sector_scenes:", {k_: (len(v) if isinstance(v, list) else v) for k_, v in res.items()
                                               if k_ in ("registered", "count", "total_entries", "superseded", "replaced_sector_entries")} if isinstance(res, dict) else res)
    print(f"[KS-063] DONE Cycle 11 build! total_blds={total_blds} scenes={len(scene_specs)}", flush=True)


if __name__ == "__main__":
    build_all()
