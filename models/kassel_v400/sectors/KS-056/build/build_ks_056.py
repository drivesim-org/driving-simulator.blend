#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-056 -- Rothenditmold / Henschel & St. Joseph (Tier 2) -- Cycle 3 Builder.

6 strictly disjoint sub-block GLBs (<= 2.20 MiB each, nw <= 2.10 MiB):
  1. ks056_ne_henschel        [5500..5800] x [-8080..-7900]: bespoke red-brick Henschel halls
                              (R10 clipped footprint w/ weathered corrugated sawtooth roofs + bright
                              north-light glazing + chimney + museum gable portal, uLig hall, R11
                              workshop w/ museum sign, R09/R13/R15/R17/R18 workshops, R05 east slivers
                              w/ mullioned steel-sash windows), brick worker apartments & workshops.
  2. ks056_se_mid             [5500..5800] x [-8430..-8080]: MVZ clinic, Baptistengemeinde chapel,
                              Marienkrankenhaus wings + linking corridor/skybridge + entrance canopy
                              & KLINIKUM signage, civic hall, school, mixed residential.
  3. ks056_se_south           [5500..5800] x [-8700..-8430]: Marienkrankenhaus south wings + links,
                              Treysaer Str stop, residential & towers, trees.
  4. ks056_sw_joseph          [5200..5500] x [-8700..-8480]: bespoke Neo-Gothic St. Joseph Kirche
                              (steep slate gable, buttresses, lancets, NE rose window, SW bell tower w/
                              clock dials, louvered belfry, octagonal spire + copper cross, portal steps,
                              churchyard wall + iron fence, sacristy annex), way/252955978 apartments,
                              Marienkrankenhaus stop.
  5. ks056_w_mid              [5200..5500] x [-8480..-8200]: Marienkrankenhaus main wings (12 clear
                              rects + linking skybridges/corridors), bunker way/199780652 concrete cells,
                              Döllbach stream corridor + dark pebble bed + coped stone banks, residential.
  6. ks056_nw                 [5200..5500] x [-8200..-7900]: continuous R05 brick hall + R21 brick
                              hall (full mullioned factory windows + corrugated sawtooth roofs),
                              Kiosk-Haus colourful frontage, BG Market, Almasalma, Ninos Feinkost,
                              Joker, Generationenhaus, Brandaustrasse blue-grey apts w/ full Altbau
                              relief, smooth-profiled frontage sidewalks + NVV boarding slabs,
                              Döllbach stream + park footpath + timber footbridge, Wolfhager shops,
                              crosswalks, trees.
Strictly ASCII. Run under the DriveSim pipeline wrapper only.
"""
import json
import math
import os
import random
import sys

# Load Blender's bundled numpy/PIL before kbk modifies sys.path
import numpy  # noqa: F401
import PIL  # noqa: F401
import PIL.Image  # noqa: F401
import PIL.ImageDraw  # noqa: F401
import PIL.ImageFont  # noqa: F401

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import is_asphalt, footprint_min_ground_y

SID = "KS-056"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-056"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
CUSTOM_TEX_DIR = os.path.join(SDIR, "build")
ALL_TILES = [[410, 382], [410, 383], [410, 384], [411, 382], [411, 383], [411, 384]]
SECTOR_BBOX = (5200.0, 5800.0, -8700.0, -7900.0)
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHOP_SIGNS = {
    "Building_DEHE06180000uLdi": ("KS056Sign_BGMARKET_Fascia", "RetailAwningYellowDE"),
    "way/165013007": ("KS056Sign_ALMASALMA_Fascia", "RetailAwningRedDE"),
    "Building_DEHE06180000uLnJ": ("KS056Sign_NINOS_Fascia", "RetailAwningYellowDE"),
    "Building_DEHE06180000uL6z": ("KS056Sign_JOKER_Fascia", "RetailAwningRedDE"),
    "way/241011473": ("KS056Sign_KIOSK_Fascia", "RetailAwningRedDE"),
}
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


# ---------------------------------------------------------------------------
# Custom crisp baseline-SOF0 sign / clock textures
# ---------------------------------------------------------------------------
def _save_sof0_jpeg(im, path, quality=88):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgb = im.convert("RGB") if im.mode != "RGB" else im
    rgb.save(path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as fh:
        raw = fh.read()
    assert b"\xff\xc2" not in raw, f"SOF2 in {path}"
    return path


def _font(size):
    for fp in (
        "/usr/share/fonts/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/noto/NotoSans-Black.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            return PIL.ImageFont.truetype(fp, size)
    try:
        return PIL.ImageFont.load_default(size=size)
    except Exception:
        return PIL.ImageFont.load_default()


def _draw_centered_text(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _mk_sign_tex(key, lines, bg, fg, accent=None, rim=None, W=384, H=128):
    # Cycle 15: always regenerate — earlier cycles cached textures drawn with a 10 px
    # fallback font because DejaVu/Liberation were absent; NotoSans-Bold is now used.
    path = os.path.join(CUSTOM_TEX_DIR, f"ks056_{key}.jpg")
    if True:
        im = PIL.Image.new("RGB", (W, H), bg)
        dr = PIL.ImageDraw.Draw(im)
        if rim is not None:
            dr.rectangle([0, 0, W - 1, H - 1], outline=rim, width=10)
            dr.rectangle([13, 13, W - 14, H - 14], outline=fg, width=3)
        if accent is not None:
            dr.rectangle([16, H - 22, W - 17, H - 12], fill=accent)
        n = max(1, len(lines))
        band_h = (H - (28 if accent is not None else 18)) / n
        for i, txt in enumerate(lines):
            y0 = 10 + i * band_h
            y1 = y0 + band_h
            fs = int(min(band_h * 0.78, W / max(3.0, len(txt) * 0.62)))
            _draw_centered_text(dr, (18, y0, W - 18, y1), txt, _font(max(18, fs)), fg)
        _save_sof0_jpeg(im, path, quality=90)
    return path


def _mk_clock_dial_tex():
    path = os.path.join(CUSTOM_TEX_DIR, "ks056_clock_dial_de.jpg")
    # Cycle 15: always regenerate with proper bold numerals (was 10 px fallback font)
    if True:
        W = 256
        cx = cy = W / 2.0
        im = PIL.Image.new("RGB", (W, W), (26, 20, 14))
        dr = PIL.ImageDraw.Draw(im)
        dr.ellipse([4, 4, W - 4, W - 4], fill=(196, 150, 42), outline=(32, 22, 12), width=10)
        dr.ellipse([26, 26, W - 26, W - 26], fill=(224, 188, 92), outline=(38, 26, 12), width=6)
        dr.ellipse([44, 44, W - 44, W - 44], outline=(38, 26, 12), width=3)
        for k in range(60):
            a = math.radians(k * 6.0 - 90.0)
            r0, r1 = 100, (110 if k % 5 else 94)
            dr.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                     (cx + math.cos(a) * r1, cy + math.sin(a) * r1)],
                    fill=(28, 20, 10), width=(2 if k % 5 else 6))
        nums = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
        fnt = _font(22)
        for k, num in enumerate(nums):
            a = math.radians(k * 30.0 - 90.0)
            tx = cx + math.cos(a) * 74.0
            ty = cy + math.sin(a) * 74.0
            bb = dr.textbbox((0, 0), num, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((tx - tw / 2.0, ty - th / 2.0 - bb[1]), num, font=fnt, fill=(28, 20, 10))
        dr.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(32, 22, 12))
        _save_sof0_jpeg(im, path, quality=92)
    return path


_BOUND = set()


def _bind_tex_mats(sc):
    if sc.name in _BOUND:
        return
    _BOUND.add(sc.name)
    specs = [
        ("KS056Sign_JOKER_Fascia", _mk_sign_tex("sign_joker", ["JOKER"], (206, 30, 34), (252, 250, 244),
                                                 accent=(244, 196, 20), rim=(244, 196, 20))),
        ("KS056Sign_BGMARKET_Fascia", _mk_sign_tex("sign_bgmarket", ["BG MARKET"], (242, 240, 232), (186, 26, 34),
                                                    accent=(20, 122, 62), rim=(20, 122, 62))),
        ("KS056Sign_ALMASALMA_Fascia", _mk_sign_tex("sign_almasalma", ["ALMASALMA"], (22, 92, 52), (248, 240, 206),
                                                     accent=(214, 170, 44), rim=(214, 170, 44))),
        ("KS056Sign_NINOS_Fascia", _mk_sign_tex("sign_ninos", ["NINOS FEINKOST"], (200, 28, 30), (252, 244, 200),
                                                 accent=(24, 118, 48), rim=(24, 118, 48))),
        ("KS056Sign_KIOSK_Fascia", _mk_sign_tex("sign_kiosk", ["KIOSK HAUS"], (26, 74, 154), (250, 248, 236),
                                                 accent=(230, 46, 36), rim=(240, 198, 28))),
        ("KS056Sign_MUSEUM_Fascia", _mk_sign_tex("sign_museum", ["TECHNIK MUSEUM", "HENSCHEL"], (86, 22, 20), (244, 232, 204),
                                                  accent=(204, 164, 88), rim=(204, 164, 88), H=160)),
        ("KS056Sign_MUSEUM_Wall", _mk_sign_tex("sign_museum_wall", ["TECHNIK MUSEUM KASSEL", "HENSCHEL LOKOMOTIVBAU"],
                                               (78, 20, 18), (242, 228, 196),
                                               accent=(198, 158, 82), rim=(198, 158, 82), W=768, H=176)),
        ("KS056Sign_MUSEUM_Rooftop", _mk_sign_tex("sign_museum_rooftop_big", ["TECHNIK MUSEUM", "KASSEL HENSCHEL"],
                                                  (58, 14, 12), (255, 248, 232),
                                                  accent=(232, 192, 92), rim=(232, 192, 92), W=768, H=224)),
        ("KS056Sign_MUSEUM_RooftopBig", _mk_sign_tex("sign_museum_rooftop_xl", ["TECHNIK MUSEUM KASSEL"],
                                                     (58, 14, 12), (255, 248, 232),
                                                     accent=(232, 192, 92), rim=(232, 192, 92), W=1024, H=192)),
        ("KS056Sign_HENSCHEL_Fascia", _mk_sign_tex("sign_henschel", ["HENSCHEL"], (66, 18, 16), (238, 212, 156),
                                                    accent=(198, 158, 82), rim=(198, 158, 82))),
        ("KS056Sign_KLINIKUM_Fascia", _mk_sign_tex("sign_klinikum", ["MARIENKRANKENHAUS", "KLINIKUM KASSEL"],
                                                   (14, 62, 106), (246, 249, 252), accent=(198, 30, 34), rim=(230, 238, 246), H=160)),
        ("KS056ClockDialDE", _mk_clock_dial_tex()),
    ]
    mat_params = {
        "KS056Sign_JOKER_Fascia": (0.52, 0.0, 0.30),
        "KS056Sign_BGMARKET_Fascia": (0.52, 0.0, 0.30),
        "KS056Sign_ALMASALMA_Fascia": (0.52, 0.0, 0.30),
        "KS056Sign_NINOS_Fascia": (0.52, 0.0, 0.30),
        "KS056Sign_KIOSK_Fascia": (0.52, 0.0, 0.30),
        "KS056Sign_MUSEUM_Fascia": (0.56, 0.0, 0.30),
        "KS056Sign_MUSEUM_Wall": (0.56, 0.0, 0.30),
        "KS056Sign_MUSEUM_Rooftop": (0.56, 0.0, 0.30),
        "KS056Sign_MUSEUM_RooftopBig": (0.56, 0.0, 0.30),
        "KS056Sign_HENSCHEL_Fascia": (0.56, 0.0, 0.30),
        "KS056Sign_KLINIKUM_Fascia": (0.54, 0.0, 0.30),
        "KS056ClockDialDE": (0.42, 0.10, 0.38),
    }
    mb = sc.mat_bank
    # Weathered grey-brown / grey-green corrugated industrial steel roof variants
    # (reuse corrugated_iron PBR maps at 256px, baseline SOF0 JPEG; distinct tint)
    mb._tex_specs["KS056CorrugatedRoofDE"] = {
        "diff": "corrugated_iron_diff.jpg",
        "nor": "corrugated_iron_nor.jpg",
        "rough": "corrugated_iron_rough.jpg",
        "tint": (0.78, 0.68, 0.56),
        "roughness": 0.68,
        "metallic": 0.22,
        "nor_strength": 0.80,
        "max_dim": 256,
    }
    mb._tex_specs["KS056CorrugatedRoofGreyDE"] = {
        "diff": "corrugated_iron_diff.jpg",
        "nor": "corrugated_iron_nor.jpg",
        "rough": "corrugated_iron_rough.jpg",
        "tint": (0.68, 0.72, 0.66),
        "roughness": 0.72,
        "metallic": 0.20,
        "nor_strength": 0.80,
        "max_dim": 256,
    }
    # Consolidate image budgets: 256px maps for distant roofs, plasters, granite curbs
    # and secondary masonry (baseline SOF0 JPEG); 512px kept for hero red brick.
    for _mk, _md in (
        ("plaster_cream_de", 256), ("plaster_warm_de", 256), ("plaster_grey_de", 256),
        ("roof_clay_de", 256), ("roof_slate_de", 256), ("concrete_conc", 256),
        ("stone_wall_de", 128), ("granite_de", 128), ("brick_sand_de", 256),
        ("cobble_cool_de", 128), ("block_warm_de", 128), ("concrete_block_de", 256),
    ):
        if _mk in mb._tex_specs:
            mb._tex_specs[_mk]["max_dim"] = _md
    # NW-specific texture budget so ks056_nw stays below 2.10 MiB (Altbau geometry untouched):
    # brick_red_de 256px + 128px roof/paving secondary maps.
    if sc.name == "ks056_nw":
        for _mk, _md in (("brick_red_de", 192), ("concrete_block_de", 128),
                         ("roof_clay_de", 128), ("roof_slate_de", 128),
                         ("plaster_cream_de", 128), ("plaster_warm_de", 128), ("plaster_grey_de", 128),
                         ("cobble_cool_de", 64), ("granite_de", 64), ("stone_wall_de", 64), ("block_warm_de", 64)):
            if _mk in mb._tex_specs:
                mb._tex_specs[_mk]["max_dim"] = _md
    for key, fpath in specs:
        mb._proc_files[key] = fpath
    if not getattr(mb, "_ks056_wrapped", False):
        orig_get = mb.get
        _seen_img = set()

        def _ks056_get(mat_name):
            import bpy
            if mat_name in bpy.data.materials:
                return bpy.data.materials[mat_name]
            if mat_name in mat_params:
                mat = mb._build_proc_mat(mat_name)
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf is not None:
                    rough, metal, spec = mat_params[mat_name]
                    bsdf.inputs["Roughness"].default_value = rough
                    bsdf.inputs["Metallic"].default_value = metal
                    if "Specular IOR Level" in bsdf.inputs:
                        bsdf.inputs["Specular IOR Level"].default_value = spec
                mb._blender_mats[mat_name] = mat_name
                return mat
            return orig_get(mat_name)

        mb.get = _ks056_get
        mb._ks056_wrapped = True
    for sname, srgb, srough, smetal, sspec in (
        ("PostYellowDE", (0.82, 0.62, 0.01), 0.42, 0.05, 0.34),
        ("SignalBlueDE", (0.02, 0.14, 0.52), 0.48, 0.05, 0.30),
        ("BinWhiteGlassDE", (0.78, 0.80, 0.78), 0.55, 0.10, 0.30),
        ("BinBrownGlassDE", (0.24, 0.14, 0.07), 0.55, 0.10, 0.30),
        ("BinGreenGlassDE", (0.08, 0.30, 0.12), 0.55, 0.10, 0.30),
    ):
        mb.register_solid_mat(sname, srgb, roughness=srough, metallic=smetal, spec=sspec)


# ---------------------------------------------------------------------------
# Street centerlines (world XZ) for facade orientation, sidewalks, markings
# ---------------------------------------------------------------------------
WOLFHAGER_CL = [
    (5815.4, -8047.3), (5612.9, -8011.1), (5492.5, -8055.1), (5421.9, -8088.7),
    (5380.2, -8109.8), (5352.7, -8123.2), (5292.3, -8139.9), (5240.6, -8150.2), (5200.0, -8156.9),
]
ROAD_CLS = [
    WOLFHAGER_CL,
    [(5787.2, -8037.1), (5720.4, -7997.8)],
    [(5800.0, -7989.0), (5686.1, -7990.3), (5679.0, -7992.1), (5612.9, -8011.1)],
    [(5671.8, -8075.4), (5787.2, -8037.1)],
    [(5708.4, -8424.8), (5714.1, -8566.3), (5723.1, -8567.7), (5712.0, -8700.0)],
    [(5421.9, -8088.7), (5374.7, -8075.6), (5371.4, -8050.5), (5367.9, -8024.8), (5364.7, -8000.8)],
    [(5380.2, -8109.8), (5374.7, -8075.6)],
    [(5200.0, -8038.0), (5264.2, -8030.0), (5367.9, -8024.8)],
    [(5200.0, -8452.1), (5226.1, -8469.2), (5374.2, -8564.8), (5422.7, -8595.6),
     (5466.1, -8619.2), (5559.6, -8673.5), (5609.9, -8700.0)],
]
_STREET_PTS = []
_NW_MODE = [False]

# Döllbach stream (verified 0 asphalt across +/-1.3 m, elevation 163.0 -> 159.8)
DOELLBACH = [
    (5424.0, -8134.0), (5420.0, -8139.5), (5417.5, -8145.0), (5415.8, -8151.0),
    (5414.8, -8157.0), (5415.8, -8163.0), (5418.5, -8169.0), (5421.0, -8175.0),
    (5423.0, -8181.0), (5424.0, -8187.0), (5421.5, -8193.0), (5416.5, -8199.0),
    (5410.0, -8204.5), (5404.0, -8209.0), (5400.0, -8215.0), (5396.0, -8221.0),
    (5390.0, -8227.0), (5382.0, -8233.0), (5374.0, -8239.0), (5366.0, -8245.0),
    (5358.0, -8253.0), (5353.0, -8263.0), (5347.0, -8274.0), (5344.0, -8282.0),
    (5341.0, -8290.0), (5335.0, -8300.0), (5335.0, -8310.0), (5325.0, -8320.0),
    (5315.0, -8330.0), (5307.0, -8340.0), (5304.0, -8352.0), (5298.0, -8362.0),
    (5300.0, -8374.0), (5303.0, -8386.0), (5308.0, -8398.0), (5310.0, -8410.0),
    (5306.0, -8422.0), (5296.0, -8432.0), (5294.0, -8442.0), (5298.0, -8452.0),
    (5300.0, -8460.0),
]


# ---------------------------------------------------------------------------
# Polygon & asphalt clearance helpers
# ---------------------------------------------------------------------------
def poly_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def point_in_poly(x, z, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _is_clear(sc, wx, wz, pad=1.5):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if is_asphalt(sc.fsb, wx + ox, wz + oz):
            return False
    return True


def _dense_hits_asphalt(sc, poly, pad=0.55, check_interior=True):
    n = len(poly)
    if n < 3:
        return True
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg / 0.45)))
        dx, dz = (x1 - x0) / max(seg, 1e-6), (z1 - z0) / max(seg, 1e-6)
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for d in (-pad, 0.0, pad):
                if is_asphalt(sc.fsb, ex + dx * d, ez + dz * d):
                    return True
            vx, vz = ex - cx, ez - cz
            vl = math.hypot(vx, vz) or 1.0
            if is_asphalt(sc.fsb, ex + vx / vl * pad, ez + vz / vl * pad):
                return True
    if check_interior and n == 4:
        e0 = (poly[1][0] - poly[0][0], poly[1][1] - poly[0][1])
        e1 = (poly[3][0] - poly[0][0], poly[3][1] - poly[0][1])
        for iu in range(4):
            for iv in range(4):
                fu = -0.38 + 0.76 * iu / 3.0
                fv = -0.38 + 0.76 * iv / 3.0
                px = cx + e0[0] * fu + e1[0] * fv
                pz = cz + e0[1] * fu + e1[1] * fv
                if is_asphalt(sc.fsb, px, pz):
                    return True
    return False


def _clamp_rect(corners, rect, inset=0.6):
    x0, x1, z0, z1 = rect
    return [(min(x1 - inset, max(x0 + inset, float(p[0]))),
             min(z1 - inset, max(z0 + inset, float(p[1])))) for p in corners]


def _shrink_clear(sc, corners, pad=0.55, min_area=3.5, check_interior=True):
    if not _dense_hits_asphalt(sc, corners, pad=pad, check_interior=check_interior):
        return [(float(p[0]), float(p[1])) for p in corners]
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    for fac in (0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50, 0.45, 0.40, 0.36, 0.32):
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in corners]
        if abs(poly_area(cand)) < min_area:
            break
        if not _dense_hits_asphalt(sc, cand, pad=pad, check_interior=check_interior):
            return cand
    return None


def _push_poly_clear(sc, poly, pad=0.55, iters=60, push=0.26):
    pts = [[float(p[0]), float(p[1])] for p in poly]
    a0 = abs(poly_area(pts))
    for _ in range(iters):
        if not _dense_hits_asphalt(sc, pts, pad=pad, check_interior=False):
            return [(p[0], p[1]) for p in pts]
        n = len(pts)
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        moved = False
        for i in range(n):
            x0, z0 = pts[i]
            x1, z1 = pts[(i + 1) % n]
            seg = math.hypot(x1 - x0, z1 - z0)
            ns = max(1, int(math.ceil(seg / 0.7)))
            dx, dz = (x1 - x0) / max(seg, 1e-6), (z1 - z0) / max(seg, 1e-6)
            bad = False
            for k in range(ns + 1):
                t = k / float(ns)
                ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                for d in (-pad, 0.0, pad):
                    if is_asphalt(sc.fsb, ex + dx * d, ez + dz * d):
                        bad = True
                        break
                if bad:
                    break
            if bad:
                for idx in (i, (i + 1) % n):
                    dl = math.hypot(cx - pts[idx][0], cz - pts[idx][1]) or 1.0
                    pts[idx][0] += (cx - pts[idx][0]) / dl * push
                    pts[idx][1] += (cz - pts[idx][1]) / dl * push
                moved = True
        if not moved:
            return None
        if abs(poly_area(pts)) < max(12.0, 0.35 * a0):
            return None
    return None


def _min_area_obb(corners):
    n = len(corners)
    best = None
    for i in range(n):
        dx = corners[(i + 1) % n][0] - corners[i][0]
        dz = corners[(i + 1) % n][1] - corners[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in corners]
        pv = [p[0] * vx + p[1] * vz for p in corners]
        u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw, Lb, Wb = math.atan2(uz, ux), lu, lv
            else:
                yaw, Lb, Wb = math.atan2(vz, vx), lv, lu
            best = (area, cx, cz, Lb, Wb, yaw)
    return best


def _obb_hits_asphalt(sc, corners):
    if len(corners) < 3:
        return True
    obb = _min_area_obb(corners)
    if obb is None:
        return True
    _a, ocx, ocz, Lb, Wb, yaw = obb
    ca, sa = math.cos(yaw), math.sin(yaw)
    for su in (-0.45, -0.42, 0.0, 0.42, 0.45):
        for sv in (-0.45, -0.42, 0.0, 0.42, 0.45):
            wx = ocx + su * Lb * ca - sv * Wb * sa
            wz = ocz + su * Lb * sa + sv * Wb * ca
            if is_asphalt(sc.fsb, wx, wz):
                return True
    return False


def _orient_obb_clear(sc, corners, rect, inset=0.9, min_area=3.5):
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    if not _obb_hits_asphalt(sc, corners):
        return [(float(p[0]), float(p[1])) for p in corners]
    for dist in (0.8, 1.6, 2.4, 3.2, 4.0):
        for ang in range(0, 360, 30):
            dx = dist * math.cos(math.radians(ang))
            dz = dist * math.sin(math.radians(ang))
            cand = _clamp_rect([(p[0] + dx, p[1] + dz) for p in corners], rect, inset)
            if not _obb_hits_asphalt(sc, cand):
                return [(float(p[0]), float(p[1])) for p in cand]
    for fac in (0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.79, 0.76, 0.73, 0.70, 0.66, 0.62, 0.58, 0.54,
                0.50, 0.46, 0.42, 0.38, 0.34):
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in corners]
        if abs(poly_area(cand)) < min_area:
            break
        if not _obb_hits_asphalt(sc, cand):
            return [(float(p[0]), float(p[1])) for p in cand]
    return None


def _grid_cells_in_poly(poly, rect, cell=7.5, min_area=18.0):
    x0, x1, z0, z1 = rect
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    bx0, bx1 = max(x0 + 0.6, min(xs) - 1.0), min(x1 - 0.6, max(xs) + 1.0)
    bz0, bz1 = max(z0 + 0.6, min(zs) - 1.0), min(z1 - 0.6, max(zs) + 1.0)
    nx = max(1, int(round((bx1 - bx0) / cell)))
    nz = max(1, int(round((bz1 - bz0) / cell)))
    dx, dz = (bx1 - bx0) / nx, (bz1 - bz0) / nz
    out = []
    for ix in range(nx):
        for iz in range(nz):
            ax0, ax1 = bx0 + ix * dx, bx0 + (ix + 1) * dx
            az0, az1 = bz0 + iz * dz, bz0 + (iz + 1) * dz
            ccx, ccz = 0.5 * (ax0 + ax1), 0.5 * (az0 + az1)
            if not point_in_poly(ccx, ccz, poly):
                continue
            cnt = 0
            for qx, qz in ((ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1), (ccx, ccz)):
                if point_in_poly(qx, qz, poly):
                    cnt += 1
            if cnt == 5:
                out.append((ax0, ax1, az0, az1))
            elif cnt >= 3:
                f = 0.76
                hx, hz = (ax1 - ax0) * f * 0.5, (az1 - az0) * f * 0.5
                out.append((ccx - hx, ccx + hx, ccz - hz, ccz + hz))
    return out


# ---------------------------------------------------------------------------
# Grounded prop & facade helpers
# ---------------------------------------------------------------------------
def prop_base(sc, wx, wz, half_l=0.6, half_w=0.6, yaw_deg=0.0, embed=0.06):
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    gmin = float(sc.ground_y(wx, wz))
    for su in (-1.0, 0.0, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            px = wx + su * half_l * c + sv * half_w * s
            pz = wz - su * half_l * s + sv * half_w * c
            for qx, qz in ((px, pz), (wx, pz), (px, wz), (wx, wz)):
                try:
                    v = float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
                except Exception:
                    v = float(sc.fsb.hgt_at(qx, qz))
                if v < gmin:
                    gmin = v
    return gmin - embed


def _yaw_axes(yaw_deg):
    r = math.radians(float(yaw_deg))
    c, s = math.cos(r), math.sin(r)
    return (c, -s), (s, c)


def _rect_corners(cx, cz, L, W, yaw_deg):
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    hl, hw = L * 0.5, W * 0.5
    return [
        (cx - ux * hl - vx * hw, cz - uz * hl - vz * hw),
        (cx + ux * hl - vx * hw, cz + uz * hl - vz * hw),
        (cx + ux * hl + vx * hw, cz + uz * hl + vz * hw),
        (cx - ux * hl + vx * hw, cz - uz * hl + vz * hw),
    ]


def _add_obox(sc, x, y, z, sx, sy, sz, yaw_deg, mat):
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    def p(a, b, c):
        return (x + ux * a + vx * b, y + c, z + uz * a + vz * b)

    c_l = sc.to_local(x, y, z)

    def q(pts):
        locs = [sc.to_local(*pt) for pt in pts]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx_l = e1[1] * e2[2] - e1[2] * e2[1]
        ny_l = e1[2] * e2[0] - e1[0] * e2[2]
        nz_l = e1[0] * e2[1] - e1[1] * e2[0]
        ox, oy, oz = locs[0][0] - c_l[0], locs[0][1] - c_l[1], locs[0][2] - c_l[2]
        if nx_l * ox + ny_l * oy + nz_l * oz < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        idxs = [sc.mesh.add_vert(*pp) for pp in locs]
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    q([p(-hx, -hy, -hz), p(hx, -hy, -hz), p(hx, -hy, hz), p(-hx, -hy, hz)])
    q([p(hx, -hy, -hz), p(hx, hy, -hz), p(hx, hy, hz), p(hx, -hy, hz)])
    q([p(-hx, hy, -hz), p(-hx, -hy, -hz), p(-hx, -hy, hz), p(-hx, hy, hz)])
    q([p(hx, hy, hz), p(hx, -hy, hz), p(-hx, -hy, hz), p(-hx, hy, hz)])


def quad_face(sc, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = sc.to_local(*pt(u0, y0))
    lb = sc.to_local(*pt(u1, y0))
    lc = sc.to_local(*pt(u1, y1))
    ld = sc.to_local(*pt(u0, y1))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.05, 0.05, 0.45, 0.95)):
        la = sc.to_local(*pt(ua, ya, d))
        lb = sc.to_local(*pt(ub, ya, d))
        lc = sc.to_local(*pt(ub, yb, d))
        ld = sc.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    ut = (0.0, 0.0, 1.0, 1.0)
    fw, fd = 0.065, 0.092
    if style == "recessed":
        rec = 0.14
        quad(u0, u1, y0, y1, -rec, "THA7WindowAtlasDE")
        d_out, d_in = 0.018, -rec
        for (ua_, dir_u, is_horiz_, ya_, yb_) in (
            (u0, +1.0, False, y0, y1),
            (u1, -1.0, False, y0, y1),
            (None, 0.0, True, y1, y1),
        ):
            if is_horiz_:
                la = sc.to_local(*pt(u0, ya_, d_out))
                lb = sc.to_local(*pt(u1, ya_, d_out))
                lc = sc.to_local(*pt(u1, ya_, d_in))
                ld = sc.to_local(*pt(u0, ya_, d_in))
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnz = e1[0] * e2[1] - e1[1] * e2[0]
                pts = (la, lb, lc, ld) if cnz <= 0.0 else (lb, la, ld, lc)
                uvs_j = [(0, 0), (1, 0), (1, 0.25), (0, 0.25)]
            else:
                la = sc.to_local(*pt(ua_, ya_, d_out))
                lb = sc.to_local(*pt(ua_, yb_, d_out))
                lc = sc.to_local(*pt(ua_, yb_, d_in))
                ld = sc.to_local(*pt(ua_, ya_, d_in))
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                pts = (la, lb, lc, ld) if (cnx * (dir_u * ux) + cny * (-dir_u * uz)) >= 0.0 else (lb, la, ld, lc)
                uvs_j = [(0, 0), (1, 0), (1, 0.6), (0, 0.6)]
            idxs = [sc.mesh.add_vert(*p) for p in pts]
            sc.mesh.add_face(idxs, "FacadeRevealDarkDE", uvs=uvs_j, smooth=False)
        quad(u0, u0 + fw, y0, y1, fd, frame_mat, ut)
        quad(u1 - fw, u1, y0, y1, fd, frame_mat, ut)
        quad(u0, u1, y1 - fw, y1, fd, frame_mat, ut)
        quad(u0, u1, y0, y0 + fw, fd, frame_mat, ut)
        quad(uc - 0.030, uc + 0.030, y0 + fw, y1 - fw, fd - 0.012, frame_mat, ut)
        if wh >= 1.25:
            quad(u0 + fw, u1 - fw, y1 - fw - 0.36, y1 - fw - 0.30, fd - 0.010, frame_mat, ut)
        quad(u0 - 0.12, u1 + 0.12, y0 - 0.12, y0 - 0.02, 0.19, "FacadeTrimLightDE", ut)
    elif style == "frame":
        quad(u0, u1, y0, y1, 0.015, "THA7WindowAtlasDE")
        rv = 0.075
        quad(u0 - rv, u0, y0 - 0.02, y1 + rv, 0.045, "FacadeRevealDarkDE", ut)
        quad(u1, u1 + rv, y0 - 0.02, y1 + rv, 0.045, "FacadeRevealDarkDE", ut)
        quad(u0, u1, y1, y1 + rv, 0.045, "FacadeRevealDarkDE", ut)
        quad(u0, u0 + fw, y0, y1, fd, frame_mat, ut)
        quad(u1 - fw, u1, y0, y1, fd, frame_mat, ut)
        quad(u0, u1, y1 - fw, y1, fd, frame_mat, ut)
        quad(u0, u1, y0, y0 + fw, fd, frame_mat, ut)
        quad(uc - 0.028, uc + 0.028, y0 + fw, y1 - fw, fd - 0.012, frame_mat, ut)
        quad(u0 - 0.10, u1 + 0.10, y0 - 0.11, y0 - 0.035, 0.16, "FacadeTrimLightDE", ut)
    elif style == "casement":
        quad(u0, u1, y0, y1, 0.022, "THA7WindowAtlasDE")
        quad(uc - 0.03, uc + 0.03, y0, y1, 0.06, frame_mat, ut)
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.09, y0 - 0.03, 0.13, "FacadeTrimLightDE", ut)
        quad(u0 - 0.06, u1 + 0.06, y1, y1 + 0.08, 0.05, "FacadeTrimLightDE", ut)
    else:
        quad(u0, u1, y0, y1, 0.022, "THA7WindowAtlasDE")
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.07, y0 - 0.03, 0.09, "FacadeTrimLightDE", ut)


def emit_entry_door(sc, fr, uc, base_y, frame_mat="DarkMetalFrameDE"):
    du = 0.55
    u0, u1 = uc - du, uc + du
    y0, y1 = base_y + 0.02, base_y + 2.18
    quad_face(sc, fr, u0, u1, y0, y1, 0.045, "plinth_dark_de")
    quad_face(sc, fr, u0 - 0.10, u0, y0, y1 + 0.12, 0.085, "FacadeTrimLightDE")
    quad_face(sc, fr, u1, u1 + 0.10, y0, y1 + 0.12, 0.085, "FacadeTrimLightDE")
    quad_face(sc, fr, u0 - 0.10, u1 + 0.10, y1, y1 + 0.12, 0.085, "FacadeTrimLightDE")
    quad_face(sc, fr, uc - 0.14, uc + 0.14, y0 + 0.55, y1 - 0.25, 0.06, "THA7WindowAtlasDE",
              uv=(0.05, 0.05, 0.45, 0.95))
    cw = du + 0.35
    c_top = y1 + 0.28
    quad_face(sc, fr, uc - cw, uc + cw, c_top, c_top + 0.07, 0.72, frame_mat)
    quad_face(sc, fr, uc - cw, uc + cw, c_top - 0.05, c_top + 0.01, 0.72, frame_mat)
    quad_face(sc, fr, uc - 0.04, uc + 0.04, c_top - 0.20, c_top, 0.62, frame_mat)
    quad_face(sc, fr, u0 - 0.2, u1 + 0.2, y0 - 0.10, y0 + 0.02, 0.34, "concrete_conc")


def emit_balcony(sc, fr, uc, y_floor, width=2.4, depth=1.05, parapet_h=1.02, rail_mat="BalconyRailDE"):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    ys = y_floor + 0.06
    quad_face(sc, fr, u0, u1, ys, ys + 0.14, depth, "BalconySlabDE")
    quad_face(sc, fr, u0, u1, ys - 0.02, ys + 0.14, depth, "BalconySlabDE", uv=(0, 0, 1, 1))
    yr1 = ys + 0.14 + parapet_h
    quad_face(sc, fr, u0, u1, yr1 - 0.05, yr1, depth + 0.02, rail_mat)
    quad_face(sc, fr, u0, u1, ys + 0.14 + 0.42, ys + 0.14 + 0.47, depth + 0.02, rail_mat)
    n_posts = max(2, int(width / 0.78))
    for k in range(1, n_posts):
        up = u0 + (u1 - u0) * k / n_posts
        quad_face(sc, fr, up - 0.025, up + 0.025, ys + 0.14, yr1, depth + 0.015, rail_mat)
    quad_face(sc, fr, u0, u0 + 0.05, ys + 0.14, yr1, depth + 0.015, rail_mat)
    quad_face(sc, fr, u1 - 0.05, u1, ys + 0.14, yr1, depth + 0.015, rail_mat)


def emit_dormer(sc, fr, uc, eave_y, roof_h, roof_mat, wall_mat="plaster_cream_de"):
    w = 1.15
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    d_front, d_back = -0.55, -1.95
    y_base = eave_y + 0.18
    y_top = eave_y + min(1.65, max(1.15, roof_h * 0.55))
    y_pk = y_top + 0.34
    quad_face(sc, fr, u0, u1, y_base, y_top, d_front, wall_mat)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def q(wpts, mat):
        locs = [sc.to_local(*p) for p in wpts]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx_l = e1[1] * e2[2] - e1[2] * e2[1]
        ny_l = e1[2] * e2[0] - e1[0] * e2[2]
        dc = 0.5 * (d_front + d_back)
        p_in = sc.to_local(p0x + ux * uc + nx * dc, eave_y, p0z + uz * uc + nz * dc)
        ox, oy = locs[0][0] - p_in[0], locs[0][1] - p_in[1]
        if nx_l * ox + ny_l * oy < 0.0:
            locs = [locs[0], locs[2], locs[1]] if len(locs) == 3 else [locs[0], locs[3], locs[2], locs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in locs]
        uvs = [(0, 0), (1, 0), (0.5, 1)] if len(locs) == 3 else [(0, 0), (1, 0), (1, 1), (0, 1)]
        sc.mesh.add_face(idxs, mat, uvs=uvs)

    def fp(u, d, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    q([fp(u0, d_front, y_top), fp(u1, d_front, y_top), fp(uc, d_front, y_pk)], wall_mat)
    q([fp(u0, d_front, y_base), fp(u0, d_back, y_base), fp(u0, d_back, y_top), fp(u0, d_front, y_top)], wall_mat)
    q([fp(u1, d_front, y_base), fp(u1, d_front, y_top), fp(u1, d_back, y_top), fp(u1, d_back, y_base)], wall_mat)
    q([fp(u0 - 0.14, d_front + 0.12, y_top - 0.04), fp(uc, d_front + 0.12, y_pk + 0.04),
       fp(uc, d_back, y_pk + 0.04), fp(u0 - 0.14, d_back, y_top - 0.04)], roof_mat)
    q([fp(uc, d_front + 0.12, y_pk + 0.04), fp(u1 + 0.14, d_front + 0.12, y_top - 0.04),
       fp(u1 + 0.14, d_back, y_top - 0.04), fp(uc, d_back, y_pk + 0.04)], roof_mat)
    ww, wh = 0.68, min(0.82, y_top - y_base - 0.42)
    wy0 = y_base + 0.24
    gu0, gu1 = uc - ww * 0.5, uc + ww * 0.5
    dg = d_front + 0.03
    quad_face(sc, fr, gu0, gu1, wy0, wy0 + wh, dg, "THA7WindowAtlasDE")
    quad_face(sc, fr, gu0 - 0.05, gu0, wy0, wy0 + wh, dg + 0.03, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, gu1, gu1 + 0.05, wy0, wy0 + wh, dg + 0.03, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, gu0 - 0.05, gu1 + 0.05, wy0 + wh, wy0 + wh + 0.05, dg + 0.03, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, gu0 - 0.08, gu1 + 0.08, wy0 - 0.07, wy0, dg + 0.06, "FacadeTrimLightDE", uv=(0, 0, 1, 1))


def emit_eave_cornice(sc, fr, L, eave_y, d=0.10, h=0.18, mat="FacadeTrimLightDE"):
    quad_face(sc, fr, -0.05, L + 0.05, eave_y - 0.12, eave_y + 0.02, d, mat)
    quad_face(sc, fr, -0.05, L + 0.05, eave_y - h, eave_y - 0.12, d - 0.02, mat)


def emit_shop_fascia(sc, fr, L, y_fascia, sign_key, awning_mat=None, rim_mat="FacadeTrimLightDE"):
    u0, u1 = L * 0.06, L * 0.94
    quad_face(sc, fr, u0 - 0.04, u1 + 0.04, y_fascia - 0.04, y_fascia + 0.59, 0.15, rim_mat)
    quad_face(sc, fr, u0 - 0.01, u1 + 0.01, y_fascia - 0.01, y_fascia + 0.56, 0.19, "DarkMetalFrameDE")
    mid = 0.5 * (u0 + u1)
    quad_face(sc, fr, u0 + 0.06, mid - 0.04, y_fascia + 0.02, y_fascia + 0.53, 0.21, sign_key)
    quad_face(sc, fr, mid + 0.04, u1 - 0.06, y_fascia + 0.02, y_fascia + 0.53, 0.21, sign_key)
    if awning_mat:
        aw_y0 = y_fascia - 0.10
        aw_drop = 0.36
        aw_out = 1.28
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def pt(u, y, d):
            return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        au0, au1 = u0 + 0.08, u1 - 0.08
        pa = pt(au0, aw_y0, 0.14)
        pb = pt(au1, aw_y0, 0.14)
        pc = pt(au1, aw_y0 - aw_drop, aw_out)
        pd = pt(au0, aw_y0 - aw_drop, aw_out)
        sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, awning_mat, uv_scale=0.9, smooth=False)
        sc.mesh.add_quad_auto_uv(pa, pd, pc, pb, awning_mat, uv_scale=0.9, smooth=False)
        sc.mesh.add_quad_auto_uv(
            pt(au0, aw_y0 - aw_drop - 0.24, aw_out),
            pt(au1, aw_y0 - aw_drop - 0.24, aw_out),
            pc, pd, awning_mat, uv_scale=0.9, smooth=False
        )
        for u_ck in (au0, au1):
            c_top = pt(u_ck, aw_y0, 0.14)
            c_out = pt(u_ck, aw_y0 - aw_drop, aw_out)
            c_bot = pt(u_ck, aw_y0 - aw_drop - 0.24, aw_out)
            c_wall = pt(u_ck, aw_y0 - aw_drop - 0.24, 0.14)
            idxs = [sc.mesh.add_vert(*p) for p in (c_top, c_out, c_bot, c_wall)]
            sc.mesh.add_face(idxs, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        a_hi = pt(mid, aw_y0 - aw_drop + 0.04, aw_out - 0.08)
        a_lo = pt(mid, aw_y0 - 0.65, 0.16)
        sc.mesh.add_box_world(
            (min(a_lo[0], a_hi[0]) - 0.035, min(a_lo[1], a_hi[1]) - 0.035, min(a_lo[2], a_hi[2])),
            (max(a_lo[0], a_hi[0]) + 0.035, max(a_lo[1], a_hi[1]) + 0.035, max(a_lo[2], a_hi[2]) + 0.05),
            "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True,
        )


def emit_wall_quad(sc, fr, u0, u1, y0, y1, d, mat, uv_m=2.6):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = sc.to_local(*pt(u0, y0))
    lb = sc.to_local(*pt(u1, y0))
    lc = sc.to_local(*pt(u1, y1))
    ld = sc.to_local(*pt(u0, y1))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    du = (u1 - u0) / uv_m
    dv = (y1 - y0) / uv_m
    uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
        uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs)


def emit_tri_out(sc, pts_w, mat, nx, nz, uv_scale=0.5):
    locs = [sc.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) < 0.0:
        locs = [locs[0], locs[2], locs[1]]
    du = math.hypot(pts_w[1][0] - pts_w[0][0], pts_w[1][2] - pts_w[0][2]) * uv_scale
    dv = abs(pts_w[2][1] - pts_w[0][1]) * uv_scale
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du * 0.5, dv)], smooth=False)


def emit_tri_up(sc, p0, p1, p2, mat, uv_scale=0.5):
    locs = [sc.to_local(*p) for p in (p0, p1, p2)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nzl = e1[0] * e2[1] - e1[1] * e2[0]
    if nzl < 0.0:
        locs = [locs[0], locs[2], locs[1]]
    du = math.hypot(p1[0] - p0[0], p1[2] - p0[2]) * uv_scale
    dv = math.hypot(p2[0] - p0[0], p2[2] - p0[2]) * uv_scale
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du * 0.5, dv)], smooth=False)


def _ccw_corners(corners):
    a2 = 0.0
    n = len(corners)
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        a2 += x0 * z1 - x1 * z0
    return list(reversed(corners)) if a2 > 0.0 else list(corners)


def emit_win_lean(sc, fr, uc, wy0, ww, wh, frame_mat, style="altbau"):
    """Lean 3D-framed Altbau window (6-8 quads): dark reveal backing, glazing (THA7),
    3D frame bars with projecting sill, center mullion and transom. Never a flat glass strip."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = sc.to_local(p0x + ux * ua + nx * d, ya, p0z + uz * ua + nz * d)
        lb = sc.to_local(p0x + ux * ub + nx * d, ya, p0z + uz * ub + nz * d)
        lc = sc.to_local(p0x + ux * ub + nx * d, yb, p0z + uz * ub + nz * d)
        ld = sc.to_local(p0x + ux * ua + nx * d, yb, p0z + uz * ua + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    ut = (0.0, 0.0, 1.0, 1.0)
    guv = (0.05, 0.05, 0.45, 0.95)
    if style == "altbau":
        # dark reveal backing (recess depth) + glass + 3D frame + sill + mullion + transom = 8 quads
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.02, y1 + 0.07, 0.010, "FacadeRevealDarkDE", ut)
        quad(u0, u1, y0, y1, 0.030, "THA7WindowAtlasDE", guv)
        quad(u0 - 0.02, u0 + 0.06, y0, y1, 0.068, frame_mat, ut)
        quad(u1 - 0.06, u1 + 0.02, y0, y1, 0.068, frame_mat, ut)
        quad(u0, u1, y1 - 0.06, y1 + 0.01, 0.068, frame_mat, ut)
        quad(u0 - 0.08, u1 + 0.08, y0 - 0.10, y0 + 0.05, 0.095, "FacadeTrimLightDE", ut)
        quad(uc - 0.028, uc + 0.028, y0 + 0.03, y1 - 0.05, 0.062, frame_mat, ut)
        if wh >= 1.18:
            quad(u0 + 0.04, u1 - 0.04, y1 - 0.34, y1 - 0.29, 0.060, frame_mat, ut)
    elif style == "frame":
        # 6 quads: glass + 2 side frames + top + sill + mullion
        quad(u0, u1, y0, y1, 0.020, "THA7WindowAtlasDE", guv)
        quad(u0 - 0.02, u0 + 0.055, y0, y1 + 0.02, 0.062, frame_mat, ut)
        quad(u1 - 0.055, u1 + 0.02, y0, y1 + 0.02, 0.062, frame_mat, ut)
        quad(u0, u1, y1 - 0.055, y1 + 0.02, 0.062, frame_mat, ut)
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.09, y0 + 0.035, 0.085, "FacadeTrimLightDE", ut)
        quad(uc - 0.026, uc + 0.026, y0 + 0.03, y1 - 0.05, 0.058, frame_mat, ut)
    else:  # casement (compact 3-quad framed window)
        quad(u0, u1, y0, y1, 0.026, "THA7WindowAtlasDE", guv)
        quad(uc - 0.028, uc + 0.028, y0, y1, 0.052, frame_mat, ut)
        quad(u0 - 0.05, u1 + 0.05, y0 - 0.08, y0 + 0.025, 0.075, "FacadeTrimLightDE", ut)


class _CompactBld:
    __slots__ = ("faces", "footprint", "plinth_top_y", "eave_y", "roof", "roof_h",
                 "floor_h", "floors", "roof_mat", "wall_mat")

    def __init__(self, faces, corners, plinth_top, eave_y, roof, roof_h, floor_h, floors, roof_mat, wall_mat):
        self.faces = {str(i): faces[i] for i in range(4)}
        self.footprint = corners
        self.plinth_top_y = plinth_top
        self.eave_y = eave_y
        self.roof = roof
        self.roof_h = roof_h
        self.floor_h = floor_h
        self.floors = floors
        self.roof_mat = roof_mat
        self.wall_mat = wall_mat


def _face_from_pts(p0, p1):
    dx = float(p1[0]) - float(p0[0])
    dz = float(p1[1]) - float(p0[1])
    L = math.hypot(dx, dz) or 1e-6
    ux, uz = dx / L, dz / L
    return {"p0": (float(p0[0]), float(p0[1])), "ux": ux, "uz": uz, "nx": -uz, "nz": ux, "L": L}


# ---------------------------------------------------------------------------
# Budget-safe detailed Altbau building (compact custom shell, 3D framed windows)
# ---------------------------------------------------------------------------
def add_lite_building(sc, bld, idx, block_rect, force_flat=False, forced_height=None,
                      forced_wall=None, forced_roof=None, forced_roof_mat=None,
                      detail_light=False, style_tag="res", detail_minimal=False, tier=None):
    bid = str(bld["id"])
    btype = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 100.0)
    h_total = float(forced_height if forced_height is not None else (bld.get("height_m") or 10.0))
    h_total = max(4.2, h_total)
    poly = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    try:
        rect, _m = kbk.oriented_rect_from_poly(poly)
        rect = _clamp_rect(rect, block_rect, 0.6)
        corners = _shrink_clear(sc, rect, pad=0.55, min_area=3.5)
    except Exception:
        corners = None
    if corners is None:
        return None
    corners = _orient_obb_clear(sc, corners, block_rect)
    if corners is None or abs(poly_area(corners)) < 3.5 or len(corners) != 4:
        return None
    corners = _ccw_corners(corners)

    w_mat, r_type, r_mat, _win = kbk.pick_kassel_materials(bld, idx)
    wall_mat = forced_wall or w_mat
    roof = "flat" if force_flat else (forced_roof or r_type)
    roof_mat = forced_roof_mat or r_mat
    if style_tag == "henschel":
        wall_mat = forced_wall or ("brick_red_de" if idx % 3 != 1 else "brick_sand_de")
        if not force_flat:
            roof = "gable"
            roof_mat = forced_roof_mat or ("KS056CorrugatedRoofDE" if (area >= 150.0 or idx % 2 == 0) else "KS056CorrugatedRoofGreyDE")
    elif style_tag == "clinic":
        wall_mat = forced_wall or "plaster_cream_de"
        roof_mat = forced_roof_mat or "plaster_grey_de"
        roof = "flat"
    if len(corners) != 4:
        roof = "flat"
        roof_mat = forced_roof_mat or "concrete_conc"

    is_garage = btype in ("garages", "garage", "shed", "hut", "carport")
    sign_spec = SHOP_SIGNS.get(bid)
    has_shop = bool(bld.get("shop_name")) or btype in ("retail", "commercial") or sign_spec is not None
    is_hero = (h_total >= 17.0) or bool(bld.get("shop_name")) or sign_spec is not None or structure_is_hero(bld)

    if is_garage:
        roof = "flat"
        roof_mat = "concrete_conc"
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "concrete_conc"
        floors, floor_h = 1, max(2.3, min(3.1, h_total - 0.4))
    elif roof == "flat":
        wall_h = max(3.0, h_total - 1.1)
        floors = max(1, min(10, int(round(wall_h / 3.2))))
        floor_h = max(2.75, min(3.95, wall_h / floors))
    else:
        wall_h = max(3.2, h_total - 2.6)
        floors = max(1, min(10, int(round(wall_h / 3.15))))
        floor_h = max(2.70, min(3.85, wall_h / floors))

    # Ground sampling under footprint corners + edge midpoints
    pts_g = list(corners) + [
        (0.5 * (corners[i][0] + corners[(i + 1) % 4][0]), 0.5 * (corners[i][1] + corners[(i + 1) % 4][1]))
        for i in range(4)
    ]
    gs = [float(sc.ground_y(qx, qz)) for qx, qz in pts_g]
    gmin = min(gs) - 0.12
    gmean = sum(float(sc.ground_y(qx, qz)) for qx, qz in corners) / 4.0
    y_base = gmin - 1.75
    plinth_h = 0.65
    plinth_top = gmin + plinth_h
    eave_y = plinth_top + floors * floor_h

    faces = [_face_from_pts(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    Ls = [fr["L"] for fr in faces]
    longest_i = max(range(4), key=lambda i: Ls[i])
    L0, L1 = Ls[0], Ls[1]
    short_span = min(L0, L1)
    if roof == "flat":
        roof_h = 0.55
    elif roof == "gable":
        roof_h = min(3.6, max(1.6, short_span * 0.30))
    elif roof == "hip":
        roof_h = min(3.4, max(1.5, short_span * 0.28))
    else:
        roof_h = 2.2
    plinth_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"

    cx_b = sum(p[0] for p in corners) / 4.0
    cz_b = sum(p[1] for p in corners) / 4.0

    def _dist2_streets(px, pz):
        best = 1e18
        for cl_ in _STREET_PTS:
            for qx, qz in cl_:
                d2 = (px - qx) ** 2 + (pz - qz) ** 2
                if d2 < best:
                    best = d2
        return best

    # Find street-facing side
    street_i = longest_i
    best_d2 = 1e18
    for i, fr in enumerate(faces):
        L = fr["L"]
        if L < 4.2:
            continue
        mx_ = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 2.2
        mz_ = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 2.2
        d2_ = _dist2_streets(mx_, mz_)
        if d2_ < best_d2:
            best_d2 = d2_
            street_i = i
    if best_d2 > 46.0 * 46.0:
        street_i = longest_i
    d2_bld = _dist2_streets(cx_b, cz_b)

    # Detail tier selection (no flat-box fallback on street-facing Altbau)
    # Cycle 4: outside NW (which is near its 2.10 MiB budget), raise street-facing
    # Altbau tiers so w_mid / se_mid / se_south street frontages get mid/full relief.
    if is_garage:
        tier = "shed"
    elif tier is None:
        if _NW_MODE[0]:
            if style_tag == "brandau" or is_hero:
                tier = "full"
            elif d2_bld <= 16.0 * 16.0:
                tier = "full"
            elif d2_bld <= 32.0 * 32.0 or area >= 230.0:
                tier = "mid"
            elif area < 46.0 and d2_bld > 30.0 * 30.0:
                tier = "shed"
            else:
                tier = "light"
        else:
            # Cycle 5: push non-NW street-facing Altbau to full <= 26 m and mid <= 48 m
            if style_tag == "brandau" or is_hero:
                tier = "full"
            elif d2_bld <= 26.0 * 26.0:
                tier = "full"
            elif d2_bld <= 48.0 * 48.0 or area >= 160.0:
                tier = "mid"
            elif area < 46.0 and d2_bld > 34.0 * 34.0:
                tier = "shed"
            else:
                tier = "light"

    # ---- Structural shell: compact walls, plinth, roof ----
    is_flat = (roof == "flat")
    wall_top = eave_y + (0.45 if is_flat else 0.0)
    for fr in faces:
        emit_wall_quad(sc, fr, 0.0, fr["L"], y_base, wall_top, 0.0, wall_mat, uv_m=2.6)
        emit_wall_quad(sc, fr, -0.03, fr["L"] + 0.03, y_base, plinth_top, 0.03, plinth_mat, uv_m=2.2)

    ov = 0.34
    if is_flat:
        deck_y = eave_y + 0.20
        add_wquad(sc, [(corners[0][0], deck_y, corners[0][1]), (corners[1][0], deck_y, corners[1][1]),
                       (corners[2][0], deck_y, corners[2][1]), (corners[3][0], deck_y, corners[3][1])],
                  roof_mat, uv_scale=0.5, force_up=True)
        for fr in faces:
            quad_face(sc, fr, -0.02, fr["L"] + 0.02, wall_top - 0.13, wall_top + 0.02, 0.06, roof_mat)
    else:
        ridge_y = eave_y + roof_h
        if L0 >= L1:
            ru = (faces[0]["ux"], faces[0]["uz"])
            rv = (faces[1]["ux"], faces[1]["uz"])
        else:
            ru = (faces[1]["ux"], faces[1]["uz"])
            rv = (faces[0]["ux"], faces[0]["uz"])
        c0x, c0z = corners[0]
        us = [(p[0] - c0x) * ru[0] + (p[1] - c0z) * ru[1] for p in corners]
        vs = [(p[0] - c0x) * rv[0] + (p[1] - c0z) * rv[1] for p in corners]
        u0, u1 = min(us), max(us)
        v0, v1 = min(vs), max(vs)
        vmid = 0.5 * (v0 + v1)

        def wp_uv(u, v, y):
            return (c0x + ru[0] * u + rv[0] * v, y, c0z + ru[1] * u + rv[1] * v)

        if roof == "gable":
            for sv in (-1.0, 1.0):
                ve = (v0 - ov) if sv < 0 else (v1 + ov)
                add_wquad(sc, [wp_uv(u0 - ov, ve, eave_y), wp_uv(u1 + ov, ve, eave_y),
                               wp_uv(u1 + ov, vmid, ridge_y), wp_uv(u0 - ov, vmid, ridge_y)],
                          roof_mat, uv_scale=0.5, force_up=True)
            # gable triangles on end walls
            emit_tri_out(sc, [wp_uv(u0, v0, eave_y), wp_uv(u0, v1, eave_y), wp_uv(u0, vmid, ridge_y)],
                         wall_mat, -ru[0], -ru[1], uv_scale=0.5)
            emit_tri_out(sc, [wp_uv(u1, v0, eave_y), wp_uv(u1, v1, eave_y), wp_uv(u1, vmid, ridge_y)],
                         wall_mat, ru[0], ru[1], uv_scale=0.5)
        else:  # hip
            hh = 0.5 * (u1 - u0) - 0.5 * (v1 - v0) + ov * 0.85
            hh = max(0.05, hh) if (u1 - u0) >= (v1 - v0) else 0.0
            um = 0.5 * (u0 + u1)
            r0 = wp_uv(um - hh, vmid, ridge_y)
            r1 = wp_uv(um + hh, vmid, ridge_y)
            add_wquad(sc, [wp_uv(u0 - ov, v0 - ov, eave_y), wp_uv(u1 + ov, v0 - ov, eave_y), r1, r0],
                      roof_mat, uv_scale=0.5, force_up=True)
            add_wquad(sc, [wp_uv(u0 - ov, v1 + ov, eave_y), wp_uv(u1 + ov, v1 + ov, eave_y), r1, r0],
                      roof_mat, uv_scale=0.5, force_up=True)
            emit_tri_up(sc, wp_uv(u0 - ov, v0 - ov, eave_y), wp_uv(u0 - ov, v1 + ov, eave_y), r0, roof_mat)
            emit_tri_up(sc, wp_uv(u1 + ov, v0 - ov, eave_y), wp_uv(u1 + ov, v1 + ov, eave_y), r1, roof_mat)

    bh = _CompactBld(faces, corners, plinth_top, eave_y, roof, roof_h, floor_h, floors, roof_mat, wall_mat)

    # ---- Collision box (same convention as BuildingHandle) ----
    bname = bid.replace("/", "_").replace(" ", "_")[:24]
    best = None
    arr = corners
    for i in range(4):
        dx = arr[(i + 1) % 4][0] - arr[i][0]
        dz = arr[(i + 1) % 4][1] - arr[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in arr]
        pv = [p[0] * vx + p[1] * vz for p in arr]
        lu = max(pu) - min(pu)
        lv = max(pv) - min(pv)
        area_o = lu * lv
        if best is None or area_o < best[0]:
            uc, vc = 0.5 * (min(pu) + max(pu)), 0.5 * (min(pv) + max(pv))
            ccx = uc * ux + vc * vx
            ccz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                best = (area_o, ccx, ccz, lu, lv, yaw)
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = (area_o, ccx, ccz, lv, lu, yaw)
    if best is not None:
        sc.register_collision_box(
            f"b_{idx:03d}_{bname}", "building", best[1], best[2], best[3], best[4], best[5],
            gmin, plinth_h + floors * floor_h + roof_h, footprint_xz=[list(p) for p in corners],
        )

    # ---- Facade trim: cornices, base belt ----
    fr_st = faces[street_i]
    Lst = fr_st["L"]
    if tier in ("full", "mid"):
        emit_eave_cornice(sc, fr_st, Lst, eave_y, d=0.12 if tier == "full" else 0.09)
        if tier == "full" and longest_i != street_i and Ls[longest_i] >= 10.0:
            emit_eave_cornice(sc, faces[longest_i], Ls[longest_i], eave_y, d=0.09)
        if tier == "full" and Lst >= 7.5:
            quad_face(sc, fr_st, -0.02, Lst + 0.02, plinth_top - 0.10, plinth_top + 0.02, 0.085,
                      "FacadeTrimLightDE", uv=(0, 0, 1, 1))

    # ---- Windows & entry doors (lean 3D framed windows on every building) ----
    fm_base = "WhiteFrameDE" if wall_mat != "KS056AptBlueGreyDE" else "WhiteFrameDE"

    def emit_face_windows(fi, bays_max, w_style, fl_mode="all", door=False):
        fr = faces[fi]
        L = fr["L"]
        if L < 3.6:
            return
        bays = max(1, min(bays_max, int(round(L / 5.4))))
        usable = max(1.0, L - 1.3)
        bay_w = usable / bays
        ww = min(1.32, max(0.76, bay_w * 0.46))
        wh = min(1.46, max(0.90, floor_h - 1.10))
        wy_base = 0.88
        start_fl = 1 if (fi == street_i and has_shop and floors >= 2) else 0
        if floors <= start_fl:
            return
        door_skip = None
        if door and L >= 6.6:
            door_skip = bays // 2
            uc_d = 0.65 + bay_w * (door_skip + 0.5)
            emit_entry_door(sc, fr, uc_d, plinth_top, frame_mat="DarkMetalFrameDE")
        if tier == "shed":
            wy0 = plinth_top + 0.85
            whs = min(1.10, max(0.78, floor_h - 1.20))
            if wy0 + whs < eave_y - 0.15:
                for b_i in range(bays):
                    emit_win_lean(sc, fr, 0.65 + bay_w * (b_i + 0.5), wy0, min(1.0, bay_w * 0.44), whs, fm_base, style="casement")
            return
        fl_list = range(start_fl, floors)
        if fl_mode == "mid_only":
            fl_list = [1] if floors > 1 else [0]
        elif fl_mode == "ground_upper":
            fl_list = [fl for fl in range(start_fl, floors) if fl in (start_fl, floors - 1)]
        for fl in fl_list:
            wy0 = plinth_top + fl * floor_h + wy_base
            if wy0 + wh > eave_y - 0.22:
                wy0 = max(plinth_top + fl * floor_h + 0.32, eave_y - 0.22 - wh)
            if wy0 + 0.30 < plinth_top + fl * floor_h:
                continue
            for b_i in range(bays):
                if fl == 0 and b_i == door_skip:
                    continue
                uc = 0.65 + bay_w * (b_i + 0.5)
                emit_win_lean(sc, fr, uc, wy0, ww, wh, fm_base, style=w_style)

    if tier == "shed":
        fi = street_i if Ls[street_i] >= 3.4 else longest_i
        emit_face_windows(fi, 2 if Ls[fi] >= 9.0 else 1, "casement")
    elif tier == "full":
        st_style = "altbau" if (is_hero or idx % 2 == 0 or style_tag == "brandau" or True) else "frame"
        emit_face_windows(street_i, 3 if Lst < 28.0 else 4, st_style,
                          fl_mode="all", door=True)
        if longest_i != street_i:
            emit_face_windows(longest_i, 2 if Ls[longest_i] < 22.0 else 3,
                              "frame" if not _NW_MODE[0] else "frame", fl_mode="ground_upper")
        for fi in range(4):
            if fi in (street_i, longest_i):
                continue
            if Ls[fi] >= 9.0:
                emit_face_windows(fi, 1, "casement" if _NW_MODE[0] else "frame", fl_mode="mid_only")
    elif tier == "mid":
        # Cycle 5/6: full 3D frame windows on every street-facing Altbau (non-NW & NW budget headroom)
        st_style = "frame" if (Lst >= 5.5 and (not _NW_MODE[0] or d2_bld <= 40.0 * 40.0)) else "casement"
        emit_face_windows(street_i, 3 if Lst < 26.0 else 4, st_style, fl_mode="ground_upper", door=True)
        if longest_i != street_i and Ls[longest_i] >= 11.0 and d2_bld <= 32.0 * 32.0:
            emit_face_windows(longest_i, 2, "frame" if not _NW_MODE[0] and d2_bld <= 26.0 * 26.0 else "casement", fl_mode="mid_only")
    else:  # light
        is_nw_close = _NW_MODE[0] and d2_bld <= 30.0 * 30.0 and Lst >= 5.5
        emit_face_windows(street_i, 2 if Lst < 20.0 else 3,
                          "frame" if (not _NW_MODE[0] or is_nw_close) else "casement", fl_mode="ground_upper")

    # ---- Balconies (brandau / select Altbau) ----
    is_resi = (not has_shop) and (not is_garage) and floors >= 2 and 80.0 <= area <= 820.0
    if (tier == "full" and is_resi and Lst >= 9.5 and (style_tag == "brandau" or idx % 3 == 0 or (is_hero and idx % 2 == 0))) or (tier == "mid" and is_resi and Lst >= 9.5 and _NW_MODE[0] and d2_bld <= 36.0 * 36.0 and idx % 2 == 0):
        uc_b = 0.70 + (Lst - 1.4) * (0.26 if idx % 2 == 0 else 0.74)
        mx_b = fr_st["p0"][0] + fr_st["ux"] * uc_b + fr_st["nx"] * 1.45
        mz_b = fr_st["p0"][1] + fr_st["uz"] * uc_b + fr_st["nz"] * 1.45
        if _is_clear(sc, mx_b, mz_b, pad=0.35):
            for fl in range(1, min(floors, 4)):
                yf = plinth_top + fl * floor_h
                if yf + 2.45 > eave_y:
                    continue
                emit_balcony(sc, fr_st, uc_b, yf - 0.25, width=min(2.35, Lst * 0.24), depth=1.05)

    # ---- Dormers (full tier pitched Altbau only) ----
    if tier == "full" and (roof in ("gable", "hip")) and bh.roof_h >= 2.0 and Lst >= 10.5 and (is_hero or idx % 3 == 1) and not has_shop:
        uc_d = Lst * (0.32 if idx % 2 == 0 else 0.68)
        emit_dormer(sc, fr_st, uc_d, eave_y, bh.roof_h, roof_mat, wall_mat)

    # ---- Chimneys ----
    if tier in ("full", "mid") and roof in ("gable", "hip") and bh.roof_h >= 1.8 and (is_hero or idx % 5 == 0) and area >= 52.0:
        gy_top = eave_y + bh.roof_h * 0.38
        ch_w = 0.42
        add_wbox(sc, cx_b - ch_w, cx_b + ch_w, cz_b - ch_w, cz_b + ch_w,
                 gy_top - 0.6, gy_top + bh.roof_h * 0.62 + 0.95,
                 "brick_red_de" if idx % 3 else "plinth_dark_de", uv_scale=1.5)

    # ---- Shopfront band + fascia sign + awning ----
    shop_i = street_i if Lst >= 6.5 else longest_i
    if (has_shop or sign_spec) and faces[shop_i]["L"] >= 6.0:
        fr = faces[shop_i]
        L = fr["L"]
        u0, u1 = L * 0.05, L * 0.95
        gy = plinth_top
        gh = min(2.90, max(1.95, floor_h - 0.58))
        quad_face(sc, fr, u0, u1, gy + 0.18, gy + gh, 0.04, "THA7WindowAtlasDE",
                  uv=(0.05, 0.05, 0.45, 0.95))
        quad_face(sc, fr, u0 - 0.06, u1 + 0.06, gy + gh, gy + gh + 0.14, 0.12, "DarkMetalFrameDE")
        quad_face(sc, fr, u0 - 0.04, u0 + 0.12, gy + 0.18, gy + gh, 0.09, "DarkMetalFrameDE")
        quad_face(sc, fr, u1 - 0.12, u1 + 0.04, gy + 0.18, gy + gh, 0.09, "DarkMetalFrameDE")
        quad_face(sc, fr, u0, u1, gy + 0.16, gy + 0.36, 0.10, "plinth_dark_de")
        n_posts = max(1, min(5, int(L / 5.2)))
        for p_i in range(1, n_posts + 1):
            um = u0 + (u1 - u0) * p_i / (n_posts + 1)
            quad_face(sc, fr, um - 0.06, um + 0.06, gy + 0.18, gy + gh, 0.075, "DarkMetalFrameDE")
        if sign_spec is not None:
            sign_mat, awn_mat = sign_spec
            mx_s = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 1.70
            mz_s = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 1.70
            if not _is_clear(sc, mx_s, mz_s, pad=0.30):
                awn_mat = None
            emit_shop_fascia(sc, fr, L, gy + gh + 0.22, sign_mat, awning_mat=awn_mat)
        else:
            quad_face(sc, fr, u0, u1, gy + gh, gy + gh + 0.36, 0.12, "DarkMetalFrameDE")

    # ---- Rooftop plant for hero flat roofs ----
    if is_hero and not is_garage and bh.roof == "flat":
        gy_top = eave_y + 0.22
        add_wbox(sc, cx_b - 1.4, cx_b + 1.4, cz_b - 1.0, cz_b + 1.0, gy_top, gy_top + 1.35,
                 "plaster_grey_de", uv_scale=1.5)
    return bh


def structure_is_hero(bld):
    bid = str(bld.get("id") or "")
    return bid in (
        "Building_DEHE06180000uLdi", "way/165013007", "Building_DEHE06180000uLnJ",
        "Building_DEHE06180000uLo4", "Building_DEHE06180000uL6z",
        "way/241011435", "way/241011457", "way/241011463", "way/241239931",
    )


# ---------------------------------------------------------------------------
# World-space geometry helpers
# ---------------------------------------------------------------------------
def add_wquad(sc, pts_w, mat, uv_scale=None, smooth=False, force_up=False):
    pts_l = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    sc.mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat, uv_scale=uv_scale, smooth=smooth, force_up=force_up)


def add_wtri(sc, p0, p1, p2, mat, smooth=False):
    sc.mesh.add_tri_world(sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2), mat, smooth=smooth)


def add_wpoly(sc, pts_w, mat):
    sc.mesh.add_poly_world([sc.to_local(*p) for p in pts_w], mat, smooth=False)


def add_wbox(sc, x0, x1, z0, z1, y0, y1, mat, uv_scale=3.0):
    loc0 = sc.to_local(min(x0, x1), min(y0, y1), max(z0, z1))
    loc1 = sc.to_local(max(x0, x1), max(y0, y1), min(z0, z1))
    sc.mesh.add_box_world(
        (min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
        (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
        mat, uv_scale=uv_scale,
    )


def add_wcyl(sc, wx, wz, y_bot, y_top, radius, mat, segs=8, cap_top=True):
    lx, ly, lz0 = sc.to_local(wx, y_bot, wz)
    _, _, lz1 = sc.to_local(wx, y_top, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_box(sc, cx, cz, L, W, yaw_deg, y0, y1, mat, uv_scale=3.0):
    cs = _rect_corners(cx, cz, L, W, yaw_deg)
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]
        add_wquad(sc, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat, uv_scale=uv_scale)
    add_wquad(sc, [(cs[0][0], y1, cs[0][1]), (cs[1][0], y1, cs[1][1]), (cs[2][0], y1, cs[2][1]), (cs[3][0], y1, cs[3][1])], mat, uv_scale=uv_scale)


def ground_bounds(sc, x0, x1, z0, z1):
    ys = []
    for fx in (0.0, 0.25, 0.5, 0.75, 1.0):
        for fz in (0.0, 0.25, 0.5, 0.75, 1.0):
            ys.append(float(sc.ground_y(x0 + (x1 - x0) * fx, z0 + (z1 - z0) * fz)))
    return min(ys), sum(ys) / len(ys), max(ys)


# ---------------------------------------------------------------------------
# Bespoke Henschel red-brick industrial hall (Cycle 3: corrugated roofs,
# bright north-light sawtooth glazing, mullioned steel-sash factory windows,
# stepped museum gable & portal)
# ---------------------------------------------------------------------------
def _hall_face_detail(sc, fr, FL, gmean, eave_y, nb, lite, mat_frame="DarkMetalFrameDE", inside_fn=None):
    """Industrial facade (lean): brick pilasters, string courses, mullioned steel-sash windows."""
    face_len = max(4.0, eave_y - gmean)
    for yb_off in (0.36, 0.70):
        y_c = gmean + face_len * yb_off
        quad_face(sc, fr, -0.04, FL + 0.04, y_c - 0.15, y_c + 0.15, 0.15, "KS056BrickTrimDE")
    quad_face(sc, fr, -0.05, FL + 0.05, eave_y - 0.28, eave_y + 0.03, 0.22, "KS056BrickTrimDE")
    bay_w = FL / nb
    for i in range(1, nb):
        up = i * bay_w
        if 0.45 < up < FL - 0.45:
            pxp = fr["p0"][0] + fr["ux"] * up + fr["nx"] * 0.1
            pzp = fr["p0"][1] + fr["uz"] * up + fr["nz"] * 0.1
            if inside_fn is not None and not inside_fn(pxp, pzp):
                continue
            quad_face(sc, fr, up - 0.34, up + 0.34, gmean - 0.2, eave_y - 0.10, 0.19, "KS056BrickDarkDE")
    for i in range(nb):
        uc = (i + 0.5) * bay_w
        ww = min(2.70, bay_w * 0.54)
        wy0 = gmean + 1.45
        wy1 = min(eave_y - 0.95, wy0 + max(2.6, min(5.2, face_len * 0.48)))
        if wy1 - wy0 < 1.6:
            continue
        pxc = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.05
        pzc = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.05
        if inside_fn is not None and not inside_fn(pxc, pzc):
            continue
        # recessed dark reveal surround + glazing
        quad_face(sc, fr, uc - ww * 0.5 - 0.18, uc + ww * 0.5 + 0.18, wy0 - 0.18, wy1 + 0.20, 0.045, "KS056BrickDarkDE")
        quad_face(sc, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy1, 0.085, "THA7WindowAtlasDE",
                  uv=(0.05, 0.05, 0.45, 0.95))
        # segmental brick arch head + sill
        quad_face(sc, fr, uc - ww * 0.5 - 0.24, uc + ww * 0.5 + 0.24, wy1 + 0.02, wy1 + 0.24, 0.18, "KS056BrickTrimDE")
        quad_face(sc, fr, uc - ww * 0.5 - 0.16, uc + ww * 0.5 + 0.16, wy0 - 0.22, wy0 - 0.02, 0.16, "KS056BrickTrimDE")
        # Steel-sash factory window grid: 2 vertical mullions + 2 horizontal transoms
        hgt = wy1 - wy0
        for k_v in (1, 2):
            uv_ = uc - ww * 0.5 + ww * k_v / 3.0
            quad_face(sc, fr, uv_ - 0.048, uv_ + 0.048, wy0, wy1, 0.115, mat_frame)
        for ti in (1, 2, 3):
            yt = wy0 + hgt * ti / 4.0
            quad_face(sc, fr, uc - ww * 0.5, uc + ww * 0.5, yt - 0.048, yt + 0.048, 0.112, mat_frame)
    # roof eave gutter + one downspout
    quad_face(sc, fr, -0.05, FL + 0.05, eave_y - 0.42, eave_y - 0.26, 0.36, "GalvSteelDE")
    px = fr["p0"][0] + fr["ux"] * 0.5 + fr["nx"] * 0.24
    pz = fr["p0"][1] + fr["uz"] * 0.5 + fr["nz"] * 0.24
    add_wcyl(sc, px, pz, gmean - 0.2, eave_y - 0.3, 0.085, "GalvSteelDE", segs=4, cap_top=False)


def _emit_sign_quad(sc, fr, u0, u1, y0, y1, d, sign_mat):
    quad_face(sc, fr, u0 - 0.08, u1 + 0.08, y0 - 0.08, y1 + 0.08, d - 0.03, "DarkMetalFrameDE")
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def sp(u, y, dd):
        return sc.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    la = sp(u0, y0, d)
    lb = sp(u1, y0, d)
    lc = sp(u1, y1, d)
    ld = sp(u0, y1, d)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    else:
        pts = (lb, la, ld, lc)
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, sign_mat, uvs=uvs, smooth=False)


def build_henschel_hall(sc, poly, h_top=10.65, sawtooth=True, arch=True, chimney=False,
                        portal_face="south", sign_mat=None, name="hs_hall", idx=0, tooth_rise=2.3,
                        detail="full", roof_variant=None, gable_front=False, wall_signs=None,
                        stepped_v=None, rooftop_signs=None):
    """Bespoke red-brick Henschel industrial hall from an exact 4-point footprint:
    weathered corrugated steel sawtooth/gable roof with bright north-light ridge glazing,
    roof ventilator cowls, brick pilasters, double string courses, mullioned steel-sash
    factory windows with brick arches & sills, galvanized gutters/downspouts, chimney,
    stepped Flemish gable front and museum portal / sign fascia."""
    n = len(poly)
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    gmin, gmean, gmax = ground_bounds(sc, min(xs), max(xs), min(zs), max(zs))
    base = gmin - 1.7
    ex, ez = poly[1][0] - poly[0][0], poly[1][1] - poly[0][1]
    Lraw = math.hypot(ex, ez) or 1.0
    ux, uz = ex / Lraw, ez / Lraw
    vx0, vz0 = -uz, ux
    pu = [p[0] * ux + p[1] * uz for p in poly]
    pv = [p[0] * vx0 + p[1] * vz0 for p in poly]
    L = max(pu) - min(pu)
    W = max(pv) - min(pv)
    if n == 4:
        e2x, e2z = poly[2][0] - poly[1][0], poly[2][1] - poly[1][1]
        Wraw = math.hypot(e2x, e2z) or 1.0
        if Lraw < Wraw:
            ux, uz = e2x / Wraw, e2z / Wraw
            vx0, vz0 = -uz, ux
            pu = [p[0] * ux + p[1] * uz for p in poly]
            pv = [p[0] * vx0 + p[1] * vz0 for p in poly]
            L = max(pu) - min(pu)
            W = max(pv) - min(pv)
    uc, vc = 0.5 * (min(pu) + max(pu)), 0.5 * (min(pv) + max(pv))
    cx = uc * ux + vc * vx0
    cz = uc * uz + vc * vz0
    vx, vz = vx0, vz0
    yaw_deg = math.degrees(math.atan2(uz, ux))

    def wp(u, v, y):
        return (cx + ux * u + vx * v, y, cz + uz * u + vz * v)

    roof_mat = "KS056CorrugatedRoofDE" if (roof_variant == "brown" or (roof_variant is None and idx % 2 == 0)) else "KS056CorrugatedRoofGreyDE"
    _inside = None
    if n > 4:
        def _inside(pxq, pzq):
            cxq_ = sum(p[0] for p in poly) / n
            czq_ = sum(p[1] for p in poly) / n
            dxq, dzq = cxq_ - pxq, czq_ - pzq
            dlq = math.hypot(dxq, dzq) or 1.0
            return point_in_poly(pxq + dxq / dlq * 0.45, pzq + dzq / dlq * 0.45, poly)
    eave_y = gmean + h_top - (tooth_rise if sawtooth else 0.0)
    if sawtooth:
        ridge_y = eave_y + tooth_rise
    else:
        ridge_y = eave_y + min(2.6, max(1.5, h_top * 0.24))
    top_y = ridge_y

    # walls: exact polygon faces
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        add_wquad(sc, [(a[0], base, a[1]), (b[0], base, b[1]), (b[0], eave_y, b[1]), (a[0], eave_y, a[1])],
                  "brick_red_de", uv_scale=4.5)
    # stone plinth band slightly proud
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ex_, ez_ = b[0] - a[0], b[1] - a[1]
        el = math.hypot(ex_, ez_) or 1.0
        ox_, oz_ = cx - 0.5 * (a[0] + b[0]), cz - 0.5 * (a[1] + b[1])
        ol = math.hypot(ox_, oz_) or 1.0
        dx_, dz_ = ox_ / ol * 0.08, oz_ / ol * 0.08
        add_wquad(sc, [(a[0] + dx_, base, a[1] + dz_), (b[0] + dx_, base, b[1] + dz_),
                       (b[0] + dx_, gmean + 1.15, b[1] + dz_), (a[0] + dx_, gmean + 1.15, a[1] + dz_)],
                  "stone_wall_de", uv_scale=2.5)

    half_l, half_w = L * 0.5, W * 0.5
    lite = (detail == "lite")
    for side_key in ("v+", "v-", "u+", "u-"):
        if side_key in ("v+", "v-"):
            sv = 1.0 if side_key == "v+" else -1.0
            FL = L
            nb = max(1, min(8, int(round(FL / 6.8))))
            fr = {
                "p0": (cx - ux * half_l + vx * sv * half_w, cz - uz * half_l + vz * sv * half_w),
                "ux": ux, "uz": uz, "nx": vx * sv, "nz": vz * sv, "L": FL,
            }
        else:
            su = 1.0 if side_key == "u+" else -1.0
            FL = W
            nb = max(1, min(4, int(round(FL / 7.8))))
            p0x = cx + ux * su * half_l - vx * half_w
            p0z = cz + uz * su * half_l - vz * half_w
            fr = {"p0": (p0x, p0z), "ux": vx, "uz": vz, "nx": ux * su, "nz": uz * su, "L": FL}
        _hall_face_detail(sc, fr, FL, gmean, eave_y, nb, lite, inside_fn=_inside)

    # Stepped Flemish brick parapet gable on a chosen long side (v+ / v-), visible above roofline
    if stepped_v in ("v+", "v-") and n == 4:
        sv_p = 1.0 if stepped_v == "v+" else -1.0
        vp_ = sv_p * (half_w + 0.13)
        # Central stepped gable accent (3 steps over the middle bays), stone-capped
        st_steps = [(-0.62, 0.62, eave_y + 1.15), (-0.36, 0.36, eave_y + 2.05),
                    (-0.17, 0.17, eave_y + 2.95)]
        for (fa, fb, yt) in st_steps:
            ua_, ub_ = fa * half_l, fb * half_l
            if sv_p > 0:
                add_wquad(sc, [wp(ua_, vp_, eave_y - 0.5), wp(ub_, vp_, eave_y - 0.5),
                               wp(ub_, vp_, yt), wp(ua_, vp_, yt)], "brick_red_de", uv_scale=3.6)
            else:
                add_wquad(sc, [wp(ub_, vp_, eave_y - 0.5), wp(ua_, vp_, eave_y - 0.5),
                               wp(ua_, vp_, yt), wp(ub_, vp_, yt)], "brick_red_de", uv_scale=3.6)
            # stone coping cap
            add_wquad(sc, [wp(ua_ - 0.10, vp_ - sv_p * 0.20, yt), wp(ub_ + 0.10, vp_ - sv_p * 0.20, yt),
                           wp(ub_ + 0.10, vp_ + sv_p * 0.18, yt + 0.20), wp(ua_ - 0.10, vp_ + sv_p * 0.18, yt + 0.20)],
                      "KS056BrickTrimDE", uv_scale=1.4, force_up=True)

    # Optional large painted HENSCHEL / MUSEUM wall sign on a chosen face
    if wall_signs:
        for ws in wall_signs:
            sk = ws.get("side", "v-")
            sign_mat_ = ws.get("mat", "KS056Sign_HENSCHEL_Fascia")
            sw = float(ws.get("w", 8.0))
            sh_ = float(ws.get("h", 1.9))
            if "y_off" in ws:
                yc = gmean + float(ws["y_off"])
            else:
                yc = float(ws.get("y", gmean + (eave_y - gmean) * 0.72))
            frac = float(ws.get("u_frac", 0.5))
            if sk in ("v+", "v-"):
                sv = 1.0 if sk == "v+" else -1.0
                FLs = L
                fr_s = {"p0": (cx - ux * half_l + vx * sv * half_w, cz - uz * half_l + vz * sv * half_w),
                        "ux": ux, "uz": uz, "nx": vx * sv, "nz": vz * sv, "L": FLs}
            else:
                su = 1.0 if sk == "u+" else -1.0
                FLs = W
                fr_s = {"p0": (cx + ux * su * half_l - vx * half_w, cz + uz * su * half_l - vz * half_w),
                        "ux": vx, "uz": vz, "nx": ux * su, "nz": uz * su, "L": FLs}
            uc_s = FLs * frac
            _emit_sign_quad(sc, fr_s, uc_s - sw * 0.5, uc_s + sw * 0.5, yc - sh_ * 0.5, yc + sh_ * 0.5, 0.24, sign_mat_)

    # Cycle 5: large freestanding steel-truss rooftop lettering along the roof ridge / south gable
    if rooftop_signs:
        for rs in rooftop_signs:
            sk = rs.get("side", "v+")
            sign_mat_ = rs.get("mat", "KS056Sign_MUSEUM_Rooftop")
            sw = float(rs.get("w", 18.0))
            sh_ = float(rs.get("h", 3.0))
            lift = float(rs.get("lift", 0.55))
            frac = float(rs.get("u_frac", 0.5))
            y_bot = ridge_y + lift
            y_mid = y_bot + sh_ * 0.5
            if sk in ("v+", "v-"):
                sv = 1.0 if sk == "v+" else -1.0
                FLs = L
                fr_s = {"p0": (cx - ux * half_l + vx * sv * (half_w + 0.20), cz - uz * half_l + vz * sv * (half_w + 0.20)),
                        "ux": ux, "uz": uz, "nx": vx * sv, "nz": vz * sv, "L": FLs}
                span_ax, spx, spz = ux, uz, (vx * sv, vz * sv)
                # vertical steel posts from roof edge up to sign top + back rails
                for kp in range(6):
                    up_ = FLs * frac - sw * 0.48 + sw * 0.96 * kp / 5.0
                    pxp = fr_s["p0"][0] + ux * up_ + fr_s["nx"] * 0.10
                    pzp = fr_s["p0"][1] + uz * up_ + fr_s["nz"] * 0.10
                    add_wbox(sc, pxp - 0.11, pxp + 0.11, pzp - 0.11, pzp + 0.11,
                             ridge_y - 0.9, y_bot + sh_ + 0.08, "GalvSteelDE", uv_scale=1.6)
                    # diagonal back brace into roof slope
                    bx_ = pxp - fr_s["nx"] * 1.9
                    bz_ = pzp - fr_s["nz"] * 1.9
                    add_wbox(sc, 0.5 * (pxp + bx_) - 0.07, 0.5 * (pxp + bx_) + 0.07,
                             0.5 * (pzp + bz_) - 0.07, 0.5 * (pzp + bz_) + 0.07,
                             eave_y + 0.2, y_mid, "GalvSteelDE", uv_scale=1.6)
            else:
                su = 1.0 if sk == "u+" else -1.0
                FLs = W
                fr_s = {"p0": (cx + ux * su * (half_l + 0.20) - vx * half_w, cz + uz * su * (half_l + 0.20) - vz * half_w),
                        "ux": vx, "uz": vz, "nx": ux * su, "nz": uz * su, "L": FLs}
                for kp in range(5):
                    up_ = FLs * frac - sw * 0.48 + sw * 0.96 * kp / 4.0
                    pxp = fr_s["p0"][0] + vx * up_ + fr_s["nx"] * 0.10
                    pzp = fr_s["p0"][1] + vz * up_ + fr_s["nz"] * 0.10
                    add_wbox(sc, pxp - 0.11, pxp + 0.11, pzp - 0.11, pzp + 0.11,
                             ridge_y - 0.9, y_bot + sh_ + 0.08, "GalvSteelDE", uv_scale=1.6)
            uc_s = FLs * frac
            _emit_sign_quad(sc, fr_s, uc_s - sw * 0.5, uc_s + sw * 0.5, y_bot, y_bot + sh_, 0.26, sign_mat_)

    # Stepped / Flemish brick gable accent on street-facing short end
    if not sawtooth and gable_front and n >= 4:
        # ridge runs along u; street end is u = +half_l (or -half_l) facing street
        best_su, best_d2 = 1.0, 1e18
        for su in (1.0, -1.0):
            mx_t, mz_t = cx + ux * su * (half_l + 1.0), cz + uz * su * (half_l + 1.0)
            d_st = min(((mx_t - qx) ** 2 + (mz_t - qz) ** 2) for cl_ in _STREET_PTS for qx, qz in cl_)
            if d_st < best_d2:
                best_d2, best_su = d_st, su
        su = best_su
        uu = su * (half_l + 0.02)
        steps = [(-half_w, half_w, eave_y + 0.55, 0.0),
                 (-half_w * 0.72, half_w * 0.72, ridge_y + 0.65, 0.02),
                 (-half_w * 0.36, half_w * 0.36, ridge_y + 1.45, 0.04)]
        for (va, vb, yt, off) in steps:
            pc = wp(uu + su * off, va, eave_y - 0.3)
            pd = wp(uu + su * off, vb, eave_y - 0.3)
            pe = wp(uu + su * off, vb, yt)
            pf = wp(uu + su * off, va, yt)
            if su > 0:
                add_wquad(sc, [pc, pd, pe, pf], "brick_red_de", uv_scale=3.5)
                add_wquad(sc, [pf, pe, pd, pc], "brick_red_de", uv_scale=3.5)
            else:
                add_wquad(sc, [pd, pc, pf, pe], "brick_red_de", uv_scale=3.5)
                add_wquad(sc, [pe, pf, pc, pd], "brick_red_de", uv_scale=3.5)
            # stone coping cap
            ca = wp(uu + su * (off + 0.10), va - 0.12, yt)
            cb = wp(uu + su * (off + 0.10), vb + 0.12, yt)
            cc = wp(uu, vb + 0.12, yt + 0.12)
            cd = wp(uu, va - 0.12, yt + 0.12)
            add_wquad(sc, [ca, cb, cc, cd], "KS056BrickTrimDE", uv_scale=1.5, force_up=True)
        # gabled sign board + circular gable vent
        fr_g = {"p0": wp(uu + su * 0.08, -half_w, 0.0)[0::2],
                "ux": vx * (1.0 if su > 0 else -1.0) * 0.0 + vx, "uz": vz,
                "nx": ux * su, "nz": uz * su, "L": 2.0 * half_w}
        # normalize ux/uz to face frame convention: d = su * side
        fr_g = {"p0": (wp(uu + su * 0.08, -half_w, 0.0)[0], wp(uu + su * 0.08, -half_w, 0.0)[2]),
                "ux": vx, "uz": vz, "nx": ux * su, "nz": uz * su, "L": 2.0 * half_w}
        if sign_mat:
            _emit_sign_quad(sc, fr_g, half_w - 3.6, half_w + 3.6, ridge_y - 1.15, ridge_y + 0.45, 0.12, sign_mat)

    # Portal (on requested face, centered)
    if portal_face and n == 4:
        if portal_face in ("south", "north"):
            best_d2 = 1e18
            for sv in (1.0, -1.0):
                mx_t, mz_t = cx + vx * sv * (half_w + 1.0), cz + vz * sv * (half_w + 1.0)
                d_st = min(((mx_t - qx) ** 2 + (mz_t - qz) ** 2) for cl_ in _STREET_PTS for qx, qz in cl_)
                if d_st < best_d2:
                    best_d2, sv_sel = d_st, sv
            sv = sv_sel
            fr_p = {"p0": (cx - ux * half_l + vx * sv * half_w, cz - uz * half_l + vz * sv * half_w),
                    "ux": ux, "uz": uz, "nx": vx * sv, "nz": vz * sv, "L": L}
        else:
            best_d2 = 1e18
            for su in (1.0, -1.0):
                mx_t, mz_t = cx + ux * su * (half_l + 1.0), cz + uz * su * (half_l + 1.0)
                d_st = min(((mx_t - qx) ** 2 + (mz_t - qz) ** 2) for cl_ in _STREET_PTS for qx, qz in cl_)
                if d_st < best_d2:
                    best_d2, su_sel = d_st, su
            su = su_sel
            fr_p = {"p0": (cx + ux * su * half_l - vx * half_w, cz + uz * su * half_l - vz * half_w),
                    "ux": vx, "uz": vz, "nx": ux * su, "nz": uz * su, "L": W}
        LP = fr_p["L"]
        uc_p = LP * 0.5
        # stepped brick portal surround + gabled hood
        quad_face(sc, fr_p, uc_p - 2.45, uc_p + 2.45, gmean - 0.15, gmean + 4.45, 0.20, "KS056BrickTrimDE")
        quad_face(sc, fr_p, uc_p - 2.12, uc_p + 2.12, gmean - 0.15, gmean + 4.16, 0.24, "KS056BrickDarkDE")
        quad_face(sc, fr_p, uc_p - 1.70, uc_p - 0.06, gmean + 0.05, gmean + 3.30, 0.28, "THA7WindowAtlasDE",
                  uv=(0.05, 0.05, 0.45, 0.95))
        quad_face(sc, fr_p, uc_p + 0.06, uc_p + 1.70, gmean + 0.05, gmean + 3.30, 0.28, "THA7WindowAtlasDE",
                  uv=(0.05, 0.05, 0.45, 0.95))
        quad_face(sc, fr_p, uc_p - 0.06, uc_p + 0.06, gmean + 0.05, gmean + 3.30, 0.30, "DarkMetalFrameDE")
        quad_face(sc, fr_p, uc_p - 1.78, uc_p + 1.78, gmean + 3.30, gmean + 3.54, 0.30, "DarkMetalFrameDE")
        quad_face(sc, fr_p, uc_p - 1.70, uc_p + 1.70, gmean + 3.60, gmean + 4.08, 0.26, "THA7WindowAtlasDE",
                  uv=(0.05, 0.05, 0.45, 0.95))
        # stone arch / keystone + entrance step + canopy
        quad_face(sc, fr_p, uc_p - 2.15, uc_p + 2.15, gmean + 4.22, gmean + 4.58, 0.28, "KS056BrickTrimDE")
        quad_face(sc, fr_p, uc_p - 0.36, uc_p + 0.36, gmean + 4.30, gmean + 4.95, 0.32, "KS056BrickTrimDE")
        quad_face(sc, fr_p, uc_p - 2.0, uc_p + 2.0, gmean - 0.25, gmean - 0.04, 1.0, "stone_wall_de")
        quad_face(sc, fr_p, uc_p - 2.85, uc_p + 2.85, gmean + 4.95, gmean + 5.10, 1.45, "DarkMetalFrameDE")
        if sign_mat:
            quad_face(sc, fr_p, uc_p - 2.55, uc_p + 2.55, gmean + 5.18, gmean + 6.20, 0.34, "DarkMetalFrameDE")
            _emit_sign_quad(sc, fr_p, uc_p - 2.45, uc_p + 2.45, gmean + 5.26, gmean + 6.12, 0.37, sign_mat)
            # wall-mounted flank signs
            _emit_sign_quad(sc, fr_p, uc_p - 6.6, uc_p - 3.5, gmean + 2.2, gmean + 3.35, 0.20, sign_mat)
            _emit_sign_quad(sc, fr_p, uc_p + 3.5, uc_p + 6.6, gmean + 2.2, gmean + 3.35, 0.20, sign_mat)

    # ---- Roof ----
    ov = 0.40
    north_mat = "KS056NorthlightGlassDE"
    if sawtooth:
        n_teeth = max(2, min(5, int(round((W + ov * 2) / 6.4))))
        tw = (W + ov * 2) / n_teeth
        hl_o, hw_o = half_l + ov, half_w + ov
        for k in range(n_teeth):
            v0 = -hw_o + k * tw
            v1 = v0 + tw
            p_a = wp(-hl_o, v0, ridge_y)
            p_b = wp(hl_o, v0, ridge_y)
            p_c = wp(hl_o, v1, eave_y)
            p_d = wp(-hl_o, v1, eave_y)
            add_wquad(sc, [p_a, p_b, p_c, p_d], roof_mat, uv_scale=0.55)
            add_wquad(sc, [p_d, p_c, p_b, p_a], roof_mat, uv_scale=0.55)
            # bright glazed vertical north-light riser (2 panes + frame bars)
            for seg in range(2):
                ua = -hl_o + 0.30 + (2 * hl_o - 0.60) * seg / 2.0 + 0.08
                ub = -hl_o + 0.30 + (2 * hl_o - 0.60) * (seg + 1) / 2.0 - 0.08
                pa = wp(ua, v0 + 0.04, eave_y + 0.10)
                pb = wp(ub, v0 + 0.04, eave_y + 0.10)
                pc = wp(ub, v0 + 0.04, ridge_y - 0.12)
                pd = wp(ua, v0 + 0.04, ridge_y - 0.12)
                add_wquad(sc, [pa, pb, pc, pd], north_mat, uv_scale=0.5)
                add_wquad(sc, [pd, pc, pb, pa], north_mat, uv_scale=0.5)
            add_wquad(sc, [wp(-hl_o, v0 + 0.06, eave_y), wp(hl_o, v0 + 0.06, eave_y),
                           wp(hl_o, v0 + 0.06, eave_y + 0.14), wp(-hl_o, v0 + 0.06, eave_y + 0.14)], "DarkMetalFrameDE")
            add_wquad(sc, [wp(-hl_o, v0 + 0.06, ridge_y - 0.14), wp(hl_o, v0 + 0.06, ridge_y - 0.14),
                           wp(hl_o, v0 + 0.06, ridge_y), wp(-hl_o, v0 + 0.06, ridge_y)], "DarkMetalFrameDE")
            um = 0.0
            add_wquad(sc, [wp(um - 0.07, v0 + 0.06, eave_y), wp(um + 0.07, v0 + 0.06, eave_y),
                           wp(um + 0.07, v0 + 0.06, ridge_y), wp(um - 0.07, v0 + 0.06, ridge_y)], "DarkMetalFrameDE")
        # glazed sawtooth ends (triangles) brick wall fill matching stepped profile
        for su in (1.0, -1.0):
            uu = su * (half_l + ov)
            for k in range(n_teeth):
                v0 = -hw_o + k * tw
                v1 = v0 + tw
                pa = wp(uu, v0, eave_y)
                pb = wp(uu, v1, eave_y)
                pc = wp(uu, v0, ridge_y)
                if su > 0:
                    add_wpoly(sc, [pa, pb, pc], "brick_red_de")
                else:
                    add_wpoly(sc, [pb, pa, pc], "brick_red_de")
        # gutters along u-ends
        for su in (1.0, -1.0):
            uu = su * (half_l + ov + 0.08)
            add_wquad(sc, [wp(uu, -hw_o, eave_y - 0.08), wp(uu, hw_o, eave_y - 0.08),
                           wp(uu, hw_o, eave_y + 0.02), wp(uu, -hw_o, eave_y + 0.02)], "GalvSteelDE")
        # roof cowl ventilators along the teeth (sparse: 2 per hall)
        if lite:
            vent_specs = []
        else:
            vt0 = -hw_o + tw * (n_teeth * 0.5)
            vent_specs = [(-hl_o * 0.34, vt0 + 0.35 * tw), (hl_o * 0.34, -hw_o + tw * max(0.5, n_teeth * 0.5 - 0.9) + 0.35 * tw)]
        for (u_m, vc) in vent_specs:
            vy0 = eave_y + tooth_rise * 0.42
            pv0 = wp(u_m, vc, vy0)
            add_wbox(sc, pv0[0] - 0.30, pv0[0] + 0.30, pv0[2] - 0.30, pv0[2] + 0.30,
                     vy0, vy0 + 0.88, "GalvSteelDE", uv_scale=1.5)
            add_wbox(sc, pv0[0] - 0.42, pv0[0] + 0.42, pv0[2] - 0.42, pv0[2] + 0.42,
                     vy0 + 0.88, vy0 + 1.06, "DarkMetalFrameDE", uv_scale=1.5)
    else:
        hl_o, hw_o = half_l + ov, half_w + ov
        e0 = wp(-hl_o, -hw_o, eave_y)
        e1 = wp(hl_o, -hw_o, eave_y)
        e2 = wp(hl_o, hw_o, eave_y)
        e3 = wp(-hl_o, hw_o, eave_y)
        r0 = wp(-hl_o, 0.0, ridge_y)
        r1 = wp(hl_o, 0.0, ridge_y)
        add_wquad(sc, [e0, e1, r1, r0], roof_mat, uv_scale=0.55)
        add_wquad(sc, [e2, e3, r0, r1], roof_mat, uv_scale=0.55)
        add_wpoly(sc, [wp(half_l, -half_w, eave_y), wp(half_l, half_w, eave_y), wp(half_l, 0.0, ridge_y)], "brick_red_de")
        add_wpoly(sc, [wp(-half_l, half_w, eave_y), wp(-half_l, -half_w, eave_y), wp(-half_l, 0.0, ridge_y)], "brick_red_de")
        add_wbox(sc, min(r0[0], r1[0]) - 0.12, max(r0[0], r1[0]) + 0.12, min(r0[2], r1[2]) - 0.12, max(r0[2], r1[2]) + 0.12,
                 ridge_y - 0.08, ridge_y + 0.14, roof_mat, uv_scale=0.6)
        # ridge north-light glazing strip + vents
        if not lite:
            n_seg = max(2, min(6, int(round(L / 16.0))))
            for si in range(n_seg):
                ua = -half_l + L * si / n_seg + 0.8
                ub = -half_l + L * (si + 1) / n_seg - 0.8
                add_wquad(sc, [wp(ua, -hw_o + 1.8, ridge_y - 0.45), wp(ub, -hw_o + 1.8, ridge_y - 0.45),
                               wp(ub, -hw_o + 1.8, ridge_y + 0.02), wp(ua, -hw_o + 1.8, ridge_y + 0.02)], north_mat, uv_scale=0.5, force_up=True)
        for u_m in (-half_l * 0.52, -half_l * 0.18, half_l * 0.18, half_l * 0.52):
            pv = wp(u_m, 0.0, ridge_y)
            add_wbox(sc, pv[0] - 0.30, pv[0] + 0.30, pv[2] - 0.30, pv[2] + 0.30,
                     ridge_y + 0.05, ridge_y + 0.85, "GalvSteelDE", uv_scale=1.5)

    if chimney:
        cu = -half_l * 0.30
        cv = -half_w * 0.26
        cwx, cwz = cx + ux * cu + vx * cv, cz + uz * cu + vz * cv
        ch_top = max(ridge_y, eave_y + tooth_rise) + 6.2
        add_wbox(sc, cwx - 1.05, cwx + 1.05, cwz - 1.05, cwz + 1.05, gmean - 0.5, ch_top, "KS056BrickDarkDE", uv_scale=3.0)
        add_wbox(sc, cwx - 1.28, cwx + 1.28, cwz - 1.28, cwz + 1.28, ch_top - 0.55, ch_top + 0.35, "KS056BrickTrimDE", uv_scale=2.0)
        add_wbox(sc, cwx - 0.98, cwx + 0.98, cwz - 0.98, cwz + 0.98, ch_top + 0.35, ch_top + 1.1, "KS056BrickTrimDE", uv_scale=2.0)
        top_y = ch_top + 1.1

    sc.register_collision_box(
        f"hs_{idx:02d}_{name[:16]}", "building", cx, cz, max(2.0, L), max(2.0, W), yaw_deg,
        base, top_y - base, footprint_xz=poly,
    )
    return {"cx": cx, "cz": cz, "L": L, "W": W, "yaw_deg": yaw_deg, "top_y": top_y, "base": base}


# ---------------------------------------------------------------------------
# Explicit-rectangle complex blocks (hospital wings + links, bunker, civic,
# school, apartments) -- Cycle 3: guaranteed >0 cells, cohesive campus links
# ---------------------------------------------------------------------------
def _emit_flat_block(sc, x0, x1, z0, z1, base, gmean, top_y, wall, roof_mat, plinth_mat,
                     soffit_mat=None, parapet=True, roof_deck=True):
    cw = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    ccx, ccz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    for i in range(4):
        a, b = cw[i], cw[(i + 1) % 4]
        add_wquad(sc, [(a[0], base, a[1]), (b[0], base, b[1]), (b[0], top_y, b[1]), (a[0], top_y, a[1])],
                  wall, uv_scale=3.4)
    for i in range(4):
        a, b = cw[i], cw[(i + 1) % 4]
        ox, oz = ccx - 0.5 * (a[0] + b[0]), ccz - 0.5 * (a[1] + b[1])
        ol = math.hypot(ox, oz) or 1.0
        dx_, dz_ = ox / ol * 0.07, oz / ol * 0.07
        add_wquad(sc, [(a[0] + dx_, base, a[1] + dz_), (b[0] + dx_, base, b[1] + dz_),
                       (b[0] + dx_, gmean + 1.05, b[1] + dz_), (a[0] + dx_, gmean + 1.05, a[1] + dz_)],
                  plinth_mat, uv_scale=2.2)
        if parapet:
            add_wquad(sc, [(a[0] + dx_, top_y - 0.38, a[1] + dz_), (b[0] + dx_, top_y - 0.38, b[1] + dz_),
                           (b[0] + dx_, top_y + 0.02, b[1] + dz_), (a[0] + dx_, top_y + 0.02, a[1] + dz_)],
                      roof_mat, uv_scale=2.2)
    if roof_deck:
        add_wquad(sc, [(x0, top_y, z0), (x1, top_y, z0), (x1, top_y, z1), (x0, top_y, z1)], roof_mat, uv_scale=3.2, force_up=True)
    if soffit_mat:
        add_wquad(sc, [(x0, top_y - 0.32, z0), (x1, top_y - 0.32, z0), (x1, top_y - 0.32, z1), (x0, top_y - 0.32, z1)],
                  soffit_mat, uv_scale=3.0)
        for i in range(4):
            a, b = cw[i], cw[(i + 1) % 4]
            add_wquad(sc, [(a[0], top_y - 0.34, a[1]), (b[0], top_y - 0.34, b[1]),
                           (b[0], top_y, b[1]), (a[0], top_y, a[1])], soffit_mat, uv_scale=2.4)


def _block_sides(x0, x1, z0, z1, out_off=0.0):
    return [
        {"p0": (x0, z0 - out_off), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": -1.0, "L": x1 - x0},   # z0 face (-z)
        {"p0": (x1 + out_off, z0), "ux": 0.0, "uz": 1.0, "nx": 1.0, "nz": 0.0, "L": z1 - z0},    # x1 face (+x)
        {"p0": (x1, z1 + out_off), "ux": -1.0, "uz": 0.0, "nx": 0.0, "nz": 1.0, "L": x1 - x0},   # z1 face (+z)
        {"p0": (x0 - out_off, z1), "ux": 0.0, "uz": -1.0, "nx": -1.0, "nz": 0.0, "L": z1 - z0},  # x0 face (-x)
    ]


def build_complex_blocks(sc, spec, block_rect, footprints):
    """Emit detailed flat-roofed complex wings from explicit verified-clear rects.
    Supports kinds: 'ribbon' (hospital / civic / school), 'bunker', 'resi'."""
    rects = spec.get("rects") or []
    floors = spec.get("floors", 3)
    fh = spec.get("floor_h", 3.1)
    wall = spec.get("wall", "plaster_cream_de")
    roof_mat = spec.get("roof_mat", "plaster_grey_de")
    kind = spec.get("kind", "ribbon")
    plinth_mat = spec.get("plinth_mat", "plinth_dark_de" if wall.startswith("plaster") else "concrete_conc")
    n_ok = 0
    for ci, (x0, x1, z0, z1) in enumerate(rects):
        c4 = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        if abs(poly_area(c4)) < 8.0:
            continue
        if _dense_hits_asphalt(sc, c4, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, c4):
            cs = _shrink_clear(sc, c4, pad=0.05, min_area=8.0)
            if cs is None or len(cs) != 4:
                print(f"[KS-056] {spec.get('name')} cell {ci} rejected (asphalt)")
                continue
            x0, x1 = min(p[0] for p in cs), max(p[0] for p in cs)
            z0, z1 = min(p[1] for p in cs), max(p[1] for p in cs)
            c4 = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        if min(x1 - x0, z1 - z0) < 2.4:
            continue
        ccx, ccz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        gmin, gmean, gmax = ground_bounds(sc, x0, x1, z0, z1)
        base = gmin - 1.7
        is_hosp_w = spec.get("name", "").startswith("hosp") and kind == "ribbon"
        if kind == "bunker":
            h_body = floors * fh + 0.45
        elif kind == "link":
            h_body = floors * fh + 0.55
        else:
            h_body = floors * fh + 0.65
        # Subtle per-cell roofline variation for the hospital campus (4-step rhythm)
        if is_hosp_w:
            h_body += (0.0, 0.55, -0.35, 0.95, -0.20, 0.45, 0.20, -0.45, 0.70, 0.10, 0.40, -0.30)[ci % 12]
        top_y = gmean + h_body
        _emit_flat_block(sc, x0, x1, z0, z1, base, gmean, top_y, wall, roof_mat, plinth_mat,
                         soffit_mat="FacadeRevealDarkDE" if kind in ("link", "link_sky") else None)
        sides = _block_sides(x0, x1, z0, z1)
        if is_hosp_w:
            # light stone cornice band + dark shadow reveal line under roof edge on all 4 sides
            for fr in sides:
                L = fr["L"]
                quad_face(sc, fr, -0.04, L + 0.04, top_y - 0.42, top_y - 0.14, 0.075, "KS056HospParapetDE")
                quad_face(sc, fr, -0.02, L + 0.02, top_y - 0.50, top_y - 0.42, 0.045, "FacadeRevealDarkDE")
        if kind in ("ribbon", "link"):
            # Horizontal clinic window bands with white mullions + spandrel reveals
            is_hosp = spec.get("name", "").startswith("hosp")
            for si_fr, fr in enumerate(sides):
                L = fr["L"]
                if L < 2.6:
                    continue
                for fl in range(floors):
                    yb0 = gmean + 0.98 + fl * fh + 0.56
                    yb1 = min(top_y - 0.52, yb0 + 1.40)
                    if yb1 - yb0 < 0.65:
                        continue
                    u_m = 0.28 if L >= 4.0 else 0.14
                    quad_face(sc, fr, u_m, L - u_m, yb0, yb1, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                    # white window head/sill band (single strip instead of separate trim backing)
                    quad_face(sc, fr, u_m - 0.04, L - u_m + 0.04, yb1 + 0.02, yb1 + 0.16, 0.075, "FacadeTrimLightDE")
                    g_len = L - 2.0 * u_m
                    # Cycle 5: vary mullion rhythm per wing / facade / floor (hospital campus)
                    if is_hosp:
                        span_m = 3.55 + 0.50 * ((ci + si_fr + fl) % 3)
                        n_m = max(1, int(round(g_len / span_m)))
                    else:
                        n_m = max(1, int(g_len / 4.6))
                    if g_len >= 3.6:
                        for k in range(1, n_m):
                            um = u_m + g_len * k / n_m
                            quad_face(sc, fr, um - 0.075, um + 0.075, yb0, yb1, 0.115, "WhiteFrameDE", uv=(0, 0, 1, 1))
                # Cycle 5: vertical glazed stair stripe at alternating wing ends (hosp campus)
                if is_hosp_w and L >= 6.0:
                    u_s = L * (0.15 if ((ci + si_fr) % 2 == 0) else 0.85)
                    ys0 = gmean + 0.28
                    ys1 = top_y - 0.54
                    quad_face(sc, fr, u_s - 0.64, u_s + 0.64, ys0, ys1, 0.095, "FacadeRevealDarkDE")
                    quad_face(sc, fr, u_s - 0.52, u_s + 0.52, ys0, ys1, 0.115, "KS056HospitalCoreDE")
                    for uk in (u_s - 0.57, u_s + 0.57):
                        quad_face(sc, fr, uk - 0.055, uk + 0.055, ys0, ys1, 0.135, "WhiteFrameDE", uv=(0, 0, 1, 1))
                    quad_face(sc, fr, u_s - 0.64, u_s + 0.64, ys0 - 0.10, ys0 + 0.05, 0.135, "WhiteFrameDE", uv=(0, 0, 1, 1))
                    quad_face(sc, fr, u_s - 0.64, u_s + 0.64, ys1 - 0.05, ys1 + 0.10, 0.135, "WhiteFrameDE", uv=(0, 0, 1, 1))
                    n_tr = max(2, int(round((ys1 - ys0) / fh)))
                    for kt in range(1, n_tr):
                        yt_ = ys0 + (ys1 - ys0) * kt / n_tr
                        quad_face(sc, fr, u_s - 0.52, u_s + 0.52, yt_ - 0.045, yt_ + 0.045, 0.128, "WhiteFrameDE", uv=(0, 0, 1, 1))
            # ground-floor entrance glazing portals on longer faces
            if kind == "ribbon":
                for fr in sides:
                    L = fr["L"]
                    if L >= 6.0:
                        uc_e = L * 0.5
                        quad_face(sc, fr, uc_e - 1.55, uc_e + 1.55, gmean + 0.10, gmean + 2.72, 0.095, "THA7WindowAtlasDE",
                                  uv=(0.05, 0.05, 0.45, 0.95))
                        quad_face(sc, fr, uc_e - 1.70, uc_e + 1.70, gmean + 2.72, gmean + 2.94, 0.13, "DarkMetalFrameDE")
                        quad_face(sc, fr, uc_e - 0.05, uc_e + 0.05, gmean + 0.10, gmean + 2.72, 0.12, "WhiteFrameDE", uv=(0, 0, 1, 1))
        elif kind == "bunker":
            for fr in sides:
                L = fr["L"]
                if L < 3.2:
                    continue
                yb0 = top_y - 2.0
                quad_face(sc, fr, 0.45, L - 0.45, yb0, yb0 + 0.46, 0.06, "FacadeRevealDarkDE")
                quad_face(sc, fr, 0.68, L - 0.68, yb0 + 0.06, yb0 + 0.40, 0.085, "THA7WindowAtlasDE",
                          uv=(0.05, 0.05, 0.45, 0.95))
                n_sl = max(2, int(L / 2.6))
                for k in range(1, n_sl):
                    um = L * k / n_sl
                    quad_face(sc, fr, um - 0.18, um + 0.18, yb0, yb0 + 0.46, 0.125, "concrete_conc")
                if L >= 4.2:
                    quad_face(sc, fr, L * 0.5 - 0.72, L * 0.5 + 0.72, gmean + 0.02, gmean + 2.05, 0.08, "GarageDoorSteelDE")
                    quad_face(sc, fr, L * 0.5 - 0.88, L * 0.5 + 0.88, gmean + 2.05, gmean + 2.30, 0.12, "concrete_conc")
            # ventilation stacks on roof
            if (x1 - x0) >= 5.5 and (z1 - z0) >= 5.5:
                add_wcyl(sc, ccx - 0.9, ccz, top_y - 0.1, top_y + 1.25, 0.34, "concrete_conc", segs=6, cap_top=True)
                add_wcyl(sc, ccx + 0.9, ccz, top_y - 0.1, top_y + 0.95, 0.30, "GalvSteelDE", segs=6, cap_top=True)
        elif kind == "resi":
            fm = FRAME_MATS[(ci + n_ok) % len(FRAME_MATS)]
            for fr in sides:
                L = fr["L"]
                if L < 3.4:
                    continue
                bays = max(1, min(3, int(round(L / 4.0))))
                bw = (L - 0.9) / bays
                for fl in range(floors):
                    wy = gmean + 0.65 + fl * fh + 0.85
                    wh = min(1.42, fh - 1.10)
                    if wy + wh > top_y - 0.38:
                        continue
                    for bi in range(bays):
                        uc = 0.45 + bw * (bi + 0.5)
                        st_ = "frame" if (bi == 0 and fl == 1) else "casement"
                        emit_window(sc, fr, uc, wy, min(1.24, bw * 0.44), wh, fm, style=st_)
                # balconies on south/east faces if clear
                best_d = 1e9
                for sh_off in (1.0,):
                    for cl_ in _STREET_PTS:
                        for qx, qz in cl_:
                            d2 = (fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 2.0 - qx) ** 2 + \
                                 (fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 2.0 - qz) ** 2
                            if d2 < best_d:
                                best_d = d2
                if best_d < 32.0 * 32.0 and floors >= 2:
                    uc_b = 0.45 + (L - 0.9) * 0.5
                    mx_b = fr["p0"][0] + fr["ux"] * uc_b + fr["nx"] * 1.45
                    mz_b = fr["p0"][1] + fr["uz"] * uc_b + fr["nz"] * 1.45
                    if _is_clear(sc, mx_b, mz_b, pad=0.25):
                        for fl in range(1, min(floors, 4)):
                            yf = gmean + 0.65 + fl * fh
                            emit_balcony(sc, fr, uc_b, yf - 0.25, width=min(2.3, L * 0.24), depth=1.02)
        # Cycle 12: roof vents / skylights on narrow hospital wings (no penthouse there)
        if is_hosp_w and ((x1 - x0) < 6.0 or (z1 - z0) < 6.0):
            long_z = (z1 - z0) >= (x1 - x0)
            span_ = (z1 - z0) if long_z else (x1 - x0)
            n_rv = max(2, min(6, int(span_ / 9.0)))
            for k_rv in range(n_rv):
                t_rv = (k_rv + 0.5) / n_rv
                if long_z:
                    vx_ = ccx + (0.55 if k_rv % 2 else -0.55) * max(0.0, ((x1 - x0) * 0.5 - 0.9))
                    vz_ = z0 + (z1 - z0) * t_rv
                else:
                    vx_ = x0 + (x1 - x0) * t_rv
                    vz_ = ccz + (0.55 if k_rv % 2 else -0.55) * max(0.0, ((z1 - z0) * 0.5 - 0.9))
                if k_rv % 2 == 0:
                    add_wcyl(sc, vx_, vz_, top_y - 0.05, top_y + 0.78, 0.22, "GalvSteelDE", segs=6, cap_top=True)
                    add_wcyl(sc, vx_, vz_, top_y + 0.78, top_y + 0.92, 0.29, "DarkMetalFrameDE", segs=6, cap_top=True)
                else:
                    add_wbox(sc, vx_ - 0.55, vx_ + 0.55, vz_ - 0.42, vz_ + 0.42, top_y, top_y + 0.26,
                             "KS056HospitalCoreDE", uv_scale=1.4)
                    add_wbox(sc, vx_ - 0.60, vx_ + 0.60, vz_ - 0.47, vz_ + 0.47, top_y + 0.24, top_y + 0.30,
                             "WhiteFrameDE", uv_scale=1.2)
        # rooftop stair penthouse / HVAC (larger wings only)
        if kind not in ("bunker", "link") and (x1 - x0) >= 6.0 and (z1 - z0) >= 6.0:
            px0, px1 = ccx - 1.05, ccx + 1.05
            pz0, pz1 = ccz - 0.85, ccz + 0.85
            add_wbox(sc, px0, px1, pz0, pz1, top_y, top_y + 1.05, "plaster_grey_de", uv_scale=2.0)
            if is_hosp_w:
                # extra roof plant: HVAC chiller bank + vent stacks on alternate cells
                if ci % 2 == 0:
                    add_wbox(sc, ccx + 1.35, ccx + 2.85, ccz - 0.70, ccz + 0.70, top_y, top_y + 0.72, "GalvSteelDE", uv_scale=1.6)
                    add_wcyl(sc, ccx - 2.1, ccz + 0.6, top_y, top_y + 1.15, 0.28, "GalvSteelDE", segs=6, cap_top=True)
                else:
                    add_wbox(sc, ccx - 2.9, ccx - 1.45, ccz - 0.6, ccz + 0.6, top_y, top_y + 0.65, "plaster_grey_de", uv_scale=1.8)
                # glazed stair core tower rising above roof (with white frame and roof cap)
                sx0, sx1 = x0 + (x1 - x0) * 0.24 - 0.95, x0 + (x1 - x0) * 0.24 + 0.95
                sz0, sz1 = z0 + (z1 - z0) * 0.30 - 0.85, z0 + (z1 - z0) * 0.30 + 0.85
                if (x1 - x0) >= 8.0 and (z1 - z0) >= 8.0:
                    cy_top = top_y + 2.15
                    add_wbox(sc, sx0, sx1, sz0, sz1, top_y - 0.1, cy_top, "KS056HospitalCoreDE", uv_scale=1.6)
                    add_wbox(sc, sx0 - 0.08, sx1 + 0.08, sz0 - 0.08, sz1 + 0.08, cy_top, cy_top + 0.14, "plaster_grey_de", uv_scale=1.5)
                    for fr_c in _block_sides(sx0, sx1, sz0, sz1, out_off=0.03):
                        quad_face(sc, fr_c, 0.18, fr_c["L"] - 0.18, top_y + 0.50, cy_top - 0.30, 0.05, "THA7WindowAtlasDE",
                                  uv=(0.05, 0.05, 0.45, 0.95))
                        quad_face(sc, fr_c, 0.10, fr_c["L"] - 0.10, cy_top - 0.30, cy_top - 0.16, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
                        um_c = fr_c["L"] * 0.5
                        quad_face(sc, fr_c, um_c - 0.05, um_c + 0.05, top_y + 0.50, cy_top - 0.30, 0.09, "WhiteFrameDE", uv=(0, 0, 1, 1))
        # Rich entrance canopy on the wider w_mid hospital wings facing courtyard/street
        if is_hosp_w and (x1 - x0) >= 9.0 and (ci % 3 == 0):
            # pick a clear outward face and emit a slim canopy + sign strip
            for fr_e in _block_sides(x0, x1, z0, z1):
                L_e = fr_e["L"]
                if L_e < 8.0:
                    continue
                mx_e = fr_e["p0"][0] + fr_e["ux"] * L_e * 0.5 + fr_e["nx"] * 1.6
                mz_e = fr_e["p0"][1] + fr_e["uz"] * L_e * 0.5 + fr_e["nz"] * 1.6
                if not _is_clear(sc, mx_e, mz_e, pad=1.80):
                    continue
                gy_e = float(sc.ground_y(mx_e, mz_e))
                uc_e = L_e * 0.5
                quad_face(sc, fr_e, uc_e - 2.4, uc_e + 2.4, gy_e + 0.08, gy_e + 2.62, 0.085, "THA7WindowAtlasDE",
                          uv=(0.05, 0.05, 0.45, 0.95))
                quad_face(sc, fr_e, uc_e - 2.52, uc_e + 2.52, gy_e + 2.62, gy_e + 2.84, 0.13, "DarkMetalFrameDE")
                quad_face(sc, fr_e, uc_e - 0.05, uc_e + 0.05, gy_e + 0.08, gy_e + 2.62, 0.12, "WhiteFrameDE", uv=(0, 0, 1, 1))
                quad_face(sc, fr_e, uc_e - 3.2, uc_e + 3.2, gy_e + 2.98, gy_e + 3.14, 1.65, "DarkMetalFrameDE")
                quad_face(sc, fr_e, uc_e - 3.2, uc_e + 3.2, gy_e + 2.90, gy_e + 2.99, 1.65, "GalvSteelDE")
                # 2 slim steel posts under canopy outer edge
                for up_ in (uc_e - 2.7, uc_e + 2.7):
                    pxp_ = fr_e["p0"][0] + fr_e["ux"] * up_ + fr_e["nx"] * 1.55
                    pzp_ = fr_e["p0"][1] + fr_e["uz"] * up_ + fr_e["nz"] * 1.55
                    add_wcyl(sc, pxp_, pzp_, gy_e - 0.15, gy_e + 2.93, 0.08, "GalvSteelDE", segs=6, cap_top=True)
                break
        sc.register_collision_box(
            f"gb_{spec.get('name', 'cell')[:12]}_{ci:02d}", "building", ccx, ccz,
            x1 - x0, z1 - z0, 0.0, base, top_y + 1.15 - base, footprint_xz=c4,
        )
        footprints.append((ccx, ccz, math.sqrt((x1 - x0) * (z1 - z0)) * 0.62))
        n_ok += 1
    return n_ok


def build_hosp_links(sc, links, footprints, name="hosp"):
    """Emit enclosed corridor wings / skybridges linking hospital blocks (verified clear rects)."""
    n_ok = 0
    for li, (x0, x1, z0, z1, floors, kind) in enumerate(links):
        c4 = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        if _dense_hits_asphalt(sc, c4, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, c4):
            continue
        gmin, gmean, gmax = ground_bounds(sc, x0, x1, z0, z1)
        ccx, ccz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        fh = 3.0
        if kind == "skybridge":
            # elevated glazed bridge at ~ +6.4m (clear of any ground obstacles)
            y_bot = gmean + 6.2
            top_y = y_bot + 2.9
            _emit_flat_block(sc, x0, x1, z0, z1, y_bot - 0.45, y_bot - 0.5, top_y, "plaster_cream_de",
                             "plaster_grey_de", "plinth_dark_de", soffit_mat="FacadeRevealDarkDE")
            # support piers at ends
            for (px_, pz_) in ((ccx - 0.1, z0 + 0.6), (ccx - 0.1, z1 - 0.6)) if (x1 - x0) < (z1 - z0) else ((x0 + 0.6, ccz), (x1 - 0.6, ccz)):
                add_wbox(sc, px_ - 0.35, px_ + 0.35, pz_ - 0.35, pz_ + 0.35, gmin - 1.2, y_bot - 0.4, "plaster_grey_de", uv_scale=2.0)
            for fr in _block_sides(x0, x1, z0, z1):
                L = fr["L"]
                if L < 2.2:
                    continue
                quad_face(sc, fr, 0.20, L - 0.20, y_bot + 0.62, y_bot + 1.96, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                quad_face(sc, fr, 0.14, L - 0.14, y_bot + 1.98, y_bot + 2.12, 0.075, "FacadeTrimLightDE")
                nm = max(1, int(L / 3.4))
                for k in range(1, nm):
                    um = 0.20 + (L - 0.40) * k / nm
                    quad_face(sc, fr, um - 0.065, um + 0.065, y_bot + 0.62, y_bot + 1.96, 0.115, "WhiteFrameDE", uv=(0, 0, 1, 1))
            sc.register_collision_box(f"gb_{name}_sky_{li:02d}", "building", ccx, ccz, x1 - x0, z1 - z0, 0.0, gmin, top_y - gmin)
        else:
            base = gmin - 1.5
            top_y = gmean + floors * fh + 0.55
            _emit_flat_block(sc, x0, x1, z0, z1, base, gmean, top_y, "plaster_cream_de", "plaster_grey_de", "plinth_dark_de",
                             soffit_mat="FacadeRevealDarkDE")
            for fr in _block_sides(x0, x1, z0, z1):
                L = fr["L"]
                if L < 2.2:
                    continue
                for fl in range(floors):
                    yb0 = gmean + 0.98 + fl * fh + 0.56
                    yb1 = min(top_y - 0.48, yb0 + 1.34)
                    if yb1 - yb0 < 0.6:
                        continue
                    u_m = 0.22 if L >= 3.2 else 0.10
                    quad_face(sc, fr, u_m, L - u_m, yb0, yb1, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                    quad_face(sc, fr, u_m - 0.04, L - u_m + 0.04, yb1 + 0.02, yb1 + 0.15, 0.075, "FacadeTrimLightDE")
                    g_len = L - 2.0 * u_m
                    if g_len >= 4.2:
                        n_m = max(1, int(g_len / 4.2))
                        for k in range(1, n_m):
                            um = u_m + g_len * k / n_m
                            quad_face(sc, fr, um - 0.070, um + 0.070, yb0, yb1, 0.115, "WhiteFrameDE", uv=(0, 0, 1, 1))
            sc.register_collision_box(f"gb_{name}_lnk_{li:02d}", "building", ccx, ccz, x1 - x0, z1 - z0, 0.0, base, top_y - base)
        footprints.append((ccx, ccz, max(2.0, 0.45 * math.hypot(x1 - x0, z1 - z0))))
        n_ok += 1
    return n_ok


def emit_hospital_entrance(sc, wing_rect, side, sign_mat="KS056Sign_KLINIKUM_Fascia", double=True, u_frac=0.5):
    """Entrance canopy, glazed sliding doors, red-cross emblem & KLINIKUM fascia on a hospital facade."""
    x0, x1, z0, z1 = wing_rect
    sides = _block_sides(x0, x1, z0, z1)
    side_map = {"z0": sides[0], "x1": sides[1], "z1": sides[2], "x0": sides[3]}
    fr = side_map[side]
    L = fr["L"]
    if L < 5.5:
        return 0
    uc = L * u_frac
    # guard: skip entrance if canopy slab / posts / step slab would hit GM_ASPHALT
    for du_ in (-4.2, -2.1, 0.0, 2.1, 4.2):
        for dn_ in (0.25, 1.2, 2.3):
            qx_ = fr["p0"][0] + fr["ux"] * (uc + du_) + fr["nx"] * dn_
            qz_ = fr["p0"][1] + fr["uz"] * (uc + du_) + fr["nz"] * dn_
            if is_asphalt(sc.fsb, qx_, qz_):
                return 0
    # ground level at facade entry
    mx = fr["p0"][0] + fr["ux"] * uc
    mz = fr["p0"][1] + fr["uz"] * uc
    gy = float(sc.ground_y(mx + fr["nx"] * 0.5, mz + fr["nz"] * 0.5))
    # recessed dark glass entrance frame + sliding doors
    quad_face(sc, fr, uc - 3.3, uc + 3.3, gy + 0.05, gy + 2.78, 0.07, "FacadeRevealDarkDE")
    quad_face(sc, fr, uc - 3.0, uc - 0.08, gy + 0.10, gy + 2.65, 0.10, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    quad_face(sc, fr, uc + 0.08, uc + 3.0, gy + 0.10, gy + 2.65, 0.10, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    quad_face(sc, fr, uc - 0.07, uc + 0.07, gy + 0.10, gy + 2.65, 0.115, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, uc - 3.12, uc + 3.12, gy + 2.65, gy + 2.86, 0.14, "WhiteFrameDE", uv=(0, 0, 1, 1))
    # canopy slab + underside + 2 steel posts
    quad_face(sc, fr, uc - 4.2, uc + 4.2, gy + 3.12, gy + 3.30, 2.35, "DarkMetalFrameDE")
    quad_face(sc, fr, uc - 4.2, uc + 4.2, gy + 3.04, gy + 3.13, 2.35, "plaster_grey_de")
    quad_face(sc, fr, uc - 4.2, uc + 4.2, gy + 3.02, gy + 3.32, 0.10, "GalvSteelDE")
    for up in (uc - 3.6, uc + 3.6):
        px = fr["p0"][0] + fr["ux"] * up + fr["nx"] * 2.15
        pz = fr["p0"][1] + fr["uz"] * up + fr["nz"] * 2.15
        add_wcyl(sc, px, pz, gy - 0.15, gy + 3.06, 0.09, "GalvSteelDE", segs=6, cap_top=True)
    # entrance step slab
    quad_face(sc, fr, uc - 4.0, uc + 4.0, gy - 0.10, gy + 0.05, 2.5, "granite_de")
    # big KLINIKUM fascia sign above canopy + blue cross emblem
    if sign_mat:
        _emit_sign_quad(sc, fr, uc - 4.1, uc + 4.1, gy + 3.55, gy + 4.42, 0.32, sign_mat)
    # red cross emblem on wall right of sign
    cx_s = uc + 5.15
    quad_face(sc, fr, cx_s - 0.42, cx_s + 0.42, gy + 3.28, gy + 4.12, 0.20, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, cx_s - 0.31, cx_s + 0.31, gy + 3.52, gy + 3.88, 0.23, "KS056ClinicRedDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, cx_s - 0.10, cx_s + 0.10, gy + 3.33, gy + 4.07, 0.23, "KS056ClinicRedDE", uv=(0, 0, 1, 1))
    if double:
        # blue directional pylon sign / bollards near canopy
        for up in (uc - 4.6, uc + 4.6):
            px = fr["p0"][0] + fr["ux"] * up + fr["nx"] * 2.6
            pz = fr["p0"][1] + fr["uz"] * up + fr["nz"] * 2.6
            if _is_clear(sc, px, pz, pad=0.3):
                gb_ = prop_base(sc, px, pz, 0.12, 0.12, 0.0, 0.06)
                add_wcyl(sc, px, pz, gb_, gb_ + 1.25, 0.055, "GalvSteelDE", segs=6, cap_top=True)
                add_wbox(sc, px - 0.04, px + 0.04, pz - 0.04, pz + 0.04, gb_ + 1.25, gb_ + 1.95, "SignalBlueDE", uv_scale=1.0)
    return 1


# ---------------------------------------------------------------------------
# Bespoke Neo-Gothic St. Joseph Kirche (SW end of sector)
# ---------------------------------------------------------------------------
def build_st_joseph_church(sc, footprints):
    """St. Joseph Kirche: two-tone sandstone nave with steep slate gable roof, stepped buttresses,
    pointed-arch tracery lancets, sculpted rose windows, tall SW bell tower with clock dials,
    louvered belfry, octagonal slate spire + copper cross, west portal steps, sacristy annex,
    churchyard low wall + wrought-iron fence, benches, cobble apron."""
    mb = sc.mat_bank
    mb.register_solid_mat("KS056ChurchSandstone", (0.34, 0.155, 0.090), roughness=0.86, metallic=0.0, spec=0.20)
    mb.register_solid_mat("KS056ChurchStoneLight", (0.52, 0.35, 0.21), roughness=0.84, metallic=0.0, spec=0.22)
    mb.register_solid_mat("KS056ChurchPlinthLight", (0.58, 0.48, 0.36), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("KS056ChurchSlateRoof", (0.028, 0.032, 0.048), roughness=0.72, metallic=0.0, spec=0.26)
    mb.register_solid_mat("KS056ChurchTraceryDark", (0.014, 0.016, 0.022), roughness=0.60, metallic=0.0, spec=0.30)
    mb.register_solid_mat("KS056SpireCopper", (0.06, 0.15, 0.10), roughness=0.55, metallic=0.0, spec=0.34)
    mb.register_solid_mat("KS056ChurchGold", (0.58, 0.36, 0.04), roughness=0.35, metallic=0.0, spec=0.40)
    mb.register_solid_mat("KS056ChurchTrim", (0.05, 0.034, 0.026), roughness=0.72, metallic=0.0, spec=0.24)
    mb.register_solid_mat("KS056ChurchyardCobble", (0.17, 0.145, 0.115), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("KS056WroughtIronDE", (0.04, 0.042, 0.048), roughness=0.52, metallic=0.55, spec=0.34)

    mesh = sc.mesh
    cx, cz = 5437.1, -8544.5
    yaw = 1.07
    ca, sa = math.cos(yaw), math.sin(yaw)

    def wpt(u, v, wy):
        return sc.to_local(cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    def wptw(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    gy = float(sc.ground_y(cx, cz))
    y_base = gy - 1.8

    def quad(p0, p1, p2, p3, mat, uv_scale=0.45):
        mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale, smooth=False)

    def box_u(u0, u1, v0, v1, ya, yb, mat):
        quad(wpt(u0, v1, ya), wpt(u1, v1, ya), wpt(u1, v1, yb), wpt(u0, v1, yb), mat, 0.5)
        quad(wpt(u1, v0, ya), wpt(u0, v0, ya), wpt(u0, v0, yb), wpt(u1, v0, yb), mat, 0.5)
        quad(wpt(u1, v0, ya), wpt(u1, v1, ya), wpt(u1, v1, yb), wpt(u1, v0, yb), mat, 0.5)
        quad(wpt(u0, v1, ya), wpt(u0, v0, ya), wpt(u0, v0, yb), wpt(u0, v1, yb), mat, 0.5)
        quad(wpt(u0, v0, yb), wpt(u1, v0, yb), wpt(u1, v1, yb), wpt(u0, v1, yb), mat, 0.5)

    # --- Nave (28 m x 17.8 m) ---
    nu0, nu1 = -14.0, 14.0
    nv = 8.9
    eave_h = gy + 15.2
    ridge_h = gy + 24.6
    pl_top = gy + 3.0
    box_u(nu0, nu1, -nv - 0.08, nv + 0.08, y_base, pl_top, "KS056ChurchPlinthLight")
    box_u(nu0, nu1, -nv, nv, pl_top, eave_h, "KS056ChurchSandstone")
    for side in (1, -1):
        vv = side * (nv + 0.10)
        if side > 0:
            quad(wpt(nu0, vv, pl_top - 0.12), wpt(nu1, vv, pl_top - 0.12),
                 wpt(nu1, vv, pl_top + 0.12), wpt(nu0, vv, pl_top + 0.12), "KS056ChurchStoneLight", 0.6)
            quad(wpt(nu0, vv, eave_h - 0.40), wpt(nu1, vv, eave_h - 0.40),
                 wpt(nu1, vv, eave_h + 0.04), wpt(nu0, vv, eave_h + 0.04), "KS056ChurchStoneLight", 0.6)
        else:
            quad(wpt(nu1, vv, pl_top - 0.12), wpt(nu0, vv, pl_top - 0.12),
                 wpt(nu0, vv, pl_top + 0.12), wpt(nu1, vv, pl_top + 0.12), "KS056ChurchStoneLight", 0.6)
            quad(wpt(nu1, vv, eave_h - 0.40), wpt(nu0, vv, eave_h - 0.40),
                 wpt(nu0, vv, eave_h + 0.04), wpt(nu1, vv, eave_h + 0.04), "KS056ChurchStoneLight", 0.6)
    # gable triangles
    mesh.add_poly_world([wpt(nu1, -nv, eave_h), wpt(nu1, nv, eave_h), wpt(nu1, 0.0, ridge_h)], "KS056ChurchSandstone", smooth=False)
    mesh.add_poly_world([wpt(nu0, nv, eave_h), wpt(nu0, -nv, eave_h), wpt(nu0, 0.0, ridge_h)], "KS056ChurchSandstone", smooth=False)
    # slate gable roof slopes
    ov = 0.55
    quad(wpt(nu0 - ov, nv + ov, eave_h - 0.14), wpt(nu1 + ov, nv + ov, eave_h - 0.14),
         wpt(nu1 + ov, 0.0, ridge_h), wpt(nu0 - ov, 0.0, ridge_h), "KS056ChurchSlateRoof", 0.35)
    quad(wpt(nu1 + ov, -nv - ov, eave_h - 0.14), wpt(nu0 - ov, -nv - ov, eave_h - 0.14),
         wpt(nu0 - ov, 0.0, ridge_h), wpt(nu1 + ov, 0.0, ridge_h), "KS056ChurchSlateRoof", 0.35)
    quad(wpt(nu0 - ov, -0.22, ridge_h + 0.02), wpt(nu1 + ov, -0.22, ridge_h + 0.02),
         wpt(nu1 + ov, 0.22, ridge_h + 0.02), wpt(nu0 - ov, 0.22, ridge_h + 0.02), "KS056ChurchTrim", 0.8)

    # Pointed tracery lancets (7 bays each side)
    win_us = [-9.2, -5.6, -2.0, 1.6, 5.2, 8.8, 12.0]
    for side in (1, -1):
        for u_pos in win_us:
            gw0, gw1 = u_pos - 0.72, u_pos + 0.72
            wy0, wy1 = gy + 3.3, gy + 10.1
            vv_glass = side * (nv - 0.14)
            vv_jamb = side * (nv + 0.02)
            vv_out = side * (nv + 0.15)
            vv_mull = side * (nv + 0.10)
            quad(wpt(gw0, vv_glass, wy0), wpt(gw1, vv_glass, wy0), wpt(gw1, vv_glass, wy1), wpt(gw0, vv_glass, wy1),
                 "KS056ChurchTraceryDark", 0.7)
            mesh.add_poly_world([wpt(gw0, vv_glass, wy1), wpt(gw1, vv_glass, wy1), wpt(u_pos, vv_glass, wy1 + 2.15)],
                                "KS056ChurchTraceryDark", smooth=False)

            def emit_jamb(ua, v_out, v_in, ya, yb, inward_du):
                la = sc.to_local(*wpt(ua, v_out, ya))
                lb = sc.to_local(*wpt(ua, v_out, yb))
                lc = sc.to_local(*wpt(ua, v_in, yb))
                ld = sc.to_local(*wpt(ua, v_in, ya))
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                cnz = e1[0] * e2[1] - e1[1] * e2[0]
                want_x, want_z = inward_du * ca, inward_du * sa
                pts = (la, lb, lc, ld) if (cnx * want_x + cnz * want_z) >= 0.0 else (lb, la, ld, lc)
                idxs = [mesh.add_vert(*p) for p in pts]
                mesh.add_face(idxs, "KS056ChurchStoneLight", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.6), (0.0, 0.6)])

            emit_jamb(gw0, vv_jamb, vv_glass, wy0, wy1, +1.0)
            emit_jamb(gw1, vv_jamb, vv_glass, wy0, wy1, -1.0)
            # outer molded stone surround + pointed archivolts
            quad(wpt(gw0 - 0.24, vv_out, wy0 - 0.16), wpt(gw0, vv_out, wy0 - 0.16), wpt(gw0, vv_out, wy1), wpt(gw0 - 0.24, vv_out, wy1),
                 "KS056ChurchStoneLight", 0.7)
            quad(wpt(gw1, vv_out, wy0 - 0.16), wpt(gw1 + 0.24, vv_out, wy0 - 0.16), wpt(gw1 + 0.24, vv_out, wy1), wpt(gw1, vv_out, wy1),
                 "KS056ChurchStoneLight", 0.7)
            quad(wpt(gw0 - 0.24, vv_out, wy0 - 0.18), wpt(gw1 + 0.24, vv_out, wy0 - 0.18),
                 wpt(gw1 + 0.24, vv_out, wy0 + 0.04), wpt(gw0 - 0.24, vv_out, wy0 + 0.04), "KS056ChurchStoneLight", 0.7)
            mesh.add_poly_world([wpt(gw0 - 0.26, vv_out, wy1), wpt(u_pos - 0.48, vv_out, wy1 + 1.35),
                                 wpt(u_pos - 0.20, vv_out, wy1 + 2.45), wpt(u_pos + 0.20, vv_out, wy1 + 2.45),
                                 wpt(u_pos + 0.48, vv_out, wy1 + 1.35), wpt(gw1 + 0.26, vv_out, wy1)], "KS056ChurchStoneLight", smooth=False)
            mesh.add_poly_world([wpt(gw0 - 0.06, vv_out + side * 0.012, wy1 + 0.06), wpt(u_pos - 0.26, vv_out + side * 0.012, wy1 + 1.22),
                                 wpt(u_pos, vv_out + side * 0.012, wy1 + 2.10), wpt(u_pos + 0.26, vv_out + side * 0.012, wy1 + 1.22),
                                 wpt(gw1 + 0.06, vv_out + side * 0.012, wy1 + 0.06)], "KS056ChurchTraceryDark", smooth=False)
            # 3D stone tracery: double mullions, transoms, oculus ring
            for um in (u_pos - 0.25, u_pos + 0.25):
                quad(wpt(um - 0.055, vv_mull, wy0), wpt(um + 0.055, vv_mull, wy0),
                     wpt(um + 0.055, vv_mull, wy1 + 0.45), wpt(um - 0.055, vv_mull, wy1 + 0.45), "KS056ChurchStoneLight", 0.7)
            quad(wpt(gw0, vv_mull, wy1 - 0.14), wpt(gw1, vv_mull, wy1 - 0.14),
                 wpt(gw1, vv_mull, wy1 + 0.02), wpt(gw0, vv_mull, wy1 + 0.02), "KS056ChurchStoneLight", 0.7)
            quad(wpt(gw0, vv_mull, wy0 + 2.45), wpt(gw1, vv_mull, wy0 + 2.45),
                 wpt(gw1, vv_mull, wy0 + 2.57), wpt(gw0, vv_mull, wy0 + 2.57), "KS056ChurchStoneLight", 0.7)
            oc_cx, oc_cy, oc_r = u_pos, wy1 + 1.05, 0.27
            rp = []
            for k in range(8):
                ang = math.radians(k * 45.0)
                rp.append((oc_cx + oc_r * math.cos(ang), vv_mull + side * 0.015, oc_cy + oc_r * math.sin(ang)))
            for k in range(8):
                a0, a1 = rp[k], rp[(k + 1) % 8]
                quad(wpt(a0[0], a0[1], a0[2]), wpt(a1[0], a1[1], a1[2]),
                     wpt(a1[0], a1[1], a1[2] + 0.06), wpt(a0[0], a0[1], a0[2] + 0.06), "KS056ChurchStoneLight", 0.8)
            quad(wpt(oc_cx - 0.04, vv_mull, oc_cy - oc_r), wpt(oc_cx + 0.04, vv_mull, oc_cy - oc_r),
                 wpt(oc_cx + 0.04, vv_mull, oc_cy + oc_r), wpt(oc_cx - 0.04, vv_mull, oc_cy + oc_r), "KS056ChurchStoneLight", 0.8)
            quad(wpt(oc_cx - oc_r, vv_mull, oc_cy - 0.04), wpt(oc_cx + oc_r, vv_mull, oc_cy - 0.04),
                 wpt(oc_cx + oc_r, vv_mull, oc_cy + 0.04), wpt(oc_cx - oc_r, vv_mull, oc_cy + 0.04), "KS056ChurchStoneLight", 0.8)

    # Stepped buttresses between windows (guarded clear of asphalt)
    for side in (1, -1):
        for u_b in (-11.0, -7.4, -3.8, -0.2, 3.4, 7.0, 10.4, 13.4):
            wxb, wzb = wptw(u_b, side * (nv + 0.35))
            if not _is_clear(sc, wxb, wzb, pad=0.15):
                continue
            bv0 = side * (nv + 0.02)
            bv1 = side * (nv + 0.66)
            va, vb = min(bv0, bv1), max(bv0, bv1)
            bu0, bu1 = u_b - 0.30, u_b + 0.30
            box_u(bu0, bu1, va, vb, y_base, gy + 6.9, "KS056ChurchSandstone")
            box_u(bu0 + 0.06, bu1 - 0.06, min(side * (nv + 0.02), side * (nv + 0.48)), max(side * (nv + 0.02), side * (nv + 0.48)),
                  gy + 6.9, gy + 8.3, "KS056ChurchStoneLight")
            box_u(bu0 + 0.12, bu1 - 0.12, min(side * (nv + 0.02), side * (nv + 0.30)), max(side * (nv + 0.02), side * (nv + 0.30)),
                  gy + 8.3, gy + 9.3, "KS056ChurchStoneLight")
            mesh.add_poly_world([wpt(bu0 + 0.12, side * (nv + 0.02), gy + 9.32), wpt(bu0 + 0.12, side * (nv + 0.32), gy + 9.32),
                                 wpt(bu1 - 0.12, side * (nv + 0.32), gy + 9.32), wpt(bu1 - 0.12, side * (nv + 0.02), gy + 9.32)],
                                "KS056ChurchStoneLight", smooth=False)

    # --- SW Bell Tower (6.2 x 6.2 m) ---
    tu0, tu1 = -14.8, -8.6
    tv = 3.1
    tower_top = gy + 21.2
    box_u(tu0 - 0.07, tu1 + 0.07, -tv - 0.07, tv + 0.07, y_base, gy + 3.6, "KS056ChurchPlinthLight")
    box_u(tu0, tu1, -tv, tv, gy + 3.6, tower_top, "KS056ChurchSandstone")
    # clasping corner buttresses
    for cu_t in (tu0, tu1):
        for cv_t in (-tv, tv):
            su = -1.0 if cu_t == tu0 else 1.0
            sv = -1.0 if cv_t == -tv else 1.0
            box_u(cu_t + (0.0 if su < 0 else -0.44), cu_t + (0.44 if su < 0 else 0.0),
                  min(cv_t, cv_t + sv * 0.44), max(cv_t, cv_t + sv * 0.44), y_base, gy + 8.0, "KS056ChurchSandstone")
            box_u(cu_t + (0.0 if su < 0 else -0.30), cu_t + (0.30 if su < 0 else 0.0),
                  min(cv_t, cv_t + sv * 0.30), max(cv_t, cv_t + sv * 0.30), gy + 8.0, gy + 13.6, "KS056ChurchSandstone")
            mesh.add_poly_world([wpt(cu_t, cv_t, gy + 13.6), wpt(cu_t + su * 0.30, cv_t, gy + 13.6),
                                 wpt(cu_t, cv_t + sv * 0.30, gy + 13.6)], "KS056ChurchStoneLight", smooth=False)
    # tower string courses
    for y_c in (gy + 3.6, gy + 12.4, gy + 15.4, gy + 18.0):
        quad(wpt(tu0 - 0.13, tv + 0.13, y_c - 0.10), wpt(tu1 + 0.13, tv + 0.13, y_c - 0.10),
             wpt(tu1 + 0.13, tv + 0.13, y_c + 0.10), wpt(tu0 - 0.13, tv + 0.13, y_c + 0.10), "KS056ChurchStoneLight", 0.6)
        quad(wpt(tu1 + 0.13, -tv - 0.13, y_c - 0.10), wpt(tu0 - 0.13, -tv - 0.13, y_c - 0.10),
             wpt(tu0 - 0.13, -tv - 0.13, y_c + 0.10), wpt(tu1 + 0.13, -tv - 0.13, y_c + 0.10), "KS056ChurchStoneLight", 0.6)
        quad(wpt(tu1 + 0.13, -tv - 0.13, y_c - 0.10), wpt(tu1 + 0.13, tv + 0.13, y_c - 0.10),
             wpt(tu1 + 0.13, tv + 0.13, y_c + 0.10), wpt(tu1 + 0.13, -tv - 0.13, y_c + 0.10), "KS056ChurchStoneLight", 0.6)
        quad(wpt(tu0 - 0.13, tv + 0.13, y_c - 0.10), wpt(tu0 - 0.13, -tv - 0.13, y_c - 0.10),
             wpt(tu0 - 0.13, -tv - 0.13, y_c + 0.10), wpt(tu0 - 0.13, tv + 0.13, y_c + 0.10), "KS056ChurchStoneLight", 0.6)
    # corbelled cornice ring
    for y_c in (tower_top - 0.42,):
        quad(wpt(tu0 - 0.28, tv + 0.28, y_c), wpt(tu1 + 0.28, tv + 0.28, y_c),
             wpt(tu1 + 0.28, tv + 0.28, tower_top + 0.15), wpt(tu0 - 0.28, tv + 0.28, tower_top + 0.15), "KS056ChurchStoneLight", 0.6)
        quad(wpt(tu1 + 0.28, -tv - 0.28, y_c), wpt(tu0 - 0.28, -tv - 0.28, y_c),
             wpt(tu0 - 0.28, -tv - 0.28, tower_top + 0.15), wpt(tu1 + 0.28, -tv - 0.28, tower_top + 0.15), "KS056ChurchStoneLight", 0.6)
        quad(wpt(tu1 + 0.28, -tv - 0.28, y_c), wpt(tu1 + 0.28, tv + 0.28, y_c),
             wpt(tu1 + 0.28, tv + 0.28, tower_top + 0.15), wpt(tu1 + 0.28, -tv - 0.28, tower_top + 0.15), "KS056ChurchStoneLight", 0.6)
        quad(wpt(tu0 - 0.28, tv + 0.28, y_c), wpt(tu0 - 0.28, -tv - 0.28, y_c),
             wpt(tu0 - 0.28, -tv - 0.28, tower_top + 0.15), wpt(tu0 - 0.28, tv + 0.28, tower_top + 0.15), "KS056ChurchStoneLight", 0.6)
    # 4 corner spirelet pinnacles
    for cu_p in (tu0 - 0.15, tu1 + 0.15):
        for cv_p in (-tv - 0.15, tv + 0.15):
            box_u(cu_p - 0.30, cu_p + 0.30, cv_p - 0.30, cv_p + 0.30, tower_top, tower_top + 1.45, "KS056ChurchStoneLight")
            apex_p = wpt(cu_p, cv_p, tower_top + 3.05)
            p_ring = [wpt(cu_p - 0.30, cv_p - 0.30, tower_top + 1.45), wpt(cu_p + 0.30, cv_p - 0.30, tower_top + 1.45),
                      wpt(cu_p + 0.30, cv_p + 0.30, tower_top + 1.45), wpt(cu_p - 0.30, cv_p + 0.30, tower_top + 1.45)]
            for k in range(4):
                mesh.add_poly_world([p_ring[k], p_ring[(k + 1) % 4], apex_p], "KS056ChurchTrim", smooth=False)

    # Belfry louvers + clock dials on all 4 tower faces
    for face in range(4):
        if face == 0:
            wn = (sa, 0.0, ca)
        elif face == 1:
            wn = (-sa, 0.0, -ca)
        elif face == 2:
            wn = (ca, 0.0, sa)
        else:
            wn = (-ca, 0.0, -sa)

        def fpt(s, yy, out=0.08):
            if face == 0:
                return wpt(0.5 * (tu0 + tu1) + s, tv + out, yy)
            if face == 1:
                return wpt(0.5 * (tu0 + tu1) - s, -tv - out, yy)
            if face == 2:
                return wpt(tu1 + out, -s, yy)
            return wpt(tu0 - out, s, yy)

        def fquad(s0, s1, y0_, y1_, out, mat, uv_scale=0.7, tex=None):
            pts = (fpt(s0, y0_, out), fpt(s1, y0_, out), fpt(s1, y1_, out), fpt(s0, y1_, out))
            la, lb, lc, ld = [sc.to_local(*q) for q in pts]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            cnz = e1[0] * e2[1] - e1[1] * e2[0]
            if cnx * wn[0] + cny * wn[1] + cnz * wn[2] < 0.0:
                la, lb, lc, ld = lb, la, ld, lc
            if tex:
                idxs = [mesh.add_vert(*p) for p in (la, lb, lc, ld)]
                mesh.add_face(idxs, tex, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            else:
                mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=uv_scale, smooth=False)

        b0, b1 = -0.85, 0.85
        by0, by1 = gy + 15.8, gy + 18.4
        fquad(b0 - 0.14, b1 + 0.14, by0 - 0.14, by1 + 0.14, 0.06, "KS056ChurchStoneLight")
        fquad(b0, b1, by0, by1, 0.09, "KS056ChurchTraceryDark")
        for k_sl in range(5):
            ys = by0 + 0.36 + k_sl * 0.46
            fquad(b0 + 0.04, b1 - 0.04, ys - 0.07, ys + 0.07, 0.125, "KS056ChurchTrim")
        fquad(-0.07, 0.07, by0, by1, 0.12, "KS056ChurchStoneLight")
        cy_d = gy + 12.9
        fquad(-0.98, 0.98, cy_d - 0.98, cy_d + 0.98, 0.07, "KS056ChurchTrim")
        fquad(-0.86, 0.86, cy_d - 0.86, cy_d + 0.86, 0.095, "KS056ChurchStoneLight")
        fquad(-0.72, 0.72, cy_d - 0.72, cy_d + 0.72, 0.115, None, tex="KS056ClockDialDE")
        fquad(-0.045, 0.045, cy_d, cy_d + 0.52, 0.135, "KS056ChurchTrim")
        fquad(0.0, 0.40, cy_d - 0.045, cy_d + 0.045, 0.135, "KS056ChurchTrim")
        fquad(-0.09, 0.09, cy_d - 0.09, cy_d + 0.09, 0.14, "KS056ChurchGold")

    # Octagonal slate spire + copper cross
    apex_h = gy + 29.8
    oct_r = 3.55
    uc_t = 0.5 * (tu0 + tu1)
    apex = wpt(uc_t, 0.0, apex_h)
    base_pts = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        base_pts.append(wpt(uc_t + oct_r * math.cos(ang), oct_r * math.sin(ang), tower_top + 0.15))
    for k in range(8):
        p0, p1 = base_pts[k], base_pts[(k + 1) % 8]
        mesh.add_poly_world([p0, p1, apex], "KS056ChurchSlateRoof", smooth=False)
    fin_top = wpt(uc_t, 0.0, apex_h + 2.6)
    mesh.add_cylinder_world(apex[0], apex[1], apex[2] - 0.3, fin_top[2], 0.10, "KS056SpireCopper", segs=8, cap_top=True)
    cb_l = wpt(uc_t - 0.85, 0.0, apex_h + 1.95)
    cb_r = wpt(uc_t + 0.85, 0.0, apex_h + 2.10)
    cb_t = wpt(uc_t + 0.85, 0.0, apex_h + 1.80)
    cb_d = wpt(uc_t - 0.85, 0.0, apex_h + 1.80)
    mesh.add_quad_auto_uv(cb_l, cb_r, cb_t, cb_d, "KS056ChurchGold", uv_scale=1.0, smooth=False)

    # West portal on SW tower face with stone steps (asphalt guarded)
    pu = tu0 - 0.08
    wv = 1.12
    py0, py1 = gy + 0.05, gy + 3.15
    quad(wpt(pu - 0.03, -wv - 0.34, py0), wpt(pu - 0.03, -wv, py0), wpt(pu - 0.03, -wv, py1 + 0.25), wpt(pu - 0.03, -wv - 0.34, py1 + 0.25),
         "KS056ChurchStoneLight", 0.7)
    quad(wpt(pu - 0.03, wv, py0), wpt(pu - 0.03, wv + 0.34, py0), wpt(pu - 0.03, wv + 0.34, py1 + 0.25), wpt(pu - 0.03, wv, py1 + 0.25),
         "KS056ChurchStoneLight", 0.7)
    quad(wpt(pu, -wv, py0), wpt(pu, -wv, py1), wpt(pu, wv, py1), wpt(pu, wv, py0), "KS056ChurchStoneLight", 0.7)
    mesh.add_poly_world([wpt(pu - 0.02, -wv, py1), wpt(pu - 0.02, wv, py1), wpt(pu - 0.02, 0.0, py1 + 0.95)], "KS056ChurchStoneLight", smooth=False)
    mesh.add_poly_world([wpt(pu - 0.06, -0.62, py1 - 0.12), wpt(pu - 0.06, 0.62, py1 - 0.12), wpt(pu - 0.06, 0.0, py1 + 0.58)], "KS056ChurchTrim", smooth=False)
    mesh.add_poly_world([wpt(pu - 0.08, -0.20, py1 + 0.02), wpt(pu - 0.08, 0.20, py1 + 0.02), wpt(pu - 0.08, 0.0, py1 + 0.38)], "KS056ChurchGold", smooth=False)
    quad(wpt(pu - 0.22, -0.80, py0 + 0.10), wpt(pu - 0.22, -0.80, py1 - 0.14), wpt(pu - 0.22, 0.0, py1 - 0.14), wpt(pu - 0.22, 0.0, py0 + 0.10), "plinth_dark_de", 0.8)
    quad(wpt(pu - 0.22, 0.0, py0 + 0.10), wpt(pu - 0.22, 0.0, py1 - 0.14), wpt(pu - 0.22, 0.80, py1 - 0.14), wpt(pu - 0.22, 0.80, py0 + 0.10), "plinth_dark_de", 0.8)
    mesh.add_poly_world([wpt(pu - 0.22, -0.80, py1 - 0.14), wpt(pu - 0.22, 0.80, py1 - 0.14), wpt(pu - 0.22, 0.0, py1 + 0.68)], "plinth_dark_de", smooth=False)
    quad(wpt(pu - 0.25, -0.11, py0 + 0.10), wpt(pu - 0.25, 0.11, py0 + 0.10), wpt(pu - 0.25, 0.11, py1 - 0.14), wpt(pu - 0.25, -0.11, py1 - 0.14), "KS056ChurchTrim", 0.8)
    for (s_out, s_y, swid, su_out) in ((1.55, gy + 0.02, 2.2, 0.62), (2.25, gy - 0.14, 2.8, 0.72), (2.95, gy - 0.30, 3.4, 0.82)):
        pcx, pcz = wptw(tu0 - s_out, 0.0)
        if _is_clear(sc, pcx, pcz, pad=0.20):
            box_u(tu0 - s_out - su_out, tu0 - 0.05, -swid, swid, y_base, s_y, "KS056ChurchStoneLight")
        else:
            break

    # Rose windows: NE gable (large, visible from courtyard/street) + SW gable (above tower)
    def emit_rose(gable_u, outward_sgn, rv_yc, rv_ro):
        rv_ri = rv_ro * 0.78
        vbase = outward_sgn * (0.0)
        # recessed glazing polygon
        ring = []
        for k in range(16):
            ang = math.radians(k * 22.5)
            ring.append(wpt(gable_u + outward_sgn * -0.10, rv_ri * 0.98 * math.cos(ang), rv_yc + rv_ri * 0.98 * math.sin(ang)))
        mesh.add_poly_world(ring, "KS056ChurchTraceryDark", smooth=False)
        outer_r, inner_r = [], []
        for k in range(16):
            ang = math.radians(k * 22.5)
            outer_r.append((rv_ro * math.cos(ang), rv_yc + rv_ro * math.sin(ang)))
            inner_r.append((rv_ri * math.cos(ang), rv_yc + rv_ri * math.sin(ang)))
        for k in range(16):
            k2 = (k + 1) % 16
            ua = gable_u + outward_sgn * 0.12
            quad(wpt(ua, outer_r[k][0], outer_r[k][1]), wpt(ua, outer_r[k2][0], outer_r[k2][1]),
                 wpt(ua, inner_r[k2][0], inner_r[k2][1]), wpt(ua, inner_r[k][0], inner_r[k][1]), "KS056ChurchStoneLight", 0.8)
            quad(wpt(ua, inner_r[k][0], inner_r[k][1]), wpt(ua, inner_r[k2][0], inner_r[k2][1]),
                 wpt(gable_u + outward_sgn * -0.12, inner_r[k2][0], inner_r[k2][1]),
                 wpt(gable_u + outward_sgn * -0.12, inner_r[k][0], inner_r[k][1]), "KS056ChurchStoneLight", 0.8)
        um_ = gable_u + outward_sgn * 0.15
        for k in range(8):
            ang = math.radians(k * 45.0)
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            nx_s, ny_s = -sa_s, ca_s
            hw_s = 0.045 if rv_ro > 1.6 else 0.035
            px_s, py_s = ca_s * (rv_ri * 0.5), rv_yc + sa_s * (rv_ri * 0.5)
            quad(wpt(um_, px_s - nx_s * hw_s, py_s - ny_s * hw_s), wpt(um_, px_s + nx_s * hw_s, py_s + ny_s * hw_s),
                 wpt(um_, px_s + ca_s * rv_ri + nx_s * hw_s, py_s + sa_s * rv_ri + ny_s * hw_s),
                 wpt(um_, px_s + ca_s * rv_ri - nx_s * hw_s, py_s + sa_s * rv_ri - ny_s * hw_s), "KS056ChurchStoneLight", 0.8)
        quad(wpt(um_, -0.20, rv_yc - 0.20), wpt(um_, 0.20, rv_yc - 0.20), wpt(um_, 0.20, rv_yc + 0.20), wpt(um_, -0.20, rv_yc + 0.20),
             "KS056ChurchStoneLight", 0.8)
        quad(wpt(um_, -0.10, rv_yc - 0.10), wpt(um_, 0.10, rv_yc - 0.10), wpt(um_, 0.10, rv_yc + 0.10), wpt(um_, -0.10, rv_yc + 0.10),
             "KS056ChurchGold", 0.8)

    emit_rose(nu1, 1.0, gy + 19.7, 2.05)
    emit_rose(nu0, -1.0, gy + 22.6, 1.35)

    # Sacristy / choir annex at NE side
    su0, su1, sv0, sv1 = 14.1, 16.8, 7.4, 14.2
    acx, acz = wptw(0.5 * (su0 + su1), 0.5 * (sv0 + sv1))
    if _is_clear(sc, acx, acz, pad=0.25):
        box_u(su0, su1, sv0, sv1, y_base, gy + 6.6, "KS056ChurchSandstone")
        quad(wpt(su0, sv0, gy + 6.6), wpt(su1, sv0, gy + 6.6), wpt(su1, sv1, gy + 6.6), wpt(su0, sv1, gy + 6.6), "KS056ChurchSlateRoof", 0.6)
        quad(wpt(su1 + 0.02, sv0 + 1.8, gy + 1.9), wpt(su1 + 0.02, sv0 + 1.8, gy + 4.4), wpt(su1 + 0.02, sv0 + 3.4, gy + 4.4), wpt(su1 + 0.02, sv0 + 3.4, gy + 1.9),
             "KS056ChurchTraceryDark", 0.7)
        mesh.add_poly_world([wpt(su1 + 0.02, sv0 + 1.8, gy + 4.4), wpt(su1 + 0.02, sv0 + 3.4, gy + 4.4), wpt(su1 + 0.02, sv0 + 2.6, gy + 5.6)],
                            "KS056ChurchTraceryDark", smooth=False)

    # --- Churchyard low sandstone boundary wall + wrought-iron fence ---
    def build_yard_wall(u_a, u_b, v_line, seg_len=3.2, wall_h=0.76):
        n_seg = max(1, int(round(abs(u_b - u_a) / seg_len)))
        du_s = (u_b - u_a) / n_seg
        for k in range(n_seg):
            ua_, ub_ = u_a + k * du_s, u_a + (k + 1) * du_s
            wx_a, wz_a = wptw(ua_, v_line)
            wx_b, wz_b = wptw(ub_, v_line)
            if not (_is_clear(sc, wx_a, wz_a, pad=0.12) and _is_clear(sc, wx_b, wz_b, pad=0.12)):
                continue
            gy_a = float(sc.ground_y(wx_a, wz_a))
            gy_b = float(sc.ground_y(wx_b, wz_b))
            yt_a, yt_b = gy_a + wall_h, gy_b + wall_h
            yb = min(gy_a, gy_b) - 0.35
            vn0, vn1 = v_line - 0.13, v_line + 0.13
            quad(wpt(ua_, vn0, yb), wpt(ub_, vn0, yb), wpt(ub_, vn0, yt_b), wpt(ua_, vn0, yt_a), "KS056ChurchPlinthLight", 0.7)
            quad(wpt(ub_, vn1, yb), wpt(ua_, vn1, yb), wpt(ua_, vn1, yt_a), wpt(ub_, vn1, yt_b), "KS056ChurchPlinthLight", 0.7)
            quad(wpt(ua_, vn0 - 0.04, yt_a), wpt(ub_, vn0 - 0.04, yt_b),
                 wpt(ub_, vn1 + 0.04, yt_b), wpt(ua_, vn1 + 0.04, yt_a), "KS056ChurchStoneLight", 0.8)
            if k % 2 == 0:
                box_u(ua_ - 0.14, ua_ + 0.14, v_line - 0.18, v_line + 0.18, yb, gy_a + 1.08, "KS056ChurchStoneLight")
            for y_off in (0.20, 0.66):
                quad(wpt(ua_, v_line - 0.018, yt_a + y_off), wpt(ub_, v_line - 0.018, yt_b + y_off),
                     wpt(ub_, v_line - 0.018, yt_b + y_off + 0.045), wpt(ua_, v_line - 0.018, yt_a + y_off + 0.045),
                     "KS056WroughtIronDE", 0.9)
                quad(wpt(ub_, v_line + 0.018, yt_b + y_off), wpt(ua_, v_line + 0.018, yt_a + y_off),
                     wpt(ua_, v_line + 0.018, yt_a + y_off + 0.045), wpt(ub_, v_line + 0.018, yt_b + y_off + 0.045),
                     "KS056WroughtIronDE", 0.9)
            n_pick = 4
            for pi in range(n_pick):
                up_ = ua_ + du_s * (pi + 0.5) / n_pick
                wx_p, wz_p = wptw(up_, v_line)
                gy_p = float(sc.ground_y(wx_p, wz_p)) + wall_h
                quad(wpt(up_ - 0.02, v_line, gy_p), wpt(up_ + 0.02, v_line, gy_p),
                     wpt(up_ + 0.02, v_line, gy_p + 0.78), wpt(up_ - 0.02, v_line, gy_p + 0.78), "KS056WroughtIronDE", 0.9)
                quad(wpt(up_ - 0.045, v_line, gy_p + 0.78), wpt(up_ + 0.045, v_line, gy_p + 0.78),
                     wpt(up_ + 0.045, v_line, gy_p + 0.87), wpt(up_ - 0.045, v_line, gy_p + 0.87), "KS056WroughtIronDE", 0.9)

    build_yard_wall(-13.4, 16.4, -(nv + 1.02))
    build_yard_wall(-8.2, 16.4, +(nv + 1.02))

    # Cobble churchyard apron (north side between nave and yard wall) + benches + planters
    au0, au1 = -2.0, 11.0
    av0, av1 = -(nv + 0.72), -(nv + 0.42)
    # actual paver terrace on the courtyard side: u 0..11, v -11.2..-9.4
    tx0, tx1, tv0, tv1 = -1.0, 11.5, -11.4, -9.45
    corners_t = [wptw(tx0, tv0), wptw(tx1, tv0), wptw(tx1, tv1), wptw(tx0, tv1)]
    if all(_is_clear(sc, qx, qz, pad=0.10) for qx, qz in corners_t):
        ys_t = [float(sc.ground_y(qx, qz)) for qx, qz in corners_t]
        y_top = max(ys_t) + 0.10
        y_bot = min(ys_t) - 0.55
        p0 = sc.to_local(corners_t[0][0], y_top, corners_t[0][1])
        p1 = sc.to_local(corners_t[1][0], y_top, corners_t[1][1])
        p2 = sc.to_local(corners_t[2][0], y_top, corners_t[2][1])
        p3 = sc.to_local(corners_t[3][0], y_top, corners_t[3][1])
        mesh.add_quad_auto_uv(p0, p1, p2, p3, "KS056ChurchyardCobble", uv_scale=0.45, smooth=False, force_up=True)
        ecx, ecz = 0.5 * (tx0 + tx1), 0.5 * (tv0 + tv1)
        for i in range(4):
            a, b = corners_t[i], corners_t[(i + 1) % 4]
            la = sc.to_local(a[0], y_bot, a[1])
            lb = sc.to_local(b[0], y_bot, b[1])
            lc = sc.to_local(b[0], y_top + 0.02, b[1])
            ld = sc.to_local(a[0], y_top + 0.02, a[1])
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            wnx, wnz = wptw(0.5 * (tx0 + tx1), 0.5 * (tv0 + tv1))
            oxw, ozw = mx - wnx, mz - wnz
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cnz = e1[0] * e2[1] - e1[1] * e2[0]
            if cnx * oxw + cnz * ozw < 0.0:
                la, lb, lc, ld = lb, la, ld, lc
            idxs = [mesh.add_vert(*q) for q in (la, lb, lc, ld)]
            mesh.add_face(idxs, "KS056ChurchStoneLight", uvs=[(0.0, 0.0), (4.0, 0.0), (4.0, 1.0), (0.0, 1.0)])
        for (bu, bv, byaw) in ((2.4, -10.4, 70.0), (6.0, -10.4, 70.0), (9.6, -10.4, 70.0)):
            bx_, bz_ = wptw(bu, bv)
            add_compact_bench(sc, bx_, bz_, byaw, y_base=y_top - 0.02)
        for (pu_, pv_) in ((0.4, -10.2), (4.2, -10.2), (7.8, -10.2), (11.0, -10.2)):
            bx_, bz_ = wptw(pu_, pv_)
            add_compact_bollard(sc, bx_, bz_, 0.0, y_base=y_top - 0.02)

    # Collision boxes
    sc.register_collision_box("st_joseph_nave_col", "building", cx, cz, 28.0, 17.8, math.degrees(yaw),
                              y_base, ridge_h - y_base)
    tcx, tcz = wptw(uc_t, 0.0)
    t_poly = [wptw(tu0, -tv), wptw(tu1, -tv), wptw(tu1, tv), wptw(tu0, tv)]
    sc.register_collision_box("st_joseph_tower_col", "building", tcx, tcz, 6.2, 6.2, math.degrees(yaw),
                              y_base, apex_h + 2.6 - y_base, footprint_xz=t_poly)
    footprints.append((cx, cz, 15.5))
    footprints.append((tcx, tcz, 5.5))
    footprints.append((wptw(6.0, -10.4)[0], wptw(6.0, -10.4)[1], 6.0))
    return {"cx": cx, "cz": cz}


# ---------------------------------------------------------------------------
# Compact street furniture & roadside
# ---------------------------------------------------------------------------
def add_compact_nvv_pylon(sc, pos_xz, yaw=0.0, base_y=None):
    furniture_de._bind_furniture_materials(sc)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = prop_base(sc, wx, wz, 0.12, 0.12, yaw, embed=0.04)
    lx, ly, lz = sc.to_local(wx, base_y, wz)
    ux, uz = _yaw_axes(yaw)[0]
    vx, vz = _yaw_axes(yaw)[1]
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.02, lz + 0.10, 0.13, "plinth_dark_de", segs=5, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.10, lz + 3.42, 0.046, "GalvSteelDE", segs=5, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 2.95, lz + 3.09, 0.30, "SignBackDE", segs=8, cap_top=True)
    _add_obox(sc, wx + ux * 0.055, base_y + 3.02, wz + uz * 0.055, 0.04, 0.56, 0.56, yaw, "SignBackDE")
    for dsign, flip in ((0.08, False), (-0.08, True)):
        bx_, bz_ = wx + ux * dsign, wz + uz * dsign
        c0 = sc.to_local(bx_ + vx * 0.27, base_y + 2.75, bz_ + vz * 0.27)
        c1 = sc.to_local(bx_ - vx * 0.27, base_y + 2.75, bz_ - vz * 0.27)
        c2 = sc.to_local(bx_ - vx * 0.27, base_y + 3.29, bz_ - vz * 0.27)
        c3 = sc.to_local(bx_ + vx * 0.27, base_y + 3.29, bz_ + vz * 0.27)
        idxs = [sc.mesh.add_vert(*p) for p in ([c0, c1, c2, c3] if not flip else [c1, c0, c3, c2])]
        sc.mesh.add_face(idxs, "FurnDE_HSign", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    _add_obox(sc, wx, base_y + 2.56, wz, 0.10, 0.50, 0.14, yaw, "FurnDE_AnthraciteSteel")
    _add_obox(sc, wx, base_y + 1.60, wz, 0.09, 0.54, 0.86, yaw, "FurnDE_AnthraciteSteel")
    for dsign, flip in ((0.068, False), (-0.068, True)):
        bx_, bz_ = wx + ux * dsign, wz + uz * dsign
        c0 = sc.to_local(bx_ + vx * 0.23, base_y + 1.20, bz_ + vz * 0.23)
        c1 = sc.to_local(bx_ - vx * 0.23, base_y + 1.20, bz_ - vz * 0.23)
        c2 = sc.to_local(bx_ - vx * 0.23, base_y + 2.00, bz_ - vz * 0.23)
        c3 = sc.to_local(bx_ + vx * 0.23, base_y + 2.00, bz_ + vz * 0.23)
        idxs = [sc.mesh.add_vert(*p) for p in ([c0, c1, c2, c3] if not flip else [c1, c0, c3, c2])]
        sc.mesh.add_face(idxs, "FurnDE_NVV_Timetable", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    _add_obox(sc, wx + ux * 0.17, base_y + 0.76, wz + uz * 0.17, 0.22, 0.22, 0.34, yaw, "FurnDE_AnthraciteSteel")
    _add_obox(sc, wx + ux * 0.17, base_y + 0.95, wz + uz * 0.17, 0.24, 0.24, 0.05, yaw, "RedSteelDE")


def add_compact_bench(sc, wx, wz, yaw_deg, y_base=None):
    if y_base is None:
        y_base = prop_base(sc, wx, wz, 1.0, 0.35, yaw_deg, embed=0.07)
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    for yoff in (-0.13, 0.0, 0.13):
        _add_obox(sc, wx + vx * yoff, y_base + 0.46, wz + vz * yoff, 1.80, 0.11, 0.045, yaw_deg, "KS056WoodBenchDE")
    for zoff, yoff in ((0.74, -0.20), (0.88, -0.23)):
        _add_obox(sc, wx + vx * yoff, y_base + zoff, wz + vz * yoff, 1.80, 0.045, 0.11, yaw_deg, "KS056WoodBenchDE")
    for side in (-0.74, 0.74):
        px_, pz_ = wx + ux * side, wz + uz * side
        _add_obox(sc, px_, y_base + 0.23, pz_, 0.065, 0.40, 0.46, yaw_deg, "BalconyRailDE")
        _add_obox(sc, px_ + vx * (-0.19), y_base + 0.62, pz_ + vz * (-0.19), 0.065, 0.05, 0.78, yaw_deg, "BalconyRailDE")


def add_compact_bollard(sc, wx, wz, yaw_deg=0.0, y_base=None):
    if y_base is None:
        y_base = prop_base(sc, wx, wz, 0.15, 0.15, 0.0, embed=0.10)
    lx, ly, lz = sc.to_local(wx, y_base, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.92, 0.062, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.62, lz + 0.80, 0.068, "WhiteStripeDE", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.80, lz + 0.86, 0.068, "SignalRedDE", segs=6, cap_top=False)


def add_compact_postbox(sc, wx, wz, yaw_deg=0.0):
    gmin = prop_base(sc, wx, wz, 0.38, 0.34, yaw_deg, embed=0.07)
    ux, uz = _yaw_axes(yaw_deg)[0]
    _add_obox(sc, wx, gmin + 0.09, wz, 0.44, 0.42, 0.18, yaw_deg, "concrete_conc")
    _add_obox(sc, wx, gmin + 0.78, wz, 0.40, 0.38, 1.18, yaw_deg, "PostYellowDE")
    _add_obox(sc, wx, gmin + 1.41, wz, 0.43, 0.41, 0.10, yaw_deg, "PostYellowDE")
    fx, fz = wx + ux * 0.205, wz + uz * 0.205
    _add_obox(sc, fx, gmin + 1.12, fz, 0.03, 0.26, 0.07, yaw_deg, "DarkMetalFrameDE")


def add_compact_meter(sc, wx, wz, yaw_deg=0.0):
    gmin = prop_base(sc, wx, wz, 0.18, 0.18, 0.0, embed=0.14)
    lx, ly, lz = sc.to_local(wx, gmin, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.42, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    _add_obox(sc, wx, gmin + 1.30, wz, 0.24, 0.24, 0.48, yaw_deg, "SignBackDE")
    _add_obox(sc, wx, gmin + 1.18, wz, 0.20, 0.20, 0.12, yaw_deg, "SignalBlueDE")


def add_compact_recycling(sc, wx, wz, yaw_deg=0.0):
    gmin = prop_base(sc, wx, wz, 1.25, 0.55, yaw_deg, embed=0.07)
    ux, uz = _yaw_axes(yaw_deg)[0]
    _add_obox(sc, wx, gmin + 0.10, wz, 2.40, 1.05, 0.20, yaw_deg, "concrete_conc")
    for k, bmat in enumerate(("BinWhiteGlassDE", "BinBrownGlassDE", "BinGreenGlassDE")):
        off = (k - 1) * 0.78
        bx, bz = wx + ux * off, wz + uz * off
        _add_obox(sc, bx, gmin + 0.80, bz, 0.68, 0.86, 1.22, yaw_deg, bmat)
        _add_obox(sc, bx, gmin + 1.44, bz, 0.50, 0.66, 0.12, yaw_deg, "DarkMetalFrameDE")


def add_compact_lamp(sc, wx, wz, height=8.2):
    if not sc.register_lamp(wx, wz, min_dedup_m=12.0):
        return False
    gmin = prop_base(sc, wx, wz, 0.25, 0.25, 0.0, embed=0.30)
    lx, ly, lz = sc.to_local(wx, gmin, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.55, 0.12, "plinth_dark_de", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.45, lz + height, 0.062, "GalvSteelDE", segs=6, cap_top=True)
    _add_obox(sc, wx + 0.72, gmin + height + 0.04, wz, 1.48, 0.075, 0.075, 0.0, "GalvSteelDE")
    _add_obox(sc, wx + 1.42, gmin + height + 0.02, wz, 0.62, 0.24, 0.11, 0.0, "GalvSteelDE")
    _add_obox(sc, wx + 1.42, gmin + height - 0.045, wz, 0.50, 0.18, 0.03, 0.0, "SpandrelPanelDE")
    sc.prop_anchors.append({
        "kind": "lamp", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin + 0.30, 3), "anchor_y": round(gmin, 3),
        "bottom_y": round(gmin, 3), "embed_m": 0.30,
    })
    return True


def add_stvo_sign(sc, pos_xz, yaw, code="Z205", height=2.2):
    if code not in STVO_UV:
        code = "Z205"
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if not _is_clear(sc, wx, wz, pad=0.4):
        return
    gmin = float(sc.ground_y(wx, wz))
    c_loc = sc.to_local(wx, gmin, wz)
    lx, ly, z_g = c_loc[0], c_loc[1], c_loc[2]
    sc.mesh.add_cylinder_world(lx, ly, z_g - 0.26, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.62, 0.62)
    plate_cz = z_g + height - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = STVO_UV[code]
    p_f = [
        (lx + fx * 0.025 - rx * hw_f, ly + fy * 0.025 - ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.025 + rx * hw_f, ly + fy * 0.025 + ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.025 + rx * hw_f, ly + fy * 0.025 + ry * hw_f, plate_cz + hh_f),
        (lx + fx * 0.025 - rx * hw_f, ly + fy * 0.025 - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * 0.008 - rx * hw_f, ly + fy * 0.008 - ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.008 + rx * hw_f, ly + fy * 0.008 + ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.008 + rx * hw_f, ly + fy * 0.008 + ry * hw_f, plate_cz + hh_f),
        (lx + fx * 0.008 - rx * hw_f, ly + fy * 0.008 - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _decal_y(sc, wx, wz):
    ry = float(sc.road_y(wx, wz))
    try:
        ra = float(sc.fsb.surface_y(wx, wz, mode="road"))
    except Exception:
        ra = ry
    if abs(ra - ry) > 0.25:
        return None
    return ry + 0.020


def _scan_road_axis(sc, cx, cz):
    """Scan road geometry around (cx, cz) for the local carriageway axes.
    Returns (tangent_span, ux, uz, road_w) where perpendicular width is bounded
    to <= max_span (11.0 m) so wide junction plazas never inflate zebra bar counts."""
    if not is_asphalt(sc.fsb, cx, cz):
        return None
    max_span = 11.0
    best = None
    for k in range(36):
        ang = math.radians(k * 5.0)
        ux, uz = math.cos(ang), math.sin(ang)
        nx, nz = -uz, ux
        ep = en = 0.0
        while ep < 20.0 and is_asphalt(sc.fsb, cx + ux * (ep + 0.5), cz + uz * (ep + 0.5)):
            ep += 0.5
        while en < 20.0 and is_asphalt(sc.fsb, cx - ux * (en + 0.5), cz - uz * (en + 0.5)):
            en += 0.5
        span = ep + en
        wp = wn = 0.0
        while wp < max_span and is_asphalt(sc.fsb, cx + nx * (wp + 0.5), cz + nz * (wp + 0.5)):
            wp += 0.5
        while wn < max_span and is_asphalt(sc.fsb, cx - nx * (wn + 0.5), cz - nz * (wn + 0.5)):
            wn += 0.5
        rw = wp + wn
        if span < 3.5 or rw < 2.6:
            continue
        # Prefer the narrow perpendicular carriageway width <= 12.5 and max tangent span
        score_w = rw if rw <= 12.5 else rw + 100.0
        cand = (score_w, -span, ux, uz, rw)
        if best is None or cand < best:
            best = cand
    if best is None:
        return None
    return (-best[1], best[2], best[3], round(best[4], 1))


def _add_rm_zebra(sc, cx, cz, width=3.0, max_span=11.0):
    axis = _scan_road_axis(sc, cx, cz)
    if axis is None:
        return 0
    span, ux, uz, road_w = axis
    nx, nz = -uz, ux

    def _span_w():
        wp_ = 0.0
        while wp_ < max_span and is_asphalt(sc.fsb, cx + nx * (wp_ + 0.5), cz + nz * (wp_ + 0.5)):
            wp_ += 0.5
        wn_ = 0.0
        while wn_ < max_span and is_asphalt(sc.fsb, cx - nx * (wn_ + 0.5), cz - nz * (wn_ + 0.5)):
            wn_ += 0.5
        return wp_, wn_

    wp_, wn_ = _span_w()
    if wp_ + wn_ < 3.0:
        ux, uz = nx, nz
        nx, nz = -uz, ux
        wp_, wn_ = _span_w()
    road_w = min(11.5, wp_ + wn_)
    if road_w < 2.6:
        return 0
    mid = 0.5 * (wp_ - wn_)
    ccx, ccz = cx + nx * mid, cz + nz * mid
    half_d, bar_w, pitch = width * 0.5, 0.50, 1.00
    n_bars = max(2, min(11, int(max(2.0, road_w - 1.2) / pitch)))
    start = -0.5 * (n_bars - 1) * pitch
    n_emitted = 0
    for b_i in range(n_bars):
        off = start + b_i * pitch
        bx_c, bz_c = ccx + nx * off, ccz + nz * off
        if not is_asphalt(sc.fsb, bx_c, bz_c):
            continue
        bar_ok = True
        for s_i in range(2):
            d0 = -half_d + (2.0 * half_d) * s_i / 2
            d1 = -half_d + (2.0 * half_d) * (s_i + 1) / 2
            wc = []
            for dn, dd in ((-bar_w * 0.5, d0), (bar_w * 0.5, d0), (bar_w * 0.5, d1), (-bar_w * 0.5, d1)):
                wx, wz = bx_c + nx * dn + ux * dd, bz_c + nz * dn + uz * dd
                wy = _decal_y(sc, wx, wz)
                if wy is None:
                    bar_ok = False
                    break
                wc.append((wx, wy, wz))
            if not bar_ok:
                break
            p0, p1, p2, p3 = [sc.to_local(*q) for q in wc]
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "RM_ZebraWhiteDE", force_up=True)
        if bar_ok:
            n_emitted += 1
    return n_emitted


def emit_lane_dashes(sc, polyline, rect, dash=3.0, gap=5.0, width=0.14, mat="RM_LaneWhiteDE"):
    x0, x1, z0, z1 = rect
    pts = []
    for i in range(len(polyline) - 1):
        ax, az = polyline[i]
        bx, bz = polyline[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(seg / 0.5)))
        for k in range(n):
            t = k / float(n)
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    pts.append(tuple(polyline[-1]))
    period, hw = dash + gap, width * 0.5
    n_dash = 0
    run_start = run_prev = None
    run_id = -1
    s_acc = 0.0

    def flush(a, b):
        nonlocal n_dash
        if a is None or b is None:
            return
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz)
        if dl < 1.2:
            return
        tx, tz = dx / dl, dz / dl
        nx, nz = -tz, tx
        corners = [
            (a[0] - nx * hw, a[1] - nz * hw), (a[0] + nx * hw, a[1] + nz * hw),
            (b[0] + nx * hw, b[1] + nz * hw), (b[0] - nx * hw, b[1] - nz * hw),
        ]
        if not all(x0 + 0.5 <= qx <= x1 - 0.5 and z0 + 0.5 <= qz <= z1 - 0.5 for qx, qz in corners):
            return
        if not all(is_asphalt(sc.fsb, qx, qz) for qx, qz in corners):
            return
        locs = []
        for qx, qz in corners:
            qy = _decal_y(sc, qx, qz)
            if qy is None:
                return
            locs.append(sc.to_local(qx, qy, qz))
        sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, force_up=True)
        n_dash += 1

    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        ds = math.hypot(bx - ax, bz - az) or 0.001
        s_mid = s_acc + ds * 0.5
        d_id = int(s_mid // period)
        valid = (s_mid % period) < dash
        if valid:
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (x0 + 0.5 <= mx <= x1 - 0.5 and z0 + 0.5 <= mz <= z1 - 0.5) or not is_asphalt(sc.fsb, mx, mz):
                valid = False
        if valid and d_id != run_id:
            flush(run_start, run_prev)
            run_start, run_prev, run_id = (ax, az), (bx, bz), d_id
        elif valid:
            run_prev = (bx, bz)
        else:
            flush(run_start, run_prev)
            run_start = run_prev = None
            run_id = -1
        s_acc += ds
    flush(run_start, run_prev)
    return n_dash


def _safe_curb(sc, pts):
    clean = [(x, z) for (x, z) in pts if _is_clear(sc, x, z, pad=1.4)]
    if len(clean) < 2:
        return
    dense = []
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(seg / 2.2)))
        for k in range(n):
            t = k / float(n)
            dense.append((round(ax + (bx - ax) * t, 2), round(az + (bz - az) * t, 2)))
    dense.append(clean[-1])
    if any(not _is_clear(sc, x, z, pad=1.0) for x, z in dense):
        return
    max_slope = 0.0
    for i in range(len(dense) - 1):
        ax, az = dense[i]
        bx, bz = dense[i + 1]
        ds = max(1.0, math.hypot(bx - ax, bz - az))
        max_slope = max(max_slope, abs(sc.ground_y(bx, bz) - sc.ground_y(ax, az)) / ds)
    if max_slope > 0.030 or max(abs(sc.ground_y(x, z) - sc.ground_y(dense[0][0], dense[0][1])) for x, z in dense) > 1.4:
        return
    try:
        sc.add_curb_ribbon(dense, curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
    except Exception as exc:
        print(f"[KS-056] curb warn: {exc}")


def _add_corridor(sc, polylines):
    for poly in polylines:
        _safe_curb(sc, poly)
        lp = [(x, z) for (x, z) in poly if _is_clear(sc, x, z, pad=1.2)]
        if len(lp) >= 2:
            cum = [0.0]
            for i in range(1, len(lp)):
                cum.append(cum[-1] + math.hypot(lp[i][0] - lp[i - 1][0], lp[i][1] - lp[i - 1][1]))
            total = cum[-1]
            if total < 1.0:
                stations = [lp[0]]
            else:
                n_l = max(1, int(total / 30.0))
                stations = []
                for k in range(n_l + 1):
                    s_t = k * (total / n_l)
                    for i in range(len(lp) - 1):
                        if cum[i] <= s_t <= cum[i + 1] or i == len(lp) - 2:
                            seg = max(1e-6, cum[i + 1] - cum[i])
                            t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                            stations.append((lp[i][0] + (lp[i + 1][0] - lp[i][0]) * t,
                                             lp[i][1] + (lp[i + 1][1] - lp[i][1]) * t))
                            break
            for (sx_, sz_) in stations:
                if _is_clear(sc, sx_, sz_, pad=0.6):
                    add_compact_lamp(sc, sx_, sz_, height=8.2)


def _safe_spot(sc, cx, cz, footprints, pad=1.5, rmax=22.0, bld_margin=2.4):
    for rad in range(1, int(rmax) + 1, 2):
        for deg in range(0, 360, 20):
            a = math.radians(deg)
            wx = cx + rad * math.cos(a)
            wz = cz + rad * math.sin(a)
            if not _is_clear(sc, wx, wz, pad=pad):
                continue
            if any(math.hypot(wx - fx, wz - fz) < fr + bld_margin for fx, fz, fr in footprints):
                continue
            return (round(wx, 2), round(wz, 2))
    return None


def _place_nvv_stop(sc, footprints, pole_xz, shelter=True, yaw=0.0):
    pos = _safe_spot(sc, pole_xz[0], pole_xz[1], footprints, pad=1.25, rmax=14.0, bld_margin=1.6)
    if pos is None:
        return False
    wx, wz = pos
    # Paved boarding slab + granite curb flush with nearest asphalt edge
    try:
        if emit_nvv_boarding_slab(sc, (wx, wz)):
            sc._nvv_slabs = getattr(sc, "_nvv_slabs", 0) + 1
    except Exception as exc:
        print(f"[KS-056] nvv slab warn: {exc}")
    if shelter:
        # place shelter aligned parallel to nearest curb (perpendicular to road normal)
        s_yaw = yaw
        best = None
        for k in range(36):
            ang = math.radians(k * 10.0)
            dx, dz = math.cos(ang), math.sin(ang)
            d = 0.25
            while d <= 6.5:
                if is_asphalt(sc.fsb, pole_xz[0] + dx * d, pole_xz[1] + dz * d):
                    if best is None or d < best[0]:
                        best = (d, dx, dz)
                    break
                d += 0.2
        if best is not None:
            # shelter long axis should be tangent to road = perpendicular to (dx, dz)
            tx, tz = -best[2], best[1]
            s_yaw = math.atan2(tz, tx)
        spos = _safe_spot(sc, pole_xz[0], pole_xz[1], footprints + [(wx, wz, 1.2)], pad=1.65, rmax=18.0, bld_margin=2.6)
        if spos is not None:
            try:
                sc.add_bus_shelter((spos[0], spos[1]), yaw=s_yaw, bays=2, style="de_glass_dark")
                footprints.append((spos[0], spos[1], 2.8))
            except Exception as exc:
                print(f"[KS-056] shelter warn: {exc}")
    pbase = prop_base(sc, wx, wz, 0.30, 0.25, math.degrees(yaw), 0.05)
    add_compact_nvv_pylon(sc, (wx, wz), yaw=yaw, base_y=pbase)
    footprints.append((wx, wz, 1.0))
    return True


def _add_furniture(sc, footprints, items):
    for it in items:
        kind, cx, cz = it[0], it[1], it[2]
        extra = it[3] if len(it) > 3 else {}
        pad = 1.1 if kind in ("recycling", "postbox", "planter") else 0.55
        bm = 1.8 if kind == "recycling" else 1.2
        pos = _safe_spot(sc, cx, cz, footprints, pad=pad, rmax=extra.get("rmax", 16.0), bld_margin=bm)
        if pos is None:
            continue
        wx, wz = pos
        yaw = extra.get("yaw", 0.0)
        try:
            if kind == "bench":
                yb = prop_base(sc, wx, wz, 1.0, 0.40, yaw, 0.07)
                add_compact_bench(sc, wx, wz, yaw, y_base=yb)
            elif kind == "bollard":
                add_compact_bollard(sc, wx, wz, yaw, y_base=prop_base(sc, wx, wz, 0.20, 0.20, 0.0, 0.09))
            elif kind == "planter":
                furniture_de.add_hex_concrete_planter(
                    sc, pos_xz=(wx, wz), yaw=yaw,
                    base_y=prop_base(sc, wx, wz, 0.85, 0.85, 0.0, 0.07), with_shrub=True)
            elif kind == "postbox":
                add_compact_postbox(sc, wx, wz, yaw)
            elif kind == "meter":
                add_compact_meter(sc, wx, wz, yaw)
            elif kind == "recycling":
                add_compact_recycling(sc, wx, wz, yaw)
            elif kind == "sign":
                add_stvo_sign(sc, (wx, wz), yaw, code=extra.get("code", "Z205"))
            elif kind == "lamp":
                add_compact_lamp(sc, wx, wz, height=extra.get("h", 7.6))
            elif kind == "hedge":
                half = extra.get("half", 3.2)
                dense_ok = all(_is_clear(sc, wx - half + 2.0 * half * k / 8.0, wz, pad=1.2) for k in range(9))
                if dense_ok:
                    sc.add_hedge([(wx - half, wz), (wx, wz), (wx + half, wz)], height=extra.get("h", 1.15),
                                 width=extra.get("w", 0.82), style=extra.get("style", "privet_trimmed"),
                                 seed=int(abs(wx + wz)) % 997)
        except Exception as exc:
            print(f"[KS-056] furniture {kind} warn: {exc}")


# Cycle 10: keep tree trunks out of QA camera lenses (avoid giant trunk filling frame edge)
_CAM_TREE_EXCL = [
    (5316.5, -8321.9, 5.2),   # sv_commons_02 (park path view)
    (5413.6, -8153.9, 3.4),   # sv_commons_01 (stream/bridge view)
    (5495.0, -8069.5, 3.0),   # sv_commons_05
    (5465.1, -8057.3, 3.0),   # sv_commons_07
]


def _near_qa_cam(tx, tz, extra=0.0):
    for cx_, cz_, r_ in _CAM_TREE_EXCL:
        if math.hypot(tx - cx_, tz - cz_) < r_ + extra:
            return True
    return False


def _scatter_trees(sc, footprints, count, box, seed, species=("linden", "oak", "linden", "birch"), min_sep=8.5, exclude_pts=()):
    rng = random.Random(seed)
    x0, x1, z0, z1 = box
    placed = list(exclude_pts)
    new_placed = []
    attempts = 0
    while len(new_placed) < count and attempts < count * 45:
        attempts += 1
        tx = rng.uniform(x0 + 3.5, x1 - 3.5)
        tz = rng.uniform(z0 + 3.5, z1 - 3.5)
        if not _is_clear(sc, tx, tz, pad=2.4):
            continue
        if any(math.hypot(tx - fx, tz - fz) < fr + 4.0 for fx, fz, fr in footprints):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        if _near_qa_cam(tx, tz):
            continue
        sp = species[len(new_placed) % len(species)]
        sc.add_tree((tx, tz), species=sp, scale=round(rng.uniform(0.82, 1.12), 2),
                    yaw_deg=round(rng.uniform(0.0, 360.0), 1))
        placed.append((tx, tz))
        new_placed.append((tx, tz))
    return new_placed


# ---------------------------------------------------------------------------
# Doellbach stream, bank ribbons, park footpath, timber footbridge
# ---------------------------------------------------------------------------
def _clip_polyline(poly, rect, inset=0.8):
    x0, x1, z0, z1 = rect
    runs, cur = [], []
    for i in range(len(poly) - 1):
        ax, az = poly[i]
        bx, bz = poly[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(seg / 1.4)))
        for k in range(n):
            t = k / float(n)
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            if x0 + inset <= px <= x1 - inset and z0 + inset <= pz <= z1 - inset:
                cur.append((px, pz))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def build_doellbach(sc, block_key, footprints, footbridge=True):
    sc.mat_bank.register_solid_mat("KS056BankStoneDE", (0.25, 0.24, 0.20), roughness=0.90, metallic=0.0, spec=0.14)
    rect = BLOCKS[block_key]["rect"]
    x0r, x1r, z0r, z1r = rect
    runs = _clip_polyline(DOELLBACH, rect, inset=1.0)
    hw_water, hw_bed, hw_in, hw_bank = 1.25, 2.00, 2.14, 2.50
    n_seg = 0
    path_pts = []
    for run in runs:
        # resample run to ~1.6m spacing for smooth curves
        dense = []
        for i in range(len(run) - 1):
            ax, az = run[i]
            bx, bz = run[i + 1]
            seg = math.hypot(bx - ax, bz - az)
            n = max(1, int(math.ceil(seg / 1.6)))
            for k in range(n):
                t = k / float(n)
                dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
        dense.append(run[-1])
        if len(dense) < 2:
            continue
        # station frames + smoothed elevations
        st = []
        for i, (px, pz) in enumerate(dense):
            if i == 0:
                tx, tz = dense[1][0] - px, dense[1][1] - pz
            elif i == len(dense) - 1:
                tx, tz = px - dense[-2][0], pz - dense[-2][1]
            else:
                tx, tz = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
            tl = math.hypot(tx, tz) or 1.0
            tx, tz = tx / tl, tz / tl
            nx, nz = -tz, tx
            # cross-section max ground so the dark creek channel + raised coped banks stay visible
            gy = float(sc.ground_y(px, pz))
            for off_c in (-hw_bank, -1.25, 0.0, 1.25, hw_bank):
                try:
                    gy = max(gy, float(sc.ground_y(px + nx * off_c, pz + nz * off_c)))
                except Exception:
                    pass
            st.append([px, pz, nx, nz, gy])
        # smooth centerline elevation (4 passes of 1-2-1 + clamp grade)
        for _ in range(4):
            ys = [s[4] for s in st]
            for i in range(1, len(st) - 1):
                st[i][4] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
        # Cycle 9: embank the channel +0.32 m above smoothed terrain so the water ribbon,
        # pebble bed and coped stone banks read clearly above the finer FSB ground mesh
        for s_ in st:
            s_[4] += 0.32
        for i in range(len(st) - 1):
            pa, pb = st[i], st[i + 1]
            ds = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
            if ds < 0.05:
                continue
            # verify whole cross-section off asphalt & inside rect
            chk_pts = []
            for side in (-1.0, 0.0, 1.0):
                for off in (hw_bed, hw_bank, hw_bank + 0.36):
                    chk_pts.append((pa[0] + pa[2] * off * side, pa[1] + pa[3] * off * side))
                    chk_pts.append((pb[0] + pb[2] * off * side, pb[1] + pb[3] * off * side))
            bad = False
            for qx, qz in chk_pts:
                if not (x0r + 0.5 <= qx <= x1r - 0.5 and z0r + 0.5 <= qz <= z1r - 0.5) or is_asphalt(sc.fsb, qx, qz):
                    bad = True
                    break
            if bad:
                continue
            ya_c, yb_c = pa[4], pb[4]
            # y_c = top of stone coping bank; water sits 5 cm below coping, pebble bed 9 cm below
            def q_strip(off_a, off_b, ya, yb, mat, uv_s=0.8, force_up=True, dbl=False):
                ca = [(pa[0] + pa[2] * off_a, ya, pa[1] + pa[3] * off_a), (pa[0] + pa[2] * off_b, ya, pa[1] + pa[3] * off_b)]
                cb = [(pb[0] + pb[2] * off_a, yb, pb[1] + pb[3] * off_a), (pb[0] + pb[2] * off_b, yb, pb[1] + pb[3] * off_b)]
                p0 = sc.to_local(*ca[0])
                p1 = sc.to_local(*ca[1])
                p2 = sc.to_local(*cb[1])
                p3 = sc.to_local(*cb[0])
                sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_s, smooth=True, force_up=force_up)
                if dbl:
                    sc.mesh.add_quad_auto_uv(p3, p2, p1, p0, mat, uv_scale=uv_s, smooth=True, force_up=False)

            # pebble / gravel creek bed (slightly wider than water)
            q_strip(-hw_bed, hw_bed, ya_c - 0.075, yb_c - 0.075, "KS056CreekBedDE", 0.6)
            # subtle dark weathered water ribbon, sits above bed & below coping
            q_strip(-hw_water, hw_water, ya_c - 0.045, yb_c - 0.045, "KS056DarkCreekWaterDE", 0.5)
            # both sides: sloped inner bank face, horizontal stone coping, outer buried skirt
            for side in (1.0, -1.0):
                o_in = side * hw_bed
                o_cp0 = side * hw_in
                o_cp1 = side * hw_bank
                o_out = side * (hw_bank + 0.38)
                # sloped inner stone bank face from bed edge up to coping level
                qa0 = sc.to_local(pa[0] + pa[2] * o_in, ya_c - 0.075, pa[1] + pa[3] * o_in)
                qa1 = sc.to_local(pb[0] + pb[2] * o_in, yb_c - 0.075, pb[1] + pb[3] * o_in)
                qb0 = sc.to_local(pa[0] + pa[2] * o_cp0, ya_c + 0.035, pa[1] + pa[3] * o_cp0)
                qb1 = sc.to_local(pb[0] + pb[2] * o_cp0, yb_c + 0.035, pb[1] + pb[3] * o_cp0)
                _emit_oriented_quad(sc, (pa[0] + pa[2] * o_in, ya_c - 0.075, pa[1] + pa[3] * o_in),
                                    (pb[0] + pb[2] * o_in, yb_c - 0.075, pb[1] + pb[3] * o_in),
                                    (pb[0] + pb[2] * o_cp0, yb_c + 0.035, pb[1] + pb[3] * o_cp0),
                                    (pa[0] + pa[2] * o_cp0, ya_c + 0.035, pa[1] + pa[3] * o_cp0),
                                    "KS056BankStoneDE", -side * pa[2] * 0.4, 0.9, -side * pa[3] * 0.4, uv_scale=0.8, smooth=True)
                # horizontal stone coping slab
                c0a = sc.to_local(pa[0] + pa[2] * o_cp0, ya_c + 0.045, pa[1] + pa[3] * o_cp0)
                c1a = sc.to_local(pa[0] + pa[2] * o_cp1, ya_c + 0.045, pa[1] + pa[3] * o_cp1)
                c0b = sc.to_local(pb[0] + pb[2] * o_cp0, yb_c + 0.045, pb[1] + pb[3] * o_cp0)
                c1b = sc.to_local(pb[0] + pb[2] * o_cp1, yb_c + 0.045, pb[1] + pb[3] * o_cp1)
                sc.mesh.add_quad_auto_uv(c0a, c1a, c1b, c0b, "KS056BankCopingDE", uv_scale=1.0, smooth=True, force_up=True)
                # outer vertical stone skirt buried in terrain (single outward face)
                oa = sc.to_local(pa[0] + pa[2] * o_out, ya_c + 0.04, pa[1] + pa[3] * o_out)
                ob = sc.to_local(pb[0] + pb[2] * o_out, yb_c + 0.04, pb[1] + pb[3] * o_out)
                oab = sc.to_local(pa[0] + pa[2] * o_out, ya_c - 1.05, pa[1] + pa[3] * o_out)
                obb = sc.to_local(pb[0] + pb[2] * o_out, yb_c - 1.05, pb[1] + pb[3] * o_out)
                _emit_oriented_quad(sc, (pa[0] + pa[2] * o_out, ya_c - 1.05, pa[1] + pa[3] * o_out),
                                    (pb[0] + pb[2] * o_out, yb_c - 1.05, pb[1] + pb[3] * o_out),
                                    (pb[0] + pb[2] * o_out, yb_c + 0.04, pb[1] + pb[3] * o_out),
                                    (pa[0] + pa[2] * o_out, ya_c + 0.04, pa[1] + pa[3] * o_out),
                                    "KS056BankStoneDE", side * pa[2], 0.0, side * pa[3], uv_scale=0.8, smooth=True)
                _emit_oriented_quad(sc, (pa[0] + pa[2] * o_cp1, ya_c + 0.045, pa[1] + pa[3] * o_cp1),
                                    (pb[0] + pb[2] * o_cp1, yb_c + 0.045, pb[1] + pb[3] * o_cp1),
                                    (pb[0] + pb[2] * o_out, yb_c + 0.04, pb[1] + pb[3] * o_out),
                                    (pa[0] + pa[2] * o_out, ya_c + 0.04, pa[1] + pa[3] * o_out),
                                    "KS056BankCopingDE", 0.0, 1.0, 0.0, uv_scale=1.0, smooth=True)
                # Cycle 4: grassy riparian verge strip just outside the stone coping (clear of asphalt)
                o_v0 = side * o_out
                o_v1 = side * (hw_bank + 1.35)
                if (not is_asphalt(sc.fsb, pa[0] + pa[2] * o_v1, pa[1] + pa[3] * o_v1)
                        and not is_asphalt(sc.fsb, pb[0] + pb[2] * o_v1, pb[1] + pb[3] * o_v1)):
                    gva = float(sc.ground_y(pa[0] + pa[2] * o_v1, pa[1] + pa[3] * o_v1)) + 0.05
                    gvb = float(sc.ground_y(pb[0] + pb[2] * o_v1, pb[1] + pb[3] * o_v1)) + 0.05
                    gva = min(gva, ya_c + 0.040)
                    gvb = min(gvb, yb_c + 0.040)
                    _emit_oriented_quad(sc, (pa[0] + pa[2] * o_v0, ya_c + 0.048, pa[1] + pa[3] * o_v0),
                                        (pb[0] + pb[2] * o_v0, yb_c + 0.048, pb[1] + pb[3] * o_v0),
                                        (pb[0] + pb[2] * o_v1, gvb, pb[1] + pb[3] * o_v1),
                                        (pa[0] + pa[2] * o_v1, gva, pa[1] + pa[3] * o_v1),
                                        "KS056GrassVergeDE", 0.0, 1.0, 0.0, uv_scale=0.9, smooth=True)
            n_seg += 1

    # Cycle 5/6: low stone weir + stepping stones + foam strip for water legibility
    if len(st) >= 12:
        if block_key == "nw":
            # Cycle 9: first weir just upstream (ahead) of the relocated footbridge in the
            # sv_commons_01 camera sightline, second mid-stream
            tgt = (5421.0, -8175.0)
            best_d, best_pi = 1e9, -1
            for pi_ in range(2, len(st) - 3):
                dd_ = math.hypot(st[pi_][0] - tgt[0], st[pi_][1] - tgt[1])
                if dd_ < best_d:
                    best_d, best_pi = dd_, pi_
            weir_picks = [best_pi if best_pi >= 0 else int(len(st) * 0.24), int(len(st) * 0.74)]
        else:
            weir_picks = [int(len(st) * 0.24), int(len(st) * 0.74)]
        for wi, pi in enumerate(weir_picks):
            if pi < 2 or pi >= len(st) - 3:
                continue
            pa, pb = st[pi], st[pi + 1]
            wx_, wz_ = pa[0], pa[1]
            nx_, nz_ = pa[2], pa[3]
            tx_, tz_ = pb[0] - pa[0], pb[1] - pa[1]
            tl_ = math.hypot(tx_, tz_) or 1.0
            tx_, tz_ = tx_ / tl_, tz_ / tl_
            ya_ = pa[4]
            # clearance guard: weir + stones footprint must be inside rect and off asphalt
            bad_w = False
            for os_ in (-2.6, 0.0, 2.6):
                for ot_ in (-2.2, 0.0, 2.2):
                    qx_, qz_ = wx_ + nx_ * os_ + tx_ * ot_, wz_ + nz_ * os_ + tz_ * ot_
                    if not (x0r + 0.5 <= qx_ <= x1r - 0.5 and z0r + 0.5 <= qz_ <= z1r - 0.5) or is_asphalt(sc.fsb, qx_, qz_):
                        bad_w = True
                        break
                if bad_w:
                    break
            if bad_w:
                continue
            # transverse stone weir sill across channel (pale stone band, 0.14 m above water)
            w_half = hw_bank - 0.10
            w_t = 0.42
            y_top = ya_ + 0.075
            y_bot = ya_ - 0.14
            c_w = [(wx_ - nx_ * w_half - tx_ * w_t, wz_ - nz_ * w_half - tz_ * w_t),
                   (wx_ + nx_ * w_half - tx_ * w_t, wz_ + nz_ * w_half - tz_ * w_t),
                   (wx_ + nx_ * w_half + tx_ * w_t, wz_ + nz_ * w_half + tz_ * w_t),
                   (wx_ - nx_ * w_half + tx_ * w_t, wz_ - nz_ * w_half + tz_ * w_t)]
            sc.mesh.add_quad_auto_uv(sc.to_local(c_w[0][0], y_top, c_w[0][1]), sc.to_local(c_w[1][0], y_top, c_w[1][1]),
                                     sc.to_local(c_w[2][0], y_top, c_w[2][1]), sc.to_local(c_w[3][0], y_top, c_w[3][1]),
                                     "KS056BankCopingDE", uv_scale=1.0, smooth=False, force_up=True)
            for s_i in (-1.0, 1.0):  # upstream / downstream vertical faces
                fa_ = (c_w[0], c_w[1]) if s_i < 0 else (c_w[3], c_w[2])
                _emit_oriented_quad(sc, (fa_[0][0], y_bot, fa_[0][1]), (fa_[1][0], y_bot, fa_[1][1]),
                                    (fa_[1][0], y_top, fa_[1][1]), (fa_[0][0], y_top, fa_[0][1]),
                                    "KS056BankStoneDE", tx_ * s_i, 0.0, tz_ * s_i, uv_scale=0.9, smooth=False)
            # pale foam strip immediately downstream of the weir
            y_fo = ya_ - 0.040
            for (t0_, t1_) in ((w_t + 0.02, w_t + 0.52), (-w_t - 0.02, -w_t - 0.52)):
                f4 = [(wx_ - nx_ * hw_water * 0.86 + tx_ * t0_, wz_ - nz_ * hw_water * 0.86 + tz_ * t0_),
                      (wx_ + nx_ * hw_water * 0.86 + tx_ * t0_, wz_ + nz_ * hw_water * 0.86 + tz_ * t0_),
                      (wx_ + nx_ * hw_water * 0.86 + tx_ * t1_, wz_ + nz_ * hw_water * 0.86 + tz_ * t1_),
                      (wx_ - nx_ * hw_water * 0.86 + tx_ * t1_, wz_ - nz_ * hw_water * 0.86 + tz_ * t1_)]
                sc.mesh.add_quad_auto_uv(sc.to_local(f4[0][0], y_fo, f4[0][1]), sc.to_local(f4[1][0], y_fo, f4[1][1]),
                                         sc.to_local(f4[2][0], y_fo, f4[2][1]), sc.to_local(f4[3][0], y_fo, f4[3][1]),
                                         "KS056WeirFoamDE", uv_scale=1.0, smooth=False, force_up=True)
            # stepping stones across the water just beside the weir
            for k_s, off_n in enumerate((-1.05, -0.35, 0.35, 1.05)):
                scx_ = wx_ + nx_ * off_n + tx_ * (-0.95 if (k_s % 2 == 0) else 0.95)
                scz_ = wz_ + nz_ * off_n + tz_ * (-0.95 if (k_s % 2 == 0) else 0.95)
                _add_obox(sc, scx_, 0.5 * ((ya_ - 0.12) + (ya_ + 0.085)), scz_, 0.58, 0.58,
                          0.205, math.degrees(math.atan2(tz_, tx_)) + 45.0 * (k_s % 2), "KS056BankCopingDE")

    # Park footpath along west bank (offset -3.35m) in nw block, plus park benches & lamps + footbridge
    if block_key == "nw":
        runs_p = _clip_polyline(DOELLBACH, rect, inset=2.0)
        path_nodes = []
        for run in runs_p:
            pst = []
            for i, (px, pz) in enumerate(run):
                if i == 0:
                    tx, tz = run[1][0] - px, run[1][1] - pz
                elif i == len(run) - 1:
                    tx, tz = px - run[-2][0], pz - run[-2][1]
                else:
                    tx, tz = run[i + 1][0] - run[i - 1][0], run[i + 1][1] - run[i - 1][1]
                tl = math.hypot(tx, tz) or 1.0
                tx, tz = tx / tl, tz / tl
                nx, nz = -tz, tx
                off = -3.35
                qx, qz = px + nx * off, pz + nz * off
                if _is_clear(sc, qx, qz, pad=0.45) and all(math.hypot(qx - p[0], qz - p[1]) > 1.9 for p in pst):
                    pst.append((qx, qz, nx, nz))
            hwp = 0.72
            for i in range(len(pst) - 1):
                a, b = pst[i], pst[i + 1]
                if math.hypot(a[0] - b[0], a[1] - b[1]) > 5.0:
                    continue
                c4 = [(a[0] + a[2] * hwp, a[1] + a[3] * hwp), (a[0] - a[2] * hwp, a[1] - a[3] * hwp),
                      (b[0] - b[2] * hwp, b[1] - b[3] * hwp), (b[0] + b[2] * hwp, b[1] + b[3] * hwp)]
                if any(is_asphalt(sc.fsb, qx, qz) for qx, qz in c4):
                    continue
                ya = max(float(sc.ground_y(a[0], a[1])), float(sc.ground_y(b[0], b[1]))) + 0.050
                yb2 = ya
                pl = [sc.to_local(q[0], ya, q[1]) for q in c4]
                sc.mesh.add_quad_auto_uv(pl[0], pl[1], pl[2], pl[3], "cobble_cool_de", uv_scale=0.9, smooth=False, force_up=True)
                path_nodes.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), a[2], a[3]))
            if not path_nodes:
                n0 = pst[0] if pst else (0, 0, 0, 1)
                path_nodes.append((0.5 * (run[0][0] + run[1][0]), 0.5 * (run[0][1] + run[1][1]), 0, 1))
        # benches & lamps spaced along path (clear of asphalt/buildings)
        if len(path_nodes) >= 3:
            for bi, frac in enumerate((0.22, 0.52, 0.82)):
                idx_b = min(len(path_nodes) - 1, int(frac * (len(path_nodes) - 1)))
                nx_, nz_ = path_nodes[idx_b][2], path_nodes[idx_b][3]
                bx = path_nodes[idx_b][0] - nx_ * 1.55
                bz = path_nodes[idx_b][1] - nz_ * 1.55
                if _is_clear(sc, bx, bz, pad=0.5):
                    byaw = math.degrees(math.atan2(-nx_, -nz_))
                    yb_ = prop_base(sc, bx, bz, 0.95, 0.35, byaw, 0.07)
                    add_compact_bench(sc, bx, bz, byaw, y_base=yb_)
            for li_, frac in enumerate((0.36, 0.70)):
                idx_l = min(len(path_nodes) - 1, int(frac * (len(path_nodes) - 1)))
                nx_, nz_ = path_nodes[idx_l][2], path_nodes[idx_l][3]
                lx = path_nodes[idx_l][0] + nx_ * 1.45
                lz = path_nodes[idx_l][1] + nz_ * 1.45
                if _is_clear(sc, lx, lz, pad=0.45):
                    add_compact_lamp(sc, lx, lz, height=5.6)
            path_pts = path_nodes
        else:
            path_pts = path_nodes
        if footbridge:
            build_doellbach_footbridge(sc, (5418.5, -8169.0), (0.398, -0.918), footprints)
    print(f"[KS-056] {block_key} doellbach segs={n_seg}")
    return True


def build_doellbach_footbridge(sc, ctr, perp, footprints):
    """Grounded timber-deck footbridge w/ stone abutments, dark-green steel girders,
    plank deck strips, double handrails + posts and approach ramps."""
    cx, cz = ctr
    px, pz = perp
    pl_ = math.hypot(px, pz) or 1.0
    px, pz = px / pl_, pz / pl_
    dx, dz = -pz, px
    span = 13.2
    width = 3.05
    e0 = (cx - dx * span * 0.5, cz - dz * span * 0.5)
    e1 = (cx + dx * span * 0.5, cz + dz * span * 0.5)
    if is_asphalt(sc.fsb, e0[0], e0[1]) or is_asphalt(sc.fsb, e1[0], e1[1]):
        return False
    g_end0 = float(sc.ground_y(e0[0], e0[1]))
    g_end1 = float(sc.ground_y(e1[0], e1[1]))
    g_ctr = float(sc.ground_y(cx, cz))
    deck_y = max(g_end0, g_end1, g_ctr + 1.25) + 0.30
    yaw_d = math.degrees(math.atan2(dz, dx))
    n_planks = 9
    for s_i in range(n_planks):
        d0 = -span * 0.5 + span * s_i / n_planks
        d1 = -span * 0.5 + span * (s_i + 1) / n_planks
        ax_, az_ = cx + dx * d0, cz + dz * d0
        bx_, bz_ = cx + dx * d1, cz + dz * d1
        c4 = [(ax_ - px * width * 0.5, az_ - pz * width * 0.5), (ax_ + px * width * 0.5, az_ + pz * width * 0.5),
              (bx_ + px * width * 0.5, bz_ + pz * width * 0.5), (bx_ - px * width * 0.5, bz_ - pz * width * 0.5)]
        p_ = [sc.to_local(q[0], deck_y, q[1]) for q in c4]
        sc.mesh.add_quad_auto_uv(p_[0], p_[1], p_[2], p_[3], "KS056BridgeTimberDE", uv_scale=1.2, smooth=False, force_up=True)
        # underside slab (steel)
        pb = [sc.to_local(q[0], deck_y - 0.18, q[1]) for q in c4]
        sc.mesh.add_quad_auto_uv(pb[0], pb[1], pb[2], pb[3], "KS056BridgeSteelDE", uv_scale=1.4, smooth=False)
        # cross-plank grooves (thin dark strips every bay edge)
        if s_i % 2 == 0:
            add_wquad(sc, [(ax_ - px * (width * 0.5 - 0.02), deck_y + 0.004, az_ - pz * (width * 0.5 - 0.02)),
                           (ax_ + px * (width * 0.5 - 0.02), deck_y + 0.004, az_ + pz * (width * 0.5 - 0.02)),
                           (ax_ + px * (width * 0.5 - 0.02) + dx * 0.06, deck_y + 0.004, az_ + pz * (width * 0.5 - 0.02) + dz * 0.06),
                           (ax_ - px * (width * 0.5 - 0.02) + dx * 0.06, deck_y + 0.004, az_ - pz * (width * 0.5 - 0.02) + dz * 0.06)],
                      "KS056BridgeSteelDE", uv_scale=1.5, force_up=True)
        # outer steel I-girders both sides (depth 0.62m)
        for side in (1.0, -1.0):
            ga = (ax_ + px * side * (width * 0.5 + 0.12), az_ + pz * side * (width * 0.5 + 0.12))
            gb = (bx_ + px * side * (width * 0.5 + 0.12), bz_ + pz * side * (width * 0.5 + 0.12))
            add_wquad(sc, [(ga[0], deck_y - 0.62, ga[1]), (gb[0], deck_y - 0.62, gb[1]),
                           (gb[0], deck_y + 0.02, gb[1]), (ga[0], deck_y + 0.02, ga[1])], "KS056BridgeSteelDE", uv_scale=1.5)
            add_wquad(sc, [(gb[0], deck_y - 0.62, gb[1]), (ga[0], deck_y - 0.62, ga[1]),
                           (ga[0], deck_y + 0.02, ga[1]), (gb[0], deck_y + 0.02, gb[1])], "KS056BridgeSteelDE", uv_scale=1.5)
            # top flange strip
            add_wquad(sc, [(ga[0] - px * side * 0.06, deck_y + 0.035, ga[1] - pz * side * 0.06),
                           (gb[0] - px * side * 0.06, deck_y + 0.035, gb[1] - pz * side * 0.06),
                           (gb[0] + px * side * 0.05, deck_y + 0.035, gb[1] + pz * side * 0.05),
                           (ga[0] + px * side * 0.05, deck_y + 0.035, ga[1] + pz * side * 0.05)],
                      "KS056BridgeSteelDE", uv_scale=1.5, force_up=True)
    # abutments + approach ramps at both ends
    for (ex, ez, gy_e, sgn) in ((e0[0], e0[1], g_end0, -1.0), (e1[0], e1[1], g_end1, 1.0)):
        acx, acz = ex + dx * sgn * 0.55, ez + dz * sgn * 0.55
        _add_obox(sc, acx, 0.5 * ((gy_e - 1.0) + (deck_y - 0.12)), acz, 2.6, width + 0.8,
                  (deck_y - 0.10) - (gy_e - 1.0), yaw_d, "stone_wall_de")
        add_wbox(sc, acx - 0.9, acx + 0.9, acz - 0.9, acz + 0.9, gy_e - 0.5, deck_y - 0.16, "concrete_conc", uv_scale=1.5) if abs(dx) > abs(dz) else None
        # sloped timber/stone ramp from ground to deck
        rx, rz = ex + dx * sgn * 2.25, ez + dz * sgn * 2.25
        ramp_y = 0.5 * (gy_e + deck_y)
        _add_obox(sc, rx, ramp_y - 0.12, rz, 2.9, width - 0.1, 0.16, yaw_d, "KS056BridgeTimberDE")
        _add_obox(sc, rx, ramp_y - 0.32, rz, 2.9, width - 0.2, 0.22, yaw_d, "concrete_conc")
    # handrails: posts + top/mid rails + end newels
    rail_h = 1.06
    n_posts = 6
    for side in (1.0, -1.0):
        off = side * (width * 0.5 + 0.10)
        prev = None
        for k in range(n_posts):
            d = -span * 0.5 + span * k / (n_posts - 1)
            qx, qz = cx + dx * d + px * off, cz + dz * d + pz * off
            ph = rail_h + (0.16 if k in (0, n_posts - 1) else 0.0)
            _add_obox(sc, qx, deck_y + ph * 0.5, qz, 0.105, 0.105, ph, yaw_d, "KS056BridgeSteelDE")
            if k in (0, n_posts - 1):
                _add_obox(sc, qx, deck_y + ph + 0.04, qz, 0.16, 0.16, 0.07, yaw_d, "KS056BridgeSteelDE")
            if prev is not None:
                mx, mz = 0.5 * (qx + prev[0]), 0.5 * (qz + prev[1])
                segl = math.hypot(qx - prev[0], qz - prev[1])
                ya_ = math.degrees(math.atan2(qz - prev[1], qx - prev[0]))
                _add_obox(sc, mx, deck_y + rail_h, mz, segl, 0.085, 0.085, ya_, "KS056BridgeSteelDE")
                _add_obox(sc, mx, deck_y + rail_h * 0.52, mz, segl, 0.050, 0.050, ya_, "KS056BridgeSteelDE")
                _add_obox(sc, mx, deck_y + 0.14, mz, segl, 0.045, 0.045, ya_, "KS056BridgeSteelDE")
            prev = (qx, qz)
    # low bollards at ramp approach ends
    for (ex, ez, sgn) in ((e0[0], e0[1], -1.0), (e1[0], e1[1], 1.0)):
        for sd in (-1.0, 1.0):
            bx = ex + dx * sgn * 3.6 + px * sd * (width * 0.5 - 0.15)
            bz = ez + dz * sgn * 3.6 + pz * sd * (width * 0.5 - 0.15)
            if _is_clear(sc, bx, bz, pad=0.3):
                add_compact_bollard(sc, bx, bz, 0.0, y_base=prop_base(sc, bx, bz, 0.15, 0.15, 0.0, 0.08))
    footprints.append((cx, cz, 4.6))
    sc.register_collision_box("doellbach_footbridge", "bridge", cx, cz, span, width + 0.4, yaw_d,
                              deck_y - 1.1, 1.45)
    return True


# ---------------------------------------------------------------------------
# Block configuration & generic helpers used by bespoke builders
# ---------------------------------------------------------------------------
BLOCKS = {
    "ne": {"id": "ks056_ne_henschel", "name": "KS-056 NE Henschel Werke", "rect": (5500.0, 5800.0, -8080.0, -7900.0),
           "anchor": (5650.0, -7995.0), "radius": 270.0, "light_default": False, "vert_cap": 15000},
    "se_mid": {"id": "ks056_se_mid", "name": "KS-056 SE Mid MVZ & Baptistengemeinde", "rect": (5500.0, 5800.0, -8430.0, -8080.0),
               "anchor": (5650.0, -8255.0), "radius": 290.0, "light_default": False, "vert_cap": 17000},
    "se_south": {"id": "ks056_se_south", "name": "KS-056 SE South Klinik & Treysaer Str", "rect": (5500.0, 5800.0, -8700.0, -8430.0),
                 "anchor": (5650.0, -8565.0), "radius": 290.0, "light_default": False, "vert_cap": 16000},
    "sw_joseph": {"id": "ks056_sw_joseph", "name": "KS-056 SW St. Joseph Kirche", "rect": (5200.0, 5500.0, -8700.0, -8480.0),
                  "anchor": (5350.0, -8590.0), "radius": 280.0, "light_default": False, "vert_cap": 14000},
    "w_mid": {"id": "ks056_w_mid", "name": "KS-056 W Mid Marienkrankenhaus & Bunker", "rect": (5200.0, 5500.0, -8480.0, -8200.0),
              "anchor": (5350.0, -8340.0), "radius": 280.0, "light_default": False, "vert_cap": 16000},
    "nw": {"id": "ks056_nw", "name": "KS-056 NW Rothenditmold Altbau & R05", "rect": (5200.0, 5500.0, -8200.0, -7900.0),
           "anchor": (5350.0, -8050.0), "radius": 300.0, "light_default": True, "vert_cap": 9000},
}


def _pick_street_face(sc, bh):
    faces = [(k, bh.faces[k], bh.faces[k]["L"]) for k in bh.faces if str(k).isdigit()]
    faces.sort(key=lambda t: -t[2])
    longest_fk = faces[0][0] if faces else None

    def _dist(px, pz):
        best = 1e9
        for cl_ in _STREET_PTS:
            for qx, qz in cl_:
                d = (px - qx) ** 2 + (pz - qz) ** 2
                if d < best:
                    best = d
        return best

    street_fk = longest_fk
    best_d = 1e9
    for fk, fr, L in faces:
        if L < 4.5:
            continue
        ox_ = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 2.2
        oz_ = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 2.2
        d_ = _dist(ox_, oz_)
        if d_ < best_d:
            best_d, street_fk = d_, fk
    if best_d > 48.0 * 48.0:
        street_fk = longest_fk
    return street_fk, longest_fk, faces


def _reg_scene_mats(sc):
    mb = sc.mat_bank
    specs = [
        ("RM_ZebraWhiteDE", (0.74, 0.74, 0.70), 0.72, 0.0, 0.22),
        ("RM_LaneWhiteDE", (0.72, 0.72, 0.68), 0.74, 0.0, 0.20),
        ("TactileYellowStripDE", (0.62, 0.38, 0.03), 0.70, 0.0, 0.24),
        ("FacadeTrimLightDE", (0.54, 0.49, 0.41), 0.82, 0.0, 0.20),
        ("FacadeRevealDarkDE", (0.06, 0.055, 0.05), 0.86, 0.0, 0.14),
        ("BalconySlabDE", (0.36, 0.34, 0.31), 0.84, 0.0, 0.18),
        ("BalconyRailDE", (0.035, 0.037, 0.04), 0.55, 0.0, 0.32),
        ("SignalHousingDE", (0.012, 0.014, 0.014), 0.62, 0.0, 0.30),
        ("SignalRedDE", (0.55, 0.015, 0.012), 0.32, 0.0, 0.55),
        ("SignalAmberDE", (0.60, 0.24, 0.01), 0.32, 0.0, 0.55),
        ("SignalGreenDE", (0.02, 0.42, 0.09), 0.32, 0.0, 0.55),
        ("RetailAwningRedDE", (0.32, 0.025, 0.022), 0.76, 0.0, 0.18),
        ("RetailAwningBlueDE", (0.015, 0.08, 0.26), 0.76, 0.0, 0.18),
        ("RetailAwningYellowDE", (0.68, 0.42, 0.015), 0.76, 0.0, 0.18),
        ("RetailAwningGreenDE", (0.03, 0.22, 0.07), 0.76, 0.0, 0.18),
        ("KS056WoodBenchDE", (0.16, 0.085, 0.04), 0.80, 0.0, 0.16),
        ("KS056BrickTrimDE", (0.58, 0.40, 0.28), 0.82, 0.0, 0.20),
        ("KS056BrickDarkDE", (0.24, 0.08, 0.055), 0.88, 0.0, 0.14),
        ("KS056BridgeSteelDE", (0.085, 0.135, 0.115), 0.48, 0.0, 0.34),
        ("KS056BridgeTimberDE", (0.34, 0.20, 0.10), 0.78, 0.0, 0.16),
        ("KS056NorthlightGlassDE", (0.42, 0.56, 0.68), 0.18, 0.30, 0.60),
        ("KS056CreekBedDE", (0.105, 0.090, 0.065), 0.92, 0.0, 0.12),
        ("KS056BankCopingDE", (0.42, 0.40, 0.33), 0.86, 0.0, 0.18),
        ("KS056DarkCreekWaterDE", (0.050, 0.125, 0.130), 0.07, 0.0, 0.72),
        ("KS056WeirFoamDE", (0.56, 0.63, 0.63), 0.38, 0.0, 0.34),
        ("KS056GrassVergeDE", (0.14, 0.24, 0.075), 0.94, 0.0, 0.10),
        ("KS056HospitalCoreDE", (0.44, 0.50, 0.54), 0.52, 0.15, 0.34),
        ("KS056HospParapetDE", (0.62, 0.60, 0.55), 0.84, 0.0, 0.18),
        ("KS056TimberPitDE", (0.12, 0.075, 0.04), 0.88, 0.0, 0.14),
        ("KS056AptBlueGreyDE", (0.27, 0.33, 0.40), 0.84, 0.0, 0.20),
        ("KS056KioskWallDE", (0.25, 0.30, 0.37), 0.84, 0.0, 0.20),
        ("KS056ClinicRedDE", (0.62, 0.03, 0.03), 0.40, 0.0, 0.44),
        ("KS056ChurchGold", (0.58, 0.36, 0.04), 0.35, 0.0, 0.40),
        ("KS056ChurchSandstone", (0.34, 0.155, 0.090), 0.86, 0.0, 0.20),
        ("KS056ChurchStoneLight", (0.52, 0.35, 0.21), 0.84, 0.0, 0.22),
        ("KS056ChurchPlinthLight", (0.58, 0.48, 0.36), 0.86, 0.0, 0.18),
        ("KS056ChurchSlateRoof", (0.028, 0.032, 0.048), 0.72, 0.0, 0.26),
        ("KS056ChurchTraceryDark", (0.014, 0.016, 0.022), 0.60, 0.0, 0.30),
        ("KS056SpireCopper", (0.06, 0.15, 0.10), 0.55, 0.0, 0.34),
        ("KS056ChurchTrim", (0.05, 0.034, 0.026), 0.72, 0.0, 0.24),
        ("KS056ChurchyardCobble", (0.17, 0.145, 0.115), 0.88, 0.0, 0.16),
        ("KS056WroughtIronDE", (0.04, 0.042, 0.048), 0.52, 0.55, 0.34),
    ]
    for name, rgb, rough, metal, spec in specs:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)


# --- Per-block bespoke orchestration (Cycle 3) -----------------------------
def build_block_ne(sc, blds, lod2_info, footprints):
    # 1) R10 main hall: clipped exact 4-pt footprint w/ corrugated sawtooth roof, chimney, museum gable portal
    #    + large Wolfhager-facing TECH MUSEUM KASSEL wall sign & stepped brick parapet gable on v+ face
    r10 = [(5538.0, -7968.7), (5572.1, -7963.4), (5563.8, -7900.6), (5528.6, -7900.6)]
    build_henschel_hall(sc, r10, h_top=18.18, sawtooth=True, chimney=True, portal_face="south",
                        sign_mat="KS056Sign_MUSEUM_Fascia", name="r10", idx=1, tooth_rise=2.6,
                        roof_variant="brown", stepped_v="v+",
                        wall_signs=[{"side": "v+", "mat": "KS056Sign_MUSEUM_Wall", "w": 18.0, "h": 3.4, "u_frac": 0.50,
                                     "y_off": 13.1},
                                    {"side": "v+", "mat": "KS056Sign_HENSCHEL_Fascia", "w": 11.0, "h": 2.0, "u_frac": 0.22,
                                     "y_off": 8.6},
                                    {"side": "v+", "mat": "KS056Sign_MUSEUM_Fascia", "w": 9.5, "h": 2.0, "u_frac": 0.80,
                                     "y_off": 8.6}],
                        # Cycle 5/6/8: big rooftop TECH MUSEUM lettering visible from 45deg overview & Wolfhager
                        # (Cycle 8: raised taller lattice frame -> ~14 m above ridge for overview legibility)
                        rooftop_signs=[{"side": "v+", "mat": "KS056Sign_MUSEUM_RooftopBig", "w": 42.0, "h": 9.5, "lift": 10.4,
                                        "u_frac": 0.50},
                                       {"side": "u-", "mat": "KS056Sign_MUSEUM_RooftopBig", "w": 25.0, "h": 6.3, "lift": 9.6,
                                        "u_frac": 0.50}])
    footprints.append((5550.0, -7935.0, 20.0))
    # 2) uLig long sawtooth hall
    ulig = [(5698.6, -7939.5), (5772.1, -7941.2), (5772.4, -7927.3), (5698.9, -7925.6)]
    build_henschel_hall(sc, ulig, h_top=14.16, sawtooth=True, chimney=True, portal_face="south",
                        sign_mat="KS056Sign_HENSCHEL_Fascia", name="ulig", idx=2, tooth_rise=2.2,
                        roof_variant="grey")
    footprints.append((5735.5, -7933.5, 24.0))
    # 3) R11 clipped polygon hall (Wolfhager Str 109 museum workshop) w/ stepped Flemish gable + sign
    r11 = [(5501.2, -8044.5), (5521.2, -8035.4), (5532.0, -8029.6), (5529.4, -8024.6), (5519.6, -8029.0), (5501.2, -8031.8)]
    build_henschel_hall(sc, r11, h_top=10.65, sawtooth=False, chimney=False, portal_face=None, name="r11", idx=3,
                        gable_front=True, sign_mat="KS056Sign_MUSEUM_Fascia", roof_variant="brown",
                        wall_signs=[{"side": "v-", "mat": "KS056Sign_MUSEUM_Fascia", "w": 6.4, "h": 1.55, "u_frac": 0.78}])
    footprints.append((5516.0, -8035.0, 12.0))
    # 4) Workshop row R09/R13/R15/R17/R18 (shrunk to clear asphalt)
    row_specs = [
        ("r09", [(5663.4, -7990.3), (5676.1, -7986.3), (5667.9, -7960.3), (5655.2, -7964.3)], 10.65, True),
        ("r13", [(5636.6, -7992.0), (5645.3, -7992.1), (5645.5, -7961.2), (5636.9, -7961.1)], 10.65, True),
        ("r15", [(5745.4, -7968.5), (5743.4, -7957.3), (5734.3, -7958.9), (5736.2, -7970.1)], 10.65, False),
        ("r17", [(5602.4, -7947.1), (5604.2, -7958.8), (5610.7, -7957.8), (5609.0, -7946.1)], 10.65, True),
        ("r18", [(5673.1, -7968.4), (5684.1, -7969.8), (5684.8, -7963.7), (5673.8, -7962.4)], 10.65, False),
    ]
    for ri, (nm, poly, hh, sw) in enumerate(row_specs):
        cs = _shrink_clear(sc, poly, pad=0.50, min_area=16.0)
        if cs is None or len(cs) != 4:
            continue
        build_henschel_hall(sc, cs, h_top=hh, sawtooth=sw, portal_face=None, name=nm, idx=10 + ri, tooth_rise=2.0,
                            gable_front=(nm in ("r09", "r15")), sign_mat=("KS056Sign_MUSEUM_Fascia" if nm == "r09" else None),
                            roof_variant=("grey" if ri % 2 else "brown"))
        footprints.append((sum(p[0] for p in cs) / 4, sum(p[1] for p in cs) / 4, 8.0))
    # 5) R05 east slivers (brick hall row edges inside NE block) w/ full mullioned windows + corrugated roofs
    for si, (x0, x1, z0, z1) in enumerate([
        (5501.0, 5508.0, -7948.0, -7926.0), (5501.0, 5509.0, -7974.0, -7958.0),
        (5501.0, 5512.0, -8010.0, -7990.0),
    ]):
        cs = _shrink_clear(sc, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], pad=0.40, min_area=14.0)
        if cs is not None and len(cs) == 4:
            build_henschel_hall(sc, cs, h_top=10.65, sawtooth=True, portal_face=None, name=f"r05e{si}", idx=30 + si,
                                tooth_rise=1.9, roof_variant=("brown" if si % 2 == 0 else "grey"))
            footprints.append((0.5 * (x0 + x1), 0.5 * (z0 + z1), 5.0))


HOSP_RECTS_WMID = [
    (5489.1, 5495.9, -8468.9, -8430.6), (5478.6, 5488.4, -8465.9, -8429.1),
    (5462.1, 5477.9, -8462.9, -8433.6), (5456.1, 5461.4, -8459.9, -8396.1),
    (5448.6, 5455.4, -8458.4, -8418.6), (5442.6, 5447.9, -8452.4, -8426.1),
    (5462.1, 5467.4, -8432.9, -8391.6), (5468.1, 5473.4, -8410.4, -8393.1),
    (5468.5, 5485.0, -8385.9, -8368.1), (5462.2, 5467.3, -8384.5, -8371.0),
    (5486.1, 5491.4, -8380.4, -8367.6), (5465.1, 5477.9, -8366.9, -8358.6),
]
HOSP_LINKS_WMID = [
    (5495.0, 5499.6, -8454.0, -8442.0, 4, "corridor"),
    (5488.0, 5490.0, -8464.0, -8431.0, 4, "corridor"),
    (5477.2, 5479.4, -8462.0, -8434.0, 4, "corridor"),
    (5460.4, 5462.8, -8458.0, -8436.0, 4, "corridor"),
    (5455.0, 5456.8, -8456.0, -8422.0, 4, "corridor"),
    (5447.4, 5449.3, -8452.0, -8428.0, 4, "corridor"),
    (5462.0, 5478.0, -8434.0, -8432.0, 4, "corridor"),
    (5466.8, 5474.0, -8410.6, -8392.8, 4, "corridor"),
    (5467.0, 5468.6, -8432.0, -8392.5, 4, "corridor"),
    (5466.4, 5469.8, -8384.6, -8370.8, 4, "corridor"),
    (5484.8, 5487.6, -8380.2, -8368.0, 4, "corridor"),
    (5467.2, 5478.4, -8368.0, -8366.2, 4, "corridor"),
    (5456.5, 5462.5, -8404.0, -8392.5, 4, "corridor"),
    (5467.5, 5473.0, -8420.0, -8408.0, 4, "corridor"),
    (5461.8, 5467.8, -8394.5, -8383.5, 2, "skybridge"),
]
HOSP_RECTS_SE_SOUTH = [
    (5507.9, 5520.7, -8505.1, -8495.3), (5500.8, 5507.2, -8499.1, -8439.8),
    (5507.9, 5513.2, -8491.6, -8430.8), (5513.9, 5525.2, -8482.6, -8430.8),
    (5525.9, 5531.2, -8455.6, -8448.8), (5525.9, 5532.7, -8440.6, -8430.8),
]
HOSP_LINKS_SE_SOUTH = [
    (5506.8, 5514.0, -8493.0, -8432.0, 4, "corridor"),
    (5500.0, 5526.0, -8432.0, -8428.5, 4, "corridor"),
    (5524.0, 5533.0, -8446.0, -8430.0, 4, "corridor"),
    (5506.0, 5522.5, -8499.5, -8494.5, 4, "corridor"),
]
HOSP_RECTS_SE_MID = [
    (5506.4, 5526.7, -8429.8, -8421.9), (5521.4, 5528.2, -8416.7, -8408.4),
]
HOSP_LINKS_SE_MID = [
    (5521.6, 5526.4, -8422.5, -8416.2, 4, "corridor"),
]


def build_sw_forecourt(sc, footprints):
    """Cycle 8: St. Joseph / hospital forecourt landscaping on the open lawn actually visible in
    diag_corridor_02 (asphalt-probed clear lawn x 5344..5358, z -8446..-8464, verified by projection)."""
    path = [(5355.2, -8447.4), (5353.4, -8449.8), (5351.4, -8452.8), (5349.8, -8456.0),
            (5351.0, -8459.2), (5353.2, -8462.0)]
    hw = 1.10
    n_seg_ok = 0
    for i in range(len(path) - 1):
        ax, az = path[i]
        bx, bz = path[i + 1]
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        tx, tz = bx - ax, bz - az
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        nx, nz = -tz, tx
        c4 = [(ax - nx * hw, az - nz * hw), (ax + nx * hw, az + nz * hw),
              (bx + nx * hw, bz + nz * hw), (bx - nx * hw, bz - nz * hw)]
        if any(is_asphalt(sc.fsb, qx, qz) for qx, qz in c4):
            continue
        if any(math.hypot(mx - fx, mz - fz) < fr + 1.0 for fx, fz, fr in footprints):
            continue
        ys = [float(sc.ground_y(qx, qz)) for qx, qz in c4]
        y0 = max(ys) + 0.14
        p0, p1 = sc.to_local(c4[0][0], y0, c4[0][1]), sc.to_local(c4[1][0], y0, c4[1][1])
        p2, p3 = sc.to_local(c4[2][0], y0, c4[2][1]), sc.to_local(c4[3][0], y0, c4[3][1])
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "concrete_block_de", uv_scale=0.55, smooth=False, force_up=True)
        y_bot = min(ys) - 0.75
        for qa, qb, ox_, oz_ in ((c4[0], c4[1], -nx, -nz), (c4[1], c4[2], tx, tz),
                                 (c4[2], c4[3], nx, nz), (c4[3], c4[0], -tx, -tz)):
            _emit_oriented_quad(sc, (qa[0], y_bot, qa[1]), (qb[0], y_bot, qb[1]),
                                (qb[0], y0, qb[1]), (qa[0], y0, qa[1]),
                                "granite_de", ox_, 0.1, oz_, uv_scale=0.8, smooth=False)
        n_seg_ok += 1
    print(f"[KS-056] sw_joseph forecourt path segs={n_seg_ok}")
    # Lamps on lawn beside the paved approach
    n_lamp = 0
    for (lx, lz, h_) in ((5355.6, -8451.2, 5.6), (5350.6, -8458.4, 5.6)):
        if _is_clear(sc, lx, lz, pad=0.45) and all(math.hypot(lx - fx, lz - fz) > fr + 0.4 for fx, fz, fr in footprints):
            if add_compact_lamp(sc, lx, lz, height=h_):
                footprints.append((lx, lz, 0.30))
                n_lamp += 1
    # Benches facing the path
    n_bench = 0
    for (bx_, bz_, byaw) in ((5352.0, -8449.2, 1.4), (5352.8, -8457.4, 1.6)):
        if _is_clear(sc, bx_, bz_, pad=0.40) and all(math.hypot(bx_ - fx, bz_ - fz) > fr + 0.6 for fx, fz, fr in footprints):
            yb_ = prop_base(sc, bx_, bz_, 0.95, 0.35, byaw, 0.07)
            add_compact_bench(sc, bx_, bz_, byaw, y_base=yb_)
            footprints.append((bx_, bz_, 0.7))
            n_bench += 1
    # Hex concrete planters with shrubs
    n_planter = 0
    for (px_, pz_) in ((5354.2, -8449.6), (5350.8, -8454.4), (5354.6, -8459.6)):
        if _is_clear(sc, px_, pz_, pad=0.70) and all(math.hypot(px_ - fx, pz_ - fz) > fr + 0.9 for fx, fz, fr in footprints):
            try:
                furniture_de.add_hex_concrete_planter(sc, pos_xz=(px_, pz_), yaw=0.4,
                                                      base_y=prop_base(sc, px_, pz_, 0.85, 0.85, 0.0, 0.07), with_shrub=True)
                footprints.append((px_, pz_, 0.9))
                n_planter += 1
            except Exception:
                pass
    # Native street trees framing the forecourt lawn
    n_tree = 0
    for (tx_, tz_, sp_) in ((5356.8, -8455.4, "linden"), (5352.2, -8464.2, "oak"), (5346.4, -8452.6, "linden")):
        if _is_clear(sc, tx_, tz_, pad=1.0) and all(math.hypot(tx_ - fx, tz_ - fz) > fr + 2.8 for fx, fz, fr in footprints):
            sc.add_tree((tx_, tz_), species=sp_, scale=0.95, yaw_deg=(int(abs(tx_ * 5 + tz_ * 7)) % 360))
            footprints.append((tx_, tz_, 2.2))
            n_tree += 1
    # Low trimmed hedges along the lawn edge
    n_hedge = 0
    for (hx, hz, half) in ((5349.0, -8449.6, 2.0), (5350.6, -8463.4, 2.2)):
        if all(_is_clear(sc, hx - half + 2.0 * half * k / 6.0, hz, pad=0.55) for k in range(7)):
            try:
                sc.add_hedge([(hx - half, hz), (hx, hz + 0.25), (hx + half, hz)], height=1.0, width=0.78,
                             style="privet_trimmed", seed=int(abs(hx + hz)) % 997)
                footprints.append((hx, hz, half))
                n_hedge += 1
            except Exception:
                pass
    print(f"[KS-056] sw_joseph forecourt lamps={n_lamp} benches={n_bench} planters={n_planter} trees={n_tree} hedges={n_hedge}")
    return n_seg_ok


def build_block_sw_joseph(sc, blds, lod2_info, footprints):
    build_st_joseph_church(sc, footprints)
    build_sw_forecourt(sc, footprints)
    rect = BLOCKS["sw_joseph"]["rect"]
    n_ok = build_complex_blocks(sc, {
        "name": "r2529", "rects": [
            (5465.5, 5477.3, -8568.6, -8555.1), (5458.1, 5464.0, -8561.1, -8550.6),
            (5462.5, 5469.9, -8577.6, -8570.1), (5478.8, 5483.3, -8558.1, -8549.1),
        ],
        "floors": 3, "floor_h": 3.05, "wall": "plaster_warm_de", "roof_mat": "plaster_grey_de",
        "kind": "resi",
    }, rect, footprints)
    print(f"[KS-056] sw_joseph way/252955978 cells={n_ok}")


def build_block_w_mid(sc, blds, lod2_info, footprints):
    rect = BLOCKS["w_mid"]["rect"]
    n_h = build_complex_blocks(sc, {
        "name": "hosp", "rects": HOSP_RECTS_WMID, "floors": 4, "floor_h": 3.02,
        "wall": "plaster_cream_de", "roof_mat": "plaster_grey_de", "kind": "ribbon",
    }, rect, footprints)
    n_l = build_hosp_links(sc, HOSP_LINKS_WMID, footprints, name="hosp")
    print(f"[KS-056] w_mid hospital cells={n_h} links={n_l}")
    n_b = build_complex_blocks(sc, {
        "name": "bunker", "rects": [
            (5398.3, 5405.7, -8442.4, -8407.9), (5389.5, 5398.3, -8467.8, -8443.9),
            (5407.1, 5423.2, -8421.4, -8412.4), (5399.8, 5410.0, -8470.8, -8461.8),
            (5393.9, 5396.9, -8442.4, -8428.9), (5385.1, 5388.1, -8466.3, -8455.8),
        ],
        "floors": 2, "floor_h": 3.4, "wall": "concrete_conc", "roof_mat": "concrete_conc",
        "plinth_mat": "concrete_conc", "kind": "bunker",
    }, rect, footprints)
    print(f"[KS-056] w_mid bunker cells={n_b}")


def build_se_south_forecourt(sc, footprints):
    """Cycle 11: landscaped lawn + paved walk in front of the se_south hospital wing seen in
    sv_commons_03. Uses explicit rect+asphalt collision checks (NOT the oversized circular
    hospital wing footprints in `footprints`, which cover the whole lawn)."""
    recs = [
        (5507.9, 5520.7, -8505.1, -8495.3), (5500.8, 5507.2, -8499.1, -8439.8),
        (5507.9, 5513.2, -8491.6, -8430.8), (5513.9, 5525.2, -8482.6, -8430.8),
        (5525.9, 5531.2, -8455.6, -8448.8), (5525.9, 5532.7, -8440.6, -8430.8),
        (5506.8, 5514.0, -8493.0, -8432.0), (5500.0, 5526.0, -8432.0, -8428.5),
        (5524.0, 5533.0, -8446.0, -8430.0), (5506.0, 5522.5, -8499.5, -8494.5),
    ]

    def ok_pt(x, z, pad=0.3):
        for (x0, x1, z0, z1) in recs:
            if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
                return False
        for dx in (-pad, 0.0, pad):
            for dz in (-pad, 0.0, pad):
                if is_asphalt(sc.fsb, x + dx, z + dz):
                    return False
        return True

    path = [(5499.2, -8494.4), (5497.4, -8491.6), (5495.4, -8488.8), (5493.4, -8486.2), (5491.6, -8483.8)]
    hw = 1.05
    n_seg_ok = 0
    for i in range(len(path) - 1):
        ax, az = path[i]
        bx, bz = path[i + 1]
        tx, tz = bx - ax, bz - az
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        nx, nz = -tz, tx
        c4 = [(ax - nx * hw, az - nz * hw), (ax + nx * hw, az + nz * hw),
              (bx + nx * hw, bz + nz * hw), (bx - nx * hw, bz - nz * hw)]
        if any(not ok_pt(qx, qz, 0.22) for qx, qz in c4):
            continue
        ys = [float(sc.ground_y(qx, qz)) for qx, qz in c4]
        y0 = max(ys) + 0.10
        p0, p1 = sc.to_local(c4[0][0], y0, c4[0][1]), sc.to_local(c4[1][0], y0, c4[1][1])
        p2, p3 = sc.to_local(c4[2][0], y0, c4[2][1]), sc.to_local(c4[3][0], y0, c4[3][1])
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "concrete_block_de", uv_scale=0.55, smooth=False, force_up=True)
        y_bot = min(ys) - 0.70
        for qa, qb, ox_, oz_ in ((c4[0], c4[1], -nx, -nz), (c4[1], c4[2], tx, tz),
                                 (c4[2], c4[3], nx, nz), (c4[3], c4[0], -tx, -tz)):
            _emit_oriented_quad(sc, (qa[0], y_bot, qa[1]), (qb[0], y_bot, qb[1]),
                                (qb[0], y0, qb[1]), (qa[0], y0, qa[1]),
                                "granite_de", ox_, 0.1, oz_, uv_scale=0.8, smooth=False)
        n_seg_ok += 1
    n_lamp = 0
    for (lx, lz, h_) in ((5497.4, -8493.4, 5.8), (5493.6, -8486.2, 5.8), (5497.4, -8484.6, 5.8)):
        if ok_pt(lx, lz, 0.38) and add_compact_lamp(sc, lx, lz, height=h_):
            n_lamp += 1
    n_bench = 0
    for (bx_, bz_, byaw) in ((5498.0, -8490.4, 2.6), (5494.4, -8484.8, 2.6)):
        if ok_pt(bx_, bz_, 0.50):
            yb_ = prop_base(sc, bx_, bz_, 0.95, 0.35, byaw, 0.07)
            add_compact_bench(sc, bx_, bz_, byaw, y_base=yb_)
            n_bench += 1
    n_planter = 0
    for (px_, pz_) in ((5499.2, -8490.8), (5496.0, -8493.6), (5492.2, -8486.0)):
        if ok_pt(px_, pz_, 0.75):
            try:
                furniture_de.add_hex_concrete_planter(sc, pos_xz=(px_, pz_), yaw=0.4,
                                                      base_y=prop_base(sc, px_, pz_, 0.85, 0.85, 0.0, 0.07), with_shrub=True)
                n_planter += 1
            except Exception:
                pass
    n_tree = 0
    for (tx_, tz_, sp_) in ((5494.6, -8492.8, "linden"), (5492.6, -8489.4, "oak"), (5496.4, -8484.2, "linden")):
        if ok_pt(tx_, tz_, 0.90):
            sc.add_tree((tx_, tz_), species=sp_, scale=0.95, yaw_deg=(int(abs(tx_ * 5 + tz_ * 7)) % 360))
            n_tree += 1
    n_hedge = 0
    for (hx, hz, half) in ((5496.6, -8490.0, 1.8), (5492.6, -8484.0, 1.8)):
        if all(ok_pt(hx - half + 2.0 * half * k / 6.0, hz, 0.45) for k in range(7)):
            try:
                sc.add_hedge([(hx - half, hz), (hx, hz + 0.25), (hx + half, hz)], height=1.0, width=0.78,
                             style="privet_trimmed", seed=int(abs(hx + hz)) % 997)
                n_hedge += 1
            except Exception:
                pass
    print(f"[KS-056] se_south forecourt path={n_seg_ok} lamps={n_lamp} benches={n_bench} planters={n_planter} trees={n_tree} hedges={n_hedge}")
    return n_seg_ok


def dress_se_south_close_wall(sc):
    """Cycle 12: dress the very close hospital wing wall (gb_hosp_01, rect 5500.8..5507.2,
    -8499.1..-8439.8) that fills the left third of sv_commons_03 (camera at 5500,-8500 looks
    north along its west x0 face): stone string courses, pilasters, expansion joints,
    downspout, service door with canopy, wall sconces and a KLINIKUM plaque + red cross."""
    x0, x1, z0, z1 = 5500.8, 5507.2, -8499.1, -8439.8
    gmin, gmean, gmax = ground_bounds(sc, x0, x1, z0, z1)
    # match build_complex_blocks: is_hosp_w index ci=1 -> +0.55
    floors, fh = 4, 3.02
    h_body = floors * fh + 0.65 + 0.55
    top_y = gmean + h_body
    plinth_top = gmin + 1.05
    fr = _block_sides(x0, x1, z0, z1)[3]  # x0 face, normal -x, u along -z from z1
    L = fr["L"]

    def sp(u, y, d):
        return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)

    # 1) stone plinth cap + light string courses across the close stretch (u 44..L)
    u_a, u_b = 44.0, L - 0.06
    quad_face(sc, fr, u_a, u_b, plinth_top - 0.16, plinth_top + 0.10, 0.085, "FacadeTrimLightDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, u_a, u_b, plinth_top + 0.10, plinth_top + 0.17, 0.055, "FacadeRevealDarkDE", uv=(0, 0, 1, 1))
    for fl in range(1, floors):
        y_c = gmean + 0.98 + fl * fh + 0.48
        quad_face(sc, fr, u_a, u_b, y_c - 0.06, y_c + 0.07, 0.055, "FacadeTrimLightDE", uv=(0, 0, 1, 1))

    # 2) brick/plaster pilasters rising above the plinth
    for pu in (46.4, 49.6, 52.8, 56.0, 58.85):
        quad_face(sc, fr, pu - 0.24, pu + 0.24, plinth_top + 0.05, top_y - 0.56, 0.085, "plaster_cream_de", uv=(0, 0, 0.4, 2.4))
        quad_face(sc, fr, pu - 0.30, pu + 0.30, top_y - 0.64, top_y - 0.50, 0.11, "FacadeTrimLightDE", uv=(0, 0, 1, 1))
        quad_face(sc, fr, pu - 0.28, pu + 0.28, plinth_top + 0.02, plinth_top + 0.12, 0.10, "FacadeTrimLightDE", uv=(0, 0, 1, 1))

    # 3) fine vertical expansion joints (shadow lines) between pilasters
    for ju in (48.0, 51.2, 54.4, 57.4):
        quad_face(sc, fr, ju - 0.035, ju + 0.035, plinth_top + 0.14, top_y - 0.60, 0.022, "FacadeRevealDarkDE", uv=(0, 0, 1, 1))

    # 4) downspout at the camera-adjacent corner
    spx, _, spz = sp(58.85, 0, 0.13)
    add_wcyl(sc, spx, spz, gmin - 0.2, top_y - 0.40, 0.085, "GalvSteelDE", segs=6, cap_top=True)
    for hy in (plinth_top + 0.3, gmean + 6.2, gmean + 10.0):
        b0 = sp(58.85, hy - 0.06, 0.0)
        b1 = sp(58.85, hy + 0.06, 0.16)
        add_wquad(sc, [(b0[0] + 0.11, b0[1], b0[2]), (b0[0] - 0.11, b0[1], b0[2]),
                       (b0[0] - 0.11, b1[1], b0[2]), (b0[0] + 0.11, b1[1], b0[2])], "GalvSteelDE", uv_scale=1.5)

    # 5) ground-floor service door + slim canopy + step (between u 50.4 and 51.9)
    du0, du1 = 50.45, 51.85
    dy0, dy1 = plinth_top - 0.62, plinth_top + 1.78
    quad_face(sc, fr, du0 - 0.10, du1 + 0.10, dy0 - 0.08, dy1 + 0.10, 0.03, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du0, du1, dy0, dy1, 0.055, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du0 + 0.02, du0 + 0.08, dy0, dy1, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du1 - 0.08, du1 - 0.02, dy0, dy1, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du0, du1, dy1 - 0.07, dy1 - 0.01, 0.075, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, 0.5 * (du0 + du1) - 0.03, 0.5 * (du0 + du1) + 0.03, dy0 + 0.1, dy1 - 0.25, 0.08, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du0 - 0.12, du1 + 0.12, dy0 - 0.22, dy0 - 0.07, 0.26, "concrete_conc", uv=(0, 0, 1, 1))
    # slim steel canopy above the door
    cy0 = dy1 + 0.34
    quad_face(sc, fr, du0 - 0.55, du1 + 0.55, cy0, cy0 + 0.11, 1.15, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du0 - 0.55, du1 + 0.55, cy0 - 0.05, cy0 + 0.005, 1.12, "plaster_grey_de", uv=(0, 0, 1, 1))
    quad_face(sc, fr, du0 - 0.55, du1 + 0.55, cy0 + 0.11, cy0 + 0.20, 0.10, "GalvSteelDE", uv=(0, 0, 1, 1))
    for pu in (du0 - 0.48, du1 + 0.48):
        px_, _, pz_ = sp(pu, 0, 1.02)
        add_wcyl(sc, px_, pz_, gmin + 0.10, cy0 + 0.02, 0.055, "GalvSteelDE", segs=6, cap_top=True)

    # 6) KLINIKUM plaque + red cross emblem in the spandrel between floor 1 and floor 2 window bands
    # (Cycle 13: y lowered into the clear spandrel 194.0..194.9 and moved to u 45.2..48.0)
    sp_bot = gmean + 0.98 + 0.56 + 1.40
    sp_top = gmean + 0.98 + fh + 0.56
    sy0, sy1 = sp_bot + 0.10, sp_top - 0.08
    _emit_sign_quad(sc, fr, 45.20, 47.90, sy0, sy1, 0.085, "KS056Sign_KLINIKUM_Fascia")
    cx_u = 48.85
    cy_m = 0.5 * (sy0 + sy1)
    quad_face(sc, fr, cx_u - 0.36, cx_u + 0.36, cy_m - 0.36, cy_m + 0.36, 0.07, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, cx_u - 0.27, cx_u + 0.27, cy_m - 0.09, cy_m + 0.09, 0.10, "KS056ClinicRedDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, cx_u - 0.09, cx_u + 0.09, cy_m - 0.27, cy_m + 0.27, 0.10, "KS056ClinicRedDE", uv=(0, 0, 1, 1))

    # 6b) Cycle 13: projecting double-sided blade signs (perpendicular to the wall) so the museum-grade
    # hospital signage reads from the grazing sv_commons_03 camera (flush signs foreshorten into slivers)
    def quad_nz(xa, xb, ya, yb, z_pl, mat, flip=False, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
        if flip:
            pts = [(xa, ya, z_pl), (xb, ya, z_pl), (xb, yb, z_pl), (xa, yb, z_pl)]
        else:
            pts = [(xb, ya, z_pl), (xa, ya, z_pl), (xa, yb, z_pl), (xb, yb, z_pl)]
        idxs = [sc.mesh.add_vert(*sc.to_local(*q)) for q in pts]
        sc.mesh.add_face(idxs, mat, uvs=list(uvs), smooth=False)

    # main KLINIKUM blade sign at u=47.0 (z=-8486.8), projecting 2.15 m west from wall x=5500.8
    zs1 = z1 - 47.0
    bx0, bx1 = x0 - 2.15, x0 + 0.02
    by0, by1 = sp_bot - 0.25, sp_bot + 0.95
    for zf, flip in ((zs1 + 0.06, False), (zs1 - 0.06, True)):
        quad_nz(bx0 + 0.10, bx1 - 0.10, by0 + 0.07, by1 - 0.07, zf, "KS056Sign_KLINIKUM_Fascia", flip=flip)
    # sign body frame (dark steel box: top/bottom/side edges + outer back plate)
    for yy, hh in ((by1 - 0.07, 0.10), (by0, 0.10)):
        quad_nz(bx0, bx1, yy, yy + hh, zs1 + 0.065, "DarkMetalFrameDE", flip=False)
        quad_nz(bx0, bx1, yy, yy + hh, zs1 - 0.065, "DarkMetalFrameDE", flip=True)
    quad_nz(bx0, bx0 + 0.09, by0, by1, zs1 + 0.065, "DarkMetalFrameDE", flip=False)
    quad_nz(bx0, bx0 + 0.09, by0, by1, zs1 - 0.065, "DarkMetalFrameDE", flip=True)
    # back cap (east-facing thin edge + top cap)
    quad_nz(bx0 - 0.06, bx1, by0 - 0.06, by1 + 0.06, zs1 + 0.065, "DarkMetalFrameDE", flip=True)
    # support brackets: 2 horizontal rods from wall to sign top
    for xx in (bx0 + 0.30, bx0 + 1.15):
        add_wcyl(sc, xx, zs1, by1 + 0.20, by1 + 0.28, 0.045, "GalvSteelDE", segs=5, cap_top=False)
        add_wbox(sc, min(xx, x0 - 0.2), max(xx, x0 - 0.2), zs1 - 0.045, zs1 + 0.045, by1 + 0.10, by1 + 0.36, "GalvSteelDE", uv_scale=1.2)
    # lower red-cross blade box at u=49.4 (z=-8489.2), 1.15 m square
    zs2 = z1 - 49.4
    c2x0, c2x1 = x0 - 1.25, x0 - 0.12
    c2y0, c2y1 = sp_bot - 0.5, sp_bot + 0.55
    for zf, flip in ((zs2 + 0.06, False), (zs2 - 0.06, True)):
        quad_nz(c2x0, c2x1, c2y0, c2y1, zf, "WhiteFrameDE", flip=flip)
        mx_ = 0.5 * (c2x0 + c2x1)
        my_ = 0.5 * (c2y0 + c2y1)
        quad_nz(mx_ - 0.34, mx_ + 0.34, my_ - 0.11, my_ + 0.11, zf + (0.012 if not flip else -0.012), "KS056ClinicRedDE", flip=flip)
        quad_nz(mx_ - 0.11, mx_ + 0.11, my_ - 0.34, my_ + 0.34, zf + (0.014 if not flip else -0.014), "KS056ClinicRedDE", flip=flip)
    add_wbox(sc, x0 - 0.55, x0 + 0.02, zs2 - 0.05, zs2 + 0.05, c2y1, c2y1 + 0.14, "GalvSteelDE", uv_scale=1.2)

    # 7) wall sconce lights on the pilasters
    for lu in (49.6, 56.0):
        ly = gmean + 0.98 + fh + 0.55
        quad_face(sc, fr, lu - 0.10, lu + 0.10, ly - 0.10, ly + 0.14, 0.16, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
        quad_face(sc, fr, lu - 0.07, lu + 0.07, ly - 0.07, ly + 0.06, 0.19, "WhiteFrameDE", uv=(0, 0, 1, 1))

    # 8) low plinth reveal groove along the close stretch
    quad_face(sc, fr, u_a, u_b, gmin + 0.55, gmin + 0.63, 0.025, "FacadeRevealDarkDE", uv=(0, 0, 1, 1))
    print(f"[KS-056] se_south close wall dressed top_y={top_y:.2f} L={L:.1f}")


def build_block_se_south(sc, blds, lod2_info, footprints):
    rect = BLOCKS["se_south"]["rect"]
    n_h = build_complex_blocks(sc, {
        "name": "hosp", "rects": HOSP_RECTS_SE_SOUTH, "floors": 4, "floor_h": 3.02,
        "wall": "plaster_cream_de", "roof_mat": "plaster_grey_de", "kind": "ribbon",
    }, rect, footprints)
    n_l = build_hosp_links(sc, HOSP_LINKS_SE_SOUTH, footprints, name="hosp")
    # main north-facing hospital entrance w/ canopy + KLINIKUM fascia overlooking forecourt
    emit_hospital_entrance(sc, (5513.9, 5525.2, -8482.6, -8430.8), "z0", double=True)
    # Cycle 6/9: east-side entrance canopy (between wings) + west courtyard-side KLINIKUM entrance
    # facing the forecourt & sv_commons_02 camera (x0 face, probed clear for all z)
    n_east, uf_ok = 0, None
    for uf in (0.22, 0.30, 0.14, 0.36, 0.42, 0.50):
        if emit_hospital_entrance(sc, (5513.9, 5525.2, -8482.6, -8430.8), "x1", double=True, u_frac=uf):
            n_east, uf_ok = 1, uf
            break
    n_west = 0
    for uf in (0.20, 0.28, 0.14, 0.35, 0.45):
        if emit_hospital_entrance(sc, (5513.9, 5525.2, -8482.6, -8430.8), "x0", double=True, u_frac=uf):
            n_west = 1
            break
    print(f"[KS-056] se_south canopies east={n_east}(uf={uf_ok}) west={n_west}")
    dress_se_south_close_wall(sc)
    build_se_south_forecourt(sc, footprints)
    print(f"[KS-056] se_south hospital cells={n_h} links={n_l}")


def build_mvz(sc):
    """Bespoke MVZ clinic: flat-roofed cream block with ribbon glazing, entrance canopy & red cross."""
    corners = [(5543.1, -8400.7), (5550.8, -8366.5), (5519.8, -8359.6), (5512.2, -8393.7)]
    if _dense_hits_asphalt(sc, corners, pad=0.45):
        corners = _shrink_clear(sc, corners, pad=0.45, min_area=60.0)
        if corners is None:
            return None
    bh = sc.add_building(corners, floors=4, floor_h=2.95, roof="flat", roof_mat="plaster_grey_de",
                         wall_mat="plaster_cream_de", plinth_h=0.65, mask=False, collider=True, name="mvz_klinik")
    street_fk, longest_fk, faces = _pick_street_face(sc, bh)
    fm = "WhiteFrameDE"
    for rank, (fk, fr, L) in enumerate(faces):
        if L < 3.0:
            continue
        for fl in range(bh.floors):
            yb0 = bh.plinth_top_y + fl * bh.floor_h + 0.68
            yb1 = min(bh.eave_y - 0.35, yb0 + 1.42)
            if yb1 - yb0 < 0.7:
                continue
            quad_face(sc, fr, 0.28, L - 0.28, yb0 - 0.07, yb1 + 0.07, 0.045, "FacadeTrimLightDE")
            quad_face(sc, fr, 0.42, L - 0.42, yb0, yb1, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            n_m = max(2, int(L / 1.8))
            for k in range(1, n_m):
                um = 0.42 + (L - 0.84) * k / n_m
                quad_face(sc, fr, um - 0.05, um + 0.05, yb0, yb1, 0.115, fm, uv=(0, 0, 1, 1))
    # entrance canopy + red cross + "MVZ" fascia panel on street face
    fr = bh.faces[street_fk]
    L = fr["L"]
    gy = bh.plinth_top_y
    mx_c = L * 0.5
    if _is_clear(sc, fr["p0"][0] + fr["ux"] * mx_c + fr["nx"] * 1.0, fr["p0"][1] + fr["uz"] * mx_c + fr["nz"] * 1.0, pad=0.2):
        quad_face(sc, fr, mx_c - 2.1, mx_c + 2.1, gy + 0.05, gy + 2.55, 0.06, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        quad_face(sc, fr, mx_c - 2.1, mx_c + 2.1, gy + 2.55, gy + 2.75, 0.10, "DarkMetalFrameDE")
        quad_face(sc, fr, mx_c - 1.4, mx_c + 1.4, gy + 2.95, gy + 3.45, 1.05, "DarkMetalFrameDE")
    # Clinic cross sign box on upper corner
    uc_s = L * 0.72
    quad_face(sc, fr, uc_s - 0.62, uc_s + 0.62, gy + 3.55, gy + 4.55, 0.20, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, uc_s - 0.13, uc_s + 0.13, gy + 3.70, gy + 4.40, 0.23, "KS056ClinicRedDE", uv=(0, 0, 1, 1))
    quad_face(sc, fr, uc_s - 0.36, uc_s + 0.36, gy + 3.92, gy + 4.18, 0.23, "KS056ClinicRedDE", uv=(0, 0, 1, 1))
    # rooftop plant
    cx = sum(p[0] for p in bh.footprint) / 4.0
    cz = sum(p[1] for p in bh.footprint) / 4.0
    loc0 = sc.to_local(cx - 1.6, bh.eave_y + 0.15, cz - 1.0)
    loc1 = sc.to_local(cx + 1.6, bh.eave_y + 1.55, cz + 1.0)
    sc.mesh.add_box_world((min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                          (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                          "GalvSteelDE", uv_scale=1.5)
    return (cx, cz, 16.0)


def build_baptist_chapel(sc):
    """Baptistengemeinde: gable-roofed brick chapel with tall pointed windows, entrance & bell turret."""
    corners = [(5664.8, -8281.4), (5653.4, -8271.0), (5635.0, -8291.3), (5646.4, -8301.7)]
    if _dense_hits_asphalt(sc, corners, pad=0.45):
        corners = _shrink_clear(sc, corners, pad=0.45, min_area=60.0)
        if corners is None:
            return None
    bh = sc.add_building(corners, floors=2, floor_h=3.35, roof="gable", roof_mat="roof_slate_de",
                         wall_mat="brick_sand_de", plinth_h=0.65, mask=False, collider=True, name="baptistengemeinde")
    street_fk, longest_fk, faces = _pick_street_face(sc, bh)
    for rank, (fk, fr, L) in enumerate(faces):
        if L < 4.0:
            continue
        is_main = (fk in (street_fk, longest_fk))
        nb = max(1, min(4, int(round(L / (4.2 if is_main else 5.5)))))
        bw = (L - 1.0) / nb
        for bi in range(nb):
            uc = 0.5 + bw * (bi + 0.5)
            ww = min(1.1, bw * 0.36)
            wy0, wy1 = bh.plinth_top_y + 1.0, bh.eave_y - 0.75
            if wy1 - wy0 < 1.6:
                continue
            quad_face(sc, fr, uc - ww * 0.5 - 0.16, uc + ww * 0.5 + 0.16, wy0 - 0.15, wy1, 0.04, "FacadeTrimLightDE")
            quad_face(sc, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy1, 0.075, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(sc, fr, uc - 0.04, uc + 0.04, wy0, wy1, 0.095, "DarkMetalFrameDE")
            # pointed stone head triangle
            ux_, uz_, nx_, nz_ = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x_, p0z_ = fr["p0"]

            def wp(u, y, d=0.10):
                return sc.to_local(p0x_ + ux_ * u + nx_ * d, y, p0z_ + uz_ * u + nz_ * d)

            la, lb, lc = wp(uc - ww * 0.5 - 0.16, wy1, 0.07), wp(uc + ww * 0.5 + 0.16, wy1, 0.07), wp(uc, wy1 + 0.85, 0.055)
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            if cnx * nx_ + cny * (-nz_) >= 0.0:
                idxs = [sc.mesh.add_vert(*p) for p in (la, lb, lc)]
            else:
                idxs = [sc.mesh.add_vert(*p) for p in (lb, la, lc)]
            sc.mesh.add_face(idxs, "FacadeTrimLightDE", uvs=[(0, 0), (1, 0), (0.5, 1)])
    fr = bh.faces[street_fk]
    L = fr["L"]
    emit_entry_door(sc, fr, L * 0.5, bh.plinth_top_y)
    # small bell turret + cross at ridge center
    cx = sum(p[0] for p in bh.footprint) / 4.0
    cz = sum(p[1] for p in bh.footprint) / 4.0
    ty = bh.eave_y + bh.roof_h
    add_wbox(sc, cx - 0.55, cx + 0.55, cz - 0.55, cz + 0.55, ty - 0.2, ty + 1.35, "brick_sand_de", uv_scale=2.0)
    add_wbox(sc, cx - 0.68, cx + 0.68, cz - 0.68, cz + 0.68, ty + 1.35, ty + 1.52, "roof_slate_de", uv_scale=1.5)
    add_wpoly(sc, [(cx - 0.6, ty + 1.52, cz - 0.6), (cx + 0.6, ty + 1.52, cz - 0.6),
                   (cx + 0.6, ty + 1.52, cz + 0.6), (cx - 0.6, ty + 1.52, cz + 0.6), (cx, ty + 2.55, cz)], "roof_slate_de")
    add_wbox(sc, cx - 0.05, cx + 0.05, cz - 0.05, cz + 0.05, ty + 2.5, ty + 3.35, "KS056ChurchGold", uv_scale=1.0)
    add_wbox(sc, cx - 0.32, cx + 0.32, cz - 0.04, cz + 0.04, ty + 2.92, ty + 3.0, "KS056ChurchGold", uv_scale=1.0)
    return (cx, cz, 13.0)


def build_se_mid_bespoke(sc, blds, footprints):
    rect = BLOCKS["se_mid"]["rect"]
    mvz = build_mvz(sc)
    if mvz:
        footprints.append(mvz)
    chap = build_baptist_chapel(sc)
    if chap:
        footprints.append(chap)
    hosp_poly = civic_poly = school_poly = None
    for b in blds:
        if b["id"] == "relation/18970419":
            hosp_poly = [(float(p[0]), float(p[1])) for p in b["polygon_world"]]
        elif b["id"] == "way/253019805":
            civic_poly = [(float(p[0]), float(p[1])) for p in b["polygon_world"]]
        elif b["id"] == "way/221830784":
            school_poly = [(float(p[0]), float(p[1])) for p in b["polygon_world"]]
    hosp_cells = build_complex_blocks(sc, {
        "name": "hosp", "rects": HOSP_RECTS_SE_MID, "floors": 4, "floor_h": 3.02,
        "wall": "plaster_cream_de", "roof_mat": "plaster_grey_de", "kind": "ribbon",
    }, rect, footprints)
    hosp_links = build_hosp_links(sc, HOSP_LINKS_SE_MID, footprints, name="hosp")
    print(f"[KS-056] se_mid hospital cells={hosp_cells} links={hosp_links}")
    # Civic hall way/253019805: clear shrunk rect + angled wing quad following street edge
    n_ok = build_complex_blocks(sc, {
        "name": "civic", "rects": [
            (5518.8, 5546.0, -8242.4, -8226.2),
        ],
        "floors": 3, "floor_h": 3.15, "wall": "plaster_warm_de", "roof_mat": "plaster_grey_de",
        "kind": "ribbon",
    }, rect, footprints)
    print(f"[KS-056] se_mid civic cells={n_ok}")
    # School way/221830784: 4 angled clear quads along Naumburger Strasse
    n_s = 0
    for si, quad in enumerate([
        [(5757.5, -8142.5), (5788.9, -8129.2), (5785.1, -8123.4), (5760.0, -8137.5)],
        [(5790.0, -8137.0), (5814.8, -8112.1), (5819.4, -8118.8), (5796.0, -8142.5)],
        [(5785.1, -8142.9), (5794.4, -8156.5), (5803.5, -8149.8), (5795.2, -8137.6)],
        [(5795.2, -8137.6), (5820.4, -8120.6), (5814.8, -8112.1), (5790.0, -8137.0)],
    ]):
        if _dense_hits_asphalt(sc, quad, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, quad):
            continue
        cs = _ccw_corners(quad)
        gmin, gmean, gmax = ground_bounds(sc, min(p[0] for p in quad), max(p[0] for p in quad),
                                          min(p[1] for p in quad), max(p[1] for p in quad))
        base = gmin - 1.7
        top_y = gmean + 3 * 3.30 + 0.65
        cxq = sum(p[0] for p in cs) / 4.0
        czq = sum(p[1] for p in cs) / 4.0
        for i in range(4):
            a, b = cs[i], cs[(i + 1) % 4]
            add_wquad(sc, [(a[0], base, a[1]), (b[0], base, b[1]), (b[0], top_y, b[1]), (a[0], top_y, a[1])],
                      "plaster_warm_de", uv_scale=3.4)
            fr_q = _face_from_pts(a, b)
            Lq = fr_q["L"]
            if Lq < 3.0:
                continue
            for fl in range(3):
                yb0 = gmean + 0.92 + fl * 3.30 + 0.58
                yb1 = min(top_y - 0.50, yb0 + 1.40)
                if yb1 - yb0 < 0.65:
                    continue
                quad_face(sc, fr_q, 0.26, Lq - 0.26, yb0 - 0.08, yb1 + 0.08, 0.045, "FacadeTrimLightDE")
                quad_face(sc, fr_q, 0.38, Lq - 0.38, yb0, yb1, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                n_m = max(1, int((Lq - 0.76) / 3.4))
                for k in range(1, n_m):
                    um = 0.38 + (Lq - 0.76) * k / n_m
                    quad_face(sc, fr_q, um - 0.055, um + 0.055, yb0, yb1, 0.112, "WhiteFrameDE", uv=(0, 0, 1, 1))
        add_wquad(sc, [(cs[0][0], top_y, cs[0][1]), (cs[1][0], top_y, cs[1][1]),
                       (cs[2][0], top_y, cs[2][1]), (cs[3][0], top_y, cs[3][1])], "plaster_grey_de", uv_scale=3.0, force_up=True)
        add_wbox(sc, cxq - 0.9, cxq + 0.9, czq - 0.7, czq + 0.7, top_y, top_y + 1.05, "plaster_grey_de", uv_scale=2.0)
        sc.register_collision_box(f"gb_school_{si:02d}", "building", cxq, czq,
                                  max(p[0] for p in cs) - min(p[0] for p in cs),
                                  max(p[1] for p in cs) - min(p[1] for p in cs), 0.0, base, top_y + 1.05 - base,
                                  footprint_xz=[list(p) for p in cs])
        footprints.append((cxq, czq, 9.0))
        n_s += 1
    print(f"[KS-056] se_mid school cells={n_s}")


def build_am_heilhaus_l(sc, footprints):
    """Am Heilhaus 4 (Building_DEHE06180001972K): 13-pt L-shaped 3-storey Altbau rebuilt as
    3 fitted flat-roofed wings (W leg / Mid wing / E wing) following the true L footprint
    instead of a bloated blank OBB slab (fixes the giant blank wall at diag_corridor_03)."""
    wings = [
        ("W_leg",  5269.8, 5281.5, -7973.6, -7950.5, "plaster_warm_de"),
        ("Mid",    5269.8, 5313.4, -7956.6, -7950.5, "plaster_cream_de"),
        ("E_wing", 5288.6, 5313.4, -7950.6, -7945.8, "plaster_warm_de"),
    ]
    for wi, (nm, x0, x1, z0, z1, wall) in enumerate(wings):
        c4 = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        if _dense_hits_asphalt(sc, c4, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, c4):
            cs = _shrink_clear(sc, c4, pad=0.05, min_area=8.0)
            if cs is None or len(cs) != 4:
                continue
            x0, x1 = min(p[0] for p in cs), max(p[0] for p in cs)
            z0, z1 = min(p[1] for p in cs), max(p[1] for p in cs)
            c4 = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        ccx, ccz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        gmin, gmean, gmax = ground_bounds(sc, x0, x1, z0, z1)
        base = gmin - 1.7
        floors, fh = 3, 3.30
        top_y = gmean + floors * fh + 0.55
        _emit_flat_block(sc, x0, x1, z0, z1, base, gmean, top_y, wall, "roof_slate_de", "plinth_dark_de")
        sides = _block_sides(x0, x1, z0, z1)
        for si, fr in enumerate(sides):
            L = fr["L"]
            if L < 3.2:
                continue
            # light cornice + dark shadow reveal under roof edge
            quad_face(sc, fr, -0.04, L + 0.04, top_y - 0.40, top_y - 0.14, 0.085, "FacadeTrimLightDE")
            quad_face(sc, fr, -0.02, L + 0.02, top_y - 0.48, top_y - 0.40, 0.05, "FacadeRevealDarkDE")
            # south (+z, index 2) and north (-z, index 0) windows; gable ends shorter
            bays = max(1, min(4, int(round(L / 4.4))))
            bw = (L - 0.9) / bays
            is_main = (si in (0, 2))
            for fl in range(floors):
                wy0 = gmean + 0.64 + fl * fh + 0.84
                wh = 1.40
                if wy0 + wh > top_y - 0.42:
                    continue
                for bi in range(bays):
                    uc = 0.45 + bw * (bi + 0.5)
                    style = "frame" if (is_main and bi == 0 and fl == 1) else "casement"
                    emit_win_lean(sc, fr, uc, wy0, min(1.28, bw * 0.44), wh, "WhiteFrameDE", style=style)
            # ground-floor entry door on street-facing south (+z) face of W leg & Mid wing
            if si == 2 and wi in (0, 1) and L >= 5.0:
                emit_entry_door(sc, fr, L * 0.5, gmean + 0.62, frame_mat="DarkMetalFrameDE")
            # one chimney/stack on longer wings
            if si == 2 and wi == 1 and L >= 12.0:
                add_wbox(sc, ccx - 0.42, ccx + 0.42, ccz - 0.42, ccz + 0.42,
                         top_y, top_y + 1.25, "brick_red_de", uv_scale=1.6)
        sc.register_collision_box(
            f"ah_{wi:02d}_{nm}", "building", ccx, ccz, x1 - x0, z1 - z0, 0.0, base, top_y - base,
            footprint_xz=c4,
        )
        footprints.append((ccx, ccz, 0.62 * math.hypot(x1 - x0, z1 - z0) * 0.5))
    return 3


def build_kiosk_haus(sc, footprints):
    """Kiosk-Haus way/241011473: 3-storey corner block with colourful shopfront band + red awning."""
    corners = [(5319.6, -8160.8), (5314.5, -8140.1), (5298.5, -8144.0), (5303.7, -8164.7)]
    if _dense_hits_asphalt(sc, corners, pad=0.45):
        corners = _shrink_clear(sc, corners, pad=0.45, min_area=80.0)
        if corners is None:
            return None
    bh = sc.add_building(corners, floors=3, floor_h=3.05, roof="flat", roof_mat="plaster_grey_de",
                         wall_mat="KS056KioskWallDE", plinth_h=0.65, mask=False, collider=True, name="kiosk_haus")
    street_fk, longest_fk, faces = _pick_street_face(sc, bh)
    for rank, (fk, fr, L) in enumerate(faces):
        if L < 4.0:
            continue
        is_st = (fk == street_fk)
        # Cycle 13: corner Kiosk-Haus has long (21.3 m) frontages on both east & west faces; the
        # west long wall faces the sv_commons_08 camera, so give every long face the kiosk frontage
        has_shop = is_st or L >= 12.0
        bays = max(1, min(3, int(round(L / (4.0 if has_shop else 5.2)))))
        bw = (L - 1.0) / bays
        for fl in range(bh.floors):
            wy0 = bh.plinth_top_y + fl * bh.floor_h + 0.88
            wh = min(1.45, bh.floor_h - 1.12)
            if wy0 + wh > bh.eave_y - 0.25:
                continue
            for bi in range(bays):
                uc = 0.5 + bw * (bi + 0.5)
                if fl == 0 and has_shop:
                    continue
                emit_window(sc, fr, uc, wy0, min(1.25, bw * 0.44), wh, "WhiteFrameDE",
                            style="frame" if has_shop else "casement")
        if has_shop:
            # Cycle 13: use the actual street_fk face (previously required rank==0 i.e. longest edge,
            # which was not the street face, so the KIOSK fascia/colour band/awning were never emitted)
            emit_eave_cornice(sc, fr, L, bh.eave_y, d=0.12)
            # colourful ground-floor kiosk band: 4 colour strips + shop glazing + red awning + KIOSK sign
            gy = bh.plinth_top_y
            quad_face(sc, fr, 0.25, L - 0.25, gy + 0.22, gy + 2.55, 0.045, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(sc, fr, 0.25, L - 0.25, gy + 2.55, gy + 2.86, 0.11, "DarkMetalFrameDE")
            n_cols = 4
            cw = (L - 0.5) / n_cols
            col_mats = ["RetailAwningYellowDE", "RetailAwningRedDE", "RetailAwningBlueDE", "RetailAwningGreenDE"]
            for k in range(n_cols):
                ua = 0.25 + k * cw
                quad_face(sc, fr, ua + 0.04, ua + cw - 0.04, gy + 2.88, gy + 3.24, 0.13, col_mats[k % 4])
                um = ua + cw * 0.5
                quad_face(sc, fr, um - 0.055, um + 0.055, gy + 0.22, gy + 2.55, 0.09, "WhiteFrameDE", uv=(0, 0, 1, 1))
            # Cycle 13: only attach the projecting awning when the full face edge (+1.35 m out) is
            # clear of GM_ASPHALT (the west face borders the road at its south corner)
            aw_ok = all(_is_clear(sc, fr["p0"][0] + fr["ux"] * (L * k / 8.0) + fr["nx"] * 1.38,
                                  fr["p0"][1] + fr["uz"] * (L * k / 8.0) + fr["nz"] * 1.38, pad=0.25)
                        for k in range(1, 8))
            emit_shop_fascia(sc, fr, L, gy + 3.30, "KS056Sign_KIOSK_Fascia",
                             awning_mat=("RetailAwningRedDE" if aw_ok else None))
            if not aw_ok:
                # Cycle 14: narrow partial awning (0.86 m out) on the asphalt-clear middle stretch
                ua0, ua1 = 3.2, L - 5.6
                if ua1 - ua0 >= 4.0 and all(
                        _is_clear(sc, fr["p0"][0] + fr["ux"] * (ua0 + (ua1 - ua0) * k / 8.0) + fr["nx"] * 0.90,
                                  fr["p0"][1] + fr["uz"] * (ua0 + (ua1 - ua0) * k / 8.0) + fr["nz"] * 0.90, pad=0.22)
                        for k in range(9)):
                    aw_y0 = gy + 3.20
                    aw_out = 0.86
                    aw_drop = 0.30
                    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                    p0x, p0z = fr["p0"]

                    def awpt(u, y, d):
                        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

                    pa = awpt(ua0, aw_y0, 0.14)
                    pb = awpt(ua1, aw_y0, 0.14)
                    pc = awpt(ua1, aw_y0 - aw_drop, aw_out)
                    pd = awpt(ua0, aw_y0 - aw_drop, aw_out)
                    sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, "RetailAwningRedDE", uv_scale=0.9, smooth=False)
                    sc.mesh.add_quad_auto_uv(pa, pd, pc, pb, "RetailAwningRedDE", uv_scale=0.9, smooth=False)
                    sc.mesh.add_quad_auto_uv(
                        awpt(ua0, aw_y0 - aw_drop - 0.20, aw_out),
                        awpt(ua1, aw_y0 - aw_drop - 0.20, aw_out),
                        pc, pd, "RetailAwningRedDE", uv_scale=0.9, smooth=False)
                    for u_ck in (ua0, ua1):
                        idxs = [sc.mesh.add_vert(*q) for q in (
                            awpt(u_ck, aw_y0, 0.14), awpt(u_ck, aw_y0 - aw_drop, aw_out),
                            awpt(u_ck, aw_y0 - aw_drop - 0.20, aw_out), awpt(u_ck, aw_y0 - aw_drop - 0.20, 0.14))]
                        sc.mesh.add_face(idxs, "RetailAwningRedDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            for fl in range(1, min(bh.floors, 3)):
                yf = bh.plinth_top_y + fl * bh.floor_h
                uc_b = L * 0.30
                mx_b = fr["p0"][0] + fr["ux"] * uc_b + fr["nx"] * 1.45
                mz_b = fr["p0"][1] + fr["uz"] * uc_b + fr["nz"] * 1.45
                if _is_clear(sc, mx_b, mz_b, pad=0.3):
                    emit_balcony(sc, fr, uc_b, yf - 0.25, width=min(2.3, L * 0.24), depth=1.02)
    cx = sum(p[0] for p in bh.footprint) / 4.0
    cz = sum(p[1] for p in bh.footprint) / 4.0
    loc0 = sc.to_local(cx - 1.2, bh.eave_y + 0.15, cz - 0.9)
    loc1 = sc.to_local(cx + 1.2, bh.eave_y + 1.35, cz + 0.9)
    sc.mesh.add_box_world((min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                          (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                          "plaster_grey_de", uv_scale=1.5)
    print(f"[KS-056] kiosk_haus street_fk={street_fk} L={bh.faces[street_fk]['L']:.1f}")
    return (cx, cz, 12.5)


def build_block_nw_bespoke(sc, blds, footprints):
    # R05 Henschel main brick hall: 4 verified-clear strips following the exact
    # parallelogram clipped polygon (west edge slope), full mullioned steel-sash
    # factory windows + corrugated sawtooth roofs with bright north-light glazing.
    def xL_(z):
        return 5357.6 - 0.13784 * (z + 7900.8)
    zs_top, zs_bot = -7903.0, -8038.0
    # streamline R05 into 2 wider clear strips (each ~62m long) + R21 into 1 clear quad
    r05_strips = [
        ("r05a", 2, 62, "brown"), ("r05b", 63, 124, "grey"),
    ]
    for ri, (nm, off0, off1, rv) in enumerate(r05_strips):
        q = [(xL_(zs_top) + off0, zs_top), (xL_(zs_top) + off1, zs_top),
             (xL_(zs_bot) + off1, zs_bot), (xL_(zs_bot) + off0, zs_bot)]
        if _dense_hits_asphalt(sc, q, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, q):
            print(f"[KS-056] nw {nm} rejected")
            continue
        ws = []
        if nm == "r05b":
            ws = [{"side": "v-", "mat": "KS056Sign_HENSCHEL_Fascia", "w": 11.0, "h": 1.9, "u_frac": 0.42}]
        build_henschel_hall(sc, q, h_top=10.65, sawtooth=True, portal_face=None, name=nm, idx=40 + ri,
                            tooth_rise=2.0, roof_variant=rv, wall_signs=ws)
        footprints.append((sum(p[0] for p in q) / 4.0, sum(p[1] for p in q) / 4.0, 12.0))
    # R21 brick workshop hall (way/208524945, Wolfhager Str 109a): single continuous clear quad
    # Inscribed in the exact 7-pt polygon OBB so all 4 walls + roof overhangs stay strictly off asphalt
    q21 = [(5381.83, -8065.61), (5493.74, -8050.20), (5492.65, -8042.30), (5380.74, -8057.71)]
    if not (_dense_hits_asphalt(sc, q21, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, q21)):
        build_henschel_hall(sc, q21, h_top=10.65, sawtooth=True, portal_face=None, name="r21", idx=60,
                            tooth_rise=1.85, roof_variant="brown",
                            wall_signs=[{"side": "v-", "mat": "KS056Sign_MUSEUM_Fascia", "w": 8.2, "h": 1.75, "u_frac": 0.5},
                                        # Cycle 7: big museum banner on R21's south (v-) wall facing sv_commons_05/07
                                        {"side": "v-", "mat": "KS056Sign_MUSEUM_Wall", "w": 17.5, "h": 3.15, "u_frac": 0.61,
                                         "y_off": 5.55},
                                        {"side": "v-", "mat": "KS056Sign_HENSCHEL_Fascia", "w": 7.6, "h": 1.55, "u_frac": 0.33,
                                         "y_off": 5.60}],
                            rooftop_signs=[{"side": "v-", "mat": "KS056Sign_MUSEUM_Rooftop", "w": 14.5, "h": 4.2,
                                            "lift": 0.65, "u_frac": 0.52}])
        footprints.append((sum(p[0] for p in q21) / 4.0, sum(p[1] for p in q21) / 4.0, 12.0))
    else:
        for ci, q in enumerate([
            [(5380.5, -8066.8), (5436.0, -8059.2), (5438.5, -8049.5), (5379.2, -8057.5)],
            [(5436.0, -8059.2), (5491.6, -8051.5), (5494.0, -8041.1), (5438.5, -8049.5)],
        ]):
            if _dense_hits_asphalt(sc, q, pad=0.05, check_interior=True) or _obb_hits_asphalt(sc, q):
                continue
            build_henschel_hall(sc, q, h_top=10.65, sawtooth=True, portal_face=None, name=f"r21_{ci}", idx=60 + ci,
                                tooth_rise=1.85, roof_variant="brown")
            footprints.append((sum(p[0] for p in q) / 4.0, sum(p[1] for p in q) / 4.0, 11.0))
    # Kiosk-Haus
    kiosk = build_kiosk_haus(sc, footprints)
    if kiosk:
        footprints.append(kiosk)
    # Am Heilhaus 4 L-shaped Altbau rebuilt as 3 fitted wings (replaces bloated OBB blank slab)
    n_ah = build_am_heilhaus_l(sc, footprints)
    print(f"[KS-056] nw am_heilhaus wings={n_ah}")
    print(f'[KS-056] nw after R05/R21/kiosk verts={len(sc.mesh.verts)}')
    # Joker shop (small box near BG Market)
    jk = [(5283.5, -8151.5), (5278.5, -8152.4), (5277.2, -8146.0), (5282.2, -8145.1)]
    cs = _shrink_clear(sc, jk, pad=0.45, min_area=12.0)
    if cs is not None:
        try:
            jb = sc.add_building(cs, floors=2, floor_h=3.0, roof="flat", roof_mat="plaster_grey_de",
                                 wall_mat="plaster_warm_de", plinth_h=0.5, mask=False, collider=True, name="joker_shop")
            street_fk, longest_fk, faces = _pick_street_face(sc, jb)
            fr = jb.faces[street_fk]
            L = fr["L"]
            gy = jb.plinth_top_y
            quad_face(sc, fr, 0.2, L - 0.2, gy + 0.15, gy + 2.35, 0.045, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(sc, fr, 0.15, L - 0.15, gy + 2.45, gy + 2.92, 0.13, "DarkMetalFrameDE")
            mx_s = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 1.6
            mz_s = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 1.6
            emit_shop_fascia(sc, fr, L, gy + 2.98, "KS056Sign_JOKER_Fascia",
                             awning_mat=("RetailAwningRedDE" if _is_clear(sc, mx_s, mz_s, pad=0.3) else None))
            cx = sum(p[0] for p in jb.footprint) / 4.0
            cz = sum(p[1] for p in jb.footprint) / 4.0
            footprints.append((cx, cz, 4.5))
        except Exception as exc:
            print(f"[KS-056] joker warn: {exc}")


# ---------------------------------------------------------------------------
# Smooth-profile sloped sidewalk ribbon emitter & NVV boarding slabs
# ---------------------------------------------------------------------------
def _smooth_profile(pts_xz, y_road_arr, g_band_arr, max_grade=0.028):
    """Build a strictly smooth longitudinal y_top profile from sampled arrays:
    uniform 0.6m stations, Gaussian low-pass (sigma 3.5m), monotonic grade clamp
    (<= 0.028 m/m), never dipping below local max_ground + 0.042."""
    n = len(pts_xz)
    if n < 2:
        return [yr + 0.145 for yr in y_road_arr]
    s = [0.0]
    for i in range(1, n):
        s.append(s[-1] + math.hypot(pts_xz[i][0] - pts_xz[i - 1][0], pts_xz[i][1] - pts_xz[i - 1][1]))
    total = s[-1]
    if total < 0.5:
        return [yr + 0.145 for yr in y_road_arr]
    nu = max(2, int(math.ceil(total / 0.6)) + 1)
    su = [total * i / (nu - 1) for i in range(nu)]

    def interp(arr, s_in, s_q):
        j = 0
        while j < len(s_in) - 2 and s_in[j + 1] < s_q:
            j += 1
        span = max(1e-6, s_in[j + 1] - s_in[j])
        t = max(0.0, min(1.0, (s_q - s_in[j]) / span))
        return arr[j] + (arr[j + 1] - arr[j]) * t

    yu = [interp(y_road_arr, s, sq) + 0.145 for sq in su]
    gu = [interp(g_band_arr, s, sq) for sq in su]
    # arc-length Gaussian low-pass (sigma 3.0m) to kill join bumps
    sig = 3.0
    for _ in range(2):
        ys = yu[:]
        for i in range(nu):
            wsum = 0.0
            vsum = 0.0
            for j in range(max(0, i - 16), min(nu, i + 17)):
                w = math.exp(-0.5 * ((su[j] - su[i]) / sig) ** 2)
                wsum += w
                vsum += w * yu[j]
            ys[i] = vsum / max(wsum, 1e-9)
        yu = [max(ys[i], gu[i] + 0.044) for i in range(nu)]
    # smooth ground lift envelope to limit curvature, then enforce grade clamp
    for i in range(1, nu - 1):
        avg = 0.5 * (yu[i - 1] + yu[i + 1])
        if yu[i] > avg + 0.012:
            yu[i] = avg + 0.012
    yu = [max(yu[i], gu[i] + 0.044) for i in range(nu)]
    for _ in range(2):
        for i in range(1, nu):
            lim = max_grade * (su[i] - su[i - 1])
            d = yu[i] - yu[i - 1]
            if d > lim:
                yu[i] = yu[i - 1] + lim
            elif d < -lim:
                yu[i] = yu[i - 1] - lim
        for i in range(nu - 2, -1, -1):
            lim = max_grade * (su[i + 1] - su[i])
            d = yu[i] - yu[i + 1]
            if d > lim:
                yu[i] = yu[i + 1] + lim
            elif d < -lim:
                yu[i] = yu[i + 1] - lim
        yu = [max(yu[i], gu[i] + 0.042) for i in range(nu)]
        for i in range(1, nu):
            lim = 0.032 * (su[i] - su[i - 1])
            d = yu[i] - yu[i - 1]
            if d > lim:
                yu[i] = yu[i - 1] + lim
            elif d < -lim:
                yu[i] = yu[i - 1] - lim
        for i in range(nu - 2, -1, -1):
            lim = 0.032 * (su[i + 1] - su[i])
            d = yu[i] - yu[i + 1]
            if d > lim:
                yu[i] = yu[i + 1] + lim
            elif d < -lim:
                yu[i] = yu[i + 1] - lim
    return [interp(yu, su, sq) for sq in s]


def _emit_oriented_quad(sc, p0, p1, p2, p3, mat, wnx, wny, wnz, uv_scale=1.0, smooth=False, force_up=False):
    """Emit a single quad in world coords oriented so its Blender local normal matches
    world vector (wnx, wny, wnz). No duplicate back-face geometry."""
    l0 = sc.to_local(*p0)
    l1 = sc.to_local(*p1)
    l2 = sc.to_local(*p2)
    l3 = sc.to_local(*p3)
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    # world vector in local Blender coords = (x, -z, y_up)
    wl_x, wl_y, wl_z = wnx, -wnz, wny
    if nx * wl_x + ny * wl_y + nz * wl_z >= 0.0:
        pts = (l0, l1, l2, l3)
    else:
        pts = (l0, l3, l2, l1)
    du = math.sqrt((l1[0] - l0[0]) ** 2 + (l1[1] - l0[1]) ** 2 + (l1[2] - l0[2]) ** 2) * uv_scale
    dv = math.sqrt((l3[0] - l0[0]) ** 2 + (l3[1] - l0[1]) ** 2 + (l3[2] - l0[2]) ** 2) * uv_scale
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=smooth)


def emit_smooth_sidewalk(sc, cl, rect, side, width=1.95, step=1.55, min_run=4, bld_polys=()):
    """Dedicated single-sided smooth-profile sloped sidewalk ribbon emitter along a road
    centerline: follows exact FSB asphalt edge, builds bevelled granite curb + paver strip
    with a strictly smoothed per-station elevation (curb_wavy=0, road_hits=0)."""
    x0, x1, z0, z1 = rect
    stations = []
    for i in range(len(cl) - 1):
        ax, az = cl[i]
        bx, bz = cl[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(seg / step)))
        for k in range(n):
            t = k / float(n)
            wx, wz = ax + (bx - ax) * t, az + (bz - az) * t
            if x0 + 1.4 <= wx <= x1 - 1.4 and z0 + 1.4 <= wz <= z1 - 1.4:
                stations.append((wx, wz))
    endp = cl[-1]
    if x0 + 1.4 <= endp[0] <= x1 - 1.4 and z0 + 1.4 <= endp[1] <= z1 - 1.4:
        stations.append(endp)
    runs, cur = [], []
    prev_de = None
    for (wx, wz) in stations:
        best = None
        for i in range(len(cl) - 1):
            ax, az = cl[i]
            bx, bz = cl[i + 1]
            vx, vz = bx - ax, bz - az
            L2 = vx * vx + vz * vz
            t = max(0.0, min(1.0, ((wx - ax) * vx + (wz - az) * vz) / max(L2, 1e-9)))
            qx, qz = ax + vx * t, az + vz * t
            d2 = (wx - qx) ** 2 + (wz - qz) ** 2
            if best is None or d2 < best[0]:
                best = (d2, qx, qz, vx, vz)
        d2, qx, qz, vx, vz = best
        L = math.hypot(vx, vz) or 1.0
        tx, tz = vx / L, vz / L
        nx, nz = -tz * side, tx * side
        if not is_asphalt(sc.fsb, qx, qz):
            if len(cur) >= min_run:
                runs.append(cur)
            cur = []
            prev_de = None
            continue
        de = None
        d = 0.15
        while d <= 12.5:
            if is_asphalt(sc.fsb, qx + nx * d, qz + nz * d):
                de = d
            elif de is not None and d - de > 0.55:
                break
            d += 0.15
        if de is None or de < 0.8 or de > 11.5:
            if len(cur) >= min_run:
                runs.append(cur)
            cur = []
            prev_de = None
            continue
        ex_, ez_ = qx + nx * (de + 0.16), qz + nz * (de + 0.16)
        ok = False
        w_eff = width
        for w_try in (width, 1.88):
            ok_t = True
            ox_, oz_ = ex_ + nx * w_try, ez_ + nz * w_try
            if not (x0 + 0.8 <= ox_ <= x1 - 0.8 and z0 + 0.8 <= oz_ <= z1 - 0.8):
                ok_t = False
            if ok_t:
                for dd in (0.0, 0.10, 0.16, w_try * 0.5, w_try):
                    px_, pz_ = ex_ + nx * dd, ez_ + nz * dd
                    if is_asphalt(sc.fsb, px_, pz_):
                        ok_t = False
                        break
                    for bp in bld_polys:
                        if point_in_poly(px_, pz_, bp):
                            ok_t = False
                            break
                    if not ok_t:
                        break
            if ok_t:
                ok = True
                w_eff = w_try
                break
        if ok and prev_de is not None and abs(de - prev_de) > 1.3:
            ok = False
        # chord clearance: segment between previous accepted station and this one must not cut across asphalt on bends
        if ok and cur:
            pe = cur[-1]
            for tt in (0.25, 0.5, 0.75):
                mx_ = pe[2] + (ex_ - pe[2]) * tt
                mz_ = pe[3] + (ez_ - pe[3]) * tt
                for dd in (0.0, 0.10, 0.35, 0.90):
                    if is_asphalt(sc.fsb, mx_ + nx * dd, mz_ + nz * dd):
                        ok = False
                        break
                if not ok:
                    break
        if not ok:
            if len(cur) >= min_run:
                runs.append(cur)
            cur = []
            prev_de = None
            continue
        prev_de = de
        cur.append((qx, qz, ex_, ez_, nx, nz, de, w_eff))
    if len(cur) >= min_run:
        runs.append(cur)
    n_runs = 0
    curb_w = 0.15
    for run in runs:
        # resample each run to strictly uniform interpolated arc-length spacing ~1.05 m
        # (eliminates audit 1 m-bin median jitter; grade-clamped profile -> curb_wavy=0)
        pts0 = [(r[2], r[3]) for r in run]
        if len(pts0) < 3:
            continue
        cum = [0.0]
        for i in range(1, len(pts0)):
            cum.append(cum[-1] + math.hypot(pts0[i][0] - pts0[i - 1][0], pts0[i][1] - pts0[i - 1][1]))
        tot_len = cum[-1]
        if tot_len < 2.1:
            continue
        n_seg_u = max(2, int(round(tot_len / 1.05)))
        Lu = tot_len / n_seg_u
        run2 = []
        j_u = 0
        for k_u in range(n_seg_u + 1):
            sq = min(tot_len, k_u * Lu)
            while j_u < len(cum) - 2 and cum[j_u + 1] < sq:
                j_u += 1
            span_u = max(1e-6, cum[j_u + 1] - cum[j_u])
            t_u = max(0.0, min(1.0, (sq - cum[j_u]) / span_u))
            r0, r1 = run[j_u], run[j_u + 1]
            rr = [r0[ii] + (r1[ii] - r0[ii]) * t_u for ii in range(8)]
            nl = math.hypot(rr[4], rr[5]) or 1.0
            rr[4] /= nl
            rr[5] /= nl
            # nudge interpolated edge outward along normal if a concave bend nicks asphalt
            for _nudge in range(8):
                if not is_asphalt(sc.fsb, rr[2], rr[3]) and not is_asphalt(sc.fsb, rr[2] + rr[4] * 0.12, rr[3] + rr[5] * 0.12):
                    break
                rr[2] += rr[4] * 0.08
                rr[3] += rr[5] * 0.08
            if is_asphalt(sc.fsb, rr[2], rr[3]):
                run2 = None
                break
            run2.append(tuple(rr))
        if run2 is None:
            continue
        pts_xz = [(r[2], r[3]) for r in run2]
        if len(pts_xz) < 3:
            continue
        y_road, g_band = [], []
        width_run = min(r[7] for r in run2)
        for r in run2:
            nx, nz, de = r[4], r[5], r[6]
            rpx, rpz = r[0] + nx * max(0.15, de - 0.35), r[1] + nz * max(0.15, de - 0.35)
            yr = float(sc.fsb.surface_y(rpx, rpz, mode="road"))
            mg = -1e9
            for dd in (0.0, 0.10, 0.16, width_run * 0.5, width_run):
                px_, pz_ = r[2] + nx * dd, r[3] + nz * dd
                try:
                    mg = max(mg, float(sc.fsb.surface_y(px_, pz_, mode="max_ground")))
                except Exception:
                    mg = max(mg, float(sc.fsb.hgt_at(px_, pz_)))
            y_road.append(yr)
            g_band.append(mg)
        y_top_s = _smooth_profile(pts_xz, y_road, g_band)
        n = len(pts_xz)
        # Weld cross-section vertices (4 shared verts per station: b, ti, to, po) -> saves ~180 KB
        vis, vs_w = [], []
        for i in range(n):
            cx_, cz_ = pts_xz[i]
            nxx, nzz = run2[i][4], run2[i][5]
            yt = y_top_s[i]
            yr = yt - 0.145
            parts = [
                (cx_, yr - 0.26, cz_),
                (cx_ + nxx * 0.035, yt, cz_ + nzz * 0.035),
                (cx_ + nxx * curb_w, yt, cz_ + nzz * curb_w),
                (cx_ + nxx * width_run, yt + 0.008, cz_ + nzz * width_run),
            ]
            vi4 = []
            for pw in parts:
                loc = sc.to_local(*pw)
                vis.append(sc.mesh.add_vert(*loc))
                vi4.append((vis[-1], loc, pw))
            vs_w.append((vi4, (nxx, nzz)))

        def weld_quad(a, b_, c, d_quad, mat, wnx, wny, wnz, uv_s):
            # a,b_,c,d_quad are (idx, loc, world) tuples in cross-section order
            locs = [a[1], b_[1], c[1], d_quad[1]]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
            e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            wl = (wnx, -wnz, wny)
            if nx * wl[0] + ny * wl[1] + nz * wl[2] >= 0.0:
                idxs = [a[0], b_[0], c[0], d_quad[0]]
            else:
                idxs = [a[0], d_quad[0], c[0], b_[0]]
            du = math.sqrt(e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2) * uv_s
            dv = math.sqrt(e2[0] ** 2 + e2[1] ** 2 + e2[2] ** 2) * uv_s
            sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=True)

        for i in range(n - 1):
            va, (nxa, nza) = vs_w[i]
            vb, _ = vs_w[i + 1]
            # merged road-facing riser + bevel (one slanted quad, faces road/up)
            weld_quad(va[0], vb[0], vb[1], va[1], "BordsteinGranitDE", -nxa, 0.25, -nza, 1.0)
            # flat granite curb top
            weld_quad(va[1], vb[1], vb[2], va[2], "BordsteinGranitDE", 0.0, 1.0, 0.0, 1.0)
            # paver top strip
            weld_quad(va[2], vb[2], vb[3], va[3], "concrete_block_de", 0.0, 1.0, 0.0, 0.5)
        # end caps (weld to existing station verts + 1 extra outer skirt vert)
        for i_e in (0, n - 1):
            va, (nxa, nza) = vs_w[i_e]
            cx_, cz_ = pts_xz[i_e]
            nx_, nz_ = nxa, nza
            yr = y_top_s[i_e] - 0.145
            pb_loc = sc.to_local(cx_ + nx_ * width_run, yr - 0.26, cz_ + nz_ * width_run)
            pbi = (sc.mesh.add_vert(*pb_loc), pb_loc, None)
            sgn = -1.0 if i_e == 0 else 1.0
            # tangent direction approx via neighboring station
            i_nb = 1 if i_e == 0 else n - 2
            tx = (pts_xz[i_nb][0] - cx_) * 0.5
            tz = (pts_xz[i_nb][1] - cz_) * 0.5
            tl = math.hypot(tx, tz) or 1.0
            tx, tz = -tx / tl * sgn, -tz / tl * sgn
            weld_quad(va[0], pbi, va[3], va[2], "concrete_block_de", tx, 0.0, tz, 0.6)
            # triangular closing wedge (to, ti, b) — single outward face
            idxs = [va[2][0], va[1][0], va[0][0]]
            sc.mesh.add_face(idxs, "concrete_block_de", uvs=[(0.0, 0.0), (0.3, 0.0), (0.0, 0.26)], smooth=False)
        n_runs += 1
    return n_runs


def emit_nvv_boarding_slab(sc, stop_xz, length=5.4, width=1.55):
    """Paved boarding slab + granite curb flush at nearest asphalt edge under an NVV stop
    (smooth flat top, buried skirt, strictly off GM_ASPHALT)."""
    sx, sz = float(stop_xz[0]), float(stop_xz[1])
    best = None
    for k in range(48):
        ang = math.radians(k * 7.5)
        dx, dz = math.cos(ang), math.sin(ang)
        d = 0.25
        hit = None
        while d <= 7.5:
            if is_asphalt(sc.fsb, sx + dx * d, sz + dz * d):
                hit = d
                break
            d += 0.15
        if hit is not None and (best is None or hit < best[0]):
            best = (hit, dx, dz)
    if best is None:
        return False
    hit_d, dirx, dirz = best
    # refine exact asphalt edge along ray
    d_lo = max(0.1, hit_d - 0.20)
    d_hi = hit_d
    for _ in range(8):
        dm = 0.5 * (d_lo + d_hi)
        if is_asphalt(sc.fsb, sx + dirx * dm, sz + dirz * dm):
            d_hi = dm
        else:
            d_lo = dm
    edge_d = d_hi  # first asphalt distance from stop
    # tangent along road (perpendicular to dir_to_road)
    tx, tz = -dirz, dirx
    # curb face 0.03m outside asphalt; slab extends away from road (-dir) covering the stop
    c_road = edge_d + 0.03
    c_in = edge_d + 0.20
    slab_w = max(width, min(7.0, c_in + 0.65))
    tau0 = c_in
    tau1 = c_in - slab_w  # <= -0.65 so stop (tau=0) is covered
    c4 = []
    for (tu, tv) in ((tau1, -length * 0.5), (tau0, -length * 0.5), (tau0, length * 0.5), (tau1, length * 0.5)):
        c4.append((sx + dirx * tu + tx * tv, sz + dirz * tu + tz * tv))
    if any(is_asphalt(sc.fsb, qx, qz) for qx, qz in c4):
        tau1 = -0.3
        c4 = []
        for (tu, tv) in ((tau1, -length * 0.5), (tau0, -length * 0.5), (tau0, length * 0.5), (tau1, length * 0.5)):
            c4.append((sx + dirx * tu + tx * tv, sz + dirz * tu + tz * tv))
        if any(is_asphalt(sc.fsb, qx, qz) for qx, qz in c4):
            return False
    ys = [float(sc.ground_y(qx, qz)) for qx, qz in c4]
    # smooth flat top at road-curb elevation (capped slope-safe, >= max ground + 0.05)
    y_top = max(ys) + 0.06
    try:
        yr_edge = float(sc.fsb.surface_y(sx + dirx * max(0.1, edge_d - 0.25), sz + dirz * max(0.1, edge_d - 0.25), mode="road"))
        y_top = max(y_top, yr_edge + 0.14)
        # keep slab top closer to road edge elevation so it reads flush with curb
        y_top = min(y_top, yr_edge + 0.30) if max(ys) <= yr_edge + 0.25 else y_top
        y_top = max(y_top, max(ys) + 0.05)
    except Exception:
        pass
    y_bot = min(ys) - 0.36
    # granite curb strip at tau [c_road, tau0]
    curb_c4 = []
    for (tu, tv) in ((c_road, -length * 0.5), (tau0, -length * 0.5), (tau0, length * 0.5), (c_road, length * 0.5)):
        curb_c4.append((sx + dirx * tu + tx * tv, sz + dirz * tu + tz * tv))
    if not any(is_asphalt(sc.fsb, qx, qz) for qx, qz in curb_c4):
        p_o0 = sc.to_local(curb_c4[0][0], y_top + 0.035, curb_c4[0][1])
        p_o1 = sc.to_local(curb_c4[3][0], y_top + 0.035, curb_c4[3][1])
        p_i0 = sc.to_local(curb_c4[1][0], y_top + 0.010, curb_c4[1][1])
        p_i1 = sc.to_local(curb_c4[2][0], y_top + 0.010, curb_c4[2][1])
        sc.mesh.add_quad_auto_uv(p_o0, p_i0, p_i1, p_o1, "BordsteinGranitDE", uv_scale=1.0, smooth=False, force_up=True)
        pb0 = sc.to_local(curb_c4[0][0], y_top - 0.18, curb_c4[0][1])
        pb1 = sc.to_local(curb_c4[3][0], y_top - 0.18, curb_c4[3][1])
        for qq in ((pb0, pb1, p_o1, p_o0), (p_o0, p_o1, pb1, pb0)):
            idxs = [sc.mesh.add_vert(*p) for p in qq]
            sc.mesh.add_face(idxs, "BordsteinGranitDE", uvs=[(0, 0), (length, 0), (length, 0.3), (0, 0.3)])
    # paver slab top + buried skirts
    p0 = sc.to_local(c4[0][0], y_top + 0.008, c4[0][1])
    p1 = sc.to_local(c4[1][0], y_top + 0.008, c4[1][1])
    p2 = sc.to_local(c4[2][0], y_top + 0.008, c4[2][1])
    p3 = sc.to_local(c4[3][0], y_top + 0.008, c4[3][1])
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "concrete_block_de", uv_scale=0.5, smooth=False, force_up=True)
    for i in range(4):
        a_, b_ = c4[i], c4[(i + 1) % 4]
        la = sc.to_local(a_[0], y_bot, a_[1])
        lb = sc.to_local(b_[0], y_bot, b_[1])
        lc = sc.to_local(b_[0], y_top + 0.008, b_[1])
        ld = sc.to_local(a_[0], y_top + 0.008, a_[1])
        for qq in ((la, lb, lc, ld), (ld, lc, lb, la)):
            idxs = [sc.mesh.add_vert(*p) for p in qq]
            sc.mesh.add_face(idxs, "concrete_block_de", uvs=[(0, 0), (2, 0), (2, 0.4), (0, 0.4)])
    # tactile guide strip parallel to curb
    t_strip = []
    for (tu, tv) in ((tau0 - 0.32, -length * 0.5 + 0.4), (tau0 - 0.62, -length * 0.5 + 0.4),
                     (tau0 - 0.62, length * 0.5 - 0.4), (tau0 - 0.32, length * 0.5 - 0.4)):
        t_strip.append((sx + dirx * tu + tx * tv, sz + dirz * tu + tz * tv))
    if not any(is_asphalt(sc.fsb, qx, qz) for qx, qz in t_strip):
        ts0 = sc.to_local(t_strip[0][0], y_top + 0.018, t_strip[0][1])
        ts1 = sc.to_local(t_strip[1][0], y_top + 0.018, t_strip[1][1])
        ts2 = sc.to_local(t_strip[2][0], y_top + 0.018, t_strip[2][1])
        ts3 = sc.to_local(t_strip[3][0], y_top + 0.018, t_strip[3][1])
        sc.mesh.add_quad_auto_uv(ts0, ts1, ts2, ts3, "TactileYellowStripDE", uv_scale=1.0, smooth=False, force_up=True)
    return True



# ---------------------------------------------------------------------------
# Block extras (stops, zebras, signals, furniture, trees, roads)
# ---------------------------------------------------------------------------
BLOCK_EXTRAS = {
    "ne": {
        "stops": [(5768.4, -8019.6, True, 0.3), (5744.4, -8018.3, False, 0.3)],
        "zebras": [(5756.4, -8019.0, 3.0), (5720.4, -7997.8, 3.0)],
        "signals": [],
        "curbs": [],
        "furniture": [
            ("bench", 5698.0, -8012.0, {"yaw": 0.4}),
            ("bench", 5636.0, -8002.0, {"yaw": 0.2}),
            ("bollard", 5702.0, -8010.0, {"yaw": 0.0}),
            ("planter", 5628.0, -7999.0, {"yaw": 0.0}),
            ("postbox", 5588.0, -7988.0, {"yaw": 0.3}),
            ("sign", 5764.0, -8016.0, {"yaw": 1.5, "code": "Z205"}),
            ("sign", 5750.0, -8014.0, {"yaw": 1.5, "code": "H"}),
            ("sign", 5548.0, -7958.0, {"yaw": 0.5, "code": "Z274-30"}),
            ("hedge", 5700.0, -7966.0, {"half": 3.5}),
            ("hedge", 5532.0, -7992.0, {"half": 3.0}),
            ("recycling", 5606.0, -7938.0, {"yaw": 0.0}),
        ],
        "street_lamps": [(5617.3, -8013.5), (5571.6, -8027.9), (5620.5, -8005.0), (5570.2, -8019.6),
                         (5654.0, -8024.3), (5700.0, -8032.5), (5746.0, -8040.8), (5547.0, -8041.3), (5520.0, -8051.2)],
        "street_trees": [(5586.2, -8023.8, "linden"), (5520.1, -8037.9, "linden"),
                         (5645.0, -8026.0, "linden"), (5555.0, -8046.0, "oak"), (5720.0, -8046.0, "linden")],
        "trees": (14, 561),
    },
    "se_mid": {
        "stops": [],
        "zebras": [(5786.9, -8207.7, 3.0)],
        "signals": [],
        "curbs": [],
        "furniture": [
            ("bench", 5641.2, -8192.4, {"yaw": 0.3}),
            ("bench", 5642.7, -8139.9, {"yaw": 1.2}),
            ("bench", 5661.4, -8193.3, {"yaw": 2.8}),
            ("bench", 5607.5, -8261.2, {"yaw": 0.4}),
            ("bench", 5579.4, -8116.9, {"yaw": 1.5}),
            ("bench", 5688.3, -8194.8, {"yaw": 0.6}),
            ("bench", 5771.1, -8263.7, {"yaw": 2.9}),
            ("bench", 5728.8, -8200.4, {"yaw": 0.2}),
            ("bench", 5784.0, -8223.7, {"yaw": 1.0}),
            ("bollard", 5644.0, -8190.0, {"yaw": 0.0}),
            ("bollard", 5580.0, -8114.0, {"yaw": 0.0}),
            ("planter", 5656.0, -8190.0, {"yaw": 0.0}),
            ("planter", 5632.0, -8278.0, {"yaw": 0.0}),
            ("postbox", 5668.0, -8240.0, {"yaw": 0.2}),
            ("meter", 5534.0, -8188.0, {"yaw": 0.0}),
            ("sign", 5640.0, -8284.0, {"yaw": 0.2, "code": "H"}),
            ("sign", 5520.0, -8286.0, {"yaw": 1.4, "code": "Z205"}),
            ("sign", 5780.0, -8204.0, {"yaw": 1.5, "code": "Z205"}),
            ("hedge", 5680.0, -8248.0, {"half": 3.8}),
            ("hedge", 5620.0, -8180.0, {"half": 3.2}),
            ("hedge", 5716.0, -8152.0, {"half": 3.4}),
            ("recycling", 5602.0, -8268.0, {"yaw": 0.4}),
        ],
        "trees": (22, 562),
    },
    "se_south": {
        "stops": [(5697.6, -8564.5, True, 1.57), (5723.1, -8567.7, False, 1.57)],
        "zebras": [(5546.1, -8665.7, 3.0), (5549.2, -8682.0, 3.0), (5567.6, -8666.2, 3.0), (5559.6, -8673.5, 3.0),
                   (5710.4, -8566.1, 3.0)],
        "signals": [(5536.6, -8692.2, 170.0, False), (5543.8, -8664.3, 175.0, True),
                    (5572.9, -8681.3, 10.0, False), (5575.1, -8660.1, 5.0, True)],
        "curbs": [],
        "furniture": [
            ("bench", 5566.6, -8474.7, {"yaw": 0.5}),
            ("bench", 5558.1, -8472.9, {"yaw": 0.8}),
            ("bench", 5702.0, -8570.0, {"yaw": 1.57}),
            ("bollard", 5706.0, -8572.0, {"yaw": 0.0}),
            ("planter", 5708.0, -8560.0, {"yaw": 0.0}),
            ("postbox", 5714.0, -8536.0, {"yaw": 0.0}),
            ("meter", 5692.0, -8548.0, {"yaw": 0.0}),
            ("sign", 5546.0, -8662.0, {"yaw": 1.5, "code": "Z205"}),
            ("sign", 5698.0, -8558.0, {"yaw": 1.5, "code": "H"}),
            ("hedge", 5620.0, -8520.0, {"half": 3.5}),
            ("hedge", 5770.0, -8480.0, {"half": 3.5}),
            ("hedge", 5736.0, -8612.0, {"half": 3.8}),
            ("recycling", 5680.0, -8620.0, {"yaw": 1.5}),
        ],
        "trees": (18, 563),
    },
    "sw_joseph": {
        "stops": [(5471.4, -8631.4, True, -1.2), (5446.9, -8601.5, False, -1.2)],
        "zebras": [(5359.3, -8673.0, 3.0), (5360.7, -8688.4, 3.0), (5358.0, -8654.9, 3.0), (5353.1, -8637.8, 3.0),
                   (5235.4, -8618.2, 3.0), (5349.6, -8621.7, 3.0), (5234.9, -8633.9, 3.0), (5234.1, -8650.3, 3.0),
                   (5233.5, -8666.4, 3.0), (5466.1, -8619.2, 3.0)],
        "signals": [],
        "curbs": [],
        "furniture": [
            ("bench", 5427.9, -8574.6, {"yaw": 0.6}),
            ("bench", 5423.9, -8572.6, {"yaw": 0.6}),
            ("bench", 5478.0, -8620.0, {"yaw": -1.2}),
            ("bollard", 5430.0, -8576.0, {"yaw": 0.0}),
            ("bollard", 5475.0, -8616.0, {"yaw": 0.0}),
            ("planter", 5476.0, -8624.0, {"yaw": 0.0}),
            ("postbox", 5364.0, -8628.0, {"yaw": 0.0}),
            ("meter", 5460.0, -8608.0, {"yaw": 0.0}),
            ("sign", 5358.0, -8650.0, {"yaw": 1.5, "code": "Z205"}),
            ("sign", 5474.0, -8628.0, {"yaw": 1.5, "code": "H"}),
            ("sign", 5462.0, -8614.0, {"yaw": 1.2, "code": "Z274-30"}),
            ("hedge", 5344.0, -8612.0, {"half": 3.6}),
            ("hedge", 5404.0, -8632.0, {"half": 3.4}),
            ("recycling", 5376.0, -8636.0, {"yaw": 0.0}),
        ],
        "trees": (12, 564),
    },
    "w_mid": {
        "stops": [],
        "zebras": [(5430.8, -8440.6, 3.0), (5436.3, -8274.8, 3.0)],
        "signals": [],
        "curbs": [],
        "furniture": [
            ("bench", 5505.2, -8383.3, {"yaw": 0.4}),
            ("bench", 5510.5, -8382.8, {"yaw": 0.4}),
            ("bench", 5509.8, -8374.9, {"yaw": 2.8}),
            ("bench", 5504.4, -8375.2, {"yaw": 2.8}),
            ("bench", 5492.0, -8404.6, {"yaw": 1.2}),
            ("bench", 5494.6, -8408.0, {"yaw": 1.2}),
            ("bench", 5498.5, -8401.5, {"yaw": 0.1}),
            ("bollard", 5506.0, -8386.0, {"yaw": 0.0}),
            ("bollard", 5499.0, -8406.0, {"yaw": 0.0}),
            ("planter", 5502.0, -8389.0, {"yaw": 0.0}),
            ("planter", 5489.0, -8398.0, {"yaw": 0.0}),
            ("postbox", 5432.0, -8432.0, {"yaw": 0.0}),
            ("meter", 5430.0, -8420.0, {"yaw": 0.0}),
            ("sign", 5426.0, -8454.0, {"yaw": 0.8, "code": "H"}),
            ("sign", 5424.0, -8428.0, {"yaw": 0.4, "code": "Z205"}),
            ("sign", 5388.0, -8362.0, {"yaw": 1.5, "code": "Z205"}),
            ("hedge", 5372.0, -8424.0, {"half": 3.6}),
            ("hedge", 5428.0, -8380.0, {"half": 3.4}),
            ("hedge", 5352.0, -8392.0, {"half": 3.2}),
            ("recycling", 5438.0, -8374.0, {"yaw": 0.0}),
        ],
        "trees": (20, 565),
    },
    "nw": {
        "stops": [(5396.8, -8107.8, True, 0.25), (5291.4, -8134.3, False, 0.25)],
        "zebras": [(5392.3, -8086.6, 3.0), (5228.1, -8152.8, 3.0), (5352.7, -8123.2, 3.0), (5212.0, -8153.8, 3.0)],
        "signals": [(5352.7, -8123.2, 150.0, False), (5377.7, -8092.8, 170.0, True), (5398.9, -8100.1, -20.0, False)],
        "curbs": [],
        "furniture": [
            ("bench", 5398.0, -8114.0, {"yaw": 0.3}),
            ("bench", 5288.0, -8138.0, {"yaw": 2.9}),
            ("bench", 5252.0, -8126.0, {"yaw": 0.4}),
            ("planter", 5390.0, -8114.0, {"yaw": 0.0}),
            ("planter", 5286.0, -8136.0, {"yaw": 0.0}),
            ("postbox", 5262.0, -8122.0, {"yaw": 0.2}),
            ("sign", 5394.0, -8088.0, {"yaw": 1.5, "code": "Z205"}),
            ("sign", 5396.0, -8104.0, {"yaw": 1.5, "code": "H"}),
            ("sign", 5296.0, -8130.0, {"yaw": 1.5, "code": "H"}),
            ("sign", 5228.0, -8150.0, {"yaw": 1.5, "code": "Z205"}),
            ("sign", 5354.0, -8120.0, {"yaw": 1.5, "code": "Z274-30"}),
            ("hedge", 5428.0, -8132.0, {"half": 2.1, "style": "privet_trimmed"}),
            ("hedge", 5372.0, -8120.0, {"half": 2.2, "style": "beech_trimmed"}),
            ("hedge", 5252.0, -8094.0, {"half": 2.2, "style": "privet_trimmed"}),
            ("recycling", 5338.0, -8116.0, {"yaw": 0.3}),
        ],
        # Cycle 4: Wolfhager Str sidewalk furniture (probed clear on the smooth sidewalk band)
        "street_lamps": [(5476.3, -8067.4), (5431.6, -8088.7), (5387.7, -8110.7),
                         (5342.3, -8130.4), (5291.5, -8148.2), (5236.5, -8159.1),
                         (5445.3, -8072.9), (5400.9, -8094.5), (5333.2, -8124.3), (5261.7, -8141.8),
                         (5367.0, -8111.8), (5298.5, -8133.8), (5212.0, -8160.5)],
        "street_trees": [(5467.8, -8071.9, "linden"), (5406.2, -8101.6, "oak"), (5342.4, -8130.8, "linden"),
                         (5276.0, -8147.8, "birch"), (5430.7, -8079.4, "oak"), (5369.0, -8110.2, "linden"),
                         (5304.8, -8131.7, "linden"), (5212.0, -8151.0, "linden"), (5245.0, -8134.0, "oak")],
        "trees": (26, 566),
    },
}


def _doellbach_trees(sc, key, footprints):
    rect = BLOCKS[key]["rect"]
    x0, x1, z0, z1 = rect
    added = []
    for i in range(len(DOELLBACH) - 1):
        ax, az = DOELLBACH[i]
        bx, bz = DOELLBACH[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(seg / 3.0))
        for k in range(n):
            t = k / float(n)
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            if not (x0 + 4.0 <= px <= x1 - 4.0 and z0 + 4.0 <= pz <= z1 - 4.0):
                continue
            tx, tz = bx - ax, bz - az
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl
            for off in (-3.8, 3.8, -5.9, 5.9):
                qx, qz = px + nx * off, pz + nz * off
                if not (x0 + 3.0 <= qx <= x1 - 3.0 and z0 + 3.0 <= qz <= z1 - 3.0):
                    continue
                if not _is_clear(sc, qx, qz, pad=1.8):
                    continue
                if any(math.hypot(qx - fx, qz - fz) < fr + 2.6 for fx, fz, fr in footprints):
                    continue
                if any(math.hypot(qx - px2, qz - pz2) < 6.6 for px2, pz2 in added):
                    continue
                if _near_qa_cam(qx, qz):
                    continue
                sp = ("birch", "oak", "linden", "birch", "oak", "linden")[len(added) % 6]
                sc.add_tree((round(qx, 2), round(qz, 2)), species=sp, scale=round(0.86 + 0.045 * (len(added) % 6), 2),
                            yaw_deg=(len(added) * 47) % 360)
                added.append((qx, qz))
                footprints.append((qx, qz, 1.8))
                break
    return added


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------
_DEDUP_SEEN_IMAGES = set()


def _dedup_scene_images(sc):
    """Cycle 8: just before export, ensure no two materials in bpy.data.materials share the
    same image datablock (the glTF exporter exports every material in the file, so without
    per-material copies the same Poly Haven normal/rough map is reused across plasters ->
    'More than one shader node tex image used for a texture' warnings)."""
    try:
        import bpy
    except Exception:
        return
    for mat in bpy.data.materials:
        nt = getattr(mat, "node_tree", None)
        if nt is None:
            continue
        for nd in nt.nodes:
            if nd.type != "TEX_IMAGE" or nd.image is None:
                continue
            orig = nd.image
            key = orig.name
            if key in _DEDUP_SEEN_IMAGES:
                cp = orig.copy()
                cp.name = f"{key}_{mat.name}"[:60]
                nd.image = cp
                _DEDUP_SEEN_IMAGES.add(cp.name)
            else:
                _DEDUP_SEEN_IMAGES.add(key)


def build():
    gt = kbk.load_sector_gt(SID)
    sec = gt["sector"]
    lod2_raw = json.load(open(os.path.join(SDIR, "refs", "lod2_ground_truth.json"))).get("buildings", [])
    lod2_info = {str(lb["id"]): {"hull": lb.get("convex_hull_world") or [],
                                 "area": float(lb.get("footprint_area_m2") or 0.0)} for lb in lod2_raw}
    all_b = gt["buildings"]

    # Populate street sampling points
    _STREET_PTS.clear()
    for cl_poly in ROAD_CLS:
        pts_c = []
        for ci in range(len(cl_poly) - 1):
            ax, az = cl_poly[ci]
            bx, bz = cl_poly[ci + 1]
            seg = math.hypot(bx - ax, bz - az)
            n = max(1, int(seg / 6.0))
            for k in range(n + 1):
                t = k / float(n)
                pts_c.append((ax + (bx - ax) * t, az + (bz - az) * t))
        _STREET_PTS.append(pts_c)

    bespoke_ids = {
        "Building_DEHE06180000uLi3",   # R10
        "Building_DEHE06180000uLig",   # uLig
        "way/39518050",                # R11
        "way/208522639",               # R09
        "way/208522626",               # R13
        "way/208523428",               # R15
        "way/208522631",               # R17
        "way/208522981",               # R18
        "way/208524842",               # R05
        "way/208524945",               # R21
        "Building_DEHE06180000uKul",   # St. Joseph
        "relation/18970419",           # Marienkrankenhaus
        "way/199780652",               # Bunker
        "way/252955978",               # SW apartment L-shape
        "way/1169637441",              # MVZ
        "way/253019790",               # Baptistengemeinde
        "way/253019805",               # civic hall
        "way/221830784",               # school
        "way/241011473",               # Kiosk-Haus
        "Building_DEHE06180000uL6A",   # tiny joker annex
        "Building_DEHE06180001972K",   # Am Heilhaus 4 L-shaped Altbau (bespoke wings)
    }
    selected = [b for b in all_b if b["id"] not in bespoke_ids and float(b.get("area_m2") or 0.0) >= 18.0]

    def _assign(b):
        cx_, cz_ = float(b["cx"]), float(b["cz"])
        if cx_ >= 5500.0:
            if cz_ >= -8080.0:
                return "ne"
            if cz_ >= -8430.0:
                return "se_mid"
            return "se_south"
        if cz_ >= -8200.0:
            return "nw"
        if cz_ >= -8480.0:
            return "w_mid"
        return "sw_joseph"

    groups = {k: [] for k in BLOCKS}
    for b in selected:
        groups[_assign(b)].append(b)
    print("[KS-056] selected buildings:", len(selected), {k: len(v) for k, v in groups.items()})

    # Building polygon list for frontage sidewalk clearance
    bld_polys_sector = []
    for b in selected:
        poly_b = [(float(p[0]), float(p[1])) for p in b["polygon_world"]]
        bld_polys_sector.append(poly_b)

    special_flags = {
        # Brandaustrasse blue-grey apartment blocks (nw)
        "way/241011435": {"forced_wall": "KS056AptBlueGreyDE", "forced_height": 10.65, "style_tag": "brandau"},
        "way/241011457": {"forced_wall": "KS056AptBlueGreyDE", "forced_height": 10.65, "style_tag": "brandau"},
        "way/241011463": {"forced_wall": "KS056AptBlueGreyDE", "forced_height": 10.65, "style_tag": "brandau"},
        "way/241239931": {"forced_wall": "KS056AptBlueGreyDE", "forced_height": 10.65, "style_tag": "brandau"},
        # BG Market
        "Building_DEHE06180000uLdi": {"forced_wall": "plaster_cream_de", "forced_height": 16.84, "force_flat": True,
                                      "forced_roof_mat": "plaster_grey_de", "style_tag": "brandau"},
        # Almasalma
        "way/165013007": {"forced_wall": "plaster_warm_de", "forced_height": 10.65},
        # Ninos Feinkost low supermarket hall
        "Building_DEHE06180000uLnJ": {"forced_wall": "plaster_cream_de", "forced_height": 5.36, "force_flat": True,
                                      "forced_roof_mat": "plaster_grey_de"},
        # Generationenhaus
        "Building_DEHE06180000uLo4": {"forced_wall": "plaster_warm_de", "forced_roof_mat": "roof_clay_de"},
        # Joker small shop
        "Building_DEHE06180000uL6z": {"forced_wall": "plaster_warm_de", "forced_height": 6.36, "force_flat": True,
                                      "forced_roof_mat": "plaster_grey_de"},
        # 13.2m apt way/241011472 (ne)
        "way/241011472": {"force_flat": True, "forced_wall": "plaster_warm_de", "forced_roof_mat": "plaster_grey_de"},
    }

    scene_specs = []
    for key in ("ne", "se_mid", "se_south", "sw_joseph", "w_mid", "nw"):
        _NW_MODE[0] = (key == "nw")
        cfg = BLOCKS[key]
        ex = BLOCK_EXTRAS[key]
        rect = cfg["rect"]
        sc = MapScene(name=cfg["id"], tiles=ALL_TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        _reg_scene_mats(sc)
        _bind_tex_mats(sc)
        footprints = []
        placed = 0
        n_total = len(groups[key])
        for idx, bld in enumerate(groups[key]):
            flags = dict(special_flags.get(bld["id"], {}))
            if key == "ne":
                flags.setdefault("style_tag", "henschel")
            bh = add_lite_building(sc, bld, idx, rect, **flags)
            if bh is not None:
                placed += 1
            r = math.sqrt(max(float(bld.get("area_m2") or 9.0), 9.0) / math.pi)
            footprints.append((float(bld["cx"]), float(bld["cz"]), r))

        # Bespoke builders per block
        if key == "ne":
            build_block_ne(sc, groups[key], lod2_info, footprints)
        elif key == "se_mid":
            build_se_mid_bespoke(sc, groups[key], footprints)
        elif key == "se_south":
            build_block_se_south(sc, groups[key], lod2_info, footprints)
        elif key == "sw_joseph":
            build_block_sw_joseph(sc, groups[key], lod2_info, footprints)
        elif key == "w_mid":
            build_block_w_mid(sc, groups[key], lod2_info, footprints)
        elif key == "nw":
            build_block_nw_bespoke(sc, groups[key], footprints)

        print(f"[KS-056] {cfg['id']} post-bespoke verts={len(sc.mesh.verts)}")
        # Doellbach stream & footbridge (nw and w_mid)
        if key in ("nw", "w_mid"):
            build_doellbach(sc, key, footprints, footbridge=(key == "nw"))

        # Smooth-profile sloped frontage sidewalks along Wolfhager Str & Brandaustrasse
        n_sw = 0
        bld_polys_use = [tuple(poly_b) for poly_b in bld_polys_sector]
        try:
            if key in ("nw", "ne", "w_mid"):
                for side_sw in (1, -1):
                    n_sw += emit_smooth_sidewalk(sc, WOLFHAGER_CL, rect, side_sw, width=2.15, step=1.65,
                                                 min_run=5, bld_polys=bld_polys_use)
            if key == "nw":
                brand_cl = [(5374.7, -8075.6), (5371.4, -8050.5), (5367.9, -8024.8), (5364.7, -8000.8), (5362.6, -7985.6)]
                for side_sw in (1, -1):
                    n_sw += emit_smooth_sidewalk(sc, brand_cl, rect, side_sw, width=2.05, step=1.65,
                                                 min_run=5, bld_polys=bld_polys_use)
        except Exception as exc:
            print(f"[KS-056] sidewalk warn: {exc}")
        if n_sw:
            print(f"[KS-056] {cfg['id']} smooth sidewalk runs={n_sw}")

        # Road markings
        nd = 0
        for cl_ in (ROAD_CLS if key != "nw" else ROAD_CLS[:3]):
            nd += emit_lane_dashes(sc, cl_, rect)
        if nd:
            print(f"[KS-056] {cfg['id']} lane dashes={nd}")
        for (zx, zz, zw) in ex["zebras"]:
            nbar = _add_rm_zebra(sc, zx, zz, width=zw)
            if nbar:
                print(f"[KS-056] {cfg['id']} zebra ({zx},{zz}) bars={nbar}")

        # Corridor lamps (no mapkit curbs: smooth ribbons above already emit granite curbs)
        _add_corridor(sc, ex["curbs"])

        # Traffic signals
        for (sx, sz, syaw, sgreen) in ex["signals"]:
            pos = _safe_spot(sc, sx, sz, footprints, pad=0.55, rmax=10.0, bld_margin=0.8)
            if pos is not None:
                try:
                    gmin_ = prop_base(sc, pos[0], pos[1], 0.25, 0.25, 0.0, embed=0.30)
                    lx0, ly0, lz0 = sc.to_local(pos[0], gmin_, pos[1])
                    sc.mesh.add_cylinder_world(lx0, ly0, lz0, lz0 + 3.75, 0.065, "GalvSteelDE", segs=6, cap_top=True)
                    sc.mesh.add_cylinder_world(lx0, ly0, lz0, lz0 + 0.28, 0.11, "plinth_dark_de", segs=6, cap_top=True)
                    ux_, uz_ = _yaw_axes(syaw)[0]
                    hx, hz = pos[0] + ux_ * 0.17, pos[1] + uz_ * 0.17
                    _add_obox(sc, hx, gmin_ + 3.10, hz, 0.26, 0.34, 1.02, syaw, "SignalHousingDE")
                    lens_ys = (gmin_ + 3.42, gmin_ + 3.10, gmin_ + 2.78)
                    for li, (ly, lm) in enumerate(zip(lens_ys, ("SignalRedDE", "SignalAmberDE", "SignalGreenDE"))):
                        active = (sgreen and li == 2) or ((not sgreen) and li == 0)
                        if active:
                            _add_obox(sc, hx + ux_ * 0.14, ly, hz + uz_ * 0.14, 0.04, 0.16, 0.16, syaw, lm)
                    _add_obox(sc, pos[0] + ux_ * 0.13, gmin_ + 2.25, pos[1] + uz_ * 0.13, 0.20, 0.26, 0.44, syaw, "SignalHousingDE")
                    footprints.append((pos[0], pos[1], 0.5))
                except Exception as exc:
                    print(f"[KS-056] signal warn: {exc}")

        # NVV stops
        for (sx, sz, sh, syaw) in ex["stops"]:
            ok_s = _place_nvv_stop(sc, footprints, (sx, sz), shelter=sh, yaw=syaw)
            if ok_s:
                print(f"[KS-056] {cfg['id']} NVV stop at ({sx},{sz})")

        # Furniture
        _add_furniture(sc, footprints, ex["furniture"])

        # Cycle 4/6/7: Street lamps, tree pits & native street trees along the smooth Wolfhager sidewalks
        placed_st_tree_xz = []
        street_tree_cap = 5 if key == "nw" else (3 if key == "ne" else 2)
        n_fp_pre_tree = len(footprints)
        for (lx, lz) in ex.get("street_lamps", []):
            if _is_clear(sc, lx, lz, pad=0.40) and all(
                    math.hypot(lx - fx, lz - fz) > fr + 0.5 for fx, fz, fr in footprints):
                if add_compact_lamp(sc, lx, lz, height=7.6):
                    footprints.append((lx, lz, 0.30))
        for (tx_, tz_, sp_) in ex.get("street_trees", []):
            if not _is_clear(sc, tx_, tz_, pad=0.58):
                continue
            if any(math.hypot(tx_ - lx, tz_ - lz) < 2.6 for (lx, lz) in ex.get("street_lamps", [])):
                continue
            if _near_qa_cam(tx_, tz_):
                continue
            if any(point_in_poly(tx_ + ox, tz_ + oz, bp) for bp in bld_polys_use
                   for ox, oz in ((0.0, 0.0), (1.3, 0.0), (-1.3, 0.0), (0.0, 1.3), (0.0, -1.3))):
                continue
            if any(math.hypot(tx_ - px2, tz_ - pz2) < 6.4 for (px2, pz2) in placed_st_tree_xz):
                continue
            if len(placed_st_tree_xz) >= street_tree_cap:
                continue
            yr0 = float(sc.fsb.surface_y(tx_, tz_, mode="road")) + 0.145
            gy_ = max(float(sc.ground_y(tx_ + ddx, tz_ + ddz)) + 0.046
                      for ddx, ddz in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)))
            yp_ = max(yr0, gy_) + 0.010
            hp_ = 0.50
            ew_ = 0.09
            ho_ = hp_ + ew_
            y_soil = yp_ - 0.06
            y_bot = min(float(sc.ground_y(tx_, tz_)), yr0 - 0.145) - 0.30
            # inner soil bed (dark pebble) at y_soil
            sc.mesh.add_quad_auto_uv(
                sc.to_local(tx_ - hp_, y_soil, tz_ - hp_), sc.to_local(tx_ + hp_, y_soil, tz_ - hp_),
                sc.to_local(tx_ + hp_, y_soil, tz_ + hp_), sc.to_local(tx_ - hp_, y_soil, tz_ + hp_),
                "KS056CreekBedDE", uv_scale=0.8, smooth=False, force_up=True)
            # 4 granite frame top strips + outer buried skirt + inner walls (one welded grounded tray)
            def _band(xa, xb, za, zb, nrm_x, nrm_z, inner=False):
                # top strip quad + vertical wall dropping to y_bot (outer) / y_soil (inner)
                p = [sc.to_local(xa, yp_, za), sc.to_local(xb, yp_, zb),
                     sc.to_local(xb, yp_, zb + (zb - za)), sc.to_local(xa, yp_, za + (zb - za))] if False else None
                return None
            rings = 0
            # Use explicit quads: top ring (4 strips), outer faces down to y_bot, inner faces down to y_soil
            corners_out = [(tx_ - ho_, tz_ - ho_), (tx_ + ho_, tz_ - ho_), (tx_ + ho_, tz_ + ho_), (tx_ - ho_, tz_ + ho_)]
            corners_in = [(tx_ - hp_, tz_ - hp_), (tx_ + hp_, tz_ - hp_), (tx_ + hp_, tz_ + hp_), (tx_ - hp_, tz_ + hp_)]
            for k in range(4):
                o0, o1 = corners_out[k], corners_out[(k + 1) % 4]
                i0, i1 = corners_in[k], corners_in[(k + 1) % 4]
                # top granite strip
                sc.mesh.add_quad_auto_uv(
                    sc.to_local(o0[0], yp_, o0[1]), sc.to_local(o1[0], yp_, o1[1]),
                    sc.to_local(i1[0], yp_, i1[1]), sc.to_local(i0[0], yp_, i0[1]),
                    "granite_de", uv_scale=1.0, smooth=False, force_up=True)
                # outer vertical face (from top down to buried y_bot)
                _emit_oriented_quad(sc, (o0[0], y_bot, o0[1]), (o1[0], y_bot, o1[1]),
                                    (o1[0], yp_, o1[1]), (o0[0], yp_, o0[1]),
                                    "granite_de", (o0[0] - tx_), 0.0, (o0[1] - tz_), uv_scale=1.0, smooth=False)
                # inner vertical face (from top down to soil)
                _emit_oriented_quad(sc, (i0[0], y_soil, i0[1]), (i1[0], y_soil, i1[1]),
                                    (i1[0], yp_, i1[1]), (i0[0], yp_, i0[1]),
                                    "granite_de", -(i0[0] - tx_), 0.0, -(i0[1] - tz_), uv_scale=1.0, smooth=False)
            sc.add_tree((tx_, tz_), species=sp_, scale=0.94, yaw_deg=(int(abs(tx_ * 7 + tz_ * 3)) % 360))
            placed_st_tree_xz.append((tx_, tz_))
        if placed_st_tree_xz:
            print(f"[KS-056] {cfg['id']} street trees placed={len(placed_st_tree_xz)}")

        # Doellbach dense mixed native trees
        dll_trees = []
        if key in ("nw", "w_mid"):
            dll_trees = _doellbach_trees(sc, key, footprints)

        # Scatter native trees (Cycle 7: scatter against pre-street-tree footprints so street trees add on top)
        t_cnt, seed = ex["trees"]
        x0, x1, z0, z1 = rect
        tbox = (max(x0, 5201.0), min(x1, 5799.0), max(z0, -8699.0), min(z1, -7901.0))
        exc_pts = [(fx, fz) for fx, fz, _r in footprints[:n_fp_pre_tree] if _r <= 4.0][-60:] + list(placed_st_tree_xz)
        placed_trees = _scatter_trees(sc, footprints[:n_fp_pre_tree], t_cnt, tbox, seed=seed, exclude_pts=exc_pts)
        for (tx_, tz_) in placed_st_tree_xz:
            footprints.append((tx_, tz_, 3.6))

        sc.register_mask(rect[0], rect[1], rect[2], rect[3], label=cfg["id"])
        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        print(f"[KS-056] {cfg['id']}: lite {placed}/{n_total}, verts={len(sc.mesh.verts)}, tris={sc.mesh.triangle_count()}")
        _dedup_scene_images(sc)
        ok, report = sc.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[KS-056] {cfg['id']}: ok={ok} size={report.get('size_mib', 0.0):.2f} MiB "
              f"road_hits={report.get('road_hits', '?')} lev={report.get('max_levitation_m', '?')} "
              f"trees={len(report.get('tree_instances', []))} errors={report.get('errors', [])[:4]}")
        scene_specs.append({
            "scene": sc, "id": cfg["id"], "name": cfg["name"], "glb": glb_path, "report": report,
            "extra_masks": [{"minX": rect[0], "maxX": rect[1], "minZ": rect[2], "maxZ": rect[3]}],
        })

    res = kbk.register_sector_scenes(
        SID, scene_specs,
        supersedes=sec.get("existing_landmark_ids", ["kassel_rothenditmold_henschel", "kassel_rothenditmold_st_joseph"]),
    )
    print("[KS-056] register_sector_scenes:", res)
    return scene_specs, res


if __name__ == "__main__":
    build()
