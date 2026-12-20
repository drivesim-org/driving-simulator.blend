#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-025 -- Universitaet Kassel / Hollaendischer Platz (Nord-Holland, Tier 1 Hero)
Cycle 1 Builder.

Five disjoint, terrain-grounded sub-block GLBs (each <= 3.45 MiB, baseline SOF0/PNG):
  1. ks025_nw_tram_hauptpost      -- NW: Hollaendischer Platz KVG/NVV tram hub (platforms,
                                     glass shelters, NVV pylons, catenary masts/wires, RM zebra
                                     crosswalks, StVO signs), Hauptpost, Feuerwache, Lutherstrasse
                                     perimeter blocks, Synagoge, west high-rises.
  2. ks025_sw_west_quarter        -- SW: novostar hotel, Incon-Gebaeude, Rewe, Elvan Market,
                                     large SW residential blocks & Moenchebergstrasse corridor.
  3. ks025_central_campus_north   -- Central-North: Universitaetsbibliothek Kassel (bespoke
                                     brick/glass library), ING I "Glaskasten" glazed tower,
                                     Wiso A, Hoersaalzentrum I, FB 02, Schule am Wall,
                                     Geistes-/Kulturwissenschaften, Studentenwohnheim A,
                                     Betriebstechnik, campus plaza paving, book cabinet, bike
                                     racks, hedges, trees.
  4. ks025_central_campus_south   -- Central-South: Campus Center glazed foyer, Zentralmensa,
                                     Wiso B/C, Hoersaalzentrum II, Studentenwohnheim B/C,
                                     Max Kade, K 19, Werkstattgebaeude, HoPla Kinderhaus,
                                     Henschelschornstein, campus south promenade.
  5. ks025_east_henschel_giesshaus -- East: ING III red-clinker Henschel studio hall, IT
                                     Servicecentrum, Giesshaus copper dome, Institut fuer Musik,
                                     Campus Carree, ING II, Verwaltung, International House.

Strictly ASCII / English (0 Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import math
import os
import random
import sys

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw

from mapkit import MapScene, furniture_de
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.architecture import _face_pt
import kassel_builder_kit as kbk

SECTOR_ID = "KS-025"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-025"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
SIDEWALK_CACHE = os.path.join(BUILD_DIR, "sidewalk_walks_c4.json")

TILES = [(413, 383), (413, 384), (413, 385), (414, 383), (414, 384), (414, 385)]
BBOX = (6700.0, 7450.0, -8060.0, -7480.0)

BLOCK_BOUNDS = {
    "1A": (6700.25, 6945.0, -7780.0, -7480.25),
    "1B": (6945.0, 7049.75, -7780.0, -7480.25),
    "2A": (6700.25, 6900.0, -8059.75, -7780.0),
    "2B": (6900.0, 7049.75, -8059.75, -7780.0),
    "3": (7050.0, 7315.0, -7790.0, -7480.25),
    "4": (7050.0, 7315.0, -8059.75, -7790.0),
    "5": (7315.0, 7449.75, -8059.75, -7480.25),
}
STREET_TIER = {}
GEN_SHOP_BUDGET = {"used": 0, "max": 0}
RICH_BLDS = set()
GEN_SHOPS = {}
ACTIVE_BOUNDS = {"box": None}
BLD_POLYS = []
HUB_DECKS = []
ACTIVE_WALKS = []
ACTIVE_WALLS = []


def walk_dist_xz(x, z):
    """Distance from (x, z) to nearest active sidewalk ribbon centerline (minus half width)."""
    best = 99.0
    for pts, hw in ACTIVE_WALKS:
        for i in range(len(pts) - 1):
            d = _seg_d(x, z, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) - hw
            if d < best:
                best = d
    return best


def wall_dist_xz(x, z):
    """Distance from (x, z) to nearest active retaining wall / planted strip / parking bay edge."""
    best = 99.0
    for ax, az, bx, bz, hw in ACTIVE_WALLS:
        d = _seg_d(x, z, ax, az, bx, bz) - hw
        if d < best:
            best = d
    return best


def _pip(x, z, poly):
    c = False
    j = len(poly) - 1
    n = len(poly)
    for i in range(n):
        xi, zi = poly[i]; xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            c = not c
        j = i
    return c


def _seg_d(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def hub_platform_dist(x, z):
    """Distance to tram platform deck polygons (0 inside)."""
    best = 99.0
    for deck in HUB_DECKS:
        pp = deck["poly"]
        if _pip(x, z, pp):
            return 0.0
        for i in range(len(pp)):
            a, b = pp[i], pp[(i + 1) % len(pp)]
            d = _seg_d(x, z, a[0], a[1], b[0], b[1])
            if d < best:
                best = d
    return best


def hub_deck_y(x, z, lift_extra=0.0):
    """Exact top-deck elevation at (x, z) on a tram platform island (fan interpolation)."""
    for deck in HUB_DECKS:
        pp = deck["poly"]
        if not _pip(x, z, pp):
            continue
        n = len(pp)
        cx, cz, cy = deck["cx"], deck["cz"], deck["cy"]
        tys = deck["ys"]
        for i in range(n):
            j = (i + 1) % n
            a = pp[i]; b = pp[j]
            # barycentric in XZ
            v0x, v0z = b[0] - a[0], b[1] - a[1]
            v1x, v1z = cx - a[0], cz - a[1]
            v2x, v2z = x - a[0], z - a[1]
            den = v0x * v1z - v1x * v0z
            if abs(den) < 1e-9:
                continue
            u = (v2x * v1z - v1x * v2z) / den
            v = (v0x * v2z - v2x * v0z) / den
            w = 1.0 - u - v
            if u >= -1e-4 and v >= -1e-4 and w >= -1e-4:
                return (u * tys[i] + v * tys[j] + w * cy) + lift_extra
        return cy + lift_extra
    return None


def bld_dist_xz(x, z):
    """Distance from (x, z) to nearest GT building footprint polygon (0 inside)."""
    best = 99.0
    for poly, bb in BLD_POLYS:
        if x < bb[0] - best or x > bb[1] + best or z < bb[2] - best or z > bb[3] + best:
            continue
        inside = False
        n = len(poly)
        j = n - 1
        for i in range(n):
            xi, zi = poly[i]; xj, zj = poly[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                inside = not inside
            j = i
        if inside:
            return 0.0
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dz * dz
            if L2 < 1e-9:
                d = math.hypot(x - a[0], z - a[1])
            else:
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / L2))
                d = math.hypot(x - (a[0] + dx * t), z - (a[1] + dz * t))
            if d < best:
                best = d
    return best


def init_bld_polys(gt):
    BLD_POLYS.clear()
    for b in gt["buildings"]:
        poly = b.get("_poly") or choose_poly(b)[0]
        xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
        BLD_POLYS.append(([(float(p[0]), float(p[1])) for p in poly], (min(xs), max(xs), min(zs), max(zs))))
GENERIC_SHOPS = [
    "KIOSK NORD", "CAFE HOLLAENDISCH", "BAECKEREI", "FRISEUR", "MARKT",
    "TEXTIL HAUS", "APOTHEKE", "BISTRO ATELIER", "STUDIO NORD", "REISEBUERO",
    "OPTIK KASSEL", "FUSSPFLEGE", "IMBISS HAUS", "BLOOMEN", "GETRAENKE",
    "ELEKTRO NORD", "DROGERIE", "FEINKOST", "SCHREIBWAREN", "BACKSTUBE",
]
HP_SUB_IDS = {"way/258572019", "way/1204614090", "way/1204614091", "way/260689897"}


# ==============================================================================
# 1. Material registration & custom signage
# ==============================================================================
MAT_SPECS = [
    ("UniGlassBlueDE", (0.12, 0.22, 0.30), 0.16, 0.25, 0.65),
    ("UniGlassDarkDE", (0.07, 0.12, 0.16), 0.14, 0.30, 0.70),
    ("UniMullionAluDE", (0.68, 0.70, 0.72), 0.34, 0.72, 0.42),
    ("UniCanopyWhiteDE", (0.86, 0.87, 0.85), 0.52, 0.10, 0.30),
    ("UniPanelLightDE", (0.78, 0.77, 0.73), 0.74, 0.04, 0.22),
    ("UniPanelWarmDE", (0.64, 0.56, 0.44), 0.80, 0.02, 0.20),
    ("HenschelBrickDE", (0.42, 0.15, 0.10), 0.86, 0.00, 0.16),
    ("HenschelBrickDarkDE", (0.32, 0.11, 0.08), 0.88, 0.00, 0.14),
    ("UniBrickPaleDE", (0.58, 0.34, 0.24), 0.86, 0.00, 0.16),
    ("CopperPatinaDE", (0.18, 0.44, 0.36), 0.62, 0.30, 0.28),
    ("CopperRibDE", (0.11, 0.30, 0.25), 0.56, 0.42, 0.30),
    ("TerraceStoneDE", (0.40, 0.38, 0.34), 0.85, 0.00, 0.20),
    ("TerraceCapDE", (0.62, 0.60, 0.55), 0.80, 0.00, 0.22),
    ("CampusPaveWarmDE", (0.66, 0.62, 0.56), 0.82, 0.00, 0.20),
    ("CampusPaveDarkDE", (0.34, 0.33, 0.32), 0.84, 0.00, 0.18),
    ("TactileYellowDE", (0.86, 0.66, 0.05), 0.76, 0.00, 0.20),
    ("KvgBlueDE", (0.045, 0.16, 0.52), 0.42, 0.08, 0.32),
    ("CatenaryWireDE", (0.14, 0.15, 0.16), 0.52, 0.58, 0.32),
    ("BollardSteelDE", (0.18, 0.20, 0.23), 0.40, 0.62, 0.36),
    ("WhitePaintDE", (0.88, 0.88, 0.86), 0.65, 0.00, 0.24),
    ("BookKioskWoodDE", (0.36, 0.22, 0.11), 0.70, 0.00, 0.22),
    ("PitchDarkDE", (0.06, 0.07, 0.08), 0.72, 0.05, 0.20),
    ("BikeFrameRedDE", (0.55, 0.08, 0.08), 0.42, 0.55, 0.36),
    ("AwningRedDE", (0.52, 0.07, 0.07), 0.78, 0.00, 0.20),
    ("AwningBurgundyDE", (0.34, 0.05, 0.10), 0.78, 0.00, 0.20),
    ("AwningGreenDE", (0.08, 0.30, 0.14), 0.78, 0.00, 0.20),
    ("AwningBlueDE", (0.08, 0.18, 0.44), 0.78, 0.00, 0.20),
    ("AwningNavyDE", (0.05, 0.09, 0.22), 0.78, 0.00, 0.20),
    ("AwningYellowDE", (0.68, 0.44, 0.06), 0.78, 0.00, 0.20),
    ("AwningCreamDE", (0.72, 0.66, 0.52), 0.80, 0.00, 0.20),
    ("AwningTealDE", (0.06, 0.32, 0.34), 0.78, 0.00, 0.20),
    ("RM_CrosswalkStripeDE", (0.86, 0.86, 0.84), 0.82, 0.00, 0.20),
    ("RM_TramRailSteelDE", (0.28, 0.30, 0.34), 0.32, 0.82, 0.45),
    # Cycle 4 materials: reflective skybridge glazing, warm cross-bridge interior, terrace copings
    ("SkybridgeGlassDE", (0.36, 0.52, 0.64), 0.16, 0.30, 0.80),
    ("InteriorWarmDE", (0.78, 0.72, 0.60), 0.64, 0.00, 0.22),
    ("ShopSignFrameDE", (0.10, 0.11, 0.13), 0.44, 0.35, 0.34),
    ("SkybridgeFrameDE", (0.72, 0.74, 0.76), 0.28, 0.78, 0.46),
    ("SkybridgeWarmDE", (0.88, 0.70, 0.40), 0.42, 0.08, 0.34),
    ("SkybridgeLitDE", (0.88, 0.74, 0.46), 0.38, 0.04, 0.30),
    # Cycle 5 materials: planted median/promenade soil & brighter skybridge ribbons
    ("MulchSoilDE", (0.20, 0.14, 0.09), 0.88, 0.00, 0.14),
]

SIGN_DEFS = [
    ("ShopSign_ks025_campuscenterde", "CAMPUS CENTER", (24, 42, 72), (248, 250, 252), "UNI KASSEL", (240, 204, 92), 512, 128),
    ("ShopSign_ks025_bibliothekde", "BIBLIOTHEK", (34, 38, 44), (248, 246, 240), "UNI KASSEL", (218, 222, 226), 512, 128),
    ("ShopSign_ks025_mensade", "MENSA KASSEL", (176, 34, 36), (252, 248, 240), "ZENTRALMENSA", (248, 224, 160), 512, 128),
    ("ShopSign_ks025_unikasselde", "UNI KASSEL", (20, 30, 48), (250, 250, 250), "CAMPUS NORD-HOLLAND", (238, 198, 80), 512, 128),
    ("ShopSign_ks025_ingi", "INGENIEURWISSENSCHAFTEN", (26, 36, 48), (242, 246, 250), "GLASKASTEN", (190, 214, 236), 512, 128),
    ("ShopSign_ks025_rewede", "REWE", (20, 120, 56), (252, 252, 250), None, None, 384, 128),
    ("ShopSign_ks025_novostarde", "NOVOSTAR", (28, 34, 44), (246, 246, 248), "HOTEL KASSEL", (220, 188, 88), 512, 128),
    ("ShopSign_ks025_hoplade", "HOPLA", (38, 64, 104), (250, 250, 250), "UNI KASSEL", (240, 204, 92), 512, 128),
    ("ShopSign_ks025_giesshausde", "GIESSHAUS", (46, 34, 24), (238, 226, 198), "UNI KASSEL", (216, 188, 128), 512, 128),
    ("ShopSign_ks025_fb6", "FB 6 ARCHITEKTUR", (42, 24, 18), (240, 230, 212), "UNI KASSEL", (224, 196, 140), 512, 128),
    ("ShopSign_ks025_ing3de", "INGENIEURWISS. III", (42, 24, 18), (240, 230, 212), "HOLLAENDISCHER PLATZ", (224, 196, 140), 512, 128),
    ("ShopSign_ks025_wisode", "WISO", (32, 44, 62), (246, 246, 248), "WIRTSCHAFTSWISS.", (214, 192, 126), 512, 128),
    ("ShopSign_ks025_ayaso", "AYASOFYA", (128, 28, 24), (252, 244, 224), "BAECKEREI", (244, 208, 120), 512, 128),
    ("ShopSign_ks025_akgul", "AKGUEL", (86, 42, 74), (252, 246, 236), "PATISSERIE", (244, 214, 148), 512, 128),
    ("ShopSign_ks025_elvan", "ELVAN MARKET", (22, 108, 44), (250, 250, 244), "SUPERMARKT / OSM", (232, 214, 92), 512, 128),
    ("ShopSign_ks025_sedruck", "SEDRUCK", (30, 58, 108), (248, 250, 252), "COPY & DRUCK", (226, 200, 110), 512, 128),
    ("ShopSign_ks025_unifriseur", "UNI-FRISEUR", (64, 36, 76), (252, 248, 252), None, None, 512, 128),
    ("ShopSign_ks025_uniladen", "UNI LADEN", (28, 98, 56), (250, 250, 246), "LEBENSMITTEL", (240, 210, 96), 512, 128),
    ("ShopSign_ks025_mixmarkt", "MIX MARKT", (156, 28, 30), (252, 246, 240), None, None, 512, 128),
    ("ShopSign_ks025_unibuch", "UNIBUCH", (42, 56, 96), (250, 250, 252), "UNI BUCHHANDLUNG", (230, 200, 124), 512, 128),
    ("ShopSign_ks025_kopier", "COPY SHOP", (42, 48, 56), (246, 248, 250), "GALAKTIKA / PRINT", (226, 206, 128), 512, 128),
    ("ShopSign_ks025_hstopde", "H", (248, 204, 24), (0, 82, 48), "KVG / NVV", (0, 60, 36), 256, 256),
    ("ShopSign_ks025_kvgtotde", "HOPLA", (18, 60, 132), (250, 250, 250), "KVG / NVV TRAM", (244, 204, 72), 512, 128),
    ("ShopSign_ks025_hauptpostde", "HAUPTPOST", (182, 32, 30), (252, 246, 236), "KASSEL", (248, 216, 128), 512, 128),
    ("ShopSign_ks025_feuerwehrde", "FEUERWACHE", (142, 28, 24), (250, 244, 232), "KASSEL", (244, 210, 132), 512, 128),
    ("ShopSign_ks025_schulede", "SCHULE AM WALL", (46, 62, 88), (248, 248, 250), "KASSEL", (230, 206, 134), 512, 128),
    ("ShopSign_ks025_dfi", "HOPLA  1  |  04 KASSEL HBF  |  2 MIN", (8, 12, 18), (250, 208, 36), "NEXT:  2  |  3  |  6  |  REGIOTRAM", (236, 236, 232), 512, 160),
    ("ShopSign_ks025_ticket", "KVG TICKETS", (12, 54, 128), (250, 250, 252), "FAHRKARTEN / NVV", (244, 204, 72), 384, 160),
    ("ShopSign_ks025_dfi2", "ABFAHRT  |  4  6  7  2  |  KASSEL", (8, 12, 18), (250, 208, 36), "HOLLAENDISCHER PLATZ", (224, 230, 236), 512, 160),
]


def make_sign_tex(scene, name, text, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    path = os.path.join(scene.mat_bank.cache_dir, f"{name}.jpg")
    scene.mat_bank._proc_files[name] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    fsize = 60 if len(text) <= 9 else (48 if len(text) <= 14 else (36 if len(text) <= 20 else 28))
    if sub_text:
        _draw_centered(dr, (12, 4, w - 12, int(h * 0.72)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (12, int(h * 0.68), w - 12, h - 6), sub_text, _load_font(24), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=86)


def register_custom_materials(scene, signs=()):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in MAT_SPECS:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
    for name, text, bg, fg, sub, subrgb, w, h in SIGN_DEFS:
        if name in signs:
            make_sign_tex(scene, name, text, bg, fg, sub, subrgb, w, h)


# ==============================================================================
# 2. World-space geometry helpers (terrain-grounded, outward normals)
# ==============================================================================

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


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.5, smooth=False, expected_n=None, uv_rect=None):
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, expected_n)
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        w = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        h = math.sqrt(sum((pts[3][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    if flipped:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_tri_world(scene, p0, p1, p2, mat, uv_scale=2.5, expected_n=None, smooth=False):
    pts = [p0, p1, p2]
    if expected_n is not None:
        a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [p0, p2, p1]
    loc = [scene.to_local(*p) for p in pts]
    inv = 1.0 / max(0.1, float(uv_scale))
    w = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) * inv
    h = math.hypot(pts[2][0] - pts[0][0], pts[2][1] - pts[0][1]) * inv
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (w, 0.0), (0.0, h)], smooth=smooth)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, ly0, lz0 = scene.to_local(wx0, wy0, wz1)
    lx1, ly1, lz1 = scene.to_local(wx1, wy1, wz0)
    scene.mesh.add_box_world(
        (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1)),
        (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1)),
        mat, uv_scale=1.0 / max(0.1, float(uv_scale)), skip_bottom=skip_bottom,
    )


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.5, skip_bottom=False):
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


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=10, uv_scale=2.0, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom,
                                  uv_scale=1.0 / max(0.1, float(uv_scale)))


def safe_spot(scene, wx, wz, pad=0.75, max_r=9.0, margin=1.5, avoid_bld=0.0, bld_pad=0.0):
    fsb = scene.fsb
    abox = ACTIVE_BOUNDS.get("box")
    if abox is not None:
        bx0, bx1, bz0, bz1 = abox
        bx0 += 0.6; bx1 -= 0.6; bz0 += 0.6; bz1 -= 0.6
    else:
        bx0, bx1, bz0, bz1 = BBOX
        bx0 += margin; bx1 -= margin; bz0 += margin; bz1 -= margin

    def ok(x, z):
        if not (bx0 <= x <= bx1 and bz0 <= z <= bz1):
            return False
        if fsb.has_asphalt_pad(x, z, pad=pad):
            return False
        if scene.is_asphalt(x, z):
            return False
        if avoid_bld > 0.0 and bld_dist_xz(x, z) < avoid_bld + bld_pad:
            return False
        if HUB_DECKS and hub_platform_dist(x, z) < 0.42:
            return False
        if ACTIVE_WALKS and walk_dist_xz(x, z) < 0.12 + pad * 0.62:
            return False
        if ACTIVE_WALLS and wall_dist_xz(x, z) < 0.18 + pad * 0.30:
            return False
        return True

    if ok(wx, wz):
        return wx, wz
    for r in (0.8, 1.5, 2.3, 3.2, 4.3, 5.6, 7.2, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if ok(tx, tz):
                return tx, tz
    return None


def poly_area_xz(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def rect_poly(cx, cz, w, d, yaw_deg=0.0):
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    hw, hd = w * 0.5, d * 0.5
    return [(cx + lx * c + lz * s, cz - lx * s + lz * c) for lx, lz in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]


def footprint_ground(scene, footprint_xz):
    xs = [float(p[0]) for p in footprint_xz]
    zs = [float(p[1]) for p in footprint_xz]
    cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
    ys = [float(scene.ground_y(x, z)) for x, z in footprint_xz] + [float(scene.ground_y(cx, cz))]
    return min(ys), max(ys), cx, cz


def add_fascia_sign(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.22):
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw, hh = width * 0.5, height * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * depth * 0.5,
                wy + sy * hh,
                wz + tz * su * hw + nz * sn * depth * 0.5)

    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat, uv_scale=2.0,
                   expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), "UniMullionAluDE",
                   expected_n=(-nx, 0, -nz))
    add_quad_world(scene, P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1), "UniMullionAluDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, -1, -1), P(-1, -1, -1), "UniMullionAluDE", expected_n=(0, -1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1), P(-1, -1, -1), "UniMullionAluDE",
                   expected_n=(-tx, 0, -tz))
    add_quad_world(scene, P(1, -1, 1), P(1, 1, 1), P(1, 1, -1), P(1, -1, -1), "UniMullionAluDE",
                   expected_n=(tx, 0, tz))


