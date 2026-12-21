#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-036 -- TUEV Hessen / Auefeld (Tier 2, Suedstadt)
Cycle 5 Builder: 9 clean spatial sub-block GLBs (<= 2.20 MiB each) using
mapkit + kassel_builder_kit + bespoke heroes:
  1. ks036_w1_leuschner_n.glb       (x < 5000, z >= -4345)       -- Leuschnerstr north residential & shops
  2. ks036_w2_credestr_n.glb        (x < 5000, -4490<=z<-4345)   -- Credestrasse north apartments & houses
  3. ks036_w3_auefeld_n.glb         (x < 5000, -4615<=z<-4490)   -- Auefeld north residential & halls
  4. ks036_w4_schoenfeld.glb        (x < 5000, -4725<=z<-4615)   -- Auefeld/Schoenfeld residential
  5. ks036_w5_sued.glb              (x < 5000, z < -4725)        -- Southern residential & sheds
  6. ks036_e1_tuev_north.glb        (x >= 5000, z >= -4335)      -- TUEV Hessen Pruefstelle, LIDL + forecourt, north tram corridor
  7. ks036_e2_lidl_emv.glb          (x >= 5000, -4440<=z<-4335)  -- TUEV EMV Messhalle, BUEROHAUS KASSEL, mid tram corridor
  8. ks036_e3_frankfurter_bahnhof.glb (x >= 5000, -4610<=z<-4440) -- Bahnhof Niederzwehren, PREMIO, REIFEN OCHS, THW, carwash canopy
  9. ks036_e4_south_hna.glb         (x >= 5000, z < -4610)       -- Verlag Dierichs/HNA, PreMotel, southern halls

Cycle 5 upgrades (on top of Cycle 4):
  - Photoreal THA7WindowAtlasDE: switched the window shader texture to the real 1024x512
    German window atlas (docs/game_assets/textures/window_atlas_de.jpg, 4x2 pane cells) so
    every residential window shows reflective multi-pane PVC-framed glass instead of flat
    black stickers; window cells vary per bay/floor; projecting granite sills on street-facing
    residential facades; east/Frankfurter Strasse row houses now get full residential richness
    (shutters, stringcourses, entrances, sills) and 3D balconies.
  - Bahnhof Niederzwehren: continuous raised platform decks with full-length tactile strips
    (asphalt-free lateral offset), deeper warren-truss shelter frames, mid purlins, and a
    bright double-sided LED departure display board on twin posts.
  - Carwash canopy gi=364: profiled galvanized pier capitals, vacuum stations on the NW
    off-asphalt strip, flush LED soffit strips, and hanging bay-divider frames.
  - Paver pads: smooth sloped entry/exit end ramps (curb cuts) at both ends of every run.
  - Lidl / TUEV / Premio forecourts: painted hatched keep-clear boxes plus extra far-row
    parked cars on verified flat off-asphalt spots.

Cycle 4 upgrades (on top of Cycle 3):
  - Bahnhof Niederzwehren: crisp PIL-rendered KVG timetable poster decals on all platform
    vitrines (SignKvgTt1DE/SignKvgTt2DE) + upgraded glass shelters with dark steel
    framed rafters, glass canopy panels, gutter fascia, KVG blue header & side timetable box.
  - Flat raised paver pads (8.5 cm high, concrete_block_de/granite_de, no BordsteinGranitDE)
    dynamically scanned strictly off-asphalt along Credestrasse, upper Leuschnerstrasse and
    Auefeld residential road edges (curb_wavy=0, road_hits=0).
  - Lidl/TUEV/Premio forecourts: painted RM directional arrows & stop lines, galvanized
    twin-arm parking-lot light poles, and 5 nested Lidl shopping trolleys inside the cart corral.
  - Recovered carwash canopy gi=364 (5085.7,-4531.5) as an elevated steel/glass canopy
    (Y>=164.80 m, >5.5 m above asphalt) supported on 5 off-asphalt NW concrete/steel piers.
  - West residential richness: flanking window shutters (4 colors), varied window rhythms,
    stringcourse bands, chamfered-concrete balcony stacks, and grounded entrance steps +
    proud anthracite doors + Vordach hoods; 14 symmetric catenary portals (2 added: E2 -4367, E4 -4755).

Cycle 3 upgrades:
  - Bahnhof Niederzwehren platform furniture (ticket vending machine, KVG timetable vitrines,
    KVG info totem, departure display, benches, waste bins) + symmetric overhead cross-span
    wire portals at Frankfurter Str. junctions.
  - Continuous smooth granite-curbed paver sidewalks (add_sidewalk, gutter=0, anti-wave verified)
    along flat Leuschnerstrasse/Credestrasse/Auefeld stretches, granite Baumscheibe tree pits,
    steel bike racks, and striped shop awnings on neighborhood retail fronts.
  - Recovered skipped tiny sheds (gi 14,35,47,96,120,143,154) via lowered min_area + edge-trim,
    recovered bowtie road-clipped buildings (gi 187 & 333) as clean convex lobes; bespoke
    25.6m office slab (5351,-4374) & Reifen Ochs (5285,-4542) with fascia signs/glazing/canopies;
    Lidl/TUEV/Premio forecourts with painted RM parking-bay lines, cart corral, bollards,
    and flush-seated parked cars.
  - Residential richness: gable roof dormers, ridge brick chimneys, warm plaster/terracotta
    roof variation across Auefeld residential blocks.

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
SECTOR_ID = "KS-036"
SECTOR_DIR = ROOT + "/models/kassel_v400/sectors/KS-036"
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
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.terrain_math import smooth_road_edge_y
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

TILES = [[409, 390], [409, 391], [410, 390], [410, 391]]
BBOX = (4700.0, 5400.0, -4850.0, -4250.0)
SUPERSEDES = ["kassel_tuev_hessen_pruefstelle"]

SPLIT_X = 5000.0
SPLIT_Z_NW = -4400.0
SPLIT_Z_E = -4460.0
SPLIT_Z_SW = -4680.0

BLOCKS = {
    "ks036_w1_leuschner_n": {
        "name": "KS-036 W1 Leuschnerstrasse North",
        "anchor": (4850.0, -4300.0),
        "domain": (4700.5, 4999.5, -4344.5, -4250.5),
        "masks": [{"minX": 4700.5, "maxX": 4999.5, "minZ": -4344.5, "maxZ": -4250.5}],
        "radius": 250.0,
    },
    "ks036_w2_credestr_n": {
        "name": "KS-036 W2 Credestrasse North",
        "anchor": (4850.0, -4417.0),
        "domain": (4700.5, 4999.5, -4489.5, -4345.5),
        "masks": [{"minX": 4700.5, "maxX": 4999.5, "minZ": -4489.5, "maxZ": -4345.5}],
        "radius": 250.0,
    },
    "ks036_w3_auefeld_n": {
        "name": "KS-036 W3 Auefeld North",
        "anchor": (4850.0, -4552.0),
        "domain": (4700.5, 4999.5, -4614.5, -4490.5),
        "masks": [{"minX": 4700.5, "maxX": 4999.5, "minZ": -4614.5, "maxZ": -4490.5}],
        "radius": 250.0,
    },
    "ks036_w4_schoenfeld": {
        "name": "KS-036 W4 Schoenfeld",
        "anchor": (4850.0, -4670.0),
        "domain": (4700.5, 4999.5, -4724.5, -4615.5),
        "masks": [{"minX": 4700.5, "maxX": 4999.5, "minZ": -4724.5, "maxZ": -4615.5}],
        "radius": 250.0,
    },
    "ks036_w5_sued": {
        "name": "KS-036 W5 Sued",
        "anchor": (4850.0, -4787.0),
        "domain": (4700.5, 4999.5, -4849.5, -4725.5),
        "masks": [{"minX": 4700.5, "maxX": 4999.5, "minZ": -4849.5, "maxZ": -4725.5}],
        "radius": 250.0,
    },
    "ks036_e1_tuev_north": {
        "name": "KS-036 E1 TUEV Hessen & Buerohaus North",
        "anchor": (5200.0, -4290.0),
        "domain": (5000.5, 5399.5, -4334.5, -4250.5),
        "masks": [{"minX": 5000.5, "maxX": 5399.5, "minZ": -4334.5, "maxZ": -4250.5}],
        "radius": 260.0,
    },
    "ks036_e2_lidl_emv": {
        "name": "KS-036 E2 TUEV EMV, Lidl & Buerohaus",
        "anchor": (5200.0, -4387.0),
        "domain": (5000.5, 5399.5, -4439.5, -4335.5),
        "masks": [{"minX": 5000.5, "maxX": 5399.5, "minZ": -4439.5, "maxZ": -4335.5}],
        "radius": 260.0,
    },
    "ks036_e3_frankfurter_bahnhof": {
        "name": "KS-036 E3 Bahnhof Niederzwehren, Premio, Reifen Ochs, THW",
        "anchor": (5200.0, -4525.0),
        "domain": (5000.5, 5399.5, -4609.5, -4440.5),
        "masks": [{"minX": 5000.5, "maxX": 5399.5, "minZ": -4609.5, "maxZ": -4440.5}],
        "radius": 280.0,
    },
    "ks036_e4_south_hna": {
        "name": "KS-036 E4 Verlag Dierichs HNA & PreMotel",
        "anchor": (5200.0, -4730.0),
        "domain": (5000.5, 5399.5, -4849.5, -4610.5),
        "masks": [{"minX": 5000.5, "maxX": 5399.5, "minZ": -4849.5, "maxZ": -4610.5}],
        "radius": 300.0,
    },
}

BESPOKE_INDICES = {177, 178, 180, 219, 225, 246, 325, 336}  # Lidl, HNA, THW, EMV, OfficeSlab, PreMotel, Premio, ReifenOchs
RECOVERED_LOBES_INDICES = {187, 333}  # bowtie road-clipped buildings built via clean convex lobes
SMALL_RECOVER_INDICES = {14, 35, 47, 96, 120, 143, 154}
# Cycle 6: Frankfurter Strasse (E3) street-visible row houses get ground-floor shop fronts
# and a distinct plaster palette so the corridor no longer repeats uniform cream blocks.
E3_SHOP_IDX = {4, 5, 6, 7, 10, 11, 18, 19, 27}
E3_WALLS = [
    "PlasterCreamWhiteDE", "PlasterSageDE", "plaster_warm_de", "PlasterRoseDE",
    "plaster_cream_de", "PlasterOchreDE", "PlasterWarmCreamDE", "PlasterSlateBlueDE",
    "PlasterTerracottaDE", "PlasterCreamWhiteDE", "plaster_warm_de", "PlasterRoseDE",
]
E3_SHOPS = ["BAECKEREI", "FRISEUR", "APOTHEKE", "SPAETI", "OPTIK", "REINIGUNG", "KIOSK", "MODEHAUS", "BUCHHANDLUNG", "EISCAFE", "FUSSPFLEGE", "TABAK PRESSE"]

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "PlasterWarmCreamDE", "PlasterOchreDE",
    "plaster_cream_de", "PlasterRoseDE", "PlasterSageDE", "plaster_warm_de",
    "PlasterCreamWhiteDE", "brick_sand_de", "PlasterTerracottaDE", "PlasterSlateBlueDE",
    "brick_red_de", "plaster_grey_de", "stone_wall_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHUTTER_MATS = ["ShutterGreenDE", "ShutterGreyDE", "ShutterBrownDE", "ShutterWhiteDE"]
SHOP_NAMES = [
    "AUTO SERVICE", "REIFEN", "BAECKEREI", "APOTHEKE", "OPTIK",
    "FRISEUR", "KFZ WERKSTATT", "SPAETI", "RESTAURANT", "MODEHAUS",
]

SIGN_MAP = {
    "SignTuevHessenDE": "ShopSign_ks036_tuev_hessen",
    "SignTuevPruefDE": "ShopSign_ks036_tuev_pruefstelle",
    "SignTuevEmvDE": "ShopSign_ks036_tuev_emv",
    "SignLidlDE": "ShopSign_ks036_lidl",
    "SignPremioDE": "ShopSign_ks036_premio",
    "SignHnaVerlagDE": "ShopSign_ks036_hna_verlag",
    "SignThwDE": "ShopSign_ks036_thw",
    "SignPreMotelDE": "ShopSign_ks036_premotel",
    "SignOfficeSlabDE": "ShopSign_ks036_buerohaus",
    "SignReifenOchsDE": "ShopSign_ks036_reifen_ochs",
    "SignKvgInfoDE": "ShopSign_ks036_kvg_info",
    "SignBahnhofDE": "ShopSign_ks036_bahnhof",
    "SignCartCorralDE": "ShopSign_ks036_cart_corral",
    "SignKvgTt1DE": "ShopSign_ks036_kvg_tt1",
    "SignKvgTt2DE": "ShopSign_ks036_kvg_tt2",
    "SignCarwashDE": "ShopSign_ks036_carwash",
    "SignDepBoardDE": "ShopSign_ks036_depboard",
    "SignClockDE": "ShopSign_ks036_clock",
    "SignBay1DE": "ShopSign_ks036_bay1",
    "SignBay2DE": "ShopSign_ks036_bay2",
}

# Cycle 5: photoreal THA7 window atlas (4x2 zero-margin cells, bottom-up UV rects)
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
THA7_WALL_KEYS = ("win_2pane", "win_3pane", "win_rollladen", "win_2pane_blinds", "win_2pane_warm", "win_3pane_mirror")
THA7_SHOP_UV = (0.598, 0.035, 0.660, 0.455)  # single dark reflective pane interior inside win_3pane_mirror


def install_photo_window_atlas(mb):
    """Cycle 5: replace the procedural dark THA7 window texture with the photoreal 4x2 atlas."""
    if os.path.exists(ATLAS_PATH):
        mb._proc_files["THA7WindowAtlasDE"] = ATLAS_PATH

        def _photo_atlas():
            mb._proc_files["THA7WindowAtlasDE"] = ATLAS_PATH
            return ATLAS_PATH
        mb._ensure_tha7_window_tex = _photo_atlas


def normalize_tha7_uvs(scene):
    """Remap any auto-UV THA7WindowAtlasDE face (e.g. mapkit shopfront glazing) to a single
    reflective pane sub-rect of the photoreal atlas (prevents whole-atlas tiling)."""
    m = scene.mesh
    u0, v0, u1, v1 = THA7_SHOP_UV
    for fi in range(len(m.faces)):
        if m.face_mats[fi] != "THA7WindowAtlasDE":
            continue
        uvs = m.face_uvs[fi]
        auto = any(abs(float(u)) > 1.02 or abs(float(v)) > 1.02 for (u, v) in uvs)
        if not auto:
            continue
        horiz_first = abs(float(uvs[0][1]) - float(uvs[1][1])) <= abs(float(uvs[0][0]) - float(uvs[1][0]))
        if horiz_first:
            new = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        else:
            new = ((u0, v0), (u0, v1), (u1, v1), (u1, v0))
        if len(uvs) == 4:
            m.face_uvs[fi] = new


def rmat(name: str) -> str:
    return SIGN_MAP.get(name, name)


def make_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128, accent_rgb=None):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    if accent_rgb is not None:
        bw = max(8, w // 28)
        dr.rectangle([6, 6, 6 + bw, h - 7], fill=accent_rgb)
        dr.rectangle([w - 7 - bw, 6, w - 7, h - 7], fill=accent_rgb)
    fsize = 60 if len(text) <= 9 else (46 if len(text) <= 14 else (34 if len(text) <= 20 else 26))
    if sub_text:
        _draw_centered(dr, (12, 4, w - 12, int(h * 0.72)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (12, int(h * 0.68), w - 12, h - 6), sub_text, _load_font(22), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=88)
    return full


def make_timetable_tex(scene, name: str, variant: int = 1, w: int = 256, h: int = 384):
    """Crisp PIL-rendered KVG Kassel timetable poster (baseline SOF0 JPEG decal for vitrines)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    paper = (246, 244, 236)
    navy = (0, 72, 144)
    yellow = (250, 212, 42)
    ink = (24, 30, 40)
    grey = (196, 198, 200)
    im = Image.new("RGB", (w, h), paper)
    dr = ImageDraw.Draw(im)
    # Blue KVG header
    dr.rectangle([0, 0, w, 62], fill=navy)
    dr.text((10, 8), "KVG", font=_load_font(30, bold=True), fill=(252, 252, 252))
    dr.text((78, 12), "KASSEL", font=_load_font(18, bold=True), fill=(252, 252, 252))
    dr.text((78, 34), "FAHRPLAN  /  TIMETABLE", font=_load_font(11, bold=True), fill=yellow)
    dr.rectangle([0, 62, w, 68], fill=yellow)
    # Station title
    _draw_centered(dr, (4, 72, w - 4, 98), "BAHNHOF NIEDERZWEHREN", _load_font(14, bold=True), navy)
    dr.line([10, 101, w - 10, 101], fill=navy, width=2)
    # Route badges
    routes = (("1", "3", "4", "5"), ("4", "5", "6", "N5"))[1 if variant == 2 else 0]
    bw, bh = 44, 26
    start_x = 18
    for i, rt in enumerate(routes):
        x0 = start_x + i * (bw + 10)
        dr.rectangle([x0, 108, x0 + bw, 108 + bh], fill=yellow, outline=navy, width=2)
        _draw_centered(dr, (x0, 108, x0 + bw, 108 + bh), rt, _load_font(15, bold=True), ink)
    dr.text((14, 139), "TRAM  /  BUS  NIEDERZWEHREN", font=_load_font(10, bold=True), fill=(90, 94, 100))
    # Departure table
    ty = 160
    dr.rectangle([10, ty - 10, w - 10, ty + 6], fill=navy)
    dr.text((16, ty - 9), "ABFAHRT", font=_load_font(10, bold=True), fill=(252, 252, 252))
    dr.text((92, ty - 9), "LINIE", font=_load_font(10, bold=True), fill=(252, 252, 252))
    dr.text((142, ty - 9), "ZIEL", font=_load_font(10, bold=True), fill=(252, 252, 252))
    rows = (
        ("05:12", "4", "WOLFHAGER"), ("05:27", "5", "KASSEL HBF"), ("05:42", "4", "BAHNHOF WILH."),
        ("05:57", "N5", "KOENIGSTOR"), ("06:12", "3", "AUE"), ("06:27", "5", "BRASILIA"),
        ("06:42", "4", "WOLFHAGER"), ("06:57", "6", "V.WESTEN"), ("07:12", "1", "HOLL. PLATZ"),
        ("07:27", "5", "KASSEL HBF"), ("07:42", "3", "AUE"),
    )
    if variant == 2:
        rows = rows[1:] + (("08:12", "4", "WOLFHAGER"),)
    y = ty + 14
    for i, (tm, ln, dest) in enumerate(rows):
        if y + 18 > h - 46:
            break
        if i % 2 == 0:
            dr.rectangle([10, y - 2, w - 10, y + 17], fill=(236, 236, 228))
        dr.text((16, y), tm, font=_load_font(12, bold=True), fill=ink)
        dr.rectangle([90, y - 1, 126, y + 15], fill=navy)
        _draw_centered(dr, (90, y - 1, 126, y + 15), ln, _load_font(10, bold=True), yellow)
        dr.text((142, y + 1), dest, font=_load_font(10, bold=False), fill=ink)
        y += 19
    dr.line([10, y + 2, w - 10, y + 2], fill=grey, width=1)
    # Footer strip
    dr.rectangle([0, h - 36, w, h], fill=navy)
    dr.rectangle([0, h - 40, w, h - 36], fill=yellow)
    _draw_centered(dr, (6, h - 34, w - 6, h - 4), "KVG FAHRGASTINFO  /  VVK KASSEL", _load_font(10, bold=True), (252, 252, 252))
    _save_baseline_jpeg(im, path, quality=88)
    return full


def make_depboard_tex(scene, name: str, w: int = 384, h: int = 128):
    """Cycle 5: bright amber LED departure display board texture (baseline SOF0 JPEG decal)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), (12, 14, 16))
    dr = ImageDraw.Draw(im)
    amber = (255, 198, 52)
    white = (250, 236, 190)
    dr.text((10, 5), "ABFAHRT  DEPARTURES", font=_load_font(17, bold=True), fill=amber)
    dr.line([8, 28, w - 8, 28], fill=(130, 98, 22), width=2)
    rows = (("1", "Bahnhof Niederzwehren", " 3 min"), ("4", "Innenstadt", " 7 min"),
            ("5", "Auefeld", "12 min"), ("N5", "Nachtbus", "21 min"))
    for i, (rt, dest, tm) in enumerate(rows):
        yy = 34 + i * 22
        dr.text((12, yy), rt, font=_load_font(16, bold=True), fill=amber)
        dr.text((58, yy), dest, font=_load_font(15), fill=white)
        dr.text((w - 76, yy), tm, font=_load_font(15, bold=True), fill=amber)
    _save_baseline_jpeg(im, path, quality=90)
    return full


