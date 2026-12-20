#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-037 -- DEZ Einkaufszentrum / Niederzwehren Nord (Tier 2, Niederzwehren)
Cycle 3 Builder: builds 5 spatial sub-block GLBs (<= 2.20 MiB each) using
mapkit + kassel_builder_kit + bespoke DEZ Einkaufszentrum U-mall:
  1. ks037_dez_mall_core.glb          -- DEZ U-shaped shopping center (west wing, main south wing,
                                         east wing), glazed entrance rotunda, entrance portals,
                                         red/white DEZ + REWE signage, rooftop skylights & HVAC,
                                         forecourt parking bays/cars, pylon totem, NVV/street props,
                                         native trees + remaining B1 buildings.
  2. ks037_se_commercial.glb          -- SE commercial/retail blocks (ekom21, GDW, Burger King,
                                         Moebel Schaumann retail hall, KiK/TEDi/BabyOne/Kibek,
                                         Leuschnerstrasse/DEZ bus stops, curbs, props, trees).
  3. ks037_nw_b3_corridor.glb         -- NW residential + Frankfurter Strasse B3 south corridor.
  4. ks037_w_central_commercial.glb   -- West-central blocks (Elan, local shops, mid Frankfurter Str).
  5. ks037_sw_leuschnerstrasse.glb    -- SW blocks (Comenius-Schule, Turnhalle, Bibliothek, PENNY, dm).

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
TOOLS_DIR = ROOT + "/models/kassel_v400/tools"
SECTOR_ID = "KS-037"
SECTOR_DIR = ROOT + "/models/kassel_v400/sectors/KS-037"
BUILD_DIR = SECTOR_DIR + "/build"
EXPORTS_DIR = SECTOR_DIR + "/exports"
LANDMARKS_DIR = ROOT + "/docs/game_assets/landmarks"

for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    TOOLS_DIR,
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import PIL  # noqa: F401
except Exception:
    pass
import bpy
from PIL import Image, ImageDraw
from mapkit import MapScene, furniture_de
from mapkit.core import _load_font as _mk_load_font, _draw_centered, _save_baseline_jpeg

# Cycle 6 fix: mapkit.core._load_font probes /usr/share/fonts/truetype/... which is absent on this
# host, silently falling back to the 10 px bitmap default font (unreadable sign textures!). Probe
# the real DejaVu/Liberation paths (or RobotoCondensed shipped with the engine) so all sign
# lettering renders crisp and bold.
_FONT_FILES = (
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/home/user/Projects/drivesim/driving-simulator.cpp/third_party/fonts/RobotoCondensed-800.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
)


def _load_font(size, bold=True):
    from PIL import ImageFont
    for _fp in _FONT_FILES:
        if os.path.exists(_fp):
            try:
                return ImageFont.truetype(_fp, int(size))
            except Exception:
                pass
    return _mk_load_font(size, bold=bold)
import kassel_builder_kit as kbk
import baunatal_core_fsb_utils as fsu

TILES = [(408, 391), (408, 392), (409, 391), (409, 392), (410, 391), (410, 392)]
BBOX = (4400.0, 5350.0, -4250.0, -3700.0)
SUPERSEDES = ["kassel_dez_einkaufszentrum", "kassel_niederzwehren_north_frankfurter"]

SPLIT_X = 4960.0
SPLIT_Z_E = -4085.0
SPLIT_Z_E2 = -4390.0
SPLIT_Z_W1 = -3910.0
SPLIT_Z_W2 = -4072.25
B1A_BOX = (4990.0, 5235.0, -4065.0, -3768.0)

# Cycle 4: radius >= 850 m so every KS-037 GLB streams in during the 45-degree
# overview (camera 668..828 m from anchors, effR = radius * 1.15) while LRU keeps
# nearest 72/96 active in gameplay. 6 disjoint masks touch edge-to-edge (0 gaps).
HDR_RADIUS = 1050.0

# Cycle 6: GDW 227b tonal calibration -- the engine ACES/sky pipeline renders high-albedo
# plaster as cool mid-grey and terracotta clay tiles as dark maroon. Lifting baseColorFactor
# above 1.0 on the GDW materials (engine supports HDR factors) matches the sunny reference
# photo (plaster ~166,166,162; terracotta ~171,114,100; timber annex ~77,73,61).
_GDW_BOOST = {
    "GdwPlasterWhiteDE": [2.85, 2.30, 1.62, 1.0],
    "GdwTimberCladDE": [0.94, 0.72, 0.44, 1.0],
    "GdwTimberWarmDE": [1.05, 0.80, 0.48, 1.0],
    "GdwRoofRidgeDE": [0.62, 0.36, 0.28, 1.0],
    "GdwBalconyRailDE": [0.68, 0.70, 0.72, 1.0],
    "GdwFenceSteelDE": [0.55, 0.57, 0.59, 1.0],
    "ShopSign_ks037_gdw_cube": [1.60, 1.60, 1.58, 1.0],
    "ShopSign_ks037_227b": [1.40, 1.40, 1.40, 1.0],
    "roof_clay_de": [3.05, 4.50, 8.80, 1.0],
}

# Cycle 6: per-block compaction targets (all well under 2.18 MiB, trimmed before detail)
BLOCK_TARGET_MIB = {
    "ks037_dez_mall_core": 2.08, "ks037_ne_b3_forecourt": 1.65,
    "ks037_se_commercial": 2.09, "ks037_nw_b3_corridor": 2.09,
    "ks037_w_central_commercial": 2.10, "ks037_sw_leuschnerstrasse": 2.10,
}

BLOCKS = {
    "ks037_dez_mall_core": {
        "name": "KS-037 DEZ Einkaufszentrum Hero Mall & Forecourt",
        "anchor": (5098.0, -3878.0),
        "domain": (4990.6, 5234.4, -4064.4, -3768.6),
        "radius": HDR_RADIUS,
        "masks": [{"minX": 4990.0, "maxX": 5235.0, "minZ": -4065.0, "maxZ": -3768.0}],
    },
    "ks037_ne_b3_forecourt": {
        "name": "KS-037 NE Forecourt, Row Houses & East Strip",
        "anchor": (5150.0, -3960.0),
        "domain": (4960.6, 5349.4, -4084.4, -3700.6),
        "radius": HDR_RADIUS,
        "masks": [
            {"minX": 4960.0, "maxX": 4990.0, "minZ": -4084.5, "maxZ": -3700.5},
            {"minX": 4990.0, "maxX": 5235.0, "minZ": -4084.5, "maxZ": -4065.0},
            {"minX": 4990.0, "maxX": 5235.0, "minZ": -3768.0, "maxZ": -3700.5},
            {"minX": 5235.0, "maxX": 5349.5, "minZ": -4084.5, "maxZ": -3700.5},
        ],
    },
    "ks037_se_commercial": {
        "name": "KS-037 SE Commercial & Leuschnerstrasse Retail",
        "anchor": (5150.0, -4165.0),
        "domain": (4960.6, 5349.4, -4249.4, -4085.4),
        "radius": HDR_RADIUS,
        "masks": [{"minX": 4960.0, "maxX": 5349.5, "minZ": -4249.5, "maxZ": -4084.5}],
    },
    "ks037_nw_b3_corridor": {
        "name": "KS-037 NW Residential & Frankfurter Strasse B3",
        "anchor": (4680.0, -3805.0),
        "domain": (4400.6, 4959.4, -3910.4, -3700.6),
        "radius": HDR_RADIUS,
        "masks": [{"minX": 4400.5, "maxX": 4960.0, "minZ": -3910.5, "maxZ": -3700.5}],
    },
    "ks037_w_central_commercial": {
        "name": "KS-037 West-Central Commercial & Mid B3",
        "anchor": (4680.0, -3991.0),
        "domain": (4400.6, 4959.4, -4072.25, -3910.4),
        "radius": HDR_RADIUS,
        "masks": [{"minX": 4400.5, "maxX": 4960.0, "minZ": -4072.25, "maxZ": -3910.5}],
    },
    "ks037_sw_leuschnerstrasse": {
        "name": "KS-037 SW Schools, Library & Retail (Leuschnerstrasse)",
        "anchor": (4680.0, -4161.0),
        "domain": (4400.6, 4959.4, -4249.4, -4072.25),
        "radius": HDR_RADIUS,
        "masks": [{"minX": 4400.5, "maxX": 4960.0, "minZ": -4249.5, "maxZ": -4072.25}],
    },
}

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_red_de",
    "ConcreteLightDE", "PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "SandstoneBuffDE",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

SIGN_MAP = {
    "SignDezMainDE": "ShopSign_ks037_dez_main",
    "SignDezEntranceDE": "ShopSign_ks037_dez_entrance",
    "SignDezCornerDE": "ShopSign_ks037_dez_corner",
    "SignReweDE": "ShopSign_ks037_rewe_center",
    "SignEkom21DE": "ShopSign_ks037_ekom21",
    "SignGdwDE": "ShopSign_ks037_gdw",
    "SignBurgerKingDE": "ShopSign_ks037_burgerking",
    "SignPennyDE": "ShopSign_ks037_penny",
    "SignDmDE": "ShopSign_ks037_dm",
    "SignElanDE": "ShopSign_ks037_elan",
    "SignSchuleDE": "ShopSign_ks037_comenius",
    "SignBibDE": "ShopSign_ks037_bibliothek",
    "SignSchaumannDE": "ShopSign_ks037_schaumann",
    "SignBabyOneDE": "ShopSign_ks037_babyone",
    "SignKibekDE": "ShopSign_ks037_kibek",
    "SignKikDE": "ShopSign_ks037_kik",
    "SignTediDE": "ShopSign_ks037_tedi",
    "SignRossmannDE": "ShopSign_ks037_rossmann",
    "SignTkMaxxDE": "ShopSign_ks037_tkmaxx",
    "SignDezParkDE": "ShopSign_ks037_dez_park",
    "SignNordGewerbeDE": "ShopSign_ks037_nord_gewerbe",
    "SignWaschDE": "ShopSign_ks037_waschanlage",
    "SignTextilDE": "ShopSign_ks037_textildruck",
    "SignAutohausDE": "ShopSign_ks037_autohaus",
    "SignDezRoofDE": "ShopSign_ks037_dez_roof",
    "SignDezRoofKasselDE": "ShopSign_ks037_dez_roof_kassel",
    "SignDezFlagDE": "ShopSign_ks037_dez_flag",
    "SignGerryWeberDE": "ShopSign_ks037_gerry_weber",
    "SignGdwCubeDE": "ShopSign_ks037_gdw_cube",
    "SignHouse227bDE": "ShopSign_ks037_227b",
}

# Cycle 6 GDW 227b hero constants (real LoD2 OBB of Building_DEHE06180000K5qr)
ATLAS_PATH = ROOT + "/docs/game_assets/textures/window_atlas_de.jpg"
THA7_UV = {
    "win_2pane": (0.002, 0.504, 0.248, 0.996),
    "win_3pane": (0.252, 0.504, 0.498, 0.996),
    "win_rollladen": (0.502, 0.504, 0.748, 0.996),
    "win_bath": (0.752, 0.504, 0.998, 0.996),
    "win_2pane_warm": (0.002, 0.004, 0.248, 0.496),
    "win_balcony": (0.252, 0.004, 0.498, 0.496),
    "win_3pane_mirror": (0.502, 0.004, 0.748, 0.496),
    "win_2pane_blinds": (0.752, 0.004, 0.998, 0.496),
}
THA7_SHOP_UV = (0.598, 0.035, 0.660, 0.455)

GDW_SKIP_IDS = {"Building_DEHE06180000K5qr"}
GDW_C0 = (5010.06, -4211.78)
GDW_T = (-0.54221835, 0.84023762)   # along front facade C(left) -> B(right)
GDW_N = (-0.84023762, -0.54221835)  # outward from front facade toward street/camera
GDW_L = 12.449
GDW_W = 10.53


def install_photo_window_atlas(mb):
    """Cycle 6: swap the procedural dark THA7 window texture for the photoreal 4x2 atlas."""
    if os.path.exists(ATLAS_PATH):
        mb._proc_files["THA7WindowAtlasDE"] = ATLAS_PATH

        def _photo_atlas():
            mb._proc_files["THA7WindowAtlasDE"] = ATLAS_PATH
            return ATLAS_PATH
        mb._ensure_tha7_window_tex = _photo_atlas


def normalize_tha7_uvs(scene):
    """Remap auto-UV THA7WindowAtlasDE faces (mapkit shopfronts, stairwell gables) to one
    reflective pane sub-rect of the photoreal atlas (prevents whole-atlas tiling)."""
    m = scene.mesh
    u0, v0, u1, v1 = THA7_SHOP_UV
    for fi in range(len(m.faces)):
        if m.face_mats[fi] != "THA7WindowAtlasDE":
            continue
        uvs = m.face_uvs[fi]
        auto = any(abs(float(u)) > 1.02 or abs(float(v)) > 1.02 for (u, v) in uvs)
        legacy = (len(uvs) == 4 and abs(float(uvs[0][0]) - 0.05) < 0.02 and abs(float(uvs[2][0]) - 0.45) < 0.02
                  and abs(float(uvs[2][1]) - 0.95) < 0.02)
        if not (auto or legacy):
            continue
        cu0, cv0, cu1, cv1 = THA7_UV["win_3pane"] if legacy else (u0, v0, u1, v1)
        if len(uvs) == 4:
            horiz_first = abs(float(uvs[0][1]) - float(uvs[1][1])) <= abs(float(uvs[0][0]) - float(uvs[1][0]))
            if horiz_first:
                m.face_uvs[fi] = ((cu0, cv0), (cu1, cv0), (cu1, cv1), (cu0, cv1))
            else:
                m.face_uvs[fi] = ((cu0, cv0), (cu0, cv1), (cu1, cv1), (cu1, cv0))
        elif len(uvs) == 3:
            m.face_uvs[fi] = ((cu0, cv0), (cu1, cv0), (0.5 * (cu0 + cu1), cv1))


def rmat(name: str) -> str:
    return SIGN_MAP.get(name, name)


def make_bold_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=256):
    """Cycle 5: oversized bold rooftop/roof-plane DEZ sign texture readable at 790 m overview."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    if os.path.exists(path):
        return full
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([4, 4, w - 5, h - 5], outline=fg_rgb, width=8)
    if sub_text:
        _draw_centered(dr, (14, 2, w - 14, int(h * 0.72)), text, _load_font(190), fg_rgb)
        _draw_centered(dr, (14, int(h * 0.70), w - 14, h - 8), sub_text, _load_font(46), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (14, 8, w - 14, h - 8), text, _load_font(190), fg_rgb)
    _save_baseline_jpeg(im, path, quality=90)
    return full


def make_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    if os.path.exists(path):
        return full
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=4)
    fsize = 68 if len(text) <= 5 else (54 if len(text) <= 9 else (40 if len(text) <= 14 else 30))
    if sub_text:
        _draw_centered(dr, (12, 4, w - 12, int(h * 0.72)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (12, int(h * 0.68), w - 12, h - 6), sub_text, _load_font(22), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=88)
    return full


def _write_baseline_proc_tex(scene, full_name, im, quality=90):
    path = os.path.join(scene.mat_bank.cache_dir, f"{full_name}.jpg")
    scene.mat_bank._proc_files[full_name] = path
    if not os.path.exists(path):
        _save_baseline_jpeg(im, path, quality=quality)
    return full_name


def make_dez_portal_wood_tex(scene):
    """Cycle 6: dark chocolate-brown horizontal HPL/timber slat cladding texture (4m tile)."""
    full = "ShopSign_ks037_dez_portal_wood"
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    if os.path.exists(path):
        return full
    # Cycle 6 fix: warm chocolate-brown HPL slats bright enough to read as rich brown (not black) in daylight
    w, h = 512, 512
    rng = random.Random(6037)
    im = Image.new("RGB", (w, h), (128, 92, 66))
    dr = ImageDraw.Draw(im)
    # 16 horizontal slats across 4 m => 0.25 m slat pitch (32 px)
    n_slat = 16
    sh = h // n_slat
    for i in range(n_slat):
        y0 = i * sh
        tone = rng.randint(-12, 12)
        base = (int(130 + tone), int(93 + tone * 0.8), int(66 + tone * 0.65))
        dr.rectangle([0, y0, w, y0 + sh - 1], fill=base)
        # subtle horizontal wood grain streaks
        for k in range(5):
            gy = y0 + 3 + k * 5 + rng.randint(0, 2)
            dg = rng.randint(-10, 10)
            col = (max(0, min(255, base[0] + dg)), max(0, min(255, base[1] + dg)), max(0, min(255, base[2] + dg)))
            dr.line([(rng.randint(0, 120), gy), (w - rng.randint(0, 160), gy)], fill=col, width=1)
        # dark shadow groove between slats
        dr.rectangle([0, y0 + sh - 4, w, y0 + sh - 1], fill=(58, 39, 26))
        # top highlight lip
        dr.line([(0, y0 + 1), (w, y0 + 1)], fill=(164, 124, 94), width=1)
    # subtle vertical panel module joints every 2 m (256 px)
    for x in (128, 384):
        dr.line([(x, 0), (x, h)], fill=(48, 32, 22), width=2)
        # tiny fastener dots at module corners
        for fy in (sh * 2, h - sh * 2):
            dr.ellipse([x - 3, fy - 3, x + 3, fy + 3], fill=(38, 26, 18))
    _save_baseline_jpeg(im, path, quality=90)
    return full


def make_dez_disc_tex(scene):
    """Cycle 6: iconic bright sky-blue circular d|e|z medallion face texture (512x512).
    Uses the fixed _load_font so the bold white lowercase d/e/z + slash bars render crisply."""
    full = "ShopSign_ks037_dez_disc"
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 512, 512
    im = Image.new("RGB", (w, h), (20, 120, 235))
    dr = ImageDraw.Draw(im)
    # subtle radial sheen (lighter center sky-blue, slightly deeper rim)
    for r in range(256, 0, -4):
        t = r / 256.0
        c = (int(52 - 18 * t), int(150 - 34 * t), int(252 - 18 * t))
        dr.ellipse([256 - r, 256 - r, 256 + r, 256 + r], fill=c)
    white = (255, 255, 255)

    def txt(sz, s, cx, cy):
        f = _load_font(sz)
        bb = dr.textbbox((0, 0), s, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((cx - tw // 2 - bb[0], cy - th // 2 - bb[1]), s, font=f, fill=white)

    # bold white lowercase d | e | z logo (matches real Kassel DEZ medallion)
    txt(212, "d", 112, 268)
    txt(196, "e", 268, 272)
    txt(206, "z", 408, 270)
    # two crisp slightly slanted white slash bars separating d | e | z
    for xb, sl, y0, y1 in ((196, 14, 108, 408), (330, 10, 112, 404)):
        dr.polygon([(xb + sl, y0), (xb + sl + 13, y0), (xb + 13, y1), (xb, y1)], fill=white)
    _save_baseline_jpeg(im, path, quality=92)
    return full


def make_dez_flag_tex(scene):
    """Cycle 6: small DEZ mall flag (red/white/blue with DEZ text)."""
    full = "ShopSign_ks037_dez_flag"
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    if os.path.exists(path):
        return full
    w, h = 256, 160
    im = Image.new("RGB", (w, h), (248, 248, 250))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 46, h], fill=(18, 92, 190))
    dr.rectangle([w - 46, 0, w, h], fill=(200, 26, 28))
    _draw_centered(dr, (44, 14, w - 44, h - 12), "DEZ", _load_font(66), (200, 26, 28))
    _save_baseline_jpeg(im, path, quality=88)
    return full


def register_custom_materials(scene):
    mb = scene.mat_bank
    install_photo_window_atlas(mb)
    # Cycle 6 GDW 227b villa palette
    mb.register_solid_mat("GdwPlasterWhiteDE", (0.96, 0.95, 0.91), 0.82, 0.0, 0.22)
    mb.register_solid_mat("GdwTimberCladDE", (0.31, 0.20, 0.12), 0.74, 0.0, 0.20)
    mb.register_solid_mat("GdwTimberWarmDE", (0.46, 0.30, 0.17), 0.70, 0.0, 0.22)
    mb.register_solid_mat("GdwFenceSteelDE", (0.38, 0.40, 0.42), 0.44, 0.58, 0.36)
    mb.register_solid_mat("GdwRoofRidgeDE", (0.20, 0.11, 0.09), 0.74, 0.0, 0.20)
    mb.register_solid_mat("GdwDarkDoorDE", (0.10, 0.11, 0.12), 0.48, 0.22, 0.30)
    mb.register_solid_mat("GdwBalconyRailDE", (0.44, 0.47, 0.50), 0.42, 0.50, 0.36)
    mb.register_solid_mat("LampStripWarmDE", (0.98, 0.94, 0.82), 0.30, 0.0, 0.32)
    # DEZ mall architectural palette (cream/light cladding + red branding + glass + aluminum)
    mb.register_solid_mat("DezPanelCreamDE", (0.82, 0.80, 0.75), roughness=0.74, metallic=0.04, spec=0.24)
    mb.register_solid_mat("DezPanelLightDE", (0.88, 0.87, 0.84), roughness=0.68, metallic=0.06, spec=0.26)
    mb.register_solid_mat("DezPanelWarmDE", (0.70, 0.65, 0.57), roughness=0.78, metallic=0.04, spec=0.22)
    mb.register_solid_mat("DezRedBrandDE", (0.62, 0.055, 0.055), roughness=0.46, metallic=0.08, spec=0.34)
    mb.register_solid_mat("DezGlassBlueDE", (0.12, 0.22, 0.32), roughness=0.14, metallic=0.30, spec=0.75)
    mb.register_solid_mat("DezGlassSkyDE", (0.36, 0.52, 0.66), roughness=0.10, metallic=0.28, spec=0.85)
    mb.register_solid_mat("DezMullionAluDE", (0.64, 0.66, 0.68), roughness=0.34, metallic=0.72, spec=0.42)
    mb.register_solid_mat("DezDarkMetalDE", (0.13, 0.14, 0.16), roughness=0.44, metallic=0.56, spec=0.36)
    mb.register_solid_mat("DezRoofGravelDE", (0.26, 0.26, 0.25), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("DezRoofBrightDE", (0.84, 0.84, 0.82), roughness=0.54, metallic=0.0, spec=0.36)
    mb.register_solid_mat("DezRoofZoneDE", (0.64, 0.65, 0.64), roughness=0.64, metallic=0.0, spec=0.28)
    mb.register_solid_mat("DezSkylightWhiteDE", (0.92, 0.93, 0.92), roughness=0.40, metallic=0.12, spec=0.46)
    mb.register_solid_mat("DezSkylightBrightDE", (0.86, 0.93, 0.97), roughness=0.22, metallic=0.10, spec=0.62)
    mb.register_solid_mat("DezHvacGreyDE", (0.48, 0.50, 0.52), roughness=0.52, metallic=0.42, spec=0.32)
    mb.register_solid_mat("DezInteriorWarmDE", (0.92, 0.74, 0.42), roughness=0.62, metallic=0.0, spec=0.22)
    mb.register_solid_mat("DezInteriorLightDE", (1.00, 0.95, 0.80), roughness=0.34, metallic=0.0, spec=0.24)
    # Cycle 6: iconic DEZ main entrance portal palette (dark brown HPL wood screen, lively yellow stripes/canopy, sky-blue disc, sills)
    # Colors tuned brighter so the sunlit east-facing portal reads with the same daytime vibrancy as commons_05.jpg
    mb.register_solid_mat("DezPortalYellowDE", (0.98, 0.78, 0.03), roughness=0.46, metallic=0.02, spec=0.26)
    mb.register_solid_mat("DezPortalDarkDE", (0.060, 0.063, 0.070), roughness=0.50, metallic=0.28, spec=0.30)
    mb.register_solid_mat("DezPortalDiscBlueDE", (0.05, 0.42, 0.92), roughness=0.38, metallic=0.06, spec=0.36)
    mb.register_solid_mat("DezPortalPurpleDE", (0.27, 0.19, 0.48), roughness=0.62, metallic=0.05, spec=0.24)
    mb.register_solid_mat("DezPanelLightGreyDE", (0.66, 0.67, 0.68), roughness=0.78, metallic=0.02, spec=0.22)
    mb.register_solid_mat("DezRoofLetterRedDE", (0.94, 0.05, 0.05), roughness=0.38, metallic=0.10, spec=0.34)
    mb.register_solid_mat("LampHeadLEDDE", (0.98, 0.82, 0.38), roughness=0.28, metallic=0.0, spec=0.36)
    mb.register_solid_mat("RM_ParkingArrowDE", (0.88, 0.88, 0.86), roughness=0.72, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ShopWindowGlowDE", (0.95, 0.72, 0.34), roughness=0.62, metallic=0.0, spec=0.20)
    make_dez_portal_wood_tex(scene)
    make_dez_disc_tex(scene)
    make_dez_flag_tex(scene)
    # Cycle 2: darker east wing metal cladding, arcade charcoal base, transit + road markings
    mb.register_solid_mat("DezPanelGraphiteDE", (0.24, 0.25, 0.27), roughness=0.64, metallic=0.26, spec=0.28)
    mb.register_solid_mat("DezPanelDarkDE", (0.135, 0.145, 0.16), roughness=0.54, metallic=0.38, spec=0.30)
    mb.register_solid_mat("KomEkomBlueDE", (0.045, 0.20, 0.44), roughness=0.46, metallic=0.12, spec=0.34)
    mb.register_solid_mat("CatenaryWireDE", (0.15, 0.17, 0.19), roughness=0.50, metallic=0.64, spec=0.36)
    mb.register_solid_mat("CatenaryMastDE", (0.27, 0.35, 0.30), roughness=0.56, metallic=0.36, spec=0.30)
    mb.register_solid_mat("RM_TramRailSteel", (0.28, 0.29, 0.31), roughness=0.30, metallic=0.88, spec=0.46)
    mb.register_solid_mat("RM_ZebraStripeDE", (0.88, 0.88, 0.86), roughness=0.72, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PlatformTactileYellowDE", (0.84, 0.68, 0.10), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BalconyParapetDE", (0.76, 0.75, 0.72), roughness=0.76, metallic=0.02, spec=0.22)
    mb.register_solid_mat("DormerWindowDE", (0.18, 0.21, 0.25), roughness=0.22, metallic=0.18, spec=0.52)
    # West residential & commercial accent plasters
    mb.register_solid_mat("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25)
    mb.register_solid_mat("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    mb.register_solid_mat("AwningRedDE", (0.50, 0.08, 0.08), 0.62, 0.0, 0.24)
    mb.register_solid_mat("AwningGreenDE", (0.06, 0.32, 0.14), 0.62, 0.0, 0.24)
    mb.register_solid_mat("AwningBlueDE", (0.07, 0.16, 0.38), 0.62, 0.0, 0.24)
    mb.register_solid_mat("AwningOchreDE", (0.58, 0.42, 0.10), 0.62, 0.0, 0.24)

    make_sign_tex(scene, "SignDezMainDE", "DEZ", (196, 22, 24), (252, 252, 252), "EINKAUFSZENTRUM", (252, 252, 252), w=512, h=192)
    make_sign_tex(scene, "SignDezEntranceDE", "DEZ", (196, 22, 24), (252, 252, 252), "FRANKFURTER STRASSE", (252, 252, 252), w=512, h=160)
    make_sign_tex(scene, "SignDezCornerDE", "DEZ KASSEL", (196, 22, 24), (252, 252, 252), "PARKING & SHOPS", (252, 252, 252), w=512, h=160)
    make_sign_tex(scene, "SignReweDE", "REWE CENTER", (18, 112, 52), (252, 252, 250), w=512, h=128)
    make_sign_tex(scene, "SignEkom21DE", "ekom21", (24, 74, 136), (252, 252, 252), "KGRZ HESSEN", (220, 232, 246), w=512, h=144)
    make_sign_tex(scene, "SignGdwDE", "GDW", (32, 62, 120), (252, 252, 252), "WERKSTAETTEN HESSEN", (224, 234, 248), w=512, h=144)
    make_sign_tex(scene, "SignGdwCubeDE", "GDW", (248, 248, 246), (28, 60, 122), "WERKSTAETTEN HESSEN", (54, 84, 140), w=256, h=256)
    make_sign_tex(scene, "SignHouse227bDE", "227b", (244, 244, 238), (28, 46, 92), w=160, h=104)
    make_sign_tex(scene, "SignBurgerKingDE", "BURGER KING", (206, 84, 18), (252, 248, 240), w=512, h=128)
    make_sign_tex(scene, "SignPennyDE", "PENNY", (196, 26, 36), (252, 252, 252), "MARKT", (250, 226, 96), w=512, h=128)
    make_sign_tex(scene, "SignDmDE", "dm", (22, 78, 136), (252, 252, 252), "DROGERIE MARKT", (244, 194, 32), w=512, h=128)
    make_sign_tex(scene, "SignElanDE", "ELAN", (32, 66, 108), (250, 250, 250), w=384, h=128)
    make_sign_tex(scene, "SignSchuleDE", "COMENIUS SCHULE", (42, 74, 48), (250, 250, 246), "NIEDERZWEHREN", (226, 232, 204), w=512, h=144)
    make_sign_tex(scene, "SignBibDE", "STADTTEILBIBLIOTHEK", (58, 46, 78), (250, 248, 252), "NIEDERZWEHREN", (232, 222, 242), w=512, h=144)
    make_sign_tex(scene, "SignSchaumannDE", "MOEBEL SCHAUMANN", (200, 128, 24), (252, 250, 244), w=512, h=128)
    make_sign_tex(scene, "SignBabyOneDE", "BabyOne", (24, 122, 168), (252, 252, 252), w=384, h=128)
    make_sign_tex(scene, "SignKibekDE", "Kibek", (150, 24, 32), (252, 250, 246), w=384, h=128)
    make_sign_tex(scene, "SignKikDE", "KiK", (198, 24, 34), (252, 252, 252), w=384, h=128)
    make_sign_tex(scene, "SignTediDE", "TEDi", (30, 92, 168), (252, 252, 252), w=384, h=128)
    make_sign_tex(scene, "SignRossmannDE", "ROSSMANN", (178, 24, 40), (252, 252, 252), w=512, h=128)
    make_sign_tex(scene, "SignTkMaxxDE", "TK maxx", (182, 24, 52), (252, 252, 252), w=384, h=128)
    make_sign_tex(scene, "SignDezParkDE", "DEZ PARKEN", (196, 22, 24), (252, 252, 252), "SHOPPEN & GENIESSEN", (252, 252, 252), w=512, h=160)
    make_sign_tex(scene, "SignNordGewerbeDE", "GEWERBE CENTER", (38, 56, 82), (250, 250, 252), "KASSEL NORD", (220, 230, 244), w=512, h=144)
    make_sign_tex(scene, "SignWaschDE", "AUTO WASCHANLAGE", (24, 92, 148), (252, 252, 252), w=512, h=128)
    make_sign_tex(scene, "SignTextilDE", "TEXTILDRUCK MOELLER", (128, 30, 38), (252, 248, 242), w=512, h=128)
    make_sign_tex(scene, "SignAutohausDE", "AUTOHAUS KASSEL", (28, 48, 88), (250, 250, 252), "SERVICE & TEILE", (222, 232, 246), w=512, h=144)
    make_bold_sign_tex(scene, "SignDezRoofDE", "DEZ", (198, 20, 22), (254, 254, 254), "EINKAUFSZENTRUM", (254, 254, 254), w=512, h=256)
    make_bold_sign_tex(scene, "SignDezRoofKasselDE", "DEZ", (198, 20, 22), (254, 254, 254), "KASSEL", (254, 254, 254), w=512, h=256)
    # Cycle 6: purple GERRY WEBER retail fascia on the south grey portal wing (seen in commons_05 photo)
    make_bold_sign_tex(scene, "SignGerryWeberDE", "GERRY WEBER", (44, 28, 62), (250, 250, 252), "KASSEL", (214, 204, 232), w=512, h=128)


# ==============================================================================
# World-space geometry helpers
# ==============================================================================
def _quad(scene, p0, p1, p2, p3, mat, uv_scale=2.5, expected_n=None, uv_rect=None, smooth=False):
    mat = rmat(mat)
    if expected_n is not None:
        a = scene.to_local(*p0)
        b = scene.to_local(*p1)
        c = scene.to_local(*p2)
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        flipped = (nx_ * en[0] + ny_ * en[1] + nz_ * en[2]) < 0.0
        pts = (p0, p3, p2, p1) if flipped else (p0, p1, p2, p3)
    else:
        pts = (p0, p1, p2, p3)
        flipped = False
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        wl = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        hl = math.sqrt(sum((pts[3][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (wl, 0.0), (wl, hl), (0.0, hl)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _box(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, lx1 = wx0 - scene.anchor_x, wx1 - scene.anchor_x
    ly0, ly1 = -(wz1 - scene.anchor_z), -(wz0 - scene.anchor_z)
    lz0, lz1 = wy0 - scene.anchor_y, wy1 - scene.anchor_y
    scene.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), rmat(mat),
                             uv_scale=1.0 / max(0.1, float(uv_scale)), skip_bottom=skip_bottom)


def _cyl(scene, wx, wz, y0, y1, r, mat, segs=10, uv_scale=2.0, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, rmat(mat), segs=segs,
                                  cap_top=cap_top, cap_bottom=cap_bottom,
                                  uv_scale=1.0 / max(0.1, float(uv_scale)))


def _fascia(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.24, frame_mat="DezDarkMetalDE"):
    sign_mat = rmat(sign_mat)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw, hh, hd = width * 0.5, height * 0.5, depth * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * hd, wy + sy * hh, wz + tz * su * hw + nz * sn * hd)

    _quad(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    _quad(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), frame_mat, expected_n=(-nx, 0, -nz))
    _quad(scene, P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1), frame_mat, expected_n=(0, 1, 0))
    _quad(scene, P(-1, -1, 1), P(1, -1, 1), P(1, -1, -1), P(-1, -1, -1), frame_mat, expected_n=(0, -1, 0))
    _quad(scene, P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1), P(-1, -1, -1), frame_mat, expected_n=(-tx, 0, -tz))
    _quad(scene, P(1, -1, 1), P(1, 1, 1), P(1, 1, -1), P(1, -1, -1), frame_mat, expected_n=(tx, 0, tz))


# ==============================================================================
# Footprint helpers
# ==============================================================================
def poly_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i][0], pts[i][1]
        x1, z1 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def ensure_ccw_xz(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return list(reversed(pts)) if a > 0.0 else list(pts)


def clean_poly(poly, min_edge=0.35):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-4:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > min_edge:
            out.append(p)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= min_edge:
        out.pop()
    return out


def fit_footprint(scene, base, min_area=12.0, pad=0.45):
    """Shrink polygon toward centroid until every edge sample + centroid is clear of GM_ASPHALT."""
    if len(base) < 3:
        return None, 0.0
    cx = sum(p[0] for p in base) / len(base)
    cz = sum(p[1] for p in base) / len(base)
    fsb = scene.fsb
    for fac in (1.0, 0.99, 0.975, 0.955, 0.93, 0.90, 0.87, 0.83, 0.79, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50, 0.45):
        test = [
            (max(BBOX[0] + 0.7, min(BBOX[1] - 0.7, cx + (p[0] - cx) * fac)),
             max(BBOX[2] + 0.7, min(BBOX[3] - 0.7, cz + (p[1] - cz) * fac)))
            for p in base
        ]
        if poly_area(test) < min_area:
            break
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.6)))
            for k in range(ns + 1):
                tx = a[0] + (b[0] - a[0]) * k / ns
                tz = a[1] + (b[1] - a[1]) * k / ns
                if fsb.has_asphalt_pad(tx, tz, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok and not fsb.has_asphalt_pad(cx, cz, pad=pad):
            return test, fac
    return None, 0.0


def point_in_poly(px, pz, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > pz) != (z1 > pz)) and px < (x1 - x0) * (pz - z0) / (z1 - z0 + 1e-12) + x0:
            inside = not inside
    return inside


def ear_clip_local(pts2):
    """Ear-clipping triangulation in local 2D (CCW), returns list of (a,b,c) tuples of points."""
    pts = list(pts2)
    a2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a2 += x0 * y1 - x1 * y0
    if a2 < 0.0:
        pts.reverse()

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def pt_in_tri(p, a, b, c):
        d1 = cross(a, b, p)
        d2 = cross(b, c, p)
        d3 = cross(c, a, p)
        has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
        has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
        return not (has_neg and has_pos)

    idx = list(range(len(pts)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 4000:
        guard += 1
        found = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-9:
                continue
            ear = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if pt_in_tri(pts[j], a, b, c):
                    ear = False
                    break
            if ear:
                tris.append((a, b, c))
                idx.pop(k)
                found = True
                break
        if not found:
            # fallback fan
            for k in range(1, len(idx) - 1):
                tris.append((pts[idx[0]], pts[idx[k]], pts[idx[k + 1]]))
            return tris
    if len(idx) == 3:
        tris.append((pts[idx[0]], pts[idx[1]], pts[idx[2]]))
    return tris


# ==============================================================================
# Window / shopfront emitters
# ==============================================================================
def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, framed=True, with_sill=False):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    if framed:
        _quad(scene, pt(u0 - 0.08, y0 - 0.06, 0.025), pt(u1 + 0.08, y0 - 0.06, 0.025),
              pt(u1 + 0.08, y1 + 0.06, 0.025), pt(u0 - 0.08, y1 + 0.06, 0.025),
              frame_mat, uv_scale=2.0, expected_n=(nx, 0, nz))
    _quad(scene, pt(u0, y0, 0.042), pt(u1, y0, 0.042), pt(u1, y1, 0.042), pt(u0, y1, 0.042),
          "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
    if framed and with_sill:
        _quad(scene, pt(u0 - 0.11, y0 - 0.06, 0.025), pt(u1 + 0.11, y0 - 0.06, 0.025),
              pt(u1 + 0.11, y0 - 0.06, 0.095), pt(u0 - 0.11, y0 - 0.06, 0.095),
              frame_mat, uv_scale=2.0, expected_n=(0, 1, 0))


def emit_shopfront(scene, fr, uc, width, y_base, ground_h, sign_mat=None, sign_h=0.78,
                   frame_mat="DarkMetalFrameDE", awning_mat=None):
    su0, su1 = uc - width * 0.5, uc + width * 0.5
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    sy0 = y_base + 0.05
    sy1 = y_base + ground_h
    # Kickplate
    _quad(scene, pt(su0, sy0, 0.07), pt(su1, sy0, 0.07), pt(su1, sy0 + 0.32, 0.07), pt(su0, sy0 + 0.32, 0.07),
          "DezDarkMetalDE", expected_n=(nx, 0, nz))
    # Glass panes
    npane = max(1, int(round(width / 2.6)))
    bw = (su1 - su0) / npane
    for k in range(npane):
        a = su0 + k * bw + 0.10
        b = su0 + (k + 1) * bw - 0.10
        _quad(scene, pt(a, sy0 + 0.34, 0.06), pt(b, sy0 + 0.34, 0.06), pt(b, sy1 - 0.02, 0.06), pt(a, sy1 - 0.02, 0.06),
              "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Cycle 6: warm lit retail display window glow plane (dusk readability for hero/local shops)
        if sign_mat:
            ga, gb = a + min(0.24, (b - a) * 0.18), b - min(0.24, (b - a) * 0.18)
            if gb - ga > 0.6:
                gy_lo = sy0 + 0.62
                gy_hi = min(sy1 - 0.22, sy0 + 0.62 + 1.55)
                if gy_hi - gy_lo > 0.5:
                    _quad(scene, pt(ga, gy_lo, 0.072), pt(gb, gy_lo, 0.072), pt(gb, gy_hi, 0.072), pt(ga, gy_hi, 0.072),
                          "ShopWindowGlowDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        # vertical mullion
        mu = su0 + k * bw
        if k == 0:
            _quad(scene, pt(mu, sy0, 0.085), pt(mu + 0.14, sy0, 0.085), pt(mu + 0.14, sy1 + 0.12, 0.085), pt(mu, sy1 + 0.12, 0.085),
                  frame_mat, uv_scale=2.0, expected_n=(nx, 0, nz))
    _quad(scene, pt(su1 - 0.14, sy0, 0.085), pt(su1, sy0, 0.085), pt(su1, sy1 + 0.12, 0.085), pt(su1 - 0.14, sy1 + 0.12, 0.085),
          frame_mat, uv_scale=2.0, expected_n=(nx, 0, nz))
    # Top lintel
    _quad(scene, pt(su0, sy1 + 0.02, 0.085), pt(su1, sy1 + 0.02, 0.085), pt(su1, sy1 + 0.16, 0.085), pt(su0, sy1 + 0.16, 0.085),
          frame_mat, uv_scale=2.0, expected_n=(nx, 0, nz))
    # Sign fascia
    if sign_mat:
        fy0 = sy1 + 0.20
        fy1 = fy0 + sign_h
        if fy1 > fr["y_top"] - 0.12:
            fy1 = fr["y_top"] - 0.12
            fy0 = max(sy1 + 0.10, fy1 - sign_h)
        if fy1 - fy0 > 0.3:
            _quad(scene, pt(su0 + 0.05, fy0, 0.085), pt(su1 - 0.05, fy0, 0.085), pt(su1 - 0.05, fy1, 0.085), pt(su0 + 0.05, fy1, 0.085),
                  frame_mat, uv_scale=2.0, expected_n=(nx, 0, nz))
            _quad(scene, pt(su0 + 0.12, fy0 + 0.06, 0.105), pt(su1 - 0.12, fy0 + 0.06, 0.105),
                  pt(su1 - 0.12, fy1 - 0.06, 0.105), pt(su0 + 0.12, fy1 - 0.06, 0.105),
                  sign_mat, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Sloped fabric awning
    if awning_mat:
        ay = sy1 + 0.05
        d_out = 0.92
        a_t0 = pt(su0 + 0.15, ay, 0.09)
        a_t1 = pt(su1 - 0.15, ay, 0.09)
        a_b0 = pt(su0 + 0.15, ay - 0.30, 0.09 + d_out)
        a_b1 = pt(su1 - 0.15, ay - 0.30, 0.09 + d_out)
        _quad(scene, a_t0, a_t1, a_b1, a_b0, awning_mat, uv_scale=2.5, expected_n=(nx * 0.35, 1.0, nz * 0.35))
        _quad(scene, a_b0, a_b1, (a_b1[0], a_b1[1] - 0.16, a_b1[2]), (a_b0[0], a_b0[1] - 0.16, a_b0[2]),
              awning_mat, uv_scale=2.5, expected_n=(nx, 0, nz))


# ==============================================================================
# Custom polygon building (concave heroes: ekom21, retail hall, schools, etc.)
# ==============================================================================
def add_poly_building(scene, fp, h_total, wall_mat, roof_mat, name, idx, floor_h_override=None, shop_cfg=None, sign_cfg=None, window_style="grid"):
    """Build a custom n-gon flat-roofed commercial/school building with 4-sided lit windows.
    Returns info dict (for optional fascia signs) or None.
    """
    fp = clean_poly(ensure_ccw_xz(fp), min_edge=0.35)
    n = len(fp)
    if n < 3:
        return None
    cx = sum(p[0] for p in fp) / n
    cz = sum(p[1] for p in fp) / n
    g_vals = []
    for p in fp:
        g_vals.append(float(scene.ground_y(p[0], p[1])))
        g_vals.append(float(scene.ground_y(cx, p[0] * 0.0 + p[1])))
    gmin = min(g_vals)
    gmax = max(g_vals)
    base = gmin - 1.6
    parapet_h = 0.62
    y_wall = gmin + h_total - parapet_h
    y_par = gmin + h_total
    plinth_top = gmin + 1.0
    # Walls
    faces = []
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.2:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # main wall
        _quad(scene, (a[0], base, a[1]), (b[0], base, b[1]), (b[0], y_wall, b[1]), (a[0], y_wall, a[1]),
              wall_mat, uv_scale=3.2, expected_n=(nx, 0, nz))
        # dark plinth band
        _quad(scene, (a[0], gmin - 0.25, a[1]), (b[0], gmin - 0.25, b[1]), (b[0], gmin + 0.72, b[1]), (a[0], gmin + 0.72, a[1]),
              "plinth_dark_de", uv_scale=2.5, expected_n=(nx, 0, nz))
        # parapet outer + coping strip
        _quad(scene, (a[0], y_wall, a[1]), (b[0], y_wall, b[1]), (b[0], y_par, b[1]), (a[0], y_par, a[1]),
              wall_mat, uv_scale=3.0, expected_n=(nx, 0, nz))
        _quad(scene, (a[0] - nx * 0.05, y_par, a[1] - nz * 0.05), (b[0] - nx * 0.05, y_par, b[1] - nz * 0.05),
              (b[0] + nx * 0.34, y_par, b[1] + nz * 0.34), (a[0] + nx * 0.34, y_par, a[1] + nz * 0.34),
              "concrete_conc", uv_scale=2.5, expected_n=(0, 1, 0))
        # dark cornice reveal under parapet
        _quad(scene, (a[0] + nx * 0.03, y_wall - 0.22, a[1] + nz * 0.03), (b[0] + nx * 0.03, y_wall - 0.22, b[1] + nz * 0.03),
              (b[0] + nx * 0.03, y_wall, b[1] + nz * 0.03), (a[0] + nx * 0.03, y_wall, a[1] + nz * 0.03),
              "plinth_dark_de", uv_scale=2.0, expected_n=(nx, 0, nz))
        faces.append({"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "y_base": plinth_top, "y_top": y_wall, "i": i})
    # Roof deck via ear clipping in local 2D
    local2 = [(p[0] - scene.anchor_x, -(p[1] - scene.anchor_z)) for p in fp]
    tris = ear_clip_local(local2)
    deck_y = y_wall + 0.14
    lz = deck_y - scene.anchor_y
    for (a, b, c) in tris:
        v0 = scene.mesh.add_vert(a[0], a[1], lz)
        v1 = scene.mesh.add_vert(b[0], b[1], lz)
        v2 = scene.mesh.add_vert(c[0], c[1], lz)
        scene.mesh.add_face((v0, v1, v2), roof_mat,
                            uvs=[(a[0] * 0.15, a[1] * 0.15), (b[0] * 0.15, b[1] * 0.15), (c[0] * 0.15, c[1] * 0.15)])
    # Collision box only when its rotated interior is completely asphalt-free
    try:
        rect_c, met = kbk.oriented_rect_from_poly(fp)
        hl = max(2.0, met["length"] * 0.86) * 0.5
        hw = max(2.0, met["width"] * 0.86) * 0.5
        rad = math.radians(met["yaw_deg"])
        ca, sa = math.cos(rad), math.sin(rad)
        box_clear = True
        for iu in range(-2, 3):
            for iv in range(-2, 3):
                su_, sv_ = iu * hl * 0.42, iv * hw * 0.42
                qx = met["cx"] + su_ * ca - sv_ * sa
                qz = met["cz"] + su_ * sa + sv_ * ca
                if scene.fsb.has_asphalt_pad(qx, qz, pad=0.05):
                    box_clear = False
                    break
            if not box_clear:
                break
        if box_clear:
            scene.register_collision_box(name, "building", met["cx"], met["cz"],
                                         max(2.0, met["length"] * 0.86), max(2.0, met["width"] * 0.86),
                                         met["yaw_deg"], gmin - 0.5, h_total + 0.5)
    except Exception:
        pass
    # Windows
    if window_style != "none":
        edge_lens = sorted(faces, key=lambda f: -f["L"])
        main_i = edge_lens[0]["i"] if edge_lens else -1
        second_i = edge_lens[1]["i"] if len(edge_lens) > 1 else -1
        floor_h = floor_h_override or (3.3 if h_total > 14.0 else 3.1)
        floors = max(1, int(round((y_wall - plinth_top) / floor_h)))
        floor_h = max(2.7, (y_wall - plinth_top) / floors)
        frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
        for fr in faces:
            L = fr["L"]
            if L < 4.0:
                continue
            is_main = (fr["i"] == main_i)
            shop_here = (shop_cfg is not None and is_main)
            if shop_here:
                sw = min(L - 1.2, max(8.0, min(20.0, L * 0.5)))
                gh = min(3.45, floor_h + 0.05)
                emit_shopfront(scene, fr, L * 0.5, sw, plinth_top, gh,
                               sign_mat=shop_cfg.get("sign_mat"), sign_h=shop_cfg.get("sign_h", 0.8),
                               awning_mat=shop_cfg.get("awning_mat"))
            start_fl = 1 if shop_here else 0
            bay_w = 8.5 if L > 30 else 6.8
            bays = max(1, min(11, int(round((L - 1.2) / bay_w))))
            if L < 9.0:
                bays = 1
            margin = min(0.95, L * 0.12)
            usable = max(0.8, L - 2.0 * margin)
            bw = usable / bays
            framed = is_main and (h_total <= 13.5 or L < 45)
            ww = min(2.1 if (not framed and L > 40) else 1.6, bw * (0.78 if not framed else 0.56))
            wh = max(1.0, min(1.75 if not framed else 1.5, floor_h - 1.0))
            wf = min(floors, 4 if (is_main or L < 35) else 3)
            for fl in range(start_fl, min(floors, start_fl + wf)):
                fy0 = plinth_top + fl * floor_h
                cy = fy0 + floor_h * 0.54
                wy0 = cy - wh * 0.5
                wy1 = wy0 + wh
                if wy1 > y_wall - 0.30:
                    wy1 = y_wall - 0.30
                    wy0 = wy1 - wh
                if wy1 - wy0 < 0.55:
                    continue
                for b in range(bays):
                    uc = margin + (b + 0.5) * bw
                    emit_window(scene, fr, uc, wy0, ww, wy1 - wy0, frame_mat,
                                framed=(framed and fl == start_fl), with_sill=(framed and fl == start_fl and idx % 2 == 0))
    return {"faces": faces, "cx": cx, "cz": cz, "gmin": gmin, "gmax": gmax, "y_wall": y_wall, "y_par": y_par,
            "h_total": h_total, "fp": fp}


# ==============================================================================
# Rect building via BuildingHandle + our light window emitter
# ==============================================================================
def pick_wall_roof(bld, idx):
    nm = (bld.get("name") or "").strip().lower()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    mat = (bld.get("building_material") or "").lower()
    wall_col = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()

    if "ekom21" in nm:
        return "plaster_cream_de", "flat", "roof_metal_de"
    if "burger king" in nm:
        return "brick_sand_de", "flat", "roof_slate_de"
    if "penny" in nm:
        return "plaster_cream_de", "gable", "roof_slate_de"
    if nm == "dm":
        return "plaster_cream_de", "flat", "roof_metal_de"
    if "elan" in nm:
        return "plaster_grey_de", "flat", "roof_metal_de"
    if "genossenschaft" in nm:
        return "plaster_warm_de", "flat", "roof_slate_de"
    if h >= 22.0:
        return "plaster_grey_de", "flat", "roof_metal_de"
    if btype in ("industrial", "warehouse", "manufacture", "garages", "garage", "parking") or area >= 620.0:
        wall = ["plaster_grey_de", "plaster_cream_de", "brick_sand_de", "ConcreteLightDE"][idx % 4]
        return wall, "flat", ("roof_metal_de" if idx % 3 != 0 else "concrete_conc")
    if btype in ("office", "commercial", "retail", "supermarket", "hotel") and h >= 10.0:
        return (["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "ConcreteLightDE"][idx % 4],
                ("flat" if h >= 14.5 or idx % 2 == 0 else "hip"), "roof_slate_de")
    if btype == "school" or btype == "sports_hall":
        return (["plaster_warm_de", "plaster_cream_de", "PlasterOchreDE"][idx % 3]), "flat", "roof_slate_de"
    # Cycle 6: richer Kassel residential plaster palette diversity (zero extra vertices)
    if btype in ("house", "apartments", "residential", "terrace", "semidetached_house", "detached", ""):
        alt_pal = ["plaster_cream_de", "PlasterOchreDE", "PlasterSageDE", "plaster_warm_de",
                   "PlasterRoseDE", "SandstoneBuffDE", "plaster_grey_de", "PlasterOchreDE", "plaster_cream_de"]
        if (idx % 5) == 0 or (idx % 7) == 3:
            wall = alt_pal[idx % len(alt_pal)]
            if "flat" in rshp or h < 4.6:
                return wall, "flat", "concrete_conc"
            if "hip" in rshp and h < 18.0:
                return wall, "hip", ("roof_slate_de" if idx % 2 == 0 else "roof_clay_de")
            return wall, "gable", ("roof_clay_de" if idx % 3 != 0 else "roof_slate_de")
    if "brick" in mat or "red" in wall_col or "roof_clay" in rcol:
        wall = ["brick_red_de", "brick_sand_de", "PlasterRoseDE"][idx % 3]
    elif "stone" in mat:
        wall = "SandstoneBuffDE"
    else:
        wall = WALL_MATS[idx % len(WALL_MATS)]
    if "flat" in rshp or h < 4.6:
        return wall, "flat", "concrete_conc"
    if "hip" in rshp and h < 18.0:
        return wall, "hip", ("roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else "roof_clay_de")
    return wall, "gable", ("roof_clay_de" if idx % 4 != 0 else "roof_slate_de")


def build_rect_building(scene, bld, fp, idx, block_id, shop_cfg=None, hero=False, sign_list=None):
    """Rect footprint BuildingHandle + our light 4-sided window emitter; returns info dict."""
    area = poly_area(fp)
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    btype = (bld.get("building_type") or "").lower()
    wall_mat, roof, roof_mat = pick_wall_roof(bld, idx)
    roof_allow = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    if area < 40.0:
        floors = 1
    else:
        floors = max(1, min(12, int(round(wall_h / 3.15))))
        if h_total > 14.0 and area > 400.0:
            floors = max(1, min(10, int(round((h_total - 1.15) / 3.3))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = f"{block_id}_b{idx:03d}"
    try:
        bh = scene.add_building(
            footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
            roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
            plinth_h=0.65, mask=False, collider=True, name=bname,
        )
    except Exception as exc:
        print(f"  [WARN] add_building {bld.get('id')}: {exc}", flush=True)
        return None
    n_edges = bh.n_edges
    edge_lens = [(i, bh.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0] if edge_lens else 0
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    y_base = bh.plinth_top_y
    y_eave = bh.eave_y
    fl_h = bh.floor_h

    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        if area < 32.0 and btype in ("garage", "garages", "hut", "roof", "shed", "carport"):
            continue
        is_main = (ei == main_edge)
        # Cycle 3/4 vertex budget: keep main + 2nd face windows on non-hero buildings; restore 1 top-floor window
        # on secondary faces of larger houses (>=150 m2) so corridor side facades never look blank
        if not hero and not is_main and ei != second_edge and area < 170.0:
            continue
        shop_here = is_main and (shop_cfg is not None) and L >= 7.0
        if shop_here:
            sw = min(L - 0.9, max(6.0, min(18.0, L * 0.62)))
            gh = min(3.45, fl_h + 0.05)
            emit_shopfront(scene, fr, L * 0.5, sw, y_base, gh,
                           sign_mat=shop_cfg.get("sign_mat"), sign_h=shop_cfg.get("sign_h", 0.78),
                           awning_mat=shop_cfg.get("awning_mat"))
        start_fl = 1 if shop_here else 0
        if floors <= start_fl:
            continue
        if hero:
            wf = min(floors, 3 if is_main else 2)
        else:
            wf = min(floors, 2 if is_main else 1)
        margin = min(0.95, L * 0.12)
        usable = max(0.8, L - 2.0 * margin)
        bay_w_t = 6.8 if is_main else 8.5
        bays = max(1, min(4 if is_main else 3, int(round(usable / bay_w_t)))) if hero else max(1, min(2 if is_main else 1, int(round(usable / bay_w_t))))
        if not hero and L < 11.0:
            bays = min(bays, 2 if is_main else 1)
        bw = usable / bays
        ww = min(1.55 if is_main else 1.35, bw * 0.56)
        wh = max(0.95, min(1.55, fl_h - 1.05))
        # Cycle 4: on secondary faces of >=170 m2 buildings, emit 1 top-floor window instead of bottom floor
        fl_list = list(range(start_fl, min(floors, start_fl + wf)))
        if (not hero) and (not is_main) and (ei != second_edge) and floors > start_fl:
            fl_list = [floors - 1]
        for fl in fl_list:
            fy0 = y_base + fl * fl_h
            cy = fy0 + fl_h * 0.54
            wy0 = cy - wh * 0.5
            wy1 = wy0 + wh
            if wy1 > y_eave - 0.22:
                wy1 = y_eave - 0.22
                wy0 = wy1 - wh
            if wy1 - wy0 < 0.55:
                continue
            for b in range(bays):
                uc = margin + (b + 0.5) * bw
                framed = hero or (is_main and fl == start_fl)
                sill = hero or (is_main and fl == start_fl and idx % 3 == 0)
                emit_window(scene, fr, uc, wy0, ww, wy1 - wy0, frame_mat, framed=framed, with_sill=sill)

    # Cycle 2/6 residential detail: balconies (~17% of multi-floor apartments, one upper floor) + roof dormers (~22%)
    if not hero and area >= 80.0 and floors >= 2 and (idx % 12 in (1, 7)):
        fr_m = bh.faces[str(main_edge)]
        Lm = fr_m["L"]
        if Lm >= 8.0:
            p0x, p0z = fr_m["p0"]
            ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
            bu = min(Lm - 1.6, max(2.2, Lm * (0.55 if idx % 16 == 1 else 0.37)))
            bw_bal = min(2.7, max(1.9, Lm * 0.22))
            depth_b = 1.10

            def bpt(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            for fl_b in (min(floors - 1, 2),):
                by0 = y_base + fl_b * fl_h + 0.05
                by1 = by0 + 1.02
                u0b, u1b = bu - bw_bal * 0.5, bu + bw_bal * 0.5
                # balcony slab (top + bottom + front fascia)
                _quad(scene, bpt(u0b, by0, 0.02), bpt(u1b, by0, 0.02), bpt(u1b, by0, depth_b), bpt(u0b, by0, depth_b),
                      "BalconyParapetDE", uv_scale=2.0, expected_n=(0, -1, 0))
                _quad(scene, bpt(u0b, by0 + 0.16, 0.02), bpt(u1b, by0 + 0.16, 0.02), bpt(u1b, by0 + 0.16, depth_b), bpt(u0b, by0 + 0.16, depth_b),
                      "BalconyParapetDE", uv_scale=2.0, expected_n=(0, 1, 0))
                _quad(scene, bpt(u0b, by0, depth_b), bpt(u1b, by0, depth_b), bpt(u1b, by1, depth_b), bpt(u0b, by1, depth_b),
                      "BalconyParapetDE", uv_scale=2.0, expected_n=(nx, 0, nz))
                # side parapets
                for ue, sgn_u in ((u0b, -1.0), (u1b, 1.0)):
                    _quad(scene, bpt(ue, by0 + 0.16, 0.02), bpt(ue, by0 + 0.16, depth_b), bpt(ue, by1, depth_b), bpt(ue, by1, 0.02),
                          "BalconyParapetDE", uv_scale=2.0, expected_n=(ux * sgn_u, 0, uz * sgn_u))
                # top handrail dark metal strip
                _quad(scene, bpt(u0b, by1, depth_b + 0.015), bpt(u1b, by1, depth_b + 0.015), bpt(u1b, by1 + 0.06, depth_b + 0.015), bpt(u0b, by1 + 0.06, depth_b + 0.015),
                      "DarkMetalFrameDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    # Roof clutter (HVAC / chimney / dormer)
    if area >= 140.0 and btype not in ("garage", "garages", "hut"):
        fx = [p[0] for p in fp]
        fz = [p[1] for p in fp]
        cx = 0.5 * (min(fx) + max(fx))
        cz = 0.5 * (min(fz) + max(fz))
        if roof == "flat":
            if hero or idx % 3 == 0:
                _box(scene, cx - 1.5, cx + 1.5, bh.eave_y + 0.10, bh.eave_y + 1.35, cz - 1.1, cz + 1.1, "DezHvacGreyDE", 2.0)
        elif roof in ("gable", "hip"):
            if hero or idx % 3 == 0:
                y_top = bh.eave_y + bh.roof_h * 0.55
                _box(scene, cx - 0.38, cx + 0.38, y_top - 1.0, y_top + 1.1, cz - 0.38, cz + 0.38, "brick_red_de", 2.0)
            # Cycle 2/6 roof dormer on ~22% of gabled roofs
            if roof == "gable" and not hero and area >= 90.0 and (idx % 9 in (2, 6)):
                fr_m = bh.faces[str(main_edge)]
                p0x, p0z = fr_m["p0"]
                ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
                dm_u = 0.5 * fr_m["L"]
                dx0 = p0x + ux * dm_u
                dz0 = p0z + uz * dm_u
                # Dormer box protruding from roof mid-slope
                dy0 = bh.eave_y + 0.15
                dy1 = bh.eave_y + min(2.05, bh.roof_h * 0.86)
                hw_d = 0.85
                d_in, d_out = -0.35, 0.80
                corners = [
                    (dx0 - ux * hw_d, dz0 - uz * hw_d),
                    (dx0 + ux * hw_d, dz0 + uz * hw_d),
                ]
                pL = corners[0]
                pR = corners[1]
                # Dormer front face + window
                fw0 = (pL[0] + nx * d_out, dy0, pL[1] + nz * d_out)
                fw1 = (pR[0] + nx * d_out, dy0, pR[1] + nz * d_out)
                fw2 = (pR[0] + nx * d_out, dy1, pR[1] + nz * d_out)
                fw3 = (pL[0] + nx * d_out, dy1, pL[1] + nz * d_out)
                _quad(scene, fw0, fw1, fw2, fw3, wall_mat, uv_scale=2.5, expected_n=(nx, 0, nz))
                bw0 = (pL[0] + nx * (d_out + 0.03), dy0 + 0.30, pL[1] + nz * (d_out + 0.03))
                bw1 = (pR[0] + nx * (d_out + 0.03), dy0 + 0.30, pR[1] + nz * (d_out + 0.03))
                bw2 = (pR[0] + nx * (d_out + 0.03), dy1 - 0.22, pR[1] + nz * (d_out + 0.03))
                bw3 = (pL[0] + nx * (d_out + 0.03), dy1 - 0.22, pL[1] + nz * (d_out + 0.03))
                _quad(scene, bw0, bw1, bw2, bw3, "DormerWindowDE", uv_scale=2.0, expected_n=(nx, 0, nz))
                # Dormer side cheeks + flat/angled roof cap
                _quad(scene, fw3, fw2, (pR[0] - nx * 0.4, dy1, pR[1] - nz * 0.4), (pL[0] - nx * 0.4, dy1, pL[1] - nz * 0.4),
                      roof_mat, uv_scale=2.0, expected_n=(0, 1, 0))
                _quad(scene, (pL[0] + nx * d_out, dy0, pL[1] + nz * d_out), (pL[0] - nx * 0.4, dy0, pL[1] - nz * 0.4),
                      (pL[0] - nx * 0.4, dy1, pL[1] - nz * 0.4), fw3, wall_mat, uv_scale=2.0, expected_n=(-ux, 0, -uz))
                _quad(scene, (pR[0] + nx * d_out, dy0, pR[1] + nz * d_out), (pR[0] - nx * 0.4, dy0, pR[1] - nz * 0.4),
                      (pR[0] - nx * 0.4, dy1, pR[1] - nz * 0.4), fw2, wall_mat, uv_scale=2.0, expected_n=(ux, 0, uz))
    bh.flush_faces()
    return {"bh": bh, "cx": 0.5 * (min(p[0] for p in fp) + max(p[0] for p in fp)),
            "cz": 0.5 * (min(p[1] for p in fp) + max(p[1] for p in fp)),
            "gmin": bh.ground_y_min, "y_eave": bh.eave_y, "h_total": h_total,
            "main_edge": main_edge, "floors": floors, "floor_h": bh.floor_h, "plinth_top": y_base, "fp": fp}


# ==============================================================================
# DEZ Einkaufszentrum bespoke mall architecture
# ==============================================================================
DEZ_WINGS = [
    ("dez_wing_west", 5016.0, 5064.0, -4052.0, -3898.0),
    ("dez_wing_main", 5016.0, 5208.0, -3898.0, -3794.0),
    ("dez_wing_east", 5152.0, 5212.0, -4004.0, -3898.0),
]


def add_dez_wing(scene, x0, x1, z0, z1, name, wall_h=9.9, parapet_h=0.62, style="cream"):
    gs = [float(scene.ground_y(x, z)) for x in (x0, (x0 + x1) * 0.5, x1) for z in (z0, (z0 + z1) * 0.5, z1)]
    gmin, gmax = min(gs), max(gs)
    base = gmin - 1.6
    is_east = (style == "east")
    wall_h_eff = 8.75 if is_east else wall_h
    y_wall = gmax + wall_h_eff
    y_par = y_wall + parapet_h
    cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
    shell_mat = "DezPanelGraphiteDE" if is_east else "DezPanelCreamDE"
    trim_mat = "DezPanelDarkDE" if is_east else "DezPanelLightDE"
    roof_mat = "DezPanelDarkDE" if is_east else "DezRoofBrightDE"
    # Main shell
    _box(scene, x0, x1, base, y_wall, z0, z1, shell_mat, 4.0, skip_bottom=True)
    # Overhanging top cornice / cladding band
    _box(scene, x0 - 0.14, x1 + 0.14, y_wall - 0.44, y_wall, z0 - 0.14, z1 + 0.14, trim_mat, 3.0, skip_bottom=True)
    # Parapet rim boxes
    p_t = 0.50 if not is_east else 0.45
    par_h = parapet_h + (0.18 if not is_east else 0.0)
    y_par = y_wall + par_h
    _box(scene, x0, x1, y_wall, y_par, z0, z0 + p_t, trim_mat, 2.5, skip_bottom=True)
    _box(scene, x0, x1, y_wall, y_par, z1 - p_t, z1, trim_mat, 2.5, skip_bottom=True)
    _box(scene, x0, x0 + p_t, y_wall, y_par, z0, z1, trim_mat, 2.5, skip_bottom=True)
    _box(scene, x1 - p_t, x1, y_wall, y_par, z0, z1, trim_mat, 2.5, skip_bottom=True)
    # Roof deck (dark metal/bitumen membrane on east wing per DOP20, bright gravel/zones on main/west)
    ry = y_wall + 0.16
    _quad(scene, (x0 + 0.45, ry, z1 - 0.45), (x1 - 0.45, ry, z1 - 0.45),
          (x1 - 0.45, ry, z0 + 0.45), (x0 + 0.45, ry, z0 + 0.45),
          roof_mat, uv_scale=6.0, expected_n=(0, 1, 0))
    if not is_east:
        # Cycle 4: macro roof zoning + dark perimeter shadow frame + service bands so roof reads clearly from 45 deg overview
        bw = 1.65
        ry2 = ry + 0.018
        # dark charcoal perimeter band inside parapet
        _quad(scene, (x0 + 0.45, ry2, z1 - 0.45), (x1 - 0.45, ry2, z1 - 0.45), (x1 - 0.45, ry2, z1 - 0.45 - bw), (x0 + 0.45, ry2, z1 - 0.45 - bw), "DezRoofGravelDE", 4.0, expected_n=(0, 1, 0))
        _quad(scene, (x0 + 0.45, ry2, z0 + 0.45 + bw), (x1 - 0.45, ry2, z0 + 0.45 + bw), (x1 - 0.45, ry2, z0 + 0.45), (x0 + 0.45, ry2, z0 + 0.45), "DezRoofGravelDE", 4.0, expected_n=(0, 1, 0))
        _quad(scene, (x0 + 0.45 + bw, ry2, z1 - 0.45 - bw), (x0 + 0.45, ry2, z1 - 0.45 - bw), (x0 + 0.45, ry2, z0 + 0.45 + bw), (x0 + 0.45 + bw, ry2, z0 + 0.45 + bw), "DezRoofGravelDE", 4.0, expected_n=(0, 1, 0))
        _quad(scene, (x1 - 0.45, ry2, z1 - 0.45 - bw), (x1 - 0.45 - bw, ry2, z1 - 0.45 - bw), (x1 - 0.45 - bw, ry2, z0 + 0.45 + bw), (x1 - 0.45, ry2, z0 + 0.45 + bw), "DezRoofGravelDE", 4.0, expected_n=(0, 1, 0))
        # mid-tone membrane panels along roof edges to break the flat white field
        if (x1 - x0) > (z1 - z0):
            # main wing (sx >> sz): longitudinal mid-grey membrane strips along north & south margins
            for z_b, z_e in ((z0 + 0.45 + bw, z0 + 0.45 + bw + 9.0), (z1 - 0.45 - bw - 9.0, z1 - 0.45 - bw)):
                _quad(scene, (x0 + 0.45 + bw + 1.0, ry2, z_e), (x1 - 0.45 - bw - 1.0, ry2, z_e),
                      (x1 - 0.45 - bw - 1.0, ry2, z_b), (x0 + 0.45 + bw + 1.0, ry2, z_b),
                      "DezRoofZoneDE", 5.0, expected_n=(0, 1, 0))
        else:
            # west wing (sz >> sx): longitudinal mid-grey membrane strips along west & east margins
            for x_b, x_e in ((x0 + 0.45 + bw, x0 + 0.45 + bw + 8.5), (x1 - 0.45 - bw - 8.5, x1 - 0.45 - bw)):
                _quad(scene, (x_e, ry2, z1 - 0.45 - bw - 1.0), (x_e, ry2, z0 + 0.45 + bw + 1.0),
                      (x_b, ry2, z0 + 0.45 + bw + 1.0), (x_b, ry2, z1 - 0.45 - bw - 1.0),
                      "DezRoofZoneDE", 5.0, expected_n=(0, 1, 0))
    else:
        # East wing graphite roof: light maintenance walkway + roof access hatch + parapet edge highlight
        ry2 = ry + 0.02
        _quad(scene, (cx - 1.2, ry2, z1 - 1.2), (cx + 1.2, ry2, z1 - 1.2), (cx + 1.2, ry2, z0 + 1.2), (cx - 1.2, ry2, z0 + 1.2),
              "DezHvacGreyDE", 3.0, expected_n=(0, 1, 0))
        _box(scene, x0 + 4.0, x0 + 8.2, ry, ry + 1.35, z1 - 7.2, z1 - 3.4, "DezHvacGreyDE", 2.2)
        _box(scene, x0 + 3.8, x0 + 8.4, ry + 1.35, ry + 1.52, z1 - 7.5, z1 - 3.1, "DezPanelGraphiteDE", 2.2)
    scene.register_collision_box(name, "building", cx, cz, x1 - x0, z1 - z0, 0.0, gmin, y_par - gmin)
    return {"x0": x0, "x1": x1, "z0": z0, "z1": z1, "gmin": gmin, "gmax": gmax, "y_wall": y_wall, "y_par": y_par,
            "roof_y": ry, "style": style}


def add_dez_facade(scene, p0, p1, nx, nz, gmin, y_wall, accent_red=False, bay_w=4.8, style="cream", pilasters=True):
    """Detailed DEZ ribbon facade: deep charcoal arcade base, dark shopfront bays, canopy band, upper glazing, pilasters."""
    x0, z0 = p0
    x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    ux, uz = dx / L, dz / L
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    is_east = (style == "east")

    def pt(u, y, d):
        return (x0 + ux * u + nx * d, y, z0 + uz * u + nz * d)

    y0 = gmin
    # 1) Deep charcoal arcade plinth belt (0.95 m tall, projecting 0.10 m)
    _quad(scene, pt(0.0, y0 - 0.30, 0.10), pt(L, y0 - 0.30, 0.10), pt(L, y0 + 0.95, 0.10), pt(0.0, y0 + 0.95, 0.10),
          "DezPanelDarkDE", uv_scale=3.0, expected_n=(nx, 0, nz))
    _quad(scene, pt(0.0, y0 + 0.95, 0.10), pt(L, y0 + 0.95, 0.10), pt(L, y0 + 0.95, 0.02), pt(0.0, y0 + 0.95, 0.02),
          "DezPanelDarkDE", uv_scale=2.0, expected_n=(0, 1, 0))
    nb = max(1, int(round(L / bay_w)))
    bw = L / nb

    if is_east:
        # East wing: darker graphite/anthracite industrial cladding, loading docks, louver bays, minimal glazing
        gy0, gy1 = y0 + 1.05, y0 + 3.95
        for k in range(nb):
            a = k * bw + 0.18
            b = (k + 1) * bw - 0.18
            if k % 2 == 0 and bw >= 3.0:
                # Loading dock / steel roller shutter bay
                _quad(scene, pt(a, gy0, 0.055), pt(b, gy0, 0.055), pt(b, gy1, 0.055), pt(a, gy1, 0.055),
                      "GarageDoorSteelDE", expected_n=(nx, 0, nz))
                _quad(scene, pt(a - 0.06, gy0, 0.10), pt(a + 0.06, gy0, 0.10), pt(a + 0.06, gy1 + 0.12, 0.10), pt(a - 0.06, gy1 + 0.12, 0.10),
                      "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
                _quad(scene, pt(b - 0.06, gy0, 0.10), pt(b + 0.06, gy0, 0.10), pt(b + 0.06, gy1 + 0.12, 0.10), pt(b - 0.06, gy1 + 0.12, 0.10),
                      "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
            else:
                # Dark metal vent louver panel
                _quad(scene, pt(a + 0.25, gy0 + 0.55, 0.055), pt(b - 0.25, gy0 + 0.55, 0.055),
                      pt(b - 0.25, gy1 - 0.35, 0.055), pt(a + 0.25, gy1 - 0.35, 0.055),
                      "DezPanelDarkDE", expected_n=(nx, 0, nz))
                for lv in range(3):
                    ly = gy0 + 0.85 + lv * 0.72
                    _quad(scene, pt(a + 0.22, ly, 0.085), pt(b - 0.22, ly, 0.085),
                          pt(b - 0.22, ly + 0.14, 0.085), pt(a + 0.22, ly + 0.14, 0.085),
                          "DezHvacGreyDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        # Service loading dock canopy over east central bays
        can_y0, can_y1 = y0 + 4.25, y0 + 4.55
        _quad(scene, pt(0.0, can_y0, 0.02), pt(L, can_y0, 0.02), pt(L, can_y0, 0.85), pt(0.0, can_y0, 0.85),
              "DezPanelDarkDE", uv_scale=3.0, expected_n=(0, -1, 0))
        _quad(scene, pt(0.0, can_y1, 0.02), pt(L, can_y1, 0.02), pt(L, can_y1, 0.85), pt(0.0, can_y1, 0.85),
              "DezPanelGraphiteDE", uv_scale=3.0, expected_n=(0, 1, 0))
        _quad(scene, pt(0.0, can_y0, 0.85), pt(L, can_y0, 0.85), pt(L, can_y1, 0.85), pt(0.0, can_y1, 0.85),
              "DezPanelGraphiteDE", uv_scale=3.0, expected_n=(nx, 0, nz))
        # Upper small dark ribbon windows (cinema/service offices)
        uy0, uy1 = can_y1 + 0.75, min(y_wall - 1.35, can_y1 + 2.15)
        if uy1 - uy0 > 0.9:
            for k in range(nb):
                if k % 2 == 1:
                    continue
                a, b = k * bw + 0.55, (k + 1) * bw - 0.55
                _quad(scene, pt(a, uy0, 0.06), pt(b, uy0, 0.06), pt(b, uy1, 0.06), pt(a, uy1, 0.06),
                      "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
                _quad(scene, pt(a - 0.07, uy0 - 0.06, 0.095), pt(a + 0.07, uy0 - 0.06, 0.095),
                      pt(a + 0.07, uy1 + 0.06, 0.095), pt(a - 0.07, uy1 + 0.06, 0.095),
                      "DezDarkMetalDE", uv_scale=2.0, expected_n=(nx, 0, nz))
                _quad(scene, pt(b - 0.07, uy0 - 0.06, 0.095), pt(b + 0.07, uy0 - 0.06, 0.095),
                      pt(b + 0.07, uy1 + 0.06, 0.095), pt(b - 0.07, uy1 + 0.06, 0.095),
                      "DezDarkMetalDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        # Subtle thin red brand stripe near top corner only
        if accent_red:
            ry0 = y_wall - 0.95
            _quad(scene, pt(0.0, ry0, 0.065), pt(L, ry0, 0.065), pt(L, ry0 + 0.30, 0.065), pt(0.0, ry0 + 0.30, 0.065),
                  "DezRedBrandDE", uv_scale=2.5, expected_n=(nx, 0, nz))
        return

    # Main / West wing: dark arcade base columns every bay + recessed shopfront glazing + projecting canopy + upper ribbon + pilasters
    gy0, gy1 = y0 + 1.02, y0 + 4.12
    for k in range(nb):
        a = k * bw + 0.34
        b = (k + 1) * bw - 0.34
        # Dark recessed arcade back-panel
        _quad(scene, pt(k * bw, gy0 - 0.02, 0.03), pt((k + 1) * bw, gy0 - 0.02, 0.03),
              pt((k + 1) * bw, gy1 + 0.10, 0.03), pt(k * bw, gy1 + 0.10, 0.03),
              "DezPanelDarkDE", uv_scale=3.0, expected_n=(nx, 0, nz))
        # Shopfront glass pane
        _quad(scene, pt(a, gy0, 0.08), pt(b, gy0, 0.08), pt(b, gy1, 0.08), pt(a, gy1, 0.08),
              "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Arcade pier column at bay boundary (deep charcoal, 0.45 m wide)
        mu = k * bw
        _quad(scene, pt(mu - 0.22, gy0 - 0.05, 0.20), pt(mu + 0.22, gy0 - 0.05, 0.20),
              pt(mu + 0.22, gy1 + 0.22, 0.20), pt(mu - 0.22, gy1 + 0.22, 0.20),
              "DezPanelDarkDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    _quad(scene, pt(L - 0.22, gy0 - 0.05, 0.20), pt(L + 0.22, gy0 - 0.05, 0.20),
          pt(L + 0.22, gy1 + 0.22, 0.20), pt(L - 0.22, gy1 + 0.22, 0.20),
          "DezPanelDarkDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    # Horizontal transom line mid glass
    _quad(scene, pt(0.0, gy0 + 1.60, 0.11), pt(L, gy0 + 1.60, 0.11), pt(L, gy0 + 1.74, 0.11), pt(0.0, gy0 + 1.74, 0.11),
          "DezMullionAluDE", uv_scale=2.5, expected_n=(nx, 0, nz))
    # Dark lintel band
    _quad(scene, pt(0.0, gy1 + 0.04, 0.10), pt(L, gy1 + 0.04, 0.10), pt(L, gy1 + 0.50, 0.10), pt(0.0, gy1 + 0.50, 0.10),
          "DezPanelDarkDE", uv_scale=2.5, expected_n=(nx, 0, nz))
    # Projecting canopy slab band (top, bottom, front fascia + red underside accent)
    can_y0 = gy1 + 0.50
    can_y1 = can_y0 + 0.38
    d_out = 0.78
    _quad(scene, pt(0.0, can_y0, 0.02), pt(L, can_y0, 0.02), pt(L, can_y0, d_out), pt(0.0, can_y0, d_out),
          "DezPanelDarkDE", uv_scale=3.0, expected_n=(0, -1, 0))
    _quad(scene, pt(0.0, can_y1, 0.02), pt(L, can_y1, 0.02), pt(L, can_y1, d_out), pt(0.0, can_y1, d_out),
          "DezPanelLightDE", uv_scale=3.0, expected_n=(0, 1, 0))
    _quad(scene, pt(0.0, can_y0, d_out), pt(L, can_y0, d_out), pt(L, can_y1, d_out), pt(0.0, can_y1, d_out),
          "DezPanelLightDE", uv_scale=3.0, expected_n=(nx, 0, nz))
    # Upper glazed ribbon band (multi-bay aluminum curtain strip)
    uy0, uy1 = can_y1 + 0.62, min(y_wall - 1.75, can_y1 + 3.10)
    if uy1 - uy0 > 1.0:
        for k in range(nb):
            a = k * bw + 0.26
            b = (k + 1) * bw - 0.26
            _quad(scene, pt(a, uy0, 0.06), pt(b, uy0, 0.06), pt(b, uy1, 0.06), pt(a, uy1, 0.06),
                  "THA7WindowAtlasDE", expected_n=(nx, 0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
            mu = k * bw
            # Vertical aluminum mullion (single merged strip to save bytes)
            _quad(scene, pt(mu - 0.10, uy0 - 0.05, 0.145), pt(mu + 0.10, uy0 - 0.05, 0.145),
                  pt(mu + 0.10, uy1 + 0.05, 0.145), pt(mu - 0.10, uy1 + 0.05, 0.145),
                  "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        _quad(scene, pt(L - 0.05, uy0 - 0.05, 0.155), pt(L + 0.05, uy0 - 0.05, 0.155),
              pt(L + 0.05, uy1 + 0.05, 0.155), pt(L - 0.05, uy1 + 0.05, 0.155),
              "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        # Horizontal transom across ribbon
        _quad(scene, pt(0.0, 0.5 * (uy0 + uy1) - 0.06, 0.10), pt(L, 0.5 * (uy0 + uy1) - 0.06, 0.10),
              pt(L, 0.5 * (uy0 + uy1) + 0.06, 0.10), pt(0.0, 0.5 * (uy0 + uy1) + 0.06, 0.10),
              "DezMullionAluDE", uv_scale=2.5, expected_n=(nx, 0, nz))
        # Dark shadow reveals above & below window ribbon
        _quad(scene, pt(0.0, uy0 - 0.20, 0.055), pt(L, uy0 - 0.20, 0.055), pt(L, uy0 - 0.07, 0.055), pt(0.0, uy0 - 0.07, 0.055),
              "DezDarkMetalDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        _quad(scene, pt(0.0, uy1 + 0.07, 0.055), pt(L, uy1 + 0.07, 0.055), pt(L, uy1 + 0.20, 0.055), pt(0.0, uy1 + 0.20, 0.055),
              "DezDarkMetalDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    # Architectural pilasters breaking long cream cladding spans
    if pilasters and L >= 16.0:
        npil = max(2, min(10, int(round(L / 14.0))))
        for k in range(npil + 1):
            pu = min(L, max(0.0, k * L / npil))
            _quad(scene, pt(pu - 0.42, gy0, 0.12), pt(pu + 0.42, gy0, 0.12),
                  pt(pu + 0.42, y_wall - 0.44, 0.12), pt(pu - 0.42, y_wall - 0.44, 0.12),
                  "DezPanelLightDE", uv_scale=3.0, expected_n=(nx, 0, nz))
    # Red brand accent band near parapet
    if accent_red:
        ry0 = y_wall - 1.38
        _quad(scene, pt(0.0, ry0, 0.08), pt(L, ry0, 0.08), pt(L, ry0 + 0.48, 0.08), pt(0.0, ry0 + 0.48, 0.08),
              "DezRedBrandDE", uv_scale=2.5, expected_n=(nx, 0, nz))


def add_dez_portal(scene, fx, fz, nx, nz, width, sign_mat, canopy_depth=2.4, height=5.35):
    """Projecting glazed entrance portal + canopy + columns + fascia sign on a DEZ facade."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    g = max(float(scene.ground_y(fx, fz)), float(scene.ground_y(fx + nx * canopy_depth, fz + nz * canopy_depth)))
    top_y = g + height
    # Canopy slab
    hw = width * 0.5 + 0.12
    x_a = fx - tx * hw
    z_a = fz - tz * hw
    x_b = fx + tx * hw
    z_b = fz + tz * hw
    x_c = x_b + nx * canopy_depth
    z_c = z_b + nz * canopy_depth
    x_d = x_a + nx * canopy_depth
    z_d = z_a + nz * canopy_depth
    _quad(scene, (x_a, top_y, z_a), (x_b, top_y, z_b), (x_c, top_y, z_c), (x_d, top_y, z_d),
          "DezPanelLightDE", uv_scale=3.0, expected_n=(0, 1, 0))
    _quad(scene, (x_a, top_y - 0.34, z_a), (x_b, top_y - 0.34, z_b), (x_c, top_y - 0.34, z_c), (x_d, top_y - 0.34, z_d),
          "DezPanelLightDE", uv_scale=3.0, expected_n=(0, -1, 0))
    # Red canopy fascia band
    _quad(scene, (x_d, top_y - 0.34, z_d), (x_c, top_y - 0.34, z_c), (x_c, top_y, z_c), (x_d, top_y, z_d),
          "DezRedBrandDE", uv_scale=2.5, expected_n=(nx, 0, nz))
    _quad(scene, (x_a, top_y - 0.34, z_a), (x_d, top_y - 0.34, z_d), (x_d, top_y, z_d), (x_a, top_y, z_a),
          "DezRedBrandDE", uv_scale=2.5, expected_n=(-tx, 0, -tz))
    _quad(scene, (x_c, top_y - 0.34, z_c), (x_b, top_y - 0.34, z_b), (x_b, top_y, z_b), (x_c, top_y, z_c),
          "DezRedBrandDE", uv_scale=2.5, expected_n=(tx, 0, tz))
    # Glass side vestibule walls (two side panes between facade and front columns)
    for (sx, sz, sgn) in ((x_d, z_d, 1.0), (x_c, z_c, -1.0)):
        px0 = fx - tx * hw + nx * 0.02
        pz0 = fz - tz * hw + nz * 0.02
        # glass wall along depth on each side
        g_a = (fx + sgn * tx * (width * 0.5) + nx * 0.05, g + 0.08, fz + sgn * tz * (width * 0.5) + nz * 0.05)
        g_b = (fx + sgn * tx * (width * 0.5) + nx * canopy_depth, g + 0.08, fz + sgn * tz * (width * 0.5) + nz * canopy_depth)
        g_c = (g_b[0], top_y - 0.34, g_b[2])
        g_d = (g_a[0], top_y - 0.34, g_a[2])
        _quad(scene, g_a, g_b, g_c, g_d, "THA7WindowAtlasDE", expected_n=(sgn * tx, 0, sgn * tz), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Support columns at canopy outer corners
    for sgn in (-1.0, 1.0):
        px = fx + nx * (canopy_depth - 0.26) + tx * sgn * (width * 0.5)
        pz = fz + nz * (canopy_depth - 0.26) + tz * sgn * (width * 0.5)
        _cyl(scene, px, pz, g - 0.6, top_y - 0.34, 0.16, "DezMullionAluDE", segs=8)
    # Big fascia sign above canopy
    sw = min(width * 0.82, 12.5)
    sh = 1.55
    _fascia(scene, fx + nx * (canopy_depth * 0.42), top_y + 1.15, fz + nz * (canopy_depth * 0.42), nx, nz, sw, sh, sign_mat, depth=0.30)


def add_dez_rotunda(scene, cx, cz, r=4.1):
    """Tall integrated glazed entrance atrium rotunda + curved entrance canopy on DEZ south facade."""
    fsb = scene.fsb

    def circle_clear(x, z, rad, pad=0.35):
        for rr, nn in ((0.0, 1), (rad * 0.55, 12), (rad, 24)):
            for k in range(nn):
                a = math.tau * k / max(1, nn)
                if fsb.has_asphalt_pad(x + rr * math.cos(a), z + rr * math.sin(a), pad=pad):
                    return False
        return True

    selected = None
    for (tx, tz) in ((cx, cz), (cx, cz + 1.2), (cx, cz + 2.0), (cx - 2.0, cz + 1.2), (cx + 2.0, cz + 1.2)):
        if circle_clear(tx, tz, r + 0.45, pad=0.35):
            selected = (tx, tz)
            break
    if selected is None:
        print("  [WARN] DEZ rotunda could not find clear circle; skipping", flush=True)
        return None
    cx, cz = selected
    g = float(scene.ground_y(cx, cz))
    segs = 20
    base_y = g - 0.6
    wall_top = g + 8.25
    # circular charcoal plinth drum + step ring
    _cyl(scene, cx, cz, base_y, g + 0.30, r + 0.28, "DezPanelDarkDE", segs=segs, cap_top=True)
    _cyl(scene, cx, cz, g + 0.30, g + 0.95, r + 0.16, "DezPanelWarmDE", segs=segs, cap_top=True)
    # tall glass curtain drum
    ring_b, ring_m, ring_t = [], [], []
    for k in range(segs):
        a = math.tau * k / segs
        ring_b.append((cx + math.cos(a) * r, g + 0.95, cz + math.sin(a) * r))
        ring_m.append((cx + math.cos(a) * r, g + 4.55, cz + math.sin(a) * r))
        ring_t.append((cx + math.cos(a) * r, wall_top, cz + math.sin(a) * r))
    for k in range(segs):
        a0 = math.tau * k / segs
        a1 = math.tau * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        en = (math.cos(am), 0.0, math.sin(am))
        _quad(scene, ring_b[k], ring_b[(k + 1) % segs], ring_m[(k + 1) % segs], ring_m[k],
              "THA7WindowAtlasDE", expected_n=en, uv_rect=(0.05, 0.05, 0.45, 0.95))
        _quad(scene, ring_m[k], ring_m[(k + 1) % segs], ring_t[(k + 1) % segs], ring_t[k],
              "THA7WindowAtlasDE", expected_n=en, uv_rect=(0.05, 0.05, 0.45, 0.95))
        # vertical aluminum mullion at vertex
        mx = cx + math.cos(a0) * (r + 0.06)
        mz = cz + math.sin(a0) * (r + 0.06)
        _cyl(scene, mx, mz, g + 0.95, wall_top, 0.085, "DezMullionAluDE", segs=6)
    # horizontal transom rings at mid height and floor spandrel band
    for y_ring, h_ring, rmat_ in ((g + 4.55, 0.22, "DezMullionAluDE"), (g + 4.50, 0.42, "DezDarkMetalDE")):
        for k in range(segs):
            a0 = math.tau * k / segs
            a1 = math.tau * (k + 1) / segs
            am = 0.5 * (a0 + a1)
            en = (math.cos(am), 0.0, math.sin(am))
            rr = r + 0.09
            p0 = (cx + math.cos(a0) * rr, y_ring - h_ring * 0.5, cz + math.sin(a0) * rr)
            p1 = (cx + math.cos(a1) * rr, y_ring - h_ring * 0.5, cz + math.sin(a1) * rr)
            p2 = (p1[0], y_ring + h_ring * 0.5, p1[2])
            p3 = (p0[0], y_ring + h_ring * 0.5, p0[2])
            _quad(scene, p0, p1, p2, p3, rmat_, uv_scale=2.0, expected_n=en)
    # Roof drum, bold red brand ring & glazed ribbed skylight cone
    _cyl(scene, cx, cz, wall_top - 0.12, wall_top + 0.72, r + 0.32, "DezRedBrandDE", segs=segs, cap_top=False)
    _cyl(scene, cx, cz, wall_top + 0.72, wall_top + 1.18, r + 0.46, "DezPanelLightDE", segs=segs, cap_top=True)
    apex_y = wall_top + 3.45
    apex = (cx, apex_y, cz)
    rr = r + 0.34
    for k in range(segs):
        a0 = math.tau * k / segs
        a1 = math.tau * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        p0 = (cx + math.cos(a0) * rr, wall_top + 1.18, cz + math.sin(a0) * rr)
        p1 = (cx + math.cos(a1) * rr, wall_top + 1.18, cz + math.sin(a1) * rr)
        en = (math.cos(am) * 0.72, 0.78, math.sin(am) * 0.72)
        _quad(scene, p0, p1, apex, apex, "DezGlassSkyDE", uv_scale=3.0, expected_n=en)
        # radial aluminum skylight rib
        rm_p0 = (cx + math.cos(a0) * (rr + 0.04), wall_top + 1.20, cz + math.sin(a0) * (rr + 0.04))
        rm_p1 = (cx + math.cos(a0) * 0.35, apex_y + 0.05, cz + math.sin(a0) * 0.35)
        _cyl(scene, rm_p0[0], rm_p0[2], rm_p0[1], rm_p1[1], 0.045, "DezMullionAluDE", segs=5, cap_top=False)
    _cyl(scene, cx, cz, apex_y - 0.05, apex_y + 0.72, 0.16, "DezMullionAluDE", segs=8)
    # Curved glass entrance portico/canopy projecting south of atrium drum
    can_r = r + 1.35
    can_y0, can_y1 = g + 4.05, g + 4.38
    can_segs = 8
    for k in range(can_segs):
        a0 = math.pi * (0.12 + 0.76 * k / can_segs)
        a1 = math.pi * (0.12 + 0.76 * (k + 1) / can_segs)
        # South semicircle in +z: angle from +x toward +z
        x0_, z0_ = cx + math.cos(a0) * can_r, cz + math.sin(a0) * can_r
        x1_, z1_ = cx + math.cos(a1) * can_r, cz + math.sin(a1) * can_r
        x0i, z0i = cx + math.cos(a0) * r, cz + math.sin(a0) * r
        x1i, z1i = cx + math.cos(a1) * r, cz + math.sin(a1) * r
        am = 0.5 * (a0 + a1)
        _quad(scene, (x0_, can_y0, z0_), (x1_, can_y0, z1_), (x1i, can_y0, z1i), (x0i, can_y0, z0i),
              "DezPanelLightDE", uv_scale=2.5, expected_n=(0, -1, 0))
        _quad(scene, (x0_, can_y1, z0_), (x1_, can_y1, z1_), (x1i, can_y1, z1i), (x0i, can_y1, z0i),
              "DezPanelLightDE", uv_scale=2.5, expected_n=(0, 1, 0))
        _quad(scene, (x0_, can_y0 + 0.14, z0_), (x1_, can_y0 + 0.14, z1_), (x1_, can_y1, z1_), (x0_, can_y1, z0_),
              "DezRedBrandDE", uv_scale=2.5, expected_n=(math.cos(am), 0, math.sin(am)))
    # Canopy slender columns (supported flush under outer canopy rim)
    for ang in (math.radians(42.0), math.radians(138.0)):
        px = cx + math.cos(ang) * (can_r - 0.38)
        pz = cz + math.sin(ang) * (can_r - 0.38)
        if not fsb.has_asphalt_pad(px, pz, pad=0.2):
            _cyl(scene, px, pz, g - 0.55, can_y0, 0.12, "DezMullionAluDE", segs=8)
    # Big DEZ fascia sign above rotunda canopy
    _fascia(scene, cx, wall_top + 1.55, cz + r + 0.58, 0.0, 1.0, 6.8, 1.95, "SignDezMainDE", depth=0.28)
    scene.register_collision_box("dez_entrance_rotunda", "building", cx, cz, r * 2.0, r * 2.0, 0.0, g, wall_top + 3.4 - g)
    return {"cx": cx, "cz": cz, "r": r, "g": g, "wall_top": wall_top}


def add_dez_south_atrium(scene, cx=5098.0, g_est=153.85):
    """Cycle 3: Wide multi-bay recessed glazed atrium (5 bays, 42 m wide) + entrance doors +
    broad curved glass-and-steel canopy projecting 9.6 m south of the main facade (z=-3794)."""
    fsb = scene.fsb
    x0, x1 = 5078.0, 5120.0
    z_fac = -3794.0
    z_front = -3789.4
    z_mid = -3788.4  # centre entrance bay steps 1m further south
    g = max(float(fsb.hgt_at(x, z)) for x in (x0, x1) for z in (-3794.0, -3789.0, -3784.5))
    base = g - 1.2
    top_y = g + 9.25
    # 1) Paved entrance apron / step plinth (buried skirt)
    _box(scene, x0 - 3.0, x1 + 3.0, base, g + 0.16, -3794.0, -3784.2, "concrete_block_de", 3.0, skip_bottom=True)
    _box(scene, x0 - 3.2, x1 + 3.2, g + 0.16, g + 0.24, -3794.0, -3784.0, "block_warm_de", 2.4, skip_bottom=True)
    # 2) Deep charcoal atrium recess backing wall + ceiling
    _quad(scene, (x0, base, -3793.5), (x1, base, -3793.5), (x1, top_y, -3793.5), (x0, top_y, -3793.5),
          "DezPanelDarkDE", uv_scale=3.0, expected_n=(0, 0, 1))
    # 3) Outer tall wing piers & 4 intermediate bay pilasters (charcoal + light cladding caps)
    bay_x = [x0 + (x1 - x0) * k / 5.0 for k in range(6)]
    for i, px in enumerate(bay_x):
        pw = 0.82 if i in (0, 5) else 0.46
        pz = z_mid if i in (2, 3) else z_front
        _box(scene, px - pw, px + pw, base, top_y, pz - 0.55, pz + 0.18, "DezPanelDarkDE", 2.4, skip_bottom=True)
        _box(scene, px - pw - 0.04, px + pw + 0.04, top_y, top_y + 0.72, pz - 0.58, pz + 0.24, "DezPanelLightDE", 2.6, skip_bottom=True)
    # 4) Recessed 2-story curtain wall in 5 bays: dark reveal + glass + transoms + sub-mullions
    for i in range(5):
        xa = bay_x[i] + 0.58
        xb = bay_x[i + 1] - 0.58
        pz = z_mid if i in (2, 3) else z_front
        # upper glazing (g+3.55..top_y-0.65)
        _quad(scene, (xa - 0.12, g + 3.45, pz - 0.06), (xb + 0.12, g + 3.45, pz - 0.06),
              (xb + 0.12, top_y - 0.55, pz - 0.06), (xa - 0.12, top_y - 0.55, pz - 0.06),
              "DezDarkMetalDE", uv_scale=3.0, expected_n=(0, 0, 1))
        _quad(scene, (xa, g + 3.60, pz), (xb, g + 3.60, pz), (xb, top_y - 0.70, pz), (xa, top_y - 0.70, pz),
              "THA7WindowAtlasDE", expected_n=(0, 0, 1), uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Cycle 4: warm lit interior shop glow band / display bays behind lower curtain glass
        # horizontal warm lit mall concourse frieze (strong warm band visible behind/above shop bays)
        _quad(scene, (xa, g + 3.02, pz + 0.015), (xb, g + 3.02, pz + 0.015), (xb, g + 3.42, pz + 0.015), (xa, g + 3.42, pz + 0.015),
              "DezInteriorWarmDE", uv_scale=2.5, expected_n=(0, 0, 1))
        # warm lit interior shopfront display planes (left/right windows in outer bays)
        if i in (0, 4):
            _quad(scene, (xa + 0.35, g + 0.45, pz + 0.012), (xb - 0.35, g + 0.45, pz + 0.012),
                  (xb - 0.35, g + 2.82, pz + 0.012), (xa + 0.35, g + 2.82, pz + 0.012),
                  "DezInteriorWarmDE", uv_scale=3.0, expected_n=(0, 0, 1))
            # bright shop display counter band + illuminated poster strip
            _quad(scene, (xa + 0.6, g + 1.05, pz + 0.022), (xb - 0.6, g + 1.05, pz + 0.022),
                  (xb - 0.6, g + 1.55, pz + 0.022), (xa + 0.6, g + 1.55, pz + 0.022),
                  "DezInteriorLightDE", uv_scale=2.0, expected_n=(0, 0, 1))
        # lower shopfront glazing (g+0.28..g+3.35) except central door bays doors cut in below
        if i not in (1, 2, 3):
            pass  # replaced by warm lit display planes above for outer bays
        else:
            # side sidelights around central entrance doors (warm backlit mall corridor strips)
            _quad(scene, (xa + 0.18, g + 0.35, pz + 0.02), (xa + 0.50, g + 0.35, pz + 0.02),
                  (xa + 0.50, g + 2.78, pz + 0.02), (xa + 0.18, g + 2.78, pz + 0.02),
                  "DezInteriorWarmDE", uv_scale=2.0, expected_n=(0, 0, 1))
            _quad(scene, (xb - 0.50, g + 0.35, pz + 0.02), (xb - 0.18, g + 0.35, pz + 0.02),
                  (xb - 0.18, g + 2.78, pz + 0.02), (xb - 0.50, g + 2.78, pz + 0.02),
                  "DezInteriorWarmDE", uv_scale=2.0, expected_n=(0, 0, 1))
        # horizontal transoms at mid-floor (g+3.47) and header top
        for ty in (g + 3.47, g + 5.55):
            _box(scene, xa - 0.2, xb + 0.2, ty - 0.10, ty + 0.10, pz - 0.04, pz + 0.10, "DezMullionAluDE", 2.0, skip_bottom=False)
        # vertical sub-mullions every ~2.6m
        nsub = max(2, int(round((xb - xa) / 2.6)))
        for k in range(nsub + 1):
            mx = xa + (xb - xa) * k / nsub
            _box(scene, mx - 0.055, mx + 0.055, g + 0.28, top_y - 0.55, pz - 0.02, pz + 0.12, "DezMullionAluDE", 2.0, skip_bottom=False)
        # Header lintel/red brand band across bay
        _box(scene, xa - 0.5, xb + 0.5, top_y - 0.58, top_y - 0.02, pz - 0.06, pz + 0.15, "DezRedBrandDE", 2.2, skip_bottom=False)
    # 5) Entrance doors in 3 central bays (double glass entrance doors with dark kickplate + handles)
    door_bays = [(1, 5087.8, 5093.4), (2, 5096.2, 5101.8), (3, 5104.6, 5110.2)]
    for (bi, dx0, dx1) in door_bays:
        pz = z_mid if bi in (2, 3) else z_front
        gd = g + 0.24
        _quad(scene, (dx0, gd, pz - 0.12), (dx1, gd, pz - 0.12), (dx1, gd + 2.60, pz - 0.12), (dx0, gd + 2.60, pz - 0.12),
              "DezPanelDarkDE", uv_scale=2.0, expected_n=(0, 0, 1))
        nd = 4 if bi == 2 else 2
        pw = (dx1 - dx0) / nd
        for k in range(nd):
            a, b = dx0 + k * pw + 0.06, dx0 + (k + 1) * pw - 0.06
            _quad(scene, (a, gd + 0.05, pz), (b, gd + 0.05, pz), (b, gd + 2.52, pz), (a, gd + 2.52, pz),
                  "DezGlassBlueDE", uv_scale=3.0, expected_n=(0, 0, 1))
            # dark door handle / pull bar
            hx = a + 0.16 if k % 2 == 0 else b - 0.16
            _box(scene, hx - 0.025, hx + 0.025, gd + 0.95, gd + 1.75, pz + 0.02, pz + 0.10, "DezMullionAluDE", 1.5, skip_bottom=False)
        # door frame & top slider header
        _box(scene, dx0 - 0.12, dx1 + 0.12, gd + 2.58, gd + 2.82, pz - 0.06, pz + 0.14, "DezMullionAluDE", 2.0, skip_bottom=False)
        # center sliding stile
        _box(scene, 0.5 * (dx0 + dx1) - 0.09, 0.5 * (dx0 + dx1) + 0.09, gd, gd + 2.60, pz - 0.04, pz + 0.08, "DezMullionAluDE", 2.0, skip_bottom=False)
        _box(scene, dx0 - 0.09, dx0 + 0.03, gd, gd + 2.60, pz - 0.04, pz + 0.08, "DezMullionAluDE", 2.0, skip_bottom=False)
        _box(scene, dx1 - 0.03, dx1 + 0.09, gd, gd + 2.60, pz - 0.04, pz + 0.08, "DezMullionAluDE", 2.0, skip_bottom=False)
    # 6) Glazed pitched clerestory roof ridge over the atrium body
    ry0 = top_y + 0.72
    ry1 = top_y + 2.35
    _box(scene, x0 - 0.25, x1 + 0.25, top_y, ry0, -3794.0, -3788.6, "DezPanelLightDE", 2.6, skip_bottom=True)
    # south-sloping atrium skylight glass + radial white ribs
    for k in range(8):
        xa = x0 + (x1 - x0) * k / 8.0
        xb = x0 + (x1 - x0) * (k + 1) / 8.0
        _quad(scene, (xa, ry0, -3788.8), (xb, ry0, -3788.8), (xb, ry1, -3791.3), (xa, ry1, -3791.3),
              "DezGlassSkyDE", uv_scale=3.0, expected_n=(0, 0.8, 0.6))
        _quad(scene, (xa, ry1, -3791.3), (xb, ry1, -3791.3), (xb, ry0, -3794.0), (xa, ry0, -3794.0),
              "DezGlassSkyDE", uv_scale=3.0, expected_n=(0, 0.8, -0.6))
        _box(scene, xa - 0.08, xa + 0.08, ry0 - 0.04, ry1 + 0.06, -3794.0, -3788.7, "DezMullionAluDE", 2.0, skip_bottom=False)
    _box(scene, x0 - 0.15, x1 + 0.15, ry1 - 0.08, ry1 + 0.10, -3791.45, -3791.15, "DezMullionAluDE", 2.0, skip_bottom=False)
    # 7) Broad curved glass-and-steel entrance canopy (56 m wide, projecting 9.6 m south)
    cx0, cx1 = 5070.0, 5126.0
    xc = 0.5 * (cx0 + cx1)
    half_sp = 0.5 * (cx1 - cx0)
    n_arc = 14
    def arc_z(x):
        u = (x - xc) / half_sp
        return z_fac + 9.6 * max(0.0, 1.0 - u * u) ** 0.85
    yd_in, yd_out = g + 4.75, g + 4.35
    for k in range(n_arc):
        xa = cx0 + (cx1 - cx0) * k / n_arc
        xb = cx0 + (cx1 - cx0) * (k + 1) / n_arc
        za, zb = arc_z(xa), arc_z(xb)
        # glass canopy panels
        _quad(scene, (xa, yd_out, za), (xb, yd_out, zb), (xb, yd_in, z_fac), (xa, yd_in, z_fac),
              "DezGlassSkyDE", uv_scale=3.2, expected_n=(0, 1, 0.2))
        # underside steel soffit strip (thin)
        _quad(scene, (xa, yd_out - 0.14, za), (xb, yd_out - 0.14, zb), (xb, yd_in - 0.16, z_fac), (xa, yd_in - 0.16, z_fac),
              "DezPanelLightDE", uv_scale=2.5, expected_n=(0, -1, -0.2))
        # outer front edge fascia (white aluminum + red stripe)
        _quad(scene, (xa, yd_out - 0.20, za), (xb, yd_out - 0.20, zb), (xb, yd_out, zb), (xa, yd_out, za),
              "DezMullionAluDE", uv_scale=2.2, expected_n=(0, 0, 1))
        _quad(scene, (xa, yd_out - 0.20, za + 0.03), (xb, yd_out - 0.20, zb + 0.03), (xb, yd_out - 0.06, zb + 0.03), (xa, yd_out - 0.06, za + 0.03),
              "DezRedBrandDE", uv_scale=2.2, expected_n=(0, 0, 1))
        # radial steel rib beams
        _box(scene, xa - 0.09, xa + 0.09, yd_out - 0.10, yd_out + 0.08, za - 0.05, z_fac, "DezMullionAluDE", 2.0, skip_bottom=False)
    for k in range(0, n_arc + 1, 2):
        xa = cx0 + (cx1 - cx0) * k / n_arc
        za = arc_z(xa)
        _quad(scene, (xa - 0.09, yd_out - 0.10, za), (xa + 0.09, yd_out - 0.10, za), (xa + 0.09, yd_out + 0.08, za), (xa - 0.09, yd_out + 0.08, za),
              "DezMullionAluDE", uv_scale=2.0, expected_n=(0, 0, 1))
    # slender support columns under canopy rim (verified clear of asphalt)
    for col_x in (5074.5, 5090.5, 5105.5, 5121.5):
        col_z = arc_z(col_x) - 0.45
        _cyl(scene, col_x, col_z, g - 0.55, yd_out - 0.14, 0.115, "DezMullionAluDE", segs=8, uv_scale=2.0)
    # 8) Main red DEZ entrance fascia sign across centre bay canopy (widened for hero presence)
    _fascia(scene, xc, g + 5.95, z_mid + 0.42, 0.0, 1.0, 14.8, 2.05, "SignDezMainDE", depth=0.30)
    # Upper skyline DEZ sign on atrium clerestory
    _fascia(scene, xc, ry1 + 1.15, -3789.2, 0.0, 1.0, 13.0, 1.95, "SignDezMainDE", depth=0.26)
    scene.register_collision_box("dez_entrance_atrium", "building", xc, -3791.5, x1 - x0, 10.5, 0.0, g, top_y + 2.3 - g)
    return {"cx": xc, "cz": -3791.5, "x0": x0, "x1": x1, "z_front": z_front, "g": g, "wall_top": top_y}


def add_dez_main_portal(scene):
    """Cycle 6: iconic Kassel DEZ main entrance portal on the east face of the west wing
    (matches refs/street_refs/commons_05.jpg 'Kassel dez.jpg' from sv_commons_05):
      - projecting portal slab from shell x=5064 to sloped east face X(z)=5069.35+0.0656*(z+3986)
      - south light-grey panel wing (z -3995.6..-4008.0) with 3 tall dark-framed recessed cutout bays
        + purple retail fascia (GERRY WEBER style) and warm lit shop display
      - tall dark chocolate-brown horizontal HPL-slatted portal wall (z -4008.0..-4023.2) rising
        along the calibrated sloping roofline (4.15 m -> 12.6 m) to a graphite north pylon (13.15 m)
      - twin bold bright-yellow accent stripes running diagonally across the upper brown cladding
      - giant 3D bright-sky-blue circular d|e|z logo medallion (~4.9 x 6.4 m oval, crisp white lettering)
      - bold bright-yellow chevron/peaked cantilevered entrance canopy on slim dark-anthracite columns
      - recessed dark-framed sliding glass mall entrance doors + warm lit interior (in FRONT of the
        cladding plane so they always read) + shop display bays
      - granite entrance plaza aprons + galvanized flagpoles with DEZ flags
    """
    fsb = scene.fsb
    g0 = 154.78
    base_y = 154.05
    x_back = 5064.0

    def X(z):
        return 5069.35 + 0.0656 * (z + 3986.0)

    # Calibrated roofline profile (z ascending from south wall edge to north pylon)
    _TH = [(-4024.6, 13.15), (-4023.0, 12.43), (-4021.5, 11.73), (-4019.5, 10.87),
           (-4017.4, 10.01), (-4015.3, 9.22), (-4013.2, 8.46), (-4011.0, 7.70),
           (-4008.7, 7.02), (-4006.4, 6.34), (-4004.0, 5.73), (-4001.6, 5.17),
           (-3999.1, 4.67), (-3997.3, 4.36), (-3995.6, 4.15)]

    def top_h(z):
        if z <= _TH[0][0]:
            return _TH[0][1]
        if z >= _TH[-1][0]:
            return _TH[-1][1]
        for i in range(len(_TH) - 1):
            z0_, h0_ = _TH[i]
            z1_, h1_ = _TH[i + 1]
            if z0_ <= z <= z1_:
                t_ = (z - z0_) / (z1_ - z0_)
                return h0_ + (h1_ - h0_) * t_
        return _TH[-1][1]

    n_front = (1.0, 0.0, -0.0656)
    Z_S, Z_G, Z_B0, Z_B1, Z_N = -3995.6, -4008.0, -4023.2, -4024.6, -4029.0

    def qzmat(z0, z1, y0, y1, mat, off=0.0, uv_scale=3.0, uv_rect=None):
        """Quad on the sloped portal front plane x=X(z)+off, facing east (+x). z0 < z1."""
        p0 = (X(z0) + off, y0, z0)
        p1 = (X(z1) + off, y0, z1)
        p2 = (X(z1) + off, y1, z1)
        p3 = (X(z0) + off, y1, z0)
        _quad(scene, p0, p1, p2, p3, mat, uv_scale=uv_scale, expected_n=n_front, uv_rect=uv_rect)

    # 1) Core portal volume: sloped roof deck caps from front face back to west-wing shell x=5064,
    #    dark coping along the top front edge, plus south/north end caps (no see-through gaps).
    zs_prof = [-4029.0, -4024.6, -4023.2, -4021.5, -4019.5, -4017.4, -4015.3, -4013.2, -4011.0,
               -4008.7, -4006.4, -4004.0, -4001.6, -3999.1, -3997.3, -3995.6]
    for i in range(len(zs_prof) - 1):
        za_, zb_ = zs_prof[i], zs_prof[i + 1]
        ya, yb = g0 + top_h(za_), g0 + top_h(zb_)
        _quad(scene, (X(za_) + 0.05, ya, za_), (X(zb_) + 0.05, yb, zb_),
              (x_back, yb, zb_), (x_back, ya, za_), "DezDarkMetalDE", uv_scale=3.0, expected_n=(0, 1, 0))
        # dark coping band along top front edge
        _quad(scene, (X(za_) + 0.06, ya - 0.30, za_), (X(zb_) + 0.06, yb - 0.30, zb_),
              (X(zb_) + 0.06, yb + 0.06, zb_), (X(za_) + 0.06, ya + 0.06, za_), "DezPortalDarkDE", uv_scale=2.5, expected_n=n_front)
        _quad(scene, (X(za_) + 0.14, ya - 0.32, za_), (X(zb_) + 0.14, yb - 0.32, zb_),
              (X(zb_) + 0.06, yb - 0.30, zb_), (X(za_) + 0.06, ya - 0.30, za_), "DezPortalDarkDE", uv_scale=2.0, expected_n=(0, -1, 0))
    # south end cap (z=Z_S) warm grey, north end cap dark graphite
    _quad(scene, (x_back, base_y, Z_S), (X(Z_S) + 0.05, base_y, Z_S),
          (X(Z_S) + 0.05, g0 + top_h(Z_S), Z_S), (x_back, g0 + top_h(Z_S), Z_S),
          "DezPanelLightGreyDE", uv_scale=3.0, expected_n=(0, 0, 1))
    _quad(scene, (X(Z_N) + 0.05, base_y, Z_N), (x_back, base_y, Z_N),
          (x_back, g0 + top_h(Z_N), Z_N), (X(Z_N) + 0.05, g0 + top_h(Z_N), Z_N),
          "DezPanelGraphiteDE", uv_scale=3.0, expected_n=(0, 0, -1))

    # 2) South light-grey panel wing (z -4008.0 .. -3995.6) with 3 tall dark-framed recessed cutout bays
    zs_gl = [-3995.6, -3997.3, -3999.1, -4001.6, -4004.0, -4006.4, -4008.0]
    for i in range(len(zs_gl) - 1):
        za_, zb_ = zs_gl[i], zs_gl[i + 1]
        _quad(scene, (X(za_) + 0.04, base_y, za_), (X(zb_) + 0.04, base_y, zb_),
              (X(zb_) + 0.04, g0 + top_h(zb_), zb_), (X(za_) + 0.04, g0 + top_h(za_), za_),
              "DezPanelLightGreyDE", uv_scale=3.0, expected_n=n_front)
    # horizontal dark panel joint bands across the grey wing at 2.45 m & 3.25 m
    for z0_, z1_ in ((-4007.95, -4003.95), (-4003.95, -3999.05), (-3999.05, -3996.65)):
        h_hi = min(top_h(z0_), top_h(z1_))
        for hb in (2.38, 3.22):
            if hb + 0.14 < h_hi:
                qzmat(z0_, z1_, g0 + hb, g0 + hb + 0.14, "DezPortalDarkDE", off=0.065, uv_scale=2.0)
    # three tall rectangular cutout bays (dark bronze frame, dark reflective glass, warm lit shop display)
    cut_specs = [(-3999.35, 1.95), (-4002.60, 1.85), (-4006.35, 2.10)]
    for (zc, zw) in cut_specs:
        zl, zr = zc - zw * 0.5, zc + zw * 0.5
        # recessed dark surround frame (from ground plinth to 3.02 m, clamped under roof)
        htop = min(3.02, top_h(zc) - 0.55)
        qzmat(zl - 0.12, zr + 0.12, base_y, g0 + htop + 0.14, "DezPortalDarkDE", off=0.075, uv_scale=2.0)
        # recessed dark frame reveal + glass
        qzmat(zl, zr, g0 + 0.24, g0 + htop, "DezPortalDarkDE", off=0.095, uv_scale=2.0)
        qzmat(zl + 0.10, zr - 0.10, g0 + 0.34, g0 + htop - 0.10, "DezGlassBlueDE", off=0.115, uv_scale=2.2)
        # center mullion + transom
        qzmat(zc - 0.05, zc + 0.05, g0 + 0.34, g0 + htop - 0.10, "DezPortalDarkDE", off=0.13, uv_scale=1.5)
        qzmat(zl + 0.10, zr - 0.10, g0 + 1.72, g0 + 1.80, "DezPortalDarkDE", off=0.13, uv_scale=1.5)
        # warm lit retail display band (lower/mid part of the bay) + subtle purple side accent
        qzmat(zl + 0.22, zr - 0.22, g0 + 0.62, g0 + 1.52, "DezInteriorWarmDE", off=0.125, uv_scale=2.0)
        qzmat(zl + 0.28, zr - 0.28, g0 + 0.95, g0 + 1.28, "DezInteriorLightDE", off=0.133, uv_scale=1.5)
        # stone sill
        qzmat(zl - 0.12, zr + 0.12, g0 + 0.08, g0 + 0.24, "DezPanelLightDE", off=0.13, uv_scale=1.5)
    # purple GERRY WEBER style retail sign band over the left cutouts (mounted on grey wing)
    _fascia(scene, X(-3999.35) + 0.16, g0 + 3.02, -3999.35, 1.0, 0.0, 2.55, 0.52, "SignGerryWeberDE", depth=0.12, frame_mat="DezPortalPurpleDE")

    # 3) Main dark chocolate-brown horizontal HPL-slatted portal wall (z -4008.0 .. -4023.2)
    zs_br = [-4023.2, -4021.5, -4019.5, -4017.4, -4015.3, -4013.2, -4011.0, -4008.7, -4008.0]
    for i in range(len(zs_br) - 1):
        za_, zb_ = zs_br[i], zs_br[i + 1]
        _quad(scene, (X(za_) + 0.06, base_y, za_), (X(zb_) + 0.06, base_y, zb_),
              (X(zb_) + 0.06, g0 + top_h(zb_), zb_), (X(za_) + 0.06, g0 + top_h(za_), za_),
              "ShopSign_ks037_dez_portal_wood", uv_scale=4.0, expected_n=n_front)
    # north graphite end pylon (z -4029.0 .. -4023.2) rising to 13.15 m (covers visible corner)
    pz0, pz1 = -4029.0, -4023.2
    qzmat(pz0, pz1, base_y, g0 + top_h(pz0), "DezPanelGraphiteDE", off=0.06, uv_scale=3.5)
    # vertical dark corner fins: south edge of brown wall, brown/grey seam, and pylon seam
    for zf, hf in ((-4008.02, top_h(-4008.0) + 0.06), (-4023.22, top_h(-4023.2) + 0.06)):
        _box(scene, X(zf) - 0.26, X(zf) + 0.14, base_y, g0 + hf, zf - 0.11, zf + 0.11, "DezPortalDarkDE", 2.0, skip_bottom=True)
    _box(scene, X(-3995.62) - 0.24, X(-3995.62) + 0.20, base_y, g0 + top_h(Z_S) + 0.10, -3995.72, -3995.50, "DezPanelGraphiteDE", 2.0, skip_bottom=True)

    # 4) Twin bold bright-yellow accent stripes running diagonally across the brown cladding
    #    Calibrated: upper center h=3.71 @z=-4008.1 -> 7.64 @z=-4022.6 ; lower 2.84 -> 6.74
    def h_stripe(z, base_h, slope):
        hh = base_h + slope * (-(z + 4008.1))
        th = top_h(z) - 0.34
        return min(hh, th)
    def stripe(z_start, z_end, base_h, slope, thick, nseg=10):
        for k in range(nseg):
            t0, t1 = k / nseg, (k + 1) / nseg
            za_ = z_start + (z_end - z_start) * t0
            zb_ = z_start + (z_end - z_start) * t1
            ha_ = h_stripe(za_, base_h, slope)
            hb_ = h_stripe(zb_, base_h, slope)
            p0 = (X(za_) + 0.115, g0 + ha_ - thick * 0.5, za_)
            p1 = (X(zb_) + 0.115, g0 + hb_ - thick * 0.5, zb_)
            p2 = (X(zb_) + 0.115, g0 + hb_ + thick * 0.5, zb_)
            p3 = (X(za_) + 0.115, g0 + ha_ + thick * 0.5, za_)
            _quad(scene, p0, p1, p2, p3, "DezPortalYellowDE", uv_scale=2.0, expected_n=n_front)
    stripe(-4008.1, -4023.2, 3.71, 0.271, 0.42, nseg=10)
    stripe(-4008.1, -4023.2, 2.84, 0.269, 0.42, nseg=10)

    # 5) Recessed main mall entrance under the chevron canopy: dark surround + 4 sliding glass doors
    #    with warm lit concourse panels visible THROUGH the glass (drawn 0.012 m proud of the glass)
    #    + anthracite frames, kickplates, transom bars and aluminum pull handles.
    z_en0, z_en1 = -4015.30, -4009.00
    # dark recess surround backing
    qzmat(z_en0 - 0.08, z_en1 + 0.08, base_y, g0 + 2.66, "DezPortalDarkDE", off=0.09, uv_scale=2.5)
    ndoor = 4
    step_d = (z_en1 - z_en0) / ndoor
    for k in range(ndoor):
        za_ = z_en0 + k * step_d
        zb_ = za_ + step_d
        # door glass leaf (dark blue reflective)
        qzmat(za_ + 0.08, zb_ - 0.08, g0 + 0.10, g0 + 2.36, "DezGlassBlueDE", off=0.125, uv_scale=2.2)
        # warm lit interior panels visible through the glass (central pane + upper transom strip)
        qzmat(za_ + 0.26, zb_ - 0.26, g0 + 0.52, g0 + 2.02, "DezInteriorWarmDE", off=0.140, uv_scale=2.0)
        qzmat(za_ + 0.34, zb_ - 0.34, g0 + 0.95, g0 + 1.55, "DezInteriorLightDE", off=0.148, uv_scale=1.5)
        qzmat(za_ + 0.22, zb_ - 0.22, g0 + 2.14, g0 + 2.28, "DezInteriorLightDE", off=0.140, uv_scale=1.5)
        # dark frame stiles
        qzmat(za_ + 0.01, za_ + 0.10, g0 + 0.03, g0 + 2.44, "DezPortalDarkDE", off=0.155, uv_scale=2.0)
        qzmat(zb_ - 0.10, zb_ - 0.01, g0 + 0.03, g0 + 2.44, "DezPortalDarkDE", off=0.155, uv_scale=2.0)
        # kickplate
        qzmat(za_ + 0.10, zb_ - 0.10, g0 + 0.04, g0 + 0.28, "DezPortalDarkDE", off=0.158, uv_scale=1.5)
        # transom bar per leaf
        qzmat(za_ + 0.09, zb_ - 0.09, g0 + 2.05, g0 + 2.13, "DezMullionAluDE", off=0.162, uv_scale=1.5)
        # horizontal mid-rail
        qzmat(za_ + 0.09, zb_ - 0.09, g0 + 1.15, g0 + 1.21, "DezPortalDarkDE", off=0.162, uv_scale=1.5)
        # aluminum pull-handle pair
        hm_ = 0.5 * (za_ + zb_)
        for hz_ in (hm_ - 0.14, hm_ + 0.14):
            _box(scene, X(hz_) + 0.15, X(hz_) + 0.22, g0 + 0.90, g0 + 1.72, hz_ - 0.028, hz_ + 0.028, "DezMullionAluDE", 1.5, skip_bottom=False)
    # top header beam over the entrance
    qzmat(z_en0 - 0.10, z_en1 + 0.10, g0 + 2.44, g0 + 2.68, "DezPortalDarkDE", off=0.16, uv_scale=2.0)
    # side jambs
    qzmat(z_en0 - 0.14, z_en0 - 0.02, g0, g0 + 2.68, "DezPortalDarkDE", off=0.155, uv_scale=2.0)
    qzmat(z_en1 + 0.02, z_en1 + 0.14, g0, g0 + 2.68, "DezPortalDarkDE", off=0.155, uv_scale=2.0)
    # slim glowing entrance threshold strip
    qzmat(z_en0 + 0.10, z_en1 - 0.10, g0 + 0.015, g0 + 0.085, "LampHeadLEDDE", off=0.165, uv_scale=1.2)

    # 6) Bold bright-yellow chevron (peaked) cantilevered entrance canopy on slim dark anthracite columns
    C_Z0, C_ZPK, C_Z1 = -4005.20, -4010.30, -4015.80
    C_D0, C_DPK = 2.00, 4.50
    C_H0, C_HPK = 2.15, 2.90
    C_THICK = 0.56

    def can_D(z):
        if z >= C_ZPK:
            t = max(0.0, min(1.0, (z - C_ZPK) / (C_Z0 - C_ZPK)))
            return C_DPK + (C_D0 - C_DPK) * t
        t = max(0.0, min(1.0, (C_ZPK - z) / (C_ZPK - C_Z1)))
        return C_DPK + (C_D0 - C_DPK) * t

    def can_HT(z):
        if z >= C_ZPK:
            t = max(0.0, min(1.0, (z - C_ZPK) / (C_Z0 - C_ZPK)))
            return C_HPK + (C_H0 - C_HPK) * t
        t = max(0.0, min(1.0, (C_ZPK - z) / (C_ZPK - C_Z1)))
        return C_HPK + (C_H0 - C_HPK) * t

    # sample z ascending from north end C_Z1 to south end C_Z0
    csamp = [C_Z1 + (C_Z0 - C_Z1) * k / 10.0 for k in range(11)]
    for k in range(len(csamp) - 1):
        za_, zb_ = csamp[k], csamp[k + 1]
        da_, db_ = can_D(za_), can_D(zb_)
        ha_, hb_ = can_HT(za_), can_HT(zb_)
        # outer edge points
        oa = (X(za_) + da_, g0 + ha_, za_)
        ob = (X(zb_) + db_, g0 + hb_, zb_)
        oa_b = (X(za_) + da_, g0 + ha_ - C_THICK, za_)
        ob_b = (X(zb_) + db_, g0 + hb_ - C_THICK, zb_)
        ia = (X(za_) + 0.06, g0 + ha_, za_)
        ib = (X(zb_) + 0.06, g0 + hb_, zb_)
        ia_b = (X(za_) + 0.06, g0 + ha_ - C_THICK, za_)
        ib_b = (X(zb_) + 0.06, g0 + hb_ - C_THICK, zb_)
        # yellow top surface
        _quad(scene, ia, ib, ob, oa, "DezPortalYellowDE", uv_scale=2.5, expected_n=(0, 1, 0))
        # light soffit underside
        _quad(scene, ia_b, ib_b, ob_b, oa_b, "DezPanelLightDE", uv_scale=2.5, expected_n=(0, -1, 0))
        # outer yellow fascia (vertical face along canopy front edge)
        _quad(scene, oa_b, ob_b, ob, oa, "DezPortalYellowDE", uv_scale=2.0, expected_n=(da_, 0, 0.05))
        # dark drip trim under outer fascia
        _quad(scene, (oa_b[0] + 0.015, oa_b[1] - 0.07, oa_b[2]), (ob_b[0] + 0.015, ob_b[1] - 0.07, ob_b[2]),
              ob_b, oa_b, "DezPortalDarkDE", uv_scale=2.0, expected_n=(da_, 0, 0.05))
    # canopy side end fascias (south end z=C_Z0 & north end z=C_Z1)
    d_s, h_s = can_D(C_Z0), can_HT(C_Z0)
    _quad(scene, (X(C_Z0) + 0.06, g0 + h_s, C_Z0), (X(C_Z0) + d_s, g0 + h_s, C_Z0),
          (X(C_Z0) + d_s, g0 + h_s - C_THICK, C_Z0), (X(C_Z0) + 0.06, g0 + h_s - C_THICK, C_Z0),
          "DezPortalYellowDE", uv_scale=2.0, expected_n=(0, 0, 1))
    d_n, h_n = can_D(C_Z1), can_HT(C_Z1)
    _quad(scene, (X(C_Z1) + d_n, g0 + h_n, C_Z1), (X(C_Z1) + 0.06, g0 + h_n, C_Z1),
          (X(C_Z1) + 0.06, g0 + h_n - C_THICK, C_Z1), (X(C_Z1) + d_n, g0 + h_n - C_THICK, C_Z1),
          "DezPortalYellowDE", uv_scale=2.0, expected_n=(0, 0, -1))
    # recessed warm LED downlight strips in canopy soffit
    for cz_ in (-4013.6, -4012.2, -4010.3, -4008.8, -4007.4):
        dz_ = can_D(cz_)
        hz_ = can_HT(cz_) - C_THICK - 0.012
        if dz_ > 1.1:
            _box(scene, X(cz_) + 0.75, X(cz_) + dz_ - 0.55, hz_ - 0.02, hz_ + 0.02, cz_ - 0.11, cz_ + 0.11,
                 "LampHeadLEDDE", 1.0, skip_bottom=False)
    # 3 slim dark anthracite steel columns under the canopy front edge (verified asphalt-free)
    for cz_ in (-4007.20, -4010.30, -4013.50):
        dx_ = can_D(cz_) - 0.24
        cx_ = X(cz_) + dx_
        gy_ = float(fsb.hgt_at(cx_, cz_))
        htop_ = g0 + can_HT(cz_) - C_THICK
        _cyl(scene, cx_, cz_, gy_ - 0.38, htop_, 0.105, "DezPortalDarkDE", segs=8, uv_scale=2.0)
        _box(scene, cx_ - 0.16, cx_ + 0.16, gy_ - 0.10, gy_ + 0.16, cz_ - 0.16, cz_ + 0.16, "DezPortalDarkDE", 1.5, skip_bottom=True)
        # Y bracket at column head
        _box(scene, cx_ - 0.10, cx_ + 0.10, htop_ - 0.12, htop_ + 0.04, cz_ - 0.30, cz_ + 0.30, "DezPortalDarkDE", 1.5, skip_bottom=False)

    # 7) Paved entrance plinth / plaza aprons (conforming to FSB, verified asphalt-free rects)
    def emit_paving(x0, x1, z0, z1, mat="granite_de", lift=0.032, nx=4, nz=4):
        for ix in range(nx):
            for iz in range(nz):
                xa_ = x0 + (x1 - x0) * ix / nx
                xb_ = x0 + (x1 - x0) * (ix + 1) / nx
                za_ = z0 + (z1 - z0) * iz / nz
                zb_ = z0 + (z1 - z0) * (iz + 1) / nz
                ya_ = float(fsb.hgt_at(xa_, za_)) + lift
                yb_ = float(fsb.hgt_at(xb_, za_)) + lift
                yc_ = float(fsb.hgt_at(xb_, zb_)) + lift
                yd_ = float(fsb.hgt_at(xa_, zb_)) + lift
                _quad(scene, (xa_, ya_, za_), (xb_, yb_, za_), (xb_, yc_, zb_), (xa_, yd_, zb_),
                      mat, uv_scale=2.5, expected_n=(0, 1, 0))
    emit_paving(5066.0, 5072.3, -4015.8, -4010.6, "granite_de", 0.032, nx=4, nz=4)
    emit_paving(5066.0, 5071.0, -4010.6, -4006.6, "granite_de", 0.032, nx=4, nz=3)
    emit_paving(5066.0, 5070.5, -4006.6, -3997.0, "granite_de", 0.030, nx=4, nz=6)
    emit_paving(5066.0, 5069.6, -4024.4, -4015.8, "granite_de", 0.030, nx=4, nz=6)

    # 8) Giant 3D bright-sky-blue oval d|e|z logo medallion (calibrated: 4.9 x 6.4 m)
    zc_d, hc_d, Rx_d, Ry_d = -4017.90, 5.94, 2.46, 3.22
    yc_d = g0 + hc_d
    tz_v = 0.99785
    tx_v = 0.0655
    nx_v = 0.99785
    nz_v = -0.0655
    C_d = (X(zc_d) + 0.34, yc_d, zc_d)
    disc_mat = "ShopSign_ks037_dez_disc"
    segs_d = 32
    front_pts, rear_pts = [], []
    for k in range(segs_d):
        a = math.tau * k / segs_d
        ca, sa = math.cos(a), math.sin(a)
        u = ca * Rx_d
        v = sa * Ry_d
        pf = (C_d[0] + tx_v * u, C_d[1] + v, C_d[2] + tz_v * u)
        pr = (pf[0] - nx_v * 0.38, pf[1], pf[2] - nz_v * 0.38)
        front_pts.append(pf)
        rear_pts.append(pr)

    def add_tri_oriented(p0, p1, p2, mat, uvs):
        loc = [scene.to_local(*p) for p in (p0, p1, p2)]
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
        nrm = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        en = (nx_v, 0.0, nz_v)
        en_l = (en[0], -en[2], en[1])
        if nrm[0] * en_l[0] + nrm[1] * en_l[1] + nrm[2] * en_l[2] < 0.0:
            loc = [loc[0], loc[2], loc[1]]
            uvs = [uvs[0], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in loc]
        scene.mesh.add_face(idxs, rmat(mat), uvs=uvs)
    for k in range(segs_d):
        a0 = math.tau * k / segs_d
        a1 = math.tau * (k + 1) / segs_d
        uv0 = (0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0))
        uv1 = (0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1))
        add_tri_oriented(C_d, front_pts[k], front_pts[(k + 1) % segs_d], disc_mat, [(0.5, 0.5), uv0, uv1])
        add_tri_oriented(C_d, rear_pts[(k + 1) % segs_d], rear_pts[k], "DezPortalDiscBlueDE", [(0.5, 0.5), uv0, uv1])
        pf0, pf1 = front_pts[k], front_pts[(k + 1) % segs_d]
        pr0, pr1 = rear_pts[k], rear_pts[(k + 1) % segs_d]
        _quad(scene, pr0, pr1, pf1, pf0, "DezPortalDiscBlueDE", uv_scale=2.0,
              expected_n=(math.cos(0.5 * (a0 + a1)) * tx_v, math.sin(0.5 * (a0 + a1)), math.cos(0.5 * (a0 + a1)) * tz_v))
    # crisp white metallic outer ring on the front face (annulus 0.95R..1.02R)
    for k in range(segs_d):
        a0 = math.tau * k / segs_d
        a1 = math.tau * (k + 1) / segs_d
        def ring_pt(a, ff):
            u, v = math.cos(a) * Rx_d * ff, math.sin(a) * Ry_d * ff
            return (C_d[0] + tx_v * u + nx_v * 0.012, C_d[1] + v, C_d[2] + tz_v * u + nz_v * 0.012)
        _quad(scene, ring_pt(a0, 0.955), ring_pt(a1, 0.955), ring_pt(a1, 1.02), ring_pt(a0, 1.02),
              "DezSkylightWhiteDE", uv_scale=2.0, expected_n=(nx_v, 0, nz_v))

    # 9) Slim galvanized flagpoles with DEZ flags in the entrance plaza (all verified asphalt-free)
    flag_spots = [
        (5070.8, -4003.8, 165.0),
        (5073.0, -3991.6, 28.0), (5073.2, -3995.2, 18.0), (5073.4, -4031.2, 210.0),
    ]
    for (fx, fz, fyaw) in flag_spots:
        gy_ = float(fsb.hgt_at(fx, fz))
        _cyl(scene, fx, fz, gy_ - 0.30, gy_ + 6.30, 0.055, "GalvSteelDE", segs=8, uv_scale=2.0)
        _cyl(scene, fx, fz, gy_ - 0.18, gy_ + 0.22, 0.14, "DezPanelDarkDE", segs=8, uv_scale=1.5)
        _cyl(scene, fx, fz, gy_ + 6.30, gy_ + 6.52, 0.075, "DezMullionAluDE", segs=8, uv_scale=1.5)
        yaw_r = math.radians(fyaw)
        ax, az = math.cos(yaw_r), -math.sin(yaw_r)
        tw, th = 1.65, 1.02
        fx0, fz0 = fx + ax * 0.07, fz + az * 0.07
        fx1, fz1 = fx0 + ax * tw, fz0 + az * tw
        y_hi, y_lo = gy_ + 6.22, gy_ + 6.22 - th
        _quad(scene, (fx0, y_lo, fz0), (fx1, y_lo - 0.06, fz1), (fx1, y_hi - 0.06, fz1), (fx0, y_hi, fz0),
              "SignDezFlagDE", expected_n=(-az, 0, ax), uv_rect=(0.0, 0.0, 1.0, 1.0))
        _quad(scene, (fx1, y_lo - 0.06, fz1), (fx0, y_lo, fz0), (fx0, y_hi, fz0), (fx1, y_hi - 0.06, fz1),
              "SignDezFlagDE", expected_n=(az, 0, -ax), uv_rect=(0.0, 0.0, 1.0, 1.0))

    scene.register_collision_box("dez_main_entrance_portal", "building", 0.5 * (x_back + 5072.0), 0.5 * (Z_S + Z_N),
                                 max(6.0, 5072.0 - x_back), abs(Z_N - Z_S), 0.0, base_y, g0 + top_h(Z_N) - base_y)
    return {"x0": x_back, "x1": 5073.5, "z0": Z_N, "z1": Z_S, "g0": g0, "top": g0 + top_h(Z_N)}


def add_road_arrow(scene, x, z, direction="S", length=3.2):
    """Cycle 6: painted white directional lane arrow flush on live asphalt (+0.018 m)."""
    fsb = scene.fsb
    dirs = {"S": (0.0, 1.0), "N": (0.0, -1.0), "E": (1.0, 0.0), "W": (-1.0, 0.0)}
    ux, uz = dirs.get(direction, (0.0, 1.0))
    nx, nz = -uz, ux
    hl = length * 0.5
    # shaft: from tail (-hl) to head base (+0.35*hl), width 0.42 m
    sh0, sh1 = -hl, hl * 0.30
    hw_sh = 0.21
    head_len = hl - sh1
    hw_hd = 0.56

    def P(s, t):
        px = x + ux * s + nx * t
        pz = z + uz * s + nz * t
        return (px, float(fsb.surface_y(px, pz, mode="road")) + 0.018, pz)

    # shaft split into 2 segments
    sm = 0.5 * (sh0 + sh1)
    for (s0, s1) in ((sh0, sm), (sm, sh1)):
        _quad(scene, P(s0, -hw_sh), P(s1, -hw_sh), P(s1, hw_sh), P(s0, hw_sh), "RM_ParkingArrowDE", uv_scale=1.0, expected_n=(0, 1, 0))
    # arrowhead triangle (split into 2 tris along centerline for FSB conform)
    tip = P(sh1 + head_len, 0.0)
    bl = P(sh1, -hw_hd)
    br = P(sh1, hw_hd)
    bm = P(sh1, 0.0)
    for tri in ((bl, bm, tip), (bm, br, tip)):
        pts_local = [scene.to_local(*q) for q in tri]
        e1 = (pts_local[1][0] - pts_local[0][0], pts_local[1][1] - pts_local[0][1])
        e2 = (pts_local[2][0] - pts_local[0][0], pts_local[2][1] - pts_local[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            tri = (tri[0], tri[2], tri[1])
            pts_local = [pts_local[0], pts_local[2], pts_local[1]]
        idxs = [scene.mesh.add_vert(*p) for p in pts_local]
        scene.mesh.add_face(idxs, "RM_ParkingArrowDE", uvs=[(0, 0), (1, 0), (0.5, 1)])


def add_dez_parapet_letters(scene, wings):
    """Cycle 6: 3D dimensional red steel 'DEZ' block letters standing along the parapet roofline
    so the DEZ brand reads sharply from the 45-degree overview as well as 64 m aerial views."""
    wW = wings[0]
    wN = wings[1]
    yW = wW["y_par"] + 0.16
    yN = wN["y_par"] + 0.14

    def make_letters(cx, cz, y0, nx, nz, scale=1.0, gap=0.55):
        # local horizontal tangent (toward +z when facing west/-x, or toward +x when facing south/+z)
        if abs(nx) >= abs(nz):
            # facing west (-x): tangent along +z
            tx, tz = 0.0, 1.0
        else:
            # facing south (+z): tangent along -x
            tx, tz = -1.0, 0.0
        H = 3.15 * scale
        W = 2.05 * scale
        th = 0.50 * scale
        d = 0.42 * scale
        total_w = 3 * W + 2 * gap
        off0 = -total_w * 0.5
        def box(u0, u1, v0, v1):
            # box covering tangent range [off0+u0, off0+u1], vertical y0+v0..y0+v1, depth along normal nx,nz
            ua, ub = off0 + u0, off0 + u1
            ax, az = cx + tx * ua, cz + tz * ua
            bx, bz = cx + tx * ub, cz + tz * ub
            # depth along normal (from -d*0.15 behind face to +d*0.85 proud)
            nx_, nz_ = nx, nz
            x0a, z0a = ax - nx_ * d * 0.15, az - nz_ * d * 0.15
            x1a, z1a = ax + nx_ * d * 0.85, az + nz_ * d * 0.85
            x0b, z0b = bx - nx_ * d * 0.15, bz - nz_ * d * 0.15
            x1b, z1b = bx + nx_ * d * 0.85, bz + nz_ * d * 0.85
            _quad(scene, (x1a, y0 + v0, z1a), (x1b, y0 + v0, z1b), (x1b, y0 + v1, z1b), (x1a, y0 + v1, z1a),
                  "DezRoofLetterRedDE", uv_scale=1.5, expected_n=(nx_, 0.0, nz_))
            _quad(scene, (x0a, y0 + v1, z0a), (x0b, y0 + v1, z0b), (x1b, y0 + v1, z1b), (x1a, y0 + v1, z1a),
                  "DezRoofLetterRedDE", uv_scale=1.5, expected_n=(0, 1, 0))
            _quad(scene, (x1a, y0 + v1, z1a), (x1b, y0 + v1, z1b), (x1b, y0 + v0, z1b), (x1a, y0 + v0, z1a),
                  "DezRoofLetterRedDE", uv_scale=1.5, expected_n=(-nx_, 0.0, -nz_))
            # end caps
            _quad(scene, (x0a, y0 + v0, z0a), (x1a, y0 + v0, z1a), (x1a, y0 + v1, z1a), (x0a, y0 + v1, z0a),
                  "DezRoofLetterRedDE", uv_scale=1.5, expected_n=(-tx, 0.0, -tz))
            _quad(scene, (x1b, y0 + v0, z1b), (x0b, y0 + v0, z0b), (x0b, y0 + v1, z0b), (x1b, y0 + v1, z1b),
                  "DezRoofLetterRedDE", uv_scale=1.5, expected_n=(tx, 0.0, tz))
        # Letter D at u=0..W
        uD = 0.0
        box(uD, uD + th, 0.0, H)
        box(uD, uD + W * 0.82, H - th, H)
        box(uD, uD + W * 0.82, 0.0, th)
        box(uD + W - th, uD + W, H * 0.17, H * 0.83)
        # Letter E at u=W+gap
        uE = W + gap
        box(uE, uE + th, 0.0, H)
        box(uE, uE + W, H - th, H)
        box(uE, uE + W * 0.88, H * 0.5 - th * 0.5, H * 0.5 + th * 0.5)
        box(uE, uE + W, 0.0, th)
        # Letter Z at u=2*(W+gap)
        uZ = 2.0 * (W + gap)
        box(uZ, uZ + W, H - th, H)
        box(uZ, uZ + W, 0.0, th)
        # diagonal stroke as 3 stepped blocks
        for si in range(3):
            f0, f1 = si / 3.0, (si + 1) / 3.0
            v0 = H - th * 0.6 - (H - th * 1.2) * f1
            v1 = H - th * 0.6 - (H - th * 1.2) * f0
            ub0 = W * (0.78 - 0.72 * f1)
            ub1 = W * (0.78 - 0.72 * f0) + th * 0.85
            box(uZ + max(0.0, ub0), uZ + min(W, ub1), v0, v1)

    # 1) West facade parapet (facing west toward SW 45-deg overview camera): two bold DEZ sets
    make_letters(5015.98, -3972.0, yW - 0.05, -1.0, 0.0, scale=0.86, gap=0.46)
    make_letters(5015.98, -3842.0, yW - 0.05, -1.0, 0.0, scale=0.90, gap=0.48)
    # 2) Main wing SOUTH parapet east of atrium (facing +z): DEZ silhouette
    make_letters(5148.0, -3794.0, yN - 0.05, 0.0, 1.0, scale=0.84, gap=0.45)
    # 3) Main wing NORTH parapet facing the 45-deg overview camera (-z)
    make_letters(5108.0, -3898.0, yN - 0.05, 0.0, -1.0, scale=0.84, gap=0.45)


def add_dez_rooftop_details(scene, wings):
    """Cycle 4: contrast-rich DEZ roof skylights with dark-steel base trusses, pitched blue-tinted
    glass ridges, white ridge caps + cooling-tower louver banks on the dark-graphite east wing."""
    for w in wings:
        x0, x1, z0, z1 = w["x0"], w["x1"], w["z0"], w["z1"]
        ry = w["roof_y"]
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        sx, sz = x1 - x0, z1 - z0
        is_east = (w.get("style") == "east")
        if is_east:
            # East wing: 2 large louvered cooling-tower banks + 2 exhaust stacks + roof access unit (dark graphite per DOP20)
            for i, hz in enumerate((z0 + sz * 0.20, z0 + sz * 0.62)):
                # wider cooling tower bank with dark steel louver face + rooftop fan cowls
                _box(scene, cx - 4.4, cx + 4.4, ry, ry + 2.35, hz - 3.6, hz + 3.6, "DezPanelGraphiteDE", 2.4)
                # dark louver strips on north/south/east/west faces of cooling tower
                for dz_f in (-3.62, 3.62):
                    for lv in range(3):
                        ly = ry + 0.55 + lv * 0.55
                        _quad(scene, (cx - 4.0, ly, hz + dz_f), (cx + 4.0, ly, hz + dz_f),
                              (cx + 4.0, ly + 0.26, hz + dz_f), (cx - 4.0, ly + 0.26, hz + dz_f),
                              "DezHvacGreyDE", 2.2, expected_n=(0, 0, 1 if dz_f > 0 else -1))
                for dx_f in (-4.42, 4.42):
                    for lv in range(3):
                        ly = ry + 0.55 + lv * 0.55
                        _quad(scene, (cx + dx_f, ly, hz - 3.2), (cx + dx_f, ly, hz + 3.2),
                              (cx + dx_f, ly + 0.26, hz + 3.2), (cx + dx_f, ly + 0.26, hz - 3.2),
                              "DezHvacGreyDE", 2.2, expected_n=(1 if dx_f > 0 else -1, 0, 0))
                # light grey top cowl rim + 3 circular exhaust fan stacks
                _box(scene, cx - 4.7, cx + 4.7, ry + 2.35, ry + 2.58, hz - 3.9, hz + 3.9, "DezHvacGreyDE", 2.2)
                for ox in (-2.6, 0.0, 2.6):
                    _cyl(scene, cx + ox, hz, ry + 2.58, ry + 3.25, 1.05, "DezPanelDarkDE", segs=12)
                    _cyl(scene, cx + ox, hz, ry + 3.25, ry + 3.34, 0.86, "DezDarkMetalDE", segs=12)
            # Roof access penthouse + service plant
            _box(scene, x0 + 5.0, x0 + 13.5, ry, ry + 1.75, z1 - 9.0, z1 - 3.8, "DezPanelDarkDE", 2.4)
            _box(scene, x0 + 4.7, x0 + 13.8, ry + 1.75, ry + 1.94, z1 - 9.3, z1 - 3.5, "DezHvacGreyDE", 2.2)
            # Narrow roof monitor skylight strips with white trim on east wing
            for i in range(2):
                zs = z0 + sz * (0.14 + 0.68 * i)
                _box(scene, x0 + 6.2, x1 - 6.2, ry, ry + 0.45, zs - 1.4, zs + 1.4, "DezRoofGravelDE", 3.0)
                _box(scene, x0 + 6.4, x1 - 6.4, ry + 0.45, ry + 1.05, zs - 1.1, zs + 1.1, "DezGlassSkyDE", 3.0)
                _box(scene, x0 + 6.1, x1 - 6.1, ry + 1.05, ry + 1.24, zs - 1.32, zs + 1.32, "DezSkylightWhiteDE", 2.4)
            continue
        # Main/West wings (Cycle 4): pitched glass-ridge skylight banks on deep dark-steel base trusses
        # with bright white ridge caps + white end caps for strong aerial contrast
        def emit_ridge_skylight(xa, xb, za, zb, along_x=True, bright=False):
            # base dark-steel plinth frame (deep shadow contrast)
            _box(scene, xa - 0.45, xb + 0.45, ry, ry + 0.62, za - 0.45, zb + 0.45, "DezPanelDarkDE", 2.6)
            # white perimeter sill trim
            _box(scene, xa - 0.22, xb + 0.22, ry + 0.62, ry + 0.80, za - 0.22, zb + 0.22, "DezSkylightWhiteDE", 2.6)
            # pitched glazed ridge (two slopes meeting along long centerline)
            glass_mat = "DezSkylightBrightDE" if bright else "DezGlassSkyDE"
            y_e = ry + (1.98 if bright else 1.72)
            if along_x:
                zm = 0.5 * (za + zb)
                # west-facing & east-facing glass slopes
                _quad(scene, (xa, ry + 0.80, zb), (xb, ry + 0.80, zb), (xb, y_e, zm), (xa, y_e, zm), glass_mat, 3.2, expected_n=(0, 0.85, 1.0))
                _quad(scene, (xa, y_e, zm), (xb, y_e, zm), (xb, ry + 0.80, za), (xa, ry + 0.80, za), glass_mat, 3.2, expected_n=(0, 0.85, -1.0))
                # bright white ridge cap beam
                _box(scene, xa - 0.15, xb + 0.15, y_e - 0.15, y_e + 0.15, zm - 0.30, zm + 0.30, "DezSkylightWhiteDE", 2.4)
                # white gable end triangles (simplified as crisp end fascia boxes)
                for xe in (xa, xb):
                    _quad(scene, (xe, ry + 0.80, za), (xe, ry + 0.80, zb), (xe, y_e, zm), (xe, y_e, zm), "DezSkylightWhiteDE", 2.4, expected_n=(-1 if xe == xa else 1, 0, 0))
                # cross ribs every ~5.2 m
                nribs = max(2, int(round((xb - xa) / 5.2)))
                for r in range(nribs + 1):
                    xr = xa + (xb - xa) * r / nribs
                    _box(scene, xr - 0.14, xr + 0.14, ry + 0.80, y_e + 0.06, zm - 0.11, zm + 0.11, "DezSkylightWhiteDE", 2.0)
            else:
                xm = 0.5 * (xa + xb)
                _quad(scene, (xb, ry + 0.78, za), (xb, ry + 0.78, zb), (xm, y_e, zb), (xm, y_e, za), "DezGlassSkyDE", 3.2, expected_n=(1.0, 0.85, 0))
                _quad(scene, (xm, y_e, za), (xm, y_e, zb), (xa, ry + 0.78, zb), (xa, ry + 0.78, za), "DezGlassSkyDE", 3.2, expected_n=(-1.0, 0.85, 0))
                _box(scene, xm - 0.22, xm + 0.22, y_e - 0.12, y_e + 0.12, za - 0.15, zb + 0.15, "DezSkylightWhiteDE", 2.4)
                for ze in (za, zb):
                    _quad(scene, (xa, ry + 0.78, ze), (xb, ry + 0.78, ze), (xm, y_e, ze), (xm, y_e, ze), "DezSkylightWhiteDE", 2.4, expected_n=(0, 0, -1 if ze == za else 1))
                nribs = max(2, int(round((zb - za) / 5.2)))
                for r in range(nribs + 1):
                    zr = za + (zb - za) * r / nribs
                    _box(scene, xm - 0.08, xm + 0.08, ry + 0.78, y_e + 0.05, zr - 0.10, zr + 0.10, "DezSkylightWhiteDE", 2.0)

        if sx >= sz:
            # Main wing: 2 parallel rows x 3-4 long pitched skylight ridges + dark plant rooms
            n_sky = max(2, min(4, int(sx / 46.0)))
            # Cycle 5: 2 central gabled skylight banks widened to ~3.2 m span (5.2 + 3.2 = 8.4m total width)
            # with bright DezSkylightBrightDE glass + thicker white ridge & gable ribs for 790 m overview readability
            for row_i, row_off in enumerate((-0.24 * sz, 0.24 * sz)):
                z_row = cz + row_off
                for i in range(n_sky):
                    xs = x0 + sx * (i + 0.5) / n_sky
                    is_central = (row_i == 0 and i == 1) or (i == 1 and n_sky >= 3)
                    if is_central:
                        emit_ridge_skylight(xs - 14.2, xs + 14.2, z_row - 6.8, z_row + 6.8, along_x=True, bright=True)
                    else:
                        emit_ridge_skylight(xs - 12.8, xs + 12.8, z_row - 5.2, z_row + 5.2, along_x=True, bright=(i == 2 and n_sky >= 3))
            # central dark HVAC penthouse castles between skylight rows (clearly visible from overview)
            for ox, oz in ((-0.26, -0.12), (0.26, 0.12), (-0.30, 0.26), (0.30, -0.26)):
                hx, hz = cx + ox * sx, cz + oz * sz
                if hx - 4.2 < x0 + 2.2 or hx + 4.2 > x1 - 2.2 or hz - 3.0 < z0 + 2.0 or hz + 3.0 > z1 - 2.0:
                    continue
                _box(scene, hx - 3.8, hx + 3.8, ry + 0.15, ry + 1.95, hz - 2.6, hz + 2.6, "DezHvacGreyDE", 2.2)
                _box(scene, hx - 4.05, hx + 4.05, ry + 1.95, ry + 2.18, hz - 2.85, hz + 2.85, "DezPanelDarkDE", 2.2)
                _cyl(scene, hx - 1.5, hz, ry + 2.18, ry + 2.50, 0.78, "DezDarkMetalDE", segs=10)
                _cyl(scene, hx + 1.5, hz, ry + 2.18, ry + 2.50, 0.78, "DezDarkMetalDE", segs=10)
            # red DEZ rooftop sign frames on main wing (Cycle 5: much bolder 11.2 x 2.35 m lettering
            # + extra 3rd roof-plane sign so DEZ reads unmistakably from 790 m overview)
            for sx_s in (cx - 0.30 * sx, cx + 0.02 * sx, cx + 0.31 * sx):
                _box(scene, sx_s - 5.6, sx_s + 5.6, ry + 0.2, ry + 0.95, z0 + 1.2, z0 + 2.05, "DezPanelDarkDE", 2.0)
                _fascia(scene, sx_s, ry + 2.15, z0 + 1.62, 0.0, -1.0, 10.8, 2.30, "SignDezRoofDE", depth=0.28)
            # Flat roof-plane painted DEZ lettering readable straight from 45-deg overhead
            for (sx_p, sz_p, txt_m) in ((cx - 0.16 * sx, cz + 0.02, "SignDezRoofDE"), (cx + 0.22 * sx, cz - 0.03, "SignDezRoofKasselDE")):
                sw_p, sh_p = 15.0, 7.0
                _quad(scene, (sx_p - sw_p * 0.5, ry + 0.06, sz_p + sh_p * 0.5),
                      (sx_p + sw_p * 0.5, ry + 0.06, sz_p + sh_p * 0.5),
                      (sx_p + sw_p * 0.5, ry + 0.06, sz_p - sh_p * 0.5),
                      (sx_p - sw_p * 0.5, ry + 0.06, sz_p - sh_p * 0.5),
                      txt_m, expected_n=(0, 1, 0), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            # West wing: 2 parallel longitudinal pitched skylight ridges + plant room
            n_sky = max(2, min(4, int(sz / 40.0)))
            for row_off in (-0.14 * sx, 0.14 * sx):
                x_row = cx + row_off
                for i in range(n_sky):
                    zs = z0 + sz * (i + 0.5) / n_sky
                    emit_ridge_skylight(x_row - 4.8, x_row + 4.8, zs - 13.0, zs + 13.0, along_x=False)
            # West wing roof plant & red rooftop sign facing east (toward courtyard entrance)
            _box(scene, cx - 4.2, cx + 4.2, ry + 0.15, ry + 1.95, cz - 3.2, cz + 3.2, "DezHvacGreyDE", 2.2)
            _box(scene, cx - 4.45, cx + 4.45, ry + 1.95, ry + 2.18, cz - 3.45, cz + 3.45, "DezPanelDarkDE", 2.2)
            _cyl(scene, cx - 1.6, cz, ry + 2.18, ry + 2.52, 0.80, "DezDarkMetalDE", segs=10)
            _cyl(scene, cx + 1.6, cz, ry + 2.18, ry + 2.52, 0.80, "DezDarkMetalDE", segs=10)
            _fascia(scene, x1 - 0.8, ry + 1.85, cz + 36.0, 1.0, 0.0, 7.2, 1.45, "SignDezMainDE", depth=0.24)
            _box(scene, x1 - 0.95, x1 - 0.55, ry + 0.3, ry + 1.45, cz + 32.0, cz + 40.0, "DezPanelDarkDE", 2.0)


def build_dez_complex(scene):
    wings_meta = []
    for (name, x0, x1, z0, z1) in DEZ_WINGS:
        styl = "east" if "east" in name else "cream"
        w = add_dez_wing(scene, x0, x1, z0, z1, name, style=styl)
        w["name"] = name
        wings_meta.append(w)
    wW, wN, wE = wings_meta[0], wings_meta[1], wings_meta[2]
    # Detailed ribbon facades (exposed outer faces)
    add_dez_facade(scene, (5016.0, -4052.0), (5016.0, -3898.0), -1.0, 0.0, wW["gmin"], wW["y_wall"], accent_red=True, bay_w=4.6)
    add_dez_facade(scene, (5064.0, -4052.0), (5016.0, -4052.0), 0.0, -1.0, wW["gmin"], wW["y_wall"], accent_red=False, bay_w=4.2)
    add_dez_facade(scene, (5064.0, -3898.0), (5064.0, -4052.0), 1.0, 0.0, wW["gmin"], wW["y_wall"], accent_red=False, bay_w=4.4)
    add_dez_facade(scene, (5016.0, -3794.0), (5208.0, -3794.0), 0.0, 1.0, wN["gmin"], wN["y_wall"], accent_red=True, bay_w=4.4)
    add_dez_facade(scene, (5208.0, -3794.0), (5208.0, -3898.0), 1.0, 0.0, wN["gmin"], wN["y_wall"], accent_red=False, bay_w=4.6)
    add_dez_facade(scene, (5152.0, -3898.0), (5064.0, -3898.0), 0.0, -1.0, wN["gmin"], wN["y_wall"], accent_red=True, bay_w=4.4)
    # East wing darker graphite/service cladding facades
    add_dez_facade(scene, (5212.0, -3898.0), (5212.0, -4004.0), 1.0, 0.0, wE["gmin"], wE["y_wall"], accent_red=True, bay_w=4.8, style="east")
    add_dez_facade(scene, (5212.0, -4004.0), (5152.0, -4004.0), 0.0, -1.0, wE["gmin"], wE["y_wall"], accent_red=False, bay_w=4.6, style="east")
    add_dez_facade(scene, (5152.0, -4004.0), (5152.0, -3898.0), -1.0, 0.0, wE["gmin"], wE["y_wall"], accent_red=False, bay_w=4.8, style="east")
    # Entrance portals at verified asphalt-clear locations
    add_dez_portal(scene, 5048.0, -3794.0, 0.0, 1.0, 9.5, "SignReweDE", canopy_depth=2.4, height=4.9)
    add_dez_portal(scene, 5172.0, -3794.0, 0.0, 1.0, 11.5, "SignDezMainDE", canopy_depth=2.4, height=5.0)
    add_dez_portal(scene, 5016.0, -4028.0, -1.0, 0.0, 10.0, "SignDezEntranceDE", canopy_depth=2.5, height=4.9)
    add_dez_portal(scene, 5016.0, -3956.0, -1.0, 0.0, 10.0, "SignDezCornerDE", canopy_depth=2.5, height=4.9)
    add_dez_portal(scene, 5101.0, -3898.0, 0.0, -1.0, 11.5, "SignDezCornerDE", canopy_depth=2.4, height=4.8)
    add_dez_portal(scene, 5212.0, -3960.0, 1.0, 0.0, 10.0, "SignDezMainDE", canopy_depth=2.5, height=4.9)
    # Cycle 6: iconic main DEZ entrance portal on east face of west wing (commons_05 photo match)
    add_dez_main_portal(scene)
    # Tall integrated multi-bay recessed glazed south atrium + curved glass/steel canopy (Cycle 3)
    rot = add_dez_south_atrium(scene, cx=5098.0)
    # Roof skylights, HVAC & east-wing cooling towers
    add_dez_rooftop_details(scene, wings_meta)
    # Cycle 6: dimensional red steel parapet letters DEZ on west & south roof edges for 45-deg overview
    add_dez_parapet_letters(scene, wings_meta)
    # Roof parapet big secondary signs on main wing south face (installed above cornice)
    _fascia(scene, 5048.0, wN["y_wall"] - 0.05, -3794.0 + 0.28, 0.0, 1.0, 7.2, 1.38, "SignReweDE", depth=0.24)
    _fascia(scene, 5174.0, wN["y_wall"] - 0.05, -3794.0 + 0.28, 0.0, 1.0, 8.8, 1.42, "SignDezMainDE", depth=0.24)
    _fascia(scene, 5040.0, wW["y_wall"] - 0.05, -4052.0 - 0.28, 0.0, -1.0, 8.2, 1.38, "SignDezEntranceDE", depth=0.24)
    _fascia(scene, 5016.0 - 0.28, wW["y_wall"] - 0.05, -3975.0, -1.0, 0.0, 8.2, 1.42, "SignDezCornerDE", depth=0.24)
    _fascia(scene, 5212.0 + 0.28, wE["y_wall"] - 0.05, -3951.0, 1.0, 0.0, 8.5, 1.40, "SignDezCornerDE", depth=0.24)
    return wings_meta, rot


# ==============================================================================
# Guards for street props / trees / curbs
# ==============================================================================
ALL_TREES = []
ALL_LAMPS = []
FSB_DATA_CACHE = None


def get_fsb_data():
    global FSB_DATA_CACHE
    if FSB_DATA_CACHE is None:
        p = os.path.join(BUILD_DIR, "fsb_sector.json")
        with open(p, "r", encoding="utf-8") as f:
            FSB_DATA_CACHE = json.load(f)
    return FSB_DATA_CACHE


def make_guard(scene, domain):
    dx0, dx1, dz0, dz1 = domain
    fsb = scene.fsb

    def in_dom(x, z, margin=1.2):
        return dx0 + margin <= x <= dx1 - margin and dz0 + margin <= z <= dz1 - margin

    def occ_hit(occ, x, z, pad=0.8):
        for (bx0, bx1, bz0, bz1) in occ:
            if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
                return True
        return False

    def clear_spot(occ, x, z, pad=1.0, occ_pad=0.6):
        if not in_dom(x, z, 0.8):
            return False
        if fsb.has_asphalt_pad(x, z, pad=pad):
            return False
        if occ_hit(occ, x, z, occ_pad):
            return False
        return True

    def place_prop(occ, x, z, fn, pad=1.0, occ_pad=0.8, ring=0.0, **kwargs):
        cands = [(x, z)]
        for rr in (0.8, 1.5, 2.3, 3.2, 4.2, 5.4):
            for k in range(8):
                a = math.tau * k / 8.0
                cands.append((x + rr * math.cos(a), z + rr * math.sin(a)))
        for (px, pz) in cands:
            if not clear_spot(occ, px, pz, pad=pad, occ_pad=occ_pad):
                continue
            if ring > 0.0:
                bad = False
                for k in range(16):
                    a = math.tau * k / 16.0
                    if fsb.has_asphalt_pad(px + ring * math.cos(a), pz + ring * math.sin(a), pad=0.15):
                        bad = True
                        break
                if bad:
                    continue
            try:
                if getattr(fn, "__self__", None) is not None:
                    fn((px, pz), **kwargs)
                else:
                    fn(scene, (px, pz), **kwargs)
                return (px, pz)
            except Exception as exc:
                print(f"  [WARN] prop {fn.__name__} at ({px:.1f},{pz:.1f}): {exc}", flush=True)
                return None
        return None

    return in_dom, occ_hit, clear_spot, place_prop


def fill_trees(scene, domain, occ, target, seed, min_sep=6.8, pad=1.6):
    dx0, dx1, dz0, dz1 = domain
    rng = random.Random(seed)
    cands = []
    x = dx0 + 2.5
    while x < dx1 - 2.5:
        z = dz0 + 2.5
        while z < dz1 - 2.5:
            cands.append((x + rng.uniform(-2.2, 2.2), z + rng.uniform(-2.2, 2.2)))
            z += 7.5
        x += 7.5
    rng.shuffle(cands)
    fsb = scene.fsb
    added = 0
    species_list = ("linden", "oak", "linden", "birch", "linden", "oak")
    for (x, z) in cands:
        if added >= target:
            break
        if not (dx0 + 2.0 <= x <= dx1 - 2.0 and dz0 + 2.0 <= z <= dz1 - 2.0):
            continue
        if fsb.has_asphalt_pad(x, z, pad=pad):
            continue
        bad = False
        for (bx0, bx1, bz0, bz1) in occ:
            if bx0 - 1.5 <= x <= bx1 + 1.5 and bz0 - 1.5 <= z <= bz1 + 1.5:
                bad = True
                break
        if bad:
            continue
        if any(math.hypot(x - tx, z - tz) < min_sep for (tx, tz) in ALL_TREES):
            continue
        sp = species_list[added % len(species_list)]
        try:
            scene.add_tree((round(x, 2), round(z, 2)), species=sp, scale=round(rng.uniform(0.80, 1.12), 3),
                           yaw_deg=round((x * 37.0 + z * 13.0) % 360.0, 1))
            ALL_TREES.append((x, z))
            added += 1
        except Exception as exc:
            print(f"  [WARN] tree at ({x:.1f},{z:.1f}): {exc}", flush=True)
    return added


def fill_lamps(scene, domain, occ, target, seed, spacing_min=24.0, height=8.2):
    dx0, dx1, dz0, dz1 = domain
    rng = random.Random(seed)
    cands = []
    x = dx0 + 5.0
    while x < dx1 - 5.0:
        z = dz0 + 5.0
        while z < dz1 - 5.0:
            cands.append((x, z))
            z += 7.0
        x += 7.0
    rng.shuffle(cands)
    fsb = scene.fsb
    placed = []
    for (x, z) in cands:
        if len(placed) >= target:
            break
        if fsb.has_asphalt_pad(x, z, pad=1.0):
            continue
        # must be roadside: some asphalt within 3.0..5.0 m
        near = False
        for ox, oz in ((3.4, 0), (-3.4, 0), (0, 3.4), (0, -3.4), (2.6, 2.6), (-2.6, 2.6), (2.6, -2.6), (-2.6, -2.6)):
            if fsb.has_asphalt_pad(x + ox, z + oz, pad=0.0):
                near = True
                break
        if not near:
            continue
        bad = False
        for (bx0, bx1, bz0, bz1) in occ:
            if bx0 - 1.4 <= x <= bx1 + 1.4 and bz0 - 1.4 <= z <= bz1 + 1.4:
                bad = True
                break
        if bad:
            continue
        if any(math.hypot(x - px, z - pz) < spacing_min for (px, pz) in ALL_LAMPS):
            continue
        if any(math.hypot(x - px, z - pz) < 11.5 for (px, pz) in scene.lamp_positions):
            continue
        try:
            scene.add_lamp_row([(x, z)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=height)
            ALL_LAMPS.append((x, z))
            placed.append((x, z))
            # Cycle 6: emissive warm LED lens quad at luminaire head (downward-facing, 4 verts)
            gmin_l = float(fsb.hgt_at(x, z))
            hx_l = x + 1.55 + 0.16
            yh_l = gmin_l + height - 0.024
            _quad(scene, (hx_l - 0.20, yh_l, z - 0.085), (hx_l + 0.20, yh_l, z - 0.085),
                  (hx_l + 0.20, yh_l, z + 0.085), (hx_l - 0.20, yh_l, z + 0.085),
                  "LampHeadLEDDE", uv_scale=1.0, expected_n=(0, -1, 0))
        except Exception as exc:
            print(f"  [WARN] lamp at ({x:.1f},{z:.1f}): {exc}", flush=True)
    return len(placed)


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def add_stvo_clean(scene, pos_xz, yaw=0.0, code="Z205", height=2.2):
    """Grounded German StVO sign on galvanized pole with atlas plate (attached clamps, zero floaters)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    fsb = scene.fsb
    g_vals = [float(fsb.hgt_at(wx + ox, wz + oz)) for ox, oz in ((0, 0), (0.35, 0), (-0.35, 0), (0, 0.35), (0, -0.35))]
    gmin = min(g_vals)
    anchor = gmin - 0.24
    _cyl(scene, wx, wz, anchor, gmin + height + 0.08, 0.032, "GalvSteelDE", segs=8, uv_scale=2.0)
    code = str(code)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = STVO_UV.get(code, STVO_UV["Z205"])
    rad = math.radians(float(yaw))
    fx, fz = math.cos(rad), -math.sin(rad)
    tx, tz = -fz, fx
    cy = gmin + height - 0.40
    hw, hh = pw * 0.5, ph * 0.5
    front_d, back_d = 0.030, 0.012

    def P(su, sv, fn):
        return (wx + tx * su * hw + fx * fn, cy + sv * hh, wz + tz * su * hw + fz * fn)

    _quad(scene, P(-1, -1, front_d), P(1, -1, front_d), P(1, 1, front_d), P(-1, 1, front_d),
          "StvoSignsAtlasDE", expected_n=(fx, 0, fz), uv_rect=(u0, v0, u1, v1))
    _quad(scene, P(1, -1, back_d), P(-1, -1, back_d), P(-1, 1, back_d), P(1, 1, back_d),
          "SignBackDE", expected_n=(-fx, 0, -fz))
    _quad(scene, P(-1, 1, back_d), P(1, 1, back_d), P(1, 1, front_d), P(-1, 1, front_d), "SignBackDE", expected_n=(0, 1, 0))
    _quad(scene, P(-1, -1, front_d), P(1, -1, front_d), P(1, -1, back_d), P(-1, -1, back_d), "SignBackDE", expected_n=(0, -1, 0))
    _quad(scene, P(-1, -1, front_d), P(-1, 1, front_d), P(-1, 1, back_d), P(-1, -1, back_d), "SignBackDE", expected_n=(tx, 0, tz))
    _quad(scene, P(1, 1, front_d), P(1, -1, front_d), P(1, -1, back_d), P(1, 1, back_d), "SignBackDE", expected_n=(-tx, 0, -tz))
    for dy in (-0.16, 0.16):
        _box(scene, wx - 0.025, wx + 0.025, cy + dy - 0.02, cy + dy + 0.02,
             wz - 0.025, wz + 0.025, "GalvSteelDE", 2.0, skip_bottom=False)
    scene.prop_anchors.append({
        "kind": "stvo_" + code, "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor, 3),
        "bottom_y": round(anchor, 3), "embed_m": 0.24,
    })
    return {"anchor_y": anchor, "min_ground_y": gmin}


def shelter_spot_clear(scene, occ, cx, cz, yaw=0.0, bays=2, pad=0.20, occ_pad=0.25):
    fsb = scene.fsb
    L = bays * 2.65
    D = 1.65
    hx = L * 0.5 + 0.42
    hy = D * 0.5 + 0.50
    r = math.radians(yaw)
    c_, s_ = math.cos(r), math.sin(r)
    for i in range(11):
        for j in range(7):
            lx = -hx + 2.0 * hx * i / 10.0
            ly = -hy + 2.0 * hy * j / 6.0
            dx = lx * c_ - ly * s_
            dz = -(lx * s_ + ly * c_)
            px, pz = cx + dx, cz + dz
            if fsb.has_asphalt_pad(px, pz, pad=pad):
                return False
            for (bx0, bx1, bz0, bz1) in occ:
                if bx0 - occ_pad <= px <= bx1 + occ_pad and bz0 - occ_pad <= pz <= bz1 + occ_pad:
                    return False
    return True


# Verified flat 18m curb candidate lines from FSB probe: ("H"|"V", x, z)
CURB_LINES = [
    ["H", 5025, -3764.0], ["H", 5133, -3760.0], ["H", 5061, -3756.0], ["H", 5025, -3748.0], ["H", 5121, -3744.0],
    ["H", 5061, -3740.0], ["H", 4848, -3736.0], ["H", 5127, -3732.0], ["H", 4842, -3728.0], ["V", 4465.0, -3928],
    ["V", 4555.0, -4240], ["V", 4560.0, -4030], ["V", 4580.0, -3808], ["V", 4645.0, -4204], ["V", 4645.0, -4180],
    ["V", 4645.0, -4156], ["V", 4655.0, -4240], ["V", 4655.0, -4210], ["V", 4695.0, -4180], ["V", 4725.0, -4198],
    ["V", 4785.0, -3772], ["V", 4825.0, -4060], ["V", 4920.0, -3928], ["V", 4990.0, -3970], ["V", 4995.0, -3892],
    ["V", 5000.0, -4012], ["V", 5000.0, -3952], ["V", 5000.0, -3820], ["V", 5005.0, -3964], ["V", 5010.0, -4000],
    ["V", 5010.0, -3808], ["V", 5015.0, -3946], ["V", 5125.0, -4108], ["V", 5135.0, -4108], ["V", 5150.0, -3946],
    ["H", 4422, -4240.0], ["H", 4764, -4212.0], ["H", 4692, -4168.0], ["H", 5127, -4120.0], ["H", 4620, -4108.0],
    ["H", 4488, -4104.0], ["H", 4410, -4100.0], ["H", 4566, -4096.0], ["H", 4410, -4092.0], ["H", 5151, -4084.0],
    ["V", 5150.0, -3922], ["V", 5220.0, -3934], ["V", 5220.0, -3910], ["V", 5220.0, -3886], ["V", 5220.0, -3862],
    ["V", 5230.0, -3994], ["V", 5230.0, -3970], ["V", 5325.0, -4204], ["H", 5175, -3788.0], ["H", 4980, -3824.0],
]


def add_curbs(scene, domain, occ, block_key, max_n=8):
    """Legacy fallback straight curb segments on verified flat clear strips."""
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    n_added = 0
    for (kind, x, z) in CURB_LINES:
        if n_added >= max_n:
            break
        if kind == "H":
            p0, p1 = (x, z), (x + 18.0, z)
        else:
            p0, p1 = (x, z), (x, z + 18.0)
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if not (dx0 + 1.5 <= mx <= dx1 - 1.5 and dz0 + 1.5 <= mz <= dz1 - 1.5):
            continue
        if any(not (dx0 + 0.8 <= p[0] <= dx1 - 0.8 and dz0 + 0.8 <= p[1] <= dz1 - 0.8) for p in (p0, p1)):
            continue
        ok = True
        prev_y = None
        for k in range(19):
            t = k / 18.0
            px = p0[0] + (p1[0] - p0[0]) * t
            pz = p0[1] + (p1[1] - p0[1]) * t
            if fsb.has_asphalt_pad(px, pz, pad=1.1):
                ok = False
                break
            for (bx0, bx1, bz0, bz1) in occ:
                if bx0 - 0.5 <= px <= bx1 + 0.5 and bz0 - 0.5 <= pz <= bz1 + 0.5:
                    ok = False
                    break
            if not ok:
                break
            y = float(fsb.surface_y(px, pz, mode="max_ground"))
            if prev_y is not None and abs(y - prev_y) > 0.026:
                ok = False
                break
            prev_y = y
        if not ok:
            continue
        try:
            scene.add_curb_ribbon([p0, p1], curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
            n_added += 1
        except Exception as exc:
            print(f"  [WARN] curb {kind} {x},{z}: {exc}", flush=True)
    return n_added


def add_explicit_flat_curbs(scene, domain, occ, run_specs, add_apron=True, max_verts=2600,
                            pad_clear=0.10, max_step=0.014, max_curv=0.055, min_len=14.0):
    """Cycle 5: explicit verified-flat smooth granite curb runs along named road edges
    (Leuschnerstr. / Frankfurter Str.), strictly checked for zero asphalt intrusion and 0 curb_wavy."""
    from mapkit import streets as _mk_streets
    from mapkit.terrain_math import sample_asphalt_y as _sample_asph_y

    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    fsbd = get_fsb_data()
    edges = fsbd.get("road_edges") or []
    placed = []
    used_pts = []
    verts_used = 0
    for (eid, side) in run_specs:
        if verts_used >= max_verts:
            break
        e = None
        for cand in edges:
            if cand.get("edge_id") == eid:
                e = cand
                break
        if e is None:
            continue
        w = float(e.get("width_m") or 0.0)
        if w < 4.0 or w > 18.0:
            continue
        pts = [(float(p[0]), float(p[2])) for p in (e.get("pts") or [])]
        if len(pts) < 2:
            continue
        cum = [0.0]
        for i in range(1, len(pts)):
            cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        L = cum[-1]
        if L < 12.0:
            continue
        n_c = max(2, int(round(L / 1.5)))
        centers = []
        for k in range(n_c + 1):
            s = L * k / n_c
            idx = 0
            while idx < len(cum) - 2 and cum[idx + 1] < s:
                idx += 1
            seg = max(1e-6, cum[idx + 1] - cum[idx])
            t = max(0.0, min(1.0, (s - cum[idx]) / seg))
            centers.append((pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * t,
                            pts[idx][1] + (pts[idx + 1][1] - pts[idx][1]) * t))
        off = (0.5 * w + 0.28) * side
        chain = []
        for k, (px, pz) in enumerate(centers):
            i0 = max(0, k - 1)
            i1 = min(len(centers) - 1, k + 1)
            tx, tz = centers[i1][0] - centers[i0][0], centers[i1][1] - centers[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl
            chain.append((px + nx * off, pz + nz * off))
        prof = _mk_streets.smooth_road_edge_y(fsb, chain, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
        yt = [float(v) for v in prof["y_top"]]
        n_yt = len(yt)
        cur = []
        runs = []
        for k, (cx, cz) in enumerate(chain):
            yk = yt[min(k, n_yt - 1)]
            yp = yt[min(k - 1, n_yt - 1)] if k > 0 else yk
            ok_v = (dx0 + 1.2 <= cx <= dx1 - 1.2 and dz0 + 1.2 <= cz <= dz1 - 1.2)
            if ok_v and fsb.has_asphalt_pad(cx, cz, pad=pad_clear):
                ok_v = False
            if ok_v and any(bx0 - 0.70 <= cx <= bx1 + 0.70 and bz0 - 0.70 <= cz <= bz1 + 0.70 for bx0, bx1, bz0, bz1 in occ):
                ok_v = False
            if ok_v and len(cur) > 0 and abs(yk - yp) > max_step:
                ok_v = False
            if ok_v:
                ay = _sample_asph_y(fsb, cx, cz)
                if abs(ay - float(fsb.hgt_at(cx, cz))) > 0.55:
                    ok_v = False
            if ok_v:
                cur.append((cx, cz))
            else:
                if len(cur) >= 10:
                    runs.append(cur)
                cur = []
        if len(cur) >= 10:
            runs.append(cur)
        for run in runs:
            if verts_used >= max_verts:
                break
            for st in range(0, len(run), 34):
                if verts_used >= max_verts:
                    break
                rpts = run[st:st + 38]
                if len(rpts) < 10:
                    continue
                rlen = sum(math.hypot(rpts[i + 1][0] - rpts[i][0], rpts[i + 1][1] - rpts[i][1])
                           for i in range(len(rpts) - 1))
                if rlen < min_len:
                    continue
                if any(math.hypot(px - ux_, pz - uz_) < 8.0 for (px, pz) in rpts for (ux_, uz_) in used_pts):
                    continue
                est_v = len(rpts) * 20
                if verts_used + est_v > max_verts:
                    continue
                prof2 = _mk_streets.smooth_road_edge_y(fsb, rpts, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
                pts2 = [(float(p[0]), float(p[1])) for p in prof2["pts_xz"]]
                yt2 = [float(v) for v in prof2["y_top"]]
                if len(yt2) < 8:
                    continue
                if any(fsb.has_asphalt_pad(px, pz, pad=pad_clear - 0.01) for (px, pz) in pts2):
                    continue
                ms = max(abs(yt2[i + 1] - yt2[i]) for i in range(len(yt2) - 1))
                if ms > max_step:
                    continue
                ds = [max(0.2, float(prof2["s"][i + 1] - prof2["s"][i])) for i in range(len(yt2) - 1)]
                wc = 0.0
                for i in range(1, len(yt2) - 1):
                    d2 = 2.0 * abs((yt2[i + 1] - yt2[i]) / ds[i] - (yt2[i] - yt2[i - 1]) / ds[i - 1]) / (ds[i] + ds[i - 1])
                    if d2 > wc:
                        wc = d2
                if wc > max_curv:
                    continue
                try:
                    scene.add_curb_ribbon(rpts, curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
                    if add_apron:
                        apron_w = 1.55
                        sgn_side = -1.0
                        m_i = len(rpts) // 2
                        p_a, p_b = rpts[max(0, m_i - 1)], rpts[min(len(rpts) - 1, m_i + 1)]
                        ttx, ttz = p_b[0] - p_a[0], p_b[1] - p_a[1]
                        ttl = math.hypot(ttx, ttz) or 1.0
                        pnx, pnz = -ttz / ttl, ttx / ttl
                        if fsb.has_asphalt_pad(rpts[m_i][0] + pnx * 0.8, rpts[m_i][1] + pnz * 0.8, pad=0.0):
                            sgn_side = 1.0
                        else:
                            sgn_side = -1.0
                        apron_pts = []
                        def flush_apron(a_pts):
                            if len(a_pts) < 8:
                                return
                            for j in range(len(a_pts) - 1):
                                c0x_, c0z_, o0x, o0z, _, _, y0_ = a_pts[j]
                                c1x_, c1z_, o1x, o1z, _, _, y1_ = a_pts[j + 1]
                                _quad(scene, (c0x_, y0_ - 0.015, c0z_), (c1x_, y1_ - 0.015, c1z_),
                                      (o1x, y1_ - 0.04, o1z), (o0x, y0_ - 0.04, o0z),
                                      "granite_de", uv_scale=2.0, expected_n=(0, 1, 0))
                                _quad(scene, (o0x, y0_ - 0.42, o0z), (o1x, y1_ - 0.42, o1z),
                                      (o1x, y1_ - 0.04, o1z), (o0x, y0_ - 0.04, o0z),
                                      "granite_de", uv_scale=1.5, expected_n=(a_pts[j][4], 0, a_pts[j][5]))
                        for k, (cx, cz) in enumerate(rpts):
                            k0, k1 = max(0, k - 1), min(len(rpts) - 1, k + 1)
                            tx_, tz_ = rpts[k1][0] - rpts[k0][0], rpts[k1][1] - rpts[k0][1]
                            tl_ = math.hypot(tx_, tz_) or 1.0
                            nax, naz = -tz_ / tl_ * sgn_side, tx_ / tl_ * sgn_side
                            ox, oz = cx + nax * (apron_w + 0.10), cz + naz * (apron_w + 0.10)
                            ok_a = (dx0 + 0.8 <= ox <= dx1 - 0.8 and dz0 + 0.8 <= oz <= dz1 - 0.8)
                            if ok_a and fsb.has_asphalt_pad(ox, oz, pad=0.04):
                                ok_a = False
                            if ok_a and any(bx0 - 0.15 <= ox <= bx1 + 0.15 and bz0 - 0.15 <= oz <= bz1 + 0.15 for bx0, bx1, bz0, bz1 in occ):
                                ok_a = False
                            if ok_a:
                                apron_pts.append((cx, cz, ox, oz, nax, naz, yt2[min(k, len(yt2) - 1)]))
                            else:
                                flush_apron(apron_pts)
                                verts_used += len(apron_pts) * 10
                                apron_pts = []
                        flush_apron(apron_pts)
                        verts_used += len(apron_pts) * 10
                    placed.append((eid, round(rlen, 1)))
                    used_pts.extend(rpts)
                    verts_used += est_v
                except Exception as exc:
                    print(f"  [WARN] explicit curb edge={eid} L={rlen:.0f}: {exc}", flush=True)
    return len(placed)


def add_road_curbs(scene, domain, occ, max_edges=10, max_verts=3000, smooth_sigma=3.5, width=0.18, curb_h=0.12, add_apron=True):
    """Cycle 3: continuous smooth curbs + lightweight granite/paver sidewalk apron strips behind curbs."""
    from mapkit import streets as _mk_streets
    from mapkit.terrain_math import sample_asphalt_y as _sample_asph_y

    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    fsbd = get_fsb_data()
    edges = fsbd.get("road_edges") or []
    cands = []
    for e in edges:
        w = float(e.get("width_m") or 0.0)
        if w < 5.0 or w > 18.0:
            continue
        raw_pts = e.get("pts") or []
        pts = []
        for p in raw_pts:
            q = (float(p[0]), float(p[2]))
            if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 0.2:
                pts.append(q)
        if len(pts) < 2:
            continue
        cum = [0.0]
        for i in range(1, len(pts)):
            cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        L = cum[-1]
        if L < 16.0:
            continue
        rc = str(e.get("road_class") or "")
        prio = 0 if rc in ("secondary", "residential") else (1 if rc == "service" else 2)
        cands.append((prio, -L, rc, w, e.get("edge_id"), pts, cum, L))
    cands.sort(key=lambda t: (t[0], t[1]))

    placed_runs = []
    used_pts = []
    verts_used = 0
    for (prio, neg_L, rc, w, eid, pts, cum, L) in cands:
        if len(placed_runs) >= max_edges or verts_used >= max_verts:
            break
        # Dense centerline resampling (~1.5 m) so smooth_road_edge_y has zero coarse corner spikes
        n_c = max(2, int(round(L / 1.5)))
        centers = []
        for k in range(n_c + 1):
            s = L * k / n_c
            idx = 0
            while idx < len(cum) - 2 and cum[idx + 1] < s:
                idx += 1
            seg = max(1e-6, cum[idx + 1] - cum[idx])
            t = max(0.0, min(1.0, (s - cum[idx]) / seg))
            centers.append((pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * t,
                            pts[idx][1] + (pts[idx + 1][1] - pts[idx][1]) * t))
        for side in (1.0, -1.0):
            if len(placed_runs) >= max_edges or verts_used >= max_verts:
                break
            off = (0.5 * w + 0.28) * side
            chain = []
            for k, (px, pz) in enumerate(centers):
                i0 = max(0, k - 1)
                i1 = min(len(centers) - 1, k + 1)
                tx, tz = centers[i1][0] - centers[i0][0], centers[i1][1] - centers[i0][1]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = -tz / tl, tx / tl
                chain.append((px + nx * off, pz + nz * off))
            prof = _mk_streets.smooth_road_edge_y(fsb, chain, sigma_m=smooth_sigma, max_curv=0.015, curb_h=curb_h)
            yt = [float(v) for v in prof["y_top"]]
            n_yt = len(yt)
            cur = []
            runs = []
            for k, (cx, cz) in enumerate(chain):
                yk = yt[min(k, n_yt - 1)]
                yprev = yt[min(k - 1, n_yt - 1)] if k > 0 else yk
                ok_v = (dx0 + 1.2 <= cx <= dx1 - 1.2 and dz0 + 1.2 <= cz <= dz1 - 1.2)
                if ok_v and fsb.has_asphalt_pad(cx, cz, pad=0.06):
                    ok_v = False
                if ok_v and any(bx0 - 0.65 <= cx <= bx1 + 0.65 and bz0 - 0.65 <= cz <= bz1 + 0.65 for bx0, bx1, bz0, bz1 in occ):
                    ok_v = False
                if ok_v and len(cur) > 0 and abs(yk - yprev) > 0.015:
                    ok_v = False
                if ok_v:
                    ay = _sample_asph_y(fsb, cx, cz)
                    if abs(ay - float(fsb.hgt_at(cx, cz))) > 0.60:
                        ok_v = False
                if ok_v:
                    cur.append((cx, cz))
                else:
                    if len(cur) >= 14:
                        runs.append(cur)
                    cur = []
            if len(cur) >= 14:
                runs.append(cur)
            for run in runs:
                if len(placed_runs) >= max_edges or verts_used >= max_verts:
                    break
                rpts = list(run)
                # Trim to a max of ~95 m per ribbon to keep bounding noise low and cover more streets
                rlen = sum(math.hypot(rpts[i + 1][0] - rpts[i][0], rpts[i + 1][1] - rpts[i][1]) for i in range(len(rpts) - 1))
                if rlen < 16.0:
                    continue
                if any(math.hypot(px - ux_, pz - uz_) < 8.0 for (px, pz) in rpts for (ux_, uz_) in used_pts):
                    continue
                est_v = len(rpts) * 20
                if verts_used + est_v > max_verts:
                    continue
                # Re-validate the exact run profile that add_curb_ribbon will emit (guarantees 0 curb_wavy)
                prof2 = _mk_streets.smooth_road_edge_y(fsb, rpts, sigma_m=smooth_sigma, max_curv=0.015, curb_h=curb_h)
                yt2 = [float(v) for v in prof2["y_top"]]
                if len(yt2) < 8:
                    continue
                if max(abs(yt2[i + 1] - yt2[i]) for i in range(len(yt2) - 1)) > 0.016:
                    continue
                ds = [max(0.2, float(prof2["s"][i + 1] - prof2["s"][i])) for i in range(len(yt2) - 1)]
                worst_curv = 0.0
                for i in range(1, len(yt2) - 1):
                    d2 = 2.0 * abs((yt2[i + 1] - yt2[i]) / ds[i] - (yt2[i] - yt2[i - 1]) / ds[i - 1]) / (ds[i] + ds[i - 1])
                    if d2 > worst_curv:
                        worst_curv = d2
                if worst_curv > 0.060:
                    continue
                try:
                    scene.add_curb_ribbon(rpts, curb_h=curb_h, width=width, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
                    # Cycle 3: add lightweight paver sidewalk apron behind smooth curb (1.75 m wide, asphalt-free)
                    if add_apron:
                        apron_w = 1.75
                        # determine outward side of rpts (away from road centerline) using road asphalt test
                        sgn_side = -1.0
                        # sample first valid run midpoint
                        m_i = len(rpts) // 2
                        p_a, p_b = rpts[max(0, m_i - 1)], rpts[min(len(rpts) - 1, m_i + 1)]
                        ttx, ttz = p_b[0] - p_a[0], p_b[1] - p_a[1]
                        ttl = math.hypot(ttx, ttz) or 1.0
                        pnx, pnz = -ttz / ttl, ttx / ttl
                        if fsb.has_asphalt_pad(rpts[m_i][0] + pnx * 0.8, rpts[m_i][1] + pnz * 0.8, pad=0.0):
                            sgn_side = 1.0
                        else:
                            sgn_side = -1.0
                        # emit apron ribbon only along samples where outer strip is clear of asphalt & occ
                        apron_pts = []
                        apron_ys = []
                        for k, (cx, cz) in enumerate(rpts):
                            k0, k1 = max(0, k - 1), min(len(rpts) - 1, k + 1)
                            tx_, tz_ = rpts[k1][0] - rpts[k0][0], rpts[k1][1] - rpts[k0][1]
                            tl_ = math.hypot(tx_, tz_) or 1.0
                            nax, naz = -tz_ / tl_ * sgn_side, tx_ / tl_ * sgn_side
                            ox, oz = cx + nax * (apron_w + 0.10), cz + naz * (apron_w + 0.10)
                            ok_a = (dx0 + 0.8 <= ox <= dx1 - 0.8 and dz0 + 0.8 <= oz <= dz1 - 0.8)
                            if ok_a and fsb.has_asphalt_pad(ox, oz, pad=0.04):
                                ok_a = False
                            if ok_a and any(bx0 - 0.15 <= ox <= bx1 + 0.15 and bz0 - 0.15 <= oz <= bz1 + 0.15 for bx0, bx1, bz0, bz1 in occ):
                                ok_a = False
                            if ok_a:
                                apron_pts.append((cx, cz, ox, oz, nax, naz, yt[min(k, n_yt - 1)]))
                            else:
                                if len(apron_pts) >= 8:
                                    # emit current strip
                                    for j in range(len(apron_pts) - 1):
                                        c0x_, c0z_, o0x, o0z, _, _, y0_ = apron_pts[j]
                                        c1x_, c1z_, o1x, o1z, _, _, y1_ = apron_pts[j + 1]
                                        # top paver quad (slight slope above terrain, below curb top)
                                        _quad(scene, (c0x_, y0_ - 0.015, c0z_), (c1x_, y1_ - 0.015, c1z_),
                                              (o1x, y1_ - 0.04, o1z), (o0x, y0_ - 0.04, o0z),
                                              "granite_de", uv_scale=2.0, expected_n=(0, 1, 0))
                                        # outer drop skirt (buried)
                                        _quad(scene, (o0x, y0_ - 0.42, o0z), (o1x, y1_ - 0.42, o1z),
                                              (o1x, y1_ - 0.04, o1z), (o0x, y0_ - 0.04, o0z),
                                              "granite_de", uv_scale=1.5, expected_n=(apron_pts[j][4], 0, apron_pts[j][5]))
                                    verts_used += len(apron_pts) * 10
                                apron_pts = []
                        if len(apron_pts) >= 8:
                            for j in range(len(apron_pts) - 1):
                                c0x_, c0z_, o0x, o0z, _, _, y0_ = apron_pts[j]
                                c1x_, c1z_, o1x, o1z, _, _, y1_ = apron_pts[j + 1]
                                _quad(scene, (c0x_, y0_ - 0.015, c0z_), (c1x_, y1_ - 0.015, c1z_),
                                      (o1x, y1_ - 0.04, o1z), (o0x, y0_ - 0.04, o0z),
                                      "granite_de", uv_scale=2.0, expected_n=(0, 1, 0))
                                _quad(scene, (o0x, y0_ - 0.42, o0z), (o1x, y1_ - 0.42, o1z),
                                      (o1x, y1_ - 0.04, o1z), (o0x, y0_ - 0.04, o0z),
                                      "granite_de", uv_scale=1.5, expected_n=(apron_pts[j][4], 0, apron_pts[j][5]))
                            verts_used += len(apron_pts) * 10
                    placed_runs.append((eid, round(rlen, 1)))
                    used_pts.extend(rpts)
                    verts_used += est_v
                except Exception as exc:
                    print(f"  [WARN] road curb {rc} L={rlen:.0f}: {exc}", flush=True)
    return len(placed_runs)


# ==============================================================================
# Cycle 2 Transit & Road Infrastructure: Tram Rails, Catenary, Zebras, Platforms
# ==============================================================================
def add_tram_rails(scene, domain):
    """Flush RM_TramRailSteel embedded rail pairs along Frankfurter Str. & Lossetalbahn per FSB tram_rails."""
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    fsbd = get_fsb_data()
    n_segs = 0
    for rail in fsbd.get("tram_rails") or []:
        pts = rail.get("pts") or []
        if len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            x0, _, z0 = pts[i]
            x1, _, z1 = pts[i + 1]
            seg_len = math.hypot(x1 - x0, z1 - z0)
            if seg_len < 0.12:
                continue
            # Subdivide into <= 1.9 m sub-segments so rail strips hug road elevation smoothly
            n_sub = max(1, int(math.ceil(seg_len / 1.9)))
            for si in range(n_sub):
                t0, t1 = si / n_sub, (si + 1) / n_sub
                ax, az = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
                bx, bz = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
                mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
                if not (dx0 + 0.6 <= mx <= dx1 - 0.6 and dz0 + 0.6 <= mz <= dz1 - 0.6):
                    continue
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L < 0.08:
                    continue
                nx, nz = -dz / L, dx / L
                hw = 0.044
                # 1435 mm standard gauge -> +-0.7175 m inner rail pair per track centerline
                for g_off in (-0.7175, 0.7175):
                    px0, pz0 = ax + nx * g_off, az + nz * g_off
                    px1, pz1 = bx + nx * g_off, bz + nz * g_off
                    ry0 = float(fsb.surface_y(px0, pz0, mode="road")) + 0.016
                    ry1 = float(fsb.surface_y(px1, pz1, mode="road")) + 0.016
                    a = (px0 - nx * hw, ry0, pz0 - nz * hw)
                    b = (px0 + nx * hw, ry0, pz0 + nz * hw)
                    c = (px1 + nx * hw, ry1, pz1 + nz * hw)
                    d = (px1 - nx * hw, ry1, pz1 - nz * hw)
                    _quad(scene, a, b, c, d, "RM_TramRailSteel", uv_scale=1.0, expected_n=(0, 1, 0))
                    n_segs += 1
    return n_segs


def add_catenary_masts(scene, domain, occ):
    """Cycle 3: dense symmetric overhead catenary masts, thick wire ribbons & registration arms along Frankfurter Str. & Leuschnerstr."""
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    fsbd = get_fsb_data()
    rails = fsbd.get("tram_rails") or []
    # Merge both parallel rail centerlines (e.g. rail 6 & rail 859, rail 200 & 201) into ~24m chains
    track_chains = []
    for rail in rails:
        pts = [(float(p[0]), float(p[1]), float(p[2])) for p in (rail.get("pts") or [])]
        sub = [p for p in pts if dx0 + 1.2 <= p[0] <= dx1 - 1.2 and dz0 + 1.2 <= p[2] <= dz1 - 1.2]
        if len(sub) < 2:
            continue
        cum = [0.0]
        for i in range(1, len(sub)):
            cum.append(cum[-1] + math.hypot(sub[i][0] - sub[i - 1][0], sub[i][2] - sub[i - 1][2]))
        L = cum[-1]
        if L < 10.0:
            continue
        ns = max(2, int(round(L / 20.0)))
        ch = []
        for k in range(ns + 1):
            s = L * k / ns
            for i in range(len(cum) - 1):
                if cum[i] <= s <= cum[i + 1] or i == len(cum) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = max(0.0, min(1.0, (s - cum[i]) / seg))
                    px = sub[i][0] + (sub[i + 1][0] - sub[i][0]) * t
                    py = sub[i][1] + (sub[i + 1][1] - sub[i][1]) * t
                    pz = sub[i][2] + (sub[i + 1][2] - sub[i][2]) * t
                    ch.append((px, py, pz))
                    break
        track_chains.append((rail.get("rail_idx", 0), ch))

    masts = []
    wire_ribbons = []
    for (ridx, ch) in track_chains:
        chain_masts = []
        for k in range(0, len(ch), 2):
            px, py, pz = ch[k]
            k0, k1 = max(0, k - 1), min(len(ch) - 1, k + 1)
            tx, tz = ch[k1][0] - ch[k0][0], ch[k1][2] - ch[k0][2]
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl
            # Find candidate mast spots on BOTH sides (symmetric pairs where space allows)
            for side in (1.0, -1.0):
                spot = None
                for d in (5.0, 5.8, 4.4, 6.8, 7.8, 8.8):
                    mx, mz = px + nx * d * side, pz + nz * d * side
                    if not (dx0 + 1.2 <= mx <= dx1 - 1.2 and dz0 + 1.2 <= mz <= dz1 - 1.2):
                        continue
                    if fsb.has_asphalt_pad(mx, mz, pad=0.38):
                        continue
                    if any(bx0 - 0.8 <= mx <= bx1 + 0.8 and bz0 - 0.8 <= mz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occ):
                        continue
                    if any(math.hypot(mx - a[0], mz - a[2]) < 12.0 for a in masts):
                        continue
                    if any(math.hypot(mx - a[0], mz - a[2]) < 12.0 for a in chain_masts):
                        continue
                    gy = float(fsb.surface_y(mx, mz, mode="max_ground"))
                    gh = [float(fsb.hgt_at(mx + ox, mz + oz)) for ox, oz in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))]
                    if max(abs(v - gy) for v in gh) > 0.38:
                        continue
                    spot = (mx, mz, gy)
                    break
                if spot is None:
                    continue
                mx, mz, gy = spot
                mast_h = 8.6
                _cyl(scene, mx, mz, gy - 0.55, gy + mast_h, 0.115, "CatenaryMastDE", segs=8, uv_scale=2.0)
                # Cantilever beam bar toward track
                ax0, az0 = mx, mz
                ax1, az1 = px, pz
                arm_len = math.hypot(ax1 - ax0, az1 - az0)
                alx, alz = (ax1 - ax0) / (arm_len or 1.0), (az1 - az0) / (arm_len or 1.0)
                al_nx, al_nz = -alz, alx
                ahw = 0.05
                ay0, ay1 = gy + 6.50, gy + 6.38
                _quad(scene, (ax0 - al_nx * ahw, ay0 + ahw, az0 - al_nz * ahw), (ax1 - al_nx * ahw, ay1 + ahw, az1 - al_nz * ahw),
                      (ax1 + al_nx * ahw, ay1 + ahw, az1 + al_nz * ahw), (ax0 + al_nx * ahw, ay0 + ahw, az0 + al_nz * ahw),
                      "CatenaryMastDE", uv_scale=2.0, expected_n=(0, 1, 0))
                _quad(scene, (ax0 - al_nx * ahw, ay0 - ahw, az0 - al_nz * ahw), (ax1 - al_nx * ahw, ay1 - ahw, az1 - al_nz * ahw),
                      (ax1 - al_nx * ahw, ay1 + ahw, az1 - al_nz * ahw), (ax0 - al_nx * ahw, ay0 + ahw, az0 - al_nz * ahw),
                      "CatenaryMastDE", uv_scale=2.0, expected_n=(-al_nx, 0, -al_nz))
                _quad(scene, (ax0 + al_nx * ahw, ay0 - ahw, az0 + al_nz * ahw), (ax1 + al_nx * ahw, ay1 - ahw, az1 + al_nz * ahw),
                      (ax1 + al_nx * ahw, ay1 + ahw, az1 + al_nz * ahw), (ax0 + al_nx * ahw, ay0 + ahw, az0 + al_nz * ahw),
                      "CatenaryMastDE", uv_scale=2.0, expected_n=(al_nx, 0, al_nz))
                # Diagonal steady arm & registration bracket from mast top to contact wire point
                bx_top, bz_top = mx, mz
                by_top = gy + 7.75
                cx_w, cy_w, cz_w = px, gy + 5.85, pz
                # registration bar (short horizontal bar at contact-wire height with 2 droppers)
                r_hw = 0.62
                _quad(scene, (cx_w - al_nx * r_hw, cy_w + 0.04, cz_w - al_nz * r_hw),
                      (cx_w + al_nx * r_hw, cy_w + 0.04, cz_w + al_nz * r_hw),
                      (cx_w + al_nx * r_hw, cy_w + 0.14, cz_w + al_nz * r_hw),
                      (cx_w - al_nx * r_hw, cy_w + 0.14, cz_w - al_nz * r_hw),
                      "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
                for droop in (-r_hw, r_hw):
                    dxd, dzd = cx_w + al_nx * droop, cz_w + al_nz * droop
                    _quad(scene, (dxd - 0.035, cy_w, dzd), (dxd + 0.035, cy_w, dzd),
                          (dxd + 0.035, cy_w + 0.55, dzd), (dxd - 0.035, cy_w + 0.55, dzd),
                          "CatenaryWireDE", uv_scale=2.0, expected_n=(1, 0, 0))
                # diagonal steady arm (thickened ribbon)
                for off in (-0.04, 0.04):
                    p_a = (bx_top - al_nx * off, by_top, bz_top - al_nz * off)
                    p_b = (cx_w - al_nx * off, cy_w + 0.09, cz_w - al_nz * off)
                    _quad(scene, p_a, p_b, (p_b[0], p_b[1] + 0.14, p_b[2]), (p_a[0], p_a[1] + 0.14, p_a[2]),
                          "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
                masts.append((mx, gy, mz))
                chain_masts.append((mx, gy, mz))
        # Continuous thick contact-wire ribbon & parallel messenger (catenary) wire along segment
        for k in range(len(ch) - 1):
            x0_, _, z0_ = ch[k]
            x1_, _, z1_ = ch[k + 1]
            y0_base = float(fsb.surface_y(x0_, z0_, mode="max_ground"))
            y1_base = float(fsb.surface_y(x1_, z1_, mode="max_ground"))
            # contact wire at +5.85, messenger/catenary wire at +7.25 with slight sag
            for y_off, half_w in ((5.85, 0.055), (7.20, 0.042)):
                ya0, ya1 = y0_base + y_off, y1_base + y_off
                _quad(scene, (x0_, ya0 - half_w, z0_), (x1_, ya1 - half_w, z1_), (x1_, ya1 + half_w, z1_), (x0_, ya0 + half_w, z0_),
                      "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
                _quad(scene, (x0_, ya0, z0_ - half_w), (x1_, ya1, z1_ - half_w), (x1_, ya1, z1_ + half_w), (x0_, ya0, z0_ + half_w),
                      "CatenaryWireDE", uv_scale=2.0, expected_n=(1, 0, 0))
            # vertical droppers linking messenger to contact wire every other node
            if k % 2 == 0:
                xm_, zm_ = 0.5 * (x0_ + x1_), 0.5 * (z0_ + z1_)
                ym_ = 0.5 * (y0_base + y1_base)
                _quad(scene, (xm_ - 0.03, ym_ + 5.85, zm_), (xm_ + 0.03, ym_ + 5.85, zm_),
                      (xm_ + 0.03, ym_ + 7.20, zm_), (xm_ - 0.03, ym_ + 7.20, zm_),
                      "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
        # Cross-span wire linking consecutive masts across corridor (only when reasonable span)
        for i in range(len(chain_masts) - 1):
            a = chain_masts[i]
            b = chain_masts[i + 1]
            dist = math.hypot(b[0] - a[0], b[2] - a[2])
            if dist < 12.0 or dist > 36.0:
                continue
            y_a = a[1] + 7.60
            y_b = b[1] + 7.60
            _quad(scene, (a[0], y_a - 0.040, a[2]), (b[0], y_b - 0.040, b[2]), (b[0], y_b + 0.040, b[2]), (a[0], y_a + 0.040, a[2]),
                  "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0))
            _quad(scene, (a[0], y_a, a[2] - 0.040), (b[0], y_b, b[2] - 0.040), (b[0], y_b, b[2] + 0.040), (a[0], y_a, a[2] + 0.040),
                  "CatenaryWireDE", uv_scale=2.0, expected_n=(1, 0, 0))
    return len(masts)


def add_zebra_crossing(scene, x, z, nx, nz, width=3.4, half_len=4.2, n_bars=5):
    """German zebra crossing painted flush with RM_ZebraStripeDE (+0.018..+0.022 m above live road)."""
    fsb = scene.fsb
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx  # along traffic direction
    # center span extends along crossing normal (nx,nz) from -half_len to +half_len
    gap = 0.50
    bar_w = 0.52
    total_u = n_bars * bar_w + (n_bars - 1) * gap
    u0 = -0.5 * total_u
    # verify asphalt coverage across span (at least 65% on asphalt)
    hits = 0
    n_samp = 0
    for s in range(-4, 5):
        px = x + nx * (s * half_len / 4.0)
        pz = z + nz * (s * half_len / 4.0)
        n_samp += 1
        if fsb.has_asphalt(px, pz):
            hits += 1
    if hits < max(1, int(n_samp * 0.55)):
        return False
    emitted = 0
    for b in range(n_bars):
        uc = u0 + b * (bar_w + gap) + bar_w * 0.5
        for end_s in (-1.0, 1.0):
            # subdivide bar along traffic dir into 2 quads each side of center point
            u_mid = uc
            v_a, v_b = 0.0, end_s * half_len
            # quad corners in (u along tx, v along nx)
            corners = [
                (x + nx * (u_mid - bar_w * 0.5) + tx * v_a, z + nz * (u_mid - bar_w * 0.5) + tz * v_a),
                (x + nx * (u_mid + bar_w * 0.5) + tx * v_a, z + nz * (u_mid + bar_w * 0.5) + tz * v_a),
                (x + nx * (u_mid + bar_w * 0.5) + tx * v_b, z + nz * (u_mid + bar_w * 0.5) + tz * v_b),
                (x + nx * (u_mid - bar_w * 0.5) + tx * v_b, z + nz * (u_mid - bar_w * 0.5) + tz * v_b),
            ]
            # require the bar at least partly over asphalt
            mid_px, mid_pz = 0.5 * (corners[0][0] + corners[2][0]), 0.5 * (corners[0][1] + corners[2][1])
            if not fsb.has_asphalt_pad(mid_px, mid_pz, pad=0.45):
                continue
            pts3 = []
            for (px, pz) in corners:
                ry = float(fsb.surface_y(px, pz, mode="road")) + 0.020
                pts3.append((px, ry, pz))
            _quad(scene, pts3[0], pts3[1], pts3[2], pts3[3], "RM_ZebraStripeDE", uv_scale=1.0, expected_n=(0, 1, 0))
            emitted += 1
    return emitted > 0


def add_tram_platforms(scene, domain, occ):
    """Raised Leuschnerstrasse tram platforms along FSB stop platforms (asphalt-free) + tactile yellow edge."""
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    fsbd = get_fsb_data()
    stops = fsbd.get("stops") or {}
    plat_list = stops.get("platforms") or []
    if not plat_list:
        for pl in (stops.get("places") or []):
            plat_list.extend(pl.get("platforms") or [])
    n_built = 0
    for plat in plat_list:
        pts = [(float(p[0]), float(p[1])) for p in (plat.get("pts") or [])]
        if len(pts) < 2:
            continue
        # simplify to endpoint pair along longest span
        best_a, best_b, bd = pts[0], pts[-1], -1.0
        for a in pts:
            for b in pts:
                d = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
                if d > bd:
                    bd = d; best_a, best_b = a, b
        # check midpoint inside domain
        mx, mz = 0.5 * (best_a[0] + best_b[0]), 0.5 * (best_a[1] + best_b[1])
        if not (dx0 + 2.0 <= mx <= dx1 - 2.0 and dz0 + 2.0 <= mz <= dz1 - 2.0):
            continue
        # verify corridor of width 2.2 m around polyline line is asphalt-free (pad 0.12)
        dx, dz = best_b[0] - best_a[0], best_b[1] - best_a[1]
        L = math.hypot(dx, dz)
        if L < 8.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # find lateral shift offset (|off| <= 2.2 m) with zero asphalt hits
        chosen_off = None
        for off in (0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8):
            ok = True
            for k in range(13):
                t = k / 12.0
                cx = best_a[0] + dx * t + nx * off
                cz = best_a[1] + dz * t + nz * off
                for d2 in (-1.05, -0.5, 0.0, 0.5, 1.05):
                    if fsb.has_asphalt_pad(cx + nx * d2, cz + nz * d2, pad=0.04):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                chosen_off = off
                break
        if chosen_off is None:
            print(f"  [WARN] tram platform at ({mx:.0f},{mz:.0f}) no asphalt-free strip", flush=True)
            continue
        # sample polyline every ~3 m, build raised slab (curb_h=0.18) as road-bed + top band
        # use 4-band prism: curb face (road side), top paver deck, outer skirt (buried)
        ns = max(3, min(12, int(round(L / 3.2))))
        def along(t):
            return (best_a[0] + dx * t + nx * chosen_off, best_a[1] + dz * t + nz * chosen_off)
        hw = 0.90  # half width of raised island (1.8 m wide)
        h_p = 0.16
        # interpolate smooth y profile
        raw_y = []
        for k in range(ns + 1):
            cx, cz = along(k / ns)
            raw_y.append(float(fsb.surface_y(cx, cz, mode="max_ground")))
        # build top deck, side faces, yellow tactile strip
        for k in range(ns):
            t0, t1 = k / ns, (k + 1) / ns
            c0x, c0z = along(t0)
            c1x, c1z = along(t1)
            y0 = raw_y[k] + h_p
            y1 = raw_y[k + 1] + h_p
            yb0 = raw_y[k] - 0.30
            yb1 = raw_y[k + 1] - 0.30
            # top deck (paver material)
            _quad(scene, (c0x + nx * hw, y0, c0z + nz * hw), (c1x + nx * hw, y1, c1z + nz * hw),
                  (c1x - nx * hw, y1, c1z - nz * hw), (c0x - nx * hw, y0, c0z - nz * hw),
                  "block_warm_de", uv_scale=1.5, expected_n=(0, 1, 0))
            # side skirts (both sides)
            _quad(scene, (c0x + nx * hw, yb0, c0z + nz * hw), (c1x + nx * hw, yb1, c1z + nz * hw),
                  (c1x + nx * hw, y1, c1z + nz * hw), (c0x + nx * hw, y0, c0z + nz * hw),
                  "BordsteinGranitDE", uv_scale=1.0, expected_n=(nx, 0, nz))
            _quad(scene, (c0x - nx * hw, yb0, c0z - nz * hw), (c1x - nx * hw, yb1, c1z - nz * hw),
                  (c1x - nx * hw, y1, c1z - nz * hw), (c0x - nx * hw, y0, c0z - nz * hw),
                  "BordsteinGranitDE", uv_scale=1.0, expected_n=(-nx, 0, -nz))
            # yellow tactile safety strip on track/road-facing edge (-n side)
            yw = 0.24
            yo = 0.008
            _quad(scene, (c0x - nx * (hw - 0.06), y0 + yo, c0z - nz * (hw - 0.06)),
                  (c1x - nx * (hw - 0.06), y1 + yo, c1z - nz * (hw - 0.06)),
                  (c1x - nx * (hw - 0.06 - yw), y1 + yo, c1z - nz * (hw - 0.06 - yw)),
                  (c0x - nx * (hw - 0.06 - yw), y0 + yo, c0z - nz * (hw - 0.06 - yw)),
                  "PlatformTactileYellowDE", uv_scale=2.0, expected_n=(0, 1, 0))
        # end caps + buried skirt
        for (cx, cz, ysgn) in ((along(0.0)[0], along(0.0)[1], -1.0), (along(1.0)[0], along(1.0)[1], 1.0)):
            _cyl(scene, cx, cz, float(fsb.surface_y(cx, cz, mode="max_ground")) - 0.35,
                 float(fsb.surface_y(cx, cz, mode="max_ground")) + 0.08, 0.35, "BordsteinGranitDE", segs=8, cap_top=True)
        # collision box for the raised platform
        scene.register_collision_box(f"tram_platform_{n_built}", "structure", mx, mz, hw * 2.0, L, 0.0,
                                     float(min(raw_y)), h_p + 0.05)
        occ.append((min(best_a[0], best_b[0]) - hw, max(best_a[0], best_b[0]) + hw,
                    min(best_a[1], best_b[1]) - hw, max(best_a[1], best_b[1]) + hw))
        n_built += 1
    return n_built


def _obox(scene, O, u, n, su0, su1, dn0, dn1, y0, y1, mat, uv_scale=1.5):
    """Oriented box in platform (su along u, dn along n, y up) frame."""
    ox, oz = O
    ux, uz = u
    nx, nz = n

    def P(su, dn, y):
        return (ox + ux * su + nx * dn, y, oz + uz * su + nz * dn)

    # top / bottom
    _quad(scene, P(su0, dn0, y1), P(su1, dn0, y1), P(su1, dn1, y1), P(su0, dn1, y1), mat, uv_scale=uv_scale, expected_n=(0, 1, 0))
    _quad(scene, P(su0, dn0, y0), P(su1, dn0, y0), P(su1, dn1, y0), P(su0, dn1, y0), mat, uv_scale=uv_scale, expected_n=(0, -1, 0))
    # +n wall / -n wall
    _quad(scene, P(su0, dn1, y0), P(su1, dn1, y0), P(su1, dn1, y1), P(su0, dn1, y1), mat, uv_scale=uv_scale, expected_n=(nx, 0, nz))
    _quad(scene, P(su0, dn0, y0), P(su1, dn0, y0), P(su1, dn0, y1), P(su0, dn0, y1), mat, uv_scale=uv_scale, expected_n=(-nx, 0, -nz))
    # +u end / -u end
    _quad(scene, P(su1, dn0, y0), P(su1, dn1, y0), P(su1, dn1, y1), P(su1, dn0, y1), mat, uv_scale=uv_scale, expected_n=(ux, 0, uz))
    _quad(scene, P(su0, dn0, y0), P(su0, dn1, y0), P(su0, dn1, y1), P(su0, dn0, y1), mat, uv_scale=uv_scale, expected_n=(-ux, 0, -uz))


def add_deck_tram_shelter_and_furniture(scene, domain, occ):
    """Cycle 6: 2-bay low-profile (<=1.3 m deep) glass tram canopies + integrated timber bench +
    illuminated departure info face + slim NVV H-stop pylon + standalone bench strictly inside the
    1.8 m clear platform strip (|dn|<=0.90, pad=0.15, 0 road hits), seated flush on the raised deck."""
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    fsbd = get_fsb_data()
    raw_plats = fsbd.get("stops", {}).get("platforms") or []
    uniq = []
    for pl in raw_plats:
        pts = [(float(p[0]), float(p[1])) for p in (pl.get("pts") or [])]
        if len(pts) < 2:
            continue
        if any(math.hypot(pts[0][0] - u_[0][0][0], pts[0][1] - u_[0][0][1]) < 1.5 for u_ in uniq):
            continue
        uniq.append((pts, pl))
    n_shelters = 0
    for idx, (pts, pl) in enumerate(uniq):
        a, b = pts[0], pts[-1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 12.0:
            continue
        u = (dx / L, dz / L)
        n = (-u[1], u[0])
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if not (dx0 + 4.0 <= mx <= dx1 - 4.0 and dz0 + 4.0 <= mz <= dz1 - 4.0):
            continue
        # choose lateral offset exactly like add_tram_platforms
        chosen = None
        for off in (0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8):
            ok = True
            for k in range(13):
                t = k / 12.0
                cx = a[0] + dx * t + n[0] * off
                cz = a[1] + dz * t + n[1] * off
                for d2 in (-1.05, -0.5, 0.0, 0.5, 1.05):
                    if fsb.has_asphalt_pad(cx + n[0] * d2, cz + n[1] * d2, pad=0.04):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                chosen = off
                break
        if chosen is None:
            continue
        O = (a[0] + n[0] * chosen, a[1] + n[1] * chosen)
        # replicate deck raw_y stations (h_p = 0.16)
        ns = max(3, min(12, int(round(L / 3.2))))
        raw_y = [float(fsb.surface_y(O[0] + u[0] * L * (k / ns), O[1] + u[1] * L * (k / ns), mode="max_ground"))
                 for k in range(ns + 1)]

        def deck_y(su):
            x = max(0.0, min(float(ns), su * ns / L))
            k0 = min(ns - 1, int(math.floor(x)))
            f = x - k0
            return raw_y[k0] * (1.0 - f) + raw_y[k0 + 1] * f + 0.16

        def W(su, dn):
            return (O[0] + u[0] * su + n[0] * dn, O[1] + u[1] * su + n[1] * dn)

        # --- Cycle 6: 2-bay low-profile tram canopy: centered su=20.80, dn=+0.11 ---
        # roof & posts: su [17.94, 23.66] (5.72 m long), dn [-0.51, +0.73] (1.24 m deep)
        # strictly inside 1.8 m platform deck [-0.90, +0.90] and clear of tactile strip [-0.84, -0.60]
        sc_su = 20.80
        sc_dn = 0.11
        su0, su1 = sc_su - 2.86, sc_su + 2.86
        dn0, dn1 = sc_dn - 0.62, sc_dn + 0.62
        su_mid = sc_su
        y_deck = deck_y(sc_su)
        # verify zero asphalt pad=0.15 across roof envelope
        ok_s = True
        for su_t in (su0 - 0.10, su_mid, su1 + 0.10):
            for dn_t in (dn0 - 0.06, sc_dn, dn1 + 0.06):
                px, pz = W(su_t, dn_t)
                if fsb.has_asphalt_pad(px, pz, pad=0.15):
                    ok_s = False
                    break
            if not ok_s:
                break
        if not ok_s:
            print(f"  [WARN] 2-bay deck shelter rejected at plat {idx}", flush=True)
            continue
        H = 2.62
        # 6 slim galvanized posts (3 bays pairs: ends + center pair) buried 0.35 m into deck
        for su_p in (su0 + 0.06, su_mid, su1 - 0.06):
            for dn_p in (dn0 + 0.06, dn1 - 0.06):
                px, pz = W(su_p, dn_p)
                _cyl(scene, px, pz, y_deck - 0.35, y_deck + H, 0.044, "GalvSteelDE", segs=8, uv_scale=2.0)
        # roof steel perimeter frame beams (higher-contrast DezMullionAluDE + dark fascia trim)
        _obox(scene, O, u, n, su0 - 0.10, su1 + 0.10, dn0 - 0.05, dn0 + 0.01, y_deck + H - 0.12, y_deck + H + 0.02, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0 - 0.10, su1 + 0.10, dn1 - 0.01, dn1 + 0.05, y_deck + H - 0.12, y_deck + H + 0.02, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0 - 0.10, su0 - 0.04, dn0 - 0.05, dn1 + 0.05, y_deck + H - 0.12, y_deck + H + 0.02, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su1 + 0.04, su1 + 0.10, dn0 - 0.05, dn1 + 0.05, y_deck + H - 0.12, y_deck + H + 0.02, "DezMullionAluDE", uv_scale=1.5)
        # roof canopy: bright translucent glass slab (3 segments separated by slim ribs)
        for seg in range(3):
            a_s = su0 + seg * (su1 - su0) / 3.0 + 0.03
            b_s = su0 + (seg + 1) * (su1 - su0) / 3.0 - 0.03
            _obox(scene, O, u, n, a_s, b_s, dn0 - 0.03, dn1 + 0.03, y_deck + H + 0.02, y_deck + H + 0.075, "BusShelterGlassDE", uv_scale=2.0)
        # transverse roof ribs at third-points
        for seg in (1, 2):
            r_s = su0 + seg * (su1 - su0) / 3.0
            _obox(scene, O, u, n, r_s - 0.04, r_s + 0.04, dn0 - 0.06, dn1 + 0.06, y_deck + H - 0.02, y_deck + H + 0.085, "DezMullionAluDE", uv_scale=1.5)
        # bright glass back wall (+n side) with double-bay frame rails & mid transom
        gy0, gy1 = y_deck + 0.28, y_deck + H - 0.08
        _obox(scene, O, u, n, su0 + 0.02, su1 - 0.02, dn1 - 0.025, dn1 + 0.005, gy0, gy1, "BusShelterGlassDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0, su1, dn1 - 0.045, dn1 + 0.045, gy0 - 0.05, gy0 + 0.04, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0, su1, dn1 - 0.045, dn1 + 0.045, 0.5 * (gy0 + gy1) - 0.03, 0.5 * (gy0 + gy1) + 0.03, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0, su1, dn1 - 0.045, dn1 + 0.045, gy1 - 0.04, gy1 + 0.05, "DezMullionAluDE", uv_scale=1.5)
        # vertical center mullion + solid dark kickboard along back wall
        _obox(scene, O, u, n, su_mid - 0.035, su_mid + 0.035, dn1 - 0.045, dn1 + 0.045, gy0, gy1, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0 + 0.02, su1 - 0.02, dn1 - 0.035, dn1 + 0.005, y_deck + 0.18, gy0, "DezPanelDarkDE", uv_scale=1.5)
        # glass end wall on -u end (windward) + mid mullion
        _obox(scene, O, u, n, su0 - 0.005, su0 + 0.025, dn0 + 0.04, dn1 - 0.04, gy0, gy1, "BusShelterGlassDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0 - 0.035, su0 + 0.04, dn0 + 0.02, dn1 - 0.02, gy0 - 0.05, gy0 + 0.04, "DezMullionAluDE", uv_scale=1.5)
        _obox(scene, O, u, n, su0 - 0.035, su0 + 0.04, dn0 + 0.02, dn1 - 0.02, gy1 - 0.04, gy1 + 0.05, "DezMullionAluDE", uv_scale=1.5)
        # partial side glass wind-screen on -u end (0.62 m deep)
        _obox(scene, O, u, n, su0 + 0.02, su0 + 0.05, dn0 + 0.04, dn0 + 0.66, gy0, gy1, "BusShelterGlassDE", uv_scale=1.5)
        # 2-bay integrated timber bench seated inside shelter along back wall (+n)
        _obox(scene, O, u, n, su0 + 0.20, su1 - 0.20, dn1 - 0.40, dn1 - 0.08, y_deck + 0.41, y_deck + 0.47, "block_warm_de", uv_scale=1.5)
        for su_leg in (su0 + 0.34, su_mid, su1 - 0.34):
            _obox(scene, O, u, n, su_leg - 0.04, su_leg + 0.04, dn1 - 0.38, dn1 - 0.10, y_deck - 0.02, y_deck + 0.41, "DezPanelDarkDE", uv_scale=1.5)
        # slim dark illuminated departure info totem on +u end (bright warm LED face both sides)
        _obox(scene, O, u, n, su1 - 0.12, su1 + 0.12, dn1 - 0.42, dn1 - 0.02, y_deck + 1.02, y_deck + 2.12, "DezPanelDarkDE", uv_scale=1.5)
        _obox(scene, O, u, n, su1 + 0.12, su1 + 0.145, dn1 - 0.36, dn1 - 0.08, y_deck + 1.12, y_deck + 2.02, "DezInteriorLightDE", uv_scale=1.0)
        _obox(scene, O, u, n, su1 - 0.145, su1 - 0.12, dn1 - 0.36, dn1 - 0.08, y_deck + 1.12, y_deck + 2.02, "DezInteriorLightDE", uv_scale=1.0)
        # --- standalone compact tram bench beside shelter (su ~16.35, dn=+0.42) ---
        b_su0, b_su1 = sc_su - 4.45, sc_su - 3.10
        b_dn0, b_dn1 = 0.38, 0.74
        _obox(scene, O, u, n, b_su0, b_su1, b_dn0, b_dn1, y_deck + 0.42, y_deck + 0.47, "block_warm_de", uv_scale=1.5)
        _obox(scene, O, u, n, b_su0, b_su1, b_dn1 - 0.05, b_dn1, y_deck + 0.47, y_deck + 0.88, "block_warm_de", uv_scale=1.5)
        for su_leg in (b_su0 + 0.14, b_su1 - 0.14):
            _obox(scene, O, u, n, su_leg - 0.04, su_leg + 0.04, b_dn0 + 0.04, b_dn1 - 0.02, y_deck - 0.20, y_deck + 0.42, "DezPanelDarkDE", uv_scale=1.5)
        # --- slim NVV H-stop pylon standing on deck at su=15.65, dn=+0.42 ---
        px_h, pz_h = W(sc_su - 5.15, 0.42)
        y_h = deck_y(sc_su - 5.15)
        try:
            furniture_de.add_nvv_stop_pylon(scene, (round(px_h, 2), round(pz_h, 2)), yaw=90.0, base_y=y_h,
                                            with_timetable=False, with_bin=False)
        except Exception as exc:
            print(f"  [WARN] deck NVV pylon: {exc}", flush=True)
        # collision box for the 2-bay low-profile tram shelter
        cx_s, cz_s = W(sc_su, sc_dn)
        yaw_u = math.degrees(math.atan2(-u[1], u[0]))
        scene.register_collision_box(f"tram_shelter_2bay_{n_shelters}", "bus_shelter", cx_s, cz_s, 5.92, 1.44, yaw_u,
                                     y_deck, H + 0.1)
        occ.append((cx_s - 3.1, cx_s + 3.1, cz_s - 1.2, cz_s + 1.2))
        n_shelters += 1
    return n_shelters


def add_ekom21_curtain(scene, info):
    """Cycle 2: upgrade ekom21 crescent with continuous blue-tinted curtain wall ribbon + crisp blue fascia."""
    if info is None or not info.get("faces"):
        return
    y0 = info["gmin"]
    y_wall = info["y_wall"]
    # continuous upper glazed curtain ribbon across all long faces (> 8 m)
    for fr in info["faces"]:
        L = fr["L"]
        if L < 8.0:
            continue
        p0x, p0z = fr["p0"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

        def pt(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        # 1) Full-width recessed curtain ribbon on level 2 & 3 (blue-grey reflective curtain wall glass)
        for (uy0, uy1) in ((y0 + 5.15, y0 + 8.05), (y0 + 9.15, y0 + 12.05)):
            if uy1 > y_wall - 1.6:
                continue
            # deep dark backing reveal
            _quad(scene, pt(0.35, uy0 - 0.12, 0.055), pt(L - 0.35, uy0 - 0.12, 0.055),
                  pt(L - 0.35, uy1 + 0.12, 0.055), pt(0.35, uy1 + 0.12, 0.055),
                  "DezPanelDarkDE", uv_scale=3.0, expected_n=(nx, 0, nz))
            # curtain glass (DezGlassBlueDE for distinctive ekom21 blue curtain wall)
            _quad(scene, pt(0.45, uy0, 0.085), pt(L - 0.45, uy0, 0.085),
                  pt(L - 0.45, uy1, 0.085), pt(0.45, uy1, 0.085),
                  "DezGlassBlueDE", uv_scale=4.0, expected_n=(nx, 0, nz))
            # aluminum mullions every ~3.4 m
            nm_ = max(2, int(round(L / 3.4)))
            for k in range(nm_ + 1):
                mu = 0.45 + (L - 0.90) * k / nm_
                _quad(scene, pt(mu - 0.055, uy0 - 0.04, 0.115), pt(mu + 0.055, uy0 - 0.04, 0.115),
                      pt(mu + 0.055, uy1 + 0.04, 0.115), pt(mu - 0.055, uy1 + 0.04, 0.115),
                      "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
            # horizontal spandrel/transom line
            ym = 0.5 * (uy0 + uy1)
            _quad(scene, pt(0.40, ym - 0.12, 0.115), pt(L - 0.40, ym - 0.12, 0.115),
                  pt(L - 0.40, ym + 0.12, 0.115), pt(0.40, ym + 0.12, 0.115),
                  "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
        # 2) Bold blue ekom21 brand fascia band wrapping the entire building near the roof
        fy0, fy1 = y_wall - 1.45, y_wall - 0.22
        _quad(scene, pt(0.2, fy0, 0.10), pt(L - 0.2, fy0, 0.10), pt(L - 0.2, fy1, 0.10), pt(0.2, fy1, 0.10),
              "KomEkomBlueDE", uv_scale=3.0, expected_n=(nx, 0, nz))
        # 3) Vertical corner blue fins / entrance pylon accents on longer faces
        if L >= 14.0:
            for u_fin in (0.6, L - 0.6):
                _quad(scene, pt(u_fin - 0.28, y0 + 0.8, 0.14), pt(u_fin + 0.28, y0 + 0.8, 0.14),
                      pt(u_fin + 0.28, y_wall - 0.22, 0.14), pt(u_fin - 0.28, y_wall - 0.22, 0.14),
                      "KomEkomBlueDE", uv_scale=3.0, expected_n=(nx, 0, nz))
    # 4) Roof plant & skylight strips on the crescent roof
    cx, cz = info["cx"], info["cz"]
    ry = info["y_wall"] + 0.16
    _box(scene, cx - 3.2, cx + 3.2, ry, ry + 1.55, cz - 2.2, cz + 2.2, "DezHvacGreyDE", 2.0)
    _box(scene, cx - 3.45, cx + 3.45, ry + 1.55, ry + 1.74, cz - 2.4, cz + 2.4, "DezDarkMetalDE", 2.0)
    _box(scene, cx - 1.2, cx + 1.2, ry, ry + 0.95, cz + 5.2, cz + 9.8, "DezGlassSkyDE", 3.0)
    _box(scene, cx - 1.45, cx + 1.45, ry + 0.95, ry + 1.12, cz + 4.95, cz + 10.05, "DezMullionAluDE", 2.2)


def add_ekom21_entrance_portico(scene, info):
    """Cycle 3/4: ekom21 SE corner projecting glazed entrance portico, terrain-conformant floor plinth,
    grade-safe glazed walls, lit interior vestibule backing, enlarged blue canopy sign."""
    if info is None:
        return None
    fsb = scene.fsb
    p_corner = (5300.80, -4235.79)
    p_sw = (5276.20, -4249.25)
    dx, dz = p_sw[0] - p_corner[0], p_sw[1] - p_corner[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L          # along SSE facade toward SW
    nx, nz = -uz, ux                 # outward normal pointing ESE (0.48, -0.88)
    if nx < 0.0:
        nx, nz = -nx, -nz
    bx = p_corner[0] + ux * 4.6
    bz = p_corner[1] + uz * 4.6
    gs = [float(fsb.hgt_at(bx + nx * d + ux * su, bz + nz * d + uz * su))
          for d in (-0.1, 1.35, 2.7, 3.2) for su in (-2.8, 0.0, 2.8)]
    g = max(gs)
    g_low = min(gs)
    width, depth = 5.2, 2.7
    top_y = g + 4.65

    def corner_pt(su, d):
        px = bx + ux * su + nx * d
        pz = bz + uz * su + nz * d
        return px, pz, float(fsb.hgt_at(px, pz))

    # 1) Terrain-conformant floor plinth slab (per-corner ground height, zero floating edges) + buried skirts
    c_bl = corner_pt(-width * 0.5, -0.10)
    c_br = corner_pt(width * 0.5, -0.10)
    c_fl = corner_pt(-width * 0.5, depth + 0.35)
    c_fr = corner_pt(width * 0.5, depth + 0.35)
    lift = 0.11
    _quad(scene, (c_bl[0], c_bl[2] + lift, c_bl[1]), (c_br[0], c_br[2] + lift, c_br[1]),
          (c_fr[0], c_fr[2] + lift, c_fr[1]), (c_fl[0], c_fl[2] + lift, c_fl[1]),
          "block_warm_de", uv_scale=2.5, expected_n=(0, 1, 0))
    # dark step riser skirts on front + both sides + back (buried to local ground - 0.55 m)
    skirt_d = 0.62
    for (pa, pb, en) in (
        (c_fl, c_fr, (nx, 0.0, nz)),
        (c_bl, c_fl, (-ux, 0.0, -uz)),
        (c_br, c_fr, (ux, 0.0, uz)),
        (c_bl, c_br, (-nx, 0.0, -nz)),
    ):
        _quad(scene, (pa[0], pa[2] - skirt_d, pa[1]), (pb[0], pb[2] - skirt_d, pb[1]),
              (pb[0], pb[2] + lift, pb[1]), (pa[0], pa[2] + lift, pa[1]),
              "DezPanelWarmDE", uv_scale=2.0, expected_n=en)

    # 2) glazed side walls of portico vestibule (extended down below floor level -> zero gap on sloped grade)
    for sgn in (-1.0, 1.0):
        a_pt = corner_pt(sgn * width * 0.5 - 0.06 * sgn, -0.08)
        b_pt = corner_pt(sgn * width * 0.5 - 0.06 * sgn, depth - 0.18)
        ya = min(a_pt[2], b_pt[2]) - 0.25
        yb = top_y - 0.42
        _quad(scene, (a_pt[0], ya, a_pt[1]), (b_pt[0], ya, b_pt[1]),
              (b_pt[0], yb, b_pt[1]), (a_pt[0], yb, a_pt[1]),
              "DezGlassBlueDE", uv_scale=3.0, expected_n=(ux * sgn, 0, uz * sgn))
        # slim aluminum corner posts (buried to local ground - 0.35 m)
        _box(scene, b_pt[0] - 0.09, b_pt[0] + 0.09, b_pt[2] - 0.35, top_y - 0.38, b_pt[1] - 0.09, b_pt[1] + 0.09,
             "DezMullionAluDE", 2.0, skip_bottom=False)
        a_post = corner_pt(sgn * width * 0.5 - 0.06 * sgn, depth - 0.18)
        _box(scene, a_pt[0] - 0.08, a_pt[0] + 0.08, a_pt[2] - 0.35, top_y - 0.38, a_pt[1] - 0.08, a_pt[1] + 0.08,
             "DezMullionAluDE", 2.0, skip_bottom=False)

    # 3) front (outward) glazed portal wall with double glass doors + aluminum mullions
    fx0 = bx + nx * (depth - 0.18)
    fz0 = bz + nz * (depth - 0.18)
    f_l = corner_pt(-width * 0.5, depth - 0.18)
    f_r = corner_pt(width * 0.5, depth - 0.18)
    g_front = min(f_l[2], f_r[2], corner_pt(0.0, depth - 0.18)[2])
    yb_glass = g_front - 0.22
    _quad(scene, (f_l[0], yb_glass, f_l[1]), (f_r[0], yb_glass, f_r[1]),
          (f_r[0], top_y - 0.42, f_r[1]), (f_l[0], top_y - 0.42, f_l[1]),
          "DezGlassBlueDE", uv_scale=3.2, expected_n=(nx, 0, nz))

    # 4) warm lit interior vestibule backing + bright ceiling strip behind front & side glass
    back_d = depth - 0.34
    ib_l = corner_pt(-width * 0.5 + 0.35, back_d)
    ib_r = corner_pt(width * 0.5 - 0.35, back_d)
    _quad(scene, (ib_l[0], g_front + 0.12, ib_l[1]), (ib_r[0], g_front + 0.12, ib_r[1]),
          (ib_r[0], top_y - 0.48, ib_r[1]), (ib_l[0], top_y - 0.48, ib_l[1]),
          "DezInteriorWarmDE", uv_scale=3.0, expected_n=(nx, 0, nz))
    _quad(scene, (ib_l[0] + nx * 0.02, g_front + 0.25, ib_l[1] + nz * 0.02),
          (ib_r[0] + nx * 0.02, g_front + 0.25, ib_r[1] + nz * 0.02),
          (ib_r[0] + nx * 0.02, g_front + 2.40, ib_r[1] + nz * 0.02),
          (ib_l[0] + nx * 0.02, g_front + 2.40, ib_l[1] + nz * 0.02),
          "DezInteriorLightDE", uv_scale=2.5, expected_n=(nx, 0, nz))

    # 5) central double entrance doors (steel frames, clear-tint panes, vertical pull handles)
    dw, dh = 2.35, 2.55
    gd = g_front + 0.06
    for (su0, su1) in ((-dw * 0.5, -0.04), (0.04, dw * 0.5)):
        da = (fx0 + ux * su0 + nx * 0.06, gd, fz0 + uz * su0 + nz * 0.06)
        db = (fx0 + ux * su1 + nx * 0.06, gd, fz0 + uz * su1 + nz * 0.06)
        dc = (db[0], gd + dh, db[2])
        dd = (da[0], gd + dh, da[2])
        _quad(scene, da, db, dc, dd, "DezGlassBlueDE", uv_scale=3.0, expected_n=(nx, 0, nz))
        mid_u = 0.5 * (su0 + su1)
        hx, hz = fx0 + ux * (mid_u - 0.18 if su0 < 0 else mid_u + 0.18) + nx * 0.10, fz0 + uz * (mid_u - 0.18 if su0 < 0 else mid_u + 0.18) + nz * 0.10
        _box(scene, hx - 0.035, hx + 0.035, gd + 0.85, gd + 1.80, hz - 0.035, hz + 0.035, "DezMullionAluDE", 1.5, skip_bottom=False)
        # door frame stiles + top rail
        for edge_su in (su0, su1):
            sx_, sz_ = fx0 + ux * edge_su + nx * 0.07, fz0 + uz * edge_su + nz * 0.07
            _box(scene, sx_ - 0.035, sx_ + 0.035, gd, gd + dh + 0.06, sz_ - 0.035, sz_ + 0.035, "DezMullionAluDE", 1.5, skip_bottom=False)
    ha = (fx0 - ux * dw * 0.5, gd + dh + 0.06, fz0 - uz * dw * 0.5)
    hb = (fx0 + ux * dw * 0.5, gd + dh + 0.06, fz0 + uz * dw * 0.5)
    _quad(scene, ha, hb, (hb[0], ha[1] + 0.20, hb[2]), (ha[0], ha[1] + 0.20, ha[2]),
          "KomEkomBlueDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    # vertical aluminum mullions across front portal glass (left & right of door)
    for su in (-2.3, -1.5, 1.5, 2.3):
        mp = corner_pt(su, depth - 0.18)
        y_bot_m = mp[2] - 0.12
        ma = (fx0 + ux * (su - 0.055) + nx * 0.09, y_bot_m, fz0 + uz * (su - 0.055) + nz * 0.09)
        mb = (fx0 + ux * (su + 0.055) + nx * 0.09, y_bot_m, fz0 + uz * (su + 0.055) + nz * 0.09)
        _quad(scene, ma, mb, (mb[0], top_y - 0.42, mb[2]), (ma[0], top_y - 0.42, ma[2]),
              "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    # 6) projecting blue canopy slab over portico
    can_a = (bx - ux * (width * 0.5 + 0.35) - nx * 0.12, g + 3.25, bz - uz * (width * 0.5 + 0.35) - nz * 0.12)
    can_b = (bx + ux * (width * 0.5 + 0.35) - nx * 0.12, g + 3.25, bz + uz * (width * 0.5 + 0.35) - nz * 0.12)
    can_c = (bx + ux * (width * 0.5 + 0.45) + nx * (depth + 0.85), g + 3.55, bz + uz * (width * 0.5 + 0.45) + nz * (depth + 0.85))
    can_d = (bx - ux * (width * 0.5 + 0.45) + nx * (depth + 0.85), g + 3.55, bz - uz * (width * 0.5 + 0.45) + nz * (depth + 0.85))
    _quad(scene, can_a, can_b, can_c, can_d, "DezGlassBlueDE", uv_scale=3.0, expected_n=(0, 1, 0))
    _quad(scene, (can_a[0], can_a[1] - 0.22, can_a[2]), (can_b[0], can_b[1] - 0.22, can_b[2]),
          (can_c[0], can_c[1] - 0.22, can_c[2]), (can_d[0], can_d[1] - 0.22, can_d[2]),
          "KomEkomBlueDE", uv_scale=2.5, expected_n=(0, -1, 0))
    _quad(scene, (can_d[0], can_d[1] - 0.22, can_d[2]), (can_c[0], can_c[1] - 0.22, can_c[2]),
          can_c, can_d, "KomEkomBlueDE", uv_scale=2.5, expected_n=(nx, 0, nz))
    _quad(scene, (can_b[0], can_b[1] - 0.22, can_b[2]), (can_a[0], can_a[1] - 0.22, can_a[2]),
          can_a, can_b, "KomEkomBlueDE", uv_scale=2.5, expected_n=(-ux, 0, -uz))
    _quad(scene, (can_c[0], can_c[1] - 0.22, can_c[2]), (can_b[0], can_b[1] - 0.22, can_b[2]),
          can_b, can_c, "KomEkomBlueDE", uv_scale=2.5, expected_n=(ux, 0, uz))
    # 7) bold enlarged blue ekom21 canopy sign facing outward (5.8 x 1.35 m)
    _fascia(scene, 0.5 * (can_c[0] + can_d[0]) + nx * 0.14, g + 4.22, 0.5 * (can_c[2] + can_d[2]) + nz * 0.14,
            nx, nz, 5.8, 1.35, "SignEkom21DE", depth=0.28, frame_mat="KomEkomBlueDE")
    scene.register_collision_box("ekom21_se_portico", "building",
                                 0.5 * (bx + fx0), 0.5 * (bz + fz0), width + 0.4, depth + 0.8, 0.0, g_low, top_y - g_low)
    return {"bx": bx, "bz": bz, "nx": nx, "nz": nz, "depth": depth, "width": width}


def add_parking_cars_auto(scene, domain, occ, target_cars=18, seed=9001, max_bays=6, car_styles=("sedan", "wagon", "van", "sedan")):
    """Cycle 2: auto-scan FSB for clean, flat, asphalt-free 16x5.2 m parking bays and fill with detailed parked cars."""
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    rng = random.Random(seed)
    Lx, Lz = 16.0, 5.2
    cands = []
    x = dx0 + 6.0
    while x + Lx <= dx1 - 6.0:
        z = dz0 + 6.0
        while z + Lz <= dz1 - 6.0:
            cands.append((x, z))
            z += 5.0
        x += 6.0
    rng.shuffle(cands)
    bays_placed = 0
    cars_placed = 0
    used_centers = []
    palette = [
        (192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122),
        (212, 208, 196), (66, 72, 78), (162, 164, 168), (24, 52, 86),
    ]
    for (x, z) in cands:
        if cars_placed >= target_cars or bays_placed >= max_bays:
            break
        mx, mz = x + 0.5 * Lx, z + 0.5 * Lz
        if any(math.hypot(mx - ux_, mz - uz_) < 18.0 for ux_, uz_ in used_centers):
            continue
        # validate rect: corners + edges + center clear of asphalt (pad 0.10) and occ (pad 0.75)
        ok = True
        ys = []
        for u in (0.0, 0.25, 0.5, 0.75, 1.0):
            for v in (0.0, 0.5, 1.0):
                px, pz = x + u * Lx, z + v * Lz
                if fsb.has_asphalt_pad(px, pz, pad=0.10):
                    ok = False; break
                if any(bx0 - 0.75 <= px <= bx1 + 0.75 and bz0 - 0.75 <= pz <= bz1 + 0.75 for bx0, bx1, bz0, bz1 in occ):
                    ok = False; break
                ys.append(float(fsb.surface_y(px, pz, mode="max_ground")))
            if not ok: break
        if not ok or (max(ys) - min(ys)) > 0.45:
            continue
        nb = 3
        cz = z + 0.5 * Lz
        # validate interior car cells
        good_cells = []
        for bi in range(nb):
            cxm = x + Lx * (bi + 0.5) / nb
            c_ok = True
            for ox in (-2.25, -1.1, 0.0, 1.1, 2.25):
                for oz in (-0.88, 0.0, 0.88):
                    if fsb.has_asphalt_pad(cxm + ox, cz + oz, pad=0.18) or any(
                        bx0 - 0.35 <= cxm + ox <= bx1 + 0.35 and bz0 - 0.35 <= cz + oz <= bz1 + 0.35
                        for bx0, bx1, bz0, bz1 in occ
                    ):
                        c_ok = False; break
                if not c_ok: break
            if c_ok:
                cys = [float(fsb.surface_y(cxm + ox, cz + oz, mode="max_ground"))
                       for ox in (-2.0, 0.0, 2.0) for oz in (-0.8, 0.0, 0.8)]
                if max(cys) - min(cys) <= 0.35:
                    good_cells.append((bi, cxm, cz))
        if not good_cells:
            continue
        # don't let bay swallow existing trees/lamp posts: check ALL_TREES / ALL_LAMPS within bay
        if any(abs(tx - mx) < Lx * 0.5 + 1.2 and abs(tz - mz) < Lz * 0.5 + 1.2 for tx, tz in ALL_TREES):
            continue
        try:
            scene.add_parking_bay([(x, z), (x + Lx, z), (x + Lx, z + Lz), (x, z + Lz)],
                                  bays=nb, angle_deg=0, surface="cobble_cool_de", with_cars=False)
        except Exception as exc:
            print(f"  [WARN] parking bay ({mx:.0f},{mz:.0f}): {exc}", flush=True)
            continue
        bays_placed += 1
        used_centers.append((mx, mz))
        occ.append((x - 0.3, x + Lx + 0.3, z - 0.3, z + Lz + 0.3))
        # park 1-2 cars per bay (leave some bays open to show markings)
        chosen = good_cells[:2] if len(good_cells) >= 2 else good_cells
        for (bi, cxm, car_z) in chosen:
            if cars_placed >= target_cars:
                break
            gy = float(fsb.surface_y(cxm, car_z, mode="max_ground"))
            style = car_styles[cars_placed % len(car_styles)]
            col = palette[(cars_placed + bi) % len(palette)]
            try:
                scene.add_parked_car((cxm, car_z), 0.0, style=style, color=col, base_y_override=gy + 0.020)
                cars_placed += 1
            except Exception as exc:
                print(f"  [WARN] car: {exc}", flush=True)
    return bays_placed, cars_placed


def add_hedge_safe(scene, domain, occ, pts, seed):
    fsb = scene.fsb
    dx0, dx1, dz0, dz1 = domain
    ok_pts = []
    for (px, pz) in pts:
        if not (dx0 + 3.0 <= px <= dx1 - 3.0 and dz0 + 3.0 <= pz <= dz1 - 3.0):
            continue
        if fsb.has_asphalt_pad(px, pz, pad=2.3):
            continue
        bad = False
        for (bx0, bx1, bz0, bz1) in occ:
            if bx0 - 2.0 <= px <= bx1 + 2.0 and bz0 - 2.0 <= pz <= bz1 + 2.0:
                bad = True
                break
        if not bad:
            ok_pts.append((px, pz))
    if len(ok_pts) < 2:
        return False
    try:
        scene.add_hedge(ok_pts, height=1.05, width=0.75, style="privet_trimmed", seed=seed)
        return True
    except Exception as exc:
        print(f"  [WARN] hedge: {exc}", flush=True)
        return False


# ==============================================================================
# Local OSM shop signs (fake-brand local shops on host buildings)
# ==============================================================================
LOCAL_SHOPS = {
    "ks037_se_commercial": [],
    "ks037_nw_b3_corridor": [],
    "ks037_w_central_commercial": [
        ("AUTOSERVICE ARSLANI", 4821.7, -4052.5, (28, 44, 66), (250, 250, 250)),
        ("GEERS HOERGERAETE", 4903.6, -4067.9, (20, 92, 110), (250, 250, 250)),
        ("MEISTER TEXTILHAUS", 4863.0, -3995.7, (120, 32, 40), (250, 246, 238)),
        ("BEAUTY CASE", 4843.6, -3960.6, (110, 40, 92), (250, 246, 250)),
        ("KIOSK ANNO 1900", 4804.4, -3942.4, (34, 82, 44), (250, 244, 214)),
    ],
    "ks037_sw_leuschnerstrasse": [
        ("SB WASCHSALON MAWI", 4579.9, -4114.4, (24, 98, 156), (250, 250, 250)),
    ],
    "ks037_dez_mall_core": [],
}


# ==============================================================================
# Block builders
# ==============================================================================
def _auto_dusk_emissive_for(nm, base):
    """Cycle 6: subtle dusk emissive defaults for secondary retail fascias, shop-window glow,
    illuminated lamp heads and DEZ portal accents (SpandrelPanelDE/GarageDoorSteelDE ALWAYS remain 0)."""
    if "SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm:
        return None
    if nm in base:
        return base[nm]
    low = nm.lower()
    if nm.startswith("ShopSign_"):
        if ("penny" in low) or ("kik" in low) or ("rossmann" in low) or ("kibek" in low) or ("tkmaxx" in low):
            return [0.42, 0.07, 0.06]
        if ("dm" in low and "km" not in low) or ("ekom21" in low) or ("gdw" in low) or ("babyone" in low) or ("tedi" in low):
            return [0.10, 0.22, 0.44]
        if ("rewe" in low) or ("schule" in low) or ("comenius" in low):
            return [0.07, 0.30, 0.12]
        if ("schaumann" in low) or ("burger" in low):
            return [0.48, 0.24, 0.04]
        if ("bib" in low):
            return [0.24, 0.16, 0.34]
        if ("dez_disc" in low):
            return [0.86, 0.92, 1.00]
        if ("gerry" in low):
            return [0.72, 0.62, 0.86]
        if ("flag" in low):
            return [0.80, 0.76, 0.72]
        if ("portal_wood" in low):
            return [0.55, 0.50, 0.44]
        return [0.42, 0.39, 0.32]
    if nm == "ShopWindowGlowDE":
        return [0.72, 0.54, 0.26]
    if nm == "LampHeadLEDDE":
        return [1.00, 0.82, 0.42]
    if nm == "LampStripWarmDE":
        return [1.00, 0.94, 0.80]
    if nm == "DezRoofLetterRedDE":
        return [0.95, 0.07, 0.07]
    if nm == "DezPortalYellowDE":
        return [0.72, 0.56, 0.04]
    if nm == "DezPortalDiscBlueDE":
        return [0.06, 0.30, 0.66]
    if nm.startswith("ShopSign_ks037_gerry"):
        return [0.18, 0.10, 0.32]
    if nm == "DezInteriorWarmDE":
        return [0.82, 0.62, 0.30]
    if nm == "DezInteriorLightDE":
        return [0.90, 0.82, 0.60]
    return None


def finalize_block(scene, glb_path, max_mib=2.20, emissive_patch=None, emissive_tex_patch=None, auto_dusk_emissive=True):
    _blk = os.path.splitext(os.path.basename(glb_path))[0]
    if _blk in BLOCK_TARGET_MIB:
        max_mib = min(float(max_mib), float(BLOCK_TARGET_MIB[_blk]))
    for bld in scene.building_records:
        bld.flush_faces()
    normalize_tha7_uvs(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(glb_path)), exist_ok=True)
    raw_glb = glb_path + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    final_bytes = 0
    for jq, max_op in ((76, 448), (70, 384), (64, 384), (58, 320), (52, 320), (46, 256), (44, 224), (40, 192)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, glb_path, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            final_bytes = f
            print(f"  [build] compacted {os.path.basename(glb_path)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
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
    # Cycle 5: subtle warm dusk/emissive contrast on DEZ atrium glazing & signage + ekom21 blue signs
    # (Bounded emissiveFactor; forbidden SpandrelPanelDE/GarageDoorSteelDE remain strictly 0.)
    if emissive_patch or auto_dusk_emissive:
        import struct
        with open(glb_path, "rb") as f:
            raw = f.read()
        magic, ver, total = struct.unpack_from("<III", raw, 0)
        jlen, jtype = struct.unpack_from("<II", raw, 12)
        gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
        bin_chunk = raw[20 + jlen:]
        base_em = dict(emissive_patch or {})
        changed = False
        for m in gltf.get("materials", []):
            nm = str(m.get("name", ""))
            ef = _auto_dusk_emissive_for(nm, base_em) if auto_dusk_emissive else (base_em.get(nm))
            if ef is not None:
                m["emissiveFactor"] = [float(v) for v in ef]
                # Cycle 6 fix: uniform emissiveFactor on a textured sign paints the whole quad one
                # colour (washing white lettering blue/grey). Bind the sign's own baseColorTexture as
                # emissiveTexture so each pixel glows in its true artwork colour (crisp white d|e|z).
                bct = (m.get("pbrMetallicRoughness") or {}).get("baseColorTexture")
                if bct is not None and (nm.startswith("ShopSign_") or "Sign" in nm):
                    m["emissiveTexture"] = {"index": bct["index"]}
                changed = True
            if "SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm:
                m["emissiveFactor"] = [0.0, 0.0, 0.0]
                changed = True
            if nm in _GDW_BOOST:
                m.setdefault("pbrMetallicRoughness", {})["baseColorFactor"] = list(_GDW_BOOST[nm])
                changed = True
        if changed:
            jb = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
            while len(jb) % 4 != 0:
                jb += b" "
            out = bytearray()
            out += struct.pack("<III", magic, ver, 12 + 8 + len(jb) + len(bin_chunk))
            out += struct.pack("<II", len(jb), jtype)
            out += jb
            out += bin_chunk
            with open(glb_path, "wb") as f:
                f.write(out)
            final_bytes = len(out)
    rep = {
        "ok": True,
        "size_mib": round(final_bytes / 1048576.0, 4),
        "verts": len(scene.mesh.verts),
        "tris": tris_est,
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": list(getattr(scene, "tree_instances", []) or []),
        "masks": [],
        "road_hits": [],
        "errors": [],
    }
    return rep


# ==============================================================================
# Cycle 4 hero DEZ props, compact parked cars, cart corrals, double lot lamps & tree islands
# ==============================================================================
def add_parked_car_compact(scene, cx, cz, axis="H", color=(150, 156, 162), style="sedan", heading=1.0):
    """Cycle 4/5: lightweight (~156 verts) parked car seated flush on lowest wheel-contact ground
    so levitation == 0 and wheel_sink == 0 even on gently sloping lots."""
    fsb = scene.fsb
    L = 4.46 if style != "van" else 4.92
    W = 1.80 if style != "van" else 1.92
    # lowest ground across wheel-contact footprint (guarantees 0 levitation on slopes)
    gmin = float(fsb.surface_y(cx, cz, mode="max_ground"))
    for a in (-L * 0.31, L * 0.31):
        for b in (-W * 0.5 + 0.06, W * 0.5 - 0.06):
            for da in (-0.34, 0.34):
                if axis == "H":
                    px, pz = cx + heading * (a + da), cz + b
                else:
                    px, pz = cx + b, cz + heading * (a + da)
                gy = float(fsb.surface_y(px, pz, mode="max_ground"))
                if gy < gmin:
                    gmin = gy
    y0 = gmin + 0.020
    hb = 0.70 if style != "van" else 0.96
    hc = 0.60 if style != "van" else 0.80
    paint = scene.mat_bank.register_car_paint(tuple(float(c) / 255.0 for c in color[:3]))
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)

    def bbox_local(a0, a1, b0, b1, ya, yb, mat, skip_bottom=True):
        if axis == "H":
            wx0, wx1 = sorted((cx + heading * a0, cx + heading * a1))
            wz0, wz1 = sorted((cz + b0, cz + b1))
        else:
            wx0, wx1 = sorted((cx + b0, cx + b1))
            wz0, wz1 = sorted((cz + heading * a0, cz + heading * a1))
        _box(scene, wx0, wx1, ya, yb, wz0, wz1, mat, 2.0, skip_bottom=skip_bottom)

    # lower body
    bbox_local(-L * 0.5, L * 0.5, -W * 0.5, W * 0.5, y0 + 0.22, y0 + 0.22 + hb, paint, skip_bottom=True)
    # cabin glass greenhouse (dark tinted) + painted roof cap
    cab_len = L * 0.48 if style != "van" else L * 0.72
    cab_off = -0.10 if style != "van" else -0.15
    bbox_local(cab_off - cab_len * 0.5, cab_off + cab_len * 0.5, -W * 0.5 + 0.10, W * 0.5 - 0.10,
               y0 + 0.22 + hb, y0 + 0.22 + hb + hc, "DezDarkMetalDE", skip_bottom=True)
    bbox_local(cab_off - cab_len * 0.44, cab_off + cab_len * 0.44, -W * 0.5 + 0.16, W * 0.5 - 0.16,
               y0 + 0.22 + hb + hc, y0 + 0.22 + hb + hc + 0.06, paint, skip_bottom=True)
    # 4 wheels: tire block + outer rim quad strip
    wr = 0.31 if style != "van" else 0.34
    wxs = (-L * 0.31, L * 0.31)
    for wa in wxs:
        for sb in (-1.0, 1.0):
            wb = sb * (W * 0.5 - 0.06)
            bbox_local(wa - wr, wa + wr, wb - 0.11, wb + 0.11, y0 + 0.002, y0 + 0.002 + wr * 2.0, "CarTireDE", skip_bottom=True)
            # bright rim hub plate on outer wheel face
            if axis == "H":
                xr = wx0_r = cx + heading * wa
                zq0, zq1 = sorted((cz + wb + sb * 0.115, cz + wb + sb * 0.115))
                _quad(scene, (xr - 0.16, y0 + 0.14, cz + wb + sb * 0.115), (xr + 0.16, y0 + 0.14, cz + wb + sb * 0.115),
                      (xr + 0.16, y0 + 0.44, cz + wb + sb * 0.115), (xr - 0.16, y0 + 0.44, cz + wb + sb * 0.115),
                      "CarRimDE", 1.0, expected_n=(0, 0, sb))
            else:
                zr = cz + heading * wa
                _quad(scene, (cx + wb + sb * 0.115, y0 + 0.14, zr - 0.16), (cx + wb + sb * 0.115, y0 + 0.14, zr + 0.16),
                      (cx + wb + sb * 0.115, y0 + 0.44, zr + 0.16), (cx + wb + sb * 0.115, y0 + 0.44, zr - 0.16),
                      "CarRimDE", 1.0, expected_n=(sb, 0, 0))
    yaw_deg = 0.0 if axis == "H" else 90.0
    scene.register_collision_box(
        f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle", cx, cz, L, W, yaw_deg, y0, 1.45,
    )


def add_cart_corral(scene, cx, cz, axis="H"):
    """Steel shopping-cart corral: 4 galvanized corner posts + dark steel top & mid rails + concrete curb."""
    g = float(scene.fsb.hgt_at(cx, cz))
    L, W, H = 2.3, 0.92, 1.05
    if axis == "V":
        L, W = W, L
    # low concrete sill + steel posts + rails
    _box(scene, cx - L * 0.5, cx + L * 0.5, g - 0.10, g + 0.09, cz - W * 0.5, cz + W * 0.5, "concrete_conc", 2.0, skip_bottom=True)
    for sx in (-L * 0.5 + 0.08, L * 0.5 - 0.08):
        for sz in (-W * 0.5 + 0.05, W * 0.5 - 0.05):
            _cyl(scene, cx + sx, cz + sz, g - 0.15, g + H, 0.028, "GalvSteelDE", segs=4, cap_top=True)
    for yr in (g + H - 0.04, g + 0.52):
        _box(scene, cx - L * 0.5, cx + L * 0.5, yr - 0.035, yr + 0.035, cz - W * 0.5, cz - W * 0.5 + 0.05, "DezMullionAluDE", 2.0)
        _box(scene, cx - L * 0.5, cx + L * 0.5, yr - 0.035, yr + 0.035, cz + W * 0.5 - 0.05, cz + W * 0.5, "DezMullionAluDE", 2.0)
        _box(scene, cx - L * 0.5, cx - L * 0.5 + 0.05, yr - 0.035, yr + 0.035, cz - W * 0.5, cz + W * 0.5, "DezMullionAluDE", 2.0)
        _box(scene, cx + L * 0.5 - 0.05, cx + L * 0.5, yr - 0.035, yr + 0.035, cz - W * 0.5, cz + W * 0.5, "DezMullionAluDE", 2.0)
    # red header tag strip on long outer side
    _box(scene, cx - L * 0.28, cx + L * 0.28, g + H - 0.22, g + H - 0.06, cz + W * 0.5 - 0.02, cz + W * 0.5 + 0.02, "DezRedBrandDE", 2.0)
    scene.register_collision_box(f"cart_corral_{len(scene.collision_boxes) + 1:02d}", "sign", cx, cz, L, W, 0.0, g, H)


def add_double_lamp_pole(scene, cx, cz, yaw_deg=0.0, height=8.4):
    """Double-head parking-lot light pole with two opposing LED arms."""
    g = float(scene.fsb.hgt_at(cx, cz))
    _cyl(scene, cx, cz, g - 0.45, g + 0.55, 0.16, "DezPanelDarkDE", segs=8, cap_top=True)
    _cyl(scene, cx, cz, g + 0.50, g + height, 0.095, "GalvSteelDE", segs=6, cap_top=True)
    rad = math.radians(yaw_deg)
    ax, az = math.cos(rad), -math.sin(rad)
    for sgn in (-1.0, 1.0):
        ex, ez = cx + ax * sgn * 1.15, cz + az * sgn * 1.15
        _box(scene, min(cx, ex) - 0.05, max(cx, ex) + 0.05, g + height - 0.10, g + height + 0.02,
             min(cz, ez) - 0.05, max(cz, ez) + 0.05, "GalvSteelDE", 2.0)
        _box(scene, min(cx + ax * sgn * 1.0, cx + ax * sgn * 1.45) - 0.06, max(cx + ax * sgn * 1.0, cx + ax * sgn * 1.45) + 0.06,
             g + height - 0.16, g + height - 0.02,
             min(cz + az * sgn * 1.0, cz + az * sgn * 1.45) - 0.06, max(cz + az * sgn * 1.0, cz + az * sgn * 1.45) + 0.06,
             "DezHvacGreyDE", 2.0)
        # Cycle 6: warm emissive LED lens quad under each luminaire head (4 verts, faces down)
        lx, lz = cx + ax * sgn * 1.225, cz + az * sgn * 1.225
        yl_ = g + height - 0.158
        _quad(scene, (lx - 0.22, yl_, lz - 0.14), (lx + 0.22, yl_, lz - 0.14),
              (lx + 0.22, yl_, lz + 0.14), (lx - 0.22, yl_, lz + 0.14),
              "LampHeadLEDDE", uv_scale=1.0, expected_n=(0, -1, 0))
    scene.register_collision_box(f"lot_lamp_{len(scene.collision_boxes) + 1:02d}", "lamp", cx, cz, 0.3, 0.3, 0.0, g, height)


def add_dez_totem(scene, x, z, sign_mat="SignDezParkDE", yaw_face=1.0):
    """Directional shopping-center totem: dark steel frame + red header + double-sided sign faces."""
    g = float(scene.fsb.hgt_at(x, z))
    _box(scene, x - 0.42, x + 0.42, g - 0.15, g + 2.65, z - 0.16, z + 0.16, "DezPanelDarkDE", 2.0)
    _box(scene, x - 0.48, x + 0.48, g + 2.65, g + 2.83, z - 0.20, z + 0.20, "DezMullionAluDE", 2.0)
    # red top header cap
    _box(scene, x - 0.42, x + 0.42, g + 2.55, g + 2.80, z - 0.18, z + 0.18, "DezRedBrandDE", 2.0)
    # sign face front/back
    _fascia(scene, x, g + 1.90, z + 0.20, 0.0, 1.0, 0.82, 1.15, sign_mat, depth=0.10)
    _fascia(scene, x, g + 1.90, z - 0.20, 0.0, -1.0, 0.82, 1.15, sign_mat, depth=0.10)
    scene.register_collision_box(f"dez_totem_{len(scene.collision_boxes) + 1:02d}", "sign", x, z, 0.96, 0.4, 0.0, g, 2.8)


def add_tree_island(scene, cx, cz, species="linden", scale=0.92, seed=71):
    """Square granite-curbed planted tree island with soil bed + native tree registration."""
    g = float(scene.fsb.hgt_at(cx, cz))
    hw = 1.06
    _box(scene, cx - hw, cx + hw, g - 0.20, g + 0.24, cz - hw, cz - hw + 0.16, "BordsteinGranitDE", 1.2, skip_bottom=True)
    _box(scene, cx - hw, cx + hw, g - 0.20, g + 0.24, cz + hw - 0.16, cz + hw, "BordsteinGranitDE", 1.2, skip_bottom=True)
    _box(scene, cx - hw, cx - hw + 0.16, g - 0.20, g + 0.24, cz - hw + 0.16, cz + hw - 0.16, "BordsteinGranitDE", 1.2, skip_bottom=True)
    _box(scene, cx + hw - 0.16, cx + hw, g - 0.20, g + 0.24, cz - hw + 0.16, cz + hw - 0.16, "BordsteinGranitDE", 1.2, skip_bottom=True)
    _quad(scene, (cx - hw + 0.16, g + 0.19, cz - hw + 0.16), (cx + hw - 0.16, g + 0.19, cz - hw + 0.16),
          (cx + hw - 0.16, g + 0.19, cz + hw - 0.16), (cx - hw + 0.16, g + 0.19, cz + hw - 0.16),
          "grass", uv_scale=2.0, expected_n=(0, 1, 0))
    scene.register_collision_box(f"tree_island_{len(scene.collision_boxes) + 1:02d}", "structure", cx, cz, hw * 2.0, hw * 2.0, 0.0, g, 0.24)
    scene.add_tree((round(cx, 2), round(cz, 2)), species=species, scale=scale,
                   yaw_deg=round((cx * 29.0 + cz * 17.0 + seed) % 360.0, 1), y_offset=0.16)
    ALL_TREES.append((cx, cz))


def add_parking_bays_explicit(scene, bay_specs):
    """Cycle 4: explicit FSB-verified parking bay rectangles with crisp stripes, compact car rows
    and selective detailed hero cars flush on the bay surface (zero wheel sink, zero levitation)."""
    fsb = scene.fsb
    palette = [
        (192, 195, 198), (122, 128, 134), (134, 36, 34), (36, 68, 122),
        (212, 208, 196), (66, 72, 78), (162, 164, 168), (24, 52, 86),
        (238, 240, 240), (72, 82, 60), (156, 110, 38), (48, 52, 58),
    ]
    n_bays, n_cars, n_detail = 0, 0, 0
    for (lab, x0, z0, Lx, Lz, nb, car_plan, axis) in bay_specs:
        if axis == "V":
            x0, z0, Lx, Lz = x0, z0, Lx, Lz
        try:
            scene.add_parking_bay([(x0, z0), (x0 + Lx, z0), (x0 + Lx, z0 + Lz), (x0, z0 + Lz)],
                                  bays=nb, angle_deg=(90 if axis == "V" else 0),
                                  surface="cobble_cool_de", with_cars=False, depth=(Lz if axis == "H" else Lx))
            n_bays += 1
        except Exception as exc:
            print(f"  [WARN] explicit bay {lab}: {exc}", flush=True)
            continue
        stall_len = (Lx if axis == "H" else Lz) / nb
        car_axis = ("V" if axis == "H" else "H")  # car length runs along bay DEPTH (perpendicular parking)
        for k in range(nb):
            plan = car_plan[k] if k < len(car_plan) else 0  # 0=empty, 1=compact, 2=detailed
            if plan == 0:
                continue
            if axis == "H":
                cx = x0 + (k + 0.5) * stall_len
                cz = z0 + Lz * 0.5
            else:
                cx = x0 + Lx * 0.5
                cz = z0 + (k + 0.5) * stall_len
            gy = float(fsb.surface_y(cx, cz, mode="max_ground"))
            col = palette[(n_cars * 3 + k + len(lab)) % len(palette)]
            style = ("sedan", "wagon", "van", "sedan")[n_cars % 4]
            heading = 1.0 if (n_cars % 2 == 0) else -1.0
            if plan == 2:
                # detailed car length along Z when bay is horizontal (axis=='H'), along X when vertical
                yaw_blender = 90.0 if axis == "H" else 0.0
                if heading < 0:
                    yaw_blender += 180.0
                try:
                    scene.add_parked_car((round(cx, 2), round(cz, 2)), yaw_blender, style=style,
                                         color=col, base_y_override=gy + 0.022)
                    n_cars += 1
                    n_detail += 1
                except Exception as exc:
                    print(f"  [WARN] detailed car {lab}: {exc}", flush=True)
            else:
                try:
                    add_parked_car_compact(scene, round(cx, 2), round(cz, 2), axis=car_axis, color=col,
                                           style=style, heading=heading)
                    n_cars += 1
                except Exception as exc:
                    print(f"  [WARN] compact car {lab}: {exc}", flush=True)
    return n_bays, n_cars, n_detail


def enrich_commercial_building(scene, bld, fp, idx, key, sign_mat=None, canopy=True, ribbon=True):
    """Cycle 4: upgrade a flat-roofed commercial/retail block with continuous ribbon glazing,
    a projecting canopy slab and a bold brand fascia sign on its street-facing main face."""
    poly = fp
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx = 0.5 * (min(xs) + max(xs))
    cz = 0.5 * (min(zs) + max(zs))
    g = float(scene.fsb.hgt_at(cx, cz))
    # Find longest edge of fp
    best = None
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if best is None or L > best[0]:
            best = (L, a, b)
    if best is None or best[0] < 8.0:
        return
    L, a, b = best
    ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, nz = -uz, ux
    # Ensure normal points away from centroid
    if nx * (cx - 0.5 * (a[0] + b[0])) + nz * (cz - 0.5 * (a[1] + b[1])) < 0.0:
        nx, nz = -nx, -nz
    h_tot = max(3.5, float(bld.get("height_m") or 10.0))
    y_eave = g + h_tot - 0.55
    # Continuous blue-tinted ribbon glazing on upper floor (~1.55 m tall)
    if ribbon:
        r_y0, r_y1 = max(g + 3.6, y_eave - 2.6), y_eave - 0.95
        if r_y1 - r_y0 > 0.9:
            def pt(u, y, d):
                return (a[0] + ux * u + nx * d, y, a[1] + uz * u + nz * d)
            _quad(scene, pt(0.45, r_y0 - 0.10, 0.04), pt(L - 0.45, r_y0 - 0.10, 0.04),
                  pt(L - 0.45, r_y1 + 0.10, 0.04), pt(0.45, r_y1 + 0.10, 0.04),
                  "DezDarkMetalDE", uv_scale=3.0, expected_n=(nx, 0, nz))
            _quad(scene, pt(0.55, r_y0, 0.07), pt(L - 0.55, r_y0, 0.07),
                  pt(L - 0.55, r_y1, 0.07), pt(0.55, r_y1, 0.07),
                  "DezGlassBlueDE", uv_scale=4.0, expected_n=(nx, 0, nz))
            nm_ = max(2, int(round(L / 3.4)))
            for k in range(nm_ + 1):
                mu = 0.55 + (L - 1.10) * k / nm_
                _quad(scene, pt(mu - 0.06, r_y0, 0.09), pt(mu + 0.06, r_y0, 0.09),
                      pt(mu + 0.06, r_y1, 0.09), pt(mu - 0.06, r_y1, 0.09),
                      "DezMullionAluDE", uv_scale=2.0, expected_n=(nx, 0, nz))
    # Projecting aluminum canopy slab over ground floor (only where asphalt-free along entire outer edge)
    if canopy and L >= 9.0:
        def pt(u, y, d):
            return (a[0] + ux * u + nx * d, y, a[1] + uz * u + nz * d)
        c_y = g + 3.45
        d_out = 1.12
        can_ok = True
        for t in (0.04, 0.25, 0.5, 0.75, 0.96):
            px_ = a[0] + ux * (L * t) + nx * (d_out + 0.15)
            pz_ = a[1] + uz * (L * t) + nz * (d_out + 0.15)
            if scene.fsb.has_asphalt_pad(px_, pz_, pad=0.08):
                can_ok = False
                break
        if can_ok:
            _quad(scene, pt(0.5, c_y, 0.02), pt(L - 0.5, c_y, 0.02), pt(L - 0.5, c_y, d_out), pt(0.5, c_y, d_out),
                  "DezPanelDarkDE", uv_scale=3.0, expected_n=(0, -1, 0))
            _quad(scene, pt(0.5, c_y + 0.30, 0.02), pt(L - 0.5, c_y + 0.30, 0.02), pt(L - 0.5, c_y + 0.30, d_out), pt(0.5, c_y + 0.30, d_out),
                  "DezPanelLightDE", uv_scale=3.0, expected_n=(0, 1, 0))
            _quad(scene, pt(0.5, c_y, d_out), pt(L - 0.5, c_y, d_out), pt(L - 0.5, c_y + 0.30, d_out), pt(0.5, c_y + 0.30, d_out),
                  "DezPanelLightDE", uv_scale=3.0, expected_n=(nx, 0, nz))
            # slim support posts (only emit when column spot is asphalt-free)
            for pu in (1.2, L - 1.2):
                cpx = a[0] + ux * pu + nx * (d_out - 0.12)
                cpz = a[1] + uz * pu + nz * (d_out - 0.12)
                if not scene.fsb.has_asphalt_pad(cpx, cpz, pad=0.12):
                    _cyl(scene, cpx, cpz, g - 0.35, c_y, 0.08, "DezMullionAluDE", segs=6, cap_top=False)
    # Brand fascia sign on main face
    if sign_mat:
        mx = a[0] + ux * L * 0.5 + nx * 0.30
        mz = a[1] + uz * L * 0.5 + nz * 0.30
        _fascia(scene, mx, y_eave - 0.35, mz, nx, nz, min(11.5, L * 0.5), 1.35, sign_mat, depth=0.24)


# ==============================================================================
def build_block_1(gt, assigned):
    key = "ks037_dez_mall_core"
    cfg = BLOCKS[key]
    scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
    register_custom_materials(scene)
    domain = cfg["domain"]
    # 1) DEZ U-mall, south atrium, rooftop ridges/HVAC/east cooling towers
    wings_meta, rot = build_dez_complex(scene)
    occ = []
    for w in wings_meta:
        occ.append((w["x0"], w["x1"], w["z0"], w["z1"]))
    # Cycle 6: rebuilt DEZ main entrance portal volume + chevron canopy + entrance flag poles reserved in occ
    occ.append((5064.0, 5069.6, -4029.2, -3995.4))     # sloped portal wall + grey wing + north pylon
    occ.append((5064.0, 5072.55, -4016.0, -4005.0))    # chevron yellow canopy + slim columns
    for (fx_, fz_) in ((5070.8, -4003.8), (5073.0, -3991.6), (5073.2, -3995.2), (5073.4, -4031.2)):
        occ.append((fx_ - 0.28, fx_ + 0.28, fz_ - 0.28, fz_ + 0.28))
    if rot:
        occ.append((rot["x0"] - 2.0, rot["x1"] + 2.0, -3794.0, -3783.0))
    # Entrance portals / atrium canopy column footprints
    for (px, pz, w, d) in ((5072.0, -3782.6, 14.5, 4.5), (5172.0, -3782.0, 12.5, 3.2), (5048.0, -3782.0, 10.5, 3.2),
                           (5008.2, -4028.0, 3.4, 11.0), (5008.2, -3956.0, 3.4, 11.0),
                           (5101.0, -3903.0, 12.5, 3.4), (5216.5, -3960.0, 3.4, 11.0)):
        occ.append((px - w * 0.5, px + w * 0.5, pz - d * 0.5, pz + d * 0.5))
    in_dom, occ_hit, clear_spot, place_prop = make_guard(scene, domain)
    fsb = scene.fsb

    # 2) Main DEZ pylon totem in south forecourt
    totem_spot = None
    for cand in ((5056.0, -3770.0), (5030.0, -3778.0), (5112.0, -3775.0), (5140.0, -3778.0), (5152.0, -3750.0), (5054.0, -3744.0)):
        if clear_spot(occ, cand[0], cand[1], pad=1.6, occ_pad=1.5):
            totem_spot = cand
            break
    if totem_spot:
        tx, tz = totem_spot
        gy = float(scene.ground_y(tx, tz))
        _box(scene, tx - 0.14, tx + 0.14, gy - 0.5, gy + 5.2, tz - 0.14, tz + 0.14, "DezMullionAluDE", 1.8)
        _box(scene, tx - 1.7, tx + 1.7, gy + 3.5, gy + 5.75, tz - 0.18, tz + 0.18, "DezRedBrandDE", 2.0)
        _fascia(scene, tx, gy + 4.65, tz + 0.24, 0.0, 1.0, 3.1, 1.85, "SignDezMainDE", depth=0.10)
        _fascia(scene, tx, gy + 4.65, tz - 0.24, 0.0, -1.0, 3.1, 1.85, "SignDezMainDE", depth=0.10)
        occ.append((tx - 1.9, tx + 1.9, tz - 0.6, tz + 0.6))
        scene.register_collision_box("dez_pylon_totem", "sign", tx, tz, 3.4, 0.5, 0.0, gy, 5.75)

    # 3) Forecourt & courtyard furniture (kept clear of parking bays below)
    place_prop(occ, 5060.0, -3762.0, furniture_de.add_parking_meter_de, pad=1.0, occ_pad=0.8)
    place_prop(occ, 5098.0, -3766.0, furniture_de.add_parking_meter_de, pad=1.0, occ_pad=0.8)
    place_prop(occ, 5088.0, -3780.0, furniture_de.add_german_park_bench, pad=1.1, ring=0.8, yaw=180.0, length=1.8)
    place_prop(occ, 5074.0, -3780.0, furniture_de.add_german_park_bench, pad=1.1, ring=0.8, yaw=180.0, length=1.8)
    place_prop(occ, 5110.0, -3781.0, furniture_de.add_german_park_bench, pad=1.1, ring=0.8, yaw=180.0, length=1.8)
    place_prop(occ, 5126.0, -3781.0, furniture_de.add_german_park_bench, pad=1.1, ring=0.8, yaw=180.0, length=1.8)
    place_prop(occ, 5076.0, -3906.0, furniture_de.add_hex_concrete_planter, pad=1.2, ring=0.8, seed=371)
    place_prop(occ, 5104.0, -3906.0, furniture_de.add_hex_concrete_planter, pad=1.2, ring=0.8, seed=372)
    place_prop(occ, 5132.0, -3906.0, furniture_de.add_hex_concrete_planter, pad=1.2, ring=0.8, seed=373)
    place_prop(occ, 5076.5, -3986.5, furniture_de.add_hex_concrete_planter, pad=1.2, ring=0.8, seed=374)
    place_prop(occ, 5138.0, -3990.0, furniture_de.add_hex_concrete_planter, pad=1.2, ring=0.8, seed=375)
    place_prop(occ, 5048.0, -3781.0, furniture_de.add_deutsche_post_box, pad=1.1, ring=0.7, yaw=0.0, mount="pedestal")
    for (bx, bz) in ((5072.0, -3785.0), (5080.0, -3785.0), (5104.0, -3785.0), (5112.0, -3785.0), (5158.0, -3785.0), (5166.0, -3785.0)):
        place_prop(occ, bx, bz, furniture_de.add_stvo_bollard, pad=0.9, occ_pad=0.6, yaw=0.0, style="drop_post")
    place_prop(occ, 5034.0, -3774.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=180.0, code="Z205", height=2.2)
    place_prop(occ, 5196.0, -3772.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=180.0, code="Z205", height=2.2)
    place_prop(occ, 5004.0, -4020.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=90.0, code="Z274-30", height=2.2)
    add_hedge_safe(scene, domain, occ, [(5044.0, -3775.0), (5050.0, -3775.0)], seed=3801)

    # 4) Cycle 4: DEZ Parking Lot & Courtyard Life
    #    Explicit FSB-verified parking bays (South forecourt + Inner courtyard + East apron)
    #    with painted white stalls and dense parked car rows (compact + detailed hero cars).
    bay_specs = [
        # South forecourt (visible from street_view / low-aerial DEZ diagnostic)
        ("SF_W1", 5016.0, -3782.4, 14.4, 4.4, 3, [1, 0, 1], "H"),
        ("SF_W2", 5032.0, -3787.2, 14.4, 4.4, 3, [1, 1, 0], "H"),
        ("SF_W3", 5048.0, -3787.2, 14.4, 4.4, 3, [1, 0, 0], "H"),
        ("SF_E1", 5128.0, -3788.0, 14.4, 4.4, 3, [0, 1, 1], "H"),
        ("SF_E2", 5138.0, -3777.6, 14.4, 4.4, 3, [1, 2, 0], "H"),
        ("SF_E3", 5192.0, -3777.6, 14.4, 4.4, 3, [1, 0, 0], "H"),
        # Inner courtyard rows (between west wing & east wing)
        ("CY_N1", 5098.0, -4034.0, 14.4, 4.6, 3, [1, 1, 0], "H"),
        ("CY_N2", 5114.0, -4034.0, 14.4, 4.6, 3, [0, 1, 0], "H"),
        ("CY_M1", 5128.0, -4022.0, 14.4, 4.6, 3, [1, 0, 1], "H"),
        ("CY_C1", 5094.0, -3986.0, 14.4, 4.6, 3, [1, 0, 0], "H"),
        ("CY_C2", 5110.0, -3986.0, 14.4, 4.6, 3, [0, 2, 1], "H"),
        ("CY_S1", 5096.0, -3936.0, 14.4, 4.6, 3, [1, 0, 0], "H"),
        ("CY_S2", 5112.0, -3936.0, 14.4, 4.6, 3, [0, 1, 0], "H"),
        ("CY_S3", 5128.0, -3936.0, 14.4, 4.6, 3, [1, 1, 0], "H"),
        ("CY_S4", 5098.0, -3930.0, 14.4, 4.6, 3, [0, 0, 1], "H"),
        ("CY_S5", 5114.0, -3916.0, 14.4, 4.6, 3, [1, 0, 0], "H"),
        ("CY_S6", 5116.0, -3906.0, 14.4, 4.6, 3, [0, 1, 0], "H"),
        # ("CY_W1".."CY_W3" moved aside in Cycle 6 to PT_A/PT_B/PT_C in front of rebuilt main entrance portal)
        # Main entrance portal parking rows in front of rebuilt DEZ main entrance (verified flat & asphalt-free)
        ("PT_A", 5076.4, -4019.0, 5.2, 9.2, 4, [1, 0, 1, 1], "V"),
        ("PT_B", 5076.8, -4002.2, 5.0, 10.0, 4, [1, 1, 0, 1], "V"),
        ("PT_C", 5074.6, -4034.2, 5.2, 6.6, 3, [1, 0, 1], "V"),
        # East apron along east wing
        ("EA_1", 5214.0, -3996.0, 4.6, 14.4, 3, [1, 0, 0], "V"),
        ("EA_2", 5214.0, -3980.0, 4.6, 14.4, 3, [0, 1, 0], "V"),
        ("EA_3", 5214.0, -3964.0, 4.6, 14.4, 3, [1, 1, 0], "V"),
        ("EA_4", 5214.0, -3948.0, 4.6, 14.4, 3, [0, 0, 1], "V"),
    ]
    n_bays, n_cars, n_detail = add_parking_bays_explicit(scene, bay_specs)
    print(f"  [B1 parking] bays={n_bays} cars={n_cars} detail={n_detail}", flush=True)
    for (lab, x0, z0, Lx, Lz, nb, plan, axis) in bay_specs:
        occ.append((x0 - 0.4, x0 + Lx + 0.4, z0 - 0.4, z0 + Lz + 0.4))

    # Steel shopping-cart corrals at verified clear forecourt/courtyard spots
    for (cx, cz, ax) in ((5034.0, -3778.0, "H"), (5146.0, -3772.0, "H"), (5214.0, -3998.0, "V"),
                         (5082.0, -4048.0, "H"), (5078.0, -3926.0, "V")):
        if clear_spot(occ, cx, cz, pad=1.1, occ_pad=1.6):
            add_cart_corral(scene, cx, cz, axis=ax)
            occ.append((cx - 1.6, cx + 1.6, cz - 1.6, cz + 1.6))

    # Double-head parking-lot light poles around forecourt & courtyard
    for (lx, lz, lyaw) in ((5022.0, -3788.0, 90.0), (5068.0, -3788.0, 90.0), (5148.0, -3784.0, 90.0),
                           (5060.0, -3984.0, 0.0), (5100.0, -3888.0, 0.0), (5216.0, -3978.0, 90.0)):
        if clear_spot(occ, lx, lz, pad=0.8, occ_pad=1.2):
            add_double_lamp_pole(scene, lx, lz, yaw_deg=lyaw, height=8.4)
            occ.append((lx - 0.9, lx + 0.9, lz - 0.9, lz + 0.9))

    # Directional DEZ shopping-center totems at courtyard / east entrance approaches + entrance plaza
    for (tx, tz, smat) in ((5075.5, -4026.8, "SignDezParkDE"), (5074.5, -3992.0, "SignDezCornerDE"),
                           (5218.0, -3916.0, "SignDezParkDE"), (5010.0, -3820.0, "SignDezCornerDE")):
        if clear_spot(occ, tx, tz, pad=0.9, occ_pad=0.7):
            add_dez_totem(scene, tx, tz, sign_mat=smat)
            occ.append((tx - 0.8, tx + 0.8, tz - 0.6, tz + 0.6))

    # Planted granite-curbed tree islands in parking apron
    for (ix, iz, isp, isc) in ((5162.0, -3774.0, "linden", 0.86), (5136.0, -3998.0, "oak", 0.90), (5068.0, -4034.0, "linden", 0.82)):
        if clear_spot(occ, ix, iz, pad=1.5, occ_pad=1.4):
            add_tree_island(scene, ix, iz, species=isp, scale=isc, seed=int(ix + iz) % 97)
            occ.append((ix - 1.2, ix + 1.2, iz - 1.2, iz + 1.2))

    # 5) Pedestrian zebra crosswalks across the DEZ forecourt road toward South Atrium
    nz_b1 = 0
    for (zx, zz, znx, znz, zhalf) in (
        (5098.0, -3764.5, 0.0, 1.0, 2.6),
        (5148.0, -3766.0, 0.0, 1.0, 2.8),
        (5046.0, -3761.5, 0.0, 1.0, 2.6),
    ):
        if add_zebra_crossing(scene, zx, zz, znx, znz, width=3.2, half_len=zhalf, n_bars=5):
            nz_b1 += 1
    print(f"  [B1 zebras] placed={nz_b1}", flush=True)

    # 6) Smooth road-edge curbs + sidewalks on DEZ service roads (light allocation to keep <= 2.20 MiB)
    nc_smooth1 = add_road_curbs(scene, domain, occ, max_edges=4, max_verts=900)
    print(f"  [B1 infra] smooth_curbs={nc_smooth1}", flush=True)

    # 7) Native street trees inside hero box (fill remaining clear spots along perimeter)
    fill_trees(scene, domain, occ, 12, seed=3712, min_sep=6.9, pad=1.5)

    glb_path = os.path.join(LANDMARKS_DIR, f"{key}.glb")
    rep = finalize_block(scene, glb_path, max_mib=2.20, emissive_patch={
        "ShopSign_ks037_dez_main": [0.95, 0.085, 0.085],
        "ShopSign_ks037_dez_entrance": [0.95, 0.085, 0.085],
        "ShopSign_ks037_dez_corner": [0.95, 0.085, 0.085],
        "ShopSign_ks037_dez_park": [0.90, 0.08, 0.08],
        "ShopSign_ks037_rewe_center": [0.08, 0.68, 0.22],
        "ShopSign_ks037_dez_roof": [1.15, 0.09, 0.09],
        "ShopSign_ks037_dez_roof_kassel": [1.15, 0.09, 0.09],
        "DezInteriorWarmDE": [0.82, 0.62, 0.30],
        "DezInteriorLightDE": [0.90, 0.82, 0.60],
        "DezGlassBlueDE": [0.07, 0.14, 0.24],
        "DezGlassSkyDE": [0.16, 0.26, 0.36],
        "DezSkylightBrightDE": [0.28, 0.36, 0.42],
    })
    return {"scene": scene, "id": key, "name": cfg["name"], "glb": glb_path, "report": rep, "extra_masks": cfg["masks"]}


def build_block_ne(gt, assigned):
    """Cycle 4: NE forecourt / row houses / east strip & west row houses split out of old B1
    so the DEZ hero block has a crisp 2.20 MiB budget while 100% of KS-037 stays masked."""
    key = "ks037_ne_b3_forecourt"
    cfg = BLOCKS[key]
    scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
    register_custom_materials(scene)
    domain = cfg["domain"]
    in_dom, occ_hit, clear_spot, place_prop = make_guard(scene, domain)
    # Seed occ with DEZ mall footprints + hero bays so NE trees/curbs/parking never intrude into DEZ
    occ = [
        (5016.0, 5064.0, -4052.0, -3898.0),
        (5016.0, 5208.0, -3898.0, -3794.0),
        (5152.0, 5212.0, -4004.0, -3898.0),
        (5070.0, 5126.0, -3796.5, -3783.0),
        (5042.0, 5054.0, -3796.0, -3788.0),
        (5166.0, 5178.0, -3796.0, -3788.0),
        (5008.0, 5020.0, -4052.0, -3898.0),
        (5016.0, 5220.0, -3768.0, -3714.0),
        (5222.0, 5244.0, -4010.0, -3840.0),
    ]
    # Reserve hero parking bays / forecourt strips so NE props don't collide
    occ.extend([
        (4990.0, 5235.0, -4065.0, -3768.0),
    ])
    # Commercial blocks north/east of DEZ: ribbon glazing + canopy + bold brand signage
    enrich_cfg = {
        "way/366709899": ("SignNordGewerbeDE", True),
        "way/178557129": ("SignAutohausDE", True),
    }
    for idx, b in enumerate(assigned[key]):
        poly = clean_poly(b.get("polygon_world") or b.get("hull_world") or [])
        if len(poly) < 3:
            continue
        try:
            rect_c, met = kbk.oriented_rect_from_poly(poly)
            rect_c = clean_poly(rect_c)
        except Exception:
            rect_c = poly
        fp, fac = fit_footprint(scene, rect_c, min_area=12.0, pad=0.45)
        if fp is None:
            fp, fac = fit_footprint(scene, poly, min_area=12.0, pad=0.40)
        if fp is None:
            print(f"  [skip] {key} {b['id']} no clear footprint", flush=True)
            continue
        info = build_rect_building(scene, b, fp, idx, key)
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        occ.append((min(xs), max(xs), min(zs), max(zs)))
        if b["id"] in enrich_cfg:
            smat, has_can = enrich_cfg[b["id"]]
            enrich_commercial_building(scene, b, fp, idx, key, sign_mat=smat, canopy=has_can, ribbon=True)
    # NVV stop pylons / furniture along NE forecourt
    for (px, pz, pyaw) in ((5035.0, -3742.0, 180.0), (5182.0, -3738.0, 180.0)):
        place_prop(occ, px, pz, furniture_de.add_nvv_stop_pylon, pad=1.2, occ_pad=1.0, yaw=pyaw)
    place_prop(occ, 5008.0, -3762.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=180.0, code="Z205", height=2.2)
    place_prop(occ, 5198.0, -3758.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=180.0, code="Z205", height=2.2)
    place_prop(occ, 5228.0, -3800.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=90.0, code="Z274-30", height=2.2)
    for (bx, bz) in ((5018.0, -3748.0), (5052.0, -3748.0), (5124.0, -3748.0), (5176.0, -3746.0)):
        place_prop(occ, bx, bz, furniture_de.add_german_park_bench, pad=1.1, occ_pad=0.8, ring=0.8, yaw=180.0, length=1.8)
    for (hx, hz) in ((4996.0, -3738.0), (5216.0, -3836.0)):
        add_hedge_safe(scene, domain, occ, [(hx, hz), (hx + 5.0, hz)], seed=int(hx + abs(hz)) % 97)
    # Tram rails / catenary along east Lossetalbahn edge + curbs + parking
    nr_n = add_tram_rails(scene, domain)
    nm_n = add_catenary_masts(scene, domain, occ)
    nc_n = add_road_curbs(scene, domain, occ, max_edges=4, max_verts=1400)
    nb_n, ncar_n = add_parking_cars_auto(scene, domain, occ, target_cars=4, seed=9201, max_bays=2)
    print(f"  [{key} infra] rails={nr_n} masts={nm_n} curbs={nc_n} bays={nb_n} cars={ncar_n}", flush=True)

    # ---- Cycle 5: NE east-lot parking forecourt enrichment (x 5310..5345) ----
    # Flush-seated explicit parking rows + compact parked cars + directional DEZ totems + steel cart corrals
    from_toolkit_add_totem = add_dez_totem
    east_bays = [
        # (label, x0, z0, Lx, Lz, n_bays, car_plan, axis)
        ("NE_E1", 5313.0, -3944.4, 12.3, 4.6, 5, [1, 1, 0, 1, 1], "H"),   # 5 stalls, cars facing V
        ("NE_R2", 5327.9, -3930.8, 4.6, 12.75, 5, [1, 0, 1, 1, 0], "V"),  # 5 stalls, cars facing H
        ("NE_E3", 5326.0, -4055.2, 8.1, 4.4, 3, [1, 0, 1], "H"),           # 3 stalls, cars facing V
        # Cycle 6: 5 additional FSB-verified flat rows along east apron (x 5313..5343)
        ("NE_E4", 5313.5, -3937.6, 4.8, 10.0, 4, [1, 0, 1, 1], "V"),
        ("NE_E5", 5330.1, -4027.2, 4.8, 9.6, 4, [1, 1, 0, 1], "V"),
        ("NE_E6", 5328.0, -3772.6, 4.8, 10.0, 4, [0, 1, 1, 0], "V"),
        ("NE_E7", 5338.5, -3832.0, 4.8, 9.6, 4, [1, 0, 0, 1], "V"),
        ("NE_E8", 5332.5, -3847.4, 4.8, 10.0, 4, [1, 1, 0, 0], "V"),
    ]
    ne_b, ne_c, ne_d = add_parking_bays_explicit(scene, east_bays)
    east_bay_rects = [(5313.0, -3944.4, 12.3, 4.6), (5327.9, -3930.8, 4.6, 12.75), (5326.0, -4055.2, 8.1, 4.4),
                      (5313.5, -3937.6, 4.8, 10.0), (5330.1, -4027.2, 4.8, 9.6), (5328.0, -3772.6, 4.8, 10.0),
                      (5338.5, -3832.0, 4.8, 9.6), (5332.5, -3847.4, 4.8, 10.0)]
    for (x0_, z0_, Lx_, Lz_) in east_bay_rects:
        occ.append((x0_ - 0.5, x0_ + Lx_ + 0.5, z0_ - 0.5, z0_ + Lz_ + 0.5))
    # Cycle 6: painted white directional lane arrows flush on the east-lot aisles (verified asphalt)
    n_arr = 0
    for (ax_, az_, adir_) in ((5322.5, -4048.0, "N"), (5333.0, -4036.0, "N"), (5338.0, -4024.0, "N"),
                              (5315.0, -4058.0, "E"), (5330.0, -4042.0, "E")):
        try:
            add_road_arrow(scene, ax_, az_, direction=adir_, length=3.2)
            n_arr += 1
        except Exception as exc:
            print(f"  [WARN] NE arrow ({ax_},{az_}): {exc}", flush=True)
    # Spatially diverse flat-seated compact parked cars across the east lot (zero wheel sink, clear of trees)
    east_scatter = [
        (5318.0, -4066.0, "V", (172, 176, 180), "sedan", 1.0),
        (5330.5, -4050.5, "V", (128, 36, 34), "wagon", -1.0),
        (5333.0, -4014.0, "V", (40, 72, 118), "sedan", 1.0),
        (5333.0, -4006.0, "V", (206, 202, 190), "van", -1.0),
        (5338.0, -4045.5, "V", (58, 64, 70), "sedan", 1.0),
        (5342.0, -3858.0, "V", (162, 166, 170), "wagon", 1.0),
        (5342.0, -3842.0, "V", (150, 106, 38), "sedan", -1.0),
        (5342.0, -3818.0, "V", (24, 52, 86), "wagon", 1.0),
        (5342.0, -3804.0, "H", (188, 190, 192), "sedan", 1.0),
        (5327.0, -3754.0, "V", (60, 70, 56), "sedan", -1.0),
        (5336.0, -3754.0, "V", (132, 36, 34), "wagon", 1.0),
        (5321.0, -3734.0, "H", (48, 52, 58), "sedan", -1.0),
    ]
    ne_sc = 0
    for (cx_, cz_, ax_, col_, sty_, hdg_) in east_scatter:
        if clear_spot(occ, cx_, cz_, pad=1.4, occ_pad=1.0):
            try:
                add_parked_car_compact(scene, cx_, cz_, axis=ax_, color=col_, style=sty_, heading=hdg_)
                ne_sc += 1
            except Exception as exc:
                print(f"  [WARN] NE scatter car ({cx_},{cz_}): {exc}", flush=True)
    # Directional DEZ shopping-center totems at east-lot entrances
    for (tx_, tz_, smat_) in ((5311.0, -3926.0, "SignDezParkDE"), (5311.0, -4048.0, "SignDezCornerDE"),
                              (5341.0, -3846.0, "SignDezParkDE"), (5341.0, -3758.0, "SignDezCornerDE")):
        if clear_spot(occ, tx_, tz_, pad=1.0, occ_pad=1.0):
            from_toolkit_add_totem(scene, tx_, tz_, sign_mat=smat_)
            occ.append((tx_ - 0.8, tx_ + 0.8, tz_ - 0.6, tz_ + 0.6))
    # Steel shopping-cart corrals in the east lot
    for (cx_, cz_, ax_) in ((5318.0, -3920.0, "H"), (5340.0, -4058.0, "V"), (5341.0, -3836.0, "H"), (5320.0, -3768.0, "H")):
        if clear_spot(occ, cx_, cz_, pad=1.1, occ_pad=1.3):
            add_cart_corral(scene, cx_, cz_, axis=ax_)
            occ.append((cx_ - 1.5, cx_ + 1.5, cz_ - 1.5, cz_ + 1.5))
    # Parking-lot double-head light poles on east edges
    for (lx_, lz_, lyaw_) in ((5336.0, -3776.0, 90.0), (5342.0, -3740.0, 90.0)):
        if clear_spot(occ, lx_, lz_, pad=0.8, occ_pad=1.0):
            add_double_lamp_pole(scene, lx_, lz_, yaw_deg=lyaw_, height=8.4)
            occ.append((lx_ - 0.9, lx_ + 0.9, lz_ - 0.9, lz_ + 0.9))
    # Reserve east bay/scatter footprints against tree fill
    for (x0_, z0_, Lx_, Lz_) in east_bay_rects:
        occ.append((x0_ - 0.5, x0_ + Lx_ + 0.5, z0_ - 0.5, z0_ + Lz_ + 0.5))
    print(f"  [{key} east-lot] bays={ne_b} bay_cars={ne_c} scatter_cars={ne_sc} arrows={n_arr}", flush=True)

    fill_lamps(scene, domain, occ, 12, seed=3716)
    fill_trees(scene, domain, occ, 34, seed=3717, min_sep=6.9, pad=1.5)
    glb_path = os.path.join(LANDMARKS_DIR, f"{key}.glb")
    rep = finalize_block(scene, glb_path, max_mib=2.20)
    return {"scene": scene, "id": key, "name": cfg["name"], "glb": glb_path, "report": rep, "extra_masks": cfg["masks"]}


def add_gdw_villa_227b(scene, occ):
    """Cycle 6 bespoke hero: GDW Frankfurter Strasse 227b -- crisp white two-storey German
    gable-roof villa (steep terracotta clay tile roof with overhangs, arched central dormer,
    2 velux skylights, projecting dark-framed first-floor Erker bay on timber brackets above
    the recessed segmental-arched entrance porch, white-framed photoreal THA7 windows with
    granite sills, gable balcony + gable windows, ridge chimney, downpipes), horizontal
    timber-clad low side annex with clerestory ribbon glazing, grey steel picket fence + gate,
    utility boxes, house-number plaque 227b, white GDW cube sign on post, low hedges and
    native tree backdrop. Also adds collision boxes + occ exclusions."""
    def Pw(t, n):
        return (GDW_C0[0] + GDW_T[0] * t + GDW_N[0] * n, GDW_C0[1] + GDW_T[1] * t + GDW_N[1] * n)

    def P3(t, n, y):
        q = Pw(t, n)
        return (q[0], y, q[1])

    corner_xz = [Pw(0.0, 0.0), Pw(GDW_L, 0.0), Pw(GDW_L, -GDW_W), Pw(0.0, -GDW_W)]
    gvals = [float(scene.ground_y(x, z)) for x, z in corner_xz]
    g_front = float(scene.ground_y(GDW_C0[0], GDW_C0[1]))
    y_skirt = min(gvals + [g_front]) - 1.6
    YB = g_front
    eave_y = YB + 6.40
    ridge_y = YB + 12.52
    half_w = GDW_W * 0.5
    slope = (ridge_y - eave_y) / half_w
    ov_n = 0.44   # front/back eave overhang
    ov_t = 0.34   # gable rake overhang

    def roof_y(n):
        return ridge_y - slope * abs(n + half_w)

    def tri(p0, p1, p2, mat, nrm, uv_scale=2.5):
        mat = rmat(mat)
        a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
        en = (nrm[0], -nrm[2], nrm[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (a, b, c) if nx_ * en[0] + ny_ * en[1] + nz_ * en[2] >= 0.0 else (a, c, b)
        inv = 1.0 / max(0.1, float(uv_scale))
        uvs = [(0.0, 0.0), (abs(e1[0] + e1[2]) * inv, 0.0), (abs(e1[0] + e1[2]) * 0.5 * inv, abs(e1[1]) * inv)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat, uvs=uvs)

    def ob(t0, t1, n0, n1, y0_, y1_, mat, uv_scale=2.5):
        _obox(scene, GDW_C0, GDW_T, GDW_N, t0, t1, n0, n1, y0_, y1_, mat, uv_scale=uv_scale)

    def make_fr(p0, ux, uz, nx, nz):
        return {"p0": p0, "ux": ux, "uz": uz, "nx": nx, "nz": nz}

    def fpt(fr, u, y, d=0.0):
        return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)

    def fquad(fr, u0, u1, y0_, y1_, d, mat, uv_scale=2.5, uv_rect=None):
        _quad(scene, fpt(fr, u0, y0_, d), fpt(fr, u1, y0_, d), fpt(fr, u1, y1_, d), fpt(fr, u0, y1_, d),
              mat, uv_scale=uv_scale, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_rect=uv_rect)

    def fwin(fr, uc, h0, h1, w, cell, frame_mat="WhiteFrameDE", sill=True, frame_d=0.030, glass_d=0.046):
        y0_ = YB + h0
        y1_ = YB + h1
        fquad(fr, uc - w * 0.5 - 0.085, uc + w * 0.5 + 0.085, y0_ - 0.075, y1_ + 0.075, frame_d, frame_mat,
              uv_scale=2.0, uv_rect=(0.0, 0.0, 0.2, 0.2))
        fquad(fr, uc - w * 0.5, uc + w * 0.5, y0_, y1_, glass_d, "THA7WindowAtlasDE", uv_rect=THA7_UV[cell])
        if sill:
            _quad(scene, fpt(fr, uc - w * 0.5 - 0.12, y0_ - 0.085, 0.020), fpt(fr, uc + w * 0.5 + 0.12, y0_ - 0.085, 0.020),
                  fpt(fr, uc + w * 0.5 + 0.12, y0_ - 0.085, 0.135), fpt(fr, uc - w * 0.5 - 0.12, y0_ - 0.085, 0.135),
                  "granite_de", uv_scale=1.8, expected_n=(0.0, 1.0, 0.0))

    # ---- facade frames ----
    fr_front = make_fr(Pw(0.0, 0.0), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1])            # n=0, +N
    fr_gable = make_fr(Pw(0.0, -GDW_W), GDW_N[0], GDW_N[1], -GDW_T[0], -GDW_T[1])       # t=0, -T (left gable)
    fr_right = make_fr(Pw(GDW_L, 0.0), -GDW_N[0], -GDW_N[1], GDW_T[0], GDW_T[1])        # t=L, +T
    fr_back = make_fr(Pw(GDW_L, -GDW_W), -GDW_T[0], -GDW_T[1], -GDW_N[0], -GDW_N[1])    # n=-W, -N

    WHITE = "GdwPlasterWhiteDE"
    # ---- main walls ----
    for fr, Lw, h_t in ((fr_front, GDW_L, eave_y), (fr_back, GDW_L, eave_y), (fr_gable, GDW_W, eave_y), (fr_right, GDW_W, eave_y)):
        fquad(fr, 0.0, Lw, y_skirt, h_t, 0.0, WHITE, uv_scale=3.0)
    # dark plinth band along all sides
    for fr, Lw in ((fr_front, GDW_L), (fr_back, GDW_L), (fr_gable, GDW_W), (fr_right, GDW_W)):
        fquad(fr, 0.0, Lw, y_skirt, YB + 0.28, 0.03, "plinth_dark_de", uv_scale=2.2)
    # gable triangles (white plaster)
    tri(P3(0.0, 0.0, eave_y), P3(0.0, -GDW_W, eave_y), P3(0.0, -half_w, ridge_y), WHITE, (-GDW_T[0], 0.0, -GDW_T[1]), 3.0)
    tri(P3(GDW_L, 0.0, eave_y), P3(GDW_L, -GDW_W, eave_y), P3(GDW_L, -half_w, ridge_y), WHITE, (GDW_T[0], 0.0, GDW_T[1]), 3.0)
    # eaves cornice strip (proud white band under eave) + gutter
    ob(-0.05, GDW_L + 0.05, -0.03, 0.10, eave_y - 0.18, eave_y + 0.02, WHITE, 2.5)
    ob(-0.05 + ov_t, GDW_L + 0.05 - ov_t, ov_n - 0.11, ov_n + 0.01, roof_y(ov_n) - 0.10, roof_y(ov_n) + 0.015, "GalvSteelDE", 2.0)

    # ---- gable roof (two slopes + ridge cap + rake fascias) ----
    front_nrm = (slope * GDW_N[0], 1.0, slope * GDW_N[1])
    back_nrm = (-slope * GDW_N[0], 1.0, -slope * GDW_N[1])
    _quad(scene, P3(-ov_t, ov_n, roof_y(ov_n)), P3(GDW_L + ov_t, ov_n, roof_y(ov_n)),
          P3(GDW_L + ov_t, -half_w, ridge_y), P3(-ov_t, -half_w, ridge_y),
          "roof_clay_de", uv_scale=2.2, expected_n=front_nrm)
    _quad(scene, P3(GDW_L + ov_t, -GDW_W - ov_n, roof_y(-GDW_W - ov_n)), P3(-ov_t, -GDW_W - ov_n, roof_y(-GDW_W - ov_n)),
          P3(-ov_t, -half_w, ridge_y), P3(GDW_L + ov_t, -half_w, ridge_y),
          "roof_clay_de", uv_scale=2.2, expected_n=back_nrm)
    # ridge cap beam
    rp0 = P3(-ov_t - 0.02, -half_w, ridge_y + 0.03)
    rp1 = P3(GDW_L + ov_t + 0.02, -half_w, ridge_y + 0.03)
    ob(-ov_t - 0.02, GDW_L + ov_t + 0.02, -half_w - 0.09, -half_w + 0.09, ridge_y - 0.05, ridge_y + 0.085, "GdwRoofRidgeDE", 2.0)
    # bargeboards (rake fascias) on both gables
    for t_g, nrm_t in ((-ov_t, (-GDW_T[0], 0.0, -GDW_T[1])), (GDW_L + ov_t, (GDW_T[0], 0.0, GDW_T[1]))):
        for sgn_n, n_out in ((1.0, ov_n), (-1.0, -GDW_W - ov_n)):
            ring = -half_w
            a_lo = P3(t_g, n_out, roof_y(n_out) - 0.20)
            a_hi = P3(t_g, n_out, roof_y(n_out) + 0.02)
            b_lo = P3(t_g, ring, ridge_y - 0.20)
            b_hi = P3(t_g, ring, ridge_y + 0.04)
            _quad(scene, a_lo, b_lo, b_hi, a_hi, "GdwRoofRidgeDE", uv_scale=2.0, expected_n=nrm_t)

    # ---- front facade windows & details ----
    # upper floor left pair
    fwin(fr_front, 2.11, 3.74, 5.25, 1.08, "win_rollladen")
    fwin(fr_front, 3.36, 3.74, 5.25, 1.08, "win_2pane_blinds")
    # upper floor right windows
    fwin(fr_front, 9.38, 3.32, 5.68, 1.02, "win_rollladen")
    fwin(fr_front, 11.30, 3.30, 4.78, 1.34, "win_2pane_blinds")
    # ground floor left pair (tall)
    fwin(fr_front, 2.20, 0.66, 2.55, 1.04, "win_2pane")
    fwin(fr_front, 3.37, 0.65, 2.56, 1.12, "win_3pane")
    # ground floor right tall window
    fwin(fr_front, 8.72, 0.32, 2.52, 1.20, "win_3pane")
    # house number plaque 227b (near left corner)
    fquad(fr_front, 0.52, 1.36, YB + 2.28, YB + 2.72, 0.040, "SignHouse227bDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
    fquad(fr_front, 0.49, 1.39, YB + 2.25, YB + 2.75, 0.032, "KomEkomBlueDE", uv_scale=2.0)

    # ---- recessed segmental-arched entrance porch (t 4.65..7.30, n 0..0.34) with Erker above ----
    t_p0, t_p1 = 4.65, 7.30
    n_pf = 0.34
    arch_c = YB + 2.34
    # porch side piers + face wall panels (white plaster) at n=n_pf
    ob(t_p0, t_p0 + 0.42, 0.0, n_pf, y_skirt, YB + 2.78, WHITE, 2.6)
    ob(t_p1 - 0.42, t_p1, 0.0, n_pf, y_skirt, YB + 2.78, WHITE, 2.6)
    # lintel band above opening
    ob(t_p0, t_p1, 0.0, n_pf, YB + 2.62, YB + 2.80, WHITE, 2.6)
    # recessed back wall (dark shadowed porch interior) at n=0.05
    ob(t_p0 + 0.40, t_p1 - 0.40, 0.0, 0.06, y_skirt, YB + 2.66, "DezPanelLightGreyDE", 2.2)
    fr_porch = make_fr(Pw(t_p0 + 0.40, 0.06), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1])
    # entrance double door (dark) + glazed sidelights + fanlight
    fquad(fr_porch, 0.98, 1.82, YB + 0.02, YB + 2.06, 0.030, "GdwDarkDoorDE", uv_scale=2.0)
    fquad(fr_porch, 1.36, 1.44, YB + 0.05, YB + 2.02, 0.042, "DezDarkMetalDE", uv_scale=2.0)
    fquad(fr_porch, 1.16, 1.28, YB + 0.98, YB + 1.02, 0.045, "GalvSteelDE", uv_scale=2.0)
    fquad(fr_porch, 1.52, 1.64, YB + 0.98, YB + 1.02, 0.045, "GalvSteelDE", uv_scale=2.0)
    fquad(fr_porch, 0.16, 0.90, YB + 0.72, YB + 2.20, 0.034, "THA7WindowAtlasDE", uv_rect=THA7_UV["win_balcony"])
    fquad(fr_porch, 1.90, 2.22, YB + 0.72, YB + 2.20, 0.034, "THA7WindowAtlasDE", uv_rect=THA7_UV["win_bath"])
    fquad(fr_porch, 0.98, 1.82, YB + 2.10, YB + 2.42, 0.034, "THA7WindowAtlasDE", uv_rect=THA7_UV["win_2pane"])
    # granite entrance step (projecting to fence side)
    ob(t_p0 + 0.30, t_p1 - 0.30, n_pf, n_pf + 0.55, YB - 0.30, YB + 0.05, "granite_de", 2.0)
    # segmental arched trim across the porch opening at n=n_pf (4 segment strips, white)
    n_arc = 4
    r_arch = (t_p1 - t_p0 - 0.84) * 0.5
    t_arch_c = 0.5 * (t_p0 + t_p1)
    for k in range(n_arc):
        a0 = 0.14 + (math.pi - 0.28) * k / n_arc
        a1 = 0.14 + (math.pi - 0.28) * (k + 1) / n_arc
        ia = (t_arch_c + math.cos(a0) * r_arch, YB + 2.24 + math.sin(a0) * 0.46)
        ib = (t_arch_c + math.cos(a1) * r_arch, YB + 2.24 + math.sin(a1) * 0.46)
        oa = (t_arch_c + math.cos(a0) * (r_arch + 0.02), YB + 2.24 + math.sin(a0) * 0.62 + 0.04)
        obb = (t_arch_c + math.cos(a1) * (r_arch + 0.02), YB + 2.24 + math.sin(a1) * 0.62 + 0.04)
        _quad(scene, P3(ia[0], n_pf + 0.03, ia[1]), P3(ib[0], n_pf + 0.03, ib[1]),
              P3(obb[0], n_pf + 0.03, obb[1]), P3(oa[0], n_pf + 0.03, oa[1]),
              WHITE, uv_scale=2.0, expected_n=(GDW_N[0], 0.0, GDW_N[1]))
    # white plaster spandrels filling the porch opening corners beside the segmental arch
    for k_sgn in (-1.0, 1.0):
        t_edge = t_arch_c + k_sgn * r_arch
        t_out = (t_p0 + 0.40) if k_sgn < 0 else (t_p1 - 0.40)
        _quad(scene, P3(t_edge, n_pf + 0.015, YB + 2.24), P3(t_out, n_pf + 0.015, YB + 2.24),
              P3(t_out, n_pf + 0.015, YB + 2.66), P3(t_edge, n_pf + 0.015, YB + 2.66),
              WHITE, uv_scale=2.2, expected_n=(GDW_N[0], 0.0, GDW_N[1]))
    # thin dark shadow reveal line under the arch
    for k in range(n_arc):
        a0 = 0.14 + (math.pi - 0.28) * k / n_arc
        a1 = 0.14 + (math.pi - 0.28) * (k + 1) / n_arc
        ia0 = (t_arch_c + math.cos(a0) * r_arch, YB + 2.24 + math.sin(a0) * 0.46)
        ia1 = (t_arch_c + math.cos(a1) * r_arch, YB + 2.24 + math.sin(a1) * 0.46)
        ib0 = (t_arch_c + math.cos(a0) * (r_arch - 0.03), YB + 2.24 + math.sin(a0) * 0.46)
        ib1 = (t_arch_c + math.cos(a1) * (r_arch - 0.03), YB + 2.24 + math.sin(a1) * 0.46)
        _quad(scene, P3(ia0[0], n_pf + 0.02, ia0[1]), P3(ia1[0], n_pf + 0.02, ia1[1]),
              P3(ib1[0], n_pf + 0.02, ib1[1]), P3(ib0[0], n_pf + 0.02, ib0[1]),
              "DezPortalDarkDE", uv_scale=2.0, expected_n=(GDW_N[0], 0.0, GDW_N[1]))

    # ---- projecting first-floor Erker bay above the porch (t 4.52..7.28, n 0..0.62, h 3.42..5.82) ----
    e_t0, e_t1, e_n = 4.52, 7.28, 0.62
    e_y0, e_y1 = YB + 3.42, YB + 5.82
    # white base slab + top slab
    ob(e_t0 - 0.06, e_t1 + 0.06, 0.0, e_n + 0.06, e_y0, e_y0 + 0.20, WHITE, 2.4)
    ob(e_t0 - 0.06, e_t1 + 0.06, 0.0, e_n + 0.06, e_y1 - 0.10, e_y1 + 0.06, WHITE, 2.4)
    # dark anthracite corner posts + frame
    ob(e_t0, e_t0 + 0.14, e_n - 0.14, e_n + 0.02, e_y0 + 0.18, e_y1 - 0.08, "DezDarkMetalDE", 2.0)
    ob(e_t1 - 0.14, e_t1, e_n - 0.14, e_n + 0.02, e_y0 + 0.18, e_y1 - 0.08, "DezDarkMetalDE", 2.0)
    ob(e_t0, e_t1, e_n - 0.14, e_n + 0.02, e_y1 - 0.34, e_y1 - 0.08, "DezDarkMetalDE", 2.0)
    ob(e_t0, e_t1, e_n - 0.14, e_n + 0.02, e_y0 + 0.18, e_y0 + 0.40, "DezDarkMetalDE", 2.0)
    # glazed Erker front (3 panes) + side cheek
    fr_erk = make_fr(Pw(e_t0, e_n - 0.10), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1])
    span_e = (e_t1 - e_t0) - 0.30
    for k, cell in enumerate(("win_3pane_mirror", "win_2pane_warm", "win_3pane_mirror")):
        ua = 0.15 + span_e * k / 3.0 + 0.05
        ub = 0.15 + span_e * (k + 1) / 3.0 - 0.05
        fquad(fr_erk, ua, ub, e_y0 + 0.44, e_y1 - 0.38, 0.0, "THA7WindowAtlasDE", uv_rect=THA7_UV[cell])
    # post between Erker and the real wall at t=e_t0 side (window dressing above porch)
    fquad(fr_front, e_t0 + 0.14, e_t1 - 0.14, e_y0 + 0.42, e_y1 - 0.12, 0.02, "DezDarkMetalDE", uv_scale=2.0)
    fr_erk_wall = make_fr(Pw(e_t0, 0.0), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1])
    for k, cell in enumerate(("win_3pane_mirror", "win_2pane_warm", "win_3pane_mirror")):
        ua = 0.30 + span_e * k / 3.0 + 0.07
        ub = 0.30 + span_e * (k + 1) / 3.0 - 0.07
        fquad(fr_erk_wall, ua, ub, e_y0 + 0.46, e_y1 - 0.16, 0.045, "THA7WindowAtlasDE", uv_rect=THA7_UV[cell])
    # Erker side return (facing the gable / left side) and roof cap
    _quad(scene, P3(e_t0, 0.0, e_y0 + 0.20), P3(e_t0, e_n - 0.12, e_y0 + 0.20), P3(e_t0, e_n - 0.12, e_y1 - 0.08), P3(e_t0, 0.0, e_y1 - 0.08),
          "DezDarkMetalDE", uv_scale=2.0, expected_n=(-GDW_T[0], 0.0, -GDW_T[1]))
    ob(e_t0 - 0.10, e_t1 + 0.10, 0.0, e_n + 0.12, e_y1 + 0.06, e_y1 + 0.14, "plinth_dark_de", 2.0)
    # curved timber brackets under the Erker at both ends + two centre corbels
    for tb in (e_t0 + 0.22, e_t1 - 0.22, 0.5 * (e_t0 + e_t1) - 0.6, 0.5 * (e_t0 + e_t1) + 0.6):
        pa = P3(tb, 0.02, e_y0 - 1.12)
        pb = P3(tb, e_n - 0.14, e_y0 - 0.04)
        add_beam = _beam_quad_ks037(scene, pa, pb, 0.075, "GdwTimberCladDE")
        # carved curved knee: short second brace for visual curve
        pm = P3(tb, e_n - 0.30, e_y0 - 0.58)
        _beam_quad_ks037(scene, P3(tb, 0.02, e_y0 - 0.62), pm, 0.055, "GdwTimberCladDE")
        _beam_quad_ks037(scene, pm, P3(tb, e_n - 0.08, e_y0 - 0.06), 0.055, "GdwTimberCladDE")

    # ---- gable end CD (visible left side): windows, balcony with railing, attic window ----
    fwin(fr_gable, 7.15, 0.55, 2.38, 1.12, "win_2pane")
    fwin(fr_gable, 4.10, 0.42, 2.30, 1.10, "win_3pane")
    fwin(fr_gable, 0.68, 0.45, 2.45, 0.82, "win_2pane")
    # gable balcony: floor slab + glass/steel railing over the gable face, protruding 1.10 m
    bal_n0, bal_n1 = 2.30, 7.05
    bal_y = YB + 5.72
    ob(-1.12, 0.02, bal_n0, bal_n1, bal_y, bal_y + 0.20, WHITE, 2.4)
    ob(-1.14, 0.02, bal_n0 - 0.04, bal_n1 + 0.04, bal_y - 0.14, bal_y, "plinth_dark_de", 2.2)
    # balcony upper windows (behind railing)
    fwin(fr_gable, 6.15, 3.55, 5.55, 1.15, "win_2pane_warm")
    fwin(fr_gable, 3.60, 3.55, 5.55, 1.15, "win_3pane_mirror")
    # railing on the 3 open sides: slim grey steel top/bottom rails + vertical balusters
    bal_top = bal_y + 1.10
    ob(-1.13, -1.08, bal_n0 - 0.03, bal_n1 + 0.03, bal_top, bal_top + 0.055, "GdwBalconyRailDE", 2.0)
    ob(-1.13, -1.08, bal_n0 - 0.03, bal_n1 + 0.03, bal_y + 0.21, bal_y + 0.26, "GdwBalconyRailDE", 2.0)
    ob(-0.03, 0.02, bal_n0, bal_n1, bal_top, bal_top + 0.055, "GdwBalconyRailDE", 2.0)
    ob(-0.03, 0.02, bal_n0, bal_n1, bal_y + 0.21, bal_y + 0.26, "GdwBalconyRailDE", 2.0)
    ob(-1.10, -0.01, bal_n0 - 0.03, bal_n0 + 0.025, bal_top, bal_top + 0.055, "GdwBalconyRailDE", 2.0)
    ob(-1.10, -0.01, bal_n0 - 0.03, bal_n0 + 0.025, bal_y + 0.21, bal_y + 0.26, "GdwBalconyRailDE", 2.0)
    ob(-1.10, -0.01, bal_n1 - 0.025, bal_n1 + 0.03, bal_top, bal_top + 0.055, "GdwBalconyRailDE", 2.0)
    ob(-1.10, -0.01, bal_n1 - 0.025, bal_n1 + 0.03, bal_y + 0.21, bal_y + 0.26, "GdwBalconyRailDE", 2.0)
    n_bal = 22
    for k_b in range(n_bal + 1):
        nb_ = bal_n0 + (bal_n1 - bal_n0) * k_b / n_bal
        q_w = Pw(-1.105, nb_)
        _cyl(scene, q_w[0], q_w[1], bal_y + 0.22, bal_top + 0.02, 0.016, "GdwBalconyRailDE", segs=4, cap_top=False)
    for nb_ in (bal_n0 + 0.02, 0.5 * (bal_n0 + bal_n1), bal_n1 - 0.02):
        q_w = Pw(-1.105, nb_)
        _cyl(scene, q_w[0], q_w[1], bal_y + 0.18, bal_top + 0.04, 0.032, "GdwBalconyRailDE", segs=6, cap_top=True)
    for nb_ in (0.5 * (bal_n0 + bal_n1) - 0.9, 0.5 * (bal_n0 + bal_n1) + 0.9):
        pa = P3(-0.04, nb_, bal_y - 0.58)
        pb = P3(-1.02, nb_, bal_y - 0.02)
        _beam_quad_ks037(scene, pa, pb, 0.055, "GdwBalconyRailDE")
    # attic gable window
    fwin(fr_gable, half_w + 0.15, 7.30, 8.25, 0.90, "win_bath", sill=True)
    # right gable end & rear windows (for completeness from other angles)
    fwin(fr_right, 2.0, 3.60, 5.30, 1.10, "win_2pane")
    fwin(fr_right, 5.2, 3.60, 5.30, 1.10, "win_3pane")
    fwin(fr_right, 8.4, 3.60, 5.30, 1.10, "win_2pane_blinds")
    fwin(fr_right, 2.2, 0.70, 2.50, 1.15, "win_2pane")
    fwin(fr_right, 5.3, 0.70, 2.50, 1.15, "win_3pane")
    fwin(fr_right, 8.4, 0.70, 2.50, 1.15, "win_2pane")
    for uc in (1.8, 4.4, 7.0, 9.6, 11.0):
        fwin(fr_back, uc, 3.65, 5.25, 1.05, "win_2pane" if uc < 5 else "win_rollladen")
    for uc in (2.0, 5.0, 8.0, 10.6):
        fwin(fr_back, uc, 0.85, 2.45, 1.10, "win_3pane" if uc < 6 else "win_2pane")

    # ---- velux skylights on the front roof slope ----
    ang_s = math.atan(slope)
    for tc_v in (1.70, 3.72):
        nc_v = -1.45
        ht_v = 0.46   # half along ridge
        hs_v = 0.44   # half along slope (in metres)
        dn_v = hs_v * math.cos(ang_s)
        dh_v = hs_v * math.sin(ang_s)
        corners = []
        for tt, nn in ((tc_v - ht_v, nc_v + dn_v), (tc_v + ht_v, nc_v + dn_v), (tc_v + ht_v, nc_v - dn_v), (tc_v - ht_v, nc_v - dn_v)):
            corners.append((tt, nn, roof_y(nn) + 0.035))
        _quad(scene, P3(*corners[0]), P3(*corners[1]), P3(*corners[2]), P3(*corners[3]),
              "DezDarkMetalDE", uv_scale=2.0, expected_n=front_nrm)
        inst = 0.085
        c_in = []
        for tt, nn in ((tc_v - ht_v + inst, nc_v + dn_v - inst), (tc_v + ht_v - inst, nc_v + dn_v - inst),
                       (tc_v + ht_v - inst, nc_v - dn_v + inst), (tc_v - ht_v + inst, nc_v - dn_v + inst)):
            c_in.append((tt, nn, roof_y(nn) + 0.085))
        _quad(scene, P3(*c_in[0]), P3(*c_in[1]), P3(*c_in[2]), P3(*c_in[3]),
              "DezGlassSkyDE", uv_scale=1.8, expected_n=front_nrm)

    # ---- central arched dormer on the front roof slope ----
    dm_tc, dm_hw = 5.85, 1.02
    dm_n = -1.22
    dm_base = roof_y(dm_n) - 0.06
    dm_top = YB + 8.62
    # dormer front wall (white) + cheeks + arched head
    fr_dm = make_fr(Pw(dm_tc - dm_hw, dm_n), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1])
    fquad(fr_dm, 0.0, 2.0 * dm_hw, dm_base, dm_top, 0.0, WHITE, uv_scale=2.4)
    # dark glazing panel on dormer front
    fquad(fr_dm, 0.16, 2.0 * dm_hw - 0.16, dm_base + 0.14, dm_top - 0.10, 0.030, "DezDarkMetalDE", uv_scale=2.0)
    fquad(fr_dm, 0.24, 2.0 * dm_hw - 0.24, dm_base + 0.22, dm_top - 0.18, 0.046, "THA7WindowAtlasDE", uv_rect=THA7_UV["win_3pane_mirror"])
    # arched pediment over the dormer: semicircular white band + glass fan
    arch_r = dm_hw
    arch_cy = dm_top - 0.05
    nseg_a = 6
    for k in range(nseg_a):
        a0 = math.pi * k / nseg_a
        a1 = math.pi * (k + 1) / nseg_a
        i0 = (dm_tc + math.cos(a0) * (arch_r - 0.18), arch_cy + math.sin(a0) * (arch_r - 0.18))
        i1 = (dm_tc + math.cos(a1) * (arch_r - 0.18), arch_cy + math.sin(a1) * (arch_r - 0.18))
        o0 = (dm_tc + math.cos(a0) * arch_r, arch_cy + math.sin(a0) * arch_r)
        o1 = (dm_tc + math.cos(a1) * arch_r, arch_cy + math.sin(a1) * arch_r)
        _quad(scene, P3(i0[0], dm_n + 0.03, i0[1]), P3(i1[0], dm_n + 0.03, i1[1]), P3(o1[0], dm_n + 0.03, o1[1]), P3(o0[0], dm_n + 0.03, o0[1]),
              WHITE, uv_scale=2.0, expected_n=(GDW_N[0], 0.0, GDW_N[1]))
        c_pt = P3(dm_tc, dm_n + 0.018, arch_cy)
        tri(c_pt, P3(i0[0], dm_n + 0.018, i0[1]), P3(i1[0], dm_n + 0.018, i1[1]), "DezGlassSkyDE", (GDW_N[0], 0.0, GDW_N[1]), 2.0)
    # Cycle 6 fix: compact dormer cheeks + roof cap meeting the main roof where the cap plane
    # intersects the roof slope (previously stretched as a twisted white wedge to the ridge).
    dm_arch_top = arch_cy + arch_r + 0.02
    dm_cap_slope = 0.50
    # dormer roof slopes DOWN from the arch crown to meet the rising main roof:
    # y_cap(n_back) = dm_arch_top - dm_cap_slope * (dm_n - n_back); roof_y rises at `slope`.
    _dl = (dm_arch_top - roof_y(dm_n)) / max(0.05, slope + dm_cap_slope)
    _dl = max(0.80, min(2.40, _dl))
    dm_n_back = dm_n - _dl
    dm_y_back = min(roof_y(dm_n_back) + 0.05, dm_arch_top - dm_cap_slope * _dl)
    for sgn_t, tt in ((-1.0, dm_tc - dm_hw), (1.0, dm_tc + dm_hw)):
        _quad(scene, P3(tt, dm_n, dm_base), P3(tt, dm_n_back, roof_y(dm_n_back) - 0.04),
              P3(tt, dm_n_back, dm_y_back), P3(tt, dm_n, dm_arch_top),
              WHITE, uv_scale=2.2, expected_n=(sgn_t * GDW_T[0], 0.0, sgn_t * GDW_T[1]))
    # dormer roof (arch crown sloping back to the roof intersection)
    _quad(scene, P3(dm_tc - dm_hw - 0.08, dm_n + 0.05, dm_arch_top), P3(dm_tc + dm_hw + 0.08, dm_n + 0.05, dm_arch_top),
          P3(dm_tc + dm_hw + 0.08, dm_n_back, dm_y_back + 0.03), P3(dm_tc - dm_hw - 0.08, dm_n_back, dm_y_back + 0.03),
          "roof_clay_de", uv_scale=2.0, expected_n=front_nrm)

    # ---- ridge brick chimney + gutter downpipes ----
    ch_t = 9.65
    ob(ch_t - 0.38, ch_t + 0.38, -half_w - 0.36, -half_w + 0.36, ridge_y - 1.4, ridge_y + 1.15, "brick_red_de", 2.0)
    ob(ch_t - 0.46, ch_t + 0.46, -half_w - 0.44, -half_w + 0.44, ridge_y + 1.15, ridge_y + 1.27, "ConcreteLightDE", 2.0)
    for t_dp in (0.28, 7.52, GDW_L - 0.28):
        q_dp = Pw(t_dp, 0.13)
        _cyl(scene, q_dp[0], q_dp[1], YB + 0.05, eave_y - 0.05, 0.042, "GalvSteelDE", segs=6, cap_top=False)

    # ---- collision box for the villa ----
    cx_v = 0.5 * (corner_xz[0][0] + corner_xz[2][0])
    cz_v = 0.5 * (corner_xz[0][1] + corner_xz[2][1])
    yaw_deg_t = math.degrees(math.atan2(GDW_T[1], GDW_T[0]))
    scene.register_collision_box("gdw_villa_227b", "building", cx_v, cz_v, GDW_L, GDW_W, yaw_deg_t,
                                 float(min(gvals)), float(ridge_y - min(gvals)))
    occ.append((min(p[0] for p in corner_xz) - 0.2, max(p[0] for p in corner_xz) + 0.2,
                min(p[1] for p in corner_xz) - 0.2, max(p[1] for p in corner_xz) + 0.2))

    # ================= horizontal timber-clad low side annex =================
    an_t0, an_t1, an_n0, an_n1, an_h = -15.0, -0.45, -20.5, -11.0, 5.38
    an_corners = [Pw(an_t0, an_n1), Pw(an_t1, an_n1), Pw(an_t1, an_n0), Pw(an_t0, an_n0)]
    an_g = [float(scene.ground_y(x, z)) for x, z in an_corners]
    an_skirt = min(an_g) - 1.5
    an_yb = float(scene.ground_y(*Pw(-6.0, -11.0)))
    an_eave = an_yb + an_h
    # walls: front face n=-11 (+N), right end t=-0.45 (+T), left end t=-15 (-T), back n=-20.5 (-N)
    fr_an = make_fr(Pw(an_t0, an_n1), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1])
    fr_an_end = make_fr(Pw(an_t1, an_n1), -GDW_N[0], -GDW_N[1], GDW_T[0], GDW_T[1])
    fr_an_l = make_fr(Pw(an_t0, an_n0), GDW_N[0], GDW_N[1], -GDW_T[0], -GDW_T[1])
    fr_an_b = make_fr(Pw(an_t1, an_n0), -GDW_T[0], -GDW_T[1], -GDW_N[0], -GDW_N[1])
    an_len = an_t1 - an_t0
    an_wd = an_n1 - an_n0
    for fr, Lw in ((fr_an, an_len), (fr_an_b, an_len), (fr_an_end, an_wd), (fr_an_l, an_wd)):
        fquad(fr, 0.0, Lw, an_skirt, an_eave, 0.0, "GdwTimberCladDE", uv_scale=2.6)
    # horizontal slat groove lines + upper fascia band (pale plaster)
    for hh in (1.05, 1.95, 2.85, 3.75):
        for fr, Lw in ((fr_an, an_len), (fr_an_end, an_wd), (fr_an_l, an_wd), (fr_an_b, an_len)):
            fquad(fr, 0.0, Lw, an_yb + hh, an_yb + hh + 0.055, 0.018, "DezPanelDarkDE", uv_scale=2.0)
    for fr, Lw in ((fr_an, an_len), (fr_an_end, an_wd), (fr_an_l, an_wd), (fr_an_b, an_len)):
        fquad(fr, 0.0, Lw, an_yb + 4.86, an_eave + 0.02, 0.035, "DezPanelLightGreyDE", uv_scale=2.4)
    # clerestory ribbon glazing on the camera-facing front side (h 4.26..4.86), visible portion t -9.2..-1.0
    fquad(fr_an, an_len - 8.3, an_len - 0.55, an_yb + 4.24, an_yb + 4.86, 0.050, "DezDarkMetalDE", uv_scale=2.0)
    n_rib = 6
    rib_w = (8.3 - 0.55 - 0.40) / n_rib
    for k in range(n_rib):
        ua = an_len - 8.3 + 0.20 + k * rib_w + 0.06
        ub = ua + rib_w - 0.12
        fquad(fr_an, ua, ub, an_yb + 4.29, an_yb + 4.81, 0.062,
              "DezGlassSkyDE", uv_scale=2.0)
        fm_a = an_len - 8.3 + 0.20 + k * rib_w
        fquad(fr_an, fm_a, fm_a + 0.07, an_yb + 4.25, an_yb + 4.85, 0.070, "DezMullionAluDE", uv_scale=2.0)
    # end ribbon on the right (+T) face
    fquad(fr_an_end, 1.4, an_wd - 0.8, an_yb + 4.24, an_yb + 4.86, 0.050, "DezDarkMetalDE", uv_scale=2.0)
    fquad(fr_an_end, 1.55, an_wd - 0.95, an_yb + 4.29, an_yb + 4.81, 0.062, "DezGlassSkyDE", uv_scale=2.0)
    # flat roof slab + parapet cap + coping
    ob(an_t0 - 0.08, an_t1 + 0.08, an_n0 - 0.08, an_n1 + 0.08, an_eave, an_eave + 0.16, "plinth_dark_de", 2.0)
    ob(an_t0 - 0.12, an_t1 + 0.12, an_n0 - 0.12, an_n1 + 0.12, an_eave + 0.16, an_eave + 0.22, "ConcreteLightDE", 2.0)
    # a couple of ground-floor timber windows visible left of the villa
    fwin(fr_an, 2.2, 1.15, 2.55, 1.25, "win_2pane", sill=False)
    fwin(fr_an, 5.3, 1.15, 2.55, 1.25, "win_3pane", sill=False)
    cx_a = 0.5 * (an_corners[0][0] + an_corners[2][0])
    cz_a = 0.5 * (an_corners[0][1] + an_corners[2][1])
    scene.register_collision_box("gdw_annex_timber", "building", cx_a, cz_a, an_len, an_wd, yaw_deg_t,
                                 float(min(an_g)), float(an_eave + 0.22 - min(an_g)))
    occ.append((min(p[0] for p in an_corners) - 0.2, max(p[0] for p in an_corners) + 0.2,
                min(p[1] for p in an_corners) - 0.2, max(p[1] for p in an_corners) + 0.2))

    # ================= grey steel picket fence + gate (line n = 6.55) =================
    FENCE_N = 6.55
    fence_runs = [(-6.2, -3.95), (-2.65, 2.6), (2.6, 7.8), (7.8, 13.2), (13.2, 16.4)]
    for ri, (ft0, ft1) in enumerate(fence_runs):
        mid = Pw(0.5 * (ft0 + ft1), FENCE_N)
        gy_m = float(scene.ground_y(mid[0], mid[1]))
        # posts
        n_post = max(1, int(round((ft1 - ft0) / 2.1)))
        for k in range(n_post + 1):
            tk = ft0 + (ft1 - ft0) * k / n_post
            q_p = Pw(tk, FENCE_N)
            gyp = float(scene.ground_y(q_p[0], q_p[1]))
            _cyl(scene, q_p[0], q_p[1], gyp - 0.30, gy_m + 1.26, 0.028, "GdwFenceSteelDE", segs=6, cap_top=True)
        # rails
        ob(ft0, ft1, FENCE_N - 0.022, FENCE_N + 0.022, gy_m + 1.12, gy_m + 1.17, "GdwFenceSteelDE", 2.0)
        ob(ft0, ft1, FENCE_N - 0.022, FENCE_N + 0.022, gy_m + 0.17, gy_m + 0.21, "GdwFenceSteelDE", 2.0)
        # vertical pickets every ~0.20 m
        n_pick = max(1, int((ft1 - ft0) / 0.20))
        for k in range(1, n_pick):
            tk = ft0 + (ft1 - ft0) * k / n_pick
            q_k = Pw(tk, FENCE_N)
            _cyl(scene, q_k[0], q_k[1], gy_m + 0.20, gy_m + 1.12, 0.010, "GdwFenceSteelDE", segs=4, cap_top=False)
    # pedestrian gate leaf between t=-3.95 and t=-2.65 (slightly taller posts + closed barred gate)
    for tg in (-3.95, -2.65):
        q_g = Pw(tg, FENCE_N)
        gyg = float(scene.ground_y(q_g[0], q_g[1]))
        ob(tg - 0.055, tg + 0.055, FENCE_N - 0.055, FENCE_N + 0.055, gyg - 0.30, gyg + 1.42, "GdwFenceSteelDE", 2.0)
    q_gm = Pw(-3.3, FENCE_N)
    gy_gm = float(scene.ground_y(q_gm[0], q_gm[1]))
    ob(-3.90, -2.70, FENCE_N - 0.020, FENCE_N + 0.020, gy_gm + 1.06, gy_gm + 1.11, "GdwFenceSteelDE", 2.0)
    ob(-3.90, -2.70, FENCE_N - 0.020, FENCE_N + 0.020, gy_gm + 0.20, gy_gm + 0.25, "GdwFenceSteelDE", 2.0)
    for k in range(1, 7):
        tk = -3.90 + 1.20 * k / 7.0
        q_k = Pw(tk, FENCE_N)
        _cyl(scene, q_k[0], q_k[1], gy_gm + 0.24, gy_gm + 1.08, 0.012, "GdwFenceSteelDE", segs=4, cap_top=False)
    # gate lock box on right post
    q_lk = Pw(-2.65, FENCE_N + 0.06)
    _box(scene, q_lk[0] - 0.06, q_lk[0] + 0.06, gy_gm + 1.10, gy_gm + 1.28, q_lk[1] - 0.06, q_lk[1] + 0.06, "DezPortalDarkDE", 2.0)

    # ---- utility boxes + bin near fence (inside the yard, off-asphalt) ----
    q_ub1 = Pw(8.35, 5.82)
    gy_u1 = float(scene.ground_y(q_ub1[0], q_ub1[1]))
    ob(8.35 - 0.45, 8.35 + 0.45, 5.82 - 0.19, 5.82 + 0.19, gy_u1 - 0.25, gy_u1 + 1.18, "DezPanelLightGreyDE", 2.0)
    ob(8.35 - 0.47, 8.35 + 0.47, 5.82 - 0.21, 5.82 + 0.21, gy_u1 + 1.14, gy_u1 + 1.22, "DezDarkMetalDE", 2.0)
    ob(8.35 - 0.36, 8.35 - 0.02, 5.82 + 0.195, 5.82 + 0.215, gy_u1 + 0.35, gy_u1 + 1.05, "DezDarkMetalDE", 2.0)
    q_ub2 = Pw(9.65, 5.78)
    gy_u2 = float(scene.ground_y(q_ub2[0], q_ub2[1]))
    ob(9.65 - 0.32, 9.65 + 0.32, 5.78 - 0.17, 5.78 + 0.17, gy_u2 - 0.25, gy_u2 + 1.28, "PlasterSageDE", 2.0)
    ob(9.65 - 0.34, 9.65 + 0.34, 5.78 - 0.19, 5.78 + 0.19, gy_u2 + 1.24, gy_u2 + 1.32, "DezDarkMetalDE", 2.0)
    q_bin = Pw(3.95, 5.20)
    gy_b = float(scene.ground_y(q_bin[0], q_bin[1]))
    _cyl(scene, q_bin[0], q_bin[1], gy_b - 0.25, gy_b + 0.86, 0.24, "GalvSteelDE", segs=10, cap_top=True)
    _cyl(scene, q_bin[0], q_bin[1], gy_b + 0.72, gy_b + 0.96, 0.27, "DezDarkMetalDE", segs=10, cap_top=True)

    # ---- white GDW cube sign on post (t 7.05, n 5.55) ----
    CT_T, CT_N = 7.05, 5.55
    q_cs = Pw(CT_T, CT_N)
    gy_cs = float(scene.ground_y(q_cs[0], q_cs[1]))
    _cyl(scene, q_cs[0], q_cs[1], gy_cs - 0.40, gy_cs + 3.16, 0.048, "GalvSteelDE", segs=8, cap_top=True)
    _cyl(scene, q_cs[0], q_cs[1], gy_cs - 0.30, gy_cs + 0.16, 0.15, "concrete_conc", segs=8, cap_top=True)
    cub_hw = 0.48
    ob(CT_T - cub_hw, CT_T + cub_hw, CT_N - cub_hw, CT_N + cub_hw, gy_cs + 3.14, gy_cs + 4.20, "GdwPlasterWhiteDE", 2.4)
    # sign faces on all 4 sides (proud 0.012)
    for (fr_c, cc) in (
        (make_fr(Pw(CT_T - cub_hw, CT_N + cub_hw), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1]), 2.0 * cub_hw),
        (make_fr(Pw(CT_T + cub_hw, CT_N - cub_hw), -GDW_T[0], -GDW_T[1], -GDW_N[0], -GDW_N[1]), 2.0 * cub_hw),
        (make_fr(Pw(CT_T + cub_hw, CT_N + cub_hw), -GDW_N[0], -GDW_N[1], GDW_T[0], GDW_T[1]), 2.0 * cub_hw),
        (make_fr(Pw(CT_T - cub_hw, CT_N - cub_hw), GDW_N[0], GDW_N[1], -GDW_T[0], -GDW_T[1]), 2.0 * cub_hw),
    ):
        fquad(fr_c, 0.05, cc - 0.05, gy_cs + 3.19, gy_cs + 4.15, 0.014, "SignGdwCubeDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
    ob(CT_T - cub_hw - 0.03, CT_T + cub_hw + 0.03, CT_N - cub_hw - 0.03, CT_N + cub_hw + 0.03, gy_cs + 4.20, gy_cs + 4.27, "DezDarkMetalDE", 2.0)

    # ---- Cycle 8 kerbside details (right frame edge, t 12.5..16.2 on the sidewalk n=7.6..8.2) ----
    # gdw_kerb_details: two galvanised drop bollards, a slim kerb lamp post and a waste bin.
    for (kt_t, kt_n) in ((13.75, 7.55), (16.05, 7.55)):
        q_b = Pw(kt_t, kt_n)
        if scene.fsb.has_asphalt_pad(q_b[0], q_b[1], pad=0.30):
            continue
        gy_b2 = float(scene.ground_y(q_b[0], q_b[1]))
        _cyl(scene, q_b[0], q_b[1], gy_b2 - 0.25, gy_b2 + 0.055, 0.13, "concrete_conc", segs=6, cap_top=True)
        _cyl(scene, q_b[0], q_b[1], gy_b2 + 0.05, gy_b2 + 0.92, 0.046, "GalvSteelDE", segs=6, cap_top=True)
        _cyl(scene, q_b[0], q_b[1], gy_b2 + 0.80, gy_b2 + 0.90, 0.052, "DezDarkMetalDE", segs=6, cap_top=True)
    q_lp = Pw(15.05, 8.15)
    if not scene.fsb.has_asphalt_pad(q_lp[0], q_lp[1], pad=0.35):
        gy_lp = float(scene.ground_y(q_lp[0], q_lp[1]))
        _cyl(scene, q_lp[0], q_lp[1], gy_lp - 0.30, gy_lp + 0.30, 0.15, "concrete_conc", segs=8, cap_top=True)
        _cyl(scene, q_lp[0], q_lp[1], gy_lp + 0.26, gy_lp + 4.45, 0.058, "GalvSteelDE", segs=8, cap_top=True)
        ob(15.05 - 0.05, 15.05 + 0.05, 8.15 - 0.05, 8.15 + 0.05, gy_lp + 4.42, gy_lp + 4.56, "DezDarkMetalDE", 2.0)
        ob(14.55, 15.05, 8.06, 8.24, gy_lp + 4.32, gy_lp + 4.46, "GalvSteelDE", 2.0)
        ob(14.62, 14.96, 8.08, 8.22, gy_lp + 4.28, gy_lp + 4.33, "LampStripWarmDE", 2.0)
    q_kb = Pw(13.05, 7.95)
    if not scene.fsb.has_asphalt_pad(q_kb[0], q_kb[1], pad=0.30):
        gy_kb = float(scene.ground_y(q_kb[0], q_kb[1]))
        _cyl(scene, q_kb[0], q_kb[1], gy_kb - 0.25, gy_kb + 0.88, 0.22, "GalvSteelDE", segs=8, cap_top=True)
        _cyl(scene, q_kb[0], q_kb[1], gy_kb + 0.74, gy_kb + 0.98, 0.25, "DezDarkMetalDE", segs=8, cap_top=True)
    # tall sign pole at the far right edge (bare galvanised post with small GDW street blade)
    q_sp = Pw(16.80, 7.75)
    if not scene.fsb.has_asphalt_pad(q_sp[0], q_sp[1], pad=0.30):
        gy_sp = float(scene.ground_y(q_sp[0], q_sp[1]))
        _cyl(scene, q_sp[0], q_sp[1], gy_sp - 0.30, gy_sp + 2.75, 0.040, "GalvSteelDE", segs=6, cap_top=True)
        ob(16.42, 17.18, 7.73, 7.77, gy_sp + 2.30, gy_sp + 2.72, "GdwPlasterWhiteDE", 2.0)
        fquad(make_fr(Pw(16.42, 7.77), GDW_T[0], GDW_T[1], GDW_N[0], GDW_N[1]), 0.02, 0.74, gy_sp + 2.33, gy_sp + 2.69, 0.012, "SignGdwCubeDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
        fquad(make_fr(Pw(17.18, 7.73), -GDW_T[0], -GDW_T[1], -GDW_N[0], -GDW_N[1]), 0.02, 0.74, gy_sp + 2.33, gy_sp + 2.69, 0.012, "SignGdwCubeDE", uv_rect=(0.0, 0.0, 1.0, 1.0))

    # ---- low hedges inside fence ----
    try:
        hpts = [Pw(t_h, 5.92) for t_h in (7.55, 8.4, 9.3, 10.2, 11.1, 12.0, 12.7)]
        scene.add_hedge([(round(a, 2), round(b, 2)) for a, b in hpts], height=0.95, width=0.64, style="privet_trimmed", seed=6161)
        hpts2 = [Pw(t_h, 5.86) for t_h in (-2.35, -1.6, -0.8, -0.1)]
        scene.add_hedge([(round(a, 2), round(b, 2)) for a, b in hpts2], height=0.80, width=0.62, style="privet_trimmed", seed=6162)
    except Exception as exc:
        print(f"  [WARN] GDW hedge: {exc}", flush=True)

    # ---- occ keep-outs: front yard + sightline corridor (prevents stray trees blocking the villa) ----
    occ.append((4982.0, 5024.0, -4249.0, -4207.5))
    occ.append((4996.0, 5012.0, -4225.0, -4218.0))

    # ---- dense green native tree backdrop behind/around the villa ----
    backdrop = [
        ((5028.5, -4201.5), "oak", 1.36),
        ((5035.0, -4196.0), "linden", 1.42),
        ((5039.5, -4190.5), "oak", 1.30),
        ((5042.5, -4199.8), "linden", 1.38),
        ((5030.0, -4184.5), "oak", 1.28),
        ((5014.0, -4185.5), "linden", 1.36),
        ((5006.8, -4182.8), "oak", 1.40),
        ((5002.8, -4176.8), "linden", 1.34),
        ((5019.5, -4177.8), "linden", 1.30),
        ((5011.0, -4175.5), "oak", 1.28),
        ((5031.8, -4221.5), "linden", 1.42),
        ((5037.4, -4222.7), "oak", 1.44),
        ((5043.5, -4221.2), "linden", 1.40),
    ]
    for (tx, tz), sp, sc_ in backdrop:
        if scene.fsb.has_asphalt_pad(tx, tz, pad=1.5):
            continue
        if any(math.hypot(tx - ox, tz - oz) < 6.9 for ox, oz in ALL_TREES):
            continue
        try:
            scene.add_tree((tx, tz), species=sp, scale=sc_, yaw_deg=round((tx * 29.0 + tz * 17.0) % 360.0, 1))
            ALL_TREES.append((tx, tz))
        except Exception as exc:
            print(f"  [WARN] GDW tree ({tx},{tz}): {exc}", flush=True)
    print(f"  [GDW 227b] hero villa + timber annex + fence + cube sign + {len(backdrop)} backdrop trees built", flush=True)


def _beam_quad_ks037(scene, p0, p1, r, mat):
    """Lightweight 4-sided beam (two crossed quads) between two world points."""
    d = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    if L < 1e-4:
        return
    ux, uy, uz = d[0] / L, d[1] / L, d[2] / L
    # pick a perpendicular
    if abs(uy) < 0.9:
        ax, ay, az = 0.0, 1.0, 0.0
    else:
        ax, ay, az = 1.0, 0.0, 0.0
    px = uy * az - uz * ay
    py = uz * ax - ux * az
    pz = ux * ay - uy * ax
    pl = math.sqrt(px * px + py * py + pz * pz) or 1.0
    px, py, pz = px / pl * r, py / pl * r, pz / pl * r
    qx = uy * pz - uz * py
    qy = uz * px - ux * pz
    qz = ux * py - uy * px
    ql = math.sqrt(qx * qx + qy * qy + qz * qz) or 1.0
    qx, qy, qz = qx / ql * r, qy / ql * r, qz / ql * r
    for (vx, vy, vz) in ((px, py, pz), (qx, qy, qz)):
        a = (p0[0] - vx, p0[1] - vy, p0[2] - vz)
        b = (p0[0] + vx, p0[1] + vy, p0[2] + vz)
        c = (p1[0] + vx, p1[1] + vy, p1[2] + vz)
        e = (p1[0] - vx, p1[1] - vy, p1[2] - vz)
        _quad(scene, a, b, c, e, mat, uv_scale=1.8)


def build_block_2(gt, assigned):
    key = "ks037_se_commercial"
    cfg = BLOCKS[key]
    scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
    register_custom_materials(scene)
    domain = cfg["domain"]
    in_dom, occ_hit, clear_spot, place_prop = make_guard(scene, domain)
    fsb = scene.fsb
    # Seed occ with DEZ mall footprints + hero bays so NE trees/curbs/parking never intrude into DEZ
    occ = [
        (5016.0, 5064.0, -4052.0, -3898.0),
        (5016.0, 5208.0, -3898.0, -3794.0),
        (5152.0, 5212.0, -4004.0, -3898.0),
        (5070.0, 5126.0, -3796.5, -3783.0),
        (5042.0, 5054.0, -3796.0, -3788.0),
        (5166.0, 5178.0, -3796.0, -3788.0),
        (5008.0, 5020.0, -4052.0, -3898.0),
        (5016.0, 5220.0, -3768.0, -3714.0),
        (5222.0, 5244.0, -4010.0, -3840.0),
    ]
    # Reserve hero parking bays / forecourt strips so NE props don't collide
    occ.extend([
        (4990.0, 5235.0, -4065.0, -3768.0),
    ])

    # Explicit hero specs keyed by building id
    hero_cfg = {
        "Building_DEHE06180000K5Ov": {"wall": "plaster_cream_de", "roof_mat": "roof_metal_de", "poly": True,
                                      "shop": {"sign_mat": "SignEkom21DE", "awning_mat": "AwningBlueDE"}, "hero": True},
        "Building_DEHE06180000K5Ox": {"wall": "plaster_grey_de", "roof_mat": "roof_metal_de", "poly": True, "hero": True},
        "Building_DEHE06180000K5Op": {"wall": "plaster_cream_de", "roof_mat": "roof_metal_de", "poly": True, "hero": False},
        "Building_DEHE06180000K5qr": {"wall": "plaster_warm_de", "roof_mat": "roof_slate_de", "poly": True,
                                      "shop": {"sign_mat": "SignGdwDE", "awning_mat": "AwningBlueDE"}, "hero": True},
        "way/229226908": {"wall": "brick_sand_de", "roof_mat": "roof_slate_de", "poly": True,
                          "shop": {"sign_mat": "SignBurgerKingDE", "awning_mat": "AwningRedDE"}, "hero": True},
        "way/229225672": {"wall": "plaster_cream_de", "roof_mat": "roof_metal_de", "poly": True,
                          "shop": {"sign_mat": "SignSchaumannDE", "awning_mat": None}, "hero": True},
        "way/229225680": {"wall": "plaster_grey_de", "roof_mat": "roof_metal_de", "poly": True, "hero": False},
        "way/229225681": {"wall": "plaster_warm_de", "roof_mat": "roof_metal_de", "poly": True,
                          "shop": {"sign_mat": "SignKikDE", "awning_mat": "AwningRedDE"}, "hero": True},
        "way/229226272": {"wall": "plaster_grey_de", "roof_mat": "roof_metal_de", "poly": True, "hero": True},
        "way/308559335": {"wall": "PlasterOchreDE", "roof_mat": "roof_metal_de", "poly": True, "hero": False},
    }
    poly_always = {"Building_DEHE06180000K5Ov", "Building_DEHE06180000K5Ox", "Building_DEHE06180000K5Op",
                   "Building_DEHE06180000K5qr", "way/229226908", "way/229225672", "way/229225680",
                   "way/229225681", "way/229226272", "way/308559335", "way/308559345", "way/128133351", "way/366709907"}

    for idx, b in enumerate(assigned[key]):
        bid = b["id"]
        if bid in GDW_SKIP_IDS:
            continue
        hc = hero_cfg.get(bid)
        poly = clean_poly(b.get("polygon_world") or b.get("hull_world") or [])
        if len(poly) < 3:
            continue
        use_poly = (bid in poly_always) and len(poly) > 4
        if use_poly:
            base = poly
        else:
            try:
                rect_c, met = kbk.oriented_rect_from_poly(poly)
                base = clean_poly(rect_c)
            except Exception:
                base = poly
        fp, fac = fit_footprint(scene, base, min_area=12.0, pad=0.45)
        if fp is None and use_poly:
            try:
                rect_c, met = kbk.oriented_rect_from_poly(poly)
                fp, fac = fit_footprint(scene, clean_poly(rect_c), min_area=12.0, pad=0.42)
                use_poly = False
            except Exception:
                pass
        if fp is None:
            fp, fac = fit_footprint(scene, poly, min_area=12.0, pad=0.40)
        if fp is None:
            print(f"  [skip] B2 {bid} no clear footprint", flush=True)
            continue
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        if len(fp) > 4 and bid in poly_always:
            h_tot = max(3.2, float(b.get("height_m") or 10.0))
            wall = (hc or {}).get("wall") or (pick_wall_roof(b, idx)[0])
            roof_mat = (hc or {}).get("roof_mat") or (pick_wall_roof(b, idx)[2])
            info = add_poly_building(scene, fp, h_tot, wall, roof_mat, f"{key}_b{idx:03d}", idx,
                                     shop_cfg=(hc or {}).get("shop"))
            if info is not None and info["faces"]:
                main = max(info["faces"], key=lambda f: f["L"])
                mx = main["p0"][0] + main["ux"] * main["L"] * 0.5 + main["nx"] * 0.35
                mz = main["p0"][1] + main["uz"] * main["L"] * 0.5 + main["nz"] * 0.35
                # big fascia / roof-line brand signs
                if bid == "way/229225672":
                    _fascia(scene, mx, info["y_wall"] - 1.25, mz, main["nx"], main["nz"], min(14.0, main["L"] * 0.5), 1.7,
                            "SignSchaumannDE", depth=0.28)
                    # second sign on opposite/next longest face
                    f2 = sorted(info["faces"], key=lambda f: -f["L"])[1] if len(info["faces"]) > 1 else None
                    if f2 is not None and f2["L"] > 14.0:
                        x2 = f2["p0"][0] + f2["ux"] * f2["L"] * 0.5 + f2["nx"] * 0.35
                        z2 = f2["p0"][1] + f2["uz"] * f2["L"] * 0.5 + f2["nz"] * 0.35
                        _fascia(scene, x2, info["y_wall"] - 1.25, z2, f2["nx"], f2["nz"], 8.0, 1.5, "SignBabyOneDE", depth=0.26)
                    f3 = sorted(info["faces"], key=lambda f: -f["L"])[2] if len(info["faces"]) > 2 else None
                    if f3 is not None and f3["L"] > 14.0:
                        x3 = f3["p0"][0] + f3["ux"] * f3["L"] * 0.5 + f3["nx"] * 0.35
                        z3 = f3["p0"][1] + f3["uz"] * f3["L"] * 0.5 + f3["nz"] * 0.35
                        _fascia(scene, x3, info["y_wall"] - 1.25, z3, f3["nx"], f3["nz"], 7.0, 1.4, "SignKibekDE", depth=0.26)
                elif bid == "Building_DEHE06180000K5Ov":
                    add_ekom21_curtain(scene, info)
                    add_ekom21_entrance_portico(scene, info)
                    _fascia(scene, mx, info["y_wall"] - 0.82, mz, main["nx"], main["nz"], min(13.0, main["L"] * 0.45), 1.35,
                            "SignEkom21DE", depth=0.28)
                    f2 = sorted(info["faces"], key=lambda f: -f["L"])[1] if len(info["faces"]) > 1 else None
                    if f2 is not None and f2["L"] > 12.0:
                        x2 = f2["p0"][0] + f2["ux"] * f2["L"] * 0.5 + f2["nx"] * 0.35
                        z2 = f2["p0"][1] + f2["uz"] * f2["L"] * 0.5 + f2["nz"] * 0.35
                        _fascia(scene, x2, info["y_wall"] - 0.82, z2, f2["nx"], f2["nz"], min(10.0, f2["L"] * 0.42), 1.30,
                                "SignEkom21DE", depth=0.26)
                elif bid == "Building_DEHE06180000K5qr":
                    _fascia(scene, mx, info["y_wall"] - 1.0, mz, main["nx"], main["nz"], min(8.5, main["L"] * 0.45), 1.35,
                            "SignGdwDE", depth=0.24)
                elif bid == "way/229226908":
                    _fascia(scene, mx, info["y_wall"] - 0.85, mz, main["nx"], main["nz"], min(8.5, main["L"] * 0.5), 1.3,
                            "SignBurgerKingDE", depth=0.24)
                elif bid == "way/229225681":
                    _fascia(scene, mx, info["y_wall"] - 1.05, mz, main["nx"], main["nz"], 6.5, 1.25, "SignTediDE", depth=0.24)
                elif bid == "way/229226272":
                    _fascia(scene, mx, info["y_wall"] - 1.2, mz, main["nx"], main["nz"], 8.0, 1.45, "SignRossmannDE", depth=0.26)
        else:
            shop_cfg = (hc or {}).get("shop")
            info = build_rect_building(scene, b, fp, idx, key, shop_cfg=shop_cfg, hero=bool((hc or {}).get("hero")))
            if info is not None and hc is not None and info.get("bh") is not None:
                fr = info["bh"].faces[str(info["main_edge"])]
                if not shop_cfg:
                    mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5 + fr["nx"] * 0.30
                    mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5 + fr["nz"] * 0.30
                    if bid == "Building_DEHE06180000K5Ov":
                        _fascia(scene, mx, info["y_eave"] - 1.2, mz, fr["nx"], fr["nz"], 9.0, 1.5, "SignEkom21DE", depth=0.26)
                    elif bid == "way/229226908":
                        _fascia(scene, mx, info["y_eave"] - 0.9, mz, fr["nx"], fr["nz"], 7.5, 1.25, "SignBurgerKingDE", depth=0.24)
        occ.append((min(xs), max(xs), min(zs), max(zs)))

    # Cycle 6: bespoke GDW Frankfurter Strasse 227b hero villa + timber annex + fence + sign + trees
    add_gdw_villa_227b(scene, occ)

    # NVV stops around DEZ / Leuschnerstrasse (SE part)
    # Cycle 5: platform pylons are now seated directly on the raised tram decks by
    # add_deck_tram_shelter_and_furniture() below, so only road-side apron stops remain here.
    stop_pts = [
        (5062.6, -4126.6, 0.0), (5065.9, -4132.2, 180.0),
        (5052.9, -4234.1, 0.0), (5027.9, -4234.2, 180.0),
    ]
    for (sx, sz, syaw) in stop_pts:
        place_prop(occ, sx, sz, furniture_de.add_nvv_stop_pylon, pad=1.2, occ_pad=1.0, yaw=syaw)
    # Cycle 5: dropped skewed Cycle-4 2-bay shelter at (4976.5,-4217.6); replaced by
    # ultra-narrow 1-bay tram shelters + benches + NVV H-pylons seated directly on the platforms.
    for (shx, shz, shy) in ((5068.6, -4133.4, 0.0), (5031.9, -4230.3, 0.0)):
        if shelter_spot_clear(scene, occ, shx, shz, shy):
            try:
                scene.add_bus_shelter((shx, shz), yaw=shy, bays=2, style="de_glass_dark")
                occ.append((shx - 3.2, shx + 3.2, shz - 1.4, shz + 1.4))
            except Exception as exc:
                print(f"  [WARN] shelter: {exc}", flush=True)
        else:
            print(f"  [WARN] shelter spot rejected ({shx},{shz})", flush=True)
    for (bx, bz) in ((5066.0, -4136.0), (5072.0, -4134.0), (5036.0, -4236.0), (5042.0, -4236.0), (5048.0, -4230.0)):
        place_prop(occ, bx, bz, furniture_de.add_german_park_bench, pad=1.1, occ_pad=0.8, ring=0.8, yaw=0.0, length=1.8)
    for (bx, bz) in ((5060.0, -4134.0), (5074.0, -4122.0), (5030.0, -4230.0), (5046.0, -4226.0)):
        place_prop(occ, bx, bz, furniture_de.add_stvo_bollard, pad=0.9, occ_pad=0.6, yaw=0.0, style="drop_post")
    place_prop(occ, 5064.0, -4120.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=180.0, code="Z205", height=2.2)
    place_prop(occ, 5048.0, -4232.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=90.0, code="Z205", height=2.2)
    place_prop(occ, 4990.0, -4220.0, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=135.0, code="Z274-30", height=2.2)
    place_prop(occ, 5084.0, -4138.0, furniture_de.add_hex_concrete_planter, pad=1.2, occ_pad=0.9, ring=0.8, seed=391)
    place_prop(occ, 5040.0, -4228.0, furniture_de.add_hex_concrete_planter, pad=1.2, occ_pad=0.9, ring=0.8, seed=392)
    place_prop(occ, 4984.0, -4202.0, furniture_de.add_hex_concrete_planter, pad=1.2, occ_pad=0.9, ring=0.8, seed=393)
    place_prop(occ, 5192.0, -4120.0, furniture_de.add_glass_recycling_bank, pad=1.5, occ_pad=1.2, ring=0.9, yaw=0.0)
    add_hedge_safe(scene, domain, occ, [(5068.0, -4118.0), (5090.0, -4118.0)], seed=3901)
    add_hedge_safe(scene, domain, occ, [(5000.0, -4226.0), (5018.0, -4230.0)], seed=3902)
    # Cycle 2: Tram platforms & zebra crossings across Leuschnerstrasse / Credestrasse / DEZ forecourt
    np2 = add_tram_platforms(scene, domain, occ)
    # Cycle 5: ultra-narrow 1-bay tram shelters + compact benches + slim NVV H-pylons seated on the decks
    nd2 = add_deck_tram_shelter_and_furniture(scene, domain, occ)
    print(f"  [B2 platforms] built={np2} deck_furniture={nd2}", flush=True)
    nz2 = 0
    for (zx, zz, znx, znz, zw) in (
        (5059.42, -4112.36, -0.76, 0.65, 3.4),
        (5086.78, -3991.34, -1.00, 0.00, 3.2),
        (5125.76, -3779.11, -0.30, 0.95, 3.2),
        (4980.74, -4234.49, -0.60, 0.80, 3.4),
        (4969.32, -4189.95, -0.64, 0.77, 3.4),
    ):
        if add_zebra_crossing(scene, zx, zz, znx, znz, width=zw, half_len=4.4, n_bars=5):
            nz2 += 1
    print(f"  [B2 zebras] placed={nz2}", flush=True)
    # Cycle 2: SE parking + tram rails + catenary + curbs + denser trees
    n_bays2, n_cars2 = add_parking_cars_auto(scene, domain, occ, target_cars=6, seed=9102, max_bays=3)
    nr2 = add_tram_rails(scene, domain)
    nm2 = add_catenary_masts(scene, domain, occ)
    nc_smooth2 = add_road_curbs(scene, domain, occ, max_edges=9, max_verts=2600)
    # Cycle 5/6: explicit verified-flat smooth granite curbs along Leuschnerstr. (edge 74781 service strip),
    # SE frontages, and the DEZ forecourt / Leuschnerstr. junctions (edges 69130-69134, 52451, 74785, 50118, 136)
    nc_exp2 = add_explicit_flat_curbs(scene, domain, occ,
                                      [(74781, -1.0), (91450, -1.0), (139, -1.0), (74772, 1.0),
                                       (52451, -1.0), (74785, -1.0), (50118, -1.0), (136, -1.0)],
                                      add_apron=True, max_verts=1700)
    nc_legacy2 = add_curbs(scene, domain, occ, key, max_n=3)
    print(f"  [B2 infra] bays={n_bays2} cars={n_cars2} rails={nr2} masts={nm2} smooth_curbs={nc_smooth2} explicit_curbs={nc_exp2} legacy_curbs={nc_legacy2}", flush=True)
    fill_lamps(scene, domain, occ, 12, seed=3721)
    fill_trees(scene, domain, occ, 46, seed=3722, min_sep=6.9, pad=1.5)
    # Cycle 5: native trees along outer Leuschnerstr. edges inside SE block (zero GLB vert cost)
    for (tx_, tz_) in (
        (5018.0, -4094.0), (5050.0, -4094.0), (5194.0, -4094.0), (5234.0, -4094.0), (5274.0, -4094.0), (5306.0, -4094.0),
        (5047.0, -4239.0), (5119.0, -4239.0), (5143.0, -4239.0), (5231.0, -4239.0), (5319.0, -4239.0), (5343.0, -4239.0),
    ):
        if fsb.has_asphalt_pad(tx_, tz_, pad=1.5):
            continue
        if any(math.hypot(tx_ - ox, tz_ - oz) < 6.8 for ox, oz in ALL_TREES):
            continue
        if any(bx0 - 1.5 <= tx_ <= bx1 + 1.5 and bz0 - 1.5 <= tz_ <= bz1 + 1.5 for bx0, bx1, bz0, bz1 in occ):
            continue
        try:
            scene.add_tree((tx_, tz_), species=("linden", "oak", "linden", "birch")[len(ALL_TREES) % 4],
                           scale=0.92, yaw_deg=round((tx_ * 31.0 + tz_ * 17.0) % 360.0, 1))
            ALL_TREES.append((tx_, tz_))
        except Exception as exc:
            print(f"  [WARN] B2 outer tree ({tx_},{tz_}): {exc}", flush=True)
    glb_path = os.path.join(LANDMARKS_DIR, f"{key}.glb")
    rep = finalize_block(scene, glb_path, max_mib=2.20, emissive_patch={
        "ShopSign_ks037_ekom21": [0.06, 0.22, 0.52],
    })
    return {"scene": scene, "id": key, "name": cfg["name"], "glb": glb_path, "report": rep, "extra_masks": cfg["masks"]}


def build_west_block(gt, assigned, key, hero_ids, shop_list, n_trees, n_lamps, n_benches, n_planters, n_bollards, n_stvo, n_curbs, mailbox=True, meter=False, shelter=False, recycling=False, seed_base=0, zebras=None, n_bays=2, n_cars=4, enrich=None, max_curb_edges=9, explicit_curbs=None, outer_trees=None):
    cfg = BLOCKS[key]
    scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
    register_custom_materials(scene)
    domain = cfg["domain"]
    rng = random.Random(seed_base)
    in_dom, occ_hit, clear_spot, place_prop = make_guard(scene, domain)
    fsb = scene.fsb
    # Seed occ with DEZ mall footprints + hero bays so NE trees/curbs/parking never intrude into DEZ
    occ = [
        (5016.0, 5064.0, -4052.0, -3898.0),
        (5016.0, 5208.0, -3898.0, -3794.0),
        (5152.0, 5212.0, -4004.0, -3898.0),
        (5070.0, 5126.0, -3796.5, -3783.0),
        (5042.0, 5054.0, -3796.0, -3788.0),
        (5166.0, 5178.0, -3796.0, -3788.0),
        (5008.0, 5020.0, -4052.0, -3898.0),
        (5016.0, 5220.0, -3768.0, -3714.0),
        (5222.0, 5244.0, -4010.0, -3840.0),
    ]
    # Reserve hero parking bays / forecourt strips so NE props don't collide
    occ.extend([
        (4990.0, 5235.0, -4065.0, -3768.0),
    ])
    poly_set = {"Building_DEHE06180000K4JN", "Building_DEHE06180000K4KG", "Building_DEHE06180000K4Ko", "way/1293635883"}

    # Build shop-host map: nearest building in this block for local shops
    shop_hosts = {}
    for (sname, sx, sz, bg, fg) in shop_list:
        best = None
        best_d = 30.0
        for b in assigned[key]:
            d = math.hypot(b["cx"] - sx, b["cz"] - sz)
            if d < best_d:
                best_d = d
                best = b["id"]
        if best is not None:
            shop_hosts[best] = (sname, bg, fg)

    for idx, b in enumerate(assigned[key]):
        bid = b["id"]
        hc = hero_ids.get(bid)
        poly = clean_poly(b.get("polygon_world") or b.get("hull_world") or [])
        if len(poly) < 3:
            continue
        use_poly = bid in poly_set and len(poly) > 4
        if use_poly:
            base = poly
        else:
            try:
                rect_c, met = kbk.oriented_rect_from_poly(poly)
                base = clean_poly(rect_c)
            except Exception:
                base = poly
        fp, fac = fit_footprint(scene, base, min_area=12.0, pad=0.45)
        if fp is None and use_poly:
            try:
                rect_c, met = kbk.oriented_rect_from_poly(poly)
                fp, fac = fit_footprint(scene, clean_poly(rect_c), min_area=12.0, pad=0.42)
                use_poly = False
            except Exception:
                pass
        if fp is None:
            fp, fac = fit_footprint(scene, poly, min_area=12.0, pad=0.40)
        if fp is None:
            print(f"  [skip] {key} {bid} no clear footprint", flush=True)
            continue
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        shop_cfg = None
        if hc is not None and hc.get("shop"):
            shop_cfg = hc["shop"]
        elif bid in shop_hosts:
            sname, bg, fg = shop_hosts[bid]
            skey = f"Local_{key}_{idx}"
            skey = scene.mat_bank.make_shop_sign_tex(sname[:22], bg_rgb=bg, fg_rgb=fg)
            shop_cfg = {"sign_mat": skey, "awning_mat": ("AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningOchreDE")[idx % 4]}
        if use_poly and len(fp) > 4:
            h_tot = max(3.2, float(b.get("height_m") or 10.0))
            wall = (hc or {}).get("wall") or pick_wall_roof(b, idx)[0]
            roof_mat = (hc or {}).get("roof_mat") or pick_wall_roof(b, idx)[2]
            info = add_poly_building(scene, fp, h_tot, wall, roof_mat, f"{key}_b{idx:03d}", idx, shop_cfg=shop_cfg)
            if info is not None and hc is not None and hc.get("sign"):
                if info["faces"]:
                    main = max(info["faces"], key=lambda f: f["L"])
                    mx = main["p0"][0] + main["ux"] * main["L"] * 0.5 + main["nx"] * 0.35
                    mz = main["p0"][1] + main["uz"] * main["L"] * 0.5 + main["nz"] * 0.35
                    _fascia(scene, mx, info["y_wall"] - (1.6 if bid == "Building_DEHE06180000K4JN" else 0.95), mz,
                            main["nx"], main["nz"], min(12.0, main["L"] * 0.45), 1.5, hc["sign"], depth=0.26)
        else:
            hc_wall = (hc or {}).get("wall")
            info = build_rect_building(scene, b, fp, idx, key, shop_cfg=shop_cfg, hero=bool(hc))
            if info is not None and info.get("bh") is not None and hc is not None and hc.get("sign"):
                fr = info["bh"].faces[str(info["main_edge"])]
                mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5 + fr["nx"] * 0.34
                mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5 + fr["nz"] * 0.34
                sy = info["y_eave"] - (1.1 if hc.get("roof_sign") else 0.85)
                _fascia(scene, mx, sy, mz, fr["nx"], fr["nz"], min(11.0, fr["L"] * 0.5), 1.45, hc["sign"], depth=0.26)
        occ.append((min(xs), max(xs), min(zs), max(zs)))
        if enrich and bid in enrich:
            smat, has_can = enrich[bid]
            enrich_commercial_building(scene, b, fp, idx, key, sign_mat=smat, canopy=has_can, ribbon=True)

    # Stop / shelter / furniture
    if shelter:
        for (sx, sz, syaw) in shelter["shelters"]:
            if shelter_spot_clear(scene, occ, sx, sz, syaw):
                try:
                    scene.add_bus_shelter((sx, sz), yaw=syaw, bays=2, style="de_glass_dark")
                    occ.append((sx - 3.2, sx + 3.2, sz - 1.4, sz + 1.4))
                except Exception as exc:
                    print(f"  [WARN] shelter: {exc}", flush=True)
            else:
                print(f"  [WARN] shelter spot rejected ({sx},{sz})", flush=True)
        for (sx, sz, syaw) in shelter["pylons"]:
            place_prop(occ, sx, sz, furniture_de.add_nvv_stop_pylon, pad=1.2, occ_pad=1.0, yaw=syaw)
    # Benches / planters / bollards / signs near residential streets: scatter with guard
    dx0, dx1, dz0, dz1 = domain
    def scatter(fn, count, pad, occ_pad, ring=0.0, **kwargs):
        placed = 0
        tries = 0
        while placed < count and tries < 260:
            tries += 1
            x = rng.uniform(dx0 + 5.0, dx1 - 5.0)
            z = rng.uniform(dz0 + 5.0, dz1 - 5.0)
            if not clear_spot(occ, x, z, pad=pad, occ_pad=occ_pad):
                continue
            if ring > 0.0:
                bad = False
                for k in range(8):
                    a = math.tau * k / 8.0
                    if scene.fsb.has_asphalt_pad(x + ring * math.cos(a), z + ring * math.sin(a), pad=0.25):
                        bad = True
                        break
                if bad:
                    continue
            try:
                if getattr(fn, "__self__", None) is not None:
                    fn((x, z), **kwargs)
                else:
                    fn(scene, (x, z), **kwargs)
                placed += 1
            except Exception as exc:
                print(f"  [WARN] scatter {getattr(fn, '__name__', fn)} at ({x:.1f},{z:.1f}): {exc}", flush=True)
                pass
        return placed

    scatter(furniture_de.add_german_park_bench, n_benches, 1.1, 0.8, 0.8, yaw=float(rng.uniform(0, 360)), length=1.8)
    scatter(furniture_de.add_hex_concrete_planter, n_planters, 1.2, 0.9, 0.8, seed=seed_base + 17)
    scatter(furniture_de.add_stvo_bollard, n_bollards, 0.9, 0.6, 0.0, style="drop_post")
    codes = ("Z205", "Z274-30", "Z205", "Z286", "Z205")
    for i in range(n_stvo):
        sx = rng.uniform(dx0 + 5.0, dx1 - 5.0)
        sz = rng.uniform(dz0 + 5.0, dz1 - 5.0)
        place_prop(occ, sx, sz, add_stvo_clean, pad=0.9, occ_pad=0.6, yaw=float(rng.uniform(0, 360)),
                   code=codes[i % len(codes)], height=2.2)
    if mailbox:
        place_prop(occ, rng.uniform(dx0 + 20, dx1 - 20), rng.uniform(dz0 + 20, dz1 - 20),
                   furniture_de.add_deutsche_post_box, pad=1.1, occ_pad=0.8, ring=0.7, yaw=0.0, mount="pedestal")
    if meter:
        place_prop(occ, rng.uniform(dx0 + 20, dx1 - 20), rng.uniform(dz0 + 20, dz1 - 20),
                   furniture_de.add_parking_meter_de, pad=1.0, occ_pad=0.8, yaw=0.0, with_solar=True)
    if recycling:
        place_prop(occ, rng.uniform(dx0 + 20, dx1 - 20), rng.uniform(dz0 + 20, dz1 - 20),
                   furniture_de.add_glass_recycling_bank, pad=1.6, occ_pad=1.2, ring=0.9, yaw=0.0)
    # Hedges near residential green strips
    for hi in range(2):
        hx = rng.uniform(dx0 + 25.0, dx1 - 45.0)
        hz = rng.uniform(dz0 + 25.0, dz1 - 25.0)
        add_hedge_safe(scene, domain, occ, [(hx, hz), (hx + 5.0, hz)], seed=seed_base * 13 + hi)
    # Cycle 2 transit & streetscape upgrades: zebras, tram rails, catenary, smooth curbs, parking/cars
    nz_w = 0
    for (zx, zz, znx, znz, zw) in (zebras or ()):
        if add_zebra_crossing(scene, zx, zz, znx, znz, width=zw, half_len=4.2, n_bars=5):
            nz_w += 1
    nr_w = add_tram_rails(scene, domain)
    nm_w = add_catenary_masts(scene, domain, occ)
    # Cycle 5: split curb vertex budget between explicit named-corridor curbs (Leuschnerstr./Frankfurter Str.)
    # and the auto road-edge curbs so total curb/apron vertices stay within the 2.20 MiB Tier-2 cap.
    nc_smooth_w = add_road_curbs(scene, domain, occ, max_edges=max_curb_edges,
                                 max_verts=(1550 if explicit_curbs else 2600))
    nc_exp_w = add_explicit_flat_curbs(scene, domain, occ, explicit_curbs or [], add_apron=True,
                                       max_verts=(1550 if explicit_curbs else 0))
    nc_legacy_w = add_curbs(scene, domain, occ, key, max_n=min(1, n_curbs))
    nb_w, ncar_w = (0, 0)
    if n_bays > 0:
        nb_w, ncar_w = add_parking_cars_auto(scene, domain, occ, target_cars=n_cars, seed=seed_base + 99, max_bays=n_bays)
    print(f"  [{key} infra] zebras={nz_w} rails={nr_w} masts={nm_w} smooth_curbs={nc_smooth_w} explicit_curbs={nc_exp_w} legacy_curbs={nc_legacy_w} bays={nb_w} cars={ncar_w}", flush=True)
    fill_lamps(scene, domain, occ, n_lamps, seed=seed_base + 1)
    fill_trees(scene, domain, occ, n_trees, seed=seed_base + 2, min_sep=6.9, pad=1.5)
    # Cycle 5: native trees along outer Leuschnerstr. edges (zero GLB vertex cost)
    n_outer = 0
    for (tx_, tz_) in (outer_trees or ()):
        if fsb.has_asphalt_pad(tx_, tz_, pad=1.5):
            continue
        if any(math.hypot(tx_ - ox, tz_ - oz) < 6.8 for ox, oz in ALL_TREES):
            continue
        if any(bx0 - 1.5 <= tx_ <= bx1 + 1.5 and bz0 - 1.5 <= tz_ <= bz1 + 1.5 for bx0, bx1, bz0, bz1 in occ):
            continue
        try:
            scene.add_tree((tx_, tz_), species=("linden", "oak", "linden", "birch")[len(ALL_TREES) % 4],
                           scale=0.92, yaw_deg=round((tx_ * 31.0 + tz_ * 17.0) % 360.0, 1))
            ALL_TREES.append((tx_, tz_))
            n_outer += 1
        except Exception as exc:
            print(f"  [WARN] outer tree ({tx_},{tz_}): {exc}", flush=True)
    if outer_trees:
        print(f"  [{key} outer_trees] added={n_outer}", flush=True)
    glb_path = os.path.join(LANDMARKS_DIR, f"{key}.glb")
    rep = finalize_block(scene, glb_path, max_mib=2.20)
    return {"scene": scene, "id": key, "name": cfg["name"], "glb": glb_path, "report": rep, "extra_masks": cfg["masks"]}


def build_block_3(gt, assigned):
    return build_west_block(
        gt, assigned, "ks037_nw_b3_corridor",
        hero_ids={
            "Building_DEHE06180000K7vQ": {"wall": "plaster_warm_de", "roof_mat": "roof_slate_de", "sign": None},
            "Building_DEHE06180000K7w4": {"wall": "plaster_warm_de", "roof_mat": "roof_clay_de", "sign": None},
        },
        shop_list=[], n_trees=52, n_lamps=11, n_benches=3, n_planters=3, n_bollards=3, n_stvo=3, n_curbs=7,
        mailbox=True, meter=False, shelter=None, recycling=False, seed_base=3730,
        zebras=[(4696.52, -3721.76, -0.43, 0.90, 3.2), (4796.08, -3884.50, -0.52, 0.85, 3.4)],
        n_bays=2, n_cars=2,
        explicit_curbs=[(59714, -1.0), (39978, 1.0), (24059, 1.0), (100682, 1.0)])


def build_block_4(gt, assigned):
    return build_west_block(
        gt, assigned, "ks037_w_central_commercial",
        hero_ids={
            "way/264773367": {"wall": "plaster_grey_de", "roof_mat": "roof_metal_de", "hero": True,
                              "shop": {"sign_mat": "SignElanDE", "awning_mat": "AwningBlueDE"}},
            "way/308557901": {"wall": "plaster_warm_de", "roof_mat": "roof_slate_de", "sign": None},
            "way/437440934": {"wall": "plaster_grey_de", "roof_mat": "roof_metal_de", "sign": None},
            "way/463630106": {"wall": "plaster_cream_de", "roof_mat": "roof_slate_de", "sign": None},
        },
        shop_list=LOCAL_SHOPS["ks037_w_central_commercial"],
        n_trees=46, n_lamps=11, n_benches=3, n_planters=3, n_bollards=3, n_stvo=3, n_curbs=6,
        mailbox=True, meter=True, shelter=None, recycling=False, seed_base=3740,
        zebras=[(4817.5, -3926.1, 0.89, 0.45, 3.4)],
        n_bays=2, n_cars=2,
        enrich={
            "way/308559335": ("SignNordGewerbeDE", True),
            "way/308559337": ("SignNordGewerbeDE", True),
            "way/448650897": (None, True),
            "way/437440934": ("SignWaschDE", True),
            "way/463630106": ("SignTextilDE", True),
        }, max_curb_edges=10,
        explicit_curbs=[(25444, -1.0), (25444, 1.0), (90665, 1.0), (86926, -1.0), (1480, 1.0)])


def build_block_5(gt, assigned):
    return build_west_block(
        gt, assigned, "ks037_sw_leuschnerstrasse",
        hero_ids={
            "Building_DEHE06180000K4JN": {"wall": "plaster_warm_de", "roof_mat": "roof_slate_de", "sign": "SignSchuleDE"},
            "Building_DEHE06180000K4KG": {"wall": "plaster_cream_de", "roof_mat": "roof_slate_de", "sign": "SignBibDE"},
            "Building_DEHE06180000K4Ko": {"wall": "plaster_warm_de", "roof_mat": "roof_slate_de", "sign": None},
            "way/263974095": {"wall": "plaster_cream_de", "roof_mat": "roof_slate_de", "hero": True,
                              "shop": {"sign_mat": "SignPennyDE", "awning_mat": "AwningRedDE"}},
            "way/263974093": {"wall": "plaster_cream_de", "roof_mat": "roof_metal_de", "hero": True,
                              "shop": {"sign_mat": "SignDmDE", "awning_mat": "AwningBlueDE"}},
            "way/231122001": {"wall": "plaster_grey_de", "roof_mat": "roof_slate_de", "sign": None},
            "way/308559343": {"wall": "plaster_warm_de", "roof_mat": "roof_slate_de", "sign": None},
        },
        shop_list=LOCAL_SHOPS["ks037_sw_leuschnerstrasse"],
        n_trees=50, n_lamps=11, n_benches=3, n_planters=3, n_bollards=3, n_stvo=3, n_curbs=7,
        mailbox=True, meter=False, recycling=True,
        shelter={"shelters": [(4910.6, -4126.4, 60.0)], "pylons": [(4932.4, -4123.3, 0.0), (4905.0, -4118.2, 180.0)]},
        seed_base=3750,
        zebras=[(4861.3, -4104.4, 0.89, 0.45, 3.4), (4710.4, -4173.2, 0.89, 0.45, 3.2)],
        n_bays=2, n_cars=2,
        enrich={"way/448620539": ("SignAutohausDE", True)}, max_curb_edges=8,
        explicit_curbs=[(106828, 1.0), (106828, -1.0), (208, -1.0), (107837, 1.0), (56001, 1.0), (1475, -1.0)],
        outer_trees=[
            (4474.0, -4084.0), (4514.0, -4084.0), (4546.0, -4084.0), (4586.0, -4084.0), (4626.0, -4084.0),
            (4690.0, -4084.0), (4722.0, -4084.0), (4754.0, -4084.0), (4826.0, -4084.0), (4946.0, -4084.0),
            (4418.0, -4239.0), (4474.0, -4239.0), (4530.0, -4239.0), (4586.0, -4239.0), (4658.0, -4239.0),
            (4722.0, -4239.0), (4802.0, -4239.0), (4866.0, -4239.0), (4922.0, -4239.0),
        ])


# ==============================================================================
# Geometry assembly mode (no Blender needed for pure-mesh scenes? keep single main)
# ==============================================================================
BLOCK_BUILDERS = [
    ("ks037_dez_mall_core", build_block_1),
    ("ks037_ne_b3_forecourt", build_block_ne),
    ("ks037_se_commercial", build_block_2),
    ("ks037_nw_b3_corridor", build_block_3),
    ("ks037_w_central_commercial", build_block_4),
    ("ks037_sw_leuschnerstrasse", build_block_5),
]


def assign_buildings(gt):
    raw = gt["buildings"]
    skip_types = {"garages", "garage", "roof", "carport", "allotment_house"}

    def keep(b):
        if str(b["id"]).startswith("relation/"):
            return False
        a = float(b.get("area_m2") or 0.0)
        if a < 70.0 and (b.get("building_type") or "") in skip_types and not b.get("name"):
            return False
        if a < 30.0 and not b.get("name"):
            return False
        return True

    kept = []
    for b in raw:
        if not keep(b):
            continue
        if any(math.hypot(b["cx"] - d["cx"], b["cz"] - d["cz"]) < 8.0 for d in kept):
            continue
        kept.append(b)

    # Remove duplicate OSM-matched footprints (identical bbox IoU > 0.85): keep tallest
    def bbox(b):
        poly = b.get("polygon_world") or b.get("hull_world") or []
        if not poly:
            return (0, 0, 0, 0)
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        return (min(xs), max(xs), min(zs), max(zs))

    def iou(ba, bb):
        ix = max(0.0, min(ba[1], bb[1]) - max(ba[0], bb[0]))
        iz = max(0.0, min(ba[3], bb[3]) - max(ba[2], bb[2]))
        inter = ix * iz
        ua = (ba[1] - ba[0]) * (ba[3] - ba[2]) + (bb[1] - bb[0]) * (bb[3] - bb[2]) - inter
        return inter / ua if ua > 0 else 0.0

    dedup = []
    for b in kept:
        bb = bbox(b)
        dup_i = -1
        for i, d in enumerate(dedup):
            if iou(bb, bbox(d)) > 0.85:
                dup_i = i
                break
        if dup_i >= 0:
            if float(b.get("height_m") or 0.0) > float(dedup[dup_i].get("height_m") or 0.0):
                dedup[dup_i] = b
        else:
            dedup.append(b)

    assigned = {k: [] for k, _ in BLOCK_BUILDERS}
    skip_dez = {"way/128133354", "way/366709900", "way/1034738548", "way/1536176570"}
    for b in dedup:
        cx, cz = float(b["cx"]), float(b["cz"])
        if cx >= SPLIT_X:
            if b["id"] in skip_dez:
                continue
            if cz >= SPLIT_Z_E:
                # Hero DEZ box -> ks037_dez_mall_core; everything else in NE (x>=4990, z>=-4085) -> ks037_ne_b3_forecourt
                if 4990.0 <= cx <= 5235.0 and -4065.0 <= cz <= -3768.0:
                    key = "ks037_dez_mall_core"
                else:
                    key = "ks037_ne_b3_forecourt"
            else:
                key = "ks037_se_commercial"
        else:
            if cz >= SPLIT_Z_W1:
                key = "ks037_nw_b3_corridor"
            elif cz >= SPLIT_Z_W2:
                key = "ks037_w_central_commercial"
            else:
                key = "ks037_sw_leuschnerstrasse"
        assigned[key].append(b)
    # Sort deterministically by id
    for k in assigned:
        assigned[k].sort(key=lambda b: str(b["id"]))
    return assigned


def _boost_tree_radius_ks037(radius=110.0):
    """Cycle 6: ks037 tree_*_lod1 entries were registered with the kit default 24 m load
    radius (effective ~28 m at High), so the GDW 227b backdrop trees (42-77 m away) never
    streamed in. Re-register the sector entries through ksh with a 110 m radius on trees
    (same convention as KS-001). Zero GLB cost."""
    import kassel_sector_helpers as _ksh
    try:
        with open(_ksh.LANDMARKS_JSON, "r", encoding="utf-8") as fh:
            lm = json.load(fh)
        mine = []
        n_tree = 0
        for e in lm.get("buildings", []) or []:
            if e.get("sectorId") != SECTOR_ID:
                continue
            rec = dict(e)
            glb = os.path.basename(str(rec.get("glb", ""))).lower()
            if "_tree_" in str(rec.get("id", "")).lower() or "tree_" in glb:
                rec["radius"] = float(radius)
                n_tree += 1
            mine.append(rec)
        if n_tree:
            _ksh.register_sector_entries(SECTOR_ID, mine, supersedes=list(SUPERSEDES or []))
        print(f"[KS-037 C6] boosted tree radius to {radius} m for {n_tree} native trees", flush=True)
    except Exception as exc:
        print(f"[KS-037 C6] WARN tree radius boost failed: {exc}", flush=True)


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    assigned = assign_buildings(gt)
    print("[KS-037] assigned buildings: " + ", ".join(f"{k}={len(v)}" for k, v in assigned.items()), flush=True)
    specs = []
    summary = {}
    for key, fn in BLOCK_BUILDERS:
        print(f"[KS-037] === building {key} ===", flush=True)
        spec = fn(gt, assigned)
        rep = spec["report"]
        print(f"[{key}] ok={rep.get('ok')} size={rep.get('size_mib')} MiB tris={rep.get('tris')} "
              f"trees={len(rep.get('tree_instances') or [])}", flush=True)
        specs.append(spec)
        summary[key] = {
            "ok": rep.get("ok"), "size_mib": rep.get("size_mib"), "verts": rep.get("verts"),
            "tris": rep.get("tris"), "buildings_assigned": len(assigned[key]),
            "trees": len(rep.get("tree_instances") or []),
        }
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    _boost_tree_radius_ks037(110.0)
    print(f"[REGISTER] keys={list(reg.keys())}", flush=True)
    with open(os.path.join(BUILD_DIR, "cycle8_build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"blocks": summary, "register": {k: v for k, v in reg.items() if k != "entries"}}, f, indent=2)


if __name__ == "__main__":
    main()
