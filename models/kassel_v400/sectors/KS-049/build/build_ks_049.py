#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-049 -- Oberzwehren West / Zentrum & Tram Hub (Tier 2, Oberzwehren) Cycle 2 Builder.

Splits KS-049 ([2950,3550] x [-2850,-1650]) into 8 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  1. ks049_tram_hub_thomaskirche   [3220,3550] x [-2850,-2650]: Oberzwehren Mitte tram loop hub
                                     (twin platforms + yellow tactile strips, glass shelters, NVV H
                                     pylons, catenary masts + overhead wires, steel tram rails RM_
                                     decal ribbons, crosswalks, ticket machine, timetable vitrines,
                                     bike racks, benches, planters, bollards), bespoke stone
                                     Thomaskirche (nave, buttresses, arched windows, slate gable roof,
                                     bell tower with 3D beveled clock frames + octagonal slate spire +
                                     gold cross, cobble churchyard apron), bespoke stone church hall
                                     (way/770858081), Brueckenhofstrasse retail (Zur Bitze, MG Kebab).
  2. ks049_altenbaunaer_ost_s      [3220,3550] x [-2650,-2450]: Altenbaunaer Str. East-South spine
                                     (Doehne, Euronics Schaefer, Schlesische Lebensmittel, Sun
                                     Reisebuero, haarwerk, Baroudi Kaeserei, Rotes Haus, TSV 1891),
                                     Kirchbergstrasse & Brandgasse NVV (H) poles, shopfronts + awnings,
                                     sidewalks/curbs, crosswalks, trees, hedges, parked cars.
  3. ks049_altenbaunaer_ost_n      [3220,3550] x [-2450,-2280]: Altenbaunaer Str. East-North
                                     (Brandgasse stop, Sarah Cosmetics, Hair Design Akar, Blumeninsel
                                     K&M, Schlesische Lebensmittel, Praxis fuer Physiotherapie),
                                     continuous shopfront corridor, awnings, sidewalks, trees.
  4. ks049_altenbaunaer_west_s     [2950,3220] x [-2850,-2560]: SW residential quarter, Mattenberg-
                                     strasse / Carlo-Mierendorff-Strasse rows, hedges, trees, lamps.
  5. ks049_altenbaunaer_west_n     [2950,3220] x [-2560,-2280]: Altenbaunaer Str. West tram/bus stop
                                     (platforms, shelters, NVV pylons), Landau, Computerwerkstatt,
                                     Schenkelsbergstrasse stop, Pestalozzischule annex, shopfronts.
  6. ks049_huegelweg_nw            [2950,3220] x [-2280,-1650]: Huegelweg / Schenkelsbergstrasse /
                                     Jugendheimstrasse / An den Rehaeckern; Kita Oberzwehren,
                                     Waescherei Christmann, NVV stops, tall privet hedges, trees.
  7. ks049_rengershaeuser_ne_s     [3220,3550] x [-2280,-2050]: Rengershaeuser Str. / Felsburgstrasse
                                     stop / Huegelweg south; school campus, hedges, trees, NVV poles.
  8. ks049_rengershaeuser_ne_n     [3220,3550] x [-2050,-1650]: Rengershaeuser Str. north / Huegelweg
                                     East / Schenkelsberg-Schule, Huegelweg NVV stop, tall roadside
                                     privet hedges, sloping residential terraces & trees.

All buildings matched to Hesse INSPIRE LoD2 footprints/heights + OSM metadata, near-rectangular
polygons converted to exact oriented rectangles for authentic pitched clay/slate gable/hip roofs with
dormers, chimneys and 3D-framed THA7 windows, grounded on live FSB with buried skirts and strictly
clear of GM_ASPHALT. Strictly ASCII.
"""
from __future__ import annotations

import io
import json
import math
import os
import random
import struct
import sys

try:
    import numpy as _np_preload  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)
try:
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn PIL:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
from mapkit import MapScene, w2b, b2w, furniture_de
import kassel_builder_kit as kbk

SECTOR_ID = "KS-049"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-049"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)
DRY_RUN = os.environ.get("KS049_DRY_RUN", "0") == "1"

BBOX = (2950.0, 3550.0, -2850.0, -1650.0)
TILES = [[405, 394], [405, 395], [405, 396], [406, 394], [406, 395], [406, 396], [407, 394], [407, 395], [407, 396]]

THOMASKIRCHE_ID = "way/340562514"
CHURCH_HALL_ID = "way/770858081"

WALL_MATS = [
    "PlasterOchreDE", "plaster_cream_de", "brick_red_de", "PlasterSageDE",
    "plaster_grey_de", "PlasterRoseDE", "KS049PlasterSand", "stone_wall_de",
    "plaster_warm_de", "KS049PlasterLimestone", "SandstoneBuffDE", "plaster_cream_de",
]
ROOF_CYCLE = [
    "roof_clay_de", "roof_slate_de", "KS049RoofClayRust", "roof_clay_de",
    "KS049RoofClayBrown", "roof_slate_de", "roof_metal_de",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
AWN_MATS = ["KS049AwnRed", "KS049AwnBlue", "KS049AwnGreen", "KS049AwnOchre", "KS049AwnBurgundy"]
SHOP_NAMES = [
    "BAECKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS",
    "KONDITOREI", "DROGERIE", "BUCHHANDLUNG", "CAFE", "MODEHAUS",
    "FLEISCHEREI", "BANK", "RESTAURANT", "SPORT", "TEEHAUS",
    "FUSSPFLEGE", "REISEBUERO", "ELEKTRO", "UHREN", "FOTO",
    "PAPETERIE", "TEXTIL", "KIOSK", "EISCAFE", "REINIGUNG",
]

# Real shops in KS-049 (wx, wz, name, kind)
REAL_SHOPS = [
    (3308.3, -2460.6, "DOEHNE", "bakery"),
    (3285.6, -2484.9, "EURONICS SCHAEFER", "electronics"),
    (3420.3, -2379.2, "BLUMENINSEL K&M", "florist"),
    (3419.4, -2387.0, "SARAH COSMETICS", "beauty"),
    (3252.4, -2428.0, "SCHLESISCHE LEBENSM.", "convenience"),
    (3249.2, -2473.1, "SCHLESISCHE LEBENSM.", "convenience"),
    (3378.4, -2538.3, "SUN REISEBUERO", "travel_agency"),
    (3009.7, -2354.8, "LANDAU", "funeral_directors"),
    (3485.8, -2583.7, "BAROUDI KAESEREI", "cheese"),
    (3418.5, -2400.8, "HAIR DESIGN AKAR", "hairdresser"),
    (2952.8, -2204.7, "WAESCHEREI CHRISTMANN", "laundry"),
    (3155.6, -2436.2, "COMPUTERWERKSTATT", "computer"),
    (3401.8, -2552.8, "HAARWERK", "hairdresser"),
    (3298.7, -2757.5, "ZUR BITZE", "kiosk"),
    (3321.6, -2738.2, "MG KEBAB", "restaurant"),
]

REAL_SHOP_PALETTE = {
    "DOEHNE": 1, "EURONICS SCHAEFER": 2, "BLUMENINSEL K&M": 3,
    "SARAH COSMETICS": 5, "SCHLESISCHE LEBENSM.": 4, "SUN REISEBUERO": 6,
    "LANDAU": 0, "BAROUDI KAESEREI": 7, "HAIR DESIGN AKAR": 5,
    "WAESCHEREI CHRISTMANN": 6, "COMPUTERWERKSTATT": 2, "HAARWERK": 1,
    "ZUR BITZE": 8, "MG KEBAB": 4,
}

# Shop sign texture cache (scene-local mat_bank)
_SIGN_CACHE = {}
SIGN_PALETTES = [
    ((26, 32, 40), (244, 242, 236)),      # 0 charcoal / cream
    ((112, 24, 26), (246, 238, 228)),     # 1 burgundy / warm white
    ((22, 54, 108), (242, 246, 252)),     # 2 royal blue / white
    ((24, 88, 46), (244, 248, 238)),      # 3 forest green / white
    ((152, 74, 14), (252, 246, 234)),     # 4 terracotta orange / cream
    ((54, 24, 82), (248, 242, 252)),      # 5 plum / white
    ((14, 78, 84), (240, 250, 250)),      # 6 petrol teal / white
    ((196, 162, 48), (24, 22, 18)),       # 7 ochre gold / dark
    ((230, 226, 214), (36, 32, 28)),      # 8 off-white / charcoal
]


_CRISP_FONT_CACHE = {}


def _crisp_font(size):
    if size in _CRISP_FONT_CACHE:
        return _CRISP_FONT_CACHE[size]
    font = None
    for fp in (
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf",
        "/usr/share/fonts/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            try:
                font = _PIL_ImageFont.truetype(fp, int(size))
                break
            except Exception:
                continue
    if font is None:
        font = _PIL_ImageFont.load_default()
    _CRISP_FONT_CACHE[size] = font
    return font


def _make_crisp_sign_tex(scene, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238),
                         w=384, h=72, border=True, dest_led=False, suffix="s"):
    """Cycle 5: generate crisp baseline-SOF0 JPEG sign texture using the real system bold TTF.
    Works around mapkit core._load_font() missing /usr/share/fonts/truetype/dejavu path (falls back to
    tiny bitmap font). Returns a mapkit ShopSign_* material key wired into mat_bank._proc_files."""
    if not text:
        return None
    import hashlib
    text = str(text)[:24]
    key = "ShopSign_" + hashlib.md5(f"crisp{suffix}|{text}|{bg_rgb}|{fg_rgb}|{w}x{h}".encode("utf-8")).hexdigest()[:10]
    mb = scene.mat_bank
    cache_dir = getattr(mb, "cache_dir", None)
    if not cache_dir:
        try:
            from mapkit.core import TEX_CACHE_DIR as cache_dir
        except Exception:
            cache_dir = os.path.join(SDIR, "build")
            os.makedirs(cache_dir, exist_ok=True)
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        try:
            im = _PIL_Image.new("RGB", (w, h), tuple(bg_rgb))
            dr = _PIL_ImageDraw.Draw(im)
            if border:
                if dest_led:
                    dr.rectangle([3, 3, w - 4, h - 4], outline=(64, 66, 72), width=3)
                else:
                    dr.rectangle([4, 4, w - 5, h - 5], outline=tuple(fg_rgb), width=3)
            # Choose largest bold font size that fits within width/height with padding
            max_w = w - (30 if dest_led else 26)
            max_h = h - (20 if dest_led else 14)
            fsize = int(max_h)
            while fsize > 10:
                font = _crisp_font(fsize)
                bb = dr.textbbox((0, 0), text, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                if tw <= max_w and th <= max_h:
                    break
                fsize -= 1
            font = _crisp_font(fsize)
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (w - tw) // 2 - bb[0]
            ty = (h - th) // 2 - bb[1]
            if dest_led:
                # subtle LED dot-matrix shadow for authenticity, crisp bright amber foreground
                dr.text((tx + 1, ty + 1), text, font=font, fill=(96, 64, 10))
            dr.text((tx, ty), text, font=font, fill=tuple(fg_rgb))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=88 if dest_led else 84, optimize=True, progressive=False, subsampling=0 if dest_led else 1)
            raw = buf.getvalue()
            assert b"\xff\xc2" not in raw
            with open(path, "wb") as f:
                f.write(raw)
        except Exception as exc:
            print("crisp sign warn:", exc)
            return None
    return key


def get_sign_key(scene, text, idx=0):
    if not text:
        return None
    key_base = text[:22]
    pal_i = REAL_SHOP_PALETTE.get(key_base, idx)
    bg_rgb, fg_rgb = SIGN_PALETTES[pal_i % len(SIGN_PALETTES)]
    # Always call _make_crisp_sign_tex so the current scene's mat_bank._proc_files gets the mapping
    # (prevents cross-block cached-key gray fallback).
    sk = _make_crisp_sign_tex(scene, key_base, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    if sk is None:
        try:
            sk = scene.mat_bank.make_shop_sign_tex(key_base, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        except Exception:
            sk = None
    return sk


def register_mats(scene):
    mb = scene.mat_bank
    # Cycle 5: Upgrade spine plaster/material palette to textured tinted Poly Haven plaster & roof tiles
    # (normal/roughness maps are shared with base plaster/clay so each extra tint costs only one diff JPEG).
    try:
        tex_specs = mb._tex_specs
        plaster_base = {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.55,
            "max_dim": 512,
        }
        for nm, tint in [
            ("PlasterOchreDE", (1.20, 1.00, 0.64)),      # warm golden ochre plaster
            ("PlasterSageDE", (0.96, 1.08, 0.90)),       # muted sage green plaster
            ("PlasterRoseDE", (1.18, 0.94, 0.88)),       # soft rose / blush plaster
            ("KS049PlasterSand", (1.16, 1.10, 0.96)),    # pale warm sandstone plaster
            ("KS049PlasterLimestone", (1.04, 1.02, 0.96)),  # light limestone grey-cream
        ]:
            spec = dict(plaster_base)
            spec["tint"] = tint
            tex_specs[nm] = spec
        clay_base = {
            "diff": "clay_roof_tiles_02_diff.jpg",
            "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg",
            "roughness": 0.80,
            "metallic": 0.0,
            "nor_strength": 0.85,
            "max_dim": 512,
        }
        for nm, tint in [
            ("KS049RoofClayRust", (0.98, 0.66, 0.46)),      # warm terracotta / rust clay
            ("KS049RoofClayBrown", (0.72, 0.56, 0.48)),     # weathered umber-brown clay
        ]:
            spec = dict(clay_base)
            spec["tint"] = tint
            tex_specs[nm] = spec
    except Exception as exc:
        print("tinted tex spec warn:", exc)
    for name, rgb, rough, metal, spec in [
        ("KS049ChurchStone", (0.47, 0.43, 0.38), 0.85, 0.0, 0.20),
        ("KS049ChurchStoneDark", (0.36, 0.33, 0.29), 0.88, 0.0, 0.18),
        ("KS049ChurchDarkTrim", (0.11, 0.10, 0.10), 0.66, 0.0, 0.25),
        ("KS049SpireSlate", (0.16, 0.20, 0.23), 0.62, 0.25, 0.30),
        ("KS049SpireCopper", (0.22, 0.38, 0.31), 0.55, 0.45, 0.35),
        ("KS049GoldAccent", (0.74, 0.57, 0.17), 0.35, 0.78, 0.40),
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("KS049TramYellow", (0.84, 0.64, 0.06), 0.78, 0.0, 0.20),
        ("KS049PlatformGranite", (0.56, 0.55, 0.53), 0.84, 0.0, 0.20),
        ("KS049SkylightDE", (0.055, 0.072, 0.095), 0.28, 0.25, 0.45),
        ("KS049InlayTerracotta", (0.58, 0.22, 0.15), 0.82, 0.0, 0.20),
        ("KS049InlaySlate", (0.17, 0.20, 0.23), 0.80, 0.0, 0.20),
        ("KS049InlayOchre", (0.72, 0.52, 0.16), 0.80, 0.0, 0.20),
        ("KSCatenaryWireDE", (0.13, 0.14, 0.16), 0.42, 0.70, 0.40),
        ("RM_zebra_stripe", (0.88, 0.88, 0.86), 0.72, 0.0, 0.20),
        ("RM_TramRailDE", (0.14, 0.15, 0.17), 0.34, 0.86, 0.45),
        ("KS049AwnRed", (0.56, 0.075, 0.075), 0.76, 0.0, 0.22),
        ("KS049AwnBlue", (0.075, 0.20, 0.44), 0.76, 0.0, 0.22),
        ("KS049AwnGreen", (0.075, 0.33, 0.15), 0.76, 0.0, 0.22),
        ("KS049AwnOchre", (0.76, 0.54, 0.12), 0.76, 0.0, 0.22),
        ("KS049AwnBurgundy", (0.36, 0.06, 0.10), 0.76, 0.0, 0.22),
        # Cycle 4: KVG articulated tram livery + detail materials (solid PBR)
        ("KS049TramWhite", (0.82, 0.83, 0.84), 0.28, 0.32, 0.42),
        ("KS049TramRed", (0.72, 0.11, 0.06), 0.30, 0.28, 0.40),
        ("KS049TramDark", (0.055, 0.062, 0.072), 0.42, 0.25, 0.34),
        ("KS049TramBellows", (0.032, 0.034, 0.038), 0.86, 0.0, 0.14),
        ("KS049TramRoofGrey", (0.28, 0.30, 0.32), 0.56, 0.35, 0.34),
        ("KS049HeadlightWarm", (0.94, 0.88, 0.72), 0.18, 0.10, 0.60),
        ("KS049TailLightRed", (0.72, 0.05, 0.05), 0.22, 0.10, 0.55),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


_EXTRA_TEX_CACHE = {}


def get_text_plate_key(scene, text, bg_rgb=(248, 248, 244), fg_rgb=(22, 26, 32), prefix="KS049T"):
    """Cache a crisp PIL text plate using the real system bold TTF (baseline SOF0 JPEG).
    Always refreshes scene.mat_bank._proc_files so repeated signs across blocks never fall back gray."""
    is_dest = (prefix == "KS049DEST")
    if is_dest:
        key = _make_crisp_sign_tex(scene, text, bg_rgb=tuple(bg_rgb), fg_rgb=tuple(fg_rgb),
                                   w=384, h=96, border=True, dest_led=True, suffix="dest")
    else:
        key = _make_crisp_sign_tex(scene, text, bg_rgb=tuple(bg_rgb), fg_rgb=tuple(fg_rgb),
                                   w=384, h=72, border=True, dest_led=False, suffix=prefix)
    if key is None:
        try:
            key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=tuple(bg_rgb), fg_rgb=tuple(fg_rgb))
        except Exception as _e:
            print("text plate warn:", _e)
            key = None
    return key


# ---------------------------------------------------------------------------
# Polygon / geometry helpers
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


def clean_poly(pts, eps=0.32, max_pts=10):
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


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def dist_point_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def dist_point_poly(x, z, poly):
    if point_in_poly(x, z, poly):
        return 0.0
    d = 1e9
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        d = min(d, dist_point_seg(x, z, a[0], a[1], b[0], b[1]))
    return d


def dist_point_polyline(x, z, pts):
    d = 1e9
    for i in range(len(pts) - 1):
        d = min(d, dist_point_seg(x, z, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]))
    return d


def clamp_to_bbox(pts, margin=0.7):
    x0, x1, z0, z1 = BBOX
    return [(max(x0 + margin, min(x1 - margin, p[0])), max(z0 + margin, min(z1 - margin, p[1]))) for p in pts]


def audit_obb_clear(scene, fp):
    """Verify the audit tool's 3x3 collision-box sampling (both rotation signs) is off GM_ASPHALT."""
    try:
        corners, m = kbk.oriented_rect_from_poly(fp)
    except Exception:
        return True
    cx, cz, L, W, yaw = m["cx"], m["cz"], m["length"], m["width"], m["yaw_rad"]
    for sign in (1.0, -1.0):
        c, s = math.cos(yaw), math.sin(yaw * sign)
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * L * c - sv * W * s
                wz = cz + su * L * s + sv * W * c
                if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=0.22):
                    return False
    return True


def choose_footprint_poly(bld):
    """Pick the most accurate footprint polygon: if the matched OSM polygon was shared with another
    LoD2 building (area mismatch vs LoD2 footprint_area_m2), fall back to the building's own LoD2 hull."""
    poly = bld.get("polygon_world") or []
    hull = bld.get("hull_world") or []
    area = float(bld.get("area_m2") or 0.0)
    def p_area(p):
        if not p or len(p) < 3:
            return 0.0
        return abs(poly_signed_area([(float(q[0]), float(q[1])) for q in p]))
    if len(poly) < 3:
        return hull
    ap = p_area(poly)
    ah = p_area(hull)
    if len(hull) >= 3 and area > 0.0 and abs(ah - area) < abs(ap - area):
        if abs(ap - area) > max(8.0, 0.30 * area) or (ap < 22.0 <= ah):
            return hull
    return poly


def safe_footprint(scene, bld, placed_polys):
    raw_poly = choose_footprint_poly(bld)
    eps_c = 0.42
    poly = raw_poly
    cp = clean_poly(clamp_to_bbox(poly, margin=0.75), eps=eps_c, max_pts=10)
    if len(cp) < 3:
        return None, False
    a_poly = abs(poly_signed_area(cp))
    if a_poly < 22.0:
        return None, False
    is_rect = False
    if len(cp) == 4:
        cand = cp
        is_rect = True
    else:
        try:
            corners, m = kbk.oriented_rect_from_poly(cp)
            if m["area"] <= a_poly * 1.48:
                cand = [(float(c[0]), float(c[1])) for c in corners]
                is_rect = True
            else:
                cand = cp
        except Exception:
            cand = cp
    cand = ensure_ccw(cand)
    for fac in (1.0, 0.985, 0.965, 0.94, 0.91, 0.87, 0.82, 0.76, 0.70):
        test = shrink_toward_centroid(cand, fac) if fac < 1.0 else cand
        if abs(poly_signed_area(test)) < 22.0:
            return None, False
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            for t in (0.0, 0.25, 0.5, 0.75):
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=0.58):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        cx, cz = poly_centroid(test)
        if scene.is_asphalt(cx, cz) or scene.fsb.has_asphalt_pad(cx, cz, pad=0.58):
            continue
        if not audit_obb_clear(scene, test):
            continue
        if placed_polys:
            clash = False
            for pp in placed_polys:
                if dist_point_poly(cx, cz, pp) < 0.7:
                    clash = True
                    break
            if clash:
                continue
        return test, is_rect
    return None, False


def safe_spot(scene, wx, wz, pad=0.85, max_r=10.0, placed_polys=None):
    x0, x1, z0, z1 = BBOX
    fsb = scene.fsb

    def ok(x, z):
        if not (x0 + 1.5 <= x <= x1 - 1.5 and z0 + 1.5 <= z <= z1 - 1.5):
            return False
        if fsb.has_asphalt_pad(x, z, pad=pad):
            return False
        if scene.is_asphalt(x, z):
            return False
        if placed_polys:
            for pp in placed_polys:
                if dist_point_poly(x, z, pp) < pad + 0.5:
                    return False
        return True

    if ok(wx, wz):
        return wx, wz
    for r in (0.9, 1.7, 2.6, 3.6, 4.8, 6.2, 8.0, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if ok(tx, tz):
                return tx, tz
    return None


def box_clear_of_asphalt(scene, cx, cz, yaw_deg, hl, hw, pad=0.30, check_both_signs=True):
    """Return True if an oriented box and dense sample grid stay strictly off GM_ASPHALT (both yaw signs)."""
    fsb_s = scene.fsb
    nu = max(2, int(math.ceil(2.0 * hl / 0.34)))
    nv = max(2, int(math.ceil(2.0 * hw / 0.28)))
    signs = (1.0, -1.0) if check_both_signs else (1.0,)
    for ysign in signs:
        r = math.radians(yaw_deg) * ysign
        c, s = math.cos(r), math.sin(r)
        for iu in range(nu + 1):
            lx = -hl + (2.0 * hl) * iu / nu
            for iv in range(nv + 1):
                ly = -hw + (2.0 * hw) * iv / nv
                px = cx + lx * c - ly * s
                pz = cz - (lx * s + ly * c)
                if not (BBOX[0] + 0.6 <= px <= BBOX[1] - 0.6 and BBOX[2] + 0.6 <= pz <= BBOX[3] - 0.6):
                    return False
                if scene.is_asphalt(px, pz) or fsb_s.has_asphalt_pad(px, pz, pad=pad):
                    return False
    return True


def add_quad_dir(scene, pts_w, mat, want_dir_w, uv_scale=0.5, uv_rect=None, smooth=False):
    """Emit a quad oriented so its normal points along want_dir_w (world direction)."""
    locs = [scene.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    lx, ly, lz = want_dir_w[0], -want_dir_w[2], want_dir_w[1]
    if nx * lx + ny * ly + nz * lz >= 0.0:
        pts = (locs[0], locs[1], locs[2], locs[3])
    else:
        pts = (locs[0], locs[3], locs[2], locs[1])
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        if len(pts_w) == 4:
            d01 = math.hypot(pts_w[1][0] - pts_w[0][0], pts_w[1][1] - pts_w[0][1], pts_w[1][2] - pts_w[0][2])
            d03 = math.hypot(pts_w[3][0] - pts_w[0][0], pts_w[3][1] - pts_w[0][1], pts_w[3][2] - pts_w[0][2])
        else:
            d01 = d03 = 2.0
        s = 1.0 / max(0.1, float(uv_scale))
        uvs = [(0.0, 0.0), (d01 * s, 0.0), (d01 * s, d03 * s), (0.0, d03 * s)]
    if pts != (locs[0], locs[1], locs[2], locs[3]):
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_tri_dir(scene, pts_w, mat, want_dir_w, uv_scale=0.5, uv_rect=None, smooth=False):
    """Emit a triangle oriented so its normal points along want_dir_w (world direction)."""
    locs = [scene.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    lx, ly, lz = want_dir_w[0], -want_dir_w[2], want_dir_w[1]
    if nx * lx + ny * ly + nz * lz >= 0.0:
        pts = (locs[0], locs[1], locs[2])
    else:
        pts = (locs[0], locs[2], locs[1])
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1)]
    else:
        s = 1.0 / max(0.1, float(uv_scale))
        uvs = [(0.0, 0.0), (1.0 * s, 0.0), (0.0, 1.0 * s)]
    if pts[1] == locs[2]:
        uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=1.0):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, uv_scale=max(0.05, 1.0 / max(0.1, float(uv_scale))), skip_bottom=True)


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.0, skip_bottom=True):
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z

    def pt(u, v, y):
        wx = cx + u * cu + v * vu
        wz = cz + u * su + v * vv
        return (wx - ax, -(wz - az), y - ay)

    c000 = pt(u0, v0, wy0); c100 = pt(u1, v0, wy0); c110 = pt(u1, v1, wy0); c010 = pt(u0, v1, wy0)
    c001 = pt(u0, v0, wy1); c101 = pt(u1, v0, wy1); c111 = pt(u1, v1, wy1); c011 = pt(u0, v1, wy1)
    sc_uv = 1.0 / max(0.1, float(uv_scale))
    scene.mesh.add_quad_auto_uv(c001, c101, c111, c011, mat, uv_scale=sc_uv, force_up=True)
    if not skip_bottom:
        scene.mesh.add_quad_auto_uv(c000, c010, c110, c100, mat, uv_scale=sc_uv, force_up=True)
    scene.mesh.add_quad_auto_uv(c000, c100, c101, c001, mat, uv_scale=sc_uv)
    scene.mesh.add_quad_auto_uv(c110, c010, c011, c111, mat, uv_scale=sc_uv)
    scene.mesh.add_quad_auto_uv(c010, c000, c001, c011, mat, uv_scale=sc_uv)
    scene.mesh.add_quad_auto_uv(c100, c110, c111, c101, mat, uv_scale=sc_uv)


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=8, cap_top=True):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, mat, segs=segs, cap_top=cap_top)


def add_graded_apron(scene, corners_xz, mat="cobble_cool_de", nu=3, nv=3, lift=0.022):
    """Ground-hugging cobble/paved apron clamped to FSB ground, strictly clear of GM_ASPHALT."""
    if len(corners_xz) != 4:
        return False
    p0, p1, p2, p3 = [(float(p[0]), float(p[1])) for p in corners_xz]
    def uv_pt(u, v):
        ax = p0[0] + (p1[0] - p0[0]) * u
        az = p0[1] + (p1[1] - p0[1]) * u
        bx = p3[0] + (p2[0] - p3[0]) * u
        bz = p3[1] + (p2[1] - p3[1]) * u
        return ax + (bx - ax) * v, az + (bz - az) * v
    grid = []
    for iu in range(nu + 1):
        row = []
        for iv in range(nv + 1):
            wx, wz = uv_pt(iu / float(nu), iv / float(nv))
            if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=0.30):
                return False
            if not (BBOX[0] + 0.30 <= wx <= BBOX[1] - 0.30 and BBOX[2] + 0.30 <= wz <= BBOX[3] - 0.30):
                return False
            try:
                gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
            except Exception:
                gy = float(scene.ground_y(wx, wz))
            row.append((wx, gy + lift, wz))
        grid.append(row)
    for iu in range(nu):
        for iv in range(nv):
            a, b, c, d = grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]
            la, lb, lc, ld = scene.to_local(*a), scene.to_local(*b), scene.to_local(*c), scene.to_local(*d)
            e1 = (lb[0] - la[0], lb[1] - la[1])
            e2 = (ld[0] - la[0], ld[1] - la[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0:
                pts = (la, lb, lc, ld)
            else:
                pts = (la, ld, lc, lb)
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.5, 0.0), (1.5, 1.5), (0.0, 1.5)], smooth=True)
    return True


def add_crosswalk_rm(scene, p0, p1, width=3.1):
    """Crisp German zebra crossing flush on GM_ASPHALT (+0.018 m), clamped to real asphalt span."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.6:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_u = 0.50
    pitch = 1.00
    n_stripes = max(2, min(7, int(L / pitch)))
    for si in range(n_stripes):
        t = (si + 0.5) / n_stripes
        cx_ = x0 + dx * t
        cz_ = z0 + dz * t
        if not scene.is_asphalt(cx_, cz_):
            continue
        # Find real asphalt extent along +-v from stripe center
        half_ext = 0.0
        for sgn in (1.0, -1.0):
            d = 0.0
            while d < width * 0.5 + 0.4:
                px = cx_ + vx * d * sgn
                pz = cz_ + vz * d * sgn
                if not scene.is_asphalt(px, pz):
                    break
                d += 0.12
            half_ext = d if sgn > 0 else min(half_ext, d)
        bar_v_half = min(width * 0.34, half_ext - 0.14)
        if bar_v_half < 0.55:
            continue
        # Check all 4 corners on asphalt and in bbox
        w_pts = []
        ok = True
        for su in (-bar_u * 0.5, bar_u * 0.5):
            for sv in (-bar_v_half, bar_v_half):
                px = cx_ + ux * su + vx * sv
                pz = cz_ + uz * su + vz * sv
                if not (BBOX[0] + 0.8 <= px <= BBOX[1] - 0.8 and BBOX[2] + 0.8 <= pz <= BBOX[3] - 0.8):
                    ok = False
                    break
                if not scene.is_asphalt(px, pz):
                    ok = False
                    break
                ry = scene.road_y(px, pz)
                w_pts.append((px, ry + 0.018, pz))
            if not ok:
                break
        if not ok or len(w_pts) != 4:
            continue
        p_a, p_b, p_c, p_d = w_pts[0], w_pts[1], w_pts[3], w_pts[2]
        la = scene.to_local(*p_a)
        lb = scene.to_local(*p_b)
        lc = scene.to_local(*p_d)
        ld = scene.to_local(*p_c)
        e1 = (lb[0] - la[0], lb[1] - la[1])
        e2 = (ld[0] - la[0], ld[1] - la[1])
        pts = (la, ld, lc, lb) if e1[0] * e2[1] - e1[1] * e2[0] < 0.0 else (la, lb, lc, ld)
        idxs = [scene.mesh.add_vert(*pp) for pp in pts]
        scene.mesh.add_face(idxs, "RM_zebra_stripe", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_stvo_clean(scene, pos_xz, yaw_deg=0.0, code="Z205", height=2.25):
    """Clean German StVO sign: grounded steel pole + 3D sign plate attached to pole."""
    from mapkit.props import STVO_ATLAS_UV
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = float(scene.ground_y(wx, wz))
    gmin = min(gy, float(scene.fsb.hgt_at(wx, wz))) - 0.20
    z_bot = gmin - 0.30
    pole_top = gy + height + 0.08
    add_cyl_world(scene, wx, wz, z_bot, pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.72, 0.66
    elif code in ("Z350",):
        pw, ph = 0.60, 0.60
    else:
        pw, ph = 0.64, 0.64
    uv_rect = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    u0, v0, u1, v1 = uv_rect
    plate_cy = gy + height - 0.42
    rad = math.radians(float(yaw_deg))
    fx, fz = math.cos(rad), math.sin(rad)
    rx, rz = fz, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    front_d, back_d = 0.035, 0.012

    def wpt(sr, sz_, d):
        return scene.to_local(wx + rx * sr + fx * d, plate_cy + sz_, wz + rz * sr + fz * d)

    c_fl_b = wpt(-hw_f, -hh_f, front_d)
    c_fr_b = wpt(hw_f, -hh_f, front_d)
    c_fr_t = wpt(hw_f, hh_f, front_d)
    c_fl_t = wpt(-hw_f, hh_f, front_d)
    idx_f = [scene.mesh.add_vert(*p) for p in (c_fl_b, c_fl_t, c_fr_t, c_fr_b)]
    scene.mesh.add_face(idx_f, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    c_bl_b = wpt(-hw_f, -hh_f, back_d)
    c_br_b = wpt(hw_f, -hh_f, back_d)
    c_br_t = wpt(hw_f, hh_f, back_d)
    c_bl_t = wpt(-hw_f, hh_f, back_d)
    idx_b = [scene.mesh.add_vert(*p) for p in (c_bl_b, c_br_b, c_br_t, c_bl_t)]
    scene.mesh.add_face(idx_b, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a, b, c, d in [
        (c_bl_b, c_br_b, c_fr_b, c_fl_b),
        (c_br_b, c_br_t, c_fr_t, c_fr_b),
        (c_br_t, c_bl_t, c_fl_t, c_fr_t),
        (c_bl_t, c_bl_b, c_fl_b, c_fl_t),
    ]:
        rr = [scene.mesh.add_vert(*p) for p in (a, b, c, d)]
        scene.mesh.add_face(rr, "SignBackDE", uvs=[(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)


def add_shelter_safe(scene, pos_xz, yaw_deg, placed_polys=None, max_r=14.0):
    """Place a 5.3m x 1.65m glass bus/tram shelter near pos_xz, strictly clear of asphalt & buildings."""
    candidates = [pos_xz]
    for r in (1.0, 1.8, 2.8, 4.0, 5.4, 7.0, 8.8, 10.8, 13.0):
        for k in range(16):
            ang = math.tau * k / 16.0
            candidates.append((pos_xz[0] + r * math.cos(ang), pos_xz[1] + r * math.sin(ang)))
    rad = math.radians(yaw_deg)
    for cx, cz in candidates:
        if placed_polys:
            clash = False
            for pp in placed_polys:
                if dist_point_poly(cx, cz, pp) < 3.0:
                    clash = True
                    break
            if clash:
                continue
        # Check shelter collision footprint (L=5.3, W=1.65) for both yaw signs + generous pad
        if not box_clear_of_asphalt(scene, cx, cz, yaw_deg, 2.85, 1.05, pad=0.35):
            continue
        # Also verify physical vertices footprint for both handedness
        ok = True
        c, s = math.cos(rad), math.sin(rad)
        for su in (-2.82, -1.4, 0.0, 1.4, 2.82):
            for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                px = cx + su * c - sv * s
                pz = cz - (su * s + sv * c)
                if scene.is_asphalt(px, pz) or scene.fsb.has_asphalt_pad(px, pz, pad=0.25):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        try:
            res = scene.add_bus_shelter((cx, cz), yaw=yaw_deg, bays=2, style="de_glass_dark")
            if res:
                return (cx, cz)
        except Exception as exc:
            print("  [warn] shelter:", exc)
            return None
    return None


def add_nvv_stop_safe(scene, pos_xz, placed_polys, yaw=0.0, shelter_offset=None, shelter_yaw=None):
    for r in (0.0, 1.0, 1.9, 2.9, 4.0, 5.2, 6.6, 8.2):
        sp = safe_spot(scene, pos_xz[0], pos_xz[1], pad=1.05 if r == 0.0 else 1.0, max_r=8.2, placed_polys=placed_polys)
        if sp is not None:
            try:
                _add_nvv_stop_lean(scene, pos_xz=sp, yaw=yaw)
                break
            except Exception as e:
                print("nvv pylon warn:", e)
                break
    if shelter_offset is not None:
        sh = (pos_xz[0] + shelter_offset[0], pos_xz[1] + shelter_offset[1])
        add_shelter_safe(scene, sh, shelter_yaw if shelter_yaw is not None else yaw, placed_polys=placed_polys)


def add_tree_safe(scene, xz, placed_polys, tree_pts, species="linden", scale=0.88, yaw=25.0, min_sep=6.8):
    sp = safe_spot(scene, xz[0], xz[1], pad=1.25, max_r=9.0, placed_polys=placed_polys)
    if sp is None:
        return
    if any(math.hypot(sp[0] - tx, sp[1] - tz) < min_sep for tx, tz in tree_pts):
        return
    try:
        scene.add_tree(sp, species=species, scale=scale, yaw_deg=yaw)
        tree_pts.append(sp)
    except Exception as e:
        print("tree warn:", e)


def add_prop_safe(scene, fn, pos_xz, placed_polys, pad=0.95, max_r=8.0, **kwargs):
    sp = safe_spot(scene, pos_xz[0], pos_xz[1], pad=pad, max_r=max_r, placed_polys=placed_polys)
    if sp is None:
        return
    try:
        fn(scene, pos_xz=sp, **kwargs)
    except Exception as e:
        print("prop warn:", e)


def add_hedge_safe(scene, pts_xz, placed_polys, height=1.55, width=0.85, seed=42):
    """Tall trimmed privet hedge placed strictly off asphalt and outside building footprints."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    # Check dense points along the entire polyline (including straight chords between control points)
    # at step 1.8m with safe pad so hedge cards/core never cross GM_ASPHALT.
    dense = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n_sub = max(1, int(math.ceil(seg / 1.8)))
        for k in range(1, n_sub + 1):
            t = k / float(n_sub)
            dense.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    check_pad = width * 0.5 + 0.95
    for x, z in dense:
        if not (BBOX[0] + 1.0 <= x <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= z <= BBOX[3] - 1.0):
            return False
        if scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=check_pad):
            return False
        if placed_polys:
            for pp in placed_polys:
                if dist_point_poly(x, z, pp) < check_pad + 0.25:
                    return False
    # Now select sparse control points (~every 4.5m) for scene.add_hedge; verify snapped spots stay collinear/clear
    ctrl = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        n_sub = max(1, int(math.ceil(seg / 4.5)))
        for k in range(1, n_sub + 1):
            t = k / float(n_sub)
            ctrl.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    pts_ok = []
    for x, z in ctrl:
        sp = safe_spot(scene, x, z, pad=check_pad, max_r=4.0, placed_polys=placed_polys)
        if sp is None or math.hypot(sp[0] - x, sp[1] - z) > 2.2:
            return False
        if pts_ok and math.hypot(sp[0] - pts_ok[-1][0], sp[1] - pts_ok[-1][1]) > 9.2:
            return False
        pts_ok.append(sp)
    if len(pts_ok) < 2:
        return False
    if math.hypot(pts_ok[0][0] - pts_ok[-1][0], pts_ok[0][1] - pts_ok[-1][1]) < 3.5:
        return False
    # Re-verify chords between final snapped pts_ok stay clear of asphalt
    for i in range(len(pts_ok) - 1):
        ax, az = pts_ok[i]
        bx, bz = pts_ok[i + 1]
        n_sub = max(2, int(math.ceil(math.hypot(bx - ax, bz - az) / 0.8)))
        for k in range(n_sub + 1):
            t = k / float(n_sub)
            wx = ax + (bx - ax) * t
            wz = az + (bz - az) * t
            if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=width * 0.5 + 0.35):
                return False
    try:
        # Cycle 5: lean organic privet hedge (~55% fewer tris than stock mapkit hedge, same alpha-MASK look)
        _add_hedge_lean(scene, pts_ok, height=height, width=width, seed=seed)
        return True
    except Exception as e:
        print("hedge warn:", e)
        return False