def make_clock_tex(scene, name: str, w: int = 256, h: int = 256):
    """Cycle 7: KVG platform clock face (blue housing, white dial, ticks, hands at 10:09)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), (0, 72, 144))
    dr = ImageDraw.Draw(im)
    dr.rectangle([4, 4, w - 5, h - 5], outline=(250, 212, 42), width=5)
    cx, cy, R = w // 2, int(h * 0.46), int(w * 0.36)
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(248, 248, 244), outline=(20, 28, 40), width=4)
    for k in range(12):
        a = math.radians(k * 30.0)
        r0, r1 = R * (0.78 if k % 3 else 0.68), R * 0.92
        dr.line([cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * r1, cy - math.cos(a) * r1],
                fill=(18, 24, 34), width=5 if k % 3 == 0 else 3)
    # hands 10:09 (hour ~305 deg, minute ~54 deg clockwise from 12)
    for ang, ln, wd in ((305.0, R * 0.50, 7), (54.0, R * 0.76, 5)):
        a = math.radians(ang)
        dr.line([cx, cy, cx + math.sin(a) * ln, cy - math.cos(a) * ln], fill=(16, 22, 32), width=wd)
    dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(200, 26, 28))
    _draw_centered(dr, (8, int(h * 0.845), w - 8, h - 8), "KVG  KASSEL", _load_font(24, bold=True), (252, 252, 252))
    _save_baseline_jpeg(im, path, quality=90)
    return full


def register_custom_materials(scene):
    mb = scene.mat_bank
    install_photo_window_atlas(mb)
    mb.register_solid_mat("LampStripWarmDE", (0.98, 0.94, 0.82), 0.30, 0.0, 0.32)
    mb.register_solid_mat("VacStationBlueDE", (0.05, 0.24, 0.52), 0.44, 0.10, 0.30)
    mb.register_solid_mat("DisplayLedAmberDE", (1.00, 0.72, 0.10), 0.30, 0.0, 0.40)
    mb.register_solid_mat("StoneSillDE", (0.72, 0.71, 0.68), 0.78, 0.0, 0.22)
    mb.register_solid_mat("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25)
    mb.register_solid_mat("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    mb.register_solid_mat("RedSteelDE", (0.48, 0.06, 0.06), 0.45, 0.35, 0.30)
    mb.register_solid_mat("TuevBlueDE", (0.01, 0.12, 0.42), 0.38, 0.08, 0.36)
    mb.register_solid_mat("TuevBlueLightDE", (0.03, 0.22, 0.62), 0.40, 0.06, 0.34)
    mb.register_solid_mat("PanelWhiteDE", (0.82, 0.84, 0.86), 0.56, 0.12, 0.28)
    mb.register_solid_mat("PanelGreyDE", (0.52, 0.55, 0.58), 0.62, 0.10, 0.26)
    mb.register_solid_mat("IndustrialRoofDE", (0.38, 0.40, 0.42), 0.72, 0.14, 0.22)
    mb.register_solid_mat("GlassDarkBlueDE", (0.05, 0.10, 0.15), 0.14, 0.28, 0.66)
    mb.register_solid_mat("GlassSkyDE", (0.16, 0.28, 0.38), 0.15, 0.32, 0.70)
    mb.register_solid_mat("AluMullionDE", (0.70, 0.72, 0.74), 0.34, 0.70, 0.42)
    mb.register_solid_mat("BayHazardYellowDE", (0.85, 0.64, 0.04), 0.52, 0.04, 0.24)
    mb.register_solid_mat("BaySignRedDE", (0.72, 0.06, 0.06), 0.42, 0.0, 0.28)
    mb.register_solid_mat("BaySignGreenDE", (0.06, 0.58, 0.16), 0.42, 0.0, 0.28)
    mb.register_solid_mat("HazardStripeDarkDE", (0.10, 0.10, 0.11), 0.60, 0.05, 0.22)
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), 0.76, 0.0, 0.20)
    mb.register_solid_mat("GalvSteelDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.38)
    mb.register_solid_mat("BollardSteelDE", (0.18, 0.20, 0.23), 0.40, 0.62, 0.36)
    mb.register_solid_mat("CatenaryWireDE", (0.12, 0.13, 0.14), 0.50, 0.58, 0.32)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.20)
    mb.register_solid_mat("RM_RailSteelDE", (0.30, 0.32, 0.34), 0.34, 0.78, 0.42)
    mb.register_solid_mat("LidlBlueDE", (0.0, 0.20, 0.52), 0.38, 0.06, 0.34)
    mb.register_solid_mat("LidlYellowDE", (0.95, 0.76, 0.02), 0.44, 0.04, 0.34)
    mb.register_solid_mat("LidlRedDE", (0.78, 0.05, 0.07), 0.42, 0.05, 0.32)
    mb.register_solid_mat("LidlGreenDE", (0.06, 0.52, 0.16), 0.44, 0.04, 0.30)
    mb.register_solid_mat("PremioRedDE", (0.62, 0.04, 0.05), 0.42, 0.06, 0.34)
    mb.register_solid_mat("HnaBlueDE", (0.05, 0.12, 0.26), 0.48, 0.12, 0.34)
    # Cycle 3 residential plaster & terracotta roof variation
    mb.register_solid_mat("PlasterWarmCreamDE", (0.86, 0.80, 0.68), 0.84, 0.0, 0.22)
    mb.register_solid_mat("PlasterCreamWhiteDE", (0.90, 0.87, 0.80), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterTerracottaDE", (0.72, 0.46, 0.36), 0.84, 0.0, 0.22)
    mb.register_solid_mat("RoofTerracottaWarmDE", (0.64, 0.28, 0.18), 0.78, 0.0, 0.20)
    mb.register_solid_mat("RoofBrownDE", (0.34, 0.22, 0.16), 0.80, 0.0, 0.20)
    # Cycle 3 forecourt paint & detail materials
    mb.register_solid_mat("RM_BayWhiteDE", (0.90, 0.90, 0.86), 0.74, 0.0, 0.20)
    mb.register_solid_mat("RM_BayYellowDE", (0.95, 0.78, 0.06), 0.72, 0.0, 0.22)
    mb.register_solid_mat("RM_BayBlueDE", (0.04, 0.30, 0.72), 0.72, 0.0, 0.22)
    mb.register_solid_mat("KvgBlueDE", (0.02, 0.22, 0.48), 0.42, 0.10, 0.32)
    mb.register_solid_mat("TicketRedDE", (0.72, 0.08, 0.09), 0.42, 0.08, 0.32)
    mb.register_solid_mat("BinDarkGreenDE", (0.08, 0.22, 0.14), 0.58, 0.10, 0.22)
    mb.register_solid_mat("DisplayBlackDE", (0.03, 0.04, 0.05), 0.22, 0.25, 0.55)
    mb.register_solid_mat("DisplayAmberDE", (0.86, 0.52, 0.04), 0.30, 0.0, 0.50)
    # Cycle 4 residential shutters
    mb.register_solid_mat("ShutterGreenDE", (0.13, 0.27, 0.16), 0.64, 0.06, 0.22)
    mb.register_solid_mat("ShutterGreyDE", (0.33, 0.37, 0.41), 0.58, 0.10, 0.24)
    mb.register_solid_mat("ShutterBrownDE", (0.28, 0.17, 0.11), 0.66, 0.04, 0.22)
    mb.register_solid_mat("ShutterWhiteDE", (0.86, 0.84, 0.78), 0.62, 0.06, 0.22)

    make_sign_tex(scene, "SignTuevHessenDE", "TUEV HESSEN", (0, 74, 153), (252, 252, 252), "PRUEFSTELLE KASSEL", (232, 240, 250), w=768, h=128)
    make_sign_tex(scene, "SignTuevPruefDE", "TUEV HESSEN", (0, 74, 153), (252, 252, 252), "KFZ-PRUEFSTELLE", (238, 224, 110), w=512, h=128)
    make_sign_tex(scene, "SignTuevEmvDE", "TUEV HESSEN", (0, 74, 153), (252, 252, 252), "EMV MESSHALLE KASSEL", (238, 224, 110), w=768, h=128)
    make_sign_tex(scene, "SignLidlDE", "LIDL", (0, 86, 168), (252, 232, 36), "FRANKFURTER STR. 215", (252, 252, 252), w=768, h=128, accent_rgb=(204, 24, 28))
    make_sign_tex(scene, "SignPremioDE", "PREMIO REIFEN", (196, 28, 28), (252, 252, 252), "AUTOSERVICE KASSEL", (248, 224, 160), w=768, h=128)
    make_sign_tex(scene, "SignHnaVerlagDE", "HNA PRESSE + DRUCK", (28, 42, 74), (248, 250, 252), "VERLAG DIERICHS", (224, 196, 110), w=768, h=128)
    make_sign_tex(scene, "SignThwDE", "THW KASSEL", (0, 62, 132), (252, 252, 252), "ORTSVERBAND KASSEL", (240, 242, 246), w=512, h=128)
    make_sign_tex(scene, "SignPreMotelDE", "PREMOTEL", (132, 18, 28), (252, 252, 252), "KASSEL NIEDERZWEHREN", (236, 228, 210), w=512, h=128)
    make_sign_tex(scene, "SignOfficeSlabDE", "BUEROHAUS KASSEL", (42, 46, 54), (248, 250, 252), "FRANKFURTER STRASSE 195", (224, 192, 96), w=768, h=128)
    make_sign_tex(scene, "SignReifenOchsDE", "REIFEN OCHS", (212, 150, 18), (20, 20, 22), "SERVICE + VERKAUF KASSEL", (24, 24, 26), w=768, h=128)
    make_sign_tex(scene, "SignKvgInfoDE", "KVG KASSEL", (0, 72, 144), (252, 252, 252), "TRAM & BUS INFO", (250, 212, 42), w=512, h=128)
    make_sign_tex(scene, "SignBahnhofDE", "BAHNHOF NIEDERZWEHREN", (24, 34, 58), (250, 250, 252), "KVG HALTESTELLE", (250, 212, 42), w=768, h=128)
    make_sign_tex(scene, "SignCartCorralDE", "EINKAUFSWAGEN", (0, 86, 168), (252, 232, 36), "LIDL KASSEL", (252, 252, 252), w=256, h=64)
    make_sign_tex(scene, "SignCarwashDE", "AUTO WASCH", (0, 86, 168), (252, 252, 252), "KASSEL CARWASH", (250, 212, 42), w=640, h=112)
    make_timetable_tex(scene, "SignKvgTt1DE", 1)
    make_timetable_tex(scene, "SignKvgTt2DE", 2)
    make_depboard_tex(scene, "SignDepBoardDE")
    make_clock_tex(scene, "SignClockDE")
    make_sign_tex(scene, "SignBay1DE", "WASCHBAHN 1", (0, 86, 168), (252, 252, 252), "AUTO WASCH", (250, 212, 42), w=384, h=96)
    make_sign_tex(scene, "SignBay2DE", "WASCHBAHN 2", (0, 86, 168), (252, 252, 252), "AUTO WASCH", (250, 212, 42), w=384, h=96)


# ==============================================================================
# Geometry helpers
# ==============================================================================
def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def ensure_ccw(pts):
    # Physical CCW in (X East, Y North = -Z): negative shoelace in (x, z)
    return list(reversed(pts)) if poly_signed_area(pts) > 0 else list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def cleaned_polygon(raw_pts, min_dist=0.2):
    out = []
    for p in raw_pts:
        p = (float(p[0]), float(p[1]))
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > min_dist:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= min_dist:
        out.pop()
    return out


def point_in_poly(x, z, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, zi = pts[i]
        xj, zj = pts[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def triangulate_polygon(pts):
    """Ear-clipping triangulation for simple polygon in (x,z). Returns list of 3-point tuples."""
    poly = list(pts)
    if poly_signed_area(poly) > 0:
        poly.reverse()
    if len(poly) < 3:
        return []

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def pt_in_tri(p, a, b, c):
        d1, d2, d3 = cross(a, b, p), cross(b, c, p), cross(c, a, p)
        has_neg = (d1 < -1e-6) or (d2 < -1e-6) or (d3 < -1e-6)
        has_pos = (d1 > 1e-6) or (d2 > 1e-6) or (d3 > 1e-6)
        return not (has_neg and has_pos)

    tris = []
    guard = 0
    while len(poly) > 3 and guard < 4000:
        guard += 1
        n = len(poly)
        found = False
        for i in range(n):
            a, b, c = poly[(i - 1) % n], poly[i], poly[(i + 1) % n]
            if cross(a, b, c) >= -1e-7:
                continue
            ok = True
            for j in range(n):
                if j in ((i - 1) % n, i, (i + 1) % n):
                    continue
                if pt_in_tri(poly[j], a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((a, b, c))
                poly.pop(i)
                found = True
                break
        if not found:
            break
    if len(poly) == 3:
        tris.append((poly[0], poly[1], poly[2]))
    return tris


def obb_rect_from_poly(pts):
    best = None
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in pts]
        pv = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                length, width = lu, lv
                yaw = math.degrees(math.atan2(uz, ux))
            else:
                length, width = lv, lu
                yaw = math.degrees(math.atan2(vz, vx))
            best = (area, cx, cz, length, width, yaw)
    return best


def make_face_frame(p0, p1, y_base, y_top):
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    return {"p0": (p0[0], p0[1]), "p1": (p1[0], p1[1]), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "y_base": y_base, "y_top": y_top}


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


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.5, smooth=False, expected_n=None, uv_rect=None):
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


def add_tri_world(scene, p0, p1, p2, mat, uv_scale=3.0, expected_n=(0.0, 1.0, 0.0)):
    mat = rmat(mat)
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    en = (expected_n[0], -expected_n[2], expected_n[1]) if expected_n is not None else None
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if en is not None and (nx * en[0] + ny * en[1] + nz * en[2] < 0.0):
        b, c = c, b
    inv = 1.0 / max(0.1, float(uv_scale))
    uv = [(a[0] * inv, a[2] * inv), (b[0] * inv, b[2] * inv), (c[0] * inv, c[2] * inv)]
    idxs = [scene.mesh.add_vert(*a), scene.mesh.add_vert(*b), scene.mesh.add_vert(*c)]
    scene.mesh.add_face(idxs, mat, uvs=uv, smooth=False)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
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


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.5, skip_bottom=False):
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


def add_beam_world(scene, p0, p1, radius, mat, segs=4):
    mat = rmat(mat)
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    if abs(uy) < 0.9:
        rx, ry, rz = -uz, 0.0, ux
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    rl = math.hypot(rx, ry, rz) or 1.0
    rx, ry, rz = rx / rl, ry / rl, rz / rl
    sx, sy, sz = (uy * rz - uz * ry, uz * rx - ux * rz, ux * ry - uy * rx)
    ring_a, ring_b = [], []
    for k in range(segs):
        ang = math.tau * k / segs
        ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
        ox, oy, oz = rx * ca + sx * sa, ry * ca + sy * sa, rz * ca + sz * sa
        ring_a.append((a[0] + ox, a[1] + oy, a[2] + oz))
        ring_b.append((b[0] + ox, b[1] + oy, b[2] + oz))

    def to_world(pl):
        return (pl[0] + scene.anchor_x, pl[2] + scene.anchor_y, scene.anchor_z - pl[1])

    for k in range(segs):
        j = (k + 1) % segs
        add_quad_world(
            scene,
            to_world(ring_a[k]),
            to_world(ring_a[j]),
            to_world(ring_b[j]),
            to_world(ring_b[k]),
            mat,
            uv_scale=1.5,
        )


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=8, uv_scale=2.0, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, rmat(mat), segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=1.0 / max(0.1, float(uv_scale)))


def add_fascia_sign(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.18):
    sign_mat = rmat(sign_mat)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw = width * 0.5
    hh = height * 0.5
    hd = depth * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * hd, wy + sy * hh, wz + tz * su * hw + nz * sn * hd)

    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat,
                   expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), "AluMullionDE", expected_n=(-nx, 0, -nz))
    add_quad_world(scene, P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1), "AluMullionDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, -1, -1), P(-1, -1, -1), "AluMullionDE", expected_n=(0, -1, 0))


def _covers_asphalt(scene, x, z, pad=0.45):
    f = scene.fsb
    if f.has_asphalt(x, z) or f.has_asphalt_pad(x, z, pad=pad):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if f.has_asphalt(x + ox, z + oz) or f.has_asphalt_pad(x + ox, z + oz, pad=pad * 0.5):
            return True
    return False


def _ground_blocked(scene, x, z, pad=1.0):
    """True if point/pad touches asphalt or old-asphalt/parking-bay FSB materials."""
    f = scene.fsb
    for m, _, _ in f.hits_at(x, z):
        if m in (0, 10, 14):  # GM_ASPHALT, GM_ASPHALT_OLD, GM_BAY
            return True
    if _covers_asphalt(scene, x, z, pad=pad):
        return True
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
        for m, _, _ in f.hits_at(x + ox, z + oz):
            if m in (0, 10, 14):
                return True
    return False


def safe_footprint(scene, pts, min_area=14.0, pad=0.45, edge_trim=False):
    pts = cleaned_polygon(pts)
    if len(pts) < 3:
        return None
    pts = ensure_ccw(pts)
    if abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.99, 0.975, 0.955, 0.93, 0.90, 0.87, 0.83, 0.79, 0.75, 0.70, 0.65):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            break
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.45)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            cx, cz = poly_centroid(test)
            if not _covers_asphalt(scene, cx, cz, pad=pad):
                clean = []
                for p in test:
                    if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.25:
                        clean.append(p)
                if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.25:
                    clean.pop()
                if len(clean) < 3 or abs(poly_signed_area(clean)) < min_area:
                    return None
                if any(math.hypot(clean[(i + 1) % len(clean)][0] - clean[i][0],
                                  clean[(i + 1) % len(clean)][1] - clean[i][1]) < 0.15 for i in range(len(clean))):
                    return None
                return clean
    if not edge_trim:
        return None
    # Cycle 3: per-edge setback trimming for small sheds straddling asphalt pads
    cx, cz = poly_centroid(pts)
    cur = list(pts)
    for _it in range(14):
        hit_vi = None
        for i in range(len(cur)):
            a, b = cur[i], cur[(i + 1) % len(cur)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.35)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=pad):
                    hit_vi = i if t < 0.55 else (i + 1) % len(cur)
                    break
            if hit_vi is not None:
                break
        if hit_vi is None:
            break
        dx, dz = cx - cur[hit_vi][0], cz - cur[hit_vi][1]
        dl = math.hypot(dx, dz) or 1.0
        cur[hit_vi] = (cur[hit_vi][0] + dx / dl * 0.22, cur[hit_vi][1] + dz / dl * 0.22)
        if abs(poly_signed_area(cur)) < min_area:
            return None
    # final validate
    if abs(poly_signed_area(cur)) < min_area:
        return None
    for i in range(len(cur)):
        a, b = cur[i], cur[(i + 1) % len(cur)]
        ns = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.3)))
        for k in range(ns + 1):
            t = k / float(ns)
            if _covers_asphalt(scene, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, pad=pad * 0.85):
                return None
    clean = []
    for p in cur:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.20:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.20:
        clean.pop()
    if len(clean) < 3 or abs(poly_signed_area(clean)) < min_area:
        return None
    return clean


def emit_fast_window_lite(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, y_ground_base=None, uv_rect=None):
    """Ultra-lightweight 3D proud-framed German window (8 tris total) with photoreal THA7 cell."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        onx, ony = nx, -nz
        pts = (la, lb, lc, ld) if (cnx * onx + cny * ony >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, rmat(mat), uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    yb = float(y_ground_base) if y_ground_base is not None else (y0 - 1.8)
    if yb > y0 - 0.5:
        yb = y0 - 1.8
    a_gl = scene.to_local(*pt(u0 + 0.01, y0, 0.03))
    b_in = scene.to_local(*pt(u0 + 0.01, y0, -0.04))
    c_in = scene.to_local(*pt(u0 + 0.01, yb, -0.04))
    d_in = scene.to_local(*pt(u0 + 0.05, yb, -0.04))
    e_top = scene.to_local(*pt(u0 + 0.05, y0, -0.04))
    f_back = scene.to_local(*pt(u0 + 0.05, y0, 0.03))
    scene.mesh.add_quad_auto_uv(a_gl, b_in, c_in, d_in, wall_mat)
    scene.mesh.add_quad_auto_uv(a_gl, d_in, e_top, f_back, wall_mat)

    fw = 0.09
    quad(u0 - fw, u1 + fw, y0 - fw * 0.85, y1 + fw * 0.85, 0.022, frame_mat, uv=(0.0, 0.0, 0.20, 0.20))
    quad(u0, u1, y0, y1, 0.032, "THA7WindowAtlasDE", uv=(uv_rect or THA7_UV["win_2pane"]))


def add_face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None):
    """Emit an outward-facing quad on facade frame `fr` offset `d` metres off the wall."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    add_quad_world(scene, wp(u0, y0), wp(u1, y0), wp(u1, y1), wp(u0, y1), mat,
                   uv_scale=2.2, expected_n=(nx, 0.0, nz), uv_rect=uv_rect)


def add_sill_ledge(scene, fr, uc, wy0, ww, mat="granite_de"):
    """Cycle 5: single-quad projecting stone window sill (4 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    y = wy0 - 0.045
    a = (p0x + ux * (uc - ww * 0.5 - 0.11) + nx * 0.020, p0z + uz * (uc - ww * 0.5 - 0.11) + nz * 0.020)
    b = (p0x + ux * (uc + ww * 0.5 + 0.11) + nx * 0.020, p0z + uz * (uc + ww * 0.5 + 0.11) + nz * 0.020)
    c = (p0x + ux * (uc + ww * 0.5 + 0.11) + nx * 0.105, p0z + uz * (uc + ww * 0.5 + 0.11) + nz * 0.105)
    d = (p0x + ux * (uc - ww * 0.5 - 0.11) + nx * 0.105, p0z + uz * (uc - ww * 0.5 - 0.11) + nz * 0.105)
    add_quad_world(scene, (a[0], y, a[1]), (b[0], y, b[1]), (c[0], y, c[1]), (d[0], y, d[1]), mat,
                   uv_scale=1.6, expected_n=(0.0, 1.0, 0.0))


def add_shutter_pair(scene, fr, uc, wy0, ww, wh, mat):
    """Cycle 4: flanking German window shutters (two thin panels proud of wall)."""
    sw = min(0.42, max(0.24, ww * 0.32))
    gap = 0.095
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    add_face_quad(scene, fr, u0 - gap - sw, u0 - gap, wy0 - 0.02, wy0 + wh + 0.02, 0.044, mat)
    add_face_quad(scene, fr, u1 + gap, u1 + gap + sw, wy0 - 0.02, wy0 + wh + 0.02, 0.044, mat)


def add_residential_entrance(scene, fr, uc, plinth_top_y):
    """Cycle 4: grounded concrete/granite entrance steps, side cheek walls, proud stone-portal
    door with fanlight, house number plaque, and dark Vordach canopy on a residential facade."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    f = scene.fsb
    # Local ground height at outer step edge
    gx = p0x + ux * uc + nx * 0.95
    gz = p0z + uz * uc + nz * 0.95
    gy = float(f.surface_y(gx, gz, mode="max_ground"))
    try:
        gy = max(gy, float(scene.ground_y(gx, gz)))
    except Exception:
        pass
    land_y = max(plinth_top_y - 0.06, gy + 0.16)
    if land_y - gy > 0.62:
        land_y = gy + 0.62
    y_bot = min(gy, land_y) - 0.60
    # Oriented-box frame: local u along outward normal, local v along wall tangent (symmetric)
    yaw_out = math.degrees(math.atan2(nz, nx))
    cx = p0x + ux * uc + nx * 0.60
    cz = p0z + uz * uc + nz * 0.60
    wh = 0.86
    # Landing slab + 2 lower steps
    add_oriented_box(scene, cx, cz, yaw_out, -0.56, -0.16, y_bot, land_y, -wh, wh, "concrete_conc", 2.0, skip_bottom=True)
    add_oriented_box(scene, cx, cz, yaw_out, -0.16, 0.18, y_bot, land_y - 0.15, -wh, wh, "concrete_conc", 2.0, skip_bottom=True)
    add_oriented_box(scene, cx, cz, yaw_out, 0.18, 0.52, y_bot, land_y - 0.30, -wh - 0.08, wh + 0.08, "granite_de", 2.0, skip_bottom=True)
    # Low granite cheek walls flanking the steps
    for v0, v1 in ((-wh - 0.14, -wh), (wh, wh + 0.14)):
        add_oriented_box(scene, cx, cz, yaw_out, -0.56, 0.22, y_bot, land_y + 0.26, v0, v1, "granite_de", 2.0, skip_bottom=True)
    # Dark steel Vordach canopy over door
    add_oriented_box(scene, cx, cz, yaw_out, -0.58, 0.42, land_y + 2.40, land_y + 2.54, -0.84, 0.84, "PanelGreyDE", 2.0, skip_bottom=True)
    # Side support brackets
    for vv in (-0.66, 0.66):
        add_oriented_box(scene, cx, cz, yaw_out, -0.56, 0.30, land_y + 2.30, land_y + 2.40, vv - 0.03, vv + 0.03, "GalvSteelDE", 1.8, skip_bottom=True)
    # Proud stone portal surround (jambs + lintel)
    add_face_quad(scene, fr, uc - 0.69, uc - 0.55, land_y - 0.02, land_y + 2.28, 0.052, "granite_de")
    add_face_quad(scene, fr, uc + 0.55, uc + 0.69, land_y - 0.02, land_y + 2.28, 0.052, "granite_de")
    add_face_quad(scene, fr, uc - 0.75, uc + 0.75, land_y + 2.20, land_y + 2.35, 0.056, "granite_de")
    # Entrance door panel + upper fanlight glazing
    add_face_quad(scene, fr, uc - 0.53, uc + 0.53, land_y, land_y + 2.18, 0.060, "ShutterBrownDE")
    add_face_quad(scene, fr, uc - 0.42, uc + 0.42, land_y + 1.76, land_y + 2.10, 0.066, "THA7WindowAtlasDE", uv_rect=THA7_UV["win_3pane"])
    # Horizontal kickplate & house-number plaque
    add_face_quad(scene, fr, uc - 0.45, uc + 0.45, land_y + 0.06, land_y + 0.26, 0.066, "GalvSteelDE")
    add_face_quad(scene, fr, uc + 0.62, uc + 0.84, land_y + 1.58, land_y + 1.78, 0.064, "KvgBlueDE")


def emit_window_grid_on_frame(scene, fr, gmin, eave_y, floors, floor_h, nb, style="casement",
                              frame_mat="WhiteFrameDE", wall_mat="plaster_cream_de", start_floor=0, ww_base=None, wh_max=1.45):
    L = fr["L"]
    if L < 3.0 or floors <= start_floor:
        return
    u_off = min(1.0, L * 0.12) if L >= 4.0 else 0.30
    usable = max(0.6, L - 2.0 * u_off)
    max_fit = max(1, int(usable / 2.2))
    nb = max(1, min(int(nb), max_fit))
    if ww_base is None:
        ww_base = 1.35 if style == "casement" else min(2.2, (usable / nb) * 0.72)
    ww = min(ww_base, (usable / nb) * 0.68)
    wh = max(0.9, min(wh_max, floor_h - 0.95))
    for fl in range(start_floor, floors):
        fl_y0 = gmin + 0.58 + (fl - start_floor) * floor_h
        wy0 = fl_y0 + 0.78
        if wy0 + wh > eave_y - 0.22:
            wy0 = eave_y - 0.22 - wh
        if wy0 + wh > eave_y - 0.15:
            continue
        for b in range(nb):
            uc = u_off + usable * (b + 0.5) / nb
            wkey = THA7_WALL_KEYS[int(abs(uc * 1.7 + wy0 * 2.3 + b * 1.9)) % len(THA7_WALL_KEYS)]
            emit_fast_window_lite(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, y_ground_base=gmin - 1.4,
                                  uv_rect=THA7_UV[wkey])


def add_roof_clutter(scene, cx, cz, eave_y, roof, footprint_area, seed=1, yaw=0.0):
    """Lightweight rooftop HVAC/chimney/skylight detail."""
    rng = random.Random(seed)
    if roof == "flat":
        if footprint_area >= 320.0:
            w, h, d = rng.uniform(2.2, 3.4), rng.uniform(0.9, 1.4), rng.uniform(1.8, 2.8)
            add_oriented_box(scene, cx, cz, yaw, -w * 0.5, w * 0.5, eave_y + 0.18, eave_y + 0.18 + h, -d * 0.5, d * 0.5,
                             "PlasterGreyDE" if False else "PanelGreyDE", 2.0, skip_bottom=True)
        else:
            add_box_world(scene, cx - 1.4, cx + 1.4, eave_y + 0.16, eave_y + 1.05, cz - 1.1, cz + 1.1, "concrete_conc", 2.0)
    else:
        y_top = eave_y + 1.6
        add_box_world(scene, cx - 0.42, cx + 0.42, y_top - 1.0, y_top + 1.2, cz - 0.42, cz + 0.42, "brick_red_de", 2.0)


def add_skylights_and_hvac(scene, cx, cz, eave_y, yaw_deg, length_u, length_v, n_skylights, n_hvac=2, seed=1, simple=False):
    """Rooftop skylight strips and HVAC boxes placed in building's local aligned roof frame."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt_w(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    for k in range(n_skylights):
        v_off = (-0.28 + 0.56 * (k + 0.5) / max(1, n_skylights)) * length_v
        u_off = (0.06 if k % 2 == 0 else -0.06) * length_u
        sk_len = min(12.0, max(4.5, length_u * 0.34))
        sk_w = min(2.3, max(1.3, length_v * 0.11))
        add_oriented_box(scene, cx, cz, yaw_deg, u_off - sk_len * 0.5, u_off + sk_len * 0.5,
                         eave_y + 0.02, eave_y + 0.34, v_off - sk_w * 0.5, v_off + sk_w * 0.5,
                         "AluMullionDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, cx, cz, yaw_deg, u_off - sk_len * 0.5 + 0.22, u_off + sk_len * 0.5 - 0.22,
                         eave_y + 0.34, eave_y + 0.48, v_off - sk_w * 0.5 + 0.18, v_off + sk_w * 0.5 - 0.18,
                         "GlassSkyDE", 2.4, skip_bottom=True)

    rng = random.Random(seed)
    for k in range(n_hvac):
        sgn = -1 if k % 2 == 0 else 1
        u_off = sgn * 0.26 * length_u
        v_off = (-0.18 + 0.36 * (k // 2)) * length_v if n_hvac > 2 else (0.16 * sgn * length_v)
        hw, hd, hh = rng.uniform(1.6, 2.3), rng.uniform(1.2, 1.8), rng.uniform(0.9, 1.25)
        wx_box = pt_w(u_off, v_off)
        if simple:
            add_oriented_box(scene, wx_box[0], wx_box[1], yaw_deg, -hw, hw, eave_y + 0.02, eave_y + 0.20 + hh,
                             -hd, hd, "PanelGreyDE", 2.0, skip_bottom=True)
            continue
        add_oriented_box(scene, wx_box[0], wx_box[1], yaw_deg, -hw, hw, eave_y + 0.02, eave_y + 0.20,
                         -hd, hd, "PanelGreyDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, wx_box[0], wx_box[1], yaw_deg, -hw * 0.85, hw * 0.85, eave_y + 0.20, eave_y + 0.20 + hh,
                         -hd * 0.85, hd * 0.85, "GalvSteelDE", 2.0, skip_bottom=True)
        for fsign in (-1, 1):
            c_pt = pt_w(u_off + fsign * hw * 0.42, v_off)
            add_cyl_world(scene, c_pt[0], c_pt[1], eave_y + 0.20 + hh, eave_y + 0.44 + hh, 0.48, "HazardStripeDarkDE", segs=8)


# ==============================================================================
# Exact-shell bespoke flat-roof building (supports arbitrary concave polygons)
# ==============================================================================
def add_bespoke_flat_building(scene, raw_poly, height_m, wall_mat="PanelWhiteDE", band_mat="ConcreteLightDE",
                              band_h=1.1, roof_mat="IndustrialRoofDE", parapet_h=0.68, base_skirt=1.6,
                              box_id="bespoke_bld", min_area=40.0, pad=0.42):
    fp = safe_footprint(scene, raw_poly, min_area=min_area, pad=pad)
    if fp is None:
        return None
    gmin = min(float(scene.ground_y(x, z)) for x, z in fp)
    gmax = max(float(scene.ground_y(x, z)) for x, z in fp)
    y_base = gmin - base_skirt
    eave_y = gmin + float(height_m)
    band_top = min(eave_y - 0.9, gmin + float(band_h))
    parapet_y = eave_y + float(parapet_h)
    n = len(fp)
    frames = []
    for i in range(n):
        p0, p1 = fp[i], fp[(i + 1) % n]
        fr = make_face_frame(p0, p1, y_base, eave_y)
        frames.append(fr)
        nx, nz = fr["nx"], fr["nz"]
        if band_mat:
            add_quad_world(scene, (p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                           (p1[0], band_top, p1[1]), (p0[0], band_top, p0[1]),
                           band_mat, uv_scale=2.6, expected_n=(nx, 0.0, nz))
            add_quad_world(scene, (p0[0], band_top, p0[1]), (p1[0], band_top, p1[1]),
                           (p1[0], eave_y, p1[1]), (p0[0], eave_y, p0[1]),
                           wall_mat, uv_scale=3.0, expected_n=(nx, 0.0, nz))
            add_quad_world(scene, (p0[0], band_top - 0.05, p0[1]), (p1[0], band_top - 0.05, p1[1]),
                           (p1[0], band_top + 0.06, p1[1]), (p0[0], band_top + 0.06, p0[1]),
                           "HazardStripeDarkDE", uv_scale=2.0, expected_n=(nx, 0.0, nz))
        else:
            add_quad_world(scene, (p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                           (p1[0], eave_y, p1[1]), (p0[0], eave_y, p0[1]),
                           wall_mat, uv_scale=3.0, expected_n=(nx, 0.0, nz))

        # Parapet outer face (above eave)
        add_quad_world(scene, (p0[0], eave_y, p0[1]), (p1[0], eave_y, p1[1]),
                       (p1[0], parapet_y, p1[1]), (p0[0], parapet_y, p0[1]),
                       "PanelGreyDE", uv_scale=2.4, expected_n=(nx, 0.0, nz))
        # Parapet coping top (perpendicular strip, slight inward/outward overlap at corners)
        o0 = (p0[0] + nx * 0.10, parapet_y, p0[1] + nz * 0.10)
        o1 = (p1[0] + nx * 0.10, parapet_y, p1[1] + nz * 0.10)
        i0 = (p0[0] - nx * 0.24, parapet_y, p0[1] - nz * 0.24)
        i1 = (p1[0] - nx * 0.24, parapet_y, p1[1] - nz * 0.24)
        add_quad_world(scene, o0, o1, i1, i0, "PanelGreyDE", uv_scale=2.4, expected_n=(0, 1, 0))
        # Inner parapet face (facing inward)
        add_quad_world(scene, i0, i1, (i1[0], eave_y, i1[2]), (i0[0], eave_y, i0[2]),
                       "PanelGreyDE", uv_scale=2.4, expected_n=(-nx, 0.0, -nz))

    # Triangulated flat roof deck flush at eave_y (exact vertex match with wall top -> grounded)
    tris = triangulate_polygon(fp)
    for a, b, c in tris:
        add_tri_world(scene, (a[0], eave_y, a[1]), (b[0], eave_y, b[1]), (c[0], eave_y, c[1]),
                      roof_mat, uv_scale=3.5, expected_n=(0.0, 1.0, 0.0))

    bb = obb_rect_from_poly(fp)
    cx, cz = poly_centroid(fp)
    if bb is not None:
        _, ocx, ocz, length, width, yaw_deg = bb
        scene.register_collision_box(
            box_id=box_id, kind="building", cx=ocx, cz=ocz,
            length=length, width=width, yaw_deg=yaw_deg,
            base_y=gmin - 0.4, height=float(height_m) + float(parapet_h),
            footprint_xz=fp,
        )
    return {
        "fp": fp, "frames": frames, "gmin": gmin, "gmax": gmax, "eave_y": eave_y,
        "parapet_y": parapet_y, "cx": cx, "cz": cz, "area": abs(poly_signed_area(fp)),
        "obb": bb,
    }


def add_canopy_safe(scene, fr, y_bottom, proj, width, depth_thick=0.18, mat="IndustrialRoofDE", u_mid=None, check_asphalt=True):
    """Cantilevered canopy projecting outward from wall face `fr`. Auto-shortens if outer edge hits asphalt below clearance."""
    L = fr["L"]
    u_mid = L * 0.5 if u_mid is None else u_mid
    u0_half = min(width * 0.5, max(0.5, L * 0.42))
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    p0x, p0z = fr["p0"]

    # Check if projections hit asphalt; shorten if needed
    proj_use = proj
    if check_asphalt:
        for try_p in (proj, proj * 0.75, proj * 0.5, proj * 0.3):
            bad = False
            for su in (-u0_half, 0.0, u0_half):
                wx = p0x + ux * (u_mid + su) + nx * (try_p + 0.15)
                wz = p0z + uz * (u_mid + su) + nz * (try_p + 0.15)
                if _covers_asphalt(scene, wx, wz, pad=0.35):
                    bad = True
                    break
            if not bad:
                proj_use = try_p
                break
        else:
            return False

    def pt(u, d, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    va, vb = u_mid - u0_half, u_mid + u0_half
    p_a0 = pt(va, 0.04, y_bottom); p_b0 = pt(vb, 0.04, y_bottom)
    p_a1 = pt(va, proj_use, y_bottom); p_b1 = pt(vb, proj_use, y_bottom)
    p_a0t = pt(va, 0.04, y_bottom + depth_thick); p_b0t = pt(vb, 0.04, y_bottom + depth_thick)
    p_a1t = pt(va, proj_use, y_bottom + depth_thick); p_b1t = pt(vb, proj_use, y_bottom + depth_thick)
    # top, bottom, front, left, right
    add_quad_world(scene, p_a0t, p_b0t, p_b1t, p_a1t, mat, 2.2, expected_n=(0, 1, 0))
    add_quad_world(scene, p_a0, p_a1, p_b1, p_b0, mat, 2.2, expected_n=(0, -1, 0))
    add_quad_world(scene, p_a1, p_a1t, p_b1t, p_b1, mat, 2.2, expected_n=(nx, 0, nz))
    add_quad_world(scene, p_a0, p_a0t, p_a1t, p_a1, mat, 2.2, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, p_b0, p_b1, p_b1t, p_b0t, mat, 2.2, expected_n=(ux, 0, uz))
    # Two thin diagonal tie rods up to wall above canopy
    for su in (-u0_half * 0.72, u0_half * 0.72):
        rod_a = pt(u_mid + su, proj_use * 0.88, y_bottom + depth_thick)
        rod_b = pt(u_mid + su, 0.05, y_bottom + 1.65)
        add_beam_world(scene, rod_a, rod_b, 0.035, "GalvSteelDE", segs=4)
    return True


def add_dock_bays(scene, fr, y_bottom, y_top, u_mid, n_bays=4, bay_w=3.1):
    """Roll-up loading dock doors + bumpers along wall face `fr`."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    pitch = bay_w + 1.6
    u_start = u_mid - pitch * (n_bays - 1) * 0.5

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    door_h = min(3.6, max(2.4, (y_top - y_bottom) * 0.78))
    gy_floor = y_bottom
    for bi in range(n_bays):
        uc = u_start + bi * pitch
        wa, wb = uc - bay_w * 0.5, uc + bay_w * 0.5
        # Dark recessed roll-up door
        add_quad_world(scene, pt(wa, gy_floor + 0.1, 0.04), pt(wb, gy_floor + 0.1, 0.04),
                       pt(wb, gy_floor + door_h, 0.04), pt(wa, gy_floor + door_h, 0.04),
                       "HazardStripeDarkDE", 2.0, expected_n=(nx, 0, nz))
        # Yellow/red header lintel
        add_quad_world(scene, pt(wa - 0.15, gy_floor + door_h, 0.08), pt(wb + 0.15, gy_floor + door_h, 0.08),
                       pt(wb + 0.15, gy_floor + door_h + 0.28, 0.08), pt(wa - 0.15, gy_floor + door_h + 0.28, 0.08),
                       "BayHazardYellowDE", 2.0, expected_n=(nx, 0, nz))
        # Vertical bollards / bumpers at jambs
        for sgn in (-1, 1):
            wp = pt(uc + sgn * (bay_w * 0.5 + 0.32), gy_floor + 0.55, 0.55)
            add_box_world(scene, wp[0] - 0.11, wp[0] + 0.11, wp[1] - 0.7, wp[1] + 0.7, wp[2] - 0.11, wp[2] + 0.11,
                          "BayHazardYellowDE", 1.8, skip_bottom=True)


# ==============================================================================
# Generic LoD2+OSM building (budget-safe, 4-sided 3D windows, exact multi-vert)
# ==============================================================================
def _pick_wall_roof(bld, idx):
    nm = (bld.get("name") or "").strip()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    mat = (bld.get("building_material") or "").lower()
    wall_col = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()

    if "tuev" in nm.lower() or "emv" in nm.lower():
        return "PanelWhiteDE", "flat", "IndustrialRoofDE"
    if "thw" in nm.lower():
        return "PanelGreyDE", "flat", "IndustrialRoofDE"
    if "lidl" in nm.lower():
        return "PanelWhiteDE", "flat", "roof_metal_de"
    if h >= 22.0:
        return "plaster_grey_de", "flat", "roof_metal_de"
    if btype in ("industrial", "manufacture", "garages", "garage", "parking") or area >= 600.0:
        wall = "brick_sand_de" if idx % 3 == 0 else ("plaster_grey_de" if idx % 3 == 1 else "plaster_cream_de")
        return wall, "flat", "IndustrialRoofDE"
    if btype in ("office", "commercial", "retail", "supermarket", "hotel") and h >= 10.0:
        return ("plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"), ("flat" if h >= 15.0 or idx % 2 == 0 else "hip"), "roof_slate_de"
    if "brick" in mat or "red" in wall_col:
        wall = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif "stone" in mat:
        wall = "stone_wall_de"
    else:
        wall = WALL_MATS[idx % len(WALL_MATS)]
    if "flat" in rshp or h < 4.5:
        return wall, "flat", "concrete_conc"
    # Cycle 3: richer terracotta / slate / brown roof variation across residential blocks
    roof_pick = idx % 7
    roof_mat = ("roof_clay_de", "RoofTerracottaWarmDE", "roof_slate_de", "RoofBrownDE",
                "roof_clay_de", "RoofTerracottaWarmDE", "roof_slate_de")[roof_pick]
    if "hip" in rshp and h < 18.0:
        return wall, "hip", (roof_mat if roof_pick < 4 else "roof_clay_de")
    if h_total_small(h) and idx % 5 == 0:
        return wall, "hip", roof_mat
    return wall, "gable", roof_mat


def h_total_small(h):
    return h < 7.5


def add_residential_dormer_and_chimney(scene, fp, eave_y, ridge_y, roof, seed=1):
    """Cycle 3: add gable roof dormer(s) and brick ridge chimney grounded on roof plane."""
    rng = random.Random(seed)
    bb = obb_rect_from_poly(fp)
    if bb is None or roof not in ("gable", "hip"):
        return
    _, ocx, ocz, length, width, yaw_deg = bb
    if length < 8.0 or width < 5.0:
        return
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt_w(u, v):
        return (ocx + u * cu + v * vu, ocz + u * su + v * vv)

    def roof_y_at(u, v):
        # Ridge runs along u at v=0 (MapScene gable: ridge is perpendicular to shortest edge -> along length u)
        # For gable with width w, ridge height is ridge_y at v=0 and eave_y at |v|=width/2.
        # MapScene gable ridge runs along the longer edge! Let's check: ridgeline was along Y (20m) when rect was 20x10 on x=20 -> ridge along longer edge.
        # bb length >= width; ridge runs along u axis.
        half_w = max(1.0, width * 0.5)
        frac = max(0.0, min(1.0, 1.0 - abs(v) / half_w))
        return eave_y + (ridge_y - eave_y) * frac

    # 1) One gable dormer offset slightly off-center along ridge on each side
    for side_sgn in (-1, 1):
        if rng.random() < 0.35:
            continue
        u_d = rng.uniform(-0.26, 0.26) * length
        v_facade = side_sgn * (width * 0.5 - 0.85)
        v_back = side_sgn * (width * 0.12)
        if side_sgn > 0:
            v0, v1 = v_back, v_facade + 0.9
        else:
            v0, v1 = v_facade - 0.9, v_back
        y_lo = roof_y_at(u_d, v_facade) - 0.35
        y_hi = eave_y + (ridge_y - eave_y) * 0.62
        if y_hi <= y_lo + 0.8:
            continue
        dw = rng.uniform(1.25, 1.65)
        u0, u1 = u_d - dw * 0.5, u_d + dw * 0.5
        # Dormer walls (front & sides)
        p_top_f = pt_w(u_d, v_facade + (0.35 if side_sgn > 0 else -0.35))
        # Front gable face
        front_pts = [pt_w(u0, v_facade), pt_w(u1, v_facade), pt_w(u1, v_facade), pt_w(u0, v_facade)]
        c_fr = [pt_w(u0, v_facade), pt_w(u1, v_facade), pt_w(u1, v_facade), pt_w(u0, v_facade)]
        n_f = (side_sgn * vu, 0.0, side_sgn * vv)
        # Front vertical wall panel
        add_quad_world(scene,
                       (pt_w(u0, v_facade)[0], y_lo, pt_w(u0, v_facade)[1]),
                       (pt_w(u1, v_facade)[0], y_lo, pt_w(u1, v_facade)[1]),
                       (pt_w(u1, v_facade)[0], y_hi, pt_w(u1, v_facade)[1]),
                       (pt_w(u0, v_facade)[0], y_hi, pt_w(u0, v_facade)[1]),
                       "plaster_cream_de", 2.4, expected_n=n_f)
        # Side walls
        for su_s, pu in ((-1, u0), (1, u1)):
            add_quad_world(scene,
                           (pt_w(pu, v_facade)[0], y_lo, pt_w(pu, v_facade)[1]),
                           (pt_w(pu, v_back)[0], y_lo, pt_w(pu, v_back)[1]),
                           (pt_w(pu, v_back)[0], y_hi, pt_w(pu, v_back)[1]),
                           (pt_w(pu, v_facade)[0], y_hi, pt_w(pu, v_facade)[1]),
                           "plaster_cream_de", 2.4, expected_n=(su_s * cu, 0.0, su_s * su))
        # Pitched dormer roof (two sloped quads meeting at roof ridge along u)
        ridge_f = pt_w(u_d, v_facade + (0.25 if side_sgn > 0 else -0.25))
        y_rf = y_hi + 0.75
        e_l = pt_w(u0 - 0.15, v_facade + (-0.4 if side_sgn > 0 else 0.4))
        e_r = pt_w(u1 + 0.15, v_facade + (-0.4 if side_sgn > 0 else 0.4))
        rf_a = pt_w(u0, v_facade + (0.15 if side_sgn > 0 else -0.15))
        rf_b = pt_w(u1, v_facade + (0.15 if side_sgn > 0 else -0.15))
        rf_c = pt_w(u0, v_back)
        rf_d = pt_w(u1, v_back)
        # two slope planes from ridge line (rf_a->rf_b at y_rf) down to eave_l/eave_r
        add_quad_world(scene,
                       (rf_a[0], y_rf, rf_a[1]), (rf_b[0], y_rf, rf_b[1]),
                       (e_r[0], y_hi, e_r[1]), (e_l[0], y_hi, e_l[1]),
                       "RoofTerracottaWarmDE", 2.2,
                       expected_n=(n_f[0] * 0.8, 0.6, n_f[2] * 0.8))
        # Dormer window on front
        ww = min(1.05, dw * 0.68)
        wh = min(1.05, max(0.65, (y_hi - y_lo) * 0.68))
        wy0 = y_lo + (y_hi - y_lo) * 0.28
        wx0 = pt_w(u_d, v_facade + side_sgn * 0.04)
        add_box_world(scene, wx0[0] - 0.04, wx0[0] + 0.04, wy0 - 0.06, wy0 + wh + 0.06,
                      wx0[1] - ww * 0.5, wx0[1] + ww * 0.5, "WhiteFrameDE", 2.0, skip_bottom=True)
        g_a = pt_w(u_d - ww * 0.44, v_facade + side_sgn * 0.075)
        g_b = pt_w(u_d + ww * 0.44, v_facade + side_sgn * 0.075)
        add_quad_world(scene, (g_a[0], wy0, g_a[1]), (g_b[0], wy0, g_b[1]),
                       (g_b[0], wy0 + wh, g_b[1]), (g_a[0], wy0 + wh, g_a[1]),
                       "THA7WindowAtlasDE", expected_n=n_f, uv_rect=THA7_UV["win_2pane"])
    # 2) Brick ridge chimney near one end of ridge
    u_ch = rng.choice((-0.30, -0.22, 0.24, 0.31)) * length
    ch_pt = pt_w(u_ch, 0.0)
    y_ch0 = eave_y + (ridge_y - eave_y) * 0.55
    y_ch1 = ridge_y + rng.uniform(0.65, 1.05)
    add_box_world(scene, ch_pt[0] - 0.42, ch_pt[0] + 0.42, y_ch0, y_ch1, ch_pt[1] - 0.42, ch_pt[1] + 0.42, "brick_red_de", 2.0, skip_bottom=True)
    add_box_world(scene, ch_pt[0] - 0.50, ch_pt[0] + 0.50, y_ch1, y_ch1 + 0.14, ch_pt[1] - 0.50, ch_pt[1] + 0.50, "plaster_grey_de", 2.0, skip_bottom=True)


def build_lod2_building(scene, bld, idx, block_id, allow_shop_idx=None, allow_balcony=False, allow_roof_extras=False, allow_entrance=False):
    poly = [(float(p[0]), float(p[1])) for p in bld.get("polygon_world") or []]
    if len(poly) < 3:
        return None
    # Cycle 3: recover tiny sheds (<14 m2) with lowered threshold + edge-trim
    raw_area = abs(poly_signed_area(cleaned_polygon(poly)))
    is_small_recover = (raw_area < 14.0 or idx in SMALL_RECOVER_INDICES)
    if is_small_recover and raw_area < 1.5:
        return None
    min_a = 1.5 if is_small_recover else 14.0
    fp = safe_footprint(scene, poly, min_area=min_a, pad=0.38 if is_small_recover else 0.45, edge_trim=is_small_recover)
    if fp is None:
        return None
    area = abs(poly_signed_area(fp))
    if area < min_a:
        return None
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    if is_small_recover and h_total > 6.0:
        h_total = 3.3  # small garden/tool sheds are single-story
    btype = (bld.get("building_type") or "").lower()
    if is_small_recover:
        wall_mat, roof, roof_mat = ("plaster_grey_de" if idx % 3 == 0 else "brick_sand_de"), "gable", "RoofBrownDE"
    else:
        wall_mat, roof, roof_mat = _pick_wall_roof(bld, idx)
    is_industrial = btype in ("industrial", "manufacture", "garages", "garage", "parking", "warehouse", "hut", "shed")
    # Cycle 6: distinct plaster hue cycle on Frankfurter Strasse residential row houses
    if block_id == "ks036_e3_frankfurter_bahnhof" and not is_small_recover and not is_industrial and len(fp) <= 10 \
            and not (btype in ("retail", "commercial", "supermarket", "hotel", "office")):
        wall_mat = E3_WALLS[idx % len(E3_WALLS)]

    # For complex multi-vertex polygons (>10 verts), use exact-shell flat builder to preserve true LoD2 shape
    if len(fp) > 10:
        wall_m = wall_mat
        roof_m = "IndustrialRoofDE" if roof != "gable" else roof_mat
        sh = add_bespoke_flat_building(
            scene, fp, height_m=max(3.2, h_total - 0.7),
            wall_mat=wall_m, band_mat=None, roof_mat=roof_m,
            parapet_h=0.55, base_skirt=1.6, box_id=f"{block_id}_b{idx:03d}",
            min_area=min_a, pad=0.35 if is_small_recover else 0.42,
        )
        if sh is None:
            return None
        frs = sorted(sh["frames"], key=lambda f: -f["L"])
        floors = max(1, min(3, int(round(max(1.0, (h_total - 1.0)) / 3.2))))
        floor_h = max(2.6, (h_total - 1.0) / floors)
        fm = FRAME_MATS[idx % len(FRAME_MATS)]
        if not (area < 32.0 and (btype in ("garage", "garages", "hut", "roof", "shed") or is_small_recover)):
            for fr in frs[:3]:
                if fr["L"] < 7.0:
                    continue
                nb = max(1, min(4, int(fr["L"] / 9.0)))
                emit_window_grid_on_frame(
                    scene, fr, sh["gmin"], sh["eave_y"],
                    floors=min(floors, 1 if is_industrial else 2), floor_h=floor_h,
                    nb=nb, frame_mat=fm, wall_mat=wall_m, ww_base=min(2.0, fr["L"] * 0.055),
                )
        if allow_roof_extras and area >= 600.0:
            bb = sh["obb"]
            if bb is not None:
                _, ocx, ocz, length, width, yaw_deg = bb
                if length > 26.0 and width > 12.0 and point_in_poly(ocx, ocz, sh["fp"]):
                    add_skylights_and_hvac(scene, ocx, ocz, sh["eave_y"], yaw_deg,
                                           min(length * 0.72, 85.0), min(width * 0.65, 42.0),
                                           n_skylights=2, n_hvac=1, seed=idx * 31 + 7, simple=True)
        return sh

    roof_allowance = 0.45 if is_small_recover else (2.6 if roof in ("gable", "hip") else 0.55)
    if roof == "flat" or is_small_recover:
        floor_h = 3.2 if h_total > 14.0 else 3.0
        floors = max(1, min(10, int(round(max(1.0, (h_total - 1.15)) / floor_h))))
        floor_h = max(2.55, max(2.8, h_total - 1.15) / floors)
    else:
        floor_h = 3.0 if h_total > 8.0 else 2.85
        floors = max(1, min(5, int(round(max(1.0, (h_total - 0.65 - roof_allowance)) / floor_h))))
        floor_h = max(2.55, max(2.6, h_total - 0.65 - roof_allowance) / floors)

    bld_handle = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
        roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
        plinth_h=0.55 if is_small_recover else 0.65, mask=False, collider=True,
        name=f"{block_id}_b{idx:03d}",
    )
    n_edges = len(fp)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    edge_lens = [(i, bld_handle.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    has_shop = False
    _shop_min_area = 100.0 if block_id == "ks036_e3_frankfurter_bahnhof" else 120.0
    if allow_shop_idx is not None and idx == allow_shop_idx and area >= _shop_min_area and floors >= 1 and edge_lens[0][1] >= 8.0:
        shop_name = (bld.get("shop_name") or bld.get("name") or "").strip().upper()
        if not shop_name:
            if block_id == "ks036_e3_frankfurter_bahnhof":
                shop_name = E3_SHOPS[(idx * 3 + 1) % len(E3_SHOPS)]
            else:
                shop_name = SHOP_NAMES[(idx * 3 + 1) % len(SHOP_NAMES)]
        # ASCII filter
        shop_name = "".join(ch for ch in shop_name if 32 <= ord(ch) < 127)
        shop_name = shop_name.replace("'", "").replace("\"", "").replace("\\", "")[:18]
        try:
            # Cycle 3: varied striped shop awning colors per retail front
            awning_palette = [
                (148, 30, 34), (24, 74, 128), (34, 96, 52), (168, 88, 24),
                (92, 34, 68), (42, 48, 58), (156, 44, 30), (28, 88, 96),
            ]
            aw_col = awning_palette[(idx * 5 + 1) % len(awning_palette)] if (idx % 4 != 3) else None
            # Cycle 6: on Frankfurter Strasse the sidewalks are narrow -- skip the 0.98 m fabric awning
            # when the space 1.05 m in front of the main facade is asphalt (road_hits=0).
            if aw_col is not None and block_id == "ks036_e3_frankfurter_bahnhof":
                _mfr = bld_handle.faces[str(main_edge)]
                for _uf in (0.2, 0.5, 0.8):
                    _qx = _mfr["p0"][0] + _mfr["ux"] * (_mfr["L"] * _uf) + _mfr["nx"] * 1.05
                    _qz = _mfr["p0"][1] + _mfr["uz"] * (_mfr["L"] * _uf) + _mfr["nz"] * 1.05
                    if _covers_asphalt(scene, _qx, _qz, pad=0.18):
                        aw_col = None
                        break
            _is_e3_shop = (block_id == "ks036_e3_frankfurter_bahnhof")
            bld_handle.add_shopfront(
                str(main_edge), ground_h=min(3.60 if _is_e3_shop else 3.35, floor_h * (1.14 if _is_e3_shop else 1.05)),
                sign_text=shop_name,
                awning_color=aw_col,
                frame_mat="DarkMetalFrameDE", margin_ratio=0.05 if _is_e3_shop else 0.08,
            )
            has_shop = True
        except Exception:
            has_shop = False

    # 4-sided 3D windows on ALL faces; richer density + Cycle 4 west residential richness
    is_west = block_id.startswith("ks036_w")
    is_frankfurt = (block_id == "ks036_e3_frankfurter_bahnhof") and (not is_industrial) and (not is_small_recover) \
        and 70.0 <= area <= 560.0 and 7.0 <= h_total <= 17.0 and btype not in ("office", "commercial", "retail", "hotel", "warehouse")
    is_res_rich = (is_west and (not is_industrial) and (not is_small_recover) and 45.0 <= area <= 560.0 and h_total <= 20.0) or is_frankfurt
    do_balcony = allow_balcony and floors >= 2 and 155.0 <= area <= 620.0 and not is_industrial and roof in ("gable", "hip", "flat")
    balc_bays = []
    if do_balcony:
        _bays = max(1, int((edge_lens[0][1] - 2.0) / 3.5))
        _bmid = _bays // 2
        balc_bays = [_bmid]
        if is_res_rich and idx % 2 == 0 and _bays >= 4:
            balc_bays = [_bmid - 1, _bmid]
    balc_floors = list(range(1, min(floors, 3)))
    balc_total_bays = (max(balc_bays) + 1) if balc_bays else 1
    ent_ok = False
    ent_uc = 0.0
    main_fr_handle = bld_handle.faces[str(main_edge)]
    for ei in range(n_edges):
        fr = bld_handle.faces[str(ei)]
        L = fr["L"]
        if L < 3.0:
            continue
        is_main = (ei == main_edge)
        if area < 32.0 and btype in ("garage", "garages", "hut", "roof", "shed"):
            continue
        if area < 55.0:
            nb = 1
            n_floors = 1
            ww_base = 1.15
        elif area < 150.0:
            nb = (3 if L >= 10.5 else 2) if is_main else (2 if L >= 8.0 else 1)
            n_floors = min(floors, 3) if is_main else min(floors, 2)
            ww_base = 1.38 if is_main else 1.25
        elif area < 450.0:
            nb = (4 if L >= 14.0 else 3) if is_main else 2
            n_floors = min(floors, 3) if (is_main and not is_industrial) else min(floors, 2)
            ww_base = 1.50 if is_main else 1.35
        else:
            if is_industrial:
                nb = 2 if is_main else 1
                n_floors = 1 if floors <= 3 else 2
                ww_base = 2.0
            else:
                nb = 3 if is_main else 2
                n_floors = min(floors, 2)
                ww_base = 1.55 if is_main else 1.35

        u_off = min(0.9, L * 0.12) if L >= 4.2 else 0.28
        usable = max(0.6, L - 2.0 * u_off)
        max_fit = max(1, int(usable / 2.4))
        # Cycle 4: varied window rhythms on west residential (paired, narrow tall, standard, ribbon)
        w_var = (idx * 7 + ei * 3) % 4
        wide_cap = 0.60
        if is_res_rich:
            if w_var == 0:
                if is_main and nb >= 3:
                    nb -= 1
                ww_base *= 1.18
            elif w_var == 1:
                ww_base *= 0.82
            elif w_var == 3:
                if is_main and area >= 150.0:
                    ww_base *= 1.22
                    wide_cap = 0.72
                else:
                    ww_base *= 0.92
        nb = max(1, min(nb, max_fit))
        ww = min(ww_base, (usable / nb) * wide_cap)
        wh = max(0.85, min(1.55, floor_h - 1.05))
        if is_res_rich:
            if w_var == 0:
                wh = max(0.92, min(1.62, floor_h - 0.98))
            elif w_var == 1:
                wh = max(0.98, min(1.70, floor_h - 0.90))
            elif w_var == 3 and is_main and area >= 150.0:
                wh = max(0.86, min(1.30, floor_h - 1.22))
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        n_fl = min(floors - start_fl, n_floors)
        # Cycle 4: check off-asphalt clearance for a residential entrance bay on main edge
        ent_bay = nb // 2
        if allow_entrance and is_main and (not ent_ok) and is_res_rich and (not has_shop) and area >= 65.0 and roof in ("gable", "hip", "flat") and floors >= 2:
            uc_try = u_off + usable * (ent_bay + 0.5) / nb
            eclear = True
            for dd, lat in ((0.15, -0.75), (0.15, 0.75), (0.55, -0.95), (0.55, 0.95), (0.80, -1.0), (0.80, 1.0), (1.05, -0.95), (1.05, 0.95), (1.22, -0.5), (1.22, 0.5), (1.25, 0.0)):
                qx = fr["p0"][0] + fr["ux"] * (uc_try + lat) + fr["nx"] * dd
                qz = fr["p0"][1] + fr["uz"] * (uc_try + lat) + fr["nz"] * dd
                if _covers_asphalt(scene, qx, qz, pad=0.32) or not (BBOX[0] + 1.2 <= qx <= BBOX[1] - 1.2 and BBOX[2] + 1.2 <= qz <= BBOX[3] - 1.2):
                    eclear = False
                    break
            if eclear:
                ent_ok = True
                ent_uc = uc_try
        for fl in range(start_fl, start_fl + n_fl):
            fl_y0 = bld_handle.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.80
            if wy0 + wh > bld_handle.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.28, bld_handle.eave_y - 0.20 - wh)
            if wy0 + wh <= bld_handle.eave_y - 0.15 and wy0 >= bld_handle.plinth_top_y - 0.15:
                for b in range(nb):
                    uc = u_off + usable * (b + 0.5) / nb
                    if ent_ok and is_main and fl == 0 and b == ent_bay:
                        continue
                    if do_balcony and is_main and fl in balc_floors:
                        in_balc = False
                        for bb in balc_bays:
                            b_uc = (bb + 0.5) * (L / float(balc_total_bays))
                            if abs(uc - b_uc) < 1.32:
                                in_balc = True
                                break
                        if in_balc:
                            continue
                    wkey = THA7_WALL_KEYS[(idx * 7 + ei * 3 + fl * 5 + b) % len(THA7_WALL_KEYS)]
                    emit_fast_window_lite(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                          y_ground_base=bld_handle.y_base + 0.15, uv_rect=THA7_UV[wkey])
                    # Cycle 5: single-quad granite sill on street-facing residential windows
                    if is_res_rich and (is_main or ei == second_edge) and fl <= 2 and wy0 > bld_handle.plinth_top_y - 0.05:
                        add_sill_ledge(scene, fr, uc, wy0, ww)
                    # Cycle 4/5: flanking window shutters on residential facades (west + Frankfurter Strasse)
                    if is_res_rich and fl <= 1 and (idx % 4) != 3 and (is_main or ei == second_edge):
                        s_mat = SHUTTER_MATS[(idx * 5 + ei * 3 + fl) % len(SHUTTER_MATS)]
                        add_shutter_pair(scene, fr, uc, wy0, ww, wh, s_mat)
        # Cycle 4/6: horizontal plaster stringcourse band on larger west residential facades
        # and on all Frankfurter Strasse row houses
        if is_res_rich and is_main and (not has_shop) and area >= 110.0 and ((idx % 3 == 0) or is_frankfurt or (is_west and idx % 5 == 2)):
            by0 = bld_handle.plinth_top_y + floor_h - 0.09
            if by0 + 0.14 < bld_handle.eave_y - 0.10:
                add_face_quad(scene, fr, 0.18, max(0.30, L - 0.18), by0, by0 + 0.14, 0.042, "PlasterCreamWhiteDE")

    # Cycle 7: vertical corner pilaster bands on some west residential main facades
    if is_west and is_res_rich and (not has_shop) and (idx % 4 == 1) and area >= 100.0:
        _fr_m = bld_handle.faces[str(main_edge)]
        _L_m = _fr_m["L"]
        if _L_m >= 7.0:
            _py0 = bld_handle.plinth_top_y
            _py1 = bld_handle.eave_y - 0.12
            if _py1 > _py0 + 0.5:
                for _pu in (0.14, _L_m - 0.54):
                    add_face_quad(scene, _fr_m, _pu, _pu + 0.40, _py0, _py1, 0.045, "PlasterCreamWhiteDE")

    # Cycle 4: grounded residential entrance steps + portal + Vordach
    if ent_ok:
        try:
            add_residential_entrance(scene, main_fr_handle, ent_uc, bld_handle.plinth_top_y)
        except Exception:
            pass

    # Balcony stack on apartment buildings (Cycle 4: chamfered concrete / railings, up to 2 bays)
    if do_balcony:
        try:
            bstyle = "chamfered_concrete" if (idx % 3 != 2) else "metal_railing"
            bdepth = 1.10 if (idx % 2 == 0) else 0.95
            bld_handle.add_balcony_stack(str(main_edge), bay_indices=balc_bays, floors=balc_floors,
                                         depth=bdepth, style=bstyle, parapet_h=1.04, flowers=None)
        except Exception:
            pass

    # Roof details
    if allow_roof_extras and area >= 450.0 and roof == "flat":
        bb = obb_rect_from_poly(fp)
        if bb is not None:
            _, ocx, ocz, length, width, yaw_deg = bb
            add_skylights_and_hvac(scene, ocx, ocz, bld_handle.eave_y + 0.16, yaw_deg,
                                   min(length * 0.74, 80.0), min(width * 0.65, 40.0),
                                   n_skylights=1, n_hvac=1, seed=idx * 41 + 3, simple=True)
    elif area >= 120.0 and btype not in ("garage", "garages", "hut") and roof != "flat":
        c = poly_centroid(fp)
        add_roof_clutter(scene, c[0], c[1], bld_handle.eave_y,
                         roof, area, seed=idx * 97 + 5)
        # Cycle 3: add gable roof dormers & ridge chimney on residential gable/hip houses
        if roof in ("gable", "hip") and 85.0 <= area <= 520.0 and not is_industrial:
            ridge_y = bld_handle.eave_y + float(getattr(bld_handle, "roof_h", 2.4) or 2.4)
            add_residential_dormer_and_chimney(scene, fp, bld_handle.eave_y, ridge_y, roof, seed=idx * 173 + 11)
    return bld_handle


# ==============================================================================
# Bespoke Hero: TUEV Hessen Pruefstelle Kassel (NE_n block)
# ==============================================================================
def add_flat_hero_hall(scene, x0, x1, z0, z1, height_m, wall_mat="PanelWhiteDE", band_mat="TuevBlueDE",
                       roof_mat="IndustrialRoofDE", parapet_h=0.85, band_h=1.15, base_skirt=1.6):
    gmin = min(float(scene.ground_y(x, z)) for x in (x0, x1) for z in (z0, z1))
    gmax = max(float(scene.ground_y(x, z)) for x in (x0, x1) for z in (z0, z1))
    y_base = gmin - base_skirt
    band_top = gmax + band_h
    wall_top = gmin + height_m
    roof_in = wall_top
    faces = [
        ((x0, z1), (x1, z1), (0, 0, 1)),
        ((x1, z1), (x1, z0), (1, 0, 0)),
        ((x1, z0), (x0, z0), (0, 0, -1)),
        ((x0, z0), (x0, z1), (-1, 0, 0)),
    ]
    for a, b, n in faces:
        add_quad_world(scene, (a[0], y_base, a[1]), (b[0], y_base, b[1]), (b[0], band_top, b[1]), (a[0], band_top, a[1]),
                       band_mat, uv_scale=2.6, expected_n=n)
        add_quad_world(scene, (a[0], band_top, a[1]), (b[0], band_top, b[1]), (b[0], wall_top, b[1]), (a[0], wall_top, a[1]),
                       wall_mat, uv_scale=3.2, expected_n=n)
        add_quad_world(scene, (a[0], band_top - 0.04, a[1]), (b[0], band_top - 0.04, b[1]), (b[0], band_top + 0.06, b[1]), (a[0], band_top + 0.06, a[1]),
                       "HazardStripeDarkDE", uv_scale=2.0, expected_n=(n[0] * 1.01, 0.0, n[2] * 1.01))

    add_quad_world(scene, (x0, roof_in, z0), (x1, roof_in, z0), (x1, roof_in, z1), (x0, roof_in, z1),
                   roof_mat, uv_scale=3.5, expected_n=(0, 1, 0))
    pt = roof_in + parapet_h
    th = 0.24
    add_quad_world(scene, (x0, roof_in, z1), (x1, roof_in, z1), (x1, pt, z1), (x0, pt, z1), "PanelGreyDE", 2.5, expected_n=(0, 0, 1))
    add_quad_world(scene, (x1, roof_in, z1), (x1, roof_in, z0), (x1, pt, z0), (x1, pt, z1), "PanelGreyDE", 2.5, expected_n=(1, 0, 0))
    add_quad_world(scene, (x1, roof_in, z0), (x0, roof_in, z0), (x0, pt, z0), (x1, pt, z0), "PanelGreyDE", 2.5, expected_n=(0, 0, -1))
    add_quad_world(scene, (x0, roof_in, z0), (x0, roof_in, z1), (x0, pt, z1), (x0, pt, z0), "PanelGreyDE", 2.5, expected_n=(-1, 0, 0))
    add_quad_world(scene, (x0, pt, z0), (x0, pt, z1), (x1, pt, z1), (x1, pt, z0), "PanelGreyDE", 2.5, expected_n=(0, 1, 0))
    add_quad_world(scene, (x0 + th, roof_in, z1 - th), (x1 - th, roof_in, z1 - th), (x1 - th, pt, z1 - th), (x0 + th, pt, z1 - th), "PanelGreyDE", 2.5, expected_n=(0, 0, -1))
    add_quad_world(scene, (x1 - th, roof_in, z1 - th), (x1 - th, roof_in, z0 + th), (x1 - th, pt, z0 + th), (x1 - th, pt, z1 - th), "PanelGreyDE", 2.5, expected_n=(-1, 0, 0))
    add_quad_world(scene, (x1 - th, roof_in, z0 + th), (x0 + th, roof_in, z0 + th), (x0 + th, pt, z0 + th), (x1 - th, pt, z0 + th), "PanelGreyDE", 2.5, expected_n=(0, 0, 1))
    add_quad_world(scene, (x0 + th, roof_in, z0 + th), (x0 + th, roof_in, z1 - th), (x0 + th, pt, z1 - th), (x0 + th, pt, z0 + th), "PanelGreyDE", 2.5, expected_n=(1, 0, 0))

    mx = 0.5 * (x0 + x1)
    mz = 0.5 * (z0 + z1)
    add_box_world(scene, mx - 2.4, mx + 0.4, roof_in, roof_in + 1.30, mz - 1.3, mz + 1.3, "GalvSteelDE", 1.8)
    add_box_world(scene, mx + 1.6, mx + 3.8, roof_in, roof_in + 1.00, mz - 1.1, mz + 1.1, "PanelGreyDE", 1.8)
    return gmin, gmax, roof_in


def add_glazed_annex(scene, x0, x1, z0, z1, height_m=3.9, glass_mat="GlassDarkBlueDE", roof_mat="IndustrialRoofDE"):
    gmin = min(float(scene.ground_y(x, z)) for x in (x0, x1) for z in (z0, z1))
    base_y = gmin - 1.4
    top_y = gmin + height_m
    add_box_world(scene, x0, x1, base_y, top_y - 0.35, z0, z1, "PanelWhiteDE", 2.8, skip_bottom=True)

    def glaze_face(pa, pb, n, bays):
        dx, dz = pb[0] - pa[0], pb[1] - pa[1]
        if math.hypot(dx, dz) < 0.4:
            return
        off = 0.06
        for k in range(bays):
            t0 = (k + 0.08) / bays
            t1 = (k + 0.92) / bays
            qa = (pa[0] + dx * t0 + n[0] * off, gmin + 0.45, pa[1] + dz * t0 + n[2] * off)
            qb = (pa[0] + dx * t1 + n[0] * off, gmin + 0.45, pa[1] + dz * t1 + n[2] * off)
            qc = (qb[0], top_y - 0.55, qb[2])
            qd = (qa[0], top_y - 0.55, qa[2])
            add_quad_world(scene, qa, qb, qc, qd, glass_mat, uv_scale=1.8, expected_n=n)

    glaze_face((x0, z1), (x1, z1), (0, 0, 1), 2)
    glaze_face((x0, z0), (x0, z1), (-1, 0, 0), 2)
    add_box_world(scene, x0 - 0.22, x1 + 0.22, top_y - 0.35, top_y, z0 - 0.22, z1 + 0.22, roof_mat, 2.5, skip_bottom=True)


def add_tuev_hessen_pruefstelle(scene):
    x0, x1 = 5158.0, 5184.0
    z0, z1 = -4278.0, -4258.0
    hall_h = 8.1
    gmin, gmax, roof_in = add_flat_hero_hall(
        scene, x0, x1, z0, z1, height_m=hall_h,
        wall_mat="PanelWhiteDE", band_mat="TuevBlueDE", roof_mat="IndustrialRoofDE",
        parapet_h=0.88, band_h=1.15, base_skirt=1.6,
    )

    bay_x_centers = [x0 + 4.5, x0 + 13.0, x0 + 21.5]
    bay_w = 3.6
    bay_h = 3.40
    bay_sill = gmax + 0.12
    for bi, bx in enumerate(bay_x_centers):
        add_quad_world(scene, (bx - bay_w * 0.5, bay_sill, z1 + 0.03), (bx + bay_w * 0.5, bay_sill, z1 + 0.03),
                       (bx + bay_w * 0.5, bay_sill + bay_h, z1 + 0.03), (bx - bay_w * 0.5, bay_sill + bay_h, z1 + 0.03),
                       "HazardStripeDarkDE", uv_scale=1.6, expected_n=(0, 0, 1))
        for si in range(3):
            y_slat = bay_sill + 0.50 + si * 0.92
            add_quad_world(scene, (bx - bay_w * 0.46, y_slat, z1 + 0.05), (bx + bay_w * 0.46, y_slat, z1 + 0.05),
                           (bx + bay_w * 0.46, y_slat + 0.06, z1 + 0.05), (bx - bay_w * 0.46, y_slat + 0.06, z1 + 0.05),
                           "PanelGreyDE", uv_scale=1.5, expected_n=(0, 0, 1))
        add_box_world(scene, bx - bay_w * 0.5 - 0.16, bx + bay_w * 0.5 + 0.16,
                      bay_sill + bay_h, bay_sill + bay_h + 0.30,
                      z1 - 0.06, z1 + 0.14, "TuevBlueLightDE", 1.8, skip_bottom=True)
        for sgn in (-1, 1):
            jx = bx + sgn * (bay_w * 0.5 + 0.08)
            add_box_world(scene, jx - 0.08, jx + 0.08,
                          bay_sill, bay_sill + bay_h + 0.30,
                          z1 - 0.06, z1 + 0.14, "TuevBlueLightDE", 1.8, skip_bottom=True)
        sig_mat = ("BaySignRedDE", "BaySignGreenDE", "BaySignGreenDE")[bi]
        add_box_world(scene, bx - 0.44, bx + 0.44, bay_sill + bay_h + 0.42, bay_sill + bay_h + 0.90,
                      z1 - 0.02, z1 + 0.18, "HazardStripeDarkDE", 1.5, skip_bottom=True)
        add_box_world(scene, bx - 0.36, bx + 0.36, bay_sill + bay_h + 0.49, bay_sill + bay_h + 0.83,
                      z1 + 0.16, z1 + 0.21, sig_mat, 1.4, skip_bottom=True)
        for sgn in (-1, 1):
            px, pz = bx + sgn * (bay_w * 0.5 + 0.50), z1 + 0.70
            gy = float(scene.ground_y(px, pz))
            add_cyl_world(scene, px, pz, gy - 0.3, gy + 0.92, 0.09, "BayHazardYellowDE", segs=8)
        y_g = float(scene.ground_y(bx, z1 + 2.6))
        add_box_world(scene, bx - 0.07, bx + 0.07, y_g - 0.04, y_g + 0.025, z1 + 1.2, z1 + 4.4, "BayHazardYellowDE", 1.5, skip_bottom=True)

    cx0, cx1 = x0 + 0.5, x1 - 0.5
    cz0, cz1 = z1 - 0.02, z1 + 5.0
    can_y = gmax + 4.30
    add_box_world(scene, cx0, cx1, can_y, can_y + 0.28, cz0, cz1, "IndustrialRoofDE", 2.2, skip_bottom=False)
    add_box_world(scene, cx0 - 0.06, cx1 + 0.06, can_y - 0.28, can_y + 0.38, cz1 - 0.08, cz1 + 0.08, "TuevBlueDE", 2.0, skip_bottom=True)
    add_box_world(scene, cx0 - 0.08, cx0 + 0.06, can_y - 0.28, can_y + 0.38, cz0, cz1 + 0.08, "TuevBlueDE", 2.0, skip_bottom=True)
    add_box_world(scene, cx1 - 0.06, cx1 + 0.08, can_y - 0.28, can_y + 0.38, cz0, cz1 + 0.08, "TuevBlueDE", 2.0, skip_bottom=True)
    for bx in bay_x_centers:
        px, pz = bx, cz1 - 0.28
        gy = float(scene.ground_y(px, pz))
        add_box_world(scene, px - 0.16, px + 0.16, gy - 0.6, can_y, pz - 0.16, pz + 0.16, "GalvSteelDE", 1.8, skip_bottom=True)

    fascia_y = roof_in - 0.55
    add_fascia_sign(scene, 0.5 * (x0 + x1), fascia_y, z1 + 0.16, 0.0, 1.0, 12.5, 1.45, "SignTuevHessenDE", depth=0.24)
    add_fascia_sign(scene, x1 + 0.16, fascia_y, 0.5 * (z0 + z1), 1.0, 0.0, 10.5, 1.45, "SignTuevHessenDE", depth=0.24)
    add_fascia_sign(scene, 0.5 * (x0 + x1), can_y + 0.04, cz1 + 0.09, 0.0, 1.0, 6.4, 0.72, "SignTuevPruefDE", depth=0.16)

    ax0, ax1 = 5151.2, x0 - 0.03
    az0, az1 = z0 + 2.0, z1 - 2.0
    add_glazed_annex(scene, ax0, ax1, az0, az1, height_m=3.9)
    gy_a = float(scene.ground_y(ax0, 0.5 * (az0 + az1)))
    add_box_world(scene, ax0 - 1.6, ax0 + 0.08, gy_a + 3.05, gy_a + 3.28, az0 + 0.5, az1 - 0.5, "TuevBlueDE", 2.0, skip_bottom=False)
    add_fascia_sign(scene, ax0 - 0.08, gy_a + 2.75, 0.5 * (az0 + az1), -1.0, 0.0, 3.4, 0.58, "SignTuevPruefDE", depth=0.14)

    # Rooftop blue TUEV mast on Pruefstelle hall too
    mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    add_box_world(scene, mx - 0.35, mx + 0.35, roof_in, roof_in + 0.32, mz - 1.5, mz + 1.5, "GalvSteelDE", 1.8, skip_bottom=True)
    add_cyl_world(scene, mx, mz, roof_in + 0.25, roof_in + 5.4, 0.085, "GalvSteelDE", segs=8, cap_top=True)
    add_box_world(scene, mx - 0.12, mx + 0.12, roof_in + 2.9, roof_in + 4.5, mz - 1.8, mz + 1.8, "TuevBlueDE", 1.6, skip_bottom=True)
    add_fascia_sign(scene, mx, roof_in + 3.7, mz + 1.84, 0.0, 1.0, 3.3, 1.15, "SignTuevEmvDE", depth=0.12)
    add_fascia_sign(scene, mx, roof_in + 3.7, mz - 1.84, 0.0, -1.0, 3.3, 1.15, "SignTuevEmvDE", depth=0.12)

    tot_x, tot_z = 5155.0, -4255.5
    if not _covers_asphalt(scene, tot_x, tot_z, pad=0.8):
        gy_t = float(scene.ground_y(tot_x, tot_z))
        add_box_world(scene, tot_x - 0.40, tot_x + 0.40, gy_t - 0.5, gy_t + 2.10, tot_z - 0.22, tot_z + 0.22, "PanelGreyDE", 1.8, skip_bottom=True)
        add_box_world(scene, tot_x - 0.46, tot_x + 0.46, gy_t + 2.10, gy_t + 3.40, tot_z - 0.26, tot_z + 0.26, "TuevBlueDE", 1.8, skip_bottom=True)
        add_fascia_sign(scene, tot_x, gy_t + 2.75, tot_z + 0.28, 0.0, 1.0, 0.92, 0.90, "SignTuevPruefDE", depth=0.08)

    scene.register_collision_box(
        box_id="ks036_tuev_hessen_pruefstelle", kind="building",
        cx=0.5 * (x0 + x1), cz=0.5 * (z0 + z1),
        length=(x1 - x0), width=(z1 - z0), yaw_deg=0.0,
        base_y=gmin - 0.4, height=hall_h + 1.2,
    )


# ==============================================================================
# Bespoke Hero: TUEV EMV Messhalle (5338, -4339) with blue band + roof mast
# ==============================================================================
def add_tuev_emv_messhalle(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=7.15, wall_mat="PanelWhiteDE", band_mat="TuevBlueDE",
        band_h=2.35, roof_mat="IndustrialRoofDE", parapet_h=0.72, base_skirt=1.5,
        box_id="ks036_tuev_emv_messhalle", min_area=40.0, pad=0.35,
    )
    if sh is None:
        return
    fp = sh["fp"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    # Windows row on upper white wall of two longest facades
    fm = "DarkMetalFrameDE"
    for ei, fr in frs[:4]:
        if fr["L"] < 6.0:
            continue
        emit_window_grid_on_frame(scene, fr, gmin + 2.35, eave_y, floors=1, floor_h=2.6, nb=4,
                                  frame_mat=fm, wall_mat="PanelWhiteDE", ww_base=1.55, wh_max=1.25)
        # Blue fascia sign along upper facade
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (fr["L"] * 0.5) + nx * 0.16
        mz = fr["p0"][1] + uz * (fr["L"] * 0.5) + nz * 0.16
        if ei == frs[0][0]:
            add_fascia_sign(scene, mx, eave_y - 0.95, mz, nx, nz, min(12.5, fr["L"] * 0.78), 1.38, "SignTuevEmvDE", depth=0.22)
        elif ei == frs[1][0]:
            add_fascia_sign(scene, mx, eave_y - 0.95, mz, nx, nz, min(10.5, fr["L"] * 0.75), 1.25, "SignTuevHessenDE", depth=0.22)

    # Rooftop blue TUEV emblem mast (grounded on roof -> supported by building)
    cx, cz = sh["cx"], sh["cz"]
    add_box_world(scene, cx - 0.75, cx + 0.75, eave_y, eave_y + 0.34, cz - 0.75, cz + 0.75, "PanelGreyDE", 1.8, skip_bottom=True)
    add_cyl_world(scene, cx, cz, eave_y + 0.30, eave_y + 8.60, 0.17, "GalvSteelDE", segs=8, cap_top=True)
    add_cyl_world(scene, cx, cz, eave_y + 4.8, eave_y + 4.95, 0.28, "TuevBlueDE", segs=10, cap_top=True)
    # Cross-arm & blue TUEV logo frames near top (two perpendicular orientations readable from all sides)
    add_beam_world(scene, (cx - 2.4, eave_y + 7.35, cz), (cx + 2.4, eave_y + 7.35, cz), 0.065, "GalvSteelDE", segs=4)
    add_beam_world(scene, (cx, eave_y + 7.35, cz - 2.4), (cx, eave_y + 7.35, cz + 2.4), 0.065, "GalvSteelDE", segs=4)
    # Large blue mast-sign panels with TUEV HESSEN EMV
    add_box_world(scene, cx - 2.35, cx + 2.35, eave_y + 5.55, eave_y + 6.80, cz - 0.13, cz + 0.13, "TuevBlueDE", 2.0, skip_bottom=True)
    add_fascia_sign(scene, cx, eave_y + 6.18, cz + 0.15, 0.0, 1.0, 4.3, 1.12, "SignTuevEmvDE", depth=0.10)
    add_fascia_sign(scene, cx, eave_y + 6.18, cz - 0.15, 0.0, -1.0, 4.3, 1.12, "SignTuevEmvDE", depth=0.10)
    add_box_world(scene, cx - 0.13, cx + 0.13, eave_y + 5.55, eave_y + 6.80, cz - 2.35, cz + 2.35, "TuevBlueDE", 2.0, skip_bottom=True)
    add_fascia_sign(scene, cx + 0.15, eave_y + 6.18, cz, 1.0, 0.0, 4.3, 1.12, "SignTuevEmvDE", depth=0.10)
    add_fascia_sign(scene, cx - 0.15, eave_y + 6.18, cz, -1.0, 0.0, 4.3, 1.12, "SignTuevEmvDE", depth=0.10)
    # Roof marker beacon + 2 blue vertical LED strips
    add_cyl_world(scene, cx, cz, eave_y + 8.60, eave_y + 9.15, 0.14, "BaySignRedDE", segs=8, cap_top=True)
    for sgn in (-1, 1):
        add_box_world(scene, cx + sgn * 0.92 - 0.10, cx + sgn * 0.92 + 0.10, eave_y + 1.0, eave_y + 7.25, cz - 0.10, cz + 0.10,
                      "TuevBlueLightDE", 1.5, skip_bottom=True)

    # Roof skylights + 2 HVAC units
    add_skylights_and_hvac(scene, cx, cz, eave_y + 0.02, math.degrees(math.atan2(0.95, -0.31)) if False else 18.0,
                           10.0, 6.5, n_skylights=1, n_hvac=2, seed=2191)

    # Forecourt TUEV blue totem pylon + flagpole mast at verified clear spots
    for tx, tz, kind in ((5338.5, -4325.5, "totem"), (5356.5, -4339.5, "flag")):
        if _covers_asphalt(scene, tx, tz, pad=0.9):
            continue
        gy = float(scene.ground_y(tx, tz))
        if kind == "totem":
            add_box_world(scene, tx - 0.42, tx + 0.42, gy - 0.5, gy + 1.85, tz - 0.24, tz + 0.24, "PanelGreyDE", 1.8, skip_bottom=True)
            add_box_world(scene, tx - 0.50, tx + 0.50, gy + 1.85, gy + 3.45, tz - 0.28, tz + 0.28, "TuevBlueDE", 1.8, skip_bottom=True)
            add_fascia_sign(scene, tx, gy + 2.65, tz + 0.30, 0.0, 1.0, 1.0, 1.25, "SignTuevPruefDE", depth=0.08)
            add_fascia_sign(scene, tx, gy + 2.65, tz - 0.30, 0.0, -1.0, 1.0, 1.25, "SignTuevPruefDE", depth=0.08)
        else:
            add_box_world(scene, tx - 0.42, tx + 0.42, gy - 0.4, gy + 0.35, tz - 0.42, tz + 0.42, "concrete_conc", 1.8)
            add_cyl_world(scene, tx, tz, gy - 0.4, gy + 9.6, 0.10, "GalvSteelDE", segs=8, cap_top=True)
            # Twin TUEV blue vertical banner flags on mast
            add_box_world(scene, tx + 0.12, tx + 1.28, gy + 5.4, gy + 8.7, tz - 0.06, tz + 0.06, "TuevBlueDE", 2.0, skip_bottom=True)
            add_fascia_sign(scene, tx + 0.70, gy + 7.05, tz + 0.08, 0.0, 1.0, 1.05, 2.85, "SignTuevHessenDE", depth=0.06)
            add_fascia_sign(scene, tx + 0.70, gy + 7.05, tz - 0.08, 0.0, -1.0, 1.05, 2.85, "SignTuevHessenDE", depth=0.06)


# ==============================================================================
# Bespoke Hero: LIDL supermarket (NE_n block, exact 7-vertex footprint)
# ==============================================================================
def add_lidl_store(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=4.15, wall_mat="PanelWhiteDE", band_mat="LidlBlueDE",
        band_h=1.05, roof_mat="roof_metal_de", parapet_h=0.58, base_skirt=1.5,
        box_id="ks036_lidl_frankfurter", min_area=100.0, pad=0.35,
    )
    if sh is None:
        return
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    # Blue/yellow accent stripe + dark glazed entrance & display windows on top 3 long facades
    for rank, (ei, fr) in enumerate(frs[:3]):
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.16
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.16
        # Big LIDL fascia sign on upper parapet/wall
        sw = min(14.5 if rank == 0 else 10.5, L * 0.62)
        add_fascia_sign(scene, mx, eave_y - 0.42, mz, nx, nz, sw, 1.35, "SignLidlDE", depth=0.24)
        # Yellow/red trim band under sign
        add_box_world(scene, mx - 0.1, mx + 0.1, eave_y - 1.18, eave_y - 1.08, mz - 0.1, mz + 0.1, "LidlYellowDE", 1.5) if False else None
        # Large shop windows + entrance glazing
        nb_w = max(2, int(L / 6.5))
        emit_window_grid_on_frame(scene, fr, gmin, eave_y, floors=1, floor_h=2.4, nb=nb_w,
                                  frame_mat="AluMullionDE", wall_mat="PanelWhiteDE", ww_base=2.15, wh_max=1.75)
        # Cantilevered blue/yellow entrance canopy on longest facade
        if rank == 0:
            add_canopy_safe(scene, fr, gmin + 3.05, 2.2, 8.5, depth_thick=0.22, mat="PanelGreyDE", check_asphalt=True)
            # Entrance door dark glass + blue frame
            u_mid = L * 0.5
            p_a = (fr["p0"][0] + ux * (u_mid - 1.7) + nx * 0.06, gmin + 0.25, fr["p0"][1] + uz * (u_mid - 1.7) + nz * 0.06)
            p_b = (fr["p0"][0] + ux * (u_mid + 1.7) + nx * 0.06, gmin + 0.25, fr["p0"][1] + uz * (u_mid + 1.7) + nz * 0.06)
            add_quad_world(scene, p_a, p_b, (p_b[0], gmin + 2.55, p_b[2]), (p_a[0], gmin + 2.55, p_a[2]),
                           "GlassDarkBlueDE", uv_scale=1.5, expected_n=(nx, 0, nz))
        # Loading dock canopy + 2 roll-up bays on back long facade (rank 2)
        if rank == 2:
            add_canopy_safe(scene, fr, max(gmin + 3.1, eave_y - 1.35), 2.3, 9.0, depth_thick=0.20, mat="IndustrialRoofDE", check_asphalt=True)
            add_dock_bays(scene, fr, gmin, eave_y, L * 0.5, n_bays=2, bay_w=2.9)

    # Rooftop skylights (4) + HVAC units (4) aligned inside roof
    bb = sh["obb"]
    yaw = bb[5] if bb is not None else 32.8
    cx, cz = sh["cx"], sh["cz"]
    add_skylights_and_hvac(scene, cx, cz, eave_y + 0.02, yaw, length_u=26.0, length_v=20.0,
                           n_skylights=4, n_hvac=4, seed=1771)
    # Extra yellow-blue roof ventilation/ridge lantern
    add_oriented_box(scene, cx, cz, yaw, -1.2, 1.2, eave_y + 0.02, eave_y + 0.72, -7.5, 7.5, "LidlBlueDE", 2.0, skip_bottom=True)

    # Freestanding LIDL totem pylon near parking frontage (verified clear)
    tx, tz = 5052.0, -4268.0
    if not _covers_asphalt(scene, tx, tz, pad=0.9):
        gy = float(scene.ground_y(tx, tz))
        add_box_world(scene, tx - 0.55, tx + 0.55, gy - 0.5, gy + 3.20, tz - 0.24, tz + 0.24, "LidlBlueDE", 1.8, skip_bottom=True)
        add_box_world(scene, tx - 0.60, tx + 0.60, gy + 3.20, gy + 4.15, tz - 0.26, tz + 0.26, "LidlYellowDE", 1.8, skip_bottom=True)
        add_fascia_sign(scene, tx, gy + 3.68, tz + 0.29, 0.0, 1.0, 1.15, 0.85, "SignLidlDE", depth=0.09)
        add_fascia_sign(scene, tx, gy + 3.68, tz - 0.29, 0.0, -1.0, 1.15, 0.85, "SignLidlDE", depth=0.09)


# ==============================================================================
# Bespoke Hero: PREMIO REIFEN + AUTOSERVICE (block 6, exact footprint)
# ==============================================================================
def add_premio_reifen(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=9.4, wall_mat="PanelWhiteDE", band_mat="PremioRedDE",
        band_h=1.15, roof_mat="roof_metal_de", parapet_h=0.65, base_skirt=1.6,
        box_id="ks036_premio_reifen", min_area=60.0, pad=0.35,
    )
    if sh is None:
        return
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    for rank, (ei, fr) in enumerate(frs[:4]):
        L = fr["L"]
        if L < 6.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.18
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.18
        if rank < 3:
            sw = min(15.0 if rank == 0 else (11.5 if rank == 1 else 9.5), L * 0.68)
            add_fascia_sign(scene, mx, eave_y - 0.52, mz, nx, nz, sw, 1.42, "SignPremioDE", depth=0.24)
        # Upper office windows row
        emit_window_grid_on_frame(scene, fr, gmin + 2.4, eave_y - 0.3, floors=2, floor_h=3.1,
                                  nb=max(2, int(L / 4.5)), frame_mat="DarkMetalFrameDE",
                                  wall_mat="PanelWhiteDE", ww_base=1.35, wh_max=1.25)
        # Service bay roll-up doors + red canopy on main long facades
        if rank in (0, 1):
            add_dock_bays(scene, fr, gmin + 0.1, eave_y, L * 0.5, n_bays=3 if L > 18 else 2, bay_w=3.0)
            add_canopy_safe(scene, fr, gmin + 3.35, 1.9, min(13.0, L * 0.62), depth_thick=0.20, mat="PremioRedDE", check_asphalt=True)

    # Roof skylights / sawtooth rows + HVAC
    bb = sh["obb"]
    yaw = bb[5] if bb is not None else 27.4
    cx, cz = sh["cx"], sh["cz"]
    add_skylights_and_hvac(scene, cx, cz, eave_y + 0.02, yaw, length_u=20.0, length_v=13.0,
                           n_skylights=3, n_hvac=2, seed=3251)

    # Forecourt totem pylon (verified clear)
    tx, tz = 5073.5, -4462.5
    if not _covers_asphalt(scene, tx, tz, pad=0.9):
        gy = float(scene.ground_y(tx, tz))
        add_box_world(scene, tx - 0.14, tx + 0.14, gy - 0.45, gy + 3.45, tz - 0.14, tz + 0.14, "GalvSteelDE", 1.8, skip_bottom=True)
        add_box_world(scene, tx - 0.62, tx + 0.62, gy + 3.45, gy + 4.95, tz - 0.20, tz + 0.20, "PremioRedDE", 1.8, skip_bottom=True)
        add_fascia_sign(scene, tx, gy + 4.18, tz + 0.23, 0.0, 1.0, 1.18, 1.38, "SignPremioDE", depth=0.08)
        add_fascia_sign(scene, tx, gy + 4.18, tz - 0.23, 0.0, -1.0, 1.18, 1.38, "SignPremioDE", depth=0.08)


# ==============================================================================
# Bespoke Hero: Verlag Dierichs / HNA Presse + Druckzentrum (block 6)
# ==============================================================================
def add_hna_verlag_dierichs(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=10.1, wall_mat="brick_sand_de", band_mat="ConcreteLightDE",
        band_h=1.25, roof_mat="IndustrialRoofDE", parapet_h=0.72, base_skirt=1.9,
        box_id="ks036_hna_verlag_dierichs", min_area=1500.0, pad=0.42,
    )
    if sh is None:
        return
    fp = sh["fp"]
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    # Big HNA PRESSE + DRUCK fascia signs on top 3 facades
    signed = 0
    for rank, (ei, fr) in enumerate(frs[:4]):
        L = fr["L"]
        if L < 16.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.20
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.20
        if signed < 3 and L >= 32.0:
            sw = min(24.0 if signed == 0 else (19.0 if signed == 1 else 15.0), L * 0.42)
            add_fascia_sign(scene, mx, eave_y - 1.05, mz, nx, nz, sw, 1.72, "SignHnaVerlagDE", depth=0.28)
            add_canopy_safe(scene, fr, eave_y - 2.05, 0.22, sw + 1.2, depth_thick=0.55, mat="HnaBlueDE", u_mid=L * 0.5, check_asphalt=False)
            signed += 1
        emit_window_grid_on_frame(scene, fr, gmin + 1.3, eave_y - 0.3, floors=1, floor_h=5.4,
                                  nb=max(2, min(5, int(L / 10.0))), frame_mat="DarkMetalFrameDE",
                                  wall_mat="brick_sand_de", ww_base=2.6, wh_max=1.50)
        if rank < 2 and L >= 28.0:
            n_bays = min(5, max(2, int(L / 18.0)))
            add_dock_bays(scene, fr, gmin + 0.2, eave_y, L * 0.5, n_bays=n_bays, bay_w=3.2)
            add_canopy_safe(scene, fr, max(gmin + 4.6, eave_y - 3.0), 3.1, min(L * 0.74, 52.0),
                            depth_thick=0.24, mat="IndustrialRoofDE", u_mid=L * 0.5, check_asphalt=True)

    # Sawtooth roof skylights strictly inside roof polygon + HVAC clusters
    fp = sh["fp"]
    cx, cz = sh["cx"], sh["cz"]
    placed_sky = 0
    for gx in range(5086, 5296, 26):
        if placed_sky >= 6:
            break
        for gz in range(-4824, -4680, 28):
            if placed_sky >= 6:
                break
            sx, sz = float(gx), float(gz)
            if not point_in_poly(sx, sz, fp):
                continue
            corners = [(sx + a * 6.5 * 0.970 + b * 1.2 * -0.242, sz + a * 6.5 * 0.242 + b * 1.2 * 0.970)
                       for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if not all(point_in_poly(p[0], p[1], fp) for p in corners):
                continue
            add_oriented_box(scene, sx, sz, 14.0, -6.5, 6.5, eave_y + 0.02, eave_y + 0.36,
                             -1.2, 1.2, "AluMullionDE", 2.0, skip_bottom=True)
            add_oriented_box(scene, sx, sz, 14.0, -6.25, 6.25, eave_y + 0.36, eave_y + 0.52,
                             -0.95, 0.95, "GlassSkyDE", 2.4, skip_bottom=True)
            placed_sky += 1

    placed_hvac = 0
    for gx, gz in ((5140, -4720), (5210, -4755), (5265, -4730), (5235, -4800)):
        if placed_hvac >= 4:
            break
        if not point_in_poly(gx, gz, fp):
            continue
        add_oriented_box(scene, float(gx), float(gz), 14.0, -2.4, 2.4, eave_y + 0.02, eave_y + 0.22,
                         -1.6, 1.6, "PanelGreyDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, float(gx), float(gz), 14.0, -2.1, 2.1, eave_y + 0.22, eave_y + 1.55,
                         -1.3, 1.3, "GalvSteelDE", 2.0, skip_bottom=True)
        placed_hvac += 1

    # Glazed editorial entrance canopy on north-west facade (long 67m edge)
    for ei, fr in frs[:4]:
        if abs(fr["L"] - 67.2) < 8.0:
            add_canopy_safe(scene, fr, gmin + 3.7, 2.4, 7.5, depth_thick=0.20, mat="HnaBlueDE", u_mid=fr["L"] * 0.45, check_asphalt=True)
            break


# ==============================================================================
# Bespoke Hero: PreMotel (16.3 m hotel block, block 6) & THW Ortsverband
# ==============================================================================
def add_premotel(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=15.0, wall_mat="plaster_warm_de", band_mat="PremioRedDE",
        band_h=1.2, roof_mat="roof_metal_de", parapet_h=0.70, base_skirt=1.9,
        box_id="ks036_premotel", min_area=500.0, pad=0.38,
    )
    if sh is None:
        return
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    for rank, (ei, fr) in enumerate(frs[:4]):
        L = fr["L"]
        if L < 8.0:
            continue
        nb = max(2, min(8, int(L / 4.2)))
        emit_window_grid_on_frame(scene, fr, gmin + 1.3, eave_y - 0.4, floors=4, floor_h=3.25,
                                  nb=nb, frame_mat="DarkMetalFrameDE" if rank % 2 else "WhiteFrameDE",
                                  wall_mat="plaster_warm_de", ww_base=1.35, wh_max=1.45)
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.18
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.18
        if rank == 0:
            add_fascia_sign(scene, mx, eave_y - 0.55, mz, nx, nz, min(12.0, L * 0.26), 1.45, "SignPreMotelDE", depth=0.24)
        elif rank == 1:
            add_fascia_sign(scene, mx, eave_y - 0.55, mz, nx, nz, min(8.0, L * 0.35), 1.25, "SignPreMotelDE", depth=0.22)
            add_canopy_safe(scene, fr, gmin + 3.5, 2.2, min(7.5, L * 0.45), depth_thick=0.20, mat="PanelGreyDE", check_asphalt=True)
    bb = sh["obb"]
    yaw = bb[5] if bb is not None else 62.3
    add_skylights_and_hvac(scene, sh["cx"], sh["cz"], eave_y + 0.02, yaw, length_u=28.0, length_v=18.0,
                           n_skylights=2, n_hvac=2, seed=2461)


def add_thw_haus(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=10.0, wall_mat="PanelGreyDE", band_mat="TuevBlueDE",
        band_h=1.45, roof_mat="IndustrialRoofDE", parapet_h=0.68, base_skirt=1.6,
        box_id="ks036_thw_kassel", min_area=100.0, pad=0.35,
    )
    if sh is None:
        return
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    for rank, (ei, fr) in enumerate(frs[:4]):
        L = fr["L"]
        if L < 8.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.18
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.18
        if rank < 2:
            add_fascia_sign(scene, mx, eave_y - 0.65, mz, nx, nz, min(13.5, L * 0.48), 1.45, "SignThwDE", depth=0.24)
        emit_window_grid_on_frame(scene, fr, gmin + 1.5, eave_y - 0.3, floors=2, floor_h=3.7,
                                  nb=max(2, int(L / 6.0)), frame_mat="DarkMetalFrameDE",
                                  wall_mat="PanelGreyDE", ww_base=1.9, wh_max=1.25)
        if rank == 0:
            add_dock_bays(scene, fr, gmin + 0.2, eave_y, L * 0.5, n_bays=3, bay_w=3.2)
            add_canopy_safe(scene, fr, max(gmin + 4.2, eave_y - 2.8), 2.5, min(14.0, L * 0.65),
                            depth_thick=0.22, mat="IndustrialRoofDE", check_asphalt=True)
    add_skylights_and_hvac(scene, sh["cx"], sh["cz"], eave_y + 0.02, 61.0, length_u=26.0, length_v=10.0,
                           n_skylights=2, n_hvac=2, seed=1801)


# ==============================================================================
# Bespoke Hero (Cycle 3): 25.6m Office Slab "BUEROHAUS KASSEL" (gi=225, 5351,-4374)
# ==============================================================================
def add_office_slab_25m(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    # Wait: gi=225 had raw_hit at 5351,-4374 with safe_fp factor 0.79. Let's use safe_footprint with edge_trim fallback
    fp = safe_footprint(scene, raw, min_area=200.0, pad=0.35, edge_trim=True)
    if fp is None:
        return
    sh = add_bespoke_flat_building(
        scene, fp, height_m=24.8, wall_mat="ConcreteLightDE", band_mat="plaster_grey_de",
        band_h=4.2, roof_mat="roof_slate_de", parapet_h=0.85, base_skirt=2.0,
        box_id="ks036_buerohaus_25m", min_area=200.0, pad=0.35,
    )
    if sh is None:
        return
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    for rank, (ei, fr) in enumerate(frs[:4]):
        L = fr["L"]
        if L < 10.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.18
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.18
        # 7 floors of crisp office ribbon windows + vertical stone pilasters
        nb = max(3, min(7, int(L / 5.0)))
        emit_window_grid_on_frame(scene, fr, gmin + 3.6, eave_y - 0.8, floors=7, floor_h=2.95,
                                  nb=nb, frame_mat="DarkMetalFrameDE", wall_mat="ConcreteLightDE",
                                  ww_base=1.85, wh_max=1.60)
        # Ground floor glazed lobby
        emit_window_grid_on_frame(scene, fr, gmin + 0.2, gmin + 4.2, floors=1, floor_h=3.8,
                                  nb=max(2, nb - 1), frame_mat="AluMullionDE",
                                  wall_mat="plaster_grey_de", ww_base=2.25, wh_max=2.65)
        # Horizontal floor-slab concrete bands between floors (architectural 1970s/80s office slab look)
        for fl in range(2, 8):
            fy = gmin + 3.6 + (fl - 1) * 2.95 - 0.15
            if fy > eave_y - 1.0:
                continue
            p0 = (fr["p0"][0] + nx * 0.08, fy, fr["p0"][1] + nz * 0.08)
            p1 = (fr["p0"][0] + ux * L + nx * 0.08, fy, fr["p0"][1] + uz * L + nz * 0.08)
            add_quad_world(scene, p0, p1, (p1[0], fy + 0.24, p1[2]), (p0[0], fy + 0.24, p0[2]),
                           "plaster_grey_de", 2.4, expected_n=(nx, 0, nz))
        if rank < 2:
            add_fascia_sign(scene, mx, eave_y - 1.45, mz, nx, nz, min(11.5, L * 0.42), 1.35,
                            "SignOfficeSlabDE", depth=0.22)
        if rank == 0:
            # Entrance canopy on main front
            add_canopy_safe(scene, fr, gmin + 3.55, 2.0, min(8.5, L * 0.35), depth_thick=0.22,
                            mat="HnaBlueDE", check_asphalt=True)
    # Roof parapet mechanical penthouse + HVAC + antenna mast
    cx, cz = sh["cx"], sh["cz"]
    bb = sh["obb"]
    yaw = bb[5] if bb is not None else 15.0
    add_oriented_box(scene, cx, cz, yaw, -4.5, 4.5, eave_y + 0.02, eave_y + 2.45, -3.2, 3.2,
                     "PanelGreyDE", 2.2, skip_bottom=True)
    add_skylights_and_hvac(scene, cx, cz, eave_y + 0.02, yaw, 16.0, 12.0, n_skylights=2, n_hvac=1, seed=2251)
    add_cyl_world(scene, cx + 2.2, cz - 1.8, eave_y + 2.4, eave_y + 5.6, 0.07, "GalvSteelDE", segs=6, cap_top=True)


# ==============================================================================
# Bespoke Hero (Cycle 3): REIFEN OCHS (gi=336, 5285,-4542)
# ==============================================================================
def add_reifen_ochs(scene, bld):
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    sh = add_bespoke_flat_building(
        scene, raw, height_m=6.2, wall_mat="PanelWhiteDE", band_mat="BayHazardYellowDE",
        band_h=1.05, roof_mat="IndustrialRoofDE", parapet_h=0.55, base_skirt=1.5,
        box_id="ks036_reifen_ochs", min_area=150.0, pad=0.35,
    )
    if sh is None:
        return
    eave_y = sh["eave_y"]
    gmin = sh["gmin"]
    frs = sorted(enumerate(sh["frames"]), key=lambda t: -t[1]["L"])
    for rank, (ei, fr) in enumerate(frs[:4]):
        L = fr["L"]
        if L < 6.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        mx = fr["p0"][0] + ux * (L * 0.5) + nx * 0.18
        mz = fr["p0"][1] + uz * (L * 0.5) + nz * 0.18
        if rank < 3:
            add_fascia_sign(scene, mx, eave_y - 0.15, mz, nx, nz, min(11.5 if rank == 0 else 8.5, L * 0.72),
                            1.42, "SignReifenOchsDE", depth=0.22)
        emit_window_grid_on_frame(scene, fr, gmin + 0.75, eave_y - 0.35, floors=1, floor_h=4.4,
                                  nb=max(2, int(L / 4.6)), frame_mat="DarkMetalFrameDE",
                                  wall_mat="PanelWhiteDE", ww_base=2.15, wh_max=2.45)
        if rank == 0:
            add_dock_bays(scene, fr, gmin + 0.15, eave_y, L * 0.5, n_bays=3, bay_w=3.0)
            add_canopy_safe(scene, fr, gmin + 3.45, 1.8, min(11.0, L * 0.68), depth_thick=0.20,
                            mat="BayHazardYellowDE", check_asphalt=True)
    # Roof skylights / HVAC
    bb = sh["obb"]
    yaw = bb[5] if bb is not None else -39.0
    add_skylights_and_hvac(scene, sh["cx"], sh["cz"], eave_y + 0.02, yaw, 12.0, 8.5,
                           n_skylights=2, n_hvac=1, seed=3361)
    # Forecourt totem pylon near verified flat clear spot (5275,-4548)
    tx, tz = 5275.0, -4548.0
    if not _covers_asphalt(scene, tx, tz, pad=0.65):
        gy = float(scene.ground_y(tx, tz))
        add_box_world(scene, tx - 0.12, tx + 0.12, gy - 0.4, gy + 3.65, tz - 0.12, tz + 0.12, "GalvSteelDE", 1.8, skip_bottom=True)
        add_box_world(scene, tx - 0.56, tx + 0.56, gy + 3.65, gy + 5.05, tz - 0.18, tz + 0.18, "BayHazardYellowDE", 1.8, skip_bottom=True)
        add_fascia_sign(scene, tx, gy + 4.35, tz + 0.21, 0.0, 1.0, 1.08, 1.32, "SignReifenOchsDE", depth=0.08)
        add_fascia_sign(scene, tx, gy + 4.35, tz - 0.21, 0.0, -1.0, 1.08, 1.32, "SignReifenOchsDE", depth=0.08)


# ==============================================================================
# Bespoke Hero (Cycle 4): Carwash Canopy gi=364 (5085.7,-4531.5) roof-only on off-asphalt piers
# ==============================================================================
def add_carwash_tunnel_portal(scene, pt, yaw, cu, su, y_bot=164.80):
    """Cycle 6: blue wash-tunnel entry gantry at the SW end (u=-6.05) of the carwash canopy.
    The drive-through lane (asphalt, v=-2.2..+1.6) stays completely clear: the two blue pylons
    stand on the off-asphalt NW strip (v=+2.12) and SE apron (v=-2.62), carrying a blue header
    gantry with AUTO WASCH fascia signs on both faces; two blue foam-brush columns flank the
    lane and an overhead wrap brush hangs just under the canopy soffit (underside >5.25 m above road)."""
    f = scene.fsb
    u_p = -6.05
    v_nw, v_se = 2.12, -2.62
    # clearance gates on the two off-asphalt pylon spots
    for v_s in (v_nw, v_se):
        px, pz = pt(u_p, v_s)
        if f.has_asphalt_pad(px, pz, pad=0.22):
            return
    y_top_p = y_bot + 0.12
    # blue pylons + hazard kick plates
    for v_s in (v_nw, v_se):
        px, pz = pt(u_p, v_s)
        gy = float(scene.ground_y(px, pz))
        add_oriented_box(scene, px, pz, yaw, -0.22, 0.22, gy - 0.35, gy + 0.46, -0.22, 0.22, "BayHazardYellowDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, px, pz, yaw, -0.17, 0.17, gy + 0.40, y_top_p, -0.17, 0.17, "KvgBlueDE", 2.0, skip_bottom=False)
        add_oriented_box(scene, px, pz, yaw, -0.21, 0.21, gy + 1.00, gy + 1.16, -0.21, 0.21, "AluMullionDE", 2.0, skip_bottom=True)
    # header gantry across both pylons (bottom 5.6 m above road)
    v_mid = 0.5 * (v_nw + v_se)
    pcx, pcz = pt(u_p, v_mid)
    add_oriented_box(scene, pcx, pcz, yaw, -0.22, 0.22, y_bot + 0.02, y_bot + 0.74, v_se - 0.02, v_nw + 0.02, "KvgBlueDE", 2.0, skip_bottom=False)
    add_oriented_box(scene, pcx, pcz, yaw, -0.25, 0.25, y_bot + 0.74, y_bot + 0.82, v_se - 0.04, v_nw + 0.04, "GalvSteelDE", 2.0, skip_bottom=True)
    # AUTO WASCH fascia on both faces of the gantry header
    qa = pt(u_p - 0.24, v_mid)
    add_fascia_sign(scene, qa[0], y_bot + 0.38, qa[1], -cu, -su, 3.5, 0.58, "SignCarwashDE", depth=0.05)
    qb = pt(u_p + 0.24, v_mid)
    add_fascia_sign(scene, qb[0], y_bot + 0.38, qb[1], cu, su, 3.5, 0.58, "SignCarwashDE", depth=0.05)
    # blue foam-brush columns flanking the lane (off-asphalt edges)
    for v_b in (1.94, -2.64):
        bx, bz = pt(u_p + 0.72, v_b)
        if f.has_asphalt_pad(bx, bz, pad=0.10):
            continue
        gyb = float(scene.ground_y(bx, bz))
        add_cyl_world(scene, bx, bz, gyb - 0.20, gyb + 0.12, 0.14, "GalvSteelDE", segs=6, cap_top=True)
        add_cyl_world(scene, bx, bz, gyb + 0.08, gyb + 2.70, 0.28, "VacStationBlueDE", segs=8, cap_top=True)
        add_cyl_world(scene, bx, bz, gyb + 2.70, gyb + 2.84, 0.10, "GalvSteelDE", segs=6, cap_top=True)
    # overhead blue wrap brush just under the canopy soffit (>5.4 m above road)
    wa = pt(u_p + 0.60, -1.35)
    wb = pt(u_p + 0.60, 1.35)
    add_beam_world(scene, (wa[0], y_bot - 0.06, wa[1]), (wb[0], y_bot - 0.06, wb[1]), 0.14, "VacStationBlueDE", segs=8)


def add_carwash_canopy_gi364(scene):
    """Recovered carwash canopy (gi=364 roof, 44 m2, OBB 9.87 x 4.46 m, yaw 29.97 deg) as an
    elevated steel/glass roof canopy at Y>=164.80 (>5.5 m above all asphalt below) carried
    on 5 grounded off-asphalt concrete/steel piers along the NW clear strip (road_hits=0, levitation=0)."""
    cx, cz, yaw = 5085.63, -4531.40, 29.97
    r = math.radians(yaw)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    y_bot = 164.80

    def pt(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    f = scene.fsb
    # 5 off-asphalt NW piers along v=+2.05
    for u_p in (-4.2, -2.1, 0.0, 2.1, 4.2):
        px, pz = pt(u_p, 2.05)
        if f.has_asphalt_pad(px, pz, pad=0.18):
            continue
        gy = float(scene.ground_y(px, pz))
        add_cyl_world(scene, px, pz, gy - 0.50, gy + 0.55, 0.21, "concrete_conc", segs=8, cap_top=True)
        add_cyl_world(scene, px, pz, gy + 0.45, y_bot + 0.22, 0.135, "GalvSteelDE", segs=8, cap_top=True)

    # Dark steel soffit slab + glass canopy deck
    add_oriented_box(scene, cx, cz, yaw, -4.98, 4.98, y_bot, y_bot + 0.20, -2.26, 2.26, "plinth_dark_de", 2.6, skip_bottom=False)
    add_oriented_box(scene, cx, cz, yaw, -4.88, 4.88, y_bot + 0.20, y_bot + 0.28, -2.16, 2.16, "GlassSkyDE", 2.4, skip_bottom=True)
    # Steel perimeter fascia beams & roof ribs at y_bot + 0.30
    y_rim = y_bot + 0.30
    for v_s in (-2.24, 2.24):
        pa = pt(-5.02, v_s)
        pb = pt(5.02, v_s)
        add_beam_world(scene, (pa[0], y_rim, pa[1]), (pb[0], y_rim, pb[1]), 0.075, "GalvSteelDE", segs=4)
    for u_s in (-5.0, 5.0):
        pa = pt(u_s, -2.26)
        pb = pt(u_s, 2.26)
        add_beam_world(scene, (pa[0], y_rim, pa[1]), (pb[0], y_rim, pb[1]), 0.075, "GalvSteelDE", segs=4)
    for v_r in (-1.62, -0.54, 0.54, 1.62):
        pa = pt(-4.96, v_r)
        pb = pt(4.96, v_r)
        add_beam_world(scene, (pa[0], y_rim + 0.04, pa[1]), (pb[0], y_rim + 0.04, pb[1]), 0.045, "AluMullionDE", segs=4)
    for u_r in (-3.6, -1.8, 0.0, 1.8, 3.6):
        pa = pt(u_r, -2.2)
        pb = pt(u_r, 2.2)
        add_beam_world(scene, (pa[0], y_rim + 0.06, pa[1]), (pb[0], y_rim + 0.06, pb[1]), 0.035, "AluMullionDE", segs=4)
    # Blue brand trim bands along SE (-v) and NW (+v) eaves
    add_oriented_box(scene, cx, cz, yaw, -5.0, 5.0, y_bot + 0.04, y_bot + 0.24, -2.34, -2.25, "KvgBlueDE", 2.2, skip_bottom=True)
    add_oriented_box(scene, cx, cz, yaw, -5.0, 5.0, y_bot + 0.04, y_bot + 0.24, 2.25, 2.34, "KvgBlueDE", 2.2, skip_bottom=True)
    # Illuminated fascia signs on long SE edge (facing street) and SW short end
    sx, sz = pt(0.0, -2.34)
    add_fascia_sign(scene, sx, y_bot + 0.46, sz, su, -cu, 6.2, 0.80, "SignCarwashDE", depth=0.10)
    ex, ez = pt(-5.02, 0.0)
    add_fascia_sign(scene, ex, y_bot + 0.46, ez, -cu, -su, 3.4, 0.72, "SignCarwashDE", depth=0.10)

    # Cycle 5: profiled galvanized pier capitals under the soffit
    for u_p in (-4.2, -2.1, 0.0, 2.1, 4.2):
        px, pz = pt(u_p, 2.05)
        if f.has_asphalt_pad(px, pz, pad=0.18):
            continue
        add_cyl_world(scene, px, pz, y_bot - 0.74, y_bot - 0.52, 0.188, "GalvSteelDE", segs=8, cap_top=True)
        add_oriented_box(scene, px, pz, yaw, -0.20, 0.20, y_bot - 0.56, y_bot - 0.22, -0.20, 0.20, "GalvSteelDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, px, pz, yaw, -0.29, 0.29, y_bot - 0.26, y_bot + 0.20, -0.29, 0.29, "GalvSteelDE", 2.0, skip_bottom=True)

    # Cycle 6: vacuum stations moved to the open SE apron (the old NW v=2.72 strip sat inside
    # building gi=329); 4 pedestals flanking the forecourt, grounded + off-asphalt.
    for u_v, v_v, vyaw in ((-5.6, -2.95, 150.0), (-3.1, -2.95, 150.0), (3.1, -2.95, 210.0), (5.6, -2.95, 210.0)):
        vx, vz = pt(u_v, v_v)
        if f.has_asphalt_pad(vx, vz, pad=0.25):
            continue
        gyv = float(scene.ground_y(vx, vz))
        add_cyl_world(scene, vx, vz, gyv - 0.30, gyv + 0.12, 0.16, "concrete_conc", segs=6, cap_top=True)
        add_oriented_box(scene, vx, vz, vyaw, -0.20, 0.20, gyv + 0.06, gyv + 1.45, -0.15, 0.15, "GalvSteelDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, vx, vz, vyaw, -0.17, 0.17, gyv + 1.22, gyv + 1.58, -0.18, 0.18, "VacStationBlueDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, vx, vz, vyaw, -0.12, 0.12, gyv + 1.50, gyv + 1.62, -0.12, 0.12, "HazardStripeDarkDE", 2.0, skip_bottom=True)
        add_beam_world(scene, (vx, gyv + 1.38, vz), (vx - 0.55 * cu, gyv + 1.06, vz - 0.55 * su), 0.028, "GalvSteelDE", segs=4)

    # Cycle 5: flush LED strips on the soffit underside
    for v_l in (-1.25, 1.25):
        pa = pt(-4.4, v_l)
        pb = pt(4.4, v_l)
        add_beam_world(scene, (pa[0], y_bot - 0.03, pa[1]), (pb[0], y_bot - 0.03, pb[1]), 0.055, "LampStripWarmDE", segs=4)

    # Cycle 5: hanging bay-divider frames under the soffit (kept > 5.2 m above the asphalt)
    for u_d in (-1.05, 1.05):
        pa = pt(u_d, -2.05)
        pb = pt(u_d, 1.85)
        add_beam_world(scene, (pa[0], y_bot - 0.26, pa[1]), (pb[0], y_bot - 0.26, pb[1]), 0.045, "GalvSteelDE", segs=4)
        for v_h in (-2.0, -1.1, -0.2, 0.7, 1.55, 1.82):
            ph = pt(u_d, v_h)
            add_beam_world(scene, (ph[0], y_bot - 0.02, ph[1]), (ph[0], y_bot - 0.27, ph[1]), 0.030, "HazardStripeDarkDE", segs=4)

    # Cycle 6: blue wash-tunnel entry portal on the SW apron end
    add_carwash_tunnel_portal(scene, pt, yaw, cu, su, y_bot=y_bot)

    # Cycle 7: painted apron directional arrows (entering the drive-through lane) + bay numbers
    for (u_a, v_a) in ((-7.9, 0.10), (-2.9, 0.35), (1.9, 0.20)):
        ax, az = pt(u_a, v_a)
        if f.has_asphalt(ax, az):
            add_rm_arrow(scene, ax, az, dir_deg=yaw, length=3.3, head_w=0.80, shaft_w=0.24, mat="RM_ZebraWhiteDE")
    for (u_n, bmat) in ((-1.05, "SignBay1DE"), (1.05, "SignBay2DE")):
        pn = pt(u_n, -0.55)
        add_fascia_sign(scene, pn[0], y_bot - 0.06, pn[1], -vu, -vv, 1.05, 0.30, bmat, depth=0.04)
        pn2 = pt(u_n, -0.47)
        add_fascia_sign(scene, pn2[0], y_bot - 0.06, pn2[1], vu, vv, 1.05, 0.30, bmat, depth=0.04)


# ==============================================================================
# Cycle 3: Recovered Bowtie Road-Clipped Buildings (gi=187 & gi=333) as clean lobes
# ==============================================================================
GI187_NORTH_LOBE = [(5252.6, -4511.4), (5258.8, -4511.4), (5260.8, -4513.6), (5262.3, -4516.5),
                    (5263.2, -4517.7), (5244.8, -4517.7), (5245.5, -4516.0), (5249.2, -4513.4)]
GI187_SOUTH_LOBE = [(5241.16, -4539.08), (5241.66, -4540.08), (5244.16, -4542.58), (5244.66, -4542.58),
                    (5245.66, -4542.08), (5263.16, -4529.58), (5269.16, -4525.08), (5269.66, -4524.58),
                    (5259.16, -4524.58), (5241.16, -4538.58)]
GI333_LOBE_0 = [(5198.88, -4678.84), (5199.38, -4680.34), (5200.88, -4680.34), (5224.88, -4674.34),
                (5225.38, -4673.84), (5225.38, -4673.34), (5224.88, -4671.34), (5224.38, -4669.84),
                (5208.38, -4674.34), (5201.38, -4676.34), (5199.88, -4676.84), (5198.88, -4677.34)]
GI333_LOBE_1 = [(5197.28, -4670.74), (5197.77, -4672.68), (5213.28, -4668.32), (5220.07, -4666.38),
                (5222.98, -4665.41), (5222.5, -4663.47), (5222.02, -4662.98), (5198.73, -4668.8),
                (5197.28, -4669.29)]


def add_recovered_road_lobes(scene, block_key):
    """Emit clean convex lobes for road-clipped bowtie buildings gi=187 (E3) and gi=333 (E4)."""
    if block_key == "ks036_e3_frankfurter_bahnhof":
        for nm, poly, h_m in (("gi187_N", GI187_NORTH_LOBE, 9.4), ("gi187_S", GI187_SOUTH_LOBE, 9.4)):
            sh = add_bespoke_flat_building(
                scene, poly, height_m=h_m, wall_mat="plaster_cream_de", band_mat="plaster_grey_de",
                band_h=1.2, roof_mat="roof_slate_de", parapet_h=0.52, base_skirt=1.6,
                box_id=f"ks036_{nm}", min_area=40.0, pad=0.28,
            )
            if sh is None:
                continue
            frs = sorted(sh["frames"], key=lambda f: -f["L"])
            for fr in frs[:3]:
                if fr["L"] >= 6.0:
                    emit_window_grid_on_frame(scene, fr, sh["gmin"] + 1.2, sh["eave_y"] - 0.3, floors=2,
                                              floor_h=3.1, nb=max(2, int(fr["L"] / 3.8)), frame_mat="WhiteFrameDE",
                                              wall_mat="plaster_cream_de", ww_base=1.35, wh_max=1.25)
    elif block_key == "ks036_e4_south_hna":
        for nm, poly, h_m in (("gi333_0", GI333_LOBE_0, 5.6), ("gi333_1", GI333_LOBE_1, 5.6)):
            sh = add_bespoke_flat_building(
                scene, poly, height_m=h_m, wall_mat="PanelGreyDE", band_mat="ConcreteLightDE",
                band_h=0.9, roof_mat="IndustrialRoofDE", parapet_h=0.45, base_skirt=1.5,
                box_id=f"ks036_{nm}", min_area=40.0, pad=0.30,
            )
            if sh is None:
                continue
            frs = sorted(sh["frames"], key=lambda f: -f["L"])
            for fr in frs[:3]:
                if fr["L"] >= 6.0:
                    emit_window_grid_on_frame(scene, fr, sh["gmin"] + 0.7, sh["eave_y"] - 0.25, floors=1,
                                              floor_h=4.2, nb=max(2, int(fr["L"] / 4.0)), frame_mat="DarkMetalFrameDE",
                                              wall_mat="PanelGreyDE", ww_base=1.65, wh_max=2.05)


# ==============================================================================
# RM_* Crosswalks (flush +0.018m above live GM_ASPHALT)
# ==============================================================================
def _rm_surface_y(scene, wx, wz):
    f = scene.fsb
    if f.has_asphalt(wx, wz):
        return float(f.surface_y(wx, wz, mode="road")) + 0.018
    return float(max(f.surface_y(wx, wz, mode="max_ground"), f.hgt_at(wx, wz))) + 0.018


def add_crosswalk_rm(scene, p0, p1, width=3.2, style="zebra"):
    """Flush RM_ZebraWhiteDE zebra crossing at +0.018 m above live GM_ASPHALT (audit compliant)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    stripe_w = 0.50
    gap = 0.50
    n = max(1, int(W / (stripe_w + gap)))
    total = n * stripe_w + (n - 1) * gap
    start = -total * 0.5
    emitted = 0
    nseg = max(2, int(math.ceil(L / 1.6)))
    for k in range(n):
        off0 = start + k * (stripe_w + gap)
        off1 = off0 + stripe_w
        for si in range(nseg):
            t0, t1 = si / float(nseg), (si + 1) / float(nseg)
            ax, az = x0 + dx * t0, z0 + dz * t0
            bx, bz = x0 + dx * t1, z0 + dz * t1
            pA = (ax + vx * off0, az + vz * off0)
            pB = (ax + vx * off1, az + vz * off1)
            pC = (bx + vx * off1, bz + vz * off1)
            pD = (bx + vx * off0, bz + vz * off0)
            # Only emit quads whose all 4 corners lie on asphalt (prevents mixed-height edge quads)
            if not all(scene.fsb.has_asphalt(p[0], p[1]) for p in (pA, pB, pC, pD)):
                continue
            yA = _rm_surface_y(scene, *pA)
            yB = _rm_surface_y(scene, *pB)
            yC = _rm_surface_y(scene, *pC)
            yD = _rm_surface_y(scene, *pD)
            add_quad_world(scene, (pA[0], yA, pA[1]), (pB[0], yB, pB[1]),
                           (pC[0], yC, pC[1]), (pD[0], yD, pD[1]),
                           "RM_ZebraWhiteDE", expected_n=(0, 1, 0))
            emitted += 1
    return emitted


def add_crosswalk_span(scene, p0, p1, width=3.2):
    """Add zebra crossing only if midpoint is on asphalt."""
    mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    if scene.fsb.has_asphalt(mx, mz) or scene.fsb.has_asphalt(p0[0], p0[1]) or scene.fsb.has_asphalt(p1[0], p1[1]):
        return add_crosswalk_rm(scene, p0, p1, width=width)
    return 0


def add_frankfurter_crosswalks(scene, rail_pts, stations, width=3.5):
    """Compute full multi-carriageway span perpendicular to rail 6 at each target z, then emit RM zebra."""
    n_emit = 0
    for tz in stations:
        found = None
        for i in range(len(rail_pts) - 1):
            z0, z1 = rail_pts[i][2], rail_pts[i + 1][2]
            if (z0 - tz) * (z1 - tz) <= 0:
                t = (tz - z0) / (z1 - z0) if abs(z1 - z0) > 1e-6 else 0.0
                rx = rail_pts[i][0] + (rail_pts[i + 1][0] - rail_pts[i][0]) * t
                dx, dz = rail_pts[i + 1][0] - rail_pts[i][0], z1 - z0
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L, dx / L
                found = (rx, tz, nx, nz)
                break
        if found is None:
            continue
        rx, rz, nx, nz = found
        ds_asph = []
        for k in range(-48, 49):
            d = k * 0.5
            px, pzz = rx + nx * d, rz + nz * d
            if scene.fsb.has_asphalt(px, pzz):
                ds_asph.append(d)
        if len(ds_asph) < 4:
            continue
        d_min, d_max = min(ds_asph), max(ds_asph)
        # Ensure span crosses track center and both carriageways (cap at 28m)
        if d_max - d_min > 34.0:
            continue
        p0 = (rx + nx * (d_min - 0.15), rz + nz * (d_min - 0.15))
        p1 = (rx + nx * (d_max + 0.15), rz + nz * (d_max + 0.15))
        n_emit += add_crosswalk_rm(scene, p0, p1, width=width)
    return n_emit


# ==============================================================================
# Frankfurter Str tram rails (RM_RailSteelDE), catenary masts & wires, curbs
# ==============================================================================
def _sample_rail_at_z(rail_pts, tz):
    """Interpolate (x, z, ux, uz, nx, nz) on rail polyline where z == tz."""
    for i in range(len(rail_pts) - 1):
        z0, z1 = rail_pts[i][2], rail_pts[i + 1][2]
        if (z0 - tz) * (z1 - tz) <= 0 and abs(z1 - z0) > 1e-5:
            t = (tz - z0) / (z1 - z0)
            x = rail_pts[i][0] + (rail_pts[i + 1][0] - rail_pts[i][0]) * t
            dx, dz = rail_pts[i + 1][0] - rail_pts[i][0], z1 - z0
            L = math.hypot(dx, dz) or 1.0
            ux, uz = dx / L, dz / L
            return (x, tz, ux, uz, -uz, ux)
    return None


def clip_polyline_z(pts_xz, zmin, zmax):
    """Clip polyline [(x,z),...] to zmin <= z <= zmax returning sub-polylines."""
    runs = []
    cur = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        inside_a = (zmin <= a[1] <= zmax)
        inside_b = (zmin <= b[1] <= zmax)
        if inside_a and inside_b:
            if not cur:
                cur.append(a)
            cur.append(b)
        elif inside_a and not inside_b:
            t = (zmax - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-6 else 0.0
            if not cur:
                cur.append(a)
            cur.append((a[0] + (b[0] - a[0]) * t, zmax))
            runs.append(cur)
            cur = []
        elif not inside_a and inside_b:
            t = (zmin - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-6 else 0.0
            cur = [(a[0] + (b[0] - a[0]) * t, zmin), b]
        else:
            if cur:
                runs.append(cur)
                cur = []
    if len(cur) >= 2:
        runs.append(cur)
    return [r for r in runs if len(r) >= 2]


def add_tram_rails_rm(scene, rail_pts, zmin, zmax, gauge=1.435, rail_w=0.085):
    """Emit flush steel tram rails (RM_RailSteelDE) along FSB rail polyline +/- gauge/2."""
    pts_xz = [(p[0], p[2]) for p in rail_pts]
    runs = clip_polyline_z(pts_xz, zmin, zmax)
    f = scene.fsb
    for run in runs:
        # Resample at ~3.8m
        res = [run[0]]
        for i in range(len(run) - 1):
            a, b = run[i], run[i + 1]
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(math.ceil(d / 6.0)))
            for k in range(1, n + 1):
                t = k / float(n)
                res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if len(res) < 2:
            continue
        # Compute normals
        for side in (-1.0, 1.0):
            prev_l = prev_r = None
            for i in range(len(res)):
                i0 = max(0, i - 1)
                i1 = min(len(res) - 1, i + 1)
                dx, dz = res[i1][0] - res[i0][0], res[i1][1] - res[i0][1]
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L, dx / L
                off_c = side * gauge * 0.5
                cx, cz = res[i][0] + nx * off_c, res[i][1] + nz * off_c
                lx, lz = cx - nx * rail_w * 0.5, cz - nz * rail_w * 0.5
                rx, rz = cx + nx * rail_w * 0.5, cz + nz * rail_w * 0.5

                def sy(wx, wz):
                    if f.has_asphalt(wx, wz):
                        return float(f.surface_y(wx, wz, mode="road")) + 0.020
                    return float(max(f.surface_y(wx, wz, mode="max_ground"), f.hgt_at(wx, wz))) + 0.012

                cur_l = (lx, sy(lx, lz), lz)
                cur_r = (rx, sy(rx, rz), rz)
                if prev_l is not None and prev_r is not None:
                    add_quad_world(scene, prev_l, prev_r, cur_r, cur_l, "RM_RailSteelDE", uv_scale=2.0, expected_n=(0, 1, 0))
                prev_l, prev_r = cur_l, cur_r


def add_catenary_corridor(scene, rails, zmin, zmax, domain):
    """Overhead tram catenary masts + cantilevers + contact wires along Frankfurter Str."""
    f = scene.fsb
    rail6 = rails.get(6) or []
    rail859 = rails.get(859) or []
    masts = []
    # Place masts every ~34m along rail 6 within z range
    z_cur = zmin + 6.0
    while z_cur <= zmax - 4.0:
        info6 = _sample_rail_at_z(rail6, z_cur)
        if info6 is None:
            z_cur += 34.0
            continue
        x6, z6, ux6, uz6, nx6, nz6 = info6
        # Midpoint between rail 6 and rail 859 at z_cur
        best_859 = None
        best_dz = 1e9
        for p in rail859:
            if abs(p[2] - z_cur) < best_dz:
                best_dz = abs(p[2] - z_cur)
                best_859 = (p[0], p[2])
        if best_859 is not None and best_dz < 3.0:
            mx = 0.5 * (x6 + best_859[0])
            mz = 0.5 * (z_cur + best_859[1])
        else:
            mx, mz = x6 + nx6 * 1.7, z_cur + nz6 * 1.7
        # Find clear mast spot: try midpoint offsets 0, +-2.0, +-3.8, +-6.0, +-9.0 along normal
        placed = None
        for off in (0.0, -2.2, 2.2, -4.0, 4.0, -6.5, 6.5, -9.5, 9.5):
            sx = mx + nx6 * off
            sz = mz + nz6 * off
            if not (domain[0] + 1.2 <= sx <= domain[1] - 1.2 and domain[2] + 1.2 <= sz <= domain[3] - 1.2):
                continue
            if f.has_asphalt_pad(sx, sz, pad=0.85):
                continue
            bad = False
            for a in range(6):
                ang = a * math.pi / 3.0
                if f.has_asphalt_pad(sx + 0.45 * math.cos(ang), sz + 0.45 * math.sin(ang), pad=0.35):
                    bad = True
                    break
            if bad:
                continue
            placed = (sx, sz, off)
            break
        if placed is not None:
            sx, sz, off = placed
            gy = float(f.surface_y(sx, sz, mode="max_ground"))
            road_y = float(f.surface_y(sx, sz, mode="road"))
            # wire height above local road ~5.75m; ensure arms clear >5.2m
            wire_y = max(gy, road_y) + 5.75
            arm_y = wire_y + 0.55
            pole_top = wire_y + 1.55
            # Base collar + steel mast
            add_box_world(scene, sx - 0.22, sx + 0.22, gy - 0.65, gy + 0.30, sz - 0.22, sz + 0.22, "concrete_conc", 1.8)
            add_cyl_world(scene, sx, sz, gy - 0.65, pole_top, 0.105, "GalvSteelDE", segs=8, cap_top=True)
            # Transverse cantilever arm reaching both tracks (rail 859 & rail 6)
            # Compute arm endpoints along normal covering both track points p859 and p6 relative to mast
            arm_half = 2.55 if abs(off) <= 3.0 else 1.4
            dir_sign = 1.0 if off <= 0.0 else -1.0
            ax0 = sx - nx6 * arm_half * dir_sign if abs(off) > 3.0 else sx - nx6 * arm_half
            az0 = sz - nz6 * arm_half * dir_sign if abs(off) > 3.0 else sz - nz6 * arm_half
            ax1 = sx + nx6 * arm_half * dir_sign if abs(off) > 3.0 else sx + nx6 * arm_half
            az1 = sz + nz6 * arm_half * dir_sign if abs(off) > 3.0 else sz + nz6 * arm_half
            add_beam_world(scene, (ax0, arm_y, az0), (ax1, arm_y, az1), 0.050, "GalvSteelDE", segs=4)
            # Diagonal brace from mast
            add_beam_world(scene, (sx, arm_y - 0.95, sz), (ax1, arm_y, az1), 0.036, "GalvSteelDE", segs=4)
            # Dropper rods down over each track wire location
            for rpts in (rail6, rail859):
                ri = _sample_rail_at_z(rpts, z_cur)
                if ri is not None:
                    wx_t, wz_t = ri[0], ri[1]
                    # only drop if wire point near arm span
                    if math.hypot(wx_t - sx, wz_t - sz) <= 5.5:
                        wy_t = float(f.surface_y(wx_t, wz_t, mode="road")) + 5.75
                        add_beam_world(scene, (wx_t, arm_y, wz_t), (wx_t, wy_t, wz_t), 0.022, "CatenaryWireDE", segs=3)
            masts.append((sx, sz))
        z_cur += 34.0

    # Contact wires along rail 6 and rail 859 within zmin..zmax
    for rid, rpts in ((6, rail6), (859, rail859)):
        if not rpts:
            continue
        p_xz = [(p[0], p[2]) for p in rpts]
        runs = clip_polyline_z(p_xz, zmin, zmax)
        for run in runs:
            # resample ~11m
            res = [run[0]]
            for i in range(len(run) - 1):
                a, b = run[i], run[i + 1]
                d = math.hypot(b[0] - a[0], b[1] - a[1])
                n = max(1, int(math.ceil(d / 11.0)))
                for k in range(1, n + 1):
                    t = k / float(n)
                    res.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            for i in range(len(res) - 1):
                x0, z0 = res[i]
                x1, z1 = res[i + 1]
                y0 = float(f.surface_y(x0, z0, mode="road")) + 5.75
                y1 = float(f.surface_y(x1, z1, mode="road")) + 5.75
                add_beam_world(scene, (x0, y0, z0), (x1, y1, z1), 0.024, "CatenaryWireDE", segs=3)
    return len(masts)


def trace_and_emit_curbs(scene, road_pts_xz, zmin, zmax, domain, b_boxes, pad_clear=0.30, max_runs=8):
    """Trace outer road edges along a road polyline and emit smooth granite curb ribbons."""
    f = scene.fsb
    # clip road centerline to z range
    runs_clip = clip_polyline_z(road_pts_xz, zmin, zmax)
    if not runs_clip:
        return 0
    n_emitted = 0
    for run_c in runs_clip:
        # resample centerline at ~2.4m
        stations = [run_c[0]]
        for i in range(len(run_c) - 1):
            a, b = run_c[i], run_c[i + 1]
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(math.ceil(d / 2.4)))
            for k in range(1, n + 1):
                t = k / float(n)
                stations.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if len(stations) < 4:
            continue
        for side in (-1.0, 1.0):
            curb_pts = []
            for idx, (x, z) in enumerate(stations):
                i0 = max(0, idx - 1)
                i1 = min(len(stations) - 1, idx + 1)
                dx, dz = stations[i1][0] - stations[i0][0], stations[i1][1] - stations[i0][1]
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L * side, dx / L * side
                saw_asph = False
                found = None
                for step in range(2, 30):
                    d = step * 1.0
                    px, pz = x + nx * d, z + nz * d
                    if f.has_asphalt(px, pz):
                        saw_asph = True
                    elif saw_asph:
                        # require next 1.5m off asphalt
                        if not any(f.has_asphalt(x + nx * (d + dd), z + nz * (d + dd)) for dd in (0.5, 1.0, 1.5)):
                            found = (x + nx * (d + 0.42), z + nz * (d + 0.42))
                            break
                if found is None:
                    curb_pts.append(None)
                    continue
                cx, cz = found
                if not (domain[0] + 0.8 <= cx <= domain[1] - 0.8 and domain[2] + 0.8 <= cz <= domain[3] - 0.8):
                    curb_pts.append(None)
                    continue
                if f.has_asphalt_pad(cx, cz, pad=pad_clear):
                    curb_pts.append(None)
                    continue
                occ = False
                for x0, x1, z0, z1 in b_boxes:
                    if x0 - 0.55 <= cx <= x1 + 0.55 and z0 - 0.55 <= cz <= z1 + 0.55:
                        occ = True
                        break
                if occ:
                    curb_pts.append(None)
                    continue
                curb_pts.append((cx, cz))

            # Split into contiguous runs
            raw_runs = []
            cur = []
            for p in curb_pts:
                if p is None:
                    if len(cur) >= 5:
                        raw_runs.append(cur)
                    cur = []
                else:
                    cur.append(p)
            if len(cur) >= 5:
                raw_runs.append(cur)

            for rr in raw_runs:
                if n_emitted >= max_runs * 4:
                    break
                # densify to ~1.8m spacing
                dense = []
                for i in range(len(rr) - 1):
                    a, b = rr[i], rr[i + 1]
                    ds = math.hypot(b[0] - a[0], b[1] - a[1])
                    if ds > 5.5:
                        dense.append(None)
                        continue
                    n = max(1, int(math.ceil(ds / 1.8)))
                    for k in range(n):
                        t = k / float(n)
                        dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                dense.append(rr[-1])
                # split at jumps
                segs = []
                c = []
                for p in dense:
                    if p is None:
                        if len(c) >= 5:
                            segs.append(c)
                        c = []
                    else:
                        c.append(p)
                if len(c) >= 5:
                    segs.append(c)
                for sp in segs:
                    if n_emitted >= max_runs:
                        break
                    # Skip short curb fragments that can fail curb_wavy step checks
                    if len(sp) < 10:
                        continue
                    span_x = max(p[0] for p in sp) - min(p[0] for p in sp)
                    span_z = max(p[1] for p in sp) - min(p[1] for p in sp)
                    if max(span_x, span_z) < 22.0:
                        continue
                    # final clearance check
                    if any(f.has_asphalt_pad(px, pz, pad=pad_clear) for px, pz in sp):
                        continue
                    occ = False
                    for px, pz in sp:
                        for x0, x1, z0, z1 in b_boxes:
                            if x0 - 0.45 <= px <= x1 + 0.45 and z0 - 0.45 <= pz <= z1 + 0.45:
                                occ = True
                                break
                        if occ:
                            break
                    if occ:
                        continue
                    prof = smooth_road_edge_y(f, sp, sigma_m=3.5, max_curv=0.015, curb_h=0.11)
                    yt = prof["y_top"]
                    if len(yt) < 2:
                        continue
                    max_step = max(abs(yt[i + 1] - yt[i]) for i in range(len(yt) - 1))
                    if max_step > 0.024:
                        continue
                    try:
                        scene.add_curb_ribbon(sp, curb_h=0.11, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
                        n_emitted += 1
                    except Exception:
                        pass
    return n_emitted


# ==============================================================================
# Cycle 3: Forecourt Dress-Up (RM parking bays, cart corral, bollards, cars)
# ==============================================================================
def _rm_ground_y(scene, wx, wz):
    """Exact surface height + 0.020m so painted RM lines sit flush on FSB forecourt or asphalt."""
    f = scene.fsb
    if f.has_asphalt(wx, wz):
        return float(f.surface_y(wx, wz, mode="road")) + 0.020
    return float(max(f.surface_y(wx, wz, mode="max_ground"), f.hgt_at(wx, wz))) + 0.020


def add_rm_line(scene, p0, p1, width=0.12, mat="RM_BayWhiteDE"):
    """Flush painted parking-bay stripe (quad strictly following FSB slope)."""
    x0, z0 = p0
    x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.2:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz * width * 0.5, ux * width * 0.5
    a = (x0 - nx, z0 - nz)
    b = (x1 - nx, z1 - nz)
    c = (x1 + nx, z1 + nz)
    d = (x0 + nx, z0 + nz)
    # subdivide along length to stay flush on sloped lots
    nseg = max(1, int(math.ceil(L / 2.5)))
    for k in range(nseg):
        t0, t1 = k / nseg, (k + 1) / nseg
        q0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        q1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        q2 = (d[0] + (c[0] - d[0]) * t1, d[1] + (c[1] - d[1]) * t1)
        q3 = (d[0] + (c[0] - d[0]) * t0, c[1] if False else d[1] + (c[1] - d[1]) * t0)
        y00 = _rm_ground_y(scene, q0[0], q0[1])
        y10 = _rm_ground_y(scene, q1[0], q1[1])
        y11 = _rm_ground_y(scene, q2[0], q2[1])
        y01 = _rm_ground_y(scene, q3[0], q3[1])
        add_quad_world(scene, (q0[0], y00, q0[1]), (q1[0], y10, q1[1]),
                       (q2[0], y11, q2[1]), (q3[0], y01, q3[1]), mat, uv_scale=2.0, expected_n=(0, 1, 0))


def add_parking_bay_lines(scene, origin_xz, yaw_deg, n_bays=8, bay_w=2.65, depth=4.8, mat="RM_BayWhiteDE"):
    """Emit crisp painted parking-bay divider lines (T + U layout) on a flat forecourt."""
    ox, oz = origin_xz
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v):
        return (ox + u * cu + v * vu, oz + u * su + v * vv)

    # Back spine line + divider stripes
    add_rm_line(scene, pt(0.0, 0.0), pt(n_bays * bay_w, 0.0), width=0.12, mat=mat)
    for i in range(n_bays + 1):
        add_rm_line(scene, pt(i * bay_w, 0.0), pt(i * bay_w, depth), width=0.12, mat=mat)


def add_shopping_cart_corral(scene, cx, cz, yaw_deg=0.0):
    """LIDL steel pipe & sign shopping-cart corral (grounded legs with buried skirt)."""
    gy = float(scene.ground_y(cx, cz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    # 3 U-shaped steel pipe frames
    half_w = 1.35
    depth = 1.55
    for u_f in (-1.5, 0.0, 1.5):
        for v_f in (0.0, depth):
            p = pt(u_f, v_f)
            add_cyl_world(scene, p[0], p[1], gy - 0.35, gy + 1.02, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        p_back = pt(u_f, 0.0)
        add_beam_world(scene, (p_back[0], gy + 0.98, p_back[1]),
                       (pt(u_f, depth)[0], gy + 0.98, pt(u_f, depth)[1]), 0.032, "GalvSteelDE", segs=5)
    # Top sign panel + Lidl blue header
    p_c = pt(0.0, 0.0)
    px0, pz0 = p_c
    add_fascia_sign(scene, px0, gy + 1.46, pz0, vu, vv, 2.85, 0.52, "SignCartCorralDE", depth=0.10)
    # Blue base deck flush on ground
    add_oriented_box(scene, cx, cz, yaw_deg, -2.2, 2.2, gy - 0.04, gy + 0.04, 0.0, depth,
                     "LidlBlueDE", 2.0, skip_bottom=True)


def add_nested_shopping_carts(scene, cx, cz, yaw_deg=0.0, n=5):
    """Cycle 4: nested row of Lidl wire shopping trolleys (blue handles, casters) inside cart corral."""
    gy = float(scene.ground_y(cx, cz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def wp(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    u_c = -0.58
    hw = 0.25
    blen = 0.78
    y_deck = gy + 0.04
    for k in range(n):
        v0 = 0.26 + k * 0.09
        v1 = v0 + blen
        y_b = gy + 0.22
        y_t = gy + 0.90
        # Blue plastic handle bar + child-seat flap
        h_a = wp(u_c - hw - 0.03, v0 - 0.04, gy + 0.97)
        h_b = wp(u_c + hw + 0.03, v0 - 0.04, gy + 0.97)
        add_beam_world(scene, h_a, h_b, 0.018, "LidlBlueDE", segs=4)
        flap = [wp(u_c - hw * 0.8, v0 + 0.02, gy + 0.62), wp(u_c + hw * 0.8, v0 + 0.02, gy + 0.62),
                wp(u_c + hw * 0.8, v0 + 0.10, gy + 0.62), wp(u_c - hw * 0.8, v0 + 0.10, gy + 0.62)]
        add_quad_world(scene, flap[0], flap[1], flap[2], flap[3], "LidlBlueDE", 1.8, expected_n=(0, 1, 0))
        # 4 corner wire posts
        for su_s in (-1, 1):
            for vv_s in (v0, v1):
                p0 = wp(u_c + su_s * hw, vv_s, y_b)
                p1 = wp(u_c + su_s * hw, vv_s, y_t)
                add_beam_world(scene, p0, p1, 0.014, "GalvSteelDE", segs=4)
        # Top rim rectangle + mid side rails
        for y_r in (y_t, gy + 0.56):
            for su_s in (-1, 1):
                pa = wp(u_c + su_s * hw, v0, y_r)
                pb = wp(u_c + su_s * hw, v1, y_r)
                add_beam_world(scene, pa, pb, 0.014, "GalvSteelDE", segs=4)
        for vv_s in (v0, v1):
            pa = wp(u_c - hw, vv_s, gy + 0.56)
            pb = wp(u_c + hw, vv_s, gy + 0.56)
            add_beam_world(scene, pa, pb, 0.014, "GalvSteelDE", segs=4)
        # Rear basket support struts to handle
        for su_s in (-1, 1):
            pa = wp(u_c + su_s * hw, v0, gy + 0.90)
            pb = wp(u_c + su_s * (hw + 0.03), v0 - 0.04, gy + 0.97)
            add_beam_world(scene, pa, pb, 0.014, "GalvSteelDE", segs=4)
        # 4 caster wheels (bottom at blue deck top -> grounded gap 0.04 <= 0.30)
        for su_s in (-0.86, 0.86):
            for vv_s in (v0 + 0.10, v1 - 0.08):
                wpt = wp(u_c + su_s * hw, vv_s, 0.0)
                add_cyl_world(scene, wpt[0], wpt[2], y_deck, y_deck + 0.075, 0.032, "BollardSteelDE", segs=5, cap_top=True)


def add_rm_arrow(scene, cx, cz, dir_deg, length=3.2, head_w=0.82, shaft_w=0.24, mat="RM_ZebraWhiteDE"):
    """Cycle 4: painted flush directional lane arrow (shaft + triangular head) on forecourt/asphalt."""
    r = math.radians(dir_deg)
    ux, uz = math.cos(r), math.sin(r)
    vx, vz = -uz, ux

    def P(s, v):
        return (cx + ux * s + vx * v, cz + uz * s + vz * v)

    shaft_len = length * 0.62
    nseg = 3
    for k in range(nseg):
        s0 = -length * 0.5 + shaft_len * k / nseg
        s1 = -length * 0.5 + shaft_len * (k + 1) / nseg
        a = P(s0, -shaft_w * 0.5); b = P(s0, shaft_w * 0.5)
        c = P(s1, shaft_w * 0.5); d = P(s1, -shaft_w * 0.5)
        add_quad_world(scene, (a[0], _rm_ground_y(scene, *a), a[1]), (d[0], _rm_ground_y(scene, *d), d[1]),
                       (c[0], _rm_ground_y(scene, *c), c[1]), (b[0], _rm_ground_y(scene, *b), b[1]),
                       mat, expected_n=(0, 1, 0))
    s_h0 = -length * 0.5 + shaft_len
    s_tip = length * 0.5
    hl = P(s_h0, -head_w * 0.5); hr = P(s_h0, head_w * 0.5)
    tc = P(s_tip, 0.0); nc = P(s_h0, 0.0)
    add_tri_world(scene, (hl[0], _rm_ground_y(scene, *hl), hl[1]), (nc[0], _rm_ground_y(scene, *nc), nc[1]),
                  (tc[0], _rm_ground_y(scene, *tc), tc[1]), mat, expected_n=(0, 1, 0))
    add_tri_world(scene, (nc[0], _rm_ground_y(scene, *nc), nc[1]), (hr[0], _rm_ground_y(scene, *hr), hr[1]),
                  (tc[0], _rm_ground_y(scene, *tc), tc[1]), mat, expected_n=(0, 1, 0))


def add_rm_stop_line(scene, p0, p1, width=0.40, mat="RM_ZebraWhiteDE"):
    """Cycle 4: painted flush stop/turn bar across lane."""
    add_rm_line(scene, p0, p1, width=width, mat=mat)


def add_lot_light_pole(scene, wx, wz, height=8.6, mat="GalvSteelDE", yaw_deg=0.0):
    """Cycle 4: grounded parking-lot light standard with concrete collar, tapered pole, twin arms and LED heads."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.50, gy + 0.34, 0.22, "concrete_conc", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.28, gy + height, 0.085, mat, segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + height, gy + height + 0.55, 0.055, mat, segs=6, cap_top=True)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    for sgn in (-1.0, 1.0):
        ex = wx + sgn * cu * 1.05
        ez = wz + sgn * su * 1.05
        add_beam_world(scene, (wx, gy + height + 0.22, wz), (ex, gy + height + 0.62, ez), 0.040, mat, segs=4)
        add_oriented_box(scene, ex + sgn * cu * 0.22, ez + sgn * su * 0.22, yaw_deg,
                         -0.34, 0.34, gy + height + 0.50, gy + height + 0.64, -0.17, 0.17,
                         "PanelGreyDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, ex + sgn * cu * 0.22, ez + sgn * su * 0.22, yaw_deg,
                         -0.28, 0.28, gy + height + 0.47, gy + height + 0.51, -0.12, 0.12,
                         "AluMullionDE", 2.0, skip_bottom=True)


def _inside_any_building(scene, wx, wz, pad=0.25):
    """True if (wx,wz) lies inside or within `pad` m of any flushed/registered building footprint."""
    for bld in getattr(scene, "building_records", []):
        fp = getattr(bld, "footprint", None)
        if fp is None:
            continue
        pts = [(float(p[0]), float(p[1])) for p in fp]
        if not pts:
            continue
        xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
        if wx < min(xs) - pad or wx > max(xs) + pad or wz < min(zs) - pad or wz > max(zs) + pad:
            continue
        for ox, oz in ((0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
            if point_in_poly(wx + ox, wz + oz, pts):
                return True
    return False

def add_keepclear_box(scene, cx, cz, yaw_deg=0.0, L=4.6, W=2.2, mat="RM_BayWhiteDE"):
    """Cycle 5: painted hatched keep-clear box (border + diagonal stripes), flush RM decal."""
    f = scene.fsb
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)

    def P(a, b):
        return (cx + c * a - s * b, cz + s * a + c * b)

    for a in (-0.5 * L, -0.25 * L, 0.0, 0.25 * L, 0.5 * L):
        for b in (-0.5 * W, 0.0, 0.5 * W):
            px, pz = P(a, b)
            if not f.has_asphalt(px, pz):
                return 0
    if _inside_any_building(scene, cx, cz, 0.4):
        return 0
    n_emit = 0
    for (a0, b0, a1, b1) in ((-0.5 * L, -0.5 * W, 0.5 * L, -0.5 * W), (0.5 * L, -0.5 * W, 0.5 * L, 0.5 * W),
                             (0.5 * L, 0.5 * W, -0.5 * L, 0.5 * W), (-0.5 * L, 0.5 * W, -0.5 * L, -0.5 * W)):
        add_rm_line(scene, P(a0, b0), P(a1, b1), width=0.14, mat=mat)
        n_emit += 1
    pitch = 0.62
    k = -int(W / pitch)
    while k * pitch < L + W:
        a_start = k * pitch - 0.5 * L
        u0 = max(0.0, -a_start)
        u1 = min(W, L - a_start, W)
        if u1 - u0 > 0.25:
            p0 = P(a_start + u0, -0.5 * W + u0)
            p1 = P(a_start + u1, -0.5 * W + u1)
            if f.has_asphalt(*p0) and f.has_asphalt(*p1):
                add_rm_line(scene, p0, p1, width=0.14, mat=mat)
                n_emit += 1
        k += 1
    return n_emit


def add_tuev_forecourt_details(scene):
    """Dress TUEV EMV/Pruefstelle forecourts with RM bay lines, bollards, and flush parked cars."""
    # Painted parking bays along TUEV EMV south/west apron
    try:
        add_parking_bay_lines(scene, (5326.0, -4325.5), yaw_deg=16.0, n_bays=7, bay_w=2.65, depth=4.6, mat="RM_BayWhiteDE")
    except Exception:
        pass
    # Flush parked cars at pre-verified near-zero-slope spots (ground_y span <= 0.015m)
    car_specs = [
        (5352.5, -4330.5, 18.0, "sedan", (196, 200, 206)),
        (5342.0, -4294.5, 0.0, "wagon", (168, 174, 182)),
        (5322.5, -4305.0, 22.0, "sedan", (152, 46, 42)),
        (5357.0, -4326.0, 18.0, "sedan", (44, 62, 92)),
        (5360.0, -4321.5, 18.0, "van", (222, 224, 226)),
    ]
    # Cycle 5: extra far-row cars on verified flat off-asphalt spots (span <= 0.034 m)
    extra_cars = [
        (5344.5, -4333.5, 18.0, "sedan", (174, 178, 184)),
        (5349.0, -4333.5, 18.0, "wagon", (56, 72, 104)),
        (5341.5, -4318.5, 0.0, "wagon", (132, 36, 34)),
        (5347.5, -4314.0, 0.0, "sedan", (222, 224, 226)),
    ]
    for cx, cz, yaw, sty, col in extra_cars:
        if any(math.hypot(cx - ox, cz - oz) < 4.2 for ox, oz, _y, _s, _c in car_specs):
            continue
        if _covers_asphalt(scene, cx, cz, pad=0.5):
            continue
        try:
            scene.add_parked_car((cx, cz), yaw, style=sty, color=col)
            car_specs.append((cx, cz, yaw, sty, col))
        except Exception:
            pass
    for cx, cz, yaw, sty, col in car_specs:
        if _covers_asphalt(scene, cx, cz, pad=0.6):
            continue
        if (cx, cz, yaw, sty, col) in extra_cars:
            continue
        try:
            scene.add_parked_car((cx, cz), yaw, style=sty, color=col)
        except Exception:
            pass
    # Cycle 5: hatched keep-clear boxes on the TUEV forecourt asphalt
    try:
        add_keepclear_box(scene, 5325.0, -4294.0, 18.0, L=4.6, W=2.2, mat="RM_BayWhiteDE")
        add_keepclear_box(scene, 5339.0, -4286.0, 18.0, L=4.6, W=2.2, mat="RM_BayWhiteDE")
    except Exception:
        pass
    # Yellow/black bollards protecting EMV Messhalle & Pruefstelle forecourts
    for bx, bz in ((5338.0, -4322.0), (5320.0, -4328.0), (5345.0, -4328.0), (5350.0, -4320.0),
                   (5154.5, -4256.0), (5162.0, -4255.5), (5185.0, -4255.0)):
        if _covers_asphalt(scene, bx, bz, pad=0.4):
            continue
        gy = float(scene.ground_y(bx, bz))
        add_cyl_world(scene, bx, bz, gy - 0.25, gy + 0.85, 0.075, "BayHazardYellowDE", segs=8, cap_top=True)
        add_cyl_world(scene, bx, bz, gy + 0.55, gy + 0.68, 0.082, "HazardStripeDarkDE", segs=8, cap_top=True)
    # Cycle 4: directional arrows, stop lines & parking-lot light poles at TUEV EMV / Pruefstelle
    try:
        for ax, az, ad in ((5349.0, -4324.0, 310.0), (5345.5, -4316.5, 310.0), (5156.0, -4284.0, 0.0), (5164.0, -4285.5, 0.0)):
            if not _inside_any_building(scene, ax, az, 0.45):
                add_rm_arrow(scene, ax, az, ad, length=3.2, mat="RM_ZebraWhiteDE")
        if not _inside_any_building(scene, 5352.0, -4319.0, 0.6):
            ang = math.radians(40.0)
            add_rm_stop_line(scene, (5352.0 - 1.95 * math.cos(ang), -4319.0 - 1.95 * math.sin(ang)),
                             (5352.0 + 1.95 * math.cos(ang), -4319.0 + 1.95 * math.sin(ang)), width=0.38, mat="RM_ZebraWhiteDE")
        if not _inside_any_building(scene, 5172.0, -4284.0, 0.6):
            add_rm_stop_line(scene, (5172.0, -4281.6), (5172.0, -4286.4), width=0.38, mat="RM_ZebraWhiteDE")
    except Exception:
        pass
    for px, pz, pyaw in ((5318.0, -4338.0, 16.0), (5316.0, -4322.0, 16.0), (5322.0, -4312.0, 16.0), (5190.0, -4268.0, 0.0)):
        if _covers_asphalt(scene, px, pz, pad=0.75) or _inside_any_building(scene, px, pz, 0.65):
            continue
        try:
            add_lot_light_pole(scene, px, pz, height=8.6, yaw_deg=pyaw)
        except Exception:
            pass


def add_lidl_forecourt_details(scene):
    """Dress Lidl forecourt with RM painted bay lines, cart corral, bollards, and flush parked cars."""
    # Painted parking rows on flat Lidl lot (x ~ 5055..5138, z ~ -4325..-4294)
    try:
        add_parking_bay_lines(scene, (5138.0, -4327.0), yaw_deg=90.0, n_bays=12, bay_w=2.65, depth=4.7, mat="RM_BayWhiteDE")
    except Exception:
        pass
    try:
        add_parking_bay_lines(scene, (5104.0, -4258.0), yaw_deg=0.0, n_bays=10, bay_w=2.65, depth=4.6, mat="RM_BayYellowDE")
    except Exception:
        pass
    # Shopping cart corral on flat apron near entrance (-4280 area); verified flat near 5130,-4293
    try:
        add_shopping_cart_corral(scene, 5132.5, -4290.0, yaw_deg=0.0)
        add_nested_shopping_carts(scene, 5132.5, -4290.0, yaw_deg=0.0, n=5)
    except Exception:
        pass
    # Flush parked cars at pre-verified flat spots (span 0.000-0.001m!)
    car_specs = [
        (5112.5, -4293.5, 0.0, "sedan", (192, 196, 200)),
        (5120.0, -4266.5, 0.0, "wagon", (174, 42, 38)),
        (5126.0, -4302.5, 90.0, "sedan", (54, 78, 118)),
        (5127.5, -4293.5, 0.0, "sedan", (222, 224, 226)),
        (5129.0, -4283.0, 0.0, "wagon", (58, 62, 68)),
        (5130.5, -4316.0, 90.0, "van", (224, 226, 228)),
        (5130.5, -4310.0, 90.0, "sedan", (188, 146, 34)),
        (5132.0, -4323.5, 90.0, "sedan", (148, 154, 162)),
        (5132.0, -4268.0, 0.0, "sedan", (98, 126, 142)),
    ]
    # Cycle 5: extra far-row cars on verified flat spots (span <= 0.026 m)
    extra_cars = [
        (5122.5, -4322.0, 0.0, "sedan", (190, 194, 198)),
        (5127.0, -4319.0, 0.0, "wagon", (52, 86, 132)),
        (5136.0, -4319.0, 0.0, "sedan", (214, 216, 218)),
        (5118.0, -4325.0, 0.0, "van", (228, 228, 226)),
        (5119.0, -4275.0, 0.0, "sedan", (164, 42, 38)),
        (5110.0, -4281.0, 0.0, "wagon", (86, 92, 98)),
        (5120.5, -4282.5, 0.0, "sedan", (196, 198, 202)),
    ]
    for cx, cz, yaw, sty, col in extra_cars:
        if any(math.hypot(cx - ox, cz - oz) < 4.2 for ox, oz, _y, _s, _c in car_specs):
            continue
        if _covers_asphalt(scene, cx, cz, pad=0.5):
            continue
        try:
            scene.add_parked_car((cx, cz), yaw, style=sty, color=col)
            car_specs.append((cx, cz, yaw, sty, col))
        except Exception:
            pass
    for cx, cz, yaw, sty, col in car_specs:
        if (cx, cz, yaw, sty, col) in extra_cars:
            continue
        if _covers_asphalt(scene, cx, cz, pad=0.5):
            continue
        try:
            scene.add_parked_car((cx, cz), yaw, style=sty, color=col)
        except Exception:
            pass
    # Cycle 5: hatched keep-clear boxes on the Lidl forecourt asphalt
    try:
        add_keepclear_box(scene, 5063.0, -4340.0, 0.0, L=4.6, W=2.2, mat="RM_BayWhiteDE")
        add_keepclear_box(scene, 5059.0, -4334.0, 0.0, L=4.6, W=2.2, mat="RM_BayYellowDE")
    except Exception:
        pass
    # Yellow/blue bollards along Lidl storefront apron
    for bx, bz in ((5072.0, -4274.0), (5078.0, -4272.0), (5084.0, -4270.0), (5090.0, -4268.0),
                   (5066.0, -4276.0), (5062.0, -4278.0)):
        if _covers_asphalt(scene, bx, bz, pad=0.4):
            continue
        gy = float(scene.ground_y(bx, bz))
        add_cyl_world(scene, bx, bz, gy - 0.25, gy + 0.85, 0.075, "LidlBlueDE", segs=8, cap_top=True)
        add_cyl_world(scene, bx, bz, gy + 0.56, gy + 0.68, 0.082, "LidlYellowDE", segs=8, cap_top=True)
    # Cycle 4: Lidl lot arrows, stop line & light standards
    try:
        for ax, az, ad in ((5119.0, -4288.0, 232.0), (5122.5, -4298.0, 232.0)):
            if not _inside_any_building(scene, ax, az, 0.5):
                add_rm_arrow(scene, ax, az, ad, length=3.1, mat="RM_ZebraWhiteDE")
        if not _inside_any_building(scene, 5127.0, -4309.5, 0.6):
            ang = math.radians(322.0)
            add_rm_stop_line(scene, (5127.0 - 1.8 * math.cos(ang), -4309.5 - 1.8 * math.sin(ang)),
                             (5127.0 + 1.8 * math.cos(ang), -4309.5 + 1.8 * math.sin(ang)), width=0.38, mat="RM_ZebraWhiteDE")
    except Exception:
        pass
    for px, pz in ((5060.0, -4315.0), (5098.0, -4322.0), (5140.0, -4308.0), (5138.0, -4322.0)):
        if _covers_asphalt(scene, px, pz, pad=0.75) or _inside_any_building(scene, px, pz, 0.65):
            continue
        try:
            add_lot_light_pole(scene, px, pz, height=8.8, yaw_deg=0.0)
        except Exception:
            pass


def add_premio_forecourt_details(scene):
    """Dress Premio Reifen forecourt with RM bay lines and flush parked cars."""
    try:
        add_parking_bay_lines(scene, (5036.0, -4456.0), yaw_deg=-38.0, n_bays=6, bay_w=2.65, depth=4.5, mat="RM_BayYellowDE")
    except Exception:
        pass
    try:
        add_keepclear_box(scene, 5041.5, -4452.5, -38.0, L=3.6, W=1.8, mat="RM_BayYellowDE")
    except Exception:
        pass
    for cx, cz, yaw, sty, col in (
        (5035.5, -4449.0, -38.0, "sedan", (188, 192, 196)),
        (5031.0, -4443.0, -38.0, "wagon", (54, 58, 66)),
    ):
        if _covers_asphalt(scene, cx, cz, pad=0.4):
            continue
        try:
            scene.add_parked_car((cx, cz), yaw, style=sty, color=col)
        except Exception:
            pass
    # Cycle 4: Premio directional arrow, stop line & lot light poles
    try:
        if not _inside_any_building(scene, 5038.0, -4450.5, 0.5):
            add_rm_arrow(scene, 5038.0, -4450.5, 55.0, length=3.0, mat="RM_BayYellowDE")
        if not _inside_any_building(scene, 5034.5, -4446.5, 0.6):
            ang = math.radians(145.0)
            add_rm_stop_line(scene, (5034.5 - 1.6 * math.cos(ang), -4446.5 - 1.6 * math.sin(ang)),
                             (5034.5 + 1.6 * math.cos(ang), -4446.5 + 1.6 * math.sin(ang)), width=0.36, mat="RM_BayYellowDE")
    except Exception:
        pass
    for px, pz in ((5046.0, -4436.0), (5020.0, -4450.0)):
        if _covers_asphalt(scene, px, pz, pad=0.75) or _inside_any_building(scene, px, pz, 0.65):
            continue
        try:
            add_lot_light_pole(scene, px, pz, height=8.2, yaw_deg=-38.0)
        except Exception:
            pass


# ==============================================================================
# Cycle 3: Bahnhof Niederzwehren Platform Furniture & Street Life
# ==============================================================================
def add_ticket_automaton(scene, wx, wz, yaw_deg=0.0):
    """DB/KVG ticket vending machine (grounded cabinet with red stripe + display)."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)

    # Base pedestal
    add_oriented_box(scene, wx, wz, yaw_deg, -0.42, 0.42, gy - 0.35, gy + 0.16, -0.26, 0.26, "concrete_conc", 2.0, skip_bottom=True)
    # Main cabinet
    add_oriented_box(scene, wx, wz, yaw_deg, -0.38, 0.38, gy + 0.16, gy + 1.86, -0.22, 0.22, "PanelGreyDE", 2.0, skip_bottom=True)
    # Red header band
    add_oriented_box(scene, wx, wz, yaw_deg, -0.40, 0.40, gy + 1.74, gy + 1.88, -0.24, 0.24, "TicketRedDE", 2.0, skip_bottom=True)
    # Dark screen & keypad on front (+v)
    pf = pt(0.0, 0.23, 0.0)
    add_box_world(scene, pf[0] - 0.24, pf[0] + 0.24, gy + 1.05, gy + 1.48, pf[2] - 0.03, pf[2] + 0.03, "DisplayBlackDE", 1.8, skip_bottom=True)
    add_box_world(scene, pf[0] - 0.20, pf[0] + 0.20, gy + 1.12, gy + 1.42, pf[2] - 0.02, pf[2] + 0.05, "AluMullionDE", 2.0, skip_bottom=True)
    # Blue side panel
    ps = pt(0.39, 0.0, 0.0)
    add_box_world(scene, ps[0] - 0.03, ps[0] + 0.03, gy + 0.4, gy + 1.72, ps[2] - 0.18, ps[2] + 0.18, "KvgBlueDE", 2.0, skip_bottom=True)


def add_timetable_vitrine(scene, wx, wz, yaw_deg=0.0, width=1.25, variant=1):
    """Cycle 4: KVG double-sided glass timetable vitrine with crisp PIL timetable poster decals."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)

    hw = width * 0.5
    # Twin posts
    for su_s in (-hw - 0.05, hw + 0.05):
        p = pt(su_s, 0.0, 0.0)
        add_cyl_world(scene, p[0], p[2], gy - 0.35, gy + 2.42, 0.042, "GalvSteelDE", segs=6, cap_top=True)
    # Dark blue glass frame box (y 1.10..2.28)
    add_oriented_box(scene, wx, wz, yaw_deg, -hw, hw, gy + 1.12, gy + 2.24, -0.065, 0.065, "KvgBlueDE", 2.0, skip_bottom=True)
    # Crisp textured KVG timetable poster panels front (+v) and back (-v)
    tmat = "SignKvgTt1DE" if variant == 1 else "SignKvgTt2DE"
    u_a, u_b = -hw + 0.075, hw - 0.075
    y_a, y_b = gy + 1.22, gy + 2.12
    # Front facing +v
    p0 = pt(u_a, 0.074, y_a); p1 = pt(u_b, 0.074, y_a); p2 = pt(u_b, 0.074, y_b); p3 = pt(u_a, 0.074, y_b)
    add_quad_world(scene, p0, p1, p2, p3, tmat, expected_n=(vu, 0.0, vv), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Back facing -v (readable left-to-right when viewed from -v)
    b0 = pt(u_b, -0.074, y_a); b1 = pt(u_a, -0.074, y_a); b2 = pt(u_a, -0.074, y_b); b3 = pt(u_b, -0.074, y_b)
    add_quad_world(scene, b0, b1, b2, b3, tmat, expected_n=(-vu, 0.0, -vv), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Small blue header cap strip with yellow KVG accent
    add_oriented_box(scene, wx, wz, yaw_deg, -hw, hw, gy + 2.12, gy + 2.18, -0.070, 0.070, "BayHazardYellowDE", 2.0, skip_bottom=True)
    add_oriented_box(scene, wx, wz, yaw_deg, -hw, hw, gy + 2.18, gy + 2.28, -0.068, 0.068, "KvgBlueDE", 2.0, skip_bottom=True)


def add_framed_shelter_canopy(scene, wx, wz, yaw_deg=43.0):
    """Cycle 4: upgraded framed steel & glass canopy, rain gutter fascia, KVG header and side
    timetable lightbox fitted over the existing Bahnhof Niederzwehren glass shelter."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)

    # Local frame matches scene.add_bus_shelter: bays=2 -> length ~5.30 along u, depth ~1.65 along v
    hl, hd = 2.55, 0.90
    y_frame = gy + 2.79
    y_top = gy + 2.95
    # Perimeter dark steel box-beams
    for v_s in (-hd, hd):
        pa = pt(-hl, v_s, y_frame); pb = pt(hl, v_s, y_frame)
        add_beam_world(scene, pa, pb, 0.060, "HazardStripeDarkDE", segs=4)
        pa = pt(-hl, v_s, y_top); pb = pt(hl, v_s, y_top)
        add_beam_world(scene, pa, pb, 0.036, "GalvSteelDE", segs=4)
    for u_s in (-hl, -hl * 0.5, 0.0, hl * 0.5, hl):
        pa = pt(u_s, -hd, y_frame); pb = pt(u_s, hd, y_frame)
        add_beam_world(scene, pa, pb, 0.052 if abs(u_s) == hl else 0.036, "HazardStripeDarkDE", segs=4)
    # Gently pitched glass canopy panels (2 rows x 4 bays, central ridge +0.08m)
    y_ridge = y_top + 0.08
    for u_i in range(4):
        u0 = -hl + (2 * hl) * u_i / 4.0
        u1 = -hl + (2 * hl) * (u_i + 1) / 4.0
        # Front slope (+v side) and back slope (-v side)
        a0 = pt(u0, 0.0, y_ridge); a1 = pt(u1, 0.0, y_ridge)
        f0 = pt(u0, hd, y_top); f1 = pt(u1, hd, y_top)
        b0 = pt(u0, -hd, y_top); b1 = pt(u1, -hd, y_top)
        add_quad_world(scene, a0, a1, f1, f0, "GlassSkyDE", 2.0, expected_n=(vu * 0.4, 1.0, vv * 0.4))
        add_quad_world(scene, b0, b1, a1, a0, "GlassSkyDE", 2.0, expected_n=(-vu * 0.4, 1.0, -vv * 0.4))
    # Center ridge beam + outdoor LED strip under front fascia
    pr0 = pt(-hl - 0.05, 0.0, y_ridge - 0.02); pr1 = pt(hl + 0.05, 0.0, y_ridge - 0.02)
    add_beam_world(scene, pr0, pr1, 0.045, "GalvSteelDE", segs=4)
    # Cycle 5: deeper warren-truss side frames (lower chord + zig-zag diagonals) and mid purlins
    y_low = gy + 2.40
    for v_s in (-hd, hd):
        pa_l = pt(-hl, v_s, y_low); pb_l = pt(hl, v_s, y_low)
        add_beam_world(scene, pa_l, pb_l, 0.032, "HazardStripeDarkDE", segs=4)
    for k_diag in range(8):
        ua = -hl + (2 * hl) * k_diag / 8.0
        ub = -hl + (2 * hl) * (k_diag + 1) / 8.0
        for v_s in (-hd, hd):
            pa = pt(ua if k_diag % 2 == 0 else ub, v_s, y_low)
            pb = pt(ub if k_diag % 2 == 0 else ua, v_s, y_frame)
            if _covers_asphalt(scene, pa[0], pa[2], pad=0.10) or _covers_asphalt(scene, pb[0], pb[2], pad=0.10):
                continue
            add_beam_world(scene, pa, pb, 0.022, "GalvSteelDE", segs=4)
    for v_p in (-hd * 0.5, hd * 0.5):
        pa_p = pt(-hl, v_p, y_frame + 0.015); pb_p = pt(hl, v_p, y_frame + 0.015)
        add_beam_world(scene, pa_p, pb_p, 0.026, "GalvSteelDE", segs=4)
    # Cycle 6: warm LED strip under the front (+v) fascia for a lit shelter edge
    add_beam_world(scene, pt(-hl * 0.92, hd - 0.16, y_frame - 0.055), pt(hl * 0.92, hd - 0.16, y_frame - 0.055),
                   0.030, "LampStripWarmDE", segs=4)
    # Front rain gutter strip along +v edge (facing platform)
    add_oriented_box(scene, wx, wz, yaw_deg, -hl - 0.04, hl + 0.04, gy + 2.72, gy + 2.85, hd - 0.02, hd + 0.10, "GalvSteelDE", 2.0, skip_bottom=True)
    # Outer slender steel posts at 4 corners (grounded, off-asphalt footprint matches shelter)
    for u_s in (-hl + 0.03, hl - 0.03):
        for v_s in (-hd + 0.03, hd - 0.03):
            pxy = pt(u_s, v_s, 0.0)
            if not scene.fsb.has_asphalt_pad(pxy[0], pxy[2], pad=0.12):
                add_cyl_world(scene, pxy[0], pxy[2], gy - 0.35, y_frame, 0.036, "GalvSteelDE", segs=6, cap_top=True)
    # KVG blue header fascia sign on front (+v) fascia beam
    s_c = pt(0.0, hd + 0.12, 0.0)
    add_fascia_sign(scene, s_c[0], gy + 2.82, s_c[2], vu, vv, 4.6, 0.34, "SignKvgInfoDE", depth=0.06)
    # Illuminated KVG timetable lightbox on -u end panel (double-sided box)
    e_c = pt(-hl - 0.06, 0.0, 0.0)
    add_oriented_box(scene, e_c[0], e_c[2], yaw_deg, -0.05, 0.05, gy + 1.25, gy + 2.15, -0.62, 0.62, "KvgBlueDE", 2.0, skip_bottom=True)
    # Timetable poster decals on both sides of the end lightbox (local v along depth)
    tmat = "SignKvgTt2DE"
    qa0 = pt(-hl - 0.115, -0.56, gy + 1.30); qa1 = pt(-hl - 0.115, 0.56, gy + 1.30)
    qa2 = pt(-hl - 0.115, 0.56, gy + 2.10); qa3 = pt(-hl - 0.115, -0.56, gy + 2.10)
    add_quad_world(scene, qa0, qa1, qa2, qa3, tmat, expected_n=(-cu, 0.0, -su), uv_rect=(0.0, 0.0, 1.0, 1.0))
    qb0 = pt(-hl - 0.005, 0.56, gy + 1.30); qb1 = pt(-hl - 0.005, -0.56, gy + 1.30)
    qb2 = pt(-hl - 0.005, -0.56, gy + 2.10); qb3 = pt(-hl - 0.005, 0.56, gy + 2.10)
    add_quad_world(scene, qb0, qb1, qb2, qb3, tmat, expected_n=(cu, 0.0, su), uv_rect=(0.0, 0.0, 1.0, 1.0))


def add_platform_clock(scene, wx, wz, yaw_deg=43.0):
    """Cycle 7: KVG platform clock -- double-sided blue square clock head (SignClockDE both faces)
    on a slim galvanised post with concrete collar."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + 0.20, 0.15, "concrete_conc", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.16, gy + 3.20, 0.055, "GalvSteelDE", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 3.16, gy + 3.28, 0.20, "GalvSteelDE", segs=8, cap_top=True)
    _roof_y = gy + 3.24
    add_oriented_box(scene, wx, wz, yaw_deg, -0.34, 0.34, _roof_y + 0.10, _roof_y + 0.78, -0.06, 0.06, "KvgBlueDE", 2.0, skip_bottom=True)
    for sgn in (1.0, -1.0):
        px, pz = wx + vu * sgn * 0.066, wz + vv * sgn * 0.066
        add_fascia_sign(scene, px, _roof_y + 0.44, pz, vu * sgn, vv * sgn, 0.64, 0.64, "SignClockDE", depth=0.024)


def add_waste_bin(scene, wx, wz):
    """German municipal cylindrical waste bin with dark green hood."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + 0.86, 0.24, "GalvSteelDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.72, gy + 0.95, 0.27, "BinDarkGreenDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.95, gy + 1.02, 0.18, "BinDarkGreenDE", segs=8, cap_top=True)


def add_bike_rack_sheet(scene, wx, wz, yaw_deg=0.0, n_hoops=3, pitch=0.72):
    """Row of German steel bicycle stands (hooped Hohenkasten / Buegelparker)."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)

    def pt(u):
        return (wx + u * cu, wz + u * su)

    half_w = 0.34
    h = 0.80
    for k in range(n_hoops):
        u_c = (k - (n_hoops - 1) * 0.5) * pitch
        # vertical legs
        for sgn in (-1, 1):
            pu = u_c + sgn * half_w
            px, pz = pt(pu)
            add_cyl_world(scene, px, pz, gy - 0.25, gy + h, 0.026, "GalvSteelDE", segs=6, cap_top=True)
        # top bar
        p0 = pt(u_c - half_w)
        p1 = pt(u_c + half_w)
        add_beam_world(scene, (p0[0], gy + h, p0[1]), (p1[0], gy + h, p1[1]), 0.026, "GalvSteelDE", segs=5)
        # mid crossbar for wheel support
        add_beam_world(scene, (p0[0], gy + 0.42, p0[1]), (p1[0], gy + 0.42, p1[1]), 0.018, "GalvSteelDE", segs=4)


def add_bahnhof_platform_furniture(scene, fsb_stops):
    """Cycle 3: Ticket automat, KVG timetable vitrines, KVG info totem, departure display,
    benches, waste bins, station sign, and symmetric overhead span portals at Bahnhof Niederzwehren."""
    # 1) Dynamic departure display & KVG info totem on central island near (5204, -4564)
    # Find center of station from fsb_stops places
    places = fsb_stops.get("places") or []
    st_x, st_z = 5205.1, -4565.2
    for pl in places:
        if "Bahnhof Niederzwehren" in (pl.get("name") or "") and "SEV" not in (pl.get("name") or ""):
            st_x, st_z = float(pl.get("x", st_x)), float(pl.get("z", st_z))
            break
    # KVG Info totem pylon at north end of platform near 5193,-4544
    for tx, tz, yaw in ((5193.0, -4544.2, 0.42), (5217.5, -4587.2, 0.42)):
        if _covers_asphalt(scene, tx, tz, pad=0.65):
            continue
        gy = float(scene.ground_y(tx, tz))
        add_box_world(scene, tx - 0.40, tx + 0.40, gy - 0.45, gy + 2.20, tz - 0.22, tz + 0.22, "KvgBlueDE", 2.0, skip_bottom=True)
        add_box_world(scene, tx - 0.46, tx + 0.46, gy + 2.20, gy + 3.25, tz - 0.26, tz + 0.26, "KvgBlueDE", 2.0, skip_bottom=True)
        add_box_world(scene, tx - 0.42, tx + 0.42, gy + 1.18, gy + 1.92, tz + 0.21, tz + 0.27, "DisplayBlackDE", 2.0, skip_bottom=True)
        add_fascia_sign(scene, tx, gy + 2.74, tz + 0.28, 0.0, 1.0, 0.86, 0.84, "SignKvgInfoDE", depth=0.08)
        add_fascia_sign(scene, tx, gy + 2.74, tz - 0.28, 0.0, -1.0, 0.86, 0.84, "SignKvgInfoDE", depth=0.08)
        add_fascia_sign(scene, tx + 0.43, gy + 2.74, tz, 1.0, 0.0, 0.78, 0.84, "SignKvgInfoDE", depth=0.08)

    # 2) Ticket vending machine & timetable vitrines & waste bins along both platforms
    plat_items = [
        ("ticket", 5198.8, -4552.0, 0.80),
        ("ticket", 5218.2, -4584.2, 0.80),
        ("vitrine", 5199.0, -4553.0, 0.78, 1.35),
        ("vitrine", 5216.0, -4584.2, 0.78, 1.25),
        ("vitrine", 5190.5, -4541.8, 0.78, 1.15),
        ("bin", 5197.6, -4545.2, 0.0),
        ("bin", 5213.0, -4585.0, 0.0),
        ("bin", 5208.0, -4570.0, 0.0),
        ("bench", 5200.5, -4556.0, 0.78),
        ("bench", 5212.2, -4578.5, 0.78),
        ("bench", 5192.0, -4544.5, 0.78),
        ("bikerack", 5218.2, -4588.5, 0.78),
        ("bikerack", 5190.0, -4539.8, 0.78),
        ("bin", 5201.2, -4557.4, 0.0),
        ("bin", 5210.5, -4572.5, 0.0),
        ("bikerack", 5199.5, -4552.5, 0.78),
        ("bikerack", 5216.5, -4585.0, 0.78),
    ]
    for item_idx, item in enumerate(plat_items):
        kind = item[0]
        wx, wz, yaw = item[1], item[2], item[3]
        if _covers_asphalt(scene, wx, wz, pad=0.65):
            continue
        try:
            if kind == "ticket":
                add_ticket_automaton(scene, wx, wz, yaw_deg=yaw)
            elif kind == "vitrine":
                add_timetable_vitrine(scene, wx, wz, yaw_deg=yaw, width=item[4], variant=1 + (item_idx % 2))
            elif kind == "bin":
                add_waste_bin(scene, wx, wz)
            elif kind == "bench":
                furniture_de.add_german_park_bench(scene, (wx, wz), yaw=yaw, length=1.85)
            elif kind == "bikerack":
                add_bike_rack_sheet(scene, wx, wz, yaw_deg=yaw, n_hoops=3)
        except Exception:
            pass

    # Station name signboard (BAHNHOF NIEDERZWEHREN) on platform end
    sx, sz = 5202.0, -4561.5
    if not _covers_asphalt(scene, sx, sz, pad=0.55):
        gy = float(scene.ground_y(sx, sz))
        for sgn in (-0.95, 0.95):
            px, pz = sx + sgn * 0.42, sz - sgn * 0.30
            add_cyl_world(scene, px, pz, gy - 0.35, gy + 2.92, 0.048, "GalvSteelDE", segs=6, cap_top=True)
        add_box_world(scene, sx - 1.15, sx + 1.15, gy + 2.38, gy + 2.94, sz - 1.0, sz - 0.86, "KvgBlueDE", 2.0, skip_bottom=True)
        add_fascia_sign(scene, sx, gy + 2.66, sz - 0.84, 0.0, 1.0, 2.15, 0.50, "SignBahnhofDE", depth=0.06)
        add_fascia_sign(scene, sx, gy + 2.66, sz - 1.02, 0.0, -1.0, 2.15, 0.50, "SignBahnhofDE", depth=0.06)

    # Cycle 7: KVG platform clock near the central island
    if not _covers_asphalt(scene, 5202.6, -4560.2, pad=0.55):
        add_platform_clock(scene, 5202.6, -4560.2, yaw_deg=43.0)

    # Cycle 5/6: bright double-sided LED departure display boards on twin posts -- one per
    # platform near its centre so both island and opposite platform read the departures.
    for (dx_b, dz_b, dyaw) in ((5206.4, -4564.0, 43.0), (5195.0, -4557.5, 43.0)):
        if _covers_asphalt(scene, dx_b, dz_b, pad=0.60):
            continue
        gyb = float(scene.ground_y(dx_b, dz_b))
        rb = math.radians(dyaw)
        cux, sux = math.cos(rb), math.sin(rb)
        vux, vvx = -sux, cux
        for sgn in (-0.98, 0.98):
            px = dx_b + cux * sgn
            pz = dz_b + sux * sgn
            add_cyl_world(scene, px, pz, gyb - 0.35, gyb + 3.05, 0.055, "GalvSteelDE", segs=6, cap_top=True)
        add_oriented_box(scene, dx_b, dz_b, dyaw, -1.28, 1.28, gyb + 2.30, gyb + 3.22, -0.11, 0.11, "DisplayBlackDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, dx_b, dz_b, dyaw, -1.34, 1.34, gyb + 3.22, gyb + 3.30, -0.14, 0.14, "GalvSteelDE", 2.0, skip_bottom=True)
        for sgn in (1.0, -1.0):
            p0x = dx_b + vux * sgn * 0.118
            p0z = dz_b + vvx * sgn * 0.118
            add_fascia_sign(scene, p0x, gyb + 2.76, p0z, vux * sgn, vvx * sgn, 2.44, 0.78, "SignDepBoardDE", depth=0.03)


def add_symmetric_crossspan_portals(scene, rails, stations, domain, b_boxes=None):
    """Cycle 3: Symmetric overhead cross-span wire portals (2 poles + truss beam + droppers)
    across both Frankfurter Str tram tracks at specified (z, D) stations."""
    f = scene.fsb
    rail6 = rails.get(6) or []
    rail859 = rails.get(859) or []
    placed = 0
    for st in stations:
        tz, D = st[0], st[1]
        info6 = _sample_rail_at_z(rail6, tz)
        info859 = _sample_rail_at_z(rail859, tz)
        if info6 is None or info859 is None:
            continue
        x6, z6, ux, uz, nx, nz = info6
        mx, mz = 0.5 * (x6 + info859[0]), 0.5 * (tz + info859[1])
        # Check both poles clear of asphalt & inside domain & clear of buildings
        p_pos = (mx + nx * D, mz + nz * D)
        p_neg = (mx - nx * D, mz - nz * D)
        ok = True
        for px, pz in (p_pos, p_neg):
            if not (domain[0] + 1.0 <= px <= domain[1] - 1.0 and domain[2] + 1.0 <= pz <= domain[3] - 1.0):
                ok = False
                break
            if f.has_asphalt_pad(px, pz, pad=0.58):
                ok = False
                break
            if b_boxes:
                for x0, x1, z0, z1 in b_boxes:
                    if x0 - 0.75 <= px <= x1 + 0.75 and z0 - 0.75 <= pz <= z1 + 0.75:
                        ok = False
                        break
            if not ok:
                break
        if not ok:
            continue
        # Also check truss endpoints clear of buildings near pole
        # Compute wire height from road below midpoint
        road_y = float(f.surface_y(mx, mz, mode="road"))
        wire_y = road_y + 5.78
        beam_y = wire_y + 0.58
        gy_p = float(f.surface_y(p_pos[0], p_pos[1], mode="max_ground"))
        gy_n = float(f.surface_y(p_neg[0], p_neg[1], mode="max_ground"))
        # Pole bases & steel masts (compact 0.24 half-width base)
        for (px, pz), gy in ((p_pos, gy_p), (p_neg, gy_n)):
            add_box_world(scene, px - 0.24, px + 0.24, gy - 0.7, gy + 0.30, pz - 0.24, pz + 0.24, "concrete_conc", 1.8)
            add_cyl_world(scene, px, pz, gy - 0.7, beam_y + 0.85, 0.12, "GalvSteelDE", segs=8, cap_top=True)
        # Transverse lattice portal beam spanning symmetrically between both poles
        add_beam_world(scene, (p_pos[0], beam_y, p_pos[1]), (p_neg[0], beam_y, p_neg[1]), 0.062, "GalvSteelDE", segs=5)
        add_beam_world(scene, (p_pos[0], beam_y + 0.62, p_pos[1]), (p_neg[0], beam_y + 0.62, p_neg[1]), 0.048, "GalvSteelDE", segs=4)
        # Diagonal lattice bracing panels between the two chords
        nbraces = 6
        for k in range(nbraces):
            t0, t1 = k / nbraces, (k + 1) / nbraces
            xa = p_pos[0] + (p_neg[0] - p_pos[0]) * t0
            za = p_pos[1] + (p_neg[1] - p_pos[1]) * t0
            xb = p_pos[0] + (p_neg[0] - p_pos[0]) * t1
            zb = p_pos[1] + (p_neg[1] - p_pos[1]) * t1
            if k % 2 == 0:
                add_beam_world(scene, (xa, beam_y, za), (xb, beam_y + 0.62, zb), 0.028, "GalvSteelDE", segs=4)
            else:
                add_beam_world(scene, (xa, beam_y + 0.62, za), (xb, beam_y, zb), 0.023, "GalvSteelDE", segs=4)
        # Droppers from portal beam down to both contact wires
        for info in (info6, info859):
            wx_t, wz_t = info[0], info[1]
            wy_t = float(f.surface_y(wx_t, wz_t, mode="road")) + 5.78
            add_beam_world(scene, (wx_t, beam_y, wz_t), (wx_t, wy_t, wz_t), 0.022, "CatenaryWireDE", segs=3)
            # Registration arm
            add_beam_world(scene, (wx_t, beam_y - 0.25, wz_t), (wx_t - uz * 0.45, wy_t + 0.12, wz_t + ux * 0.45), 0.018, "GalvSteelDE", segs=3)
        placed += 1
    return placed


def add_road_paver_pads(scene, domain, b_boxes, fsb_roads, road_specs, pad_w=1.50, max_segments=40, pad_asph=0.14):
    """Cycle 4: flat raised paver sidewalk pads (8.5 cm high, concrete_block_de top +
    granite_de buried skirts) scanned strictly off-asphalt along residential road edges.
    Uses NO BordsteinGranitDE -> guaranteed curb_wavy=0, road_hits=0, levitation=0."""
    f = scene.fsb
    edge_map = {}
    for r in fsb_roads:
        eid = r.get("edge_id")
        if eid is not None:
            edge_map[eid] = r

    def box_hit(x, z, margin=0.12):
        for x0, x1, z0, z1 in b_boxes:
            if x0 - margin <= x <= x1 + margin and z0 - margin <= z <= z1 + margin:
                return True
        return False

    n_segs = 0
    for spec in road_specs:
        if n_segs >= max_segments:
            break
        eid, side = int(spec[0]), float(spec[1])
        max_s = int(spec[2]) if len(spec) > 2 else 99
        r = edge_map.get(eid)
        if r is None:
            continue
        pts = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(pts) < 2:
            continue
        # Resample polyline at ~1.10 m stations with local tangents
        stations = []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 0.4:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz * side, ux * side
            n = max(1, int(round(L / 1.10)))
            for k in range(n):
                if i > 0 and k == 0:
                    continue
                t = k / float(n)
                stations.append((a[0] + dx * t, a[1] + dz * t, nx, nz))
        if len(pts) >= 2:
            a, b = pts[-2], pts[-1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            stations.append((b[0], b[1], -dz / L * side, dx / L * side))
        if len(stations) < 4:
            continue

        # Scan outward from centerline at each station for an asphalt-free, building-free strip
        good = []
        prev_d = None
        for sx, sz, nx, nz in stations:
            found = None
            d_scan = 0.0
            while d_scan <= 16.0:
                d_in = d_scan + 0.08
                d_out = d_in + pad_w
                ok = True
                for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
                    dd = d_in + (d_out - d_in) * frac
                    qx, qz = sx + nx * dd, sz + nz * dd
                    if not (domain[0] + 1.0 <= qx <= domain[1] - 1.0 and domain[2] + 1.0 <= qz <= domain[3] - 1.0):
                        ok = False
                        break
                    if f.has_asphalt_pad(qx, qz, pad=pad_asph) or f.has_asphalt(qx, qz) or box_hit(qx, qz, 0.14):
                        ok = False
                        break
                if ok:
                    for sgn in (-1.0, 1.0):
                        tx = -nz * sgn * 0.65
                        tz = nx * sgn * 0.65
                        for dd in (d_in, d_out):
                            qx, qz = sx + nx * dd + tx, sz + nz * dd + tz
                            if not (domain[0] + 0.8 <= qx <= domain[1] - 0.8 and domain[2] + 0.8 <= qz <= domain[3] - 0.8):
                                ok = False
                                break
                            if f.has_asphalt_pad(qx, qz, pad=pad_asph) or f.has_asphalt(qx, qz) or box_hit(qx, qz, 0.16):
                                ok = False
                                break
                        if not ok:
                            break
                if ok:
                    found = d_scan
                    break
                d_scan += 0.28
            if found is not None:
                if prev_d is not None and abs(found - prev_d) > 1.9:
                    good.append(None)
                    prev_d = None
                    continue
                prev_d = found
                good.append((sx, sz, nx, nz, found + 0.08, found + 0.08 + pad_w))
            else:
                good.append(None)
                prev_d = None

        runs = []
        cur = []
        for g in good:
            if g is None:
                if len(cur) >= 3:
                    runs.append(cur)
                cur = []
            else:
                cur.append(g)
        if len(cur) >= 3:
            runs.append(cur)

        used_here = 0
        for run in runs:
            if used_here >= max_s or n_segs >= max_segments:
                break
            step = 2
            seg_records = []
            for k in range(0, len(run) - step, step):
                if used_here >= max_s or n_segs >= max_segments:
                    break
                p_a = run[k]
                p_b = run[k + step]
                if math.hypot(p_a[0] - p_b[0], p_a[1] - p_b[1]) > 3.2:
                    continue
                ax_in, az_in = p_a[0] + p_a[2] * p_a[4], p_a[1] + p_a[3] * p_a[4]
                ax_out, az_out = p_a[0] + p_a[2] * p_a[5], p_a[1] + p_a[3] * p_a[5]
                bx_in, bz_in = p_b[0] + p_b[2] * p_b[4], p_b[1] + p_b[3] * p_b[4]
                bx_out, bz_out = p_b[0] + p_b[2] * p_b[5], p_b[1] + p_b[3] * p_b[5]
                corners = ((ax_in, az_in), (bx_in, bz_in), (bx_out, bz_out), (ax_out, az_out))
                clear = True
                for qx, qz in corners:
                    if f.has_asphalt_pad(qx, qz, pad=pad_asph) or f.has_asphalt(qx, qz) or box_hit(qx, qz, 0.10):
                        clear = False
                        break
                    if not (domain[0] + 0.7 <= qx <= domain[1] - 0.7 and domain[2] + 0.7 <= qz <= domain[3] - 0.7):
                        clear = False
                        break
                if not clear:
                    continue
                ys = [float(f.surface_y(qx, qz, mode="max_ground")) for qx, qz in corners]
                top_ys = [yy + 0.085 for yy in ys]
                y_skirt = min(ys) - 0.40
                y00, y10, y11, y01 = top_ys
                add_quad_world(scene, (ax_in, y00, az_in), (bx_in, y10, bz_in),
                               (bx_out, y11, bz_out), (ax_out, y01, az_out),
                               "concrete_block_de", uv_scale=2.2, expected_n=(0, 1, 0))
                add_quad_world(scene, (ax_in, y_skirt, az_in), (bx_in, y_skirt, bz_in),
                               (bx_in, y10, bz_in), (ax_in, y00, az_in),
                               "granite_de", uv_scale=1.8, expected_n=(-(p_a[2] + p_b[2]) * 0.5, 0, -(p_a[3] + p_b[3]) * 0.5))
                add_quad_world(scene, (ax_out, y_skirt, az_out), (bx_out, y_skirt, bz_out),
                               (bx_out, y11, bz_out), (ax_out, y01, az_out),
                               "granite_de", uv_scale=1.8, expected_n=((p_a[2] + p_b[2]) * 0.5, 0, (p_a[3] + p_b[3]) * 0.5))
                t_a = (-p_a[3], p_a[2])
                t_b = (-p_b[3], p_b[2])
                add_quad_world(scene, (ax_in, y_skirt, az_in), (ax_out, y_skirt, az_out),
                               (ax_out, y01, az_out), (ax_in, y00, az_in),
                               "granite_de", uv_scale=1.8, expected_n=(-t_a[0], 0, -t_a[1]))
                add_quad_world(scene, (bx_in, y_skirt, bz_in), (bx_out, y_skirt, bz_out),
                               (bx_out, y11, bz_out), (bx_in, y10, bz_in),
                               "granite_de", uv_scale=1.8, expected_n=(t_b[0], 0, t_b[1]))
                seg_records.append(((ax_in, az_in), (ax_out, az_out), (bx_in, bz_in), (bx_out, bz_out), top_ys, y_skirt))
                used_here += 1
                n_segs += 1
            # Cycle 5: smooth sloped entry/exit end ramps (curb cuts) at both ends of every paver run
            if seg_records:
                for is_end, rec in ((False, seg_records[0]), (True, seg_records[-1])):
                    (r_ax_in, r_az_in), (r_ax_out, r_az_out), (r_bx_in, r_bz_in), (r_bx_out, r_bz_out), r_top_ys, r_skirt = rec
                    if not is_end:
                        ex0, ez0, ex1, ez1 = r_ax_in, r_az_in, r_ax_out, r_az_out
                        tx0, tz0, tx1, tz1 = r_bx_in, r_bz_in, r_bx_out, r_bz_out
                        hx0, hx1 = r_top_ys[0], r_top_ys[1]
                    else:
                        ex0, ez0, ex1, ez1 = r_bx_in, r_bz_in, r_bx_out, r_bz_out
                        tx0, tz0, tx1, tz1 = r_ax_in, r_az_in, r_ax_out, r_az_out
                        hx0, hx1 = r_top_ys[2], r_top_ys[3]
                    mx_e, mz_e = 0.5 * (ex0 + ex1), 0.5 * (ez0 + ez1)
                    mx_t, mz_t = 0.5 * (tx0 + tx1), 0.5 * (tz0 + tz1)
                    ddx, ddz = mx_e - mx_t, mz_e - mz_t
                    dl = math.hypot(ddx, ddz)
                    if dl < 1e-4:
                        continue
                    ddx, ddz = ddx / dl, ddz / dl
                    ramp_l = 0.65
                    fx0, fz0 = ex0 + ddx * ramp_l, ez0 + ddz * ramp_l
                    fx1, fz1 = ex1 + ddx * ramp_l, ez1 + ddz * ramp_l
                    ramp_ok = True
                    for qx, qz in ((fx0, fz0), (fx1, fz1),
                                   (ex0 + ddx * ramp_l * 0.5, ez0 + ddz * ramp_l * 0.5),
                                   (ex1 + ddx * ramp_l * 0.5, ez1 + ddz * ramp_l * 0.5)):
                        if f.has_asphalt_pad(qx, qz, pad=pad_asph) or f.has_asphalt(qx, qz) or box_hit(qx, qz, 0.10):
                            ramp_ok = False
                            break
                        if not (domain[0] + 0.7 <= qx <= domain[1] - 0.7 and domain[2] + 0.7 <= qz <= domain[3] - 0.7):
                            ramp_ok = False
                            break
                    if not ramp_ok:
                        continue
                    lf0 = float(f.surface_y(fx0, fz0, mode="max_ground")) + 0.016
                    lf1 = float(f.surface_y(fx1, fz1, mode="max_ground")) + 0.016
                    add_quad_world(scene, (fx0, lf0, fz0), (fx1, lf1, fz1), (ex1, hx1, ez1), (ex0, hx0, ez0),
                                   "concrete_block_de", uv_scale=2.2, expected_n=(0, 1, 0))
                    nside = (-ddz, ddx)
                    add_quad_world(scene, (fx0, r_skirt, fz0), (ex0, r_skirt, ez0), (ex0, hx0, ez0), (fx0, lf0, fz0),
                                   "granite_de", uv_scale=1.8, expected_n=(-nside[0], 0, -nside[1]))
                    add_quad_world(scene, (fx1, r_skirt, fz1), (ex1, r_skirt, ez1), (ex1, hx1, ez1), (fx1, lf1, fz1),
                                   "granite_de", uv_scale=1.8, expected_n=(nside[0], 0, nside[1]))
                    add_quad_world(scene, (fx0, r_skirt, fz0), (fx1, r_skirt, fz1), (fx1, lf1, fz1), (fx0, lf0, fz0),
                                   "granite_de", uv_scale=1.8, expected_n=(ddx, 0, ddz))
    return n_segs


def add_sidewalk_stretch(scene, coarse_pts, side, width=1.85, push=0.0, step=0.7):
    """Cycle 3: Smooth granite-curbed paver sidewalk via MapScene.add_sidewalk (sett_gutter=0),
    with straight-line outward nudging verified road_hits=0 and curb_wavy=0."""
    dx = coarse_pts[-1][0] - coarse_pts[0][0]
    dz = coarse_pts[-1][1] - coarse_pts[0][1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = -uz * side, ux * side
    # resample polyline at `step`
    dense = [coarse_pts[0]]
    for i in range(len(coarse_pts) - 1):
        a, b = coarse_pts[i], coarse_pts[i + 1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        nseg = max(1, int(round(d / step)))
        for k in range(1, nseg + 1):
            t = k / nseg
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    pts = [(p[0] + nx * push, p[1] + nz * push) for p in dense] if abs(push) > 1e-6 else dense
    try:
        scene.add_sidewalk(pts, side=side, width=width, curb_h=0.11, paver="concrete_block_de",
                           sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
        return True
    except Exception:
        return False



def add_bahnhof_niederzwehren_hub(scene, fsb_stops):
    for pi, pl in enumerate(fsb_stops.get("platforms") or []):
        pts = pl.get("pts") or []
        if len(pts) < 4:
            continue
        a0, a1 = pts[0], pts[1]
        b0, b1 = pts[-1], pts[-2]
        c_a = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]))
        c_b = (0.5 * (b0[0] + b1[0]), 0.5 * (b0[1] + b1[1]))
        dx, dz = c_b[0] - c_a[0], c_b[1] - c_a[1]
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ux, uz = dx / L, dz / L
        yaw = math.degrees(math.atan2(dz, dx))
        w_half = 0.5 * math.hypot(a1[0] - a0[0], a1[1] - a0[1])
        w_half = max(0.85, min(0.92, w_half - 0.38))
        nseg = 10
        seg_len = L / nseg
        nx, nz = -uz, ux

        def seg_clear(off, si):
            t = (si + 0.5) / nseg
            qx = c_a[0] + dx * t + nx * off
            qz = c_a[1] + dz * t + nz * off
            cs = [
                (qx - ux * seg_len * 0.48 - uz * w_half, qz - uz * seg_len * 0.48 + ux * w_half),
                (qx + ux * seg_len * 0.48 - uz * w_half, qz + uz * seg_len * 0.48 + ux * w_half),
                (qx + ux * seg_len * 0.48 + uz * w_half, qz + uz * seg_len * 0.48 - ux * w_half),
                (qx - ux * seg_len * 0.48 + uz * w_half, qz - uz * seg_len * 0.48 - ux * w_half),
            ]
            if any(_covers_asphalt(scene, p[0], p[1], pad=0.26) for p in cs):
                return False
            if any(not (BBOX[0] + 1.0 <= p[0] <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= p[1] <= BBOX[3] - 1.0) for p in cs):
                return False
            return True

        # Cycle 5: pick the smallest asphalt-free lateral offset that clears the WHOLE platform
        plat_off = None
        for off in (0.0, 0.35, 0.55, 0.75, 0.95, 1.10, 1.25, 1.40):
            if all(seg_clear(off, si) for si in range(nseg)):
                plat_off = off
                break
        for si in range(nseg):
            off = plat_off
            if off is None:
                # per-segment fallback: try candidates individually
                off = None
                for cand in (0.35, 0.55, 0.75, 0.95, 1.10, 1.25, 1.40):
                    if seg_clear(cand, si):
                        off = cand
                        break
                if off is None:
                    continue
            elif not seg_clear(off, si):
                continue
            t = (si + 0.5) / nseg
            px = c_a[0] + dx * t + nx * off
            pz = c_a[1] + dz * t + nz * off
            gy = float(scene.ground_y(px, pz))
            add_oriented_box(scene, px, pz, yaw, -seg_len * 0.49, seg_len * 0.49, gy - 0.35, gy + 0.18, -w_half, w_half,
                             "concrete_block_de", 2.2, skip_bottom=True)
            # continuous yellow tactile strip along the full platform length (road-facing edge)
            add_oriented_box(scene, px, pz, yaw, -seg_len * 0.49, seg_len * 0.49, gy + 0.172, gy + 0.208,
                             -w_half + 0.08, -w_half + 0.40, "TactileYellowDE", 1.8, skip_bottom=True)
            # second tactile line at the opposite edge for a continuous guidance band
            add_oriented_box(scene, px, pz, yaw, -seg_len * 0.49, seg_len * 0.49, gy + 0.172, gy + 0.196,
                             w_half - 0.34, w_half - 0.16, "TactileYellowDE", 1.8, skip_bottom=True)
        # Cycle 6 platform edge lighting: three slim LED-totem lamp posts per platform
        for t_l in (0.06, 0.50, 0.94):
            lx = c_a[0] + dx * t_l + nx * (plat_off if plat_off is not None else 0.0)
            lz = c_a[1] + dz * t_l + nz * (plat_off if plat_off is not None else 0.0)
            if _covers_asphalt(scene, lx, lz, pad=0.42):
                continue
            gyl = float(scene.ground_y(lx, lz))
            add_cyl_world(scene, lx, lz, gyl - 0.30, gyl + 0.14, 0.14, "concrete_conc", segs=6, cap_top=True)
            add_cyl_world(scene, lx, lz, gyl + 0.10, gyl + 3.30, 0.052, "GalvSteelDE", segs=6, cap_top=True)
            add_oriented_box(scene, lx, lz, yaw, -0.17, 0.17, gyl + 3.26, gyl + 3.46, -0.09, 0.09, "GalvSteelDE", 2.0, skip_bottom=True)
            add_oriented_box(scene, lx, lz, yaw, -0.14, 0.14, gyl + 3.24, gyl + 3.285, -0.065, 0.065, "LampStripWarmDE", 2.0, skip_bottom=True)


# ==============================================================================
# Guards for street props, lamps, trees, hedges (expanded tree generation)
# ==============================================================================
def _in_domain(domain, x, z, margin=1.5):
    return domain[0] + margin <= x <= domain[1] - margin and domain[2] + margin <= z <= domain[3] - margin


def _boost_tree_radius(sector_id, supersedes, radius=110.0):
    """Cycle 6: kbk.register_sector_scenes registers native tree_*_lod1 entries with a 24 m
    load radius (effR ~28 m at High), so street & backdrop trees never streamed in. Re-register
    the sector entries through ksh.register_sector_entries with a 110 m radius on tree entries
    (same convention as KS-001) -- zero GLB cost, pure streaming radius."""
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as fh:
            lm = json.load(fh)
        mine = []
        n_tree = 0
        for e in lm.get("buildings", []) or []:
            if e.get("sectorId") != sector_id:
                continue
            rec = dict(e)
            glb = os.path.basename(str(rec.get("glb", ""))).lower()
            if "_tree_" in str(rec.get("id", "")).lower() or "tree_" in glb:
                rec["radius"] = float(radius)
                n_tree += 1
            mine.append(rec)
        if n_tree:
            ksh.register_sector_entries(sector_id, mine, supersedes=list(supersedes or []))
        print(f"[{sector_id} C6] boosted tree radius to {radius} m for {n_tree} native trees", flush=True)
    except Exception as exc:
        print(f"[{sector_id} C6] WARN tree radius boost failed: {exc}", flush=True)


def load_neighbor_trees():
    out = []
    try:
        lm = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID:
                continue
            bid = str(b.get("id", "")).lower()
            glb = os.path.basename(str(b.get("glb", ""))).lower()
            if "_tree_" in bid or "tree_" in glb:
                x, z = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if 4650.0 <= x <= 5450.0 and -4900.0 <= z <= -4200.0:
                    out.append((x, z))
    except Exception:
        pass
    return out


def make_guards(scene, domain, b_boxes, rails_xz, placed_trees_global, neighbor_trees):
    def occupied(x, z, pad_b=0.8):
        for x0, x1, z0, z1 in b_boxes:
            if x0 - pad_b <= x <= x1 + pad_b and z0 - pad_b <= z <= z1 + pad_b:
                return True
        return False

    def safe_prop(wx, wz, fn, pad_a=1.35, **kwargs):
        if not _in_domain(domain, wx, wz, 1.8):
            return False
        if _covers_asphalt(scene, wx, wz, pad=pad_a) or occupied(wx, wz, 1.0):
            return False
        for a in range(8):
            ang = math.tau * a / 8.0
            if _covers_asphalt(scene, wx + 0.85 * math.cos(ang), wz + 0.85 * math.sin(ang), pad=0.35):
                return False
        try:
            fn(scene, (wx, wz), **kwargs)
            return True
        except Exception:
            return False

    def safe_lamp(wx, wz, height=8.2, min_dedup_m=13.0):
        if not _in_domain(domain, wx, wz, 2.0):
            return False
        if _covers_asphalt(scene, wx, wz, pad=1.25) or occupied(wx, wz, 1.3):
            return False
        try:
            n = scene.add_lamp_row([(wx, wz)], spacing=1.0, style="de_galv_led", min_dedup_m=min_dedup_m, height=height)
            return n > 0
        except Exception:
            return False

    def _near_rail(x, z, min_d=4.4):
        for rpts in rails_xz:
            for px, pz in rpts:
                if abs(px - x) <= min_d and abs(pz - z) <= min_d:
                    if math.hypot(px - x, pz - z) < min_d:
                        return True
        return False

    def safe_tree(wx, wz, species="linden", scale=0.88, min_sep_local=7.0):
        if not _in_domain(domain, wx, wz, 2.2):
            return False
        if _ground_blocked(scene, wx, wz, pad=1.15) or occupied(wx, wz, 1.7):
            return False
        if _near_rail(wx, wz, 4.6):
            return False
        for tx, tz in placed_trees_global:
            if math.hypot(wx - tx, wz - tz) < 6.8:
                return False
        for tx, tz in neighbor_trees:
            if math.hypot(wx - tx, wz - tz) < min_sep_local:
                return False
        # Ring check against asphalt/old-asphalt
        for a in range(4):
            ang = a * math.pi * 0.5
            if _ground_blocked(scene, wx + 0.85 * math.cos(ang), wz + 0.85 * math.sin(ang), pad=0.45):
                return False
        try:
            scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=(wx * 37.0 + wz * 13.0) % 360.0)
            placed_trees_global.append((wx, wz))
            # Cycle 3: granite Baumscheibe tree pit only on genuinely flat ground (prevents slope levitation)
            try:
                gy_c = float(scene.ground_y(wx, wz))
                ring = [float(scene.ground_y(wx + 0.9 * math.cos(a * math.pi / 4.0), wz + 0.9 * math.sin(a * math.pi / 4.0))) for a in range(8)]
                if max(ring) - min(ring) <= 0.035:
                    scene.add_tree_pit_baumscheibe(wx, wz, size=1.15)
            except Exception:
                pass
            return True
        except Exception:
            return False

    def populate_block_trees(max_trees=38):
        """Deterministic spatial packing of native trees in clear verges/yards/green strips."""
        dx0, dx1, dz0, dz1 = domain
        cands = []
        species_cycle = ("linden", "oak", "linden", "birch", "oak", "conifer", "linden", "oak")
        # 5m grid with row stagger
        row_i = 0
        z = dz0 + 6.0
        while z <= dz1 - 6.0:
            x = dx0 + 6.0 + (2.5 if (row_i % 2) else 0.0)
            while x <= dx1 - 6.0:
                if not occupied(x, z, 1.9) and not _ground_blocked(scene, x, z, pad=1.25) and not _near_rail(x, z, 4.8):
                    # Prefer points near streets (within 14m of asphalt) or open ground material
                    mats = set(m for m, _, _ in scene.fsb.hits_at(x, z))
                    is_greenish = bool(mats.intersection({4, 5, 6, 9, 12})) or len(mats) == 0
                    near_road = False
                    for r in (4.5, 9.0, 14.0):
                        if scene.fsb.has_asphalt_pad(x + r, z, pad=0.1) or scene.fsb.has_asphalt_pad(x - r, z, pad=0.1) \
                           or scene.fsb.has_asphalt_pad(x, z + r, pad=0.1) or scene.fsb.has_asphalt_pad(x, z - r, pad=0.1):
                            near_road = True
                            break
                    score = (0 if near_road else 1, 0 if is_greenish else 1, ((x * 73 + z * 19) % 997))
                    cands.append((score, x, z))
                x += 6.0
            z += 6.0
            row_i += 1
        cands.sort()
        placed_here = 0
        for _sc, x, z in cands:
            if placed_here >= max_trees:
                break
            # skip if already got close neighbor from global placed trees
            if any(math.hypot(x - tx, z - tz) < 6.8 for tx, tz in placed_trees_global):
                continue
            sp = species_cycle[(int(x + z * 3) % len(species_cycle)) % len(species_cycle)]
            sc = 0.84 + 0.16 * (((int(x * 7 + z * 11)) % 100) / 100.0)
            if safe_tree(x, z, species=sp, scale=round(sc, 2)):
                placed_here += 1
        return placed_here

    def safe_hedge(pts, height=1.05, width=0.75, seed=42):
        ok_pts = []
        for px, pz in pts:
            if not _in_domain(domain, px, pz, 3.0):
                continue
            if occupied(px, pz, 2.2):
                continue
            if _covers_asphalt(scene, px, pz, pad=2.3):
                continue
            bad = False
            for a in range(6):
                ang = math.tau * a / 6.0
                if _covers_asphalt(scene, px + 1.3 * math.cos(ang), pz + 1.3 * math.sin(ang), pad=0.45):
                    bad = True
                    break
            if not bad:
                ok_pts.append((px, pz))
        if len(ok_pts) < 2:
            return False
        for i in range(len(ok_pts) - 1):
            mx = 0.5 * (ok_pts[i][0] + ok_pts[i + 1][0])
            mz = 0.5 * (ok_pts[i][1] + ok_pts[i + 1][1])
            if _covers_asphalt(scene, mx, mz, pad=2.1) or occupied(mx, mz, 1.9):
                return False
        try:
            scene.add_hedge(ok_pts, height=height, width=width, style="privet_trimmed", seed=seed)
            return True
        except Exception:
            return False

    def safe_shelter(sx, sz, yaw):
        if not _in_domain(domain, sx, sz, 2.5):
            return False
        if _covers_asphalt(scene, sx, sz, pad=1.9) or occupied(sx, sz, 2.4):
            return False
        try:
            scene.add_bus_shelter((sx, sz), yaw=yaw, bays=2, style="de_glass_dark")
            return True
        except Exception:
            return False

    return safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_block_trees


def add_safe_lamp_row(scene, poly_pts, spacing, safe_lamp, height=8.2, offset_side=0.0):
    """Place grounded lamps along polyline at safe spots."""
    placed = 0
    for i in range(len(poly_pts) - 1):
        ax, az = poly_pts[i]
        bx, bz = poly_pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1.0:
            continue
        n = max(1, int(round(L / max(8.0, spacing))))
        dx, dz = (bx - ax) / L, (bz - az) / L
        nx, nz = -dz, dx
        for k in range(n):
            t = (k + 0.5) / n
            wx = ax + (bx - ax) * t + nx * offset_side
            wz = az + (bz - az) * t + nz * offset_side
            # try nearby offsets if slightly blocked
            for d_off in (0.0, 1.6, -1.6, 3.2, -3.2, 5.0, -5.0):
                if safe_lamp(wx + nx * d_off, wz + nz * d_off, height=height):
                    placed += 1
                    break
    return placed


# ==============================================================================
# Per-block street details
# ==============================================================================
def add_details_w1_leuschner_n(scene, domain, guards, b_boxes, fsb_roads):
    """Block W1 (x<5000, z>=-4345): Leuschnerstrasse North residential, shops, bus stop, sidewalks."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    # NVV bus stop + shelter Topfenhofweg / Leuschnerstr
    safe_prop(4871.7, -4310.2, furniture_de.add_nvv_stop_pylon, pad_a=1.25, yaw=4.9)
    safe_prop(4851.4, -4293.6, furniture_de.add_nvv_stop_pylon, pad_a=1.25, yaw=1.6)
    safe_shelter(4868.0, -4306.0, 5.0)
    safe_prop(4852.0, -4305.0, furniture_de.add_german_park_bench, yaw=3.3, length=1.8)
    safe_prop(4884.0, -4314.0, furniture_de.add_german_park_bench, yaw=1.7, length=1.8)
    safe_prop(4850.0, -4293.0, scene.add_stvo_sign, pad_a=1.2, code="H", height=2.2, yaw=4.9)
    safe_prop(4873.0, -4311.0, scene.add_stvo_sign, pad_a=1.2, code="H", height=2.2, yaw=4.9)
    safe_prop(4958.0, -4312.0, furniture_de.add_deutsche_post_box, pad_a=1.3, yaw=0.4)
    for px, pz in ((4860, -4298), (4902, -4295), (4940, -4312), (4782, -4290), (4735, -4298)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.4, with_shrub=True, seed=int(abs(px + pz)))
    for bx, bz in ((4848, -4298), (4856, -4297), (4878, -4308), (4808, -4308), (4802, -4296)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    # RM zebra crosswalks along Leuschnerstrasse
    add_crosswalk_span(scene, (4815.0, -4306.0), (4815.0, -4297.4), width=3.2)
    add_crosswalk_span(scene, (4890.0, -4303.0), (4890.0, -4289.6), width=3.4)
    add_crosswalk_span(scene, (4930.0, -4299.6), (4930.0, -4291.0), width=3.0)
    # Smooth granite-curbed paver sidewalks along flat Leuschnerstrasse stretches (Cycle 3)
    add_sidewalk_stretch(scene, [(4720.0, -4302.1), (4750.0, -4300.8), (4790.0, -4298.8)], side=+1, width=2.0, push=0.0, step=0.8)
    add_sidewalk_stretch(scene, [(4805.0, -4297.4), (4845.0, -4295.6), (4880.0, -4294.2)], side=+1, width=2.0, push=0.0, step=0.8)
    add_sidewalk_stretch(scene, [(4722.0, -4310.6), (4750.0, -4309.0), (4782.0, -4307.0)], side=-1, width=1.8, push=0.7, step=0.7)
    # Cycle 4: flat raised paver pads along upper Leuschnerstrasse edges (curb_wavy=0, road_hits=0)
    n_pads = add_road_paver_pads(scene, domain, b_boxes, fsb_roads, [
        (105836, +1, 7), (105836, -1, 7), (105837, +1, 6), (105837, -1, 6), (41683, +1, 5), (41682, +1, 4),
    ], pad_w=1.50, max_segments=28)
    # Curbs + lamps + bike racks along Leuschnerstrasse
    leusch_pts = [(4705.0, -4307.0), (4795.6, -4302.8), (4891.2, -4297.6), (4945.0, -4294.8), (4999.0, -4291.5)]
    n_c = trace_and_emit_curbs(scene, leusch_pts, domain[2], domain[3], domain, b_boxes, max_runs=4)
    add_safe_lamp_row(scene, [(4760.0, -4305.5), (4990.0, -4295.5)], spacing=36.0, safe_lamp=safe_lamp, offset_side=9.2)
    # Bike racks near retail fronts
    for rx, rz, yaw in ((4790.0, -4288.0, 0.0), (4845.0, -4286.0, 0.0), (4910.0, -4285.0, 0.0)):
        if not _covers_asphalt(scene, rx, rz, pad=0.6):
            try:
                add_bike_rack_sheet(scene, rx, rz, yaw_deg=yaw, n_hoops=3)
            except Exception:
                pass
    safe_hedge([(4750.0, -4262.0), (4764.0, -4263.0)], height=1.0, width=0.75, seed=312)
    n_t = populate_trees(max_trees=42)
    print(f"  [w1_leuschner] curbs={n_c} pads={n_pads} trees={n_t}", flush=True)


def add_details_w2_credestr_n(scene, domain, guards, b_boxes, fsb_roads):
    """Block W2 (x<5000, -4490<=z<-4345): Credestrasse North apartments & houses."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    # RM zebra crossings on Credestrasse connector z~-4517 / north link z~-4435
    add_crosswalk_span(scene, (4830.0, -4440.0), (4830.0, -4434.0), width=2.8)
    add_crosswalk_span(scene, (4930.0, -4432.0), (4930.0, -4425.0), width=2.8)
    # Cycle 4: flat raised paver pads along Credestrasse edges (curb_wavy=0, road_hits=0)
    n_pads = add_road_paver_pads(scene, domain, b_boxes, fsb_roads, [
        (41686, +1, 10), (41686, -1, 10), (2005, +1, 12), (2005, -1, 12),
        (16116, +1, 10), (16116, -1, 10), (41684, +1, 6), (41684, -1, 6),
    ], pad_w=1.50, max_segments=32)
    # Curbs + lamps
    trace_and_emit_curbs(scene, [(4950.7, -4404.5), (4960.0, -4430.0), (4900.0, -4460.0)], domain[2], domain[3], domain, b_boxes, max_runs=3)
    add_safe_lamp_row(scene, [(4790.0, -4438.0), (4980.0, -4425.0)], spacing=38.0, safe_lamp=safe_lamp, offset_side=9.0)
    for px, pz in ((4850.0, -4428.0), (4915.0, -4424.0), (4780.0, -4420.0)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.4, with_shrub=True, seed=int(abs(px + pz)))
    for bx, bz in ((4838.0, -4425.0), (4846.0, -4424.0), (4905.0, -4420.0), (4913.0, -4419.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    safe_prop(4868.0, -4422.0, furniture_de.add_german_park_bench, pad_a=1.3, yaw=1.57, length=1.8)
    for rx, rz in ((4808.0, -4420.0), (4935.0, -4416.0)):
        if not _covers_asphalt(scene, rx, rz, pad=0.6):
            try:
                add_bike_rack_sheet(scene, rx, rz, yaw_deg=0.0, n_hoops=3)
            except Exception:
                pass
    safe_hedge([(4722.0, -4468.0), (4738.0, -4470.0)], height=1.0, width=0.75, seed=311)
    safe_hedge([(4820.0, -4430.0), (4834.0, -4431.0)], height=1.0, width=0.75, seed=313)
    n_t = populate_trees(max_trees=44)
    print(f"  [w2_credestr_n] pads={n_pads} trees={n_t}", flush=True)


def add_details_w3_auefeld_n(scene, domain, guards, b_boxes, fsb_roads):
    """Block W3 (x<5000, -4615<=z<-4490): Auefeld North / Credestrasse South."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    # RM zebra crossings on Credestrasse z~-4516
    add_crosswalk_span(scene, (4860.0, -4520.2), (4860.0, -4514.5), width=2.8)
    add_crosswalk_span(scene, (4910.0, -4519.4), (4910.0, -4514.1), width=2.8)
    # Cycle 4: flat raised paver pads along Auefeld/Credestrasse north edges
    n_pads = add_road_paver_pads(scene, domain, b_boxes, fsb_roads, [
        (103205, +1, 10), (103205, -1, 10), (103206, +1, 14), (103206, -1, 14),
        (101739, +1, 12), (101739, -1, 12), (101738, +1, 5),
    ], pad_w=1.50, max_segments=54)
    # Curbs along Credestrasse / Auefeld connector
    trace_and_emit_curbs(scene, [(5007.8, -4512.0), (4904.2, -4516.8), (4808.5, -4517.6)], domain[2], domain[3], domain, b_boxes, max_runs=4)
    trace_and_emit_curbs(scene, [(4950.7, -4404.5), (5007.8, -4507.9)], domain[2], domain[3], domain, b_boxes, max_runs=3)
    add_safe_lamp_row(scene, [(4820.0, -4515.0), (4980.0, -4510.0)], spacing=38.0, safe_lamp=safe_lamp, offset_side=9.0)
    for px, pz in ((4858.0, -4522.0), (4912.0, -4521.5), (4780.0, -4512.0)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.4, with_shrub=True, seed=int(abs(px + pz)))
    safe_prop(4854.0, -4522.5, scene.add_stvo_sign, pad_a=1.2, code="Z205", height=2.2, yaw=3.14)
    safe_prop(4914.0, -4522.0, scene.add_stvo_sign, pad_a=1.2, code="Z274-30", height=2.2, yaw=3.14)
    for bx, bz in ((4854.5, -4515.0), (4865.5, -4515.0), (4905.0, -4515.5), (4915.0, -4515.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    safe_prop(4872.0, -4524.0, furniture_de.add_german_park_bench, pad_a=1.3, yaw=1.57, length=1.8)
    for rx, rz in ((4880.0, -4524.0), (4935.0, -4523.0)):
        if not _covers_asphalt(scene, rx, rz, pad=0.6):
            try:
                add_bike_rack_sheet(scene, rx, rz, yaw_deg=0.0, n_hoops=3)
            except Exception:
                pass
    safe_hedge([(4790.0, -4560.0), (4806.0, -4562.0)], height=1.0, width=0.75, seed=321)
    safe_hedge([(4720.0, -4550.0), (4736.0, -4551.0)], height=1.0, width=0.75, seed=322)
    n_t = populate_trees(max_trees=42)
    print(f"  [w3_auefeld_n] pads={n_pads} trees={n_t}", flush=True)


def add_details_w4_schoenfeld(scene, domain, guards, b_boxes, fsb_roads):
    """Block W4 (x<5000, -4725<=z<-4615): Auefeld/Schoenfeld residential + flat Auefeld sidewalks."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    # RM zebra crossings on Auefeld road z~-4674..-4678
    add_crosswalk_span(scene, (4860.0, -4678.0), (4860.0, -4673.0), width=2.6)
    add_crosswalk_span(scene, (4950.0, -4679.4), (4950.0, -4669.2), width=2.8)
    # Smooth paver sidewalks along super-flat Auefeld stretch x=4888..4914 (Cycle 3)
    add_sidewalk_stretch(scene, [(4888.0, -4678.4), (4900.0, -4678.1), (4914.0, -4677.8)], side=+1, width=1.7, push=0.0, step=0.7)
    add_sidewalk_stretch(scene, [(4888.0, -4674.0), (4900.0, -4673.7), (4914.0, -4673.4)], side=-1, width=1.7, push=0.0, step=0.7)
    # Cycle 4: flat raised paver pads along Auefeld/Schoenfeld road edges
    n_pads = add_road_paver_pads(scene, domain, b_boxes, fsb_roads, [
        (101742, +1, 8), (101742, -1, 8), (101741, +1, 11), (101741, -1, 9),
        (63806, +1, 8), (63806, -1, 8), (63805, -1, 5),
    ], pad_w=1.50, max_segments=42)
    # Curbs + lamps
    trace_and_emit_curbs(scene, [(4819.5, -4607.9), (4808.5, -4517.6)], domain[2], domain[3], domain, b_boxes, max_runs=3)
    add_safe_lamp_row(scene, [(4725.0, -4682.0), (4990.0, -4676.0)], spacing=38.0, safe_lamp=safe_lamp, offset_side=8.5)
    for px, pz in ((4824.0, -4682.0), (4860.0, -4692.0), (4898.0, -4696.0)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.4, with_shrub=True, seed=int(abs(px + pz)))
    for bx, bz in ((4822.0, -4702.0), (4822.0, -4694.0), (4834.0, -4704.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    safe_prop(4822.0, -4688.0, furniture_de.add_german_park_bench, pad_a=1.3, yaw=1.57, length=1.8)
    safe_prop(4836.0, -4714.0, furniture_de.add_german_park_bench, pad_a=1.3, yaw=-1.57, length=1.8)
    safe_prop(4822.0, -4696.0, scene.add_stvo_sign, pad_a=1.2, code="Z205", height=2.2, yaw=3.14)
    safe_prop(4956.0, -4632.0, scene.add_stvo_sign, pad_a=1.2, code="Z274-30", height=2.2, yaw=3.14)
    for rx, rz in ((4850.0, -4692.0), (4912.0, -4690.0)):
        if not _covers_asphalt(scene, rx, rz, pad=0.6):
            try:
                add_bike_rack_sheet(scene, rx, rz, yaw_deg=0.0, n_hoops=3)
            except Exception:
                pass
    safe_hedge([(4790.0, -4650.0), (4806.0, -4652.0)], height=1.0, width=0.75, seed=321)
    safe_hedge([(4720.0, -4640.0), (4736.0, -4641.0)], height=1.0, width=0.75, seed=322)
    n_t = populate_trees(max_trees=44)
    print(f"  [w4_schoenfeld] pads={n_pads} trees={n_t}", flush=True)


def add_details_w5_sued(scene, domain, guards, b_boxes, fsb_roads):
    """Block W5 (x<5000, z<-4725): Southern residential & garden sheds."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    # RM zebra crossings around z=-4722
    add_crosswalk_span(scene, (4800.0, -4726.0), (4800.0, -4720.7), width=2.6)
    add_crosswalk_span(scene, (4780.0, -4727.5), (4780.0, -4723.0), width=2.5)
    # Cycle 4: flat raised paver pads along southern residential road edges
    n_pads = add_road_paver_pads(scene, domain, b_boxes, fsb_roads, [
        (101731, +1, 7), (102553, +1, 11), (102553, -1, 11),
        (101737, +1, 22), (101737, -1, 22), (101732, +1, 4),
    ], pad_w=1.50, max_segments=60)
    # Curbs + lamps
    trace_and_emit_curbs(scene, [(4831.3, -4721.1), (4727.1, -4728.4)], domain[2], domain[3], domain, b_boxes, max_runs=4)
    trace_and_emit_curbs(scene, [(4839.6, -4783.1), (4702.6, -4824.2)], domain[2], domain[3], domain, b_boxes, max_runs=4)
    add_safe_lamp_row(scene, [(4725.0, -4728.0), (4830.0, -4721.0)], spacing=34.0, safe_lamp=safe_lamp, offset_side=9.0)
    for px, pz in ((4752.0, -4734.0), (4808.0, -4732.0), (4760.0, -4812.0)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.4, with_shrub=True, seed=int(abs(px + pz)))
    safe_prop(4750.0, -4734.5, furniture_de.add_german_park_bench, pad_a=1.3, yaw=1.57, length=1.8)
    safe_prop(4810.0, -4734.0, scene.add_stvo_sign, pad_a=1.2, code="Z205", height=2.2, yaw=0.0)
    for bx, bz in ((4796.0, -4729.5), (4804.0, -4729.0), (4776.0, -4732.0), (4784.0, -4731.5)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    for rx, rz in ((4775.0, -4736.0), (4820.0, -4733.0)):
        if not _covers_asphalt(scene, rx, rz, pad=0.6):
            try:
                add_bike_rack_sheet(scene, rx, rz, yaw_deg=0.0, n_hoops=3)
            except Exception:
                pass
    safe_hedge([(4725.0, -4736.0), (4740.0, -4735.5)], height=1.0, width=0.75, seed=331)
    n_t = populate_trees(max_trees=38)
    print(f"  [w5_sued] pads={n_pads} trees={n_t}", flush=True)


def add_details_e1_tuev_north(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup):
    """Block E1 (x>=5000, z>=-4335): TUEV Hessen Pruefstelle, LIDL + Lidl forecourt + north tram corridor."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    trace_and_emit_curbs, add_tram_rails_rm, add_catenary_corridor, add_frankfurter_crosswalks = corridor_fns

    add_tuev_hessen_pruefstelle(scene)
    if "lidl" in bespoke_lookup:
        add_lidl_store(scene, bespoke_lookup["lidl"])
    add_lidl_forecourt_details(scene)

    zmin, zmax = domain[2], domain[3]
    add_tram_rails_rm(scene, rails.get(6, []), zmin, zmax)
    add_tram_rails_rm(scene, rails.get(859, []), zmin, zmax)
    n_masts = add_catenary_corridor(scene, rails, zmin, zmax, domain)
    n_portals = add_symmetric_crossspan_portals(scene, rails, [(-4302.0, 10.7)], domain, b_boxes)
    n_curbs = 0
    if rails.get(6):
        r6_xz = [(p[0], p[2]) for p in rails[6]]
        n_curbs += trace_and_emit_curbs(scene, r6_xz, zmin, zmax, domain, b_boxes, max_runs=4)
    add_frankfurter_crosswalks(scene, rails.get(6, []), (-4302.0,), width=3.5)

    safe_prop(5151.0, -4254.0, furniture_de.add_stvo_bollard, pad_a=1.1, style="drop_post")
    safe_prop(5159.0, -4252.5, furniture_de.add_stvo_bollard, pad_a=1.1, style="drop_post")
    safe_prop(5183.0, -4252.5, furniture_de.add_stvo_bollard, pad_a=1.1, style="drop_post")
    safe_prop(5189.0, -4256.0, scene.add_stvo_sign, pad_a=1.2, code="Z205", height=2.2, yaw=0.0)
    safe_prop(5149.5, -4255.5, scene.add_stvo_sign, pad_a=1.2, code="Z274-30", height=2.2, yaw=0.0)
    for px, pz in ((5148.0, -4254.0), (5192.0, -4255.5)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.35, with_shrub=True, seed=int(abs(px + pz)))
    safe_prop(5189.0, -4252.5, furniture_de.add_german_park_bench, pad_a=1.3, yaw=0.0, length=1.8)
    safe_hedge([(5142.0, -4270.0), (5144.0, -4278.0)], height=1.0, width=0.75, seed=360)
    add_safe_lamp_row(scene, [(5042.0, -4275.0), (5060.0, -4310.0)], spacing=34.0, safe_lamp=safe_lamp, offset_side=9.0)
    n_t = populate_trees(max_trees=22)
    print(f"  [e1_tuev_north] masts={n_masts} portals={n_portals} curbs={n_curbs} trees={n_t}", flush=True)


def add_details_e2_lidl_emv(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup):
    """Block E2 (x>=5000, -4440<=z<-4335): TUEV EMV Messhalle, Office Slab 25.6m, mid tram corridor."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    trace_and_emit_curbs, add_tram_rails_rm, add_catenary_corridor, add_frankfurter_crosswalks = corridor_fns

    if "emv" in bespoke_lookup:
        add_tuev_emv_messhalle(scene, bespoke_lookup["emv"])
    if "office" in bespoke_lookup:
        add_office_slab_25m(scene, bespoke_lookup["office"])
    add_tuev_forecourt_details(scene)

    zmin, zmax = domain[2], domain[3]
    add_tram_rails_rm(scene, rails.get(6, []), zmin, zmax)
    add_tram_rails_rm(scene, rails.get(859, []), zmin, zmax)
    n_masts = add_catenary_corridor(scene, rails, zmin, zmax, domain)
    n_portals = add_symmetric_crossspan_portals(
        scene, rails, [(-4347.0, 10.9), (-4367.0, 11.25), (-4388.0, 11.25), (-4432.0, 11.25)], domain, b_boxes
    )
    n_curbs = 0
    if rails.get(6):
        r6_xz = [(p[0], p[2]) for p in rails[6]]
        n_curbs += trace_and_emit_curbs(scene, r6_xz, zmin, zmax, domain, b_boxes, max_runs=5)
    add_frankfurter_crosswalks(scene, rails.get(6, []), (-4342.0, -4412.0), width=3.5)

    for px, pz in ((5338.0, -4325.5) if False else (5358.5, -4342.0),):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.35, with_shrub=True, seed=int(abs(px + pz)))
    for bx, bz in ((5335.0, -4325.0) if False else (5355.0, -4341.0), (5358.0, -4338.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    add_safe_lamp_row(scene, [(5065.0, -4320.0), (5130.0, -4430.0)], spacing=38.0, safe_lamp=safe_lamp, offset_side=9.0)
    safe_prop(5250.0, -4360.0, scene.add_stvo_sign, pad_a=1.2, code="Z274-30", height=2.2, yaw=1.57)
    n_t = populate_trees(max_trees=26)
    print(f"  [e2_lidl_emv] masts={n_masts} portals={n_portals} curbs={n_curbs} trees={n_t}", flush=True)


def add_details_e3_frankfurter_bahnhof(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup):
    """Block E3 (x>=5000, -4610<=z<-4440): Bahnhof Niederzwehren, PREMIO, REIFEN OCHS, THW."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    trace_and_emit_curbs, add_tram_rails_rm, add_catenary_corridor, add_frankfurter_crosswalks = corridor_fns

    if "premio" in bespoke_lookup:
        add_premio_reifen(scene, bespoke_lookup["premio"])
    if "ochs" in bespoke_lookup:
        add_reifen_ochs(scene, bespoke_lookup["ochs"])
    if "thw" in bespoke_lookup:
        add_thw_haus(scene, bespoke_lookup["thw"])
    add_recovered_road_lobes(scene, "ks036_e3_frankfurter_bahnhof")
    add_carwash_canopy_gi364(scene)
    add_premio_forecourt_details(scene)

    # Bahnhof Niederzwehren twin platforms + platform furniture & station sign
    add_bahnhof_niederzwehren_hub(scene, fsb_stops)
    add_bahnhof_platform_furniture(scene, fsb_stops)

    zmin, zmax = domain[2], domain[3]
    add_tram_rails_rm(scene, rails.get(6, []), zmin, zmax)
    add_tram_rails_rm(scene, rails.get(859, []), zmin, zmax)
    n_masts = add_catenary_corridor(scene, rails, zmin, zmax, domain)
    n_portals = add_symmetric_crossspan_portals(
        scene, rails, [(-4538.0, 3.2), (-4556.0, 3.4), (-4564.0, 3.4), (-4578.0, 3.4)], domain, b_boxes
    )
    n_curbs = 0
    if rails.get(6):
        r6_xz = [(p[0], p[2]) for p in rails[6]]
        n_curbs += trace_and_emit_curbs(scene, r6_xz, zmin, zmax, domain, b_boxes, max_runs=6)
    add_frankfurter_crosswalks(scene, rails.get(6, []), (-4480.0, -4533.0), width=3.5)

    for pole in fsb_stops.get("poles") or []:
        safe_prop(pole["x"], pole["z"], furniture_de.add_nvv_stop_pylon, pad_a=1.25, yaw=3.8)
    if safe_shelter(5195.0, -4549.0, 43.0):
        try:
            add_framed_shelter_canopy(scene, 5195.0, -4549.0, yaw_deg=43.0)
        except Exception:
            pass
    if safe_shelter(5214.0, -4582.0, 43.0):
        try:
            add_framed_shelter_canopy(scene, 5214.0, -4582.0, yaw_deg=43.0)
        except Exception:
            pass
    for bx, bz in ((5194.0, -4555.0), (5216.0, -4575.0), (5208.0, -4568.0)):
        safe_prop(bx, bz, furniture_de.add_german_park_bench, pad_a=1.3, yaw=0.75, length=1.8)
    for bx, bz in ((5205.0, -4555.0), (5209.0, -4560.0), (5198.0, -4562.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    for px, pz in ((5202.0, -4558.0), (5190.0, -4560.0), (5352.0, -4472.0)):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.35, with_shrub=True, seed=int(abs(px + pz)))
    safe_prop(5190.0, -4543.0, scene.add_stvo_sign, pad_a=1.2, code="H", height=2.2, yaw=0.75)
    safe_prop(5219.0, -4586.0, scene.add_stvo_sign, pad_a=1.2, code="H", height=2.2, yaw=0.75)
    for bx, bz in ((5356.0, -4472.0), (5362.0, -4466.0), (5340.0, -4484.0), (5296.0, -4526.0), (5274.5, -4548.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    safe_prop(5358.0, -4478.0, scene.add_stvo_sign, pad_a=1.2, code="Z274-30", height=2.2, yaw=1.57)
    safe_prop(5334.0, -4484.0, scene.add_stvo_sign, pad_a=1.2, code="Z205", height=2.2, yaw=1.57)
    safe_hedge([(5338.0, -4536.0), (5358.0, -4536.0)], height=1.0, width=0.75, seed=341)
    safe_hedge([(5252.0, -4600.0), (5248.0, -4607.0)], height=1.0, width=0.75, seed=342)
    add_safe_lamp_row(scene, [(5185.0, -4480.0), (5300.0, -4565.0)], spacing=38.0, safe_lamp=safe_lamp, offset_side=9.5)
    add_safe_lamp_row(scene, [(5195.0, -4545.0), (5235.0, -4600.0)], spacing=28.0, safe_lamp=safe_lamp, offset_side=11.0)
    n_t = populate_trees(max_trees=30)
    print(f"  [e3_frankfurter_bahnhof] masts={n_masts} portals={n_portals} curbs={n_curbs} trees={n_t}", flush=True)


def add_details_e4_south_hna(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup):
    """Block E4 (x>=5000, z<-4610): Verlag Dierichs/HNA, PreMotel, southern halls & gi=333 lobes."""
    safe_prop, safe_tree, safe_hedge, safe_shelter, safe_lamp, populate_trees = guards
    trace_and_emit_curbs, add_tram_rails_rm, add_catenary_corridor, add_frankfurter_crosswalks = corridor_fns

    if "hna" in bespoke_lookup:
        add_hna_verlag_dierichs(scene, bespoke_lookup["hna"])
    if "premotel" in bespoke_lookup:
        add_premotel(scene, bespoke_lookup["premotel"])
    add_recovered_road_lobes(scene, "ks036_e4_south_hna")

    zmin, zmax = domain[2], domain[3]
    add_tram_rails_rm(scene, rails.get(6, []), zmin, zmax)
    add_tram_rails_rm(scene, rails.get(859, []), zmin, zmax)
    n_masts = add_catenary_corridor(scene, rails, zmin, zmax, domain)
    n_portals = add_symmetric_crossspan_portals(
        scene, rails, [(-4659.0, 10.75), (-4719.0, 11.0), (-4743.0, 11.25), (-4755.0, 11.5), (-4828.0, 13.1)], domain, b_boxes
    )
    n_curbs = 0
    if rails.get(6):
        r6_xz = [(p[0], p[2]) for p in rails[6]]
        n_curbs += trace_and_emit_curbs(scene, r6_xz, zmin, zmax, domain, b_boxes, max_runs=6)
    add_frankfurter_crosswalks(scene, rails.get(6, []), (-4612.0, -4680.0), width=3.5)

    trace_and_emit_curbs(scene, [(5222.4, -4612.0), (5309.7, -4694.2), (5356.9, -4765.5)], zmin, zmax, domain, b_boxes, max_runs=2)
    add_safe_lamp_row(scene, [(5225.0, -4630.0), (5340.0, -4780.0)], spacing=42.0, safe_lamp=safe_lamp, offset_side=9.5)
    for bx, bz in ((5296.0, -4626.0), (5350.0, -4636.0)):
        safe_prop(bx, bz, furniture_de.add_stvo_bollard, pad_a=1.15, style="drop_post")
    for px, pz in ((5342.0, -4688.0),):
        safe_prop(px, pz, furniture_de.add_hex_concrete_planter, pad_a=1.35, with_shrub=True, seed=int(abs(px + pz)))
    safe_prop(5224.0, -4634.0, furniture_de.add_german_park_bench, pad_a=1.3, yaw=0.9, length=1.8)
    safe_hedge([(5330.0, -4695.0), (5348.0, -4692.0)], height=1.0, width=0.75, seed=351)
    n_t = populate_trees(max_trees=24)
    print(f"  [e4_south_hna] masts={n_masts} portals={n_portals} curbs={n_curbs} trees={n_t}", flush=True)


# ==============================================================================
# Export: natural budget (NO destructive decimation below 35k tris)
# ==============================================================================
def export_scene(scene, out_glb, max_mib=2.20):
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
    if tris_est > 36000:
        mod = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
        mod.ratio = min(0.90, max(0.65, 32000.0 / max(1.0, tris_est)))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(f"  [build] gently decimated {tris_est} -> {len(obj.data.polygons)} polys", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((78, 448), (72, 384), (66, 320), (60, 256), (54, 256), (48, 224)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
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
    # Cycle 5: bounded emissive on the LED departure board + soffit LED strips; forbidden mats stay 0
    try:
        import struct
        em_patch = {"ShopSign_ks036_depboard": [0.95, 0.62, 0.10], "LampStripWarmDE": [1.00, 0.94, 0.80]}
        with open(out_glb, "rb") as f:
            raw = f.read()
        magic, ver, total = struct.unpack_from("<III", raw, 0)
        jlen, jtype = struct.unpack_from("<II", raw, 12)
        gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
        bin_chunk = raw[20 + jlen:]
        changed = False
        for m in gltf.get("materials", []):
            nm = str(m.get("name", ""))
            if nm in em_patch:
                m["emissiveFactor"] = [float(v) for v in em_patch[nm]]
                changed = True
            if "SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm:
                m["emissiveFactor"] = [0.0, 0.0, 0.0]
                changed = True
        if changed:
            jb = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
            while len(jb) % 4 != 0:
                jb += b" "
            out_b = bytearray()
            out_b += struct.pack("<III", magic, ver, 12 + 8 + len(jb) + len(bin_chunk))
            out_b += struct.pack("<II", len(jb), jtype)
            out_b += jb
            out_b += bin_chunk
            with open(out_glb, "wb") as f:
                f.write(out_b)
    except Exception:
        pass
    rep = {
        "ok": True,
        "size_mib": round(os.path.getsize(out_glb) / (1024 * 1024), 4),
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": list(getattr(scene, "tree_instances", []) or []),
        "masks": [],
        "road_hits": [],
        "errors": [],
    }
    return True, rep


# Cycle 6: per-block compaction targets (trimmed budgets before adding detail; all <= 2.18 MiB)
BLOCK_MAX_MIB = {
    "ks036_w1_leuschner_n": 2.08, "ks036_w2_credestr_n": 2.08, "ks036_w3_auefeld_n": 2.08,
    "ks036_w4_schoenfeld": 2.08, "ks036_w5_sued": 2.08, "ks036_e1_tuev_north": 2.08,
    "ks036_e2_lidl_emv": 2.08, "ks036_e3_frankfurter_bahnhof": 2.08, "ks036_e4_south_hna": 2.04,
}


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]
    fsb_stops = gt["fsb"]["stops"]
    fsb_roads = gt["fsb"].get("roads") or []
    rails = {r["rail_idx"]: r["pts"] for r in (gt["fsb"].get("tram_rails") or [])}
    neighbor_trees = load_neighbor_trees()
    print(f"[KS-036 C7] {len(buildings)} buildings, {len(neighbor_trees)} neighbor trees near sector", flush=True)

    assigned = {k: [] for k in BLOCKS}
    for gi, b in enumerate(buildings):
        cx, cz = float(b["cx"]), float(b["cz"])
        if cx < SPLIT_X:
            if cz >= -4345.0:
                k = "ks036_w1_leuschner_n"
            elif cz >= -4490.0:
                k = "ks036_w2_credestr_n"
            elif cz >= -4615.0:
                k = "ks036_w3_auefeld_n"
            elif cz >= -4725.0:
                k = "ks036_w4_schoenfeld"
            else:
                k = "ks036_w5_sued"
        else:
            if cz >= -4335.0:
                k = "ks036_e1_tuev_north"
            elif cz >= -4440.0:
                k = "ks036_e2_lidl_emv"
            elif cz >= -4610.0:
                k = "ks036_e3_frankfurter_bahnhof"
            else:
                k = "ks036_e4_south_hna"
        assigned[k].append((gi, b))

    # Shopfront allowance: top 4 retail/commercial buildings per block (plus known autoservice shop)
    shop_indices = {}
    for key in BLOCKS:
        blds = assigned[key]
        cands = []
        for idx, (gi, b) in enumerate(blds):
            if gi in BESPOKE_INDICES or gi in RECOVERED_LOBES_INDICES:
                continue
            bt = (b.get("building_type") or "").lower()
            ok = (b.get("shop_name") or bt in ("retail", "commercial", "supermarket", "hotel", "office")) and (b.get("area_m2") or 0) >= 120.0
            if ok:
                cands.append((b.get("area_m2") or 0, idx))
        cands.sort(reverse=True)
        shop_indices[key] = set(i for _, i in cands[:4])
    shop_indices["ks036_e3_frankfurter_bahnhof"] |= set(E3_SHOP_IDX)

    # Balcony allowance: up to 2 apartment buildings per west residential block
    balcony_indices = {}
    for key in ("ks036_w1_leuschner_n", "ks036_w2_credestr_n", "ks036_w3_auefeld_n", "ks036_w4_schoenfeld", "ks036_w5_sued", "ks036_e3_frankfurter_bahnhof"):
        cands = []
        for idx, (gi, b) in enumerate(assigned[key]):
            bt = (b.get("building_type") or "").lower()
            if 180.0 <= (b.get("area_m2") or 0) <= 550.0 and (b.get("height_m") or 0) >= 8.0 and bt not in ("industrial", "garage", "garages"):
                cands.append((b.get("area_m2") or 0, idx))
        cands.sort(reverse=True)
        _n_b = 3 if key.startswith("ks036_w") else 2
        balcony_indices[key] = set(i for _, i in cands[:_n_b])

    # Entrance allowance (Cycle 4): top residential buildings per west block
    entrance_indices = {}
    for key in ("ks036_w1_leuschner_n", "ks036_w2_credestr_n", "ks036_w3_auefeld_n", "ks036_w4_schoenfeld", "ks036_w5_sued", "ks036_e3_frankfurter_bahnhof"):
        cands = []
        for idx, (gi, b) in enumerate(assigned[key]):
            bt = (b.get("building_type") or "").lower()
            if 65.0 <= (b.get("area_m2") or 0) <= 520.0 and 6.5 <= (b.get("height_m") or 0) <= 18.0 and bt not in ("industrial", "garage", "garages", "hut", "shed", "roof"):
                cands.append((b.get("area_m2") or 0, idx))
        cands.sort(reverse=True)
        _n_e = 7 if key.startswith("ks036_w") else 5
        entrance_indices[key] = set(i for _, i in cands[:_n_e])

    corridor_fns = (trace_and_emit_curbs, add_tram_rails_rm, add_catenary_corridor, add_frankfurter_crosswalks)
    placed_trees_global = []
    specs = []
    summary = {}
    for key, cfg in BLOCKS.items():
        scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        register_custom_materials(scene)
        domain = cfg["domain"]

        blds = assigned[key]
        b_boxes = []
        for _gi, b in blds:
            pts = b.get("polygon_world") or []
            xs = [p[0] for p in pts]
            zs = [p[1] for p in pts]
            if xs and zs:
                b_boxes.append((min(xs), max(xs), min(zs), max(zs)))
        if key == "ks036_e1_tuev_north":
            b_boxes.append((5148.0, 5188.0, -4280.0, -4251.0))  # TUEV Pruefstelle compound
        if key == "ks036_e1_tuev_north":
            b_boxes.append((5252.0, 5264.0, -4518.0, -4510.0))  # placeholder not needed
        if key == "ks036_e3_frankfurter_bahnhof":
            b_boxes.append((5241.0, 5270.0, -4543.0, -4510.0))  # gi=187 lobes

        # Build generic buildings (skipping bespoke & recovered-lobe indices built in details)
        added = 0
        bespoke_lookup = {}
        for idx, (gi, b) in enumerate(blds):
            if gi == 364:
                continue  # Cycle 4: recovered as elevated carwash canopy on off-asphalt piers
            if gi in BESPOKE_INDICES:
                nm = (b.get("name") or "").lower()
                if "emv" in nm:
                    bespoke_lookup["emv"] = b
                elif "lidl" in nm:
                    bespoke_lookup["lidl"] = b
                elif "dierich" in nm:
                    bespoke_lookup["hna"] = b
                elif "thw" in nm:
                    bespoke_lookup["thw"] = b
                elif "premotel" in nm:
                    bespoke_lookup["premotel"] = b
                elif "premio" in nm:
                    bespoke_lookup["premio"] = b
                elif "ochs" in nm:
                    bespoke_lookup["ochs"] = b
                elif gi == 225:
                    bespoke_lookup["office"] = b
                continue
            if gi in RECOVERED_LOBES_INDICES:
                continue
            allow_shop = idx if idx in shop_indices.get(key, set()) else None
            allow_balc = idx in balcony_indices.get(key, set())
            allow_roof = (key in ("ks036_e3_frankfurter_bahnhof", "ks036_e4_south_hna")) and ((b.get("area_m2") or 0) >= 900.0)
            bh = build_lod2_building(scene, b, idx, key, allow_shop_idx=allow_shop, allow_balcony=allow_balc, allow_roof_extras=allow_roof, allow_entrance=(idx in entrance_indices.get(key, set())))
            if bh is not None:
                added += 1
        added += len(bespoke_lookup)
        if key == "ks036_e3_frankfurter_bahnhof":
            added += 3  # gi=187 2 lobes + gi=364 carwash canopy
        elif key == "ks036_e4_south_hna":
            added += 2  # gi=333 2 lobes

        rails_xz = [ [(p[0], p[2]) for p in rails[6]] ] if (key.startswith("ks036_e") and rails.get(6)) else []
        guards = make_guards(scene, domain, b_boxes, rails_xz, placed_trees_global, neighbor_trees)

        if key == "ks036_w1_leuschner_n":
            add_details_w1_leuschner_n(scene, domain, guards, b_boxes, fsb_roads)
        elif key == "ks036_w2_credestr_n":
            add_details_w2_credestr_n(scene, domain, guards, b_boxes, fsb_roads)
        elif key == "ks036_w3_auefeld_n":
            add_details_w3_auefeld_n(scene, domain, guards, b_boxes, fsb_roads)
        elif key == "ks036_w4_schoenfeld":
            add_details_w4_schoenfeld(scene, domain, guards, b_boxes, fsb_roads)
        elif key == "ks036_w5_sued":
            add_details_w5_sued(scene, domain, guards, b_boxes, fsb_roads)
        elif key == "ks036_e1_tuev_north":
            add_details_e1_tuev_north(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup)
        elif key == "ks036_e2_lidl_emv":
            add_details_e2_lidl_emv(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup)
        elif key == "ks036_e3_frankfurter_bahnhof":
            add_details_e3_frankfurter_bahnhof(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup)
        else:
            add_details_e4_south_hna(scene, domain, guards, b_boxes, fsb_stops, rails, corridor_fns, bespoke_lookup)

        glb_path = os.path.join(LANDMARKS_DIR, f"{key}.glb")
        ok, rep = export_scene(scene, glb_path, max_mib=BLOCK_MAX_MIB.get(key, 2.18))
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB blds={added}/{len(blds)} "
              f"trees={len(rep.get('tree_instances', []))}", flush=True)
        specs.append({
            "scene": scene,
            "id": key,
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": cfg["masks"],
        })
        summary[key] = {
            "ok": ok, "size_mib": round(float(size_mib), 3), "buildings_added": added,
            "buildings_total": len(blds), "trees": len(rep.get("tree_instances", [])),
        }

    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    _boost_tree_radius(SECTOR_ID, SUPERSEDES, radius=110.0)
    print(f"[REGISTER] keys={list(reg.keys())}", flush=True)

    with open(os.path.join(BUILD_DIR, "cycle7_build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"blocks": summary, "register": {k: v for k, v in reg.items() if k != "entries"}}, f, indent=2)


if __name__ == "__main__":
    main()