def add_rm_stripes(scene, p0, p1, n_stripes=5, stripe_len=0.55, stripe_w=0.50, step=1.0, lift=0.018):
    """Flush RM_* zebra crosswalk: stripes run parallel to p0->p1 corridor, laid across walking direction.
    p0->p1 is the walking path centerline; stripes perpendicular to walking direction."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    total = (n_stripes - 1) * step
    placed = 0
    for k in range(n_stripes):
        off = -total * 0.5 + k * step
        cx, cz = mx + ux * off, mz + uz * off
        # stripe rectangle: along u = stripe_w, along v = stripe_len/2? In European zebra each stripe runs across walking direction
        corners = []
        for sv, su in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            # su along walking direction (half stripe_w), sv across corridor (half stripe_len)
            corners.append((cx + ux * su * stripe_w * 0.5 + vx * sv * stripe_len,
                            cz + uz * su * stripe_w * 0.5 + vz * sv * stripe_len))
        # require all corners on asphalt (otherwise skip this stripe)
        if not all(scene.is_asphalt(cx_, cz_) for cx_, cz_ in corners):
            continue
        ys = [scene.road_y(cx_, cz_) + lift for cx_, cz_ in corners]
        if min(ys) - max(ys) > 1.2:
            continue
        wpts = [(corners[0][0], ys[0], corners[0][1]), (corners[1][0], ys[1], corners[1][1]),
                (corners[2][0], ys[2], corners[2][1]), (corners[3][0], ys[3], corners[3][1])]
        locs = [scene.to_local(*p) for p in wpts]
        scene.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_CrosswalkStripeDE", uv_scale=2.0, force_up=True)
        placed += 1
    return placed


# ==============================================================================
# 3. Polygon cleaning & compact facades for non-rectangular footprints
# ==============================================================================

def clean_simple_poly(scene, poly, bbox, margin=0.55, max_pts=28, protect_pad=0.25):
    x0, x1, z0, z1 = bbox
    pts = []
    for p in poly:
        q = (max(x0 + margin, min(x1 - margin, float(p[0]))), max(z0 + margin, min(z1 - margin, float(p[1]))))
        if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 0.35:
            pts.append(q)
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.35:
        pts.pop()
    if len(pts) < 3:
        return pts
    fsb = scene.fsb

    def edge_clear(a, b):
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            ex = a[0] + (b[0] - a[0]) * t
            ez = a[1] + (b[1] - a[1]) * t
            if fsb.has_asphalt_pad(ex, ez, pad=protect_pad):
                return False
        return True

    while len(pts) > max_pts:
        order = sorted(
            range(len(pts)),
            key=lambda i: abs(0.5 * ((pts[i][0] - pts[i - 1][0]) * (pts[(i + 1) % len(pts)][1] - pts[i - 1][1]) -
                                      (pts[(i + 1) % len(pts)][0] - pts[i - 1][0]) * (pts[i][1] - pts[i - 1][1])))
            + (1e5 if math.hypot(pts[(i + 1) % len(pts)][0] - pts[i - 1][0],
                                 pts[(i + 1) % len(pts)][1] - pts[i - 1][1]) > 70.0 else 0.0),
        )
        done = False
        for i in order[:12]:
            a, c = pts[i - 1], pts[(i + 1) % len(pts)]
            if math.hypot(c[0] - a[0], c[1] - a[1]) < 1.2 and len(pts) > 4:
                continue
            if edge_clear(a, c):
                pts.pop(i)
                done = True
                break
        if not done:
            break
    # collapse very short edges
    changed = True
    while changed and len(pts) > 4:
        changed = False
        for i in range(len(pts)):
            if math.hypot(pts[i][0] - pts[(i + 1) % len(pts)][0], pts[i][1] - pts[(i + 1) % len(pts)][1]) < 0.9:
                pts.pop((i + 1) % len(pts))
                changed = True
                break
    if poly_area_xz(pts) < 0:
        pts.reverse()
    return pts


def emit_compact_windows(scene, poly, gmin, gmax, top_y, wall_mat, frame_mat="WhiteFrameDE",
                         floor_h=3.15, win_w=1.55, win_h=1.55, margin=0.85, min_face=3.6,
                         band_mode=False, bay_spacing=3.9, max_floors=6):
    """Compact 6-tri/window framed THA7WindowAtlasDE windows + projecting sills on polygon faces."""
    n = len(poly)
    wall_h = top_y - gmax
    floors = max(1, min(max_floors, int(round(wall_h / floor_h))))
    fh = wall_h / float(floors)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < min_face:
            continue
        nx, nz = dz / L, -dx / L
        ux, uz = dx / L, dz / L
        m = min(margin, L * 0.12)
        span = max(0.5, L - 2.0 * m)
        bays = max(1, min(10, int(round(span / bay_spacing))))
        bay_w = span / float(bays)
        ww = min(win_w, bay_w * (0.78 if band_mode else 0.56))
        wh = min(win_h, fh * (0.55 if band_mode else 0.52))

        def pt_l(u, y, out_d):
            return scene.to_local(a[0] + ux * u + nx * out_d, y, a[1] + uz * u + nz * out_d)

        for fl in range(floors):
            cy = gmax + fl * fh + fh * 0.54
            y0 = max(gmax + 0.35, cy - wh * 0.5)
            y1 = min(top_y - 0.30, cy + wh * 0.5)
            if y1 - y0 < 0.45:
                continue
            for bi in range(bays):
                cu = m + (bi + 0.5) * bay_w
                u0, u1 = cu - ww * 0.5, cu + ww * 0.5
                scene.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.08, y0 - 0.06, 0.025), pt_l(u1 + 0.08, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.08, y1 + 0.06, 0.025), pt_l(u0 - 0.08, y1 + 0.06, 0.025),
                    frame_mat, uv_scale=2.0)
                scene.mesh.add_quad_auto_uv(
                    pt_l(u0, y0, 0.042), pt_l(u1, y0, 0.042),
                    pt_l(u1, y1, 0.042), pt_l(u0, y1, 0.042),
                    "THA7WindowAtlasDE", uv_scale=1.6)
                scene.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.11, y0 - 0.06, 0.025), pt_l(u1 + 0.11, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.11, y0 - 0.06, 0.095), pt_l(u0 - 0.11, y0 - 0.06, 0.095),
                    frame_mat, uv_scale=2.0, force_up=True)


def add_poly_building(scene, name, footprint_xz, height_m, wall_mat="plaster_cream_de",
                      roof_mat="roof_slate_de", frame_mat="WhiteFrameDE", plinth_mat=None,
                      roof_flags=True, windows=True, shop_band=False, collision=True,
                      floor_h=3.15, win_w=1.55, win_h=1.55, bay_spacing=3.9, max_floors=6,
                      band_mode=False):
    """Grounded N-gon building shell (buried skirt, parapet flat roof, optional roof plant, windows)."""
    poly = [(float(p[0]), float(p[1])) for p in footprint_xz]
    if len(poly) < 3:
        return None
    if poly_area_xz(poly) < 0:
        poly.reverse()
    n = len(poly)
    gmin, gmax, cx, cz = footprint_ground(scene, poly)
    base_y = gmin - 1.6
    top_y = gmax + height_m
    plinth_top = gmax + (0.55 if height_m > 6.0 else 0.30)
    parapet_h = 0.55
    eave_y = top_y - parapet_h
    if plinth_mat is None:
        plinth_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"

    # Plinth skirt (below plinth_top) + main wall field (gmax..eave_y)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.2:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene, (a[0] + nx * 0.03, base_y, a[1] + nz * 0.03), (b[0] + nx * 0.03, base_y, b[1] + nz * 0.03),
                       (b[0] + nx * 0.03, top_y, b[1] + nz * 0.03), (a[0] + nx * 0.03, top_y, a[1] + nz * 0.03),
                       wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
        # Dark plinth band
        add_quad_world(scene, (a[0] + nx * 0.05, base_y, a[1] + nz * 0.05), (b[0] + nx * 0.05, base_y, b[1] + nz * 0.05),
                       (b[0] + nx * 0.05, plinth_top, b[1] + nz * 0.05), (a[0] + nx * 0.05, plinth_top, a[1] + nz * 0.05),
                       plinth_mat, uv_scale=2.5, expected_n=(nx, 0, nz))
        # Parapet band
        add_quad_world(scene, (a[0] + nx * 0.14, eave_y, a[1] + nz * 0.14), (b[0] + nx * 0.14, eave_y, b[1] + nz * 0.14),
                       (b[0] + nx * 0.14, top_y, b[1] + nz * 0.14), (a[0] + nx * 0.14, top_y, a[1] + nz * 0.14),
                       wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
        # Parapet top cap towards interior
        add_quad_world(scene, (a[0] + nx * 0.14, top_y, a[1] + nz * 0.14), (b[0] + nx * 0.14, top_y, b[1] + nz * 0.14),
                       (b[0] - nx * 0.24, top_y + 0.05, b[1] - nz * 0.24), (a[0] - nx * 0.24, top_y + 0.05, a[1] - nz * 0.24),
                       plinth_mat, uv_scale=2.5, expected_n=(0, 1, 0))

    # Flat roof deck (slightly below parapet)
    deck_y = top_y - 0.30
    pts_l = [scene.to_local(p[0], deck_y, p[1]) for p in poly]
    scene.mesh.add_poly_world(pts_l, roof_mat, uvs=[(p[0] * 0.14, p[1] * 0.14) for p in poly], smooth=False)

    # Rooftop plant (skylight monitor + HVAC boxes) for larger flat roofs
    span_x = max(p[0] for p in poly) - min(p[0] for p in poly)
    span_z = max(p[1] for p in poly) - min(p[1] for p in poly)
    if roof_flags and span_x > 11.0 and span_z > 11.0:
        sx = min(4.2, span_x * 0.17)
        sz = min(2.1, span_z * 0.11)
        add_box_world(scene, cx - sx, cx + sx, deck_y - 0.05, deck_y + 1.15, cz - sz, cz + sz, "UniGlassDarkDE", 2.2, skip_bottom=True)
        add_box_world(scene, cx - sx - 0.18, cx + sx + 0.18, deck_y + 1.12, deck_y + 1.24, cz - sz - 0.18, cz + sz + 0.18,
                      "UniMullionAluDE", 2.0, skip_bottom=True)
        if span_x > 18.0 and span_z > 14.0:
            for sgn in (-1, 1):
                hx = cx + sgn * min(8.0, span_x * 0.26)
                hz = cz - sgn * min(4.0, span_z * 0.18)
                add_box_world(scene, hx - 1.5, hx + 1.5, deck_y, deck_y + 1.35, hz - 1.0, hz + 1.0, "GalvSteelDE", 2.0, skip_bottom=True)

    if windows:
        emit_compact_windows(scene, poly, gmin, gmax, eave_y, wall_mat, frame_mat=frame_mat,
                             floor_h=floor_h, win_w=win_w, win_h=win_h, bay_spacing=bay_spacing,
                             max_floors=max_floors, band_mode=band_mode)

    if collision:
        try:
            rect_c, metrics = kbk.oriented_rect_from_poly(poly)
            # shrink collider 6% so interior sample points never hit asphalt
            if not kbk.rect_hits_asphalt(scene, rect_c, pad_m=0.1):
                scene.register_collision_box(
                    box_id=name, kind="building",
                    cx=metrics["cx"], cz=metrics["cz"],
                    length=max(2.0, metrics["length"] * 0.92),
                    width=max(2.0, metrics["width"] * 0.92),
                    yaw_deg=metrics["yaw_deg"], base_y=gmin - 0.8, height=height_m + 1.6,
                )
        except Exception:
            pass
    return top_y


def add_glazed_hero_building(scene, name, footprint_xz, height_m, wall_mat="UniPanelLightDE",
                             glass_mat="UniGlassBlueDE", mullion_mat="UniMullionAluDE",
                             roof_mat="roof_metal_de", sign_mat=None, sign_side=0,
                             canopy_front=-1, bands=3, collision=True, add_sign=True, add_collision=True):
    """Modern university hero: recessed glazed curtain strips between concrete spandrels,
    aluminium mullions, roof parapet + plant, optional cantilevered entrance canopy & sign."""
    poly = [(float(p[0]), float(p[1])) for p in footprint_xz]
    if poly_area_xz(poly) < 0:
        poly.reverse()
    n = len(poly)
    gmin, gmax, cx, cz = footprint_ground(scene, poly)
    base_y = gmin - 1.6
    top_y = gmax + height_m
    parapet_h = 0.85
    plinth_top = gmax + 0.55

    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]), (b[0], plinth_top, b[1]), (a[0], plinth_top, a[1]),
                       "plinth_dark_de", uv_scale=3.0, expected_n=(nx, 0, nz))
        # Continuous corner piers connect all horizontal bands into one grounded structural shell
        add_box_world(scene, a[0] - 0.10, a[0] + 0.10, base_y, top_y, a[1] - 0.10, a[1] + 0.10,
                      mullion_mat, 2.0, skip_bottom=True)

    band_h = (top_y - parapet_h - plinth_top) / float(bands)
    for bi in range(bands):
        y0 = plinth_top + bi * band_h
        y1 = y0 + band_h
        sp_top = y0 + band_h * 0.30
        gl_bot = sp_top
        gl_top = y1 - 0.12
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 0.3:
                continue
            nx, nz = dz / L, -dx / L
            add_quad_world(scene, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], sp_top, b[1]), (a[0], sp_top, a[1]),
                           wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
            ia = (a[0] - nx * 0.14, a[1] - nz * 0.14)
            ib = (b[0] - nx * 0.14, b[1] - nz * 0.14)
            add_quad_world(scene, (ia[0], gl_bot, ia[1]), (ib[0], gl_bot, ib[1]), (ib[0], gl_top, ib[1]), (ia[0], gl_top, ia[1]),
                           glass_mat, uv_scale=2.2, expected_n=(nx, 0, nz))
            add_quad_world(scene, (a[0], gl_top, a[1]), (b[0], gl_top, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]),
                           mullion_mat, uv_scale=2.0, expected_n=(nx, 0, nz))
            if L > 12.0:
                n_mul = max(2, int(round(L / 5.8)))
                for k in range(1, n_mul):
                    t = k / float(n_mul)
                    px, pz = a[0] + dx * t - nx * 0.02, a[1] + dz * t - nz * 0.02
                    # slim vertical mullion as 2-tri flat strip on wall plane
                    mu = 0.06
                    p0w = (px - nz * mu, gl_bot, pz + nx * mu)
                    p1w = (px + nz * mu, gl_bot, pz - nx * mu)
                    p2w = (px + nz * mu, gl_top, pz - nx * mu)
                    p3w = (px - nz * mu, gl_top, pz + nx * mu)
                    add_quad_world(scene, p0w, p1w, p2w, p3w, mullion_mat, uv_scale=2.0, expected_n=(nx, 0, nz))

    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene, (a[0], top_y - parapet_h, a[1]), (b[0], top_y - parapet_h, b[1]),
                       (b[0], top_y, b[1]), (a[0], top_y, a[1]), wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
        ox, oz = nx * 0.20, nz * 0.20
        add_quad_world(scene, (a[0], top_y, a[1]), (b[0], top_y, b[1]),
                       (b[0] - ox, top_y + 0.06, b[1] - oz), (a[0] - ox, top_y + 0.06, a[1] - oz),
                       mullion_mat, uv_scale=2.5, expected_n=(0, 1, 0))

    deck_y = top_y - 0.14
    pts_l = [scene.to_local(p[0], deck_y, p[1]) for p in poly]
    scene.mesh.add_poly_world(pts_l, roof_mat, uvs=[(p[0] * 0.12, p[1] * 0.12) for p in poly], smooth=False)

    span_x = max(p[0] for p in poly) - min(p[0] for p in poly)
    span_z = max(p[1] for p in poly) - min(p[1] for p in poly)
    if span_x > 10 and span_z > 10:
        sx = min(4.5, span_x * 0.18)
        sz = min(2.2, span_z * 0.12)
        add_box_world(scene, cx - sx, cx + sx, deck_y - 0.05, deck_y + 1.15, cz - sz, cz + sz, "UniGlassDarkDE", 2.2, skip_bottom=True)
        add_box_world(scene, cx - sx - 0.2, cx + sx + 0.2, deck_y + 1.12, deck_y + 1.25, cz - sz - 0.2, cz + sz + 0.2,
                      mullion_mat, 2.0, skip_bottom=True)
        for sgn in (-1, 1):
            hx = cx + sgn * min(7.5, span_x * 0.26)
            hz = cz - sgn * min(3.5, span_z * 0.18)
            add_box_world(scene, hx - 1.5, hx + 1.5, deck_y, deck_y + 1.40, hz - 1.0, hz + 1.0, "GalvSteelDE", 2.0, skip_bottom=True)
            add_box_world(scene, hx - 1.2, hx + 1.2, deck_y + 1.40, deck_y + 1.52, hz - 0.8, hz + 0.8, "DarkMetalFrameDE", 1.8, skip_bottom=True)

    # Entrance canopy + fascia sign
    if 0 <= canopy_front < n:
        a, b = poly[canopy_front], poly[(canopy_front + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L > 4.0:
            nx, nz = dz / L, -dx / L
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            tx, tz = dx / L, dz / L
            cw = min(L * 0.55, 12.0)
            cy = gmax + 3.75
            # only build canopy protrusion if outward strip is clear of asphalt
            prot = 2.7
            probe_ok = True
            for su in (-0.5, 0.0, 0.5):
                for sn in (0.5, prot):
                    if scene.fsb.has_asphalt_pad(mx + tx * cw * su + nx * sn, mz + tz * cw * su + nz * sn, pad=0.25):
                        probe_ok = False
            if probe_ok:
                p1 = (mx - tx * cw * 0.5 + nx * 0.1, cy, mz - tz * cw * 0.5 + nz * 0.1)
                p2 = (mx + tx * cw * 0.5 + nx * 0.1, cy, mz + tz * cw * 0.5 + nz * 0.1)
                p3 = (mx + tx * cw * 0.5 + nx * prot, cy - 0.10, mz + tz * cw * 0.5 + nz * prot)
                p4 = (mx - tx * cw * 0.5 + nx * prot, cy - 0.10, mz - tz * cw * 0.5 + nz * prot)
                add_quad_world(scene, p4, p3, p2, p1, "UniCanopyWhiteDE", uv_scale=2.5, expected_n=(0, 1, 0))
                add_quad_world(scene, (p1[0], cy - 0.24, p1[2]), (p2[0], cy - 0.24, p2[2]),
                               (p3[0], cy - 0.34, p3[2]), (p4[0], cy - 0.34, p4[2]),
                               "UniCanopyWhiteDE", uv_scale=2.5, expected_n=(0, -1, 0))
                add_quad_world(scene, p4, p3, (p3[0], cy, p3[2]), (p4[0], cy, p4[2]),
                               "UniCanopyWhiteDE", uv_scale=2.5, expected_n=(nx, 0, nz))
                for su in (-0.42, 0.42):
                    px = mx + tx * cw * su + nx * (prot - 0.35)
                    pz = mz + tz * cw * su + nz * (prot - 0.35)
                    if not scene.fsb.has_asphalt_pad(px, pz, pad=0.45):
                        gy = float(scene.ground_y(px, pz))
                        add_cyl_world(scene, px, pz, gy - 0.35, cy - 0.22, 0.11, mullion_mat, segs=8)
                if sign_mat and add_sign:
                    add_fascia_sign(scene, mx + nx * (prot + 0.06), cy + 0.02, mz + nz * (prot + 0.06),
                                    nx, nz, min(cw * 0.85, 9.5), 0.88, sign_mat)
    elif sign_mat and add_sign:
        fi = sign_side % n
        a, b = poly[fi], poly[(fi + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        nx, nz = dz / L, -dx / L
        if not scene.fsb.has_asphalt_pad(0.5 * (a[0] + b[0]) + nx * 0.3, 0.5 * (a[1] + b[1]) + nz * 0.3, pad=0.15):
            add_fascia_sign(scene, 0.5 * (a[0] + b[0]) + nx * 0.25, gmax + 4.2, 0.5 * (a[1] + b[1]) + nz * 0.25,
                            nx, nz, min(L * 0.62, 10.5), 0.95, sign_mat)

    if collision and add_collision:
        try:
            rect_c, metrics = kbk.oriented_rect_from_poly(poly)
            if not kbk.rect_hits_asphalt(scene, rect_c, pad_m=0.1):
                scene.register_collision_box(
                    box_id=name, kind="building",
                    cx=metrics["cx"], cz=metrics["cz"],
                    length=max(2.0, metrics["length"] * 0.92),
                    width=max(2.0, metrics["width"] * 0.92),
                    yaw_deg=metrics["yaw_deg"], base_y=gmin - 0.8, height=height_m + 1.2,
                )
        except Exception:
            pass
    return top_y


def add_henschel_brick_hall(scene, name, footprint_xz, height_m, sign_mat=None, sawtooth=True,
                            factory_bands=True, collision=True, bay_len=6.4):
    """Adapted Henschel red-clinker factory hall for university studios:
    dark red clinker brick walls, pilasters, tall multi-pane studio windows per bay,
    corbelled cornice, watertight flat metal roof deck with repeated sawtooth north-light
    monitors (sawtooth=True) or a clean closed shallow gable prism (sawtooth=False)."""
    poly = [(float(p[0]), float(p[1])) for p in footprint_xz]
    if poly_area_xz(poly) < 0:
        poly.reverse()
    n = len(poly)
    gmin, gmax, cx, cz = footprint_ground(scene, poly)
    base_y = gmin - 1.6
    eave_y = gmax + height_m - 2.2
    corbice_h = 0.72
    y_c = eave_y - corbice_h

    # --- Walls, plinth, pilasters, cornice & studio windows ---
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        nx, nz = dz / L, -dx / L
        add_quad_world(scene, (a[0], base_y, a[1]), (b[0], base_y, b[1]),
                       (b[0], eave_y, b[1]), (a[0], eave_y, a[1]),
                       "HenschelBrickDE", uv_scale=3.2, expected_n=(nx, 0, nz))
        add_quad_world(scene, (a[0] + nx * 0.04, base_y, a[1] + nz * 0.04), (b[0] + nx * 0.04, base_y, b[1] + nz * 0.04),
                       (b[0] + nx * 0.04, gmax + 0.65, b[1] + nz * 0.04), (a[0] + nx * 0.04, gmax + 0.65, a[1] + nz * 0.04),
                       "plinth_dark_de", uv_scale=2.6, expected_n=(nx, 0, nz))
        # Projecting corbelled cornice
        add_quad_world(scene, (a[0] + nx * 0.18, y_c, a[1] + nz * 0.18), (b[0] + nx * 0.18, y_c, b[1] + nz * 0.18),
                       (b[0] + nx * 0.18, eave_y, b[1] + nz * 0.18), (a[0] + nx * 0.18, eave_y, a[1] + nz * 0.18),
                       "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(nx, 0, nz))
        add_quad_world(scene, (a[0], eave_y, a[1]), (b[0], eave_y, b[1]),
                       (b[0] + nx * 0.28, eave_y + 0.08, b[1] + nz * 0.28), (a[0] + nx * 0.28, eave_y + 0.08, a[1] + nz * 0.28),
                       "plinth_dark_de", uv_scale=2.5, expected_n=(0, 1, 0))
        if L < 4.5:
            continue
        n_pil = max(2, int(round(L / bay_len)))
        for k in range(n_pil + 1):
            t = k / float(n_pil)
            px, pz = a[0] + dx * t, a[1] + dz * t
            add_quad_world(scene,
                           (px - nz * 0.26 + nx * 0.14, gmax + 0.55, pz + nx * 0.26 + nz * 0.14),
                           (px + nz * 0.26 + nx * 0.14, gmax + 0.55, pz - nx * 0.26 + nz * 0.14),
                           (px + nz * 0.26 + nx * 0.14, y_c, pz - nx * 0.26 + nz * 0.14),
                           (px - nz * 0.26 + nx * 0.14, y_c, pz + nx * 0.26 + nz * 0.14),
                           "HenschelBrickDarkDE", uv_scale=2.5, expected_n=(nx, 0, nz))
        nb = 2 if factory_bands else 1
        band_h = (y_c - (gmax + 0.9)) / float(nb)
        for bi in range(nb):
            wy0 = gmax + 1.35 + bi * band_h
            wy1 = wy0 + band_h - 0.72
            if wy1 - wy0 < 1.0:
                continue
            for k in range(n_pil):
                t0 = (k + 0.17) / float(n_pil)
                t1 = (k + 0.83) / float(n_pil)
                q0x, q0z = a[0] + dx * t0 + nx * 0.055, a[1] + dz * t0 + nz * 0.055
                q1x, q1z = a[0] + dx * t1 + nx * 0.055, a[1] + dz * t1 + nz * 0.055
                add_quad_world(scene, (q0x, wy0, q0z), (q1x, wy0, q1z), (q1x, wy1, q1z), (q0x, wy1, q0z),
                               "THA7WindowAtlasDE", uv_scale=2.2, expected_n=(nx, 0, nz))
                tm = 0.5 * (t0 + t1)
                mpx, mpz = a[0] + dx * tm + nx * 0.075, a[1] + dz * tm + nz * 0.075
                add_quad_world(scene, (mpx - nz * 0.06, wy0, mpz + nx * 0.06), (mpx + nz * 0.06, wy0, mpz - nx * 0.06),
                               (mpx + nz * 0.06, wy1, mpz - nx * 0.06), (mpx - nz * 0.06, wy1, mpz + nx * 0.06),
                               "PitchDarkDE", uv_scale=2.0, expected_n=(nx, 0, nz))
                tym = wy0 + (wy1 - wy0) * 0.64
                add_quad_world(scene, (q0x, tym - 0.06, q0z), (q1x, tym - 0.06, q1z),
                               (q1x, tym + 0.06, q1z), (q0x, tym + 0.06, q0z),
                               "PitchDarkDE", uv_scale=2.0, expected_n=(nx, 0, nz))

    # --- Watertight roof ---
    roof_cap_y = eave_y + 0.06
    pts_l = [scene.to_local(p[0], roof_cap_y, p[1]) for p in poly]
    scene.mesh.add_poly_world(pts_l, "roof_metal_de", uvs=[(p[0] * 0.14, p[1] * 0.14) for p in poly], smooth=False)

    best_i, best_L = 0, -1.0
    for i in range(n):
        L = math.hypot(poly[(i + 1) % n][0] - poly[i][0], poly[(i + 1) % n][1] - poly[i][1])
        if L > best_L:
            best_L, best_i = L, i
    a, b = poly[best_i], poly[(best_i + 1) % n]
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    tx, tz = dx / L, dz / L
    nx, nz = tz, -tx

    def inside_poly(x, z):
        c = False
        j = n - 1
        for i in range(n):
            xi, zi = poly[i]
            xj, zj = poly[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                c = not c
            j = i
        return c

    ridge_y = roof_cap_y
    if sawtooth:
        ts = [(p[0] - cx) * tx + (p[1] - cz) * tz for p in poly]
        t_min, t_max = min(ts), max(ts)
        ps = [(p[0] - cx) * nx + (p[1] - cz) * nz for p in poly]
        p_min, p_max = min(ps), max(ps)
        p_span = p_max - p_min
        n_rows = max(1, min(4, int(p_span / 20.0)))
        mon_h = 1.55
        for rr in range(n_rows):
            p_off = p_min + p_span * (rr + 0.5) / n_rows
            n_mon = max(2, min(9, int((t_max - t_min) / 13.0)))
            for k in range(n_mon):
                tm = t_min + (t_max - t_min) * (k + 0.5) / n_mon
                mx = cx + tx * tm + nx * p_off
                mz = cz + tz * tm + nz * p_off
                ok_m = all(inside_poly(mx + tx * su + nx * sv, mz + tz * su + nz * sv)
                           for su, sv in ((-5.2, -1.6), (5.2, -1.6), (5.2, 1.6), (-5.2, 1.6), (0, 0), (-5.2, 0), (5.2, 0)))
                if not ok_m:
                    continue
                p_nw = (mx - nx * 1.6, mz - nz * 1.6)
                p_se = (mx + nx * 1.6, mz + nz * 1.6)
                add_quad_world(scene,
                               (p_se[0] - tx * 5.2, roof_cap_y, p_se[1] - tz * 5.2),
                               (p_se[0] + tx * 5.2, roof_cap_y, p_se[1] + tz * 5.2),
                               (p_se[0] + tx * 5.2, roof_cap_y + mon_h, p_se[1] + tz * 5.2),
                               (p_se[0] - tx * 5.2, roof_cap_y + mon_h, p_se[1] - tz * 5.2),
                               "THA7WindowAtlasDE", uv_scale=2.0, expected_n=(nx, 0, nz))
                add_quad_world(scene,
                               (p_nw[0] - tx * 5.2, roof_cap_y, p_nw[1] - tz * 5.2),
                               (p_nw[0] + tx * 5.2, roof_cap_y, p_nw[1] + tz * 5.2),
                               (p_se[0] + tx * 5.2, roof_cap_y + mon_h, p_se[1] + tz * 5.2),
                               (p_se[0] - tx * 5.2, roof_cap_y + mon_h, p_se[1] - tz * 5.2),
                               "roof_metal_de", uv_scale=3.0, expected_n=(-nx * 0.55, 1.0, -nz * 0.55))
                for se_u, sgn in ((-5.2, -1.0), (5.2, 1.0)):
                    q0 = (p_nw[0] + tx * se_u, roof_cap_y, p_nw[1] + tz * se_u)
                    q1 = (p_se[0] + tx * se_u, roof_cap_y, p_se[1] + tz * se_u)
                    q2 = (p_se[0] + tx * se_u, roof_cap_y + mon_h, p_se[1] + tz * se_u)
                    add_tri_world(scene, q0, q1, q2, "HenschelBrickDarkDE", uv_scale=2.2, expected_n=(tx * sgn, 0, tz * sgn))
        ridge_y = roof_cap_y + mon_h
    else:
        corners, _m = kbk.oriented_rect_from_poly(poly)
        if len(corners) == 4:
            c4 = [(cx + (p[0] - cx) * 0.97, cz + (p[1] - cz) * 0.97) for p in corners]
            p0, p1, p2, p3 = c4
            L01 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            L12 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            ridge_h = 2.4
            ry = roof_cap_y + ridge_h
            if L01 >= L12:
                r0 = (0.5 * (p0[0] + p3[0]), ry, 0.5 * (p0[1] + p3[1]))
                r1 = (0.5 * (p1[0] + p2[0]), ry, 0.5 * (p1[1] + p2[1]))
                add_quad_world(scene, (p0[0], roof_cap_y, p0[1]), (p1[0], roof_cap_y, p1[1]), r1, r0,
                               "roof_metal_de", uv_scale=3.0, expected_n=(p0[0] - cx, 1, p0[1] - cz))
                add_quad_world(scene, (p2[0], roof_cap_y, p2[1]), (p3[0], roof_cap_y, p3[1]), r0, r1,
                               "roof_metal_de", uv_scale=3.0, expected_n=(p2[0] - cx, 1, p2[1] - cz))
                add_tri_world(scene, (p1[0], roof_cap_y, p1[1]), (p2[0], roof_cap_y, p2[1]), r1,
                              "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p1[0] - cx, 0, p1[1] - cz))
                add_tri_world(scene, (p3[0], roof_cap_y, p3[1]), (p0[0], roof_cap_y, p0[1]), r0,
                              "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p3[0] - cx, 0, p3[1] - cz))
            else:
                r0 = (0.5 * (p0[0] + p1[0]), ry, 0.5 * (p0[1] + p1[1]))
                r1 = (0.5 * (p3[0] + p2[0]), ry, 0.5 * (p3[1] + p2[1]))
                add_quad_world(scene, (p1[0], roof_cap_y, p1[1]), (p2[0], roof_cap_y, p2[1]), r1, r0,
                               "roof_metal_de", uv_scale=3.0, expected_n=(p1[0] - cx, 1, p1[1] - cz))
                add_quad_world(scene, (p3[0], roof_cap_y, p3[1]), (p0[0], roof_cap_y, p0[1]), r0, r1,
                               "roof_metal_de", uv_scale=3.0, expected_n=(p3[0] - cx, 1, p3[1] - cz))
                add_tri_world(scene, (p2[0], roof_cap_y, p2[1]), (p3[0], roof_cap_y, p3[1]), r1,
                              "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p2[0] - cx, 0, p2[1] - cz))
                add_tri_world(scene, (p0[0], roof_cap_y, p0[1]), (p1[0], roof_cap_y, p1[1]), r0,
                              "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p0[0] - cx, 0, p0[1] - cz))
            ridge_y = ry

    if sign_mat:
        a, b = poly[best_i], poly[(best_i + 1) % n]
        dxs, dzs = b[0] - a[0], b[1] - a[1]
        Ls = math.hypot(dxs, dzs)
        out_nx, out_nz = dzs / Ls, -dxs / Ls
        sx, sz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if not scene.fsb.has_asphalt_pad(sx + out_nx * 0.3, sz + out_nz * 0.3, pad=0.15):
            add_fascia_sign(scene, sx + out_nx * 0.30, gmax + height_m - 3.2, sz + out_nz * 0.30,
                            out_nx, out_nz, min(Ls * 0.42, 9.5), 1.05, sign_mat)

    if collision:
        try:
            rect_c, metrics = kbk.oriented_rect_from_poly(poly)
            if not kbk.rect_hits_asphalt(scene, rect_c, pad_m=0.1):
                scene.register_collision_box(
                    box_id=name, kind="building", cx=metrics["cx"], cz=metrics["cz"],
                    length=max(2.0, metrics["length"] * 0.90),
                    width=max(2.0, metrics["width"] * 0.90),
                    yaw_deg=metrics["yaw_deg"], base_y=gmin - 0.8, height=height_m + 2.4,
                )
        except Exception:
            pass
    return ridge_y


def add_giesshaus_dome(scene, cx, cz, radius=9.1, wall_h=7.2):
    """Historic Henschel Giesshaus (Cycle 3): smoother 32-facet brick drum, fluted pilaster
    rhythm, copper ribbed patina dome, lantern, west entrance portal with stone surround,
    clerestory windows, and GIESSHAUS fascia sign."""
    gmin = min(float(scene.ground_y(cx + radius * math.cos(math.tau * k / 12), cz + radius * math.sin(math.tau * k / 12))) for k in range(12))
    base_y = gmin - 1.5
    eave_y = gmin + wall_h
    segs = 32
    for k in range(32):
        a0 = math.tau * k / segs
        a1 = math.tau * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        p0 = (cx + radius * math.cos(a0), base_y, cz + radius * math.sin(a0))
        p1 = (cx + radius * math.cos(a1), base_y, cz + radius * math.sin(a1))
        p2 = (cx + radius * math.cos(a1), eave_y, cz + radius * math.sin(a1))
        p3 = (cx + radius * math.cos(a0), eave_y, cz + radius * math.sin(a0))
        mat_a = "HenschelBrickDE" if (k // 2) % 2 == 0 else "HenschelBrickDarkDE"
        add_quad_world(scene, p0, p1, p2, p3, mat_a, uv_scale=2.8, expected_n=(math.cos(am), 0, math.sin(am)), smooth=True)
        # Projecting dark-brick pilaster/fin on every 4th facet
        if k % 4 == 0:
            ra = radius + 0.16
            ra0 = a0 + (a1 - a0) * 0.36
            ra1 = a1 - (a1 - a0) * 0.36
            add_quad_world(scene,
                           (cx + ra * math.cos(ra0), gmin + 0.45, cz + ra * math.sin(ra0)),
                           (cx + ra * math.cos(ra1), gmin + 0.45, cz + ra * math.sin(ra1)),
                           (cx + ra * math.cos(ra1), eave_y - 0.55, cz + ra * math.sin(ra1)),
                           (cx + ra * math.cos(ra0), eave_y - 0.55, cz + ra * math.sin(ra0)),
                           "HenschelBrickDarkDE", uv_scale=2.2, expected_n=(math.cos(am), 0, math.sin(am)))
        # Base plinth band
        rp = radius + 0.04
        if k % 4 == 0:
            add_quad_world(scene,
                           (cx + rp * math.cos(a0), base_y, cz + rp * math.sin(a0)),
                           (cx + rp * math.cos(a1), base_y, cz + rp * math.sin(a1)),
                           (cx + rp * math.cos(a1), gmin + 0.72, cz + rp * math.sin(a1)),
                           (cx + rp * math.cos(a0), gmin + 0.72, cz + rp * math.sin(a0)),
                           "plinth_dark_de", uv_scale=2.2, expected_n=(math.cos(am), 0, math.sin(am)))
        # Cornice ring: 2 stepped courses
        for dy0, dy1, ro, cmat in ((0.72, 0.40, 0.26, "HenschelBrickDarkDE"), (0.40, 0.00, 0.48, "HenschelBrickDarkDE")):
            rr = radius + ro
            add_quad_world(scene,
                           (cx + rr * math.cos(a0), eave_y - dy0, cz + rr * math.sin(a0)),
                           (cx + rr * math.cos(a1), eave_y - dy0, cz + rr * math.sin(a1)),
                           (cx + rr * math.cos(a1), eave_y - dy1, cz + rr * math.sin(a1)),
                           (cx + rr * math.cos(a0), eave_y - dy1, cz + rr * math.sin(a0)),
                           cmat, uv_scale=2.2, expected_n=(math.cos(am), 0, math.sin(am)))
        # Tall studio / foundry windows on every other even facet pair (8 windows around drum)
        if k % 4 == 2:
            ia0 = a0 + (a1 - a0) * 0.16
            ia1 = a1 - (a1 - a0) * 0.16
            r_in = radius + 0.07
            add_quad_world(scene,
                           (cx + r_in * math.cos(ia0), gmin + 1.15, cz + r_in * math.sin(ia0)),
                           (cx + r_in * math.cos(ia1), gmin + 1.15, cz + r_in * math.sin(ia1)),
                           (cx + r_in * math.cos(ia1), eave_y - 1.15, cz + r_in * math.sin(ia1)),
                           (cx + r_in * math.cos(ia0), eave_y - 1.15, cz + r_in * math.sin(ia0)),
                           "THA7WindowAtlasDE", uv_scale=2.0, expected_n=(math.cos(am), 0, math.sin(am)))
            # Stone window sill & lintel
            for yw, hh in ((gmin + 1.02, 0.14), (eave_y - 1.05, 0.18)):
                rw = radius + 0.20
                add_quad_world(scene,
                               (cx + rw * math.cos(ia0 - 0.012), yw, cz + rw * math.sin(ia0 - 0.012)),
                               (cx + rw * math.cos(ia1 + 0.012), yw, cz + rw * math.sin(ia1 + 0.012)),
                               (cx + rw * math.cos(ia1 + 0.012), yw + hh, cz + rw * math.sin(ia1 + 0.012)),
                               (cx + rw * math.cos(ia0 - 0.012), yw + hh, cz + rw * math.sin(ia0 - 0.012)),
                               "TerraceCapDE", uv_scale=1.8, expected_n=(math.cos(am), 0, math.sin(am)))
        # High clerestory band windows (short strip near eave on odd facets)
        if k % 4 == 1:
            ia0 = a0 + (a1 - a0) * 0.20
            ia1 = a1 - (a1 - a0) * 0.20
            r_in = radius + 0.06
            add_quad_world(scene,
                           (cx + r_in * math.cos(ia0), eave_y - 1.75, cz + r_in * math.sin(ia0)),
                           (cx + r_in * math.cos(ia1), eave_y - 1.75, cz + r_in * math.sin(ia1)),
                           (cx + r_in * math.cos(ia1), eave_y - 1.05, cz + r_in * math.sin(ia1)),
                           (cx + r_in * math.cos(ia0), eave_y - 1.05, cz + r_in * math.sin(ia0)),
                           "UniGlassDarkDE", uv_scale=2.0, expected_n=(math.cos(am), 0, math.sin(am)))

    # West facing monumental entrance portal (facing central campus, deg=180)
    p_ang = math.pi
    px, pz = cx + (radius + 0.10) * math.cos(p_ang), cz + (radius + 0.10) * math.sin(p_ang)
    nx_p, nz_p = math.cos(p_ang), math.sin(p_ang)
    p_tx, p_tz = -nz_p, nx_p
    gy_p = float(scene.ground_y(cx + radius * math.cos(p_ang), cz + radius * math.sin(p_ang)))
    # Proud stone portal surround: jambs + lintel + stepped threshold
    for su in (-1.65, 1.65):
        wx = px + p_tx * su + nx_p * 0.28
        wz = pz + p_tz * su + nz_p * 0.28
        yaw_p = math.degrees(math.atan2(p_tz, p_tx))
        add_oriented_box(scene, wx, wz, yaw_p, -0.28, 0.28, gy_p - 0.5, gy_p + 4.55, -0.55, 0.55,
                         "HenschelBrickDarkDE", 2.0)
        add_oriented_box(scene, wx, wz, yaw_p, -0.34, 0.34, gy_p + 4.55, gy_p + 4.90, -0.62, 0.62,
                         "TerraceCapDE", 2.0)
    wx_l, wz_l = px + nx_p * 0.32, pz + nz_p * 0.32
    yaw_l = math.degrees(math.atan2(p_tz, p_tx))
    add_oriented_box(scene, wx_l, wz_l, yaw_l, -2.25, 2.25, gy_p + 4.55, gy_p + 5.15, -0.60, 0.60,
                     "TerraceCapDE", 2.2)
    # Recessed dark double doors + transom glazing
    for su in (-0.62, 0.62):
        wx_d, wz_d = px + p_tx * su + nx_p * 0.16, pz + p_tz * su + nz_p * 0.16
        add_oriented_box(scene, wx_d, wz_d, yaw_l, -0.52, 0.52, gy_p + 0.34, gy_p + 3.55, 0.0, 0.12,
                         "PitchDarkDE", 2.0)
        add_oriented_box(scene, wx_d, wz_d, yaw_l, -0.46, 0.46, gy_p + 3.56, gy_p + 4.38, 0.0, 0.08,
                         "THA7WindowAtlasDE", 1.8)
    # Granite entrance steps and projecting copper canopy visor
    for st_i, (d0, d1, dy) in enumerate(((0.30, 0.78, 0.16), (0.78, 1.28, 0.32))):
        add_oriented_box(scene, px + nx_p * (0.5 * (d0 + d1)), pz + nz_p * (0.5 * (d0 + d1)), yaw_l,
                         -2.15, 2.15, gy_p - 0.65, gy_p + dy, -0.5 * (d1 - d0), 0.5 * (d1 - d0),
                         "granite_de", 2.0)
    add_oriented_box(scene, px + nx_p * 0.95, pz + nz_p * 0.95, yaw_l, -2.20, 2.20, gy_p + 4.45, gy_p + 4.62, -0.95, 0.95,
                     "CopperPatinaDE", 2.0)
    # GIESSHAUS fascia sign above the portal
    add_fascia_sign(scene, px + nx_p * 0.62, gy_p + 5.55, pz + nz_p * 0.62, nx_p, nz_p, 5.2, 0.78,
                    "ShopSign_ks025_giesshausde")

    # Ribbed copper dome rings (32-facet smooth patina shell)
    dome_h = 4.6
    n_rings = 5
    for r_i in range(n_rings):
        f0, f1 = r_i / n_rings, (r_i + 1) / n_rings
        ra = radius * math.cos(0.5 * math.pi * 0.5 * f0)
        rb = radius * math.cos(0.5 * math.pi * 0.5 * f1)
        ya = eave_y + dome_h * math.sin(0.5 * math.pi * 0.5 * f0)
        yb = eave_y + dome_h * math.sin(0.5 * math.pi * 0.5 * f1)
        for k in range(segs):
            a0 = math.tau * k / segs
            a1 = math.tau * (k + 1) / segs
            am = 0.5 * (a0 + a1)
            p0 = (cx + ra * math.cos(a0), ya, cz + ra * math.sin(a0))
            p1 = (cx + ra * math.cos(a1), ya, cz + ra * math.sin(a1))
            p2 = (cx + rb * math.cos(a1), yb, cz + rb * math.sin(a1))
            p3 = (cx + rb * math.cos(a0), yb, cz + rb * math.sin(a0))
            mat_d = "CopperPatinaDE" if (k % 8) not in (0, 4) else "CopperRibDE"
            add_quad_world(scene, p0, p1, p2, p3, mat_d, uv_scale=2.8,
                           expected_n=(math.cos(am), 0.7, math.sin(am)), smooth=True)
    # 8 copper standing-seam ribs running down the dome
    for k in range(0, 32, 4):
        a = math.tau * k / 32
        ca, sa = math.cos(a), math.sin(a)
        for r_i in range(n_rings):
            f0, f1 = r_i / n_rings, (r_i + 1) / n_rings
            ra = radius * math.cos(0.5 * math.pi * 0.5 * f0) + 0.12
            rb = radius * math.cos(0.5 * math.pi * 0.5 * f1) + 0.12
            ya = eave_y + dome_h * math.sin(0.5 * math.pi * 0.5 * f0)
            yb = eave_y + dome_h * math.sin(0.5 * math.pi * 0.5 * f1)
            p0 = (cx + ra * ca - sa * 0.10, ya, cz + ra * sa + ca * 0.10)
            p1 = (cx + ra * ca + sa * 0.10, ya, cz + ra * sa - ca * 0.10)
            p2 = (cx + rb * ca + sa * 0.10, yb, cz + rb * sa - ca * 0.10)
            p3 = (cx + rb * ca - sa * 0.10, yb, cz + rb * sa + ca * 0.10)
            add_quad_world(scene, p0, p1, p2, p3, "CopperRibDE", uv_scale=2.0,
                           expected_n=(ca, 0.7, sa))
    # Lantern + conical copper cap + finial
    apex_base_y = eave_y + dome_h
    add_cyl_world(scene, cx, cz, apex_base_y - 0.15, apex_base_y + 1.9, 1.35, "CopperPatinaDE", segs=16)
    add_cyl_world(scene, cx, cz, apex_base_y + 1.9, apex_base_y + 2.05, 1.56, "CopperRibDE", segs=16)
    for k in range(16):
        a0 = math.tau * k / 16
        a1 = math.tau * (k + 1) / 16
        am = 0.5 * (a0 + a1)
        p0 = (cx + 1.52 * math.cos(a0), apex_base_y + 1.9, cz + 1.52 * math.sin(a0))
        p1 = (cx + 1.52 * math.cos(a1), apex_base_y + 1.9, cz + 1.52 * math.sin(a1))
        ap = (cx, apex_base_y + 3.65, cz)
        add_tri_world(scene, p0, p1, ap, "CopperPatinaDE", uv_scale=2.5, expected_n=(math.cos(am), 0.6, math.sin(am)))
    add_cyl_world(scene, cx, cz, apex_base_y + 3.6, apex_base_y + 4.7, 0.05, "DarkMetalFrameDE", segs=6)
    # Collision box clear of asphalt
    if not kbk.rect_hits_asphalt(scene, rect_poly(cx, cz, radius * 1.5, radius * 1.5, 0.0), pad_m=0.05):
        scene.register_collision_box(box_id="ks025_giesshaus_dome", kind="building", cx=cx, cz=cz,
                                     length=radius * 1.5, width=radius * 1.5, yaw_deg=0.0,
                                     base_y=gmin - 0.5, height=wall_h + dome_h + 4.5)


def add_pitched_roof_poly(scene, poly, eave_y, ridge_h, roof_mat="roof_slate_de", inset_scale=0.97):
    """Clean closed shallow gable prism fitted to the oriented bounding rect of a footprint."""
    corners, _m = kbk.oriented_rect_from_poly(poly)
    if len(corners) != 4:
        return eave_y
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    c4 = [(cx + (p[0] - cx) * inset_scale, cz + (p[1] - cz) * inset_scale) for p in corners]
    p0, p1, p2, p3 = c4
    ry = eave_y + ridge_h
    L01 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    L12 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    if L01 >= L12:
        r0 = (0.5 * (p0[0] + p3[0]), ry, 0.5 * (p0[1] + p3[1]))
        r1 = (0.5 * (p1[0] + p2[0]), ry, 0.5 * (p1[1] + p2[1]))
        # ensure outward normals for both slopes
        add_quad_world(scene, (p0[0], eave_y, p0[1]), (p1[0], eave_y, p1[1]), r1, r0,
                       roof_mat, uv_scale=3.0, expected_n=(0, 1, 0))
        add_quad_world(scene, (p2[0], eave_y, p2[1]), (p3[0], eave_y, p3[1]), r0, r1,
                       roof_mat, uv_scale=3.0, expected_n=(0, 1, 0))
        add_tri_world(scene, (p1[0], eave_y, p1[1]), (p2[0], eave_y, p2[1]), r1,
                      "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p1[0] - cx, 0, p1[1] - cz))
        add_tri_world(scene, (p3[0], eave_y, p3[1]), (p0[0], eave_y, p0[1]), r0,
                      "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p3[0] - cx, 0, p3[1] - cz))
    else:
        r0 = (0.5 * (p0[0] + p1[0]), ry, 0.5 * (p0[1] + p1[1]))
        r1 = (0.5 * (p3[0] + p2[0]), ry, 0.5 * (p3[1] + p2[1]))
        add_quad_world(scene, (p1[0], eave_y, p1[1]), (p2[0], eave_y, p2[1]), r1, r0,
                       roof_mat, uv_scale=3.0, expected_n=(0, 1, 0))
        add_quad_world(scene, (p3[0], eave_y, p3[1]), (p0[0], eave_y, p0[1]), r0, r1,
                       roof_mat, uv_scale=3.0, expected_n=(0, 1, 0))
        add_tri_world(scene, (p2[0], eave_y, p2[1]), (p3[0], eave_y, p3[1]), r1,
                      "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p2[0] - cx, 0, p2[1] - cz))
        add_tri_world(scene, (p0[0], eave_y, p0[1]), (p1[0], eave_y, p1[1]), r0,
                      "HenschelBrickDarkDE", uv_scale=2.4, expected_n=(p0[0] - cx, 0, p0[1] - cz))
    return ry


def add_henschel_chimney(scene, cx, cz, height_m=30.0):
    """Bespoke red-brick industrial Henschel chimney (Cycle 3): tapered octagonal shaft,
    4 iron bands, projecting corbelled fire-brick octagonal crown with stepped cornice,
    soot-black throat, and lightning rod."""
    gmin = float(scene.ground_y(cx, cz))
    segs = 8
    base_r = 1.85
    top_r = 1.05
    rings = [(gmin - 1.4, base_r + 0.15), (gmin + 2.2, base_r), (gmin + 2.8, base_r - 0.15),
             (gmin + 3.3, base_r - 0.42), (gmin + height_m - 2.6, top_r),
             (gmin + height_m - 2.15, top_r + 0.12),
             (gmin + height_m - 1.55, top_r + 0.34),
             (gmin + height_m - 1.30, top_r + 0.26),
             (gmin + height_m - 0.60, top_r + 0.46),
             (gmin + height_m, top_r + 0.36)]
    for ri in range(len(rings) - 1):
        y0, r0 = rings[ri]
        y1, r1 = rings[ri + 1]
        mat = "HenschelBrickDarkDE" if ri in (5, 7) else "HenschelBrickDE"
        for k in range(segs):
            a0 = math.tau * k / segs + math.pi / 8.0
            a1 = math.tau * (k + 1) / segs + math.pi / 8.0
            am = 0.5 * (a0 + a1)
            p0 = (cx + r0 * math.cos(a0), y0, cz + r0 * math.sin(a0))
            p1 = (cx + r0 * math.cos(a1), y0, cz + r0 * math.sin(a1))
            p2 = (cx + r1 * math.cos(a1), y1, cz + r1 * math.sin(a1))
            p3 = (cx + r1 * math.cos(a0), y1, cz + r1 * math.sin(a0))
            add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.4, expected_n=(math.cos(am), 0.1, math.sin(am)))
    add_cyl_world(scene, cx, cz, gmin + height_m - 0.18, gmin + height_m + 0.02, top_r * 0.70, "PitchDarkDE", segs=8)
    for fy in (0.42, 0.64, 0.82, 0.885):
        yy = gmin + height_m * fy
        rr = base_r + (top_r - base_r) * fy + 0.07
        add_cyl_world(scene, cx, cz, yy - 0.14, yy + 0.14, rr, "DarkMetalFrameDE", segs=8, cap_top=False)
    # Aluminium lightning rod mounted above crown rim
    add_cyl_world(scene, cx + 0.65, cz, gmin + height_m, gmin + height_m + 3.8, 0.04, "GalvSteelDE", segs=6)
    add_oriented_box(scene, cx + 0.45, cz, 0.0, -0.35, 0.35, gmin + height_m - 0.05, gmin + height_m + 0.08, -0.05, 0.05, "GalvSteelDE", 1.5)
    if not kbk.rect_hits_asphalt(scene, rect_poly(cx, cz, 2.8, 2.8, 0.0), pad_m=0.05):
        scene.register_collision_box(box_id="ks025_henschel_chimney", kind="building", cx=cx, cz=cz,
                                     length=2.8, width=2.8, yaw_deg=0.0, base_y=gmin - 0.5, height=height_m)


# ==============================================================================
# 4. Props, paving, tram hub, furniture
# ==============================================================================

def add_bench_safe(scene, wx, wz, yaw_deg=0.0, length=1.80):
    sp = safe_spot(scene, wx, wz, pad=1.15, avoid_bld=0.30, bld_pad=length * 0.5)
    if sp is None:
        return
    n_cb0 = len(scene.collision_boxes)
    try:
        furniture_de.add_german_park_bench(scene, pos_xz=sp, yaw=yaw_deg, length=length)
    except Exception as exc:
        print(f"  [warn] bench skipped: {exc}")
        return
    # drop prop collision box if any rotated corner would clip asphalt
    r = math.radians(yaw_deg)
    keep = True
    for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            lx = su * length; ly = sv * 0.62
            tx = sp[0] + lx * math.cos(r) - ly * math.sin(r)
            tz = sp[1] + lx * math.sin(r) + ly * math.cos(r)
            if scene.is_asphalt(tx, tz):
                keep = False
    if not keep:
        scene.collision_boxes = [cb for cb in scene.collision_boxes[:n_cb0]] + [
            cb for cb in scene.collision_boxes[n_cb0:] if cb.get("kind") != "german_park_bench"
        ]


def add_planter_safe(scene, wx, wz, yaw_deg=0.0, seed=42):
    sp = safe_spot(scene, wx, wz, pad=1.55, avoid_bld=0.35, bld_pad=0.55)
    if sp is None:
        return
    n_cb0 = len(scene.collision_boxes)
    try:
        furniture_de.add_hex_concrete_planter(scene, pos_xz=sp, yaw=yaw_deg, seed=seed)
    except Exception as exc:
        print(f"  [warn] planter skipped: {exc}")
        return
    scene.collision_boxes = [cb for cb in scene.collision_boxes[:n_cb0]] + [
        cb for cb in scene.collision_boxes[n_cb0:] if cb.get("kind") != "hex_concrete_planter"
    ]


def add_bollard_safe(scene, wx, wz, style="drop_post"):
    sp = safe_spot(scene, wx, wz, pad=0.55, avoid_bld=0.18)
    if sp is None:
        return
    try:
        furniture_de.add_stvo_bollard(scene, pos_xz=sp, yaw=0.0, style=style)
    except Exception as exc:
        print(f"  [warn] bollard skipped: {exc}")


def add_nvv_pylon_safe(scene, wx, wz, yaw_deg=0.0):
    sp = safe_spot(scene, wx, wz, pad=0.90, max_r=12.0, avoid_bld=0.35)
    if sp is None:
        return
    try:
        furniture_de.add_nvv_stop_pylon(scene, pos_xz=sp, yaw=yaw_deg)
    except Exception as exc:
        print(f"  [warn] NVV pylon skipped: {exc}")


TREE_COUNT = {"n": 0}


def add_tree_safe(scene, wx, wz, species="linden", scale=0.9, yaw_deg=35.0, min_sep=6.5):
    wx, wz = float(wx), float(wz)
    bx0, bx1, bz0, bz1 = BBOX
    if not (bx0 + 3.0 <= wx <= bx1 - 3.0 and bz0 + 3.0 <= wz <= bz1 - 3.0):
        return False
    sp = safe_spot(scene, wx, wz, pad=1.15, max_r=10.0, margin=1.5, avoid_bld=1.0)
    if sp is None:
        return False
    wx, wz = sp
    # enforce separation against all trees registered in this scene
    for te in scene.tree_instances:
        if math.hypot(wx - te["x"], wz - te["z"]) < min_sep:
            return False
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw_deg)
        TREE_COUNT["n"] += 1
        return True
    except Exception as exc:
        print(f"  [warn] tree skipped: {exc}")
        return False


def add_hedge_safe(scene, pts_xz, height=1.1, width=0.8, seed=42):
    if len(pts_xz) < 2:
        return
    # resample along polyline and keep only strictly clear spots with pad >= width/2 + 0.45
    clean = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(1, int(math.ceil(L / 1.0)))
        for k in range(steps + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(steps)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            sp = safe_spot(scene, px, pz, pad=width * 0.5 + 0.55, max_r=4.0)
            if sp is not None and math.hypot(sp[0] - px, sp[1] - pz) < 0.6:
                clean.append(sp)
    if len(clean) < 2:
        return
    try:
        scene.add_hedge(clean, height=height, width=width, style="privet_trimmed", seed=seed)
    except Exception as exc:
        print(f"  [warn] hedge skipped: {exc}")


def add_stvo_safe(scene, wx, wz, yaw_deg=0.0, code="Z205"):
    sp = safe_spot(scene, wx, wz, pad=0.65, avoid_bld=0.20)
    if sp is None:
        return
    try:
        scene.add_stvo_sign(sp, yaw=yaw_deg, code=code)
    except Exception as exc:
        print(f"  [warn] stvo skipped: {exc}")


def add_lamp_safe(scene, lx, lz, height=8.0):
    sp = safe_spot(scene, lx, lz, pad=0.70, avoid_bld=0.35)
    if sp is None:
        return
    try:
        scene.add_lamp_row([sp], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=height)
    except Exception:
        pass


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, hoops=5):
    """University bicycle rack: galvanized inverted-U hoops on concrete slab."""
    sp = safe_spot(scene, wx, wz, pad=1.4, max_r=10.0, avoid_bld=0.6, bld_pad=2.6)
    if sp is None:
        return
    wx, wz = sp
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    ux, uz = math.cos(r), math.sin(r)
    vx, vz = -uz, ux
    spacing = 0.85
    total = spacing * (hoops - 1)
    # base slab
    slab_ok = True
    for su in (-0.5 * (total + 0.9), 0.0, 0.5 * (total + 0.9)):
        for sv in (-0.65, 0.65):
            if scene.fsb.has_asphalt_pad(wx + ux * su + vx * sv, wz + uz * su + vz * sv, pad=0.10):
                slab_ok = False
    if slab_ok:
        add_oriented_box(scene, wx, wz, yaw_deg, -total * 0.5 - 0.55, total * 0.5 + 0.55, gy - 0.35, gy + 0.05,
                         -0.60, 0.60, "concrete_conc", 2.0, skip_bottom=True)
    for k in range(hoops):
        off = -total * 0.5 + k * spacing
        px, pz = wx + ux * off, wz + uz * off
        if scene.fsb.has_asphalt_pad(px, pz, pad=0.30):
            continue
        for sv in (-0.34, 0.34):
            add_cyl_world(scene, px + vx * sv, pz + vz * sv, gy - 0.25, gy + 0.86, 0.026, "GalvSteelDE", segs=6)
        add_oriented_box(scene, px, pz, yaw_deg + 90.0, -0.38, 0.38, gy + 0.82, gy + 0.88, -0.03, 0.03,
                         "GalvSteelDE", 1.5)
    # a couple of leaning university bikes
    for k in range(0, hoops, 2):
        off = -total * 0.5 + k * spacing + 0.42
        bx, bz = wx + ux * off, wz + uz * off
        if scene.fsb.has_asphalt_pad(bx, bz, pad=0.35):
            continue
        g2 = float(scene.ground_y(bx, bz))
        # wheels (thin dark discs approximated by short cylinders)
        for sw in (-0.52, 0.52):
            add_cyl_world(scene, bx + ux * sw, bz + uz * sw, g2 + 0.34, g2 + 0.38, 0.33, "DarkMetalFrameDE", segs=8)
        add_oriented_box(scene, bx, bz, yaw_deg, -0.46, 0.46, g2 + 0.56, g2 + 0.62, -0.03, 0.03, "BikeFrameRedDE", 1.5)


def add_book_cabinet(scene, wx, wz, yaw_deg=20.0):
    """Bespoke Offener Buecherschrank (open book cabinet, ref commons_04.jpg): timber & glass kiosk."""
    sp = safe_spot(scene, wx, wz, pad=1.35, max_r=8.0, avoid_bld=0.5, bld_pad=1.0)
    if sp is None:
        return
    wx, wz = sp
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, yaw_deg, -1.1, 1.1, gy - 0.32, gy + 0.04, -0.55, 0.55, "concrete_conc", 1.8)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.95, 0.95, gy - 0.25, gy + 2.05, -0.34, 0.34, "BookKioskWoodDE", 1.8)
    r = math.radians(yaw_deg)
    ux, uz = math.cos(r), math.sin(r)
    vx, vz = -uz, ux
    for sgn in (-1, 1):
        cx_g = wx + vx * 0.36 * sgn
        cz_g = wz + vz * 0.36 * sgn
        add_oriented_box(scene, cx_g, cz_g, yaw_deg, -0.78, 0.78, gy + 0.75, gy + 1.85, -0.02, 0.02, "UniGlassDarkDE", 1.5)
    for i in range(2):
        sgn = -1 if i == 0 else 1
        p0 = (wx - ux * 1.05 + vx * 0.42 * sgn, gy + 2.02, wz - uz * 1.05 + vz * 0.42 * sgn)
        p1 = (wx + ux * 1.05 + vx * 0.42 * sgn, gy + 2.02, wz + uz * 1.05 + vz * 0.42 * sgn)
        p2 = (wx + ux * 1.05, gy + 2.42, wz + uz * 1.05)
        p3 = (wx - ux * 1.05, gy + 2.42, wz - uz * 1.05)
        add_quad_world(scene, p0, p1, p2, p3, "roof_slate_de", uv_scale=2.0, expected_n=(vx * sgn, 0.6, vz * sgn))


def add_campus_plaza_paving(scene, x0, x1, z0, z1, grid_step=8.0, mat_a="CampusPaveWarmDE",
                            mat_b="CampusPaveDarkDE", y_off=0.035, skirt_depth=0.65):
    """Terrain-conformed pedestrian paving tiles, strictly skipping any tile whose corners or
    center touch GM_ASPHALT with pad 0.20."""
    fsb = scene.fsb
    nx = max(1, int(round((x1 - x0) / grid_step)))
    nz = max(1, int(round((z1 - z0) / grid_step)))
    dxs = (x1 - x0) / nx
    dzs = (z1 - z0) / nz
    for ix in range(nx):
        for iz in range(nz):
            ax0 = x0 + ix * dxs; ax1 = ax0 + dxs
            az0 = z0 + iz * dzs; az1 = az0 + dzs
            corners = [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1),
                       (0.5 * (ax0 + ax1), az0), (0.5 * (ax0 + ax1), az1),
                       (ax0, 0.5 * (az0 + az1)), (ax1, 0.5 * (az0 + az1)),
                       (0.5 * (ax0 + ax1), 0.5 * (az0 + az1))]
            if any(fsb.has_asphalt_pad(p[0], p[1], pad=0.20) for p in corners):
                continue
            if any(scene.is_asphalt(p[0], p[1]) for p in corners):
                continue
            if min(p[0] for p in corners[:4]) < BBOX[0] + 1.5 or max(p[0] for p in corners[:4]) > BBOX[1] - 1.5:
                continue
            if min(p[1] for p in corners[:4]) < BBOX[2] + 1.5 or max(p[1] for p in corners[:4]) > BBOX[3] - 1.5:
                continue
            mat = mat_a if ((ix + iz) % 3 != 0) else mat_b
            ys = [float(scene.ground_y(q[0], q[1])) + y_off for q in corners[:4]]
            if max(ys) - min(ys) > 1.4:
                continue
            va = (ax0, ys[0], az0); vb = (ax1, ys[1], az0); vc = (ax1, ys[2], az1); vd = (ax0, ys[3], az1)
            add_quad_world(scene, va, vd, vc, vb, mat, uv_scale=4.0, expected_n=(0, 1, 0))
            # buried skirts on outer perimeter tiles
            if iz == 0:
                add_quad_world(scene, (ax0, ys[0] - skirt_depth, az0), (ax1, ys[1] - skirt_depth, az0),
                               (ax1, ys[1], az0), (ax0, ys[0], az0), "plinth_dark_de", 2.5, expected_n=(0, 0, 1))
            if ix == 0:
                add_quad_world(scene, (ax0, ys[0] - skirt_depth, az0), (ax0, ys[3] - skirt_depth, az1),
                               (ax0, ys[3], az1), (ax0, ys[0], az0), "plinth_dark_de", 2.5, expected_n=(-1, 0, 0))
            if ix == nx - 1:
                add_quad_world(scene, (ax1, ys[1] - skirt_depth, az0), (ax1, ys[2] - skirt_depth, az1),
                               (ax1, ys[2], az1), (ax1, ys[1], az0), "plinth_dark_de", 2.5, expected_n=(1, 0, 0))
            if iz == nz - 1:
                add_quad_world(scene, (ax0, ys[3] - skirt_depth, az1), (ax1, ys[2] - skirt_depth, az1),
                               (ax1, ys[2], az1), (ax0, ys[3], az1), "plinth_dark_de", 2.5, expected_n=(0, 0, -1))


def add_glass_arcade(scene, x0, z0, length_m, height_m=3.6, bays=6, yaw_deg=0.0):
    """Covered brick/steel campus arcade (ref commons_05.jpg) along a pedestrian path."""
    r = math.radians(yaw_deg)
    ux, uz = math.cos(r), math.sin(r)
    vx, vz = -uz, ux
    bay_len = length_m / float(bays)
    ys = []
    for k in range(bays + 1):
        px = x0 + ux * (k * bay_len)
        pz = z0 + uz * (k * bay_len)
        gy = float(scene.ground_y(px, pz))
        ys.append(gy)
        if scene.fsb.has_asphalt_pad(px, pz, pad=0.6):
            continue
        add_oriented_box(scene, px, pz, yaw_deg, -0.22, 0.22, gy - 0.9, gy + height_m, -0.22, 0.22,
                         "HenschelBrickDarkDE", 2.0, skip_bottom=True)
    for k in range(bays):
        pa = (x0 + ux * (k * bay_len), 0.5 * (ys[k] + ys[k + 1]) + height_m, z0 + uz * (k * bay_len))
        pb = (x0 + ux * ((k + 1) * bay_len), 0.5 * (ys[k] + ys[k + 1]) + height_m, z0 + uz * ((k + 1) * bay_len))
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[2] + pb[2])
        if any(scene.fsb.has_asphalt_pad(pa[0] + vx * sv, pa[2] + vz * sv, pad=0.30) for sv in (-1.1, 0.0, 1.1)):
            continue
        add_oriented_box(scene, mx, mz, yaw_deg, -bay_len * 0.5, bay_len * 0.5, pa[1] - 0.16, pa[1], -1.15, 1.15,
                         "UniGlassDarkDE", 2.2, skip_bottom=True)
        add_oriented_box(scene, mx, mz, yaw_deg, -bay_len * 0.5, bay_len * 0.5, pa[1] - 0.24, pa[1] - 0.14, -1.22, 1.22,
                         "DarkMetalFrameDE", 2.0, skip_bottom=True)


def add_tram_hub_hollaendischer_platz(scene):
    """Hollaendischer Platz tram hub (Cycle 2): full-length raised granite boarding islands
    built from the exact FSB stop-platform polygons (strictly off GM_ASPHALT), yellow tactile
    guidance strips, KVG/NVV branded platform totems/H-stop pylons, twin 2-bay glass shelters,
    a cross-span catenary portal with contact wires & droppers, tram rails (flush in asphalt),
    RM zebra crosswalks, StVO signs, bollards, benches, planters, lamps."""
    fsb_json = None
    try:
        fpath = os.path.join(BUILD_DIR, "fsb_sector.json")
        if os.path.exists(fpath):
            import json as _json
            fsb_json = _json.load(open(fpath, encoding="utf-8"))
    except Exception as exc:
        print(f"  [warn] fsb_sector.json unreadable: {exc}")

    # 1. Full-length raised boarding islands from real FSB platform polygons (asphalt-free)
    def fast_poly_clear(pts, pad=0.08, step=0.5):
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            steps = max(1, int(L / step))
            for k in range(steps + 1):
                t = k / float(steps)
                x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=pad):
                    return False
        return True

    def point_in_poly(x, z, p):
        c = False
        j = len(p) - 1
        for i in range(len(p)):
            xi, zi = p[i]; xj, zj = p[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                c = not c
            j = i
        return c

    def add_platform_island(pts_xz, name, lift=0.22):
        # strip repeated duplicate closing vertex
        pts = []
        for q in pts_xz:
            q = (float(q[0]), float(q[1]))
            if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 0.15:
                pts.append(q)
        if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.2:
            pts.pop()
        if len(pts) < 3:
            return False
        if not fast_poly_clear(pts, pad=0.06, step=0.5):
            return False
        # require orientation CCW (positive area)
        a_sum = 0.0
        for i in range(len(pts)):
            x0, z0 = pts[i]; x1, z1 = pts[(i + 1) % len(pts)]
            a_sum += x0 * z1 - x1 * z0
        if a_sum < 0:
            pts.reverse()
        # Build terrain conformed top deck polygon & raised coping rim
        ys = []
        for q in pts:
            gy = float(scene.ground_y(q[0], q[1]))
            ys.append(max(gy, float(scene.road_y(q[0], q[1]))) + lift)
        # Smooth longitudinal profile by averaging neighbors
        top_ys = ys[:]
        for _ in range(1):
            top_ys = [0.5 * ys[i] + 0.5 * min(ys[i], ys[(i - 1) % len(pts)]) for i in range(len(pts))]
        # top deck faces (tri fan from centroid, conformed to heights)
        cx = sum(q[0] for q in pts) / len(pts)
        cz = sum(q[1] for q in pts) / len(pts)
        cy = float(scene.ground_y(cx, cz)) + lift
        top_l = [scene.to_local(pts[i][0], top_ys[i], pts[i][1]) for i in range(len(pts))]
        c_l = scene.to_local(cx, cy, cz)
        ci = scene.mesh.add_vert(*c_l)
        vids = [scene.mesh.add_vert(*q) for q in top_l]
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            # ensure face points upward (fan order matches CCW in XZ -> local coordinates flipped Z so reverse)
            scene.mesh.add_face([ci, vids[j], vids[i]], "granite_de", uvs=[(0, 0), (2, 2), (0, 2)], smooth=False)
        # Curb sides all around the perimeter (granite_de, buried 0.6 m)
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            nx, nz = dz / L, -dx / L  # outward normal for CCW polygon
            ya, yb = top_ys[i], top_ys[(i + 1) % n]
            add_quad_world(scene, (a[0], ya - 0.65, a[1]), (b[0], yb - 0.65, b[1]),
                           (b[0], yb, b[1]), (a[0], ya, a[1]), "granite_de", uv_scale=2.2, expected_n=(nx, 0, nz))
        # Yellow tactile guidance strip along platform centerline (inset 1.15 m from long sides)
        # Build from polygon medial line: sample along main axis
        xs = [q[0] for q in pts]; zs = [q[1] for q in pts]
        # Determine if platform mostly runs N-S or E-W
        span_x, span_z = max(xs) - min(xs), max(zs) - min(zs)
        t_off = 0.38
        strip_polys = []
        if span_z >= span_x:
            # vertical orientation: for each z band compute x_min/x_max midpoint
            z_steps = 10
            z0, z1 = min(zs) + 1.0, max(zs) - 1.0
            line = []
            for k in range(z_steps + 1):
                z = z0 + (z1 - z0) * k / z_steps
                xs_hit = []
                for i in range(n):
                    a, b = pts[i], pts[(i + 1) % n]
                    if (a[1] > z) != (b[1] > z):
                        x_int = a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1] + 1e-12)
                        xs_hit.append(x_int)
                if len(xs_hit) >= 2:
                    xm = 0.5 * (min(xs_hit) + max(xs_hit))
                    line.append((xm, z))
            for k in range(len(line) - 1):
                a, b = line[k], line[k + 1]
                dx, dz = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dz)
                if L < 0.5:
                    continue
                tx, tz = dx / L, dz / L
                px, pz = -tz * t_off, tx * t_off
                ya = float(scene.ground_y(a[0], a[1])) + lift + 0.012
                yb = float(scene.ground_y(b[0], b[1])) + lift + 0.012
                add_quad_world(scene, (a[0] - px, ya, a[1] - pz), (a[0] + px, ya, a[1] + pz),
                               (b[0] + px, yb, b[1] + pz), (b[0] - px, yb, b[1] - pz),
                               "TactileYellowDE", uv_scale=2.0, expected_n=(0, 1, 0))
        else:
            # horizontal orientation
            x_steps = 10
            x0, x1 = min(xs) + 1.0, max(xs) - 1.0
            line = []
            for k in range(x_steps + 1):
                x = x0 + (x1 - x0) * k / x_steps
                zs_hit = []
                for i in range(n):
                    a, b = pts[i], pts[(i + 1) % n]
                    if (a[0] > x) != (b[0] > x):
                        z_int = a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0] + 1e-12)
                        zs_hit.append(z_int)
                if len(zs_hit) >= 2:
                    zm = 0.5 * (min(zs_hit) + max(zs_hit))
                    line.append((x, zm))
            for k in range(len(line) - 1):
                a, b = line[k], line[k + 1]
                dx, dz = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dz)
                if L < 0.5:
                    continue
                tx, tz = dx / L, dz / L
                px, pz = -tz * t_off, tx * t_off
                ya = float(scene.ground_y(a[0], a[1])) + lift + 0.012
                yb = float(scene.ground_y(b[0], b[1])) + lift + 0.012
                add_quad_world(scene, (a[0] - px, ya, a[1] - pz), (b[0] - px, yb, b[1] - pz),
                               (b[0] + px, yb, b[1] + pz), (a[0] + px, ya, a[1] + pz),
                               "TactileYellowDE", uv_scale=2.0, expected_n=(0, 1, 0))
        # Store deck reference for deck-mounted furniture & edge trims (Cycle 4)
        HUB_DECKS.append({"poly": pts, "ys": top_ys, "cx": cx, "cz": cz, "cy": cy, "name": name, "lift": lift})
        # Grooved dark tactile warning trim along both long platform edges (inset 0.08..0.30 m)
        for ei in range(len(pts)):
            ea, eb = pts[ei], pts[(ei + 1) % len(pts)]
            el = math.hypot(eb[0] - ea[0], eb[1] - ea[1])
            if el < 4.5:
                continue
            ex, ez = (eb[0] - ea[0]) / el, (eb[1] - ea[1]) / el
            # inward normal for CCW polygon: (-ez, ex) points left (interior)
            inx, inz = -ez, ex
            # skip internal trim-seam chords crossing any excluded asphalt tip
            seam_ok = True
            for tk in (0.0, 0.25, 0.5, 0.75, 1.0):
                ex_ = ea[0] + (eb[0] - ea[0]) * tk
                ez_ = ea[1] + (eb[1] - ea[1]) * tk
                for dd_ in (0.20, 0.28):
                    qx_ = ex_ + inx * dd_; qz_ = ez_ + inz * dd_
                    if scene.is_asphalt(qx_, qz_) or scene.fsb.has_asphalt_pad(qx_, qz_, pad=0.04):
                        seam_ok = False
                        break
                if not seam_ok:
                    break
            if not seam_ok:
                continue
            ya0 = top_ys[ei] + 0.012
            ya1 = top_ys[(ei + 1) % len(pts)] + 0.012
            # build 3 longitudinal groove bands: dark base strip + 2 raised granite ribs
            for d0, d1, mat_g, dy in ((0.08, 0.31, "PitchDarkDE", 0.008), (0.13, 0.175, "granite_de", 0.020),
                                      (0.215, 0.26, "granite_de", 0.020)):
                p0 = (ea[0] + inx * d0, ya0 + dy, ea[1] + inz * d0)
                p1 = (ea[0] + inx * d1, ya0 + dy, ea[1] + inz * d1)
                p2 = (eb[0] + inx * d1, ya1 + dy, eb[1] + inz * d1)
                p3 = (eb[0] + inx * d0, ya1 + dy, eb[1] + inz * d0)
                add_quad_world(scene, p0, p1, p2, p3, mat_g, uv_scale=1.6, expected_n=(0, 1, 0))
        return True

    if fsb_json and fsb_json.get("stops", {}).get("platforms"):
        for pi, pl in enumerate(fsb_json["stops"]["platforms"]):
            pts = pl.get("pts") or []
            if pi == 1 and len(pts) >= 14:
                # Verified asphalt-free trim of platform polygon 1 (102 m2, 0 bad edges)
                pts = pts[:8] + pts[10:14]
            if len(pts) >= 5:
                ok_p = add_platform_island(pts, f"ks025_tram_island_{pi}", lift=0.22)
                print(f"  [hub] platform island {pi}: ok={ok_p} pts={len(pts)}")

    # 2. Raised glass tram shelters - verified full-roof clear positions adjacent to both platforms
    #    (note: props._xform_point uses Blender convention dz = -(lx*sin + ly*cos), hence yaw 69.3
    #     aligns along the island 1 NE-SW axis at 110.7 deg compass)
    for sh_pos, yaw, bays in [((6980.0, -7604.0), 105.0, 2), ((6966.0, -7596.0), 105.0, 2),
                              ((6991.16, -7605.0), 69.3, 2)]:
        ok_sh = True
        r = math.radians(yaw)
        L_sh, D_sh = bays * 2.65, 1.65
        hx, hy = L_sh * 0.5 - 0.15, D_sh * 0.5 - 0.12
        for lx in (-hx - 0.22, -hx * 0.5, 0.0, hx * 0.5, hx + 0.22):
            for ly in (-hy - 0.35, -hy * 0.5, 0.0, hy, hy + 0.25):
                wx = sh_pos[0] + lx * math.cos(r) - ly * math.sin(r)
                wz = sh_pos[1] + lx * math.sin(r) + ly * math.cos(r)
                if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=0.05):
                    ok_sh = False
        if ok_sh:
            n_cb0 = len(scene.collision_boxes)
            try:
                scene.add_bus_shelter(sh_pos, yaw=yaw, bays=bays, style="de_glass_dark")
            except Exception as exc:
                print(f"  [warn] shelter skipped: {exc}")
            scene.collision_boxes = [cb for cb in scene.collision_boxes[:n_cb0]] + [
                cb for cb in scene.collision_boxes[n_cb0:] if cb.get("kind") != "bus_shelter"
            ]

    # 3. KVG/NVV branded platform totems (tall slim steel pylons with blue HOPLA/KVG header + H sign)
    def add_kvg_totem(px, pz, yaw_deg, text_key="ShopSign_ks025_kvgtotde", h_key="ShopSign_ks025_hstopde", height=4.15):
        sp = safe_spot(scene, px, pz, pad=0.80, max_r=8.0)
        if sp is None:
            return
        sx, sz = sp
        gy = float(scene.ground_y(sx, sz))
        add_oriented_box(scene, sx, sz, yaw_deg, -0.58, 0.58, gy - 0.35, gy + height, -0.09, 0.09, "KvgBlueDE", 2.0)
        add_oriented_box(scene, sx, sz, yaw_deg, -0.68, 0.68, gy - 0.35, gy + 1.25, -0.13, 0.13, "BollardSteelDE", 2.0)
        add_oriented_box(scene, sx, sz, yaw_deg, -0.66, 0.66, gy + height, gy + height + 0.16, -0.15, 0.15, "BollardSteelDE", 2.0)
        # Sign faces both sides
        r = math.radians(yaw_deg)
        ux, uz = math.cos(r), math.sin(r)
        vx, vz = -uz, ux
        for sgn in (-1, 1):
            ox, oz = sx + vx * 0.105 * sgn, sz + vz * 0.105 * sgn
            nx, nz = vx * sgn, vz * sgn
            # Top header sign
            add_fascia_sign(scene, ox, gy + height - 0.62, oz, nx, nz, 1.05, 0.56, text_key, depth=0.04)
            # H stop round/square logo panel
            add_fascia_sign(scene, ox, gy + height - 1.40, oz, nx, nz, 0.56, 0.56, h_key, depth=0.04)
            # Timetable panel
            add_quad_world(scene, (ox - ux * 0.44, gy + 1.35, oz - uz * 0.44), (ox + ux * 0.44, gy + 1.35, oz + uz * 0.44),
                           (ox + ux * 0.44, gy + 2.75, oz + uz * 0.44), (ox - ux * 0.44, gy + 2.75, oz - uz * 0.44),
                           "WhitePaintDE", uv_scale=1.5, expected_n=(nx, 0, nz))

    for tx, tz, yaw in [(6976.5, -7590.0, 105.0), (6982.5, -7602.5, 285.0), (6967.5, -7578.0, 105.0),
                        (6995.5, -7610.5, 285.0), (6973.5, -7560.0, 110.0), (6994.0, -7614.5, 110.0)]:
        add_kvg_totem(tx, tz, yaw)

    # 4. NVV H-stop pylons at FSB stop places (original pole coordinates remain clear)
    for px, pz, yaw in [(6981.7, -7599.5, 12.0), (6974.0, -7572.0, 18.0)]:
        add_nvv_pylon_safe(scene, px, pz, yaw)

    # 5. Catenary masts + full cross-span portal wires & droppers/contact wires
    mast_candidates = [(6962.6, -7554.7), (6964.0, -7582.0), (6971.5, -7612.0), (6996.0, -7638.0),
                       (7004.0, -7616.0), (6998.0, -7586.0), (6986.0, -7554.0)]
    placed_masts = []
    for mx, mz in mast_candidates:
        sp = safe_spot(scene, mx, mz, pad=0.55, max_r=7.0)
        if sp is None:
            continue
        sx, sz = sp
        if any(math.hypot(sx - a, sz - b) < 8.0 for a, b in placed_masts):
            continue
        placed_masts.append((sx, sz))
        gy = float(scene.ground_y(sx, sz))
        add_cyl_world(scene, sx, sz, gy - 0.40, gy + 8.5, 0.14, "BollardSteelDE", segs=8)
        # Cantilever arm reaching toward hub center
        vx, vz = 6983.0 - sx, -7596.0 - sz
        vl = math.hypot(vx, vz) or 1.0
        vx, vz = vx / vl, vz / vl
        arm_len = min(6.4, max(3.2, vl * 0.62))
        ex, ez = sx + vx * arm_len, sz + vz * arm_len
        r_yaw = math.degrees(math.atan2(vz, vx))
        add_oriented_box(scene, 0.5 * (sx + ex), 0.5 * (sz + ez), r_yaw, -arm_len * 0.5, arm_len * 0.5,
                         gy + 6.45, gy + 6.57, -0.06, 0.06, "BollardSteelDE", 2.0)
        # diagonal brace strut
        bx, bz = sx + vx * (arm_len * 0.45), sz + vz * (arm_len * 0.45)
        add_oriented_box(scene, 0.5 * (sx + bx), 0.5 * (sz + bz), math.degrees(math.atan2(vz * arm_len * 0.45, vx * arm_len * 0.45)),
                         -arm_len * 0.22, arm_len * 0.22, gy + 5.85, gy + 6.12, -0.035, 0.035, "BollardSteelDE", 2.0)
        # dropper + contact wire
        add_cyl_world(scene, ex, ez, gy + 5.92, gy + 6.45, 0.035, "DarkMetalFrameDE", segs=6)
        add_quad_world(scene, (sx, gy + 6.02, sz - 0.025), (ex, gy + 5.96, ez - 0.025),
                       (ex, gy + 6.00, ez), (sx, gy + 6.06, sz), "CatenaryWireDE", uv_scale=2.0, expected_n=(0, -1, 0))
        add_quad_world(scene, (sx, gy + 6.02, sz - 0.025), (ex, gy + 5.96, ez - 0.025),
                       (ex, gy + 6.00, ez), (sx, gy + 6.06, sz), "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
    # Cross-span overhead wires linking opposite masts (high above asphalt >= 5.9 m)
    if len(placed_masts) >= 2:
        # connect pairs that straddle the hub (one west, one east of 6984)
        west = [p for p in placed_masts if p[0] < 6984.0]
        east = [p for p in placed_masts if p[0] >= 6984.0]
        span_pairs = []
        for wp in west:
            for ep in east:
                d = math.hypot(ep[0] - wp[0], ep[1] - wp[1])
                if 18.0 <= d <= 55.0:
                    span_pairs.append((d, wp, ep))
        span_pairs.sort(key=lambda x: x[0])
        for _d, wp, ep in span_pairs[:2]:
                d = _d
                if True:
                    yw = float(scene.ground_y(wp[0], wp[1])) + 7.10
                    ye = float(scene.ground_y(ep[0], ep[1])) + 7.10
                    # two parallel cross-span wires (messenger + contact) with 0.45m sag
                    for dy, sag in ((0.0, 0.42), (-0.55, 0.30)):
                        prev = None
                        nseg = 6
                        for k in range(nseg + 1):
                            t = k / float(nseg)
                            x = wp[0] + (ep[0] - wp[0]) * t
                            z = wp[1] + (ep[1] - wp[1]) * t
                            y = (yw + dy) * (1 - t) + (ye + dy) * t - sag * math.sin(math.pi * t)
                            cur = (x, y, z)
                            if prev is not None:
                                p0, p1 = prev, cur
                                add_quad_world(scene, (p0[0], p0[1] - 0.022, p0[2]), (p1[0], p1[1] - 0.022, p1[2]),
                                               (p1[0], p1[1] + 0.022, p1[2]), (p0[0], p0[1] + 0.022, p0[2]),
                                               "CatenaryWireDE", uv_scale=2.0, expected_n=(0, -1, 0))
                                add_quad_world(scene, (p0[0], p0[1] - 0.022, p0[2]), (p1[0], p1[1] - 0.022, p1[2]),
                                               (p1[0], p1[1] + 0.022, p1[2]), (p0[0], p0[1] + 0.022, p0[2]),
                                               "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
                            prev = cur
                    # vertical droppers at 1/4, 1/2, 3/4 span
                    for t in (0.25, 0.5, 0.75):
                        x = wp[0] + (ep[0] - wp[0]) * t
                        z = wp[1] + (ep[1] - wp[1]) * t
                        ytop = yw * (1 - t) + ye * t - 0.42 * math.sin(math.pi * t)
                        ybot = ytop - 0.55
                        add_cyl_world(scene, x, z, ybot, ytop, 0.028, "DarkMetalFrameDE", segs=5, cap_top=False)

    # 6. Flush tram rails in the roadway along FSB tram_rails (RM_ overlay exempt)
    if fsb_json and fsb_json.get("tram_rails"):
        for tr in fsb_json["tram_rails"][:8]:
            pts = tr.get("pts") or []
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                ax, az = float(a[0]), float(a[2])
                bx, bz = float(b[0]), float(b[2])
                if not (scene.is_asphalt(ax, az) and scene.is_asphalt(bx, bz)):
                    continue
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L < 0.5:
                    continue
                ux, uz = dx / L, dz / L
                nx, nz = -uz, ux
                for rail_off in (-0.72, 0.72):
                    ox, oz = nx * rail_off, nz * rail_off
                    corners = [(ax + ox - ux * 0.08, az + oz - uz * 0.08),
                               (bx + ox + ux * 0.08, bz + oz + uz * 0.08),
                               (bx + ox + ux * 0.08 + nx * 0.06, bz + oz + uz * 0.08 + nz * 0.06),
                               (ax + ox - ux * 0.08 + nx * 0.06, az + oz - uz * 0.08 + nz * 0.06)]
                    if not all(scene.is_asphalt(c[0], c[1]) for c in corners):
                        continue
                    ys = [scene.road_y(c[0], c[1]) + 0.022 for c in corners]
                    locs = [scene.to_local(c[0], y, c[1]) for c, y in zip(corners, ys)]
                    scene.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_TramRailSteelDE", uv_scale=2.0, force_up=True)

    # 7. RM zebra crosswalks (strictly flush RM_ quads at road_y + 0.018)
    cross_walks = [
        ((6998.0, -7606.0), (7016.0, -7601.0), 5, 0.55, 0.50, 1.0),
        ((6964.0, -7574.0), (6976.0, -7568.0), 4, 0.55, 0.50, 1.0),
        ((7004.0, -7628.0), (7018.0, -7624.0), 4, 0.55, 0.50, 1.0),
        ((6986.0, -7570.0), (7004.0, -7580.0), 5, 0.55, 0.50, 1.0),
        ((7008.0, -7615.0), (7022.0, -7611.0), 4, 0.55, 0.50, 1.0),
    ]
    for p0, p1, ns, sl, sw_, st in cross_walks:
        add_rm_stripes(scene, p0, p1, n_stripes=ns, stripe_len=sl, stripe_w=sw_, step=st)

    # 8. StVO signs, bollards, benches, planters, trees, lamps
    for sx, sz, code in [(6974.5, -7596.0, "H"), (6992.5, -7598.0, "H"), (6984.0, -7566.0, "Z205"),
                         (7002.0, -7622.0, "Z205"), (6968.0, -7570.0, "Z274-30"), (6990.0, -7608.0, "Z205")]:
        add_stvo_safe(scene, sx, sz, yaw_deg=15.0, code=code)
    for bx, bz in [(6972.0, -7584.0), (6991.5, -7612.0), (6979.0, -7612.0), (6998.0, -7632.0),
                   (7010.0, -7608.0), (6958.0, -7570.0), (7022.0, -7628.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post")
    for bx, bz, yaw in [(6971.5, -7580.0, 100.0), (6999.0, -7597.0, 280.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw)
    for px, pz in [(6970.0, -7616.0), (6998.0, -7588.0), (7014.0, -7644.0), (6956.0, -7562.0)]:
        add_planter_safe(scene, px, pz, seed=int((px * 13 + pz * 7)) & 0xFFFF)
    for tx, tz in [(6966.0, -7578.0), (7002.0, -7618.0), (6952.0, -7560.0), (7016.0, -7640.0),
                   (7014.0, -7560.0), (6956.0, -7596.0)]:
        add_tree_safe(scene, tx, tz, species="linden", scale=0.92, yaw_deg=(tx * 7) % 360)
    for lx, lz in [(6974.0, -7588.0), (6990.0, -7606.0), (6978.0, -7618.0), (7006.0, -7624.0), (6994.0, -7598.0)]:
        add_lamp_safe(scene, lx, lz, height=8.0)

    # 9. Cycle 4: digital DFI departure boards, KVG ticket vending machines (platform decks),
    #    extra benches/planters at ground level
    deck_added = 0
    for (dx_, dz_), sk, yaw_d, label in [
        ((6966.5, -7566.0), "ShopSign_ks025_dfi", 21.0, "p0_n"),
        ((6985.0, -7613.0), "ShopSign_ks025_dfi2", 21.0, "p0_s"),
        ((6984.0, -7586.0), "ShopSign_ks025_dfi2", 20.0, "p1_m"),
        ((6988.5, -7597.0), "ShopSign_ks025_dfi", 20.0, "p1_s"),
    ]:
        dy = hub_deck_y(dx_, dz_)
        if dy is None:
            continue
        ok_d = add_dfi_board(scene, dx_, dz_, yaw_deg=yaw_d, sign_key=sk, height=2.75, base_y=dy)
        if ok_d:
            deck_added += 1
            print(f"  [hub] DFI {label} at ({dx_:.1f},{dz_:.1f}) deck_y={dy:.2f}")
    for (tx_, tz_), yaw_t, label in [
        ((6970.5, -7575.0), 21.0, "p0_n"), ((6986.0, -7591.0), 20.0, "p1_m"),
    ]:
        ty = hub_deck_y(tx_, tz_)
        if ty is None:
            continue
        if add_ticket_machine(scene, tx_, tz_, yaw_deg=yaw_t, base_y=ty):
            print(f"  [hub] ticket machine {label} at ({tx_:.1f},{tz_:.1f}) deck_y={ty:.2f}")
    for bx_, bz_, yaw_ in [(6969.0, -7600.5, 100.0), (6968.0, -7606.0, 280.0),
                           (6997.5, -7588.0, 280.0), (6994.0, -7584.0, 100.0)]:
        add_bench_safe(scene, bx_, bz_, yaw_deg=yaw_)
    for px_, pz_, sd_ in [(6970.5, -7608.0, 411), (6956.0, -7590.0, 412), (6998.0, -7580.0, 413), (6994.0, -7622.0, 414)]:
        add_planter_safe(scene, px_, pz_, seed=sd_)


# ==============================================================================
# 4b. Cycle 3 architectural helpers: granite sidewalk/curb runs, terraced
#     retaining walls, multi-colored awnings, rooftop HVAC/chimneys
# ==============================================================================

def add_fabric_awning(scene, wx, wy, wz, nx, nz, width, depth=0.95, drop=0.38, mat="AwningRedDE"):
    """3D fabric shop awning with sloped canvas body, front valance, and slim steel side brackets.
    Uses colored solid materials (AwningRedDE / AwningGreenDE / AwningBlueDE / AwningCreamDE etc.)
    so awnings are never hard-coded red."""
    scene.mat_bank.register_solid_mat(mat, (0.50, 0.10, 0.10), roughness=0.80, metallic=0.0, spec=0.20)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw = width * 0.5
    y0 = wy
    y1 = wy - drop

    def P1(su, sn):
        return (wx + tx * su * hw + nx * sn, y0, wz + tz * su * hw + nz * sn)

    def P2(su, sn, sy):
        return (wx + tx * su * hw + nx * sn, sy, wz + tz * su * hw + nz * sn)

    p0 = P1(-1, 0.06); p1 = P1(1, 0.06)
    p2 = P2(1, depth, y1); p3 = P2(-1, depth, y1)
    add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=1.6, expected_n=(nx * 0.65, 0.75, nz * 0.65))
    add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=1.6, expected_n=(-nx * 0.65, -0.75, -nz * 0.65))
    # front valance
    vh = 0.16
    pv3 = P2(-1, depth, y1 - vh); pv2 = P2(1, depth, y1 - vh)
    add_quad_world(scene, p3, p2, pv2, pv3, mat, uv_scale=1.5, expected_n=(nx, 0, nz))
    add_quad_world(scene, p3, p2, pv2, pv3, mat, uv_scale=1.5, expected_n=(-nx, 0, -nz))
    # triangular side gussets & brackets
    for su in (-1, 1):
        sx, sz = P1(su, 0.06)[0], P1(su, 0.06)[2]
        ex, ez = P2(su, depth, y1)[0], P2(su, depth, y1)[2]
        add_tri_world(scene, (sx, y0, sz), (ex, y1, ez), (sx, y1, sz), mat, uv_scale=1.5, expected_n=(-tx * su, 0, -tz * su))
        add_oriented_box(scene, 0.5 * (sx + ex), 0.5 * (sz + ez), math.degrees(math.atan2(ez - sz, ex - sx)),
                         -0.5 * math.hypot(ex - sx, ez - sz), 0.5 * math.hypot(ex - sx, ez - sz),
                         y1 - 0.025, y1 + 0.025, -0.025, 0.025, "DarkMetalFrameDE", 1.5)


def pick_awning_mat(shop_name):
    n = (shop_name or "").lower()
    if any(k in n for k in ("rewe", "elvan", "selam", "laden", "mix", "unibuch", "laed", "markt", "kiosk")):
        return ("AwningGreenDE" if ("rewe" in n or "elvan" in n or "selam" in n or "laden" in n) else "AwningBlueDE")
    if any(k in n for k in ("aya", "baeck", "patis", "friseur", "hair", "barber", "keskin", "tatli", "copyshop")):
        return "AwningBurgundyDE" if ("aya" in n or "friseur" in n) else ("AwningCreamDE" if "sedruck" in n else "AwningRedDE")
    if any(k in n for k in ("sedruck", "print", "copy", "galaktika", "card", "hwne")):
        return "AwningCreamDE"
    if any(k in n for k in ("habesha", "21st", "baushop", "wasch")):
        return "AwningTealDE" if ("habesha" in n) else "AwningYellowDE"
    return ("AwningBlueDE", "AwningBurgundyDE", "AwningCreamDE", "AwningTealDE", "AwningYellowDE")[sum(ord(ch) for ch in (shop_name or "a")) % 5]


def add_granite_curb_run(scene, pts_xz, width=1.8, curb_h=0.12, lift=0.035, mat_pave="CampusPaveWarmDE",
                         mat_curb="granite_de", pad=0.12, max_chord=4.5, slope_cap=0.032):
    """Short flat-chord granite sidewalk/kerb run following live FSB terrain:
    each chord is flat across its length with capped longitudinal slope (<= slope_cap)
    and buried outer stone kerb faces below terrain (zero levitation, zero road hits,
    granite_de kerb material so curb_wavy=0)."""
    clean = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1.0:
            continue
        nseg = max(1, int(math.ceil(L / max_chord)))
        # Keep whole run only if every sample offset across width is clear of GM_ASPHALT
        ok_run = True
        for k in range(nseg + 1):
            t = k / float(nseg)
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            dx, dz = b[0] - a[0], b[1] - a[1]
            ll = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / ll, dx / ll
            for s in (-(width * 0.5 + 0.22), 0.0, (width * 0.5 + 0.22)):
                qx, qz = px + nx * s, pz + nz * s
                if scene.is_asphalt(qx, qz) or scene.fsb.has_asphalt_pad(qx, qz, pad=pad):
                    ok_run = False
                    break
            if not ok_run:
                break
        if not ok_run:
            continue
        dx, dz = b[0] - a[0], b[1] - a[1]
        ll = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / ll, dx / ll
        y_prev_end = None
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            ax, az = a[0] + dx * t0, a[1] + dz * t0
            bx, bz = a[0] + dx * t1, a[1] + dz * t1
            seg_l = math.hypot(bx - ax, bz - az)
            if seg_l < 0.5:
                continue
            # terrain heights at the chord endpoints (centerline + outer edges)
            def y_ground(px, pz):
                return float(scene.ground_y(px, pz))
            # flat chord top: start at mid ground + curb/lift, clamped longitudinal slope
            g_al = y_ground(ax + nx * width * 0.5, az + nz * width * 0.5)
            g_ar = y_ground(ax - nx * width * 0.5, az - nz * width * 0.5)
            g_bl = y_ground(bx + nx * width * 0.5, bz + nz * width * 0.5)
            g_br = y_ground(bx - nx * width * 0.5, bz - nz * width * 0.5)
            g_c = y_ground(0.5 * (ax + bx), 0.5 * (az + bz))
            g_a = max(g_al, g_ar, g_c)
            g_b = max(g_bl, g_br, g_c)
            ya = max(g_a, g_c) + (curb_h + lift)
            dy = max(-slope_cap * seg_l, min(slope_cap * seg_l, (g_b - g_a)))
            if y_prev_end is not None:
                ya = y_prev_end
                dy = max(-slope_cap * seg_l, min(slope_cap * seg_l, (g_b - g_c)))
            yb = ya + dy
            y_prev_end = yb
            # Slightly raise chord if terrain mid exceeds top so surface never sinks under terrain
            mid_y = 0.5 * (ya + yb)
            if mid_y < g_c + 0.03:
                shift = (g_c + 0.03) - mid_y
                ya += shift
                yb += shift
                y_prev_end = yb
            # Top paving slab chord (single quad, flat chord clamped to terrain)
            hw_ = width * 0.5
            p00 = (ax + nx * hw_, ya, az + nz * hw_)
            p01 = (ax - nx * hw_, ya, az - nz * hw_)
            p11 = (bx - nx * hw_, yb, bz - nz * hw_)
            p10 = (bx + nx * hw_, yb, bz + nz * hw_)
            add_quad_world(scene, p00, p01, p11, p10, mat_pave, uv_scale=2.2, expected_n=(0, 1, 0))
            # Outer stone kerb faces on both sides: flush granite edge + deep buried skirt
            for sgn in (-1.0, 1.0):
                s_edge = width * 0.5 * sgn
                s_out = s_edge + 0.045 * sgn
                p_a0 = (ax + nx * s_edge, ya, az + nz * s_edge)
                p_b0 = (bx + nx * s_edge, yb, bz + nz * s_edge)
                p_a1 = (ax + nx * s_out, g_a - 0.75, az + nz * s_out)
                p_b1 = (bx + nx * s_out, g_b - 0.75, bz + nz * s_out)
                add_quad_world(scene, p_a0, p_b0, p_b1, p_a1, mat_curb, uv_scale=1.8, expected_n=(nx * sgn, 0.08, nz * sgn))


def add_stepped_terrace_wall(scene, pts_xz, height=0.85, thickness=0.55, cap_over=0.10,
                             mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE",
                             pad=0.16, add_stairs_at=None):
    """Terrain-conforming stepped stone retaining wall / terrace edge along pts_xz.
    Buried 0.9 m below ground, cap top 0.75–0.90 m above grade; optional stair flights
    (world xz, yaw) inserted at clear openings."""
    clean = []
    hw_chk = thickness * 0.5 + cap_over + 0.12
    for p in pts_xz:
        if not scene.is_asphalt(p[0], p[1]) and not scene.fsb.has_asphalt_pad(p[0], p[1], pad=pad):
            clean.append((float(p[0]), float(p[1])))
    if len(clean) < 2:
        return 0
    placed = 0
    for i in range(len(clean) - 1):
        a, b = clean[i], clean[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1.2:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        nseg = max(1, int(math.ceil(L / 4.2)))
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            ax, az = a[0] + dx * t0, a[1] + dz * t0
            bx, bz = a[0] + dx * t1, a[1] + dz * t1
            sl = math.hypot(bx - ax, bz - az)
            if sl < 0.8:
                continue
            # verify entire wall footprint across both faces is clear of asphalt
            seg_ok = True
            for tk in (0.0, 0.5, 1.0):
                pxk, pzk = ax + (bx - ax) * tk, az + (bz - az) * tk
                for sk in (-hw_chk, 0.0, hw_chk):
                    if scene.is_asphalt(pxk + nx * sk, pzk + nz * sk) or scene.fsb.has_asphalt_pad(pxk + nx * sk, pzk + nz * sk, pad=pad):
                        seg_ok = False
                        break
                if not seg_ok:
                    break
            if not seg_ok:
                continue
            # steepest/highest local ground along both faces -> slab top & buried base
            g_a = float(scene.ground_y(ax, az)); g_b = float(scene.ground_y(bx, bz))
            g_m = float(scene.ground_y(0.5 * (ax + bx), 0.5 * (az + bz)))
            yt_a = g_a + height; yt_b = g_b + height
            y_cap_a = max(g_a, g_m, g_b) + height * 0.96
            y_cap_b = max(g_b, g_m, g_a) + height * 0.96
            y_base = min(g_a, g_b, g_m) - 0.95
            yaw = math.degrees(math.atan2(uz, ux))
            cx, cz = 0.5 * (ax + bx), 0.5 * (az + bz)
            # wall body oriented box (terrain grounded deep skirt)
            add_oriented_box(scene, cx, cz, yaw, -sl * 0.5 - 0.04, sl * 0.5 + 0.04,
                             y_base, 0.5 * (y_cap_a + y_cap_b) - 0.06, -thickness * 0.5, thickness * 0.5,
                             mat_wall, 2.2, skip_bottom=True)
            # overhanging flat coping cap
            add_oriented_box(scene, cx, cz, yaw, -sl * 0.5 - 0.04, sl * 0.5 + 0.04,
                             0.5 * (y_cap_a + y_cap_b) - 0.07, 0.5 * (y_cap_a + y_cap_b) + 0.07,
                             -(thickness * 0.5 + cap_over), (thickness * 0.5 + cap_over),
                             mat_cap, 2.0, skip_bottom=True)
            ACTIVE_WALLS.append((ax, az, bx, bz, thickness * 0.5 + cap_over + 0.28))
            placed += 1
            # Retaining wall block collider skipped (too small to collide)
    # Optional stairs
    if add_stairs_at:
        for st in add_stairs_at:
            if len(st) == 3:
                sx, sz, syaw = st
            else:
                continue
            if scene.is_asphalt(sx, sz) or scene.fsb.has_asphalt_pad(sx, sz, pad=pad):
                continue
            gy = float(scene.ground_y(sx, sz))
            n_steps = 4
            for s_i in range(n_steps):
                add_oriented_box(scene, sx, sz, syaw, -0.95, 0.95,
                                 gy - 0.55, gy + (s_i + 1) * 0.145, (s_i - 2) * 0.34 - 0.16, (s_i - 2) * 0.34 + 0.16,
                                 "granite_de", 1.8, skip_bottom=False)
    return placed


def add_roof_plant_kit(scene, cx, cz, deck_y, mats_u="UniGlassDarkDE", mats_f="UniMullionAluDE",
                       hvac_h=1.45, chimney_h=2.8, include_lantern=False):
    """Rooftop HVAC units, skylight/monitor housing, and brick/steel service chimneys on
    academic roof decks (for ING I Glaskasten, Wiso A/B/C, Hörsaalzentrum, FB 6, Campus Carree)."""
    # Central glazed roof lantern / monitor
    if include_lantern:
        add_box_world(scene, cx - 4.0, cx + 4.0, deck_y - 0.05, deck_y + 1.2, cz - 2.0, cz + 2.0, mats_u, 2.0, skip_bottom=True)
        add_box_world(scene, cx - 4.2, cx + 4.2, deck_y + 1.18, deck_y + 1.32, cz - 2.2, cz + 2.2, mats_f, 2.0, skip_bottom=True)
    # 2 HVAC units (galv steel housing + dark louver cap)
    for sgn in (-1, 1):
        hx, hz = cx + sgn * 3.2, cz + sgn * 1.4
        add_box_world(scene, hx - 1.35, hx + 1.35, deck_y, deck_y + hvac_h, hz - 0.95, hz + 0.95, "GalvSteelDE", 2.0, skip_bottom=True)
        add_box_world(scene, hx - 1.1, hx + 1.1, deck_y + hvac_h, deck_y + hvac_h + 0.16, hz - 0.75, hz + 0.75, "DarkMetalFrameDE", 1.8, skip_bottom=True)
        # fan ring / louver
        add_box_world(scene, hx - 0.8, hx + 0.8, deck_y + hvac_h + 0.16, deck_y + hvac_h + 0.30, hz - 0.5, hz + 0.5, "PitchDarkDE", 1.8, skip_bottom=True)
    # Brick service chimney stack
    add_box_world(scene, cx - 0.55, cx + 0.55, deck_y, deck_y + chimney_h, cz - 0.55, cz + 0.55, "HenschelBrickDE", 2.2, skip_bottom=True)
    add_box_world(scene, cx - 0.72, cx + 0.72, deck_y + chimney_h, deck_y + chimney_h + 0.22, cz - 0.72, cz + 0.72, "TerraceCapDE", 2.0, skip_bottom=True)
    add_box_world(scene, cx - 0.38, cx + 0.38, deck_y + chimney_h + 0.22, deck_y + chimney_h + 0.26, cz - 0.38, cz + 0.38, "PitchDarkDE", 1.6, skip_bottom=True)


def add_rooftop_skylight_strips(scene, cx, cz, deck_y, yaw_deg=0.0, n=3, length=6.0, wid=1.4):
    """Row of crisp aluminium-framed rooflights (skylights) on academic halls."""
    r = math.radians(yaw_deg)
    for k in range(n):
        off = (k - (n - 1) * 0.5) * (wid + 1.2)
        sx = cx - off * math.sin(r)
        sz = cz + off * math.cos(r)
        add_oriented_box(scene, sx, sz, yaw_deg, -length * 0.5, length * 0.5, deck_y - 0.05, deck_y + 0.55,
                         -wid * 0.5, wid * 0.5, "UniGlassBlueDE", 1.8, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_deg, -length * 0.5 - 0.12, length * 0.5 + 0.12, deck_y + 0.54, deck_y + 0.66,
                         -wid * 0.5 - 0.12, wid * 0.5 + 0.12, "UniMullionAluDE", 1.8, skip_bottom=True)



# ==============================================================================
# 4c. Cycle 4 helpers: continuous terrain-following sidewalk ribbons,
#     compact alpha-mask hedges, DFI departure boards, KVG ticket machines,
#     street proximity tiers and generic shopfront allocation
# ==============================================================================

def load_walk_cache():
    try:
        import json as _json
        with open(SIDEWALK_CACHE, "r", encoding="utf-8") as f:
            raw = _json.load(f)
    except Exception as exc:
        print(f"  [warn] sidewalk cache unreadable: {exc}")
        return []
    out = []
    for r in raw:
        pts = []
        for q in (r.get("pts") or []):
            x, z = float(q[0]), float(q[1])
            if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > 0.08:
                pts.append((x, z))
        if len(pts) >= 2:
            out.append({"name": r.get("name") or "walk", "block": str(r.get("block") or ""),
                        "width": float(r.get("width") or 1.35), "pts": pts})
    return out


def add_walk_ribbons(scene, block_key, extra_runs=()):
    """Continuous terrain-following granite-kerbed pedestrian ribbons for one sub-block."""
    runs = [r for r in load_walk_cache() if r["block"] == block_key]
    for ex in extra_runs:
        runs.append({"name": f"seam_{block_key}", "width": 1.3,
                     "pts": [(float(q[0]), float(q[1])) for q in ex]})
    ACTIVE_WALKS.clear()
    for r in runs:
        ACTIVE_WALKS.append((list(r["pts"]), max(0.65, r["width"] * 0.5)))
    n_ok = 0
    for k, r in enumerate(runs):
        pts = r["pts"]
        # worst local slope -> adaptive chord length so surface stays glued to terrain (step <= ~0.12 m)
        worst = 0.04
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1.0:
                continue
            n = max(1, int(math.ceil(L / 1.0)))
            prev = float(scene.ground_y(*a))
            for j in range(1, n + 1):
                t = j / float(n)
                gy = float(scene.ground_y(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                sg = abs(gy - prev) / (L / n)
                if sg > worst:
                    worst = sg
                prev = gy
        chord = max(2.2, min(7.5, 0.115 / max(0.01, worst)))
        mat_p = "CampusPaveWarmDE" if (k % 3 != 2) else "CampusPaveDarkDE"
        add_granite_curb_run(scene, pts, width=r["width"], curb_h=0.10, lift=0.035, mat_pave=mat_p,
                             mat_curb="granite_de", pad=0.075, max_chord=chord, slope_cap=0.62)
        n_ok += 1
    return n_ok


def add_hedge_compact(scene, pts_xz, height=1.05, width=0.74, seed=42, spacing=1.15):
    """Lightweight organic alphaMode=MASK privet hedge (~28 verts/m instead of ~165):
    dark inner foliage volume + alternating 3D botanical leaf cards (BotanicalLeafMaskDE/DarkDE).
    Preserves alpha mask requirement while reclaiming GLB budget in dense campus blocks."""
    if len(pts_xz) < 2:
        return 0
    rng = random.Random(int(seed))
    # resample polyline
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(L / spacing)))
        for k in range(ns + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(ns)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    # keep only strict clear points
    clean = []
    for (px, pz) in samples:
        if scene.is_asphalt(px, pz) or scene.fsb.has_asphalt_pad(px, pz, pad=width * 0.5 + 0.24):
            continue
        clean.append((px, pz, float(scene.ground_y(px, pz))))
    if len(clean) < 2:
        return 0
    hw = width * 0.42
    # dark inner foliage volume (3 faces per segment)
    rings = []
    for idx, (px, pz, gy) in enumerate(clean):
        i0 = max(0, idx - 1); i1 = min(len(clean) - 1, idx + 1)
        dx = clean[i1][0] - clean[i0][0]; dz = clean[i1][1] - clean[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        rings.append(((px + nx * hw, gy - 0.15, pz + nz * hw), (px - nx * hw, gy - 0.15, pz - nz * hw),
                      (px - nx * hw * 0.72, gy + height * 0.90, pz - nz * hw * 0.72),
                      (px + nx * hw * 0.72, gy + height * 0.90, pz + nz * hw * 0.72)))
    dm = "BotanicalLeafDarkDE"
    for i in range(len(rings) - 1):
        a0, b0, c0, d0 = rings[i]; a1, b1, c1, d1 = rings[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            la0 = scene.to_local(*pa0); lb0 = scene.to_local(*pb0)
            la1 = scene.to_local(*pa1); lb1 = scene.to_local(*pb1)
            idxs = [scene.mesh.add_vert(*p) for p in (la0, la1, lb1, lb0)]
            scene.mesh.add_face(idxs, dm, uvs=[(0.0, 0.0), (0.8, 0.0), (0.8, 0.8), (0.0, 0.8)])
    # exterior botanical cards: 2 side cards + 1 crown card per station
    def card(px, py, pz, yaw_r, tilt_r, hu, hv, mat):
        cy, sy = math.cos(yaw_r), math.sin(yaw_r)
        ct, st = math.cos(tilt_r), math.sin(tilt_r)
        u_vec = (cy * ct, sy * ct, st)
        v_vec = (-sy, cy, 0.0)
        v_vec = (v_vec[0], v_vec[1] * 0.92, 0.0)
        c_loc = scene.to_local(px, py, pz)
        scene.add_foliage_card(c_loc, u_vec, v_vec, hu, hv, mat_name=mat)
    for idx, (px, pz, gy) in enumerate(clean):
        i0 = max(0, idx - 1); i1 = min(len(clean) - 1, idx + 1)
        dx = clean[i1][0] - clean[i0][0]; dz = clean[i1][1] - clean[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        for side in (-1.0, 1.0):
            lat = side * (width * 0.30 + rng.uniform(-0.04, 0.05))
            y = gy + height * 0.50 + rng.uniform(-0.06, 0.06)
            px2 = px + nx * lat + ux * rng.uniform(-0.16, 0.16)
            pz2 = pz + nz * lat + uz * rng.uniform(-0.16, 0.16)
            yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.5, 0.5)
            mat_c = "BotanicalLeafMaskDE" if (idx % 3 != 0) else "BotanicalLeafDarkDE"
            card(px2, y, pz2, yaw_c, rng.uniform(-0.28, 0.28), 0.56, 0.50, mat_c)
        # crown card (tilted near horizontal)
        yaw_c = rng.uniform(0, math.tau)
        tilt_c = math.pi * 0.5 + rng.uniform(-0.42, 0.42)
        px2 = px + ux * rng.uniform(-0.20, 0.20)
        pz2 = pz + uz * rng.uniform(-0.20, 0.20)
        card(px2, gy + height * 0.96 + rng.uniform(-0.03, 0.04), pz2, yaw_c, tilt_c, 0.56, 0.54,
             "BotanicalLeafMaskDE" if ((idx + 1) % 2 == 0) else "BotanicalLeafDarkDE")
    return len(clean)


def add_planted_strip(scene, pts_xz, width=2.2, curb_h=0.14, lift=0.05, mat_soil="MulchSoilDE",
                      mat_curb="granite_de", hedge_h=0.72, seed=42, max_chord=2.6, pad=0.08):
    """Cycle 5 planted promenade / median strip: terrain-conforming granite-kerbed raised soil bed
    with buried stone skirts and a low alpha-mask box hedge running down the centerline."""
    ACTIVE_WALLS.append((pts_xz[0][0], pts_xz[0][1], pts_xz[-1][0], pts_xz[-1][1], width * 0.5 + 0.30))
    placed = 0
    for si in range(len(pts_xz) - 1):
        a, b = pts_xz[si], pts_xz[si + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        nseg = max(1, int(math.ceil(L / max_chord)))
        nx, nz = -dz / L, dx / L
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            ax, az = a[0] + dx * t0, a[1] + dz * t0
            bx, bz = a[0] + dx * t1, a[1] + dz * t1
            sl = math.hypot(bx - ax, bz - az)
            if sl < 0.4:
                continue
            hw = width * 0.5
            okseg = True
            for qx, qz in ((ax, az), (bx, bz), (0.5 * (ax + bx), 0.5 * (az + bz))):
                for s_off in (-(hw + 0.14), 0.0, hw + 0.14):
                    px, pz = qx + nx * s_off, qz + nz * s_off
                    if scene.is_asphalt(px, pz) or scene.fsb.has_asphalt_pad(px, pz, pad=pad):
                        okseg = False
                        break
                if not okseg:
                    break
            if not okseg:
                continue
            def gmax(px, pz):
                return max(float(scene.ground_y(px + nx * hw, pz + nz * hw)),
                           float(scene.ground_y(px - nx * hw, pz - nz * hw)),
                           float(scene.ground_y(px, pz)))
            ya = gmax(ax, az) + lift
            yb = gmax(bx, bz) + lift
            ga_min = min(float(scene.ground_y(ax, az)), float(scene.ground_y(ax + nx * hw, az + nz * hw)),
                         float(scene.ground_y(ax - nx * hw, az - nz * hw)))
            gb_min = min(float(scene.ground_y(bx, bz)), float(scene.ground_y(bx + nx * hw, bz + nz * hw)),
                         float(scene.ground_y(bx - nx * hw, bz - nz * hw)))
            # soil top
            add_quad_world(scene, (ax - nx * hw, ya, az - nz * hw), (ax + nx * hw, ya, az + nz * hw),
                           (bx + nx * hw, yb, bz + nz * hw), (bx - nx * hw, yb, bz - nz * hw),
                           mat_soil, uv_scale=2.4, expected_n=(0, 1, 0))
            # granite kerb borders (top lip + buried outer face) on both sides
            for sgn in (-1.0, 1.0):
                s_edge = sgn * hw
                s_out = sgn * (hw + 0.14)
                p_a0 = (ax + nx * s_edge, ya + 0.025, az + nz * s_edge)
                p_b0 = (bx + nx * s_edge, yb + 0.025, bz + nz * s_edge)
                p_a1 = (ax + nx * s_out, ya + 0.025, az + nz * s_out)
                p_b1 = (bx + nx * s_out, yb + 0.025, bz + nz * s_out)
                # top lip strip (bridge from soil edge to outer edge)
                add_quad_world(scene, p_a0, p_a1, p_b1, p_b0, mat_curb, uv_scale=1.8, expected_n=(0, 1, 0))
                # outer face down to buried skirt
                p_a2 = (p_a1[0], ga_min - 0.55, p_a1[2])
                p_b2 = (p_b1[0], gb_min - 0.55, p_b1[2])
                add_quad_world(scene, p_a1, p_b1, p_b2, p_a2, mat_curb, uv_scale=1.8, expected_n=(nx * sgn, 0.1, nz * sgn))
            placed += 1
    # low box hedge down centerline (alphaMode MASK)
    if placed > 0:
        for si in range(len(pts_xz) - 1):
            add_hedge_compact(scene, [pts_xz[si], pts_xz[si + 1]], height=hedge_h,
                              width=min(0.95, width * 0.44), seed=seed + si * 17, spacing=1.05)
    return placed


def add_offstreet_bay(scene, x0, x1, z0, z1, surface="CampusPaveDarkDE"):
    """Cycle 5 off-street perpendicular parking bay (11 x 4.8 m, 2 bays) with 2 parked cars seated
    flush on the bay surface (0 wheel_sink, verified clear of asphalt/buildings/walks)."""
    for i in range(9):
        for j in range(5):
            px = x0 + (x1 - x0) * i / 8.0
            pz = z0 + (z1 - z0) * j / 4.0
            if scene.is_asphalt(px, pz) or scene.fsb.has_asphalt_pad(px, pz, pad=0.40):
                return False
            if ACTIVE_WALKS and walk_dist_xz(px, pz) < 0.35:
                return False
            if BLD_POLYS and bld_dist_xz(px, pz) < 0.40:
                return False
    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    try:
        scene.add_parking_bay(corners, bays=2, angle_deg=90, surface=surface, with_cars=True, depth=(z1 - z0))
    except Exception as exc:
        print(f"  [warn] parking bay skipped: {exc}")
        return False
    ACTIVE_WALLS.append((x0, z0, x1, z0, 2.75))
    ACTIVE_WALLS.append((x0, z1, x1, z1, 2.75))
    return True


def add_dfi_board(scene, wx, wz, yaw_deg=105.0, sign_key="ShopSign_ks025_dfi", height=2.95, pad=0.62, base_y=None):
    """Slim double-sided digital passenger information (DFI) departure board on steel feet."""
    if base_y is None:
        if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=pad):
            return False
        gy = float(scene.ground_y(wx, wz))
    else:
        gy = float(base_y)
    # dark steel body + plinth
    add_oriented_box(scene, wx, wz, yaw_deg, -0.18, 0.18, gy - 0.35, gy + 0.16, -0.32, 0.32, "ShopSignFrameDE", 2.0)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.86, 0.86, gy + 0.14, gy + height, -0.085, 0.085, "ShopSignFrameDE", 2.0)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.92, 0.92, gy + height, gy + height + 0.10, -0.11, 0.11, "UniMullionAluDE", 1.8)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.82, 0.82, gy + 0.10, gy + 0.22, -0.10, 0.10, "KvgBlueDE", 1.8)
    r = math.radians(yaw_deg)
    ux, uz = math.cos(r), math.sin(r)
    vx, vz = -uz, ux
    for sgn in (-1, 1):
        ox, oz = wx + vx * 0.095 * sgn, wz + vz * 0.095 * sgn
        nx, nz = vx * sgn, vz * sgn
        add_fascia_sign(scene, ox, gy + 1.72, oz, nx, nz, 1.52, 1.16, sign_key, depth=0.05)
        # slim route strip below main screen
        add_fascia_sign(scene, ox, gy + 0.86, oz, nx, nz, 1.46, 0.34, "ShopSign_ks025_kvgtotde", depth=0.04)
    return True


def add_ticket_machine(scene, wx, wz, yaw_deg=15.0, pad=0.82, base_y=None):
    """KVG blue/grey ticket vending machine with display, keypad and ticket slot."""
    if base_y is None:
        if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=pad):
            return False
        gy = float(scene.ground_y(wx, wz))
    else:
        gy = float(base_y)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.68, 0.68, gy - 0.30, gy + 0.10, -0.44, 0.44, "concrete_conc", 2.0)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.62, 0.62, gy + 0.08, gy + 2.12, -0.34, 0.34, "KvgBlueDE", 2.0)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.66, 0.66, gy + 2.12, gy + 2.34, -0.38, 0.38, "ShopSignFrameDE", 2.0)
    r = math.radians(yaw_deg)
    vx, vz = -math.sin(r), math.cos(r)
    for sgn in (-1, 1):
        ox, oz = wx + vx * 0.365 * sgn, wz + vz * 0.365 * sgn
        nx, nz = vx * sgn, vz * sgn
        # blue KVG header band + display/keypad inset panel
        add_fascia_sign(scene, ox, gy + 1.98, oz, nx, nz, 1.10, 0.26, "ShopSign_ks025_ticket", depth=0.035)
        add_fascia_sign(scene, ox, gy + 1.52, oz, nx, nz, 0.92, 0.42, "ShopSign_ks025_dfi2", depth=0.03)
        add_oriented_box(scene, ox, oz, yaw_deg, -0.46, 0.46, gy + 0.72, gy + 1.22, -0.045, 0.045, "ShopSignFrameDE", 1.8)
        add_oriented_box(scene, ox, oz, yaw_deg, -0.18, 0.18, gy + 0.42, gy + 0.58, -0.04, 0.04, "PitchDarkDE", 1.6)
        add_oriented_box(scene, ox, oz, yaw_deg, -0.08, 0.08, gy + 0.26, gy + 0.30, -0.04, 0.04, "GalvSteelDE", 1.5)
    return True


def compute_street_tiers(gt):
    """Fill STREET_TIER (distance to nearest OSM street), RICH_BLDS (street-facing ranked
    facades selected for sills/cornices) and GEN_SHOPS (generic shopfront assignments)."""
    STREET_TIER.clear()
    RICH_BLDS.clear()
    GEN_SHOPS.clear()
    segs = []
    seen = set()
    for st in (gt.get("osm", {}).get("streets") or []):
        pts = st.get("geometry_world") or []
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            if math.hypot(bx - ax, bz - az) < 0.5:
                continue
            key = (round(min(ax, bx), 1), round(min(az, bz), 1), round(max(ax, bx), 1), round(max(az, bz), 1))
            if key in seen:
                continue
            seen.add(key)
            segs.append((ax, az, bx, bz))
    if not segs:
        return

    def nearest(x, z):
        best = 1e9
        bpx, bpz = x, z
        for ax, az, bx, bz in segs:
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-9:
                d = math.hypot(x - ax, z - az)
                px, pz = ax, az
            else:
                t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
                px, pz = ax + dx * t, az + dz * t
                d = math.hypot(x - px, z - pz)
            if d < best:
                best, bpx, bpz = d, px, pz
        return best, bpx, bpz

    # raw shop hosts to avoid overriding OSM shops
    def inside(x, z, poly):
        c = False; j = len(poly) - 1
        for i in range(len(poly)):
            xi, zi = poly[i]; xj, zj = poly[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                c = not c
            j = i
        return c
    host_ids = set()
    for sh in (gt.get("osm", {}).get("shops") or []):
        if not sh.get("name"):
            continue
        wx, wz = sh.get("wx"), sh.get("wz")
        if wx is None or wz is None:
            continue
        for b in gt["buildings"]:
            if inside(float(wx), float(wz), b["polygon_world"]):
                host_ids.add(b["id"])
                break
    hero_keys = ("Hauptpost", "Feuerwache", "Synagoge", "Rewe", "novostar", "Incon", "Universitaetsbibliothek",
                 "Ingenieurwissenschaften", "FB 6 Architektur", "Schule am Wall", "Geistes- und Kultur", "Wiso ",
                 "Hoersaalzentrum", "Betriebstechnik", "Uni-comp.eu", "Campus Center", "Zentralmensa", "Max Kade",
                 "K 19", "Werkstattgebaeude", "HoPla Kinderhaus", "Henschelschornstein", "Giesshaus",
                 "IT Servicecentrum", "Institut fuer Musik", "Campus Carree", "Zentrale Universitaetsverwaltung",
                 "Elvan Market", "Cafeteria Pavillon", "Ev. Kirche")
    by_block = {}
    shop_pts = {}
    for b in gt["buildings"]:
        d, px, pz = nearest(b["cx"], b["cz"])
        STREET_TIER[b["id"]] = d
        blk = block_of_bld(b["cx"], b["cz"])
        by_block.setdefault(blk, []).append((d, b["id"]))
        shop_pts[b["id"]] = (px, pz)
    rich_cap = {"1A": 12, "1B": 14, "2A": 20, "2B": 27, "3": 13, "4": 15, "5": 20}
    rich_dist = {"1A": 18.0, "1B": 26.0, "2A": 26.0, "2B": 18.0, "3": 22.0, "4": 22.0, "5": 24.0}
    for blk, lst in by_block.items():
        lst.sort()
        for d, bid in lst[:rich_cap.get(blk, 10)]:
            if d <= rich_dist.get(blk, 16.0):
                RICH_BLDS.add(bid)
    # generic shopfronts (avoid OSM hosts + heroes, nearest street point for face selection)
    shop_limit = {"1A": 3, "1B": 5, "2A": 7, "2B": 8, "3": 3, "4": 3, "5": 6}
    name_idx = 0
    for blk in ("1A", "1B", "2A", "2B", "3", "4", "5"):
        cands = []
        for d, bid in sorted(by_block.get(blk, [])):
            if d > 10.5 or bid in host_ids:
                continue
            b = next(x for x in gt["buildings"] if x["id"] == bid)
            nm = (b.get("name") or "")
            if any(k.lower() in nm.lower() for k in hero_keys):
                continue
            if float(b.get("area_m2") or 0.0) < 110.0 or float(b.get("height_m") or 0.0) < 6.0:
                continue
            cands.append((d, bid, b))
        for d, bid, b in cands[:shop_limit.get(blk, 3)]:
            gname = GENERIC_SHOPS[name_idx % len(GENERIC_SHOPS)]
            name_idx += 1
            spx, spz = shop_pts[bid]
            GEN_SHOPS[bid] = (gname, spx, spz)

# ==============================================================================
# 5. Building selection helpers
# ==============================================================================

def choose_poly(b):
    pw = b["polygon_world"]
    hw = b.get("hull_world") or []
    ap = abs(kbk._poly_area_xz(pw))
    ah = abs(kbk._poly_area_xz(hw)) if len(hw) >= 3 else 0.0
    A = float(b.get("area_m2") or 0.0)
    if ah > 0 and abs(ah - A) < abs(ap - A) * 0.6:
        return hw, "hull"
    return pw, "poly"


def contained_id_set(gt):
    polys = {}
    for b in gt["buildings"]:
        poly, kind = choose_poly(b)
        polys[b["id"]] = (poly, float(b.get("area_m2") or 0.0))
        b["_poly"] = poly

    def point_in(x, z, poly):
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

    contained = set()
    for b in gt["buildings"]:
        poly, A = polys[b["id"]]
        xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
        for c in gt["buildings"]:
            if c["id"] == b["id"]:
                continue
            cp, cA = polys[c["id"]]
            if cA > A * 1.18 and point_in(b["cx"], b["cz"], cp):
                cxs = [p[0] for p in cp]; czs = [p[1] for p in cp]
                if (min(xs) >= min(cxs) - 1.0 and max(xs) <= max(cxs) + 1.0 and
                        min(zs) >= min(czs) - 1.0 and max(zs) <= max(czs) + 1.0):
                    contained.add(b["id"])
                    break
    return contained


def block_of_bld(cx, cz):
    """Cycle 4: seven strictly disjoint sub-block labels (1A/1B, 2A/2B, 3, 4, 5)."""
    if cz >= -7780.0:
        if cx < 6945.0:
            return "1A"
        if cx < 7050.0:
            return "1B"
    if cz < -7780.0 and cx < 7050.0:
        return "2A" if cx < 6900.0 else "2B"
    if 7050.0 <= cx < 7315.0:
        return "3" if cz >= -7790.0 else "4"
    return "5"


def add_compact_rect_building(scene, bld, bbox, idx, shop_info=None, balcony_bays=None,
                              shop_color_mode=True, shop_pt=None):
    """Lightweight 4-sided LoD2 building: mapkit shell + roof (gable/hip/flat) with compact
    4-tri/window framed THA7WindowAtlasDE windows; optional 3D shopfront (sign fascia + awning)
    on 1-2 street faces, collision-safe balcony stack, and Cycle 4 street-facing enrichment
    (projecting sills, window lintels, roof cornice band, string courses)."""
    corners_raw, _metrics = kbk.oriented_rect_from_poly(bld["_poly"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
    if corners is None:
        return None
    wall_mat, roof, roof_mat, _win_style = kbk.pick_kassel_materials(bld, idx)
    h_total = float(bld.get("height_m") or 10.0)
    roof_allowance = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / float(floors)))
    bname = kbk._ascii_clean(bld.get("name") or bld.get("id") or f"b_{idx}", 20).replace(" ", "_")
    rich = bld["id"] in RICH_BLDS
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=f"b_{idx:03d}_{bname}",
    )
    area = float(bld.get("area_m2") or 0.0)
    if area < 95.0 and h_total < 6.5:
        return bh

    # Optional OSM / generic shopfronts on face(s) nearest shop point (only if projection clear)
    shop_face = None
    extra_shop_face = None
    if shop_info:
        shop_names, spx, spz = shop_info
        cand = []
        for fk in ("0", "1", "2", "3"):
            fr = bh.faces[fk]
            Lf = float(fr["L"])
            if Lf < 5.5 or Lf > 62.0:
                continue
            mx = fr["p0"][0] + fr["ux"] * Lf * 0.5
            mz = fr["p0"][1] + fr["uz"] * Lf * 0.5
            nx_, nz_ = fr["nx"], fr["nz"]
            mxp, mzp = mx + nx_ * 0.8, mz + nz_ * 0.8
            if scene.is_asphalt(mxp, mzp) or scene.fsb.has_asphalt_pad(mxp, mzp, pad=0.10):
                continue
            d = math.hypot(mx - spx, mz - spz) - min(6.0, Lf * 0.25)
            cand.append((d, fk))
        cand.sort()
        for si, (d, fk) in enumerate(cand[:2]):
            try:
                bh.add_shopfront(fk, ground_h=3.35, sign_text=shop_names, awning_color=None)
                if si == 0:
                    shop_face = fk
                else:
                    extra_shop_face = fk
                fr = bh.faces[fk]
                Lf = float(fr["L"])
                m_u = Lf * 0.06
                aw_w = max(2.4, Lf - 2.0 * max(0.25, m_u) - 0.3)
                aw_depth = 0.92
                mxw = fr["p0"][0] + fr["ux"] * Lf * 0.5
                mzw = fr["p0"][1] + fr["uz"] * Lf * 0.5
                nx_, nz_ = fr["nx"], fr["nz"]
                proj_ok = all(
                    not (scene.is_asphalt(mxw + nx_ * dd, mzw + nz_ * dd) or
                         scene.fsb.has_asphalt_pad(mxw + nx_ * dd, mzw + nz_ * dd, pad=0.12))
                    for dd in (0.2, 0.55, aw_depth + 0.08)
                )
                if proj_ok:
                    aw_mat = pick_awning_mat(shop_names)
                    add_fabric_awning(scene, mxw + nx_ * 0.08, bh.plinth_top_y + 3.25, mzw + nz_ * 0.08,
                                      nx_, nz_, aw_w, depth=aw_depth, drop=0.36, mat=aw_mat)
            except Exception as exc:
                print(f"  [warn] shopfront skipped {shop_names}: {exc}")

    # Optional collision-safe balcony stack on a residential face (floors 1..2)
    balc_face = None
    if balcony_bays is not None and floors >= 3:
        try:
            fks = [fk for fk in ("0", "1", "2", "3") if float(bh.faces[fk]["L"]) >= 8.0
                   and fk not in (shop_face, extra_shop_face)]
            if fks:
                bfk = max(fks, key=lambda fk: float(bh.faces[fk]["L"]))
                bh.add_balcony_stack(bfk, bay_indices=balcony_bays, floors=[1, 2], depth=1.05,
                                     style="chamfered_concrete", parapet_h=1.0, flowers="none")
                balc_face = bfk
        except Exception as exc:
            print(f"  [warn] balcony skipped: {exc}")

    fr_mat = "WhiteFrameDE" if wall_mat.startswith("plaster") else "plaster_cream_de"
    trim_mat = "TerraceCapDE" if (rich and wall_mat.startswith("plaster")) else ("TerraceCapDE" if rich else fr_mat)
    win_top = bh.eave_y
    win_bot = bh.plinth_top_y
    for fk in ("0", "1", "2", "3"):
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 3.6:
            continue
        bay_target = 5.6 if rich else 6.2
        bays = max(1, min(6 if rich else 4, int(round(L / bay_target))))
        fh = (win_top - win_bot) / float(max(1, floors))
        m = min(0.85, L * 0.10)
        span = max(0.5, L - 2.0 * m)
        bay_w = span / float(bays)
        ww = min(1.62 if rich else 1.55, bay_w * 0.56)
        wh = min(1.62 if rich else 1.55, fh * 0.54)
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]
        wfl = min(floors, 6 if rich else 4)
        # Cycle 4 cornice band + belt course for selected street-facing buildings
        for fl in range(wfl):
            if shop_face == fk and fl == 0:
                continue
            if extra_shop_face == fk and fl == 0:
                continue
            if balc_face == fk and fl in (1, 2):
                continue
            cy = win_bot + fl * fh + fh * 0.54
            y0 = max(win_bot + 0.35, cy - wh * 0.5)
            y1 = min(win_top - 0.28, cy + wh * 0.5)
            if y1 - y0 < 0.45:
                continue
            for b in range(bays):
                cu = m + (b + 0.5) * bay_w
                u0, u1 = cu - ww * 0.5, cu + ww * 0.5

                def ptl(u, y, d):
                    return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

                scene.mesh.add_quad_auto_uv(ptl(u0 - 0.08, y0 - 0.06, 0.025), ptl(u1 + 0.08, y0 - 0.06, 0.025),
                                            ptl(u1 + 0.08, y1 + 0.06, 0.025), ptl(u0 - 0.08, y1 + 0.06, 0.025),
                                            fr_mat, uv_scale=2.0)
                scene.mesh.add_quad_auto_uv(ptl(u0, y0, 0.042), ptl(u1, y0, 0.042),
                                            ptl(u1, y1, 0.042), ptl(u0, y1, 0.042),
                                            "THA7WindowAtlasDE", uv_scale=1.6)
                if rich:
                    # projecting stone sill + slim lintel hood
                    scene.mesh.add_quad_auto_uv(ptl(u0 - 0.11, y0 - 0.10, 0.025), ptl(u1 + 0.11, y0 - 0.10, 0.025),
                                                ptl(u1 + 0.11, y0 - 0.10, 0.135), ptl(u0 - 0.11, y0 - 0.10, 0.135),
                                                trim_mat, uv_scale=2.0)
                    scene.mesh.add_quad_auto_uv(ptl(u0 - 0.10, y0 - 0.10, 0.135), ptl(u1 + 0.10, y0 - 0.10, 0.135),
                                                ptl(u1 + 0.10, y0 - 0.02, 0.135), ptl(u0 - 0.10, y0 - 0.02, 0.135),
                                                trim_mat, uv_scale=2.0)
                    scene.mesh.add_quad_auto_uv(ptl(u0 - 0.10, y1 + 0.05, 0.025), ptl(u1 + 0.10, y1 + 0.05, 0.025),
                                                ptl(u1 + 0.10, y1 + 0.17, 0.025), ptl(u0 - 0.10, y1 + 0.17, 0.025),
                                                trim_mat, uv_scale=2.0)
        if rich:
            # full-width eave cornice fascia + mid-floor belt course
            scene.mesh.add_quad_auto_uv(ptl(0.0, win_top - 0.38, 0.07), ptl(L, win_top - 0.38, 0.07),
                                        ptl(L, win_top - 0.16, 0.07), ptl(0.0, win_top - 0.16, 0.07),
                                        trim_mat, uv_scale=2.2)
            scene.mesh.add_quad_auto_uv(ptl(0.0, win_top - 0.16, 0.07), ptl(L, win_top - 0.16, 0.07),
                                        ptl(L, win_top - 0.10, 0.14), ptl(0.0, win_top - 0.10, 0.14),
                                        trim_mat, uv_scale=2.2)
            if floors >= 3:
                y_belt = win_bot + fh
                scene.mesh.add_quad_auto_uv(ptl(0.0, y_belt - 0.09, 0.05), ptl(L, y_belt - 0.09, 0.05),
                                            ptl(L, y_belt + 0.09, 0.05), ptl(0.0, y_belt + 0.09, 0.05),
                                            trim_mat, uv_scale=2.2)
    return bh


def add_standard_building(scene, bld, bbox, idx, contained, shop_info=None, balcony_bays=None):
    """Model remaining LoD2/OSM buildings; use kbk.add_lod2_building for clean rects,
    custom N-gon shell for non-rect / hard shrink cases, skip tiny contained dupes."""
    bid = bld["id"]
    area = float(bld.get("area_m2") or 0.0)
    h_total = float(bld.get("height_m") or 10.0)
    if bid in HP_SUB_IDS:
        return
    if bid in contained:
        if area < 120.0 and h_total < 9.0:
            return
    if shop_info is None and bid in GEN_SHOPS:
        shop_info = GEN_SHOPS[bid]
    shop_pt = None
    if shop_info and shop_info[0] not in GENERIC_SHOPS:
        shop_pt = (shop_info[1], shop_info[2])
    elif bid in RICH_BLDS:
        # shop face on street-facing building points toward nearest street point stored as negative hint
        pass
    poly = bld.get("_poly") or choose_poly(bld)[0]
    corners_raw, metrics = kbk.oriented_rect_from_poly(poly)
    use_rect = (len(poly) <= 14 and abs(abs(kbk._poly_area_xz(poly)) - metrics["length"] * metrics["width"]) <
                max(8.0, 0.22 * abs(kbk._poly_area_xz(poly))))
    if use_rect:
        bh = add_compact_rect_building(scene, bld, bbox, idx, shop_info=shop_info, balcony_bays=balcony_bays,
                                       shop_pt=shop_pt)
        if bh is not None:
            return
    # fallback: custom polygon shell matched to real footprint & height
    wall, roof_type, roof_mat, win_style = kbk.pick_kassel_materials(bld, idx)
    maxp = 14 if area > 900 else 9
    cp = clean_simple_poly(scene, poly, bbox, margin=0.55, max_pts=maxp, protect_pad=0.18)
    if len(cp) < 3 or abs(poly_area_xz(cp)) < 6.0:
        return
    # verify polygon edges clear of asphalt; if not, shrink toward centroid
    def clear(p):
        for i in range(len(p)):
            a, c = p[i], p[(i + 1) % len(p)]
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                if scene.fsb.has_asphalt_pad(a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, pad=0.06):
                    return False
        return True

    if not clear(cp):
        cx = sum(p[0] for p in cp) / len(cp)
        cz = sum(p[1] for p in cp) / len(cp)
        okp = False
        for sc in (0.94, 0.88, 0.82, 0.76, 0.70, 0.62):
            cand = [(cx + (p[0] - cx) * sc, cz + (p[1] - cz) * sc) for p in cp]
            if abs(poly_area_xz(cand)) >= 8.0 and clear(cand):
                cp = cand
                okp = True
                break
        if not okp:
            return
    tiny = area < 45.0 or h_total < 4.2
    fr = "WhiteFrameDE" if wall.startswith("plaster") else "plaster_cream_de"
    top_y = add_poly_building(scene, f"b_{idx:03d}", cp, max(3.0, h_total), wall_mat=wall, roof_mat=roof_mat,
                              frame_mat=fr, windows=(not tiny), roof_flags=(not tiny),
                              collision=(not tiny and area >= 35.0), max_floors=4, bay_spacing=4.8)
    # Non-rect shop host: add fascia sign on longest edge facing OSM shop point if clear of asphalt
    if shop_info and top_y and not tiny:
        shop_names, spx, spz = shop_info
        best_e, best_sc = None, -1e9
        for i in range(len(cp)):
            a, b = cp[i], cp[(i + 1) % len(cp)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 5.0:
                continue
            nx, nz = dz / L, -dx / L
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            # facing toward shop point: dot of outward normal with vector to shop point should be negative? outward normal points right side
            score = L - 0.4 * math.hypot(mx - spx, mz - spz)
            if score > best_sc and not scene.fsb.has_asphalt_pad(mx + nx * 0.25, mz + nz * 0.25, pad=0.1):
                best_sc, best_e = score, (mx, mz, nx, nz, min(L * 0.6, 8.5))
        if best_e:
            mx, mz, nx, nz, sw = best_e
            try:
                skey = scene.mat_bank.make_shop_sign_tex(shop_names, bg_rgb=(28, 34, 44), fg_rgb=(246, 244, 236))
                add_fascia_sign(scene, mx + nx * 0.22, top_y - 2.4, mz + nz * 0.22, nx, nz, sw, 0.80, skey)
                # Add multi-colored 3D fabric awning under fascia when projection clear of asphalt
                if all(not (scene.is_asphalt(mx + nx * dd, mz + nz * dd) or scene.fsb.has_asphalt_pad(mx + nx * dd, mz + nz * dd, pad=0.12))
                       for dd in (0.2, 0.55, 1.0)):
                    add_fabric_awning(scene, mx + nx * 0.08, top_y - 2.95, mz + nz * 0.08,
                                      nx, nz, min(sw, 7.5), depth=0.90, drop=0.35, mat=pick_awning_mat(shop_names))
            except Exception as exc:
                print(f"  [warn] poly fascia skipped: {exc}")


# ==============================================================================
# 6. Five sub-block builders
# ==============================================================================

def clear_inside_hull(scene, poly, step=1.5, pad=0.45, inset=0.0):
    """Largest asphalt-free convex sub-polygon fully inside `poly` (handles footprints
    that have live GM_ASPHALT pads/road spurs inside them, e.g. Hauptpost ramps)."""
    def inside(x, z, p):
        c = False
        n = len(p); j = n - 1
        for i in range(n):
            xi, zi = p[i]; xj, zj = p[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                c = not c
            j = i
        return c

    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    nx = max(1, int((x1 - x0) / step)); nz = max(1, int((z1 - z0) / step))
    cells = set()
    for ix in range(nx + 1):
        for iz in range(nz + 1):
            x, z = x0 + ix * step, z0 + iz * step
            if inside(x, z, poly) and not scene.fsb.has_asphalt_pad(x, z, pad=pad):
                cells.add((ix, iz))
    # largest 8-connected component
    seen = set(); best = []
    for c in cells:
        if c in seen:
            continue
        stack = [c]; seen.add(c); comp = []
        while stack:
            q = stack.pop(); comp.append(q)
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    r = (q[0] + dx, q[1] + dz)
                    if r in cells and r not in seen:
                        seen.add(r); stack.append(r)
        if len(comp) > len(best):
            best = comp
    if len(best) < 4:
        return list(poly)
    pts = sorted(set((round(x0 + ix * step, 2), round(z0 + iz * step, 2)) for ix, iz in best))
    # monotone-chain convex hull
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []
    for p_ in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p_) <= 0:
            lo.pop()
        lo.append(p_)
    up = []
    for p_ in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p_) <= 0:
            up.pop()
        up.append(p_)
    hull = lo[:-1] + up[:-1]
    # drop near-collinear vertices
    out = []
    for p_ in hull:
        if len(out) >= 2 and abs((out[-1][0] - out[-2][0]) * (p_[1] - out[-1][1]) -
                                 (out[-1][1] - out[-2][1]) * (p_[0] - out[-1][0])) < 0.8:
            out[-1] = p_
            continue
        out.append(p_)
    if len(out) >= 3:
        if poly_area_xz(out) < 0:
            out.reverse()
        return out
    return list(poly)


def decompose_clear_rects(scene, poly, pad=0.62, step=2.0, min_area=110.0, max_rects=3, edge_pad=0.22):
    """Greedy maximal-rectangle decomposition of the asphalt-free interior of a footprint,
    aligned to the footprint's dominant edge orientation. Returns clear N-gon rects."""
    def inside(x, z, p):
        c = False
        n = len(p); j = n - 1
        for i in range(n):
            xi, zi = p[i]; xj, zj = p[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                c = not c
            j = i
        return c

    def clear(p, pd):
        n = len(p)
        if n < 3 or abs(poly_area_xz(p)) < 10.0:
            return False
        for i in range(n):
            a, c = p[i], p[(i + 1) % n]
            for t in (0.0, 0.15, 0.3, 0.5, 0.7, 0.85, 1.0):
                if scene.fsb.has_asphalt_pad(a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, pad=pd):
                    return False
        xs = [q[0] for q in p]; zs = [q[1] for q in p]
        nx = max(2, int((max(xs) - min(xs)) / 1.6)); nz = max(2, int((max(zs) - min(zs)) / 1.6))
        for ix in range(nx + 1):
            for iz in range(nz + 1):
                x = min(xs) + (max(xs) - min(xs)) * ix / nx
                z = min(zs) + (max(zs) - min(zs)) * iz / nz
                if inside(x, z, p) and scene.fsb.has_asphalt_pad(x, z, pad=pd + 0.15):
                    return False
        return True

    def shrink(p, pd):
        if clear(p, pd):
            return p
        cx = sum(q[0] for q in p) / len(p); cz = sum(q[1] for q in p) / len(p)
        for s_ in [1 - 0.01 * i for i in range(1, 40)]:
            cand = [(cx + (q[0] - cx) * s_, cz + (q[1] - cz) * s_) for q in p]
            if clear(cand, pd):
                return cand
        return None

    best = (0.0, 0.0)
    for i in range(len(poly)):
        a, c = poly[i], poly[(i + 1) % len(poly)]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if L > best[0]:
            best = (L, math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])))
    yaw = best[1]
    while yaw > 45:
        yaw -= 90
    while yaw < -45:
        yaw += 90
    r = math.radians(yaw); c_, s_ = math.cos(r), math.sin(r)
    cx = sum(q[0] for q in poly) / len(poly); cz = sum(q[1] for q in poly) / len(poly)
    cu, cv = cx * c_ + cz * s_, -cx * s_ + cz * c_

    def w2l(x, z):
        return (x * c_ + z * s_ - cu, -x * s_ + z * c_ - cv)

    def l2w(u, v):
        return ((u + cu) * c_ - (v + cv) * s_, (u + cu) * s_ + (v + cv) * c_)

    luv = [w2l(q[0], q[1]) for q in poly]
    u0, u1 = min(p[0] for p in luv), max(p[0] for p in luv)
    v0, v1 = min(p[1] for p in luv), max(p[1] for p in luv)
    nu = int((u1 - u0) / step) + 1; nv = int((v1 - v0) / step) + 1
    grid = [[0] * nu for _ in range(nv)]
    for iv in range(nv):
        for iu in range(nu):
            wx, wz = l2w(u0 + iu * step, v0 + iv * step)
            if inside(wx, wz, poly) and not scene.fsb.has_asphalt_pad(wx, wz, pad=pad):
                grid[iv][iu] = 1
    out = []
    for _ in range(max_rects):
        heights = [0] * nu
        best_r = (0, None)
        for iv in range(nv):
            for iu in range(nu):
                heights[iu] = heights[iu] + 1 if grid[iv][iu] else 0
            stack = []
            for iu in range(nu + 1):
                hcur = heights[iu] if iu < nu else 0
                start = iu
                while stack and stack[-1][1] > hcur:
                    si, sh = stack.pop()
                    area = sh * (iu - si)
                    if area > best_r[0]:
                        best_r = (area, (si, iv - sh + 1, iu - 1, iv))
                    start = si
                stack.append((start, hcur))
        if best_r[1] is None or best_r[0] * step * step < min_area:
            break
        iu0, iv0, iu1, iv1 = best_r[1]
        ua = u0 + (iu0 - 0.02) * step; ub = u0 + (iu1 + 1.02) * step
        va = v0 + (iv0 - 0.02) * step; vb = v0 + (iv1 + 1.02) * step
        wp = [l2w(ua, va), l2w(ub, va), l2w(ub, vb), l2w(ua, vb)]
        wps = shrink(wp, edge_pad)
        if wps is not None:
            if poly_area_xz(wps) < 0:
                wps.reverse()
            out.append(wps)
        for iv in range(iv0, iv1 + 1):
            for iu in range(iu0, iu1 + 1):
                grid[iv][iu] = 0
    return out