def _add_hedge_lean(scene, pts_xz, height=1.55, width=0.85, seed=42, step=0.86, card_sz=0.76):
    """Cycle 5 lean alpha-MASK privet hedge: dark organic inner core + 4 multi-layer botanical leaf cards
    per ~0.86 m station (vs stock mapkit 0.45 m x 9 cards/station). Preserves organic silhouette and
    'BotanicalLeafMaskDE'/'BotanicalLeafDarkDE' MASK materials while cutting ~60% triangles."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return
    rng = random.Random(int(seed))
    height = float(height)
    width = float(width)
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / step)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = float(scene.ground_y(wx, wz))
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return
    # 1) Inset dark organic inner core (52% width, 80% height, buried 0.18 m): 2 side faces + top (no bottom/inner)
    core_w = width * 0.52
    core_points = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        h_cur = height * 0.94
        hl = 0.5 * core_w
        y_bot = gy - 0.18
        y_top = gy + h_cur * 0.80
        core_points.append([
            (wx + nx * hl, y_bot, wz + nz * hl),
            (wx - nx * hl, y_bot, wz - nz * hl),
            (wx - nx * hl * 0.78, y_top, wz - nz * hl * 0.78),
            (wx + nx * hl * 0.78, y_top, wz + nz * hl * 0.78),
        ])
    for i in range(len(core_points) - 1):
        a0, b0, c0, d0 = core_points[i]
        a1, b1, c1, d1 = core_points[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            la0 = scene.to_local(*pa0); lb0 = scene.to_local(*pb0)
            la1 = scene.to_local(*pa1); lb1 = scene.to_local(*pb1)
            idxs = [scene.mesh.add_vert(*p) for p in (la0, la1, lb1, lb0)]
            scene.mesh.add_face(idxs, "BotanicalLeafDarkDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    # 2) Multi-layer leaf cards: 2 side cards (lower/upper) + 2 crown cards per station (4 cards/station)
    n_s = len(samples)
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux

        def emit_card(px, py, pz, yaw_rad, tilt_rad, size):
            cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
            ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy * 0.92, cy * 0.92, 0.92)
            c_loc = scene.to_local(px, py, pz)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(round(yaw_rad * 10))) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(c_loc, u_vec, v_vec, size * 0.56, size * 0.54, mat_name=mat_c)

        for side in (-1.0, 1.0):
            lat = side * (0.5 * width + rng.uniform(-0.05, 0.07))
            y_cur = gy + height * 0.56 + rng.uniform(-0.06, 0.06)
            px = wx + nx * lat + ux * rng.uniform(-0.14, 0.14)
            pz = wz + nz * lat + uz * rng.uniform(-0.14, 0.14)
            yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.45, 0.45)
            emit_card(px, y_cur, pz, yaw_c, rng.uniform(-0.32, 0.32), card_sz * rng.uniform(1.02, 1.24))
        for kt in range(2):
            frac = -0.24 + 0.48 * kt
            lat = frac * width
            dome = -0.13 * (frac * 2.0) ** 2
            px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
            pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
            y_cur = gy + height + dome + rng.uniform(-0.04, 0.05)
            emit_card(px, y_cur, pz, rng.uniform(0, math.tau), math.pi * 0.5 + rng.uniform(-0.45, 0.45),
                      card_sz * rng.uniform(1.04, 1.26))
    # End caps (2 cards per end)
    for idx_end, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx_end]
        dx = samples[min(n_s - 1, idx_end + 1)][0] - samples[max(0, idx_end - 1)][0]
        dz = samples[min(n_s - 1, idx_end + 1)][1] - samples[max(0, idx_end - 1)][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        for iw, ih in ((-0.20, 0.46), (0.20, 0.46)):
            ex = wx + ux * sgn * rng.uniform(0.02, 0.12) + nx * iw * width
            ez = wz + uz * sgn * rng.uniform(0.02, 0.12) + nz * iw * width
            ey = gy + height * ih + rng.uniform(-0.04, 0.04)
            yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.4, 0.4)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            u_vec = (cy, sy, 0.0)
            v_vec = (-sy * 0.9, cy * 0.9, 0.92)
            scene.add_foliage_card(scene.to_local(ex, ey, ez), u_vec, v_vec, card_sz * 0.66, card_sz * 0.62,
                                   mat_name="BotanicalLeafMaskDE")


def _register_custom_prop(scene, wx, wz, base_y, kind, length, width, height, yaw_deg, add_collider=True):
    """Register prop anchor + collision box compatible with mapkit audit (levitation=0)."""
    if hasattr(scene, "prop_anchors"):
        scene.prop_anchors.append({
            "kind": str(kind),
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(base_y, 3),
            "anchor_y": round(base_y, 3),
            "bottom_y": round(base_y, 3),
            "embed_m": 0.0,
            "local_base_z": 0.0,
        })
    if add_collider and hasattr(scene, "register_collision_box"):
        box_id = f"{getattr(scene, 'name', 'furn_de')}_{kind}_{len(getattr(scene, 'collision_boxes', [])) + 1:02d}"
        scene.register_collision_box(box_id, kind, wx, wz, float(length), float(width),
                                     float(yaw_deg), float(base_y), float(height))


def _add_bench_lean(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, length=1.8, **_kw):
    """Cycle 5 lean German park bench (~150 tris vs 632 stock): galvanized leg frames with armrests,
    3 timber seat slats, 3 angled backrest slats + bolted foot pads, grounded with prop anchor."""
    furniture_de._bind_furniture_materials(scene)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = float(scene.fsb.hgt_at(wx, wz))
    if float(scene.fsb.surface_y(wx, wz, mode="max_ground")) > base_y:
        base_y = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    r = math.radians(float(yaw))
    c, s = math.cos(r), math.sin(r)

    def tp(u, v, y):
        return (wx + u * c - v * s, base_y + y, wz + u * s + v * c)

    L = float(length)
    hl = L * 0.5
    frame_xs = [-hl + 0.18, hl - 0.18]
    seat_z = 0.45
    foot_h = 0.06
    # concrete foot pads (4)
    for fx in frame_xs:
        for fy in (-0.19, 0.20):
            add_world_box(scene, tp(fx - 0.09, fy - 0.08, 0)[0], base_y - 0.10, tp(fx, fy, 0)[2] - 0.08,
                          tp(fx + 0.09, fy + 0.08, 0)[0], base_y + foot_h, tp(fx, fy, 0)[2] + 0.08,
                          "concrete_conc", 1.2)
    # steel leg frames with armrests
    for fx in frame_xs:
        for fy in (-0.19, 0.20):
            add_oriented_box(scene, *tp(fx, fy, 0)[::2], float(yaw), -0.022, 0.022, base_y + foot_h, base_y + seat_z - 0.02,
                             -0.022, 0.022, "GalvSteelDE", 1.2)
        # seat side rail
        add_oriented_box(scene, *tp(fx, 0.0, 0)[::2], float(yaw), -0.020, 0.020, base_y + seat_z - 0.065, base_y + seat_z - 0.025,
                         -0.20, 0.23, "GalvSteelDE", 1.2)
        # armrest bar
        add_oriented_box(scene, *tp(fx, 0.02, 0)[::2], float(yaw), -0.020, 0.020, base_y + 0.58, base_y + 0.62,
                         -0.20, 0.22, "GalvSteelDE", 1.2)
        # backrest upright (slanted back)
        add_oriented_box(scene, *tp(fx, -0.24, 0)[::2], float(yaw), -0.020, 0.020, base_y + 0.40, base_y + 0.86,
                         -0.035, 0.0, "GalvSteelDE", 1.2)
    # timber seat slats (3)
    for sv in (-0.155, 0.0, 0.155):
        add_oriented_box(scene, *tp(0.0, sv, 0)[::2], float(yaw), -hl + 0.02, hl - 0.02, base_y + seat_z, base_y + seat_z + 0.045,
                         -0.065, 0.065, "FurnDE_Timber", 1.3)
    # timber backrest slats (2)
    for (yb, vv) in ((0.63, -0.245), (0.78, -0.285)):
        add_oriented_box(scene, *tp(0.0, vv, 0)[::2], float(yaw), -hl + 0.02, hl - 0.02, base_y + yb, base_y + yb + 0.10,
                         -0.03, 0.03, "FurnDE_Timber", 1.3)
    _register_custom_prop(scene, wx, wz, base_y, "german_park_bench", L, 0.62, 0.90, float(yaw))
    return {"kind": "german_park_bench", "base_y": base_y}


def _add_postbox_lean(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, **_kw):
    """Cycle 5 lean German Deutsche Post pedestal mailbox (~110 tris vs 394 stock)."""
    furniture_de._bind_furniture_materials(scene)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = float(scene.fsb.hgt_at(wx, wz))
    if float(scene.fsb.surface_y(wx, wz, mode="max_ground")) > base_y:
        base_y = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    r = math.radians(float(yaw))
    c, s = math.cos(r), math.sin(r)

    def pt(u, v, y):
        return (wx + u * c - v * s, base_y + y, wz + u * s + v * c)

    # foot pad + pedestal post + yellow cabinet with sloped lid
    add_oriented_box(scene, wx, wz, float(yaw), -0.155, 0.155, base_y - 0.12, base_y + 0.045, -0.155, 0.155, "concrete_conc", 1.4)
    add_oriented_box(scene, wx, wz, float(yaw), -0.075, 0.075, base_y + 0.04, base_y + 0.70, -0.085, 0.085, "FurnDE_AnthraciteSteel", 1.2)
    add_oriented_box(scene, wx, wz, float(yaw), -0.26, 0.26, base_y + 0.68, base_y + 1.34, -0.19, 0.19, "FurnDE_PostYellow", 1.2)
    # sloped rain hood
    add_quad_dir(scene, [pt(-0.275, 0.21, 1.36), pt(0.275, 0.21, 1.36), pt(0.275, -0.21, 1.46), pt(-0.275, -0.21, 1.46)],
                 "FurnDE_AnthraciteSteel", (0.0, 1.0, -0.25), uv_scale=1.2)
    add_quad_dir(scene, [pt(-0.275, -0.21, 1.30), pt(0.275, -0.21, 1.30), pt(0.275, -0.21, 1.46), pt(-0.275, -0.21, 1.46)],
                 "FurnDE_AnthraciteSteel", (0.0, 0.25, -1.0), uv_scale=1.2)
    # horn texture face on both sides of cabinet + dark mail slot on +v front
    for sgn in (1.0, -1.0):
        add_quad_dir(scene, [pt(-0.22, sgn * 0.192, 0.80), pt(0.22, sgn * 0.192, 0.80),
                             pt(0.22, sgn * 0.192, 1.26), pt(-0.22, sgn * 0.192, 1.26)],
                     "FurnDE_PostHorn", (-s * sgn, 0.0, c * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_quad_dir(scene, [pt(-0.18, 0.196, 1.12), pt(0.18, 0.196, 1.12), pt(0.18, 0.196, 1.20), pt(-0.18, 0.196, 1.20)],
                 "FurnDE_AnthraciteSteel", (-s, 0.0, c), uv_scale=1.0)
    _register_custom_prop(scene, wx, wz, base_y, "deutsche_post_box", 0.56, 0.42, 1.46, float(yaw))
    return {"kind": "deutsche_post_box", "base_y": base_y}


def _add_bollard_lean(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, style="drop_post", height=0.95, **_kw):
    """Cycle 5 lean German StVO bollard (~70 tris vs 216 stock): phased 8-seg white/red drop-post
    or anthracite urban bollard, grounded with anchor/collider."""
    furniture_de._bind_furniture_materials(scene)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = float(scene.fsb.hgt_at(wx, wz))
    if float(scene.fsb.surface_y(wx, wz, mode="max_ground")) > base_y:
        base_y = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    gy = base_y
    H = float(height)
    segs = 6
    if str(style).lower() in ("urban", "urban_bollard", "bollard", "anthracite"):
        add_cyl_world(scene, wx, wz, gy - 0.12, gy + 0.02, 0.10, "FurnDE_AnthraciteSteel", segs=segs, cap_top=True)
        add_cyl_world(scene, wx, wz, gy + 0.02, gy + H - 0.08, 0.068, "FurnDE_AnthraciteSteel", segs=segs, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + H - 0.26, gy + H - 0.19, 0.070, "FurnDE_WhiteReflective", segs=segs, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + H - 0.19, gy + H, 0.045, "FurnDE_AnthraciteSteel", segs=segs, cap_top=True)
        kind = "stvo_bollard_urban"
    else:
        # white post with 2 red reflective bands + domed cap (lean 6-seg)
        add_cyl_world(scene, wx, wz, gy - 0.12, gy + 0.028, 0.094, "FurnDE_AnthraciteSteel", segs=segs, cap_top=True)
        add_cyl_world(scene, wx, wz, gy + 0.028, gy + 0.46, 0.058, "FurnDE_WhiteReflective", segs=segs, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + 0.46, gy + 0.575, 0.061, "FurnDE_RedReflective", segs=segs, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + 0.575, gy + 0.69, 0.057, "FurnDE_WhiteReflective", segs=segs, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + 0.69, gy + 0.805, 0.060, "FurnDE_RedReflective", segs=segs, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + 0.805, gy + H, 0.053, "FurnDE_WhiteReflective", segs=segs, cap_top=True)
        kind = "stvo_bollard_drop_post"
    _register_custom_prop(scene, wx, wz, base_y, kind, 0.22, 0.22, H, float(yaw))
    return {"kind": kind, "base_y": base_y}


def _add_nvv_stop_lean(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, placed_polys=None, **_kw):
    """Cycle 5 lean NVV H-stop pylon (~210 tris vs 398 stock): grounded concrete foot collar, brushed
    steel pole, circular H sign disc, route sub-plate, timetable frame with rain hood, mini bin."""
    furniture_de._bind_furniture_materials(scene)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = float(scene.fsb.hgt_at(wx, wz))
    if float(scene.fsb.surface_y(wx, wz, mode="max_ground")) > base_y:
        base_y = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    im = furniture_de._ItemMesh()
    # foot collar + pole
    im.cyl_z(0.0, 0.0, 0.0, 0.055, 0.145, 0.125, "concrete_conc", segs=6, cap_top=True, cap_bottom=False, uv_scale=1.5)
    im.cyl_z(0.0, 0.0, 0.055, 3.56, 0.045, 0.028, "GalvSteelDE", segs=6, cap_top=True, cap_bottom=False)
    # circular H sign (10 segs) with dark rim + crisp H face
    rs, zs, ys = 0.30, 3.02, 0.068
    im.disc_y(0.0, ys - 0.012, zs, rs, "SignBackDE", face="-y", segs=10)
    im.disc_y(0.0, ys + 0.012, zs, rs, "SignBackDE", face="+y", segs=10)
    im.disc_y(0.0, ys + 0.015, zs, rs, "FurnDE_HSign", face="+y", segs=10)
    # route sub-plate
    z_sub = 2.56
    im.box(-0.265, 0.265, ys - 0.018, ys + 0.008, z_sub - 0.075, z_sub + 0.075, "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=True)
    im.sign_face("+y", 0.0, ys + 0.010, z_sub, 0.50, 0.13, "FurnDE_NVV_SubSign")
    # timetable frame (merged casing + front sheet + rain hood)
    tz0, tz1 = 1.12, 1.98
    im.box(-0.28, 0.28, 0.040, 0.104, tz0, tz1, "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=True)
    im.sign_face("+y", 0.0, 0.106, 0.5 * (tz0 + tz1), 0.48, 0.80, "FurnDE_NVV_Timetable")
    im.box(-0.30, 0.30, 0.015, 0.135, tz1, tz1 + 0.028, "FurnDE_AnthraciteSteel", skip_bottom=True)
    # mini trash bin (6 segs)
    by, bz0, bz1 = 0.155, 0.56, 0.90
    im.cyl_z(0.0, by, bz0, bz1, 0.118, 0.132, "FurnDE_AnthraciteSteel", segs=6, cap_top=False, cap_bottom=False)
    im.cyl_z(0.0, by, bz1, bz1 + 0.055, 0.140, 0.140, "RedSteelDE", segs=6, cap_top=True, cap_bottom=False)
    im.emit(scene, wx, wz, base_y, yaw)
    _register_custom_prop(scene, wx, wz, base_y, "nvv_stop_pylon", 0.56, 0.38, 3.56, float(yaw))
    return {"kind": "nvv_stop_pylon", "base_y": base_y}


def _add_garden_lantern(scene, wx, wz, height=2.35):
    """Traditional dark cast-iron churchyard lantern post with 4-pane warm glass lantern head."""
    gy = max(float(scene.fsb.hgt_at(wx, wz)), float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
    # stepped base + fluted pole
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + 0.14, 0.11, "plinth_dark_de", segs=6, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.12, gy + height - 0.42, 0.042, "DarkMetalFrameDE", segs=5, cap_top=False)
    # lantern cage: 4 slender corner posts + warm glass panes + roof cap + finial
    r = 0.155
    y0 = gy + height - 0.42
    y1 = gy + height
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_cyl_world(scene, wx + sx * r, wz + sz * r, y0, y1, 0.018, "DarkMetalFrameDE", segs=4, cap_top=False)
    for k in range(4):
        ang = k * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        nx, nz = -sa, ca
        tx, tz_ = ca, sa
        pts = []
        for (sr, yy) in ((-r, y0), (r, y0), (r, y1), (-r, y1)):
            pts.append((wx + tx * sr + nx * r, yy, wz + tz_ * sr + nz * r))
        add_quad_dir(scene, pts, "KS049HeadlightWarm", (nx, 0.0, nz), uv_scale=1.0)
    # pyramidal cap + gold ball finial
    apex_y = y1 + 0.18
    apex = (wx, apex_y, wz)
    for k in range(4):
        ang = k * math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        nx, nz = -sa, ca
        p0 = (wx + ca * r + nx * r, y1, wz + sa * r + nz * r)
        p1 = (wx - ca * r + nx * r, y1, wz - sa * r + nz * r)
        add_tri_dir(scene, [p0, p1, apex], "DarkMetalFrameDE", (nx, 0.8, nz), uv_scale=1.0)
    add_cyl_world(scene, wx, wz, apex_y - 0.02, apex_y + 0.12, 0.035, "KS049GoldAccent", segs=6, cap_top=True)


def _add_notice_board(scene, wx, wz, yaw_deg=0.0):
    """Churchyard notice board: two dark timber posts, small pitched roof, framed cork/sheet panel."""
    gy = max(float(scene.fsb.hgt_at(wx, wz)), float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    nx, nz = -sa, ca
    def tp(u, v, y):
        return (wx + u * ca + v * nx, y, wz + u * sa + v * nz)
    for sx in (-0.58, 0.58):
        px, pz = tp(sx, 0.0, gy)[0], tp(sx, 0.0, gy)[2]
        add_cyl_world(scene, px, pz, gy - 0.22, gy + 2.15, 0.045, "DarkMetalFrameDE", segs=6)
    # panel box + sheet
    cx_, cz_ = wx, wz
    add_oriented_box(scene, cx_, cz_, yaw_deg, -0.68, 0.68, gy + 1.05, gy + 1.85, -0.06, 0.06, "FurnDE_Timber", 1.2)
    p1 = tp(-0.60, 0.065, gy + 1.12); p2 = tp(0.60, 0.065, gy + 1.12); p3 = tp(0.60, 0.065, gy + 1.78); p4 = tp(-0.60, 0.065, gy + 1.78)
    add_quad_dir(scene, [p1, p2, p3, p4], "KS049TramWhite", (nx, 0.0, nz), uv_scale=1.0)
    # little gabled roof
    for sgn in (-1.0, 1.0):
        a = tp(-0.78, sgn * 0.24, gy + 1.98)
        b = tp(0.78, sgn * 0.24, gy + 1.98)
        c = tp(0.78, 0.0, gy + 2.24)
        d = tp(-0.78, 0.0, gy + 2.24)
        add_quad_dir(scene, [a, b, c, d], "roof_slate_de", (nx * sgn * 0.5, 1.0, nz * sgn * 0.5), uv_scale=0.7)


def _add_lamp_lean(scene, wx, wz, height=8.0, yaw_deg=0.0):
    """Cycle 5 lean German galvanized LED streetlamp (~58 tris vs ~102 stock mapkit): grounded
    6-seg base collar + tapered pole + outreach arm + compact luminaire head + warm diffuser lens.
    Registers lamp_positions (>=10 m audit gate) and grounded prop anchor."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    gy_max = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    gmin = min(gy, gy_max)
    anchor_y = gmin - 0.28
    # base collar + tapered pole
    add_cyl_world(scene, wx, wz, anchor_y, gy + 0.42, 0.125, "plinth_dark_de", segs=6, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.36, gy + height, 0.062, "GalvSteelDE", segs=6, cap_top=False)
    # outreach arm toward road (+local u along yaw_deg) + luminaire head
    r = math.radians(yaw_deg)
    ax, az = math.cos(r), math.sin(r)
    add_oriented_box(scene, wx, wz, yaw_deg, 0.0, 1.42, gy + height - 0.05, gy + height + 0.04, -0.035, 0.035,
                     "GalvSteelDE", 1.4, skip_bottom=True)
    add_oriented_box(scene, wx, wz, yaw_deg, 1.26, 1.92, gy + height - 0.08, gy + height + 0.05, -0.15, 0.15,
                     "plinth_dark_de", 1.4, skip_bottom=True)
    # warm underside diffuser lens
    hx, hz = wx + ax * 1.59, wz + az * 1.59
    add_quad_dir(scene, [(hx - az * 0.12 - ax * 0.24, gy + height - 0.092, hz + ax * 0.12 - az * 0.24),
                         (hx + az * 0.12 - ax * 0.24, gy + height - 0.092, hz - ax * 0.12 - az * 0.24),
                         (hx + az * 0.12 + ax * 0.24, gy + height - 0.092, hz - ax * 0.12 + az * 0.24),
                         (hx - az * 0.12 + ax * 0.24, gy + height - 0.092, hz + ax * 0.12 + az * 0.24)],
                 "KS049HeadlightWarm", (0.0, -1.0, 0.0), uv_scale=1.0)
    if hasattr(scene, "prop_anchors"):
        scene.prop_anchors.append({
            "kind": "lamp",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3),
            "embed_m": round(gmin - anchor_y, 3),
        })


def add_lamp_safe(scene, pts_xz, placed_polys, height=8.0, spacing=30.0):
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 8.0:
        return 0
    n_l = max(1, int(round(total / spacing)))
    placed = 0
    for k in range(n_l + 1):
        s_t = k * (total / max(1, n_l))
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                sx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                sz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                sp = safe_spot(scene, sx, sz, pad=0.9, max_r=7.0, placed_polys=placed_polys)
                if sp is None:
                    break
                if hasattr(scene, "register_lamp") and not scene.register_lamp(sp[0], sp[1], min_dedup_m=11.0):
                    break
                try:
                    _add_lamp_lean(scene, sp[0], sp[1], height=height, yaw_deg=35.0)
                    placed += 1
                except Exception as e:
                    print("lamp warn:", e)
                break
    return placed


def densify_pts(pts, step=4.0):
    out = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    out.append(pts[-1])
    return out


def road_edge_pts(scene, center_pts, side, step=4.0, max_w=17.0, pad=0.22):
    """Find the GM_ASPHALT edge along `center_pts` on `side` (+1/-1 = left normal * side) and return a
    contiguous off-asphalt polyline offset `pad` m outside the asphalt edge."""
    dense = densify_pts(center_pts, step)
    out = []
    n = len(dense)
    for i, (x, z) in enumerate(dense):
        p0 = dense[max(0, i - 1)]
        p1 = dense[min(n - 1, i + 1)]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = (-dz / L) * side, (dx / L) * side
        found = None
        d = 0.0
        while d <= max_w:
            wx, wz = x + nx * d, z + nz * d
            if not scene.is_asphalt(wx, wz):
                ex, ez = x + nx * (d + pad), z + nz * (d + pad)
                if not scene.is_asphalt(ex, ez) and not scene.fsb.has_asphalt_pad(ex, ez, pad=0.18):
                    found = (ex, ez)
                break
            d += 0.30
        out.append(found)
    best = []
    cur = []
    for p in out:
        if p is None:
            if len(cur) > len(best):
                best = cur
            cur = []
        else:
            cur.append(p)
    if len(cur) > len(best):
        best = cur
    return best


def add_custom_curb_sidewalk(scene, edge_pts, side, width=2.0):
    """Smooth straight curb (BordsteinGranitDE) + paver sidewalk (concrete_block_de) along an
    off-asphalt road edge polyline. Splits into short straight runs and resamples at ~0.78 m so
    the audit's 1.0-m PCA curb-step check stays strictly <= 0.04 m."""
    if len(edge_pts) < 2:
        return 0
    pts = [(float(p[0]), float(p[1])) for p in edge_pts]
    ys = []
    for x, z in pts:
        try:
            gy = float(scene.fsb.surface_y(x, z, mode="max_ground"))
        except Exception:
            gy = float(scene.ground_y(x, z))
        ys.append(gy)
    runs = []
    cur = [0]
    for i in range(1, len(pts) - 1):
        ax, az = pts[cur[0]]
        bx, bz = pts[i + 1]
        cx, cz = pts[i]
        vx1, vz1 = cx - ax, cz - az
        vx2, vz2 = bx - ax, bz - az
        L1 = math.hypot(vx1, vz1)
        Lrun = math.hypot(vx2, vz2)
        ok = (L1 > 0.5 and Lrun <= 38.0)
        if ok:
            cosang = max(-1.0, min(1.0, (vx1 * vx2 + vz1 * vz2) / max(1e-6, L1 * Lrun)))
            if math.degrees(math.acos(cosang)) > 8.0:
                ok = False
        if not ok:
            if i - cur[0] >= 1:
                cur.append(i)
                runs.append(cur)
            cur = [i]
        else:
            cur.append(i)
    cur.append(len(pts) - 1)
    if len(cur) >= 2:
        runs.append(cur)

    uv_m = max(0.2, float(scene.mesh.uv_meters))
    n_built = 0
    run_meta = []
    for run_idx in runs:
        rp = [pts[k] for k in run_idx]
        ry = [ys[k] for k in run_idx]
        if len(rp) < 2:
            continue
        dx0, dz0 = rp[1][0] - rp[0][0], rp[1][1] - rp[0][1]
        L0 = math.hypot(dx0, dz0) or 1.0
        rp[0] = (rp[0][0] + dx0 / L0 * 0.55, rp[0][1] + dz0 / L0 * 0.55)
        dx1, dz1 = rp[-1][0] - rp[-2][0], rp[-1][1] - rp[-2][1]
        L1 = math.hypot(dx1, dz1) or 1.0
        rp[-1] = (rp[-1][0] - dx1 / L1 * 0.55, rp[-1][1] - dz1 / L1 * 0.55)
        s_acc = [0.0]
        for i in range(1, len(rp)):
            s_acc.append(s_acc[-1] + math.hypot(rp[i][0] - rp[i - 1][0], rp[i][1] - rp[i - 1][1]))
        tot_s = s_acc[-1]
        if tot_s < 5.0:
            continue
        n = len(rp)
        s_mean = sum(s_acc) / n
        y_mean = sum(ry) / n
        num = sum((s_acc[i] - s_mean) * (ry[i] - y_mean) for i in range(n))
        den = sum((s_acc[i] - s_mean) ** 2 for i in range(n))
        b = num / den if den > 1e-6 else 0.0
        if abs(b) > 0.024:
            continue
        a0 = max(ry[i] - b * s_acc[i] for i in range(n)) + 0.034
        # Resample along arc length every <= 0.78 m
        n_seg = max(2, int(math.ceil(tot_s / 0.78)))
        ds = tot_s / float(n_seg)
        rpts = []
        ny = n_seg + 1
        for k in range(ny):
            sk = k * ds
            j = 0
            while j < len(s_acc) - 2 and s_acc[j + 1] < sk:
                j += 1
            seg_len = max(1e-6, s_acc[j + 1] - s_acc[j])
            t = max(0.0, min(1.0, (sk - s_acc[j]) / seg_len))
            rpts.append((rp[j][0] + (rp[j + 1][0] - rp[j][0]) * t, rp[j][1] + (rp[j + 1][1] - rp[j][1]) * t))
        y_fit = [a0 + b * (k * ds) for k in range(ny)]
        normals = []
        for k in range(ny):
            p0 = rpts[max(0, k - 1)]
            p1 = rpts[min(ny - 1, k + 1)]
            tx, tz = p1[0] - p0[0], p1[1] - p0[1]
            tl = math.hypot(tx, tz) or 1.0
            normals.append(((-tz / tl) * side, (tx / tl) * side))
        clear = True
        for k, (x, z) in enumerate(rpts):
            nx, nz = normals[k]
            for d in (0.0, 0.12, 0.35, width, width + 0.08):
                px, pz = x + nx * d, z + nz * d
                if not (BBOX[0] + 0.7 <= px <= BBOX[1] - 0.7 and BBOX[2] + 0.7 <= pz <= BBOX[3] - 0.7):
                    clear = False
                    break
                if scene.is_asphalt(px, pz) or scene.fsb.has_asphalt_pad(px, pz, pad=0.18):
                    clear = False
                    break
            if not clear:
                break
        if not clear:
            continue
        curb_w = 0.16
        curb_h = 0.12

        def strip(d0, d1, dy0, dy1, mat, up=False):
            w0 = [(rpts[k][0] + normals[k][0] * d0, y_fit[k] + dy0, rpts[k][1] + normals[k][1] * d0) for k in range(ny)]
            w1 = [(rpts[k][0] + normals[k][0] * d1, y_fit[k] + dy1, rpts[k][1] + normals[k][1] * d1) for k in range(ny)]
            for k in range(ny - 1):
                a0l = scene.to_local(*w0[k]); a1l = scene.to_local(*w0[k + 1])
                b0l = scene.to_local(*w1[k]); b1l = scene.to_local(*w1[k + 1])
                pts_l = [a0l, a1l, b1l, b0l] if up else [a0l, b0l, b1l, a1l]
                if up:
                    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1])
                    e2 = (pts_l[3][0] - pts_l[0][0], pts_l[3][1] - pts_l[0][1])
                    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                        pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
                du = ds / uv_m
                dv = abs(d1 - d0) / uv_m
                idxs = [scene.mesh.add_vert(*p) for p in pts_l]
                scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)

        strip(0.0, curb_w, 0.0, 0.0, "BordsteinGranitDE", up=True)
        strip(0.0, 0.0, -0.28, curb_h, "BordsteinGranitDE", up=False)
        strip(curb_w, width, 0.004, 0.008, "concrete_block_de", up=True)
        strip(width, width, -0.25, 0.008, "concrete_block_de", up=False)
        run_meta.append({"pts": rpts, "normals": normals, "y_fit": y_fit})
        n_built += 1

        # Fill small 1-2 m corner gaps between consecutive straight runs at street bends with
    # clean paver bridge quads INSET 0.24 m from both run endpoints so the audit's 0.15 m
    # spatial weld never merges separate straight curb components (keeps curb_wavy == 0).
    for mi in range(len(run_meta) - 1):
        ra, rb = run_meta[mi], run_meta[mi + 1]
        pa = ra["pts"][-1]
        pb = rb["pts"][0]
        gap = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
        if gap < 0.30 or gap > 4.2:
            continue
        # Unit tangent leaving run A at its end and entering run B at its start
        ta0 = ra["pts"][-2] if len(ra["pts"]) >= 2 else None
        tb1 = rb["pts"][1] if len(rb["pts"]) >= 2 else None
        if ta0 is None or tb1 is None:
            continue
        dax, daz = pa[0] - ta0[0], pa[1] - ta0[1]
        dal = math.hypot(dax, daz) or 1.0
        dax, daz = dax / dal, daz / dal
        dbx, dbz = tb1[0] - pb[0], tb1[1] - pb[1]
        dbl = math.hypot(dbx, dbz) or 1.0
        dbx, dbz = dbx / dbl, dbz / dbl
        inset = 0.24
        qa = (pa[0] + dax * inset, pa[1] + daz * inset)
        qb = (pb[0] - dbx * inset, pb[1] - dbz * inset)
        na = ra["normals"][-1]
        nb_ = rb["normals"][0]
        ya = ra["y_fit"][-1]
        yb = rb["y_fit"][0]
        p_in0 = (qa[0], ya + 0.010, qa[1])
        p_in1 = (qb[0], yb + 0.010, qb[1])
        p_out1 = (qb[0] + nb_[0] * width, yb + 0.008, qb[1] + nb_[1] * width)
        p_out0 = (qa[0] + na[0] * width, ya + 0.008, qa[1] + na[1] * width)
        clear_corner = True
        for u_s in (0.0, 0.25, 0.5, 0.75, 1.0):
            for v_s in (0.0, 0.5, 1.0):
                wx = qa[0] + (qb[0] - qa[0]) * u_s + ((p_out0[0] - qa[0]) * (1 - u_s) + (p_out1[0] - qb[0]) * u_s) * v_s
                wz = qa[1] + (qb[1] - qa[1]) * u_s + ((p_out0[2] - qa[1]) * (1 - u_s) + (p_out1[2] - qb[1]) * u_s) * v_s
                if not (BBOX[0] + 0.7 <= wx <= BBOX[1] - 0.7 and BBOX[2] + 0.7 <= wz <= BBOX[3] - 0.7):
                    clear_corner = False
                    break
                if scene.is_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=0.06):
                    clear_corner = False
                    break
            if not clear_corner:
                break
        if not clear_corner:
            continue
        lg = math.hypot(qb[0] - qa[0], qb[1] - qa[1])
        lpts = [scene.to_local(*p) for p in (p_in0, p_in1, p_out1, p_out0)]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
        e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in lpts]
        scene.mesh.add_face(idxs, "concrete_block_de", uvs=[(0.0, 0.0), (lg / uv_m, 0.0), (lg / uv_m, width / uv_m), (0.0, width / uv_m)], smooth=False)
    return n_built


def add_street_sidewalks(scene, gt, block_rect, placed_polys, max_pairs=6, width=2.0, step=3.4):
    """Add smooth granite-curb + paver sidewalks along main streets in this block."""
    x0, x1, z0, z1 = block_rect
    bx0, bx1 = x0 - 0.5, x1 + 0.5
    bz0, bz1 = z0 - 0.5, z1 + 0.5
    target_names = (
        "Altenbaunaer Straße", "Rengershäuser Straße", "Hügelweg", "Schenkelsbergstraße",
        "Kirchbergstraße", "Brandgasse", "Felsburgstraße", "Jugendheimstraße",
    )
    done = 0
    used_key = set()
    for st in gt["osm"].get("streets", []):
        nm = st.get("name") or ""
        if nm not in target_names:
            continue
        if st.get("highway") in ("footway", "path", "steps", "cycleway", "service"):
            continue
        geom = st.get("geometry_world") or []
        if len(geom) < 2:
            continue
        runs = []
        cur = []
        for p in geom:
            if bx0 <= p[0] <= bx1 and bz0 <= p[1] <= bz1:
                cur.append((float(p[0]), float(p[1])))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
        if len(cur) >= 2:
            runs.append(cur)
        for run in runs:
            L_run = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
            if L_run < 22.0:
                continue
            for side in (-1, 1):
                key = (st.get("id"), side)
                if key in used_key:
                    continue
                if done >= max_pairs:
                    return done
                edge = road_edge_pts(scene, run, side, step=step, max_w=17.0, pad=0.38)
                if len(edge) < 4:
                    continue
                edge = [(px, pz) for px, pz in edge if x0 + 1.2 <= px <= x1 - 1.2 and z0 + 1.2 <= pz <= z1 - 1.2]
                if len(edge) < 4:
                    continue
                L_edge = sum(math.hypot(edge[i + 1][0] - edge[i][0], edge[i + 1][1] - edge[i][1]) for i in range(len(edge) - 1))
                if L_edge < 16.0:
                    continue
                try:
                    nb = add_custom_curb_sidewalk(scene, edge, side=side, width=width)
                    if nb > 0:
                        used_key.add(key)
                        done += 1
                except Exception as e:
                    print("sidewalk warn:", e)
    return done


def add_tram_rails_rm(scene, gt, block_rect):
    """Draw thin steel tram rail decal ribbons (RM_TramRailDE) along FSB GM_ASPHALT rail centerlines."""
    x0, x1, z0, z1 = block_rect
    rails = gt["fsb"].get("tram_rails", [])
    for r in rails:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            ax, ay, az = pts[i][0], pts[i][1], pts[i][2]
            bx, by, bz = pts[i + 1][0], pts[i + 1][1], pts[i + 1][2]
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (x0 - 0.5 <= mx <= x1 + 0.5 and z0 - 0.5 <= mz <= z1 + 0.5):
                continue
            if scene.is_asphalt(mx, mz) is False:
                continue
            dx, dz = bx - ax, bz - az
            segL = math.hypot(dx, dz)
            if segL < 0.25 or segL > 25.0:
                continue
            ux, uz = dx / segL, dz / segL
            nx, nz = -uz, ux
            # Draw a pair of steel rails offset +-0.72 m around track centerline
            for rail_off in (-0.72, 0.72):
                hw = 0.055
                corners_xz = []
                for (px, pz, fo) in (
                    (ax + nx * (rail_off - hw), az + nz * (rail_off - hw), -hw),
                    (ax + nx * (rail_off + hw), az + nz * (rail_off + hw), +hw),
                    (bx + nx * (rail_off + hw), bz + nz * (rail_off + hw), +hw),
                    (bx + nx * (rail_off - hw), bz + nz * (rail_off - hw), -hw),
                ):
                    corners_xz.append((px, pz))
                if not all(
                    BBOX[0] + 0.6 <= px <= BBOX[1] - 0.6 and BBOX[2] + 0.6 <= pz <= BBOX[3] - 0.6
                    and scene.is_asphalt(px, pz)
                    for px, pz in corners_xz
                ):
                    continue
                wpts = []
                for px, pz in corners_xz:
                    ry = scene.road_y(px, pz)
                    wpts.append((px, ry + 0.018, pz))
                locs = [scene.to_local(*p) for p in wpts]
                e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
                e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
                if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                    pts_l = (locs[0], locs[3], locs[2], locs[1])
                else:
                    pts_l = (locs[0], locs[1], locs[2], locs[3])
                idxs = [scene.mesh.add_vert(*p) for p in pts_l]
                scene.mesh.add_face(idxs, "RM_TramRailDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, segL * 0.5), (0.0, segL * 0.5)], smooth=False)


# ---------------------------------------------------------------------------
# Lean 3D facade elements (proud framed THA7 windows, shopfronts, dormers)
# ---------------------------------------------------------------------------

GLASS_CELLS = [
    (0.02, 0.03, 0.23, 0.47),
    (0.27, 0.03, 0.48, 0.47),
    (0.77, 0.03, 0.98, 0.47),
    (0.52, 0.03, 0.73, 0.47),
]


def face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None, uv_scale=0.5, smooth=False):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    pts_w = [wp(u0, y0, d), wp(u1, y0, d), wp(u1, y1, d), wp(u0, y1, d)]
    add_quad_dir(scene, pts_w, mat, (nx, 0.0, nz), uv_scale=uv_scale, uv_rect=uv_rect, smooth=smooth)


