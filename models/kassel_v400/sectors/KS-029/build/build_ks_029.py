#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-029 -- Park Schoenfeld Nord / Teichwiesen (Tier 2, Vorderer Westen) Cycle 2 Builder.

7 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  ks029_b1_sw_kreuzkirche  : Kreuzkirche hero (octagonal ribbed copper dome, lucarnes,
                             rose oculus, 5-spire 43.6m tower, 4 clocks, gothic windows),
                             Luisenschule, Staatliches Schulamt, Kindergarten, Gruenderzeit
                             perimeter blocks, church plaza ring, Park Schoenfeld paths/grass/trees.
  ks029_b2_sw_uni_campus   : Universitaet Kassel campus relation wings (6 new wings) +
                             Ingenieurschule + modern pavilions, Murhardstrasse/Universitaet
                             grass-track tram stop (platforms, shelters, NVV pylons, H signs),
                             Allee grass median, steel rails, catenary masts/wires, curbs/sidewalks.
  ks029_b3_s_luisen        : 46 Gruenderzeit + mixed blocks along Luisenstrasse / Koenigstor,
                             F.W. Breithaupt, Allee corridor, lindens/benches/planters.
  ks029_b4_n_koenigstor    : 34 blocks incl. commercial glass centre & 21.3m block, Allee corridor.
  ks029_b5_n_sporthalle    : Sporthalle am Koenigstor bespoke upgrade + school block + 31 buildings.
  ks029_b6_s_wissenzentrum : 30 blocks incl. CESR / ITeG university + Allee corridor.
  ks029_b7_e_awo_schools   : 51 buildings incl. AWO Nordhessen, schools, offices, Allee corridor.

Custom SOF0 baseline JPEG atlases (window atlas 2x2, gothic windows, clock, rose window,
shop bay, grass, gravel) replace expensive 3D window bars with textured facade quads.
Strictly ASCII / English (zero Cyrillic). No baked 3D trees (native tree_*_lod1.glb only).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
from mapkit import MapScene, furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-029"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-029"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

TILES = [[409, 386], [409, 387], [410, 386], [410, 387], [411, 386], [411, 387]]
BBOX = (4950.0, 5600.0, -6840.0, -6480.0)
ANCHOR_XZ = (5275.0, -6660.0)
SUPERSEDES = []

OLD_GLBS = [
    "ks029_sw_kreuzkirche_university.glb",
    "ks029_se_university_allee.glb",
    "ks029_nw_sporthalle_koenigstor.glb",
    "ks029_ne_koenigstor_nord.glb",
]

CELLS = {
    "b1": {"glb": "ks029_b1_sw_kreuzkirche", "name": "KS-029 SW Kreuzkirche & Park Schoenfeld", "rect": (4950.5, 5125.0, -6839.5, -6650.0)},
    "b2": {"glb": "ks029_b2_sw_uni_campus", "name": "KS-029 SW University Campus & Allee West", "rect": (4950.5, 5125.0, -6650.0, -6480.5)},
    "b3": {"glb": "ks029_b3_s_luisen", "name": "KS-029 S Luisenstrasse & Breithaupt", "rect": (5125.0, 5320.0, -6650.0, -6480.5)},
    "b4": {"glb": "ks029_b4_n_koenigstor", "name": "KS-029 N Koenigstor Commercial Blocks", "rect": (5125.0, 5320.0, -6839.5, -6650.0)},
    "b5": {"glb": "ks029_b5_n_sporthalle", "name": "KS-029 N Sporthalle & School", "rect": (5320.0, 5470.0, -6839.5, -6650.0)},
    "b6": {"glb": "ks029_b6_s_wissenzentrum", "name": "KS-029 S Campus ITeG CESR", "rect": (5320.0, 5470.0, -6650.0, -6480.5)},
    "b7": {"glb": "ks029_b7_e_awo_schools", "name": "KS-029 E AWO Schools & Hermannstrasse", "rect": (5470.0, 5599.5, -6839.5, -6480.5)},
}

TEX_FILES = {
    "ShopSign_WinAtlasDE": "winatlas_2x2.jpg",
    "ShopSign_ModernWinDE": "modernwin_atlas.jpg",
    "ShopSign_GothicWinDE": "gothicwin.jpg",
    "ShopSign_ChurchClockDE": "clock.jpg",
    "ShopSign_ChurchRoseDE": "rose.jpg",
    "ShopSign_ShopBayDE": "shopbay.jpg",
    "ShopSign_GrassDE": "grass_tile.jpg",
    "ShopSign_GravelDE": "gravel_tile.jpg",
    "ShopSign_PondWaterDE": "pond_water.jpg",
}

# Cycle 5: lightweight 512px single-image PBR overrides to recover B3/B6/B7 texture quality
# from 68/384 to 78/512+ while keeping every GLB <= 2.18 MiB.
LITE_PBR_OVERRIDES = {
    "brick_red_de": ("brick_red_lite.jpg", 0.84, 0.0, 0.22),
    "roof_clay_de": ("roof_clay_lite.jpg", 0.80, 0.0, 0.22),
    "roof_slate_de": ("roof_slate_lite.jpg", 0.70, 0.04, 0.26),
    "concrete_conc": ("concrete_lite.jpg", 0.86, 0.0, 0.22),
}

MODERN_WIN_ATLAS_PATH = os.path.join(BUILD_DIR, "modernwin_atlas.jpg")
SIGN_ATLAS_PATH = os.path.join(BUILD_DIR, "signs_atlas.jpg")
GLASS_ATLAS_PATH = os.path.join(BUILD_DIR, "glass_atlas.jpg")
SIGN_ATLAS_COLS = 4
SIGN_ATLAS_ROWS = 9
SIGN_UV_BY_LABEL: dict[str, tuple[float, float, float, float]] = {}
# 2x2 clean glass interior-variation atlas tiles: (u0, v0, u1, v1)
GLASS_TILES = [
    (0.01, 0.51, 0.49, 0.99),  # cool reflective sky / dark room
    (0.51, 0.51, 0.99, 0.99),  # warm lit interior & curtains
    (0.01, 0.01, 0.49, 0.49),  # venetian blind slats
    (0.51, 0.01, 0.99, 0.49),  # deep teal glass / sky reflection
]

# 2x2 window atlas tile UVs: (uL, vBottom, uRight, vTop)
# row0 top: tile0 Gruenderzeit white casement | tile1 tall sash + blind
# row1 bottom: tile2 institutional 3x2 atelier | tile3 modern ribbon + spandrel
TILE_UV = [
    (0.0, 0.5, 0.5, 1.0),
    (0.5, 0.5, 1.0, 1.0),
    (0.0, 0.0, 0.5, 0.5),
    (0.5, 0.0, 1.0, 0.5),
]
SIGN_LABELS = [
    "BACKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS", "CAFE",
    "KONDITOREI", "MODEHAUS", "DROGERIE", "BANK", "RESTAURANT", "SPORT",
    "STUDIO", "BUCHHANDLUNG", "WEINHANDLUNG", "JUWELIER", "REISEBUERO",
    "ORTHOPAEDIE", "PHYSIO", "FOTOSTUDIO", "KREUZKIRCHE", "STAATLICHES SCHULAMT",
    "LUISENSCHULE", "UNI KASSEL", "SPORTHALLE KOENIGSTOR", "AWO NORDHESSEN",
    "BREITHAUPT & SOHN", "CESR", "ITeG", "VW ZENTRUM KASSEL", "GRAND SPA",
    "NOAHS KUECHE", "TIERBESTATTUNG", "PARK SCHOENFELD", "HOTEL",
]


def _ensure_sign_and_glass_atlases():
    """Generate shared 512x256 baseline-SOF0 PIL atlases for all fascia signs + interior glass panes."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:
        print("  [warn] PIL unavailable for atlases:", exc)
        return
    # ---- 1) Shared shop/hotel/landmark signage atlas (4 cols x 9 rows = 36 cells, 128x28.4 px) ----
    W, H = 512, 256
    cw, ch_cell = W // SIGN_ATLAS_COLS, H / float(SIGN_ATLAS_ROWS)
    font_cands = (
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    )
    font_path = next((p for p in font_cands if os.path.exists(p)), None)
    im = Image.new("RGB", (W, H), (26, 34, 42))
    dr = ImageDraw.Draw(im)
    SIGN_UV_BY_LABEL.clear()
    for i, lbl in enumerate(SIGN_LABELS):
        row = i // SIGN_ATLAS_COLS
        col = i % SIGN_ATLAS_COLS
        bg, fg = SIGN_COLORS.get(lbl, ((30, 46, 62), (248, 246, 240)))
        x0 = int(round(col * cw))
        x1 = int(round((col + 1) * cw)) - 1
        y0 = int(round(row * ch_cell))
        y1 = int(round((row + 1) * ch_cell)) - 1
        dr.rectangle([x0, y0, x1, y1], fill=bg, outline=(232, 224, 202), width=1)
        dr.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=fg, width=1)
        # fit text width inside cell
        fsize = 17
        font = None
        while fsize >= 8:
            if font_path:
                f_try = ImageFont.truetype(font_path, fsize)
            else:
                f_try = ImageFont.load_default()
            bb = dr.textbbox((0, 0), lbl, font=f_try)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= (x1 - x0 - 10):
                font = f_try
                break
            fsize -= 1
        if font is None:
            font = ImageFont.truetype(font_path, 9) if font_path else ImageFont.load_default()
        bb = dr.textbbox((0, 0), lbl, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = x0 + ((x1 - x0) - tw) * 0.5 - bb[0]
        ty = y0 + ((y1 - y0) - th) * 0.5 - bb[1]
        dr.text((tx, ty), lbl, fill=fg, font=font)
        # UV rect (v0 bottom, v1 top)
        u0 = (x0 + 0.6) / float(W)
        u1 = (x1 - 0.6) / float(W)
        v_top = 1.0 - (y0 + 0.4) / float(H)
        v_bot = 1.0 - (y1 - 0.4) / float(H)
        SIGN_UV_BY_LABEL[lbl] = (u0, v_bot, u1, v_top)
    im.save(SIGN_ATLAS_PATH, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=2)

    # ---- 2) Clean 4-variant glass pane atlas for interior depth variation ----
    GW, GH = 512, 256
    tw, th = 256, 128
    arr = np.zeros((GH, GW, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    u_n = xx / float(tw - 1)
    v_n = yy / float(th - 1)  # 0 top .. 1 bottom

    def make_tile(kind):
        out = np.zeros((th, tw, 3), dtype=np.float32)
        if kind == 0:
            # Cool sky-reflective glass over dim room
            sky = np.clip(1.0 - v_n * 1.15, 0.0, 1.0)
            out[..., 0] = 34 + 58 * sky + 16 * np.sin(u_n * 6.0) * (1 - v_n)
            out[..., 1] = 54 + 72 * sky + 14 * np.sin(u_n * 4.0)
            out[..., 2] = 72 + 88 * sky + 10 * np.cos(v_n * 5.0)
            # soft curtain drape on left/right
            drape = np.exp(-((u_n - 0.12) / 0.09) ** 2) + np.exp(-((u_n - 0.88) / 0.09) ** 2)
            out += drape[..., None] * np.array([24, 22, 18], dtype=np.float32)
            # faint interior sill/shelf horizon
            shelf = np.exp(-((v_n - 0.72) / 0.06) ** 2)
            out += shelf[..., None] * np.array([16, 18, 22], dtype=np.float32)
        elif kind == 1:
            # Warm lit room interior with curtains and ceiling glow
            glow = np.exp(-(((u_n - 0.5) / 0.42) ** 2 + ((v_n - 0.34) / 0.36) ** 2))
            out[..., 0] = 42 + 148 * glow
            out[..., 1] = 38 + 122 * glow
            out[..., 2] = 34 + 78 * glow
            fold = 0.5 + 0.5 * np.sin(u_n * 28.0)
            curtain = np.clip((np.abs(u_n - 0.5) - 0.26) / 0.24, 0.0, 1.0)
            out += (curtain * (0.75 + 0.25 * fold))[..., None] * np.array([105, 96, 82], dtype=np.float32) * 0.55
            out = out * (1.0 - 0.28 * np.clip((v_n - 0.65) / 0.35, 0.0, 1.0))[..., None]
        elif kind == 2:
            # Venetian blind slats over cooler dark interior
            slat = 0.5 + 0.5 * np.sin(v_n * math.pi * 26.0)
            base = np.zeros((th, tw, 3), dtype=np.float32)
            base[..., 0] = 92 + 42 * slat
            base[..., 1] = 99 + 44 * slat
            base[..., 2] = 108 + 46 * slat
            # blind raised slightly at bottom
            raised = np.clip((v_n - 0.74) / 0.22, 0.0, 1.0)
            dark = np.array([26, 38, 48], dtype=np.float32)
            out = base * (1.0 - raised[..., None] * 0.72) + dark * (raised[..., None] * 0.72)
            # vertical cords
            cord = np.exp(-((u_n - 0.33) / 0.012) ** 2) + np.exp(-((u_n - 0.67) / 0.012) ** 2)
            out -= cord[..., None] * 32.0
        else:
            # Deep teal reflective glass with faint interior depth & light reflection
            grad = np.clip(0.25 + 0.75 * (1.0 - v_n), 0.0, 1.0)
            diag = np.clip((u_n * 0.7 + (1 - v_n) * 0.5) - 0.35, 0.0, 1.0)
            out[..., 0] = 22 + 36 * grad + 24 * diag
            out[..., 1] = 42 + 54 * grad + 32 * diag
            out[..., 2] = 58 + 68 * grad + 36 * diag
            # subtle interior lamp spot + desk silhouette
            lamp = np.exp(-(((u_n - 0.72) / 0.09) ** 2 + ((v_n - 0.42) / 0.11) ** 2))
            out += lamp[..., None] * np.array([65, 58, 38], dtype=np.float32)
            desk = (v_n > 0.72) & (v_n < 0.78) & (u_n > 0.28) & (u_n < 0.82)
            out[desk] *= 0.62
        # dark glazing gasket border
        bw = 4
        out[:bw, :, :] *= 0.35
        out[-bw:, :, :] *= 0.30
        out[:, :bw, :] *= 0.38
        out[:, -bw:, :] *= 0.38
        return out

    tiles = [make_tile(0), make_tile(1), make_tile(2), make_tile(3)]
    arr[0:th, 0:tw] = tiles[0]
    arr[0:th, tw:2 * tw] = tiles[1]
    arr[th:2 * th, 0:tw] = tiles[2]
    arr[th:2 * th, tw:2 * tw] = tiles[3]
    gim = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    gim.save(GLASS_ATLAS_PATH, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=2)

    # ---- 3) Modern 2x2 ribbon+spandrel window atlas with 4 glass interior variants ----
    mw, mh = 512, 256
    marr = np.zeros((mh, mw, 3), dtype=np.float32)
    for ti in range(4):
        g = make_tile(ti)  # 128 tall
        bay = np.zeros((128, 256, 3), dtype=np.float32)
        # full-width modern bay: glass pane + slim aluminum mullion + spandrel band at bottom
        bay[:, :, :] = g
        # horizontal transom & bottom spandrel panel band (dark bronze-grey)
        bay[100:128, :, :] = np.array([44, 48, 54], dtype=np.float32)
        bay[100:104, :, :] = np.array([182, 186, 190], dtype=np.float32)  # bright transom edge
        bay[124:128, :, :] = np.array([120, 124, 128], dtype=np.float32)  # bottom sill frame
        bay[:, 0:5, :] = np.array([168, 172, 176], dtype=np.float32)
        bay[:, 251:256, :] = np.array([168, 172, 176], dtype=np.float32)
        bay[0:4, :, :] = np.array([156, 160, 164], dtype=np.float32)
        # slim center mullion
        bay[:, 125:131, :] = np.array([158, 162, 166], dtype=np.float32)
        r0, c0 = (0 if ti < 2 else 128), (0 if ti % 2 == 0 else 256)
        marr[r0:r0 + 128, c0:c0 + 256] = bay
    mim = Image.fromarray(np.clip(marr, 0, 255).astype(np.uint8), mode="RGB")
    mim.save(MODERN_WIN_ATLAS_PATH, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=2)
SIGN_COLORS = {
    "KREUZKIRCHE": ((58, 48, 36), (246, 238, 216)),
    "STAATLICHES SCHULAMT": ((32, 56, 96), (248, 250, 252)),
    "LUISENSCHULE": ((36, 74, 54), (250, 252, 248)),
    "UNI KASSEL": ((24, 42, 72), (250, 250, 252)),
    "SPORTHALLE KOENIGSTOR": ((34, 60, 108), (248, 250, 252)),
    "AWO NORDHESSEN": ((168, 30, 36), (252, 250, 248)),
    "BREITHAUPT & SOHN": ((44, 48, 54), (246, 246, 244)),
    "CESR": ((20, 76, 92), (250, 252, 252)),
    "ITeG": ((30, 66, 112), (250, 252, 252)),
    "GRAND SPA": ((74, 36, 82), (250, 240, 250)),
    "NOAHS KUECHE": ((112, 42, 26), (252, 246, 236)),
    "PARK SCHOENFELD": ((28, 62, 36), (248, 244, 226)),
    "HOTEL": ((76, 28, 32), (248, 244, 232)),
}

# 2-volume alley-split footprints (strictly clear of live GM_ASPHALT at pad>=0.42)
# for the 5 buildings skipped in Cycle 2 due to narrow asphalt lanes cutting their polygons.
SPLIT_VOLS = {
    "Building_DEHE06180000tmTu": [(5179.80, 5184.40, -6575.40, -6569.90), (5184.60, 5189.40, -6575.20, -6570.20)],
    "way/144929337": [(5423.60, 5433.30, -6657.40, -6637.50), (5403.84, 5417.06, -6644.46, -6639.24)],
    "Building_DEHE06180000xcNw": [(5400.60, 5403.50, -6649.50, -6644.90), (5400.60, 5403.50, -6644.70, -6639.90)],
    "way/188822742": [(5513.92, 5520.08, -6821.48, -6809.12), (5525.10, 5531.20, -6820.90, -6808.50)],
    "way/1357802223": [(5551.92, 5567.08, -6829.68, -6817.32), (5567.80, 5571.00, -6820.30, -6815.90)],
}
# Relation-member parts whose 64-pt / edge polygons duplicate relation/18205531 (hotel);
# replaced by bespoke multi-wing hotel courtyard ensemble.
HOTEL_SKIP_IDS = {
    "Building_DEHE06180000xcMQ", "Building_DEHE06180000xcMB",
    "Building_DEHE06180000xcMW", "Building_DEHE06180000xcc0",
}
HOTEL_FRONT_IDS = {
    "Building_DEHE06180000xci0", "Building_DEHE06180000xcMG", "Building_DEHE06180000xcNr",
    "Building_DEHE06180000xcML", "Building_DEHE06180000xc8u", "Building_DEHE06180000xc8k",
    "Building_DEHE06180000xci8", "Building_DEHE06180000xcMN", "Building_DEHE06180000xcMJ",
}
# Deduplicated relation-part members: keep the highest-area representative per shared polygon
POLY_SKIP_IDS: set[str] = set()

PLACED_TREES: list[tuple[float, float]] = []
PLACED_PROPS: list[tuple[float, float]] = []
BLD_POLYS_ALL: list[list[tuple[float, float]]] = []


# ==============================================================================
# Small math / polygon helpers
# ==============================================================================
def signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    return list(reversed(pts)) if signed_area(pts) > 0 else list(pts)


def shrink(pts, f):
    cx, cz = centroid(pts)
    return [(cx + (p[0] - cx) * f, cz + (p[1] - cz) * f) for p in pts]


def clean_poly(pts, eps=0.45, max_pts=10):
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


def clip_rect(poly, rect):
    x0, x1, z0, z1 = rect

    def ce(pts, inside, inter):
        out = []
        if not pts:
            return out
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
            prev = cur
            pin = cin
        return out

    pts = [(float(p[0]), float(p[1])) for p in poly]
    ix = lambda x: (lambda a, b: (x, a[1] + (b[1] - a[1]) * (x - a[0]) / ((b[0] - a[0]) or 1e-9)))
    iz = lambda z: (lambda a, b: (a[0] + (b[0] - a[0]) * (z - a[1]) / ((b[1] - a[1]) or 1e-9), z))
    pts = ce(pts, lambda p: p[0] >= x0, ix(x0))
    pts = ce(pts, lambda p: p[0] <= x1, ix(x1))
    pts = ce(pts, lambda p: p[1] >= z0, iz(z0))
    pts = ce(pts, lambda p: p[1] <= z1, iz(z1))
    return pts


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def rect_corners(cx, cz, L, W, yaw_deg=0.0):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + u * ca - v * sa, cz + u * sa + v * ca)
            for u, v in ((-L * 0.5, -W * 0.5), (L * 0.5, -W * 0.5), (L * 0.5, W * 0.5), (-L * 0.5, W * 0.5))]


def clear_poly(scene, pts, pad=0.38, grid=True):
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(2, int(math.ceil(seg / 0.55)))
        for k in range(ns + 1):
            x = a[0] + (b[0] - a[0]) * k / ns
            z = a[1] + (b[1] - a[1]) * k / ns
            if scene.fsb.has_asphalt_pad(x, z, pad=pad):
                return False
    if grid:
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        gpad = min(pad, 0.22)
        for gx in range(4):
            px = x0 + (x1 - x0) * (gx + 0.5) / 4.0
            for gz in range(4):
                pz = z0 + (z1 - z0) * (gz + 0.5) / 4.0
                if point_in_poly(px, pz, pts) and scene.fsb.has_asphalt_pad(px, pz, pad=gpad):
                    return False
    return True


def clear_rect_check(scene, x0, x1, z0, z1, pad=0.35):
    pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return clear_poly(scene, pts, pad=pad, grid=False)


# ==============================================================================
# Materials
# ==============================================================================
def _install_lite_pbr_overrides(mb):
    """Replace heavy 3-map Poly Haven PBR sets with lightweight 512px baseline-SOF0 tiles
    for brick_red_de / roof_clay_de / roof_slate_de / concrete_conc, recovering
    texture quality from 68/384 to 78-84/512 under the 2.18-2.20 MiB Tier-2 budget."""
    if getattr(mb, "_ks029_lite_wrapped", False):
        return
    orig_get = mb.get

    def _lite_get(name):
        import bpy
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        spec = LITE_PBR_OVERRIDES.get(name)
        if spec is not None:
            fn, rough, metal, sp = spec
            path = os.path.join(BUILD_DIR, fn)
            if os.path.exists(path):
                mat = bpy.data.materials.new(name=name)
                mat.use_nodes = True
                nt = mat.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Roughness"].default_value = float(rough)
                bsdf.inputs["Metallic"].default_value = float(metal)
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = float(sp)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                if "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = bpy.data.images.load(path, check_existing=True)
                tex.image.colorspace_settings.name = "sRGB"
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                mb._blender_mats[name] = name
                return mat
        return orig_get(name)

    mb.get = _lite_get
    mb._ks029_lite_wrapped = True


def register_materials(scene):
    _ensure_sign_and_glass_atlases()
    mb = scene.mat_bank
    _install_lite_pbr_overrides(mb)
    try:
        mb.ensure_procedural_textures()
    except Exception as exc:
        print("  [warn] ensure_procedural_textures:", exc)
    for key, fn in TEX_FILES.items():
        p = os.path.join(BUILD_DIR, fn)
        if os.path.exists(p):
            mb._proc_files[key] = p
        else:
            print("  [warn] missing texture", p)
    if os.path.exists(SIGN_ATLAS_PATH):
        mb._proc_files["ShopSign_AtlasDE"] = SIGN_ATLAS_PATH
    if os.path.exists(GLASS_ATLAS_PATH):
        mb._proc_files["ShopSign_GlassAtlasDE"] = GLASS_ATLAS_PATH
    solids = [
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("ConcreteMidDE", (0.56, 0.56, 0.55), 0.88, 0.0, 0.20),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.42, 0.08, 0.07), 0.50, 0.35, 0.30),
        ("ChurchSandstoneDE", (0.70, 0.61, 0.46), 0.86, 0.02, 0.18),
        ("ChurchSlateDE", (0.20, 0.22, 0.25), 0.72, 0.08, 0.28),
        ("LouverSlateDE", (0.10, 0.11, 0.13), 0.70, 0.10, 0.26),
        ("CopperPatinaDE", (0.24, 0.44, 0.37), 0.58, 0.30, 0.32),
        ("ChurchCopperDarkDE", (0.14, 0.22, 0.19), 0.56, 0.38, 0.30),
        ("ChurchTrimStoneDE", (0.78, 0.70, 0.55), 0.86, 0.0, 0.18),
        ("ChurchPlinthStoneDE", (0.48, 0.44, 0.38), 0.90, 0.0, 0.15),
        ("CatenaryMastDE", (0.12, 0.14, 0.16), 0.46, 0.65, 0.36),
        ("CatenaryWireDE", (0.195, 0.22, 0.25), 0.28, 0.78, 0.52),
        ("CatenaryInsulDE", (0.88, 0.86, 0.80), 0.34, 0.08, 0.44),
        ("RailSteelDE", (0.40, 0.42, 0.44), 0.36, 0.85, 0.50),
        ("TactileYellowDE", (0.86, 0.66, 0.05), 0.76, 0.0, 0.20),
        ("PlazaGraniteDE", (0.64, 0.62, 0.58), 0.84, 0.0, 0.20),
        ("GlassCurtainDE", (0.13, 0.22, 0.30), 0.16, 0.32, 0.65),
        ("GlassRailDE", (0.24, 0.38, 0.46), 0.16, 0.30, 0.62),
        ("BriseSoleilDE", (0.72, 0.73, 0.72), 0.52, 0.36, 0.32),
        ("DarkRecessDE", (0.075, 0.095, 0.125), 0.68, 0.06, 0.26),
        ("SandstoneSillDE", (0.70, 0.63, 0.51), 0.86, 0.0, 0.18),
        ("SandstoneTrimDE", (0.81, 0.75, 0.63), 0.84, 0.0, 0.18),
        ("AwningRedDE", (0.62, 0.11, 0.09), 0.82, 0.0, 0.16),
        ("AwningGreenDE", (0.13, 0.35, 0.21), 0.82, 0.0, 0.16),
        ("AwningBlueDE", (0.13, 0.27, 0.48), 0.82, 0.0, 0.16),
        ("AwningCreamDE", (0.88, 0.83, 0.68), 0.84, 0.0, 0.16),
        ("BelfryBackDE", (0.07, 0.08, 0.10), 0.78, 0.05, 0.20),
        ("CopperPatinaLightDE", (0.29, 0.52, 0.44), 0.55, 0.32, 0.34),
        ("HotelCreamDE", (0.78, 0.72, 0.60), 0.82, 0.0, 0.20),
        ("ParkWoodDE", (0.44, 0.28, 0.15), 0.80, 0.02, 0.20),
        ("SandPlaygroundDE", (0.82, 0.74, 0.58), 0.92, 0.0, 0.14),
        ("NvvGreenDE", (0.04, 0.32, 0.20), 0.55, 0.05, 0.30),
        ("UniPanelWarmDE", (0.64, 0.56, 0.44), 0.80, 0.02, 0.20),
        ("UniPanelLightDE", (0.78, 0.77, 0.73), 0.74, 0.04, 0.22),
        ("BrassAccentDE", (0.68, 0.55, 0.26), 0.38, 0.75, 0.50),
        ("TrimStoneDE", (0.80, 0.77, 0.70), 0.84, 0.0, 0.20),
        ("DarkWoodDE", (0.20, 0.13, 0.08), 0.72, 0.0, 0.16),
        ("SolarBlueDE", (0.07, 0.12, 0.24), 0.24, 0.45, 0.45),
        ("RM_WhiteStripe", (0.86, 0.86, 0.84), 0.72, 0.0, 0.22),
        ("SpandrelBandDE", (0.30, 0.32, 0.35), 0.64, 0.18, 0.28),
        ("CarGlassDE", (0.05, 0.09, 0.13), 0.16, 0.35, 0.60),
        ("SedumGreenDE", (0.28, 0.42, 0.22), 0.92, 0.0, 0.14),
        ("SedumDarkDE", (0.20, 0.32, 0.16), 0.95, 0.0, 0.12),
        ("EvBlueDE", (0.07, 0.32, 0.68), 0.40, 0.25, 0.35),
        ("CattailBrownDE", (0.34, 0.22, 0.12), 0.88, 0.0, 0.16),
        # Cycle 7: aged/cool plaster tint variants + weathering stain + yellow loading-bay decal
        ("PlasterCreamAgedDE", (0.80, 0.74, 0.60), 0.90, 0.0, 0.18),
        ("PlasterCreamCoolDE", (0.82, 0.82, 0.75), 0.88, 0.0, 0.20),
        ("PlasterOchreAgedDE", (0.70, 0.55, 0.33), 0.90, 0.0, 0.16),
        ("PlasterSageAgedDE", (0.58, 0.63, 0.54), 0.90, 0.0, 0.18),
        ("PlasterRoseAgedDE", (0.70, 0.56, 0.51), 0.90, 0.0, 0.18),
        ("PlasterStainDE", (0.54, 0.50, 0.43), 0.94, 0.0, 0.12),
        ("RM_BayYellowDE", (0.88, 0.70, 0.06), 0.76, 0.0, 0.20),
    ]
    for nm, rgb, rough, metal, spec in solids:
        try:
            mb.register_solid_mat(nm, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Shared atlas material keys (1 material for all 35 signs instead of 35 separate images!)
    scene._sign_keys = {lbl: "ShopSign_AtlasDE" for lbl in SIGN_LABELS}
    # Tune custom textured materials once Blender materials are created
    tunes = {
        "ShopSign_WinAtlasDE": (0.30, 0.08),
        "ShopSign_ModernWinDE": (0.20, 0.14),
        "ShopSign_GlassAtlasDE": (0.16, 0.20),
        "ShopSign_AtlasDE": (0.56, 0.04),
        "ShopSign_GothicWinDE": (0.30, 0.05),
        "ShopSign_ChurchClockDE": (0.48, 0.20),
        "ShopSign_ChurchRoseDE": (0.34, 0.05),
        "ShopSign_ShopBayDE": (0.14, 0.24),
        "ShopSign_GrassDE": (0.92, 0.0),
        "ShopSign_GravelDE": (0.90, 0.0),
        "ShopSign_PondWaterDE": (0.08, 0.18),
    }
    try:
        import bpy  # noqa: F401
        for nm, (rough, metal) in tunes.items():
            m = mb.get(nm)
            if m and m.use_nodes:
                for nd in m.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        nd.inputs["Roughness"].default_value = rough
                        nd.inputs["Metallic"].default_value = metal
    except Exception as exc:
        print("  [warn] tune mats:", exc)


def sgn(scene, label):
    if hasattr(scene, "_sign_keys") and label in scene._sign_keys:
        return scene._sign_keys[label]
    return "DarkMetalFrameDE"


# ==============================================================================
# World geometry helpers
# ==============================================================================
def emit_face_w(scene, pts_w, mat, exp_n, uvs=None, uv_scale=None, smooth=False):
    """Emit 3/4+ vertex face in world coords with forced outward/upward normal and UVs."""
    loc = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    orig = list(pts_w)

    def calc_normal(ls):
        a = ls[0]
        for i in range(1, len(ls) - 1):
            e1 = (ls[i][0] - a[0], ls[i][1] - a[1], ls[i][2] - a[2])
            e2 = (ls[i + 1][0] - a[0], ls[i + 1][1] - a[1], ls[i + 1][2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(nx) + abs(ny) + abs(nz) > 1e-9:
                return nx, ny, nz
        return 0.0, 0.0, 0.0

    nx, ny, nz = calc_normal(loc)
    en_l = (exp_n[0], -exp_n[2], exp_n[1])
    flipped = (nx * en_l[0] + ny * en_l[1] + nz * en_l[2] < 0.0)
    if flipped:
        loc = list(reversed(loc))
        orig = list(reversed(orig))
        if uvs is not None:
            uvs = list(reversed(uvs))
    if uvs is None:
        scale = float(uv_scale) if uv_scale else float(scene.mesh.uv_meters)
        if abs(exp_n[1]) > 0.72:
            uvs = [(p[0] / scale, p[2] / scale) for p in orig]
        else:
            tx, tz = -exp_n[2], exp_n[0]
            tl = math.hypot(tx, tz) or 1.0
            tx /= tl
            tz /= tl
            u0 = orig[0][0] * tx + orig[0][2] * tz
            uvs = [((p[0] * tx + p[2] * tz - u0) / scale, p[1] / scale) for p in orig]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_quad_w(scene, p0, p1, p2, p3, mat, exp_n, uvs=None, uv_scale=None, smooth=False):
    emit_face_w(scene, [p0, p1, p2, p3], mat, exp_n, uvs=uvs, uv_scale=uv_scale, smooth=smooth)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=2.5, skip_bottom=True):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_wcyl(scene, wx, wz, y0, y1, r, mat, segs=8, cap_top=True):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, float(r), mat, segs=segs, cap_top=cap_top)


def add_obox(scene, cx, cz, y0, y1, L, D, yaw_rad, mat, uv_scale=2.5, top_mat=None):
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    c = []
    for u, v in ((-L * 0.5, -D * 0.5), (L * 0.5, -D * 0.5), (L * 0.5, D * 0.5), (-L * 0.5, D * 0.5)):
        c.append((cx + u * ca - v * sa, cz + u * sa + v * ca))
    for i in range(4):
        a = c[i]
        b = c[(i + 1) % 4]
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz) or 1.0
        nx, nz = dz / ln, -dx / ln
        emit_face_w(scene, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])],
                    mat, (nx, 0.0, nz), uv_scale=uv_scale)
    emit_face_w(scene, [(c[0][0], y1, c[0][1]), (c[1][0], y1, c[1][1]), (c[2][0], y1, c[2][1]), (c[3][0], y1, c[3][1])],
                top_mat or mat, (0.0, 1.0, 0.0), uv_scale=uv_scale)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    emit_face_w(scene, [(cx_, ytop, cz_) for cx_, cz_ in corners_w], mat, (0, 1, 0), uv_scale=2.0)
    for i in range(4):
        a = corners_w[i]
        b = corners_w[(i + 1) % 4]
        ax_, az_ = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ax_, az_) or 1.0
        emit_face_w(scene, [(a[0], ybot, a[1]), (b[0], ybot, b[1]), (b[0], ytop, b[1]), (a[0], ytop, a[1])],
                    mat, (az_ / ln, 0.0, -ax_ / ln), uv_scale=2.0)


def fpt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def emit_facade_quad(scene, fr, u0, u1, y0, y1, mat, uvs=None, d=0.035, uv_scale=None):
    p0 = fpt(fr, u0, y0, d)
    p1 = fpt(fr, u1, y0, d)
    p2 = fpt(fr, u1, y1, d)
    p3 = fpt(fr, u0, y1, d)
    emit_face_w(scene, [p0, p1, p2, p3], mat, (fr["nx"], 0.0, fr["nz"]), uvs=uvs, uv_scale=uv_scale)


def wall_sign(scene, fr, label, y_c, w=5.2, d=0.09, u_c=None):
    if u_c is None:
        u_c = fr["L"] * 0.5
    h = min(1.35, w / 5.333)
    w = h * 5.333
    u0, u1 = u_c - w * 0.5, u_c + w * 0.5
    uv_rect = SIGN_UV_BY_LABEL.get(label)
    if uv_rect is None:
        u0l, v0b, u1r, v1t = 0.0, 0.0, 1.0, 1.0
    else:
        u0l, v0b, u1r, v1t = uv_rect
    emit_facade_quad(scene, fr, u0, u1, y_c - h * 0.5, y_c + h * 0.5, sgn(scene, label),
                     uvs=[(u0l, v0b), (u1r, v0b), (u1r, v1t), (u0l, v1t)], d=d)


def add_pitched_roof_rect(scene, cx, cz, L, W, yaw_deg, base_y, roof_h, roof_mat, gable_wall_mat=None, hip=False, ov=0.30):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v, y):
        return (cx + u * ca - v * sa, y, cz + u * sa + v * ca)

    lo = L * 0.5 + ov
    wo = W * 0.5 + ov
    eave = base_y
    ridge = base_y + roof_h
    uv_scale = 2.2
    if not hip:
        a_c = pt(-lo, -wo, eave)
        b_c = pt(lo, -wo, eave)
        c_c = pt(lo, wo, eave)
        d_c = pt(-lo, wo, eave)
        r0 = pt(-lo, 0.0, ridge)
        r1 = pt(lo, 0.0, ridge)
        emit_face_w(scene, [a_c, b_c, r1, r0], roof_mat, (sa, 1.2, -ca), uv_scale=uv_scale)
        emit_face_w(scene, [d_c, c_c, r1, r0], roof_mat, (-sa, 1.2, ca), uv_scale=uv_scale)
        wm = gable_wall_mat or roof_mat
        # gable triangles on wall plane ends (at +-L/2)
        for sgn_u in (-1.0, 1.0):
            u_e = sgn_u * L * 0.5
            p_a = pt(u_e, -W * 0.5, eave)
            p_b = pt(u_e, W * 0.5, eave)
            p_m = pt(u_e, 0.0, ridge)
            emit_face_w(scene, [p_a, p_b, p_m], wm, (sgn_u * ca, 0.25, sgn_u * sa), uv_scale=uv_scale)
    else:
        lr = max(0.8, L - W * 0.9) * 0.5
        a_c = pt(-lo, -wo, eave)
        b_c = pt(lo, -wo, eave)
        c_c = pt(lo, wo, eave)
        d_c = pt(-lo, wo, eave)
        r0 = pt(-lr, 0.0, ridge)
        r1 = pt(lr, 0.0, ridge)
        emit_face_w(scene, [a_c, b_c, r1, r0], roof_mat, (sa, 1.2, -ca), uv_scale=uv_scale)
        emit_face_w(scene, [d_c, c_c, r1, r0], roof_mat, (-sa, 1.2, ca), uv_scale=uv_scale)
        emit_face_w(scene, [a_c, d_c, r0], roof_mat, (-ca, 0.35, -sa), uv_scale=uv_scale)
        emit_face_w(scene, [b_c, c_c, r1], roof_mat, (ca, 0.35, sa), uv_scale=uv_scale)


# ==============================================================================
# Allee axis proximity + lightweight park/street props (vertex-budget friendly)
# ==============================================================================
def allee_z(x):
    """Approximate Wilhelmshoeher Allee tram centerline z(x) across sector."""
    return -6648.6 + 0.07415 * (x - 4950.0)


def facing_allee(fr, max_dist=58.0):
    p = fr["p0"]
    mid_u = 0.5 * fr["L"]
    mx = p[0] + fr["ux"] * mid_u
    mz = p[1] + fr["uz"] * mid_u
    dz = mz - allee_z(mx)
    if abs(dz) > max_dist or abs(dz) < 1.0:
        return False
    # normal pointing toward the Allee centerline
    toward = -1.0 if dz > 0 else 1.0
    return (fr["nz"] * toward) > 0.35


LUISEN_PTS = [
    (4955.4, -6785.2), (4973.1, -6781.6), (4997.2, -6776.9), (5028.3, -6770.6),
    (5046.1, -6767.1), (5077.4, -6761.0), (5087.5, -6759.0), (5099.2, -6756.7),
    (5112.1, -6759.9), (5150.3, -6770.8), (5184.7, -6780.5), (5189.2, -6781.8),
    (5211.8, -6788.4), (5256.8, -6801.6), (5271.8, -6806.8), (5279.2, -6817.2),
    (5289.8, -6811.5), (5298.2, -6810.8), (5319.6, -6809.3), (5333.2, -6808.3),
    (5391.6, -6804.0), (5408.4, -6802.8), (5413.6, -6802.4), (5418.7, -6802.1),
    (5425.9, -6780.4), (5427.4, -6772.9),
]


def facing_luisen(fr, max_dist=52.0):
    """True if facade faces Luisenstrasse (primary residential frontage in SW/S blocks)."""
    mx = fr["p0"][0] + fr["ux"] * (0.5 * fr["L"])
    mz = fr["p0"][1] + fr["uz"] * (0.5 * fr["L"])
    best_d = 999.0
    best_sx, best_sz = 0.0, 0.0
    for i in range(len(LUISEN_PTS) - 1):
        ax, az = LUISEN_PTS[i]
        bx, bz = LUISEN_PTS[i + 1]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((mx - ax) * dx + (mz - az) * dz) / (l2 if l2 > 1e-9 else 1.0)))
        qx, qz = ax + dx * t, az + dz * t
        d = math.hypot(mx - qx, mz - qz)
        if d < best_d:
            best_d = d
            best_sx, best_sz = mx - qx, mz - qz
    if best_d > max_dist or best_d < 1.0:
        return False
    ln = math.hypot(best_sx, best_sz) or 1.0
    return (fr["nx"] * best_sx + fr["nz"] * best_sz) / ln > 0.40


def corridor_face(fr, max_dist=58.0):
    """True for primary urban frontage faces (Wilhelmshoeher Allee or Luisenstrasse)."""
    return facing_allee(fr, max_dist=max_dist) or facing_luisen(fr, max_dist=min(max_dist, 52.0))


def corridor_face_deep(fr):
    """Strict frontage check for deep recessed apertures (Allee <= 52m / Luisen <= 38m)."""
    if facing_allee(fr, max_dist=52.0):
        return True
    return facing_luisen(fr, max_dist=38.0)


def add_bollard_lite(scene, wx, wz, yaw_deg=0.0, gy=None):
    """Lean grounded German StVO drop-post: dark base collar + steel post + white/red band."""
    if gy is None:
        gy = float(scene.ground_y(wx, wz))
    add_wcyl(scene, wx, wz, gy - 0.18, gy + 0.90, 0.052, "CatenaryMastDE", segs=6, cap_top=True)
    add_wcyl(scene, wx, wz, gy + 0.58, gy + 0.74, 0.058, "RM_WhiteStripe", segs=6, cap_top=False)
    add_wcyl(scene, wx, wz, gy + 0.74, gy + 0.82, 0.058, "AwningRedDE", segs=6, cap_top=False)


def add_planter_lite(scene, wx, wz, seed_v=1, gy=None):
    """Lean grounded hexagonal concrete planter (6 wall facets + soil cap + shrub foliage block)."""
    if gy is None:
        gy = float(scene.ground_y(wx, wz))
    R = 0.72
    h = 0.56
    for k in range(6):
        a0 = math.tau * k / 6.0 + math.radians(30.0)
        a1 = math.tau * (k + 1) / 6.0 + math.radians(30.0)
        p0 = (wx + R * math.cos(a0), wz + R * math.sin(a0))
        p1 = (wx + R * math.cos(a1), wz + R * math.sin(a1))
        am = 0.5 * (a0 + a1)
        n_ = (math.cos(am), 0.0, math.sin(am))
        emit_face_w(scene, [(p0[0], gy - 0.20, p0[1]), (p1[0], gy - 0.20, p1[1]),
                            (p1[0], gy + h, p1[1]), (p0[0], gy + h, p0[1])],
                    "concrete_conc", n_, uv_scale=1.5)
        # rim top facet
        p0i = (wx + (R - 0.10) * math.cos(a0), wz + (R - 0.10) * math.sin(a0))
        p1i = (wx + (R - 0.10) * math.cos(a1), wz + (R - 0.10) * math.sin(a1))
        emit_face_w(scene, [(p0[0], gy + h, p0[1]), (p1[0], gy + h, p1[1]),
                            (p1i[0], gy + h, p1i[1]), (p0i[0], gy + h, p0i[1])],
                    "PlazaGraniteDE", (0.0, 1.0, 0.0), uv_scale=1.5)
    # dark soil center cap + leafy shrub cluster (2 crossed botanical cards + low dark core)
    add_world_box(scene, wx - 0.50, gy + h - 0.06, wz - 0.50, wx + 0.50, gy + h + 0.02, wz + 0.50, "plinth_dark_de", uv_scale=1.5)
    rng = random.Random(int(seed_v) * 17 + 3)
    for kk in range(2):
        ang = rng.uniform(0, math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        cx_, cy_, cz_ = wx, gy + h + 0.34, wz
        hw = 0.58
        hh = 0.42
        pts = [(cx_ - ca * hw - (-sa) * hh * 0.6, cy_ + hh * 0.55, cz_ - sa * hw - ca * hh * 0.6),
               (cx_ + ca * hw - (-sa) * hh * 0.6, cy_ + hh * 0.55, cz_ + sa * hw - ca * hh * 0.6),
               (cx_ + ca * hw + (-sa) * hh * 0.6, cy_ + hh * 1.45, cz_ + sa * hw + ca * hh * 0.6),
               (cx_ - ca * hw + (-sa) * hh * 0.6, cy_ + hh * 1.45, cz_ - sa * hw + ca * hh * 0.6)]
        emit_face_w(scene, pts, "BotanicalLeafMaskDE", (-sa, 0.3, ca),
                    uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def add_bench_lite(scene, wx, wz, yaw_deg=0.0, gy=None, length=1.75):
    """Lightweight grounded German park bench: concrete side frames, dark steel struts, 2 timber seat slats + backrest."""
    if gy is None:
        gy = float(scene.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    hl = length * 0.5
    # 2 concrete side pedestals (buried base + seat support) + backrest strut
    for su in (-hl + 0.26, hl - 0.26):
        px, pz = P(su, 0.0)
        add_obox(scene, px, pz, gy - 0.14, gy + 0.44, 0.11, 0.46, a, "concrete_conc", uv_scale=1.2)
        pb_x, pb_z = P(su, -0.23)
        add_obox(scene, pb_x, pb_z, gy + 0.44, gy + 0.86, 0.055, 0.06, a, "CatenaryMastDE", uv_scale=1.2)
    # 2 seat slats
    for k in range(2):
        v = -0.13 + k * 0.21
        px, pz = P(0.0, v)
        add_obox(scene, px, pz, gy + 0.42, gy + 0.48, length, 0.18, a, "ParkWoodDE", uv_scale=1.2)
    # 1 wide backrest plank
    px, pz = P(0.0, -0.25)
    add_obox(scene, px, pz, gy + 0.56, gy + 0.82, length, 0.055, a, "ParkWoodDE", uv_scale=1.2)


def add_pylon_lite(scene, wx, wz, yaw_deg=0.0, gy=None):
    """Lightweight NVV green stop totem (pole + double-sided sign box + timetable plate)."""
    if gy is None:
        gy = float(scene.ground_y(wx, wz))
    add_wcyl(scene, wx, wz, gy - 0.35, gy + 3.35, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    # green NVV header box
    px, pz = P(0.0, 0.05)
    add_obox(scene, px, pz, gy + 2.72, gy + 3.22, 0.42, 0.12, a, "NvvGreenDE", uv_scale=1.5)
    # white timetable panel lower
    px2, pz2 = P(0.0, 0.05)
    add_obox(scene, px2, pz2, gy + 1.35, gy + 2.55, 0.36, 0.08, a, "TrimStoneDE", uv_scale=1.5)
    # subtle white H on green via two small strips
    px3, pz3 = P(-0.08, 0.115)
    add_obox(scene, px3, pz3, gy + 2.80, gy + 3.14, 0.035, 0.02, a, "RM_WhiteStripe", uv_scale=1.0)
    px4, pz4 = P(0.08, 0.115)
    add_obox(scene, px4, pz4, gy + 2.80, gy + 3.14, 0.035, 0.02, a, "RM_WhiteStripe", uv_scale=1.0)
    px5, pz5 = P(0.0, 0.115)
    add_obox(scene, px5, pz5, gy + 2.93, gy + 3.01, 0.17, 0.02, a, "RM_WhiteStripe", uv_scale=1.0)


def add_hedge_lite(scene, pts, height=1.0, width=0.82, seed=1):
    """Lightweight organic alphaMode=MASK hedge strip using botanical leaf cards + dark inner foliage core."""
    rng = random.Random(int(seed))
    res = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / 0.95)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, b[0] - a[0], b[1] - a[1]))
    if len(res) < 2:
        return
    # 1) inner dark botanical core (buried, alpha MASK leaf texture in dark tint; 2 walls only for lean verts)
    core_pts = []
    cw = width * 0.50
    for idx, (wx, wz, tx, tz) in enumerate(res):
        i0, i1 = max(0, idx - 1), min(len(res) - 1, idx + 1)
        dx = res[i1][0] - res[i0][0]
        dz = res[i1][1] - res[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx_, nz_ = -dz / tl, dx / tl
        gy = float(scene.ground_y(wx, wz))
        yb, yt = gy - 0.16, gy + height * 0.80
        hl = cw * 0.5
        core_pts.append([(wx + nx_ * hl, yb, wz + nz_ * hl), (wx - nx_ * hl, yb, wz - nz_ * hl),
                         (wx - nx_ * hl * 0.8, yt, wz - nz_ * hl * 0.8), (wx + nx_ * hl * 0.8, yt, wz + nz_ * hl * 0.8)])
    for i in range(len(core_pts) - 1):
        a0, b0, c0, d0 = core_pts[i]
        a1, b1, c1, d1 = core_pts[i + 1]
        for (pa, pb, pc, pd) in ((a0, a1, d1, d0), (b0, b1, c1, c0)):
            emit_face_w(scene, [pa, pb, pc, pd], "BotanicalLeafDarkDE", (0, 1, 0),
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # 2) exterior leaf cards (1 leaning tier per side + top, organic jitter -> lean 3 cards/station)
    for idx, (wx, wz, _, _) in enumerate(res):
        i0, i1 = max(0, idx - 1), min(len(res) - 1, idx + 1)
        dx = res[i1][0] - res[i0][0]
        dz = res[i1][1] - res[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux_, uz_ = dx / tl, dz / tl
        nx_, nz_ = -uz_, ux_
        gy = float(scene.ground_y(wx, wz))
        for side in (-1.0, 1.0):
            tier = 0.66 if ((idx + (0 if side < 0 else 1)) % 2 == 0) else 0.46
            lat = side * (0.5 * width * 0.86 + rng.uniform(-0.05, 0.05))
            px = wx + nx_ * lat + ux_ * rng.uniform(-0.10, 0.10)
            pz = wz + nz_ * lat + uz_ * rng.uniform(-0.10, 0.10)
            py = gy + height * tier + rng.uniform(-0.05, 0.05)
            yaw_c = math.atan2(-nz_ * side, nx_ * side) + rng.uniform(-0.45, 0.45)
            tilt = rng.uniform(-0.28, 0.28)
            cu = (math.cos(yaw_c) * math.cos(tilt), -math.sin(yaw_c) * math.cos(tilt), math.sin(tilt))
            cv = (-math.sin(yaw_c) * 0.28, math.cos(yaw_c) * 0.28, 0.92)
            hw_c, hh_c = 0.48, 0.46
            cl = scene.to_local(px, py, pz)
            p0 = (cl[0] - cu[0] * hw_c - cv[0] * hh_c, cl[1] - cu[1] * hw_c - cv[1] * hh_c, cl[2] - cu[2] * hw_c - cv[2] * hh_c)
            p1 = (cl[0] + cu[0] * hw_c - cv[0] * hh_c, cl[1] + cu[1] * hw_c - cv[1] * hh_c, cl[2] + cu[2] * hw_c - cv[2] * hh_c)
            p2 = (cl[0] + cu[0] * hw_c + cv[0] * hh_c, cl[1] + cu[1] * hw_c + cv[1] * hh_c, cl[2] + cu[2] * hw_c + cv[2] * hh_c)
            p3 = (cl[0] - cu[0] * hw_c + cv[0] * hh_c, cl[1] - cu[1] * hw_c + cv[1] * hh_c, cl[2] - cu[2] * hw_c + cv[2] * hh_c)
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(abs(yaw_c) * 7)) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.mesh.add_face(idxs, mat_c, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # top crown card (only every 2nd station to save verts)
        if idx % 2 == 0:
            lat = rng.uniform(-0.18, 0.18) * width
            px = wx + nx_ * lat
            pz = wz + nz_ * lat
            py = gy + height + rng.uniform(-0.04, 0.05)
            cl = scene.to_local(px, py, pz)
            hw_c = 0.46
            p0 = (cl[0] - hw_c, cl[1] - 0.10, cl[2] - hw_c)
            p1 = (cl[0] + hw_c, cl[1] + 0.10, cl[2] - hw_c)
            p2 = (cl[0] + hw_c, cl[1] - 0.08, cl[2] + hw_c)
            p3 = (cl[0] - hw_c, cl[1] + 0.09, cl[2] + hw_c)
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_shrub_lite(scene, wx, wz, scale=0.86, seed_v=1):
    """Cycle 7: lean grounded shoreline shrub cluster (3 crossed botanical leaf cards + low dark base tuft, ~16 verts).
    Anchors at max local terrain across 5 samples minus buried skirt so it never floats or clips asphalt."""
    gs = [float(scene.ground_y(wx + ox, wz + oz))
          for ox in (-0.5, 0.0, 0.5) for oz in (-0.5, 0.0, 0.5)]
    gy = max(gs)
    rng = random.Random(int(seed_v) * 31 + 7)
    hw = 0.48 * scale
    hh = 0.86 * scale
    for kk in range(3):
        ang = rng.uniform(0.0, math.pi) + kk * 0.55
        ca, sa = math.cos(ang), math.sin(ang)
        ox_ = rng.uniform(-0.08, 0.08)
        oz_ = rng.uniform(-0.08, 0.08)
        px_, pz_ = wx + ox_, wz + oz_
        yb = gy - 0.14
        pts = [(px_ - ca * hw, yb, pz_ - sa * hw),
               (px_ + ca * hw, yb, pz_ + sa * hw),
               (px_ + ca * hw, gy + hh, pz_ + sa * hw),
               (px_ - ca * hw, gy + hh, pz_ - sa * hw)]
        mat_c = "BotanicalLeafMaskDE" if kk != 1 else "BotanicalLeafDarkDE"
        emit_face_w(scene, pts, mat_c, (-sa, 0.25, ca), uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # low dark green sedum tuft crown (1 quad)
    hw2 = 0.30 * scale
    yc = gy + 0.16 * scale
    emit_face_w(scene, [(wx - hw2, gy - 0.08, wz - hw2), (wx + hw2, gy - 0.08, wz - hw2),
                        (wx + hw2, yc, wz + hw2), (wx - hw2, yc, wz + hw2)],
                "SedumDarkDE", (0.0, 1.0, 0.0), uv_scale=1.0)


def add_tree_grate(scene, wx, wz, outer=0.78, inner=0.34):
    """Cycle 8: flush cast-iron square street-tree grate around trunk (2 slatted bars per side + buried outer skirt, ~48 verts)."""
    gy = float(scene.ground_y(wx, wz))

    def quad_top(x0, x1, z0, z1):
        pts = []
        for (x, z) in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            pts.append((x, float(scene.ground_y(x, z)) + 0.045, z))
        emit_face_w(scene, pts, "CatenaryMastDE", (0.0, 1.0, 0.0), uv_scale=1.4)

    # two parallel cast-iron slat bands on each of the four sides around the inner trunk opening
    o1, o2 = outer, outer - 0.13
    i1, i2 = inner + 0.13, inner
    # North (z negative) & South strips
    quad_top(wx - o1, wx + o1, wz - o1, wz - o2)
    quad_top(wx - o1, wx + o1, wz - i1, wz - i2)
    quad_top(wx - o1, wx + o1, wz + o2, wz + o1)
    quad_top(wx - o1, wx + o1, wz + i2, wz + i1)
    # West & East strips between inner/outer bands
    quad_top(wx - o1, wx - o2, wz - i1, wz + i1)
    quad_top(wx - i1, wx - i2, wz - i1, wz + i1)
    quad_top(wx + o2, wx + o1, wz - i1, wz + i1)
    quad_top(wx + i2, wx + i1, wz - i1, wz + i1)
    # outer buried cast-iron edge skirt (grounds the grate flush into sidewalk)
    sk = outer + 0.01
    for (ax, az, bx, bz, nx_, nz_) in (
        (wx - sk, wz - sk, wx + sk, wz - sk, 0.0, -1.0),
        (wx + sk, wz - sk, wx + sk, wz + sk, 1.0, 0.0),
        (wx + sk, wz + sk, wx - sk, wz + sk, 0.0, 1.0),
        (wx - sk, wz + sk, wx - sk, wz - sk, -1.0, 0.0),
    ):
        ya = float(scene.ground_y(ax, az)) + 0.045
        yb = float(scene.ground_y(bx, bz)) + 0.045
        emit_face_w(scene, [(ax, ya - 0.24, az), (bx, yb - 0.24, bz), (bx, yb, bz), (ax, ya, az)],
                    "DarkMetalFrameDE", (nx_, 0.0, nz_), uv_scale=1.4)


def add_park_sign(scene, wx, wz, yaw_deg=0.0, label="PARK SCHOENFELD"):
    """Grounded timber park entrance signboard with green PARK SCHOENFELD face."""
    gy = float(scene.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    for su in (-1.05, 1.05):
        px, pz = P(su, 0.0)
        add_obox(scene, px, pz, gy - 0.40, gy + 2.15, 0.12, 0.12, a, "ParkWoodDE", uv_scale=1.5)
    px, pz = P(0.0, 0.0)
    add_obox(scene, px, pz, gy + 1.45, gy + 2.20, 2.55, 0.09, a, "ParkWoodDE", uv_scale=1.5)
    # sign face on front (+v)
    pf0 = P(-1.14, 0.06); pf1 = P(1.14, 0.06)
    uv_rect = SIGN_UV_BY_LABEL.get(label)
    if uv_rect is None:
        u0l, v0b, u1r, v1t = 0.0, 0.0, 1.0, 1.0
    else:
        u0l, v0b, u1r, v1t = uv_rect
    emit_face_w(scene, [(pf0[0], gy + 1.52, pf0[1]), (pf1[0], gy + 1.52, pf1[1]),
                        (pf1[0], gy + 2.13, pf1[1]), (pf0[0], gy + 2.13, pf0[1])],
                sgn(scene, label), (sa, 0.0, -ca), uvs=[(u0l, v0b), (u1r, v0b), (u1r, v1t), (u0l, v1t)])


def add_bike_rack(scene, wx, wz, yaw_deg=0.0):
    """Lightweight German bicycle rack: 2 inverted-U galvanized hoops on a base rail."""
    gy = float(scene.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    for su in (-0.45, 0.45):
        for sv in (-0.34, 0.34):
            px, pz = P(su, sv)
            add_obox(scene, px, pz, gy - 0.16, gy + 0.86, 0.045, 0.045, a, "GalvSteelDE", uv_scale=1.2)
        px, pz = P(su, 0.0)
        add_obox(scene, px, pz, gy + 0.82, gy + 0.90, 0.055, 0.76, a, "GalvSteelDE", uv_scale=1.2)
    px, pz = P(0.0, 0.0)
    add_obox(scene, px, pz, gy - 0.12, gy + 0.03, 1.30, 0.10, a, "DarkMetalFrameDE", uv_scale=1.5)


def add_bin_lite(scene, wx, wz, yaw_deg=0.0, gy=None):
    """Lightweight German cylindrical street litter bin on a slim post."""
    if gy is None:
        gy = float(scene.ground_y(wx, wz))
    add_wcyl(scene, wx, wz, gy - 0.25, gy + 0.78, 0.045, "CatenaryMastDE", segs=6, cap_top=True)
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    px, pz = wx + 0.14 * ca, wz + 0.14 * sa
    add_wcyl(scene, px, pz, gy + 0.56, gy + 1.04, 0.18, "CatenaryMastDE", segs=6, cap_top=True)
    add_wcyl(scene, px, pz, gy + 1.03, gy + 1.09, 0.20, "GalvSteelDE", segs=6, cap_top=True)


def add_ev_charger(scene, wx, wz, yaw_deg=0.0, gy=None):
    """Cycle 6: grounded German AC/DC EV charging pedestal with blue header, interactive screen, holster & coiled cable (lean ~90v)."""
    if gy is None:
        gy = float(scene.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    # buried foundation collar
    px, pz = P(0.0, 0.0)
    add_obox(scene, px, pz, gy - 0.30, gy + 0.06, 0.44, 0.34, a, "CatenaryMastDE", uv_scale=1.4)
    # main steel/plastic pedestal body
    add_obox(scene, px, pz, gy + 0.06, gy + 1.42, 0.28, 0.19, a, "ConcreteLightDE", uv_scale=1.6)
    # blue illuminated header cap
    add_obox(scene, px, pz, gy + 1.42, gy + 1.72, 0.32, 0.22, a, "EvBlueDE", uv_scale=1.4)
    # front screen quad (facing +v)
    sx, sz = P(0.0, 0.105)
    hw_s = 0.095
    emit_face_w(scene, [(sx - ca * hw_s, gy + 1.06, sz - sa * hw_s), (sx + ca * hw_s, gy + 1.06, sz + sa * hw_s),
                        (sx + ca * hw_s, gy + 1.38, sz + sa * hw_s), (sx - ca * hw_s, gy + 1.38, sz - sa * hw_s)],
                "THA7WindowAtlasDE", (-sa, 0.0, ca), uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # side cable holster + hanging cable loop (2 slim quads)
    cx_, cz_ = P(0.19, 0.0)
    add_obox(scene, cx_, cz_, gy + 0.82, gy + 1.02, 0.10, 0.13, a, "CatenaryMastDE", uv_scale=1.2)
    for kk in range(2):
        vv0 = -0.12 + kk * 0.22
        c0x, c0z = P(0.17, vv0)
        emit_face_w(scene, [(c0x, gy + 0.14, c0z), (c0x + ca * 0.035, gy + 0.14, c0z + sa * 0.035),
                            (c0x + ca * 0.035, gy + 0.86, c0z + sa * 0.035), (c0x, gy + 0.86, c0z)],
                    "CatenaryMastDE", (-sa, 0.0, ca), uv_scale=1.0)


def add_parked_car(scene, wx, wz, yaw_deg=0.0, paint_rgb=(0.62, 0.64, 0.66)):
    """Grounded lean German curbside parked car (~4.3 x 1.78 x 1.46 m), wheels on local terrain (0 wheel_sink)."""
    gy = float(scene.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    mb = scene.mat_bank
    try:
        paint_key = mb.register_car_paint(paint_rgb)
    except Exception:
        paint_key = "CarGlassDE"
    # 4 wheels (lean 5-seg solid tire cylinders, grounded -0.02 skirt)
    for (wu, wv) in ((-1.34, -0.80), (-1.34, 0.80), (1.34, -0.80), (1.34, 0.80)):
        px, pz = P(wu, wv)
        yw = float(scene.ground_y(px, pz))
        add_wcyl(scene, px, pz, yw - 0.02, yw + 0.58, 0.29, "CarTireDE", segs=5, cap_top=True)
    # lower body chassis (slightly above ground clearance)
    c_low, c_mid = gy + 0.26, gy + 0.88
    px, pz = P(0.0, 0.0)
    add_obox(scene, px, pz, c_low, c_mid, 4.26, 1.76, a, paint_key, uv_scale=1.5)
    # upper cabin greenhouse (narrower & set back) + glass band
    cxc, czc = P(-0.18, 0.0)
    add_obox(scene, cxc, czc, c_mid, gy + 1.44, 2.28, 1.52, a, paint_key, uv_scale=1.5)
    gx, gz = P(-0.18, 0.0)
    add_obox(scene, gx, gz, gy + 0.94, gy + 1.36, 2.10, 1.56, a, "CarGlassDE", uv_scale=1.2)
    # headlights & taillights (lean single quads, 16v total vs 80v boxes)
    for sv in (-0.56, 0.56):
        hx, hz = P(2.145, sv)
        emit_face_w(scene, [(hx + sa * 0.17, gy + 0.60, hz - ca * 0.17), (hx - sa * 0.17, gy + 0.60, hz + ca * 0.17),
                            (hx - sa * 0.17, gy + 0.76, hz + ca * 0.17), (hx + sa * 0.17, gy + 0.76, hz - ca * 0.17)],
                    "RM_WhiteStripe", (ca, 0.0, sa), uv_scale=1.2)
        tx_, tz_ = P(-2.145, sv)
        emit_face_w(scene, [(tx_ - sa * 0.17, gy + 0.62, tz_ + ca * 0.17), (tx_ + sa * 0.17, gy + 0.62, tz_ - ca * 0.17),
                            (tx_ + sa * 0.17, gy + 0.76, tz_ - ca * 0.17), (tx_ - sa * 0.17, gy + 0.76, tz_ + ca * 0.17)],
                    "AwningRedDE", (-ca, 0.0, -sa), uv_scale=1.2)


def add_delivery_van(scene, wx, wz, yaw_deg=0.0, box_rgb=(0.86, 0.85, 0.81), cab_rgb=(0.10, 0.21, 0.40)):
    """Cycle 7/9: grounded German box delivery van (~5.15 x 2.02 x 2.58 m): cab + cargo box,
    4 lean 5-seg wheels on local terrain (wheel_sink=0), sloped windshield plane, side glass strips,
    front grille & bumper bars, side skirts, roof AC box, slimmer twin parcel stripes, rear shutter & plate."""
    gy = float(scene.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    mb = scene.mat_bank
    try:
        box_key = mb.register_car_paint(box_rgb)
        cab_key = mb.register_car_paint(cab_rgb)
    except Exception:
        box_key = "RM_WhiteStripe"
        cab_key = "UniPanelLightDE"
    # 4 wheels (lean 5-seg solid tires, radius 0.34, grounded -0.02 skirt)
    for (wu, wv) in ((-1.55, -0.88), (-1.55, 0.88), (1.55, -0.88), (1.55, 0.88)):
        px, pz = P(wu, wv)
        yw = float(scene.ground_y(px, pz))
        add_wcyl(scene, px, pz, yw - 0.02, yw + 0.68, 0.34, "CarTireDE", segs=5, cap_top=True)
    # cargo box body (rear u=-2.555, L=3.55, W=2.02, y 0.44..2.56)
    bx_, bz_ = P(-0.78, 0.0)
    add_obox(scene, bx_, bz_, gy + 0.44, gy + 2.56, 3.55, 2.02, a, box_key, uv_scale=1.6)
    # cab lower hood/cowl (front u=+2.56, L=1.62, W=1.94, y 0.40..1.34) — slightly tapered look via hood top lip
    cx_, cz_ = P(1.75, 0.0)
    add_obox(scene, cx_, cz_, gy + 0.40, gy + 1.34, 1.62, 1.94, a, cab_key, uv_scale=1.5)
    # tapered cab greenhouse (rear u=2.03..1.66 roof, y 1.34..2.14)
    gx_, gz_ = P(1.67, 0.0)
    add_obox(scene, gx_, gz_, gy + 1.34, gy + 2.14, 1.38, 1.82, a, "CarGlassDE", uv_scale=1.2)
    # cab roof cap (thin body color lid) + roof fairing wedge blending into cargo box roof
    add_obox(scene, gx_, gz_, gy + 2.14, gy + 2.21, 1.42, 1.84, a, cab_key, uv_scale=1.4)
    f_l0 = P(2.04, -0.84); f_r0 = P(2.04, 0.84)
    f_l1 = P(0.99, -1.00); f_r1 = P(0.99, 1.00)
    emit_face_w(scene, [(f_l0[0], gy + 2.19, f_l0[1]), (f_r0[0], gy + 2.19, f_r0[1]),
                        (f_r1[0], gy + 2.555, f_r1[1]), (f_l1[0], gy + 2.555, f_l1[1])],
                box_key, (-ca * 0.45, 0.9, -sa * 0.45), uv_scale=1.5)
    for (sv_, q0, q1) in ((-1.0, f_l0, f_l1), (1.0, f_r0, f_r1)):
        emit_face_w(scene, [(q0[0], gy + 2.17, q0[1]), (q1[0], gy + 2.53, q1[1]),
                            (q1[0], gy + 2.555, q1[1]), (q0[0], gy + 2.19, q0[1])],
                    box_key, (sa * sv_, 0.1, -ca * sv_), uv_scale=1.5)
    # sloped front windshield plane (wraps hood-to-roof inclination) + dark A-pillar frame trim
    wb0 = P(2.40, -0.84); wb1 = P(2.40, 0.84)
    wt0 = P(2.07, -0.78); wt1 = P(2.07, 0.78)
    emit_face_w(scene, [(wb0[0], gy + 1.30, wb0[1]), (wb1[0], gy + 1.30, wb1[1]),
                        (wt1[0], gy + 2.14, wt1[1]), (wt0[0], gy + 2.14, wt0[1])],
                "CarGlassDE", (ca * 0.82, 0.58, sa * 0.82), uv_scale=1.2)
    # side cab windows (upper door windows) + door seam pillars
    for sv in (-0.92, 0.92):
        sx_, sz_ = P(1.68, sv)
        sn = (sa * (1.0 if sv > 0 else -1.0), 0.0, -ca * (1.0 if sv > 0 else -1.0))
        emit_face_w(scene, [(sx_ - ca * 0.52, gy + 1.42, sz_ - sa * 0.52), (sx_ + ca * 0.50, gy + 1.42, sz_ + sa * 0.50),
                            (sx_ + ca * 0.46, gy + 2.08, sz_ + sa * 0.46), (sx_ - ca * 0.54, gy + 2.08, sz_ - sa * 0.54)],
                    "CarGlassDE", sn, uv_scale=1.2)
        # door split line + lower body crease
        dx_, dz_ = P(1.78, sv * 0.985)
        emit_face_w(scene, [(dx_ - ca * 0.03, gy + 0.52, dz_ - sa * 0.03), (dx_ + ca * 0.03, gy + 0.52, dz_ + sa * 0.03),
                            (dx_ + ca * 0.03, gy + 1.32, dz_ + sa * 0.03), (dx_ - ca * 0.03, gy + 1.32, dz_ - sa * 0.03)],
                    "DarkMetalFrameDE", sn, uv_scale=1.2)
    # front grille bar + lower dark bumper valance + headlights
    g0 = P(2.575, -0.58); g1 = P(2.575, 0.58)
    emit_face_w(scene, [(g0[0], gy + 0.66, g0[1]), (g1[0], gy + 0.66, g1[1]),
                        (g1[0], gy + 0.96, g1[1]), (g0[0], gy + 0.96, g0[1])],
                "DarkMetalFrameDE", (ca, 0.0, sa), uv_scale=1.4)
    b0 = P(2.575, -0.96); b1 = P(2.575, 0.96)
    emit_face_w(scene, [(b0[0], gy + 0.33, b0[1]), (b1[0], gy + 0.33, b1[1]),
                        (b1[0], gy + 0.52, b1[1]), (b0[0], gy + 0.52, b0[1])],
                "DarkMetalFrameDE", (ca, 0.0, sa), uv_scale=1.4)
    for sv in (-0.70, 0.70):
        hx, hz = P(2.575, sv)
        emit_face_w(scene, [(hx + sa * 0.19, gy + 0.68, hz - ca * 0.19), (hx - sa * 0.19, gy + 0.68, hz + ca * 0.19),
                            (hx - sa * 0.19, gy + 0.92, hz + ca * 0.19), (hx + sa * 0.19, gy + 0.92, hz - ca * 0.19)],
                    "RM_WhiteStripe", (ca, 0.0, sa), uv_scale=1.2)
    # rear taillights + rear roll-up shutter + license plate + inner door seam
    for sv in (-0.82, 0.82):
        tx_, tz_ = P(-2.565, sv)
        emit_face_w(scene, [(tx_ - sa * 0.14, gy + 0.64, tz_ + ca * 0.14), (tx_ + sa * 0.14, gy + 0.64, tz_ - ca * 0.14),
                            (tx_ + sa * 0.14, gy + 0.88, tz_ - ca * 0.14), (tx_ - sa * 0.14, gy + 0.88, tz_ + ca * 0.14)],
                    "AwningRedDE", (-ca, 0.0, -sa), uv_scale=1.2)
    rx_, rz_ = P(-2.565, 0.0)
    emit_face_w(scene, [(rx_ + sa * 0.78, gy + 0.74, rz_ - ca * 0.78), (rx_ - sa * 0.78, gy + 0.74, rz_ + ca * 0.78),
                        (rx_ - sa * 0.78, gy + 2.40, rz_ + ca * 0.78), (rx_ + sa * 0.78, gy + 2.40, rz_ - ca * 0.78)],
                "GalvSteelDE", (-ca, 0.0, -sa), uv_scale=1.6)
    emit_face_w(scene, [(rx_, gy + 0.74, rz_), (rx_ - sa * 0.025, gy + 0.74, rz_ + ca * 0.025),
                        (rx_ - sa * 0.025, gy + 2.40, rz_ + ca * 0.025), (rx_, gy + 2.40, rz_)],
                "DarkMetalFrameDE", (-ca, 0.0, -sa), uv_scale=1.2)
    p0_ = P(-2.575, -0.28); p1_ = P(-2.575, 0.28)
    emit_face_w(scene, [(p0_[0], gy + 0.54, p0_[1]), (p1_[0], gy + 0.54, p1_[1]),
                        (p1_[0], gy + 0.68, p1_[1]), (p0_[0], gy + 0.68, p0_[1])],
                "RM_WhiteStripe", (-ca, 0.0, -sa), uv_scale=1.2)
    # roof AC unit on cargo box + twin horizontal parcel stripes + lower chassis side skirts
    ac_c = P(-1.30, 0.0)
    add_obox(scene, ac_c[0], ac_c[1], gy + 2.56, gy + 2.74, 0.82, 0.62, a, "ConcreteLightDE", uv_scale=1.6)
    for sv in (-1.015, 1.015):
        sx_, sz_ = P(-0.78, sv)
        sn = (sa * (1.0 if sv > 0 else -1.0), 0.0, -ca * (1.0 if sv > 0 else -1.0))
        for (y0s, y1s) in ((1.30, 1.44), (1.14, 1.22)):
            emit_face_w(scene, [(sx_ - ca * 1.56, gy + y0s, sz_ - sa * 1.56), (sx_ + ca * 1.56, gy + y0s, sz_ + sa * 1.56),
                                (sx_ + ca * 1.56, gy + y1s, sz_ + sa * 1.56), (sx_ - ca * 1.56, gy + y1s, sz_ - sa * 1.56)],
                        "EvBlueDE", sn, uv_scale=1.2)
        # lower dark side skirt under cargo box between wheels
        kx0, kz0 = P(-0.78, sv * 0.995)
        for (ua_, ub_) in ((-0.75, -0.22), (0.22, 0.75)):
            q0 = P((ua_ + ub_) * 0.5 - 0.26, sv * 0.995)
            emit_face_w(scene, [(q0[0] - ca * 0.26, gy + 0.20, q0[1] - sa * 0.26),
                                (q0[0] + ca * 0.26, gy + 0.20, q0[1] + sa * 0.26),
                                (q0[0] + ca * 0.26, gy + 0.44, q0[1] + sa * 0.26),
                                (q0[0] - ca * 0.26, gy + 0.44, q0[1] - sa * 0.26)],
                        "CarTireDE", sn, uv_scale=1.4)


def _smooth_run_profile(scene, run, step_m=2.0, max_2m_delta=0.05):
    """Compute gentle piecewise-linear smoothed ground profile along a curb run.
    Guarantees <= 0.025 m/m vertical delta (audit limit 0.04 step / 0.08 curvature)."""
    ys = [float(scene.ground_y(rc[1], rc[2])) for rc in run]
    n = len(ys)
    if n <= 2:
        avg = sum(ys) / max(1, n)
        return [avg] * n
    # gaussian kernel sigma ~1.5 stations
    r = 2
    ker = [math.exp(-0.5 * (k / 1.4) ** 2) for k in range(-r, r + 1)]
    ks = sum(ker)
    ker = [k / ks for k in ker]
    sm = []
    for i in range(n):
        acc = 0.0
        for k in range(-r, r + 1):
            j = max(0, min(n - 1, i + k))
            acc += ys[j] * ker[k + r]
        sm.append(acc)
    # slope clamp forward & backward
    z = list(sm)
    for i in range(1, n):
        z[i] = max(z[i - 1] - max_2m_delta, min(z[i - 1] + max_2m_delta, z[i]))
    for i in range(n - 2, -1, -1):
        z[i] = max(z[i + 1] - max_2m_delta, min(z[i + 1] + max_2m_delta, z[i]))
    # clamp deviation from raw to <=0.45m so curbs never float/sink visibly
    for i in range(n):
        z[i] = max(ys[i] - 0.45, min(ys[i] + 0.45, z[i]))
    # re-enforce step max if clamping introduced jumps
    for i in range(1, n):
        z[i] = max(z[i - 1] - max_2m_delta, min(z[i - 1] + max_2m_delta, z[i]))
    for i in range(n - 2, -1, -1):
        z[i] = max(z[i + 1] - max_2m_delta, min(z[i + 1] + max_2m_delta, z[i]))
    return z


def add_junction_corner_fillets(scene, gt, cell_key, bld_polys):
    """Emit smooth welded constant-height granite corner-return fillet arcs at Allee junctions
    (turning from the Allee curb line along the crossing street sidewalk, strictly clear of asphalt)."""
    import json as _json
    fsb_p = os.path.join(SECTOR_DIR, "build", "fsb_sector.json")
    if not os.path.exists(fsb_p):
        return 0
    try:
        fsb_data = _json.load(open(fsb_p, "r", encoding="utf-8"))
    except Exception:
        return 0
    rect = CELLS[cell_key]["rect"]
    bx0, bx1 = rect[0], rect[1]
    junctions = fsb_data.get("junctions", [])
    placed = 0
    for j in junctions:
        jx = float(j.get("x", 0.0))
        jz = float(j.get("z", 0.0))
        if not (bx0 + 0.2 <= jx < bx1 - 0.2):
            continue
        dz_a = jz - allee_z(jx)
        if abs(dz_a) > 26.0 or abs(dz_a) < 3.0:
            continue
        # determine which side of Allee the junction lies on (+1 south/+z, -1 north/-z)
        side_j = 1.0 if dz_a > 0.0 else -1.0
        zc = allee_z(jx)
        # local Allee frame
        ang_l = 0.07415
        ln_l = math.hypot(1.0, ang_l)
        tx_a, tz_a = 1.0 / ln_l, ang_l / ln_l
        nx_a, nz_a = -tz_a, tx_a  # points toward +z (south)
        t_found = None
        for trial_t in (11.2, 12.0, 12.8, 13.6, 14.4, 15.2, 16.0, 16.8, 17.6, 10.6, 9.8):
            ok_all = True
            px0 = jx + nx_a * (trial_t * side_j)
            pz0 = zc + nz_a * (trial_t * side_j)
            out_x, out_z = 0.0, side_j
            arcs_ok = []
            for sgn_x in (-1.0, 1.0):
                p_start = (px0 + sgn_x * tx_a * 4.2 - out_x * 0.0, pz0 + sgn_x * tz_a * 4.2 - out_z * 0.0)
                p_end = (px0 + out_x * 4.2, pz0 + out_z * 4.2)
                ctrl = (px0 + sgn_x * tx_a * 2.6 + out_x * 2.6, pz0 + sgn_x * tz_a * 2.6 + out_z * 2.6)
                nseg = 4
                pts = []
                for k in range(nseg + 1):
                    tt = k / float(nseg)
                    omt = 1.0 - tt
                    qx = omt * omt * p_start[0] + 2 * omt * tt * ctrl[0] + tt * tt * p_end[0]
                    qz = omt * omt * p_start[1] + 2 * omt * tt * ctrl[1] + tt * tt * p_end[1]
                    pts.append((qx, qz))
                ok_arc = True
                for (qx, qz) in pts:
                    if not (bx0 + 0.3 <= qx <= bx1 - 0.3 and BBOX[2] + 0.5 <= qz <= BBOX[3] - 0.5):
                        ok_arc = False
                        break
                    if scene.fsb.has_asphalt_pad(qx, qz, pad=0.14):
                        ok_arc = False
                        break
                    if any(point_in_poly(qx, qz, bp) for bp in bld_polys):
                        ok_arc = False
                        break
                if ok_arc:
                    arcs_ok.append((sgn_x, pts))
            if len(arcs_ok) >= 1:
                all_arc_pts = [p for (_sx, pts_) in arcs_ok for p in pts_]
                y_c = sum(float(scene.ground_y(p[0], p[1])) for p in all_arc_pts) / len(all_arc_pts) + 0.115
                for (sgn_x, pts) in arcs_ok:
                    hw = 0.095
                    nseg = len(pts) - 1
                    for k in range(nseg):
                        a, b = pts[k], pts[k + 1]
                        dx, dz = b[0] - a[0], b[1] - a[1]
                        ln = math.hypot(dx, dz) or 1.0
                        px_n, pz_n = -dz / ln * hw, dx / ln * hw
                        a_l = (a[0] - px_n, a[1] - pz_n)
                        a_r = (a[0] + px_n, a[1] + pz_n)
                        b_l = (b[0] - px_n, b[1] - pz_n)
                        b_r = (b[0] + px_n, b[1] + pz_n)
                        if any(scene.fsb.has_asphalt_pad(p[0], p[1], pad=0.10) for p in (a_l, a_r, b_l, b_r)):
                            continue
                        emit_face_w(scene, [(a_l[0], y_c, a_l[1]), (a_r[0], y_c, a_r[1]),
                                            (b_r[0], y_c, b_r[1]), (b_l[0], y_c, b_l[1])],
                                    "BordsteinGranitDE", (0.0, 1.0, 0.0), uv_scale=1.2)
                        emit_face_w(scene, [(a_r[0], y_c - 0.45, a_r[1]), (b_r[0], y_c - 0.45, b_r[1]),
                                            (b_r[0], y_c, b_r[1]), (a_r[0], y_c, a_r[1])],
                                    "BordsteinGranitDE", (px_n / hw, 0.0, pz_n / hw), uv_scale=1.2)
                        emit_face_w(scene, [(b_l[0], y_c - 0.45, b_l[1]), (a_l[0], y_c - 0.45, a_l[1]),
                                            (a_l[0], y_c, a_l[1]), (b_l[0], y_c, b_l[1])],
                                    "BordsteinGranitDE", (-px_n / hw, 0.0, -pz_n / hw), uv_scale=1.2)
                placed += len(arcs_ok)
                break
    return placed


def add_park_pond(scene, cx, cz, rx=7.6, rz=4.8):
    """Sculpted Park Schoenfeld / Teichwiesen pond basin: raised granite rim coping, recessed basin wall,
    rippled water surface (ShopSign_PondWaterDE), reeds, lily pads, and timber viewing jetty."""
    NP = 32
    # Cycle 6: anchor above the highest surrounding FSB terrain (park lawn sits ~172.53..172.68)
    # so the granite-curbed water basin is visible and never buried under ground mesh.
    cand_h = [float(scene.ground_y(cx, cz))]
    for k in range(NP):
        a = math.tau * k / NP
        for rr in (0.5, 1.0, 1.14, 1.18):
            cand_h.append(float(scene.ground_y(cx + rx * rr * math.cos(a), cz + rz * rr * math.sin(a))))
    y_ref = max(cand_h)
    y_water = y_ref + 0.055
    y_rim = y_ref + 0.190
    # ground conforming outer skirt, rim top, inner basin wall, and water disc
    for k in range(NP):
        a0 = math.tau * k / NP
        a1 = math.tau * (k + 1) / NP
        def P(rad, a):
            return (cx + rx * rad * math.cos(a), cz + rz * rad * math.sin(a))
        # radii factors: outer skirt 1.18, rim outer 1.14, rim inner 1.02, water
        o0, o1 = P(1.18, a0), P(1.18, a1)
        r0o, r1o = P(1.14, a0), P(1.14, a1)
        r0i, r1i = P(1.02, a0), P(1.02, a1)
        g0 = float(scene.ground_y(o0[0], o0[1]))
        g1 = float(scene.ground_y(o1[0], o1[1]))
        am = 0.5 * (a0 + a1)
        nx_o, nz_o = math.cos(am), math.sin(am)
        # outer grass/earth embankment skirt
        emit_face_w(scene, [(o0[0], g0 - 0.30, o0[1]), (o1[0], g1 - 0.30, o1[1]),
                            (o1[0], g1 + 0.02, o1[1]), (o0[0], g0 + 0.02, o0[1])],
                    "ShopSign_GrassDE", (nx_o, 0.2, nz_o), uv_scale=2.5)
        # sloping outer stone bank face up to rim top (y_rim)
        emit_face_w(scene, [(o0[0], g0 + 0.02, o0[1]), (o1[0], g1 + 0.02, o1[1]),
                            (r1o[0], y_rim, r1o[1]), (r0o[0], y_rim, r0o[1])],
                    "ChurchPlinthStoneDE", (nx_o, 0.75, nz_o), uv_scale=2.0)
        # rim top coping (flat granite band)
        emit_face_w(scene, [(r0o[0], y_rim, r0o[1]), (r1o[0], y_rim, r1o[1]),
                            (r1i[0], y_rim, r1i[1]), (r0i[0], y_rim, r0i[1])],
                    "PlazaGraniteDE", (0.0, 1.0, 0.0), uv_scale=1.8)
        # inner vertical basin wall from rim top down to water plane (welds cleanly at y_water)
        emit_face_w(scene, [(r0i[0], y_water, r0i[1]), (r1i[0], y_water, r1i[1]),
                            (r1i[0], y_rim, r1i[1]), (r0i[0], y_rim, r0i[1])],
                    "ChurchPlinthStoneDE", (-nx_o, 0.0, -nz_o), uv_scale=1.8)
        # rippled water surface ring (2 rings: outer 0.55 -> 0, gives UV variation)
        w0o = P(1.02, a0); w1o = P(1.02, a1)
        w0m = P(0.52, a0); w1m = P(0.52, a1)
        for (pa, pb, pc, pd) in ((w0o, w1o, w1m, w0m),):
            uvs = [((pa[0] - cx) / 7.5, (pa[1] - cz) / 7.5), ((pb[0] - cx) / 7.5, (pb[1] - cz) / 7.5),
                   ((pc[0] - cx) / 7.5, (pc[1] - cz) / 7.5), ((pd[0] - cx) / 7.5, (pd[1] - cz) / 7.5)]
            emit_face_w(scene, [(pa[0], y_water, pa[1]), (pb[0], y_water, pb[1]),
                                (pc[0], y_water, pc[1]), (pd[0], y_water, pd[1])],
                        "ShopSign_PondWaterDE", (0.0, 1.0, 0.0), uvs=uvs)
        # center water cap fan (tri/quad centroid)
        uvs_c = [((w0m[0] - cx) / 7.5, (w0m[1] - cz) / 7.5), ((w1m[0] - cx) / 7.5, (w1m[1] - cz) / 7.5),
                 (0.0, 0.0)]
        emit_face_w(scene, [(w0m[0], y_water, w0m[1]), (w1m[0], y_water, w1m[1]),
                            (cx, y_water, cz)], "ShopSign_PondWaterDE", (0.0, 1.0, 0.0), uvs=uvs_c)
    # Timber viewing jetty on east shore pointing into pond (around cx+rx*0.88 = 4978.15, cz = -6783)
    jx0, jx1 = cx + rx * 0.62, cx + rx * 1.28
    jz0, jz1 = cz - 1.15, cz + 1.15
    gy_in = float(scene.ground_y(jx0, cz))
    gy_out = float(scene.ground_y(jx1, cz))
    y_deck = max(gy_in, gy_out) + 0.19
    # 4 grounded timber posts (inner 2 buried deep into pond bed to y_ref-0.12, outer 2 grounded)
    for px_ in (jx0 + 0.18, jx1 - 0.22):
        for pz_ in (jz0 + 0.12, jz1 - 0.12):
            gyp = min(y_ref - 0.12, float(scene.ground_y(px_, pz_))) - 0.15
            add_world_box(scene, px_ - 0.07, gyp, pz_ - 0.07, px_ + 0.07, y_deck + 0.04, pz_ + 0.07,
                          "ParkWoodDE", uv_scale=1.4)
    # deck boards (5 transverse planks) + side stringers
    npl = 6
    bw = (jz1 - jz0) / npl
    for k in range(npl):
        pz_a = jz0 + k * bw + 0.02
        pz_b = pz_a + bw - 0.04
        add_world_box(scene, jx0, y_deck - 0.06, pz_a, jx1, y_deck, pz_b, "ParkWoodDE", uv_scale=1.5)
    # low mooring bollards at outer corners + 2 reed clumps + 4 lily pads
    for pz_ in (jz0 + 0.2, jz1 - 0.2):
        add_wcyl(scene, jx1 - 0.18, pz_, y_deck, y_deck + 0.42, 0.065, "ParkWoodDE", segs=6, cap_top=True)
    rng_p = random.Random(2905)
    # Cycle 6: 6 dense shoreline reedbed clusters + emergent cattail stalks (multi-card crossed reeds)
    reed_clusters = [
        (cx - rx * 0.56, cz + rz * 0.38, 4), (cx - rx * 0.22, cz - rz * 0.58, 4),
        (cx + rx * 0.24, cz + rz * 0.62, 5), (cx - rx * 0.68, cz - rz * 0.20, 4),
        (cx + rx * 0.46, cz - rz * 0.44, 4), (cx + rx * 0.66, cz + rz * 0.26, 4),
    ]
    for (ox, oz, ncards) in reed_clusters:
        for kk in range(ncards):
            ang = rng_p.uniform(0, math.pi)
            ca, sa = math.cos(ang), math.sin(ang)
            hw_r = 0.52 + 0.10 * (kk % 2)
            hh_r = 0.78 + 0.26 * (kk % 3)
            px_, pz_ = ox + rng_p.uniform(-0.32, 0.32), oz + rng_p.uniform(-0.32, 0.32)
            pts = [(px_ - ca * hw_r, y_water + 0.02, pz_ - sa * hw_r),
                   (px_ + ca * hw_r, y_water + 0.02, pz_ + sa * hw_r),
                   (px_ + ca * hw_r, y_water + hh_r, pz_ + sa * hw_r),
                   (px_ - ca * hw_r, y_water + hh_r, pz_ - sa * hw_r)]
            emit_face_w(scene, pts, "BotanicalLeafMaskDE" if kk % 2 == 0 else "BotanicalLeafDarkDE",
                        (-sa, 0.2, ca), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # 2 emergent brown cattail stalks per cluster (thin crossed bars rooted in water)
        for ck in range(2):
            sx_ = ox + rng_p.uniform(-0.22, 0.22)
            sz_ = oz + rng_p.uniform(-0.22, 0.22)
            hh_c = 0.88 + 0.14 * ck
            add_world_box(scene, sx_ - 0.016, y_water, sz_ - 0.016, sx_ + 0.016, y_water + hh_c, sz_ + 0.016,
                          "BotanicalLeafDarkDE", uv_scale=1.5, skip_bottom=False)
            add_wcyl(scene, sx_, sz_, y_water + hh_c - 0.16, y_water + hh_c + 0.02, 0.036, "CattailBrownDE", segs=5, cap_top=True)
    # Cycle 6: stepping stones approaching timber jetty from the east bank + 2 low path bollard lights along bank
    for kps in range(4):
        stx = jx1 + 0.50 + kps * 0.75
        stz = cz - 0.10 - kps * 0.55
        if not scene.fsb.has_asphalt_pad(stx, stz, pad=0.25):
            gy_s = float(scene.ground_y(stx, stz))
            add_wcyl(scene, stx, stz, gy_s - 0.14, gy_s + 0.055, 0.34, "PlazaGraniteDE", segs=6, cap_top=True)
    # Cycle 7: close-in shoreline bollard lights placed on inner turf verge (clear of the new loop gravel path);
    # Cycle 9: west bollard relocated to SW verge (ang ~140 deg) to clear the new west timber boardwalk (163..197 deg)
    for (bx_l, bz_l) in ((5070.9, -6742.0), (5054.7, -6740.1)):
        if not scene.fsb.has_asphalt_pad(bx_l, bz_l, pad=0.35):
            gy_b = float(scene.ground_y(bx_l, bz_l))
            add_wcyl(scene, bx_l, bz_l, gy_b - 0.20, gy_b + 0.72, 0.055, "CatenaryMastDE", segs=6, cap_top=True)
            add_wcyl(scene, bx_l, bz_l, gy_b + 0.60, gy_b + 0.86, 0.095, "CatenaryInsulDE", segs=6, cap_top=True)
    # floating lily pad discs (4 small 6-gon green pads on water surface)
    for (lx, lz, rl) in ((cx - rx * 0.30, cz + rz * 0.18, 0.42), (cx - rx * 0.20, cz - rz * 0.25, 0.34),
                         (cx + rx * 0.12, cz - rz * 0.28, 0.38), (cx + rx * 0.05, cz + rz * 0.32, 0.30),
                         (cx - rx * 0.04, cz - rz * 0.08, 0.26), (cx + rx * 0.22, cz + rz * 0.42, 0.24)):
        for kk in range(6):
            a0 = math.tau * kk / 6.0 + 0.3
            a1 = math.tau * (kk + 1) / 6.0 + 0.3
            emit_face_w(scene, [(lx, y_water + 0.004, lz),
                                (lx + rl * math.cos(a0), y_water + 0.004, lz + rl * math.sin(a0)),
                                (lx + rl * math.cos(a1), y_water + 0.004, lz + rl * math.sin(a1))],
                        "NvvGreenDE", (0.0, 1.0, 0.0), uv_scale=1.0)
    # ---------------- Cycle 9: west-shore curved timber boardwalk, railing, mooring posts & north inlet ----------------
    y_dk = y_rim + 0.055
    ang_a, ang_b = math.radians(163.0), math.radians(197.0)
    n_bw = 8

    def PB(fac, a):
        return (cx + rx * fac * math.cos(a), cz + rz * fac * math.sin(a))

    for k in range(n_bw):
        aa = ang_a + (ang_b - ang_a) * k / n_bw
        ab = ang_a + (ang_b - ang_a) * (k + 1) / n_bw
        a0_ = aa + (ab - aa) * 0.045
        a1_ = ab - (ab - aa) * 0.045
        p0 = PB(1.02, a0_); p1 = PB(1.02, a1_); p2 = PB(1.30, a1_); p3 = PB(1.30, a0_)
        emit_face_w(scene, [(p0[0], y_dk, p0[1]), (p1[0], y_dk, p1[1]),
                            (p2[0], y_dk, p2[1]), (p3[0], y_dk, p3[1])],
                    "ParkWoodDE", (0.0, 1.0, 0.0), uv_scale=1.4)
        out_n = (math.cos(0.5 * (a0_ + a1_)), 0.0, math.sin(0.5 * (a0_ + a1_)))
        # outer timber edging skirt grounded below bank terrain so the deck reads solidly anchored
        go = min(float(scene.ground_y(p2[0], p2[1])), float(scene.ground_y(p3[0], p3[1])))
        emit_face_w(scene, [(p3[0], go - 0.16, p3[1]), (p2[0], go - 0.16, p2[1]),
                            (p2[0], y_dk, p2[1]), (p3[0], y_dk, p3[1])],
                    "ParkWoodDE", out_n, uv_scale=1.4)
        # inner kerb skirt down to water plane
        in_n = (-out_n[0], 0.0, -out_n[2])
        emit_face_w(scene, [(p0[0], y_water - 0.03, p0[1]), (p1[0], y_water - 0.03, p1[1]),
                            (p1[0], y_dk, p1[1]), (p0[0], y_dk, p0[1])],
                    "ParkWoodDE", in_n, uv_scale=1.4)
    # end-cap fascia quads at 163 & 197 deg (down to local ground/water)
    for ae_, n_t, f0_, f1_ in ((ang_a, (math.sin(ang_a), 0.0, -math.cos(ang_a)), 1.02, 1.30),
                               (ang_b, (-math.sin(ang_b), 0.0, math.cos(ang_b)), 1.02, 1.30)):
        q0 = PB(1.02, ae_); q1 = PB(1.30, ae_)
        gq = min(float(scene.ground_y(q1[0], q1[1])), y_water) - 0.12
        emit_face_w(scene, [(q0[0], gq, q0[1]), (q1[0], gq, q1[1]),
                            (q1[0], y_dk, q1[1]), (q0[0], y_dk, q0[1])],
                    "ParkWoodDE", n_t, uv_scale=1.4)
    # 4 outer timber support posts (buried into bank) + continuous handrail & balusters along outer arc
    for k in (0, n_bw // 3, (2 * n_bw) // 3, n_bw):
        ak = ang_a + (ang_b - ang_a) * k / n_bw
        px_, pz_ = PB(1.285, ak)
        gyp = min(y_ref, float(scene.ground_y(px_, pz_))) - 0.28
        yt_p = y_dk + 0.94 if k in (0, n_bw) else y_dk + 0.14
        add_world_box(scene, px_ - 0.08, gyp, pz_ - 0.08, px_ + 0.08, yt_p, pz_ + 0.08, "ParkWoodDE", uv_scale=1.4)
    for k in range(n_bw):
        aa = ang_a + (ang_b - ang_a) * k / n_bw
        ab = ang_a + (ang_b - ang_a) * (k + 1) / n_bw
        ra = PB(1.285, aa); rb = PB(1.285, ab)
        out_n = (math.cos(0.5 * (aa + ab)), 0.0, math.sin(0.5 * (aa + ab)))
        for (yr0, yr1) in ((y_dk + 0.78, y_dk + 0.86), (y_dk + 0.42, y_dk + 0.48)):
            emit_face_w(scene, [(ra[0], yr0, ra[1]), (rb[0], yr0, rb[1]),
                                (rb[0], yr1, rb[1]), (ra[0], yr1, ra[1])],
                        "ParkWoodDE", out_n, uv_scale=1.4)
    for k in range(1, n_bw):
        ak = ang_a + (ang_b - ang_a) * k / n_bw
        bk = PB(1.285, ak)
        out_n = (math.cos(ak), 0.0, math.sin(ak))
        tx_, tz_ = -(bk[0] - cx), -(bk[1] - cz)
        tl_ = math.hypot(tx_, tz_) or 1.0
        tx_, tz_ = tx_ / tl_ * 0.04, tz_ / tl_ * 0.04
        emit_face_w(scene, [(bk[0] - tx_, y_dk + 0.05, bk[1] - tz_), (bk[0] + tx_, y_dk + 0.05, bk[1] + tz_),
                            (bk[0] + tx_, y_dk + 0.80, bk[1] + tz_), (bk[0] - tx_, y_dk + 0.80, bk[1] - tz_)],
                    "ParkWoodDE", out_n, uv_scale=1.4)
    # north-shore stone culvert inlet channel (98..103 deg, fac 1.02..1.23) with timber headwall posts & sill beam
    ia0, ia1 = math.radians(97.0), math.radians(104.0)
    ib0, ib1 = math.radians(98.2), math.radians(102.8)
    y_in = y_water - 0.035
    for (aa_, ab_, ff0, ff1, mat_, norm_, yy0, yy1) in (
        (ib0, ib1, 1.02, 1.23, "LouverSlateDE", (0.0, 1.0, 0.0), y_in, y_in),
        (ia0, ib0, 1.02, 1.23, "PlazaGraniteDE", (0.0, 1.0, 0.0), y_rim + 0.015, y_rim + 0.015),
        (ib1, ia1, 1.02, 1.23, "PlazaGraniteDE", (0.0, 1.0, 0.0), y_rim + 0.015, y_rim + 0.015),
    ):
        pa = PB(ff0, aa_); pb = PB(ff1, aa_); pc = PB(ff1, ab_); pd = PB(ff0, ab_)
        emit_face_w(scene, [(pa[0], yy0, pa[1]), (pb[0], yy1, pb[1]),
                            (pc[0], yy1, pc[1]), (pd[0], yy0, pd[1])],
                    mat_, norm_, uv_scale=1.6)
    for (ae_c, n_ch) in ((ib0, (math.sin(98.0 * math.pi / 180.0), 0.0, -math.cos(98.0 * math.pi / 180.0))),
                         (ib1, (-math.sin(102.8 * math.pi / 180.0), 0.0, math.cos(102.8 * math.pi / 180.0)))):
        pa = PB(1.02, ae_c); pb = PB(1.23, ae_c)
        emit_face_w(scene, [(pa[0], y_in, pa[1]), (pb[0], y_in, pb[1]),
                            (pb[0], y_rim + 0.015, pb[1]), (pa[0], y_rim + 0.015, pa[1])],
                    "ChurchPlinthStoneDE", n_ch, uv_scale=1.5)
    for ang_p in (97.4, 103.6):
        px_, pz_ = PB(1.215, math.radians(ang_p))
        gyp = min(y_ref, float(scene.ground_y(px_, pz_))) - 0.26
        add_world_box(scene, px_ - 0.065, gyp, pz_ - 0.065, px_ + 0.065, y_rim + 0.40, pz_ + 0.065,
                      "ParkWoodDE", uv_scale=1.4)
    # timber sill beam across inlet outer end at fac 1.205
    sa_ = PB(1.205, math.radians(97.7)); sb_ = PB(1.205, math.radians(103.3))
    emit_face_w(scene, [(sa_[0], y_rim + 0.08, sa_[1]), (sb_[0], y_rim + 0.16, sb_[1]),
                        (sb_[0], y_rim + 0.27, sb_[1]), (sa_[0], y_rim + 0.19, sa_[1])],
                "ParkWoodDE", (0.0, 1.0, 0.0), uv_scale=1.4)
    # 2 shoreline reed clumps hugging the west boardwalk water edge (fac 0.90 at 170 & 190 deg)
    rng_bw = random.Random(2909)
    for ang_r in (170.0, 190.0):
        ox_, oz_ = PB(0.90, math.radians(ang_r))
        for kk in range(3):
            ang = rng_bw.uniform(0, math.pi)
            ca, sa = math.cos(ang), math.sin(ang)
            hw_r = 0.44 + 0.10 * (kk % 2)
            hh_r = 0.74 + 0.20 * (kk % 2)
            px_ = ox_ + rng_bw.uniform(-0.18, 0.18)
            pz_ = oz_ + rng_bw.uniform(-0.18, 0.18)
            emit_face_w(scene, [(px_ - ca * hw_r, y_water + 0.02, pz_ - sa * hw_r),
                                (px_ + ca * hw_r, y_water + 0.02, pz_ + sa * hw_r),
                                (px_ + ca * hw_r, y_water + hh_r, pz_ + sa * hw_r),
                                (px_ - ca * hw_r, y_water + hh_r, pz_ - sa * hw_r)],
                        "BotanicalLeafMaskDE" if kk % 2 == 0 else "BotanicalLeafDarkDE",
                        (-sa, 0.2, ca), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        add_world_box(scene, ox_ - 0.014, y_water, oz_ - 0.014, ox_ + 0.014, y_water + 0.86, oz_ + 0.014,
                      "BotanicalLeafDarkDE", uv_scale=1.5, skip_bottom=False)
        add_wcyl(scene, ox_, oz_, y_water + 0.70, y_water + 0.88, 0.034, "CattailBrownDE", segs=5, cap_top=True)


def add_playground(scene, cx, cz):
    """Grounded timber/sand playground cluster in Park Schoenfeld: sandbox, slide tower + swing frame.
    Compact footprint ~10 x 7.5 m around (cx, cz)."""
    # --- 1) Sandbox (3.8 x 2.8 m) at (cx-2.4, cz+1.6) ---
    sx0, sx1 = cx - 4.3, cx - 0.5
    sz0, sz1 = cx * 0 + (cz + 0.2), cz + 3.0
    for (ax, az, bx, bz) in ((sx0, sz0, sx1, sz0), (sx0, sz1, sx1, sz1),
                             (sx0, sz0, sx0, sz1), (sx1, sz0, sx1, sz1)):
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        L = math.hypot(bx - ax, bz - az) + 0.14
        yaw = math.atan2(bz - az, bx - ax)
        g = float(scene.ground_y(mx, mz))
        add_obox(scene, mx, mz, g - 0.22, g + 0.24, L, 0.15, yaw, "ParkWoodDE", uv_scale=1.5)
    # sand surface (2x2 conforming quads)
    gx = [sx0 + 0.1, 0.5 * (sx0 + sx1), sx1 - 0.1]
    gz = [sz0 + 0.1, 0.5 * (sz0 + sz1), sz1 - 0.1]
    for iz in range(2):
        for ix in range(2):
            pts = []
            for (zz, xx) in ((gz[iz], gx[ix]), (gz[iz], gx[ix + 1]), (gz[iz + 1], gx[ix + 1]), (gz[iz + 1], gx[ix])):
                pts.append((xx, float(scene.ground_y(xx, zz)) + 0.19, zz))
            emit_face_w(scene, pts, "SandPlaygroundDE", (0.0, 1.0, 0.0), uv_scale=2.0)
    # --- 2) Play tower + slide at (cx+1.8, cz-2.4) ---
    tx, tz = cx + 1.8, cz - 2.4
    g_t = float(scene.ground_y(tx, tz))
    for su in (-0.80, 0.80):
        for sv in (-0.80, 0.80):
            add_obox(scene, tx + su, tz + sv, g_t - 0.35, g_t + 2.65, 0.12, 0.12, 0.0, "ParkWoodDE", uv_scale=1.6)
    # platform + 3 guard rails
    add_obox(scene, tx, tz, g_t + 1.82, g_t + 1.98, 1.82, 1.82, 0.0, "ParkWoodDE", uv_scale=1.6)
    for (du, dv, L_, yaw_) in ((0.0, 0.84, 1.78, 0.0), (0.0, -0.84, 1.78, 0.0), (-0.84, 0.0, 1.78, math.pi * 0.5)):
        add_obox(scene, tx + du, tz + dv, g_t + 2.58, g_t + 2.70, L_, 0.08, yaw_, "ParkWoodDE", uv_scale=1.6)
    # slide ramp going east (+x)
    ramp_x0, ramp_x1 = tx + 0.90, tx + 3.05
    p_hi_a = (ramp_x0, g_t + 1.88, tz - 0.28)
    p_hi_b = (ramp_x0, g_t + 1.88, tz + 0.28)
    p_lo_a = (ramp_x1, float(scene.ground_y(ramp_x1, tz - 0.28)) + 0.05, tz - 0.28)
    p_lo_b = (ramp_x1, float(scene.ground_y(ramp_x1, tz + 0.28)) + 0.05, tz + 0.28)
    emit_face_w(scene, [p_hi_a, p_hi_b, p_lo_b, p_lo_a], "GalvSteelDE", (0.0, 1.0, 0.0), uv_scale=1.5)
    for (pa_h, pa_l, sv) in ((p_hi_a, p_lo_a, -1.0), (p_hi_b, p_lo_b, 1.0)):
        emit_face_w(scene, [(pa_h[0], pa_h[1] - 0.09, pa_h[2]), (pa_l[0], pa_l[1] - 0.09, pa_l[2]),
                            (pa_l[0], pa_l[1] + 0.09, pa_l[2]), (pa_h[0], pa_h[1] + 0.09, pa_h[2])],
                    "GalvSteelDE", (0.0, 0.0, sv), uv_scale=1.5)
    # ladder on west side (-x)
    for dv in (-0.28, 0.28):
        add_obox(scene, tx - 1.22, tz + dv, g_t - 0.25, g_t + 2.55, 0.09, 0.09, 0.0, "ParkWoodDE", uv_scale=1.5)
    for k in range(4):
        yr = g_t + 0.38 + k * 0.44
        add_obox(scene, tx - 1.22, tz, yr, yr + 0.07, 0.68, 0.09, 0.0, "ParkWoodDE", uv_scale=1.5)
    # --- 3) Swing frame centered at (cx - 0.4, cz - 3.1) along x ---
    wx, wz = cx - 0.4, cz - 3.1
    g_s = float(scene.ground_y(wx, wz))
    # A-frame legs at x = wx +- 1.45, sloping from z=+-0.72 at ground to z=+-0.10 at top
    for su in (-1.45, 1.45):
        bx = wx + su
        for sv in (-1.0, 1.0):
            # slanted timber leg via narrow oriented box: compute midpoint, length, pitch approx
            z0_, z1_ = wz + sv * 0.72, wz + sv * 0.06
            y0_, y1_ = g_s - 0.28, g_s + 2.50
            ln = math.hypot(z1_ - z0_, y1_ - y0_)
            # emit as 4-sided slanted prism in YZ plane
            th = 0.05
            def lp(yy, zz, dx):
                return (bx + dx, yy, zz)
            # corner rectangles at base and top
            b0 = (bx - th, y0_, z0_ - 0.05); b1 = (bx + th, y0_, z0_ + 0.05)
            t0 = (bx - th, y1_, z1_ - 0.05); t1 = (bx + th, y1_, z1_ + 0.05)
            emit_face_w(scene, [b0, b1, t1, t0], "ParkWoodDE", (0.0, 1.0, 0.0), uv_scale=1.4)
            # side faces
            b2 = (bx - th, y0_, z0_ + 0.05); t2 = (bx - th, y1_, z1_ + 0.05)
            emit_face_w(scene, [b1, b2, t2, t1], "ParkWoodDE", (0.0, 0.0, 1.0), uv_scale=1.4)
            b3 = (bx + th, y0_, z0_ - 0.05); t3 = (bx + th, y1_, z1_ - 0.05)
            emit_face_w(scene, [b3, b0, t0, t3], "ParkWoodDE", (0.0, 0.0, -1.0), uv_scale=1.4)
            emit_face_w(scene, [b2, b3, t3, t2], "ParkWoodDE", (0.0, -1.0, 0.0), uv_scale=1.4)
    # top crossbar along z
    add_obox(scene, wx, wz, g_s + 2.43, g_s + 2.53, 0.09, 1.95, 0.0, "GalvSteelDE", uv_scale=1.4)
    # two swings
    for du in (-0.52, 0.52):
        for dv in (-0.22, 0.22):
            add_world_box(scene, wx + du - 0.016, g_s + 0.55, wz + dv - 0.016, wx + du + 0.016, g_s + 2.43, wz + dv + 0.016,
                          "CatenaryMastDE", uv_scale=1.0)
        add_obox(scene, wx + du, wz, g_s + 0.50, g_s + 0.56, 0.34, 0.52, 0.0, "ParkWoodDE", uv_scale=1.2)


# ==============================================================================
# Building footprint fitting and generic detailed builder
# ==============================================================================
SHRINK_FACS = (1.0, 0.98, 0.95, 0.91, 0.86, 0.80, 0.73, 0.65, 0.56, 0.46, 0.36, 0.28, 0.20)


def fit_footprint(scene, b):
    poly = b.get("polygon_world") or b.get("hull_world") or []
    if len(poly) < 3:
        return None, None, None
    raw_area = abs(signed_area(clip_rect(poly, BBOX)))
    is_big_landmark = bool((b.get("name") or "").strip()) or raw_area > 900.0
    max_pts = 10 if is_big_landmark else 6
    eps_c = 0.45 if max_pts == 10 else 0.85
    cp = ensure_ccw(clean_poly(clip_rect(poly, BBOX), eps_c, max_pts))
    if len(cp) < 3:
        return None, None, None
    area0 = abs(signed_area(cp))
    if area0 < 8.0:
        return None, None, None
    corners, meta = kbk.oriented_rect_from_poly(cp)
    orect = ensure_ccw(clean_poly([(float(p[0]), float(p[1])) for p in corners], 0.05, 4))
    if len(orect) == 4:
        ratio = abs(signed_area(orect)) / max(1.0, area0)
        if ratio <= 1.28 and abs(signed_area(orect)) >= 8.0 and clear_poly(scene, orect, pad=0.55, grid=False):
            return orect, meta, "orect"
    for fac in SHRINK_FACS:
        t = shrink(cp, fac)
        a = abs(signed_area(t))
        if a < max(8.0, 0.24 * area0):
            break
        if clear_poly(scene, t, pad=0.56, grid=True):
            return ensure_ccw(t), meta, "poly"
    if len(orect) == 4:
        for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.78, 0.72, 0.66, 0.60, 0.52, 0.44, 0.36, 0.28):
            t = ensure_ccw(shrink(orect, fac))
            if abs(signed_area(t)) < 8.0:
                break
            if clear_poly(scene, t, pad=0.52, grid=False) and clear_poly(scene, t, pad=0.30, grid=True):
                return t, meta, "orect_shrunk"
    return None, None, None


def style_for_building(scene, b, fp, meta, mode, idx, cell_key):
    """Return dict with wall_mat, roof, roof_mat, tile, shop, sign, modern, garage, extras."""
    nm = (b.get("name") or "").strip()
    bt = (b.get("building_type") or "").strip().lower()
    rsh = (b.get("roof_shape") or "").strip().lower()
    rcol = (b.get("roof_colour") or "").strip().lower()
    shop_name = (b.get("shop_name") or "").strip()
    area = abs(signed_area(fp))
    h = max(3.2, float(b.get("height_m") or 10.0))
    rng = random.Random(idx * 131 + 7)
    garage = bt in ("garages", "garage", "carport", "shed") or (area < 48.0 and h < 6.0 and not nm)
    st = {
        "wall_mat": "plaster_cream_de",
        "roof": "gable",
        "roof_mat": "roof_clay_de",
        "tile": 0,
        "shop": False,
        "sign": None,
        "modern": False,
        "garage": garage,
        "custom": None,
        "bay": False,
        "dormers": 0,
        "balcony": False,
        "h_total": h,
    }
    if garage:
        st.update(wall_mat=["plaster_grey_de", ("ConcreteMidDE" if cell_key == "b1" else "concrete_conc"), "ConcreteLightDE", "plaster_warm_de"][idx % 4],
                  roof="flat", roof_mat="roof_metal_de", tile=-1, modern=True)
        return st
    is_flat = ("flat" in rsh) or bt in ("office", "commercial", "retail", "university", "school",
                                        "public", "sports_hall", "industrial", "hotel", "kindergarten")
    if nm == "Staatliches Schulamt":
        st.update(wall_mat="PlasterOchreDE", roof="hip", roof_mat=("roof_slate_de" if cell_key == "b1" else "roof_clay_de"), tile=2, custom="schulamt")
        return st
    if nm == "Luisenschule":
        st.update(wall_mat="plaster_cream_de", roof="hip", roof_mat=("roof_slate_de" if cell_key == "b1" else "roof_clay_de"), tile=2, custom="luisenschule")
        return st
    if "Ingenieurschule" in nm:
        st.update(wall_mat="plaster_warm_de", roof="flat", roof_mat="roof_metal_de", tile=3, modern=True,
                  sign="UNI KASSEL", custom="uni")
        return st
    if nm == "Sporthalle am Koenigstor":
        st.update(wall_mat="ConcreteLightDE", roof="flat", roof_mat="roof_metal_de", tile=3, modern=True,
                  sign="SPORTHALLE KOENIGSTOR", custom="sporthalle")
        return st
    if nm == "AWO Nordhessen":
        st.update(wall_mat="ConcreteLightDE", roof="flat", roof_mat="roof_metal_de", tile=3, modern=True,
                  sign="AWO NORDHESSEN", custom="awo")
        return st
    if "Breithaupt" in nm:
        st.update(wall_mat="brick_red_de", roof="flat", roof_mat="roof_metal_de", tile=3, modern=True,
                  sign="BREITHAUPT & SOHN", custom="breithaupt")
        return st
    if "Center for Environmental" in nm:
        st.update(wall_mat="UniPanelLightDE", roof="flat", roof_mat="roof_metal_de", tile=3, modern=True,
                  sign="CESR", custom="uni")
        return st
    if "Wissenschaftliches" in nm:
        st.update(wall_mat="ConcreteLightDE", roof="flat", roof_mat="roof_metal_de", tile=3, modern=True,
                  sign="ITeG", custom="uni")
        return st
    if nm == "Kindergarten":
        st.update(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de", tile=2, modern=False)
        return st
    if b.get("id") in HOTEL_FRONT_IDS:
        st.update(wall_mat="HotelCreamDE" if idx % 2 == 0 else "UniPanelLightDE",
                  roof="flat", roof_mat="roof_metal_de", tile=3, modern=True, balcony=True,
                  sign="HOTEL" if b.get("id") in ("Building_DEHE06180000xcNr", "Building_DEHE06180000xci0") else None)
        return st
    # B2 unnamed modern campus buildings
    if cell_key == "b2" and bt == "yes" and area >= 200:
        st.update(wall_mat=["UniPanelLightDE", "ConcreteLightDE", "plaster_warm_de"][idx % 3],
                  roof="flat", roof_mat="roof_metal_de", tile=3, modern=True, custom="uni")
        return st
    if cell_key == "b2" and area < 200:
        st.update(wall_mat=["plaster_grey_de", "ConcreteLightDE", "plaster_warm_de"][idx % 3],
                  roof="flat", roof_mat="roof_metal_de", tile=3 if area > 80 else 0, modern=True)
        return st
    # Modern commercial / institutional
    if is_flat or (h >= 19.0 and area > 350 and rsh in ("", "flat")):
        wall_pick = ["ConcreteLightDE", "UniPanelLightDE", "plaster_grey_de", "GlassCurtainDE"][idx % 4]
        if bt == "commercial" and area > 800:
            wall_pick = "ConcreteLightDE" if idx % 2 == 0 else "UniPanelWarmDE"
        st.update(wall_mat=wall_pick, roof="flat", roof_mat="roof_metal_de", tile=3, modern=True)
        if shop_name:
            st["shop"] = True
            st["sign"] = _shop_sign_for(shop_name)
        return st
    # Residential / Gruenderzeit
    if "hip" in rsh or "mansard" in rsh or "saltbox" in rsh or "round" in rsh:
        st["roof"] = "hip"
    elif "gabled" in rsh:
        st["roof"] = "gable"
    else:
        if h >= 8.5 and area >= 70:
            st["roof"] = "gable" if idx % 2 == 0 else "hip"
        else:
            st["roof"] = "gable" if idx % 3 != 0 else "hip"
    roof_slate = ("slate" in rcol) or ("grey" in rcol) or (idx % 3 == 0)
    st["roof_mat"] = "roof_slate_de" if (roof_slate or cell_key == "b1") else "roof_clay_de"
    if rsh == "mansard":
        st["roof_mat"] = "roof_slate_de"
    if cell_key == "b1":
        # B1 texture-compaction budget: drop separate brick_red_de PBR set (shared 512 atlas friendly)
        st["wall_mat"] = [
            "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterSageDE",
            "PlasterRoseDE", "PlasterCreamAgedDE", "PlasterRoseAgedDE", "PlasterSlateBlueDE",
            "plaster_warm_de", "PlasterCreamCoolDE",
        ][(idx * 7 + 3) % 10]
    if cell_key == "b7":
        # Cycle 8: B7 reclaimed budget to hold 84/512 by tightening secondary relief/trim thresholds;
        # now includes 2 aged plaster variants while keeping full blade signs & 2-step door vestibules.
        st["wall_mat"] = [
            "plaster_cream_de", "PlasterCreamAgedDE", "PlasterOchreDE", "PlasterSageDE",
            "PlasterRoseDE", "plaster_cream_de", "PlasterCreamCoolDE", "PlasterSlateBlueDE",
            "plaster_warm_de", "plaster_grey_de",
        ][(idx * 7 + 3) % 10]
    else:
        # Cycle 7: per-building aged/cool plaster tint variation across Gruenderzeit Allee frontages
        st["wall_mat"] = [
            "plaster_cream_de", "plaster_warm_de", "PlasterOchreAgedDE", "PlasterSageAgedDE",
            "PlasterRoseAgedDE", "PlasterCreamAgedDE", "brick_red_de", "PlasterSlateBlueDE",
            "PlasterCreamCoolDE", "plaster_grey_de",
        ][(idx * 7 + 3) % 10]
    if bt in ("apartments", "residential", "terrace", "house") or "apartments" in bt:
        st["tile"] = 1 if (h >= 15.0 and idx % 3 == 0) else 0
    elif bt == "school":
        st["tile"] = 2
    else:
        st["tile"] = 0 if idx % 2 == 0 else 1
    st["bay"] = (area >= 140.0 and h >= 12.5 and st["roof"] in ("gable", "hip") and idx % 3 == 0)
    st["dormers"] = 2 if (area >= 150.0 and h >= 14.0 and st["roof"] in ("gable", "hip") and idx % 2 == 0) else 0
    st["balcony"] = (area >= 130.0 and h >= 10.5 and st["roof"] in ("gable", "hip") and idx % 5 == 1)
    if shop_name:
        st["shop"] = True
        st["sign"] = _shop_sign_for(shop_name)
    elif (bt in ("apartments", "mixed", "commercial", "house", "residential") and area >= 110.0
          and mode == "orect" and idx % 4 == 0):
        st["shop"] = True
        st["sign"] = SIGN_LABELS[(idx * 5 + 2) % 20]
    return st


def _shop_sign_for(shop_name):
    low = shop_name.lower()
    if "breithaupt" in low:
        return "BREITHAUPT & SOHN"
    if "wissenschaft" in low:
        return "ITeG"
    if "environment" in low:
        return "CESR"
    if "volkswagen" in low:
        return "VW ZENTRUM KASSEL"
    if "grand spa" in low:
        return "GRAND SPA"
    if "noah" in low:
        return "NOAHS KUECHE"
    if "tierbestattung" in low:
        return "TIERBESTATTUNG"
    return SIGN_LABELS[hash(shop_name) % 20] if False else "CAFE"


def _window_relief(scene, fr, a0, a1, wy0, wy1, sill_mat="SandstoneSillDE", trim_mat="SandstoneTrimDE",
                   full=True, modern=False, depth_guard=True, deep=False, mullions=False, no_shelf=False):
    """Crisp 3D window surround with vertex-lean paths.
    deep=True: TRUE deep-recessed aperture (15 cm inward reveal: 4 soffits + sill lip + lintel = 6 quads/24v;
      modern = 4 soffits + eyebrow = 5 quads/20v; optional 1 vertical mullion bar = +4v).
    full=True (shallow 3-4 quads): dark backing + projecting sill lip + lintel band (+ top shelf unless no_shelf).
    full=False (lean 2 quads/8v): dark backing + sill front lip."""
    uc = 0.5 * (a0 + a1)
    if deep:
        out_d = 0.190       # outer projecting stone skin plane
        glass_d = 0.040     # glass quad plane
        l_out, r_out = a0 - 0.072, a1 + 0.072
        b_out, t_out = wy0 - 0.055, wy1 + 0.070
        ux, uz = fr["ux"], fr["uz"]

        def sp(u, y, d):
            return fpt(fr, u, y, d)

        # 4 inward reveal soffits from outer skin (out_d) down to glass plane (glass_d)
        emit_face_w(scene, [sp(l_out, b_out, out_d), sp(l_out, t_out, out_d),
                            sp(a0, t_out, glass_d), sp(a0, b_out, glass_d)],
                    trim_mat, (ux, 0.0, uz), uv_scale=2.0)
        emit_face_w(scene, [sp(r_out, b_out, out_d), sp(r_out, t_out, out_d),
                            sp(a1, t_out, glass_d), sp(a1, b_out, glass_d)],
                    trim_mat, (-ux, 0.0, -uz), uv_scale=2.0)
        emit_face_w(scene, [sp(l_out, t_out, out_d), sp(r_out, t_out, out_d),
                            sp(a1, wy1, glass_d), sp(a0, wy1, glass_d)],
                    trim_mat, (0.0, -1.0, 0.0), uv_scale=2.0)
        emit_face_w(scene, [sp(l_out, b_out, out_d), sp(r_out, b_out, out_d),
                            sp(a1, wy0, glass_d), sp(a0, wy0, glass_d)],
                    sill_mat, (0.0, 1.0, 0.0), uv_scale=2.0)
        # Outer projecting lintel / eyebrow band + sill lip at outer skin plane
        if modern:
            emit_facade_quad(scene, fr, l_out - 0.03, r_out + 0.03, t_out, t_out + 0.18,
                             "BriseSoleilDE", uv_scale=2.0, d=out_d + 0.006)
        else:
            emit_facade_quad(scene, fr, l_out - 0.05, r_out + 0.05, t_out, t_out + 0.14, trim_mat, uv_scale=2.0, d=out_d + 0.006)
            emit_facade_quad(scene, fr, l_out - 0.04, r_out + 0.04, b_out - 0.095, b_out, sill_mat, uv_scale=2.0, d=out_d + 0.012)
        if mullions:
            fm = "WhiteFrameDE" if not modern else "DarkMetalFrameDE"
            emit_facade_quad(scene, fr, uc - 0.032, uc + 0.032, wy0 + 0.02, wy1 - 0.02, fm, uv_scale=1.5, d=glass_d + 0.05)
        return
    # --- Shallow relief paths ---
    pad_l = 0.115 if full else 0.065
    pad_t = 0.105 if full else 0.055
    pad_b = 0.080 if full else 0.040
    emit_facade_quad(scene, fr, a0 - pad_l, a1 + pad_l, wy0 - pad_b, wy1 + pad_t, "DarkRecessDE", d=0.022)
    if modern:
        emit_facade_quad(scene, fr, a0 - 0.13, a1 + 0.13, wy1 + 0.11, wy1 + 0.26, "BriseSoleilDE", d=0.14)
        emit_facade_quad(scene, fr, a0 - 0.11, a1 + 0.11, wy0 - 0.11, wy0 - 0.015, "ConcreteLightDE", d=0.11)
        return
    sill_out = 0.125 if full else 0.095
    emit_facade_quad(scene, fr, a0 - 0.13, a1 + 0.13, wy0 - 0.12, wy0 - 0.025, sill_mat, uv_scale=2.0, d=sill_out)
    if not full:
        return
    # top shelf of projecting sill (visible from above/oblique -> strong recess cue)
    if not no_shelf:
        s_a = fpt(fr, a0 - 0.13, wy0 - 0.025, 0.03); s_b = fpt(fr, a1 + 0.13, wy0 - 0.025, 0.03)
        s_c = fpt(fr, a1 + 0.13, wy0 - 0.025, sill_out); s_d = fpt(fr, a0 - 0.13, wy0 - 0.025, sill_out)
        emit_face_w(scene, [s_a, s_b, s_c, s_d], sill_mat, (0.0, 1.0, 0.0), uv_scale=2.0)
    # projecting stone lintel band
    emit_facade_quad(scene, fr, a0 - 0.16, a1 + 0.16, wy1 + 0.035, wy1 + 0.185, trim_mat, uv_scale=2.0, d=0.062)


def _add_roof_sedum_strip(scene, cx, cz, y_deck, length, width, yaw_rad, mat="SedumGreenDE"):
    """Low extensive green-roof sedum mat resting flush on flat roof deck (5 quads = 20 verts)."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hl, hw = length * 0.5, width * 0.5

    def RP(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    c = [RP(-hl, -hw), RP(hl, -hw), RP(hl, hw), RP(-hl, hw)]
    y0, y1 = y_deck, y_deck + 0.085
    emit_face_w(scene, [(p[0], y1, p[1]) for p in c], mat, (0.0, 1.0, 0.0), uv_scale=1.9)
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        tax, taz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tax, taz) or 1.0
        nx_, nz_ = taz / ln, -tax / ln
        emit_face_w(scene, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])],
                    mat, (nx_, 0.0, nz_), uv_scale=1.9)


def _add_parapet_rail(scene, fr, y_top, inset=-0.07, spacing=2.3):
    """Slim galvanized roof-deck parapet safety rail: vertical posts (single quads) + top & mid handrail ribbons."""
    L = fr["L"]
    if L < 4.5:
        return
    u0, u1 = 0.65, L - 0.65
    y1 = y_top + 0.86
    n = max(3, min(7, int(round(L / spacing))))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        emit_facade_quad(scene, fr, u - 0.032, u + 0.032, y_top - 0.03, y1, "GalvSteelDE", uv_scale=1.2, d=inset)
    for yr in (y1 - 0.055, y_top + 0.40):
        emit_facade_quad(scene, fr, u0, u1, yr, yr + 0.055, "GalvSteelDE", uv_scale=1.6, d=inset + 0.03)
        p_a = fpt(fr, u0, yr + 0.055, inset - 0.01)
        p_b = fpt(fr, u1, yr + 0.055, inset - 0.01)
        p_c = fpt(fr, u1, yr + 0.055, inset + 0.06)
        p_d = fpt(fr, u0, yr + 0.055, inset + 0.06)
        emit_face_w(scene, [p_a, p_b, p_c, p_d], "GalvSteelDE", (0.0, 1.0, 0.0), uv_scale=1.6)


def _decorate_flat_roof_green(scene, fr_main, faces, fp, main_i, cx, cz, eave, area, meta, block_key):
    """Cycle 6: sedum green-roof strips, parapet safety rails and an extra deck-mounted condenser on B4-B6 flat decks."""
    n_edges = len(faces)
    y_deck = eave + 0.16
    top_y = eave + 0.55
    yaw_r = (meta["yaw_rad"] if meta else math.atan2(fr_main["uz"], fr_main["ux"]))
    ca, sa = math.cos(yaw_r), math.sin(yaw_r)
    sh = shrink(fp, 0.80)

    def strip_inside(ox, oz, L_, W_):
        hl, hw = L_ * 0.5, W_ * 0.5
        for (u, v) in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw), (0.0, 0.0)):
            px = cx + ox + u * ca - v * sa
            pz = cz + oz + u * sa + v * ca
            if not point_in_poly(px, pz, sh):
                return False
        return True

    n_strips = 0
    sl = min(5.6, max(2.6, math.sqrt(area) * 0.20))
    for (ox, oz, mat) in ((-2.4, 2.85, "SedumGreenDE"), (1.8, -2.85, "SedumDarkDE"),
                          (3.55, 0.3, "SedumGreenDE"), (-3.55, 0.3, "SedumDarkDE")):
        if n_strips >= (1 if block_key == "b6" else 2):
            break
        if strip_inside(ox, oz, sl, 0.92):
            _add_roof_sedum_strip(scene, cx + ox, cz + oz, y_deck, sl, 0.92, yaw_r, mat)
            n_strips += 1
    if n_strips >= 1 and point_in_poly(cx - 2.4, cz + 2.85, sh) and area >= 180.0:
        sx0, sz0 = cx - 2.4, cz + 2.85
        for kk in range(2):
            ang = kk * 1.15 + 0.4
            ux_, uz_ = math.cos(ang), math.sin(ang)
            hw_c, hh_c = 0.58, 0.24
            emit_face_w(scene, [(sx0 - ux_ * hw_c, y_deck + 0.08, sz0 - uz_ * hw_c),
                                (sx0 + ux_ * hw_c, y_deck + 0.08, sz0 + uz_ * hw_c),
                                (sx0 + ux_ * hw_c, y_deck + 0.08 + hh_c, sz0 + uz_ * hw_c),
                                (sx0 - ux_ * hw_c, y_deck + 0.08 + hh_c, sz0 - uz_ * hw_c)],
                        "BotanicalLeafMaskDE", (-uz_, 0.35, ux_), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _add_parapet_rail(scene, fr_main, top_y)
    if block_key in ("b4", "b5") and area >= 220.0:
        secs = sorted([i for i in range(n_edges) if i != main_i and faces[i]["L"] >= 6.0],
                      key=lambda i: -faces[i]["L"])
        if secs:
            _add_parapet_rail(scene, faces[secs[0]], top_y)
    if area >= 200.0:
        for (hx_o, hz_o) in ((3.2, 2.4), (-3.2, -2.2), (0.0, -3.1)):
            if strip_inside(hx_o, hz_o, 1.8, 1.3):
                px_, pz_ = cx + hx_o, cz + hz_o
                add_world_box(scene, px_ - 0.92, y_deck, pz_ - 0.66, px_ + 0.92, y_deck + 0.98, pz_ + 0.66,
                              "GalvSteelDE", uv_scale=2.0)
                break


def _storefront_bay_relief(scene, fr, a0, a1, gy0, gy1, bay_idx=0, modern=False, is_door=False, vestibule=False):
    """Cycle 6/7: true 3D recessed storefront bay (16 cm deep reveal): projecting stone/concrete portal frame,
    4 inward reveal soffits, recessed parallax interior glass, mid-reveal transom + mullion,
    and recessed timber/glass entry door bay with 2-step exterior vestibule (~44 verts per bay,
    +16 verts on door bay when vestibule=True)."""
    ux, uz = fr["ux"], fr["uz"]
    frame_mat = "DarkMetalFrameDE"
    pier_mat = "ConcreteLightDE" if modern else "SandstoneTrimDE"
    sill_mat = "ConcreteLightDE" if modern else "SandstoneSillDE"
    d_out = 0.19
    d_in = 0.045
    if is_door and vestibule:
        d_out = 0.28

    def sp(u, y, d):
        return fpt(fr, u, y, d)

    emit_facade_quad(scene, fr, a0 - 0.15, a0, gy0 - 0.14, gy1 + 0.20, pier_mat, uv_scale=2.0, d=d_out)
    emit_facade_quad(scene, fr, a1, a1 + 0.15, gy0 - 0.14, gy1 + 0.20, pier_mat, uv_scale=2.0, d=d_out)
    emit_facade_quad(scene, fr, a0, a1, gy1, gy1 + 0.20, pier_mat, uv_scale=2.0, d=d_out + 0.004)
    emit_facade_quad(scene, fr, a0, a1, gy0 - 0.14, gy0, sill_mat, uv_scale=2.0, d=d_out + 0.004)
    emit_face_w(scene, [sp(a0, gy0, d_out), sp(a0, gy1, d_out), sp(a0 + 0.03, gy1 - 0.02, d_in), sp(a0 + 0.03, gy0 + 0.02, d_in)],
                frame_mat, (ux, 0.0, uz), uv_scale=1.5)
    emit_face_w(scene, [sp(a1, gy0, d_out), sp(a1, gy1, d_out), sp(a1 - 0.03, gy1 - 0.02, d_in), sp(a1 - 0.03, gy0 + 0.02, d_in)],
                frame_mat, (-ux, 0.0, -uz), uv_scale=1.5)
    if is_door and vestibule:
        # Cycle 7: 2-step recessed entry vestibule: step-down inner door at d=0.02 + side cheek jambs at d=0.13
        d_step = 0.12
        d_door = 0.02
        emit_facade_quad(scene, fr, a0 + 0.03, a1 - 0.03, gy0 + 0.02, gy0 + 0.16, "PlazaGraniteDE", uv_scale=1.8, d=d_step + 0.01)
        emit_face_w(scene, [sp(a0 + 0.03, gy0 + 0.16, d_step), sp(a0 + 0.03, gy1 - 0.02, d_step),
                            sp(a0 + 0.03, gy1 - 0.02, d_in), sp(a0 + 0.03, gy0 + 0.16, d_in)],
                    pier_mat, (ux, 0.0, uz), uv_scale=1.5)
        emit_face_w(scene, [sp(a1 - 0.03, gy0 + 0.16, d_step), sp(a1 - 0.03, gy1 - 0.02, d_step),
                            sp(a1 - 0.03, gy1 - 0.02, d_in), sp(a1 - 0.03, gy0 + 0.02, d_in)],
                    pier_mat, (-ux, 0.0, -uz), uv_scale=1.5)
        emit_face_w(scene, [sp(a0 + 0.03, gy1 - 0.02, d_step), sp(a1 - 0.03, gy1 - 0.02, d_step),
                            sp(a1 - 0.03, gy1 - 0.02, d_in), sp(a0 + 0.03, gy1 - 0.02, d_in)],
                    frame_mat, (0.0, -1.0, 0.0), uv_scale=1.5)
        emit_face_w(scene, [sp(a0 + 0.03, gy0 + 0.16, d_step), sp(a1 - 0.03, gy0 + 0.16, d_step),
                            sp(a1 - 0.03, gy0 + 0.16, d_in), sp(a0 + 0.03, gy0 + 0.16, d_in)],
                    "PlazaGraniteDE", (0.0, 1.0, 0.0), uv_scale=1.5)
        uc = 0.5 * (a0 + a1)
        emit_facade_quad(scene, fr, a0 + 0.03, a1 - 0.03, gy0 + 0.16, gy1 - 0.02, "DarkWoodDE", uv_scale=1.6, d=d_door)
        emit_facade_quad(scene, fr, uc - 0.34, uc + 0.34, gy0 + 0.68, gy1 - 0.48, "THA7WindowAtlasDE",
                         uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)], d=d_door + 0.02)
        emit_facade_quad(scene, fr, uc - 0.66, uc + 0.66, gy0 - 0.02, gy0 + 0.08, "PlazaGraniteDE", uv_scale=1.5, d=d_out + 0.05)
        emit_facade_quad(scene, fr, uc - 0.42, uc + 0.42, gy0 + 0.42, gy0 + 0.62, frame_mat, uv_scale=1.5, d=d_out + 0.02)
    else:
        emit_face_w(scene, [sp(a0, gy1, d_out), sp(a1, gy1, d_out), sp(a1 - 0.03, gy1 - 0.02, d_in), sp(a0 + 0.03, gy1 - 0.02, d_in)],
                    frame_mat, (0.0, -1.0, 0.0), uv_scale=1.5)
        emit_face_w(scene, [sp(a0, gy0, d_out), sp(a1, gy0, d_out), sp(a1 - 0.03, gy0 + 0.02, d_in), sp(a0 + 0.03, gy0 + 0.02, d_in)],
                    sill_mat, (0.0, 1.0, 0.0), uv_scale=1.5)
    uc = 0.5 * (a0 + a1)
    if is_door:
        if not vestibule:
            emit_facade_quad(scene, fr, a0 + 0.03, a1 - 0.03, gy0 + 0.02, gy1 - 0.02, "DarkWoodDE", uv_scale=1.6, d=d_in)
            emit_facade_quad(scene, fr, uc - 0.34, uc + 0.34, gy0 + 0.58, gy1 - 0.48, "THA7WindowAtlasDE",
                             uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)], d=d_in + 0.02)
            emit_facade_quad(scene, fr, uc - 0.66, uc + 0.66, gy0 + 0.02, gy0 + 0.10, "PlazaGraniteDE", uv_scale=1.5, d=d_out + 0.01)
    else:
        sb_u0 = 0.0 if (bay_idx % 2 == 0) else 0.5
        emit_facade_quad(scene, fr, a0 + 0.03, a1 - 0.03, gy0 + 0.02, gy1 - 0.02, "ShopSign_ShopBayDE",
                         uvs=[(sb_u0, 0.0), (sb_u0 + 0.5, 0.0), (sb_u0 + 0.5, 1.0), (sb_u0, 1.0)], d=d_in)
        ym = gy0 + (gy1 - gy0) * 0.74
        emit_facade_quad(scene, fr, a0 + 0.03, a1 - 0.03, ym - 0.035, ym + 0.035, frame_mat, uv_scale=1.5, d=0.10)
        emit_facade_quad(scene, fr, uc - 0.032, uc + 0.032, gy0 + 0.02, gy1 - 0.02, frame_mat, uv_scale=1.5, d=0.10)


def _add_blade_sign(scene, fr, u, y_c, lbl, style_idx=0):
    """Cycle 7: projecting double-sided vertical blade sign box (0.66 x 0.86 x 0.14 m) extending
    perpendicular from the facade on a steel bracket with dark frame edges (~36 verts)."""
    d0, d1 = 0.20, 0.86
    hw = 0.36  # half-width perpendicular to facade (along outward normal)
    hh = 0.44  # half-height
    thick = 0.065
    # asphalt guard at outer box corners
    pts_chk = [fpt(fr, u + du, y_c, dd) for du in (-0.10, 0.10) for dd in (d0, (d0 + d1) * 0.5, d1 + 0.08)]
    if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.16) for p in pts_chk):
        return
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    # tangent perpendicular to facade in world: along outward normal (nx, nz)
    # box spans d in [d0, d1] (projecting outward), u faces ±thick, y in [y_c-hh, y_c+hh]
    f_a = fpt(fr, u - thick, y_c, d0 - 0.08)
    f_b = fpt(fr, u - thick, y_c, d1)
    f_c = fpt(fr, u + thick, y_c, d1)
    f_d = fpt(fr, u + thick, y_c, d0 - 0.08)
    y0, y1 = y_c - hh, y_c + hh
    # 2 sign faces (facing -u and +u), with sign atlas UVs
    uv_rect = SIGN_UV_BY_LABEL.get(lbl)
    if uv_rect is None:
        u0l, v0b, u1r, v1t = 0.0, 0.0, 1.0, 1.0
    else:
        # narrow vertical blade uses cropped central portion of label quad; keep full label in UV for legibility
        u0l, v0b, u1r, v1t = uv_rect
    mat_s = sgn(scene, lbl)
    # Face A (-u side): viewer on -u side looks along +u; left is d large (f_b), right is d small (f_a)
    emit_face_w(scene, [(f_b[0], y0, f_b[2]), (f_a[0], y0, f_a[2]), (f_a[0], y1, f_a[2]), (f_b[0], y1, f_b[2])],
                mat_s, (-ux, 0.0, -uz), uvs=[(u0l, v0b), (u1r, v0b), (u1r, v1t), (u0l, v1t)])
    # Face B (+u side)
    emit_face_w(scene, [(f_d[0], y0, f_d[2]), (f_c[0], y0, f_c[2]), (f_c[0], y1, f_c[2]), (f_d[0], y1, f_d[2])],
                mat_s, (ux, 0.0, uz), uvs=[(u0l, v0b), (u1r, v0b), (u1r, v1t), (u0l, v1t)])
    # thin galvanized edge caps (top, bottom, outer end) + bracket arm
    emit_face_w(scene, [(f_a[0], y1, f_a[2]), (f_c[0], y1, f_c[2]), (f_b[0], y1, f_b[2]), (f_d[0], y1, f_d[2])],
                "DarkMetalFrameDE", (0.0, 1.0, 0.0), uv_scale=1.5)
    emit_face_w(scene, [(f_a[0], y0, f_a[2]), (f_d[0], y0, f_d[2]), (f_b[0], y0, f_b[2]), (f_c[0], y0, f_c[2])],
                "DarkMetalFrameDE", (0.0, -1.0, 0.0), uv_scale=1.5)
    emit_face_w(scene, [(f_b[0], y0, f_b[2]), (f_c[0], y0, f_c[2]), (f_c[0], y1, f_c[2]), (f_b[0], y1, f_b[2])],
                "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=1.5)
    # top bracket arm back to wall + bottom stay
    for yy in (y1 - 0.06, y0 + 0.10):
        pa = fpt(fr, u, yy, 0.03)
        pb = fpt(fr, u, yy, d0 + 0.06)
        emit_face_w(scene, [(pa[0], yy, pa[2]), (pb[0], yy, pb[2]), (pb[0], yy + 0.05, pb[2]), (pa[0], yy + 0.05, pa[2])],
                    "DarkMetalFrameDE", (0.0, 1.0, 0.0), uv_scale=1.5)
        emit_face_w(scene, [(pa[0], yy, pa[2]), (pb[0], yy, pb[2]), (pb[0], yy + 0.05, pb[2]), (pa[0], yy + 0.05, pa[2])],
                    "DarkMetalFrameDE", (-nx, 0.0, -nz), uv_scale=1.5)


def add_loading_bay_markings(scene, cx, cz, yaw_deg=0.0, L=5.4, W=2.2):
    """Cycle 7: RM_ yellow German Ladezone delivery-bay markings (4 border bars + 2 diagonal hatch bars)
    conforming to exact FSB asphalt elevation (+0.018 m lift). Emits only if all corners lie on asphalt."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    def P(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    bars = [
        ((-L * 0.5, -W * 0.5), (L * 0.5, -W * 0.5)), ((-L * 0.5, W * 0.5), (L * 0.5, W * 0.5)),
        ((-L * 0.5, -W * 0.5), (-L * 0.5, W * 0.5)), ((L * 0.5, -W * 0.5), (L * 0.5, W * 0.5)),
        ((-L * 0.5 + 0.35, -W * 0.5 + 0.22), (L * 0.5 - 0.35, W * 0.5 - 0.22)),
        ((-L * 0.5 + 0.35, W * 0.5 - 0.22), (L * 0.5 - 0.35, -W * 0.5 + 0.22)),
    ]
    hw = 0.062
    for (p, q) in bars:
        dx, dz = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / ln * hw, dx / ln * hw
        corners = []
        ok = True
        for (u, v) in ((p[0] - nx, p[1] - nz), (p[0] + nx, p[1] + nz),
                       (q[0] + nx, q[1] + nz), (q[0] - nx, q[1] - nz)):
            wx, wz = P(u, v)
            if not scene.is_asphalt(wx, wz):
                ok = False
                break
            corners.append((wx, float(scene.road_y(wx, wz)) + 0.018, wz))
        if not ok:
            continue
        emit_face_w(scene, corners, "RM_BayYellowDE", (0.0, 1.0, 0.0), uv_scale=1.0)


def _add_striped_awning(scene, fr, u0, u1, y, out_depth=0.95, drop=0.50, style_idx=0):
    """Sloped striped shopfront awning: alternating stripes + valance + side brackets."""
    for kk in range(5):
        uu = u0 + (u1 - u0) * kk / 4.0
        for dd in (0.06, out_depth + 0.10):
            p = fpt(fr, uu, 0.0, dd)
            if scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.20):
                return
    cols = [("AwningRedDE", "AwningCreamDE"), ("AwningGreenDE", "AwningCreamDE"),
            ("AwningBlueDE", "AwningCreamDE"), ("AwningRedDE", "AwningCreamDE")][style_idx % 4]
    span = max(0.5, u1 - u0)
    # fewer, wider stripes (3-5 instead of 8) saves ~50% verts while keeping crisp striped look
    n_st = max(3, min(5, int(round(span / 1.05))))
    sw = span / n_st
    nx, nz = fr["nx"], fr["nz"]
    y_hi = y + 0.05
    y_lo = y - drop
    for k in range(n_st):
        ua, ub = u0 + k * sw, u0 + (k + 1) * sw
        mat = cols[k % 2]
        emit_quad_w(scene,
                    fpt(fr, ua, y_hi, 0.08), fpt(fr, ub, y_hi, 0.08),
                    fpt(fr, ub, y_lo, out_depth), fpt(fr, ua, y_lo, out_depth),
                    mat, (nx * 0.45, 1.0, nz * 0.45))
        # vertical valance strip at outer lip
        p_a = fpt(fr, ua, y_lo, out_depth)
        p_b = fpt(fr, ub, y_lo, out_depth)
        emit_face_w(scene, [p_a, p_b, (p_b[0], p_b[1] - 0.20, p_b[2]), (p_a[0], p_a[1] - 0.20, p_a[2])],
                    mat, (nx, 0.0, nz))
    # slim side brackets
    for uu in (u0, u1):
        pa = fpt(fr, uu, y_hi, 0.06)
        pb = fpt(fr, uu, y_lo, out_depth)
        emit_face_w(scene, [pa, pb, (pb[0], pb[1] + 0.05, pb[2]), (pa[0], pa[1] + 0.05, pa[2])],
                    "DarkMetalFrameDE", (nx, 0.0, nz))


def _add_brise_fins(scene, fr, y0, y1, spacing=2.7, proj=0.40, wing=0.15, n_max=10):
    """Row of vertical concrete/metal brise-soleil sunshade fins projecting from a modern facade."""
    L = fr["L"]
    if L < 3.0:
        return
    n = max(2, min(n_max, int(round(L / spacing))))
    bw = L / n
    for k in range(n + 1):
        u = min(L - 0.12, max(0.12, k * bw))
        # guard asphalt (both front/back faces + wing width)
        pts = [fpt(fr, u + du, 0.0, dd) for du in (-wing * 0.5 - 0.05, 0.0, wing * 0.5 + 0.05) for dd in (0.02, proj + 0.14)]
        if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.22) for p in pts):
            continue
        # 3-quad fin: front face + two side cheeks (12 verts vs 20 for box)
        emit_facade_quad(scene, fr, u - wing * 0.5, u + wing * 0.5, y0, y1, "BriseSoleilDE", uv_scale=2.0, d=proj + 0.04)
        for du, sgn_s in ((-wing * 0.5, -1.0), (wing * 0.5, 1.0)):
            c0 = fpt(fr, u + du, y0, 0.04); c1 = fpt(fr, u + du, y0, proj + 0.04)
            c2 = fpt(fr, u + du, y1, proj + 0.04); c3 = fpt(fr, u + du, y1, 0.04)
            tx_, tz_ = fr["ux"], fr["uz"]
            emit_face_w(scene, [c0, c1, c2, c3], "BriseSoleilDE", (tx_ * sgn_s, 0.0, tz_ * sgn_s), uv_scale=2.0)


def _add_balcony_band(scene, fr, y, depth=1.12, glass=True, flowers=False):
    """Modern recessed balcony band: dark doorway band, concrete slab lip, glass/metal railing. Lean (32-40 verts)."""
    L = fr["L"]
    if L < 4.0:
        return
    u0, u1 = 0.55, L - 0.55
    # dense station guard along the entire span (angled alleys can clip mid-span!)
    for k in range(7):
        uu = u0 + (u1 - u0) * k / 6.0
        for dd in (0.05, 0.55, depth + 0.16):
            p = fpt(fr, uu, 0.0, dd)
            if scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.22):
                return
    # dark recessed doorway band behind balcony
    emit_facade_quad(scene, fr, u0, u1, y - 2.15, y - 0.06, "DarkRecessDE", d=0.022)
    # concrete slab: front lip + top shelf
    emit_facade_quad(scene, fr, u0 - 0.1, u1 + 0.1, y - 0.04, y + 0.12, "ConcreteLightDE", d=depth)
    p0 = fpt(fr, u0 - 0.1, y + 0.12, 0.05); p1 = fpt(fr, u1 + 0.1, y + 0.12, 0.05)
    p2 = fpt(fr, u1 + 0.1, y + 0.12, depth); p3 = fpt(fr, u0 - 0.1, y + 0.12, depth)
    emit_face_w(scene, [p0, p1, p2, p3], "ConcreteLightDE", (0.0, 1.0, 0.0), uv_scale=2.0)
    # railing (front glass panel + handrail strip + mullions)
    if glass:
        emit_facade_quad(scene, fr, u0, u1, y + 0.12, y + 1.02, "GlassRailDE", uv_scale=2.0, d=depth - 0.02)
        emit_facade_quad(scene, fr, u0 - 0.02, u1 + 0.02, y + 1.01, y + 1.09, "GalvSteelDE", uv_scale=1.5, d=depth + 0.01)
        nmu = max(2, min(5, int((u1 - u0) / 2.2)))
        for k in range(nmu + 1):
            u = u0 + (u1 - u0) * k / nmu
            emit_facade_quad(scene, fr, u - 0.035, u + 0.035, y + 0.12, y + 1.04, "DarkMetalFrameDE", d=depth)
    else:
        emit_facade_quad(scene, fr, u0, u1, y + 0.12, y + 1.02, "GalvSteelDE", uv_scale=1.5, d=depth - 0.02)
    # Cycle 5: balcony flower boxes on railing top (2 troughs + colorful bloom cards)
    if flowers and (u1 - u0) >= 3.0:
        for fu in (u0 + (u1 - u0) * 0.28, u0 + (u1 - u0) * 0.72):
            emit_facade_quad(scene, fr, fu - 0.55, fu + 0.55, y + 0.84, y + 1.14, "ParkWoodDE", d=depth + 0.04)
            emit_facade_quad(scene, fr, fu - 0.52, fu + 0.52, y + 1.14, y + 1.48,
                             "BotanicalLeafMaskDE" if fu < L * 0.5 else "AwningRedDE", d=depth + 0.05)


def _add_roof_solar_array(scene, cx, cz, y_base, length, yaw_rad, rows=1):
    """Tilted south-facing (+z) solar PV panel array with dark frame backing and support legs."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    # panel tilted ~24 deg facing +z (south): high edge at north (-z), low edge at south (+z)
    tilt = math.radians(24.0)
    pw = length
    pd = 1.85
    dy = pd * math.sin(tilt)
    dz_p = pd * math.cos(tilt)
    for r_i in range(rows):
        z_off = (r_i - 0.5 * (rows - 1)) * 2.25
        # 4 corners on tilted PV plane (u along yaw, v along +z/down)
        def RP(u, v, y_extra=0.0):
            return (cx + u * ca - (z_off + v) * sa, y_base + y_extra, cz + u * sa + (z_off + v) * ca)
        p_hi_a = RP(-pw * 0.5, -dz_p * 0.5, 0.18 + dy)
        p_hi_b = RP(pw * 0.5, -dz_p * 0.5, 0.18 + dy)
        p_lo_b = RP(pw * 0.5, dz_p * 0.5, 0.18)
        p_lo_a = RP(-pw * 0.5, dz_p * 0.5, 0.18)
        # PV module face (facing up/south)
        emit_face_w(scene, [p_lo_a, p_lo_b, p_hi_b, p_hi_a], "SolarBlueDE", (sa * 0.42, 0.90, -ca * 0.42), uv_scale=1.5)
        # underside dark frame
        emit_face_w(scene, [(p_lo_a[0], p_lo_a[1] - 0.06, p_lo_a[2]), (p_hi_a[0], p_hi_a[1] - 0.06, p_hi_a[2]),
                            (p_hi_b[0], p_hi_b[1] - 0.06, p_hi_b[2]), (p_lo_b[0], p_lo_b[1] - 0.06, p_lo_b[2])],
                    "DarkMetalFrameDE", (0.0, -1.0, 0.0), uv_scale=1.5)
        # 2 galvanized support legs under high edge
        for su in (-pw * 0.36, pw * 0.36):
            p_leg = RP(su, -dz_p * 0.38, 0.0)
            add_world_box(scene, p_leg[0] - 0.04, y_base, p_leg[2] - 0.04,
                          p_leg[0] + 0.04, y_base + 0.18 + dy - 0.06, p_leg[2] + 0.04, "GalvSteelDE", uv_scale=1.0)


def _add_roof_skylight_strip(scene, cx, cz, y_base, length, yaw_rad):
    """Raised aluminum-curb skylight strip with glass top & cross mullions."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hl = length * 0.5
    hw = 0.52
    # outer frame box (low 0.22m curb)
    def RP(u, v, y_extra=0.0):
        return (cx + u * ca - v * sa, y_base + y_extra, cz + u * sa + v * ca)
    c = [RP(-hl, -hw), RP(hl, -hw), RP(hl, hw), RP(-hl, hw)]
    y0, y1 = y_base, y_base + 0.24
    for i in range(4):
        a = c[i]; b = c[(i + 1) % 4]
        tax, taz = b[0] - a[0], b[2] - a[2]
        ln = math.hypot(tax, taz) or 1.0
        nx_, nz_ = taz / ln, -tax / ln
        emit_face_w(scene, [(a[0], y0, a[2]), (b[0], y0, b[2]), (b[0], y1, b[2]), (a[0], y1, a[2])],
                    "GalvSteelDE", (nx_, 0.0, nz_), uv_scale=1.6)
    # glazed top
    emit_face_w(scene, [(c[0][0], y1 + 0.02, c[0][2]), (c[1][0], y1 + 0.02, c[1][2]),
                        (c[2][0], y1 + 0.02, c[2][2]), (c[3][0], y1 + 0.02, c[3][2])],
                "ShopSign_ModernWinDE", (0.0, 1.0, 0.0),
                uvs=[(0.01, 0.51), (0.49, 0.51), (0.49, 0.99), (0.01, 0.99)])
    # cross muntin bars
    nt = max(2, min(5, int(length / 2.4)))
    for k in range(1, nt):
        u = -hl + length * k / nt
        p0 = RP(u, -hw, 0.27); p1 = RP(u, hw, 0.27)
        emit_face_w(scene, [(p0[0] - sa * 0.04, p0[1], p0[2] + ca * 0.04), (p0[0] + sa * 0.04, p0[1], p0[2] - ca * 0.04),
                            (p1[0] + sa * 0.04, p1[1], p1[2] - ca * 0.04), (p1[0] - sa * 0.04, p1[1], p1[2] + ca * 0.04)],
                    "GalvSteelDE", (0.0, 1.0, 0.0), uv_scale=1.0)


def add_building_windows(scene, bh, fp, st, idx, block_key, h_total):
    """Textured facade windows / shopfronts / doors on all sides + crisp 3D relief sills & surrounds."""
    n_edges = len(fp)
    ptop = bh.plinth_top_y
    eave = bh.eave_y
    fh = bh.floor_h
    floors = bh.floors
    tile = st.get("tile", 0)
    modern = st.get("modern", False)
    garage = st.get("garage", False)
    wall_mat = st.get("wall_mat", "plaster_cream_de")
    has_shop = bool(st.get("shop"))
    # pick main face = longest face
    faces = [bh.faces[str(i)] for i in range(n_edges)]
    main_i = max(range(n_edges), key=lambda i: faces[i]["L"])
    do_th_ad = False
    # relief budget: full 3D relief on Allee/Luisen corridor faces + main faces
    area = abs(signed_area(fp))
    big_old = (not modern and not garage and area >= 135.0 and floors >= 3)
    tight = (block_key == "b7")
    cside_cache = [corridor_face(fr, 52.0) for fr in faces]
    cdeep_cache = [corridor_face_deep(fr) for fr in faces]
    is_b1 = (block_key == "b1")
    for ei in range(n_edges):
        fr = faces[ei]
        L = fr["L"]
        if L < 2.8:
            continue
        is_main = (ei == main_i)
        allee_side = facing_allee(fr, max_dist=62.0)
        corr_side = cside_cache[ei]
        if is_b1:
            # Vertex-lean B1 facade budget while preserving recessed corridor frontage
            full_relief = (not garage) and (is_main or (corr_side and L >= 6.5))
            deep_corr = ((not garage) and cdeep_cache[ei] and L >= 8.0 and (is_main or corr_side)
                         and (is_main or facing_luisen(fr, 26.0) or facing_allee(fr, 44.0)))
        else:
            full_relief = (not garage) and (
                (is_main and (not tight or corr_side or area >= 175.0))
                or (not tight and big_old and L >= 9.0 and ei == (main_i + 1) % n_edges)
                or (corr_side and L >= 6.5)
            )
            deep_corr = (not garage) and L >= 7.0 and (
                cdeep_cache[ei]
                or (block_key in ("b4", "b6") and big_old and ei == (main_i + 1) % n_edges and area >= 160.0)
            )
        if garage:
            # simple garage door / single small window on main face only
            if is_main and L >= 3.0:
                y0 = ptop + 0.06
                y1 = min(eave - 0.15, ptop + min(2.25, fh - 0.25))
                if L >= 4.2:
                    emit_facade_quad(scene, fr, L * 0.12, L * 0.88, y0, y1, "plinth_dark_de", uv_scale=2.0, d=0.03)
                elif L >= 2.6:
                    emit_facade_quad(scene, fr, L * 0.25, L * 0.75, y0, y1, "THA7WindowAtlasDE",
                                     uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)], d=0.03)
                    do_th_ad = True
            continue
        if L < 3.4:
            continue
        # tile selection per face
        ftile = tile if tile >= 0 else 0
        if ftile in (0, 1) and not is_main and L < 4.5:
            continue
        # Storefront ground floor on main face
        if has_shop and is_main and L >= 5.2:
            margin = min(0.45, L * 0.05)
            u0_s, u1_s = margin, L - margin
            sw = u1_s - u0_s
            nbay = max(1, int(round(sw / 2.7)))
            bay_w = sw / nbay
            gy0 = ptop + 0.08
            gy1 = min(ptop + min(3.25, fh * 0.86), eave - 0.35)
            if gy1 - gy0 > 1.7:
                use_recess = (block_key != "b1") and (area >= 125.0) and (sw >= 4.2)
                # Cycle 8: restore 2-step recessed door vestibule + projecting blade signs on B7 corridor shops too
                use_vest = use_recess
                for b in range(nbay):
                    a0 = u0_s + b * bay_w + 0.06
                    a1 = u0_s + (b + 1) * bay_w - 0.06
                    if use_recess:
                        _storefront_bay_relief(scene, fr, a0, a1, gy0, gy1, bay_idx=b,
                                               modern=modern, is_door=(b == nbay - 1 and nbay >= 2),
                                               vestibule=use_vest)
                    else:
                        # dark display frame reveal + shop bay interior (2 distinct parallax bays from 512x256 shopbay atlas)
                        emit_facade_quad(scene, fr, a0 - 0.06, a1 + 0.06, gy0 - 0.04, gy1 + 0.06, "DarkMetalFrameDE", d=0.032)
                        sb_u0 = 0.0 if (b % 2 == 0) else 0.5
                        sb_u1 = sb_u0 + 0.5
                        emit_facade_quad(scene, fr, a0, a1, gy0, gy1, "ShopSign_ShopBayDE",
                                         uvs=[(sb_u0, 0.0), (sb_u1, 0.0), (sb_u1, 1.0), (sb_u0, 1.0)], d=0.050)
                        # stone stall riser strip below window
                        emit_facade_quad(scene, fr, a0, a1, gy0 - 0.16, gy0, "SandstoneSillDE" if not modern else "ConcreteLightDE",
                                         uv_scale=2.0, d=0.060)
                # fascia sign above glazing
                lbl = st.get("sign") or SIGN_LABELS[idx % 20]
                sign_w = min(sw * 0.52, 4.8)
                sign_y = min(eave - 0.45, gy1 + 0.44)
                wall_sign(scene, fr, lbl, sign_y, w=sign_w, d=0.10, u_c=L * 0.5)
                # Cycle 7/8: projecting double-sided blade sign box at shopfront bay boundary (all hero blocks incl. B7)
                if use_recess and nbay >= 2:
                    u_blade = u0_s + bay_w if (idx % 2 == 0) else u0_s + sw - bay_w
                    _add_blade_sign(scene, fr, u_blade, gy1 - 0.18, lbl, style_idx=idx)
                # strip awning above shopfront bays (restored on B7 corridor frontages too)
                aw_y = min(eave - 0.30, gy1 + 0.92)
                if gy1 - gy0 >= 1.9 and (idx % 3 != 2):
                    aw_w = min(sw * 0.82, 6.4)
                    _add_striped_awning(scene, fr, L * 0.5 - aw_w * 0.5, L * 0.5 + aw_w * 0.5, aw_y,
                                        out_depth=0.92 if not modern else 0.78, drop=0.48, style_idx=idx + int(L))
                # striped side-bay awnings on wide shopfronts
                elif gy1 - gy0 >= 1.7 and sw >= 8.5:
                    for (fa, fb, si) in ((0.04, 0.28, idx + 1), (0.72, 0.96, idx + 2)):
                        _add_striped_awning(scene, fr, L * fa, L * fb, aw_y, out_depth=0.85, drop=0.44, style_idx=si)
            start_fl = 1
        else:
            start_fl = 0
        # window layout
        if ftile == 3:
            # Cycle 6: full bay cadence restored on B7 (bay_w=3.1, up to 8 bays)
            bay_w = 3.1
            nb = max(1, min(8, int(round(L / bay_w))))
            bw = L / nb
            ww = min(2.55, bw * 0.90)
            wh = min(fh * 0.74, fh - 0.72)
            if wh < 0.8:
                continue
            for fl in range(start_fl, floors):
                fl_y0 = ptop + fl * fh
                wy0 = fl_y0 + (fh - wh) * 0.42
                if wy0 + wh > eave - 0.16:
                    wy0 = max(fl_y0 + 0.15, eave - 0.16 - wh)
                # horizontal spandrel band across modern curtain-wall floor line
                if (is_main or corr_side) and fl >= 1:
                    sp_y0 = fl_y0 + 0.02
                    emit_facade_quad(scene, fr, 0.15, L - 0.15, sp_y0, sp_y0 + 0.34, "SpandrelBandDE",
                                     uv_scale=2.0, d=0.030)
                for b in range(nb):
                    uc = (b + 0.5) * bw
                    a0, a1 = uc - ww * 0.5, uc + ww * 0.5
                    if deep_corr:
                        _window_relief(scene, fr, a0, a1, wy0, wy0 + wh, modern=True, full=True,
                                       deep=True, mullions=True)
                    elif full_relief:
                        _window_relief(scene, fr, a0, a1, wy0, wy0 + wh, modern=True, full=True, no_shelf=(is_b1 or tight))
                    # 4-variant modern glass+spandrel atlas for interior depth variation
                    gt_u0, gt_v0, gt_u1, gt_v1 = GLASS_TILES[(idx + fl + b) % 4]
                    emit_facade_quad(scene, fr, a0, a1, wy0, wy0 + wh, "ShopSign_ModernWinDE",
                                     uvs=[(gt_u0, gt_v0), (gt_u1, gt_v0), (gt_u1, gt_v1), (gt_u0, gt_v1)], d=0.040)
        else:
            bay_w = 2.9 if ftile in (0, 1) else 3.5
            nb = max(1, min((4 if is_b1 else 5) if is_main else (3 if is_b1 else 4), int(round(L / bay_w))))
            bw = L / nb
            if ftile in (0, 1):
                ww = min(1.22, bw * 0.50)
                wh = min(1.80, fh - 1.02)
                wy_base = 0.88
            else:
                ww = min(1.70, bw * 0.62)
                wh = min(1.62, fh - 0.95)
                wy_base = 0.82
            if wh < 0.7:
                continue
            tl, vb, tr_, vt = TILE_UV[ftile]
            for fl in range(start_fl, floors):
                fl_y0 = ptop + fl * fh
                wy0 = fl_y0 + wy_base
                if wy0 + wh > eave - 0.20:
                    wy0 = max(fl_y0 + 0.28, eave - 0.20 - wh)
                for b in range(nb):
                    uc = (b + 0.5) * bw
                    a0, a1 = uc - ww * 0.5, uc + ww * 0.5
                    # avoid relief colliding with Erker bay region on main face (middle bay, floors 1..2)
                    if tight:
                        # Cycle 9: tightened B7 secondary relief threshold (large faces retain relief; frees margin for B7 grates)
                        want_rel = full_relief or (corr_side and L >= 5.0) or (area >= 650.0 and L >= 10.5)
                    else:
                        want_rel = full_relief or (is_main and not tight) or (corr_side and L >= 5.0)
                    if want_rel:
                        in_bay = bool(st.get("bay")) and is_main and fl in (1, 2) and abs(uc - L * 0.5) < 1.15
                        if not in_bay:
                            full_flag = (is_main or corr_side)
                            use_deep = deep_corr
                            _window_relief(scene, fr, a0, a1, wy0, wy0 + wh,
                                           sill_mat="SandstoneSillDE" if ftile in (0, 1) else "PlazaGraniteDE",
                                           trim_mat="SandstoneTrimDE" if ftile in (0, 1) else "TrimStoneDE",
                                           full=full_flag, modern=False,
                                           deep=use_deep, mullions=use_deep, no_shelf=(is_b1 or tight))
                    t_idx = ftile
                    if ftile in (0, 1) and ((idx + fl + b) % 5 == 0):
                        t_idx = 1 - ftile
                    tl_, vb_, tr2, vt2 = TILE_UV[t_idx]
                    emit_facade_quad(scene, fr, a0, a1, wy0, wy0 + wh, "ShopSign_WinAtlasDE",
                                     uvs=[(tl_, vb_), (tr2, vb_), (tr2, vt2), (tl_, vt2)], d=0.040)
        # Entry door on non-shop main face
        if is_main and not has_shop and L >= 5.0:
            u_d = L * (0.25 if idx % 2 == 0 else 0.75)
            y0 = ptop + 0.05
            y1 = min(ptop + 2.30, eave - 0.2)
            # stone door surround
            emit_facade_quad(scene, fr, u_d - 0.82, u_d + 0.82, y0, y1 + 0.18, "SandstoneTrimDE", uv_scale=2.0, d=0.030)
            emit_facade_quad(scene, fr, u_d - 0.68, u_d + 0.68, y0, y1, "DarkMetalFrameDE", uv_scale=2.0, d=0.050)
            emit_facade_quad(scene, fr, u_d - 0.52, u_d + 0.52, y0 + 0.06, y1 - 0.10, "THA7WindowAtlasDE",
                             uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)], d=0.065)
            do_th_ad = True
            # door threshold step
            p_st = fpt(fr, u_d, 0.0, 0.18)
            if not scene.fsb.has_asphalt_pad(p_st[0], p_st[2], pad=0.12):
                add_obox(scene, p_st[0], p_st[2], y0 - 0.28, y0 + 0.02, 1.75, 0.34,
                         math.atan2(fr["uz"], fr["ux"]), "PlazaGraniteDE", uv_scale=2.0)
            # entrance canopy (larger for prominent buildings)
            cx_d = fpt(fr, u_d, y1 + 0.12, 0.35)
            pts_can = [fpt(fr, u_d + du, 0.0, dd) for du in (-1.10, 1.10) for dd in (0.0, 1.05)]
            if not any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.14) for p in pts_can):
                add_obox(scene, cx_d[0], cx_d[2], y1 + 0.06, y1 + 0.17, 2.15, 0.92,
                         math.atan2(fr["uz"], fr["ux"]), "DarkMetalFrameDE", uv_scale=2.0)
                # canopy fascia trim
                emit_facade_quad(scene, fr, u_d - 1.02, u_d + 1.02, y1 + 0.17, y1 + 0.28, "SandstoneTrimDE", d=0.96)
    return do_th_ad


def decorate_building(scene, bh, fp, st, idx, block_key, meta, mode):
    n_edges = len(fp)
    faces = [bh.faces[str(i)] for i in range(n_edges)]
    main_i = max(range(n_edges), key=lambda i: faces[i]["L"])
    fr_main = faces[main_i]
    ptop = bh.plinth_top_y
    eave = bh.eave_y
    fh = bh.floor_h
    floors = bh.floors
    wall_mat = st["wall_mat"]
    roof = st["roof"]
    roof_mat = st["roof_mat"]
    cx, cz = centroid(fp)
    area = abs(signed_area(fp))
    custom = st.get("custom")
    # 1) stringcourses, roof cornice, and stone corner quoins for old plaster buildings
    tight = (block_key == "b7")
    is_b1 = (block_key == "b1")
    if st.get("tile") in (0, 1, 2) and not st.get("modern") and not st.get("garage") and floors >= 2:
        cside_c = [corridor_face(fr, 58.0) for fr in faces]
        for ei, fr in enumerate(faces):
            if fr["L"] < 4.0:
                continue
            is_main_f = (ei == main_i)
            allee_f = cside_c[ei]
            if tight and not (is_main_f or allee_f):
                # Cycle 9: further B7 secondary-face trim threshold (safely below 2.18 MiB while keeping 84/512)
                if not (area >= 600.0 and fr["L"] >= 10.0 and block_key == "b7"):
                    continue
            if is_b1 and not (is_main_f or allee_f):
                continue
            # Cycle 6: vertex-lean tiny sheds (area < 92) keep only eave cornice + plinth band (free ~600v on B7/B3)
            tiny_shed = (area < 92.0 and not is_main_f)
            if tiny_shed:
                continue
            # horizontal stringcourse bands every floor (cap 4; 3 on tight b7)
            for fl in range(1, min(floors, 3 if (tight or is_b1) else 5)):
                yb = ptop + fl * fh - 0.07
                emit_facade_quad(scene, fr, 0.0, fr["L"], yb, yb + 0.15, "TrimStoneDE", uv_scale=2.0, d=0.048)
            # roof eave cornice (stronger projecting band)
            emit_facade_quad(scene, fr, 0.0, fr["L"], eave - 0.34, eave - 0.14, "SandstoneTrimDE", uv_scale=2.0, d=0.070)
            emit_facade_quad(scene, fr, 0.0, fr["L"], ptop - 0.16, ptop + 0.15, "SandstoneSillDE", uv_scale=2.0, d=0.055)
            # Cycle 7/8: subtle rainwater weathering streaks & plinth damp band on Gruenderzeit Allee frontages (incl. B7)
            if is_main_f and area >= 145.0 and fr["L"] >= 8.5:
                if (not tight) or block_key == "b7":
                    for (uf_, uw_) in ((fr["L"] * 0.16, 0.24), (fr["L"] * 0.78, 0.30)):
                        emit_facade_quad(scene, fr, uf_, uf_ + uw_, eave - 2.35, eave - 0.36,
                                         "PlasterStainDE", uv_scale=2.0, d=0.038)
                emit_facade_quad(scene, fr, 0.0, fr["L"], ptop + 0.15, ptop + 0.58,
                                 "PlasterStainDE", uv_scale=2.4, d=0.036)
            # corner quoin strips (alternating blocks near both ends) — restored on B7 corridor faces too
            if fr["L"] >= 7.0 and (area >= 110.0 or allee_f):
                nq = 2 if (tight or is_b1) else 4
                for u_e in (0.0, fr["L"]):
                    for qk in range(nq):
                        if qk % 2 == 0:
                            ua, ub = (u_e, u_e + 0.46) if u_e == 0.0 else (u_e - 0.46, u_e)
                        else:
                            ua, ub = (u_e, u_e + 0.32) if u_e == 0.0 else (u_e - 0.32, u_e)
                        yq = ptop + qk * (floor_h_avg := (eave - ptop) / max(1, floors) * 0.98) + 0.10
                        emit_facade_quad(scene, fr, ua, ub, yq, yq + 0.56, "SandstoneTrimDE", uv_scale=2.0, d=0.052)
    # 1b) modern blocks: vertical brise-soleil fins, recessed balcony bands, penthouse & roof HVAC
    if st.get("modern") and not st.get("garage") and roof == "flat":
        fr_m = fr_main
        if fr_m["L"] >= 8.0:
            y_fin0 = ptop + fh * (0.9 if st.get("shop") else 0.2)
            y_fin1 = eave - 0.28
            if y_fin1 - y_fin0 >= 2.2:
                _add_brise_fins(scene, fr_m, y_fin0, y_fin1,
                                spacing=3.0 if tight else (2.6 if area >= 280 else 3.2),
                                proj=0.42, wing=0.16, n_max=9 if tight else 10)
        # recessed balcony bands on secondary faces of tall office / hotel blocks
        if floors >= 3 and area >= 220.0:
            sec_faces = sorted([i for i in range(n_edges) if i != main_i and faces[i]["L"] >= 6.5],
                               key=lambda i: -faces[i]["L"])
            n_bal_faces = (1 if (tight and area < 420.0) else 2)
            for k_s, fi in enumerate(sec_faces[:n_bal_faces]):
                fr_s = faces[fi]
                for fl in range(1, min(floors, 5)):
                    _add_balcony_band(scene, fr_s, ptop + fl * fh + 0.15, depth=1.15, glass=True,
                                      flowers=(fl == 2 and block_key in ("b3", "b4", "b6", "b7")))
        # rooftop penthouse / mechanical bulkheads
        top_y = eave + 0.55
        cx_r, cz_r = cx, cz

        def roof_unit(ox, oz, L_, D_, H_, mat_):
            px_, pz_ = cx_r + ox, cz_r + oz
            if not point_in_poly(px_, pz_, shrink(fp, 0.80)):
                return
            add_world_box(scene, px_ - L_ * 0.5, top_y, pz_ - D_ * 0.5,
                          px_ + L_ * 0.5, top_y + H_, pz_ + D_ * 0.5, mat_, uv_scale=2.0)
            if H_ >= 1.5:
                add_world_box(scene, px_ - L_ * 0.5 - 0.14, top_y + H_, pz_ - D_ * 0.5 - 0.14,
                              px_ + L_ * 0.5 + 0.14, top_y + H_ + 0.14, pz_ + D_ * 0.5 + 0.14, "ConcreteMidDE", uv_scale=2.0)
        if area >= 240.0:
            roof_unit(0.0, 1.4, min(5.6, 6.0), min(3.2, 4.0), 2.35, wall_mat)
            roof_unit(-2.6, -1.6, 2.1, 1.6, 1.25, "plaster_grey_de")
            if area >= 480.0:
                roof_unit(3.2, -1.2, 2.4, 1.8, 1.35, "GalvSteelDE")
                roof_unit(-3.0, 2.2, 2.2, 1.5, 1.15, "plaster_grey_de")
        elif area >= 110.0:
            roof_unit(-1.4, 0.8, 1.8, 1.3, 1.15, "plaster_grey_de")
    # 2) Erker bay windows on prominent Gruenderzeit buildings
    if st.get("bay"):
        fr = fr_main
        L = fr["L"]
        if L >= 7.0:
            u_c = L * 0.5 if custom is None else L * 0.32
            w = 1.85
            d_out = 0.72
            y0_b = ptop + fh * 1.0
            y1_b = ptop + fh * min(3.0, float(floors)) - 0.15
            if y1_b - y0_b >= 2.2:
                # check projected bay clear of asphalt
                pts_chk = []
                for uu in (u_c - w * 0.5, u_c + w * 0.5):
                    for dd in (0.05, d_out + 0.55):
                        p = fpt(fr, uu, 0.0, dd)
                        pts_chk.append((p[0], p[2]))
                if not any(scene.fsb.has_asphalt_pad(px, pz, pad=0.16) for px, pz in pts_chk):
                    c_b = fpt(fr, u_c, 0.0, d_out * 0.5 + 0.02)
                    yaw_f = math.atan2(fr["uz"], fr["ux"])
                    add_obox(scene, c_b[0], c_b[2], y0_b, y1_b, w, d_out,
                             yaw_f, wall_mat, uv_scale=2.4, top_mat=wall_mat)
                    # cap slab
                    c_cap = fpt(fr, u_c, 0.0, d_out * 0.5 + 0.02)
                    add_obox(scene, c_cap[0], c_cap[2], y1_b, y1_b + 0.16, w + 0.18, d_out + 0.16,
                             yaw_f, "TrimStoneDE", uv_scale=2.0)
                    # bay front windows
                    fl_b = 1
                    while fl_b < floors and (ptop + fl_b * fh + 0.9) < y1_b - 0.5:
                        wy = ptop + fl_b * fh + 0.82
                        wh = min(1.55, fh - 1.0)
                        if wy + wh <= y1_b - 0.15:
                            emit_facade_quad(scene, fr, u_c - 0.66, u_c + 0.66, wy, wy + wh,
                                             "ShopSign_WinAtlasDE",
                                             uvs=[(0.0, 0.5), (0.5, 0.5), (0.5, 1.0), (0.0, 1.0)],
                                             d=d_out + 0.045)
                        fl_b += 1
    # 3) balconies on a secondary face
    if st.get("balcony"):
        cands = [i for i in range(n_edges) if i != main_i and faces[i]["L"] >= 6.0]
        if cands:
            fr = faces[cands[idx % len(cands)]]
            u_c = fr["L"] * 0.5
            for fl in range(1, min(floors, 4)):
                wy = ptop + fl * fh
                pts_chk = [fpt(fr, u_c + du, 0.0, dd) for du in (-1.15, 1.15) for dd in (0.05, 1.20)]
                if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.12) for p in pts_chk):
                    continue
                yaw_f = math.atan2(fr["uz"], fr["ux"])
                c_b = fpt(fr, u_c, 0.0, 0.52)
                add_obox(scene, c_b[0], c_b[2], wy - 0.06, wy + 0.10, 2.1, 1.0, yaw_f, "ConcreteMidDE", uv_scale=2.0)
                c_r = fpt(fr, u_c, 0.0, 1.02)
                add_obox(scene, c_r[0], c_r[2], wy + 0.12, wy + 1.02, 2.1, 0.06, yaw_f, "GalvSteelDE", uv_scale=1.5)
                # Cycle 5: balcony flower box with colorful blooms along outer rail
                if fl == 1 and block_key in ("b3", "b4", "b6", "b7"):
                    c_fb = fpt(fr, u_c, 0.0, 1.08)
                    add_obox(scene, c_fb[0], c_fb[2], wy + 0.80, wy + 1.06, 1.85, 0.22, yaw_f, "ParkWoodDE", uv_scale=1.4)
                    bloom_mat = "AwningRedDE" if idx % 3 == 0 else ("AwningBlueDE" if idx % 3 == 1 else "BotanicalLeafMaskDE")
                    emit_facade_quad(scene, fr, u_c - 0.86, u_c + 0.86, wy + 1.06, wy + 1.34, bloom_mat, d=1.10)
    # 4) chimneys / dormers / roof clutter
    if roof in ("gable", "hip"):
        r_h = bh.roof_h if n_edges == 4 else st.get("_custom_roof_h", 2.6)
        if area >= 85.0 and (idx % 2 == 0 or custom):
            # ridge direction: longest edge of orect meta if available else main face
            yaw = meta["yaw_rad"] if meta else math.atan2(fr_main["uz"], fr_main["ux"])
            ca, sa = math.cos(yaw), math.sin(yaw)
            for sgn_t in ((-0.22, 0.0) if (area < 190 or is_b1) else (-0.26, 0.0, 0.24)):
                off = sgn_t * (meta["length"] if meta else fr_main["L"])
                px = cx + off * ca - (-0.3) * sa
                pz = cz + off * sa + (-0.3) * ca
                if not point_in_poly(px, pz, fp) and not point_in_poly(px, pz, shrink(fp, 0.92)):
                    continue
                if any(scene.fsb.has_asphalt_pad(px + ox, pz + oz, pad=0.20)
                       for ox in (-0.50, 0.0, 0.50) for oz in (-0.50, 0.0, 0.50)):
                    continue
                yb = eave + r_h * 0.55
                yt = eave + r_h + 0.55
                mat_c = "brick_red_de" if (idx % 2 == 0 and not is_b1) else ("PlasterRoseDE" if is_b1 else "plaster_grey_de")
                add_world_box(scene, px - 0.26, yb, pz - 0.26, px + 0.26, yt, pz + 0.26, mat_c, uv_scale=2.0)
                add_world_box(scene, px - 0.34, yt, pz - 0.34, px + 0.34, yt + 0.12, pz + 0.34, "plinth_dark_de", uv_scale=2.0)
        # dormers on main roof slope
        nd = st.get("dormers", 0)
        if is_b1:
            nd = 1 if (nd and area >= 320.0) else 0
        if nd and meta:
            yaw = meta["yaw_rad"]
            ca, sa = math.cos(yaw), math.sin(yaw)
            # place along ridge direction, offset toward main face side (+normal)
            nx, nz = fr_main["nx"], fr_main["nz"]
            spots = (-0.24, 0.22) if nd >= 2 else (0.0,)
            for sfrac in spots:
                off = sfrac * (meta["length"] if meta else fr_main["L"])
                # inside roof slope near facade: distance inward from eave line
                px = cx + off * ca - (meta["width"] * 0.28) * sa + nx * 0.0
                pz = cz + off * sa + (meta["width"] * 0.28) * ca + nz * 0.0
                # push toward the main face side by 0.25 width
                px = cx + off * ca + nx * (meta["width"] * 0.22)
                pz = cz + off * sa + nz * (meta["width"] * 0.22)
                if not point_in_poly(px, pz, fp):
                    continue
                yaw_d = math.atan2(fr_main["uz"], fr_main["ux"])
                add_obox(scene, px, pz, eave + 0.15, eave + 1.45, 1.45, 1.55, yaw_d, wall_mat, uv_scale=2.2)
                add_obox(scene, px, pz, eave + 1.45, eave + 1.68, 1.60, 1.72, yaw_d, roof_mat, uv_scale=2.2)
                # tiny dormer front window
                emit_facade_quad(scene, fr_main, 0, 0, 0, 0, "DarkMetalFrameDE", d=0.0) if False else None
    elif roof == "flat" and not st.get("garage"):
        top_y = eave + 0.55
        # HVAC / solar units
        def place_roof_box(ox, oz, L, D, H, mat):
            px, pz = cx + ox, cz + oz
            if not point_in_poly(px, pz, shrink(fp, 0.86)):
                return
            add_world_box(scene, px - L * 0.5, top_y, pz - D * 0.5, px + L * 0.5, top_y + H, pz + D * 0.5, mat, uv_scale=2.0)
        if area >= 120.0:
            place_roof_box(-1.6, 0.8, 1.8, 1.3, 1.15, "plaster_grey_de")
            if area >= 260.0:
                place_roof_box(2.2, -1.2, 2.0, 1.4, 1.05, "ConcreteLightDE")
        # Cycle 5: richer tilted south-facing solar PV arrays & skylight strips on flat commercial/campus sheds
        if block_key in ("b4", "b5", "b6", "b7"):
            if area >= 140.0 and (idx % 2 == 0 or area >= 320.0):
                sl = min(7.2, max(3.2, math.sqrt(area) * 0.24))
                yaw_r = (meta["yaw_rad"] if meta else math.atan2(fr_main["uz"], fr_main["ux"]))
                # verify panel footprint centre inside roof polygon
                if point_in_poly(cx - 0.6, cz + 1.0, shrink(fp, 0.80)):
                    _add_roof_solar_array(scene, cx - 0.6, cz + 1.1, top_y + 0.02, sl, yaw_r, rows=1)
            if area >= 260.0 and idx % 2 == 1:
                skl = min(6.4, max(3.0, math.sqrt(area) * 0.20))
                yaw_r = (meta["yaw_rad"] if meta else math.atan2(fr_main["uz"], fr_main["ux"]))
                if point_in_poly(cx + 1.2, cz - 1.8, shrink(fp, 0.82)):
                    _add_roof_skylight_strip(scene, cx + 1.2, cz - 1.8, top_y + 0.01, skl, yaw_r)
        elif area >= 220.0 and (idx % 2 == 0):
            # solar panel strip (B1-B3)
            px, pz = cx + 0.4, cz - 1.7
            if point_in_poly(px, pz, shrink(fp, 0.84)):
                add_world_box(scene, px - 2.6, top_y, pz - 1.1, px + 2.6, top_y + 0.08, pz + 1.1, "SolarBlueDE", uv_scale=1.5)
                add_world_box(scene, px - 2.4, top_y - 0.10, pz - 0.95, px + 2.4, top_y + 0.02, pz + 0.95, "GalvSteelDE", uv_scale=2.0)
        # Cycle 8: tilted south-facing PV arrays on B1 flat annexes (Kindergarten & small modern sheds)
        if block_key == "b1" and area >= 80.0 and area <= 420.0:
            yaw_r = (meta["yaw_rad"] if meta else math.atan2(fr_main["uz"], fr_main["ux"]))
            sl_pv = min(4.6, max(2.8, math.sqrt(area) * 0.24))
            sh_pv = shrink(fp, 0.80)
            # candidate offsets: clear of roof_unit / HVAC boxes placed in decorate_building
            if area >= 240.0:
                cands_pv = ((0.0, -4.5), (0.0, -3.8), (3.0, -3.2), (-3.0, -3.2))
            else:
                cands_pv = ((0.0, -1.5), (0.8, -1.2), (-0.8, -1.2), (0.0, 1.5))
            ca_p, sa_p = math.cos(yaw_r), math.sin(yaw_r)
            for (ox_, oz_) in cands_pv:
                pcx_, pcz_ = cx + ox_, cz + oz_
                ok_p = True
                for uu in (-sl_pv * 0.5, 0.0, sl_pv * 0.5):
                    for vv in (-1.0, 0.0, 1.0):
                        qx = pcx_ + uu * ca_p - vv * sa_p
                        qz = pcz_ + uu * sa_p + vv * ca_p
                        if not point_in_poly(qx, qz, sh_pv):
                            ok_p = False
                            break
                    if not ok_p:
                        break
                if ok_p:
                    # ensure clear of axis-aligned HVAC boxes on B1 flat roofs
                    p_zs = [pcz_ + uu * sa_p - vv * ca_p for uu in (-sl_pv * 0.5, sl_pv * 0.5) for vv in (-1.0, 1.0)]
                    p_xs = [pcx_ + uu * ca_p + vv * sa_p for uu in (-sl_pv * 0.5, sl_pv * 0.5) for vv in (-1.0, 1.0)]
                    bad_p = False
                    for (bx_, bz_, bL_, bD_) in ((-1.6, 0.8, 1.8, 1.3), (-1.4, 0.8, 1.8, 1.3), (0.0, 1.4, 5.6, 3.2), (-2.6, -1.6, 2.1, 1.6)):
                        if not (max(p_xs) + 0.25 < cx + bx_ - bL_ * 0.5 or min(p_xs) - 0.25 > cx + bx_ + bL_ * 0.5
                                or max(p_zs) + 0.25 < cz + bz_ - bD_ * 0.5 or min(p_zs) - 0.25 > cz + bz_ + bD_ * 0.5):
                            bad_p = True
                            break
                    if not bad_p:
                        _add_roof_solar_array(scene, pcx_, pcz_, top_y + 0.02, sl_pv, yaw_r, rows=1)
                        break
        # Cycle 6: sedum green-roof strips, parapet safety railings & deck condenser on B4-B6 flat decks
        if block_key in ("b4", "b5", "b6") and area >= 120.0:
            _decorate_flat_roof_green(scene, fr_main, faces, fp, main_i, cx, cz, eave, area, meta, block_key)
    # 5) custom hero decorations
    if custom in ("schulamt", "luisenschule"):
        y_c = eave - 0.9
        wall_sign(scene, fr_main, "STAATLICHES SCHULAMT" if custom == "schulamt" else "LUISENSCHULE", y_c, w=5.6, d=0.10)
        if custom == "schulamt":
            decorate_schulamt(scene, bh, fr_main, fp)
    elif custom == "uni":
        if st.get("sign"):
            wall_sign(scene, fr_main, st["sign"], eave - 0.85, w=5.0, d=0.10)
        add_entrance_canopy(scene, bh, fr_main, fp, width=4.6, depth=1.7, col_mat="ConcreteLightDE")
    elif custom == "sporthalle":
        decorate_sporthalle(scene, bh, fr_main, fp)
    elif custom == "awo":
        wall_sign(scene, fr_main, "AWO NORDHESSEN", eave - 0.95, w=5.4, d=0.10)
        add_entrance_canopy(scene, bh, fr_main, fp, width=4.2, depth=1.8, col_mat="GalvSteelDE")
        if fr_main["L"] >= 10.0:
            _add_brise_fins(scene, fr_main, ptop + fh * 1.0, eave - 0.3, spacing=2.4, proj=0.44, wing=0.16)
            _add_balcony_band(scene, faces[(main_i + 1) % n_edges], ptop + fh * 2.0 + 0.15, depth=1.2, glass=True)
    elif custom == "breithaupt":
        wall_sign(scene, fr_main, "BREITHAUPT & SOHN", eave - 0.95, w=5.6, d=0.10)
        add_entrance_canopy(scene, bh, fr_main, fp, width=3.6, depth=1.5, col_mat="GalvSteelDE")
    elif st.get("sign") and st.get("modern") and not st.get("shop"):
        wall_sign(scene, fr_main, st["sign"], eave - 0.85, w=4.4, d=0.09)


def add_entrance_canopy(scene, bh, fr, fp, width=4.4, depth=1.7, col_mat="GalvSteelDE"):
    u_c = fr["L"] * 0.5
    y = bh.plinth_top_y + min(3.35, bh.floor_h * 0.95)
    # check canopy projection clear of asphalt
    pts_chk = [fpt(fr, u_c + du, 0.0, dd) for du in (-width * 0.5 - 0.1, width * 0.5 + 0.1) for dd in (0.05, depth + 0.15)]
    if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.14) for p in pts_chk):
        return
    yaw = math.atan2(fr["uz"], fr["ux"])
    c_can = fpt(fr, u_c, 0.0, depth * 0.5)
    add_obox(scene, c_can[0], c_can[2], y, y + 0.18, width, depth, yaw, "DarkMetalFrameDE", uv_scale=2.0)
    # two slender posts grounded
    for du in (-width * 0.5 + 0.25, width * 0.5 - 0.25):
        p = fpt(fr, u_c + du, 0.0, depth - 0.22)
        gy = float(scene.ground_y(p[0], p[2]))
        add_wcyl(scene, p[0], p[2], gy - 0.35, y, 0.075, col_mat, segs=8)
    # glass door / lobby panel behind canopy
    gy0 = bh.plinth_top_y + 0.06
    gy1 = min(bh.eave_y - 0.2, gy0 + min(2.75, bh.floor_h - 0.35))
    emit_facade_quad(scene, fr, u_c - width * 0.30, u_c + width * 0.30, gy0 + 0.26, gy1, "ShopSign_ShopBayDE",
                     uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], d=0.05)


def decorate_schulamt(scene, bh, fr_main, fp):
    """Symmetrical neoclassical entrance portico, steps, pilasters, entablature & wall sign."""
    u_c = fr_main["L"] * 0.5
    yaw = math.atan2(fr_main["uz"], fr_main["ux"])
    nx, nz = fr_main["nx"], fr_main["nz"]
    p_c = fpt(fr_main, u_c, 0.0, 0.0)
    gx = float(scene.ground_y(p_c[0], p_c[2]))
    ytop = bh.plinth_top_y + min(4.8, bh.floor_h * 1.6)
    # projection clear?
    pts_chk = [fpt(fr_main, u_c + du, 0.0, dd) for du in (-3.0, 3.0) for dd in (0.05, 2.6)]
    if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.05) for p in pts_chk):
        return
    # 4 stone pilasters
    for du in (-2.35, -0.85, 0.85, 2.35):
        p = fpt(fr_main, u_c + du, 0.0, 0.22)
        add_obox(scene, p[0], p[2], bh.plinth_top_y - 0.05, ytop, 0.58, 0.46, yaw, "TrimStoneDE", uv_scale=2.0)
    # entablature
    p_e = fpt(fr_main, u_c, 0.0, 0.24)
    add_obox(scene, p_e[0], p_e[2], ytop, ytop + 0.72, 6.2, 0.86, yaw, "TrimStoneDE", uv_scale=2.0)
    # door behind portico
    y0 = bh.plinth_top_y + 0.05
    y1 = bh.plinth_top_y + 3.0
    emit_facade_quad(scene, fr_main, u_c - 1.15, u_c + 1.15, y0, y1, "DarkWoodDE", uv_scale=2.0, d=0.05)
    emit_facade_quad(scene, fr_main, u_c - 0.45, u_c + 0.45, y0 + 0.2, y1 - 0.25, "THA7WindowAtlasDE",
                     uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)], d=0.065)
    # 3 wide granite entrance steps
    for k in range(3):
        dep = 2.4 - k * 0.55
        p_s = fpt(fr_main, u_c, 0.0, dep * 0.5 + 0.03)
        y_top = bh.plinth_top_y + 0.08 - k * 0.15
        add_obox(scene, p_s[0], p_s[2], y_top - 0.24, y_top, 6.6 - k * 0.4, dep, yaw, "PlazaGraniteDE", uv_scale=2.0)
    # sign above entablature
    wall_sign(scene, fr_main, "STAATLICHES SCHULAMT", ytop + 1.25, w=5.4, d=0.12, u_c=u_c)


def decorate_sporthalle(scene, bh, fr_main, fp):
    """Sports hall large south glazing, portal canopy, wall letters, roof skylights."""
    emit_fl = bh.eave_y - 0.2
    wall_sign(scene, fr_main, "SPORTHALLE KOENIGSTOR", emit_fl - 0.55, w=6.2, d=0.12)
    add_entrance_canopy(scene, bh, fr_main, fp, width=6.4, depth=2.3, col_mat="GalvSteelDE")
    # tall hall windows on both long faces (already tile3); add high clerestory strip
    for ei in range(len(fp)):
        fr = bh.faces[str(ei)]
        if fr["L"] >= 20.0:
            y0 = bh.plinth_top_y + bh.floors * bh.floor_h * 0.62
            y1 = bh.eave_y - 0.35
            if y1 - y0 >= 1.2:
                nb = max(2, int(fr["L"] / 4.2))
                bw = fr["L"] / nb
                for b in range(nb):
                    uc = (b + 0.5) * bw
                    emit_facade_quad(scene, fr, uc - bw * 0.4, uc + bw * 0.4, y0, y1, "ShopSign_WinAtlasDE",
                                     uvs=[(0.5, 0.0), (1.0, 0.0), (1.0, 0.5), (0.5, 0.5)], d=0.04)
    # roof skylight strips + HVAC on flat deck
    cx, cz = centroid(fp)
    top = bh.eave_y + 0.55
    for ox in (-11.0, 0.0, 11.0):
        px = cx + ox
        if point_in_poly(px, cz, shrink(fp, 0.9)):
            add_world_box(scene, px - 0.85, top, cz - 9.0, px + 0.85, top + 0.10, cz + 9.0, "GlassCurtainDE", uv_scale=2.0)


# ==============================================================================
# Custom bespoke heroes
# ==============================================================================
def build_kreuzkirche(scene):
    """Gsaenger-style Kreuzkirche: round drum + copper ribbed dome + lucarnes + rose oculus,
    connector wing with gothic portal, 43.6m square tower with 4 clocks + 5 slate cone spires."""
    gy = float(scene.ground_y(5020.0, -6744.0))
    g_t = float(scene.ground_y(5044.0, -6731.4))
    g_c = float(scene.ground_y(5034.0, -6731.3))
    ybase = min(gy, g_t, g_c) - 1.6

    # ---------- 1) Round sanctuary drum ----------
    cx, cz = 5020.0, -6744.0
    R = 13.6
    N = 16
    wall_top = gy + 15.2
    # plinth ring
    for k in range(N):
        a0 = math.tau * k / N
        a1 = math.tau * (k + 1) / N
        p0 = (cx + (R + 0.16) * math.cos(a0), 0.0, cz + (R + 0.16) * math.sin(a0))
        p1 = (cx + (R + 0.16) * math.cos(a1), 0.0, cz + (R + 0.16) * math.sin(a1))
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        emit_face_w(scene, [(p0[0], ybase, p0[2]), (p1[0], ybase, p1[2]),
                            (p1[0], gy + 1.15, p1[2]), (p0[0], gy + 1.15, p0[2])],
                    "ChurchPlinthStoneDE", (nx_, 0.0, nz_), uv_scale=2.6)
    # main drum wall (stone_wall_de PBR)
    for k in range(N):
        a0 = math.tau * k / N
        a1 = math.tau * (k + 1) / N
        p0x, p0z = cx + R * math.cos(a0), cz + R * math.sin(a0)
        p1x, p1z = cx + R * math.cos(a1), cz + R * math.sin(a1)
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        emit_face_w(scene, [(p0x, gy + 1.1, p0z), (p1x, gy + 1.1, p1z),
                            (p1x, wall_top, p1z), (p0x, wall_top, p0z)],
                    "stone_wall_de", (nx_, 0.0, nz_), uv_scale=3.2)
    # cornice ring
    Rc = R + 0.42
    for k in range(N):
        a0 = math.tau * k / N
        a1 = math.tau * (k + 1) / N
        p0x, p0z = cx + Rc * math.cos(a0), cz + Rc * math.sin(a0)
        p1x, p1z = cx + Rc * math.cos(a1), cz + Rc * math.sin(a1)
        q0x, q0z = cx + R * math.cos(a0), cz + R * math.sin(a0)
        q1x, q1z = cx + R * math.cos(a1), cz + R * math.sin(a1)
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        y_c0, y_c1 = wall_top - 0.30, wall_top + 0.52
        # outer face
        emit_face_w(scene, [(p0x, y_c0, p0z), (p1x, y_c0, p1z), (p1x, y_c1, p1z), (p0x, y_c1, p0z)],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.4)
        # fascia band below cornice
        emit_face_w(scene, [(p0x, wall_top - 1.15, p0z), (p1x, wall_top - 1.15, p1z),
                            (p1x, wall_top - 0.72, p1z), (p0x, wall_top - 0.72, p0z)],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.4)
        # top ring
        emit_face_w(scene, [(p0x, y_c1, p0z), (p1x, y_c1, p1z), (q1x, y_c1, q1z), (q0x, y_c1, q0z)],
                    "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.4)
    # Cycle 4: articulated stone parapet balustrade (posts + top rail + stone infill panels) on drum cornice
    R_bal = R + 0.72
    y_b0, y_b1 = wall_top + 0.52, wall_top + 1.28
    N_bal = 24
    for k in range(N_bal):
        a_m = math.tau * (k + 0.5) / N_bal
        nx_, nz_ = math.cos(a_m), math.sin(a_m)
        tx_, tz_ = -nz_, nx_
        bx_, bz_ = cx + nx_ * R_bal, cz + nz_ * R_bal
        # baluster/pier post every 2nd station, thin baluster post between
        w_post = 0.24 if (k % 2 == 0) else 0.12
        p_bl = (bx_ - tx_ * w_post, y_b0, bz_ - tz_ * w_post)
        p_br = (bx_ + tx_ * w_post, y_b0, bz_ + tz_ * w_post)
        p_tr = (bx_ + tx_ * w_post, y_b1, bz_ + tz_ * w_post)
        p_tl = (bx_ - tx_ * w_post, y_b1, bz_ - tz_ * w_post)
        emit_face_w(scene, [p_bl, p_br, p_tr, p_tl], "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.0)
        if k % 2 == 0:
            emit_face_w(scene, [p_bl, p_tl, p_tr, p_br], "ChurchTrimStoneDE", (-nx_, 0.0, -nz_), uv_scale=2.0)
            # square pier cap
            emit_face_w(scene, [(bx_ - tx_ * 0.28, y_b1, bz_ - tz_ * 0.28), (bx_ + tx_ * 0.28, y_b1, bz_ + tz_ * 0.28),
                                (cx + nx_ * (R_bal - 0.26) + tx_ * 0.28, y_b1 + 0.16, cz + nz_ * (R_bal - 0.26) + tz_ * 0.28),
                                (cx + nx_ * (R_bal - 0.26) - tx_ * 0.28, y_b1 + 0.16, cz + nz_ * (R_bal - 0.26) - tz_ * 0.28)],
                        "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.0)
    # continuous handrail ring cap around balustrade
    for k in range(N):
        a0 = math.tau * k / N
        a1 = math.tau * (k + 1) / N
        p0x, p0z = cx + (R_bal + 0.14) * math.cos(a0), cz + (R_bal + 0.14) * math.sin(a0)
        p1x, p1z = cx + (R_bal + 0.14) * math.cos(a1), cz + (R_bal + 0.14) * math.sin(a1)
        q0x, q0z = cx + (R_bal - 0.14) * math.cos(a0), cz + (R_bal - 0.14) * math.sin(a0)
        q1x, q1z = cx + (R_bal - 0.14) * math.cos(a1), cz + (R_bal - 0.14) * math.sin(a1)
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        emit_face_w(scene, [(p0x, y_b1 + 0.10, p0z), (p1x, y_b1 + 0.10, p1z),
                            (p1x, y_b1 + 0.24, p1z), (p0x, y_b1 + 0.24, p0z)],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.0)
        emit_face_w(scene, [(p0x, y_b1 + 0.24, p0z), (p1x, y_b1 + 0.24, p1z),
                            (q1x, y_b1 + 0.24, q1z), (q0x, y_b1 + 0.24, q0z)],
                    "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.0)
    # 12 tall gothic windows around drum with Cycle 5 deep recessed stone jambs, outer casing & pointed lancet hoods
    for k in range(12):
        ang = math.radians(15.0 + k * 30.0)
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        w, h = 2.65, 8.5
        r_glass = R + 0.045
        r_skin = R + 0.34
        ux_, uz_ = cx + nx_ * r_glass, cz + nz_ * r_glass
        y0w, y1w = gy + 4.1, gy + 4.1 + h
        half_w = w * 0.5
        # outer projecting stone surround casing (connects drum wall plane R to outer skin r_skin)
        # left & right vertical casing cheeks
        for sgn_t in (-1.0, 1.0):
            p_out_a = (cx + nx_ * r_skin + tx_ * sgn_t * (half_w + 0.16), y0w - 0.10, cz + nz_ * r_skin + tz_ * sgn_t * (half_w + 0.16))
            p_out_b = (cx + nx_ * r_skin + tx_ * sgn_t * (half_w + 0.16), y1w + 0.20, cz + nz_ * r_skin + tz_ * sgn_t * (half_w + 0.16))
            p_in_a = (cx + nx_ * (R + 0.01) + tx_ * sgn_t * (half_w + 0.16), y0w - 0.10, cz + nz_ * (R + 0.01) + tz_ * sgn_t * (half_w + 0.16))
            p_in_b = (cx + nx_ * (R + 0.01) + tx_ * sgn_t * (half_w + 0.16), y1w + 0.20, cz + nz_ * (R + 0.01) + tz_ * sgn_t * (half_w + 0.16))
            emit_face_w(scene, [p_out_a, p_out_b, p_in_b, p_in_a],
                        "ChurchTrimStoneDE", (tx_ * sgn_t, 0.0, tz_ * sgn_t), uv_scale=2.2)
        # bottom stone casing sill projecting outward
        emit_face_w(scene, [
            (cx + nx_ * r_skin - tx_ * (half_w + 0.20), y0w - 0.14, cz + nz_ * r_skin - tz_ * (half_w + 0.20)),
            (cx + nx_ * r_skin + tx_ * (half_w + 0.20), y0w - 0.14, cz + nz_ * r_skin + tz_ * (half_w + 0.20)),
            (cx + nx_ * r_skin + tx_ * (half_w + 0.20), y0w + 0.02, cz + nz_ * r_skin + tz_ * (half_w + 0.20)),
            (cx + nx_ * r_skin - tx_ * (half_w + 0.20), y0w + 0.02, cz + nz_ * r_skin - tz_ * (half_w + 0.20))],
            "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.2)
        # 4 inward reveal soffits from outer skin (r_skin) down to glass plane (r_glass)
        emit_face_w(scene, [
            (cx + nx_ * r_skin - tx_ * half_w, y0w, cz + nz_ * r_skin - tz_ * half_w),
            (cx + nx_ * r_skin - tx_ * half_w, y1w, cz + nz_ * r_skin - tz_ * half_w),
            (ux_ - tx_ * half_w, y1w, uz_ - tz_ * half_w),
            (ux_ - tx_ * half_w, y0w, uz_ - tz_ * half_w)],
            "ChurchTrimStoneDE", (tx_, 0.0, tz_), uv_scale=2.2)
        emit_face_w(scene, [
            (cx + nx_ * r_skin + tx_ * half_w, y0w, cz + nz_ * r_skin + tz_ * half_w),
            (cx + nx_ * r_skin + tx_ * half_w, y1w, cz + nz_ * r_skin + tz_ * half_w),
            (ux_ + tx_ * half_w, y1w, uz_ + tz_ * half_w),
            (ux_ + tx_ * half_w, y0w, uz_ + tz_ * half_w)],
            "ChurchTrimStoneDE", (-tx_, 0.0, -tz_), uv_scale=2.2)
        # deep carved stone sill & pointed gothic hood / lintel
        emit_face_w(scene, [
            (cx + nx_ * r_skin - tx_ * (half_w + 0.18), y0w, cz + nz_ * r_skin - tz_ * (half_w + 0.18)),
            (cx + nx_ * r_skin + tx_ * (half_w + 0.18), y0w, cz + nz_ * r_skin + tz_ * (half_w + 0.18)),
            (cx + nx_ * (r_skin + 0.02) + tx_ * (half_w + 0.10), y0w + 0.46, cz + nz_ * (r_skin + 0.02) + tz_ * (half_w + 0.10)),
            (cx + nx_ * (r_skin + 0.02) - tx_ * (half_w + 0.10), y0w + 0.46, cz + nz_ * (r_skin + 0.02) - tz_ * (half_w + 0.10))],
            "ChurchTrimStoneDE", (nx_, 0.35, nz_), uv_scale=2.2)
        # gothic pointed hood surround: 2 sloped cheek strips meeting at apex + horizontal cornice cap
        apex_y = y1w + 1.05
        for sgn_t in (-1.0, 1.0):
            emit_face_w(scene, [
                (cx + nx_ * r_skin + tx_ * sgn_t * (half_w + 0.22), y1w - 0.15, cz + nz_ * r_skin + tz_ * sgn_t * (half_w + 0.22)),
                (cx + nx_ * r_skin + tx_ * sgn_t * (half_w + 0.38), y1w + 0.20, cz + nz_ * r_skin + tz_ * sgn_t * (half_w + 0.38)),
                (cx + nx_ * r_skin - tx_ * sgn_t * 0.05, apex_y, cz + nz_ * r_skin - tz_ * sgn_t * 0.05),
                (cx + nx_ * r_skin + tx_ * 0.0, apex_y - 0.50, cz + nz_ * r_skin + tz_ * 0.0)],
                "ChurchTrimStoneDE", (nx_, 0.6, nz_), uv_scale=2.1)
            emit_face_w(scene, [
                (cx + nx_ * r_skin + tx_ * sgn_t * half_w, y1w, cz + nz_ * r_skin + tz_ * sgn_t * half_w),
                (cx + nx_ * r_skin + tx_ * sgn_t * (half_w + 0.20), y1w + 0.15, cz + nz_ * r_skin + tz_ * sgn_t * (half_w + 0.20)),
                (cx + nx_ * r_glass + tx_ * sgn_t * 0.04, apex_y - 0.25, cz + nz_ * r_glass + tz_ * sgn_t * 0.04),
                (ux_ + tx_ * 0.0, y1w - 0.05, uz_ + tz_ * 0.0)],
                "BelfryBackDE", (nx_, 0.3, nz_), uv_scale=2.0)
        # recessed gothic stained glass lancet pane at glass plane
        pts = [(ux_ - tx_ * half_w, y0w + 0.08, uz_ - tz_ * half_w),
               (ux_ + tx_ * half_w, y0w + 0.08, uz_ + tz_ * half_w),
               (ux_ + tx_ * half_w, y1w + 0.85, uz_ + tz_ * half_w),
               (ux_ - tx_ * half_w, y1w + 0.85, uz_ - tz_ * half_w)]
        emit_face_w(scene, pts, "ShopSign_GothicWinDE", (nx_, 0.0, nz_),
                    uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # rose oculus above south-east portal side
    ang_r = math.radians(66.0)
    nx_, nz_ = math.cos(ang_r), math.sin(ang_r)
    tx_, tz_ = -nz_, nx_
    urx, urz = cx + nx_ * (R + 0.08), cz + nz_ * (R + 0.08)
    rw = 2.55
    yrc = gy + 12.15
    pts_r = [(urx - tx_ * rw * 0.5, yrc - rw * 0.5, urz - tz_ * rw * 0.5),
             (urx + tx_ * rw * 0.5, yrc - rw * 0.5, urz + tz_ * rw * 0.5),
             (urx + tx_ * rw * 0.5, yrc + rw * 0.5, urz + tz_ * rw * 0.5),
             (urx - tx_ * rw * 0.5, yrc + rw * 0.5, urz - tz_ * rw * 0.5)]
    emit_face_w(scene, pts_r, "ShopSign_ChurchRoseDE", (nx_, 0.0, nz_),
                uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # 12 stone buttresses / piers
    for k in range(12):
        ang = math.tau * k / 12.0
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        r_in, r_out = R - 0.15, R + 0.62
        w = 0.80
        ybot, ytop = ybase, gy + 14.35
        def bp(r_, t_):
            return (cx + nx_ * r_ + tx_ * t_, cz + nz_ * r_ + tz_ * t_)
        a_in_l = bp(r_in, -w * 0.5); a_in_r = bp(r_in, w * 0.5)
        a_out_l = bp(r_out, -w * 0.42); a_out_r = bp(r_out, w * 0.42)
        # outer face
        emit_face_w(scene, [(a_out_l[0], ybot, a_out_l[1]), (a_out_r[0], ybot, a_out_r[1]),
                            (a_out_r[0], ytop, a_out_r[1]), (a_out_l[0], ytop, a_out_l[1])],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.2)
        # left and right side cheeks
        emit_face_w(scene, [(a_in_l[0], ybot, a_in_l[1]), (a_out_l[0], ybot, a_out_l[1]),
                            (a_out_l[0], ytop, a_out_l[1]), (a_in_l[0], ytop, a_in_l[1])],
                    "ChurchTrimStoneDE", (-tx_, 0.0, -tz_), uv_scale=2.2)
        emit_face_w(scene, [(a_out_r[0], ybot, a_out_r[1]), (a_in_r[0], ybot, a_in_r[1]),
                            (a_in_r[0], ytop, a_in_r[1]), (a_out_r[0], ytop, a_out_r[1])],
                    "ChurchTrimStoneDE", (tx_, 0.0, tz_), uv_scale=2.2)
        # sloped cap
        sl_y = ytop + 0.95
        a_cap = bp(r_out, 0.0)
        b_cap = bp(r_in, 0.0)
        emit_face_w(scene, [(a_out_l[0], ytop, a_out_l[1]), (a_out_r[0], ytop, a_out_r[1]),
                            (a_cap[0], sl_y, a_cap[1]), ],
                    "ChurchTrimStoneDE", (nx_, 0.6, nz_), uv_scale=2.2)
        emit_face_w(scene, [(a_out_l[0], ytop, a_out_l[1]), (a_cap[0], sl_y, a_cap[1]), (b_cap[0], ytop, b_cap[1])],
                    "ChurchTrimStoneDE", (-tx_, 0.7, -tz_), uv_scale=2.2)
        emit_face_w(scene, [(a_out_r[0], ytop, a_out_r[1]), (b_cap[0], ytop, b_cap[1]), (a_cap[0], sl_y, a_cap[1])],
                    "ChurchTrimStoneDE", (tx_, 0.7, tz_), uv_scale=2.2)
    # ---------- Copper ribbed dome (smooth 24-segment Gsaenger shell) ----------
    base_d = wall_top + 0.52
    ND = 24
    prof = [
        (14.02, 0.0), (13.82, 1.10), (13.42, 2.30), (12.68, 3.60),
        (11.65, 4.90), (10.35, 6.15), (8.85, 7.35), (7.20, 8.45),
        (5.45, 9.45), (3.75, 10.30), (2.55, 10.95),
    ]
    for bi in range(len(prof) - 1):
        r_a, dy_a = prof[bi]
        r_b, dy_b = prof[bi + 1]
        ya = base_d + dy_a
        yb = base_d + dy_b
        mat_seg = "CopperPatinaDE" if (bi % 2 == 0) else "CopperPatinaLightDE"
        for k in range(ND):
            a0 = math.tau * k / ND
            a1 = math.tau * (k + 1) / ND
            p0 = (cx + r_a * math.cos(a0), ya, cz + r_a * math.sin(a0))
            p1 = (cx + r_a * math.cos(a1), ya, cz + r_a * math.sin(a1))
            p2 = (cx + r_b * math.cos(a1), yb, cz + r_b * math.sin(a1))
            p3 = (cx + r_b * math.cos(a0), yb, cz + r_b * math.sin(a0))
            uv_s = 2.4
            uvs = [(p0[0] / uv_s, p0[2] / uv_s), (p1[0] / uv_s, p1[2] / uv_s),
                   (p2[0] / uv_s, p2[2] / uv_s), (p3[0] / uv_s, p3[2] / uv_s)]
            emit_face_w(scene, [p0, p1, p2, p3], mat_seg, (0.0, 1.0, 0.0), uvs=uvs, smooth=True)
    # 12 BOLD raised dark copper ribs along dome meridians (every 30 deg) — visible at distance
    for k in range(12):
        ang = math.tau * k / 12.0 + 0.13
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        for bi in range(len(prof) - 1):
            r_a, dy_a = prof[bi]
            r_b, dy_b = prof[bi + 1]
            ya, yb = base_d + dy_a + 0.06, base_d + dy_b + 0.06
            ra2, rb2 = r_a + 0.14, r_b + 0.14
            q0 = (cx + nx_ * ra2 - tx_ * 0.17, ya, cz + nz_ * ra2 - tz_ * 0.17)
            q1 = (cx + nx_ * ra2 + tx_ * 0.17, ya, cz + nz_ * ra2 + tz_ * 0.17)
            q2 = (cx + nx_ * rb2 + tx_ * 0.17, yb, cz + nz_ * rb2 + tz_ * 0.17)
            q3 = (cx + nx_ * rb2 - tx_ * 0.17, yb, cz + nz_ * rb2 - tz_ * 0.17)
            emit_face_w(scene, [q0, q1, q2, q3], "ChurchCopperDarkDE", (nx_, 0.45, nz_), uv_scale=1.5)
    # 2 horizontal copper band rings on dome (bolder)
    for (rb_, dyb_) in ((13.84, 1.10), (10.38, 6.15)):
        for k in range(ND):
            a0 = math.tau * k / ND
            a1 = math.tau * (k + 1) / ND
            rr = rb_ + 0.14
            p0 = (cx + rr * math.cos(a0), base_d + dyb_, cz + rr * math.sin(a0))
            p1 = (cx + rr * math.cos(a1), base_d + dyb_, cz + rr * math.sin(a1))
            am = 0.5 * (a0 + a1)
            emit_face_w(scene, [p0, p1, (p1[0], p1[1] + 0.28, p1[2]), (p0[0], p0[1] + 0.28, p0[2])],
                        "ChurchCopperDarkDE", (math.cos(am), 0.12, math.sin(am)), uv_scale=1.8)
    # 4 lucarnes on dome
    dome_rings = [(13.45, 2.35), (11.97, 4.75), (9.65, 7.12)]
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        rr, dyy = 11.55, 5.25
        ux_, uz_ = cx + nx_ * rr, cz + nz_ * rr
        yb0 = base_d + dyy
        # small copper dormer box
        c_c = (ux_ + nx_ * 0.30, uz_ + nz_ * 0.30)
        yaw_l = math.atan2(tx_, nx_)  # not exact box orientation; build explicit 4 faces instead
        w, d, h = 1.45, 1.1, 2.35
        p_bl = (ux_ - tx_ * w * 0.5, yb0, uz_ - tz_ * w * 0.5)
        p_br = (ux_ + tx_ * w * 0.5, yb0, uz_ + tz_ * w * 0.5)
        p_tr = (p_br[0] + nx_ * d, yb0 + h, p_br[2] + nz_ * d)
        p_tl = (p_bl[0] + nx_ * d, yb0 + h, p_bl[2] + nz_ * d)
        # front face
        emit_face_w(scene, [(ux_ - tx_ * w * 0.5, yb0, uz_ - tz_ * w * 0.5),
                            (ux_ + tx_ * w * 0.5, yb0, uz_ + tz_ * w * 0.5),
                            (ux_ + tx_ * w * 0.5, yb0 + h, uz_ + tz_ * w * 0.5),
                            (ux_ - tx_ * w * 0.5, yb0 + h, uz_ - tz_ * w * 0.5)],
                    "CopperPatinaDE", (nx_, 0.0, nz_), uv_scale=2.0)
        # small dark window in lucarne
        emit_face_w(scene, [(ux_ - tx_ * 0.46 + nx_ * 0.02, yb0 + 0.35, uz_ - tz_ * 0.46 + nz_ * 0.02),
                            (ux_ + tx_ * 0.46 + nx_ * 0.02, yb0 + 0.35, uz_ + tz_ * 0.46 + nz_ * 0.02),
                            (ux_ + tx_ * 0.46 + nx_ * 0.02, yb0 + h - 0.35, uz_ + tz_ * 0.46 + nz_ * 0.02),
                            (ux_ - tx_ * 0.46 + nx_ * 0.02, yb0 + h - 0.35, uz_ - tz_ * 0.46 + nz_ * 0.02)],
                    "THA7WindowAtlasDE", (nx_, 0.0, nz_),
                    uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        # lucarne roof cap
        r_a = (ux_ - tx_ * (w * 0.5 + 0.12), yb0 + h, uz_ - tz_ * (w * 0.5 + 0.12))
        r_b = (ux_ + tx_ * (w * 0.5 + 0.12), yb0 + h, uz_ + tz_ * (w * 0.5 + 0.12))
        r_c = (p_br[0] + nx_ * (d + 0.35), yb0 + h - 0.5, p_br[2] + nz_ * (d + 0.35))
        r_d = (p_bl[0] + nx_ * (d + 0.35), yb0 + h - 0.5, p_bl[2] + nz_ * (d + 0.35))
        emit_face_w(scene, [r_a, r_b, r_c, r_d], "ChurchCopperDarkDE", (nx_ * 0.6, 1.0, nz_ * 0.6), uv_scale=2.0)
    # ---------- Lantern / cupola (bolder octagonal Gsaenger cupola with balustrade, cornice, openings & ribbed cap) ----------
    y_l0 = base_d + 11.05
    r_l = 2.85
    NL = 8
    # stone drum collar / balustrade ring at lantern base
    for k in range(NL):
        a0 = math.tau * k / NL + 0.2
        a1 = math.tau * (k + 1) / NL + 0.2
        rb = r_l + 0.42
        p0 = (cx + rb * math.cos(a0), y_l0, cz + rb * math.sin(a0))
        p1 = (cx + rb * math.cos(a1), y_l0, cz + rb * math.sin(a1))
        q0 = (cx + r_l * math.cos(a0), y_l0, cz + r_l * math.sin(a0))
        q1 = (cx + r_l * math.cos(a1), y_l0, cz + r_l * math.sin(a1))
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        # collar outer wall
        emit_face_w(scene, [(p0[0], y_l0 - 0.18, p0[2]), (p1[0], y_l0 - 0.18, p1[2]),
                            (p1[0], y_l0 + 0.36, p1[2]), (p0[0], y_l0 + 0.36, p0[2])],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.2)
        # collar top ring
        emit_face_w(scene, [(p0[0], y_l0 + 0.36, p0[2]), (p1[0], y_l0 + 0.36, p1[2]),
                            (q1[0], y_l0 + 0.36, q1[2]), (q0[0], y_l0 + 0.36, q0[2])],
                    "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.2)
    y_l_base = y_l0 + 0.36
    y_l1 = y_l_base + 3.05
    for k in range(NL):
        a0 = math.tau * k / NL + 0.2
        a1 = math.tau * (k + 1) / NL + 0.2
        p0x, p0z = cx + r_l * math.cos(a0), cz + r_l * math.sin(a0)
        p1x, p1z = cx + r_l * math.cos(a1), cz + r_l * math.sin(a1)
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        tx_, tz_ = -nz_, nx_
        emit_face_w(scene, [(p0x, y_l_base, p0z), (p1x, y_l_base, p1z), (p1x, y_l1, p1z), (p0x, y_l1, p0z)],
                    "ChurchSandstoneDE", (nx_, 0.0, nz_), uv_scale=2.0)
        # dark recess frame + tall opening on every side
        ww = 0.72 if k % 2 == 0 else 0.46
        ux_, uz_ = cx + nx_ * (r_l + 0.03), cz + nz_ * (r_l + 0.03)
        emit_face_w(scene, [(ux_ - tx_ * (ww + 0.12), y_l_base + 0.32, uz_ - tz_ * (ww + 0.12)),
                            (ux_ + tx_ * (ww + 0.12), y_l_base + 0.32, uz_ + tz_ * (ww + 0.12)),
                            (ux_ + tx_ * (ww + 0.12), y_l1 - 0.30, uz_ + tz_ * (ww + 0.12)),
                            (ux_ - tx_ * (ww + 0.12), y_l1 - 0.30, uz_ - tz_ * (ww + 0.12))],
                    "DarkRecessDE", (nx_, 0.0, nz_), uv_scale=2.0)
        if k % 2 == 0:
            emit_face_w(scene, [(ux_ - tx_ * ww * 0.5 + nx_ * 0.02, y_l_base + 0.44, uz_ - tz_ * ww * 0.5 + nz_ * 0.02),
                                (ux_ + tx_ * ww * 0.5 + nx_ * 0.02, y_l_base + 0.44, uz_ + tz_ * ww * 0.5 + nz_ * 0.02),
                                (ux_ + tx_ * ww * 0.5 + nx_ * 0.02, y_l1 - 0.42, uz_ + tz_ * ww * 0.5 + nz_ * 0.02),
                                (ux_ - tx_ * ww * 0.5 + nx_ * 0.02, y_l1 - 0.42, uz_ - tz_ * ww * 0.5 + nz_ * 0.02)],
                        "THA7WindowAtlasDE", (nx_, 0.0, nz_),
                        uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # projecting cornice ring at lantern top
    r_corn = r_l + 0.55
    for k in range(NL):
        a0 = math.tau * k / NL + 0.2
        a1 = math.tau * (k + 1) / NL + 0.2
        p0 = (cx + r_corn * math.cos(a0), y_l1, cz + r_corn * math.sin(a0))
        p1 = (cx + r_corn * math.cos(a1), y_l1, cz + r_corn * math.sin(a1))
        q0 = (cx + r_l * math.cos(a0), y_l1, cz + r_l * math.sin(a0))
        q1 = (cx + r_l * math.cos(a1), y_l1, cz + r_l * math.sin(a1))
        am = 0.5 * (a0 + a1)
        nx_, nz_ = math.cos(am), math.sin(am)
        emit_face_w(scene, [(p0[0], y_l1, p0[2]), (p1[0], y_l1, p1[2]),
                            (p1[0], y_l1 + 0.38, p1[2]), (p0[0], y_l1 + 0.38, p0[2])],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.2)
        emit_face_w(scene, [(p0[0], y_l1 + 0.38, p0[2]), (p1[0], y_l1 + 0.38, p1[2]),
                            (q1[0], y_l1 + 0.38, q1[2]), (q0[0], y_l1 + 0.38, q0[2])],
                    "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.2)
    # ribbed copper domelet / cupola cap
    y_c0 = y_l1 + 0.38
    NL_cap = 16
    cap_prof = [(r_corn, 0.0), (r_corn * 0.86, 1.05), (r_corn * 0.56, 2.15), (r_corn * 0.24, 3.05), (0.12, 3.85)]
    y_ctip = y_c0 + 3.85
    for bi in range(len(cap_prof) - 1):
        ra, dya = cap_prof[bi]
        rb, dyb = cap_prof[bi + 1]
        ya, yb = y_c0 + dya, y_c0 + dyb
        for k in range(NL_cap):
            a0 = math.tau * k / NL_cap
            a1 = math.tau * (k + 1) / NL_cap
            p0 = (cx + ra * math.cos(a0), ya, cz + ra * math.sin(a0))
            p1 = (cx + ra * math.cos(a1), ya, cz + ra * math.sin(a1))
            p2 = (cx + rb * math.cos(a1), yb, cz + rb * math.sin(a1))
            p3 = (cx + rb * math.cos(a0), yb, cz + rb * math.sin(a0))
            mat_cap = "CopperPatinaDE" if bi % 2 == 0 else "CopperPatinaLightDE"
            emit_face_w(scene, [p0, p1, p2, p3], mat_cap, (0.0, 1.0, 0.0), uv_scale=2.0, smooth=True)
    # 8 dark ribs on cupola cap
    for k in range(8):
        ang = math.tau * k / 8.0 + 0.2
        nx_, nz_ = math.cos(ang), math.sin(ang)
        tx_, tz_ = -nz_, nx_
        for bi in range(len(cap_prof) - 1):
            ra, dya = cap_prof[bi]
            rb, dyb = cap_prof[bi + 1]
            ya, yb = y_c0 + dya + 0.03, y_c0 + dyb + 0.03
            ra2, rb2 = ra + 0.06, rb + 0.06
            q0 = (cx + nx_ * ra2 - tx_ * 0.06, ya, cz + nz_ * ra2 - tz_ * 0.06)
            q1 = (cx + nx_ * ra2 + tx_ * 0.06, ya, cz + nz_ * ra2 + tz_ * 0.06)
            q2 = (cx + nx_ * rb2 + tx_ * 0.06, yb, cz + nz_ * rb2 + tz_ * 0.06)
            q3 = (cx + nx_ * rb2 - tx_ * 0.06, yb, cz + nz_ * rb2 - tz_ * 0.06)
            emit_face_w(scene, [q0, q1, q2, q3], "ChurchCopperDarkDE", (nx_, 0.45, nz_), uv_scale=1.5)
    # brass orb + cross on lantern
    add_wcyl(scene, cx, cz, y_ctip - 0.1, y_ctip + 0.42, 0.24, "BrassAccentDE", segs=10, cap_top=True)
    add_world_box(scene, cx - 0.07, y_ctip + 0.35, cz - 0.07, cx + 0.07, y_ctip + 2.75, cz + 0.07, "BrassAccentDE", uv_scale=1.0)
    add_world_box(scene, cx - 0.78, y_ctip + 1.80, cz - 0.06, cx + 0.78, y_ctip + 1.95, cz + 0.06, "BrassAccentDE", uv_scale=1.0)

    # ---------- 2) Sculpted Neo-Baroque connector wing + gabled entrance porch with tracery portal ----------
    x0, x1, z0, z1 = 5026.0, 5043.0, -6734.4, -6728.2
    c_cx, c_cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    c_top = g_c + 9.7
    c_base = ybase
    # main connector box (tapered waist for Neo-Baroque reading)
    for (ax, az, bx, bz, nx_, nz_) in [
        (x0, z0, x1, z0, 0, -1), (x1, z0, x1, z1, 1, 0),
        (x1, z1, x0, z1, 0, 1), (x0, z1, x0, z0, -1, 0),
    ]:
        emit_face_w(scene, [(ax, c_base, az), (bx, c_base, bz), (bx, c_top, bz), (ax, c_top, az)],
                    "stone_wall_de", (nx_, 0.0, nz_), uv_scale=3.0)
        emit_face_w(scene, [(ax, c_base, az), (bx, c_base, bz), (bx, g_c + 1.1, bz), (ax, g_c + 1.1, az)],
                    "ChurchPlinthStoneDE", (nx_, 0.0, nz_), uv_scale=2.6)
        emit_face_w(scene, [(ax, c_top - 0.28, az), (bx, c_top - 0.28, bz), (bx, c_top + 0.28, bz), (ax, c_top + 0.28, az)],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.4)
    # gable roof over connector (ridge along x)
    add_pitched_roof_rect(scene, c_cx, c_cz, x1 - x0 + 0.1, z1 - z0 + 0.2, 0.0, c_top + 0.25, 1.7,
                          "ChurchSlateDE", gable_wall_mat="stone_wall_de", hip=False, ov=0.30)
    # Sculpted Neo-Baroque transition collar connecting east end of connector to the 18-deg tower:
    # 3 stepped scrolled stone volute piers + concave sloping buttress skirts bridging the gap + carved volute bosses
    for k_trans in range(3):
        yy0 = g_c + 1.0 + k_trans * 2.6
        yy1 = yy0 + 2.05
        w_t = 2.2 - k_trans * 0.35
        for (zc_t, nz_t) in ((-6734.6, -1.0), (-6728.4, 1.0)):
            xa, xb = 5040.8, 5046.0
            za, zb = zc_t, zc_t + nz_t * (0.55 - k_trans * 0.12)
            emit_face_w(scene, [(xa, yy0, za), (xb, yy0, za), (xb - 1.2, yy1, zb), (xa + 0.8, yy1, zb)],
                        "ChurchTrimStoneDE", (0.0, 0.0, nz_t), uv_scale=2.2)
            emit_face_w(scene, [(xa, yy0, za), (xb, yy0, za), (xb + 0.35, yy0 + 0.15, za + nz_t * 0.12), (xa, yy0 + 0.15, za + nz_t * 0.12)],
                        "ChurchPlinthStoneDE", (0.0, 1.0, 0.0), uv_scale=2.2)
            # carved volute scroll boss (hexagonal spiral stone boss) + scroll lip on each step flank
            vc_ang = 0.72
            xc_v = 0.5 * (xa + xb) - 0.45
            yc_v = 0.5 * (yy0 + yy1)
            zv_v = zc_t + nz_t * (0.24 - k_trans * 0.05)
            rv = 0.46 - k_trans * 0.05
            for kk in range(8):
                av0 = math.tau * kk / 8.0
                av1 = math.tau * (kk + 1) / 8.0
                emit_face_w(scene, [(xc_v, yc_v, zv_v),
                                    (xc_v + rv * math.cos(av0), yc_v + rv * math.sin(av0), zv_v),
                                    (xc_v + rv * math.cos(av1), yc_v + rv * math.sin(av1), zv_v)],
                            "ChurchPlinthStoneDE", (0.0, 0.0, nz_t), uv_scale=1.6)
                emit_face_w(scene, [(xc_v + (rv - 0.14) * math.cos(av0), yc_v + (rv - 0.14) * math.sin(av0), zv_v + nz_t * 0.04),
                                    (xc_v + (rv - 0.14) * math.cos(av1), yc_v + (rv - 0.14) * math.sin(av1), zv_v + nz_t * 0.04),
                                    (xc_v + 0.16 * math.cos(av1), yc_v + 0.16 * math.sin(av1), zv_v + nz_t * 0.08),
                                    (xc_v + 0.16 * math.cos(av0), yc_v + 0.16 * math.sin(av0), zv_v + nz_t * 0.08)],
                            "ChurchTrimStoneDE", (0.0, 0.0, nz_t), uv_scale=1.6)
            # upper carved scalloped scroll brow block
            emit_face_w(scene, [(xa + 1.1, yy1 - 0.38, zv_v + nz_t * 0.02), (xb - 0.7, yy1 - 0.38, zv_v + nz_t * 0.02),
                                (xb - 1.05, yy1 + 0.02, zv_v + nz_t * 0.10), (xa + 1.3, yy1 + 0.02, zv_v + nz_t * 0.10)],
                        "ChurchTrimStoneDE", (0.0, 0.4, nz_t), uv_scale=2.0)
    # Sculpted concave curved stone screen-wall / apse collar wrapping tower-to-drum junction (south-east)
    for ksx in range(6):
        t0, t1 = ksx / 6.0, (ksx + 1) / 6.0
        # quadratic curve from (5039.6, -6728.2) to (5046.8, -6729.6) bowed southward to -6725.8
        def qpt(t, dz_bow=0.0):
            p0 = (5039.6, -6728.2)
            pc = (5043.2, -6724.6)
            p1 = (5046.8, -6729.6)
            omt = 1.0 - t
            return (omt * omt * p0[0] + 2 * omt * t * pc[0] + t * t * p1[0],
                    omt * omt * p0[1] + 2 * omt * t * pc[1] + t * t * p1[1] + dz_bow)
        qa = qpt(t0); qb = qpt(t1)
        qa_in = qpt(t0, -0.55); qb_in = qpt(t1, -0.55)
        ya_s = g_c + 1.1; yb_s = g_c + 7.2
        # outward curved stone screen face
        emit_face_w(scene, [(qa[0], ya_s, qa[1]), (qb[0], ya_s, qb[1]),
                            (qb[0], yb_s, qb[1]), (qa[0], yb_s, qa[1])],
                    "stone_wall_de", (0.0, 0.0, 1.0), uv_scale=2.8)
        # curved stone coping top cap
        emit_face_w(scene, [(qa[0], yb_s, qa[1]), (qb[0], yb_s, qb[1]),
                            (qb_in[0], yb_s, qb_in[1]), (qa_in[0], yb_s, qa_in[1])],
                    "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.2)
        # end wall return into tower/connector
        if ksx in (0, 5):
            emit_face_w(scene, [(qa[0], ya_s, qa[1]), (qa_in[0], ya_s, qa_in[1]),
                                (qa_in[0], yb_s, qa_in[1]), (qa[0], yb_s, qa[1])],
                        "ChurchTrimStoneDE", (1.0 if ksx == 5 else -1.0, 0.0, 0.0), uv_scale=2.2)
    # GABLED STONE ENTRANCE PORCH with carved tracery portal & rose tympanum (verified clear 5032.8..5039.8, z -6728.2..-6724.9)
    px0, px1 = 5032.8, 5039.8
    pz0, pz1 = -6728.2, -6724.9
    p_cx = 0.5 * (px0 + px1)
    p_y0 = g_c - 0.35
    p_eave = g_c + 4.55
    p_ridge = g_c + 6.75
    # side walls of porch (stone_wall_de + plinth + corner buttress piers)
    for (ax, az, bx, bz, nx_, nz_) in [
        (px0, pz0, px1, pz0, 0, -1), (px1, pz0, px1, pz1, 1, 0), (px0, pz1, px0, pz0, -1, 0),
    ]:
        emit_face_w(scene, [(ax, p_y0, az), (bx, p_y0, bz), (bx, p_eave, bz), (ax, p_eave, az)],
                    "stone_wall_de", (nx_, 0.0, nz_), uv_scale=2.8)
        emit_face_w(scene, [(ax, p_y0, az), (bx, p_y0, bz), (bx, g_c + 1.05, bz), (ax, g_c + 1.05, az)],
                    "ChurchPlinthStoneDE", (nx_, 0.0, nz_), uv_scale=2.4)
    # front gable wall (south face at z = pz1, facing +z)
    emit_face_w(scene, [(px0, p_y0, pz1), (px1, p_y0, pz1), (px1, p_eave, pz1), (px0, p_eave, pz1)],
                "stone_wall_de", (0.0, 0.0, 1.0), uv_scale=2.8)
    emit_face_w(scene, [(px0, p_y0, pz1), (px1, p_y0, pz1), (px1, g_c + 1.05, pz1), (px0, g_c + 1.05, pz1)],
                "ChurchPlinthStoneDE", (0.0, 0.0, 1.0), uv_scale=2.4)
    # front gable triangle pediment (recessed slightly behind front cornice)
    emit_face_w(scene, [(px0, p_eave, pz1 - 0.02), (px1, p_eave, pz1 - 0.02), (p_cx, p_ridge, pz1 - 0.02)],
                "stone_wall_de", (0.0, 0.0, 1.0), uv_scale=2.8)
    # gabled stone roof slopes over porch (ridge along z from pz0 to pz1+0.35, apex along x=p_cx)
    r_ov = 0.38
    r_y_eave = p_eave - 0.08
    for sx_sgn, n_exp in ((-1.0, (-1.0, 0.9, 0.0)), (1.0, (1.0, 0.9, 0.0))):
        x_e = p_cx + sx_sgn * ((px1 - px0) * 0.5 + r_ov)
        emit_face_w(scene, [(x_e, r_y_eave, pz0 - 0.22), (p_cx, p_ridge, pz0 - 0.22),
                            (p_cx, p_ridge, pz1 + r_ov), (x_e, r_y_eave, pz1 + r_ov)],
                    "ChurchSlateDE", n_exp, uv_scale=2.2)
        # gable bargeboard fascia along eave edge of this slope
        x_bg = p_cx + sx_sgn * ((px1 - px0) * 0.5 + 0.08)
        emit_face_w(scene, [(x_bg, p_eave - 0.10, pz1 + 0.05),
                            (p_cx, p_ridge + 0.04, pz1 + 0.05),
                            (p_cx, p_ridge + 0.20, pz1 + 0.05),
                            (x_bg, p_eave + 0.04, pz1 + 0.05)],
                    "ChurchTrimStoneDE", (0.0, 0.0, 1.0), uv_scale=2.2)
    # gable back wall closure
    emit_face_w(scene, [(px0, p_eave, pz0), (p_cx, p_ridge, pz0), (px1, p_eave, pz0)],
                "stone_wall_de", (0.0, 0.0, -1.0), uv_scale=2.8)
    # carved stone portal frame: 2 flanking scroll pilasters + pointed-arch gothic surround
    for px_p in (px0 + 0.45, px1 - 0.45):
        # pilaster buttress piers full height
        emit_face_w(scene, [(px_p - 0.32, p_y0, pz1 + 0.26), (px_p + 0.32, p_y0, pz1 + 0.26),
                            (px_p + 0.32, p_eave + 0.25, pz1 + 0.26), (px_p - 0.32, p_eave + 0.25, pz1 + 0.26)],
                    "ChurchTrimStoneDE", (0.0, 0.0, 1.0), uv_scale=2.2)
        emit_face_w(scene, [(px_p - 0.32, p_y0, pz1), (px_p - 0.32, p_y0, pz1 + 0.26),
                            (px_p - 0.32, p_eave + 0.25, pz1 + 0.26), (px_p - 0.32, p_eave + 0.25, pz1)],
                    "ChurchTrimStoneDE", (-1.0, 0.0, 0.0), uv_scale=2.2)
        emit_face_w(scene, [(px_p + 0.32, p_y0, pz1), (px_p + 0.32, p_y0, pz1 + 0.26),
                            (px_p + 0.32, p_eave + 0.25, pz1 + 0.26), (px_p + 0.32, p_eave + 0.25, pz1)],
                    "ChurchTrimStoneDE", (1.0, 0.0, 0.0), uv_scale=2.2)
        # pinnacle finial cap on each pier
        add_world_box(scene, px_p - 0.38, p_eave + 0.25, pz1 + 0.02, px_p + 0.38, p_eave + 0.52, pz1 + 0.46, "ChurchTrimStoneDE", uv_scale=2.0)
        add_world_box(scene, px_p - 0.24, p_eave + 0.52, pz1 + 0.10, px_p + 0.24, p_eave + 1.25, pz1 + 0.36, "ChurchTrimStoneDE", uv_scale=2.0)
    # outer carved tympanum arch & gothic door (tracery portal)
    dw, dh = 1.62, 3.65
    # stone arch surround
    emit_face_w(scene, [(p_cx - dw - 0.28, g_c - 0.02, pz1 + 0.05), (p_cx + dw + 0.28, g_c - 0.02, pz1 + 0.05),
                        (p_cx + dw + 0.28, g_c + dh + 0.25, pz1 + 0.05), (p_cx - dw - 0.28, g_c + dh + 0.25, pz1 + 0.05)],
                "ChurchTrimStoneDE", (0.0, 0.0, 1.0), uv_scale=2.2)
    # dark wood double door
    emit_face_w(scene, [(p_cx - dw * 0.5, g_c - 0.02, pz1 + 0.07), (p_cx + dw * 0.5, g_c - 0.02, pz1 + 0.07),
                        (p_cx + dw * 0.5, g_c + dh * 0.86, pz1 + 0.07), (p_cx - dw * 0.5, g_c + dh * 0.86, pz1 + 0.07)],
                "DarkWoodDE", (0.0, 0.0, 1.0), uv_scale=1.6)
    # gothic tracery panel inset above door (stained glass lancets)
    emit_face_w(scene, [(p_cx - dw * 0.5, g_c + dh * 0.86 + 0.10, pz1 + 0.08), (p_cx + dw * 0.5, g_c + dh * 0.86 + 0.10, pz1 + 0.08),
                        (p_cx + dw * 0.5, g_c + dh + 0.15, pz1 + 0.08), (p_cx - dw * 0.5, g_c + dh + 0.15, pz1 + 0.08)],
                "ShopSign_GothicWinDE", (0.0, 0.0, 1.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # gothic rose / quatrefoil medallion in gable pediment
    tw_r = 1.15
    emit_face_w(scene, [(p_cx - tw_r, p_eave + 0.35, pz1 + 0.04), (p_cx + tw_r, p_eave + 0.35, pz1 + 0.04),
                        (p_cx + tw_r, p_eave + 0.35 + 2 * tw_r, pz1 + 0.04), (p_cx - tw_r, p_eave + 0.35 + 2 * tw_r, pz1 + 0.04)],
                "ShopSign_ChurchRoseDE", (0.0, 0.0, 1.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # carved side lancet windows on porch east/west cheeks
    for sx_c, w_nx in ((px0, -1.0), (px1, 1.0)):
        emit_face_w(scene, [(sx_c + w_nx * 0.04, g_c + 1.6, pz0 + 0.9), (sx_c + w_nx * 0.04, g_c + 1.6, pz1 - 0.9),
                            (sx_c + w_nx * 0.04, g_c + 3.6, pz1 - 0.9), (sx_c + w_nx * 0.04, g_c + 3.6, pz0 + 0.9)],
                    "ShopSign_GothicWinDE", (w_nx, 0.0, 0.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # gothic windows on connector wings flanking porch (moved slightly) & KREUZKIRCHE sign
    yw0, yw1 = g_c + 4.2, g_c + 7.8
    for ux_ in (5028.3, 5030.9, 5041.6):
        emit_face_w(scene, [(ux_ - 0.62, yw0, z1 + 0.06), (ux_ + 0.62, yw0, z1 + 0.06),
                            (ux_ + 0.62, yw1, z1 + 0.06), (ux_ - 0.62, yw1, z1 + 0.06)],
                    "ShopSign_GothicWinDE", (0.0, 0.0, 1.0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    wall_sign(scene, {"p0": (px0 + 0.3, z1 + 0.12), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": 1.0, "L": 5.0},
              "KREUZKIRCHE", c_top + 0.85, w=3.4, d=0.04)
    # wide granite entrance steps in front of gabled porch (verified clear 5031.6..5040.8, z up to -6724.2)
    for k in range(4):
        dep = 2.10 - k * 0.42
        add_world_box(scene, 5032.0, g_c - 0.15, pz1 - 0.2, 5040.6, g_c + 0.24 - k * 0.125, pz1 + dep, "PlazaGraniteDE", uv_scale=2.0)

    # ---------- 3) Square tower with clocks + 5 slate cone spires (43.6m) ----------
    tx, tz = 5044.0, -6731.4
    half = 2.8
    t_yaw = math.radians(18.0)
    ca, sa = math.cos(t_yaw), math.sin(t_yaw)

    def tpt(u, v):
        return (tx + u * ca - v * sa, tz + u * sa + v * ca)

    corners = [tpt(-half, -half), tpt(half, -half), tpt(half, half), tpt(-half, half)]
    t_top = g_t + 30.0
    t_base = min(g_t, gy) - 1.6
    t_plinth = g_t + 1.15
    t_cornice_out = [(tx + (p[0] - tx) * 1.07, tx * 0 + p[1] + (p[1] - tz) * 0.0) for p in []]
    # shaft walls
    for i in range(4):
        a = corners[i]
        b = corners[(i + 1) % 4]
        dx_, dz_ = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx_, dz_) or 1.0
        nx_, nz_ = dz_ / ln, -dx_ / ln
        # ensure outward (relative center)
        mx_, mz_ = 0.5 * (a[0] + b[0]) - tx, 0.5 * (a[1] + b[1]) - tz
        if nx_ * mx_ + nz_ * mz_ < 0:
            nx_, nz_ = -nx_, -nz_
        # wall above plinth to top
        emit_face_w(scene, [(a[0], t_plinth, a[1]), (b[0], t_plinth, b[1]),
                            (b[0], t_top, b[1]), (a[0], t_top, a[1])],
                    "stone_wall_de", (nx_, 0.0, nz_), uv_scale=3.0)
        # plinth
        a2 = (tx + (a[0] - tx) * 1.025, tz + (a[1] - tz) * 1.025)
        b2 = (tx + (b[0] - tx) * 1.025, tz + (b[1] - tz) * 1.025)
        emit_face_w(scene, [(a2[0], t_base, a2[1]), (b2[0], t_base, b2[1]),
                            (b2[0], t_plinth, b2[1]), (a2[0], t_plinth, a2[1])],
                    "ChurchPlinthStoneDE", (nx_, 0.0, nz_), uv_scale=2.6)
        # stringcourses
        for ys in (g_t + 13.3, g_t + 18.3, t_top - 0.45):
            a3 = (tx + (a[0] - tx) * 1.05, tz + (a[1] - tz) * 1.05)
            b3 = (tx + (b[0] - tx) * 1.05, tz + (b[1] - tz) * 1.05)
            emit_face_w(scene, [(a3[0], ys, a3[1]), (b3[0], ys, b3[1]),
                                (b3[0], ys + 0.34, b3[1]), (a3[0], ys + 0.34, a3[1])],
                        "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.4)
        # strings of coordinates along face for placing clock / windows: u along face from a to b, L=2*half
        tx_, tz_ = dx_ / ln, dz_ / ln
        ux_mid = 0.5 * (a[0] + b[0])
        uz_mid = 0.5 * (a[1] + b[1])
        # gothic lower window
        gw, gh = 1.55, 5.6
        gy0 = g_t + 4.2
        emit_face_w(scene, [
            (ux_mid - tx_ * gw * 0.5 + nx_ * 0.07, gy0, uz_mid - tz_ * gw * 0.5 + nz_ * 0.07),
            (ux_mid + tx_ * gw * 0.5 + nx_ * 0.07, gy0, uz_mid + tz_ * gw * 0.5 + nz_ * 0.07),
            (ux_mid + tx_ * gw * 0.5 + nx_ * 0.07, gy0 + gh, uz_mid + tz_ * gw * 0.5 + nz_ * 0.07),
            (ux_mid - tx_ * gw * 0.5 + nx_ * 0.07, gy0 + gh, uz_mid - tz_ * gw * 0.5 + nz_ * 0.07)],
            "ShopSign_GothicWinDE", (nx_, 0.0, nz_), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # clock face 2.65m square at g_t + 16.35, backed by a projecting stone ring & dark backing
        cw = 2.65
        cy_c = g_t + 16.35
        dcl = 0.10
        # backing dark recess + circular stone surround ring (octagonal approximation)
        emit_face_w(scene, [
            (ux_mid - tx_ * (cw * 0.5 + 0.22) + nx_ * 0.07, cy_c - (cw * 0.5 + 0.22), uz_mid - tz_ * (cw * 0.5 + 0.22) + nz_ * 0.07),
            (ux_mid + tx_ * (cw * 0.5 + 0.22) + nx_ * 0.07, cy_c - (cw * 0.5 + 0.22), uz_mid + tz_ * (cw * 0.5 + 0.22) + nz_ * 0.07),
            (ux_mid + tx_ * (cw * 0.5 + 0.22) + nx_ * 0.07, cy_c + (cw * 0.5 + 0.22), uz_mid + tz_ * (cw * 0.5 + 0.22) + nz_ * 0.07),
            (ux_mid - tx_ * (cw * 0.5 + 0.22) + nx_ * 0.07, cy_c + (cw * 0.5 + 0.22), uz_mid - tz_ * (cw * 0.5 + 0.22) + nz_ * 0.07)],
            "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.2)
        emit_face_w(scene, [
            (ux_mid - tx_ * cw * 0.5 + nx_ * dcl, cy_c - cw * 0.5, uz_mid - tz_ * cw * 0.5 + nz_ * dcl),
            (ux_mid + tx_ * cw * 0.5 + nx_ * dcl, cy_c - cw * 0.5, uz_mid + tz_ * cw * 0.5 + nz_ * dcl),
            (ux_mid + tx_ * cw * 0.5 + nx_ * dcl, cy_c + cw * 0.5, uz_mid + tz_ * cw * 0.5 + nz_ * dcl),
            (ux_mid - tx_ * cw * 0.5 + nx_ * dcl, cy_c + cw * 0.5, uz_mid - tz_ * cw * 0.5 + nz_ * dcl)],
            "ShopSign_ChurchClockDE", (nx_, 0.0, nz_), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # Cycle 8: richer openwork belfry louvres: dark slate slats, stone center mullion, transom bars & hood
        for su_ in (-0.92, 0.92):
            lw, lh = 1.12, 6.6
            ly0 = g_t + 20.6
            uc_x = ux_mid + tx_ * su_
            uc_z = uz_mid + tz_ * su_
            # outer stone casing frame (slightly larger & projecting 0.16m from tower face)
            emit_face_w(scene, [
                (uc_x - tx_ * (lw * 0.5 + 0.18) + nx_ * 0.13, ly0 - 0.18, uc_z - tz_ * (lw * 0.5 + 0.18) + nz_ * 0.13),
                (uc_x + tx_ * (lw * 0.5 + 0.18) + nx_ * 0.13, ly0 - 0.18, uc_z + tz_ * (lw * 0.5 + 0.18) + nz_ * 0.13),
                (uc_x + tx_ * (lw * 0.5 + 0.18) + nx_ * 0.13, ly0 + lh + 0.20, uc_z + tz_ * (lw * 0.5 + 0.18) + nz_ * 0.13),
                (uc_x - tx_ * (lw * 0.5 + 0.18) + nx_ * 0.13, ly0 + lh + 0.20, uc_z - tz_ * (lw * 0.5 + 0.18) + nz_ * 0.13)],
                "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.0)
            # 4 deep inward belfry void reveal soffits (0.13m deep down to void back at 0.03m)
            emit_face_w(scene, [
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.13, ly0, uc_z - tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.13, ly0 + lh, uc_z - tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.03, ly0 + lh, uc_z - tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.03, ly0, uc_z - tz_ * lw * 0.5 + nz_ * 0.03)],
                "ChurchTrimStoneDE", (tx_, 0.0, tz_), uv_scale=1.8)
            emit_face_w(scene, [
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.13, ly0, uc_z + tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.13, ly0 + lh, uc_z + tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.03, ly0 + lh, uc_z + tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.03, ly0, uc_z + tz_ * lw * 0.5 + nz_ * 0.03)],
                "ChurchTrimStoneDE", (-tx_, 0.0, -tz_), uv_scale=1.8)
            emit_face_w(scene, [
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.13, ly0 + lh, uc_z - tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.13, ly0 + lh, uc_z + tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.03, ly0 + lh, uc_z + tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.03, ly0 + lh, uc_z - tz_ * lw * 0.5 + nz_ * 0.03)],
                "BelfryBackDE", (nx_, 0.4, nz_), uv_scale=1.5)
            emit_face_w(scene, [
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.13, ly0, uc_z - tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.13, ly0, uc_z + tz_ * lw * 0.5 + nz_ * 0.13),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.03, ly0, uc_z + tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.03, ly0, uc_z - tz_ * lw * 0.5 + nz_ * 0.03)],
                "ChurchTrimStoneDE", (nx_, 0.5, nz_), uv_scale=1.8)
            # deep dark belfry void back plane
            emit_face_w(scene, [
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.03, ly0, uc_z - tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.03, ly0, uc_z + tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x + tx_ * lw * 0.5 + nx_ * 0.03, ly0 + lh, uc_z + tz_ * lw * 0.5 + nz_ * 0.03),
                (uc_x - tx_ * lw * 0.5 + nx_ * 0.03, ly0 + lh, uc_z - tz_ * lw * 0.5 + nz_ * 0.03)],
                "BelfryBackDE", (nx_, 0.0, nz_), uv_scale=1.5)
            # 7 angled openwork louvre slats (horizontal in world coords, very dark patinated slate)
            for sl_i in range(7):
                sy = ly0 + 0.55 + sl_i * 0.92
                p_l_in = (uc_x - tx_ * lw * 0.46 + nx_ * 0.05, sy, uc_z - tz_ * lw * 0.46 + nz_ * 0.05)
                p_r_in = (uc_x + tx_ * lw * 0.46 + nx_ * 0.05, sy, uc_z + tz_ * lw * 0.46 + nz_ * 0.05)
                p_r_out = (p_r_in[0] + nx_ * 0.20, sy - 0.14, p_r_in[2] + nz_ * 0.20)
                p_l_out = (p_l_in[0] + nx_ * 0.20, sy - 0.14, p_l_in[2] + nz_ * 0.20)
                emit_face_w(scene, [p_l_in, p_r_in, p_r_out, p_l_out], "LouverSlateDE",
                            (nx_ * 0.55, 0.85, nz_ * 0.55), uv_scale=1.6)
                # slat front lip shadow bar
                emit_face_w(scene, [(p_l_in[0], sy - 0.05, p_l_in[2]), (p_r_in[0], sy - 0.05, p_r_in[2]),
                                    (p_r_in[0], sy + 0.03, p_r_in[2]), (p_l_in[0], sy + 0.03, p_l_in[2])],
                            "BelfryBackDE", (nx_, 0.0, nz_), uv_scale=1.4)
            # 2 horizontal stone transom bars across the deep void
            for ty_ in (ly0 + lh * 0.33, ly0 + lh * 0.66):
                emit_face_w(scene, [
                    (uc_x - tx_ * lw * 0.5 + nx_ * 0.10, ty_, uc_z - tz_ * lw * 0.5 + nz_ * 0.10),
                    (uc_x + tx_ * lw * 0.5 + nx_ * 0.10, ty_, uc_z + tz_ * lw * 0.5 + nz_ * 0.10),
                    (uc_x + tx_ * lw * 0.5 + nx_ * 0.10, ty_ + 0.13, uc_z + tz_ * lw * 0.5 + nz_ * 0.10),
                    (uc_x - tx_ * lw * 0.5 + nx_ * 0.10, ty_ + 0.13, uc_z - tz_ * lw * 0.5 + nz_ * 0.10)],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=1.8)
        # central stone pier/mullion separating the paired belfry openings + carved sill & hood
        mw_m = 0.21
        emit_face_w(scene, [
            (ux_mid - tx_ * mw_m + nx_ * 0.14, g_t + 20.30, uz_mid - tz_ * mw_m + nz_ * 0.14),
            (ux_mid + tx_ * mw_m + nx_ * 0.14, g_t + 20.30, uz_mid + tz_ * mw_m + nz_ * 0.14),
            (ux_mid + tx_ * mw_m + nx_ * 0.14, g_t + 27.50, uz_mid + tz_ * mw_m + nz_ * 0.14),
            (ux_mid - tx_ * mw_m + nx_ * 0.14, g_t + 27.50, uz_mid - tz_ * mw_m + nz_ * 0.14)],
            "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.0)
        emit_face_w(scene, [
            (ux_mid - tx_ * mw_m + nx_ * 0.14, g_t + 20.30, uz_mid - tz_ * mw_m + nz_ * 0.14),
            (ux_mid + tx_ * mw_m + nx_ * 0.14, g_t + 20.30, uz_mid + tz_ * mw_m + nz_ * 0.14),
            (ux_mid + tx_ * (mw_m + 0.07) + nx_ * 0.20, g_t + 20.02, uz_mid + tz_ * (mw_m + 0.07) + nz_ * 0.20),
            (ux_mid - tx_ * (mw_m + 0.07) + nx_ * 0.20, g_t + 20.02, uz_mid - tz_ * (mw_m + 0.07) + nz_ * 0.20)],
            "ChurchTrimStoneDE", (nx_, 0.7, nz_), uv_scale=2.0)
        # central niche pilaster + paired blind gothic slit windows on plain mid-shaft band below clock
        emit_face_w(scene, [
            (ux_mid - tx_ * 0.20 + nx_ * 0.11, g_t + 13.45, uz_mid - tz_ * 0.20 + nz_ * 0.11),
            (ux_mid + tx_ * 0.20 + nx_ * 0.11, g_t + 13.45, uz_mid + tz_ * 0.20 + nz_ * 0.11),
            (ux_mid + tx_ * 0.20 + nx_ * 0.11, g_t + 18.25, uz_mid + tz_ * 0.20 + nz_ * 0.11),
            (ux_mid - tx_ * 0.20 + nx_ * 0.11, g_t + 13.45 + 4.80, uz_mid - tz_ * 0.20 + nz_ * 0.11)],
            "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.2)
        for su_g in (-0.86, 0.86):
            gx_c = ux_mid + tx_ * su_g
            gz_c = uz_mid + tz_ * su_g
            emit_face_w(scene, [
                (gx_c - tx_ * 0.42 + nx_ * 0.075, g_t + 10.35, gz_c - tz_ * 0.42 + nz_ * 0.075),
                (gx_c + tx_ * 0.42 + nx_ * 0.075, g_t + 10.35, gz_c + tz_ * 0.42 + nz_ * 0.075),
                (gx_c + tx_ * 0.42 + nx_ * 0.075, g_t + 12.75, gz_c + tz_ * 0.42 + nz_ * 0.075),
                (gx_c - tx_ * 0.42 + nx_ * 0.075, g_t + 12.75, gz_c - tz_ * 0.42 + nz_ * 0.075)],
                "ShopSign_GothicWinDE", (nx_, 0.0, nz_), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Cycle 6: 4 stepped chamfered stone corner pilasters / buttresses up the square tower corners
    for ci, (cx_c, cz_c) in enumerate(corners):
        ox_c, oz_c = cx_c - tx, cz_c - tz
        ln_c = math.hypot(ox_c, oz_c) or 1.0
        ux_c, uz_c = ox_c / ln_c, oz_c / ln_c  # outward diagonal corner direction
        tx_c, tz_c = -uz_c, ux_c               # tangential across corner
        for (y_bot, y_top_, w_b, r_out_) in (
            (t_base, t_plinth, 0.66, 0.34),
            (t_plinth, g_t + 13.3, 0.52, 0.26),
            (g_t + 13.3, g_t + 18.3, 0.44, 0.22),
            (g_t + 18.3, t_top - 0.45, 0.36, 0.17),
        ):
            mat_c = "ChurchPlinthStoneDE" if y_bot == t_base else ("ChurchTrimStoneDE" if w_b >= 0.44 and y_bot > t_plinth else "ChurchSandstoneDE")
            # 2 angled chamfer faces meeting at the corner ridge + tangential end caps
            p_bl = (cx_c + tx_c * w_b, y_bot, cz_c + tz_c * w_b)
            p_br = (cx_c - tx_c * w_b, y_bot, cz_c - tz_c * w_b)
            p_tl = (cx_c + tx_c * w_b, y_top_, cz_c + tz_c * w_b)
            p_tr = (cx_c - tx_c * w_b, y_top_, cz_c - tz_c * w_b)
            p_ol = (p_bl[0] + ux_c * r_out_, y_bot, p_bl[2] + uz_c * r_out_)
            p_or = (p_br[0] + ux_c * r_out_, y_bot, p_br[2] + uz_c * r_out_)
            p_olt = (p_tl[0] + ux_c * r_out_, y_top_, p_tl[2] + uz_c * r_out_)
            p_ort = (p_tr[0] + ux_c * r_out_, y_top_, p_tr[2] + uz_c * r_out_)
            # midpoint ridge vertex at outward apex
            p_apex_b = (cx_c + ux_c * (r_out_ * 1.45), y_bot, cz_c + uz_c * (r_out_ * 1.45))
            p_apex_t = (cx_c + ux_c * (r_out_ * 1.45), y_top_, cz_c + uz_c * (r_out_ * 1.45))
            n_l = (ux_c + tx_c * 0.72, 0.0, uz_c + tz_c * 0.72)
            n_r = (ux_c - tx_c * 0.72, 0.0, uz_c - tz_c * 0.72)
            emit_face_w(scene, [p_bl, p_apex_b, p_apex_t, p_tl], mat_c, n_l, uv_scale=2.2)
            emit_face_w(scene, [p_br, p_apex_b, p_apex_t, p_tr], mat_c, n_r, uv_scale=2.2)
            # tangential return cheeks into the tower wall corners
            emit_face_w(scene, [p_bl, p_ol, p_olt, p_tl], mat_c, (tx_c, 0.0, tz_c), uv_scale=2.2)
            emit_face_w(scene, [p_br, p_or, p_ort, p_tr], mat_c, (-tx_c, 0.0, -tz_c), uv_scale=2.2)
            # slender stone finial cap at pilaster top
            if y_top_ >= g_t + 18.3:
                add_world_box(scene, p_apex_t[0] - 0.22, y_top_, p_apex_t[2] - 0.22,
                              p_apex_t[0] + 0.22, y_top_ + 0.85, p_apex_t[2] + 0.22, "ChurchTrimStoneDE", uv_scale=2.0)
    # parapet cap
    par_y0, par_y1 = t_top, t_top + 0.72
    for i in range(4):
        a = corners[i]
        b = corners[(i + 1) % 4]
        dx_, dz_ = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx_, dz_) or 1.0
        nx_, nz_ = dz_ / ln, -dx_ / ln
        mx_, mz_ = 0.5 * (a[0] + b[0]) - tx, 0.5 * (a[1] + b[1]) - tz
        if nx_ * mx_ + nz_ * mz_ < 0:
            nx_, nz_ = -nx_, -nz_
        a2 = (tx + (a[0] - tx) * 1.07, tz + (a[1] - tz) * 1.07)
        b2 = (tx + (b[0] - tx) * 1.07, tz + (b[1] - tz) * 1.07)
        emit_face_w(scene, [(a2[0], par_y0, a2[1]), (b2[0], par_y0, b2[1]),
                            (b2[0], par_y1, b2[1]), (a2[0], par_y1, a2[1])],
                    "ChurchTrimStoneDE", (nx_, 0.0, nz_), uv_scale=2.4)
        # top cap quad (ring)
        emit_face_w(scene, [(a2[0], par_y1, a2[1]), (b2[0], par_y1, b2[1]),
                            (b[0], par_y1, b[1]), (a[0], par_y1, a[1])],
                    "ChurchTrimStoneDE", (0.0, 1.0, 0.0), uv_scale=2.4)
        # inward parapet face (small)
        emit_face_w(scene, [(a[0], par_y0, a[1]), (b[0], par_y0, b[1]),
                            (b[0], par_y1, b[1]), (a[0], par_y1, a[1])],
                    "stone_wall_de", (-nx_, 0.0, -nz_), uv_scale=3.0)
    # central octagonal slate cone spire (Gsaenger 5 cone spires)
    sp_base_y = par_y1
    sp_tip_y = g_t + 41.1
    sp_r = 2.12
    NS = 8
    for k in range(NS):
        a0 = math.tau * k / NS + math.radians(22.5)
        a1 = math.tau * (k + 1) / NS + math.radians(22.5)
        p0 = (tx + sp_r * math.cos(a0), sp_base_y, tz + sp_r * math.sin(a0))
        p1 = (tx + sp_r * math.cos(a1), sp_base_y, tz + sp_r * math.sin(a1))
        apex = (tx, sp_tip_y, tz)
        am = 0.5 * (a0 + a1)
        emit_face_w(scene, [p0, p1, apex], "ChurchSlateDE",
                    (math.cos(am), 0.8, math.sin(am)), uv_scale=2.0)
    # Cycle 6: 4 gabled slate spire lucarnes (clock-height dormer vents with dark louvre windows & stone hoods)
    for k_luc in range(4):
        ang = math.radians(45.0 + k_luc * 90.0) + t_yaw
        nx_l, nz_l = math.cos(ang), math.sin(ang)
        tx_l, tz_l = -nz_l, nx_l
        r_at = sp_r * 0.68
        ux_l, uz_l = tx + nx_l * r_at, tz + nz_l * r_at
        yb_l = sp_base_y + 1.65
        wl, hl = 0.78, 1.28
        # lucarne front face (slate/stone cheeked gable)
        p_bl = (ux_l - tx_l * wl * 0.5, yb_l, uz_l - tz_l * wl * 0.5)
        p_br = (ux_l + tx_l * wl * 0.5, yb_l, uz_l + tz_l * wl * 0.5)
        p_tl = (p_bl[0] + nx_l * 0.62, yb_l + hl * 0.62, p_bl[2] + nz_l * 0.62)
        p_tr = (p_br[0] + nx_l * 0.62, yb_l + hl * 0.62, p_br[2] + nz_l * 0.62)
        # stone surround frame + dark lunar window
        emit_face_w(scene, [(p_bl[0], yb_l, p_bl[2]), (p_br[0], yb_l, p_br[2]),
                            (p_tr[0], yb_l + hl * 0.62, p_tr[2]), (p_tl[0], yb_l + hl * 0.62, p_tl[2])],
                    "ChurchTrimStoneDE", (nx_l, 0.0, nz_l), uv_scale=2.0)
        wl_in = wl * 0.42
        emit_face_w(scene, [(ux_l - tx_l * wl_in + nx_l * 0.04, yb_l + 0.22, uz_l - tz_l * wl_in + nz_l * 0.04),
                            (ux_l + tx_l * wl_in + nx_l * 0.04, yb_l + 0.22, uz_l + tz_l * wl_in + nz_l * 0.04),
                            (ux_l + tx_l * wl_in + nx_l * 0.04, yb_l + hl * 0.52, uz_l + tz_l * wl_in + nz_l * 0.04),
                            (ux_l - tx_l * wl_in + nx_l * 0.04, yb_l + hl * 0.52, uz_l - tz_l * wl_in + nz_l * 0.04)],
                    "BelfryBackDE", (nx_l, 0.0, nz_l), uv_scale=1.5)
        # gabled slate roof cap over lucarne
        r_pk0 = (ux_l + nx_l * 0.52, yb_l + hl, uz_l + nz_l * 0.52)
        r_pk1 = (ux_l + nx_l * 0.05, yb_l + hl * 0.55, uz_l + nz_l * 0.05)
        e_la = (p_tl[0] - tx_l * 0.08, p_tl[1], p_tl[2] - tz_l * 0.08)
        e_ra = (p_tr[0] + tx_l * 0.08, p_tr[1], p_tr[2] + tz_l * 0.08)
        emit_face_w(scene, [e_la, e_ra, r_pk0, (ux_l + nx_l * 0.1, yb_l + hl, uz_l + nz_l * 0.1)],
                    "ChurchSlateDE", (nx_l, 0.9, nz_l), uv_scale=2.0)
        # lucarne side cheek triangles
        emit_face_w(scene, [p_bl, p_tl, r_pk1], "ChurchSlateDE", (tx_l, 0.3, tz_l), uv_scale=2.0)
        emit_face_w(scene, [p_br, p_tr, r_pk1], "ChurchSlateDE", (-tx_l, 0.3, -tz_l), uv_scale=2.0)
        # small copper finial ball on lucarne ridge
        add_wcyl(scene, r_pk0[0], r_pk0[2], r_pk0[1] - 0.08, r_pk0[1] + 0.22, 0.075, "CopperPatinaDE", segs=6, cap_top=True)
    # 4 corner cone pinnacles
    for su_, sv_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, pz = tpt(su_ * (half * 0.78), sv_ * (half * 0.78))
        pr = 0.62
        p_base = par_y1 - 0.1
        p_tip = par_y1 + 4.9
        for k in range(6):
            a0 = math.tau * k / 6.0
            a1 = math.tau * (k + 1) / 6.0
            q0 = (px + pr * math.cos(a0), p_base, pz + pr * math.sin(a0))
            q1 = (px + pr * math.cos(a1), p_base, pz + pr * math.sin(a1))
            apex = (px, p_tip, pz)
            am = 0.5 * (a0 + a1)
            emit_face_w(scene, [q0, q1, apex], "ChurchSlateDE", (math.cos(am), 0.7, math.sin(am)), uv_scale=2.0)
        # tiny brass finial
        add_world_box(scene, px - 0.04, p_tip - 0.1, pz - 0.04, px + 0.04, p_tip + 0.9, pz + 0.04,
                      "BrassAccentDE", uv_scale=1.0)
    # brass cross on main spire tip (reaches ~43.6m above ground)
    y_cross = g_t + 43.6
    add_world_box(scene, tx - 0.075, sp_tip_y - 0.1, tz - 0.075, tx + 0.075, y_cross, tz + 0.075,
                  "BrassAccentDE", uv_scale=1.0)
    add_world_box(scene, tx - 0.78, y_cross - 0.95, tz - 0.06, tx + 0.78, y_cross - 0.80, tz + 0.06,
                  "BrassAccentDE", uv_scale=1.0)
    # ---------- plaza ring paving around drum ----------
    ring_segs = 16
    for k in range(ring_segs):
        a0 = math.tau * k / ring_segs
        a1 = math.tau * (k + 1) / ring_segs
        r0, r1 = Rc + 0.25, Rc + 2.55
        pts = []
        for (r_, a_) in ((r0, a0), (r1, a0), (r1, a1), (r0, a1)):
            x_ = cx + r_ * math.cos(a_)
            z_ = cz + r_ * math.sin(a_)
            pts.append((x_, float(scene.ground_y(x_, z_)) + 0.05, z_))
        if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.12) for p in pts):
            continue
        emit_face_w(scene, [pts[0], pts[1], pts[2], pts[3]], "PlazaGraniteDE", (0.0, 1.0, 0.0), uv_scale=2.2)
        # outer skirt into ground
        for j in (1, 2):
            a_p = pts[j]
            b_p = pts[(j + 1) % 4]
            emit_face_w(scene, [(a_p[0], a_p[1] - 0.35, a_p[2]), (b_p[0], b_p[1] - 0.35, b_p[2]),
                                (b_p[0], b_p[1], b_p[2]), (a_p[0], a_p[1], a_p[2])],
                        "PlazaGraniteDE", (math.cos(0.5 * (a0 + a1)), 0.0, math.sin(0.5 * (a0 + a1))), uv_scale=2.2)
    # collision boxes for hero volumes
    try:
        scene.register_collision_box("kreuz_drum", "building", cx, cz, 27.2, 27.2, 0.0, gy, 35.0)
        scene.register_collision_box("kreuz_conn", "building", c_cx, c_cz, x1 - x0, z1 - z0, 0.0, g_c, 11.5)
        scene.register_collision_box("kreuz_tower", "building", tx, tz, 6.2, 6.2, 18.0, g_t, 43.6)
    except Exception as exc:
        print("  [warn] church collide:", exc)
    return gy


def add_campus_wing(scene, nm, x0, x1, z0, z1, floors, floor_h, wall_mat, tile=3, sign=None, glass_entrance=True, brise=True):
    if not clear_rect_check(scene, x0, x1, z0, z1, pad=0.36):
        return None
    fp = ensure_ccw([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    bh = scene.add_building(fp, floors=floors, floor_h=floor_h, roof="flat", roof_mat="roof_metal_de",
                            wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=nm)
    bh.flush_faces()
    faces = [bh.faces[str(i)] for i in range(4)]
    main_i = max(range(4), key=lambda i: faces[i]["L"])
    fr_m = faces[main_i]
    ptop = bh.plinth_top_y
    eave = bh.eave_y
    for ei, fr in enumerate(faces):
        L = fr["L"]
        if L < 2.8:
            continue
        bay_w = 3.0
        nb = max(1, min(10, int(round(L / bay_w))))
        bw = L / nb
        ww = min(2.5, bw * 0.90)
        wh = min(floor_h * 0.74, floor_h - 0.70)
        tl, vb, tr_, vt = TILE_UV[tile]
        for fl in range(floors):
            fl_y0 = ptop + fl * floor_h
            wy0 = fl_y0 + (floor_h - wh) * 0.42
            if wy0 + wh > eave - 0.15:
                wy0 = max(fl_y0 + 0.12, eave - 0.15 - wh)
            # horizontal spandrel bands at floor lines (curtain-wall & campus richness)
            if fl >= 1 and (ei == main_i or fr["L"] >= 9.0):
                sp_y0 = fl_y0 + 0.02
                emit_facade_quad(scene, fr, 0.12, L - 0.12, sp_y0, sp_y0 + 0.36, "SpandrelBandDE",
                                 uv_scale=2.0, d=0.028)
            for b in range(nb):
                uc = (b + 0.5) * bw
                a0, a1 = uc - ww * 0.5, uc + ww * 0.5
                if ei == main_i or fr["L"] >= 9.0:
                    # crisp modern concrete eyebrow + dark reveal backing + sill ledge
                    emit_facade_quad(scene, fr, a0 - 0.08, a1 + 0.08, wy0 - 0.07, wy1 := wy0 + wh + 0.08, "DarkRecessDE", d=0.020)
                    emit_facade_quad(scene, fr, a0 - 0.10, a1 + 0.10, wy0 + wh + 0.07, wy0 + wh + 0.21, "BriseSoleilDE", d=0.135)
                    emit_facade_quad(scene, fr, a0 - 0.08, a1 + 0.08, wy0 - 0.11, wy0 - 0.03, "ConcreteLightDE", d=0.115)
                    # eyebrow top shelf for shadow
                    pa = fpt(fr, a0 - 0.10, wy0 + wh + 0.21, 0.03); pb = fpt(fr, a1 + 0.10, wy0 + wh + 0.21, 0.03)
                    pc = fpt(fr, a1 + 0.10, wy0 + wh + 0.21, 0.135); pd = fpt(fr, a0 - 0.10, wy0 + wh + 0.21, 0.135)
                    emit_face_w(scene, [pa, pb, pc, pd], "BriseSoleilDE", (0.0, 1.0, 0.0))
                gt_u0, gt_v0, gt_u1, gt_v1 = GLASS_TILES[(int(x0) + fl + b + ei) % 4]
                emit_facade_quad(scene, fr, a0, a1, wy0, wy0 + wh, "ShopSign_ModernWinDE",
                                 uvs=[(gt_u0, gt_v0), (gt_u1, gt_v0), (gt_u1, gt_v1), (gt_u0, gt_v1)], d=0.040)
    # glass curtain-wall atrium strip + entrance canopy + portico posts (Cycle 6: true 3D 16cm recessed reveal)
    if glass_entrance and fr_m["L"] >= 10.0:
        y0 = ptop + 0.14
        y1 = min(eave - 0.22, ptop + min(3.35, floor_h * 0.94))
        gu0, gu1 = fr_m["L"] * 0.10, fr_m["L"] * 0.90
        d_out, d_in = 0.18, 0.045
        ux_m, uz_m = fr_m["ux"], fr_m["uz"]

        def sp_m(u, y, d):
            return fpt(fr_m, u, y, d)

        # projecting concrete portal piers + lintel header + plinth curb
        emit_facade_quad(scene, fr_m, gu0 - 0.18, gu0, y0 - 0.10, y1 + 0.18, "ConcreteLightDE", uv_scale=2.0, d=d_out)
        emit_facade_quad(scene, fr_m, gu1, gu1 + 0.18, y0 - 0.10, y1 + 0.18, "ConcreteLightDE", uv_scale=2.0, d=d_out)
        emit_facade_quad(scene, fr_m, gu0, gu1, y1, y1 + 0.18, "ConcreteLightDE", uv_scale=2.0, d=d_out + 0.004)
        emit_facade_quad(scene, fr_m, gu0, gu1, y0 - 0.10, y0, "ConcreteMidDE", uv_scale=2.0, d=d_out + 0.004)
        # 4 inward reveal soffits down to recessed glazing plane
        emit_face_w(scene, [sp_m(gu0, y0, d_out), sp_m(gu0, y1, d_out), sp_m(gu0 + 0.04, y1 - 0.02, d_in), sp_m(gu0 + 0.04, y0 + 0.02, d_in)],
                    "DarkMetalFrameDE", (ux_m, 0.0, uz_m), uv_scale=1.5)
        emit_face_w(scene, [sp_m(gu1, y0, d_out), sp_m(gu1, y1, d_out), sp_m(gu1 - 0.04, y1 - 0.02, d_in), sp_m(gu1 - 0.04, y0 + 0.02, d_in)],
                    "DarkMetalFrameDE", (-ux_m, 0.0, -uz_m), uv_scale=1.5)
        emit_face_w(scene, [sp_m(gu0, y1, d_out), sp_m(gu1, y1, d_out), sp_m(gu1 - 0.04, y1 - 0.02, d_in), sp_m(gu0 + 0.04, y1 - 0.02, d_in)],
                    "DarkMetalFrameDE", (0.0, -1.0, 0.0), uv_scale=1.5)
        emit_face_w(scene, [sp_m(gu0, y0, d_out), sp_m(gu1, y0, d_out), sp_m(gu1 - 0.04, y0 + 0.02, d_in), sp_m(gu0 + 0.04, y0 + 0.02, d_in)],
                    "ConcreteMidDE", (0.0, 1.0, 0.0), uv_scale=1.5)
        # recessed glazing plane at d_in with 2-bay parallax shopbay atlas
        emit_facade_quad(scene, fr_m, gu0 + 0.04, gu1 - 0.04, y0 + 0.02, y1 - 0.02, "ShopSign_ShopBayDE",
                         uvs=[(0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)], d=d_in)
        # mid-reveal galvanized mullions + transom bar
        nmul = max(3, int(fr_m["L"] / 2.6))
        for k in range(nmul + 1):
            u = gu0 + (gu1 - gu0) * k / nmul
            emit_facade_quad(scene, fr_m, u - 0.05, u + 0.05, y0 + 0.02, y1 - 0.02, "GalvSteelDE", d=0.105)
        emit_facade_quad(scene, fr_m, gu0 + 0.04, gu1 - 0.04, (y0 + y1) * 0.5 - 0.05, (y0 + y1) * 0.5 + 0.05,
                         "GalvSteelDE", d=0.105)
    add_entrance_canopy(scene, bh, fr_m, fp, width=4.6, depth=1.7, col_mat="ConcreteLightDE")
    if brise and fr_m["L"] >= 11.0 and floors >= 2:
        _add_brise_fins(scene, fr_m, ptop + floor_h * (0.95 if glass_entrance else 0.15), eave - 0.26,
                        spacing=2.6, proj=0.42, wing=0.16)
    if sign:
        wall_sign(scene, fr_m, sign, eave - 0.8, w=4.8, d=0.10)
    # rooftop HVAC, mechanical penthouse, skylight strip & solar array
    top = eave + 0.55
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    if (x1 - x0) > 8 and (z1 - z0) > 6:
        add_world_box(scene, cx - 1.6, top, cz - 1.0, cx + 1.4, top + 1.45, cz + 0.9, "plaster_grey_de", uv_scale=2.0)
        add_world_box(scene, cx - 1.75, top + 1.45, cz - 1.15, cx + 1.55, top + 1.56, cz + 1.05, "ConcreteLightDE", uv_scale=2.0)
        if (x1 - x0) > 16:
            add_world_box(scene, cx + 3.4, top, cz - 0.8, cx + 4.8, top + 0.95, cz + 0.7, "GalvSteelDE", uv_scale=2.0)
            add_world_box(scene, cx - 4.0, top, cz - 0.55, cx - 1.8, top + 0.07, cz + 0.55, "SolarBlueDE", uv_scale=1.5)
        if (z1 - z0) > 9.0:
            # glazed roof skylight strip + second HVAC pair
            add_world_box(scene, cx - 0.4, top, cz + 2.6, cx + 3.2, top + 0.24, cz + 3.6, "GlassCurtainDE", uv_scale=2.0)
            add_world_box(scene, cx - 0.5, top, cz + 2.5, cx + 3.3, top + 0.10, cz + 3.7, "GalvSteelDE", uv_scale=2.0)
            add_world_box(scene, cx - 3.2, top, cz - 2.6, cx - 1.8, top + 0.85, cz - 1.4, "GalvSteelDE", uv_scale=2.0)
            # Cycle 6: sedum green roof strip flush on flat deck
            if (x1 - x0) > 10:
                _add_roof_sedum_strip(scene, cx, cz - 3.2, eave + 0.16, min(5.4, (x1 - x0) * 0.55), 0.9, 0.0, "SedumGreenDE")
    return bh


def build_university_wings(scene):
    """6 relation-derived modern campus wings in B2 covering the 13,903 m2 university relation."""
    specs = [
        ("uni_trakt_nw", 4957.0, 4988.0, -6584.0, -6549.0, 3, 3.30, "uni_brick", None),
        ("uni_link_nw", 4956.0, 4992.0, -6546.0, -6536.0, 2, 3.40, "GlassCurtainDE", None),
        ("uni_galerie_w", 4989.0, 5002.0, -6578.0, -6548.0, 3, 3.40, "GlassCurtainDE", None),
        ("uni_suedtrakt_w", 4957.0, 4994.0, -6513.0, -6490.0, 3, 3.30, "ConcreteLightDE", "UNI KASSEL"),
        ("uni_pav_s1", 4997.0, 5012.0, -6513.0, -6492.0, 2, 3.20, "UniPanelWarmDE", None),
        ("uni_pav_s2", 5030.0, 5072.0, -6495.0, -6488.0, 2, 3.20, "UniPanelLightDE", None),
    ]
    built = []
    for nm, x0, x1, z0, z1, fl, fh, wm, sign in specs:
        if wm == "uni_brick":
            wm = "plaster_warm_de"
        is_glass = (wm == "GlassCurtainDE")
        bh = add_campus_wing(scene, nm, x0, x1, z0, z1, fl, fh, wm, tile=3, sign=sign, brise=not is_glass)
        if bh is not None:
            built.append(nm)
    # glazed campus atrium feature wall along B2 (x 4957..4993, z=-6548..-6546? keep clear) -> add entrance portico on south wing
    return built


def build_hotel_ensemble(scene, cell_key):
    """Multi-volume Hotel Wilhelmshoeher Allee 38-42 (relation/18205531) courtyard ensemble.
    B5: main 5-floor wing + east wing + south annex + courtyard loggia/canopy + entry portico + rooftop.
    B6: Allee frontage pavilion + glazed entrance link.
    """
    built = []
    if cell_key == "b5":
        wings = [
            # (name, x0,x1,z0,z1, floors, floor_h, wall_mat, sign)
            ("hotel_main", 5381.20, 5391.80, -6693.80, -6661.70, 5, 3.35, "HotelCreamDE", "HOTEL"),
            ("hotel_east", 5410.20, 5417.30, -6677.30, -6656.70, 4, 3.30, "UniPanelLightDE", None),
            # Cycle 4: widened hotel_south from 3.6 m sliver to authentic 9.4 m x 18.8 m guest-room wing
            ("hotel_south", 5395.90, 5405.30, -6705.60, -6686.80, 3, 3.30, "plaster_warm_de", None),
            # Cycle 4: courtyard west return wing (5.3 x 14.6 m) forming enclosed guest courtyard
            ("hotel_west", 5390.40, 5395.70, -6708.80, -6694.20, 3, 3.30, "HotelCreamDE", None),
        ]
        for nm, x0, x1, z0, z1, fl, fh, wm, sign in wings:
            bh = add_campus_wing(scene, nm, x0, x1, z0, z1, fl, fh, wm, tile=3, sign=sign, brise=True)
            if bh is None:
                continue
            built.append(nm)
            faces = [bh.faces[str(i)] for i in range(4)]
            main_i = max(range(4), key=lambda i: faces[i]["L"])
            fr_m = faces[main_i]
            ptop = bh.plinth_top_y
            eave = bh.eave_y
            yaw = math.atan2(fr_m["uz"], fr_m["ux"])
            # recessed balcony bands on both long faces
            for fi in range(4):
                fr = faces[fi]
                if fr["L"] >= 8.0:
                    for fl_i in range(1, bh.floors):
                        _add_balcony_band(scene, fr, ptop + fl_i * fh + 0.12, depth=1.12, glass=True)
            # entrance portico on main wing
            if nm == "hotel_main":
                wall_sign(scene, fr_m, "HOTEL", eave - 1.0, w=4.6, d=0.12)
                wall_sign(scene, fr_m, "GRAND SPA", ptop + fh * 1.0 + 0.65, w=3.8, d=0.10)
                # rooftop penthouse + mechanical units
                top_y = eave + 0.55
                cxi, czi = 0.5 * (5381.2 + 5391.8), 0.5 * (-6693.8 - 6661.7)
                add_world_box(scene, cxi - 2.4, top_y, czi - 4.2, cxi + 2.2, top_y + 2.25, czi + 3.8, "HotelCreamDE", uv_scale=2.2)
                add_world_box(scene, cxi - 2.6, top_y + 2.25, czi - 4.4, cxi + 2.4, top_y + 2.38, czi + 4.0, "ConcreteMidDE", uv_scale=2.0)
                add_world_box(scene, cxi - 1.2, top_y, czi + 4.8, cxi + 1.4, top_y + 1.15, czi + 7.2, "GalvSteelDE", uv_scale=2.0)
            elif nm == "hotel_south":
                # full guest-room south wing with HOTEL & ROOF TERRACE signage + rooftop pavilion
                wall_sign(scene, fr_m, "HOTEL", eave - 0.92, w=4.2, d=0.11)
                top_y = eave + 0.55
                cxi, czi = 0.5 * (5395.9 + 5405.3), 0.5 * (-6705.6 - 6686.8)
                add_world_box(scene, cxi - 1.9, top_y, czi - 3.4, cxi + 1.8, top_y + 1.75, czi + 3.2, "HotelCreamDE", uv_scale=2.2)
                add_world_box(scene, cxi - 2.1, top_y + 1.75, czi - 3.6, cxi + 2.0, top_y + 1.88, czi + 3.4, "ConcreteMidDE", uv_scale=2.0)
                add_world_box(scene, cxi - 0.9, top_y, czi + 4.4, cxi + 1.2, top_y + 1.0, czi + 6.6, "GalvSteelDE", uv_scale=2.0)
            elif nm == "hotel_west":
                # garden return wing with trellis pergola & penthouses
                top_y = eave + 0.55
                cxi, czi = 0.5 * (5390.4 + 5395.7), 0.5 * (-6708.8 - 6694.2)
                add_world_box(scene, cxi - 1.3, top_y, czi - 2.4, cxi + 1.2, top_y + 1.35, czi + 2.4, "plaster_grey_de", uv_scale=2.0)
        # Cycle 4: glazed courtyard loggia + paved guest courtyard + terrace pavilion (all vetted clear of asphalt)
        if clear_rect_check(scene, 5392.4, 5398.2, -6686.7, -6683.8, pad=0.28):
            fp_link = ensure_ccw([(5392.4, -6686.7), (5398.2, -6686.7), (5398.2, -6683.8), (5392.4, -6683.8)])
            bh_l = scene.add_building(fp_link, floors=1, floor_h=3.5, roof="flat", roof_mat="roof_metal_de",
                                      wall_mat="GlassCurtainDE", plinth_h=0.55, mask=False, collider=True, name="hotel_loggia")
            bh_l.flush_faces()
            faces_l = [bh_l.faces[str(i)] for i in range(4)]
            ptop_l, eave_l = bh_l.plinth_top_y, bh_l.eave_y
            for fr_l in faces_l:
                if fr_l["L"] >= 3.0:
                    emit_facade_quad(scene, fr_l, 0.18, fr_l["L"] - 0.18, ptop_l + 0.12, eave_l - 0.25, "ShopSign_ShopBayDE",
                                     uvs=[(0.0, 0.0), (max(1.0, fr_l["L"] / 2.4), 0.0), (max(1.0, fr_l["L"] / 2.4), 1.0), (0.0, 1.0)], d=0.05)
                    # vertical mullions on glazed loggia
                    nm_l = max(2, int(fr_l["L"] / 1.25))
                    for km in range(nm_l + 1):
                        um = 0.18 + (fr_l["L"] - 0.36) * km / nm_l
                        emit_facade_quad(scene, fr_l, um - 0.045, um + 0.045, ptop_l + 0.12, eave_l - 0.25, "GalvSteelDE", d=0.062)
                    # cornice roof trim + parapet glass rail
                    emit_facade_quad(scene, fr_l, 0.0, fr_l["L"], eave_l - 0.12, eave_l + 0.20, "HotelCreamDE", uv_scale=2.0, d=0.08)
            # portico columns along east loggia front (clear zone)
            fr_l = faces_l[max(range(4), key=lambda i: faces_l[i]["L"])]
            for kc in range(4):
                uc = fr_l["L"] * (0.12 + 0.76 * kc / 3.0)
                pc = fpt(fr_l, uc, 0.0, 0.72)
                if not scene.fsb.has_asphalt_pad(pc[0], pc[2], pad=0.16):
                    gyc = float(scene.ground_y(pc[0], pc[2]))
                    add_wcyl(scene, pc[0], pc[2], gyc - 0.35, eave_l - 0.10, 0.13, "TrimStoneDE", segs=8, cap_top=True)
            built.append("hotel_loggia")
        # Paved guest courtyard floor slab inside the enclosed courtyard pocket (5392.0..5395.8, -6694.0..-6687.2)
        for (cx0, cx1, cz0, cz1, m_pave) in (
            (5392.0, 5395.8, -6694.0, -6687.2, "PlazaGraniteDE"),
            (5398.8, 5405.0, -6686.7, -6684.2, "PlazaGraniteDE"),
        ):
            if clear_rect_check(scene, cx0, cx1, cz0, cz1, pad=0.28):
                gx = [cx0, 0.5 * (cx0 + cx1), cx1]
                gz = [cz0, 0.5 * (cz0 + cz1), cz1]
                pts_g = []
                for iz in range(2):
                    for ix in range(2):
                        quad = []
                        for (zz, xx) in ((gz[iz], gx[ix]), (gz[iz], gx[ix + 1]), (gz[iz + 1], gx[ix + 1]), (gz[iz + 1], gx[ix])):
                            quad.append((xx, float(scene.ground_y(xx, zz)) + 0.07, zz))
                        emit_face_w(scene, quad, m_pave, (0.0, 1.0, 0.0), uv_scale=2.0)
        # Courtyard planters & benches + roof terrace timber pergola on hotel_south east side
        for (px_, pz_) in ((5393.4, -6692.2), (5394.6, -6691.0), (5400.5, -6685.4), (5403.6, -6685.4)):
            if not scene.fsb.has_asphalt_pad(px_, pz_, pad=0.75):
                gy_ = float(scene.ground_y(px_, pz_))
                add_planter_lite(scene, px_, pz_, seed_v=91 + int(px_), gy=gy_ + 0.02)
        # Timber roof-terrace pergola on top of hotel_south (south end)
        rt_y = scene.ground_y(5398.4, -6694.0) + 0.65 + 3 * 3.30 + 0.55
        for (pu, pz_) in ((5398.2, -6703.8), (5403.0, -6703.8), (5398.2, -6698.8), (5403.0, -6698.8)):
            add_world_box(scene, pu - 0.08, rt_y, pz_ - 0.08, pu + 0.08, rt_y + 2.35, pz_ + 0.08, "ParkWoodDE", uv_scale=1.6)
        for pz_ in (-6703.8, -6698.8):
            add_world_box(scene, 5397.9, rt_y + 2.28, pz_ - 0.10, 5403.3, rt_y + 2.44, pz_ + 0.10, "ParkWoodDE", uv_scale=1.6)
        for kp in range(6):
            pz_p = -6703.4 + kp * 0.90
            add_world_box(scene, 5397.9, rt_y + 2.42, pz_p - 0.045, 5403.3, rt_y + 2.52, pz_p + 0.045, "ParkWoodDE", uv_scale=1.6)
        # glazed courtyard terrace loggia pavilion east of loggia (roof over 5398.8..5405.0, -6686.7..-6684.2)
        rt2_y = scene.ground_y(5401.5, -6685.4) + 3.35
        add_world_box(scene, 5398.8, rt2_y - 0.16, -6686.7, 5405.0, rt2_y, -6684.2, "HotelCreamDE", uv_scale=2.0)
        add_world_box(scene, 5398.8, rt2_y - 0.80, -6686.7, 5399.05, rt2_y - 0.16, -6684.2, "GlassCurtainDE", uv_scale=2.0)
        for pcol in (5399.0, 5402.0, 5404.8):
            gy_c = float(scene.ground_y(pcol, -6684.3))
            if not scene.fsb.has_asphalt_pad(pcol, -6684.3, pad=0.16):
                add_wcyl(scene, pcol, -6684.3, gy_c - 0.35, rt2_y - 0.16, 0.11, "TrimStoneDE", segs=8, cap_top=True)
    elif cell_key == "b6":
        # Allee-facing frontage pavilion (clear rect [5360.06,5363.44,-6641.44,-6634.56])
        bh = add_campus_wing(scene, "hotel_front_pav", 5360.06, 5363.44, -6641.44, -6634.56,
                             2, 3.30, "HotelCreamDE", tile=3, sign="HOTEL", glass_entrance=True, brise=True)
        if bh is not None:
            built.append("hotel_front_pav")
    return built


def build_sporthalle_extras(scene):
    pass


# ==============================================================================
# Streetscape: Allee corridor (grass median, rails, catenary, sidewalks/curbs, trees)
# ==============================================================================
def _interp_z(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / ((b[0] - a[0]) or 1e-9)
            return a[1] + (b[1] - a[1]) * t
    return pts[-1][1]


def load_tram_rails(gt):
    tr = gt["fsb"].get("tram_rails") or []
    rails = []
    for t in tr:
        pts = [(float(p[0]), float(p[2])) for p in t.get("pts", [])]
        if len(pts) < 2:
            continue
        if pts[0][0] > pts[-1][0]:
            pts.reverse()
        rails.append(pts)
    return rails


def add_tree_safe(scene, wx, wz, species="linden", scale=0.95, bld_polys=None, min_sep=7.2, pad=1.15):
    if not (BBOX[0] + 1.0 <= wx <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= wz <= BBOX[3] - 1.0):
        return False
    if scene.fsb.has_asphalt_pad(wx, wz, pad=pad):
        return False
    for bp in (bld_polys or []):
        xs = [p[0] for p in bp]
        zs = [p[1] for p in bp]
        if min(xs) - 1.4 <= wx <= max(xs) + 1.4 and min(zs) - 1.4 <= wz <= max(zs) + 1.4:
            if point_in_poly(wx, wz, bp):
                return False
    for px, pz in PLACED_TREES:
        if (wx - px) ** 2 + (wz - pz) ** 2 < min_sep ** 2:
            return False
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=(wx * 37 + wz * 13) % 360.0)
        PLACED_TREES.append((wx, wz))
        return True
    except Exception as exc:
        print("  [warn] tree:", exc)
        return False


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        print("  [warn] prop", getattr(fn, "__name__", fn), exc)
        return None


def build_allee_corridor(scene, gt, cell_key, bld_polys):
    """Build Wilhelmshoeher Allee corridor portion within this cell's x range."""
    rect = CELLS[cell_key]["rect"]
    bx0, bx1 = rect[0], rect[1]
    rails = load_tram_rails(gt)
    if len(rails) < 2:
        return
    r0, r1 = rails[0], rails[1]
    x_lo = max(bx0, 4952.0)
    x_hi = min(bx1, 5598.0)
    if x_hi - x_lo < 2.0:
        return

    def center_at(x):
        z0 = _interp_z(r0, x)
        z1 = _interp_z(r1, x)
        return 0.5 * (z0 + z1), abs(z1 - z0)

    def frame_at(x):
        zc, sep = center_at(x)
        xa, xb = max(4950.0, x - 3.0), min(5600.0, x + 3.0)
        za = center_at(xa)[0]
        zb = center_at(xb)[0]
        dx, dz = xb - xa, zb - za
        ln = math.hypot(dx, dz) or 1.0
        tx_, tz_ = dx / ln, dz / ln
        nx_, nz_ = -tz_, tx_
        return x, zc, tx_, tz_, nx_, nz_

    # ---------------- 1) Steel tram rails (2 FSB track polylines) ----------------
    for pts in rails:
        seg_pts = [(float(pts[0][0]), float(pts[0][1]))]
        for p in pts[1:]:
            seg_pts.append((float(p[0]), float(p[1])))
        # include boundary crossing points
        clipped = []
        for i in range(len(seg_pts) - 1):
            a, b = seg_pts[i], seg_pts[i + 1]
            # clip by x range
            if b[0] < x_lo or a[0] > x_hi:
                continue
            if a[0] < x_lo <= b[0]:
                t = (x_lo - a[0]) / ((b[0] - a[0]) or 1e-9)
                clipped.append((x_lo, a[1] + (b[1] - a[1]) * t))
            else:
                clipped.append(a)
            if a[0] <= x_hi < b[0]:
                t = (x_hi - a[0]) / ((b[0] - a[0]) or 1e-9)
                clipped.append((x_hi, a[1] + (b[1] - a[1]) * t))
        if seg_pts[-1][0] >= x_lo and seg_pts[-1][0] <= x_hi:
            clipped.append(seg_pts[-1])
        # dedup
        cl2 = []
        for p in clipped:
            if not cl2 or math.hypot(p[0] - cl2[-1][0], p[1] - cl2[-1][1]) > 0.4:
                cl2.append(p)
        for i in range(len(cl2) - 1):
            a, b = cl2[i], cl2[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dz)
            if ln < 0.5:
                continue
            nx_, nz_ = -dz / ln * 0.05, dx / ln * 0.05
            ya = float(scene.ground_y(a[0], a[1])) + 0.05
            yb = float(scene.ground_y(b[0], b[1])) + 0.05
            t0 = (a[0] - nx_, ya, a[1] - nz_)
            t1 = (a[0] + nx_, ya, a[1] + nz_)
            t2 = (b[0] + nx_, yb, b[1] + nz_)
            t3 = (b[0] - nx_, yb, b[1] - nz_)
            # skip segments near / over live GM_ASPHALT (embedded track crossings stay base FSB)
            if any(scene.fsb.has_asphalt_pad(p[0], p[2], pad=0.08) for p in (t0, t1, t2, t3)):
                continue
            b0 = (t0[0], ya - 0.16, t0[2])
            b1 = (t1[0], ya - 0.16, t1[2])
            b2 = (t2[0], yb - 0.16, t2[2])
            b3 = (t3[0], yb - 0.16, t3[2])
            emit_face_w(scene, [t0, t1, t2, t3], "RailSteelDE", (0.0, 1.0, 0.0), uv_scale=1.0)
            emit_face_w(scene, [b0, b1, t1, t0], "RailSteelDE", (-nx_ / 0.05, 0.0, -nz_ / 0.05), uv_scale=1.0)
            emit_face_w(scene, [b1, b2, t2, t1], "RailSteelDE", (nx_ / 0.05, 0.0, nz_ / 0.05), uv_scale=1.0)
            emit_face_w(scene, [t0, t1, b2, b3], "RailSteelDE", (0.0, 1.0, 0.0), uv_scale=1.0)

    # ---------------- 2) Grass tram median strips ----------------
    station_xs = []
    x = x_lo
    while x <= x_hi + 1e-6:
        station_xs.append(x)
        x += 4.0
    if station_xs[-1] < x_hi - 0.1:
        station_xs.append(x_hi)
    seg_ok = []
    for i in range(len(station_xs) - 1):
        xa, xb = station_xs[i], station_xs[i + 1]
        if xb - xa < 0.6:
            continue
        ok = True
        quad_pts = []
        half_w = 1.50 if (xa < 5110.0 and xb > 5026.0) else 2.35
        for x_ in (xa, xb):
            xx, zc, tx_, tz_, nx_, nz_ = frame_at(x_)
            for s_ in (-half_w, 0.0, half_w):
                px, pz = xx + nx_ * s_, zc + nz_ * s_
                if scene.fsb.has_asphalt_pad(px, pz, pad=0.16):
                    ok = False
                    break
            if not ok:
                break
            for s_ in (-half_w, half_w):
                px, pz = xx + nx_ * s_, zc + nz_ * s_
                quad_pts.append((px, float(scene.ground_y(px, pz)) + 0.04, pz, xx, zc, nx_, nz_, s_))
        if not ok:
            continue
        # corners order: [a_left, a_right, b_left, b_right]? we appended a(-), a(+), b(-), b(+)
        a_l, a_r, b_l, b_r = quad_pts
        # top quad
        emit_face_w(scene, [a_l[:3], a_r[:3], b_r[:3], b_l[:3]], "ShopSign_GrassDE", (0.0, 1.0, 0.0),
                    uvs=[(a_l[0] / 3.2, a_l[2] / 3.2), (a_r[0] / 3.2, a_r[2] / 3.2),
                         (b_r[0] / 3.2, b_r[2] / 3.2), (b_l[0] / 3.2, b_l[2] / 3.2)])
        # side skirts buried below ground
        for (c0, c1, sgn_s) in ((a_l, b_l, -1.0), (a_r, b_r, 1.0)):
            nx_, nz_ = c0[5], c0[6]
            emit_face_w(scene, [(c0[0], c0[1] - 0.28, c0[2]), (c1[0], c1[1] - 0.28, c1[2]),
                                (c1[0], c1[1], c1[2]), (c0[0], c0[1], c0[2])],
                        "ShopSign_GrassDE", (nx_ * sgn_s, 0.0, nz_ * sgn_s),
                        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.2), (0.0, 0.2)])

    # ---------------- 3) Catenary masts (19m spacing, BOTH sides where clear), cantilevers, insulators, headspans & bold wires ----------------
    mast_list = []
    # Collect per-station poles on both sides so opposite-mast pairs line up for headspans
    x_st = 4962.0
    while x_st <= 5594.0:
        if bx0 <= x_st < bx1:
            xx, zc, tx_, tz_, nx_, nz_ = frame_at(x_st)
            for side_p in (+1.0, -1.0):
                chosen = None
                for off_mag in (3.05, 2.75, 3.35, 3.65, 3.95, 4.25, 2.45, 0.0):
                    off = side_p * off_mag
                    px, pz = xx + nx_ * off, zc + nz_ * off
                    if not (bx0 + 0.5 <= px <= bx1 - 0.5 and BBOX[2] + 0.5 <= pz <= BBOX[3] - 0.5):
                        continue
                    if not scene.fsb.has_asphalt_pad(px, pz, pad=0.38):
                        chosen = (px, pz, off)
                        break
                if not chosen:
                    continue
                px, pz, off = chosen
                gy = float(scene.ground_y(px, pz))
                # main steel tubular pole (grounded skirt, 6-seg) + concrete foundation collar (5-seg, lean)
                add_wcyl(scene, px, pz, gy - 0.52, gy + 8.65, 0.125, "CatenaryMastDE", segs=6, cap_top=True)
                add_wcyl(scene, px, pz, gy - 0.35, gy + 0.16, 0.22, "ConcreteMidDE", segs=5, cap_top=True)
                # upper cantilever arm + diagonal tie rod + insulators (lean quad ribbons + 1 white box per mast)
                cx_a, cz_a = xx, zc
                arm_len = math.hypot(cx_a - px, cz_a - pz)
                if arm_len > 0.3:
                    yaw_a = math.atan2(cz_a - pz, cx_a - px)
                    # arm as crossed flat ribbon (2 quads = 8v vs 20v obox)
                    ax_, az_ = -math.sin(yaw_a) * 0.055, math.cos(yaw_a) * 0.055
                    emit_face_w(scene, [(px, gy + 6.86, pz), (cx_a, gy + 6.86, cz_a),
                                        (cx_a, gy + 7.00, cz_a), (px, gy + 7.00, pz)],
                                "CatenaryMastDE", (ax_ / 0.055, 0.0, az_ / 0.055), uv_scale=1.0)
                    emit_face_w(scene, [(px + ax_, gy + 6.93, pz + az_), (cx_a + ax_, gy + 6.93, cz_a + az_),
                                        (cx_a - ax_, gy + 6.93, cz_a - az_), (px - ax_, gy + 6.93, pz - az_)],
                                "CatenaryMastDE", (0.0, 1.0, 0.0), uv_scale=1.0)
                    # diagonal tie rod (lean 1 quad ribbon)
                    mx_t, mz_t = 0.5 * (px + cx_a), 0.5 * (pz + cz_a)
                    emit_face_w(scene, [(px, gy + 8.05, pz), (cx_a, gy + 7.00, cz_a),
                                        (cx_a, gy + 7.08, cz_a), (px, gy + 8.13, pz)],
                                "CatenaryMastDE", (ax_ / 0.055, 0.0, az_ / 0.055), uv_scale=1.0)
                    # ceramic insulator stack at arm tip (3 small quads instead of heavy boxes)
                    ins_x = px + (cx_a - px) * 0.86
                    ins_z = pz + (cz_a - pz) * 0.86
                    add_world_box(scene, ins_x - 0.08, gy + 6.66, ins_z - 0.08, ins_x + 0.08, gy + 6.90, ins_z + 0.08,
                                  "CatenaryInsulDE", uv_scale=1.0)
                # lean mast cap finial (5-seg)
                add_wcyl(scene, px, pz, gy + 8.62, gy + 8.86, 0.165, "CatenaryMastDE", segs=5, cap_top=True)
                mast_list.append((x_st, px, pz, gy, off))
        x_st += 19.0
    # contact wires + messenger wire + vertical droppers along both rails (bolder, readable in mid-distance)
    for pts in rails:
        cl2 = []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if b[0] < x_lo or a[0] > x_hi:
                continue
            if a[0] < x_lo <= b[0]:
                t = (x_lo - a[0]) / ((b[0] - a[0]) or 1e-9)
                cl2.append((x_lo, a[1] + (b[1] - a[1]) * t))
            elif a[0] >= x_lo and a[0] <= x_hi:
                cl2.append(a)
            if a[0] <= x_hi < b[0]:
                t = (x_hi - a[0]) / ((b[0] - a[0]) or 1e-9)
                cl2.append((x_hi, a[1] + (b[1] - a[1]) * t))
        if pts[-1][0] <= x_hi and pts[-1][0] >= x_lo:
            cl2.append(pts[-1])
        dense = []
        for p in cl2:
            if dense and math.hypot(p[0] - dense[-1][0], p[1] - dense[-1][1]) < 0.5:
                continue
            dense.append(p)
        for i in range(len(dense) - 1):
            a, b = dense[i], dense[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dz)
            if ln < 0.8:
                continue
            nsub = max(1, int(math.ceil(ln / 16.0)))
            for j in range(nsub):
                t0, t1 = j / nsub, (j + 1) / nsub
                ax, az = a[0] + dx * t0, a[1] + dz * t0
                bx_, bz_ = a[0] + dx * t1, a[1] + dz * t1
                ya_c = float(scene.ground_y(ax, az)) + 6.28
                yb_c = float(scene.ground_y(bx_, bz_)) + 6.28
                # Cycle 7: subtle parabolic messenger-wire sag between 19 m masts (zero extra vertices)
                ph_a = ((ax - 4962.0) % 19.0) / 19.0
                ph_b = ((bx_ - 4962.0) % 19.0) / 19.0
                sag_a = 0.26 * (math.sin(math.pi * ph_a) ** 2)
                sag_b = 0.26 * (math.sin(math.pi * ph_b) ** 2)
                ya_m = ya_c + 0.92 - sag_a
                yb_m = yb_c + 0.92 - sag_b
                # bold contact wire (crossed ribbons, Cycle 6: 0.115 m wide + higher-contrast galvanized highlight)
                hw_c = 0.056
                emit_face_w(scene, [(ax, ya_c - hw_c, az), (bx_, yb_c - hw_c, bz_),
                                    (bx_, yb_c + hw_c, bz_), (ax, ya_c + hw_c, az)],
                            "CatenaryWireDE", (nx_, 0.0, nz_), uv_scale=1.0)
                px_, pz_ = -(bz_ - az) / (ln / nsub or 1.0) * hw_c, (bx_ - ax) / (ln / nsub or 1.0) * hw_c
                emit_face_w(scene, [(ax - px_, ya_c, az - pz_), (ax + px_, ya_c, az + pz_),
                                    (bx_ + px_, yb_c, bz_ + pz_), (bx_ - px_, yb_c, bz_ - pz_)],
                            "CatenaryWireDE", (0.0, 1.0, 0.0), uv_scale=1.0)
                # upper messenger wire (0.076 m wide ribbon)
                emit_face_w(scene, [(ax, ya_m - 0.038, az), (bx_, yb_m - 0.038, bz_),
                                    (bx_, yb_m + 0.038, bz_), (ax, ya_m + 0.038, az)],
                            "CatenaryWireDE", (nx_, 0.0, nz_), uv_scale=1.0)
            # vertical droppers every ~9.5 m connecting messenger to contact wire
            ndr = max(1, int(ln / 9.5))
            for jd in range(ndr):
                td = (jd + 0.5) / ndr
                dxp, dzp = a[0] + dx * td, a[1] + dz * td
                gy_d = float(scene.ground_y(dxp, dzp))
                ph_d = ((dxp - 4962.0) % 19.0) / 19.0
                sag_d = 0.26 * (math.sin(math.pi * ph_d) ** 2)
                y_lo_d, y_hi_d = gy_d + 6.28, gy_d + 7.20 - sag_d
                emit_face_w(scene, [(dxp - 0.020, y_lo_d, dzp), (dxp + 0.020, y_lo_d, dzp),
                                    (dxp + 0.020, y_hi_d, dzp), (dxp - 0.020, y_hi_d, dzp)],
                            "CatenaryWireDE", (1.0, 0.0, 0.0), uv_scale=1.0)
                emit_face_w(scene, [(dxp, y_lo_d, dzp - 0.020), (dxp, y_lo_d, dzp + 0.020),
                                    (dxp, y_hi_d, dzp + 0.020), (dxp, y_hi_d, dzp - 0.020)],
                            "CatenaryWireDE", (0.0, 0.0, 1.0), uv_scale=1.0)
    # cross-headspan portal wires at EVERY station that has opposite-side masts (complete pairs!)
    by_station = {}
    for (x_st, px, pz, gy, off) in mast_list:
        by_station.setdefault(round(x_st, 1), []).append((x_st, px, pz, gy, off))
    for xk in sorted(by_station.keys()):
        poles = by_station[xk]
        pos_p = [p for p in poles if p[4] >= 0.0]
        neg_p = [p for p in poles if p[4] < 0.0]
        if pos_p and neg_p:
            m_a, m_b = pos_p[0], neg_p[0]
            ya_h = 0.5 * (m_a[3] + m_b[3]) + 7.20
            ex, ez = m_b[1] - m_a[1], m_b[2] - m_a[2]
            el = math.hypot(ex, ez)
            if 3.0 < el < 20.0:
                hw_h = 0.048
                emit_face_w(scene, [(m_a[1], ya_h - hw_h, m_a[2]), (m_b[1], ya_h - hw_h, m_b[2]),
                                    (m_b[1], ya_h + hw_h, m_b[2]), (m_a[1], ya_h + hw_h, m_a[2])],
                            "CatenaryWireDE", (-ez / el * 0.05, 0.2 * 0.05, ex / el * 0.05), uv_scale=1.0)
                # 2 vertical hangers to track contact wires
                for frac in (0.30, 0.70):
                    hx = m_a[1] + ex * frac
                    hz = m_a[2] + ez * frac
                    emit_face_w(scene, [(hx - 0.016, ya_h - 1.04, hz), (hx + 0.016, ya_h - 1.04, hz),
                                        (hx + 0.016, ya_h, hz), (hx - 0.016, ya_h, hz)],
                                "CatenaryWireDE", (1.0, 0.0, 0.0), uv_scale=1.0)
                    emit_face_w(scene, [(hx, ya_h - 1.04, hz - 0.016), (hx, ya_h - 1.04, hz + 0.016),
                                        (hx, ya_h, hz + 0.016), (hx, ya_h, hz - 0.016)],
                                "CatenaryWireDE", (0.0, 0.0, 1.0), uv_scale=1.0)

    # ---------------- 4) Adaptive curb + paver sidewalks both sides (smoothed profile, longer runs) ----------------
    step = 2.0
    ns = max(2, int((x_hi - x_lo) / step) + 1)
    station_data = []
    for si in range(ns):
        x = x_lo + (x_hi - x_lo) * si / (ns - 1)
        xx, zc, tx_, tz_, nx_, nz_ = frame_at(x)
        per_side = {}
        for side in (+1.0, -1.0):
            # scan magnitudes 7.6..18.5 for clear intervals (wider capture reduces bare gaps)
            intervals = []
            cur = None
            t = 7.6
            while t <= 18.5 + 1e-6:
                px, pz = xx + nx_ * (t * side), zc + nz_ * (t * side)
                clr = (not scene.fsb.has_asphalt_pad(px, pz, pad=0.20)
                       and BBOX[0] + 0.3 <= px <= BBOX[1] - 0.3
                       and BBOX[2] + 0.3 <= pz <= BBOX[3] - 0.3)
                if clr:
                    if cur is None:
                        cur = [t, t]
                    else:
                        cur[1] = t
                else:
                    if cur is not None and (cur[1] - cur[0]) >= 2.0:
                        intervals.append(tuple(cur))
                    cur = None
                t += 0.15
            if cur is not None and (cur[1] - cur[0]) >= 2.0:
                intervals.append(tuple(cur))
            if not intervals:
                continue
            # choose interval closest to target magnitude 13.2
            intervals.sort(key=lambda iv: abs(0.5 * (iv[0] + iv[1]) - 13.2))
            m_lo, m_hi = intervals[0]
            width = min(2.05, (m_hi - m_lo) - 0.28)
            if width < 1.2:
                continue
            s_curb = side * (m_lo + 0.15)
            per_side[side] = (s_curb, width, m_lo, m_hi)
        station_data.append((x, xx, zc, tx_, tz_, nx_, nz_, per_side))

    for side in (+1.0, -1.0):
        runs = []
        cur_run = []
        prev_s = None
        for (x, xx, zc, tx_, tz_, nx_, nz_, per_side) in station_data:
            if side not in per_side:
                if len(cur_run) >= 4:
                    runs.append(cur_run)
                cur_run = []
                prev_s = None
                continue
            s_curb, width, _, _ = per_side[side]
            if prev_s is not None and abs(s_curb - prev_s) > 1.05:
                if len(cur_run) >= 4:
                    runs.append(cur_run)
                cur_run = []
            cur_run.append((x, xx, zc, nx_, nz_, s_curb, width))
            prev_s = s_curb
        if len(cur_run) >= 4:
            runs.append(cur_run)
        for run in runs:
            if len(run) < 4:
                continue
            # smoothed & slope-clamped curb profile (<=0.025 m/m -> audit step/curv safe)
            prof = _smooth_run_profile(scene, run, max_2m_delta=0.024)
            for i in range(len(run) - 1):
                xa, xaa, zca, nx_a, nz_a, sc_a, w_a = run[i]
                xb, xbb, zcb, nx_b, nz_b, sc_b, w_b = run[i + 1]
                w_use = min(w_a, w_b)
                if w_use < 1.15:
                    continue
                ya_c = prof[i]
                yb_c = prof[i + 1]

                def Wp(xx_, zc_, nx_, nz_, s_):
                    return (xx_ + nx_ * s_, zc_ + nz_ * s_)
                ca_i = Wp(xaa, zca, nx_a, nz_a, sc_a - side * 0.09)
                ca_o = Wp(xaa, zca, nx_a, nz_a, sc_a + side * 0.09)
                cb_i = Wp(xbb, zcb, nx_b, nz_b, sc_b - side * 0.09)
                cb_o = Wp(xbb, zcb, nx_b, nz_b, sc_b + side * 0.09)
                pa_o_a = Wp(xaa, zca, nx_a, nz_a, sc_a + side * (0.09 + w_use))
                pa_o_b = Wp(xbb, zcb, nx_b, nz_b, sc_b + side * (0.09 + w_use))
                if any(scene.fsb.has_asphalt_pad(px, pz, pad=0.06) for px, pz in (ca_i, ca_o, cb_i, cb_o, pa_o_a, pa_o_b)):
                    continue
                ya_o = float(scene.ground_y(ca_o[0], ca_o[1]))
                yb_o = float(scene.ground_y(cb_o[0], cb_o[1]))
                pa_ya = float(scene.ground_y(pa_o_a[0], pa_o_a[1]))
                pa_yb = float(scene.ground_y(pa_o_b[0], pa_o_b[1]))
                ch = 0.115
                # smooth granite curb top following smoothed profile
                emit_face_w(scene, [(ca_i[0], ya_c + ch, ca_i[1]), (ca_o[0], ya_c + ch, ca_o[1]),
                                    (cb_o[0], yb_c + ch, cb_o[1]), (cb_i[0], yb_c + ch, cb_i[1])],
                            "BordsteinGranitDE", (0.0, 1.0, 0.0), uv_scale=1.0)
                # curb outer/riser faces (buried skirt well below ground)
                emit_face_w(scene, [(ca_i[0], ya_c - 0.55, ca_i[1]), (cb_i[0], yb_c - 0.55, cb_i[1]),
                                    (cb_i[0], yb_c + ch, cb_i[1]), (ca_i[0], ya_c + ch, ca_i[1])],
                            "BordsteinGranitDE", (-nx_a * side, 0.0, -nz_a * side), uv_scale=1.0)
                emit_face_w(scene, [(ca_o[0], ya_c - 0.55, ca_o[1]), (cb_o[0], yb_c - 0.55, cb_o[1]),
                                    (cb_o[0], yb_c + ch, cb_o[1]), (ca_o[0], ya_c + ch, ca_o[1])],
                            "BordsteinGranitDE", (nx_a * side, 0.0, nz_a * side), uv_scale=1.0)
                # paver sidewalk top: near-curb follows smoothed curb, outer follows terrain
                emit_face_w(scene, [(ca_o[0], ya_c + ch - 0.01, ca_o[1]), (cb_o[0], yb_c + ch - 0.01, cb_o[1]),
                                    (pa_o_b[0], pa_yb + ch - 0.01, pa_o_b[1]), (pa_o_a[0], pa_ya + ch - 0.01, pa_o_a[1])],
                            "granite_de", (0.0, 1.0, 0.0), uv_scale=1.7)
                # outer paver skirt buried
                emit_face_w(scene, [(pa_o_a[0], pa_ya - 0.55, pa_o_a[1]), (pa_o_b[0], pa_yb - 0.55, pa_o_b[1]),
                                    (pa_o_b[0], pa_yb + ch - 0.01, pa_o_b[1]), (pa_o_a[0], pa_ya + ch - 0.01, pa_o_a[1])],
                            "granite_de", (nx_a * side, 0.0, nz_a * side), uv_scale=1.7)
            # trees, benches, bins, bike racks, planters & parked cars along run
            for k in range(1, len(run) - 1):
                x, xx, zc, nx_, nz_, sc_, w_ = run[k]
                if k % 4 == 2:
                    for trial_s in (sc_ + side * (0.09 + w_ + 0.45), sc_ + side * (0.09 + w_ * 0.5), sc_ - side * 0.15):
                        px, pz = xx + nx_ * trial_s, zc + nz_ * trial_s
                        if add_tree_safe(scene, px, pz, species="linden", scale=0.92 + 0.06 * ((k * 7) % 3),
                                         bld_polys=bld_polys, min_sep=7.5, pad=1.05):
                            break
                if k % 12 == 4:
                    px, pz = xx + nx_ * (sc_ + side * (0.09 + w_ * 0.55)), zc + nz_ * (sc_ + side * (0.09 + w_ * 0.55))
                    if not scene.fsb.has_asphalt_pad(px, pz, pad=0.7) and not any(point_in_poly(px, pz, bp) for bp in bld_polys):
                        gy = prof[k] + 0.115
                        yaw_b = math.degrees(math.atan2(nx_ * side, nz_ * side))
                        add_bench_lite(scene, px, pz, yaw_deg=yaw_b, gy=gy, length=1.75)
                if k % 20 == 9:
                    # litter bin beside lamp/bench on sidewalk
                    px, pz = xx + nx_ * (sc_ + side * (0.12 + w_ * 0.15)), zc + nz_ * (sc_ + side * (0.12 + w_ * 0.15))
                    if not scene.fsb.has_asphalt_pad(px, pz, pad=0.45) and not any(point_in_poly(px, pz, bp) for bp in bld_polys):
                        yaw_b = math.degrees(math.atan2(nx_ * side, nz_ * side))
                        add_bin_lite(scene, px, pz, yaw_deg=yaw_b, gy=prof[k] + 0.115)
                if k % 26 == 13:
                    # bicycle rack near transit/retail stops
                    px, pz = xx + nx_ * (sc_ + side * (0.42 + w_ * 0.25)), zc + nz_ * (sc_ + side * (0.42 + w_ * 0.25))
                    if not scene.fsb.has_asphalt_pad(px, pz, pad=0.70) and not any(point_in_poly(px, pz, bp) for bp in bld_polys):
                        yaw_b = math.degrees(math.atan2(tz_, tx_))
                        add_bike_rack(scene, px, pz, yaw_deg=yaw_b)
                if k % 24 == 6:
                    # curbside parked car on outer clear verge (grounded, 0 wheel_sink)
                    for t_off_m in (15.4, 16.4, 14.6):
                        cx_c = xx + nx_ * (side * t_off_m)
                        cz_c = zc + nz_ * (side * t_off_m)
                        if any(scene.fsb.has_asphalt_pad(cx_c + u * tx_ - v * nx_ * side, cz_c + u * tz_ - v * nz_ * side, pad=0.22)
                               for u in (-2.3, 0.0, 2.3) for v in (-1.0, 0.0, 1.0)):
                            continue
                        if any(point_in_poly(cx_c + u * tx_ - v * nx_ * side, cz_c + u * tz_ - v * nz_ * side, bp)
                               for u in (-2.2, 0.0, 2.2) for v in (-0.9, 0.9) for bp in bld_polys):
                            continue
                        gs = [float(scene.ground_y(cx_c + u * tx_, cz_c + u * tz_)) for u in (-2.0, 0.0, 2.0)]
                        if max(gs) - min(gs) > 0.16:
                            continue
                        if any(math.hypot(cx_c - ax_, cz_c - az_) < 6.5 for (ax_, az_) in PLACED_PROPS):
                            continue
                        paints = [(0.64, 0.66, 0.68), (0.08, 0.09, 0.10), (0.56, 0.12, 0.10), (0.14, 0.22, 0.38), (0.82, 0.82, 0.80)]
                        paint_rgb = paints[abs(int(cx_c * 3 + k)) % len(paints)]
                        yaw_car = math.degrees(math.atan2(tz_, tx_)) + (180.0 if side < 0 else 0.0)
                        add_parked_car(scene, cx_c, cz_c, yaw_deg=yaw_car, paint_rgb=paint_rgb)
                        PLACED_PROPS.append((cx_c, cz_c))
                        break

    # ---------------- 4b) Smooth welded junction corner-return curb fillet arcs ----------------
    add_junction_corner_fillets(scene, gt, cell_key, bld_polys)
    # ---------------- 4c) Cycle 5: curated curbside parked cars & street furniture along Luisenstr/Seitenstr ----------------
    add_midstreet_cars_and_props(scene, cell_key, bld_polys)

    # ---------------- 5) RM zebra crosswalks along Allee ----------------
    for xc in (5022.0, 5084.0, 5130.0, 5186.0, 5274.0, 5338.0, 5408.0, 5468.0, 5512.0, 5556.0):
        if not (bx0 + 2.0 <= xc <= bx1 - 2.0):
            continue
        xx, zc, tx_, tz_, nx_, nz_ = frame_at(xc)
        # bars spaced along normal from -11.5 to +11.5 every 1.15m
        s_vals = [-10.6 + 1.15 * k for k in range(19)]
        bar_w = 3.8
        for s_ in s_vals:
            cx_b, cz_b = xx + nx_ * s_, zc + nz_ * s_
            # skip if not near asphalt at all
            on_a = scene.is_asphalt(cx_b, cz_b)
            corners = []
            for du, dv in ((-bar_w * 0.5, -0.26), (bar_w * 0.5, -0.26), (bar_w * 0.5, 0.26), (-bar_w * 0.5, 0.26)):
                px = cx_b + tx_ * du + nx_ * dv
                pz = cz_b + tz_ * du + nz_ * dv
                if scene.is_asphalt(px, pz):
                    yy = float(scene.road_y(px, pz)) + 0.018
                else:
                    yy = float(scene.ground_y(px, pz)) + 0.045
                corners.append((px, yy, pz))
            # emit only full bars wholly on asphalt (avoids partial/levitating decals)
            corners = []
            all_asph = True
            for du, dv in ((-bar_w * 0.5, -0.26), (bar_w * 0.5, -0.26), (bar_w * 0.5, 0.26), (-bar_w * 0.5, 0.26)):
                px = cx_b + tx_ * du + nx_ * dv
                pz = cz_b + tz_ * du + nz_ * dv
                if scene.is_asphalt(px, pz):
                    corners.append((px, float(scene.road_y(px, pz)) + 0.018, pz))
                else:
                    all_asph = False
                    break
            if not all_asph:
                continue
            emit_face_w(scene, corners, "RM_WhiteStripe", (0.0, 1.0, 0.0), uv_scale=1.0)

    # ---------------- 6) Murhardstrasse/Universitaet tram stop (B2 only) ----------------
    if cell_key == "b2":
        build_tram_stop_platforms(scene, frame_at, bld_polys)


def build_tram_stop_platforms(scene, frame_at, bld_polys):
    """Median side platforms with tactile strips, glass shelters, NVV pylons, benches, H signs."""
    x_start, x_end = 5031.0, 5104.0
    stations = []
    x = x_start
    while x <= x_end + 1e-6:
        xx, zc, tx_, tz_, nx_, nz_ = frame_at(x)
        # scan clear median offsets s in [-5.5..5.5]
        intervals = []
        cur = None
        s = -6.0
        while s <= 6.0 + 1e-6:
            px, pz = xx + nx_ * s, zc + nz_ * s
            clr = not scene.fsb.has_asphalt_pad(px, pz, pad=0.14)
            if clr:
                if cur is None:
                    cur = [s, s]
                else:
                    cur[1] = s
            else:
                if cur is not None and cur[1] - cur[0] >= 1.5:
                    intervals.append(tuple(cur))
                cur = None
            s += 0.12
        if cur is not None and cur[1] - cur[0] >= 1.5:
            intervals.append(tuple(cur))
        # find interval containing s=0
        med = None
        for iv in intervals:
            if iv[0] <= 0.0 <= iv[1]:
                med = iv
                break
        if med is None:
            stations.append((x, xx, zc, nx_, nz_, None, None))
            x += 2.0
            continue
        s_lo, s_hi = med
        # track offsets approx +-1.35
        n_p = (s_lo + 0.16, -1.35 - 0.32)
        s_p = (1.35 + 0.32, s_hi - 0.16)
        if n_p[1] - n_p[0] < 1.35:
            n_p = None
        if s_p[1] - s_p[0] < 1.35:
            s_p = None
        stations.append((x, xx, zc, nx_, nz_, n_p, s_p))
        x += 2.0

    def emit_platform_side(which):
        runs = []
        cur_run = []
        for st in stations:
            pr = st[5] if which == "n" else st[6]
            if pr is None:
                if len(cur_run) >= 3:
                    runs.append(cur_run)
                cur_run = []
                continue
            cur_run.append((st[0], st[1], st[2], st[3], st[4], pr[0], pr[1]))
        if len(cur_run) >= 3:
            runs.append(cur_run)
        for run in runs:
            centers = []
            for i in range(len(run) - 1):
                xa, xaa, zca, nx_a, nz_a, sa0, sa1 = run[i]
                xb, xbb, zcb, nx_b, nz_b, sb0, sb1 = run[i + 1]
                a0, a1 = max(sa0, sb0), min(sa1, sb1)
                if a1 - a0 < 1.2:
                    continue
                pts_w = []
                for xx_, zc_, nx_, nz_, s_ in ((xaa, zca, nx_a, nz_a, a0 + 0.06), (xaa, zca, nx_a, nz_a, a1 - 0.06),
                                               (xbb, zcb, nx_b, nz_b, a1 - 0.06), (xbb, zcb, nx_b, nz_b, a0 + 0.06)):
                    px, pz = xx_ + nx_ * s_, zc_ + nz_ * s_
                    pts_w.append((px, float(scene.ground_y(px, pz)) + 0.25, pz))
                # platform top
                emit_face_w(scene, pts_w, "ConcreteLightDE", (0.0, 1.0, 0.0), uv_scale=1.8)
                # tactile strip along track-facing inner edge
                inner_s = sa1 if which == "n" else sa0
                t_s0 = inner_s - 0.34 if which == "n" else inner_s
                t_s1 = inner_s if which == "n" else inner_s + 0.34
                tp = []
                for xx_, zc_, nx_, nz_ in ((xaa, zca, nx_a, nz_a), (xbb, zcb, nx_b, nz_b)):
                    for s_ in (t_s0, t_s1):
                        px, pz = xx_ + nx_ * s_, zc_ + nz_ * s_
                        tp.append((px, float(scene.ground_y(px, pz)) + 0.262, pz))
                # order for quad: a_s0, a_s1, b_s1, b_s0
                emit_face_w(scene, [tp[0], tp[1], tp[3], tp[2]], "TactileYellowDE", (0.0, 1.0, 0.0), uv_scale=2.0)
                # vertical sides (curb faces): mapkit pt order a_s0, a_s1, b_s1, b_s0
                if which == "n":
                    side_specs = [(pts_w[0], pts_w[3], nx_a, nz_a, -1.0),
                                  (pts_w[1], pts_w[2], nx_b, nz_b, 1.0)]
                else:
                    side_specs = [(pts_w[0], pts_w[3], nx_a, nz_a, -1.0),
                                  (pts_w[1], pts_w[2], nx_b, nz_b, 1.0)]
                for (pa, pb, nx_, nz_, sd) in side_specs:
                    emit_face_w(scene, [(pa[0], pa[1] - 0.60, pa[2]), (pb[0], pb[1] - 0.60, pb[2]),
                                        (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                                "ConcreteMidDE", (nx_ * sd, 0.0, nz_ * sd), uv_scale=2.0)
                # end caps
                for (pa, pb, xx2, zc2) in ((pts_w[0], pts_w[1], xaa, zca), (pts_w[3], pts_w[2], xbb, zcb)):
                    dxe = pb[0] - pa[0]
                    dze = pb[2] - pa[2]
                    lne = math.hypot(dxe, dze) or 1.0
                    nxe, nze = dze / lne, -dxe / lne
                    emit_face_w(scene, [(pa[0], pa[1] - 0.60, pa[2]), (pb[0], pb[1] - 0.60, pb[2]),
                                        (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                                "ConcreteMidDE", (nxe, 0.0, nze), uv_scale=2.0)
                if not centers or centers[-1][0] != run[i]:
                    pass
            # determine station at mid x for props
            centers = run

    emit_platform_side("n")
    emit_platform_side("s")

    # Place shelters, NVV pylons, benches, H signs on clear platform spots
    def station_at(x_target):
        best = min(stations, key=lambda st: abs(st[0] - x_target))
        return best

    # Shelters (north & south)
    for which, x_target, bays in (("n", 5041.0, 2), ("s", 5058.0, 2)):
        st = station_at(x_target)
        pr = st[5] if which == "n" else st[6]
        if pr is None:
            continue
        x, xx, zc, nx_, nz_, s_lo, s_hi = st[0], st[1], st[2], st[3], st[4], pr[0], pr[1]
        s_mid = 0.5 * (s_lo + s_hi)
        px, pz = xx + nx_ * s_mid, zc + nz_ * s_mid
        if not scene.fsb.has_asphalt_pad(px, pz, pad=0.35):
            yaw_sh = math.atan2(nz_, nx_)
            add_prop_safe(scene.add_bus_shelter, (px, pz), yaw=yaw_sh, bays=bays, style="de_glass_dark")
            PLACED_PROPS.append((px, pz))
    # NVV pylons at 4 platform points
    for which, x_target, yaw_off in (("n", 5034.0, 0.0), ("n", 5096.0, 0.0), ("s", 5036.0, 180.0), ("s", 5092.0, 180.0)):
        st = station_at(x_target)
        pr = st[5] if which == "n" else st[6]
        if pr is None:
            continue
        x, xx, zc, nx_, nz_, s_lo, s_hi = st[0], st[1], st[2], st[3], st[4], pr[0], pr[1]
        s_mid = 0.5 * (s_lo + s_hi)
        px, pz = xx + nx_ * s_mid, zc + nz_ * s_mid
        if not scene.fsb.has_asphalt_pad(px, pz, pad=0.4):
            gy = float(scene.ground_y(px, pz)) + 0.25
            yaw_p = math.degrees(math.atan2(nz_, nx_)) + yaw_off
            add_pylon_lite(scene, px, pz, yaw_deg=yaw_p, gy=gy)
            PLACED_PROPS.append((px, pz))
    # Benches on platforms
    for which, x_target in (("n", 5050.0), ("n", 5074.0), ("s", 5070.0), ("s", 5088.0)):
        st = station_at(x_target)
        pr = st[5] if which == "n" else st[6]
        if pr is None:
            continue
        x, xx, zc, nx_, nz_, s_lo, s_hi = st[0], st[1], st[2], st[3], st[4], pr[0], pr[1]
        s_mid = 0.5 * (s_lo + s_hi)
        px, pz = xx + nx_ * s_mid, zc + nz_ * s_mid
        if not scene.fsb.has_asphalt_pad(px, pz, pad=0.45):
            gy = float(scene.ground_y(px, pz)) + 0.25
            yaw_b = math.degrees(math.atan2(nz_, nx_))
            add_bench_lite(scene, px, pz, yaw_deg=yaw_b, gy=gy, length=1.75)
            PLACED_PROPS.append((px, pz))
    # StVO H signs at platform ends
    for which, x_target in (("n", 5031.5), ("n", 5103.0), ("s", 5033.0), ("s", 5103.5)):
        st = station_at(x_target)
        pr = st[5] if which == "n" else st[6]
        if pr is None:
            pr = st[5] if which == "n" else st[6]
        if pr is None:
            continue
        x, xx, zc, nx_, nz_, s_lo, s_hi = st[0], st[1], st[2], st[3], st[4], pr[0], pr[1]
        s_mid = 0.5 * (s_lo + s_hi)
        px, pz = xx + nx_ * s_mid, zc + nz_ * s_mid
        if not scene.fsb.has_asphalt_pad(px, pz, pad=0.3):
            add_prop_safe(add_stvo_sign_grounded, scene, (px, pz), yaw_deg=0.0 if which == "n" else 180.0,
                          code="H", height=2.25)


def add_midstreet_cars_and_props(scene, cell_key, bld_polys):
    """Cycle 5: place grounded curbside parked cars, bike racks, litter bins, benches and planters
    along Luisenstrasse & Königstor/side streets using FSB road edges (strictly clear of asphalt)."""
    if cell_key not in ("b2", "b3", "b4", "b5", "b6", "b7"):
        return
    import json as _json
    fsb_p = os.path.join(SECTOR_DIR, "build", "fsb_sector.json")
    if not os.path.exists(fsb_p):
        return
    try:
        fsb_data = _json.load(open(fsb_p, "r", encoding="utf-8"))
    except Exception:
        return
    rect = CELLS[cell_key]["rect"]
    bx0, bx1, bz0, bz1 = rect
    rng = random.Random(sum(ord(c) for c in cell_key) * 97 + 11)
    paints = [(0.64, 0.66, 0.68), (0.08, 0.09, 0.10), (0.56, 0.12, 0.10), (0.14, 0.22, 0.38), (0.82, 0.82, 0.80)]
    cars_placed = 0
    max_cars = {"b2": 5, "b3": 3, "b4": 5, "b5": 5, "b6": 4, "b7": 2}[cell_key]
    props_placed = 0
    max_props = {"b2": 5, "b3": 4, "b4": 5, "b5": 5, "b6": 4, "b7": 2}[cell_key]
    ev_placed = 0
    ev_max = 2 if cell_key in ("b2", "b5", "b4", "b6") else 1
    # deterministic shuffled eligible road edges
    edges = []
    for r in fsb_data.get("roads", []):
        if r.get("length_m", 0) < 16.0 or r.get("width_m", 0) < 3.1 or r.get("width_m", 0) > 16.0:
            continue
        pts = r.get("pts", [])
        if len(pts) < 2:
            continue
        cx_e = sum(p[0] for p in pts) / len(pts)
        cz_e = sum(p[2] for p in pts) / len(pts)
        if not (bx0 + 3.0 <= cx_e < bx1 - 3.0 and bz0 + 3.0 <= cz_e < bz1 - 3.0):
            continue
        edges.append((abs(int(r.get("edge_id", 0)) * 17) % 997, r))
    edges.sort(key=lambda t: t[0])
    for _, r in edges:
        if cars_placed >= max_cars and props_placed >= max_props:
            break
        pts = r["pts"]
        w_half = float(r["width_m"]) * 0.5
        for seg_i in range(len(pts) - 1):
            if cars_placed >= max_cars and props_placed >= max_props:
                break
            a, b = pts[seg_i], pts[seg_i + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            ln = math.hypot(dx, dz) or 1.0
            tx_, tz_ = dx / ln, dz / ln
            nx_, nz_ = -tz_, tx_
            nst = max(2, int(ln / 10.0))
            for k in range(nst):
                t = (k + 0.5) / nst
                mx, mz = a[0] + dx * t, a[2] + dz * t
                if not (bx0 + 2.0 <= mx < bx1 - 2.0 and bz0 + 2.0 <= mz < bz1 - 2.0):
                    continue
                for side in (-1.0, 1.0):
                    # candidate car spot on roadside verge
                    if cars_placed < max_cars:
                        for extra in (0.85, 1.35, 1.85, 2.35, 0.35):
                            dist = w_half + 0.92 + extra
                            px, pz = mx + nx_ * side * dist, mz + nz_ * side * dist
                            if not (bx0 + 1.5 <= px <= bx1 - 1.5 and bz0 + 1.5 <= pz <= bz1 - 1.5):
                                continue
                            # check box clear of asphalt
                            ok = True
                            for u in (-2.2, -1.1, 0.0, 1.1, 2.2):
                                for v in (-0.92, 0.0, 0.92):
                                    qx = px + tx_ * u + nx_ * side * v
                                    qz = pz + tz_ * u + nz_ * side * v
                                    if scene.fsb.has_asphalt_pad(qx, qz, pad=0.22):
                                        ok = False
                                        break
                                if not ok:
                                    break
                            if not ok:
                                continue
                            if any(point_in_poly(px + tx_ * u, pz + tz_ * u, bp)
                                   for u in (-2.0, 0.0, 2.0) for bp in bld_polys):
                                continue
                            if any(math.hypot(px - ax_, pz - az_) < 7.2 for (ax_, az_) in PLACED_PROPS):
                                continue
                            if any(math.hypot(px - ax_, pz - az_) < 6.0 for (ax_, az_) in PLACED_TREES):
                                continue
                            gs = [float(scene.ground_y(px + tx_ * u, pz + tz_ * u)) for u in (-2.0, -1.0, 0.0, 1.0, 2.0)]
                            if max(gs) - min(gs) > 0.17:
                                continue
                            yaw_car = math.degrees(math.atan2(tz_, tx_)) + (180.0 if side < 0 else 0.0)
                            add_parked_car(scene, px, pz, yaw_deg=yaw_car, paint_rgb=paints[(cars_placed + int(px)) % len(paints)])
                            PLACED_PROPS.append((px, pz))
                            cars_placed += 1
                            # Cycle 6: place grounded EV charging pedestal beside every 2nd car (clear of asphalt)
                            if ev_placed < ev_max and (cars_placed % 2 == 0):
                                ex_, ez_ = px - nx_ * side * 1.18 + tx_ * 0.4, pz - nz_ * side * 1.18 + tz_ * 0.4
                                if (not scene.fsb.has_asphalt_pad(ex_, ez_, pad=0.55)
                                        and not any(point_in_poly(ex_, ez_, bp) for bp in bld_polys)
                                        and not any(math.hypot(ex_ - ax_, ez_ - az_) < 2.2 for (ax_, az_) in PLACED_PROPS)):
                                    add_ev_charger(scene, ex_, ez_, yaw_deg=math.degrees(math.atan2(nx_ * side, nz_ * side)))
                                    PLACED_PROPS.append((ex_, ez_))
                                    ev_placed += 1
                            break
                    # candidate street furniture on inner sidewalk edge
                    if props_placed < max_props:
                        for extra in (0.72, 1.15, 1.60, 0.45):
                            dist = w_half + extra
                            px, pz = mx + nx_ * side * dist, mz + nz_ * side * dist
                            if not (bx0 + 1.5 <= px <= bx1 - 1.5 and bz0 + 1.5 <= pz <= bz1 - 1.5):
                                continue
                            if scene.fsb.has_asphalt_pad(px, pz, pad=0.95):
                                continue
                            if any(point_in_poly(px, pz, bp) for bp in bld_polys):
                                continue
                            if any(math.hypot(px - ax_, pz - az_) < 6.0 for (ax_, az_) in PLACED_PROPS):
                                continue
                            if any(math.hypot(px - ax_, pz - az_) < 5.0 for (ax_, az_) in PLACED_TREES):
                                continue
                            # verify full furniture footprint clear of asphalt in all 4 corners
                            yaw_road = math.atan2(tz_, tx_)
                            yaw_act = yaw_road + (math.pi * 0.5 if (props_placed % 4) == 2 else 0.0)
                            ca_p, sa_p = math.cos(yaw_act), math.sin(yaw_act)
                            foot_ok = True
                            for (fu, fv) in ((-1.02, -0.95), (1.02, -0.95), (1.02, 0.95), (-1.02, 0.95)):
                                qx = px + fu * ca_p - fv * sa_p
                                qz = pz + fu * sa_p + fv * ca_p
                                if scene.fsb.has_asphalt_pad(qx, qz, pad=0.30):
                                    foot_ok = False
                                    break
                            if not foot_ok:
                                continue
                            gy = float(scene.ground_y(px, pz))
                            kind = props_placed % 4
                            if kind == 0:
                                add_bike_rack(scene, px, pz, yaw_deg=math.degrees(yaw_road))
                            elif kind == 1:
                                add_bin_lite(scene, px, pz, yaw_deg=math.degrees(yaw_road), gy=gy)
                            elif kind == 2:
                                add_bench_lite(scene, px, pz, yaw_deg=math.degrees(yaw_road) + 90.0, gy=gy, length=1.75)
                            else:
                                gens = [float(scene.ground_y(px + ox, pz + oz)) for ox in (-0.9, 0.0, 0.9) for oz in (-0.9, 0.0, 0.9)]
                                if max(gens) - min(gens) > 0.18:
                                    continue
                                add_planter_lite(scene, px, pz, seed_v=800 + props_placed, gy=max(gens) + 0.005)
                            PLACED_PROPS.append((px, pz))
                            props_placed += 1
                            break
                    if cars_placed >= max_cars and props_placed >= max_props:
                        break
                if cars_placed >= max_cars and props_placed >= max_props:
                    break


def add_stvo_sign_grounded(scene, pos_xz, yaw_deg=0.0, code="Z205", height=2.2):
    UVS = {
        "Z205": (0.00, 0.50, 0.25, 1.00),
        "Z215": (0.25, 0.50, 0.50, 1.00),
        "Z274-30": (0.50, 0.50, 0.75, 1.00),
        "Z283": (0.75, 0.50, 1.00, 1.00),
        "Z350": (0.00, 0.00, 0.25, 0.50),
        "H": (0.25, 0.00, 0.50, 0.50),
        "Z101": (0.50, 0.00, 0.75, 0.50),
        "Z286": (0.75, 0.00, 1.00, 0.50),
    }
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = float(scene.ground_y(wx, wz))
    add_wcyl(scene, wx, wz, gy - 0.40, gy + height + 0.08, 0.034, "GalvSteelDE", segs=8, cap_top=True)
    pw = 0.76 if code in ("Z205", "Z101") else (0.62 if code == "Z350" else 0.66)
    ph = 0.68 if code in ("Z205", "Z101") else (0.62 if code == "Z350" else 0.66)
    rad = math.radians(float(yaw_deg))
    fx, fz = math.cos(rad), math.sin(rad)
    tx, tz = -fz, fx
    cy = gy + height - 0.42
    hw, hh = pw * 0.5, ph * 0.5

    def P(su, sy, sn):
        return (wx + fx * sn + tx * su * hw, cy + sy * hh, wz + fz * sn + tz * su * hw)

    u0, v0, u1, v1 = UVS[code]
    emit_face_w(scene, [P(-1, -1, 0.03), P(1, -1, 0.03), P(1, 1, 0.03), P(-1, 1, 0.03)],
                "StvoSignsAtlasDE", (fx, 0.0, fz), uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    emit_face_w(scene, [P(1, -1, 0.005), P(-1, -1, 0.005), P(-1, 1, 0.005), P(1, 1, 0.005)],
                "SignBackDE", (-fx, 0.0, -fz), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


# ==============================================================================
# Park Schoenfeld paths / grass / hedges / trees / furniture
# ==============================================================================
def build_path_and_lawn(scene, bld_polys):
    # Gravel footpaths through Park Schoenfeld north edge & around Kreuzkirche
    paths = [
        [(4956.0, -6828.0), (4988.0, -6810.0), (5014.0, -6794.0), (5042.0, -6782.0), (5072.0, -6788.0), (5106.0, -6794.0)],
        [(5002.0, -6766.0), (5016.0, -6782.0), (5032.0, -6792.0)],
        [(4970.0, -6716.0), (4998.0, -6708.0), (5026.0, -6700.0), (5064.0, -6690.0)],
        [(4992.0, -6774.0), (5024.0, -6766.0), (5056.0, -6756.0), (5088.0, -6748.0)],
    ]
    # Cycle 7: curved gravel loop footpath around Park Schoenfeld pond (5062,-6744; rx=7.6, rz=4.8)
    # Open east arc (22..338 deg) because the timber jetty & stepping stones occupy the east approach.
    cx_p, cz_p, rx_p, rz_p, fac_p = 5062.0, -6744.0, 7.6, 4.8, 1.48
    a_s, a_e = math.radians(22.0), math.radians(338.0)
    n_loop = 26
    paths.append([(cx_p + rx_p * fac_p * math.cos(a_s + (a_e - a_s) * k / (n_loop - 1)),
                   cz_p + rz_p * fac_p * math.sin(a_s + (a_e - a_s) * k / (n_loop - 1)))
                  for k in range(n_loop)])
    # Cycle 9: smoothed east alley spur from pond loop around Kindergarten to Kreuzkirche south porch
    # (curved corner sweep at loop departure & porch knob, verified clear of colliders/asphalt/trees).
    paths.append([(5072.4, -6741.3), (5073.1, -6739.6), (5073.9, -6737.6), (5074.5, -6735.0),
                  (5074.9, -6732.5), (5075.0, -6727.0), (5075.0, -6722.5), (5074.0, -6719.2),
                  (5072.2, -6716.8), (5066.0, -6716.5), (5048.0, -6716.5), (5044.2, -6716.4),
                  (5041.8, -6716.6), (5040.2, -6717.6), (5039.3, -6719.2), (5038.8, -6720.6)])
    for pts in paths:
        is_spur = (len(pts) <= 18 and abs(pts[0][0] - 5072.4) < 0.2 and pts[-1][0] < 5040.0)
        dense = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(math.ceil(L / 3.0)))
            for k in range(1, n + 1):
                t = k / float(n)
                dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        nrm = []
        for i in range(len(dense)):
            i0, i1 = max(0, i - 1), min(len(dense) - 1, i + 1)
            dx, dz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
            ln = math.hypot(dx, dz) or 1.0
            nrm.append((-dz / ln, dx / ln))
        hw = 0.42 if is_spur else 0.85
        for i in range(len(dense) - 1):
            a, b = dense[i], dense[i + 1]
            na, nb = nrm[i], nrm[i + 1]
            la = (a[0] + na[0] * hw, a[1] + na[1] * hw)
            ra = (a[0] - na[0] * hw, a[1] - na[1] * hw)
            lb = (b[0] + nb[0] * hw, b[1] + nb[1] * hw)
            rb = (b[0] - nb[0] * hw, b[1] - nb[1] * hw)
            corners = [la, ra, rb, lb]
            if any(scene.fsb.has_asphalt_pad(p[0], p[1], pad=0.22) for p in corners):
                continue
            if any(point_in_poly(p[0], p[1], bp) for p in corners for bp in bld_polys):
                continue
            yla = float(scene.ground_y(la[0], la[1])) + 0.045
            yra = float(scene.ground_y(ra[0], ra[1])) + 0.045
            ylb = float(scene.ground_y(lb[0], lb[1])) + 0.045
            yrb = float(scene.ground_y(rb[0], rb[1])) + 0.045
            uvs = [(la[0] / 2.2, la[1] / 2.2), (ra[0] / 2.2, ra[1] / 2.2),
                   (rb[0] / 2.2, rb[1] / 2.2), (lb[0] / 2.2, lb[1] / 2.2)]
            emit_face_w(scene, [(la[0], yla, la[1]), (ra[0], yra, ra[1]),
                                (rb[0], yrb, rb[1]), (lb[0], ylb, lb[1])],
                        "ShopSign_GravelDE", (0.0, 1.0, 0.0), uvs=uvs)
            # buried side skirts
            for (c0, c1, n0) in ((la, lb, na), (ra, rb, (-na[0], -na[1]))):
                y0_ = float(scene.ground_y(c0[0], c0[1])) + 0.045
                y1_ = float(scene.ground_y(c1[0], c1[1])) + 0.045
                emit_face_w(scene, [(c0[0], y0_ - 0.28, c0[1]), (c1[0], y1_ - 0.28, c1[1]),
                                    (c1[0], y1_, c1[1]), (c0[0], y0_, c0[1])],
                            "ShopSign_GravelDE", (n0[0], 0.0, n0[1]),
                            uvs=[(0, 0), (1, 0), (1, 0.2), (0, 0.2)])
    # Cycle 9: removed hard-edged rectangular ShopSign_GrassDE overlay patches (which produced visible
    # rectangular lawn seams & dark perimeter skirts across Park Schoenfeld); the base FSB terrain
    # already carries continuous grass texture across the entire park, eliminating all seams.


def add_hedge_safe(scene, pts, bld_polys, hi=0):
    # split into contiguous sub-runs strictly clear of asphalt by >= 1.35 m (hedge leaf cards extend ~1.2 m)
    runs = []
    cur = []
    for p in pts:
        ok = (not scene.fsb.has_asphalt_pad(p[0], p[1], pad=1.35) and not scene.is_asphalt(p[0], p[1])
              and not any(point_in_poly(p[0], p[1], bp) for bp in bld_polys))
        if ok:
            cur.append(p)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    for ri, rp in enumerate(runs):
        seg_len = sum(math.hypot(rp[i + 1][0] - rp[i][0], rp[i + 1][1] - rp[i][1]) for i in range(len(rp) - 1))
        if seg_len >= 2.8:
            # extra clearance along segment midpoints (pad 1.15) to guarantee zero leaf overhang onto asphalt
            safe_seg = True
            for i in range(len(rp) - 1):
                a, b = rp[i], rp[i + 1]
                for t in (0.25, 0.5, 0.75):
                    mx_, mz_ = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    if scene.fsb.has_asphalt_pad(mx_, mz_, pad=1.25):
                        safe_seg = False
                        break
                if not safe_seg:
                    break
            if safe_seg:
                add_prop_safe(add_hedge_lite, scene, rp, height=1.05, width=0.80, seed=420 + hi * 5 + ri)


def add_furniture_safe(scene, bld_polys, benches=None, planters=None, bollards=None, stvo=None, postbox=None, hedges=None, lamps=None, lamp_spacing=28.0):
    for bx, bz, yaw in (benches or []):
        if scene.fsb.has_asphalt_pad(bx, bz, pad=0.8) or any(point_in_poly(bx, bz, bp) for bp in bld_polys):
            continue
        gy = float(scene.ground_y(bx, bz))
        add_prop_safe(add_bench_lite, scene, bx, bz, yaw_deg=yaw, gy=gy, length=1.75)
        PLACED_PROPS.append((bx, bz))
    for px, pz, seed_v in (planters or []):
        if scene.fsb.has_asphalt_pad(px, pz, pad=1.0) or any(point_in_poly(px, pz, bp) for bp in bld_polys):
            continue
        gs = [float(scene.ground_y(px + ox, pz + oz)) for ox in (-1.1, 0.0, 1.1) for oz in (-1.1, 0.0, 1.1)]
        if max(gs) - min(gs) > 0.035:
            continue
        gy = max(gs) + 0.005
        add_prop_safe(add_planter_lite, scene, px, pz, seed_v=seed_v, gy=gy)
        PLACED_PROPS.append((px, pz))
    for bx, bz in (bollards or []):
        if scene.fsb.has_asphalt_pad(bx, bz, pad=0.45) or any(point_in_poly(bx, bz, bp) for bp in bld_polys):
            continue
        gy = float(scene.ground_y(bx, bz))
        add_prop_safe(add_bollard_lite, scene, bx, bz, yaw_deg=0.0, gy=gy)
    for sx, sz, yaw, code in (stvo or []):
        if scene.fsb.has_asphalt_pad(sx, sz, pad=0.4) or any(point_in_poly(sx, sz, bp) for bp in bld_polys):
            continue
        add_prop_safe(add_stvo_sign_grounded, scene, (sx, sz), yaw_deg=yaw, code=code, height=2.2)
    if postbox is not None:
        px, pz = postbox[0], postbox[1]
        if not scene.fsb.has_asphalt_pad(px, pz, pad=0.6) and not any(point_in_poly(px, pz, bp) for bp in bld_polys):
            gy = float(scene.ground_y(px, pz))
            add_prop_safe(furniture_de.add_deutsche_post_box, scene, pos_xz=(px, pz),
                          yaw=postbox[2] if len(postbox) > 2 else 0.0, base_y=gy)
    for hi, hp in enumerate(hedges or []):
        ok_hp = [p for p in hp if not scene.fsb.has_asphalt_pad(p[0], p[1], pad=1.35) and not scene.is_asphalt(p[0], p[1])]
        add_hedge_safe(scene, ok_hp, bld_polys, hi)
    for pts in (lamps or []):
        ok_pts = [p for p in pts if not scene.fsb.has_asphalt_pad(p[0], p[1], pad=0.65)
                  and not scene.is_asphalt(p[0], p[1])]
        if len(ok_pts) >= 2:
            add_prop_safe(scene.add_lamp_row, ok_pts, spacing=lamp_spacing, style="de_galv_led", min_dedup_m=14.0, height=8.0)


def prune_unsafe_collisions(scene):
    kept = []
    removed = 0
    shrunk = 0
    for box in scene.collision_boxes:
        cx, cz = float(box["cx"]), float(box["cz"])
        L0, W0 = float(box["length"]), float(box["width"])
        yaw = float(box.get("yawDeg", 0.0))
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)

        def hits(L_, W_):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * L_ * ca - sv * W_ * sa
                    wz = cz + su * L_ * sa + sv * W_ * ca
                    if scene.fsb.has_asphalt_pad(wx, wz, pad=0.22):
                        return True
            return False

        if not hits(L0, W0):
            kept.append(box)
        else:
            placed = False
            for fac in (0.90, 0.80, 0.70, 0.58, 0.45):
                L1, W1 = L0 * fac, W0 * fac
                if L1 < 2.0 or W1 < 2.0:
                    break
                if not hits(L1, W1):
                    box2 = dict(box)
                    box2["length"] = round(L1, 2)
                    box2["width"] = round(W1, 2)
                    kept.append(box2)
                    shrunk += 1
                    placed = True
                    break
            if not placed:
                removed += 1
    scene.collision_boxes = kept
    if removed or shrunk:
        print(f"  [collision] {scene.name}: shrunk={shrunk} removed={removed}")


# ==============================================================================
# Buildings orchestrator per block
# ==============================================================================
def _poly_sig(b):
    pw = b.get("polygon_world") or b.get("hull_world") or []
    if len(pw) < 3:
        return None
    return tuple((round(float(p[0]), 1), round(float(p[1]), 1)) for p in pw)


def select_block_buildings(gt, rect):
    bx0, bx1, bz0, bz1 = rect
    blds = []
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        h = float(b.get("height_m") or 0.0)
        if area < 25.0 or area > 12000.0 or h < 3.2:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if bx0 <= cx < bx1 and bz0 <= cz < bz1:
            blds.append(b)
    blds.sort(key=lambda b: -(float(b.get("area_m2") or 0.0) + float(b.get("height_m") or 0.0) * 10.0))
    uniq = []
    for b in blds:
        if any(abs(float(b["cx"]) - float(u["cx"])) < 5.5 and abs(float(b["cz"]) - float(u["cz"])) < 5.5 for u in uniq):
            continue
        uniq.append(b)
    # Deduplicate OSM relation members sharing the exact same polygon: keep the largest area_m2 representative
    by_sig = {}
    for b in uniq:
        sig = _poly_sig(b)
        if sig is None:
            continue
        if sig not in by_sig:
            by_sig[sig] = b
        else:
            prev = by_sig[sig]
            if float(b.get("area_m2") or 0.0) > float(prev.get("area_m2") or 0.0):
                POLY_SKIP_IDS.add(prev["id"])
                by_sig[sig] = b
            else:
                POLY_SKIP_IDS.add(b["id"])
    return uniq


def build_block(gt, cell_key):
    cinfo = CELLS[cell_key]
    glb_name = cinfo["glb"]
    rect = cinfo["rect"]
    scene = MapScene(name=glb_name, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=340.0)
    register_materials(scene)
    global PLACED_TREES, PLACED_PROPS, BLD_POLYS_ALL
    PLACED_TREES = []
    PLACED_PROPS = []
    bld_polys = []
    built = 0
    skipped = []
    total = 0

    # heroes first (exclude their buildings from generic)
    hero_ids = set()
    if cell_key == "b1":
        for b in gt["buildings"]:
            if (b.get("name") or "") == "Kreuzkirche":
                hero_ids.add(b["id"])
        build_kreuzkirche(scene)
    if cell_key == "b2":
        for b in gt["buildings"]:
            if b.get("id") == "relation/11478391":
                hero_ids.add(b["id"])
        build_university_wings(scene)
    if cell_key in ("b5", "b6"):
        hotel_built = build_hotel_ensemble(scene, cell_key)
        for hid in HOTEL_SKIP_IDS:
            hero_ids.add(hid)

    blds = select_block_buildings(gt, rect)
    for idx, b in enumerate(blds):
        total += 1
        if b["id"] in hero_ids or b["id"] in POLY_SKIP_IDS:
            continue
        # 2-volume alley-split recovery for the 5 previously skipped buildings
        if b["id"] in SPLIT_VOLS:
            h_sv = max(3.5, float(b.get("height_m") or 10.0))
            for vi, (sx0, sx1, sz0, sz1) in enumerate(SPLIT_VOLS[b["id"]]):
                if not clear_rect_check(scene, sx0, sx1, sz0, sz1, pad=0.34):
                    continue
                fp_v = ensure_ccw([(sx0, sz0), (sx1, sz0), (sx1, sz1), (sx0, sz1)])
                floors_v = max(1, min(6, int(round((h_sv - 0.65 - 0.55) / 3.1))))
                fh_v = max(2.6, min(4.2, (h_sv - 0.65 - 0.55) / floors_v))
                st_v = {
                    "wall_mat": ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterSageDE"][(idx + vi) % 4],
                    "roof": "flat", "roof_mat": "roof_slate_de", "tile": 0 if (idx + vi) % 2 == 0 else 1,
                    "shop": False, "sign": None, "modern": False, "garage": False, "custom": None,
                    "bay": False, "dormers": 0, "balcony": False, "h_total": h_sv,
                }
                try:
                    bh_v = scene.add_building(fp_v, floors=floors_v, floor_h=round(fh_v, 3), roof="flat",
                                              roof_mat="roof_slate_de", wall_mat=st_v["wall_mat"], plinth_h=0.65,
                                              mask=False, collider=True, name=f"{cell_key}_{idx:03d}_v{vi}")
                    bh_v.flush_faces()
                except Exception as exc:
                    print("  [warn] split add_building", b["id"], exc)
                    continue
                add_building_windows(scene, bh_v, fp_v, st_v, idx + vi, cell_key, h_sv)
                decorate_building(scene, bh_v, fp_v, st_v, idx + vi, cell_key, None, "orect")
                bld_polys.append(fp_v)
                BLD_POLYS_ALL.append(fp_v)
                built += 1
            continue
        fp, meta, mode = fit_footprint(scene, b)
        if fp is None:
            skipped.append((b["id"], b.get("name"), round(float(b.get("area_m2") or 0))))
            continue
        st = style_for_building(scene, b, fp, meta, mode, idx, cell_key)
        n_edges = len(fp)
        h_total = st["h_total"]
        desired_roof = st["roof"]
        roof_mat = st["roof_mat"]
        wall_mat = st["wall_mat"]
        custom_roof_h = 0.0
        if n_edges == 4:
            if desired_roof in ("gable", "hip"):
                # compute mapkit roof_h formula from rect side lengths
                L_sides = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
                short = min(L_sides[0], L_sides[1])
                if desired_roof == "gable":
                    roof_h = min(3.6, max(1.6, short * 0.30))
                else:
                    roof_h = min(3.4, max(1.5, short * 0.28))
                floors = max(1, min(8, int(round((h_total - 0.65 - roof_h) / 3.05))))
                floor_h = (h_total - 0.65 - roof_h) / floors
                floor_h = max(2.55, min(4.4, floor_h))
                mk_roof = desired_roof
            else:
                roof_h = 0.55
                if st.get("garage"):
                    floors = 1
                    floor_h = max(2.5, min(4.5, h_total - 0.65 - 0.55))
                else:
                    floors = max(1, min(12, int(round((h_total - 0.65 - 0.55) / 3.25))))
                    floor_h = max(2.55, min(4.5, (h_total - 0.65 - 0.55) / floors))
                mk_roof = "flat"
        else:
            want_pitch = desired_roof in ("gable", "hip")
            if want_pitch and meta is not None:
                short = min(float(meta.get("length", 12.0)), float(meta.get("width", 10.0)))
                roof_h = min(3.6, max(1.6, short * (0.30 if desired_roof == "gable" else 0.28)))
                custom_roof_h = roof_h
                floors = max(1, min(8, int(round((h_total - 0.65 - 0.45 - roof_h) / 3.05))))
                floor_h = max(2.55, min(4.4, (h_total - 0.65 - 0.45 - roof_h) / floors))
                st["_custom_roof_h"] = roof_h
            else:
                floors = max(1, min(11, int(round((h_total - 0.65 - 0.45) / 3.2))))
                floor_h = max(2.55, min(4.5, (h_total - 0.65 - 0.45) / floors))
                if st.get("garage"):
                    floors = 1
                    floor_h = max(2.5, min(4.5, h_total - 0.65 - 0.45))
            mk_roof = "flat"
        try:
            bh = scene.add_building(fp, floors=floors, floor_h=round(floor_h, 3), roof=mk_roof,
                                    roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
                                    mask=False, collider=True, name=f"{cell_key}_{idx:03d}")
            bh.flush_faces()
        except Exception as exc:
            print("  [warn] add_building", b["id"], exc)
            skipped.append((b["id"], b.get("name"), "exc"))
            continue
        # custom pitched roof for non-4 polygons (shrink to guarantee overhang clear of live GM_ASPHALT)
        if n_edges != 4 and custom_roof_h > 0.0 and meta is not None:
            area_fp = abs(signed_area(fp))
            area_meta = float(meta.get("area", area_fp) or area_fp)
            sf0 = max(0.82, min(1.0, math.sqrt(area_fp / max(1.0, area_meta)) * 1.02))
            for extra_sf in (1.0, 0.93, 0.86, 0.78, 0.70, 0.62):
                sf = sf0 * extra_sf
                rL = float(meta["length"]) * sf
                rW = float(meta["width"]) * sf
                rcorners = rect_corners(float(meta["cx"]), float(meta["cz"]), rL + 0.9, rW + 0.9,
                                        math.degrees(float(meta.get("yaw_rad", 0.0))))
                bad_r = False
                for i in range(4):
                    a_, b_ = rcorners[i], rcorners[(i + 1) % 4]
                    for pt_ in (a_, (0.5 * (a_[0] + b_[0]), 0.5 * (a_[1] + b_[1]))):
                        if scene.fsb.has_asphalt_pad(pt_[0], pt_[1], pad=0.16):
                            bad_r = True
                            break
                    if bad_r:
                        break
                if bad_r:
                    continue
                add_pitched_roof_rect(scene, float(meta["cx"]), float(meta["cz"]), rL, rW,
                                      math.degrees(float(meta.get("yaw_rad", 0.0))),
                                      bh.eave_y + 0.45, custom_roof_h, roof_mat,
                                      gable_wall_mat=wall_mat, hip=(desired_roof == "hip"), ov=0.20)
                break
        add_building_windows(scene, bh, fp, st, idx, cell_key, h_total)
        decorate_building(scene, bh, fp, st, idx, cell_key, meta, mode)
        bld_polys.append(fp)
        BLD_POLYS_ALL.append(fp)
        built += 1

    # Cycle 4 deep-recessed apertures are built inline in add_building_windows() on corridor faces.
    n_recessed = 0

    # streets / park / corridor
    if cell_key in ("b2", "b3", "b6", "b7"):
        build_allee_corridor(scene, gt, cell_key, bld_polys)
    if cell_key == "b5":
        # Cycle 6: B5 Sporthalle/Koenigstor frontage street life (parked cars, EV chargers, bike racks, bins)
        add_midstreet_cars_and_props(scene, "b5", bld_polys)
        # curated EV charging hub + bike-rack cluster on clear Sporthalle/Schule frontage spots
        for (ex_, ez_, eyaw) in ((5452.0, -6804.0, 200.0), (5404.0, -6752.0, 250.0)):
            if not scene.fsb.has_asphalt_pad(ex_, ez_, pad=0.60) and not any(point_in_poly(ex_, ez_, bp) for bp in bld_polys):
                add_ev_charger(scene, ex_, ez_, yaw_deg=eyaw)
                PLACED_PROPS.append((ex_, ez_))
        for (rx_, rz_, ryaw) in ((5358.0, -6782.0, 70.0), (5388.0, -6758.0, 130.0)):
            if not scene.fsb.has_asphalt_pad(rx_, rz_, pad=0.75) and not any(point_in_poly(rx_, rz_, bp) for bp in bld_polys):
                add_bike_rack(scene, rx_, rz_, yaw_deg=ryaw)
    # Cycle 7/8: Koenigstor / Allee commercial delivery loading bays + curbside box delivery vans
    # Cycle 9: refined van silhouettes; B5 van moved to verified tree-free clear spot (5412.3,-6768.0,-32.2)
    bay_specs = {
        "b4": ([(5234.5, -6673.4, -20.5)], [(5221.9, -6687.9, -120.6, (0.86, 0.85, 0.81), (0.10, 0.21, 0.40))]),
        "b5": ([(5366.2, -6734.3, -32.3)], [(5412.3, -6768.0, -32.2, (0.78, 0.80, 0.82), (0.48, 0.10, 0.09))]),
        "b6": ([(5374.0, -6611.5, 4.3)], [(5375.2, -6605.8, 4.3, (0.88, 0.78, 0.24), (0.12, 0.14, 0.18))]),
    }
    if cell_key in bay_specs:
        bays_cfg, vans_cfg = bay_specs[cell_key]
        for (bx_, bz_, byaw) in bays_cfg:
            add_loading_bay_markings(scene, bx_, bz_, yaw_deg=byaw, L=5.4, W=2.2)
        for (vx_, vz_, vyaw, box_rgb, cab_rgb) in vans_cfg:
            a_ = math.radians(vyaw)
            ca_, sa_ = math.cos(a_), math.sin(a_)
            ok_v = True
            for uu in (-2.62, -1.3, 0.0, 1.3, 2.62):
                for vv in (-1.10, 0.0, 1.10):
                    qx = vx_ + uu * ca_ - vv * sa_
                    qz = vz_ + uu * sa_ + vv * ca_
                    if scene.fsb.has_asphalt_pad(qx, qz, pad=0.18) or any(point_in_poly(qx, qz, bp) for bp in bld_polys):
                        ok_v = False
                        break
                if not ok_v:
                    break
            if ok_v and any(math.hypot(vx_ - ax_, vz_ - az_) < 5.5 for (ax_, az_) in PLACED_PROPS):
                ok_v = False
            if ok_v and any(math.hypot(vx_ - ax_, vz_ - az_) < 3.6 for (ax_, az_) in PLACED_TREES):
                ok_v = False
            if ok_v:
                gsv = [float(scene.ground_y(vx_ + uu * ca_ - vv * sa_, vz_ + uu * sa_ + vv * ca_))
                       for uu in (-1.9, 0.0, 1.9) for vv in (-0.85, 0.0, 0.85)]
                if max(gsv) - min(gsv) <= 0.18:
                    add_delivery_van(scene, vx_, vz_, yaw_deg=vyaw, box_rgb=box_rgb, cab_rgb=cab_rgb)
                    PLACED_PROPS.append((vx_, vz_))
    # Cycle 8: B4 commercial EV charging post + bike racks along Koenigstor frontage (vetted clear spots)
    if cell_key == "b4":
        for (ex_, ez_, eyaw) in ((5237.5, -6668.2, 152.0),):
            if not scene.fsb.has_asphalt_pad(ex_, ez_, pad=0.60) and not any(point_in_poly(ex_, ez_, bp) for bp in bld_polys):
                add_ev_charger(scene, ex_, ez_, yaw_deg=eyaw)
                PLACED_PROPS.append((ex_, ez_))
        for (rx_, rz_, ryaw) in ((5241.0, -6669.6, 160.0), (5242.3, -6668.9, 160.0)):
            if not scene.fsb.has_asphalt_pad(rx_, rz_, pad=0.72) and not any(point_in_poly(rx_, rz_, bp) for bp in bld_polys):
                add_bike_rack(scene, rx_, rz_, yaw_deg=ryaw)
    # Cycle 8/9: cast-iron street-tree grates around Luisenstrasse & Allee curbside tree pits (B1/B4/B5/B6)
    if cell_key in ("b1", "b4", "b5", "b6"):
        grate_trees = {
            "b1": ((4956.0, -6788.0), (4984.0, -6776.0), (5070.0, -6760.0), (5014.0, -6674.0)),
            "b4": ((5237.76, -6798.75), (5219.89, -6707.26), (5175.36, -6704.60), (5141.88, -6734.93),
                   (5292.78, -6817.30), (5292.07, -6779.56)),
            "b5": ((5434.73, -6665.12), (5356.50, -6694.34), (5332.99, -6797.16), (5343.70, -6757.65),
                   (5385.45, -6818.00)),
            "b6": ((5331.1, -6607.44), (5355.14, -6605.62), (5363.03, -6605.09), (5371.1, -6604.45),
                   (5378.96, -6603.85), (5387.08, -6603.27), (5395.03, -6602.67), (5403.03, -6602.07),
                   (5411.09, -6601.46)),
        }[cell_key]
        seen_g = set()
        for (gx_, gz_) in grate_trees:
            key_g = (round(gx_, 1), round(gz_, 1))
            if key_g in seen_g:
                continue
            seen_g.add(key_g)
            if scene.fsb.has_asphalt_pad(gx_, gz_, pad=1.06):
                continue
            gs_g = [float(scene.ground_y(gx_ + ox, gz_ + oz)) for ox in (-0.8, 0.0, 0.8) for oz in (-0.8, 0.0, 0.8)]
            if max(gs_g) - min(gs_g) > 0.22:
                continue
            if any(point_in_poly(gx_, gz_, bp) for bp in bld_polys):
                continue
            add_prop_safe(add_tree_grate, scene, gx_, gz_, outer=0.78, inner=0.34)
    # Cycle 9: curbside hexagonal concrete planters with shrub clumps along Luisenstr / Koenigstor kerbs (B4/B5/B6)
    if cell_key in ("b4", "b5", "b6"):
        curb_planters = {
            "b4": ((5217.07, -6696.2), (5228.94, -6688.38), (5223.79, -6789.08), (5246.28, -6795.67)),
            "b5": ((5447.24, -6660.43), (5436.54, -6732.95), (5428.97, -6740.10), (5435.35, -6741.04)),
            "b6": ((5333.91, -6622.56), (5355.90, -6620.22), (5449.92, -6642.13), (5443.55, -6641.20),
                   (5344.0, -6634.0), (5352.0, -6633.4)),
        }[cell_key]
        for pi_, (px_, pz_) in enumerate(curb_planters):
            if scene.fsb.has_asphalt_pad(px_, pz_, pad=0.95) or any(point_in_poly(px_, pz_, bp) for bp in bld_polys):
                continue
            fp_ok = True
            for kk_ in range(8):
                ang_ = kk_ * math.pi / 4.0
                if scene.fsb.has_asphalt_pad(px_ + 0.80 * math.cos(ang_), pz_ + 0.80 * math.sin(ang_), pad=0.06):
                    fp_ok = False
                    break
            if not fp_ok:
                continue
            gs_p = [float(scene.ground_y(px_ + ox, pz_ + oz)) for ox in (-1.0, 0.0, 1.0) for oz in (-1.0, 0.0, 1.0)]
            if max(gs_p) - min(gs_p) > 0.09:
                continue
            if any(math.hypot(px_ - ax_, pz_ - az_) < 1.8 for (ax_, az_) in PLACED_PROPS):
                continue
            add_prop_safe(add_planter_lite, scene, px_, pz_, seed_v=810 + pi_, gy=max(gs_p) + 0.005)
            PLACED_PROPS.append((px_, pz_))
    if cell_key == "b1":
        build_path_and_lawn(scene, bld_polys)
        # Cycle 5/6: sculpted Teichwiesen pond basin in Park Schoenfeld clear lawn at (5062,-6744)
        add_park_pond(scene, 5062.0, -6744.0, rx=7.6, rz=4.8)
        # park & church plaza trees (verified clear spots)
        park_trees = [
            (4960.0, -6824.0, "linden", 1.02), (4968.0, -6816.0, "oak", 0.98), (4958.0, -6800.0, "linden", 0.96),
            (4956.0, -6788.0, "linden", 0.95), (4954.6, -6785.0, "oak", 1.0), (4960.0, -6764.0, "linden", 0.96),
            (4958.0, -6750.0, "linden", 0.94), (4962.0, -6722.0, "oak", 0.97), (4974.0, -6826.0, "linden", 0.95),
            (4981.8, -6791.2, "oak", 0.96), (4984.0, -6776.0, "linden", 0.95), (4966.0, -6770.0, "linden", 0.95),
            (4974.0, -6752.0, "oak", 0.96), (4988.0, -6740.0, "linden", 0.95), (4962.0, -6718.0, "linden", 0.94),
            (5045.0, -6718.0, "linden", 0.96), (5064.0, -6714.0, "linden", 0.95), (5070.0, -6760.0, "linden", 0.94),
            (5066.0, -6812.0, "oak", 0.94), (4992.0, -6802.0, "linden", 0.95), (5008.0, -6796.0, "oak", 0.96),
            (5028.0, -6704.0, "linden", 0.94), (5050.0, -6702.0, "linden", 0.95), (5096.0, -6780.0, "linden", 0.94),
            (5108.0, -6770.0, "oak", 0.95), (5106.0, -6726.0, "linden", 0.94), (5038.0, -6668.0, "linden", 0.94),
            (5060.0, -6668.0, "linden", 0.95), (5090.0, -6666.0, "oak", 0.95),
            # Cycle 4: dense Teichwiesen park edge & playground grove additions
            (4964.0, -6834.0, "oak", 0.98), (4980.0, -6831.0, "linden", 0.96), (4994.0, -6825.0, "linden", 0.95),
            (4960.0, -6806.0, "linden", 0.95), (4968.0, -6798.0, "oak", 0.96), (4974.0, -6772.0, "linden", 0.95),
            (4982.0, -6762.0, "linden", 0.94), (4978.0, -6746.0, "oak", 0.96), (5004.0, -6744.0, "linden", 0.95),
            (5016.0, -6818.0, "linden", 0.96), (5006.0, -6824.0, "oak", 0.95), (5022.0, -6804.0, "linden", 0.95),
            # Cycle 5: pond-edge shade grove additions
            (4959.0, -6758.0, "linden", 0.95), (4972.0, -6748.5, "linden", 0.94), (4988.0, -6744.0, "oak", 0.95),
            (5006.0, -6758.0, "linden", 0.94), (5022.0, -6762.0, "linden", 0.94), (5048.0, -6772.0, "oak", 0.94),
        ]
        for (tx, tz, sp, sc_) in park_trees:
            add_tree_safe(scene, tx, tz, species=sp, scale=sc_, bld_polys=bld_polys, min_sep=6.8, pad=1.22)
        # row of trees along building streets / Luisenstrasse & Schulamt
        extra_trees = [
            (5006.0, -6697.0, "linden", 0.92), (5032.0, -6694.0, "linden", 0.90), (5078.0, -6690.0, "linden", 0.90),
            (5100.0, -6700.0, "linden", 0.90), (5110.0, -6720.0, "linden", 0.90), (5104.0, -6750.0, "linden", 0.90),
            (5092.0, -6790.0, "linden", 0.90), (5112.0, -6806.0, "linden", 0.90), (5014.0, -6674.0, "linden", 0.88),
        ]
        for (tx, tz, sp, sc_) in extra_trees:
            add_tree_safe(scene, tx, tz, species=sp, scale=sc_, bld_polys=bld_polys, min_sep=7.2, pad=1.1)
        # playground cluster in Park Schoenfeld (verified clear 12x9 patch [4976..4988, -6815..-6806])
        add_playground(scene, 4982.1, -6810.8)
        # park entrance signboards (verified clear)
        if not scene.fsb.has_asphalt_pad(4985.0, -6788.0, pad=0.7):
            add_park_sign(scene, 4985.0, -6788.0, yaw_deg=25.0, label="PARK SCHOENFELD")
        if not scene.fsb.has_asphalt_pad(5052.0, -6704.5, pad=0.7):
            add_park_sign(scene, 5052.0, -6704.5, yaw_deg=165.0, label="PARK SCHOENFELD")
        if not scene.fsb.has_asphalt_pad(4985.5, -6778.0, pad=0.7):
            add_park_sign(scene, 4985.5, -6778.0, yaw_deg=265.0, label="PARK SCHOENFELD")
        benches = [
            (4970.0, -6808.0, 40.0), (5022.0, -6774.0, 120.0), (5002.0, -6738.0, 90.0),
            (5054.0, -6786.0, 30.0), (5095.0, -6806.0, 0.0), (5068.0, -6714.0, 180.0),
            # Cycle 4: benches along playground & paths
            (4988.0, -6806.0, 310.0), (4976.0, -6806.5, 60.0), (4988.5, -6820.0, 140.0),
            (5004.0, -6788.0, 30.0),
            # Cycle 5: pond-edge viewing benches (relocated around new clear-lawn pond at 5062,-6744)
            (5049.0, -6744.0, 85.0), (5075.5, -6740.0, 250.0), (5060.0, -6733.5, 180.0),
            # Cycle 7: 2 additional loop-side viewing benches facing pond across gravel circuit
            (5068.6, -6735.0, 143.7), (5048.5, -6748.9, -70.0),
        ]
        planters = [(5030.0, -6712.0, 51), (4992.0, -6710.0, 52), (5088.0, -6712.0, 53), (4968.0, -6832.5, 54),
                    (4990.0, -6802.0, 55), (5008.0, -6770.0, 56), (4986.0, -6789.5, 57), (5000.0, -6764.0, 58),
                    (5051.0, -6751.0, 59), (5072.0, -6737.0, 60)]
        bollards = [(5025.0, -6668.0), (5032.0, -6666.0), (5098.0, -6658.0), (5106.0, -6657.0),
                    (4980.0, -6802.0), (4984.0, -6802.0), (4992.0, -6803.0)]
        stvo = [(5014.0, -6666.0, 0.0, "Z274-30"), (5096.0, -6660.0, 180.0, "Z205"), (4972.0, -6802.5, 25.0, "Z350")]
        hedges = [
            # Cycle 4/5: dense Teichwiesen perimeter hedge line (all vetted clear at pad>=1.40)
            [(4957.0, -6835.0), (4975.0, -6833.0), (4994.0, -6826.5), (4999.0, -6818.5)],
            [(4957.0, -6818.0), (4966.0, -6817.5)],
            [(4957.0, -6814.0), (4957.0, -6804.5)],
            [(4957.0, -6798.0), (4957.0, -6791.5)],
            [(4958.0, -6772.0), (4958.0, -6764.0)],
            [(4962.0, -6756.0), (4982.0, -6751.0)],
            [(4994.0, -6824.0), (5002.0, -6808.0)],
            [(4972.0, -6765.0), (4990.0, -6761.0)],
            [(5056.0, -6766.0), (5078.0, -6760.0)],
        ]
        lamps = [
            [(4962.0, -6820.0), (5000.0, -6804.0), (5040.0, -6790.0)],
            [(5000.0, -6780.0), (5030.0, -6790.0)],
            [(4990.0, -6730.0), (5030.0, -6714.0), (5070.0, -6756.0)],
            [(4972.0, -6802.0), (4988.0, -6800.0)],
        ]
        add_furniture_safe(scene, bld_polys, benches=benches, planters=planters, bollards=bollards,
                           stvo=stvo, hedges=hedges, lamps=lamps, lamp_spacing=40.0)
        # Cycle 7: shoreline shrub clumps encircling the pond (outer ring beyond loop path + inner turf verge)
        outer_shrubs = [(5078.5, -6741.2), (5074.1, -6736.4), (5066.4, -6733.6),
                        (5057.6, -6733.6), (5049.9, -6736.4), (5078.8, -6745.9)]
        for si, (sx_, sz_) in enumerate(outer_shrubs):
            if not scene.fsb.has_asphalt_pad(sx_, sz_, pad=0.95) and not any(point_in_poly(sx_, sz_, bp) for bp in bld_polys):
                add_prop_safe(add_shrub_lite, scene, sx_, sz_, scale=0.86, seed_v=520 + si)
        # Cycle 9: inner pond-verge shrub relocated off west boardwalk to NW verge (ang ~120 deg)
        inner_shrubs = [(5057.2, -6738.8), (5070.6, -6746.4)]
        for si, (sx_, sz_) in enumerate(inner_shrubs):
            add_prop_safe(add_shrub_lite, scene, sx_, sz_, scale=0.66, seed_v=560 + si)
        # Cycle 6: campus EV charging posts + bike-rack cluster near Murhardstrasse tram stop (vetted clear spots)
        for (ex_, ez_, eyaw) in ((5056.0, -6628.0, 165.0), (5096.0, -6614.0, 195.0), (5040.0, -6615.0, 210.0)):
            if not scene.fsb.has_asphalt_pad(ex_, ez_, pad=0.60) and not any(point_in_poly(ex_, ez_, bp) for bp in bld_polys):
                add_ev_charger(scene, ex_, ez_, yaw_deg=eyaw)
                PLACED_PROPS.append((ex_, ez_))
        for (rx_, rz_, ryaw) in ((5066.0, -6626.0, 150.0), (5078.0, -6624.0, 150.0), (5086.0, -6618.0, 150.0), (5058.0, -6588.0, 30.0)):
            if not scene.fsb.has_asphalt_pad(rx_, rz_, pad=0.75) and not any(point_in_poly(rx_, rz_, bp) for bp in bld_polys):
                add_bike_rack(scene, rx_, rz_, yaw_deg=ryaw)
        # Cycle 4: scattered playground-side bicycle rack + wooden park play bench
        for (rx, rz) in ((4992.5, -6801.2), (4994.0, -6801.5)):
            if not scene.fsb.has_asphalt_pad(rx, rz, pad=0.6):
                add_bike_rack(scene, rx, rz, yaw_deg=35.0)
        add_park_sign(scene, 4986.5, -6801.0, yaw_deg=125.0, label="PARK SCHOENFELD")
        # Cycle 9: 3 additional park trail/pond orientation signboards at vetted flat clear spots
        for (psx, psz, psyaw) in ((5044.0, -6731.5, 55.0), (5078.0, -6722.5, 323.0), (5079.5, -6758.0, 231.0)):
            if not scene.fsb.has_asphalt_pad(psx, psz, pad=0.7) and not any(point_in_poly(psx, psz, bp) for bp in bld_polys):
                add_park_sign(scene, psx, psz, yaw_deg=psyaw, label="PARK SCHOENFELD")
    elif cell_key == "b2":
        # extra campus plaza / trees / furniture
        trees = [
            (4964.0, -6606.0, "linden", 0.95), (4990.0, -6632.0, "linden", 0.93), (5020.0, -6626.0, "oak", 0.95),
            (5040.0, -6602.0, "linden", 0.93), (5072.0, -6600.0, "linden", 0.93), (5098.0, -6638.0, "linden", 0.92),
            (5118.0, -6586.0, "linden", 0.92), (5120.0, -6560.0, "oak", 0.92), (5116.0, -6500.0, "linden", 0.90),
            (5082.0, -6488.0, "linden", 0.90), (5006.0, -6488.0, "linden", 0.90), (4972.0, -6530.0, "linden", 0.92),
            (4962.0, -6568.0, "linden", 0.92), (5010.0, -6610.0, "linden", 0.92),
        ]
        for (tx, tz, sp, sc_) in trees:
            add_tree_safe(scene, tx, tz, species=sp, scale=sc_, bld_polys=bld_polys, min_sep=7.2, pad=1.2)
        benches = [(5008.0, -6618.0, 180.0), (5062.0, -6612.0, 180.0), (4980.0, -6556.0, 0.0)]
        planters = [(5012.0, -6602.0, 61), (5086.0, -6616.0, 62)]
        bollards = [(5034.0, -6624.0), (5042.0, -6624.0), (5100.0, -6618.0)]
        stvo = [(5030.0, -6622.0, 0.0, "Z274-30"), (5112.0, -6600.0, 180.0, "Z205")]
        hedges = [[(4958.0, -6592.0), (4976.0, -6590.0)], [(5098.0, -6588.0), (5112.0, -6584.0)]]
        lamps = [[(5036.0, -6614.0), (5072.0, -6610.0), (5108.0, -6606.0)]]
        add_furniture_safe(scene, bld_polys, benches=benches, planters=planters, bollards=bollards,
                           stvo=stvo, hedges=hedges, lamps=lamps, lamp_spacing=40.0)
        # Cycle 6: campus EV charging posts + bike-rack cluster near Murhardstrasse tram stop (vetted clear spots)
        for (ex_, ez_, eyaw) in ((5056.0, -6628.0, 165.0), (5096.0, -6614.0, 195.0), (5040.0, -6615.0, 210.0)):
            if not scene.fsb.has_asphalt_pad(ex_, ez_, pad=0.60) and not any(point_in_poly(ex_, ez_, bp) for bp in bld_polys):
                add_ev_charger(scene, ex_, ez_, yaw_deg=eyaw)
                PLACED_PROPS.append((ex_, ez_))
        for (rx_, rz_, ryaw) in ((5066.0, -6626.0, 150.0), (5078.0, -6624.0, 150.0), (5086.0, -6618.0, 150.0), (5058.0, -6588.0, 30.0)):
            if not scene.fsb.has_asphalt_pad(rx_, rz_, pad=0.75) and not any(point_in_poly(rx_, rz_, bp) for bp in bld_polys):
                add_bike_rack(scene, rx_, rz_, yaw_deg=ryaw)
    else:
        # generic extra trees along side streets / inner courtyards per block
        cand = []
        rng = random.Random(sum(ord(ch) for ch in cell_key) * 97 + 5)
        for _ in range(140):
            tx = rng.uniform(rect[0] + 3.0, rect[1] - 3.0)
            tz = rng.uniform(rect[2] + 3.0, rect[3] - 3.0)
            if add_tree_safe(scene, tx, tz, species="linden" if rng.random() < 0.7 else "oak",
                             scale=0.88 + 0.08 * rng.random(), bld_polys=bld_polys, min_sep=8.0, pad=1.2):
                cand.append((tx, tz))
                if len(cand) >= 16:
                    break
        # a few safe benches/planters in clear spots
        placed_b = 0
        for _ in range(80):
            if placed_b >= 3:
                break
            bx = rng.uniform(rect[0] + 4.0, rect[1] - 4.0)
            bz = rng.uniform(rect[2] + 4.0, rect[3] - 4.0)
            if scene.fsb.has_asphalt_pad(bx, bz, pad=1.2) or any(point_in_poly(bx, bz, bp) for bp in bld_polys):
                continue
            gy = float(scene.ground_y(bx, bz))
            add_bench_lite(scene, bx, bz, yaw_deg=rng.choice([0.0, 90.0, 180.0, 270.0]), gy=gy, length=1.75)
            placed_b += 1
        placed_p = 0
        for _ in range(80):
            if placed_p >= 2:
                break
            px = rng.uniform(rect[0] + 5.0, rect[1] - 5.0)
            pz = rng.uniform(rect[2] + 5.0, rect[3] - 5.0)
            if scene.fsb.has_asphalt_pad(px, pz, pad=1.5) or any(point_in_poly(px, pz, bp) for bp in bld_polys):
                continue
            gs = [float(scene.ground_y(px + ox, pz + oz)) for ox in (-1.1, -0.55, 0.0, 0.55, 1.1) for oz in (-1.1, -0.55, 0.0, 0.55, 1.1)]
            if max(gs) - min(gs) > 0.035:
                continue
            gy = max(gs) + 0.005
            add_planter_lite(scene, px, pz, seed_v=70 + placed_p, gy=gy)
            placed_p += 1

    prune_unsafe_collisions(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{glb_name}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{glb_name}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} "
          f"lev={rep.get('max_levitation_m')} built={built}/{total} skipped={len(skipped)} recessed_wins={n_recessed}")
    if not ok:
        print("  ERRORS:", rep.get("errors"))
        if skipped:
            print("  SKIPPED:", skipped)
    extra = [{"minX": rect[0], "maxX": rect[1], "minZ": rect[2], "maxZ": rect[3]}]
    return {
        "scene": scene, "id": glb_name, "name": cinfo["name"], "glb": glb_path,
        "report": rep, "extra_masks": extra, "built": built, "total": total, "skipped": skipped,
    }


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    specs = []
    summary = []
    for key in ("b1", "b2", "b3", "b4", "b5", "b6", "b7"):
        try:
            spec = build_block(gt, key)
            specs.append(spec)
            summary.append({
                "id": spec["id"], "glb": spec["glb"],
                "ok": spec["report"].get("ok"), "built": spec["built"], "total": spec["total"],
                "skipped": spec["skipped"][:6],
                "size_mib": spec["report"].get("size_mib"), "tris": spec["report"].get("tris"),
                "road_hits": spec["report"].get("road_hits"),
                "max_levitation_m": spec["report"].get("max_levitation_m"),
                "errors": spec["report"].get("errors"),
            })
        except Exception as exc:
            import traceback
            traceback.print_exc()
            print(f"[{key}] BLOCK FAILED: {exc}")
    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    print("Registered KS-029 scenes:", json.dumps({
        k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k in ("entries", "glbs", "total_masks", "landmarks_json")
    }))
    # remove stale cycle-1 GLBs after successful build/registration
    for old in OLD_GLBS:
        p = os.path.join(LANDMARKS_DIR, old)
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError:
            pass
    with open(os.path.join(BUILD_DIR, "cycle9_build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"sector_id": SECTOR_ID, "specs": summary}, f, indent=2)


if __name__ == "__main__":
    main()