def _hero(gt, substr):
    """Return best matching named building: exact cleaned-name match (max area if duplicated),
    else prefix match (max area)."""
    def clean(nm):
        return (nm or "").replace("(1:", "").replace(")", "").strip()
    exact = [b for b in gt["buildings"] if clean(b.get("name")) == substr]
    if exact:
        return max(exact, key=lambda b: float(b.get("area_m2") or 0.0))
    pref = [b for b in gt["buildings"] if clean(b.get("name")).startswith(substr)]
    if pref:
        return max(pref, key=lambda b: float(b.get("area_m2") or 0.0))
    return None


def clip_poly_halfplane(poly, fn, margin=0.0):
    """Sutherland-Hodgman clip of polygon to fn(p) >= margin."""
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        da = fn(a) - margin
        db = fn(b) - margin
        if da >= 0.0:
            out.append((float(a[0]), float(a[1])))
        if (da >= 0.0) != (db >= 0.0):
            t = da / (da - db)
            out.append((float(a[0] + (b[0] - a[0]) * t), float(a[1] + (b[1] - a[1]) * t)))
    return out


def build_shop_host_map(gt):
    """Map host building id -> (display_name, wx, wz) for OSM shops inside building footprints."""
    def inside(x, z, poly):
        c = False
        j = len(poly) - 1
        for i in range(len(poly)):
            xi, zi = poly[i]; xj, zj = poly[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
                c = not c
            j = i
        return c
    out = {}
    osm_shops = (gt.get("osm") or {}).get("shops") or []
    for sh in osm_shops:
        nm = sh.get("name")
        if not nm:
            continue
        wx, wz = float(sh.get("wx") or 0.0), float(sh.get("wz") or 0.0)
        for b in gt["buildings"]:
            if inside(wx, wz, b["polygon_world"]):
                if b["id"] not in out:
                    out[b["id"]] = (nm[:16], wx, wz)
                break
    return out


def balconies_for(blk, bld):
    """Choose balcony stack bays for selected residential blocks (symmetric [0] or [0,1])."""
    hv = float(bld.get("height_m") or 0.0)
    av = float(bld.get("area_m2") or 0.0)
    hkey = sum(ord(ch) for ch in str(bld.get("id") or ""))
    b = str(blk)
    if b in ("2A", "2B"):
        if hv >= 10.0 and 150.0 <= av <= 520.0 and (hkey % 4) == 0:
            return [0, 1] if av >= 320.0 else [0]
    if b in ("1A", "1B"):
        if hv >= 12.0 and 160.0 <= av <= 460.0 and (hkey % 6) == 0:
            return [0]
    if b == "3":
        if hv >= 11.0 and 170.0 <= av <= 450.0 and (hkey % 6) == 0:
            return [0]
    if b in ("4", "5"):
        if ("wohnheim" in ((bld.get("name") or "").lower()) or (hv >= 11.0 and 180.0 <= av <= 520.0 and (hkey % 5) == 0)):
            return [0, 1] if av >= 340.0 else [0]
    return None



def add_hauptpost_monument(scene, gt):
    """Cycle 4 Hauptpost: 3 monumental ribbon-band wings, stepped attic cornices, roof plant,
    SE monumental portal + rooftop HAUPTPOST crown sign, NW/SE ground-floor arcade piers,
    and 3 reflective multi-bay glazed skybridges with illuminated interior floor slabs."""
    b_hp = _hero(gt, "Hauptpost")
    if not b_hp:
        return set()
    hero_ids = {b_hp["id"]}
    hull = b_hp.get("hull_world") or b_hp["_poly"]
    cx, cz = b_hp["cx"], b_hp["cz"]
    yaw_deg = 23.19525
    r = math.radians(yaw_deg); c_, s_ = math.cos(r), math.sin(r)
    r0, r1_ = (6778.6, -7534.9), (6882.1, -7494.8)
    rdx, rdz = r1_[0] - r0[0], r1_[1] - r0[1]
    rL = math.hypot(rdx, rdz)
    cnorm = (rdz / rL, -rdx / rL)
    if (cx - r0[0]) * cnorm[0] + (cz - r0[1]) * cnorm[1] < 0:
        cnorm = (-cnorm[0], -cnorm[1])
    road_dist = lambda p: (p[0] - r0[0]) * cnorm[0] + (p[1] - r0[1]) * cnorm[1]
    hp_clip = clip_poly_halfplane(hull, road_dist, 4.9)
    hp_rects = decompose_clear_rects(scene, hp_clip, pad=0.18, step=2.0, min_area=400.0, max_rects=3, edge_pad=0.16)
    hp_tops = []
    for k, rp in enumerate(hp_rects):
        hh = 36.0 if k == 0 else 34.5
        t_y = add_glazed_hero_building(scene, f"ks025_hauptpost_wing_{k}", rp, height_m=hh,
                                       wall_mat="UniPanelWarmDE", glass_mat="UniGlassDarkDE",
                                       roof_mat="roof_metal_de", sign_mat=None, canopy_front=-1,
                                       bands=5, add_sign=False, add_collision=False)
        hp_tops.append((rp, t_y))
        rcx = sum(p[0] for p in rp) / len(rp)
        rcz = sum(p[1] for p in rp) / len(rp)
        rdx = rp[1][0] - rp[0][0]; rdz = rp[1][1] - rp[0][1]
        rL2 = math.hypot(rdx, rdz) or 1.0
        rux, ruz = rdx / rL2, rdz / rL2
        rvyaw = math.degrees(math.atan2(ruz, rux))
        rvx, rvz = rp[3][0] - rp[0][0], rp[3][1] - rp[0][1]
        rW = math.hypot(rvx, rvz) or 1.0
        # Two stepped attic cornice tiers overhanging the roof edge
        add_oriented_box(scene, rcx, rcz, rvyaw, -rL2 * 0.5 - 0.35, rL2 * 0.5 + 0.35,
                         t_y - 0.55, t_y + 0.22, -(rW * 0.5 + 0.45), (rW * 0.5 + 0.45), "UniPanelWarmDE", 2.6, skip_bottom=True)
        add_oriented_box(scene, rcx, rcz, rvyaw, -rL2 * 0.5 - 0.15, rL2 * 0.5 + 0.15,
                         t_y + 0.22, t_y + 0.62, -(rW * 0.5 + 0.15), (rW * 0.5 + 0.15), "UniPanelLightDE", 2.4, skip_bottom=True)
        deck_hp = t_y - 0.14
        # Roof plant: central glazed monitor, 2 HVAC units, brick chimney pairs
        add_oriented_box(scene, rcx, rcz, rvyaw, -min(9.0, rL2 * 0.22), min(9.0, rL2 * 0.22),
                         deck_hp - 0.05, deck_hp + 2.25, -1.55, 1.55, "SkybridgeGlassDE", 2.2, skip_bottom=True)
        add_oriented_box(scene, rcx, rcz, rvyaw, -min(9.3, rL2 * 0.22 + 0.2), min(9.3, rL2 * 0.22 + 0.2),
                         deck_hp + 2.22, deck_hp + 2.38, -1.78, 1.78, "UniMullionAluDE", 2.0, skip_bottom=True)
        for sgn_u, sgn_v, w_box, d_box in ((-rL2 * 0.28, -2.2, 2.6, 2.0), (rL2 * 0.25, 2.5, 2.6, 2.0)):
            wx_h = rcx + rux * sgn_u - ruz * sgn_v
            wz_h = rcz + ruz * sgn_u + rux * sgn_v
            add_oriented_box(scene, wx_h, wz_h, rvyaw, -w_box * 0.5, w_box * 0.5, deck_hp, deck_hp + 2.05,
                             -d_box * 0.5, d_box * 0.5, "GalvSteelDE", 2.0, skip_bottom=True)
            add_oriented_box(scene, wx_h, wz_h, rvyaw, -w_box * 0.42, w_box * 0.42, deck_hp + 2.05, deck_hp + 2.22,
                             -d_box * 0.42, d_box * 0.42, "DarkMetalFrameDE", 1.8, skip_bottom=True)
        for cu_off, cv_off in ((-6.5, -2.0), (6.5, 2.0)):
            cx_c = rcx + rux * cu_off - ruz * cv_off
            cz_c = rcz + ruz * cu_off + rux * cv_off
            add_oriented_box(scene, cx_c, cz_c, rvyaw, -0.65, 0.65, deck_hp, deck_hp + 4.2, -0.65, 0.65,
                             "UniBrickPaleDE", 2.2, skip_bottom=True)
            add_oriented_box(scene, cx_c, cz_c, rvyaw, -0.82, 0.82, deck_hp + 4.2, deck_hp + 4.50, -0.82, 0.82,
                             "UniPanelLightDE", 2.0, skip_bottom=True)
        # Vertical facade fins along two longest street edges
        _gmin_f, gmax_fin, _, _ = footprint_ground(scene, rp)
        edges = []
        for ei in range(len(rp)):
            ea, eb2 = rp[ei], rp[(ei + 1) % len(rp)]
            eL = math.hypot(eb2[0] - ea[0], eb2[1] - ea[1])
            if eL >= 24.0:
                edges.append((eL, ei))
        edges.sort(reverse=True)
        for _eL, ei in edges[:2]:
            p0w, p1w = rp[ei], rp[(ei + 1) % len(rp)]
            edx, edz = p1w[0] - p0w[0], p1w[1] - p0w[1]
            eL = math.hypot(edx, edz)
            enx, enz = edz / eL, -edx / eL
            if (0.5 * (p0w[0] + p1w[0]) - rcx) * enx + (0.5 * (p0w[1] + p1w[1]) - rcz) * enz < 0:
                enx, enz = -enx, -enz
            # Cycle 4: ground-floor recessed glazed arcade band + stone pier rhythm (clear of asphalt)
            arc_yaw = math.degrees(math.atan2(edz, edx))
            gy_e = gmax_fin
            n_bays = max(3, int(eL / 8.6))
            for bi in range(n_bays + 1):
                bt = bi / float(n_bays)
                bpx = p0w[0] + edx * bt + enx * 0.24
                bpz = p0w[1] + edz * bt + enz * 0.24
                if scene.fsb.has_asphalt_pad(bpx, bpz, pad=0.12):
                    continue
                add_oriented_box(scene, bpx, bpz, arc_yaw, -0.38, 0.38, gy_e - 1.2, gy_e + 7.2, -0.44, 0.44,
                                 "UniPanelWarmDE", 2.2, skip_bottom=True)
            for bi in range(n_bays):
                t0 = (bi + 0.12) / float(n_bays); t1 = (bi + 0.88) / float(n_bays)
                q0x = p0w[0] + edx * t0 + enx * 0.055; q0z = p0w[1] + edz * t0 + enz * 0.055
                q1x = p0w[0] + edx * t1 + enx * 0.055; q1z = p0w[1] + edz * t1 + enz * 0.055
                if scene.fsb.has_asphalt_pad(0.5 * (q0x + q1x) + enx * 0.2, 0.5 * (q0z + q1z) + enz * 0.2, pad=0.08):
                    continue
                add_quad_world(scene, (q0x, gy_e + 0.75, q0z), (q1x, gy_e + 0.75, q1z),
                               (q1x, gy_e + 5.15, q1z), (q0x, gy_e + 5.15, q0z),
                               "SkybridgeGlassDE", uv_scale=2.2, expected_n=(enx, 0, enz))
                for ty_a in (2.25, 3.75):
                    add_quad_world(scene, (q0x, gy_e + ty_a, q0z), (q1x, gy_e + ty_a, q1z),
                                   (q1x, gy_e + ty_a + 0.12, q1z), (q0x, gy_e + ty_a + 0.12, q0z),
                                   "SkybridgeFrameDE", uv_scale=1.8, expected_n=(enx, 0, enz))
            # Vertical warm-stone brise-soleil fins upper floors
            n_fin = max(3, int(eL / 15.0))
            for fi in range(1, n_fin):
                ft = fi / float(n_fin)
                fpx, fpz = p0w[0] + edx * ft + enx * 0.16, p0w[1] + edz * ft + enz * 0.16
                add_oriented_box(scene, fpx, fpz, arc_yaw, -0.14, 0.14,
                                 gmax_fin + 8.2, t_y - 0.8, -0.24, 0.24, "UniPanelLightDE", 2.0, skip_bottom=True)
        # Rooftop HAUPTPOST crown sign on wing 0 SE facade
        if k == 0:
            eL, ei = edges[0] if edges else (0, 0)
            if eL > 20.0:
                p0w, p1w = rp[ei], rp[(ei + 1) % len(rp)]
                edx, edz = p1w[0] - p0w[0], p1w[1] - p0w[1]
                enx, enz = edz / eL, -edx / eL
                if (0.5 * (p0w[0] + p1w[0]) - rcx) * enx + (0.5 * (p0w[1] + p1w[1]) - rcz) * enz < 0:
                    enx, enz = -enx, -enz
                smx = 0.5 * (p0w[0] + p1w[0]) + enx * 0.9
                smz = 0.5 * (p0w[1] + p1w[1]) + enz * 0.9
                for su in (-5.6, -2.8, 0.0, 2.8, 5.6):
                    add_oriented_box(scene, smx - enz * su, smz + enx * su, math.degrees(math.atan2(edz, edx)),
                                     -0.10, 0.10, t_y - 0.4, t_y + 2.65, -0.14, 0.14, "UniMullionAluDE", 1.8, skip_bottom=True)
                add_fascia_sign(scene, smx, t_y + 3.35, smz, enx, enz, 13.4, 1.65, "ShopSign_ks025_hauptpostde", depth=0.30)
    # 3 reflective multi-bay glazed skybridges across the highway corridor (soffit 160.35, clear > 6 m)
    for bu0, bu1, bv in [(-52.0, -33.0, 5.2), (-33.0, -14.0, 5.2), (-14.0, 4.0, 5.2)]:
        bx0w, bz0w = cx + bu0 * c_ - bv * s_, cz + bu0 * s_ + bv * c_
        bx1w, bz1w = cx + bu1 * c_ - bv * s_, cz + bu1 * s_ + bv * c_
        bar_yaw = math.degrees(math.atan2(bz1w - bz0w, bx1w - bx0w))
        bar_half_len = 0.5 * math.hypot(bx1w - bx0w, bz1w - bz0w) + 0.6
        bmx, bmz = 0.5 * (bx0w + bx1w), 0.5 * (bz0w + bz1w)
        # reflective glazed body
        add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len, bar_half_len, 160.35, 169.10, -4.50, 4.50,
                         "SkybridgeGlassDE", 2.2, skip_bottom=False)
        # concrete spandrel edge beams & roof coping (bridge material family -> elevated exemption)
        add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len, bar_half_len, 160.20, 161.15, -4.64, 4.64,
                         "SkybridgeWarmDE", 2.4, skip_bottom=False)
        add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len, bar_half_len, 166.05, 166.95, -4.64, 4.64,
                         "SkybridgeWarmDE", 2.4, skip_bottom=False)
        add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len, bar_half_len, 169.10, 169.62, -4.78, 4.78,
                         "SkybridgeLitDE", 2.4, skip_bottom=True)
        add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len - 0.1, bar_half_len + 0.1, 169.62, 169.76, -4.92, 4.92,
                         "SkybridgeFrameDE", 2.0, skip_bottom=True)
        # illuminated interior floor slabs & warm ceiling strips visible through reflective glass
        for fy in (163.25, 165.95, 168.35):
            add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len + 0.2, bar_half_len - 0.2, fy, fy + 0.24,
                             -4.30, 4.30, "SkybridgeLitDE", 2.0, skip_bottom=True)
            add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len + 0.4, bar_half_len - 0.4, fy + 2.42, fy + 2.54,
                             -4.05, 4.05, "SkybridgeWarmDE", 1.8, skip_bottom=True)
        # end structural piers (articulated concrete)
        for k_b in range(3):
            tk = k_b / 2.0
            mx_b = bx0w + (bx1w - bx0w) * tk
            mz_b = bz0w + (bz1w - bz0w) * tk
            add_oriented_box(scene, mx_b, mz_b, bar_yaw, -0.32, 0.32, 160.22, 169.22, -4.82, 4.82,
                             "SkybridgeWarmDE", 2.2, skip_bottom=False)
        # fine aluminium mullion grid: 7 vertical bays + 4 transoms on both glazed faces
        n_mul = max(7, int(round(2.0 * bar_half_len / 2.5)))
        for fi, vface in ((1, 4.57), (-1, -4.57)):
            for mi in range(n_mul + 1):
                t_m = mi / float(n_mul)
                mpx = bx0w + (bx1w - bx0w) * t_m
                mpz = bz0w + (bz1w - bz0w) * t_m
                vx_, vz_ = -s_, c_
                add_oriented_box(scene, mpx + vx_ * vface, mpz + vz_ * vface, bar_yaw,
                                 -0.065, 0.065, 161.15, 169.10, -0.055, 0.055, "SkybridgeFrameDE", 1.8, skip_bottom=True)
            for ty_b in (162.45, 164.35, 166.95, 168.25):
                add_oriented_box(scene, bmx + (-s_) * vface, bmz + c_ * vface, bar_yaw,
                                 -bar_half_len + 0.15, bar_half_len - 0.15, ty_b - 0.075, ty_b + 0.075,
                                 -0.055, 0.055, "SkybridgeFrameDE", 1.8, skip_bottom=True)
        # Cycle 5: visible warm-lit window bands on both glazed faces (bright at distance)
        for vface in (4.60, -4.60):
            for yb0, yb1 in ((162.80, 163.28), (165.60, 166.08)):
                add_oriented_box(scene, bmx + (-s_) * vface, bmz + c_ * vface, bar_yaw,
                                 -bar_half_len + 0.25, bar_half_len - 0.25, yb0, yb1,
                                 -0.055, 0.055, "SkybridgeLitDE", 2.0, skip_bottom=True)
        # slim under-bridge steel tie chords
        for su in (-0.35, 0.35):
            add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len + 0.4, bar_half_len - 0.4, 160.16, 160.34,
                             su - 0.05, su + 0.05, "SkybridgeFrameDE", 1.8, skip_bottom=True)
    # Monumental recessed entrance portal on wing 0 SE facade
    p_mid_x, p_mid_z = 6907.4, -7571.3
    p_nx, p_nz = 0.363, -0.932
    p_tx, p_tz = 0.932, 0.363
    gy_p0 = float(scene.ground_y(p_mid_x, p_mid_z))
    p_yaw = math.degrees(math.atan2(p_tz, p_tx))
    for su in (-4.6, 4.6):
        add_oriented_box(scene, p_mid_x + p_tx * su + p_nx * 0.55, p_mid_z + p_tz * su + p_nz * 0.55, p_yaw,
                         -0.85, 0.85, gy_p0 - 1.4, gy_p0 + 11.4, -1.15, 1.15, "UniPanelWarmDE", 2.4, skip_bottom=True)
    add_oriented_box(scene, p_mid_x + p_nx * 0.60, p_mid_z + p_nz * 0.60, p_yaw,
                     -5.45, 5.45, gy_p0 + 11.4, gy_p0 + 13.2, -1.30, 1.30, "UniPanelWarmDE", 2.4, skip_bottom=True)
    add_oriented_box(scene, p_mid_x + p_nx * 0.45, p_mid_z + p_nz * 0.45, p_yaw,
                     -5.9, 5.9, gy_p0 + 13.2, gy_p0 + 13.9, -1.50, 1.50, "UniPanelLightDE", 2.2, skip_bottom=True)
    add_oriented_box(scene, p_mid_x + p_nx * 0.04, p_mid_z + p_nz * 0.04, p_yaw,
                     -3.75, 3.75, gy_p0 - 0.4, gy_p0 + 11.3, -0.35, 0.35, "SkybridgeGlassDE", 2.0)
    for su in (-2.5, -1.25, 0.0, 1.25, 2.5):
        add_oriented_box(scene, p_mid_x + p_tx * su + p_nx * 0.22, p_mid_z + p_tz * su + p_nz * 0.22, p_yaw,
                         -0.09, 0.09, gy_p0 + 0.1, gy_p0 + 11.2, -0.18, 0.18, "SkybridgeFrameDE", 1.8)
    for ty_p in (3.2, 6.4, 9.4):
        add_oriented_box(scene, p_mid_x + p_nx * 0.22, p_mid_z + p_nz * 0.22, p_yaw,
                         -3.75, 3.75, gy_p0 + ty_p, gy_p0 + ty_p + 0.22, -0.20, 0.20, "SkybridgeFrameDE", 1.8)
    add_oriented_box(scene, p_mid_x + p_nx * 1.6, p_mid_z + p_nz * 1.6, p_yaw,
                     -4.2, 4.2, gy_p0 + 4.15, gy_p0 + 4.45, -1.55, 1.55, "PitchDarkDE", 2.2, skip_bottom=True)
    add_oriented_box(scene, p_mid_x + p_nx * 1.6, p_mid_z + p_nz * 1.6, p_yaw,
                     -4.25, 4.25, gy_p0 + 4.45, gy_p0 + 4.56, -1.60, 1.60, "UniPanelLightDE", 2.0, skip_bottom=True)
    for su in (-1.15, 1.15):
        add_oriented_box(scene, p_mid_x + p_tx * su + p_nx * 0.12, p_mid_z + p_tz * su + p_nz * 0.12, p_yaw,
                         -0.85, 0.85, gy_p0 + 0.05, gy_p0 + 3.25, -0.06, 0.14, "PitchDarkDE", 2.0)
    add_fascia_sign(scene, p_mid_x + p_nx * 1.55, gy_p0 + 12.2, p_mid_z + p_nz * 1.55,
                    p_nx, p_nz, 9.4, 1.15, "ShopSign_ks025_hauptpostde")
    gy_hp = float(scene.ground_y(6865.5, -7551.6))
    add_fascia_sign(scene, 6865.5 - 0.39 * 0.35, gy_hp + 9.2, -7551.6 + 0.92 * 0.35,
                    -0.39, 0.92, 9.0, 1.05, "ShopSign_ks025_hauptpostde")
    gy_sw = float(scene.ground_y(6807.9, -7596.8))
    add_fascia_sign(scene, 6807.9 - 0.95 * 0.35, gy_sw + 8.2, -7596.8 - 0.31 * 0.35,
                    -0.95, -0.31, 6.4, 0.90, "ShopSign_ks025_hauptpostde")
    for px, pz in [(6845.0, -7547.0), (6865.0, -7540.0)]:
        if not scene.fsb.has_asphalt_pad(px, pz, pad=0.35):
            gy = float(scene.ground_y(px, pz))
            add_cyl_world(scene, px, pz, gy - 0.45, gy + 8.8, 0.34, "concrete_conc", segs=10)
    return hero_ids