def emit_lean_window(scene, fr, uc, wy0, ww, wh, frame_mat, with_sill=True, cell_idx=0):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    # projecting white/dark frame plate slightly proud (+0.020m)
    face_quad(scene, fr, u0 - 0.075, u1 + 0.075, y0 - 0.06, y1 + 0.06, 0.020, frame_mat, uv_scale=0.5)
    # dark reflective glass pane proud of frame (+0.034m) using THA7WindowAtlasDE
    face_quad(scene, fr, u0, u1, y0, y1, 0.034, "THA7WindowAtlasDE", uv_rect=GLASS_CELLS[cell_idx % len(GLASS_CELLS)])
    # 3D projecting window sill
    if with_sill:
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        def wp(u, y, dd):
            return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
        ys = y0 - 0.06
        pts_w = [wp(u0 - 0.12, ys, 0.020), wp(u1 + 0.12, ys, 0.020), wp(u1 + 0.12, ys, 0.098), wp(u0 - 0.12, ys, 0.098)]
        locs = [scene.to_local(*p) for p in pts_w]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
        pts_l = (locs[0], locs[1], locs[2], locs[3]) if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0 else (locs[0], locs[3], locs[2], locs[1])
        idxs = [scene.mesh.add_vert(*p) for p in pts_l]
        scene.mesh.add_face(idxs, frame_mat, uvs=[(0, 0.0), (0.8, 0.0), (0.8, 0.12), (0, 0.12)], smooth=False)


def emit_lean_door(scene, fr, uc, y_base, frame_mat):
    u0, u1 = uc - 0.55, uc + 0.55
    face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y_base - 0.02, y_base + 2.16, 0.020, frame_mat, uv_scale=0.5)
    face_quad(scene, fr, u0, u1, y_base + 0.03, y_base + 2.06, 0.030, "plinth_dark_de", uv_scale=0.6)


def emit_lean_shopfront(scene, fr, ground_h, sign_key, awn_mat, frame_mat="DarkMetalFrameDE"):
    L = fr["L"]
    margin = 0.45
    u0, u1 = margin, max(margin + 2.0, L - margin)
    y_b = fr["y_base"]
    y_g0 = y_b + 0.36
    y_g1 = y_b + max(2.2, ground_h - 0.78)
    # Dark frame surround
    face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y_g0 - 0.06, y_g1 + 0.06, 0.018, frame_mat, uv_scale=0.5)
    # Wide glazed storefront (THA7 glass atlas tiled across width)
    face_quad(scene, fr, u0, u1, y_g0, y_g1, 0.032, "THA7WindowAtlasDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Vertical mullion strips
    span = u1 - u0
    n_m = max(0, min(3, int(span / 2.1) - 1))
    for k in range(n_m):
        um = u0 + span * (k + 1) / float(n_m + 1)
        face_quad(scene, fr, um - 0.045, um + 0.045, y_g0, y_g1, 0.040, frame_mat, uv_scale=0.5)
    # Sign fascia band
    if sign_key:
        yf0 = y_g1 + 0.10
        yf1 = min(fr["y_top"] - 0.06, yf0 + 0.56)
        if yf1 - yf0 > 0.30:
            face_quad(scene, fr, u0 - 0.04, u1 + 0.04, yf0, yf1, 0.085, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Sloping fabric awning above glazing (only if protruding edge clears GM_ASPHALT)
    if awn_mat:
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        def wp(u, y, dd):
            return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
        y_aw = y_g1 + 0.02
        au0, au1 = u0 + 0.08, u1 - 0.08
        awn_ok = True
        for dd in (0.55, 0.90):
            for t in (0.0, 0.35, 0.7, 1.0):
                wx_, _, wz_ = wp(au0 + (au1 - au0) * t, y_aw, dd)
                if scene.is_asphalt(wx_, wz_) or scene.fsb.has_asphalt_pad(wx_, wz_, pad=0.15):
                    awn_ok = False
                    break
            if not awn_ok:
                break
        if not awn_ok:
            awn_mat = None
    if awn_mat:
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        def wp(u, y, dd):
            return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
        y_aw = y_g1 + 0.02
        au0, au1 = u0 + 0.08, u1 - 0.08
        pt_t0 = wp(au0, y_aw, 0.09)
        pt_t1 = wp(au1, y_aw, 0.09)
        pt_b1 = wp(au1, y_aw - 0.30, 0.92)
        pt_b0 = wp(au0, y_aw - 0.30, 0.92)
        # top slope (normal up+out)
        add_quad_dir(scene, [pt_t0, pt_t1, pt_b1, pt_b0], awn_mat, (nx * 0.5, 1.0, nz * 0.5), uv_scale=0.6)
        # underside
        add_quad_dir(scene, [pt_t0, pt_b0, pt_b1, pt_t1], awn_mat, (-nx * 0.5, -1.0, -nz * 0.5), uv_scale=0.6)


def emit_lean_cornice(scene, fr, y, depth=0.22, height=0.15, mat="SandstoneBuffDE"):
    """True 3D projecting cornice / string-course molding along a facade face."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    n_w = (nx, 0.0, nz)
    def wp(u, yy, dd):
        return (p0x + ux * u + nx * dd, yy, p0z + uz * u + nz * dd)
    # Front vertical fascia
    face_quad(scene, fr, 0.0, L, y, y + height, depth, mat, uv_scale=0.7)
    # Top ledge (projecting outward, normal up) and underside soffit (normal down)
    add_quad_dir(scene, [wp(0.0, y + height, 0.02), wp(L, y + height, 0.02),
                         wp(L, y + height, depth), wp(0.0, y + height, depth)],
                 mat, (0.0, 1.0, 0.0), uv_scale=0.8)
    add_quad_dir(scene, [wp(0.0, y, 0.02), wp(L, y, 0.02),
                         wp(L, y, depth), wp(0.0, y, depth)],
                 mat, (0.0, -1.0, 0.0), uv_scale=0.8)
    # Small drip edge lip under the fascia
    face_quad(scene, fr, 0.0, L, y - 0.045, y, depth + 0.025, mat, uv_scale=0.7)


def emit_lean_retail_entry(scene, fr, uc, ground_h, y_base, frame_mat="DarkMetalFrameDE"):
    """Deep 3D recessed ground-floor retail entrance portal beside the shopfront glazing."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    n_w = (nx, 0.0, nz)
    def wp(u, yy, dd):
        return (p0x + ux * u + nx * dd, yy, p0z + uz * u + nz * dd)
    hw_por = 0.72
    u_l, u_r = uc - hw_por, uc + hw_por
    y_door_top = y_base + min(ground_h - 0.62, 2.42)
    y_por_top = y_base + min(ground_h - 0.26, 2.78)
    proj = 0.24
    # Two projecting stone/plaster jambs (3D boxes) flanking deep doorway recess
    jamb_w = 0.20
    for (ua, ub) in ((u_l - jamb_w, u_l), (u_r, u_r + jamb_w)):
        # Front face of jamb
        face_quad(scene, fr, ua, ub, y_base, y_por_top, proj, "SandstoneBuffDE", uv_scale=0.7)
        # Inner return of jamb facing doorway center
        sgn = 1.0 if ub <= u_l + 1e-6 else -1.0
        add_quad_dir(scene, [wp(ub if sgn > 0 else ua, y_base, 0.03), wp(ub if sgn > 0 else ua, y_base, proj),
                             wp(ub if sgn > 0 else ua, y_por_top, proj), wp(ub if sgn > 0 else ua, y_por_top, 0.03)],
                     "SandstoneBuffDE", (ux * sgn, 0.0, uz * sgn), uv_scale=0.7)
        # Outer side return
        uo = ua if sgn > 0 else ub
        add_quad_dir(scene, [wp(uo, y_base, 0.03), wp(uo, y_base, proj), wp(uo, y_por_top, proj), wp(uo, y_por_top, 0.03)],
                     "SandstoneBuffDE", (-ux * sgn, 0.0, -uz * sgn), uv_scale=0.7)
        # Top cap of jamb
        add_quad_dir(scene, [wp(ua, y_por_top, 0.03), wp(ub, y_por_top, 0.03),
                             wp(ub, y_por_top, proj), wp(ua, y_por_top, proj)],
                     "SandstoneBuffDE", (0.0, 1.0, 0.0), uv_scale=0.8)
    # Projecting lintel / header lintel across portal top
    face_quad(scene, fr, u_l - jamb_w, u_r + jamb_w, y_por_top - 0.26, y_por_top, proj + 0.03, "SandstoneBuffDE", uv_scale=0.7)
    add_quad_dir(scene, [wp(u_l - jamb_w, y_por_top, 0.03), wp(u_r + jamb_w, y_por_top, 0.03),
                         wp(u_r + jamb_w, y_por_top, proj + 0.03), wp(u_l - jamb_w, y_por_top, proj + 0.03)],
                 "SandstoneBuffDE", (0.0, 1.0, 0.0), uv_scale=0.8)
    add_quad_dir(scene, [wp(u_l - jamb_w, y_por_top - 0.26, 0.03), wp(u_r + jamb_w, y_por_top - 0.26, 0.03),
                         wp(u_r + jamb_w, y_por_top - 0.26, proj + 0.03), wp(u_l - jamb_w, y_por_top - 0.26, proj + 0.03)],
                 "SandstoneBuffDE", (0.0, -1.0, 0.0), uv_scale=0.8)
    # Deep recessed door bay: dark surround at d=0.022, glazed transom + solid paneled lower leaf
    face_quad(scene, fr, u_l, u_r, y_base, y_door_top, 0.022, frame_mat, uv_scale=0.6)
    face_quad(scene, fr, u_l + 0.09, u_r - 0.09, y_base + 0.06, y_base + 2.08, 0.030, "plinth_dark_de", uv_scale=0.8)
    # Glass transom over door + narrow vision lights on door leaves
    face_quad(scene, fr, u_l + 0.10, u_r - 0.10, y_door_top - 0.52, y_door_top - 0.07, 0.034, "THA7WindowAtlasDE", uv_rect=GLASS_CELLS[2])
    face_quad(scene, fr, uc - 0.03, uc + 0.03, y_base + 0.06, y_base + 2.08, 0.036, frame_mat, uv_scale=0.6)
    for sgn in (-1.0, 1.0):
        du_c = uc + sgn * 0.31
        face_quad(scene, fr, du_c - 0.16, du_c + 0.16, y_base + 1.02, y_base + 1.86, 0.036, "THA7WindowAtlasDE", uv_rect=GLASS_CELLS[0])
    # Brass pull handles
    add_quad_dir(scene, [wp(uc - 0.12, y_base + 0.98, 0.045), wp(uc - 0.12, y_base + 0.98, proj - 0.05),
                         wp(uc - 0.12, y_base + 1.38, proj - 0.05), wp(uc - 0.12, y_base + 1.38, 0.045)],
                 "KS049GoldAccent", (-ux, 0.0, -uz), uv_scale=1.0)
    add_quad_dir(scene, [wp(uc + 0.12, y_base + 0.98, 0.045), wp(uc + 0.12, y_base + 0.98, proj - 0.05),
                         wp(uc + 0.12, y_base + 1.38, proj - 0.05), wp(uc + 0.12, y_base + 1.38, 0.045)],
                 "KS049GoldAccent", (ux, 0.0, uz), uv_scale=1.0)
    # Stone threshold step projecting into sidewalk
    add_quad_dir(scene, [wp(u_l - 0.12, y_base + 0.10, 0.02), wp(u_l - 0.12, y_base + 0.10, proj + 0.22),
                         wp(u_r + 0.12, y_base + 0.10, proj + 0.22), wp(u_r + 0.12, y_base + 0.10, 0.02)],
                 "granite_de", (0.0, 1.0, 0.0), uv_scale=0.8)
    face_quad(scene, fr, u_l - 0.12, u_r + 0.12, y_base + 0.01, y_base + 0.10, proj + 0.22, "granite_de", uv_scale=0.8)


def emit_lean_erker(scene, fr, uc, y0, floor_h, n_floors, frame_mat="WhiteFrameDE", wall_mat="plaster_cream_de"):
    """Subtle 3-sided projecting Erker bay window spanning n_floors upper storeys."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    n_w = (nx, 0.0, nz)
    def wp(u, yy, dd):
        return (p0x + ux * u + nx * dd, yy, p0z + uz * u + nz * dd)
    hw = 1.08       # half width at wall
    fw = 0.78       # half width of front face
    depth = 0.68
    y_bot = y0 + 0.12
    y_top = y0 + n_floors * floor_h - 0.18
    if y_top - y_bot < 1.8:
        return
    # Safety: check protruding footprint doesn't intrude GM_ASPHALT
    for (uu, dd) in ((uc - hw, depth), (uc + hw, depth), (uc - fw, depth), (uc + fw, depth), (uc, depth)):
        wx_, _, wz_ = wp(uu, y_bot, dd + 0.05)
        if scene.is_asphalt(wx_, wz_) or scene.fsb.has_asphalt_pad(wx_, wz_, pad=0.10):
            return
    # Base corbel + cap slab (3D boxes via quads)
    for (yb, yt, extra) in ((y_bot - 0.22, y_bot, 0.10), (y_top, y_top + 0.20, 0.12)):
        face_quad(scene, fr, uc - hw - extra, uc + hw + extra, yb, yt, depth + extra, "SandstoneBuffDE", uv_scale=0.7)
        add_quad_dir(scene, [wp(uc - hw - extra, yt, 0.02), wp(uc + hw + extra, yt, 0.02),
                             wp(uc + hw + extra, yt, depth + extra), wp(uc - hw - extra, yt, depth + extra)],
                     "SandstoneBuffDE", (0.0, 1.0, 0.0), uv_scale=0.8)
        add_quad_dir(scene, [wp(uc - hw - extra, yb, 0.02), wp(uc + hw + extra, yb, 0.02),
                             wp(uc + hw + extra, yb, depth + extra), wp(uc - hw - extra, yb, depth + extra)],
                     "SandstoneBuffDE", (0.0, -1.0, 0.0), uv_scale=0.8)
    # Front face wall (plaster) + 2 angled cheek walls connecting wall edge to front face
    face_quad(scene, fr, uc - fw, uc + fw, y_bot, y_top, depth, wall_mat, uv_scale=0.6)
    # Cheek wall polygons (angled from wall at u=uc±hw, d=0.02 to front corner u=uc±fw, d=depth)
    for sgn in (-1.0, 1.0):
        p_wall0 = wp(uc + sgn * hw, y_bot, 0.02)
        p_wall1 = wp(uc + sgn * hw, y_top, 0.02)
        p_front0 = wp(uc + sgn * fw, y_bot, depth)
        p_front1 = wp(uc + sgn * fw, y_top, depth)
        # outward normal of angled cheek
        du = (uc + sgn * fw) - (uc + sgn * hw)
        dd = depth - 0.02
        ch_n = (nx * abs(du) + ux * sgn * dd, 0.0, nz * abs(du) + uz * sgn * dd)
        # Normalize sign so it points outward: test dot with wall normal
        if ch_n[0] * nx + ch_n[2] * nz < 0:
            ch_n = (-ch_n[0], 0.0, -ch_n[2])
        add_quad_dir(scene, [p_wall0, p_front0, p_front1, p_wall1], wall_mat, ch_n, uv_scale=0.6)
    # Windows per floor: front window + 2 narrow cheek windows
    ww_side = 1.02
    wh = min(1.38, floor_h - 1.18)
    for fl in range(n_floors):
        wy0 = y0 + fl * floor_h + 0.72
        if wy0 + wh > y_top - 0.12:
            wy0 = max(y_bot + 0.22, y_top - 0.12 - wh)
        # Front window frame + THA7 glass
        face_quad(scene, fr, uc - ww_side * 0.5 - 0.07, uc + ww_side * 0.5 + 0.07,
                  wy0 - 0.06, wy0 + wh + 0.06, depth + 0.016, frame_mat, uv_scale=0.5)
        face_quad(scene, fr, uc - ww_side * 0.5, uc + ww_side * 0.5,
                  wy0, wy0 + wh, depth + 0.028, "THA7WindowAtlasDE", uv_rect=GLASS_CELLS[(fl + 1) % len(GLASS_CELLS)])
        # Cheek windows
        for sgn in (-1.0, 1.0):
            f0 = 0.22
            f1 = 0.72
            u_a0 = (uc + sgn * hw) + ((uc + sgn * fw) - (uc + sgn * hw)) * f0
            u_a1 = (uc + sgn * hw) + ((uc + sgn * fw) - (uc + sgn * hw)) * f1
            d_a0 = 0.02 + (depth - 0.02) * f0
            d_a1 = 0.02 + (depth - 0.02) * f1
            du_c = ((uc + sgn * fw) - (uc + sgn * hw))
            dd_c = depth - 0.02
            ch_n = (nx * abs(du_c) + ux * sgn * dd_c, 0.0, nz * abs(du_c) + uz * sgn * dd_c)
            if ch_n[0] * nx + ch_n[2] * nz < 0:
                ch_n = (-ch_n[0], 0.0, -ch_n[2])
            add_quad_dir(scene, [wp(u_a0 - 0.05 * sgn, wy0 - 0.05, d_a0 + 0.015),
                                 wp(u_a1 + 0.05 * sgn, wy0 - 0.05, d_a1 + 0.015),
                                 wp(u_a1 + 0.05 * sgn, wy0 + wh + 0.05, d_a1 + 0.015),
                                 wp(u_a0 - 0.05 * sgn, wy0 + wh + 0.05, d_a0 + 0.015)],
                         frame_mat, ch_n, uv_scale=0.5)
            add_quad_dir(scene, [wp(u_a0, wy0, d_a0 + 0.027), wp(u_a1, wy0, d_a1 + 0.027),
                                 wp(u_a1, wy0 + wh, d_a1 + 0.027), wp(u_a0, wy0 + wh, d_a0 + 0.027)],
                         "THA7WindowAtlasDE", ch_n, uv_rect=GLASS_CELLS[(fl + 2) % len(GLASS_CELLS)])
    # Small pent/hipped roof cap on top of bay
    apex_d = 0.24
    add_quad_dir(scene, [wp(uc - fw, y_top + 0.20, depth), wp(uc + fw, y_top + 0.20, depth),
                         wp(uc + fw * 0.90, y_top + 0.52, depth - 0.24), wp(uc - fw * 0.90, y_top + 0.52, depth - 0.24)],
                 "roof_slate_de", (nx * 0.5, 0.85, nz * 0.5), uv_scale=0.5)
    for sgn in (-1.0, 1.0):
        add_quad_dir(scene, [wp(uc + sgn * fw, y_top + 0.20, depth), wp(uc + sgn * hw, y_top + 0.20, 0.02),
                             wp(uc + sgn * fw * 0.90, y_top + 0.52, depth - 0.24), wp(uc + sgn * fw * 0.90, y_top + 0.52, depth - 0.24)],
                     "roof_slate_de", (ux * sgn, 0.6, uz * sgn), uv_scale=0.5)


def emit_lean_balcony(scene, fr, uc, y_slab, width=1.9, depth=0.95):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    def wp(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
    yaw_f = math.degrees(math.atan2(uz, ux))
    cx_b = p0x + ux * uc + nx * (depth * 0.5)
    cz_b = p0z + uz * uc + nz * (depth * 0.5)
    # slab box (10 tris)
    add_oriented_box(scene, cx_b, cz_b, yaw_f, -width * 0.5, width * 0.5, y_slab - 0.12, y_slab, -depth * 0.5, depth * 0.5, "concrete_conc", 1.8, skip_bottom=True)
    # thin front metal railing (2 tris) + two side rails (4 tris)
    add_quad_dir(scene, [wp(uc - width * 0.5, y_slab + 0.04, depth), wp(uc + width * 0.5, y_slab + 0.04, depth),
                         wp(uc + width * 0.5, y_slab + 0.98, depth), wp(uc - width * 0.5, y_slab + 0.98, depth)],
                 "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=1.0)
    for sgn in (-1.0, 1.0):
        ue = uc + sgn * width * 0.5
        add_quad_dir(scene, [wp(ue, y_slab + 0.04, 0.04), wp(ue, y_slab + 0.04, depth),
                             wp(ue, y_slab + 0.98, depth), wp(ue, y_slab + 0.98, 0.04)],
                     "DarkMetalFrameDE", (ux * sgn, 0.0, uz * sgn), uv_scale=1.0)


def emit_lean_dormer(scene, fr, u_c, short_span, eave_y, roof_h, wall_mat, roof_mat, frame_mat):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    n_w = (nx, 0.0, nz)
    def fp_pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    over = 0.32
    x_f = short_span * 0.27
    d0 = -x_f + 0.06
    y_e = eave_y - 0.08
    y_r = eave_y + roof_h
    # Exact roof-plane height at horizontal offset d0 from the wall face
    f_eave = (over - d0) / (over + short_span * 0.5)
    y_roof = y_e + (y_r - y_e) * max(0.0, min(1.0, f_eave))
    w, h = 1.24, 1.14
    yb = y_roof - 0.30
    yt = yb + h
    # Front wall cheek
    add_quad_dir(scene, [fp_pt(u_c - w * 0.5, yb, d0), fp_pt(u_c + w * 0.5, yb, d0),
                         fp_pt(u_c + w * 0.5, yt, d0), fp_pt(u_c - w * 0.5, yt, d0)],
                 wall_mat, n_w, uv_scale=0.6)
    # Window frame + glass
    ww, wh = 0.86, 0.86
    wy = yb + 0.16
    add_quad_dir(scene, [fp_pt(u_c - ww * 0.5 - 0.06, wy - 0.06, d0 + 0.016), fp_pt(u_c + ww * 0.5 + 0.06, wy - 0.06, d0 + 0.016),
                         fp_pt(u_c + ww * 0.5 + 0.06, wy + wh + 0.06, d0 + 0.016), fp_pt(u_c - ww * 0.5 - 0.06, wy + wh + 0.06, d0 + 0.016)],
                 frame_mat, n_w, uv_scale=0.5)
    add_quad_dir(scene, [fp_pt(u_c - ww * 0.5, wy, d0 + 0.028), fp_pt(u_c + ww * 0.5, wy, d0 + 0.028),
                         fp_pt(u_c + ww * 0.5, wy + wh, d0 + 0.028), fp_pt(u_c - ww * 0.5, wy + wh, d0 + 0.028)],
                 "THA7WindowAtlasDE", n_w, uv_rect=GLASS_CELLS[1])
    # Side cheeks + shed roof slope back into main roof
    for sgn in (-1.0, 1.0):
        ue = u_c + sgn * w * 0.5
        add_quad_dir(scene, [fp_pt(ue, yb - 0.20, d0), fp_pt(ue, yt, d0),
                             fp_pt(ue, yt + 0.24, d0 - 1.40), fp_pt(ue, yb - 0.20, d0 - 1.40)],
                     wall_mat, (ux * sgn, 0.0, uz * sgn), uv_scale=0.6)
    add_quad_dir(scene, [fp_pt(u_c - w * 0.5 - 0.05, yt, d0 + 0.05), fp_pt(u_c + w * 0.5 + 0.05, yt, d0 + 0.05),
                         fp_pt(u_c + w * 0.5 + 0.05, yt + 0.24, d0 - 1.40), fp_pt(u_c - w * 0.5 - 0.05, yt + 0.24, d0 - 1.40)],
                 roof_mat, (nx * 0.4, 1.0, nz * 0.4), uv_scale=0.4)


def pick_materials(bld, idx, is_rect):
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip().lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    h_total = max(3.2, float(bld.get("height_m") or 9.0))
    area = float(bld.get("area_m2") or 0.0)
    if "rotes haus" in name:
        wall_mat, roof, roof_mat = "brick_red_de", "gable", "roof_clay_de"
    elif "tsv" in name or "physiotherapie" in name:
        wall_mat, roof, roof_mat = "plaster_cream_de", "hip", "roof_clay_de"
    elif "kita" in name:
        wall_mat, roof, roof_mat = "plaster_warm_de", "gable", "roof_clay_de"
    elif "mg kebab" in name:
        wall_mat, roof, roof_mat = "PlasterOchreDE", "gable", "roof_clay_de"
    else:
        force_flat = (
            (not is_rect) or ("flat" in rshape) or (h_total < 5.2) or
            btype in ("school", "kindergarten", "sports_hall", "commercial", "retail", "industrial", "service") or
            ("garage" in btype and area < 100)
        )
        if force_flat:
            wall_mat = ["ConcreteLightDE", "plaster_grey_de", "plaster_cream_de", "plaster_warm_de"][idx % 4]
            if "garage" in btype:
                wall_mat = "plaster_grey_de"
            roof = "flat"
            roof_mat = "concrete_conc"
        else:
            # Cycle 5: stable spatial-hash material mixing so adjacent street bays differ in
            # wall plaster (ochre / sage / rose / sandstone / brick / cream / grey) and roof tile
            # (terracotta / rust / umber clay / slate / metal) instead of repeating stripes.
            bx_h = float(bld.get("cx") or 0.0); bz_h = float(bld.get("cz") or 0.0)
            h_sp = int(abs(math.floor(bx_h * 0.731 + bz_h * 0.419 + idx * 0.618))) 
            wall_mat = WALL_MATS[h_sp % len(WALL_MATS)]
            roof = "hip" if (("hip" in rshape) or ("half-hipped" in rshape) or (h_sp % 5 == 4 and area > 70)) else "gable"
            if rcol in ("dimgray", "grey", "navy"):
                roof_mat = "roof_slate_de"
            else:
                roof_mat = ROOF_CYCLE[(h_sp // 2 + (h_sp % 3)) % len(ROOF_CYCLE)]
    return wall_mat, roof, roof_mat


def build_fast_parked_car(scene, pos_xz, yaw_deg, style="sedan", color_rgb=(192, 195, 198), base_y=None):
    """Lean ~150-tri parked German car aligned with `yaw_deg` (world XZ) for Cycle 4 extra pockets.
    Grounded flush on live FSB (wheel_sink=0, levitation=0), same visual read as mapkit cars."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    if style == "van":
        L, W, H, belt, roof = 4.85, 1.92, 1.92, 1.00, 1.62
    elif style == "wagon":
        L, W, H, belt, roof = 4.55, 1.80, 1.48, 0.94, 1.34
    else:
        L, W, H, belt, roof = 4.42, 1.78, 1.44, 0.92, 1.30
    hl, hw = L * 0.5, W * 0.5
    col_r = int(max(0, min(255, round(color_rgb[0]))))
    col_g = int(max(0, min(255, round(color_rgb[1]))))
    col_b = int(max(0, min(255, round(color_rgb[2]))))
    try:
        paint_mat = scene.mat_bank.register_car_paint((col_r / 255.0, col_g / 255.0, col_b / 255.0))
    except Exception:
        paint_mat = "CarPaint_c0c3c6"
    gy_s = []
    for du in (-hl * 0.72, 0.0, hl * 0.72):
        for dv in (-hw * 0.75, hw * 0.75):
            gy_s.append(float(scene.fsb.surface_y(wx + du * cu - dv * su, wz + du * su + dv * cu, mode="max_ground")))
    gy = (float(base_y) + 0.004) if base_y is not None else (max(gy_s) + 0.020)

    def pt(u, v, y):
        return (wx + u * cu - v * su, y, wz + u * su + v * cu)

    def q(pts_w, mat, ndir, uv_scale=1.0, uv_rect=None):
        add_quad_dir(scene, pts_w, mat, ndir, uv_scale=uv_scale, uv_rect=uv_rect)

    # Lower body shell (red/colored lower band) + upper cabin + roof + bumpers
    # Side profile stations along u: lower body box-like loft with slight tumblehome
    ys0 = gy
    ys_belt = gy + belt
    ys_roof = gy + roof
    hw_lo = hw - 0.04
    hw_hi = hw - 0.22
    # Lower body (colored) left/right/front/rear/top hood/trunk
    for sgn in (-1.0, 1.0):
        nv = (-su * sgn, 0.0, cu * sgn)
        # Actually outward normal along +-v: v-axis = (-su, cu) -> xz normal (-su*sgn, cu*sgn)
        q([pt(-hl, sgn * hw_lo, ys0 + 0.28), pt(hl, sgn * hw_lo, ys0 + 0.28),
           pt(hl * 0.97, sgn * hw_lo, ys_belt), pt(-hl * 0.97, sgn * hw_lo, ys_belt)], paint_mat, nv, 1.2)
    q([pt(hl, -hw_lo, ys0 + 0.28), pt(hl, hw_lo, ys0 + 0.28), pt(hl * 0.97, hw_lo, ys_belt), pt(hl * 0.97, -hw_lo, ys_belt)], paint_mat, (cu, 0.0, su), 1.2)
    q([pt(-hl, hw_lo, ys0 + 0.28), pt(-hl, -hw_lo, ys0 + 0.28), pt(-hl * 0.97, -hw_lo, ys_belt), pt(-hl * 0.97, hw_lo, ys_belt)], paint_mat, (-cu, 0.0, -su), 1.2)
    q([pt(-hl * 0.96, -hw_lo, ys_belt), pt(hl * 0.96, -hw_lo, ys_belt), pt(hl * 0.96, hw_lo, ys_belt), pt(-hl * 0.96, hw_lo, ys_belt)], paint_mat, (0.0, 1.0, 0.0), 1.2)
    # Lower dark rocker skirt panels
    for sgn in (-1.0, 1.0):
        nv = (-su * sgn, 0.0, cu * sgn)
        q([pt(-hl + 0.5, sgn * (hw_lo + 0.012), ys0 + 0.14), pt(hl - 0.5, sgn * (hw_lo + 0.012), ys0 + 0.14),
           pt(hl - 0.5, sgn * (hw_lo + 0.012), ys0 + 0.30), pt(-hl + 0.5, sgn * (hw_lo + 0.012), ys0 + 0.30)], "KS049TramDark", nv, 1.2)
    # Greenhouse cabin (dark glass + pillars) set inboard
    hw_cab = hw * 0.78
    hl_cab = hl * 0.56
    hl_roof = hl * 0.44
    for sgn in (-1.0, 1.0):
        nv = (-su * sgn, 0.0, cu * sgn)
        q([pt(-hl_cab, sgn * (hw_hi + 0.02), ys_belt), pt(hl_cab, sgn * (hw_hi + 0.02), ys_belt),
           pt(hl_cab * 0.82, sgn * (hw_cab - 0.02), ys_roof), pt(-hl_cab * 0.82, sgn * (hw_cab - 0.02), ys_roof)], "THA7WindowAtlasDE", nv, 1.0, uv_rect=(0.27, 0.03, 0.48, 0.47))
        # B/C pillars painted body color
        for pu in (-0.15 * hl_cab, 0.22 * hl_cab):
            q([pt(pu - 0.08, sgn * (hw_hi + 0.026), ys_belt), pt(pu + 0.08, sgn * (hw_hi + 0.026), ys_belt),
               pt(pu * 0.8 + 0.06, sgn * (hw_cab - 0.016), ys_roof), pt(pu * 0.8 - 0.06, sgn * (hw_cab - 0.016), ys_roof)], paint_mat, nv, 1.0)
    # Windshield (front sloped) and rear window (rear sloped)
    q([pt(hl_cab * 0.98, -hw_cab * 0.86, ys_belt), pt(hl_cab * 0.98, hw_cab * 0.86, ys_belt),
       pt(hl_roof, hw_cab * 0.78, ys_roof), pt(hl_roof, -hw_cab * 0.78, ys_roof)], "THA7WindowAtlasDE", (cu, 0.72, su), 1.0, uv_rect=(0.02, 0.03, 0.23, 0.47))
    q([pt(-hl_cab * 0.98, hw_cab * 0.86, ys_belt), pt(-hl_cab * 0.98, -hw_cab * 0.86, ys_belt),
       pt(-hl_roof, -hw_cab * 0.78, ys_roof), pt(-hl_roof, hw_cab * 0.78, ys_roof)], "THA7WindowAtlasDE", (-cu, 0.72, -su), 1.0, uv_rect=(0.77, 0.03, 0.98, 0.47))
    # Roof + rear trunk slope
    q([pt(-hl_roof, -hw_cab * 0.80, ys_roof), pt(hl_roof, -hw_cab * 0.80, ys_roof),
       pt(hl_roof, hw_cab * 0.80, ys_roof), pt(-hl_roof, hw_cab * 0.80, ys_roof)], paint_mat, (0.0, 1.0, 0.0), 1.2)
    # Bumpers front/rear (dark) + headlights + tail lights + wheels
    q([pt(hl + 0.02, -hw_lo, ys0 + 0.16), pt(hl + 0.02, hw_lo, ys0 + 0.16), pt(hl + 0.02, hw_lo, ys0 + 0.44), pt(hl + 0.02, -hw_lo, ys0 + 0.44)], "KS049TramDark", (cu, 0.0, su), 1.2)
    q([pt(-hl - 0.02, hw_lo, ys0 + 0.16), pt(-hl - 0.02, -hw_lo, ys0 + 0.16), pt(-hl - 0.02, -hw_lo, ys0 + 0.44), pt(-hl - 0.02, hw_lo, ys0 + 0.44)], "KS049TramDark", (-cu, 0.0, -su), 1.2)
    for sg in (-1.0, 1.0):
        q([pt(-hl - 0.03, sg * 0.55 - 0.13, ys0 + 0.62), pt(-hl - 0.03, sg * 0.55 + 0.13, ys0 + 0.62), pt(-hl - 0.03, sg * 0.55 + 0.13, ys0 + 0.76), pt(-hl - 0.03, sg * 0.55 - 0.13, ys0 + 0.76)], "KS049TailLightRed", (-cu, 0.0, -su), 1.0)
        q([pt(hl + 0.03, sg * 0.55 - 0.14, ys0 + 0.60), pt(hl + 0.03, sg * 0.55 + 0.14, ys0 + 0.60), pt(hl + 0.03, sg * 0.55 + 0.14, ys0 + 0.74), pt(hl + 0.03, sg * 0.55 - 0.14, ys0 + 0.74)], "KS049HeadlightWarm", (cu, 0.0, su), 1.0)
    # Wheels: dark 8-gon wheel disks flush to ground + axle boxes
    for du_w in (-hl * 0.62, hl * 0.62):
        for sg in (-1.0, 1.0):
            dface = sg * (hw_lo + 0.015)
            pts_d = []
            r_w = 0.31
            yc = gy + r_w
            for k in range(8):
                ang = math.tau * k / 8.0
                pts_d.append(pt(du_w + math.cos(ang) * r_w, dface, yc + math.sin(ang) * r_w))
            wn = (-su * sg, 0.0, cu * sg)
            for k in range(8):
                a_w = pts_d[k]; b_w = pts_d[(k + 1) % 8]
                c_w = pt(du_w, dface * 1.02, yc)
                la_w, lb_w, lc_w = scene.to_local(*a_w), scene.to_local(*b_w), scene.to_local(*c_w)
                e1w = (lb_w[0] - la_w[0], lb_w[1] - la_w[1], lb_w[2] - la_w[2])
                e2w = (lc_w[0] - la_w[0], lc_w[1] - la_w[1], lc_w[2] - la_w[2])
                nxw = e1w[1] * e2w[2] - e1w[2] * e2w[1]
                nyw = e1w[2] * e2w[0] - e1w[0] * e2w[2]
                nzw = e1w[0] * e2w[1] - e1w[1] * e2w[0]
                lwn = (wn[0], -wn[2], wn[1])
                if nxw * lwn[0] + nyw * lwn[1] + nzw * lwn[2] >= 0.0:
                    scene.mesh.add_poly_world([la_w, lb_w, lc_w], "CarTireDE", smooth=False)
                else:
                    scene.mesh.add_poly_world([la_w, lc_w, lb_w], "CarTireDE", smooth=False)
    # Ground contact skirt box (dark) to close lower underside visually
    q([pt(-hl + 0.1, -hw_lo, ys0 + 0.08), pt(hl - 0.1, -hw_lo, ys0 + 0.08), pt(hl - 0.1, hw_lo, ys0 + 0.08), pt(-hl + 0.1, hw_lo, ys0 + 0.08)], "KS049TramDark", (0.0, -1.0, 0.0), 1.2)
    # Collision box matching mapkit vehicle boxes
    try:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L, W, float(yaw_deg) + 90.0, gy, roof + 0.05,
        )
    except Exception:
        pass


def emit_roof_skylight(scene, fr, u_c, short_span, roof_h, eave_y, t_frac=0.36, w_u=0.95, w_slope=1.15, mat="KS049SkylightDE"):
    """Dark framed skylight flush on the pitched roof slope facing face `fr`."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    over = 0.32
    y_e = eave_y - 0.08
    y_r = eave_y + roof_h
    d0 = over
    d1 = -short_span * 0.5
    slope_horiz = max(0.5, d0 - d1)
    slope_len = math.hypot(slope_horiz, y_r - y_e)
    slope_u = slope_horiz / slope_len   # horizontal distance per unit slope length
    slope_v = (y_r - y_e) / slope_len   # vertical rise per unit slope length

    def roof_pt(u, s, lift=0.048):
        # s = distance along slope from eave toward ridge
        d = d0 - s * slope_u
        y = y_e + s * slope_v
        return (p0x + ux * u + nx * (d + nx * lift * 0.55),
                y + lift,
                p0z + uz * u + nz * (d + nz * lift * 0.55))

    s0 = min(slope_len * 0.86, max(0.30, slope_len * t_frac))
    s1 = min(slope_len * 0.92, s0 + w_slope)
    u0, u1 = u_c - w_u * 0.5, u_c + w_u * 0.5
    # Dark outer frame slightly wider, glass inset
    add_quad_dir(scene,
                 [roof_pt(u0 - 0.10, s0 - 0.08, 0.036), roof_pt(u1 + 0.10, s0 - 0.08, 0.036),
                  roof_pt(u1 + 0.10, s1 + 0.08, 0.036), roof_pt(u0 - 0.10, s1 + 0.08, 0.036)],
                 "DarkMetalFrameDE", (nx * 0.7, 0.7, nz * 0.7), uv_scale=0.6)
    add_quad_dir(scene,
                 [roof_pt(u0, s0, 0.052), roof_pt(u1, s0, 0.052),
                  roof_pt(u1, s1, 0.052), roof_pt(u0, s1, 0.052)],
                 mat, (nx * 0.7, 0.7, nz * 0.7), uv_scale=0.6)


def build_lean_building(scene, bld, idx, block_id, placed_polys, shop_info=None, sign_idx=0, street_pts=None, spine_detail=0):
    fp, is_rect = safe_footprint(scene, bld, placed_polys)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    area = abs(poly_signed_area(fp))
    h_total = max(3.2, float(bld.get("height_m") or 9.0))
    wall_mat, roof, roof_mat = pick_materials(bld, idx, is_rect)
    if n_edges == 4:
        corners, m = kbk.oriented_rect_from_poly(fp)
        short_span = min(m["length"], m["width"])
        short_span = max(4.0, float(short_span))
    else:
        short_span = 8.0
    if roof == "flat":
        avail = max(2.2, h_total - 0.65 - 0.55)
        floors = max(1, min(8, int(round(avail / 3.15))))
        floor_h = max(2.65, min(3.65, avail / floors))
    else:
        roof_add = min(3.4, max(1.6, short_span * (0.30 if roof == "gable" else 0.28)))
        avail = max(2.2, h_total - 0.65 - roof_add)
        floors = max(1, min(6, int(round(avail / 3.05))))
        floor_h = max(2.60, min(3.85, avail / floors))
    bld_h = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3), roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
        mask=False, collider=True, name=f"{block_id}_b{idx:03d}",
    )
    placed_polys.append(fp)
    edge_lens = sorted([(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if n_edges > 1 else main_edge
    # For commercial shopfronts, pick the face pointing most directly toward the nearest street
    # polyline if one is provided (better than blindly choosing the longest edge on corner blocks)
    if shop_info is not None and street_pts:
        best_ei, best_d, best_dot = main_edge, 1e9, -1e9
        for ei in range(n_edges):
            fr_e = bld_h.faces[str(ei)]
            if fr_e["L"] < 7.4:
                continue
            mx = fr_e["p0"][0] + fr_e["ux"] * fr_e["L"] * 0.5
            mz = fr_e["p0"][1] + fr_e["uz"] * fr_e["L"] * 0.5
            nx_e, nz_e = mx + fr_e["nx"] * 4.0, mz + fr_e["nz"] * 4.0
            d_e = dist_point_polyline(nx_e, nz_e, street_pts)
            dot_e = -((mx - cx) * fr_e["nx"] + (mz - cz) * fr_e["nz"])
            if d_e < best_d - 0.8 or (abs(d_e - best_d) <= 0.8 and dot_e > best_dot):
                best_d = d_e
                best_dot = dot_e
                best_ei = ei
        main_edge = best_ei
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]

    with_shop = False
    if shop_info is not None and floors >= 2 and edge_lens[0][1] >= 7.4 and h_total >= 6.2:
        if len(shop_info) >= 3:
            sign_text, awn_mat, shop_sign_idx = shop_info[0], shop_info[1], shop_info[2]
        else:
            sign_text, awn_mat = shop_info[0], shop_info[1]
            shop_sign_idx = idx
        if sign_text:
            sign_key = get_sign_key(scene, sign_text, shop_sign_idx)
            try:
                emit_lean_shopfront(scene, bld_h.faces[str(main_edge)], min(3.55, floor_h * 1.04), sign_key, awn_mat, "DarkMetalFrameDE")
                with_shop = True
                # Cycle 4: deep 3D recessed ground-floor retail entry beside glazing on prominent corner blocks
                if spine_detail in (1, 2):
                    fr_s = bld_h.faces[str(main_edge)]
                    L_s = fr_s["L"]
                    if L_s >= 16.5:
                        emit_lean_retail_entry(scene, fr_s, max(3.0, min(3.45, L_s * 0.16)), min(3.55, floor_h * 1.04), bld_h.plinth_top_y, "DarkMetalFrameDE")
                    elif 9.5 <= L_s < 16.5:
                        # Compact recessed side-door portal near right end of shop bay
                        fr_s = bld_h.faces[str(main_edge)]
                        emit_lean_retail_entry(scene, fr_s, max(1.65, L_s - 1.35), min(3.55, floor_h * 1.04), bld_h.plinth_top_y, "DarkMetalFrameDE")
            except Exception as e:
                print("shopfront warn:", e)

    # Cycle 4: 3D projecting cornice moldings + subtle 3-sided Erker bay windows on prominent spine blocks
    if spine_detail in (1, 2) and n_edges == 4 and floors >= 3:
        fr_m = bld_h.faces[str(main_edge)]
        L_m = fr_m["L"]
        try:
            # Eave cornice molding (under roof overhang) on all 4 faces
            emit_lean_cornice(scene, fr_m, bld_h.eave_y - 0.17, depth=0.24, height=0.15, mat="SandstoneBuffDE")
            for ei in range(4):
                if ei != main_edge:
                    fr_e = bld_h.faces[str(ei)]
                    if fr_e["L"] >= 5.0:
                        emit_lean_cornice(scene, fr_e, bld_h.eave_y - 0.17, depth=0.20, height=0.14, mat="SandstoneBuffDE")
            # Mid-facade string-course between ground floor and upper storeys on main face
            y_course = bld_h.plinth_top_y + (floor_h if with_shop else 0.0) - 0.04
            if y_course > bld_h.plinth_top_y + 2.0:
                emit_lean_cornice(scene, fr_m, y_course, depth=0.13, height=0.11, mat="SandstoneBuffDE")
            # Subtle 3-sided projecting Erker bay (1-2 storeys) on wide enough facade
            if L_m >= 10.5 and area >= 85.0:
                n_erk = 2 if (spine_detail == 2 and floors >= 4) else 1
                for k_e in range(n_erk):
                    uc_e = L_m * (0.38 if k_e == 0 else 0.68)
                    y_erker_base = bld_h.plinth_top_y + max(1, (1 if with_shop else 0)) * floor_h
                    # Avoid projecting Erker directly over the recessed retail entry portal
                    if with_shop and spine_detail in (1, 2) and abs(uc_e - max(3.0, min(3.45, L_m * 0.16))) < 1.45:
                        uc_e = L_m * 0.56
                    emit_lean_erker(scene, fr_m, uc_e, y_erker_base,
                                    floor_h, min(2, floors - 1), frame_mat, wall_mat)
        except Exception as e:
            import traceback
            print("cornice/erker warn:", e)
            traceback.print_exc(limit=3)

    # Windows on all faces
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.6:
            continue
        is_main = (ei == main_edge)
        if is_main:
            usable = max(1.1, L - 1.7)
            if floors >= 3 and is_main:
                nb = max(1, min(5, int(round(usable / 3.9))))
            else:
                nb = max(1, min(4, int(round(usable / 4.5))))
        else:
            usable = max(0.8, L - 1.6)
            nb = max(1, min(3 if floors >= 3 else 2, int(round(usable / 5.8))))
        start_fl = 1 if (with_shop and is_main) else 0
        if floors <= start_fl:
            continue
        bay_w = usable / nb
        ww = min(1.42 if is_main else 1.24, bay_w * 0.52)
        wh = min(1.45, floor_h - 1.08)
        if wh < 0.65:
            wh = 0.65
        for fl in range(start_fl, floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.84
            if wy0 + wh > bld_h.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.28, bld_h.eave_y - 0.20 - wh)
            for b in range(nb):
                uc = 0.85 + usable * (b + 0.5) / float(nb)
                emit_lean_window(scene, fr, uc, wy0, ww, wh, frame_mat, with_sill=is_main, cell_idx=(idx + b * 3 + fl * 5) % 4)

    # Cheap residential entry door on main face (no shop)
    if not with_shop and floors >= 2 and edge_lens[0][1] >= 6.4:
        fr_m = bld_h.faces[str(main_edge)]
        emit_lean_door(scene, fr_m, 0.62, bld_h.plinth_top_y, frame_mat)

    # Lean balconies on multi-storey apartment / mixed buildings
    if floors >= 3 and area >= 125.0 and (idx % 3 == 0):
        fr_m = bld_h.faces[str(main_edge)]
        L_m = fr_m["L"]
        nb_b = max(1, min(4, int(round(max(1.1, L_m - 1.7) / (3.9 if floors >= 3 else 4.5)))))
        usable_m = max(1.1, L_m - 1.7)
        bay_w_m = usable_m / nb_b
        balc_bays = [nb_b // 2] if nb_b >= 2 else [0]
        for fl in (1, 2):
            if fl >= floors:
                break
            wy_b = bld_h.plinth_top_y + fl * floor_h + 0.02
            for bi in balc_bays:
                uc_b = 0.85 + usable_m * (bi + 0.5) / float(nb_b)
                if bay_w_m < 2.3:
                    continue
                try:
                    emit_lean_balcony(scene, fr_m, uc_b, wy_b, width=min(2.0, bay_w_m * 0.78), depth=0.92)
                except Exception:
                    pass

    # Roof clutter: eaves gutters, chimneys, vent stacks, dormers, dark skylights on pitched roofs
    eave_y = bld_h.eave_y
    roof_h = bld_h.roof_h
    if roof in ("gable", "hip") and n_edges == 4 and area >= 44.0:
        fr_m = bld_h.faces[str(main_edge)]
        short_span2 = edge_lens[1][1] if len(edge_lens) > 1 else short_span
        L_m = fr_m["L"]
        # Eaves gutter along main eave (slim 2-quad GalvSteelDE L-strip under roof eave overhang)
        try:
            ux_g, uz_g, nx_g, nz_g = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
            px_g, pz_g = fr_m["p0"]
            g0 = (px_g + nx_g * 0.37, eave_y - 0.19, pz_g + nz_g * 0.37)
            g1 = (px_g + ux_g * L_m + nx_g * 0.37, eave_y - 0.19, pz_g + uz_g * L_m + nz_g * 0.37)
            g2 = (g1[0] + nx_g * 0.11, g1[1], g1[2] + nz_g * 0.11)
            g3 = (g0[0] + nx_g * 0.11, g0[1], g0[2] + nz_g * 0.11)
            add_quad_dir(scene, [g0, g1, (g1[0], g1[1] + 0.13, g1[2]), (g0[0], g0[1] + 0.13, g0[2])],
                         "GalvSteelDE", (nx_g, 0.0, nz_g), uv_scale=1.0)
            add_quad_dir(scene, [g3, g2, (g2[0], g2[1] + 0.13, g2[2]), (g3[0], g3[1] + 0.13, g3[2])],
                         "GalvSteelDE", (-nx_g, 0.0, -nz_g), uv_scale=1.0)
        except Exception:
            pass
        # Chimneys strictly inside the roof slope (along inward normal -n, using true short_span)
        if (idx * 7 + 1) % 10 < 9:
            d_in1 = max(0.85, min(3.0, short_span * 0.22))
            u_frac = 0.28 if idx % 3 == 0 else 0.70
            chx = fr_m["p0"][0] + fr_m["ux"] * (L_m * u_frac) - fr_m["nx"] * d_in1
            chz = fr_m["p0"][1] + fr_m["uz"] * (L_m * u_frac) - fr_m["nz"] * d_in1
            if BBOX[0] + 1.0 <= chx <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= chz <= BBOX[3] - 1.0:
                add_world_box(scene, chx - 0.28, eave_y + roof_h * 0.12, chz - 0.28,
                              chx + 0.28, eave_y + roof_h + 0.76, chz + 0.28,
                              "brick_red_de" if idx % 3 else "plaster_grey_de", 1.5)
            if area >= 130.0 and (idx % 2 == 0):
                d_in2 = max(0.70, min(2.2, short_span * 0.14))
                u_frac2 = 0.72 if u_frac < 0.5 else 0.28
                chx2 = fr_m["p0"][0] + fr_m["ux"] * (L_m * u_frac2) - fr_m["nx"] * d_in2
                chz2 = fr_m["p0"][1] + fr_m["uz"] * (L_m * u_frac2) - fr_m["nz"] * d_in2
                if BBOX[0] + 1.0 <= chx2 <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= chz2 <= BBOX[3] - 1.0:
                    add_world_box(scene, chx2 - 0.22, eave_y + roof_h * 0.16, chz2 - 0.22,
                                  chx2 + 0.22, eave_y + roof_h + 0.55, chz2 + 0.22,
                                  "plinth_dark_de", 1.5)
        # Dormers on ~55% of larger gable roofs (can be 2 on long roofs)
        if roof == "gable" and area >= 78.0 and ((idx * 5 + 2) % 10 < 6) and short_span2 >= 6.2 and L_m >= 8.5:
            u_c = L_m * (0.50 if idx % 2 == 0 else 0.66)
            try:
                emit_lean_dormer(scene, fr_m, u_c, short_span2, eave_y, roof_h, wall_mat, roof_mat, frame_mat)
            except Exception:
                pass
            if area >= 135.0 and L_m >= 12.5 and (idx % 2 == 0):
                try:
                    emit_lean_dormer(scene, fr_m, L_m * 0.30, short_span2, eave_y, roof_h, wall_mat, roof_mat, frame_mat)
                except Exception:
                    pass
        # Dark skylights flush on roof slope (1-2 on ~60% of pitched roofs)
        if ((idx * 3 + 1) % 10 < 6) and area >= 60.0 and short_span2 >= 5.5 and L_m >= 7.5:
            try:
                emit_roof_skylight(scene, fr_m, L_m * (0.24 if idx % 2 == 0 else 0.76), short_span2, roof_h, eave_y, t_frac=0.34)
            except Exception:
                pass
            if area >= 125.0 and L_m >= 11.5 and (idx % 3 == 0):
                try:
                    emit_roof_skylight(scene, fr_m, L_m * 0.50, short_span2, roof_h, eave_y, t_frac=0.42, w_u=0.88, w_slope=1.05)
                except Exception:
                    pass

    try:
        bld_h.flush_faces()
    except Exception:
        pass
    return bld_h


# ---------------------------------------------------------------------------
# Bespoke Hero 1: Thomaskirche (stone nave + slate roof + clock bell tower + spire)
# ---------------------------------------------------------------------------

def build_thomaskirche(scene):
    """Cycle 5: Thomaskirche rebuilt on exact Hesse LoD2/OSM ground-truth footprint & yaw
    (nave u[-12.44, 8.10] v[-5.62, 5.62], east gable tower u[8.10, 12.46] v[-2.75, 3.00],
    cx=3543.0 cz=-2776.59 yaw=-26.18 deg, per GT polygon way/340562514).
    Features: stone nave with buttresses & tall arched windows, 3D gabled stone entrance porch
    with paneled oak doors on the +v street side at u=-2.2 (aligned to the OSM church path),
    rose window + cross on west gable, east tower with 12-sided gold clocks, louvered belfry,
    corner pilasters/pinnacles, elliptical octagonal slate spire with 4 copper lucarnes & gold cross,
    cobble forecourt/walks, stepped churchyard walls with gate piers, lanterns, notice board."""
    mesh = scene.mesh
    cx, cz = 3543.0, -2776.59
    yaw_deg = -26.18
    yaw = math.radians(yaw_deg)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def wpt(u, v, wy):
        wx = cx + u * ca - v * sa
        wz = cz + u * sa + v * ca
        return (wx, wy, wz)

    def wpt_l(u, v, wy):
        return scene.to_local(*wpt(u, v, wy))

    def wdir_u():
        return (ca, 0.0, sa)

    def wdir_v():
        return (-sa, 0.0, ca)

    def qpt(pts, mat, ndir, uv_scale=0.4, smooth=False):
        add_quad_dir(scene, pts, mat, ndir, uv_scale=uv_scale, smooth=smooth)

    def tpt(pts, mat, ndir, uv_scale=0.4):
        add_tri_dir(scene, pts, mat, ndir, uv_scale=uv_scale)

    # Nave & tower extents in exact GT frame
    u0, u1 = -12.44, 8.10
    hd = 5.62
    tu0, tu1 = 9.90, 14.26
    tv0, tv1 = -2.45, 3.05
    tu_c, tv_c = 0.5 * (tu0 + tu1), 0.5 * (tv0 + tv1)
    thw_u, thw_v = 0.5 * (tu1 - tu0), 0.5 * (tv1 - tv0)
    # Nave actually ends at u1=8.10; tower attaches at east with slight overlap into nave (u 8.10..9.90 overlaps? no: tower box u[9.90,14.26] leaves gap 8.10..9.90)
    # To stay structurally connected and cover the GT tower block cleanly, tower spans u[8.10, 12.46] per GT
    tu0, tu1 = 8.10, 12.46
    tu_c = 0.5 * (tu0 + tu1)
    thw_u = 0.5 * (tu1 - tu0)

    # Ground datum across footprint
    g_corner = []
    for su_ in (u0, -6.0, 0.0, 6.0, u1, tu1):
        for sv_ in (-hd, 0.0, hd, tv0, tv1):
            if su_ > u1 and not (tv0 <= sv_ <= tv1):
                continue
            px_ = cx + su_ * ca - sv_ * sa
            pz_ = cz + su_ * sa + sv_ * ca
            g_corner.append(float(scene.ground_y(px_, pz_)))
    gy = float(scene.ground_y(cx, cz))
    gmin_all = min(g_corner) - 0.30
    y_base = gmin_all - 1.85
    eave_h = gy + 9.55
    ridge_h = gy + 16.05
    tower_top = gy + 21.75
    spire_top = gy + 33.85
    over = 0.52

    n_v = wdir_v()                # +v normal
    n_nv = (-n_v[0], 0.0, -n_v[2])
    n_u = wdir_u()                # +u normal
    n_nu = (-n_u[0], 0.0, -n_u[2])

    # ------------------------------------------------------------------
    # 1) Nave walls, gables, roof + ridge cap
    # ------------------------------------------------------------------
    qpt([wpt(u0, hd, y_base), wpt(u1, hd, y_base), wpt(u1, hd, eave_h), wpt(u0, hd, eave_h)], "stone_wall_de", n_v, 0.35)
    qpt([wpt(u1, -hd, y_base), wpt(u0, -hd, y_base), wpt(u0, -hd, eave_h), wpt(u1, -hd, eave_h)], "stone_wall_de", n_nv, 0.35)
    qpt([wpt(u0, -hd, y_base), wpt(u0, hd, y_base), wpt(u0, hd, eave_h), wpt(u0, -hd, eave_h)], "stone_wall_de", n_nu, 0.35)
    # West gable triangle
    tpt([wpt(u0, -hd, eave_h), wpt(u0, hd, eave_h), wpt(u0, 0.0, ridge_h)], "stone_wall_de", n_nu, 0.35)
    # East gable triangle (above tower / roof end, mostly hidden but closes roof)
    tpt([wpt(u1, hd, eave_h), wpt(u1, -hd, eave_h), wpt(u1, 0.0, ridge_h)], "stone_wall_de", n_u, 0.35)

    # Local-ground-hugging dark stone plinth bands along both nave flanks
    for side in (1, -1):
        nd_side = n_v if side > 0 else n_nv
        for (ua_, ub_) in ((u0, -8.0), (-8.0, -4.0), (-4.0, 0.0), (0.0, 4.0), (4.0, u1)):
            gs_ = []
            for uu_ in (ua_, ub_):
                p_ = wpt(uu_, side * hd, 0.0)
                gs_.append(float(scene.ground_y(p_[0], p_[2])))
            g_top = max(gs_) + 0.88
            qpt([wpt(ua_, side * (hd + 0.07), g_top - 1.35), wpt(ub_, side * (hd + 0.07), g_top - 1.35),
                 wpt(ub_, side * (hd + 0.07), g_top), wpt(ua_, side * (hd + 0.07), g_top)],
                "KS049ChurchStoneDark", nd_side, 0.5)

    # Slate gable roof slopes + copper ridge cap
    qpt([wpt(u0 - over, hd + over, eave_h - 0.10), wpt(u1 + over, hd + over, eave_h - 0.10),
         wpt(u1 + over, 0.0, ridge_h), wpt(u0 - over, 0.0, ridge_h)], "roof_slate_de", (n_v[0]*0.5, 0.85, n_v[2]*0.5), 0.28)
    qpt([wpt(u1 + over, -hd - over, eave_h - 0.10), wpt(u0 - over, -hd - over, eave_h - 0.10),
         wpt(u0 - over, 0.0, ridge_h), wpt(u1 + over, 0.0, ridge_h)], "roof_slate_de", (n_nv[0]*0.5, 0.85, n_nv[2]*0.5), 0.28)
    qpt([wpt(u0 - over, 0.0, ridge_h + 0.04), wpt(u1 + over, 0.0, ridge_h + 0.04),
         wpt(u1 + over, 0.14, ridge_h + 0.10), wpt(u0 - over, 0.14, ridge_h + 0.10)], "KS049SpireCopper", (0.0, 1.0, 0.0), 0.5)
    qpt([wpt(u1 + over, 0.0, ridge_h + 0.04), wpt(u0 - over, 0.0, ridge_h + 0.04),
         wpt(u0 - over, -0.14, ridge_h + 0.10), wpt(u1 + over, -0.14, ridge_h + 0.10)], "KS049SpireCopper", (0.0, 1.0, 0.0), 0.5)

    # ------------------------------------------------------------------
    # 2) Nave side windows, buttresses, sills & pointed hood moldings
    # ------------------------------------------------------------------
    win_pos_sv = (-8.6, -5.7, 1.1, 3.9, 6.5)          # +v (street/portal side)
    win_pos_nv = (-9.6, -6.7, -3.8, -0.9, 2.0, 4.9, 7.0)  # -v flank
    for side, u_positions in ((1, win_pos_sv), (-1, win_pos_nv)):
        nd_side = n_v if side > 0 else n_nv
        for u_pos in u_positions:
            # dark stone surround
            qpt([wpt(u_pos - 0.72, side * (hd + 0.04), gy + 2.55), wpt(u_pos + 0.72, side * (hd + 0.04), gy + 2.55),
                 wpt(u_pos + 0.72, side * (hd + 0.04), gy + 6.55), wpt(u_pos - 0.72, side * (hd + 0.04), gy + 6.55)],
                "KS049ChurchStoneDark", nd_side, 0.5)
            # dark glazed lancet
            qpt([wpt(u_pos - 0.53, side * (hd + 0.09), gy + 2.74), wpt(u_pos + 0.53, side * (hd + 0.09), gy + 2.74),
                 wpt(u_pos + 0.53, side * (hd + 0.09), gy + 6.30), wpt(u_pos - 0.53, side * (hd + 0.09), gy + 6.30)],
                "KS049ChurchDarkTrim", nd_side, 0.8)
            # center stone mullion + transom
            qpt([wpt(u_pos - 0.05, side * (hd + 0.125), gy + 2.74), wpt(u_pos + 0.05, side * (hd + 0.125), gy + 2.74),
                 wpt(u_pos + 0.05, side * (hd + 0.125), gy + 6.30), wpt(u_pos - 0.05, side * (hd + 0.125), gy + 6.30)],
                "KS049ChurchStone", nd_side, 0.8)
            # pointed apex in glass + stone hood gablet
            tpt([wpt(u_pos - 0.53, side * (hd + 0.09), gy + 6.30), wpt(u_pos + 0.53, side * (hd + 0.09), gy + 6.30),
                 wpt(u_pos, side * (hd + 0.09), gy + 7.15)], "KS049ChurchDarkTrim", nd_side, 0.8)
            tpt([wpt(u_pos - 0.95, side * (hd + 0.16), gy + 6.38), wpt(u_pos + 0.95, side * (hd + 0.16), gy + 6.38),
                 wpt(u_pos, side * (hd + 0.16), gy + 7.42)], "KS049ChurchStoneDark", nd_side, 0.5)
            # stone sill ledge
            qpt([wpt(u_pos - 0.90, side * (hd + 0.20), gy + 2.26), wpt(u_pos + 0.90, side * (hd + 0.20), gy + 2.26),
                 wpt(u_pos + 0.90, side * (hd + 0.20), gy + 2.54), wpt(u_pos - 0.90, side * (hd + 0.20), gy + 2.54)],
                "KS049ChurchStone", nd_side, 0.5)
        # buttresses between window bays
        for u_b in (-11.4, -8.8, -5.9, -3.0, -0.1, 2.8, 5.7, 7.9):
            bv0, bv1 = side * (hd - 0.02), side * (hd + 0.58)
            vlo, vhi = min(bv0, bv1), max(bv0, bv1)
            add_oriented_box(scene, cx, cz, yaw_deg, u_b - 0.27, u_b + 0.27, y_base, gy + 5.55, vlo, vhi,
                             "KS049ChurchStoneDark", 0.5)
            # sloped weathered cap
            vo = side * (hd + 0.60)
            vi = side * (hd - 0.02)
            y_cap0 = gy + 5.55
            y_cap1 = gy + 6.85
            p_a0, p_a1 = wpt(u_b - 0.29, vo, y_cap0), wpt(u_b + 0.29, vo, y_cap0)
            p_b0, p_b1 = wpt(u_b - 0.29, vi, y_cap1), wpt(u_b + 0.29, vi, y_cap1)
            qpt([p_a0, p_a1, p_b1, p_b0], "KS049ChurchStoneDark", (nd_side[0] * 0.6, 0.8, nd_side[2] * 0.6), 0.5)
        # eave cornice along nave flank
        qpt([wpt(u0 - 0.06, side * (hd + 0.15), eave_h - 0.34), wpt(u1 + 0.06, side * (hd + 0.15), eave_h - 0.34),
             wpt(u1 + 0.06, side * (hd + 0.15), eave_h - 0.08), wpt(u0 - 0.06, side * (hd + 0.15), eave_h - 0.08)],
            "KS049ChurchStoneDark", nd_side, 0.5)

    # ------------------------------------------------------------------
    # 3) West gable verge coping + stone cross finial (the west wall abuts the adjoining
    #    parish-hall wing per GT way/340562640, so only the gable top above the hall roof
    #    is exposed; no rose-window/portal panels buried inside the neighbour)
    # ------------------------------------------------------------------
    # west gable verge coping + stone cross finial
    for sv_ in (-1.0, 1.0):
        qpt([wpt(u0 - 0.12, sv_ * (hd + 0.10), eave_h + 0.02), wpt(u0 - 0.12, 0.0, ridge_h + 0.12),
             wpt(u0 - 0.12, 0.0, ridge_h + 0.30), wpt(u0 - 0.12, sv_ * (hd + 0.10), eave_h + 0.20)],
            "KS049ChurchStoneDark", n_nu, 0.5)
    gx_nw, gz_nw = wpt(u0 - 0.16, 0.0, 0.0)[0], wpt(u0 - 0.16, 0.0, 0.0)[2]
    add_oriented_box(scene, gx_nw, gz_nw, yaw_deg, -0.10, 0.10, ridge_h - 0.15, ridge_h + 1.20, -0.10, 0.10, "KS049ChurchStoneDark", 0.6)
    add_oriented_box(scene, gx_nw, gz_nw, yaw_deg, -0.10, 0.10, ridge_h + 0.58, ridge_h + 0.80, -0.48, 0.48, "KS049ChurchStoneDark", 0.6)

    # ------------------------------------------------------------------
    # 4) Main Entrance Porch on +v street side at u=-2.2 (aligned to OSM church path)
    # ------------------------------------------------------------------
    pu_c = -2.20
    gy_p = max(float(scene.ground_y(wpt(-4.0, hd + 2.5, 0.0)[0], wpt(-4.0, hd + 2.5, 0.0)[2])),
               float(scene.ground_y(wpt(-0.4, hd + 2.5, 0.0)[0], wpt(-0.4, hd + 2.5, 0.0)[2])))
    y_land = float(scene.ground_y(wpt(pu_c, hd + 1.5, 0.0)[0], wpt(pu_c, hd + 1.5, 0.0)[2])) + 0.30
    por_fv = hd + 2.05          # porch outer face
    por_hw = 1.98               # half opening width (outer)
    # side jamb walls (outer stone boxes)
    for sgn in (-1.0, 1.0):
        ua_ = pu_c + sgn * (por_hw - 0.34)
        ub_ = pu_c + sgn * por_hw
        u_lo, u_hi = min(ua_, ub_), max(ua_, ub_)
        add_oriented_box(scene, cx, cz, yaw_deg, u_lo, u_hi, y_base, y_land + 3.55, hd - 0.05, por_fv,
                         "KS049ChurchStoneDark", 0.55)
        # projecting front jamb quoin blocks framing door
        add_oriented_box(scene, cx, cz, yaw_deg, u_lo - 0.05, u_hi + 0.05, y_land - 0.50, y_land + 3.25, por_fv - 0.05, por_fv + 0.12,
                         "KS049ChurchStone", 0.55)
    # front stone lintel + tympanum above door
    add_oriented_box(scene, cx, cz, yaw_deg, pu_c - por_hw, pu_c + por_hw, y_land + 3.05, y_land + 3.72, por_fv - 0.08, por_fv + 0.10,
                     "KS049ChurchStone", 0.55)
    # gabled front tympanum wall above lintel
    gable_tymp_y = y_land + 5.25
    tpt([wpt(pu_c - por_hw - 0.12, por_fv + 0.02, y_land + 3.70), wpt(pu_c + por_hw + 0.12, por_fv + 0.02, y_land + 3.70),
         wpt(pu_c, por_fv + 0.02, gable_tymp_y)], "KS049ChurchStone", n_v, 0.55)
    # porch pitched slate roof slopes (ridge at u=pu_c running along +v)
    qpt([wpt(pu_c - por_hw - 0.25, hd - 0.1, y_land + 3.50), wpt(pu_c - por_hw - 0.25, por_fv + 0.18, y_land + 3.50),
         wpt(pu_c, por_fv + 0.18, gable_tymp_y + 0.10), wpt(pu_c, hd - 0.1, gable_tymp_y + 0.10)],
        "roof_slate_de", (-0.55, 0.8, -0.2), 0.5)
    qpt([wpt(pu_c + por_hw + 0.25, por_fv + 0.18, y_land + 3.50), wpt(pu_c + por_hw + 0.25, hd - 0.1, y_land + 3.50),
         wpt(pu_c, hd - 0.1, gable_tymp_y + 0.10), wpt(pu_c, por_fv + 0.18, gable_tymp_y + 0.10)],
        "roof_slate_de", (0.55, 0.8, 0.2), 0.5)
    # stone cross finial on gable apex
    fcx, fcz = wpt(pu_c, por_fv + 0.05, 0.0)[0], wpt(pu_c, por_fv + 0.05, 0.0)[2]
    add_oriented_box(scene, fcx, fcz, yaw_deg, -0.08, 0.08, gable_tymp_y - 0.05, gable_tymp_y + 1.15, -0.08, 0.08, "KS049ChurchStoneDark", 0.6)
    add_oriented_box(scene, fcx, fcz, yaw_deg, -0.34, 0.34, gable_tymp_y + 0.52, gable_tymp_y + 0.70, -0.08, 0.08, "KS049ChurchStoneDark", 0.6)
    # Recessed doorway reveal inside porch: dark wall, jambs, soffit, paneled double oak door
    door_hw = 1.16
    door_top = y_land + 2.95
    qpt([wpt(pu_c - door_hw, hd + 0.04, y_land - 0.05), wpt(pu_c + door_hw, hd + 0.04, y_land - 0.05),
         wpt(pu_c + door_hw, hd + 0.04, door_top + 0.08), wpt(pu_c - door_hw, hd + 0.04, door_top + 0.08)],
        "KS049ChurchStoneDark", n_v, 0.6)
    for sgn in (-1.0, 1.0):
        ue = pu_c + sgn * door_hw
        qpt([wpt(ue, hd + 0.04, y_land), wpt(ue, hd + 0.42, y_land), wpt(ue, hd + 0.42, door_top), wpt(ue, hd + 0.04, door_top)],
            "KS049ChurchStone", (-n_u[0] * sgn, 0.0, -n_u[2] * sgn), 0.6)
    qpt([wpt(pu_c - door_hw, hd + 0.04, door_top), wpt(pu_c - door_hw, hd + 0.42, door_top),
         wpt(pu_c + door_hw, hd + 0.42, door_top), wpt(pu_c + door_hw, hd + 0.04, door_top)],
        "KS049ChurchStoneDark", (0.0, -1.0, 0.0), 0.6)
    # double oak doors + 3D raised panels, center stile, brass ring pulls, gold cross tympanum above
    qpt([wpt(pu_c - door_hw + 0.05, hd + 0.34, y_land + 0.04), wpt(pu_c + door_hw - 0.05, hd + 0.34, y_land + 0.04),
         wpt(pu_c + door_hw - 0.05, hd + 0.34, door_top), wpt(pu_c - door_hw + 0.05, hd + 0.34, door_top)],
        "plinth_dark_de", n_v, 0.7)
    for sgn in (-1.0, 1.0):
        for (py0, py1) in ((0.26, 1.02), (1.14, 1.96), (2.10, 2.70)):
            ua_ = pu_c + sgn * 0.13
            ub_ = pu_c + sgn * 0.95
            add_oriented_box(scene, cx, cz, yaw_deg, min(ua_, ub_), max(ua_, ub_), y_land + py0, y_land + py1,
                             hd + 0.34, hd + 0.40, "KS049ChurchDarkTrim", 0.8)
        ua_ = pu_c + sgn * 0.09
        ub_ = pu_c + sgn * 0.21
        add_oriented_box(scene, cx, cz, yaw_deg, min(ua_, ub_), max(ua_, ub_), y_land + 1.00, y_land + 1.22,
                         hd + 0.40, hd + 0.46, "KS049GoldAccent", 0.8)
    add_oriented_box(scene, cx, cz, yaw_deg, pu_c - 0.045, pu_c + 0.045, y_land + 0.05, door_top, hd + 0.34, hd + 0.42,
                     "KS049ChurchStoneDark", 0.8)
    # tympanum stone relief + gold cross above door (lower on wall, visible under lintel)
    qpt([wpt(pu_c - 0.92, hd + 0.055, door_top + 0.06), wpt(pu_c + 0.92, hd + 0.055, door_top + 0.06),
         wpt(pu_c + 0.92, hd + 0.055, y_land + 3.70), wpt(pu_c - 0.92, hd + 0.055, y_land + 3.70)], "KS049ChurchStone", n_v, 0.6)
    add_oriented_box(scene, cx, cz, yaw_deg, pu_c - 0.07, pu_c + 0.07, door_top + 0.12, y_land + 3.64, hd + 0.05, hd + 0.11, "KS049GoldAccent", 0.8)
    add_oriented_box(scene, cx, cz, yaw_deg, pu_c - 0.34, pu_c + 0.34, y_land + 3.30, y_land + 3.44, hd + 0.05, hd + 0.11, "KS049GoldAccent", 0.8)
    # Stone landing + 2 broad terrain-clamped steps
    add_oriented_box(scene, cx, cz, yaw_deg, pu_c - por_hw + 0.10, pu_c + por_hw - 0.10, y_land - 1.50, y_land + 0.02,
                     hd + 0.15, por_fv + 0.42, "granite_de", 0.9)
    for k_st in range(2):
        va_ = por_fv + 0.42 + 0.37 * k_st
        vb_ = va_ + 0.37
        y_t = y_land - 0.14 * (k_st + 1)
        g_st = max(float(scene.fsb.surface_y(wpt(pu_c - 1.5, vb_, 0.0)[0], wpt(pu_c - 1.5, vb_, 0.0)[2], mode="max_ground")),
                   float(scene.fsb.surface_y(wpt(pu_c + 1.5, vb_, 0.0)[0], wpt(pu_c + 1.5, vb_, 0.0)[2], mode="max_ground")))
        yt = max(y_t, g_st + 0.05)
        add_oriented_box(scene, cx, cz, yaw_deg, pu_c - por_hw + 0.05, pu_c + por_hw - 0.05, yt - 0.95, yt, va_, vb_,
                         "KS049ChurchStoneDark", 0.8)
        add_oriented_box(scene, cx, cz, yaw_deg, pu_c - por_hw + 0.02, pu_c + por_hw - 0.02, yt - 0.04, yt + 0.015, va_ - 0.012, vb_ + 0.012,
                         "granite_de", 0.9)

    # (West gable abuts the adjoining parish hall per GT way/340562640: no west portal.)

    # ------------------------------------------------------------------
    # 5) East Tower (u[8.10,12.46] v[-2.45,3.05]), clocks, belfry, spire
    # ------------------------------------------------------------------
    # Tower shaft walls
    qpt([wpt(tu0, tv1, y_base), wpt(tu1, tv1, y_base), wpt(tu1, tv1, tower_top), wpt(tu0, tv1, tower_top)], "stone_wall_de", n_v, 0.35)
    qpt([wpt(tu1, tv0, y_base), wpt(tu0, tv0, y_base), wpt(tu0, tv0, tower_top), wpt(tu1, tv0, tower_top)], "stone_wall_de", n_nv, 0.35)
    qpt([wpt(tu1, tv1, y_base), wpt(tu1, tv0, y_base), wpt(tu1, tv0, tower_top), wpt(tu1, tv1, tower_top)], "stone_wall_de", n_u, 0.35)
    qpt([wpt(tu0, tv0, y_base), wpt(tu0, tv1, y_base), wpt(tu0, tv1, tower_top), wpt(tu0, tv0, tower_top)], "stone_wall_de", n_nu, 0.35)
    # Cornice ring + string course + upper frieze bands (oriented boxes)
    add_oriented_box(scene, cx, cz, yaw_deg, tu0 - 0.34, tu1 + 0.34, tower_top - 0.58, tower_top + 0.24, tv0 - 0.34, tv1 + 0.34,
                     "KS049ChurchDarkTrim", 0.8)
    add_oriented_box(scene, cx, cz, yaw_deg, tu0 - 0.14, tu1 + 0.14, gy + 12.55, gy + 12.98, tv0 - 0.14, tv1 + 0.14,
                     "KS049ChurchStoneDark", 0.7)
    add_oriented_box(scene, cx, cz, yaw_deg, tu0 - 0.10, tu1 + 0.10, gy + 16.55, gy + 16.88, tv0 - 0.10, tv1 + 0.10,
                     "KS049ChurchStoneDark", 0.7)

    # 4 tower faces: 12-sided gold clock + louvered belfry + stone corner pilasters
    def _make_face_pt(face_idx):
        def _fp(s, y_off, out=0.06):
            # s runs left-to-right from outside viewer
            if face_idx == 0:      # +v face
                return wpt(tu_c + s, tv1 + out, y_off)
            if face_idx == 1:      # -v face
                return wpt(tu_c - s, tv0 - out, y_off)
            if face_idx == 2:      # +u face
                return wpt(tu1 + out, tv_c + s, y_off)
            return wpt(tu0 - out, tv_c - s, y_off)
        return _fp

    def face_dir(face):
        if face == 0:
            return n_v
        if face == 1:
            return n_nv
        if face == 2:
            return n_u
        return n_nu

    def face_halfw(face):
        return thw_v if face in (0, 1) else thw_u

    for face in range(4):
        nd = face_dir(face)
        hw_f = face_halfw(face)
        face_pt = _make_face_pt(face)
        rt = None
        if face == 0:
            rt = n_u
        elif face == 1:
            rt = (-n_u[0], 0.0, -n_u[2])
        elif face == 2:
            rt = (-n_v[0], 0.0, -n_v[2])
        else:
            rt = n_v
        # --- 12-sided stone frame + gold clock dial + hands ---
        cy_c = gy + 14.55
        def disc(center_fn, r, mat, nseg=12, out_off=0.0):
            ctr = center_fn(0.0, cy_c, out_off)
            ring = [center_fn(r * math.cos(math.tau * k / nseg), cy_c + r * math.sin(math.tau * k / nseg), out_off) for k in range(nseg)]
            for k in range(nseg):
                tpt([ctr, ring[k], ring[(k + 1) % nseg]], mat, nd, 1.0)
        disc(face_pt, 1.26, "KS049ChurchStoneDark", 14, 0.09)
        disc(face_pt, 1.08, "KS049ChurchDarkTrim", 14, 0.13)
        disc(face_pt, 0.97, "KS049GoldAccent", 14, 0.16)
        # clock hands (center at cy_c)
        qpt([face_pt(-0.07, cy_c - 0.10, 0.19), face_pt(0.07, cy_c - 0.10, 0.19),
             face_pt(0.07, cy_c + 0.58, 0.19), face_pt(-0.07, cy_c + 0.58, 0.19)], "KS049ChurchStoneDark", nd, 1.0)
        qpt([face_pt(-0.06, cy_c - 0.05, 0.19), face_pt(0.52, cy_c - 0.10, 0.19),
             face_pt(0.52, cy_c + 0.04, 0.19), face_pt(-0.06, cy_c + 0.09, 0.19)], "KS049ChurchStoneDark", nd, 1.0)
        # 4 cardinal numeral studs
        for (ds, dy) in ((0.0, 0.80), (0.0, -0.80), (0.80, 0.0), (-0.80, 0.0)):
            qpt([face_pt(ds - 0.055, cy_c + dy - 0.055, 0.185), face_pt(ds + 0.055, cy_c + dy - 0.055, 0.185),
                 face_pt(ds + 0.055, cy_c + dy + 0.055, 0.185), face_pt(ds - 0.055, cy_c + dy + 0.055, 0.185)],
                "KS049ChurchDarkTrim", nd, 1.0)
        # --- Belfry sound opening with louvers (y gy+17.35 .. tower_top-0.55) ---
        bf0, bf1 = gy + 17.35, tower_top - 0.55
        bw = min(1.25, hw_f - 0.75)
        qpt([face_pt(-bw - 0.18, bf0 - 0.18, 0.075), face_pt(bw + 0.18, bf0 - 0.18, 0.075),
             face_pt(bw + 0.18, bf1 + 0.18, 0.075), face_pt(-bw - 0.18, bf1 + 0.18, 0.075)],
            "KS049ChurchStoneDark", nd, 0.6)
        qpt([face_pt(-bw, bf0, 0.085), face_pt(bw, bf0, 0.085),
             face_pt(bw, bf1, 0.085), face_pt(-bw, bf1, 0.085)],
            "KS049ChurchDarkTrim", nd, 0.9)
        n_slat = 5
        for k_lv in range(n_slat):
            y_lv = bf0 + 0.18 + k_lv * ((bf1 - bf0 - 0.30) / max(1, n_slat - 1))
            qpt([face_pt(-bw + 0.03, y_lv, 0.115), face_pt(bw - 0.03, y_lv, 0.115),
                 face_pt(bw - 0.03, y_lv + 0.16, 0.115), face_pt(-bw + 0.03, y_lv + 0.16, 0.115)],
                "KS049ChurchStone", nd, 0.6)
            qpt([face_pt(-bw + 0.03, y_lv + 0.16, 0.08), face_pt(bw - 0.03, y_lv + 0.16, 0.08),
                 face_pt(bw - 0.03, y_lv + 0.16, 0.25), face_pt(-bw + 0.03, y_lv + 0.16, 0.25)],
                "KS049ChurchStone", (0.0, 1.0, 0.0), 0.6)
        # center stone mullion
        qpt([face_pt(-0.07, bf0, 0.12), face_pt(0.07, bf0, 0.12),
             face_pt(0.07, bf1, 0.12), face_pt(-0.07, bf1, 0.12)], "KS049ChurchStoneDark", nd, 0.7)
        # twin vertical stone pilasters at face edges
        for s_pil in (-1.0, 1.0):
            s_c = s_pil * (hw_f - 0.28)
            qpt([face_pt(s_c - 0.15, gy - 1.0, 0.09), face_pt(s_c + 0.15, gy - 1.0, 0.09),
                 face_pt(s_c + 0.15, tower_top - 0.58, 0.09), face_pt(s_c - 0.15, tower_top - 0.58, 0.09)],
                "KS049ChurchStone", nd, 0.55)
        # simple arched entry on tower ground floor in +v and +u faces
        if face in (0, 2):
            if face == 0:
                gw_t = wpt(tu_c, tv1, 0.0)
                gy_t = float(scene.ground_y(gw_t[0], gw_t[2]))
            else:
                gw_t = wpt(tu1, tv_c, 0.0)
                gy_t = float(scene.ground_y(gw_t[0], gw_t[2]))
            qpt([face_pt(-0.72, gy_t + 0.10, 0.07), face_pt(0.72, gy_t + 0.10, 0.07),
                 face_pt(0.72, gy_t + 2.55, 0.07), face_pt(-0.72, gy_t + 2.55, 0.07)], "KS049ChurchStoneDark", nd, 0.6)
            qpt([face_pt(-0.56, gy_t + 0.12, 0.10), face_pt(0.56, gy_t + 0.12, 0.10),
                 face_pt(0.56, gy_t + 2.38, 0.10), face_pt(-0.56, gy_t + 2.38, 0.10)], "plinth_dark_de", nd, 0.7)

    # Corner pilaster boxes + pinnacles on 4 tower corners
    for su_c in (-1.0, 1.0):
        for sv_c in (-1.0, 1.0):
            uc_c = tu_c + su_c * (thw_u - 0.20)
            vc_c = tv_c + sv_c * (thw_v - 0.20)
            add_oriented_box(scene, cx, cz, yaw_deg, uc_c - 0.16, uc_c + 0.16, y_base, tower_top - 0.58, vc_c - 0.16, vc_c + 0.16,
                             "KS049ChurchStone", 0.55)
            px_c, pz_c = wpt(uc_c, vc_c, 0.0)[0], wpt(uc_c, vc_c, 0.0)[2]
            add_oriented_box(scene, px_c, pz_c, yaw_deg, -0.34, 0.34, tower_top - 0.85, tower_top + 1.80, -0.34, 0.34, "KS049ChurchStoneDark", 0.6)
            add_oriented_box(scene, px_c, pz_c, yaw_deg, -0.23, 0.23, tower_top + 1.80, tower_top + 2.80, -0.23, 0.23, "KS049SpireSlate", 0.6)
            add_oriented_box(scene, px_c, pz_c, yaw_deg, -0.05, 0.05, tower_top + 2.80, tower_top + 3.80, -0.05, 0.05, "KS049GoldAccent", 0.8)
            add_oriented_box(scene, px_c, pz_c, yaw_deg, -0.26, 0.26, tower_top + 3.12, tower_top + 3.26, -0.05, 0.05, "KS049GoldAccent", 0.8)

    # Elliptical octagonal slate spire (fits rectangular tower footprint) + copper lucarnes + cross
    sp_rx, sp_ry = thw_u * 0.96, thw_v * 0.96
    base_pts = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        base_pts.append(wpt(tu_c + sp_rx * math.cos(ang), tv_c + sp_ry * math.sin(ang), tower_top - 0.32))
    apex = wpt(tu_c, tv_c, spire_top)
    for k in range(8):
        a_, b_ = base_pts[k], base_pts[(k + 1) % 8]
        mx_ = (a_[0] + b_[0]) * 0.5 - apex[0]
        mz_ = (a_[2] + b_[2]) * 0.5 - apex[2]
        tpt([a_, b_, apex], "KS049SpireSlate", (mx_, 0.35, mz_), 0.35)
    # 4 copper-capped spire lucarnes (N/S/E/W)
    for sgn in (-1.0, 1.0):
        for axis_u in (True, False):
            if axis_u:
                lu, lv = tu_c + sgn * thw_u * 0.72, tv_c
            else:
                lu, lv = tu_c, tv_c + sgn * thw_v * 0.72
            lx, ly, lz = wpt_l(lu, lv, tower_top + 1.95)
            mesh.add_cylinder_world(lx, ly, lz - 1.25, lz + 0.75, 0.27, "KS049SpireCopper", segs=6, cap_top=True)
    # Copper finial + gold cross at spire tip
    ltx, lty, ltz = wpt_l(tu_c, tv_c, spire_top)
    mesh.add_cylinder_world(ltx, lty, ltz - 1.25, ltz + 2.55, 0.11, "KS049SpireCopper", segs=6, cap_top=True)
    tcw_x, tcw_z = wpt(tu_c, tv_c, 0.0)[0], wpt(tu_c, tv_c, 0.0)[2]
    add_world_box(scene, tcw_x - 0.85, spire_top + 1.60, tcw_z - 0.09, tcw_x + 0.85, spire_top + 1.85, tcw_z + 0.09, "KS049GoldAccent")
    add_world_box(scene, tcw_x - 0.09, spire_top - 0.35, tcw_z - 0.09, tcw_x + 0.09, spire_top + 3.05, tcw_z + 0.09, "KS049GoldAccent")

    # ------------------------------------------------------------------
    # 6) Churchyard: cobble forecourt & side walks, low stepped stone walls, gate piers
    # ------------------------------------------------------------------
    def cw(u, v):
        p = wpt(u, v, 0.0)
        return (p[0], p[2])
    try:
        # Main portal forecourt apron (south/street side; tapers to clear block edge x<3549.7)
        ap_ok = []
        ap_ok.append(("forecourt", add_graded_apron(scene, [cw(-4.6, 5.78), cw(2.6, 5.78), cw(2.1, 10.4), cw(-4.6, 10.4)],
                         "cobble_cool_de", nu=4, nv=4, lift=0.024)))
        # Path from forecourt toward An der Kirche / Am Heisebach (follows OSM path way/770858090 direction SW)
        ap_ok.append(("path", add_graded_apron(scene, [cw(-4.6, 10.4), cw(-2.8, 10.4), cw(-6.6, 16.0), cw(-8.4, 16.0)],
                         "cobble_cool_de", nu=2, nv=4, lift=0.024)))
        # West flank side walk along +v wall
        ap_ok.append(("west_walk", add_graded_apron(scene, [cw(-10.2, 5.78), cw(-4.9, 5.78), cw(-4.9, 9.2), cw(-10.2, 9.2)],
                         "cobble_cool_de", nu=3, nv=3, lift=0.024)))
        # North flank cobble walk along -v wall
        ap_ok.append(("north_walk", add_graded_apron(scene, [cw(-7.0, -5.78), cw(2.5, -5.78), cw(2.5, -9.0), cw(-7.0, -9.0)],
                         "cobble_cool_de", nu=4, nv=3, lift=0.024)))
        bad_ap = [nm_ for nm_, ok_ in ap_ok if not ok_]
        if bad_ap:
            print("  [churchyard warn] graded aprons skipped:", bad_ap)
    except Exception as e:
        print("church apron warn:", e)

    # Low stepped stone churchyard walls flanking the forecourt (2 stepped segments per side + gate piers)
    wall_specs = [
        (-4.95, 6.35, 8.75), (-4.95, 8.78, 10.85),
        (2.60, 6.35, 8.25), (2.60, 8.28, 10.15),
    ]
    for (u_w, v_a, v_b) in wall_specs:
        pts_w = [wpt(u_w - 0.15, v_a, 0.0), wpt(u_w + 0.15, v_a, 0.0), wpt(u_w - 0.15, v_b, 0.0), wpt(u_w + 0.15, v_b, 0.0)]
        hs = [float(scene.fsb.hgt_at(px_, pz_)) for (px_, _, pz_) in pts_w]
        y_h = max(hs) + 0.82
        add_oriented_box(scene, cx, cz, yaw_deg, u_w - 0.16, u_w + 0.16, y_h - 1.85, y_h, v_a, v_b, "stone_wall_de", 0.45)
        add_oriented_box(scene, cx, cz, yaw_deg, u_w - 0.20, u_w + 0.20, y_h, y_h + 0.11, v_a - 0.03, v_b + 0.03,
                         "KS049ChurchStoneDark", 0.7)
    # Gate piers at street end of walls
    for (u_p, v_p) in ((-4.95, 11.12), (2.60, 10.42)):
        gpx, gpz = wpt(u_p, v_p, 0.0)[0], wpt(u_p, v_p, 0.0)[2]
        gy_gp = float(scene.fsb.hgt_at(gpx, gpz))
        add_oriented_box(scene, gpx, gpz, yaw_deg, -0.34, 0.34, gy_gp - 1.9, gy_gp + 1.62, -0.34, 0.34, "KS049ChurchStoneDark", 0.55)
        add_oriented_box(scene, gpx, gpz, yaw_deg, -0.42, 0.42, gy_gp + 1.62, gy_gp + 1.80, -0.42, 0.42, "KS049ChurchStone", 0.6)
        add_oriented_box(scene, gpx, gpz, yaw_deg, -0.25, 0.25, gy_gp + 1.80, gy_gp + 2.20, -0.25, 0.25, "KS049ChurchStone", 0.6)
        add_oriented_box(scene, gpx, gpz, yaw_deg, -0.10, 0.10, gy_gp + 2.20, gy_gp + 2.52, -0.10, 0.10, "KS049GoldAccent", 0.8)

    # Churchyard props: 2 traditional cast-iron lanterns flanking forecourt, notice board on east side
    try:
        l1 = wpt(-3.4, 10.9, 0.0); l2 = wpt(1.4, 10.9, 0.0)
        _add_garden_lantern(scene, l1[0], l1[2], height=2.45)
        _add_garden_lantern(scene, l2[0], l2[2], height=2.45)
        nb_ = wpt(-6.4, 9.0, 0.0)
        _add_notice_board(scene, nb_[0], nb_[2], yaw_deg=104.0)
    except Exception as e:
        print("churchyard props warn:", e)
    # Collliders for the bespoke hero church (nave + east tower, oriented boxes; verified 0 road hits)
    try:
        nv_cx, nv_cz = wpt(-2.17, 0.0, 0.0)[0], wpt(-2.17, 0.0, 0.0)[2]
        scene.register_collision_box(f"{scene.name}_thomaskirche_nave", "building", nv_cx, nv_cz,
                                     20.54, 11.24, yaw_deg, gmin_all, ridge_h - gmin_all,
                                     footprint_xz=[cw(u0, -hd), cw(u1, -hd), cw(u1, hd), cw(u0, hd)])
        tw_cx, tw_cz = wpt(tu_c, tv_c, 0.0)[0], wpt(tu_c, tv_c, 0.0)[2]
        scene.register_collision_box(f"{scene.name}_thomaskirche_tower", "building", tw_cx, tw_cz,
                                     4.42, 6.62, yaw_deg, gmin_all, tower_top - gmin_all,
                                     footprint_xz=[cw(tu0, tv0), cw(tu1, tv0), cw(tu1, tv1), cw(tu0, tv1)])
    except Exception as e:
        print("church collider warn:", e)


def build_church_hall_770858081(scene):
    mesh = scene.mesh
    cx, cz = 3480.4, -2654.2
    yaw = math.radians(-50.0)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def wpt(u, v, wy):
        wx = cx + u * ca - v * sa
        wz = cz + u * sa + v * ca
        return (wx, wy, wz)

    def wpt_l(u, v, wy):
        return scene.to_local(*wpt(u, v, wy))

    gy = float(scene.ground_y(cx, cz))
    gmin_all = gy
    for su_ in (-6.3, -3.0, 0.0, 3.0, 6.3):
        for sv_ in (-4.0, 0.0, 4.0):
            px_ = cx + su_ * ca - sv_ * sa
            pz_ = cz + su_ * sa + sv_ * ca
            gmin_all = min(gmin_all, float(scene.ground_y(px_, pz_)), float(scene.fsb.hgt_at(px_, pz_)))
    gmin_all -= 0.25
    y_base = gmin_all - 1.8
    eave_h = gy + 8.2
    ridge_h = gy + 13.4
    hw, hd = 6.3, 4.0

    def quad(p0, p1, p2, p3, mat, uv_scale=0.4):
        # p0..p3 are WORLD coords; add_quad_auto_uv expects local Blender coords
        mesh.add_quad_auto_uv(scene.to_local(*p0), scene.to_local(*p1), scene.to_local(*p2), scene.to_local(*p3), mat, uv_scale=uv_scale, smooth=False)

    quad(wpt(-hw, hd, y_base), wpt(hw, hd, y_base), wpt(hw, hd, eave_h), wpt(-hw, hd, eave_h), "stone_wall_de", 1.45)
    quad(wpt(hw, -hd, y_base), wpt(-hw, -hd, y_base), wpt(-hw, -hd, eave_h), wpt(hw, -hd, eave_h), "stone_wall_de", 1.45)
    quad(wpt(-hw, -hd, y_base), wpt(-hw, hd, y_base), wpt(-hw, hd, eave_h), wpt(-hw, hd, eave_h), "stone_wall_de", 1.45)
    quad(wpt(hw, hd, y_base), wpt(hw, -hd, y_base), wpt(hw, -hd, eave_h), wpt(hw, hd, eave_h), "stone_wall_de", 1.45)
    quad(wpt(-hw, -hd, eave_h), wpt(-hw, hd, eave_h), wpt(-hw, 0.0, ridge_h), wpt(-hw, 0.0, ridge_h), "stone_wall_de", 1.45)
    quad(wpt(hw, -hd, eave_h), wpt(hw, hd, eave_h), wpt(hw, 0.0, ridge_h), wpt(hw, 0.0, ridge_h), "stone_wall_de", 1.45)

    over = 0.45
    quad(wpt(-hw - over, hd + over, eave_h - 0.08), wpt(hw + over, hd + over, eave_h - 0.08),
         wpt(hw + over, 0.0, ridge_h), wpt(-hw - over, 0.0, ridge_h), "roof_slate_de", 0.28)
    quad(wpt(hw + over, -hd - over, eave_h - 0.08), wpt(-hw - over, -hd - over, eave_h - 0.08),
         wpt(-hw - over, 0.0, ridge_h), wpt(hw + over, 0.0, ridge_h), "roof_slate_de", 0.28)

    for side in (1, -1):
        for u_pos in (-4.2, -1.4, 1.4, 4.2):
            n0 = wpt(u_pos - 0.68, side * (hd + 0.05), gy + 2.2)
            n1 = wpt(u_pos + 0.68, side * (hd + 0.05), gy + 2.2)
            n2 = wpt(u_pos + 0.68, side * (hd + 0.05), gy + 6.2)
            n3 = wpt(u_pos - 0.68, side * (hd + 0.05), gy + 6.2)
            add_quad_dir(scene, [n0, n1, n2, n3], "KS049ChurchStoneDark", (0.0, 0.0, side), uv_scale=0.5)
            g0 = wpt(u_pos - 0.52, side * (hd + 0.09), gy + 2.38)
            g1 = wpt(u_pos + 0.52, side * (hd + 0.09), gy + 2.38)
            g2 = wpt(u_pos + 0.52, side * (hd + 0.09), gy + 6.02)
            g3 = wpt(u_pos - 0.52, side * (hd + 0.09), gy + 6.02)
            add_quad_dir(scene, [g0, g1, g2, g3], "KS049ChurchDarkTrim", (0.0, 0.0, side), uv_scale=0.8)

    add_quad_dir(scene, [wpt(-hw - 0.07, -1.15, gy), wpt(-hw - 0.07, 1.15, gy),
                         wpt(-hw - 0.07, 1.15, gy + 2.7), wpt(-hw - 0.07, -1.15, gy + 2.7)],
                 "KS049ChurchDarkTrim", (-1.0, 0.0, 0.0), uv_scale=0.8)
    add_quad_dir(scene, [wpt(-hw - 0.07, -0.82, gy + 4.4), wpt(-hw - 0.07, 0.82, gy + 4.4),
                         wpt(-hw - 0.07, 0.82, gy + 7.2), wpt(-hw - 0.07, -0.82, gy + 7.2)],
                 "KS049ChurchDarkTrim", (-1.0, 0.0, 0.0), uv_scale=0.8)

    tuy = ridge_h + 2.6
    add_world_box(scene, cx - 0.85, gy + 9.4, cz - 0.85, cx + 0.85, tuy, cz + 0.85, "KS049ChurchDarkTrim")
    lx, ly, lz = scene.to_local(cx, tuy + 1.7, cz)
    mesh.add_cylinder_world(lx, ly, scene.to_local(cx, tuy, cz)[2], lz, 1.15, "KS049SpireCopper", segs=8, cap_top=True)
    try:
        scene.register_collision_box(f"{scene.name}_church_hall", "building", cx, cz,
                                     12.6, 8.0, -50.0, gmin_all, tuy - gmin_all,
                                     footprint_xz=[(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)])
    except Exception as e:
        print("hall collider warn:", e)


# ---------------------------------------------------------------------------
# Bespoke Tram Hub: Oberzwehren Mitte + Altenbaunaer Strasse stop
# ---------------------------------------------------------------------------

def add_ticket_machine(scene, wx, wz, yaw_deg):
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, yaw_deg, -0.30, 0.30, gy - 0.25, gy + 1.52, -0.24, 0.24, "DarkMetalFrameDE", 1.4, skip_bottom=True)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.34, 0.34, gy + 1.52, gy + 1.66, -0.27, 0.27, "KS049TramYellow", 1.4, skip_bottom=True)
    # glowing-blue screen quad on front (+v)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def pt(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)
    add_quad_dir(scene, [pt(-0.20, 0.26, gy + 0.92), pt(0.20, 0.26, gy + 0.92), pt(0.20, 0.26, gy + 1.36), pt(-0.20, 0.26, gy + 1.36)],
                 "THA7WindowAtlasDE", (vu, 0.0, vv), uv_rect=(0.52, 0.55, 0.73, 0.94))


def add_timetable_vitrine(scene, wx, wz, yaw_deg):
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, yaw_deg, -0.22, 0.22, gy - 0.2, gy + 2.32, -0.10, 0.10, "DarkMetalFrameDE", 1.4, skip_bottom=True)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.52, 0.52, gy + 1.18, gy + 2.02, -0.18, 0.18, "GalvSteelDE", 1.4, skip_bottom=True)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def pt(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)
    # lit timetable card faces both sides
    for sgn in (1.0, -1.0):
        add_quad_dir(scene, [pt(-0.44, 0.19 * sgn, gy + 1.26), pt(0.44, 0.19 * sgn, gy + 1.26),
                             pt(0.44, 0.19 * sgn, gy + 1.94), pt(-0.44, 0.19 * sgn, gy + 1.94)],
                     "THA7WindowAtlasDE", (vu * sgn, 0.0, vv * sgn), uv_rect=(0.52, 0.55, 0.73, 0.94))


def add_bike_rack(scene, wx, wz, yaw_deg):
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def pt(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)
    for k in (-0.65, 0.0, 0.65):
        # two vertical posts + top bar per hoop
        add_cyl_world(scene, pt(k, -0.22, gy)[0], pt(k, -0.22, gy)[2], gy - 0.15, gy + 0.88, 0.028, "GalvSteelDE", segs=5, cap_top=False)
        add_cyl_world(scene, pt(k, 0.22, gy)[0], pt(k, 0.22, gy)[2], gy - 0.15, gy + 0.88, 0.028, "GalvSteelDE", segs=5, cap_top=False)
        add_oriented_box(scene, pt(k, 0.0, gy)[0], pt(k, 0.0, gy)[2], yaw_deg, -0.03, 0.03, gy + 0.86, gy + 0.91, -0.27, 0.27, "GalvSteelDE", 1.4, skip_bottom=True)


def add_waste_bin(scene, wx, wz, yaw_deg=0.0):
    """Cylindrical German municipal public waste bin (anthracite steel body, galvanized lid & post ring)."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    # Support post + grounded foot
    add_cyl_world(scene, wx, wz, gy - 0.22, gy + 0.98, 0.036, "GalvSteelDE", segs=6, cap_top=True)
    # Bin barrel mounted slightly off post
    r = math.radians(yaw_deg)
    bx = wx + math.cos(r) * 0.16
    bz = wz + math.sin(r) * 0.16
    add_cyl_world(scene, bx, bz, gy + 0.24, gy + 0.86, 0.175, "FurnDE_AnthraciteSteel", segs=8, cap_top=False)
    add_cyl_world(scene, bx, bz, gy + 0.86, gy + 0.96, 0.195, "GalvSteelDE", segs=8, cap_top=True)


def add_street_name_sign(scene, wx, wz, yaw_deg, text_key, height=2.65):
    """German street-name sign (white enamel plate with dark border & text) mounted on galvanized pole."""
    gy = float(scene.fsb.hgt_at(wx, wz))
    # Grounded steel pole with buried skirt
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + height + 0.14, 0.030, "GalvSteelDE", segs=6, cap_top=True)
    # Double-sided street-name plate at top, perpendicular to yaw (plate long axis along yaw)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    hw, hh = 0.62, 0.135
    cy = gy + height - 0.22
    def wpt(sr, sz_, d):
        return (wx + cu * sr + vu * d, cy + sz_, wz + su * sr + vv * d)
    for sgn, mat in ((1.0, text_key), (-1.0, text_key)):
        # Front texture face at d=+0.022*sgn, back at d=-0.022*sgn
        d_out = 0.022 * sgn
        a = wpt(-hw, -hh, d_out); b = wpt(hw, -hh, d_out); c = wpt(hw, hh, d_out); d = wpt(-hw, hh, d_out)
        if sgn > 0:
            add_quad_dir(scene, [a, b, c, d], mat, (vu * sgn, 0.0, vv * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            add_quad_dir(scene, [a, d, c, b], mat, (vu * sgn, 0.0, vv * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Thin aluminum plate edge rim
    add_oriented_box(scene, wx, wz, yaw_deg, -hw - 0.025, hw + 0.025, cy - hh - 0.025, cy + hh + 0.025, -0.015, 0.015,
                     "plinth_dark_de", 1.2)


# ===========================================================================
# Cycle 4: Static articulated KVG low-floor tram at Oberzwehren Mitte hub
# ===========================================================================
def build_kvg_articulated_tram(scene, c0, yaw_deg, wire_y):
    """Grounded 3-section articulated KVG low-floor tram (Bombardier Flexity / NGT8 style, ~26 m,
    white/red livery, recessed cab glass, amber '3 Mattenberg' destination display, twin headlights,
    tail lights, roof HVAC pods, and single-arm pantograph whose contact shoe touches `wire_y`).
    Built strictly along the rail centerline at c0=(wx,wz), yaw_deg in world XZ frame."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (c0[0] + u * cu + v * vu, y, c0[1] + u * su + v * vv)

    # Sample ground elevation along the tram so all 4 bogies sit flush on FSB rail level
    gy_samples = []
    for u_s in (-10.6, -5.2, 0.0, 5.2, 10.6):
        px, pz = pt(u_s, 0.0, 0.0)[0], pt(u_s, 0.0, 0.0)[2]
        gy_samples.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
    gy0 = min(gy_samples)          # rail datum
    # Floor / body heights above rail datum (Flexity low-floor: floor ~0.36 m, roof ~3.38 m)
    y_floor = gy0 + 0.30
    y_skirt = gy0 + 0.20
    y_belt = gy0 + 1.42            # waistline / window sill band
    y_window_top = gy0 + 2.66      # window top / roof eave
    y_roof = gy0 + 3.36
    y_roof_center = gy0 + 3.50
    hw_body = 1.19                 # half width (2.38 m body width; 2.65 m standards gauge)
    hw_roof = 0.94
    # Section boundaries along length (total 26.0 m, u in [-13.0, +13.0])
    # Front cab section: [5.6, 13.0], Center low-floor module: [-5.6, 5.6], Rear cab: [-13.0, -5.6]
    # Articulation bellows joints at u = +-5.6 (width 0.62 m overlapping into sections)
    def add_box_f(u0, u1, v0, v1, y0, y1, mat, uv_scale=1.2, skip_bottom=True):
        # oriented box built via add_oriented_box (yaw_deg measured on XZ east/south like builder convention)
        cx_ = c0[0] + ((u0 + u1) * 0.5) * cu + ((v0 + v1) * 0.5) * vu
        cz_ = c0[1] + ((u0 + u1) * 0.5) * su + ((v0 + v1) * 0.5) * vv
        add_oriented_box(scene, cx_, cz_, yaw_deg, -(u1 - u0) * 0.5, (u1 - u0) * 0.5, y0, y1,
                         -(v1 - v0) * 0.5, (v1 - v0) * 0.5, mat, uv_scale, skip_bottom=skip_bottom)

    def qdir(pts_w, mat, want_dir, uv_scale=0.8, uv_rect=None):
        add_quad_dir(scene, pts_w, mat, want_dir, uv_scale=uv_scale, uv_rect=uv_rect)

    def fwd_sign(u):
        # local forward along +u in world XZ
        return (cu * u, 0.0, su * u)

    def right_sign(v):
        # local right along +v (perpendicular)
        return (vu * v, 0.0, vv * v)

    # ------------------------------------------------------------------
    # 1) Black underframe / bogie skirts and 4 flush-grounded wheel sets
    # ------------------------------------------------------------------
    for (u0, u1) in ((7.6, 12.55), (2.1, 5.45), (-5.45, -2.1), (-12.55, -7.6)):
        add_box_f(u0, u1, -hw_body + 0.08, hw_body - 0.08, gy0 - 0.03, y_skirt + 0.16, "KS049TramDark", 1.4)
        # Air suspension / bogie boxes
        for u_bg in ((u0 + 0.9, u1 - 0.9) if (u1 - u0) > 3.0 else (u0 + 0.7, u1 - 0.7)):
            add_box_f(u_bg - 0.55, u_bg + 0.55, -0.86, 0.86, gy0 - 0.03, gy0 + 0.48, "KS049TramDark", 1.4)
    # 4 bogies: 8 wheels grounded flush on rail datum (gy0), plus wheel flanges and bogie frames
    for u_bogie in (-10.35, -5.05, 5.05, 10.35):
        # Ground elevation at this bogie
        pxb, pzb = pt(u_bogie, 0.0, 0.0)[0], pt(u_bogie, 0.0, 0.0)[2]
        gyb = min(gy0, float(scene.fsb.surface_y(pxb, pzb, mode="max_ground")))
        for du_w in (-0.62, 0.62):
            for sgn_v in (-1.0, 1.0):
                # wheel center at v = +-0.72 m (1435 mm standard gauge on rails at +-0.7175 m)
                wx_, wz_ = pt(u_bogie + du_w, sgn_v * 0.72, 0.0)[0], pt(u_bogie + du_w, sgn_v * 0.72, 0.0)[2]
                # Add wheel as short horizontal cylinder (axis along v) via oriented box + disk detail
                # Use 12-sided wheel disk in vertical plane (u-y) built with cylinder_world? cylinder_world is vertical.
                # Build wheel as oriented box hub + quad 12-gon in vertical plane:
                rw = 0.34
                # Flange/hub box
                add_oriented_box(scene, wx_, wz_, yaw_deg, -0.09, 0.09, gyb, gyb + rw * 1.72, -0.085, 0.085,
                                 "KS049TramDark", 1.4)
                # Steel tire band + rim face (outward facing octagon-ish disk)
                # single outer wheel face disk (8-gon; inner face hidden behind bogie/underframe)
                dface = sgn_v * 0.095
                pts_d = []
                for k in range(8):
                    ang = math.tau * k / 8.0
                    yy = gyb + rw + math.sin(ang) * rw
                    uu = u_bogie + du_w + math.cos(ang) * rw
                    pwx, _, pwz = pt(uu, sgn_v * 0.72 + dface, yy)
                    pts_d.append((pwx, yy, pwz))
                wn = (vu * sgn_v, 0.0, vv * sgn_v)
                for k in range(8):
                    a = pts_d[k]; b_ = pts_d[(k + 1) % 8]
                    c_w = pt(u_bogie + du_w, sgn_v * 0.72 + dface * 1.02, gyb + rw)
                    la = scene.to_local(*a); lb_ = scene.to_local(*b_); lc = scene.to_local(*c_w)
                    e1 = (lb_[0] - la[0], lb_[1] - la[1], lb_[2] - la[2])
                    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
                    nx_ = e1[1] * e2[2] - e1[2] * e2[1]
                    ny_ = e1[2] * e2[0] - e1[0] * e2[2]
                    nz_ = e1[0] * e2[1] - e1[1] * e2[0]
                    ln = (wn[0], -wn[2], wn[1])
                    if nx_ * ln[0] + ny_ * ln[1] + nz_ * ln[2] >= 0:
                        scene.mesh.add_poly_world([la, lb_, lc], "KS049TramDark", smooth=False)
                    else:
                        scene.mesh.add_poly_world([la, lc, lb_], "KS049TramDark", smooth=False)
                # Steel rail contact tread ring (thin cylinder look via box under wheel)
                wxr, wzr = pt(u_bogie + du_w, sgn_v * 0.7175, 0.0)[0], pt(u_bogie + du_w, sgn_v * 0.7175, 0.0)[2]
                add_oriented_box(scene, wxr, wzr, yaw_deg, -0.37, 0.37, gyb - 0.015, gyb + 0.05, -0.04, 0.04,
                                 "GalvSteelDE", 1.4)
        # Bogie side frame beam connecting wheels
        for sgn_v in (-1.0, 1.0):
            add_oriented_box(scene, pt(u_bogie, sgn_v * 0.86, 0.0)[0], pt(u_bogie, sgn_v * 0.86, 0.0)[2], yaw_deg,
                             -0.92, 0.92, gyb + 0.24, gyb + 0.44, -0.07, 0.07, "KS049TramDark", 1.4)

    # ------------------------------------------------------------------
    # 2) Main body shell: 3 sections with smooth multi-station aerodynamic cab noses
    # ------------------------------------------------------------------
    # Nose half-width scale f(u) along forward/rear cab: 1.0 at u=11.75, smoothly curving
    # to a rounded 0.56 prow at the tip (u=+-13.0). 9 loft stations give a genuine curved
    # Flexity-style cab nose instead of a 3-station faceted wedge.
    def nose_f(u_abs):
        t = max(0.0, min(1.0, (u_abs - 11.55) / 1.45))
        # rounded prow curvature (quarter-ellipse-like falloff, C1 smooth at both ends)
        return 1.0 - 0.44 * (t * t * (3.0 - 2.0 * t)) - 0.0 * t

    def emit_section(u_start, u_end, end_taper_front=False, end_taper_rear=False):
        """Lofted white/red tram car section between u_start and u_end (the curved cab noses
        beyond u=+-11.55 are lofted separately by build_cab_nose without duplicating shell quads)."""
        if end_taper_rear:
            u_start = max(u_start, -11.55)
        if end_taper_front:
            u_end = min(u_end, 11.55)
        us = sorted(set([round(u_start + (u_end - u_start) * k / 6.0, 4) for k in range(7)]))
        stations = [(u_s, 1.0) for u_s in us]
        # side walls + roof panels between consecutive stations
        for i in range(len(stations) - 1):
            ua, wfa = stations[i]; ub, wfb = stations[i + 1]
            if ub - ua < 1e-4:
                continue
            ha = hw_body * wfa; hb = hw_body * wfb
            ra = hw_roof * wfa; rb = hw_roof * wfb
            hc_a = hw_body * 0.56 * wfa; hc_b = hw_body * 0.56 * wfb   # roof crown half-width
            for sgn in (-1.0, 1.0):
                n_s = (vu * sgn, 0.0, vv * sgn)
                qdir([pt(ua, sgn * ha, y_skirt), pt(ub, sgn * hb, y_skirt),
                      pt(ub, sgn * hb, y_belt), pt(ua, sgn * ha, y_belt)],
                     "KS049TramRed", n_s, uv_scale=1.4)
                qdir([pt(ua, sgn * ha, y_belt), pt(ub, sgn * hb, y_belt),
                      pt(ub, sgn * hb, y_window_top), pt(ua, sgn * ha, y_window_top)],
                     "KS049TramWhite", n_s, uv_scale=1.4)
                # curved upper roof shoulder: intermediate chamfer station for rounder crown
                ym = y_window_top + 0.46
                hm_a = 0.5 * (ha + ra) * 1.035; hm_b = 0.5 * (hb + rb) * 1.035
                qdir([pt(ua, sgn * ha, y_window_top), pt(ub, sgn * hb, y_window_top),
                      pt(ub, sgn * hm_b, ym), pt(ua, sgn * hm_a, ym)],
                     "KS049TramWhite", (n_s[0] * 0.82, 0.57, n_s[2] * 0.82), uv_scale=1.4)
                qdir([pt(ua, sgn * hm_a, ym), pt(ub, sgn * hm_b, ym),
                      pt(ub, sgn * rb, y_roof), pt(ua, sgn * ra, y_roof)],
                     "KS049TramWhite", (n_s[0] * 0.52, 0.85, n_s[2] * 0.52), uv_scale=1.4)
            # roof top panels (crown flat + two curved shoulders to hip roof edge)
            for (va0, va1, vb0, vb1) in (
                (0.0, hc_a, 0.0, hc_b),
                (hc_a, ra, hc_b, rb),
                (-hc_a, 0.0, -hc_b, 0.0),
                (-ra, -hc_a, -rb, -hc_b),
            ):
                def _ry(vv_, r_, hc_):
                    if abs(vv_) <= hc_ + 1e-6:
                        return y_roof_center
                    return y_roof + (y_roof_center - y_roof) * max(0.0, 1.0 - (abs(vv_) - hc_) / max(1e-4, r_ - hc_)) * 0.45
                pts_r = [pt(ua, va0, _ry(va0, ra, hc_a)), pt(ub, vb0, _ry(vb0, rb, hc_b)),
                         pt(ub, vb1, _ry(vb1, rb, hc_b)), pt(ua, va1, _ry(va1, ra, hc_a))]
                n_roof_top = (0.0, 1.0, 0.0) if abs(va0) <= hc_a + 1e-6 and abs(va1) <= hc_a + 1e-6 else (vu * (0.28 if va0 > 0 else -0.28), 0.95, vv * (0.28 if va0 > 0 else -0.28))
                qdir(pts_r, "KS049TramRoofGrey", n_roof_top, uv_scale=1.4)
            # underside floor closure (dark)
            qdir([pt(ua, -ha, y_skirt), pt(ub, -hb, y_skirt), pt(ub, hb, y_skirt), pt(ua, ha, y_skirt)],
                 "KS049TramDark", (0.0, -1.0, 0.0), uv_scale=1.4)
        # End caps: only at flat coupled ends (noses are closed by curved loft + front detail shell)
        for (u_e, wf_e, dir_sgn, is_nose) in ((stations[0][0], stations[0][1], -1.0, end_taper_rear),
                                              (stations[-1][0], stations[-1][1], 1.0, end_taper_front)):
            if is_nose:
                continue
            he = hw_body * wf_e; re = hw_roof * wf_e
            n_e = (cu * dir_sgn, 0.0, su * dir_sgn)
            qdir([pt(u_e, -he, y_skirt), pt(u_e, he, y_skirt), pt(u_e, he, y_belt), pt(u_e, -he, y_belt)],
                 "KS049TramRed", n_e, uv_scale=1.4)
            qdir([pt(u_e, -he, y_belt), pt(u_e, he, y_belt), pt(u_e, he, y_window_top), pt(u_e, -he, y_window_top)],
                 "KS049TramWhite", n_e, uv_scale=1.4)
            qdir([pt(u_e, -he, y_window_top), pt(u_e, he, y_window_top), pt(u_e, re, y_roof), pt(u_e, -re, y_roof)],
                 "KS049TramWhite", (n_e[0] * 0.8, 0.6, n_e[2] * 0.8), uv_scale=1.4)
            qdir([pt(u_e, -re, y_roof), pt(u_e, re, y_roof), pt(u_e, re * 0.7, y_roof_center - 0.04), pt(u_e, -re * 0.7, y_roof_center - 0.04)],
                 "KS049TramRoofGrey", (n_e[0] * 0.4, 0.85, n_e[2] * 0.4), uv_scale=1.4)

    # Front section (+u: smooth nose at +13.0, articulation at +5.85), center (-4.05..+4.05), rear (-13.0..-5.85)
    emit_section(5.85, 13.0, end_taper_front=True, end_taper_rear=False)
    emit_section(-4.05, 4.05, end_taper_front=False, end_taper_rear=False)
    emit_section(-13.0, -5.85, end_taper_front=False, end_taper_rear=True)

    # ------------------------------------------------------------------
    # 3) Articulation bellows (2 dark accordion joints at u = +-4.05..+-5.85)
    # ------------------------------------------------------------------
    for sgn_j in (1.0, -1.0):
        uj0, uj1 = (4.05, 5.85) if sgn_j > 0 else (-5.85, -4.05)
        for k_r in range(3):
            ua = uj0 + (uj1 - uj0) * (k_r / 3.0)
            ub = uj0 + (uj1 - uj0) * ((k_r + 0.82) / 3.0)
            w_r = hw_body * (0.96 if k_r == 1 else 0.90)
            add_box_f(ua, ub, -w_r, w_r, y_skirt + 0.04, y_window_top - 0.04, "KS049TramBellows", 1.4)
        add_box_f(uj0, uj1, -hw_roof * 0.92, hw_roof * 0.92, y_window_top - 0.06, y_roof - 0.06, "KS049TramBellows", 1.4)
        add_box_f(uj0 + 0.1, uj1 - 0.1, -0.82, 0.82, gy0 + 0.14, y_skirt + 0.02, "KS049TramDark", 1.4)

    # ------------------------------------------------------------------
    # 4) Doors & Side windows (curved-glass THA7 panels following the narrowing nose)
    # ------------------------------------------------------------------
    def body_hw(u_abs):
        return hw_body * (nose_f(u_abs) if u_abs > 11.55 else 1.0)

    def emit_side_glazing(uc_w, ww_w, is_door, sgn, cell_idx):
        """Emit a side door or window panel that follows the smooth nose curvature via 2-3 sub-quads."""
        n_s = (vu * sgn, 0.0, vv * sgn)
        u_lo = uc_w - ww_w * 0.5
        u_hi = uc_w + ww_w * 0.5
        # stations across panel (more near tips where curvature is high)
        nsub = 3 if (abs(uc_w) > 10.4) else 2
        ust = [u_lo + (u_hi - u_lo) * k / float(nsub) for k in range(nsub + 1)]
        if is_door:
            y0_d = y_skirt + 0.10; y1_d = y_window_top - 0.10
            # dark surround (expanded +-0.035) and THA7 glass, split along curvature
            for (ya, yb, mat_, off, uv_r) in (
                (y0_d, y1_d, "KS049TramDark", 0.014, None),
                (y0_d + 0.06, y1_d - 0.04, "THA7WindowAtlasDE", 0.024, (0.52, 0.03, 0.73, 0.47)),
            ):
                for k in range(nsub):
                    ua, ub = ust[k], ust[k + 1]
                    ea = 0.035 if mat_ == "KS049TramDark" else -0.01
                    eb = 0.035 if mat_ == "KS049TramDark" else -0.01
                    ha = body_hw(abs(ua)) + off; hb = body_hw(abs(ub)) + off
                    qdir([pt(ua - ea, sgn * ha, ya), pt(ub + eb, sgn * hb, ya),
                          pt(ub + eb, sgn * hb, yb), pt(ua - ea, sgn * ha, yb)],
                         mat_, n_s, uv_scale=1.2, uv_rect=uv_r)
            # center door split line
            hm_ = 0.5 * (body_hw(abs(uc_w)) + body_hw(abs(uc_w))) + 0.030
            qdir([pt(uc_w - 0.015, sgn * hm_, y0_d + 0.06), pt(uc_w + 0.015, sgn * hm_, y0_d + 0.06),
                  pt(uc_w + 0.015, sgn * hm_, y1_d - 0.04), pt(uc_w - 0.015, sgn * hm_, y1_d - 0.04)],
                 "KS049TramDark", n_s, uv_scale=1.2)
        else:
            yw0 = y_belt + 0.16; yw1 = y_window_top - 0.20
            for k in range(nsub):
                ua, ub = ust[k], ust[k + 1]
                ha = body_hw(abs(ua)); hb = body_hw(abs(ub))
                qdir([pt(ua - 0.045, sgn * (ha + 0.012), yw0 - 0.055), pt(ub + 0.045, sgn * (hb + 0.012), yw0 - 0.055),
                      pt(ub + 0.045, sgn * (hb + 0.012), yw1 + 0.055), pt(ua - 0.045, sgn * (ha + 0.012), yw1 + 0.055)],
                     "KS049TramDark", n_s, uv_scale=1.2)
                qdir([pt(ua, sgn * (ha + 0.020), yw0), pt(ub, sgn * (hb + 0.020), yw0),
                      pt(ub, sgn * (hb + 0.020), yw1), pt(ua, sgn * (ha + 0.020), yw1)],
                     "THA7WindowAtlasDE", n_s, uv_rect=GLASS_CELLS[cell_idx % len(GLASS_CELLS)])

    front_side = [(6.55, 1.05, True, 0), (8.05, 1.18, False, 1), (9.35, 1.18, False, 0), (10.65, 1.18, False, 1), (11.62, 0.70, False, 3)]
    mid_side = [(-3.15, 1.05, True, 0), (-1.55, 1.22, False, 1), (0.0, 1.22, False, 0), (1.55, 1.22, False, 1), (3.15, 1.05, True, 0)]
    rear_side = [(-6.80, 1.05, True, 0), (-8.25, 1.18, False, 1), (-9.55, 1.18, False, 0), (-10.80, 1.18, False, 1)]
    for sgn in (-1.0, 1.0):
        for (uc_w, ww_w, is_door, ci) in front_side + mid_side + rear_side:
            emit_side_glazing(uc_w, ww_w, is_door, sgn, ci)

    # ------------------------------------------------------------------
    # 5) Curved panoramic cab noses (front +u=+13.0 & rear -u=-13.0)
    #    Smooth lofted full-width cab shell with glossy wrap-around THA7 windshield,
    #    bold amber "3 Mattenberg" LED destination boards, twin LED headlights,
    #    tail lights, black mask bands and Scharfenberg coupler.
    # ------------------------------------------------------------------
    def build_cab_nose(sgn_nose):
        """Lean smooth lofted cab nose at +u (sgn=+1) or -u (sgn=-1): 6 curved stations from
        u=11.55..13.0, glossy wrap-around THA7 panoramic windshield, amber '3 Mattenberg' LED
        destination display, twin bezeled LED lamps, black mask/bumper and Scharfenberg coupler."""
        sgn = float(sgn_nose)
        n_out = (cu * sgn, 0.0, su * sgn)
        st = [(11.55, 1.000), (11.95, 0.968), (12.35, 0.898), (12.68, 0.790), (12.90, 0.655), (13.00, 0.560)]

        def spt(u_d, vv_, yy):
            return pt(sgn * u_d, vv_, yy)

        # --- curved nose body shell (red skirt + curved wrap glass + white roof + roof crown) ---
        for i in range(len(st) - 1):
            ua, wa = st[i]; ub, wb = st[i + 1]
            ha, hb = hw_body * wa, hw_body * wb
            ra, rb = hw_roof * wa, hw_roof * wb
            for sv in (-1.0, 1.0):
                nx_l = cu * sgn * (-0.22) + vu * sv * 0.95
                nz_l = su * sgn * (-0.22) + vv * sv * 0.95
                qdir([spt(ua, sv * ha, y_skirt), spt(ub, sv * hb, y_skirt),
                      spt(ub, sv * hb, y_belt), spt(ua, sv * ha, y_belt)],
                     "KS049TramRed", (nx_l, 0.0, nz_l), uv_scale=1.3)
                yg0 = y_belt + 0.14; yg1 = y_window_top - 0.14
                qdir([spt(ua, sv * (ha + 0.014), yg0 - 0.04), spt(ub, sv * (hb + 0.014), yg0 - 0.04),
                      spt(ub, sv * (hb + 0.014), yg1 + 0.04), spt(ua, sv * (ha + 0.014), yg1 + 0.04)],
                     "KS049TramDark", (nx_l, 0.0, nz_l), uv_scale=1.2)
                qdir([spt(ua, sv * (ha + 0.024), yg0), spt(ub, sv * (hb + 0.024), yg0),
                      spt(ub, sv * (hb + 0.024), yg1), spt(ua, sv * (ha + 0.024), yg1)],
                     "THA7WindowAtlasDE", (nx_l, 0.0, nz_l),
                     uv_rect=(0.27, 0.03, 0.48, 0.47) if sv > 0 else (0.02, 0.03, 0.23, 0.47))
                ym_ = y_window_top + 0.48
                hm_a = 0.5 * (ha + ra) * 1.02; hm_b = 0.5 * (hb + rb) * 1.02
                qdir([spt(ua, sv * ha, y_window_top), spt(ub, sv * hb, y_window_top),
                      spt(ub, sv * hm_b, ym_), spt(ua, sv * hm_a, ym_)],
                     "KS049TramWhite", (nx_l * 0.8, 0.58, nz_l * 0.8), uv_scale=1.3)
                qdir([spt(ua, sv * hm_a, ym_), spt(ub, sv * hm_b, ym_),
                      spt(ub, sv * rb, y_roof), spt(ua, sv * ra, y_roof)],
                     "KS049TramWhite", (nx_l * 0.5, 0.86, nz_l * 0.5), uv_scale=1.3)
            qdir([spt(ua, -ra, y_roof), spt(ub, -rb, y_roof), spt(ub, 0.0, y_roof_center), spt(ua, 0.0, y_roof_center)],
                 "KS049TramRoofGrey", (0.0, 1.0, 0.0), uv_scale=1.3)
            qdir([spt(ua, 0.0, y_roof_center), spt(ub, 0.0, y_roof_center), spt(ub, rb, y_roof), spt(ua, ra, y_roof)],
                 "KS049TramRoofGrey", (0.0, 1.0, 0.0), uv_scale=1.3)
            qdir([spt(ua, -ha, y_skirt), spt(ub, -hb, y_skirt), spt(ub, hb, y_skirt), spt(ua, ha, y_skirt)],
                 "KS049TramDark", (0.0, -1.0, 0.0), uv_scale=1.3)

        # --- curved prow front face at u=13.0: 4 lateral strips across rounded transverse profile ---
        u_tip = 13.0
        w_tip = hw_body * st[-1][1]
        r_tip = hw_roof * st[-1][1]
        lat_x = [(-1.0, 0.0), (-0.68, 0.060), (0.0, 0.100), (0.68, 0.060), (1.0, 0.0)]
        def prow_pt(lat_s, fwd, yy):
            return pt(sgn * (u_tip + fwd), lat_s * w_tip, yy)
        def prow_band(y0, y1, mat, uv_r=None, f_extra=0.0, lat_lo=-1.0, lat_hi=1.0):
            for k in range(len(lat_x) - 1):
                (l0, f0), (l1, f1) = lat_x[k], lat_x[k + 1]
                if l1 < lat_lo - 1e-6 or l0 > lat_hi + 1e-6:
                    continue
                lm = 0.5 * (l0 + l1)
                nx_ = cu * sgn - vu * 0.34 * lm
                nz_ = su * sgn - vv * 0.34 * lm
                qdir([prow_pt(l0, f0 + f_extra, y0), prow_pt(l1, f1 + f_extra, y0),
                      prow_pt(l1, f1 + f_extra, y1), prow_pt(l0, f0 + f_extra, y1)],
                     mat, (nx_, 0.0, nz_), uv_scale=1.0, uv_rect=uv_r)

        prow_band(y_skirt, y_belt - 0.04, "KS049TramRed")
        prow_band(y_belt - 0.04, y_belt + 0.10, "KS049TramDark")
        prow_band(y_window_top - 0.02, y_window_top + 0.15, "KS049TramWhite")
        # roof front cap (3 triangles across top crown)
        for k in range(len(lat_x) - 1):
            (l0, f0), (l1, f1) = lat_x[k], lat_x[k + 1]
            add_tri_dir(scene, [pt(sgn * (u_tip + f0 - 0.02), l0 * r_tip, y_roof),
                                pt(sgn * (u_tip + f1 - 0.02), l1 * r_tip, y_roof),
                                pt(sgn * (u_tip + (f0 + f1) * 0.5 - 0.06), (l0 + l1) * 0.5 * r_tip * 0.9, y_roof_center - 0.01)],
                       "KS049TramRoofGrey", (n_out[0] * 0.35, 0.9, n_out[2] * 0.35), uv_scale=1.2)
        # panoramic wrap-around windshield: dark surround then 4 curved THA7 glass panes + center mullion
        ws_y0 = y_belt + 0.10; ws_y1 = y_window_top - 0.18
        prow_band(ws_y0 - 0.045, ws_y1 + 0.05, "KS049TramDark")
        glass_cells = [(0.02, 0.03, 0.23, 0.47), (0.27, 0.03, 0.48, 0.47),
                       (0.27, 0.03, 0.48, 0.47), (0.77, 0.03, 0.98, 0.47)]
        for k in range(len(lat_x) - 1):
            (l0, f0), (l1, f1) = lat_x[k], lat_x[k + 1]
            lm = 0.5 * (l0 + l1)
            qdir([prow_pt(l0 + 0.02, f0 + 0.014, ws_y0), prow_pt(l1 - 0.02, f1 + 0.014, ws_y0),
                  prow_pt(l1 - 0.02, f1 + 0.014, ws_y1), prow_pt(l0 + 0.02, f0 + 0.014, ws_y1)],
                 "THA7WindowAtlasDE", (cu * sgn - vu * 0.34 * lm, 0.0, su * sgn - vv * 0.34 * lm), uv_rect=glass_cells[k])
        qdir([prow_pt(-0.025, 0.102, ws_y0), prow_pt(0.025, 0.102, ws_y0),
              prow_pt(0.025, 0.102, ws_y1), prow_pt(-0.025, 0.102, ws_y1)],
             "KS049TramDark", (cu * sgn, 0.0, su * sgn), uv_scale=1.0)
        # twin windshield wiper arms resting at base of glass
        for lw in (-0.40, 0.26):
            qdir([prow_pt(lw - 0.030, 0.090, ws_y0 + 0.02), prow_pt(lw + 0.28, 0.048, ws_y0 + 0.46),
                  prow_pt(lw + 0.30, 0.046, ws_y0 + 0.49), prow_pt(lw - 0.012, 0.088, ws_y0 + 0.05)],
                 "KS049TramDark", (cu * sgn, 0.0, su * sgn), uv_scale=1.0)
        # lower windshield cowl lip (black) for crisp glass-to-mask boundary
        prow_band(ws_y0 - 0.075, ws_y0 - 0.040, "KS049TramDark", f_extra=0.016)

        # destination board ("3 Mattenberg", amber LED on black) above windshield
        dest_key = get_text_plate_key(scene, "3 Mattenberg", bg_rgb=(8, 9, 11), fg_rgb=(255, 178, 38))
        yb0, yb1 = y_window_top - 0.03, y_window_top + 0.16
        prow_band(yb0, yb1, "KS049TramDark", f_extra=0.006, lat_lo=-0.72, lat_hi=0.72)
        if dest_key:
            qdir([prow_pt(-0.67, 0.108, yb0 + 0.028), prow_pt(0.67, 0.108, yb0 + 0.028),
                  prow_pt(0.67, 0.108, yb1 - 0.022), prow_pt(-0.67, 0.108, yb1 - 0.022)],
                 dest_key, (cu * sgn, 0.02, su * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))

        # dark bumper / anti-climber skirt band
        prow_band(y_skirt - 0.03, y_skirt + 0.24, "KS049TramDark", f_extra=0.010)

        # Scharfenberg coupler head on nose
        add_box_f(sgn * 12.96 if sgn > 0 else sgn * 13.34, sgn * 13.34 if sgn > 0 else sgn * 12.96,
                  -0.18, 0.18, gy0 + 0.36, gy0 + 0.60, "KS049TramDark", 1.4)
        add_box_f(sgn * 13.20 if sgn > 0 else sgn * 13.42, sgn * 13.42 if sgn > 0 else sgn * 13.20,
                  -0.13, 0.13, gy0 + 0.40, gy0 + 0.54, "GalvSteelDE", 1.4)

        # twin LED lamps: warm headlights on front cab / red tail clusters on rear cab
        lamp_mat_main = "KS049HeadlightWarm" if sgn > 0 else "KS049TailLightRed"
        for sl in (-1.0, 1.0):
            lx_c = sl * 0.62
            fw_ = 0.066 if abs(lx_c) < 0.68 else 0.032
            n_l = (cu * sgn - vu * 0.3 * sl, 0.0, su * sgn - vv * 0.3 * sl)
            qdir([prow_pt(lx_c - 0.20, fw_ + 0.012, y_skirt + 0.30), prow_pt(lx_c + 0.20, fw_ + 0.012, y_skirt + 0.30),
                  prow_pt(lx_c + 0.20, fw_ + 0.012, y_skirt + 0.62), prow_pt(lx_c - 0.20, fw_ + 0.012, y_skirt + 0.62)],
                 "KS049TramDark", n_l, uv_scale=1.0)
            qdir([prow_pt(lx_c - 0.155, fw_ + 0.022, y_skirt + 0.36), prow_pt(lx_c + 0.155, fw_ + 0.022, y_skirt + 0.36),
                  prow_pt(lx_c + 0.155, fw_ + 0.022, y_skirt + 0.56), prow_pt(lx_c - 0.155, fw_ + 0.022, y_skirt + 0.56)],
                 lamp_mat_main, n_l, uv_scale=1.0)
            qdir([prow_pt(lx_c - 0.11, fw_ + 0.026, y_skirt + 0.20), prow_pt(lx_c + 0.11, fw_ + 0.026, y_skirt + 0.20),
                  prow_pt(lx_c + 0.11, fw_ + 0.026, y_skirt + 0.27), prow_pt(lx_c - 0.11, fw_ + 0.026, y_skirt + 0.27)],
                 "KS049HeadlightWarm", n_l, uv_scale=1.0)
        # low roof antenna pod on cab
        add_box_f(sgn * 12.02 if sgn > 0 else sgn * 12.12, sgn * 12.12 if sgn > 0 else sgn * 12.02,
                  -0.46, 0.46, y_roof_center, y_roof_center + 0.13, "KS049TramRoofGrey", 1.4)

    build_cab_nose(+1.0)
    build_cab_nose(-1.0)

    # ------------------------------------------------------------------
    # 7) Roof equipment pods (HVAC + inverter + brake resistor louvers)
    # ------------------------------------------------------------------
    for (uc_p, l_p, w_p, h_p) in ((8.6, 2.4, 1.36, 0.24), (3.0, 2.0, 1.30, 0.20), (-3.0, 2.0, 1.30, 0.20), (-8.6, 2.4, 1.36, 0.24)):
        add_box_f(uc_p - l_p * 0.5, uc_p + l_p * 0.5, -w_p * 0.5, w_p * 0.5, y_roof_center - 0.06, y_roof_center + h_p,
                  "KS049TramRoofGrey", 1.4)
        # Dark cooling grille slats on top
        for kg in range(3):
            ug = uc_p - l_p * 0.34 + kg * (l_p * 0.34)
            add_box_f(ug - 0.18, ug + 0.18, -w_p * 0.36, w_p * 0.36, y_roof_center + h_p, y_roof_center + h_p + 0.035,
                      "KS049TramDark", 1.4)

    # ------------------------------------------------------------------
    # 8) Single-arm pantograph rising from center section roof and touching wire_y
    # ------------------------------------------------------------------
    pan_u = 0.35
    pan_base_y = y_roof_center + 0.02
    # Four dark insulator stanchions + base frame on roof
    for (du_i, dv_i) in ((-0.85, -0.45), (1.25, -0.45), (-0.85, 0.45), (1.25, 0.45)):
        add_cyl_world(scene, pt(pan_u + du_i, dv_i, 0.0)[0], pt(pan_u + du_i, dv_i, 0.0)[2],
                      pan_base_y, pan_base_y + 0.22, 0.055, "KS049TramDark", segs=8)
    add_box_f(pan_u - 0.95, pan_u + 1.35, -0.52, 0.52, pan_base_y + 0.20, pan_base_y + 0.29, "KS049TramRoofGrey", 1.4)
    # Lower arm rising from rear pivot (pan_u - 0.55) to knee, upper arm to top contact strip at wire_y
    y_piv = pan_base_y + 0.34
    y_knee = min(wire_y - 0.72, y_piv + 1.05)
    y_top = wire_y - 0.06
    # Build angled arm struts as narrow oriented boxes in plane along u-y (thin along v)
    def add_arm_seg(u_a, y_a, u_b, y_b, half_w=0.042, half_t=0.045, mat="KS049TramDark"):
        # midpoint & orientation in world XZ plane
        u_m = 0.5 * (u_a + u_b); y_m = 0.5 * (y_a + y_b)
        dx_u = u_b - u_a; dy_u = y_b - y_a
        ln = math.hypot(dx_u, dy_u)
        # world direction along arm: (cu*dx_u, dy_u, su*dx_u)
        # normal perpendicular in u-y plane: (-cu*dy_u/ln, dx_u/ln, -su*dy_u/ln)
        nx_arm, ny_arm, nz_arm = (-cu * dy_u / ln, dx_u / ln, -su * dy_u / ln)
        # construct oriented box via 8-corner quads in local/world frame
        def p_arm(s_along, s_perp, s_v):
            return (c0[0] + (u_m + cu * s_along + nx_arm * s_perp + vu * s_v) * 1.0,
                    y_m + ny_arm * s_perp,
                    c0[1] + (u_m + cu * s_along + nx_arm * s_perp + vu * s_v) * 0.0 + su * (u_m + cu * s_along * 0.0) * 0.0 + 0.0)
        # Simpler: use explicit world point helper p_uv(u,v,y) = pt(u,v,y)
        def apt(uu, vv_, yy):
            return pt(uu, vv_, yy)
        # 4 corners of cross-section at ends A and B
        def sec(uc, yc, vv_):
            return [
                apt(uc - (-dy_u / ln) * half_t * 0.0, vv_, yc),  # placeholder (rebuilt below)
            ]
        # Easier exact geometry using world vectors:
        ax_w, ay_w, az_w = cu * (u_a), y_a, su * (u_a)  # base ignored c0 offset below
        # Use pt(u,v,y) directly for centerline endpoints shifted in u and y:
        pA0 = pt(u_a, -half_w, y_a); pA1 = pt(u_a, half_w, y_a)
        pB0 = pt(u_b, -half_w, y_b); pB1 = pt(u_b, half_w, y_b)
        # perpendicular offset in u-y plane mapped to local u,y shift:
        du_p = -dy_u / ln * half_t; dy_p = dx_u / ln * half_t
        pA0b = pt(u_a + du_p, -half_w, y_a + dy_p); pA1b = pt(u_a + du_p, half_w, y_a + dy_p)
        pB0b = pt(u_b + du_p, -half_w, y_b + dy_p); pB1b = pt(u_b + du_p, half_w, y_b + dy_p)
        pA0c = pt(u_a - du_p, -half_w, y_a - dy_p); pA1c = pt(u_a - du_p, half_w, y_a - dy_p)
        pB0c = pt(u_b - du_p, -half_w, y_b - dy_p); pB1c = pt(u_b - du_p, half_w, y_b - dy_p)
        # Side faces + top/bottom
        add_quad_dir(scene, [pA0, pB0, pB0b, pA0b], mat, (vu, 0.0, vv), uv_scale=1.5)
        add_quad_dir(scene, [pA1, pB1, pB1b, pA1b], mat, (-vu, 0.0, -vv), uv_scale=1.5)
        add_quad_dir(scene, [pA0b, pB0b, pB1b, pA1b], mat, (nx_arm, ny_arm, nz_arm), uv_scale=1.5)
        add_quad_dir(scene, [pA0c, pB0c, pB1c, pA1c], mat, (-nx_arm, -ny_arm, -nz_arm), uv_scale=1.5)
    # Lower arm
    add_arm_seg(pan_u - 0.65, y_piv, pan_u + 0.28, y_knee, half_w=0.045, half_t=0.05, mat="KS049TramDark")
    # Upper arm
    add_arm_seg(pan_u + 0.28, y_knee, pan_u + 0.10, y_top, half_w=0.038, half_t=0.042, mat="KS049TramDark")
    # Knee joint housing
    add_box_f(pan_u + 0.20, pan_u + 0.38, -0.085, 0.085, y_knee - 0.07, y_knee + 0.07, "GalvSteelDE", 1.4)
    # Top contact collector shoe / carbon strip touching wire_y exactly
    add_box_f(pan_u - 0.58, pan_u + 0.62, -0.58, 0.58, y_top, y_top + 0.075, "KS049TramDark", 1.4)
    add_box_f(pan_u - 0.50, pan_u + 0.54, -0.50, 0.50, y_top + 0.075, wire_y + 0.002, "KS049TramRoofGrey", 1.4)
    # Horns at both ends of collector strip (curved down ends)
    for sgn_h in (-1.0, 1.0):
        add_box_f(pan_u + sgn_h * 0.62, pan_u + sgn_h * 0.78, -0.56, 0.56, y_top - 0.045, y_top + 0.03, "KS049TramDark", 1.4)
    # Small registration / fleet number placards + KVG stripe accent on side skirts
    for sgn in (-1.0, 1.0):
        n_s = (vu * sgn, 0.0, vv * sgn)
        # White accent pinstripe along red skirt
        qdir([pt(-12.2, sgn * (hw_body + 0.015), y_skirt + 0.34), pt(12.2, sgn * (hw_body + 0.015), y_skirt + 0.34),
              pt(12.2, sgn * (hw_body + 0.015), y_skirt + 0.43), pt(-12.2, sgn * (hw_body + 0.015), y_skirt + 0.43)],
             "KS049TramWhite", n_s, uv_scale=1.4)


def add_tram_hub_oberzwehren_mitte(scene, placed_polys):
    """Oberzwehren Mitte tram loop hub (platforms + tile inlays, shelters, NVV H-poles, catenary
    masts + overhead wires + span droppers, crosswalks, StVO signs, bollards, benches, planters,
    ticket machine, vitrines, bike racks, hedges)."""
    # 1. Twin boarding platforms along FSB platform ribbon (3317.4,-2780.2) -> (3355.9,-2805.8)
    p_a, p_b = (3317.4, -2780.2), (3355.9, -2805.8)
    dx, dz = p_b[0] - p_a[0], p_b[1] - p_a[1]
    yaw_pl = math.degrees(math.atan2(dz, dx))
    hub_platform_centers = []
    for si in range(5):
        t = (si + 0.5) / 5.0
        mx = p_a[0] + dx * t
        mz = p_a[1] + dz * t
        sp = safe_spot(scene, mx, mz, pad=1.30, max_r=7.0, placed_polys=placed_polys)
        if sp is None or math.hypot(sp[0] - mx, sp[1] - mz) > 3.2:
            continue
        sx, sz = sp
        if not box_clear_of_asphalt(scene, sx, sz, yaw_pl, 2.6, 0.80, pad=0.02):
            continue
        gy = float(scene.ground_y(sx, sz))
        hub_platform_centers.append((sx, sz, yaw_pl, gy))
        add_oriented_box(scene, sx, sz, yaw_pl, -2.6, 2.6, gy - 0.35, gy + 0.22, -0.75, 0.75,
                         "KS049PlatformGranite", 2.2, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_pl, -2.5, 2.5, gy + 0.21, gy + 0.245, -0.68, -0.44,
                         "KS049TramYellow", 2.0, skip_bottom=True)
        # Patterned tile inlay band + small inset accent squares on each hub platform
        add_oriented_box(scene, sx, sz, yaw_pl, -2.42, 2.42, gy + 0.214, gy + 0.230, 0.24, 0.68,
                         "KS049InlaySlate", 1.4, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_pl, -2.30, 2.30, gy + 0.214, gy + 0.232, 0.42, 0.50,
                         "KS049InlayOchre", 1.4, skip_bottom=True)
        for k_inlay in (-1.55, 0.0, 1.55):
            add_oriented_box(scene, sx, sz, yaw_pl, k_inlay - 0.28, k_inlay + 0.28,
                             gy + 0.226, gy + 0.240, 0.26, 0.66, "KS049InlayTerracotta", 1.4, skip_bottom=True)

    # 2. Additional boarding platforms at north/south hub stops
    for base_xz, yaw_p in [((3322.0, -2782.5), yaw_pl), ((3245.5, -2730.0), -138.0), ((3267.0, -2814.0), 65.0)]:
        sp = safe_spot(scene, base_xz[0], base_xz[1], pad=1.40, max_r=9.0, placed_polys=placed_polys)
        if sp is None:
            continue
        sx, sz = sp
        if not box_clear_of_asphalt(scene, sx, sz, yaw_p, 2.7, 0.80, pad=0.02):
            continue
        gy = float(scene.ground_y(sx, sz))
        hub_platform_centers.append((sx, sz, yaw_p, gy))
        add_oriented_box(scene, sx, sz, yaw_p, -2.7, 2.7, gy - 0.35, gy + 0.22, -0.75, 0.75,
                         "KS049PlatformGranite", 2.2, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_p, -2.6, 2.6, gy + 0.21, gy + 0.245, 0.44, 0.68,
                         "KS049TramYellow", 2.0, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_p, -2.45, 2.45, gy + 0.214, gy + 0.230, -0.68, -0.24,
                         "KS049InlaySlate", 1.4, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_p, -2.35, 2.35, gy + 0.214, gy + 0.232, -0.50, -0.42,
                         "KS049InlayOchre", 1.4, skip_bottom=True)
        for k_inlay in (-1.6, 0.0, 1.6):
            add_oriented_box(scene, sx, sz, yaw_p, k_inlay - 0.28, k_inlay + 0.28,
                             gy + 0.226, gy + 0.240, -0.66, -0.26, "KS049InlayTerracotta", 1.4, skip_bottom=True)

    # 3. Glass tram/bus shelters (two old hub shelters; the dedicated rail-17 platform has its own 2-bay Cycle-4 shelter)
    for sh_pos, yaw in [((3325.0, -2786.5), -33.0), ((3352.0, -2806.5), 148.0)]:
        add_shelter_safe(scene, sh_pos, yaw, placed_polys=placed_polys)

    # 4. NVV H-stop pylons at hub stops (+ Thomaskirche stop)
    for px, pz, yaw in [(3315.0, -2779.0, -33.0), (3360.5, -2809.5, 150.0),
                        (3242.0, -2727.0, 42.0), (3538.0, -2714.0, 180.0)]:
        add_nvv_stop_safe(scene, (px, pz), placed_polys, yaw=yaw)

    # 5. Steel catenary masts & overhead contact wires around the tram loop
    mast_candidates = [
        (3262.0, -2712.0), (3258.0, -2748.0), (3274.0, -2772.0), (3274.0, -2804.0),
        (3296.0, -2802.0), (3316.0, -2790.0), (3330.0, -2802.0), (3352.0, -2820.0),
        (3372.0, -2830.0), (3246.0, -2812.0), (3262.0, -2836.0), (3318.0, -2768.0),
    ]
    placed_masts = []
    for mx, mz in mast_candidates:
        sp = safe_spot(scene, mx, mz, pad=0.60, max_r=6.5, placed_polys=placed_polys)
        if sp is None:
            continue
        sx, sz = sp
        if any(math.hypot(sx - a, sz - b) < 12.0 for a, b in placed_masts):
            continue
        placed_masts.append((sx, sz))
        gy = float(scene.ground_y(sx, sz))
        add_cyl_world(scene, sx, sz, gy - 0.4, gy + 8.2, 0.13, "GalvSteelDE", segs=8)
        add_world_box(scene, sx - 1.7, gy + 6.35, sz - 0.07, sx + 1.7, gy + 6.47, sz + 0.07, "GalvSteelDE", 2.0)
        for ox in (-1.4, 1.4):
            add_cyl_world(scene, sx + ox, sz, gy + 5.95, gy + 6.35, 0.04, "DarkMetalFrameDE", segs=5)
    for i in range(len(placed_masts) - 1):
        a, b = placed_masts[i], placed_masts[i + 1]
        dist_ab = math.hypot(a[0] - b[0], a[1] - b[1])
        if dist_ab > 42.0:
            continue
        ya = float(scene.ground_y(a[0], a[1])) + 5.92
        yb = float(scene.ground_y(b[0], b[1])) + 5.92
        lq = [
            scene.to_local(a[0], ya, a[1] + 0.025), scene.to_local(b[0], yb, b[1] + 0.025),
            scene.to_local(b[0], yb + 0.05, b[1] + 0.025), scene.to_local(a[0], ya + 0.05, a[1] + 0.025),
        ]
        scene.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], "KSCatenaryWireDE", uv_scale=1.0)
        # Catenary span droppers (vertical hangers + twin messenger feeder wire)
        n_drop = max(2, int(dist_ab / 5.2))
        for kd in range(1, n_drop):
            t = kd / float(n_drop)
            dx_p = a[0] + (b[0] - a[0]) * t
            dz_p = a[1] + (b[1] - a[1]) * t
            y_top = ya + (yb - ya) * t + 0.36
            y_bot = ya + (yb - ya) * t + 0.02
            add_cyl_world(scene, dx_p, dz_p, y_bot, y_top, 0.022, "KSCatenaryWireDE", segs=5, cap_top=False)
        # Upper messenger wire with slight catenary sag (2 segments)
        xm = 0.5 * (a[0] + b[0])
        zm = 0.5 * (a[1] + b[1])
        ym = 0.5 * (ya + yb) + 0.34
        p0 = scene.to_local(a[0], ya + 0.36, a[1] + 0.03)
        p1 = scene.to_local(xm, ym + 0.02, zm + 0.03)
        p2 = scene.to_local(b[0], yb + 0.36, b[1] + 0.03)
        for (q0, q1) in ((p0, p1), (p1, p2)):
            q = [q0, q1, (q1[0], q1[1] + 0.032, q1[2]), (q0[0], q0[1] + 0.032, q0[2])]
            scene.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "KSCatenaryWireDE", uv_scale=1.0)

    # 6. Crosswalks, StVO signs, bollards, benches, planters, ticket machine, vitrines, bike racks
    for p0, p1 in [((3299.2, -2768.7), (3290.5, -2762.0)), ((3270.3, -2779.4), (3260.5, -2777.0)),
                   ((3248.0, -2848.0), (3241.0, -2842.0))]:
        add_crosswalk_rm(scene, p0, p1, width=3.0)

    for px, pz, code in [(3297.0, -2766.0, "H"), (3273.0, -2782.0, "H"), (3320.0, -2774.0, "H"),
                         (3256.0, -2842.0, "Z205"), (3342.0, -2812.0, "Z205"), (3278.0, -2798.0, "Z274-30")]:
        sp = safe_spot(scene, px, pz, pad=0.65, max_r=8.0, placed_polys=placed_polys)
        if sp is None:
            continue
        try:
            add_stvo_clean(scene, sp, yaw_deg=20.0, code=code, height=2.25)
        except Exception as exc:
            print("  [warn] stvo:", exc)

    for bx, bz in [(3312.0, -2776.0), (3316.0, -2772.5), (3350.0, -2802.0), (3252.0, -2736.0),
                   (3290.0, -2796.0), (3300.0, -2764.0)]:
        add_prop_safe(scene, _add_bollard_lean, (bx, bz), placed_polys, pad=0.72, yaw=0.0, style="drop_post")

    for bx, bz, yaw in [(3319.0, -2774.0, 57.0), (3345.0, -2799.0, 57.0), (3251.0, -2730.0, 132.0)]:
        add_prop_safe(scene, _add_bench_lean, (bx, bz), placed_polys, pad=1.0, yaw=yaw, length=1.8)

    for px, pz in [(3310.0, -2781.0), (3355.0, -2801.0), (3243.0, -2735.0)]:
        add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (px, pz), placed_polys, pad=1.12, yaw=15.0, with_shrub=True)

    # Ticket machine, timetable vitrines, bike rack
    for px, pz, yaw in [(3328.0, -2782.0, -33.0), (3247.0, -2731.0, 132.0)]:
        sp = safe_spot(scene, px, pz, pad=0.95, max_r=8.0, placed_polys=placed_polys)
        if sp is not None and box_clear_of_asphalt(scene, sp[0], sp[1], yaw, 0.45, 0.40, pad=0.10):
            add_ticket_machine(scene, sp[0], sp[1], yaw)
    for px, pz, yaw in [(3314.0, -2783.0, -33.0), (3357.0, -2806.0, 148.0), (3244.0, -2733.0, 42.0)]:
        sp = safe_spot(scene, px, pz, pad=0.85, max_r=8.0, placed_polys=placed_polys)
        if sp is not None and box_clear_of_asphalt(scene, sp[0], sp[1], yaw, 0.70, 0.30, pad=0.10):
            add_timetable_vitrine(scene, sp[0], sp[1], yaw)
    sp = safe_spot(scene, 3336.0, -2796.0, pad=1.2, max_r=8.0, placed_polys=placed_polys)
    if sp is not None and box_clear_of_asphalt(scene, sp[0], sp[1], 57.0, 0.95, 0.45, pad=0.10):
        add_bike_rack(scene, sp[0], sp[1], 57.0)

    # Platform paving accent band + hedges around hub (compact ~15m runs to keep tri budget lean)
    add_hedge_safe(scene, [(3300.0, -2816.0), (3306.0, -2814.0), (3312.0, -2812.0)], placed_polys, height=1.25, width=0.85, seed=491)
    add_hedge_safe(scene, [(3382.0, -2804.0), (3388.0, -2802.0), (3394.0, -2800.0)], placed_polys, height=1.35, width=0.85, seed=492)

    # Street trees around hub plaza & Brueckenhofstrasse
    tree_pts = []
    for tx, tz, sp_name, scl in [
        (3296.0, -2786.0, "linden", 0.92), (3304.0, -2792.0, "linden", 0.86),
        (3342.0, -2812.0, "linden", 0.90), (3370.0, -2824.0, "oak", 0.88),
        (3238.0, -2742.0, "linden", 0.85), (3226.0, -2758.0, "linden", 0.88),
        (3262.0, -2832.0, "linden", 0.84), (3288.0, -2826.0, "birch", 0.82),
        (3310.0, -2768.0, "linden", 0.85),
    ]:
        add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=sp_name, scale=scl, yaw=(tx * 13.0) % 360.0)

    for row in [[(3280.0, -2742.0), (3292.0, -2764.0), (3306.0, -2786.0), (3326.0, -2806.0)],
                [(3244.0, -2740.0), (3248.0, -2776.0), (3252.0, -2812.0), (3260.0, -2838.0)]]:
        add_lamp_safe(scene, row, placed_polys, height=8.0, spacing=42.0)

    # =====================================================================
    # Cycle 4: Static Articulated KVG Tram + Dedicated Hub Platform on Rail 17
    # =====================================================================
    _t0_c4 = scene.mesh.triangle_count()
    # Exact rail-17 chord from s=66.0 (3367.61,-2815.95) to s=92.0 (3390.44,-2828.41)
    # (verified 0 asphalt for +-1.4 m lateral, 19m+ clear of buildings, clear of all props/trees).
    t_c0 = (3379.03, -2822.18)
    t_yaw = -28.63
    tr_r = math.radians(t_yaw)
    t_ux, t_uz = math.cos(tr_r), math.sin(tr_r)       # +u forward along rail 17 (SE)
    t_nx, t_nz = -t_uz, t_ux                           # +v toward outer platform side

    def tp(u, v):
        return (t_c0[0] + u * t_ux + v * t_nx, t_c0[1] + u * t_uz + v * t_nz)

    # A) Two dedicated overhead catenary masts flanking the tram slot (at u = +-14.6, v = 4.55)
    mast_locals = [(-14.6, 4.55), (14.6, 4.55)]
    mast_world = []
    mast_gy = []
    for (umu, vmu) in mast_locals:
        mwx, mwz = tp(umu, vmu)
        if scene.is_asphalt(mwx, mwz) or scene.fsb.has_asphalt_pad(mwx, mwz, pad=0.15):
            mwx, mwz = tp(umu, vmu + 0.8)
        gy_m = float(scene.fsb.hgt_at(mwx, mwz))
        mast_world.append((mwx, mwz))
        mast_gy.append(gy_m)
        add_cyl_world(scene, mwx, mwz, gy_m - 0.45, gy_m + 8.2, 0.13, "GalvSteelDE", segs=8)
        add_world_box(scene, mwx - 1.55, gy_m + 6.35, mwz - 0.07, mwx + 1.55, gy_m + 6.52, mwz + 0.07, "GalvSteelDE", 2.0)
        # Diagonal tension bracing to mast pole + insulator hangers
        for sgn_b in (-1.0, 1.0):
            add_cyl_world(scene, mwx + sgn_b * 1.35, mwz, gy_m + 5.95, gy_m + 6.42, 0.04, "DarkMetalFrameDE", segs=5)
    # Overhead contact wire spanning above the tram slot with droppers + sagged messenger wire
    # Contact wire is straight at y = gy_mid + 6.05 so the pantograph shoe meets it squarely.
    gy_wire = 0.5 * (mast_gy[0] + mast_gy[1])
    wire_y = gy_wire + 6.05
    (wx_a, wz_a), (wx_b, wz_b) = mast_world[0], mast_world[1]
    # Main contact wire ribbon (2 joined quads for clean span)
    xm_w = 0.5 * (wx_a + wx_b)
    zm_w = 0.5 * (wz_a + wz_b)
    for (qa, qb) in (((wx_a, wz_a), (xm_w, zm_w)), ((xm_w, zm_w), (wx_b, wz_b))):
        p0 = scene.to_local(qa[0], wire_y, qa[1] + 0.010)
        p1 = scene.to_local(qb[0], wire_y, qb[1] + 0.010)
        p2 = (p1[0], p1[1] + 0.022, p1[2])
        p3 = (p0[0], p0[1] + 0.022, p0[2])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "KSCatenaryWireDE", uv_scale=1.0)
    # Span droppers + thin sagged messenger wire (open-wire catenary: 3 slim droppers, 5-seg sag)
    n_drop_s = 4
    for kd in range(1, n_drop_s):
        t_d = kd / float(n_drop_s)
        dx_p = wx_a + (wx_b - wx_a) * t_d
        dz_p = wz_a + (wz_b - wz_a) * t_d
        y_msg = wire_y + 0.70 - 0.17 * math.sin(math.pi * t_d)
        add_cyl_world(scene, dx_p, dz_p, wire_y + 0.02, y_msg, 0.015, "KSCatenaryWireDE", segs=4, cap_top=False)
    n_msg = 5
    for km in range(n_msg):
        ta = km / float(n_msg); tb = (km + 1) / float(n_msg)
        xa_m = wx_a + (wx_b - wx_a) * ta; za_m = wz_a + (wz_b - wz_a) * ta
        xb_m = wx_a + (wx_b - wx_a) * tb; zb_m = wz_a + (wz_b - wz_a) * tb
        ya_m = wire_y + 0.70 - 0.17 * math.sin(math.pi * ta)
        yb_m = wire_y + 0.70 - 0.17 * math.sin(math.pi * tb)
        q0 = scene.to_local(xa_m, ya_m, za_m + 0.012)
        q1 = scene.to_local(xb_m, yb_m, zb_m + 0.012)
        q2 = (q1[0], q1[1] + 0.016, q1[2]); q3 = (q0[0], q0[1] + 0.016, q0[2])
        scene.mesh.add_quad_auto_uv(q0, q1, q2, q3, "KSCatenaryWireDE", uv_scale=1.0)
    # Two additional slim south-side bracket masts completing the double-track catenary span
    # (at u = +-14.8, v = -3.65; verified clear of asphalt/buildings).
    south_masts = []
    for (umu, vmu) in [(-14.8, -3.65), (14.8, -3.65)]:
        mwx, mwz = tp(umu, vmu)
        gy_m = float(scene.fsb.hgt_at(mwx, mwz))
        south_masts.append((mwx, mwz, gy_m))
        add_cyl_world(scene, mwx, mwz, gy_m - 0.45, gy_m + 7.85, 0.115, "GalvSteelDE", segs=6)
        # short cantilever arm reaching toward the track centerline (local -v)
        add_oriented_box(scene, mwx, mwz, t_yaw, -0.06, 0.06, gy_m + 6.38, gy_m + 6.50, 0.0, 1.82,
                         "GalvSteelDE", 2.0, skip_bottom=True)
        add_cyl_world(scene, tp(umu, vmu - 1.70)[0], tp(umu, vmu - 1.70)[1], gy_m + 6.02, gy_m + 6.40, 0.032,
                      "DarkMetalFrameDE", segs=4, cap_top=False)
    (sx_a, sz_a, sg_a), (sx_b, sz_b, sg_b) = south_masts
    sy_a = sg_a + 6.05; sy_b = sg_b + 6.05
    # thin south-side messenger ribbon spanning the two new masts
    for km in range(3):
        ta = km / 3.0; tb = (km + 1) / 3.0
        xa_m = sx_a + (sx_b - sx_a) * ta; za_m = sz_a + (sz_b - sz_a) * ta
        xb_m = sx_a + (sx_b - sx_a) * tb; zb_m = sz_a + (sz_b - sz_a) * tb
        ya_m = 0.5 * (sy_a + sy_b) + 0.62 - 0.14 * math.sin(math.pi * ta)
        yb_m = 0.5 * (sy_a + sy_b) + 0.62 - 0.14 * math.sin(math.pi * tb)
        q0 = scene.to_local(xa_m, ya_m, za_m + 0.012)
        q1 = scene.to_local(xb_m, yb_m, zb_m + 0.012)
        q2 = (q1[0], q1[1] + 0.016, q1[2]); q3 = (q0[0], q0[1] + 0.016, q0[2])
        scene.mesh.add_quad_auto_uv(q0, q1, q2, q3, "KSCatenaryWireDE", uv_scale=1.0)
    for t_d in (0.25, 0.5, 0.75):
        dx_p = sx_a + (sx_b - sx_a) * t_d; dz_p = sz_a + (sz_b - sz_a) * t_d
        y_mid = 0.5 * (sy_a + sy_b) + 0.62 - 0.14 * math.sin(math.pi * t_d)
        add_cyl_world(scene, dx_p, dz_p, 0.5 * (sy_a + sy_b) - 0.02, y_mid, 0.015, "KSCatenaryWireDE", segs=4, cap_top=False)

    # B) Raised railed KVG tram platform alongside the tram on outer (+v) side, u in [-11.1, +11.1], v in [1.42, 3.08]
    # Built in 4 terrain-grounded modules so the deck hugs FSB without floating or intersecting rails.
    pl_u_edges = [-11.1, -5.55, 0.0, 5.55, 11.1]
    pl_v0, pl_v1 = 1.42, 3.08
    for mi in range(4):
        ua, ub = pl_u_edges[mi], pl_u_edges[mi + 1]
        uc_m = 0.5 * (ua + ub); v_m = 0.5 * (pl_v0 + pl_v1)
        # module corners & lowest ground across deck
        hs = []
        for uu in (ua + 0.1, uc_m, ub - 0.1):
            for vv_ in (pl_v0 + 0.08, v_m, pl_v1 - 0.08):
                px_, pz_ = tp(uu, vv_)
                hs.append(float(scene.fsb.surface_y(px_, pz_, mode="max_ground")))
        gy_hi = max(hs) + 0.19        # platform top deck (raised boarding height ~19cm above rail datum)
        gy_lo = min(hs) - 0.42
        cx_m, cz_m = tp(uc_m, v_m)
        hl_u = (ub - ua) * 0.5 - 0.015
        hw_v = (pl_v1 - pl_v0) * 0.5
        add_oriented_box(scene, cx_m, cz_m, t_yaw, -hl_u, hl_u, gy_lo, gy_hi, -hw_v, hw_v,
                         "KS049PlatformGranite", 2.0, skip_bottom=True)
        # Yellow tactile warning strip along platform edge next to track (v = pl_v0 .. pl_v0+0.34)
        add_oriented_box(scene, cx_m, cz_m, t_yaw, -hl_u + 0.08, hl_u - 0.08, gy_hi - 0.012, gy_hi + 0.018,
                         -hw_v + 0.02, -hw_v + 0.36, "KS049TramYellow", 1.6, skip_bottom=True)
        # Patterned slate/ochre/terracotta tile inlay band along outer side of platform
        add_oriented_box(scene, cx_m, cz_m, t_yaw, -hl_u + 0.15, hl_u - 0.15, gy_hi - 0.010, gy_hi + 0.010,
                         hw_v - 0.78, hw_v - 0.30, "KS049InlaySlate", 1.4, skip_bottom=True)
        add_oriented_box(scene, cx_m, cz_m, t_yaw, -hl_u + 0.22, hl_u - 0.22, gy_hi - 0.008, gy_hi + 0.014,
                         hw_v - 0.62, hw_v - 0.46, "KS049InlayOchre", 1.4, skip_bottom=True)
        for kin in (-1.65, 0.0, 1.65):
            add_oriented_box(scene, cx_m, cz_m, t_yaw, kin - 0.24, kin + 0.24, gy_hi - 0.008, gy_hi + 0.016,
                             hw_v - 0.76, hw_v - 0.32, "KS049InlayTerracotta", 1.4, skip_bottom=True)
    # Platform end ramps (sloped concrete/granite accessibility ramps at both ends)
    for sgn_r in (-1.0, 1.0):
        u_ramp0 = sgn_r * 11.1
        u_ramp1 = sgn_r * 12.15
        r_cx, r_cz = tp(0.5 * (u_ramp0 + u_ramp1), 0.5 * (pl_v0 + pl_v1))
        gy_r0 = float(scene.fsb.surface_y(*tp(u_ramp0, 0.5 * (pl_v0 + pl_v1)), mode="max_ground"))
        # ramp top at platform deck height at inner end, tapered to ground at outer end
        p_in = tp(u_ramp0, pl_v0); p_in2 = tp(u_ramp0, pl_v1)
        p_out = tp(u_ramp1, pl_v0); p_out2 = tp(u_ramp1, pl_v1)
        y_in = max(float(scene.fsb.surface_y(*p_in, mode="max_ground")),
                   float(scene.fsb.surface_y(*p_in2, mode="max_ground"))) + 0.19
        y_out = max(float(scene.fsb.surface_y(*p_out, mode="max_ground")),
                    float(scene.fsb.surface_y(*p_out2, mode="max_ground"))) + 0.025
        n_r = (0.0, 1.0, 0.0)
        add_quad_dir(scene, [(tp(u_ramp0, pl_v0)[0], y_in, tp(u_ramp0, pl_v0)[1]),
                             (tp(u_ramp0, pl_v1)[0], y_in, tp(u_ramp0, pl_v1)[1]),
                             (tp(u_ramp1, pl_v1)[0], y_out, tp(u_ramp1, pl_v1)[1]),
                             (tp(u_ramp1, pl_v0)[0], y_out, tp(u_ramp1, pl_v0)[1])],
                     "KS049PlatformGranite", n_r, uv_scale=2.0)
        # Side cheek walls of ramp (triangular concrete aprons) to prevent visible gap
        for (vv_s, nd_s) in ((pl_v0, (t_nx * -1.0, 0.0, t_nz * -1.0)), (pl_v1, (t_nx, 0.0, t_nz))):
            q0 = tp(u_ramp0, vv_s); q1 = tp(u_ramp1, vv_s)
            add_quad_dir(scene, [(q0[0], y_out - 0.35, q0[1]), (q0[0], y_in, q0[1]),
                                 (q1[0], y_out, q1[1]), (q1[0], y_out - 0.35, q1[1])],
                         "KS049PlatformGranite", nd_s, uv_scale=1.5)

    # C) Platform furniture: glass shelter (2-bay), NVV H-pylon, lean benches, waste bin, ticket machine, timetable vitrine, street-name sign
    # NOTE: mapkit props.py / furniture_de use Blender Z-up yaw convention (world direction angle = -yaw_blender),
    # so pass yaw_props = -t_yaw to align their long axes with the rail chord.
    t_yaw_props = -t_yaw
    # Glass shelter on platform rear side (u in [-7.6, -1.7], v ~ 4.15, yaw aligned with platform)
    sh_cx, sh_cz = tp(-4.5, 4.18)
    try:
        scene.add_bus_shelter((sh_cx, sh_cz), yaw=t_yaw_props, bays=2, style="de_glass_dark")
    except Exception as exc:
        print("  [warn] hub tram shelter:", exc)
    # NVV H-stop pylon at platform right side + timetable vitrine at left side
    pwx, pwz = tp(10.0, 2.82)
    try:
        _add_nvv_stop_lean(scene, pos_xz=(pwx, pwz), yaw=t_yaw_props)
    except Exception as exc:
        print("  [warn] hub tram pylon:", exc)
    # Ticket machine & timetable vitrine at left end of platform
    tmx, tmz = tp(-8.6, 2.80)
    try:
        add_ticket_machine(scene, tmx, tmz, t_yaw)
    except Exception as exc:
        print("  [warn] hub tram ticket machine:", exc)
    vtx, vtz = tp(-10.0, 2.88)
    try:
        add_timetable_vitrine(scene, vtx, vtz, t_yaw)
    except Exception as exc:
        print("  [warn] hub tram vitrine:", exc)
    # Two lean steel-and-timber park benches facing the track along the outer platform edge (low-tri)
    for bu in (-2.0, 4.2):
        bwx, bwz = tp(bu, 2.72)
        gy_b = float(scene.fsb.surface_y(bwx, bwz, mode="max_ground")) + 0.19
        # Seat slats (2 boxes) + 2 leg frames (2 boxes) + back slats (2 boxes) = 6 oriented boxes (~60 tris)
        add_oriented_box(scene, bwx, bwz, t_yaw, -0.86, 0.86, gy_b + 0.42, gy_b + 0.48, -0.24, 0.24, "FurnDE_Timber", 1.4)
        add_oriented_box(scene, bwx, bwz, t_yaw, -0.86, 0.86, gy_b + 0.50, gy_b + 0.56, -0.24, 0.02, "FurnDE_Timber", 1.4)
        for sgn_bk in (-1.0, 1.0):
            add_oriented_box(scene, bwx, bwz, t_yaw, sgn_bk * 0.68 - 0.04, sgn_bk * 0.68 + 0.04,
                             gy_b, gy_b + 0.48, -0.24, 0.20, "GalvSteelDE", 1.4, skip_bottom=True)
            # Slanted backrest post
            add_oriented_box(scene, bwx, bwz, t_yaw, sgn_bk * 0.68 - 0.04, sgn_bk * 0.68 + 0.04,
                             gy_b + 0.46, gy_b + 0.92, -0.34, -0.24, "GalvSteelDE", 1.4, skip_bottom=True)
        add_oriented_box(scene, bwx, bwz, t_yaw, -0.86, 0.86, gy_b + 0.64, gy_b + 0.70, -0.32, -0.26, "FurnDE_Timber", 1.4)
        add_oriented_box(scene, bwx, bwz, t_yaw, -0.86, 0.86, gy_b + 0.78, gy_b + 0.84, -0.34, -0.28, "FurnDE_Timber", 1.4)
    # Public waste bin near platform center
    binx, binz = tp(1.2, 4.42)
    add_waste_bin(scene, binx, binz, yaw_deg=t_yaw + 90.0)
    # Crisp street-name sign plate at platform street side ("Brueckenhofstrasse" - ASCII-safe spelling)
    sn_key = get_text_plate_key(scene, "Brueckenhofstrasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
    if sn_key:
        snx, snz = tp(13.6, 3.75)
        try:
            add_street_name_sign(scene, snx, snz, yaw_deg=t_yaw + 90.0, text_key=sn_key, height=2.62)
        except Exception as exc:
            print("  [warn] hub street sign:", exc)

    # D) Build the static articulated KVG tram resting on rail 17 chord and touching `wire_y`
    _tt0 = scene.mesh.triangle_count()
    try:
        build_kvg_articulated_tram(scene, t_c0, t_yaw, wire_y)
    except Exception as exc:
        import traceback
        print("  [ERROR] build_kvg_articulated_tram failed:", exc)
        traceback.print_exc()
    print(f"  [tram tris] {scene.mesh.triangle_count() - _tt0}")

    # E) Additional street trees framing the tram hub loop & Thomaskirche approach (off-asphalt, clear of track)
    for tx, tz, spn, scl in [(3394.1, -2827.4, "linden", 0.88), (3367.4, -2808.2, "oak", 0.86),
                             (3400.5, -2833.0, "linden", 0.86), (3361.27, -2818.18, "oak", 0.84),
                             (3403.0, -2816.0, "linden", 0.84)]:
        add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 13.0) % 360.0)
    print(f"  [hub cycle4 tris] {scene.mesh.triangle_count() - _t0_c4} (total hub block before props was ~15192)")


def trim_glb_textures_smart(src_path, dst_path, max_mib=2.20):
    """Smart Cycle 5 baseline-SOF0 JPEG/PNG texture budget trimmer.
    - Re-encodes alpha PNGs as compact 64-colour palette PNG (lossless alpha, ~60% smaller)
      so every block keeps sharper 320-384 px diffuse/sign JPEGs within <= 2.20 MiB.
    - Selectively downscales/requantizes ONLY baseline JPEG diffuse/normal/sign textures when needed.
    Never introduces SOF2/WebP/Draco; returns (final_size_bytes, trim_cfg)."""
    data = open(src_path, "rb").read()
    jl, _ = struct.unpack_from("<II", data, 12)
    gltf = json.loads(data[20:20 + jl])
    bin0 = 20 + jl + 8
    bl, _ = struct.unpack_from("<II", data, 20 + jl)
    bin_data = data[bin0:bin0 + bl]
    bvs = gltf.get("bufferViews", [])
    imgs = gltf.get("images", [])
    img_bv = {im["bufferView"]: idx for idx, im in enumerate(imgs) if "bufferView" in im}
    # Cycle 5: pre-quantize embedded RGBA PNGs (alpha cutouts) into compact palette PNGs
    png_opt = {}
    for i, bv in enumerate(bvs):
        if i not in img_bv:
            continue
        off = int(bv.get("byteOffset", 0))
        ln = int(bv["byteLength"])
        raw = bin_data[off:off + ln]
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            try:
                pil_p = _PIL_Image.open(io.BytesIO(raw))
                if pil_p.mode == "RGBA" and max(pil_p.size) >= 256:
                    q = pil_p.quantize(colors=64, method=_PIL_Image.Quantize.FASTOCTREE,
                                       dither=_PIL_Image.Dither.NONE)
                    buf = io.BytesIO()
                    q.save(buf, format="PNG", optimize=True, compress_level=9)
                    ro = buf.getvalue()
                    if len(ro) < len(raw) * 0.85:
                        png_opt[i] = ro
            except Exception:
                pass
    # Try successively tighter JPEG-only settings until total <= max_mib
    configs = [
        (384, 78, 256, 70, 384, 80),
        (320, 76, 240, 68, 384, 78),
        (288, 74, 224, 66, 352, 76),
        (288, 70, 208, 62, 352, 74),
        (256, 68, 192, 60, 320, 72),
        (256, 66, 184, 58, 304, 70),
        (256, 64, 176, 56, 288, 68),
        (224, 62, 160, 54, 256, 64),
    ]
    last_bytes = None
    for (pbr_side, pbr_q, nor_side, nor_q, sign_side, sign_q) in configs:
        new_bin = bytearray()
        new_bvs = []
        for i, bv in enumerate(bvs):
            off = int(bv.get("byteOffset", 0))
            ln = int(bv["byteLength"])
            raw = bin_data[off:off + ln]
            nbv = dict(bv)
            if i in img_bv and raw[:2] == b"\xff\xd8":
                im = imgs[img_bv[i]]
                nm = str(im.get("name", "")).lower()
                pil = _PIL_Image.open(io.BytesIO(raw))
                is_sign = ("sign" in nm or "timetable" in nm or "hub_" in nm or "dest" in nm or
                           "shopsign_" in nm or pil.size[1] <= 96)
                is_nor = ("_nor" in nm or "normal" in nm)
                if is_sign:
                    ms, q = sign_side, sign_q
                elif is_nor:
                    ms, q = nor_side, nor_q
                else:
                    ms, q = pbr_side, pbr_q
                pil = pil.convert("RGB")
                if max(pil.size) > ms:
                    resamp = getattr(_PIL_Image, "Resampling", _PIL_Image).LANCZOS
                    pil.thumbnail((ms, ms), resamp)
                buf = io.BytesIO()
                pil.save(buf, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=2)
                ro = buf.getvalue()
                assert b"\xff\xc2" not in ro
                im["mimeType"] = "image/jpeg"
            elif i in png_opt:
                ro = png_opt[i]
                imgs[img_bv[i]]["mimeType"] = "image/png"
            else:
                ro = raw
            while len(new_bin) % 4 != 0:
                new_bin.append(0)
            nbv["byteOffset"] = len(new_bin)
            nbv["byteLength"] = len(ro)
            new_bin.extend(ro)
            new_bvs.append(nbv)
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        gltf["bufferViews"] = new_bvs
        if gltf.get("buffers"):
            gltf["buffers"][0]["byteLength"] = len(new_bin)
        jb = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        while len(jb) % 4 != 0:
            jb += b" "
        total = 12 + 8 + len(jb) + 8 + len(new_bin)
        last_bytes = total
        if total <= int(max_mib * 1048576):
            tmp_p = dst_path + ".trim.tmp"
            with open(tmp_p, "wb") as f:
                f.write(struct.pack("<III", 0x46546C67, 2, total))
                f.write(struct.pack("<II", len(jb), 0x4E4F534A))
                f.write(jb)
                f.write(struct.pack("<II", len(new_bin), 0x004E4942))
                f.write(new_bin)
            os.replace(tmp_p, dst_path)
            return total, (pbr_side, pbr_q, nor_side, nor_q, sign_side, sign_q)
    # Worst case: write last attempt even if slightly over (audit will report)
    tmp_p = dst_path + ".trim.tmp"
    with open(tmp_p, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, last_bytes))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A))
        f.write(jb)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_p, dst_path)
    return last_bytes, None


def add_parking_aprons_safe(scene, placed_polys, candidates, bays=2, surface="cobble_cool_de", min_sep=22.0, tri_cap=23200, lean_cars=False, max_aprons=None):
    """Place verified clear off-asphalt parking aprons with parked German cars (0 road_hits, 0 wheel_sink)."""
    placed = []
    for cx, cz, yaw_deg in candidates:
        if max_aprons is not None and len(placed) >= int(max_aprons):
            break
        if any(math.hypot(cx - px, cz - pz) < min_sep for px, pz in placed):
            continue
        L = 5.25 * bays + 0.35
        W = 2.95
        r = math.radians(yaw_deg)
        c, s = math.cos(r), math.sin(r)
        corners = [(cx + u * c - v * s, cz + u * s + v * c) for u, v in ((-L * 0.5, -W * 0.5), (L * 0.5, -W * 0.5), (L * 0.5, W * 0.5), (-L * 0.5, W * 0.5))]
        # Verify off asphalt (allow only tiny pad for road edge), inside bbox, clear of placed buildings
        clear = True
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            for k in range(6):
                t = k / 5.0
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if not (BBOX[0] + 1.5 <= x <= BBOX[1] - 1.5 and BBOX[2] + 1.5 <= z <= BBOX[3] - 1.5):
                    clear = False
                    break
                if scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=1.8):
                    clear = False
                    break
                for pp in placed_polys:
                    if dist_point_poly(x, z, pp) < 1.15:
                        clear = False
                        break
                if not clear:
                    break
            if not clear:
                break
        if not clear:
            continue
        # Interior check
        for u in (-L * 0.25, 0.0, L * 0.25):
            for v in (-W * 0.25, 0.0, W * 0.25):
                x = cx + u * c - v * s
                z = cz + u * s + v * c
                if scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=1.8):
                    clear = False
                    break
                for pp in placed_polys:
                    if dist_point_poly(x, z, pp) < 1.35:
                        clear = False
                        break
                if not clear:
                    break
            if not clear:
                break
        if not clear:
            continue
        # Respect overall per-GLB triangle budget. Cycle 5: single-bay pockets always use the
        # full mapkit apron/stripes + grounded lean ~78-tri car (reclaims ~2.9k tris in ost_s,
        # ~1.0k in west_n) while multi-bay aprons keep stock sculpted mapkit cars.
        if bays == 1:
            lean_cars = True
        if scene.mesh.triangle_count() + (150 if lean_cars else 1100) * bays > tri_cap:
            continue
        try:
            if lean_cars:
                # Lean apron build: ground-clamped cobble grid + white stall lines + 78-tri grounded car(s)
                L_ap, W_ap = L, W
                # 2x4 subdivided ground-clamped cobble surface
                gy_ap = []
                nu_a, nv_a = 2, 2
                pts_g = []
                for iu in range(nu_a + 1):
                    for iv in range(nv_a + 1):
                        uu = -L_ap * 0.5 + L_ap * iu / nu_a
                        vv = -W_ap * 0.5 + W_ap * iv / nv_a
                        px = cx + uu * c - vv * s
                        pz = cz + uu * s + vv * c
                        pys = float(scene.fsb.surface_y(px, pz, mode="max_ground")) + 0.020
                        pts_g.append((px, pys, pz))
                for iu in range(nu_a):
                    for iv in range(nv_a):
                        p00 = pts_g[iu * (nv_a + 1) + iv]
                        p10 = pts_g[(iu + 1) * (nv_a + 1) + iv]
                        p11 = pts_g[(iu + 1) * (nv_a + 1) + iv + 1]
                        p01 = pts_g[iu * (nv_a + 1) + iv + 1]
                        locs_ = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
                        e1_ = (locs_[1][0] - locs_[0][0], locs_[1][1] - locs_[0][1])
                        e2_ = (locs_[3][0] - locs_[0][0], locs_[3][1] - locs_[0][1])
                        if e1_[0] * e2_[1] - e1_[1] * e2_[0] < 0.0:
                            locs_ = [locs_[0], locs_[3], locs_[2], locs_[1]]
                        idxs_ = [scene.mesh.add_vert(*p) for p in locs_]
                        scene.mesh.add_face(idxs_, surface, uvs=[(p[0] * 0.5, p[2] * 0.5) for p in locs_], smooth=False)
                # White stall stripes: divider lines at both ends + center, clamped +0.036 over FSB
                for u_line in ((-L_ap * 0.5 + 0.08, 0.0, L_ap * 0.5 - 0.08) if bays == 2 else (-L_ap * 0.5 + 0.08, L_ap * 0.5 - 0.08)):
                    lpts_w = []
                    for (du_l, dv_l) in ((-0.05, -W_ap * 0.42), (0.05, -W_ap * 0.42), (0.05, W_ap * 0.42), (-0.05, W_ap * 0.42)):
                        px_l = cx + (u_line + du_l) * c - dv_l * s
                        pz_l = cz + (u_line + du_l) * s + dv_l * c
                        py_l = float(scene.fsb.surface_y(px_l, pz_l, mode="max_ground")) + 0.038
                        lpts_w.append((px_l, py_l, pz_l))
                    add_quad_dir(scene, lpts_w, "WhiteStripeDE", (0.0, 1.0, 0.0), uv_scale=1.0)
                # Parked car(s) in bay center(s) seated flush on the +0.020 m apron surface
                if bays == 1:
                    lean_cols = [(192, 195, 198), (52, 68, 94), (148, 32, 30), (224, 224, 220), (62, 78, 66)]
                    cidx = int(abs(cx * 7.0 + cz * 13.0)) % len(lean_cols)
                    st = ("wagon", "sedan", "van")[int(abs(cx * 3.0 + cz)) % 3]
                    gy_ap_c = float(scene.fsb.surface_y(cx, cz, mode="max_ground")) + 0.020
                    build_fast_parked_car(scene, (cx, cz), yaw_deg, style=st, color_rgb=lean_cols[cidx], base_y=gy_ap_c)
                else:
                    for k_c, uoff in enumerate((-2.55, 2.55)):
                        lean_cols = [(192, 195, 198), (52, 68, 94), (148, 32, 30), (224, 224, 220), (62, 78, 66)]
                        cidx = int(abs(cx * 7.0 + cz * 13.0 + k_c * 5)) % len(lean_cols)
                        st = ("wagon", "sedan", "van")[(int(abs(cx * 3.0 + cz)) + k_c) % 3]
                        build_fast_parked_car(scene, (cx + uoff * c, cz + uoff * s), yaw_deg, style=st, color_rgb=lean_cols[cidx])
                placed.append((cx, cz))
            else:
                scene.add_parking_bay(corners, bays=bays, angle_deg=0, surface=surface, with_cars=True, depth=W)
                placed.append((cx, cz))
        except Exception as exc:
            print("  [warn] parking apron:", exc)
    return len(placed)


def add_altenbaunaer_west_stop(scene, placed_polys):
    """Altenbaunaer Strasse tram/bus stop on the west side (FSB stop at 3052.7, -2440.4)."""
    for base_xz, yaw_p in [((3052.7, -2440.4), -32.0), ((3046.0, -2452.0), 148.0)]:
        sp = safe_spot(scene, base_xz[0], base_xz[1], pad=0.7, max_r=8.0, placed_polys=placed_polys)
        if sp is None:
            continue
        sx, sz = sp
        if not box_clear_of_asphalt(scene, sx, sz, yaw_p, 3.2, 0.80, pad=0.02):
            continue
        gy = float(scene.ground_y(sx, sz))
        add_oriented_box(scene, sx, sz, yaw_p, -3.2, 3.2, gy - 0.35, gy + 0.20, -0.80, 0.80,
                         "KS049PlatformGranite", 2.2, skip_bottom=True)
        add_oriented_box(scene, sx, sz, yaw_p, -3.1, 3.1, gy + 0.19, gy + 0.225, -0.68, -0.42,
                         "KS049TramYellow", 2.0, skip_bottom=True)
    for sh_pos, yaw in [((3059.5, -2444.5), 58.0), ((3044.0, -2456.0), 148.0)]:
        add_shelter_safe(scene, sh_pos, yaw, placed_polys=placed_polys)
    for px, pz, yaw in [(3048.0, -2436.0, 58.0), (3061.5, -2449.0, 148.0)]:
        add_nvv_stop_safe(scene, (px, pz), placed_polys, yaw=yaw)
    tree_pts = []
    for tx, tz, sp_name, scl in [(3036.0, -2432.0, "linden", 0.90), (3018.0, -2412.0, "linden", 0.86),
                                 (3064.0, -2462.0, "oak", 0.88), (3002.0, -2390.0, "linden", 0.85)]:
        add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=sp_name, scale=scl, yaw=(tx * 11.0) % 360.0)


# ---------------------------------------------------------------------------
# Main builder: 8 strictly disjoint sub-block MapScenes
# ---------------------------------------------------------------------------

# Cycle 5: additional street trees per sub-block (pre-verified off-asphalt, >=7 m from C4 trees & buildings)
EXTRA_TREES = {
    1: [(3473.4, -2691.5, "linden", 0.88), (3524.9, -2733.3, "linden", 0.86), (3299.8, -2737.6, "linden", 0.86),
        (3358.5, -2713.7, "oak", 0.88), (3505.1, -2790.7, "linden", 0.84)],
    2: [(3247.7, -2487.2, "linden", 0.88), (3532.6, -2572.4, "linden", 0.86), (3319.1, -2643.3, "oak", 0.88),
        (3364.1, -2501.6, "linden", 0.86), (3362.0, -2518.0, "linden", 0.84)],
    3: [(3383.4, -2359.7, "linden", 0.86), (3252.0, -2314.9, "oak", 0.88), (3259.6, -2443.9, "linden", 0.86),
        (3422.1, -2319.4, "linden", 0.88), (3286.5, -2306.8, "linden", 0.86)],
    4: [(3206.0, -2791.9, "linden", 0.86), (3087.8, -2823.4, "linden", 0.88), (3072.9, -2822.9, "oak", 0.86),
        (3101.0, -2822.6, "birch", 0.84), (3034.9, -2844.2, "linden", 0.86)],
    5: [(3198.1, -2312.3, "linden", 0.86), (2977.4, -2365.5, "linden", 0.88), (3191.2, -2366.2, "oak", 0.86),
        (3120.9, -2468.0, "linden", 0.88), (3042.7, -2552.3, "linden", 0.86)],
    6: [(3028.5, -2047.2, "linden", 0.88), (3041.8, -2136.0, "oak", 0.86), (3159.7, -2008.2, "linden", 0.88),
        (3007.3, -2065.2, "linden", 0.86), (3150.3, -2194.0, "birch", 0.84)],
    7: [(3409.3, -2267.4, "linden", 0.86), (3422.3, -2188.9, "linden", 0.88), (3423.9, -2135.4, "oak", 0.86),
        (3240.0, -2227.4, "linden", 0.88), (3449.6, -2085.9, "linden", 0.86)],
    8: [(3482.2, -1666.3, "linden", 0.86), (3429.5, -1731.5, "linden", 0.88), (3461.1, -1783.1, "oak", 0.88),
        (3493.3, -1672.3, "linden", 0.84), (3462.5, -1815.7, "linden", 0.86)],
    9: [(3403.9, -2024.8, "linden", 0.86), (3238.6, -2030.2, "linden", 0.86), (3266.7, -2036.1, "oak", 0.86),
        (3449.6, -1918.4, "linden", 0.86), (3461.3, -1945.6, "birch", 0.84)],
}


SUBBLOCKS = [
    {"num": 1, "key": "tram_hub_thomaskirche", "id": "ks049_tram_hub_thomaskirche",
     "name": "KS-049 Oberzwehren Mitte Tram Hub & Thomaskirche",
     "rect": (3220.0, 3550.0, -2850.0, -2650.0), "budget": 24000, "reserve": 0, "bld_cap": 26600},
    {"num": 2, "key": "altenbaunaer_ost_s", "id": "ks049_altenbaunaer_ost_s",
     "name": "KS-049 Altenbaunaer Strasse Ost-Sued & Shops",
     "rect": (3220.0, 3550.0, -2650.0, -2450.0), "budget": 21000, "reserve": 0, "bld_cap": 14300},
    {"num": 3, "key": "altenbaunaer_ost_n", "id": "ks049_altenbaunaer_ost_n",
     "name": "KS-049 Altenbaunaer Strasse Ost-Nord & Shops",
     "rect": (3220.0, 3550.0, -2450.0, -2280.0), "budget": 18000, "reserve": 0, "bld_cap": 16800},
    {"num": 4, "key": "altenbaunaer_west_s", "id": "ks049_altenbaunaer_west_s",
     "name": "KS-049 Altenbaunaer Strasse West-Sued Residential",
     "rect": (2950.0, 3220.0, -2850.0, -2560.0), "budget": 18500, "reserve": 0, "bld_cap": 17500},
    {"num": 5, "key": "altenbaunaer_west_n", "id": "ks049_altenbaunaer_west_n",
     "name": "KS-049 Altenbaunaer Strasse West-Nord & Stop",
     "rect": (2950.0, 3220.0, -2560.0, -2280.0), "budget": 21500, "reserve": 0, "bld_cap": 13700},
    {"num": 6, "key": "huegelweg_nw", "id": "ks049_huegelweg_nw",
     "name": "KS-049 Huegelweg West & Kita Oberzwehren",
     "rect": (2950.0, 3220.0, -2280.0, -1650.0), "budget": 21500, "reserve": 0, "bld_cap": 14200},
    {"num": 7, "key": "rengershaeuser_ne_s", "id": "ks049_rengershaeuser_ne_s",
     "name": "KS-049 Rengershaeuser Strasse NE-Sued",
     "rect": (3220.0, 3550.0, -2280.0, -2050.0), "budget": 21000, "reserve": 0, "bld_cap": 17500},
    {"num": 8, "key": "rengershaeuser_ne_n", "id": "ks049_rengershaeuser_ne_n",
     "name": "KS-049 Rengershaeuser Strasse NE-Nord",
     "rect": (3220.0, 3550.0, -1850.0, -1650.0), "budget": 24500, "reserve": 0, "bld_cap": 15000},
    {"num": 9, "key": "rengershaeuser_ne_n_s", "id": "ks049_rengershaeuser_ne_n_s",
     "name": "KS-049 Rengershaeuser Strasse NE-Nord-Sued",
     "rect": (3220.0, 3550.0, -2050.0, -1850.0), "budget": 24500, "reserve": 0, "bld_cap": 15000},
]


def classify_block(cx, cz):
    if cz <= -2650.0 and cx >= 3220.0:
        return 1
    if cz <= -2280.0:
        if cx >= 3220.0:
            return 2 if cz <= -2450.0 else 3
        return 4 if cz <= -2560.0 else 5
    if cx < 3220.0:
        return 6
    if cz <= -2050.0:
        return 7
    return 8 if cz > -1850.0 else 9


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)

    # Street polylines for Altenbaunaer corridor proximity
    alten_pts = []
    all_street_pts = []
    for st in gt["osm"].get("streets", []):
        if st.get("highway") in ("footway", "path", "steps", "cycleway", "service"):
            continue
        geom = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world", []) or [])]
        if geom:
            all_street_pts.extend(geom)
        if st.get("name") == "Altenbaunaer Straße":
            for p in geom:
                alten_pts.append(p)

    by_num = {sb["num"]: [] for sb in SUBBLOCKS}
    for b in gt["buildings"]:
        bid = str(b.get("id", ""))
        if bid in (THOMASKIRCHE_ID, CHURCH_HALL_ID):
            continue
        area = float(b.get("area_m2") or 0.0)
        if area < 22.0:
            continue
        btype = (b.get("building_type") or "").lower()
        if btype in ("garages", "garage", "carport", "roof") and area < 90.0:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (BBOX[0] <= cx <= BBOX[1] and BBOX[2] <= cz <= BBOX[3]):
            continue
        by_num[classify_block(cx, cz)].append(b)

    # Build all 8 sub-blocks
    registered_specs = []
    for sb in SUBBLOCKS:
        x0, x1, z0, z1 = sb["rect"]
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        diag = math.hypot(x1 - x0, z1 - z0)
        radius = round(diag * 0.65 + 100.0, 1)

        scene = MapScene(name=sb["id"], tiles=TILES, anchor_xz=(anc_x, anc_z), radius=radius)
        register_mats(scene)
        placed_polys = []

        # 1. Bespoke heroes first (hub block & west corridor stops)
        if sb["num"] == 1:
            t0_ = scene.mesh.triangle_count()
            build_thomaskirche(scene)
            placed_polys.append([(3528.93, -2776.3), (3547.51, -2785.44), (3548.77, -2782.88), (3553.12, -2785.02),
                                 (3556.19, -2778.78), (3551.83, -2776.64), (3552.76, -2774.76), (3534.18, -2765.63)])
            t1_ = scene.mesh.triangle_count()
            build_church_hall_770858081(scene)
            placed_polys.append([(3470.0, -2662.0), (3470.0, -2647.0), (3493.0, -2644.0), (3499.0, -2659.0)])
            t2_ = scene.mesh.triangle_count()
            add_tram_hub_oberzwehren_mitte(scene, placed_polys)
            add_tram_rails_rm(scene, gt, sb["rect"])
            print(f"  [hub tris] church={t1_-t0_} hall={t2_-t1_} hub={scene.mesh.triangle_count()-t2_}")
        elif sb["num"] == 5:
            add_altenbaunaer_west_stop(scene, placed_polys)
            add_tram_rails_rm(scene, gt, sb["rect"])
        elif sb["num"] in (2, 3):
            add_tram_rails_rm(scene, gt, sb["rect"])

        # 2. Prioritize buildings: named > near shop > spine corridor > large footprint
        lst = by_num[sb["num"]]

        def prio_key(b):
            nm = (b.get("name") or "").strip()
            if nm:
                return (0, -float(b.get("area_m2") or 0.0))
            cx, cz = float(b["cx"]), float(b["cz"])
            d_shop = min((math.hypot(cx - sx, cz - sz) for sx, sz, _, _ in REAL_SHOPS), default=999.0)
            if d_shop < 24.0:
                return (1, -float(b.get("area_m2") or 0.0))
            if alten_pts and dist_point_polyline(cx, cz, alten_pts) < 17.0:
                return (2, -float(b.get("area_m2") or 0.0))
            return (3, -float(b.get("area_m2") or 0.0))

        lst.sort(key=prio_key)
        bld_budget = sb.get("bld_cap", sb["budget"])
        added = 0
        skipped = 0
        assigned_shops = set()
        sign_counter = 0

        for idx, b in enumerate(lst):
            if scene.mesh.triangle_count() >= bld_budget:
                skipped += 1
                continue
            cx, cz = float(b["cx"]), float(b["cz"])
            btype = (b.get("building_type") or "").lower()
            rshape = (b.get("roof_shape") or "").lower()
            h_total = float(b.get("height_m") or 0.0)
            b_area = float(b.get("area_m2") or 0.0)
            # Shop assignment: real named OSM shops + continuous commercial frontage along Altenbaunaer Straße
            # and the block-3 Blumeninsel/Schlesische retail cluster (every eligible commercial bay).
            shop_info = None
            nm_up = (b.get("name") or "").strip().upper()
            if nm_up in ("ROTES HAUS", "TSV 1891 KASSEL-OBERZWEHREN", "PRAXIS FUER PHYSIOTHERAPIE", "MG KEBAB KASSEL"):
                awn = AWN_MATS[(sign_counter + sb["num"]) % len(AWN_MATS)]
                shop_info = (nm_up[:22], awn, sign_counter)
                sign_counter += 1
            else:
                best_s, best_d = None, 20.0
                for sx, sz, sname, _ in REAL_SHOPS:
                    if sname in assigned_shops:
                        continue
                    d = math.hypot(cx - sx, cz - sz)
                    if d < best_d and (((sx - x0) * (sx - x1) < 18.0) and ((sz - z0) * (sz - z1) < 18.0)):
                        best_d = d
                        best_s = sname
                if best_s:
                    awn = AWN_MATS[(sign_counter + sb["num"]) % len(AWN_MATS)]
                    shop_info = (best_s[:22], awn, sign_counter)
                    assigned_shops.add(best_s)
                    sign_counter += 1
                elif sb["num"] in (1, 2, 3, 5):
                    d_al = dist_point_polyline(cx, cz, alten_pts) if alten_pts else 99.0
                    d_shop_all = min((math.hypot(cx - sx, cz - sz) for sx, sz, _, _ in REAL_SHOPS), default=999.0)
                    on_spine = (
                        (d_al < 17.5)
                        or (sb["num"] == 3 and d_shop_all < 28.0)
                        or (sb["num"] == 1 and math.hypot(cx - 3320.0, cz + 2740.0) < 30.0)
                    )
                    if on_spine and h_total >= 5.8 and b_area >= 42.0:
                        sign_t = SHOP_NAMES[(sign_counter * 5 + sb["num"] * 3) % len(SHOP_NAMES)]
                        awn = AWN_MATS[(sign_counter + sb["num"] * 2) % len(AWN_MATS)]
                        shop_info = (sign_t, awn, sign_counter)
                        sign_counter += 1
                    # branded Brueckenhofstrasse kiosk near Zur Bitze
                    if (shop_info is None and sb["num"] == 1
                            and math.hypot(cx - 3298.7, cz + 2757.5) < 18.0 and h_total >= 5.0):
                        shop_info = ("ZUR BITZE", "KS049AwnRed", sign_counter)
                        sign_counter += 1
            # Cycle 4: tag the most prominent Altenbaunaer Str. / corner spine blocks for cornice, Erker & deep retail entry
            d_al_b = dist_point_polyline(cx, cz, alten_pts) if alten_pts else 99.0
            spine_detail = 0
            if sb["num"] in (2, 3, 5) and h_total >= 8.4 and b_area >= 78.0 and (d_al_b < 19.0 or (shop_info is not None and d_al_b < 24.0)):
                # pick the 5-7 largest / closest commercial-corner spine blocks per corridor block
                if added < 6:
                    spine_detail = 2
                elif added < 11:
                    spine_detail = 1
            elif sb["num"] == 1 and h_total >= 8.4 and b_area >= 78.0 and added < 6:
                spine_detail = 1
            bh = build_lean_building(scene, b, idx, sb["id"], placed_polys, shop_info=shop_info,
                                     street_pts=all_street_pts, spine_detail=spine_detail)
            if bh is not None:
                added += 1
            else:
                skipped += 1
        built_tris = scene.mesh.triangle_count()
        if os.environ.get("KS049_PROFILE", "0") == "1":
            print(f"  [prof {sb['id']}] after_blds={built_tris} sidewalks_pending")

        # 3. Sub-block street infrastructure, props, hedges, trees
        tree_pts = []
        _tsw = scene.mesh.triangle_count()
        add_street_sidewalks(scene, gt, sb["rect"], placed_polys, max_pairs=(2 if sb["num"] == 6 else (3 if sb["num"] in (1, 2, 3, 5, 8, 9) else 2)), width=2.0, step=4.6)
        if os.environ.get("KS049_PROFILE", "0") == "1":
            print(f"  [prof {sb['id']}] sidewalks_tris={scene.mesh.triangle_count()-_tsw}")

        if sb["num"] == 1:
            # Extra trees & lamps around Thomaskirche / Brueckenhofstr
            for tx, tz, spn, scl in [
                (3512.0, -2748.0, "linden", 0.90), (3500.0, -2734.0, "linden", 0.88),
                (3440.0, -2680.0, "linden", 0.86), (3378.0, -2700.0, "oak", 0.90),
                (3352.0, -2672.0, "linden", 0.88),
                # Cycle 5 churchyard ornamental trees (repositioned around GT church/hall footprint, 3-12 m clear of walls, off-asphalt)
                (3530.95, -2780.70, "linden", 0.86), (3540.90, -2763.86, "linden", 0.84),
                (3537.02, -2785.35, "linden", 0.86), (3544.41, -2787.31, "birch", 0.82),
                (3531.50, -2762.58, "linden", 0.82), (3534.81, -2755.85, "oak", 0.84),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 9.0) % 360.0)
        elif sb["num"] == 2:
            # Kirchbergstrasse & Brandgasse NVV poles (incl. H pole at 3401,-2479)
            add_nvv_stop_safe(scene, (3401.0, -2479.0), placed_polys, yaw=35.0)
            add_nvv_stop_safe(scene, (3355.5, -2513.5), placed_polys, yaw=24.0)
            for p0, p1 in [((3391.3, -2525.7), (3395.2, -2542.2)), ((3483.7, -2561.7), (3488.0, -2565.5)),
                           ((3374.5, -2520.3), (3370.5, -2517.5))]:
                add_crosswalk_rm(scene, p0, p1, width=3.2)
            for bx, bz, yaw in [(3378.9, -2509.6, 20.0), (3406.1, -2521.5, 20.0)]:
                add_prop_safe(scene, _add_bench_lean, (bx, bz), placed_polys, pad=1.0, yaw=yaw, length=1.8)
            add_prop_safe(scene, _add_postbox_lean, (3304.0, -2448.0), placed_polys, pad=0.9, yaw=15.0)
            for px, pz in [(3272.0, -2456.0), (3388.0, -2534.0)]:
                add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (px, pz), placed_polys, pad=1.12, yaw=10.0, with_shrub=True)
            for px, pz, code in [(3252.0, -2444.0, "Z205"), (3408.0, -2494.0, "H")]:
                sp = safe_spot(scene, px, pz, pad=0.65, max_r=8.0, placed_polys=placed_polys)
                if sp is not None:
                    add_stvo_clean(scene, sp, yaw_deg=25.0, code=code, height=2.25)
            add_hedge_safe(scene, [(3272.0, -2512.0), (3284.0, -2516.0), (3296.0, -2520.0)], placed_polys, height=1.50, width=0.85, seed=493)
            add_lamp_safe(scene, [(3262.0, -2452.0), (3292.0, -2464.0), (3322.0, -2476.0), (3352.0, -2488.0)], placed_polys, height=8.2)
            add_lamp_safe(scene, [(3416.0, -2544.0), (3440.0, -2558.0), (3466.0, -2572.0)], placed_polys, height=8.2)
            for tx, tz, spn, scl in [
                (3244.0, -2476.0, "linden", 0.92), (3272.0, -2490.0, "linden", 0.88), (3308.0, -2504.0, "linden", 0.90),
                (3344.0, -2522.0, "oak", 0.90), (3384.0, -2544.0, "linden", 0.88), (3424.0, -2534.0, "linden", 0.86),
                (3444.0, -2500.0, "linden", 0.88), (3424.0, -2450.0, "linden", 0.90), (3270.0, -2422.0, "linden", 0.88),
                (3500.0, -2560.0, "linden", 0.86), (3520.0, -2542.0, "linden", 0.88),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 7.0) % 360.0)
            # Verified clear courtyard/layby parking aprons with parked German cars along Altenbaunaer Ost-Sued
            n_ap_orig = add_parking_aprons_safe(scene, placed_polys, [
                (3373.0, -2507.0, -28.0), (3403.0, -2527.0, -28.0), (3428.0, -2527.0, -28.0),
                (3458.0, -2552.0, -28.0), (3533.0, -2602.0, -28.0),
            ], bays=2, surface="cobble_cool_de", min_sep=20.0, tri_cap=60000, max_aprons=1)
            # Cycle 4: 2 extra single-bay pockets (sculpted mapkit parked cars, flush-seated)
            n_ap_new = add_parking_aprons_safe(scene, placed_polys, [
                (3305.8, -2489.8, -30.0), (3363.6, -2522.9, -30.0), (3373.6, -2559.9, -126.0),
                (3279.3, -2474.3, -32.0),
            ], bays=1, surface="cobble_cool_de", min_sep=7.0, tri_cap=60000, max_aprons=2)
            n_ap = n_ap_orig + n_ap_new
            print(f"  [block 2] parking aprons placed={n_ap} (orig2bay={n_ap_orig} new1bay={n_ap_new})")
            # Cycle 4 micro-furniture: street-name signs, steel bike racks, waste bins
            sn1 = get_text_plate_key(scene, "Altenbaunaer Strasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            sn2 = get_text_plate_key(scene, "Kirchbergstrasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            for (sx_, sz_, syaw, skey) in [(3217.9, -2432.4, -12.0, sn1), (3306.2, -2464.4, -25.0, sn1),
                                           (3346.1, -2483.4, -49.0, sn2), (3401.3, -2532.3, -26.0, sn2)]:
                sp = safe_spot(scene, sx_, sz_, pad=0.85, max_r=5.0, placed_polys=placed_polys)
                if sp is not None and skey:
                    add_street_name_sign(scene, sp[0], sp[1], yaw_deg=syaw + 90.0, text_key=skey, height=2.68)
            for (rk_x, rk_z, rk_yaw) in [(3290.0, -2456.0, -28.0), (3342.0, -2474.0, -28.0), (3260.0, -2440.0, -28.0)]:
                if box_clear_of_asphalt(scene, rk_x, rk_z, rk_yaw, 0.95, 0.42, pad=0.10):
                    add_bike_rack(scene, rk_x, rk_z, rk_yaw)
            for (wbx, wbz) in [(3301.0, -2461.0), (3368.6, -2511.5)]:
                if not scene.is_asphalt(wbx, wbz) and not scene.fsb.has_asphalt_pad(wbx, wbz, pad=0.6):
                    add_waste_bin(scene, wbx, wbz, yaw_deg=0.0)
        elif sb["num"] == 3:
            add_nvv_stop_safe(scene, (3232.4, -2436.4), placed_polys, yaw=24.0)
            for p0, p1 in [((3256.4, -2452.0), (3251.0, -2447.5)), ((3217.0, -2436.6), (3211.5, -2433.0))]:
                add_crosswalk_rm(scene, p0, p1, width=3.2)
            add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (3276.0, -2456.0), placed_polys, pad=1.12, yaw=10.0, with_shrub=True)
            for bx, bz in [(3258.0, -2448.0), (3330.0, -2510.0)]:
                add_prop_safe(scene, _add_bollard_lean, (bx, bz), placed_polys, pad=0.65, yaw=0.0, style="drop_post")
            add_hedge_safe(scene, [(3410.0, -2432.0), (3421.0, -2426.0), (3432.0, -2420.0)], placed_polys, height=1.55, width=0.85, seed=494)
            add_lamp_safe(scene, [(3262.0, -2436.0), (3296.0, -2432.0), (3330.0, -2434.0), (3364.0, -2428.0)], placed_polys, height=8.2)
            add_lamp_safe(scene, [(3396.0, -2424.0), (3430.0, -2408.0)], placed_polys, height=8.2)
            for tx, tz, spn, scl in [
                (3288.0, -2454.0, "linden", 0.90), (3320.0, -2452.0, "oak", 0.88), (3358.0, -2456.0, "linden", 0.90),
                (3400.0, -2432.0, "linden", 0.88), (3438.0, -2374.0, "linden", 0.90), (3472.0, -2364.0, "linden", 0.88),
                (3506.0, -2340.0, "linden", 0.86), (3486.0, -2312.0, "oak", 0.88), (3446.0, -2320.0, "linden", 0.86),
                (3406.0, -2336.0, "linden", 0.88), (3364.0, -2348.0, "linden", 0.86), (3326.0, -2376.0, "linden", 0.90),
                (3286.0, -2392.0, "oak", 0.88),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 7.0) % 360.0)
            n_ap_orig = add_parking_aprons_safe(scene, placed_polys, [
                (3263.0, -2407.0, -28.0), (3383.0, -2387.0, -28.0), (3318.0, -2352.0, -28.0),
                (3403.0, -2312.0, -28.0), (3238.0, -2432.0, -28.0),
            ], bays=2, surface="cobble_cool_de", min_sep=20.0, tri_cap=60000, max_aprons=4)
            # Cycle 4: 2 extra single-bay pockets near Altenbaunaer / Rengershaeuser Str.
            n_ap_new = add_parking_aprons_safe(scene, placed_polys, [
                (3411.2, -2282.6, -97.0), (3423.3, -2299.2, -97.0), (3406.1, -2325.8, -97.0),
            ], bays=1, surface="cobble_cool_de", min_sep=7.0, tri_cap=60000, max_aprons=2)
            n_ap = n_ap_orig + n_ap_new
            print(f"  [block 3] parking aprons placed={n_ap} (orig2bay={n_ap_orig} new1bay={n_ap_new})")
            # Cycle 4 micro-furniture: street-name signs (Altenbaunaer / Rengershaeuser Str.), bike racks, bins
            sn1 = get_text_plate_key(scene, "Altenbaunaer Strasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            snR = get_text_plate_key(scene, "Rengershaeuser Strasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            for (sx_, sz_, syaw, skey) in [(3257.2, -2441.0, -17.0, sn1), (3424.6, -2180.6, -96.0, snR),
                                           (3389.6, -2489.5, 84.0, snR), (3445.0, -2375.0, -26.0, sn1)]:
                sp = safe_spot(scene, sx_, sz_, pad=0.85, max_r=5.0, placed_polys=placed_polys)
                if sp is not None and skey:
                    add_street_name_sign(scene, sp[0], sp[1], yaw_deg=syaw + 90.0, text_key=skey, height=2.68)
            for (rk_x, rk_z, rk_yaw) in [(3421.8, -2394.2, -28.0), (3340.0, -2420.0, -28.0), (3451.4, -2378.6, -28.0)]:
                if box_clear_of_asphalt(scene, rk_x, rk_z, rk_yaw, 0.95, 0.42, pad=0.10):
                    add_bike_rack(scene, rk_x, rk_z, rk_yaw)
            for (wbx, wbz) in [(3412.0, -2402.0), (3256.7, -2432.8)]:
                if not scene.is_asphalt(wbx, wbz) and not scene.fsb.has_asphalt_pad(wbx, wbz, pad=0.6):
                    add_waste_bin(scene, wbx, wbz, yaw_deg=0.0)
        elif sb["num"] == 4:
            # SW residential: tall privet hedges, richer tree canopy, lamps
            add_hedge_safe(scene, [(3020.0, -2672.0), (3032.0, -2675.0), (3044.0, -2678.0)], placed_polys, height=1.65, width=0.88, seed=495)
            add_hedge_safe(scene, [(3116.0, -2608.0), (3126.0, -2604.0), (3136.0, -2600.0)], placed_polys, height=1.60, width=0.85, seed=496)
            add_hedge_safe(scene, [(2968.0, -2808.0), (2980.0, -2806.0), (2992.0, -2804.0)], placed_polys, height=1.70, width=0.88, seed=506)
            add_hedge_safe(scene, [(2968.0, -2712.0), (2980.0, -2710.0), (2992.0, -2708.0)], placed_polys, height=1.65, width=0.86, seed=507)
            add_hedge_safe(scene, [(3048.0, -2790.0), (3060.0, -2792.0), (3072.0, -2794.0)], placed_polys, height=1.70, width=0.88, seed=508)
            add_lamp_safe(scene, [(3098.0, -2648.0), (3106.0, -2704.0), (3114.0, -2760.0), (3122.0, -2816.0)], placed_polys, height=8.0)
            add_lamp_safe(scene, [(3002.0, -2644.0), (3044.0, -2668.0), (3086.0, -2692.0)], placed_polys, height=8.0)
            for tx, tz, spn, scl in [
                (2984.0, -2748.0, "linden", 0.90), (3020.0, -2762.0, "oak", 0.92), (3056.0, -2776.0, "linden", 0.88),
                (3092.0, -2790.0, "linden", 0.90), (3128.0, -2806.0, "birch", 0.86), (3000.0, -2690.0, "linden", 0.88),
                (3040.0, -2706.0, "linden", 0.90), (3080.0, -2722.0, "oak", 0.88), (3120.0, -2736.0, "linden", 0.88),
                (3160.0, -2690.0, "linden", 0.86), (3090.0, -2604.0, "linden", 0.90), (3050.0, -2594.0, "oak", 0.88),
                (3010.0, -2620.0, "linden", 0.88), (3154.0, -2648.0, "linden", 0.88), (3184.0, -2722.0, "linden", 0.86),
                # Densified SW corner canopy filling sparse western/southern pockets
                (2968.0, -2832.0, "linden", 0.86), (3006.0, -2824.0, "oak", 0.88), (3044.0, -2816.0, "linden", 0.84),
                (3084.0, -2830.0, "birch", 0.84), (3122.0, -2838.0, "linden", 0.86), (3160.0, -2820.0, "oak", 0.88),
                (3188.0, -2786.0, "linden", 0.86), (3176.0, -2664.0, "linden", 0.88), (3172.0, -2594.0, "linden", 0.86),
                (3024.0, -2622.0, "linden", 0.86), (2984.0, -2786.0, "linden", 0.86), (3072.0, -2674.0, "linden", 0.84),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 5.0) % 360.0)
        elif sb["num"] == 5:
            # Altenbaunaer West: Schenkelsbergstrasse stop, crosswalks, shops, trees
            add_nvv_stop_safe(scene, (3119.6, -2360.5), placed_polys, yaw=18.0)
            for p0, p1 in [((3042.5, -2385.6), (3036.0, -2382.5)), ((2944.1, -2357.9), (2950.5, -2361.0)),
                           ((3120.1, -2401.4), (3114.0, -2398.5)), ((3174.8, -2416.8), (3168.5, -2414.0))]:
                add_crosswalk_rm(scene, p0, p1, width=3.2)
            add_prop_safe(scene, _add_bench_lean, (3126.8, -2276.9), placed_polys, pad=1.0, yaw=0.0, length=1.8)
            add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (3048.0, -2418.0), placed_polys, pad=1.12, yaw=10.0, with_shrub=True)
            add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (3078.0, -2432.0), placed_polys, pad=1.12, yaw=20.0, with_shrub=True)
            add_prop_safe(scene, _add_postbox_lean, (3162.0, -2424.0), placed_polys, pad=0.9, yaw=10.0)
            for px, pz, code in [(3044.0, -2384.0, "Z205"), (2950.0, -2358.0, "Z205"), (3116.0, -2398.0, "H")]:
                sp = safe_spot(scene, px, pz, pad=0.65, max_r=8.0, placed_polys=placed_polys)
                if sp is not None:
                    add_stvo_clean(scene, sp, yaw_deg=20.0, code=code, height=2.25)
            add_hedge_safe(scene, [(3088.0, -2472.0), (3098.0, -2475.0), (3108.0, -2478.0)], placed_polys, height=1.55, width=0.85, seed=497)
            add_hedge_safe(scene, [(3000.0, -2542.0), (3012.0, -2545.0), (3024.0, -2548.0)], placed_polys, height=1.65, width=0.88, seed=498)
            add_lamp_safe(scene, [(2990.0, -2356.0), (3020.0, -2368.0), (3050.0, -2380.0), (3080.0, -2392.0)], placed_polys, height=8.0)
            add_lamp_safe(scene, [(3110.0, -2402.0), (3140.0, -2412.0), (3170.0, -2422.0)], placed_polys, height=8.0)
            for tx, tz, spn, scl in [
                (2972.0, -2408.0, "linden", 0.90), (2998.0, -2422.0, "linden", 0.88), (3026.0, -2436.0, "linden", 0.90),
                (3074.0, -2456.0, "linden", 0.86), (3106.0, -2470.0, "oak", 0.88), (3140.0, -2482.0, "linden", 0.86),
                (3022.0, -2508.0, "linden", 0.92), (3056.0, -2522.0, "linden", 0.88), (3090.0, -2536.0, "linden", 0.86),
                (3134.0, -2438.0, "linden", 0.88), (3194.0, -2462.0, "linden", 0.86), (3182.0, -2514.0, "linden", 0.86),
                (2966.0, -2516.0, "linden", 0.88), (3000.0, -2530.0, "oak", 0.86),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 5.0) % 360.0)
            n_ap_orig = add_parking_aprons_safe(scene, placed_polys, [
                (2958.0, -2347.0, -28.0), (2978.0, -2352.0, -28.0), (2998.0, -2377.0, -28.0),
                (3023.0, -2367.0, -28.0), (3023.0, -2402.0, -28.0), (3133.0, -2402.0, -28.0),
            ], bays=2, surface="cobble_cool_de", min_sep=20.0, tri_cap=60000, max_aprons=2)
            # Cycle 4: 1 extra single-bay pocket on Schenkelsbergstrasse fringe
            n_ap_new = add_parking_aprons_safe(scene, placed_polys, [
                (3141.2, -2288.2, -97.0), (3125.0, -2292.3, -97.0),
            ], bays=1, surface="cobble_cool_de", min_sep=7.0, tri_cap=60000, max_aprons=1)
            n_ap = n_ap_orig + n_ap_new
            print(f"  [block 5] parking aprons placed={n_ap} (orig2bay={n_ap_orig} new1bay={n_ap_new})")
            # Cycle 4 micro-furniture: Altenbaunaer Str. / Schenkelsbergstrasse signs, bike racks, bins
            sn1 = get_text_plate_key(scene, "Altenbaunaer Strasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            snS = get_text_plate_key(scene, "Schenkelsbergstrasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            for (sx_, sz_, syaw, skey) in [(3276.0, -2455.0, -28.0, sn1), (3130.0, -2400.0, -17.0, sn1),
                                           (3128.0, -2300.0, -97.0, snS)]:
                sp = safe_spot(scene, sx_, sz_, pad=0.85, max_r=5.0, placed_polys=placed_polys)
                if sp is not None and skey:
                    add_street_name_sign(scene, sp[0], sp[1], yaw_deg=syaw + 90.0, text_key=skey, height=2.68)
            for (rk_x, rk_z, rk_yaw) in [(3036.0, -2378.3, -28.0), (3113.0, -2399.8, -28.0), (3066.0, -2391.0, -28.0)]:
                if box_clear_of_asphalt(scene, rk_x, rk_z, rk_yaw, 0.95, 0.42, pad=0.10):
                    add_bike_rack(scene, rk_x, rk_z, rk_yaw)
            for (wbx, wbz) in [(3133.0, -2403.0), (3181.0, -2422.0), (3090.0, -2374.0)]:
                if not scene.is_asphalt(wbx, wbz) and not scene.fsb.has_asphalt_pad(wbx, wbz, pad=0.6):
                    add_waste_bin(scene, wbx, wbz, yaw_deg=0.0)
        elif sb["num"] == 6:
            # Huegelweg West: An den Rehaeckern, Jugendheimstrasse stops, tall privet hedges
            add_nvv_stop_safe(scene, (3170.4, -1924.1), placed_polys, yaw=78.0)
            add_nvv_stop_safe(scene, (3145.0, -2126.7), placed_polys, yaw=16.0)
            for bx, bz, yaw in [(3166.2, -1916.4, 78.0), (3174.2, -1870.5, 10.0)]:
                add_prop_safe(scene, _add_bench_lean, (bx, bz), placed_polys, pad=1.0, yaw=yaw, length=1.8)
            add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (3154.0, -1892.0), placed_polys, pad=1.12, yaw=12.0, with_shrub=True)
            add_prop_safe(scene, _add_postbox_lean, (3142.0, -2112.0), placed_polys, pad=0.9, yaw=15.0)
            for px, pz, code in [(3168.0, -1912.0, "H"), (3148.0, -2118.0, "H")]:
                sp = safe_spot(scene, px, pz, pad=0.65, max_r=8.0, placed_polys=placed_polys)
                if sp is not None:
                    add_stvo_clean(scene, sp, yaw_deg=15.0, code=code, height=2.25)
            add_hedge_safe(scene, [(3196.0, -1840.0), (3204.0, -1838.0), (3212.0, -1836.0)], placed_polys, height=1.75, width=0.90, seed=499)
            add_hedge_safe(scene, [(3060.0, -1976.0), (3070.0, -1973.0), (3080.0, -1970.0)], placed_polys, height=1.70, width=0.88, seed=500)
            add_hedge_safe(scene, [(3004.0, -2136.0), (3014.0, -2140.0), (3024.0, -2144.0)], placed_polys, height=1.65, width=0.88, seed=501)
            add_lamp_safe(scene, [(3164.0, -1908.0), (3156.0, -1968.0), (3148.0, -2028.0), (3142.0, -2088.0)], placed_polys, height=8.0)
            add_lamp_safe(scene, [(3118.0, -2150.0), (3082.0, -2136.0), (3044.0, -2122.0)], placed_polys, height=8.0)
            for tx, tz, spn, scl in [
                (3160.0, -1904.0, "linden", 0.90), (3192.0, -1912.0, "oak", 0.94), (3204.0, -1948.0, "linden", 0.88),
                (3128.0, -1962.0, "linden", 0.90), (3094.0, -1984.0, "birch", 0.88), (3056.0, -1966.0, "linden", 0.92),
                (3022.0, -1922.0, "linden", 0.90), (2986.0, -1886.0, "linden", 0.88), (3008.0, -2012.0, "oak", 0.92),
                (3064.0, -2086.0, "linden", 0.88), (3124.0, -2192.0, "linden", 0.86), (3204.0, -2124.0, "linden", 0.88),
                (3200.0, -2076.0, "linden", 0.86), (3036.0, -2236.0, "linden", 0.88), (2976.0, -2050.0, "linden", 0.90),
                (2972.0, -2220.0, "oak", 0.88), (3092.0, -2208.0, "linden", 0.86), (3176.0, -2218.0, "linden", 0.88),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 9.0) % 360.0)
        elif sb["num"] == 7:
            # Rengershaeuser NE-Sued: Felsburgstrasse stop, hedges, school campus trees
            add_nvv_stop_safe(scene, (3439.0, -2138.3), placed_polys, yaw=-12.0)
            add_prop_safe(scene, _add_postbox_lean, (3434.0, -2124.0), placed_polys, pad=0.9, yaw=10.0)
            for px, pz, code in [(3436.0, -2132.0, "H")]:
                sp = safe_spot(scene, px, pz, pad=0.65, max_r=8.0, placed_polys=placed_polys)
                if sp is not None:
                    add_stvo_clean(scene, sp, yaw_deg=15.0, code=code, height=2.25)
            add_hedge_safe(scene, [(3312.0, -2242.0), (3324.0, -2245.0), (3336.0, -2248.0)], placed_polys, height=1.70, width=0.88, seed=502)
            add_hedge_safe(scene, [(3464.0, -2176.0), (3476.0, -2172.0), (3488.0, -2168.0)], placed_polys, height=1.65, width=0.88, seed=503)
            add_lamp_safe(scene, [(3432.0, -2136.0), (3436.0, -2194.0), (3440.0, -2252.0)], placed_polys, height=8.0)
            add_lamp_safe(scene, [(3300.0, -2098.0), (3350.0, -2110.0), (3400.0, -2122.0)], placed_polys, height=8.0)
            for tx, tz, spn, scl in [
                (3304.0, -2246.0, "linden", 0.90), (3342.0, -2232.0, "oak", 0.92), (3380.0, -2218.0, "linden", 0.88),
                (3420.0, -2208.0, "linden", 0.90), (3464.0, -2238.0, "linden", 0.88), (3504.0, -2224.0, "oak", 0.90),
                (3532.0, -2184.0, "linden", 0.86), (3484.0, -2086.0, "linden", 0.88), (3440.0, -2070.0, "linden", 0.90),
                (3396.0, -2080.0, "birch", 0.86), (3350.0, -2092.0, "linden", 0.90), (3304.0, -2106.0, "linden", 0.88),
                (3266.0, -2140.0, "linden", 0.90), (3272.0, -2200.0, "oak", 0.88), (3510.0, -2124.0, "linden", 0.86),
            ]:
                add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 11.0) % 360.0)
            # Cycle 4 micro-furniture on Rengershaeuser Strasse: street-name signs, single-bay cars, waste bins
            snR = get_text_plate_key(scene, "Rengershaeuser Strasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
            for (sx_, sz_, syaw) in [(3442.1, -2014.5, -96.0), (3433.6, -2091.6, -96.0)]:
                sp = safe_spot(scene, sx_, sz_, pad=0.85, max_r=5.0, placed_polys=placed_polys)
                if sp is not None and snR:
                    add_street_name_sign(scene, sp[0], sp[1], yaw_deg=syaw + 90.0, text_key=snR, height=2.68)
            n_ap7 = add_parking_aprons_safe(scene, placed_polys, [
                (3444.2, -2104.7, -96.0), (3444.1, -2113.7, -96.0),
            ], bays=1, surface="cobble_cool_de", min_sep=6.5, tri_cap=60000, max_aprons=1)
            print(f"  [block 7] parking aprons placed={n_ap7}")
            for (wbx, wbz) in [(3434.0, -2093.0)]:
                if not scene.is_asphalt(wbx, wbz) and not scene.fsb.has_asphalt_pad(wbx, wbz, pad=0.6):
                    add_waste_bin(scene, wbx, wbz, yaw_deg=0.0)
        elif sb["num"] in (8, 9):
            # Rengershaeuser NE-Nord split into N (8: z -1850..-1650) and S (9: z -2050..-1850)
            if sb["num"] == 9:
                add_nvv_stop_safe(scene, (3423.0, -1930.4), placed_polys, yaw=82.0)
                add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (3428.0, -1936.0), placed_polys, pad=1.12, yaw=10.0, with_shrub=True)
                for px, pz, code in [(3424.0, -1924.0, "H"), (3404.0, -1928.0, "Z274-30")]:
                    sp = safe_spot(scene, px, pz, pad=0.65, max_r=8.0, placed_polys=placed_polys)
                    if sp is not None:
                        add_stvo_clean(scene, sp, yaw_deg=15.0, code=code, height=2.25)
                add_hedge_safe(scene, [(3470.0, -1930.0), (3480.0, -1934.0), (3490.0, -1938.0)], placed_polys, height=1.68, width=0.86, seed=505)
                add_lamp_safe(scene, [(3432.0, -1936.0), (3436.0, -1994.0)], placed_polys, height=8.0)
                add_lamp_safe(scene, [(3270.0, -1940.0), (3330.0, -1955.0), (3390.0, -1970.0)], placed_polys, height=8.0)
                for tx, tz, spn, scl in [
                    (3416.0, -1908.0, "linden", 0.88), (3472.0, -1910.0, "linden", 0.90), (3514.0, -1930.0, "oak", 0.92),
                    (3310.0, -1908.0, "linden", 0.90), (3342.0, -1954.0, "linden", 0.88), (3380.0, -1978.0, "linden", 0.90),
                    (3456.0, -1978.0, "linden", 0.90), (3496.0, -2002.0, "linden", 0.88), (3528.0, -1984.0, "birch", 0.86),
                    (3276.0, -1998.0, "linden", 0.88), (3334.0, -2016.0, "oak", 0.88), (3502.0, -1946.0, "linden", 0.86),
                ]:
                    add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 11.0) % 360.0)
                # Cycle 4 micro-furniture + single-bay car pocket on Huegelweg / Rengershaeuser Str.
                snH = get_text_plate_key(scene, "Huegelweg", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
                snR = get_text_plate_key(scene, "Rengershaeuser Strasse", bg_rgb=(246, 246, 240), fg_rgb=(24, 34, 58))
                for (sx_, sz_, syaw, skey) in [(3238.5, -1913.6, -5.0, snH), (3442.0, -1945.0, -96.0, snR)]:
                    sp = safe_spot(scene, sx_, sz_, pad=0.85, max_r=5.0, placed_polys=placed_polys)
                    if sp is not None and skey:
                        add_street_name_sign(scene, sp[0], sp[1], yaw_deg=syaw + 90.0, text_key=skey, height=2.68)
                n_ap9 = add_parking_aprons_safe(scene, placed_polys, [
                    (3238.5, -1913.6, -5.0), (3229.5, -1913.8, -5.0),
                ], bays=1, surface="cobble_cool_de", min_sep=6.5, tri_cap=60000, max_aprons=2)
                print(f"  [block 9] parking aprons placed={n_ap9}")
                for (wbx, wbz) in [(3440.0, -2016.0), (3250.0, -1914.0)]:
                    if not scene.is_asphalt(wbx, wbz) and not scene.fsb.has_asphalt_pad(wbx, wbz, pad=0.6):
                        add_waste_bin(scene, wbx, wbz, yaw_deg=0.0)
            else:
                add_prop_safe(scene, furniture_de.add_hex_concrete_planter, (3416.0, -1790.0), placed_polys, pad=1.12, yaw=10.0, with_shrub=True)
                add_prop_safe(scene, _add_postbox_lean, (3446.0, -1768.0), placed_polys, pad=0.9, yaw=12.0)
                add_hedge_safe(scene, [(3316.0, -1862.0), (3326.0, -1859.0), (3336.0, -1856.0)], placed_polys, height=1.75, width=0.90, seed=504)
                add_hedge_safe(scene, [(3318.0, -1726.0), (3328.0, -1722.0), (3338.0, -1718.0)], placed_polys, height=1.70, width=0.88, seed=513)
                add_lamp_safe(scene, [(3410.0, -1880.0), (3450.0, -1886.0), (3490.0, -1892.0)], placed_polys, height=8.0)
                add_lamp_safe(scene, [(3320.0, -1740.0), (3380.0, -1728.0), (3440.0, -1744.0)], placed_polys, height=8.0)
                for tx, tz, spn, scl in [
                    (3300.0, -1808.0, "linden", 0.88), (3344.0, -1800.0, "linden", 0.90), (3390.0, -1794.0, "oak", 0.90),
                    (3440.0, -1800.0, "linden", 0.88), (3490.0, -1812.0, "linden", 0.90), (3526.0, -1840.0, "linden", 0.86),
                    (3410.0, -1712.0, "linden", 0.88), (3468.0, -1724.0, "linden", 0.90), (3520.0, -1744.0, "oak", 0.88),
                    (3356.0, -1706.0, "linden", 0.86), (3302.0, -1728.0, "linden", 0.88), (3262.0, -1762.0, "linden", 0.90),
                ]:
                    add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 11.0) % 360.0)

        # 3b. Cycle 5 secondary street vegetation (verified off-asphalt, >= 7 m from existing trees, clear of buildings)
        for tx, tz, spn, scl in EXTRA_TREES.get(sb["num"], []):
            add_tree_safe(scene, (tx, tz), placed_polys, tree_pts, species=spn, scale=scl, yaw=(tx * 9.0) % 360.0)

        # 4. Export GLB (Tier 2 limit <= 2.20 MiB)
        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        if DRY_RUN:
            print(f"[DRY {sb['id']}] blds={added}/{len(lst)} skipped={skipped} tris={scene.mesh.triangle_count()} "
                  f"(built_blds_tris={built_tris}) trees={len(scene.tree_instances)} lamps={len(scene.lamp_positions)} "
                  f"cbs={len(scene.collision_boxes)} curbs={len(scene.curb_profiles)}")
            continue
        ok, report = scene.build_and_verify(glb_path, max_mib=2.60, out_manifest_json=manifest_path, raise_on_fail=False)
        if ok:
            # Cycle 4: guarantee <= 2.20 MiB while keeping alpha PNGs untouched via smart JPEG trimmer
            new_bytes, trim_cfg = trim_glb_textures_smart(glb_path, glb_path, max_mib=2.20)
            report["size_mib"] = round(new_bytes / 1048576.0, 4)
            report["trim_cfg"] = trim_cfg
            if report["size_mib"] > 2.201:
                ok = False
                report.setdefault("errors", []).append(f"smart-trimmed GLB still > 2.20 MiB: {report['size_mib']}")
            print(f"  [smart-trim {sb['id']}] -> {report['size_mib']} MiB cfg={trim_cfg}")
        print(f"[{sb['id']}] ok={ok} blds={added}/{len(lst)} skipped={skipped} tris={scene.mesh.triangle_count()} "
              f"size={report.get('size_mib')} road_hits={report.get('road_hits')} mask_ov={report.get('mask_overlaps')} "
              f"lev={report.get('max_levitation_m')} trees={len(scene.tree_instances)}")
        if not ok:
            print("  FAILURES:", report.get("errors") or report.get("failures") or report.get("issues"))

        registered_specs.append({
            "scene": scene,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
        })

    if DRY_RUN:
        return

    # Register all 8 GLBs + native trees atomically (masks = disjoint partition rects)
    # Remove stale cycle-1 GLBs from earlier 5-block layout if they exist in landmarks (superseded automatically
    # because register_sector_entries replaces all entries with sectorId == SECTOR_ID).
    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("[KS-049] Registered:", {kk: res[kk] for kk in ("count", "glbs", "trees", "mask_overlaps") if kk in res} if isinstance(res, dict) else res)


if __name__ == "__main__":
    main()