def add_feuerwache_monument(scene, gt):
    b_fw = _hero(gt, "Feuerwache")
    if not b_fw:
        return set()
    fwp_raw = [(float(q[0]), float(q[1])) for q in b_fw["polygon_world"]]
    fwp = clip_poly_halfplane(fwp_raw, lambda p: (6752.0 - p[0]) * 0.95 + (-7682.0 - p[1]) * 0.31, 3.0)
    if len(fwp) >= 4:
        add_poly_building(scene, "ks025_feuerwache_main", fwp, height_m=13.9,
                          wall_mat="brick_red_de", roof_mat="roof_slate_de", frame_mat="WhiteFrameDE",
                          floor_h=3.5, bay_spacing=4.0, max_floors=4, win_w=1.8, win_h=2.1)
        tx, tz = 6726.0, -7705.0
        if not scene.fsb.has_asphalt_pad(tx, tz, pad=2.6):
            tw_top = add_poly_building(scene, "ks025_feuerwache_turm", rect_poly(tx, tz, 5.2, 5.2, 18.0),
                                       height_m=23.2, wall_mat="plaster_cream_de", roof_mat="roof_slate_de",
                                       frame_mat="WhiteFrameDE", max_floors=6, bay_spacing=5.0, roof_flags=False)
            if tw_top:
                add_pitched_roof_poly(scene, rect_poly(tx, tz, 5.0, 5.0, 18.0), tw_top - 0.52, 3.0, "roof_slate_de", 1.0)
        gy_fw = float(scene.ground_y(6750.5, -7691.7))
        add_fascia_sign(scene, 6750.5 - 0.40 * 0.32, gy_fw + 5.4, -7691.7 + 0.92 * 0.32,
                        -0.40, 0.92, 6.2, 0.88, "ShopSign_ks025_feuerwehrde")
    return {b_fw["id"]}


def add_synagoge_monument(scene, gt, bbox):
    b_syn = _hero(gt, "Synagoge")
    if not b_syn:
        return set()
    syn_poly = clean_simple_poly(scene, b_syn["_poly"], bbox, margin=0.55, max_pts=10, protect_pad=0.15)
    # keep strictly inside 1B mask (x <= 7049.45)
    syn_poly = clip_poly_halfplane(syn_poly, lambda p: 7049.45 - p[0], 0.0)
    if len(syn_poly) >= 3:
        add_poly_building(scene, "ks025_synagoge", syn_poly, height_m=15.0,
                          wall_mat="UniBrickPaleDE", roof_mat="roof_slate_de", frame_mat="WhiteFrameDE",
                          floor_h=3.6, bay_spacing=2.8, max_floors=4, win_w=1.2, win_h=2.4)
    return {b_syn["id"]}


def build_block_1a(gt, contained, bbox):
    sid = "ks025_nw_hauptpost"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["1A"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(6840.0, -7570.0), radius=300.0)
    register_custom_materials(scene, signs={
        "ShopSign_ks025_hauptpostde", "ShopSign_ks025_feuerwehrde",
        "ShopSign_ks025_ayaso", "ShopSign_ks025_akgul",
    })
    rng = random.Random(2511)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)
    hero_ids |= add_hauptpost_monument(scene, gt)
    hero_ids |= add_feuerwache_monument(scene, gt)

    # Continuous terrain-following kerbed sidewalk ribbons first (all other props dodge them)
    n_walks = add_walk_ribbons(scene, "1A", extra_runs=[[(6944.15, -7668.85), (6944.95, -7670.35)]])

    add_campus_plaza_paving(scene, 6875.0, 6944.0, -7712.0, -7646.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 6786.0, 6846.0, -7608.0, -7564.0, grid_step=8.0)
    add_campus_plaza_paving(scene, 6850.0, 6942.0, -7610.0, -7560.0, grid_step=9.0)

    # Stepped granite terrace walls + stairs (validated clear of asphalt, walks, buildings)
    add_stepped_terrace_wall(scene, [(6906.0, -7614.0), (6921.0, -7607.0), (6935.0, -7600.0)], height=0.75,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6920.0, -7607.0, 24.0)])
    add_stepped_terrace_wall(scene, [(6883.0, -7655.0), (6921.0, -7645.0)], height=0.70,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6902.0, -7650.0, 15.0)])
    # Cycle 5: planted promenade strip + extended terrace wall
    add_planted_strip(scene, [(6850.0, -7660.0), (6866.0, -7660.0)], width=2.2, hedge_h=0.70, seed=381)
    add_stepped_terrace_wall(scene, [(6859.2, -7764.0), (6877.2, -7764.0)], height=0.74,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6868.2, -7764.0, 0.0)])

    # Restored Block 1 compact hedges
    for h_pts, sd, hh in [
        ([(6894.0, -7650.0), (6912.0, -7645.0)], 311, 1.10),
        ([(6864.0, -7708.0), (6840.8, -7701.8)], 312, 1.05),
        ([(6738.0, -7598.0), (6738.0, -7574.0)], 313, 1.10),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.74, seed=sd)

    # Streetscape furniture, bollards, bike racks, lamps, trees
    for bx, bz in [(6900.0, -7612.0), (6912.0, -7608.0), (6898.0, -7638.0), (6904.0, -7600.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post" if (int(bx + bz) % 2 == 0) else "urban_bollard")
    add_bike_rack(scene, 6878.0, -7692.0, yaw_deg=90.0, hoops=4)
    add_bike_rack(scene, 6910.0, -7590.0, yaw_deg=0.0, hoops=4)
    for i in range(4):
        add_bench_safe(scene, rng.uniform(6872.0, 6936.0), rng.uniform(-7704.0, -7604.0), yaw_deg=rng.uniform(0, 360))
    for i in range(4):
        add_planter_safe(scene, rng.uniform(6794.0, 6934.0), rng.uniform(-7708.0, -7580.0), seed=510 + i)
    for lx, lz in [(6882.0, -7672.0), (6925.0, -7660.0), (6788.0, -7560.0), (6860.0, -7528.0)]:
        add_lamp_safe(scene, lx, lz, height=8.2)
    for i in range(30):
        tx = rng.uniform(6712.0, 6938.0)
        tz = rng.uniform(-7772.0, -7492.0)
        add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.84, 1.08),
                      yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "1A" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for("1A", b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} walks={n_walks} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 6700.25, "maxX": 6945.0, "minZ": -7780.0, "maxZ": -7480.25}]
    return {"scene": scene, "id": sid, "name": "KS-025 NW Hauptpost, Feuerwache & Wolfhager Strasse", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_1b(gt, contained, bbox):
    sid = "ks025_nw_tram_hub"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["1B"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(6988.0, -7593.0), radius=230.0)
    register_custom_materials(scene, signs={
        "ShopSign_ks025_hoplade", "ShopSign_ks025_unikasselde",
        "ShopSign_ks025_kvgtotde", "ShopSign_ks025_hstopde", "ShopSign_ks025_kopier",
        "ShopSign_ks025_dfi", "ShopSign_ks025_dfi2", "ShopSign_ks025_ticket",
    })
    rng = random.Random(2512)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)

    n_walks = add_walk_ribbons(scene, "1B", extra_runs=[[(6945.05, -7670.45), (6962.0, -7667.5)]])
    # Hollaendischer Platz tram hub (platforms, deck-mounted DFI boards/ticket machines, trims)
    add_tram_hub_hollaendischer_platz(scene)

    # Hero: Synagoge (trimmed to 1B mask)
    hero_ids |= add_synagoge_monument(scene, gt, bbox)

    # Hero: Uni-comp.eu (moved from central block to its true 1B location)
    b_uc = _hero(gt, "Uni-comp.eu")
    if b_uc:
        hero_ids.add(b_uc["id"])
        uc_p = clean_simple_poly(scene, b_uc["_poly"], bbox, margin=0.55, max_pts=10, protect_pad=0.15)
        if len(uc_p) >= 3:
            add_poly_building(scene, "ks025_unicomp", uc_p, height_m=4.6,
                              wall_mat="UniPanelLightDE", roof_mat="roof_metal_de",
                              frame_mat="WhiteFrameDE", floor_h=3.3, bay_spacing=4.0, max_floors=1)
            gy_u = float(scene.ground_y(6960.0, -7613.0))
            add_fascia_sign(scene, 6964.9, gy_u + 3.6, -7613.0, 1.0, 0.0, 4.4, 0.62, "ShopSign_ks025_kopier")

    add_campus_plaza_paving(scene, 6946.0, 7048.0, -7604.0, -7524.0, grid_step=9.0)
    add_stepped_terrace_wall(scene, [(7010.0, -7548.0), (7040.0, -7556.0)], height=0.72,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7025.0, -7552.0, 15.0)])
    # Cycle 5: off-street parking bay + terraced retaining wall extensions
    add_offstreet_bay(scene, 7029.0, 7040.0, -7758.1, -7753.3)
    add_stepped_terrace_wall(scene, [(7014.0, -7769.0), (7032.0, -7769.0)], height=0.72,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7023.0, -7769.0, 0.0)])
    add_stepped_terrace_wall(scene, [(6998.0, -7764.0), (7016.0, -7764.0)], height=0.72,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7007.0, -7764.0, 0.0)])
    for h_pts, sd, hh in [
        ([(7000.0, -7530.0), (7024.0, -7530.0)], 321, 1.08),
        ([(6948.0, -7680.0), (6974.0, -7680.0)], 322, 1.05),
        ([(6996.0, -7487.0), (7020.0, -7487.0)], 323, 1.05),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.72, seed=sd)
    for bx, bz in [(6958.0, -7608.0), (6998.0, -7618.0), (7004.0, -7558.0), (6948.0, -7560.0),
                   (7020.0, -7590.0), (6990.0, -7720.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post")
    add_bike_rack(scene, 6958.0, -7620.0, yaw_deg=90.0, hoops=4)
    add_bike_rack(scene, 7000.0, -7570.0, yaw_deg=20.0, hoops=4)
    for i in range(3):
        add_bench_safe(scene, rng.uniform(6952.0, 7038.0), rng.uniform(-7760.0, -7560.0), yaw_deg=rng.uniform(0, 360))
    for i in range(4):
        add_planter_safe(scene, rng.uniform(6952.0, 7038.0), rng.uniform(-7754.0, -7550.0), seed=520 + i)
    for lx, lz in [(6958.0, -7640.0), (7004.0, -7580.0), (7008.0, -7664.0), (7012.0, -7528.0)]:
        add_lamp_safe(scene, lx, lz, height=8.2)
    for i in range(28):
        tx = rng.uniform(6954.0, 7040.0)
        tz = rng.uniform(-7770.0, -7492.0)
        add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.84, 1.08),
                      yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "1B" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for("1B", b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} walks={n_walks} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 6945.0, "maxX": 7049.75, "minZ": -7780.0, "maxZ": -7480.25}]
    return {"scene": scene, "id": sid, "name": "KS-025 NW Tram Hub Hollaendischer Platz, Synagoge & Uni-comp", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_2a(gt, contained, bbox):
    sid = "ks025_sw_west_retail"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["2A"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(6845.0, -7950.0), radius=230.0)
    register_custom_materials(scene, signs={"ShopSign_ks025_rewede"})
    rng = random.Random(2521)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)

    # Hero: Rewe supermarket
    b_rewe = _hero(gt, "Rewe")
    if b_rewe:
        hero_ids.add(b_rewe["id"])
        rp = clean_simple_poly(scene, b_rewe["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
        if len(rp) >= 3:
            add_glazed_hero_building(scene, "ks025_rewe_store", rp, height_m=10.4,
                                     wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_rewede", canopy_front=0, bands=2)

    n_walks = add_walk_ribbons(scene, "2A", extra_runs=[[(6898.9, -7847.2), (6899.95, -7847.1)], [(6898.9, -7837.2), (6899.95, -7837.1)], [(6898.9, -8012.5), (6899.95, -8014.3)]])
    add_campus_plaza_paving(scene, 6770.0, 6845.0, -7935.0, -7875.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 6740.0, 6800.0, -8045.0, -8000.0, grid_step=7.0)
    add_campus_plaza_paving(scene, 6852.0, 6898.0, -7926.0, -7868.0, grid_step=8.0)
    # Cycle 5: planted strip + 2 off-street bays + terrace wall extensions
    add_planted_strip(scene, [(6804.0, -7842.0), (6832.0, -7842.0)], width=2.2, hedge_h=0.72, seed=382)
    add_offstreet_bay(scene, 6708.2, 6719.2, -8050.3, -8044.7)
    add_offstreet_bay(scene, 6716.2, 6727.2, -7795.3, -7789.7)
    add_stepped_terrace_wall(scene, [(6836.0, -7880.0), (6856.0, -7880.0)], height=0.74,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6846.0, -7880.0, 0.0)])
    add_stepped_terrace_wall(scene, [(6725.2, -8038.8), (6743.2, -8038.8)], height=0.72,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6734.2, -8038.8, 0.0)])

    for h_pts, sd, hh in [
        ([(6806.0, -7900.0), (6823.0, -7883.0)], 331, 1.08),
        ([(6822.0, -7995.0), (6840.0, -7995.0)], 332, 1.05),
        ([(6848.0, -7979.0), (6853.5, -7969.5)], 333, 1.02),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.72, seed=sd)
    add_bike_rack(scene, 6846.0, -7906.0, yaw_deg=0.0, hoops=5)
    add_bike_rack(scene, 6882.0, -7978.0, yaw_deg=90.0, hoops=5)
    for bx, bz in [(6788.0, -7880.0), (6832.0, -7892.0), (6862.0, -7904.0), (6890.0, -7950.0),
                   (6806.0, -8008.0), (6820.0, -7964.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post")
    for i in range(4):
        add_bench_safe(scene, rng.uniform(6752.0, 6888.0), rng.uniform(-8044.0, -7870.0), yaw_deg=rng.uniform(0, 360))
    for i in range(4):
        add_planter_safe(scene, rng.uniform(6756.0, 6888.0), rng.uniform(-8040.0, -7866.0), seed=530 + i)
    for lx, lz in [(6784.0, -7916.0), (6842.0, -7952.0), (6812.0, -8002.0), (6880.0, -7904.0)]:
        add_lamp_safe(scene, lx, lz, height=8.0)
    for i in range(32):
        tx = rng.uniform(6712.0, 6892.0)
        tz = rng.uniform(-8052.0, -7788.0)
        add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.82, 1.08),
                      yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "2A" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for("2A", b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} walks={n_walks} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 6700.25, "maxX": 6900.0, "minZ": -8059.75, "maxZ": -7780.0}]
    return {"scene": scene, "id": sid, "name": "KS-025 SW West Retail (Rewe, Elvan Market & Heinrichstrasse)", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_2b(gt, contained, bbox):
    sid = "ks025_sw_hollstrasse"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["2B"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(6970.0, -7920.0), radius=250.0)
    register_custom_materials(scene, signs={"ShopSign_ks025_novostarde"})
    rng = random.Random(2522)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)

    # Hero: novostar hotel
    b_novo = _hero(gt, "novostar")
    if b_novo:
        hero_ids.add(b_novo["id"])
        np_ = clean_simple_poly(scene, b_novo["_poly"], bbox, margin=0.55, max_pts=8, protect_pad=0.15)
        if len(np_) >= 3:
            add_glazed_hero_building(scene, "ks025_novostar_hotel", np_, height_m=16.3,
                                     wall_mat="UniPanelWarmDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_novostarde", canopy_front=0, bands=4)
    # Hero: Incon-Gebaeude
    b_inc = _hero(gt, "Incon")
    if b_inc:
        hero_ids.add(b_inc["id"])
        ip = clean_simple_poly(scene, b_inc["_poly"], bbox, margin=0.55, max_pts=10, protect_pad=0.15)
        if len(ip) >= 3:
            add_glazed_hero_building(scene, "ks025_incon", ip, height_m=10.6,
                                     wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat=None, canopy_front=-1, bands=2, add_sign=False)

    n_walks = add_walk_ribbons(scene, "2B", extra_runs=[[(6900.0, -7847.1), (6916.0, -7848.2), (6934.57, -7849.82)], [(6900.0, -7837.1), (6908.0, -7837.6)], [(6900.0, -8014.35), (6900.95, -8015.55)]])
    add_campus_plaza_paving(scene, 6912.0, 7038.0, -7960.0, -7875.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 6920.0, 7038.0, -8040.0, -7970.0, grid_step=8.0)

    add_stepped_terrace_wall(scene, [(6962.0, -7964.0), (6962.0, -7986.0), (6962.0, -8004.0)], height=0.82,
                             thickness=0.52, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.18,
                             add_stairs_at=[(6962.0, -7986.0, 90.0), (6962.0, -7996.0, 90.0)])
    add_stepped_terrace_wall(scene, [(7042.0, -7932.0), (7042.0, -7970.0)], height=0.85,
                             thickness=0.52, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.18,
                             add_stairs_at=[(7042.0, -7952.0, 90.0)])
    # Cycle 5: planted strip + off-street bay + terrace walls at SW corner
    add_planted_strip(scene, [(6988.0, -7894.0), (7016.0, -7894.0)], width=2.2, hedge_h=0.72, seed=383)
    add_offstreet_bay(scene, 7015.0, 7026.0, -8054.8, -8050.1)
    add_stepped_terrace_wall(scene, [(6984.0, -8012.0), (7008.0, -8012.0)], height=0.76,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6996.0, -8012.0, 0.0)])
    add_stepped_terrace_wall(scene, [(6952.0, -8030.0), (6974.0, -8030.0)], height=0.78,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(6963.0, -8030.0, 0.0)])
    for h_pts, sd, hh in [
        ([(6912.0, -7802.0), (6930.0, -7796.0)], 341, 1.05),
        ([(6970.0, -7994.0), (6996.0, -7990.0)], 342, 1.08),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.72, seed=sd)
    add_bike_rack(scene, 6958.0, -7898.0, yaw_deg=4.0, hoops=5)
    add_bike_rack(scene, 7004.0, -7942.0, yaw_deg=90.0, hoops=5)
    for bx, bz in [(6920.0, -7812.0), (6960.0, -7830.0), (6990.0, -7870.0), (6952.0, -7950.0),
                   (7010.0, -7982.0), (6922.0, -7988.0), (6996.0, -8030.0), (6944.0, -7800.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post" if (int(bx + bz) % 2 == 0) else "urban_bollard")
    for i in range(4):
        add_bench_safe(scene, rng.uniform(6912.0, 7038.0), rng.uniform(-8046.0, -7790.0), yaw_deg=rng.uniform(0, 360))
    for i in range(5):
        add_planter_safe(scene, rng.uniform(6912.0, 7038.0), rng.uniform(-8044.0, -7792.0), seed=540 + i)
    for lx, lz in [(6936.0, -7902.0), (6996.0, -7952.0), (7022.0, -8022.0), (6960.0, -7838.0)]:
        add_lamp_safe(scene, lx, lz, height=8.0)
    for i in range(34):
        tx = rng.uniform(6908.0, 7040.0)
        tz = rng.uniform(-8052.0, -7788.0)
        add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.82, 1.08),
                      yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "2B" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for("2B", b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} walks={n_walks} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 6900.0, "maxX": 7049.75, "minZ": -8059.75, "maxZ": -7780.0}]
    return {"scene": scene, "id": sid, "name": "KS-025 SW Hollaendische Strasse Quarter (novostar & Incon)", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_1(gt, contained, bbox):
    sid = "ks025_nw_tram_hauptpost"
    scene = MapScene(sid, tiles=TILES, anchor_xz=(6865.0, -7755.0), radius=340.0)
    register_custom_materials(scene, signs={
        "ShopSign_ks025_hoplade", "ShopSign_ks025_unikasselde",
        "ShopSign_ks025_kvgtotde", "ShopSign_ks025_hstopde",
        "ShopSign_ks025_hauptpostde", "ShopSign_ks025_feuerwehrde",
        "ShopSign_ks025_ayaso", "ShopSign_ks025_akgul", "ShopSign_ks025_kopier",
    })
    rng = random.Random(2501)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)

    # Hollaendischer Platz tram hub (full islands, KVG totems, 2-bay shelters, catenary portal)
    add_tram_hub_hollaendischer_platz(scene)

    # Hero: Hauptpost - unified monumental 36 m institutional block (Cycle 2):
    # road-clipped real hull -> North & South monumental ribbon-band wings + glazed central
    # bridge link spanning the live service passage (clearance > 5.2 m), unified cornice/mast.
    b_hp = _hero(gt, "Hauptpost")
    if b_hp:
        hero_ids.add(b_hp["id"])
        hull = b_hp.get("hull_world") or b_hp["_poly"]
        cx, cz = b_hp["cx"], b_hp["cz"]
        yaw_deg = 23.19525
        r = math.radians(yaw_deg); c_, s_ = math.cos(r), math.sin(r)
        w2l = lambda p: ((p[0] - cx) * c_ + (p[1] - cz) * s_, -(p[0] - cx) * s_ + (p[1] - cz) * c_)
        r0, r1_ = (6778.6, -7534.9), (6882.1, -7494.8)
        rdx, rdz = r1_[0] - r0[0], r1_[1] - r0[1]
        rL = math.hypot(rdx, rdz)
        cnorm = (rdz / rL, -rdx / rL)
        if (cx - r0[0]) * cnorm[0] + (cz - r0[1]) * cnorm[1] < 0:
            cnorm = (-cnorm[0], -cnorm[1])
        road_dist = lambda p: (p[0] - r0[0]) * cnorm[0] + (p[1] - r0[1]) * cnorm[1]
        hp_clip = clip_poly_halfplane(hull, road_dist, 4.9)
        # 3 massive body wings aligned to the real footprint, leaving the live road corridor open:
        hp_rects = decompose_clear_rects(scene, hp_clip, pad=0.18, step=2.0, min_area=400.0, max_rects=3, edge_pad=0.16)
        hp_tops = []
        for k, rp in enumerate(hp_rects):
            hh = 36.0 if k == 0 else 34.5
            t_y = add_glazed_hero_building(scene, f"ks025_hauptpost_wing_{k}", rp, height_m=hh,
                                           wall_mat="UniPanelWarmDE", glass_mat="UniGlassDarkDE",
                                           roof_mat="roof_metal_de", sign_mat=None, canopy_front=-1,
                                           bands=5, add_sign=False, add_collision=False)
            hp_tops.append((rp, t_y))
            # Stepped attic cornice + rooftop plant/chimneys + parapet coping (Cycle 3)
            rcx = sum(p[0] for p in rp) / len(rp)
            rcz = sum(p[1] for p in rp) / len(rp)
            rdx = rp[1][0] - rp[0][0]; rdz = rp[1][1] - rp[0][1]
            rL2 = math.hypot(rdx, rdz) or 1.0
            rux, ruz = rdx / rL2, rdz / rL2
            rvx, rvz = rp[3][0] - rp[0][0], rp[3][1] - rp[0][1]
            rW = math.hypot(rvx, rvz) or 1.0
            rvyaw = math.degrees(math.atan2(ruz, rux))
            # Two stepped attic cornice tiers overhanging the roof edge
            add_oriented_box(scene, rcx, rcz, rvyaw, -rL2 * 0.5 - 0.35, rL2 * 0.5 + 0.35,
                             t_y - 0.55, t_y + 0.22, -(rW * 0.5 + 0.45), (rW * 0.5 + 0.45), "UniPanelWarmDE", 2.6, skip_bottom=True)
            add_oriented_box(scene, rcx, rcz, rvyaw, -rL2 * 0.5 - 0.15, rL2 * 0.5 + 0.15,
                             t_y + 0.22, t_y + 0.62, -(rW * 0.5 + 0.15), (rW * 0.5 + 0.15), "UniPanelLightDE", 2.4, skip_bottom=True)
            # Roof plant: long central skylight monitor, 2 HVAC blocks, brick/steel chimneys
            deck_hp = t_y - 0.14
            add_oriented_box(scene, rcx, rcz, rvyaw, -min(9.0, rL2 * 0.22), min(9.0, rL2 * 0.22),
                             deck_hp - 0.05, deck_hp + 1.45, -1.5, 1.5, "UniGlassDarkDE", 2.2, skip_bottom=True)
            add_oriented_box(scene, rcx, rcz, rvyaw, -min(9.3, rL2 * 0.22 + 0.2), min(9.3, rL2 * 0.22 + 0.2),
                             deck_hp + 1.42, deck_hp + 1.56, -1.72, 1.72, "UniMullionAluDE", 2.0, skip_bottom=True)
            for sgn_u, sgn_v, w_box, d_box in ((-rL2 * 0.28, -2.2, 2.6, 2.0), (rL2 * 0.25, 2.5, 2.6, 2.0)):
                wx_h = rcx + rux * sgn_u - ruz * sgn_v
                wz_h = rcz + ruz * sgn_u + rux * sgn_v
                add_oriented_box(scene, wx_h, wz_h, rvyaw, -w_box * 0.5, w_box * 0.5, deck_hp, deck_hp + 1.55,
                                 -d_box * 0.5, d_box * 0.5, "GalvSteelDE", 2.0, skip_bottom=True)
                add_oriented_box(scene, wx_h, wz_h, rvyaw, -w_box * 0.42, w_box * 0.42, deck_hp + 1.55, deck_hp + 1.70,
                                 -d_box * 0.42, d_box * 0.42, "DarkMetalFrameDE", 1.8, skip_bottom=True)
            # Brick chimney pairs near roof core
            for cu_off, cv_off in ((-6.5, -2.0), (6.5, 2.0)):
                cx_c = rcx + rux * cu_off - ruz * cv_off
                cz_c = rcz + ruz * cu_off + rux * cv_off
                add_oriented_box(scene, cx_c, cz_c, rvyaw, -0.65, 0.65, deck_hp, deck_hp + 3.1, -0.65, 0.65,
                                 "UniBrickPaleDE", 2.2, skip_bottom=True)
                add_oriented_box(scene, cx_c, cz_c, rvyaw, -0.82, 0.82, deck_hp + 3.1, deck_hp + 3.34, -0.82, 0.82,
                                 "UniPanelLightDE", 2.0, skip_bottom=True)
            # Vertical facade fins (brise-soleil / pilaster rhythm) along the NW street face (rp pt0->pt1)
            _gmin_f, gmax_fin, _, _ = footprint_ground(scene, rp)
            p0w, p1w = rp[0], rp[1]
            edx, edz = p1w[0] - p0w[0], p1w[1] - p0w[1]
            eL = math.hypot(edx, edz)
            enx, enz = edz / eL, -edx / eL
            # ensure outward
            if (0.5 * (p0w[0] + p1w[0]) - rcx) * enx + (0.5 * (p0w[1] + p1w[1]) - rcz) * enz < 0:
                enx, enz = -enx, -enz
            n_fin = max(3, int(eL / 16.0))
            for fi in range(1, n_fin):
                ft = fi / float(n_fin)
                fpx, fpz = p0w[0] + edx * ft + enx * 0.16, p0w[1] + edz * ft + enz * 0.16
                add_oriented_box(scene, fpx, fpz, math.degrees(math.atan2(edz, edx)), -0.14, 0.14,
                                 gmax_fin + 6.8, t_y - 0.8, -0.24, 0.24, "UniPanelLightDE", 2.0, skip_bottom=True)
        # 3 slender glazed bridge bars linking North & South wings across the working road corridor
        # (all vertices >= 5.8 m above road -> clear of road_hits <= 5.20 m; grounded pier below at each end via wings)
        for bu0, bu1, bv in [(-54.0, -40.0, 5.2), (-34.0, -20.0, 5.2), (-14.0, 0.0, 5.2)]:
            bx0w, bz0w = cx + bu0 * c_ - bv * s_, cz + bu0 * s_ + bv * c_
            bx1w, bz1w = cx + bu1 * c_ - bv * s_, cz + bu1 * s_ + bv * c_
            # road_y ~154.15; bridge soffit at 160.35, top at 169.3 (joining 36 m wings visually)
            bar_yaw = math.degrees(math.atan2(bz1w - bz0w, bx1w - bx0w))
            bar_half_len = 0.5 * math.hypot(bx1w - bx0w, bz1w - bz0w) + 0.6
            bmx, bmz = 0.5 * (bx0w + bx1w), 0.5 * (bz0w + bz1w)
            add_oriented_box(scene, bmx, bmz, bar_yaw,
                             -bar_half_len, bar_half_len,
                             160.35, 169.10, -4.5, 4.5, "UniGlassDarkDE", 2.2, skip_bottom=False)
            # concrete spandrel edge beams & cornice along bridge (with articulated pilaster piers)
            add_oriented_box(scene, bmx, bmz, bar_yaw,
                             -bar_half_len, bar_half_len,
                             160.20, 161.15, -4.64, 4.64, "UniPanelWarmDE", 2.4, skip_bottom=False)
            add_oriented_box(scene, bmx, bmz, bar_yaw,
                             -bar_half_len, bar_half_len,
                             166.15, 167.15, -4.64, 4.64, "UniPanelWarmDE", 2.4, skip_bottom=False)
            add_oriented_box(scene, bmx, bmz, bar_yaw,
                             -bar_half_len, bar_half_len,
                             169.10, 169.55, -4.75, 4.75, "UniPanelLightDE", 2.4, skip_bottom=True)
            # vertical articulated mullions / piers dividing the glazed bridge into 2 bays
            for k_b in range(3):
                tk = k_b / 2.0
                mx_b = bx0w + (bx1w - bx0w) * tk
                mz_b = bz0w + (bz1w - bz0w) * tk
                add_oriented_box(scene, mx_b, mz_b, bar_yaw, -0.28, 0.28, 160.30, 169.20, -4.78, 4.78,
                                 "UniPanelWarmDE", 2.2, skip_bottom=False)
            # transom bar across glazing
            for ty_b in (164.3,):
                add_oriented_box(scene, bmx, bmz, bar_yaw, -bar_half_len, bar_half_len, ty_b, ty_b + 0.22,
                                 -4.60, 4.60, "UniMullionAluDE", 2.0, skip_bottom=True)
        # Monumental recessed entrance portal on main SE street facade (wing 0 edge 0, mid 6907.4,-7571.3)
        p_mid_x, p_mid_z = 6907.4, -7571.3
        p_nx, p_nz = 0.363, -0.932
        p_tx, p_tz = 0.932, 0.363
        gy_p0 = float(scene.ground_y(p_mid_x, p_mid_z))
        p_yaw = math.degrees(math.atan2(p_tz, p_tx))
        # 2 deep warm-stone monumental portal piers + heavy lintel + stepped attic hood
        for su in (-4.6, 4.6):
            add_oriented_box(scene, p_mid_x + p_tx * su + p_nx * 0.55, p_mid_z + p_tz * su + p_nz * 0.55, p_yaw,
                             -0.85, 0.85, gy_p0 - 1.4, gy_p0 + 11.4, -1.15, 1.15, "UniPanelWarmDE", 2.4, skip_bottom=True)
        add_oriented_box(scene, p_mid_x + p_nx * 0.60, p_mid_z + p_nz * 0.60, p_yaw,
                         -5.45, 5.45, gy_p0 + 11.4, gy_p0 + 13.2, -1.30, 1.30, "UniPanelWarmDE", 2.4, skip_bottom=True)
        add_oriented_box(scene, p_mid_x + p_nx * 0.45, p_mid_z + p_nz * 0.45, p_yaw,
                         -5.9, 5.9, gy_p0 + 13.2, gy_p0 + 13.9, -1.50, 1.50, "UniPanelLightDE", 2.2, skip_bottom=True)
        # Recessed dark glazed portal curtain wall + bronze doors + transom grid
        add_oriented_box(scene, p_mid_x + p_nx * 0.04, p_mid_z + p_nz * 0.04, p_yaw,
                         -3.75, 3.75, gy_p0 - 0.4, gy_p0 + 11.3, -0.35, 0.35, "UniGlassDarkDE", 2.0)
        for su in (-2.5, -1.25, 1.25, 2.5):
            add_oriented_box(scene, p_mid_x + p_tx * su + p_nx * 0.22, p_mid_z + p_tz * su + p_nz * 0.22, p_yaw,
                             -0.09, 0.09, gy_p0 + 0.1, gy_p0 + 11.2, -0.18, 0.18, "UniMullionAluDE", 1.8)
        for ty_p in (3.2, 6.4, 9.4):
            add_oriented_box(scene, p_mid_x + p_nx * 0.22, p_mid_z + p_nz * 0.22, p_yaw,
                             -3.75, 3.75, gy_p0 + ty_p, gy_p0 + ty_p + 0.22, -0.20, 0.20, "UniMullionAluDE", 1.8)
        # Projecting steel/glass entrance canopy and double bronze entrance doors
        add_oriented_box(scene, p_mid_x + p_nx * 1.6, p_mid_z + p_nz * 1.6, p_yaw,
                         -4.2, 4.2, gy_p0 + 4.15, gy_p0 + 4.45, -1.55, 1.55, "PitchDarkDE", 2.2, skip_bottom=True)
        add_oriented_box(scene, p_mid_x + p_nx * 1.6, p_mid_z + p_nz * 1.6, p_yaw,
                         -4.25, 4.25, gy_p0 + 4.45, gy_p0 + 4.56, -1.60, 1.60, "UniPanelLightDE", 2.0, skip_bottom=True)
        for su in (-1.15, 1.15):
            add_oriented_box(scene, p_mid_x + p_tx * su + p_nx * 0.12, p_mid_z + p_tz * su + p_nz * 0.12, p_yaw,
                             -0.85, 0.85, gy_p0 + 0.05, gy_p0 + 3.25, -0.06, 0.14, "PitchDarkDE", 2.0)
        # HAUPTPOST monumental sign on the portal frieze
        add_fascia_sign(scene, p_mid_x + p_nx * 1.55, gy_p0 + 12.2, p_mid_z + p_nz * 1.55,
                        p_nx, p_nz, 9.4, 1.15, "ShopSign_ks025_hauptpostde")
        # Red HAUPTPOST fascia sign on main NW street facade
        gy_hp = float(scene.ground_y(6865.5, -7551.6))
        add_fascia_sign(scene, 6865.5 - 0.39 * 0.35, gy_hp + 9.2, -7551.6 + 0.92 * 0.35,
                        -0.39, 0.92, 9.0, 1.05, "ShopSign_ks025_hauptpostde")
        gy_sw = float(scene.ground_y(6807.9, -7596.8))
        add_fascia_sign(scene, 6807.9 - 0.95 * 0.35, gy_sw + 8.2, -7596.8 - 0.31 * 0.35,
                        -0.95, -0.31, 6.4, 0.90, "ShopSign_ks025_hauptpostde")
        # Monumental entrance pylons / colonnade at ground below bridge ends (clear of road)
        for px, pz in [(6845.0, -7547.0), (6865.0, -7540.0)]:
            if not scene.fsb.has_asphalt_pad(px, pz, pad=0.35):
                gy = float(scene.ground_y(px, pz))
                add_cyl_world(scene, px, pz, gy - 0.45, gy + 8.8, 0.34, "concrete_conc", segs=10)

    # Hero: Feuerwache - single unified brick fire-station poly + distinctive cream hose tower
    b_fw = _hero(gt, "Feuerwache")
    if b_fw:
        hero_ids.add(b_fw["id"])
        # Clip away the thin east finger touching the asphalt spur: all edges + 0.15 m window sill overhang clear
        # Use raw OSM polygon_world (clean L-shape clear of asphalt) & clip east finger margin 3.0
        fwp_raw = [(float(q[0]), float(q[1])) for q in b_fw["polygon_world"]]
        fwp = clip_poly_halfplane(fwp_raw, lambda p: (6752.0 - p[0]) * 0.95 + (-7682.0 - p[1]) * 0.31, 3.0)
        if len(fwp) >= 4:
            add_poly_building(scene, "ks025_feuerwache_main", fwp, height_m=13.9,
                              wall_mat="brick_red_de", roof_mat="roof_slate_de", frame_mat="WhiteFrameDE",
                              floor_h=3.5, bay_spacing=4.0, max_floors=4, win_w=1.8, win_h=2.1)
            # Gabled brick vehicle-bay annex + cream hose-drying tower at clear interior spot
            tx, tz = 6726.0, -7705.0
            if not scene.fsb.has_asphalt_pad(tx, tz, pad=2.6):
                tw_top = add_poly_building(scene, "ks025_feuerwache_turm", rect_poly(tx, tz, 5.2, 5.2, 18.0),
                                           height_m=23.2, wall_mat="plaster_cream_de", roof_mat="roof_slate_de",
                                           frame_mat="WhiteFrameDE", max_floors=6, bay_spacing=5.0, roof_flags=False)
                if tw_top:
                    add_pitched_roof_poly(scene, rect_poly(tx, tz, 5.0, 5.0, 18.0),
                                          tw_top - 0.52, 3.0, "roof_slate_de", 1.0)
            gy_fw = float(scene.ground_y(6750.5, -7691.7))
            add_fascia_sign(scene, 6750.5 - 0.40 * 0.32, gy_fw + 5.4, -7691.7 + 0.92 * 0.32,
                            -0.40, 0.92, 6.2, 0.88, "ShopSign_ks025_feuerwehrde")

    # Hero: Synagoge
    b_syn = _hero(gt, "Synagoge")
    if b_syn:
        hero_ids.add(b_syn["id"])
        syn_poly = clean_simple_poly(scene, b_syn["_poly"], bbox, margin=0.55, max_pts=10, protect_pad=0.15)
        if len(syn_poly) >= 3:
            add_poly_building(scene, "ks025_synagoge", syn_poly, height_m=15.0,
                              wall_mat="UniBrickPaleDE", roof_mat="roof_slate_de", frame_mat="WhiteFrameDE",
                              floor_h=3.6, bay_spacing=2.8, max_floors=4, win_w=1.2, win_h=2.4)

    # Sidewalk / forecourt paving around Lutherstrasse & Feuerwache (strictly asphalt-free tiles)
    add_campus_plaza_paving(scene, 6875.0, 6965.0, -7712.0, -7646.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 6956.0, 7052.0, -7604.0, -7524.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 6786.0, 6846.0, -7608.0, -7564.0, grid_step=8.0)

    # Cycle 3: short flat-chord granite sidewalk/curb runs (curb_wavy=0, slope-clamped)
    # along clear hub edges & Lutherstrasse forecourts + tram hub east walk
    for curb_pts, ccw in [
        ([(6955.0, -7572.0), (6955.0, -7552.0)], 1.5),
        ([(7004.0, -7552.0), (7026.0, -7552.0)], 1.5),
        ([(6989.0, -7712.0), (6989.0, -7688.0)], 1.4),
        ([(6898.0, -7652.0), (6898.0, -7624.0)], 1.4),
        ([(6916.0, -7702.0), (6942.0, -7702.0)], 1.4),
    ]:
        add_granite_curb_run(scene, curb_pts, width=ccw, curb_h=0.12, lift=0.035,
                             mat_pave="CampusPaveWarmDE", mat_curb="granite_de", pad=0.14, max_chord=4.2, slope_cap=0.030)
    # NOTE: block 1 extra hedge/bollards/bike racks omitted in Cycle 3 to stay within 3.45 MiB Tier-1 budget
    # (hedges alone cost 2,070 tris for 15 m; Block 1 carries 4 hero landmarks + tram hub)

    # Streetscape furniture & trees (extra hedges & planters for Cycle 2)
    for i in range(26):
        tx = rng.uniform(6860.0, 7045.0)
        tz = rng.uniform(-7745.0, -7505.0)
        sp = ("linden", "oak", "birch")[i % 3]
        add_tree_safe(scene, tx, tz, species=sp, scale=rng.uniform(0.84, 1.08), yaw_deg=rng.uniform(0, 360))
    for i in range(3):
        bx = rng.uniform(6868.0, 7040.0)
        bz = rng.uniform(-7730.0, -7530.0)
        add_bench_safe(scene, bx, bz, yaw_deg=rng.uniform(0, 360))
    for i in range(4):
        px = rng.uniform(6885.0, 7035.0)
        pz = rng.uniform(-7720.0, -7540.0)
        add_planter_safe(scene, px, pz, seed=100 + i)
    for h_pts, sd in [
        ([(6900.0, -7690.0), (6918.0, -7687.0), (6934.0, -7691.0)], 251),
        ([(6862.0, -7672.0), (6878.0, -7667.0), (6894.0, -7662.0)], 261),
    ]:
        add_hedge_safe(scene, h_pts, height=1.1, width=0.8, seed=sd)
    add_bike_rack(scene, 6952.0, -7614.0, yaw_deg=12.0, hoops=4)
    add_bike_rack(scene, 6978.0, -7642.0, yaw_deg=100.0, hoops=4)
    for lx, lz in [(6882.0, -7672.0), (6925.0, -7660.0), (6965.0, -7640.0), (7005.0, -7580.0), (7010.0, -7528.0)]:
        add_lamp_safe(scene, lx, lz, height=8.2)

    # Remaining block-1 buildings (with OSM shopfronts & selective balconies)
    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == 1 and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for(1, b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 6700.25, "maxX": 7049.75, "minZ": -7780.0, "maxZ": -7480.25}]
    return {"scene": scene, "id": sid, "name": "KS-025 NW Tram Hub, Hauptpost & Lutherstrasse", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_2(gt, contained, bbox):
    sid = "ks025_sw_west_quarter"
    scene = MapScene(sid, tiles=TILES, anchor_xz=(6865.0, -7925.0), radius=280.0)
    register_custom_materials(scene, signs={
        "ShopSign_ks025_rewede", "ShopSign_ks025_novostarde",
        "ShopSign_ks025_elvan", "ShopSign_ks025_sedruck", "ShopSign_ks025_mixmarkt",
    })
    rng = random.Random(2502)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)

    # Hero: Rewe supermarket
    b_rewe = _hero(gt, "Rewe")
    if b_rewe:
        hero_ids.add(b_rewe["id"])
        rp = clean_simple_poly(scene, b_rewe["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
        if len(rp) >= 3:
            add_glazed_hero_building(scene, "ks025_rewe_store", rp, height_m=10.4,
                                     wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_rewede", canopy_front=0, bands=2)

    # Hero: novostar hotel
    b_novo = _hero(gt, "novostar")
    if b_novo:
        hero_ids.add(b_novo["id"])
        np_ = clean_simple_poly(scene, b_novo["_poly"], bbox, margin=0.55, max_pts=8, protect_pad=0.15)
        if len(np_) >= 3:
            add_glazed_hero_building(scene, "ks025_novostar_hotel", np_, height_m=16.3,
                                     wall_mat="UniPanelWarmDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_novostarde", canopy_front=0, bands=4)

    # Hero: Incon-Gebaeude
    b_inc = _hero(gt, "Incon")
    if b_inc:
        hero_ids.add(b_inc["id"])
        ip = clean_simple_poly(scene, b_inc["_poly"], bbox, margin=0.55, max_pts=10, protect_pad=0.15)
        if len(ip) >= 3:
            add_glazed_hero_building(scene, "ks025_incon", ip, height_m=10.6,
                                     wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat=None, canopy_front=-1, bands=2, add_sign=False)

    # Sidewalk / promenade paving along Moenchebergstrasse & SW
    add_campus_plaza_paving(scene, 6920.0, 7020.0, -7960.0, -7875.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 7068.0, 7138.0, -8010.0, -7942.0, grid_step=9.0)
    add_campus_plaza_paving(scene, 6770.0, 6845.0, -7935.0, -7875.0, grid_step=9.0)
    # Extra smoother corner paving tiles along Moenchebergstrasse south edge
    add_campus_plaza_paving(scene, 6740.0, 6800.0, -8045.0, -8000.0, grid_step=7.0)

    # Cycle 3: short flat-chord granite sidewalk/curb runs + terraced retaining walls on Moenchebergstrasse (SW quarter)
    for curb_pts, ccw in [
        ([(6962.0, -7964.0), (6962.0, -8004.0)], 1.9),
        ([(6842.0, -7866.0), (6870.0, -7866.0)], 1.5),
        ([(6918.0, -7934.0), (6946.0, -7934.0)], 1.5),
    ]:
        add_granite_curb_run(scene, curb_pts, width=ccw, curb_h=0.12, lift=0.035,
                             mat_pave="CampusPaveWarmDE", mat_curb="granite_de", pad=0.14, max_chord=4.2, slope_cap=0.030)
    add_stepped_terrace_wall(scene, [(6962.0, -7964.0), (6962.0, -7986.0), (6962.0, -8004.0)],
                             height=0.82, thickness=0.52, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.18)
    # More SW streetscape: hedge, planters, bike racks, benches (verified clear of asphalt)
    add_hedge_safe(scene, [(6870.0, -7972.0), (6888.0, -7970.0), (6905.0, -7972.0)], height=1.05, width=0.78, seed=272)
    add_bike_rack(scene, 6968.0, -7904.0, yaw_deg=4.0, hoops=6)
    add_bike_rack(scene, 7018.0, -7988.0, yaw_deg=90.0, hoops=5)
    for i_b, (px2, pz2) in enumerate([(6970.0, -7946.0), (6992.0, -7966.0), (6908.0, -7892.0)]):
        add_planter_safe(scene, px2, pz2, seed=230 + i_b)
    for bx2, bz2, yw in [(6924.0, -7946.0, 90.0), (7000.0, -7919.0, 270.0)]:
        add_bench_safe(scene, bx2, bz2, yaw_deg=yw)

    # Streetscape
    for i in range(30):
        tx = rng.uniform(6708.0, 7045.0)
        tz = rng.uniform(-8052.0, -7782.0)
        sp = ("linden", "oak", "birch")[i % 3]
        add_tree_safe(scene, tx, tz, species=sp, scale=rng.uniform(0.82, 1.08), yaw_deg=rng.uniform(0, 360))
    for i in range(5):
        bx = rng.uniform(6715.0, 7042.0)
        bz = rng.uniform(-8046.0, -7790.0)
        add_bench_safe(scene, bx, bz, yaw_deg=rng.uniform(0, 360))
    for i in range(6):
        px = rng.uniform(6720.0, 7040.0)
        pz = rng.uniform(-8042.0, -7792.0)
        add_planter_safe(scene, px, pz, seed=200 + i)
    add_bike_rack(scene, 6932.0, -7918.0, yaw_deg=92.0, hoops=6)
    for lx, lz in [(6784.0, -7916.0), (6842.0, -7952.0), (6936.0, -7902.0), (6996.0, -7952.0), (7022.0, -8022.0)]:
        add_lamp_safe(scene, lx, lz, height=8.0)

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == 2 and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for(2, b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 6700.25, "maxX": 7049.75, "minZ": -8059.75, "maxZ": -7780.0}]
    return {"scene": scene, "id": sid, "name": "KS-025 SW West Quarter, Rewe & novostar", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_3(gt, contained, bbox):
    sid = "ks025_central_campus_north"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["3"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(7182.0, -7640.0), radius=280.0)
    register_custom_materials(scene, signs={
        "ShopSign_ks025_bibliothekde", "ShopSign_ks025_ingi", "ShopSign_ks025_fb6",
        "ShopSign_ks025_wisode", "ShopSign_ks025_unikasselde",
        "ShopSign_ks025_schulede", "ShopSign_ks025_unifriseur", "ShopSign_ks025_uniladen",
    })
    rng = random.Random(2503)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)
    add_walk_ribbons(scene, "3")

    # Hero: Universitaetsbibliothek Kassel (Cycle 2) - 22-pt articulated brick library wings
    # (pale brick shell 13.4 m) + reading-room glazing, 3 skylight roof monitor monitors,
    # separate south glazed reading-room pavilion (strictly clear of shell) + fascia sign.
    b_lib = _hero(gt, "Universitaetsbibliothek")
    if b_lib:
        hero_ids.add(b_lib["id"])
        lp = clean_simple_poly(scene, b_lib["_poly"], bbox, margin=0.55, max_pts=24, protect_pad=0.15)
        if len(lp) >= 4:
            gmin, gmax, lcx, lcz = footprint_ground(scene, lp)
            # Main brick shell with tall reading-room window bands (band_mode=True)
            top_y = add_poly_building(scene, "ks025_bibliothek_main", lp, height_m=13.4,
                                      wall_mat="UniBrickPaleDE", roof_mat="roof_slate_de",
                                      frame_mat="WhiteFrameDE", floor_h=3.35, bay_spacing=3.8,
                                      max_floors=4, win_w=2.1, win_h=2.25, band_mode=True)
            # 3 tall glazed skylight roof monitors on the brick roof with crisp aluminium framing & end gables
            deck_y = top_y - 0.30
            for skx, skz, skw, skd, skyaw in [(7182.0, -7686.5, 10.5, 2.8, 3.4),
                                              (7232.0, -7700.0, 8.5, 2.6, 3.4),
                                              (7237.0, -7762.0, 9.5, 2.8, 3.4)]:
                # brick base curb (plinth) around monitor
                add_oriented_box(scene, skx, skz, skyaw, -skw * 0.5 - 0.22, skw * 0.5 + 0.22, deck_y - 0.05, deck_y + 0.28,
                                 -skd * 0.5 - 0.22, skd * 0.5 + 0.22, "UniBrickPaleDE", 2.2, skip_bottom=True)
                # glazed monitor body
                add_oriented_box(scene, skx, skz, skyaw, -skw * 0.5, skw * 0.5, deck_y + 0.28, deck_y + 1.28,
                                 -skd * 0.5, skd * 0.5, "UniGlassBlueDE", 1.8, skip_bottom=True)
                # crisp aluminium eave fascia + pitched standing-seam cap
                add_oriented_box(scene, skx, skz, skyaw, -skw * 0.5 - 0.18, skw * 0.5 + 0.18, deck_y + 1.27, deck_y + 1.42,
                                 -skd * 0.5 - 0.18, skd * 0.5 + 0.18, "UniMullionAluDE", 1.8, skip_bottom=True)
                add_oriented_box(scene, skx, skz, skyaw, -skw * 0.5 - 0.16, skw * 0.5 + 0.16, deck_y + 1.42, deck_y + 1.62,
                                 -skd * 0.5 + 0.55, skd * 0.5 - 0.55, "roof_metal_de", 2.0, skip_bottom=True)
                # crisp vertical aluminium mullions (5 bays across glazing)
                for mb_x in (-skw * 0.35, -skw * 0.157, 0.0, skw * 0.157, skw * 0.35):
                    add_oriented_box(scene, skx, skz, skyaw, mb_x - 0.065, mb_x + 0.065, deck_y + 0.26, deck_y + 1.44,
                                     -skd * 0.5 - 0.10, skd * 0.5 + 0.10, "UniMullionAluDE", 1.6, skip_bottom=True)
            # Brick pilaster rhythm along main west/north reading-room facades + reading-room wing enhancement
            # South reading-room glazed pavilion (clear gap 1.46 m from shell; zero overlap, zero asphalt)
            ap = rect_poly(7182.0, -7733.3, 22.0, 6.5, 8.0)
            if len(ap) >= 4:
                add_glazed_hero_building(scene, "ks025_bibliothek_readroom", ap, height_m=11.8,
                                         wall_mat="UniBrickPaleDE", glass_mat="UniGlassBlueDE",
                                         roof_mat="roof_metal_de", sign_mat=None,
                                         canopy_front=-1, bands=3, add_sign=False)
                # Brick pilaster piers framing the glazed reading-room pavilion (7 bays)
                r_ang = math.radians(8.0)
                r_c, r_s = math.cos(r_ang), math.sin(r_ang)
                prcx, prcz = 7182.0, -7733.3
                for k_pil in range(-4, 5):
                    u_p = k_pil * 2.65
                    v_p = 3.25 + 0.10
                    wx_p = prcx + u_p * r_c - v_p * r_s
                    wz_p = prcz + u_p * r_s + v_p * r_c
                    gy_p = float(scene.ground_y(wx_p, wz_p))
                    add_oriented_box(scene, wx_p, wz_p, 8.0, -0.36, 0.36, gy_p - 0.8, gy_p + 12.0, -1.05, 1.05,
                                     "UniBrickPaleDE", 2.4, skip_bottom=True)
                    # stone cap & base
                    add_oriented_box(scene, wx_p, wz_p, 8.0, -0.42, 0.42, gy_p + 12.0, gy_p + 12.30, -1.12, 1.12,
                                     "TerraceCapDE", 2.0, skip_bottom=True)
                # Recessed glazed entrance portal on south face (edge 2 of pavilion: south, normal +z rotated)
                p_gx = prcx - 3.3 * r_s + 4.15 * r_c  # slightly shifted to mid east of sign
                p_gz = prcz + 3.3 * r_c + 4.15 * r_s
                p_gx, p_gz = prcx - 4.2 * r_c + 3.4 * r_s, prcz - 4.2 * r_s + 3.4 * r_c
                # Use simple outward normal of south edge 2: (0.139, 0.990)
                snx, snz = 0.139, 0.990
                stx, stz = 0.990, -0.139
                gy_pr = float(scene.ground_y(prcx, prcz))
                # Monumental brick portal frame (2 pier jambs + heavy lintel + stepped brick pediment)
                for su in (-3.55, 3.55):
                    wx_j = p_gx + stx * su + snx * 0.25
                    wz_j = p_gz + stz * su + snz * 0.25
                    add_oriented_box(scene, wx_j, wz_j, 8.0, -0.72, 0.72, gy_pr - 1.2, gy_pr + 11.5, -0.85, 0.85,
                                     "UniBrickPaleDE", 2.4, skip_bottom=True)
                add_oriented_box(scene, p_gx + snx * 0.25, p_gz + snz * 0.25, 8.0, -4.25, 4.25, gy_pr + 11.5, gy_pr + 12.55,
                                 -0.95, 0.95, "UniBrickPaleDE", 2.4, skip_bottom=True)
                add_oriented_box(scene, p_gx + snx * 0.15, p_gz + snz * 0.15, 8.0, -4.65, 4.65, gy_pr + 12.55, gy_pr + 12.92,
                                 -1.15, 1.15, "TerraceCapDE", 2.0, skip_bottom=True)
                # Deeply recessed arcaded glazed reading entrance: dark glass wall + 3 tall bronze-framed portals
                add_oriented_box(scene, p_gx - snx * 0.35, p_gz - snz * 0.35, 8.0, -3.0, 3.0, gy_pr - 0.3, gy_pr + 11.3,
                                 -0.40, 0.40, "UniGlassDarkDE", 2.0)
                for su in (-2.4, -1.2, 0.0, 1.2, 2.4):
                    add_oriented_box(scene, p_gx + stx * su - snx * 0.05, p_gz + stz * su - snz * 0.05, 8.0,
                                     -0.11, 0.11, gy_pr + 0.1, gy_pr + 11.2, -0.32, 0.32, "UniMullionAluDE", 1.8)
                for ty_a in (3.1, 6.2, 9.2):
                    add_oriented_box(scene, p_gx - snx * 0.05, p_gz - snz * 0.05, 8.0, -3.0, 3.0, gy_pr + ty_a, gy_pr + ty_a + 0.22,
                                     -0.32, 0.32, "UniMullionAluDE", 1.8)
                # Projecting cantilever white canopy + BIBLIOTHEK sign on the reading-room portal frieze
                add_oriented_box(scene, p_gx + snx * 1.25, p_gz + snz * 1.25, 8.0, -3.9, 3.9, gy_pr + 3.85, gy_pr + 4.15,
                                 -1.35, 1.35, "UniCanopyWhiteDE", 2.2, skip_bottom=True)
                add_fascia_sign(scene, p_gx + snx * 1.35, gy_pr + 11.95, p_gz + snz * 1.35, snx, snz, 7.2, 0.92,
                                "ShopSign_ks025_bibliothekde")
                # Side arcade brick pilasters along the longest west/north library wing edges (proud 0.30 m)
                lcx_p = sum(p[0] for p in lp) / len(lp)
                lcz_p = sum(p[1] for p in lp) / len(lp)
                pil_edges = []
                for ei in range(len(lp)):
                    ea, eb = lp[ei], lp[(ei + 1) % len(lp)]
                    eL2 = math.hypot(eb[0] - ea[0], eb[1] - ea[1])
                    if eL2 >= 24.0:
                        pil_edges.append((eL2, ei))
                pil_edges.sort(reverse=True)
                for _eL in pil_edges[:3]:
                    ei = _eL[1]
                    ea, eb = lp[ei], lp[(ei + 1) % len(lp)]
                    ex, ez = eb[0] - ea[0], eb[1] - ea[1]
                    eL2 = math.hypot(ex, ez)
                    enx, enz = ez / eL2, -ex / eL2
                    if (0.5 * (ea[0] + eb[0]) - lcx_p) * enx + (0.5 * (ea[1] + eb[1]) - lcz_p) * enz < 0:
                        enx, enz = -enx, -enz
                    n_pil2 = max(4, int(eL2 / 9.0))
                    for kp in range(1, n_pil2):
                        tp = kp / float(n_pil2)
                        pxp = ea[0] + ex * tp + enx * 0.26
                        pzp = ea[1] + ez * tp + enz * 0.26
                        gyp = float(scene.ground_y(pxp, pzp))
                        add_oriented_box(scene, pxp, pzp, math.degrees(math.atan2(ez, ex)), -0.34, 0.34,
                                         gyp - 0.9, gmax + 13.5, -0.42, 0.42, "UniBrickPaleDE", 2.2, skip_bottom=True)
                        add_oriented_box(scene, pxp, pzp, math.degrees(math.atan2(ez, ex)), -0.42, 0.42,
                                         gmax + 13.5, gmax + 13.85, -0.50, 0.50, "TerraceCapDE", 2.0, skip_bottom=True)
                # BIBLIOTHEK fascia sign on main north facade (edge 0)
                add_fascia_sign(scene, 7144.7 - 0.66 * 0.35, 145.9 + 9.8, -7711.7 - 0.75 * 0.35, -0.66, -0.75, 8.2, 0.95,
                                "ShopSign_ks025_bibliothekde")
                # Rooftop HVAC + brick chimney on the library main shell
                add_roof_plant_kit(scene, 7245.0, -7772.0, deck_y, mats_u="UniGlassDarkDE", mats_f="UniMullionAluDE",
                                   hvac_h=1.45, chimney_h=3.1, include_lantern=False)

    # Hero: ING I "Glaskasten" (A=5750, H=26.8 glazed tower)
    b_ing1 = _hero(gt, "Ingenieurwissenschaften I (")
    if b_ing1:
        hero_ids.add(b_ing1["id"])
        gp = clean_simple_poly(scene, b_ing1["_poly"], bbox, margin=0.55, max_pts=14, protect_pad=0.15)
        if len(gp) >= 3:
            ing1_top = add_glazed_hero_building(scene, "ks025_ing1_glaskasten", gp, height_m=26.8,
                                                wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                                roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_ingi", canopy_front=-1,
                                                sign_side=0, bands=6)
            if ing1_top:
                _gm, _gx, g1cx, g1cz = footprint_ground(scene, gp)
                add_roof_plant_kit(scene, g1cx, g1cz, ing1_top - 0.14, mats_u="UniGlassBlueDE", mats_f="UniMullionAluDE",
                                   hvac_h=1.55, chimney_h=3.0, include_lantern=True)

    # Hero: FB 6 Architektur (A=2106, H=13.2 red brick, closed shallow gable roof)
    b_fb6 = _hero(gt, "FB 6 Architektur")
    if b_fb6:
        hero_ids.add(b_fb6["id"])
        fp = clean_simple_poly(scene, b_fb6["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
        if len(fp) >= 3:
            add_henschel_brick_hall(scene, "ks025_fb6_architektur", fp, height_m=13.6,
                                    sign_mat="ShopSign_ks025_fb6", sawtooth=False, factory_bands=False, bay_len=5.4)

    # Hero: Schule am Wall (A=2124, H=22.51 gabled school + articulated brick gable roof + fascia)
    b_sch = _hero(gt, "Schule am Wall")
    if b_sch:
        hero_ids.add(b_sch["id"])
        sp = clean_simple_poly(scene, b_sch["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
        if len(sp) >= 4:
            s_top = add_poly_building(scene, "ks025_schule_am_wall", sp, height_m=20.4, wall_mat="UniBrickPaleDE",
                                      roof_mat="roof_slate_de", frame_mat="WhiteFrameDE", floor_h=3.6,
                                      bay_spacing=4.0, max_floors=6, win_w=1.8, win_h=2.2)
            add_pitched_roof_poly(scene, sp, s_top - 0.40, 2.4, "roof_slate_de")
            add_fascia_sign(scene, 7142.0, float(scene.ground_y(7142.0, -7586.4)) + 5.2, -7586.4 - 0.28,
                            0.0, -1.0, 5.8, 0.85, "ShopSign_ks025_schulede")

    # Hero: Geistes- und Kulturwissenschaften (A=2169, H=23.36)
    b_gk = _hero(gt, "Geistes- und Kultur")
    if b_gk:
        hero_ids.add(b_gk["id"])
        kp = clean_simple_poly(scene, b_gk["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
        if len(kp) >= 4:
            add_glazed_hero_building(scene, "ks025_geisteskultur", kp, height_m=23.4,
                                     wall_mat="UniPanelWarmDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_unikasselde",
                                     canopy_front=-1, bands=5)

    # Hero: Wiso A, Hoersaalzentrum I, Betriebstechnik, Uni-comp.eu as custom N-gons
    for sub, nm, hm, wm, rm, bs, mf in [
        ("Wiso A", "ks025_wiso_a", 13.2, "UniBrickPaleDE", "roof_slate_de", 3.8, 4),
        ("Hoersaalzentrum I", "ks025_hsz1", 10.1, "HenschelBrickDE", "roof_slate_de", 3.6, 3),
        ("Betriebstechnik", "ks025_betriebstechnik", 16.9, "plaster_warm_de", "roof_slate_de", 4.0, 5),
    ]:
        bb_ = _hero(gt, sub)
        if bb_:
            if bb_["id"] in hero_ids:
                continue
            hero_ids.add(bb_["id"])
            pp = clean_simple_poly(scene, bb_["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
            if len(pp) >= 3:
                t_ac = add_poly_building(scene, nm, pp, height_m=hm, wall_mat=wm, roof_mat=rm,
                                         frame_mat="WhiteFrameDE", floor_h=3.3, bay_spacing=bs, max_floors=mf)
                if t_ac and nm in ("ks025_wiso_a", "ks025_hsz1"):
                    _gm, _gx, acx, acz = footprint_ground(scene, pp)
                    add_roof_plant_kit(scene, acx, acz, t_ac - 0.30, mats_u="UniGlassDarkDE", mats_f="UniMullionAluDE",
                                       hvac_h=1.30, chimney_h=2.5, include_lantern=False)
                    add_rooftop_skylight_strips(scene, acx, acz, t_ac - 0.30, yaw_deg=12.0, n=3, length=5.5, wid=1.35)

    # Central campus plaza paving (strictly asphalt-free terrain conformed)
    add_campus_plaza_paving(scene, 7092.0, 7196.0, -7736.0, -7658.0, grid_step=8.0)
    add_campus_plaza_paving(scene, 7138.0, 7288.0, -7690.0, -7624.0, grid_step=8.0)
    add_campus_plaza_paving(scene, 7152.0, 7268.0, -7760.0, -7706.0, grid_step=7.0)

    # Cycle 4: stepped campus terrace walls + stairs linking CC/Mensa/Library/Kurt-Wolters plateaus
    for wpts, wh, wt, wpad, wstairs in [
        ([(7114.0, -7678.0), (7176.0, -7677.0)], 0.68, 0.46, 0.16, [(7135.0, -7677.5, 0.0), (7160.0, -7677.3, 0.0)]),
        ([(7134.0, -7674.0), (7165.0, -7674.0), (7200.0, -7673.0)], 0.72, 0.46, 0.16, [(7150.0, -7674.0, 0.0), (7184.0, -7673.5, 0.0)]),
        ([(7190.0, -7662.0), (7230.0, -7660.0), (7270.0, -7662.0)], 0.78, 0.50, 0.16, [(7230.0, -7661.0, 0.0)]),
    ]:
        add_stepped_terrace_wall(scene, wpts, height=wh, thickness=wt, mat_wall="TerraceStoneDE",
                                 mat_cap="TerraceCapDE", pad=wpad, add_stairs_at=wstairs)

    # Cycle 5: planted promenade strips, extended terraces & off-street bay
    add_planted_strip(scene, [(7186.0, -7652.0), (7248.0, -7652.0)], width=2.2, hedge_h=0.72, seed=384)
    add_planted_strip(scene, [(7094.0, -7524.0), (7112.0, -7524.0)], width=2.2, hedge_h=0.70, seed=385)
    add_offstreet_bay(scene, 7066.0, 7077.0, -7528.1, -7523.3)
    add_stepped_terrace_wall(scene, [(7206.0, -7658.0), (7240.0, -7657.0)], height=0.74,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7223.0, -7657.5, 0.0)])
    add_stepped_terrace_wall(scene, [(7123.0, -7784.0), (7141.0, -7784.0)], height=0.72,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7132.0, -7784.0, 0.0)])
    add_stepped_terrace_wall(scene, [(7187.0, -7779.0), (7205.0, -7779.0)], height=0.72,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7196.0, -7779.0, 0.0)])

    # Open Book Cabinet (ref commons_04.jpg) + covered campus arcade (relocated clear of ribbons)
    add_book_cabinet(scene, 7184.0, -7738.0, yaw_deg=18.0)
    add_glass_arcade(scene, 7106.0, -7686.0, length_m=18.0, height_m=3.6, bays=5, yaw_deg=25.0)

    # Unipark landscaping (extra hedges, planters, benches)
    for h_pts, sd, hh in [
        ([(7240.0, -7676.0), (7261.3, -7670.3)], 351, 1.10),
        ([(7096.0, -7502.0), (7118.0, -7502.0)], 352, 1.08),
        ([(7298.0, -7574.0), (7309.0, -7554.9)], 353, 1.05),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.74, seed=sd)
    for bx, bz, yaw in [(7120.0, -7698.0, 12.0), (7148.0, -7696.0, 12.0), (7166.0, -7714.0, 95.0),
                        (7232.0, -7688.0, 5.0), (7250.0, -7680.0, 185.0), (7132.0, -7752.0, 85.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw)
    for px, pz in [(7108.0, -7704.0), (7134.0, -7682.0), (7165.0, -7692.0),
                   (7228.0, -7672.0), (7262.0, -7672.0), (7178.0, -7736.0)]:
        add_planter_safe(scene, px, pz, seed=int((px * 11 + pz * 5)) & 0xFFFF)
    add_bike_rack(scene, 7176.0, -7682.0, yaw_deg=0.0, hoops=8)
    add_bike_rack(scene, 7124.0, -7736.0, yaw_deg=90.0, hoops=6)
    add_bike_rack(scene, 7262.0, -7682.0, yaw_deg=0.0, hoops=6)
    for bx, bz in [(7108.0, -7680.0), (7124.0, -7672.0), (7142.0, -7672.0), (7128.0, -7744.0),
                   (7216.0, -7668.0), (7238.0, -7670.0), (7268.0, -7666.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post" if (int(bx) % 2 == 0) else "urban_bollard")
    for lx, lz in [(7114.0, -7672.0), (7146.0, -7688.0), (7182.0, -7670.0), (7222.0, -7668.0), (7256.0, -7664.0)]:
        add_lamp_safe(scene, lx, lz, height=7.8)
    for i in range(44):
        tx = rng.uniform(7078.0, 7305.0)
        tz = rng.uniform(-7778.0, -7530.0)
        sp = ("linden", "oak", "birch")[i % 3]
        add_tree_safe(scene, tx, tz, species=sp, scale=rng.uniform(0.84, 1.10), yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "3" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=None)

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 7050.0, "maxX": 7315.0, "minZ": -7790.0, "maxZ": -7480.25}]
    return {"scene": scene, "id": sid, "name": "KS-025 Central Campus North (Bibliothek & Glaskasten)", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_4(gt, contained, bbox):
    sid = "ks025_central_campus_south"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["4"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(7182.0, -7920.0), radius=280.0)
    register_custom_materials(scene, signs={
        "ShopSign_ks025_campuscenterde", "ShopSign_ks025_mensade", "ShopSign_ks025_wisode",
        "ShopSign_ks025_unikasselde", "ShopSign_ks025_uniladen", "ShopSign_ks025_unibuch",
    })
    rng = random.Random(2504)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)
    add_walk_ribbons(scene, "4")

    # Hero: Campus Center glazed foyer pavilion
    b_cc = _hero(gt, "Campus Center")
    if b_cc:
        hero_ids.add(b_cc["id"])
        cp = clean_simple_poly(scene, b_cc["_poly"], bbox, margin=0.55, max_pts=14, protect_pad=0.15)
        if len(cp) >= 4:
            t_cc = add_glazed_hero_building(scene, "ks025_campus_center", cp, height_m=13.2,
                                            wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                            roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_campuscenterde",
                                            canopy_front=-1, bands=3)
            # wave-canopy entrance canopy facing the west forecourt (commons_06.jpg)
            acx, acz = 7164.0, -7868.0
            if not scene.fsb.has_asphalt_pad(acx, acz, pad=3.0):
                gy = float(scene.ground_y(acx, acz))
                n_w = 10
                w2 = 9.0
                for seg in range(n_w):
                    x0 = acx - w2 + (2 * w2) * seg / n_w
                    x1 = acx - w2 + (2 * w2) * (seg + 1) / n_w
                    ya = gy + 3.95 + 0.35 * math.sin(seg * 1.1)
                    yb = gy + 3.95 + 0.35 * math.sin((seg + 1) * 1.1)
                    add_quad_world(scene, (x0, ya, acz - 2.6), (x1, yb, acz - 2.6), (x1, yb, acz + 2.2), (x0, ya, acz + 2.2),
                                   "UniCanopyWhiteDE", uv_scale=2.5, expected_n=(0, 1, 0))
                    add_quad_world(scene, (x0, ya - 0.22, acz - 2.6), (x1, yb - 0.22, acz - 2.6), (x1, yb - 0.22, acz + 2.2),
                                   (x0, ya - 0.22, acz + 2.2), "UniCanopyWhiteDE", uv_scale=2.5, expected_n=(0, -1, 0))
                for ox in (-7.2, -2.4, 2.4, 7.2):
                    px, pz = acx + ox, acz + 1.2
                    if not scene.fsb.has_asphalt_pad(px, pz, pad=0.45):
                        gy2 = float(scene.ground_y(px, pz))
                        add_cyl_world(scene, px, pz, gy2 - 0.35, gy + 3.80, 0.11, "UniMullionAluDE", segs=8)

    # Hero: Zentralmensa (low wide hall, A=4183, H=3.9)
    b_m = _hero(gt, "Zentralmensa")
    if b_m:
        hero_ids.add(b_m["id"])
        mp = clean_simple_poly(scene, b_m["_poly"], bbox, margin=0.55, max_pts=20, protect_pad=0.15)
        if len(mp) >= 4:
            add_glazed_hero_building(scene, "ks025_zentralmensa", mp, height_m=7.2,
                                     wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_mensade", canopy_front=-1,
                                     bands=1)

    # Hero: Wiso B, Wiso C (pitched hip roof), Hoersaalzentrum II, Max Kade, K19, Werkstattgebaeude, HoPla Kinderhaus
    for sub, nm, hm, wm, rm, bs, mf, gl, pitched in [
        ("Wiso B", "ks025_wiso_b", 13.2, "UniBrickPaleDE", "roof_slate_de", 3.8, 4, False, False),
        ("Wiso C", "ks025_wiso_c", 13.2, "plaster_warm_de", "roof_slate_de", 3.8, 4, False, True),
        ("Hoersaalzentrum II", "ks025_hsz2", 7.0, "HenschelBrickDE", "roof_slate_de", 3.4, 2, False, True),
        ("Max Kade", "ks025_maxkade", 16.3, "UniPanelLightDE", "roof_metal_de", 3.6, 5, True, False),
        ("K 19", "ks025_k19", 7.14, "plaster_cream_de", "roof_slate_de", 3.4, 2, False, False),
        ("Werkstattgebaeude", "ks025_werkstatt", 8.6, "brick_red_de", "roof_slate_de", 3.6, 3, False, False),
        ("HoPla Kinderhaus", "ks025_kinderhaus", 4.4, "plaster_cream_de", "roof_clay_de", 3.4, 1, False, False),
    ]:
        bb_ = _hero(gt, sub)
        if bb_ and bb_["id"] not in hero_ids:
            hero_ids.add(bb_["id"])
            pp = clean_simple_poly(scene, bb_["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.12)
            if len(pp) >= 3:
                if gl:
                    if not any(scene.fsb.has_asphalt_pad(p[0], p[1], pad=0.05) for p in pp):
                        add_glazed_hero_building(scene, nm, pp, height_m=hm, wall_mat=wm, glass_mat="UniGlassBlueDE",
                                                 roof_mat=rm, canopy_front=-1, bands=3, add_sign=False)
                    else:
                        add_poly_building(scene, nm, pp, height_m=hm, wall_mat=wm, roof_mat=rm,
                                          floor_h=3.3, bay_spacing=bs, max_floors=mf)
                else:
                    t_y = add_poly_building(scene, nm, pp, height_m=hm, wall_mat=wm, roof_mat=rm,
                                            frame_mat="WhiteFrameDE", floor_h=3.3, bay_spacing=bs, max_floors=mf)
                    if pitched and t_y:
                        add_pitched_roof_poly(scene, pp, t_y - 0.42, 2.3 if hm > 10 else 1.6, rm)

    # Campus Center west forecourt paving (ref commons_06.jpg)
    add_campus_plaza_paving(scene, 7108.0, 7178.0, -7908.0, -7844.0, grid_step=7.0)
    add_campus_plaza_paving(scene, 7192.0, 7292.0, -7946.0, -7872.0, grid_step=8.0)
    add_campus_plaza_paving(scene, 7122.0, 7182.0, -7995.0, -7952.0, grid_step=7.0)

    # Cycle 4: stepped terrace walls + stair flights around Campus Center forecourt, Max Kade
    # and Moenchebergstrasse linking the campus plateaus
    for wpts, wh, wt, wpad, wstairs in [
        ([(7134.0, -7845.0), (7146.5, -7845.0)], 0.78, 0.52, 0.18, [(7140.0, -7845.0, 0.0)]),
        ([(7159.5, -7845.0), (7182.0, -7845.0)], 0.78, 0.52, 0.18, [(7170.0, -7845.0, 0.0)]),
        ([(7186.0, -7845.0), (7197.0, -7845.0)], 0.78, 0.52, 0.18, [(7191.5, -7845.0, 0.0)]),
        ([(7098.0, -7898.0), (7113.0, -7900.2)], 0.72, 0.46, 0.16, [(7105.0, -7899.1, 0.0)]),
        ([(7120.0, -7901.2), (7132.0, -7903.2)], 0.72, 0.46, 0.16, [(7126.0, -7902.2, 0.0)]),
        ([(7170.0, -7913.0), (7178.0, -7926.0), (7186.0, -7933.0)], 0.74, 0.48, 0.16, [(7180.0, -7924.5, 30.0)]),
        ([(7166.0, -7933.0), (7200.0, -7933.0), (7235.0, -7934.0)], 0.72, 0.48, 0.16, [(7185.0, -7933.0, 0.0), (7215.0, -7934.0, 0.0)]),
        ([(7052.0, -7934.0), (7052.0, -7972.0)], 0.78, 0.50, 0.18, [(7052.0, -7953.0, 90.0)]),
    ]:
        add_stepped_terrace_wall(scene, wpts, height=wh, thickness=wt, mat_wall="TerraceStoneDE",
                                 mat_cap="TerraceCapDE", pad=wpad, add_stairs_at=wstairs)
    # Cycle 5: planted campus promenade strips, terrace extensions & off-street bay
    add_planted_strip(scene, [(7186.0, -7942.0), (7276.0, -7942.0)], width=2.2, hedge_h=0.72, seed=386)
    add_planted_strip(scene, [(7164.0, -7846.0), (7192.0, -7846.0)], width=2.2, hedge_h=0.70, seed=387)
    add_planted_strip(scene, [(7240.0, -7960.0), (7264.0, -7960.0)], width=2.2, hedge_h=0.70, seed=388)
    add_offstreet_bay(scene, 7102.0, 7113.0, -7987.3, -7981.7)
    add_stepped_terrace_wall(scene, [(7170.0, -7938.0), (7190.0, -7938.0)], height=0.74,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7180.0, -7938.0, 0.0)])
    add_stepped_terrace_wall(scene, [(7280.0, -7948.0), (7300.0, -7950.0)], height=0.74,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7290.0, -7949.0, -0.1)])
    add_stepped_terrace_wall(scene, [(7234.0, -7930.0), (7254.0, -7931.0)], height=0.72,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7244.0, -7930.5, -0.1)])

    # Campus Center roof plant (HVAC + skylights + chimney) and extra forecourt landscape/bollards
    if b_cc:
        ccy_top = footprint_ground(scene, clean_simple_poly(scene, b_cc["_poly"], bbox, margin=0.55, max_pts=14, protect_pad=0.15))[1] + 13.2
        add_roof_plant_kit(scene, 7204.0, -7876.0, ccy_top - 0.14, mats_u="UniGlassDarkDE", mats_f="UniMullionAluDE",
                           hvac_h=1.40, chimney_h=2.6, include_lantern=False)
    add_bollard_safe(scene, 7112.0, -7866.0, style="urban_bollard")
    add_bollard_safe(scene, 7156.0, -7866.0, style="urban_bollard")

    # (B4 add_sidewalk removed)

    # Outdoor campus terrace furniture & bike racks
    add_bike_rack(scene, 7142.0, -7874.0, yaw_deg=8.0, hoops=8)
    add_bike_rack(scene, 7176.0, -7912.0, yaw_deg=0.0, hoops=6)
    for bx, bz, yaw in [(7128.0, -7868.0, 175.0), (7144.0, -7864.0, 175.0), (7160.0, -7878.0, 265.0),
                        (7134.0, -7888.0, 5.0), (7226.0, -7886.0, 90.0), (7252.0, -7912.0, 90.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw)
    for px, pz in [(7118.0, -7856.0), (7136.0, -7854.0), (7166.0, -7898.0), (7192.0, -7898.0), (7238.0, -7882.0)]:
        add_planter_safe(scene, px, pz, seed=int((px * 17 + pz * 3)) & 0xFFFF)
    for h_pts, sd, hh in [
        ([(7188.0, -8028.0), (7210.0, -8028.0)], 362, 1.12),
        ([(7254.0, -7984.0), (7276.0, -7984.0)], 363, 1.08),
        ([(7246.0, -7944.0), (7270.0, -7948.0)], 364, 1.05),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.74, seed=sd)
    for bx, bz in [(7120.0, -7886.0), (7140.0, -7848.0), (7168.0, -7848.0), (7186.0, -7882.0),
                   (7156.0, -7904.0), (7220.0, -7914.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post")
    for lx, lz in [(7126.0, -7882.0), (7156.0, -7852.0), (7188.0, -7874.0), (7232.0, -7904.0), (7264.0, -7926.0)]:
        add_lamp_safe(scene, lx, lz, height=8.0)
    for i in range(46):
        tx = rng.uniform(7058.0, 7308.0)
        tz = rng.uniform(-8036.0, -7796.0)
        sp = ("linden", "oak", "birch")[i % 3]
        add_tree_safe(scene, tx, tz, species=sp, scale=rng.uniform(0.82, 1.08), yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "4" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for(4, b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 7050.0, "maxX": 7315.0, "minZ": -8059.75, "maxZ": -7790.0}]
    return {"scene": scene, "id": sid, "name": "KS-025 Central Campus South (Campus Center & Zentralmensa)", "glb": glb_path,
            "report": rep, "extra_masks": extra}


def build_block_5(gt, contained, bbox):
    sid = "ks025_east_henschel_giesshaus"
    ACTIVE_BOUNDS["box"] = BLOCK_BOUNDS["5"]
    HUB_DECKS.clear(); ACTIVE_WALKS.clear(); ACTIVE_WALLS.clear()
    scene = MapScene(sid, tiles=TILES, anchor_xz=(7385.0, -7770.0), radius=300.0)
    register_custom_materials(scene, signs={"ShopSign_ks025_ing3de", "ShopSign_ks025_giesshausde", "ShopSign_ks025_unikasselde"})
    rng = random.Random(2505)
    hero_ids = set()
    shop_hosts = build_shop_host_map(gt)
    add_walk_ribbons(scene, "5")

    # Hero: ING III (adapted Henschel brick factory hall, closed roof + sawtooth north lights)
    b_ing3 = _hero(gt, "Ingenieurwissenschaften III")
    if b_ing3:
        hero_ids.add(b_ing3["id"])
        ip = clean_simple_poly(scene, b_ing3["_poly"], bbox, margin=0.55, max_pts=26, protect_pad=0.15)
        if len(ip) >= 4:
            add_henschel_brick_hall(scene, "ks025_ing3_hall", ip, height_m=14.2,
                                    sign_mat="ShopSign_ks025_ing3de", sawtooth=True, factory_bands=True, bay_len=6.4)

    # Hero: Giesshaus historic copper-dome foundry (full equivalent radius 9.1 m matching footprint)
    b_giess = _hero(gt, "Giesshaus")
    if b_giess:
        hero_ids.add(b_giess["id"])
        add_giesshaus_dome(scene, b_giess["cx"], b_giess["cz"], radius=9.1, wall_h=7.2)

    # Hero: IT Servicecentrum
    b_it = _hero(gt, "IT Servicecentrum")
    if b_it:
        hero_ids.add(b_it["id"])
        itp = clean_simple_poly(scene, b_it["_poly"], bbox, margin=0.55, max_pts=12, protect_pad=0.15)
        if len(itp) >= 4:
            add_glazed_hero_building(scene, "ks025_it_service", itp, height_m=10.1,
                                     wall_mat="UniPanelLightDE", glass_mat="UniGlassBlueDE",
                                     roof_mat="roof_metal_de", sign_mat="ShopSign_ks025_unikasselde",
                                     canopy_front=-1, bands=2)

    # Hero: Institut fuer Musik, Campus Carree, ING II, Verwaltung
    for sub, nm, hm, wm, rm, bs, mf, gl in [
        ("Institut fuer Musik", "ks025_musik", 16.3, "UniBrickPaleDE", "roof_slate_de", 3.8, 5, False),
        ("Campus Carree", "ks025_campus_carree", 24.9, "UniPanelWarmDE", "roof_metal_de", 3.5, 7, True),
        ("Ingenieurwissenschaften II", "ks025_ing2", 18.7, "UniPanelLightDE", "roof_metal_de", 3.6, 6, True),
        ("Zentrale Universitaetsverwaltung", "ks025_verwaltung", 7.0, "plaster_cream_de", "roof_slate_de", 3.5, 2, False),
    ]:
        bb_ = _hero(gt, sub)
        if bb_ and bb_["id"] not in hero_ids:
            hero_ids.add(bb_["id"])
            pp = clean_simple_poly(scene, bb_["_poly"], bbox, margin=0.55, max_pts=10, protect_pad=0.12)
            if len(pp) >= 3:
                if gl:
                    def _c(p):
                        for i in range(len(p)):
                            a, c = p[i], p[(i + 1) % len(p)]
                            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                                if scene.fsb.has_asphalt_pad(a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, pad=0.05):
                                    return False
                        return True
                    if _c(pp):
                        t_g = add_glazed_hero_building(scene, nm, pp, height_m=hm, wall_mat=wm, glass_mat="UniGlassBlueDE",
                                                       roof_mat=rm, canopy_front=-1, bands=max(2, mf // 2), add_sign=False)
                        if t_g and nm in ("ks025_campus_carree", "ks025_ing2"):
                            _gm, _gx, ccx, ccz = footprint_ground(scene, pp)
                            add_roof_plant_kit(scene, ccx, ccz, t_g - 0.14, mats_u="UniGlassDarkDE", mats_f="UniMullionAluDE",
                                               hvac_h=1.55, chimney_h=3.0, include_lantern=True)
                    else:
                        add_poly_building(scene, nm, pp, height_m=hm, wall_mat=wm, roof_mat=rm,
                                          floor_h=3.3, bay_spacing=bs, max_floors=mf)
                else:
                    add_poly_building(scene, nm, pp, height_m=hm, wall_mat=wm, roof_mat=rm,
                                      frame_mat="WhiteFrameDE", floor_h=3.3, bay_spacing=bs, max_floors=mf)

    # Hero: Henschelschornstein (moved to its true east sub-block, x = 7322.8)
    b_ch = _hero(gt, "Henschelschornstein")
    if b_ch:
        hero_ids.add(b_ch["id"])
        add_henschel_chimney(scene, b_ch["cx"], b_ch["cz"], height_m=30.0)

    # Campus east paving & landscaping
    add_campus_plaza_paving(scene, 7324.0, 7402.0, -7716.0, -7648.0, grid_step=8.0)
    add_campus_plaza_paving(scene, 7362.0, 7426.0, -7610.0, -7538.0, grid_step=8.0)
    add_campus_plaza_paving(scene, 7320.0, 7410.0, -7790.0, -7740.0, grid_step=7.5)
    # Cycle 4: stepped granite terrace walls + stairs on east campus slopes, Mensa ramp & Moenchebergstrasse
    for wpts, wh, wt, wpad, wstairs in [
        ([(7394.0, -7850.0), (7402.0, -7878.0), (7408.0, -7906.0)], 0.85, 0.52, 0.18, [(7401.0, -7878.0, -78.0), (7404.0, -7890.0, -78.0)]),
        ([(7423.0, -7860.0), (7423.0, -7820.0), (7423.0, -7786.0)], 0.82, 0.50, 0.18, [(7423.0, -7825.0, 90.0), (7423.0, -7794.0, 90.0)]),
        ([(7318.0, -7870.0), (7330.0, -7880.0), (7344.0, -7888.0), (7360.0, -7894.0)], 0.80, 0.50, 0.16, []),
        ([(7324.0, -7825.0), (7328.0, -7845.0), (7332.0, -7860.0), (7334.0, -7868.0)], 0.70, 0.46, 0.16, []),
        ([(7444.0, -7784.0), (7444.0, -7810.0)], 0.78, 0.50, 0.18, []),
        ([(7420.0, -7642.0), (7420.0, -7680.0)], 0.82, 0.50, 0.18, []),
    ]:
        add_stepped_terrace_wall(scene, wpts, height=wh, thickness=wt, mat_wall="TerraceStoneDE",
                                 mat_cap="TerraceCapDE", pad=wpad, add_stairs_at=wstairs)
    # Cycle 5: planted promenade strip, 2 off-street bays & 3 extra terraced walls
    add_planted_strip(scene, [(7360.0, -7750.0), (7388.0, -7750.0)], width=2.2, hedge_h=0.72, seed=389)
    add_offstreet_bay(scene, 7323.0, 7334.0, -7522.3, -7516.7)
    add_offstreet_bay(scene, 7387.0, 7398.0, -7516.3, -7510.7)
    add_stepped_terrace_wall(scene, [(7370.0, -7754.0), (7390.0, -7754.0)], height=0.74,
                             thickness=0.48, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7380.0, -7754.0, 0.0)])
    add_stepped_terrace_wall(scene, [(7352.0, -8053.8), (7370.0, -8053.8)], height=0.74,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7361.0, -8053.8, 0.0)])
    add_stepped_terrace_wall(scene, [(7418.0, -8053.8), (7436.0, -8053.8)], height=0.72,
                             thickness=0.46, mat_wall="TerraceStoneDE", mat_cap="TerraceCapDE", pad=0.16,
                             add_stairs_at=[(7427.0, -8053.8, 0.0)])
    # Extra east campus bike racks, bollards, compact hedges
    add_bike_rack(scene, 7358.0, -7684.0, yaw_deg=0.0, hoops=6)
    for bx, bz in [(7334.0, -7714.0), (7376.0, -7714.0)]:
        add_bollard_safe(scene, bx, bz, style="urban_bollard")
    for h_pts, sd, hh in [
        ([(7356.0, -7511.0), (7346.0, -7501.0)], 371, 1.05),
        ([(7393.0, -7650.0), (7387.0, -7627.0)], 372, 1.08),
        ([(7317.0, -7850.0), (7317.0, -7830.0)], 373, 1.08),
    ]:
        add_hedge_compact(scene, h_pts, height=hh, width=0.74, seed=sd)
    for bx, bz, yaw in [(7318.0, -7700.0, 90.0), (7342.0, -7702.0, 90.0), (7394.0, -7712.0, 20.0), (7380.0, -7566.0, 175.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw)
    for px, pz in [(7322.0, -7676.0), (7352.0, -7698.0), (7404.0, -7684.0), (7378.0, -7576.0), (7356.0, -7730.0)]:
        add_planter_safe(scene, px, pz, seed=int((px * 7 + pz * 13)) & 0xFFFF)
    add_bike_rack(scene, 7338.0, -7720.0, yaw_deg=0.0, hoops=6)
    add_bike_rack(scene, 7390.0, -7660.0, yaw_deg=90.0, hoops=6)
    for bx, bz in [(7322.0, -7684.0), (7354.0, -7682.0), (7392.0, -7672.0), (7378.0, -7588.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post")
    for lx, lz in [(7326.0, -7668.0), (7368.0, -7668.0), (7408.0, -7652.0), (7392.0, -7568.0), (7356.0, -7732.0)]:
        add_lamp_safe(scene, lx, lz, height=8.2)
    for i in range(42):
        tx = rng.uniform(7322.0, 7444.0)
        tz = rng.uniform(-8052.0, -7495.0)
        sp = ("linden", "oak", "birch")[i % 3]
        add_tree_safe(scene, tx, tz, species=sp, scale=rng.uniform(0.82, 1.08), yaw_deg=rng.uniform(0, 360))

    for idx, b in enumerate([x for x in gt["buildings"] if block_of_bld(x["cx"], x["cz"]) == "5" and x["id"] not in hero_ids]):
        add_standard_building(scene, b, bbox, idx, contained,
                              shop_info=shop_hosts.get(b["id"]), balcony_bays=balconies_for(5, b))

    glb_path = os.path.join(LANDMARKS_DIR, f"{sid}.glb")
    _ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
    print(f"[{sid}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('triangles')} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} trees={len(scene.tree_instances)} errs={rep.get('errors')}")
    extra = [{"minX": 7315.0, "maxX": 7449.75, "minZ": -8059.75, "maxZ": -7480.25}]
    return {"scene": scene, "id": sid, "name": "KS-025 East Henschel Hall (ING III), Giesshaus & Campus Carree", "glb": glb_path,
            "report": rep, "extra_masks": extra}


# ==============================================================================
# 7. Main
# ==============================================================================

def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    contained = contained_id_set(gt)
    init_bld_polys(gt)
    compute_street_tiers(gt)
    print(f"[KS-025] {len(gt['buildings'])} matched buildings; {len(contained)} contained duplicates filtered; "
          f"rich street facades={len(RICH_BLDS)}, generic shopfronts={len(GEN_SHOPS)}")

    specs = []
    builders = (build_block_1a, build_block_1b, build_block_2a, build_block_2b,
                build_block_3, build_block_4, build_block_5)
    for builder in builders:
        spec = builder(gt, contained, bbox)
        if not spec["report"].get("ok", False):
            print(f"[WARN] {spec['id']} verify issues: {spec['report'].get('errors')}")
        specs.append(spec)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"]["existing_landmark_ids"])
    print("[KS-025] Registered:", {k: (len(v) if isinstance(v, list) else v) for k, v in res.items()
                                   if k in ("registered", "count", "total_entries", "superseded", "registered_ids", "total_masks")})
    # Save manifest summary
    import json
    summary = {
        "sector_id": SECTOR_ID,
        "cycle": 5,
        "glbs": [{
            "id": s["id"], "glb": s["glb"],
            "ok": s["report"].get("ok"),
            "size_mib": s["report"].get("size_mib"),
            "tris": s["report"].get("triangles"),
            "verts": s["report"].get("vertices"),
            "road_hits": s["report"].get("road_hits"),
            "max_levitation_m": s["report"].get("max_levitation_m"),
            "wheel_sink_m": s["report"].get("wheel_sink_m"),
            "trees": len(s["scene"].tree_instances),
            "buildings": len(s["scene"].building_records),
        } for s in specs],
    }
    with open(os.path.join(BUILD_DIR, "cycle5_build_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("[KS-025] Summary saved.")


if __name__ == "__main__":
    main()
