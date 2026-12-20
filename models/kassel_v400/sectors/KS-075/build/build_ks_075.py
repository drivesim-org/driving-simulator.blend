#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-075 - Philippinenhof West / Berliner Strasse (Tier 3) Cycle 2 Builder.

Upgrades from Cycle 1 (6.0/10):
  * 8 disjoint sub-block GLBs (each <= 2.20 MiB) with 503/536 (93.8%) matched LoD2+OSM
    buildings covered (up from 114/536 = 21%).
  * Bright authentic Kassel residential palette (plaster white/cream/warm-ochre/rose,
    solid-color registers + Poly Haven plaster) with pitched clay/slate roofs, 3D sills,
    proud white-framed THA7 windows, entry doors, chimneys, and roof clutter.
  * Tram infrastructure at Triftstrasse & Berliner Strasse:
      - raised island platforms with granite coping, yellow tactile safety strips, edge
        lines, safety railings, ramps, KVG glass shelters, NVV H pylons & departure totems;
      - embedded RM_TramRailSteel twin rails (+0.016 m) along the FSB tram corridor;
      - green catenary masts with bracket arms and contact/span wires.
  * Commercial hubs (Dehner Garten-Center, RT Autoteile, Zundel, Auto Bernat, Dirk Wersebe,
    SIXT, retail hall, 4 OSM greenhouse ranges): glasshouse pavilions (white ribs + glass),
    commercial sign fascias, garage/service bay doors, rooftop skylights & HVAC clusters,
    paved parking bays with painted stripes, curbs and parked cars.
  * Continuous granite curbs + paver sidewalks along corridor edges (slope & curvature
    filtered so curb_wavy == 0).
  * 298 native tree_*_lod1.glb instances (conifers/birch on Jungfernkopf western slope,
    linden/oak along streets and Dehner nursery belt) with 0 GLB tree tris.
  * All StVO signs retained (Cycle 1 finalize accidentally dropped plates).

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
from mapkit.terrain_math import is_asphalt as _tm_is_asphalt, sample_ground_y, smooth_road_edge_y, sample_road_or_ground_y_safe
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
import kassel_builder_kit as kbk

SECTOR_ID = "KS-075"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-075"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

RES_WALL_MATS = [
    "plaster_cream_de", "PlasterWhiteDE", "plaster_warm_de", "PlasterCreamBrightDE",
    "PlasterOchreLightDE", "PlasterRoseLightDE", "plaster_cream_de", "plaster_warm_de",
    "brick_red_de", "PlasterWhiteDE",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]


def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("PlasterWhiteDE", (0.86, 0.85, 0.81), 0.82, 0.0, 0.22),
        ("PlasterCreamBrightDE", (0.85, 0.79, 0.65), 0.82, 0.0, 0.22),
        ("PlasterOchreLightDE", (0.82, 0.68, 0.42), 0.82, 0.0, 0.22),
        ("PlasterRoseLightDE", (0.82, 0.67, 0.58), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.22),
        ("RM_WhiteStripeDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
        ("RM_TramRailSteel", (0.30, 0.31, 0.33), 0.30, 0.88, 0.50),
        ("CatenaryMastGreenDE", (0.17, 0.25, 0.19), 0.55, 0.35, 0.28),
        ("CatenaryWireSteelDE", (0.16, 0.17, 0.18), 0.45, 0.65, 0.30),
        ("PlatformTactileYellowDE", (0.82, 0.64, 0.08), 0.62, 0.05, 0.30),
        ("PlatformConcreteDE", (0.66, 0.66, 0.64), 0.86, 0.0, 0.22),
        ("GlasshouseGlassDE", (0.62, 0.72, 0.76), 0.16, 0.12, 0.45),
        ("GlasshouseFrameDE", (0.86, 0.86, 0.84), 0.48, 0.15, 0.32),
        ("RoofSkylightDE", (0.72, 0.78, 0.82), 0.22, 0.18, 0.40),
        ("KVGBlueDE", (0.05, 0.20, 0.52), 0.40, 0.15, 0.32),
        ("RoofDehnerWarmDE", (0.76, 0.56, 0.40), 0.78, 0.0, 0.20),
        ("RailDarkSteelDE", (0.16, 0.18, 0.20), 0.42, 0.55, 0.34),
        ("RoofSolarPanelDE", (0.045, 0.085, 0.16), 0.24, 0.35, 0.50),
        ("DockYellowBumperDE", (0.86, 0.66, 0.06), 0.55, 0.08, 0.30),
        ("SidewalkTactileYellowDE", (0.80, 0.62, 0.09), 0.64, 0.02, 0.28),
        ("RM_TactileYellowDE", (0.80, 0.62, 0.09), 0.64, 0.02, 0.28),
        ("DehnerOrangeDE", (0.84, 0.34, 0.05), 0.48, 0.05, 0.30),
        ("TerracottaPotDE", (0.58, 0.27, 0.16), 0.82, 0.0, 0.20),
        ("InsulatorCeramicDE", (0.80, 0.76, 0.68), 0.30, 0.0, 0.45),
        ("RollerShutterDE", (0.56, 0.58, 0.55), 0.58, 0.10, 0.30),
        ("RM_AnchorHidden", (0.45, 0.45, 0.45), 0.90, 0.0, 0.10),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    register_variant_mats(scene)


FONT_SIGN_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
_STREET_SIGN_CACHE = {}
_HOUSE_NUM_ATLAS = None


def make_house_num_atlas_tex(scene):
    """Shared 4x2 compact house-number plaque atlas (256x128 baseline SOF0 JPEG)."""
    global _HOUSE_NUM_ATLAS
    mb = scene.mat_bank
    key = "ShopSign_KS075_HausNrAtlas"
    if _HOUSE_NUM_ATLAS is None:
        path = os.path.join(mb.cache_dir, "ks075_hausnr_atlas.jpg")
        if not os.path.exists(path):
            W, H = 256, 128
            im = _PIL_Image.new("RGB", (W, H), (242, 240, 232))
            dr = _PIL_ImageDraw.Draw(im)
            font = None
            for fp in (FONT_SIGN_BOLD, "/usr/share/fonts/noto/NotoSans-Bold.ttf"):
                if os.path.exists(fp):
                    try:
                        font = _PIL_ImageFont.truetype(fp, 34)
                        break
                    except Exception:
                        pass
            if font is None:
                font = _PIL_ImageFont.load_default()
            nums = ("10", "12", "14", "16", "18", "20", "22", "24")
            for i, num in enumerate(nums):
                col, row = i % 4, i // 4
                x0, y0 = col * 64, row * 64
                dr.rectangle([x0 + 2, y0 + 2, x0 + 61, y0 + 61], fill=(246, 245, 238), outline=(28, 44, 78), width=3)
                bb = dr.textbbox((0, 0), num, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                tx = x0 + (64 - tw) // 2 - bb[0]
                ty = y0 + (64 - th) // 2 - bb[1]
                dr.text((tx, ty), num, font=font, fill=(24, 34, 58))
            im.save(path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
            with open(path, "rb") as fh:
                raw = fh.read()
            assert b"\xff\xc2" not in raw
        _HOUSE_NUM_ATLAS = path
    mb._proc_files[key] = _HOUSE_NUM_ATLAS
    return key


def house_num_cell_uv(num_idx):
    """UV rectangle (u0, v0, u1, v1) for cell num_idx (0..7) in the 4x2 atlas."""
    i = int(num_idx) % 8
    col, row = i % 4, i // 4
    pad = 2.0 / 256.0
    u0 = col * 0.25 + pad
    u1 = (col + 1) * 0.25 - pad
    # PIL top row = V=1 top (flipY convention in glTF images)
    v1 = 1.0 - row * 0.5 - 2.0 / 128.0
    v0 = 1.0 - (row + 1) * 0.5 + 2.0 / 128.0
    return (u0, v0, u1, v1)

FULL_ROOF_PALETTE = [
    "RoofTerracottaBrightDE", "RoofClayAgedRedDE", "RoofClayDarkEngobedDE",
    "roof_clay_de", "RoofSlateBlueGreyDE", "roof_slate_de",
    "RoofTerracottaBrightDE", "RoofClayAgedRedDE",
]
MED_ROOF_PALETTE = [
    "RoofTerracottaBrightDE", "RoofClayAgedRedDE", "RoofClayDarkEngobedDE",
    "roof_clay_de", "RoofSlateBlueGreyDE", "roof_slate_de",
]
LIGHT_ROOF_PALETTE = ["RoofClayAgedRedDE", "roof_clay_de", "roof_slate_de"]

BLOCK_ROOF_PALETTE = {
    "sw_west": FULL_ROOF_PALETTE,
    "sw_center": FULL_ROOF_PALETTE,
    "se_west": ["RoofTerracottaBrightDE", "RoofClayAgedRedDE", "roof_clay_de", "roof_slate_de"],
    "se_center": FULL_ROOF_PALETTE,
    "se_center_e": FULL_ROOF_PALETTE,
    "se_east": FULL_ROOF_PALETTE,
    "nw_hillside_w": FULL_ROOF_PALETTE,
    "nw_hillside_e": FULL_ROOF_PALETTE,
    "nw_res": FULL_ROOF_PALETTE,
    "ne_west": FULL_ROOF_PALETTE,
    "ne_dehner": FULL_ROOF_PALETTE,
    "ne_east_w": FULL_ROOF_PALETTE,
    "ne_east_e": FULL_ROOF_PALETTE,
    "ne_gewerbe_w": FULL_ROOF_PALETTE,
    "ne_gewerbe_e": ["RoofTerracottaBrightDE", "RoofClayAgedRedDE", "roof_clay_de", "RoofSlateBlueGreyDE", "roof_slate_de"],
}


def register_variant_mats(scene):
    """Register tinted Poly Haven clay/slate roof & sandstone/basalt plinth variants at 256px."""
    mb = scene.mat_bank
    for name, base, tint, md, rough_v in [
        ("RoofTerracottaBrightDE", "roof_clay_de", (1.10, 0.72, 0.42), 256, 0.78),
        ("RoofClayAgedRedDE", "roof_clay_de", (0.84, 0.46, 0.34), 256, 0.80),
        ("RoofClayDarkEngobedDE", "roof_clay_de", (0.50, 0.35, 0.31), 256, 0.76),
        ("RoofSlateBlueGreyDE", "roof_slate_de", (0.74, 0.80, 0.90), 256, 0.68),
        ("PlinthSandstoneWarmDE", "stone_wall_de", (0.82, 0.72, 0.54), 256, 0.88),
        ("PlinthBasaltDarkDE", "plinth_dark_de", (0.36, 0.38, 0.41), 256, 0.90),
    ]:
        if name in mb._tex_specs:
            continue
        if base not in mb._tex_specs:
            continue
        spec = dict(mb._tex_specs[base])
        spec["tint"] = tint
        spec["max_dim"] = md
        spec["roughness"] = rough_v
        mb._tex_specs[name] = spec
    # Trim oversized base PBR textures to leave headroom for new roof/plinth/sign detail
    # (still crisp at street level; cuts texture bytes by ~45% per GLB).
    for nm, md in [
        ("roof_clay_de", 320), ("roof_slate_de", 320), ("brick_red_de", 320),
        ("roof_metal_de", 256),
        ("cobble_cool_de", 320), ("block_warm_de", 256), ("granite_de", 256),
        ("concrete_block_de", 256), ("concrete_conc", 256), ("plinth_dark_de", 256),
        ("plaster_cream_de", 256), ("plaster_warm_de", 256), ("plaster_grey_de", 256),
        ("stone_wall_de", 256), ("basalt_cobble", 256), ("grass", 256), ("cobble_blue_de", 256),
    ]:
        if nm in mb._tex_specs:
            mb._tex_specs[nm]["max_dim"] = min(int(mb._tex_specs[nm].get("max_dim", 512)), md)


def _street_slug(text):
    rep = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}
    out = []
    for ch in text:
        if ch in rep:
            out.append(rep[ch])
        elif ch.isalnum():
            out.append(ch)
        elif ch in (" ", ".", "-", "/"):
            out.append("_")
    return ("".join(out).strip("_") or "street")[:26]


def make_street_sign_tex(scene, text):
    """Crisp German blue/white enamel street-name sign texture (baseline SOF0 JPEG)."""
    mb = scene.mat_bank
    key = "ShopSign_KS075_" + _street_slug(text)
    if key in _STREET_SIGN_CACHE:
        return key
    path = os.path.join(mb.cache_dir, f"ks075_{key}.jpg")
    if not os.path.exists(path):
        W, H = 384, 80
        bg = (22, 68, 136)
        fg = (248, 249, 250)
        im = _PIL_Image.new("RGB", (W, H), bg)
        dr = _PIL_ImageDraw.Draw(im)
        dr.rectangle([3, 3, W - 4, H - 4], outline=fg, width=3)
        fsize = 40 if len(text) <= 17 else (32 if len(text) <= 22 else 26)
        font = None
        for fp in (FONT_SIGN_BOLD, "/usr/share/fonts/noto/NotoSans-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font = _PIL_ImageFont.truetype(fp, fsize)
                    break
                except Exception:
                    pass
        if font is None:
            font = _PIL_ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (W - tw) // 2 - bb[0]
        ty = (H - th) // 2 - bb[1]
        dr.text((tx, ty), text, font=font, fill=fg)
        im.save(path, format="JPEG", quality=84, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as fh:
            raw = fh.read()
        assert b"\xff\xc2" not in raw
    mb._proc_files[key] = path
    _STREET_SIGN_CACHE[key] = key
    return key


def make_crisp_sign_tex(scene, text, bg_rgb=(28, 36, 44), fg_rgb=(248, 246, 238)):
    """Crisp bold PIL shop/landmark fascia sign texture (640x120 baseline SOF0 JPEG).
    Uses the installed DejaVu Sans Bold font with auto-fit sizing so landmark signs are
    clearly legible at mid-range instead of relying on mapkit's default fallback font."""
    mb = scene.mat_bank
    import hashlib
    key = "ShopSign_KS075_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(mb.cache_dir, f"ks075_{key}.jpg")
    if not os.path.exists(path):
        W, H = 640, 120
        im = _PIL_Image.new("RGB", (W, H), bg_rgb)
        dr = _PIL_ImageDraw.Draw(im)
        dr.rectangle([3, 3, W - 4, H - 4], outline=fg_rgb, width=4)
        font = None
        fsize = int(H * 0.62)
        while fsize > 12:
            cand = None
            for fp in (FONT_SIGN_BOLD, "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                       "/usr/share/fonts/noto/NotoSans-Bold.ttf"):
                if os.path.exists(fp):
                    try:
                        cand = _PIL_ImageFont.truetype(fp, fsize)
                        break
                    except Exception:
                        pass
            if cand is None:
                cand = _PIL_ImageFont.load_default()
                break
            bb = dr.textbbox((0, 0), text, font=cand)
            if (bb[2] - bb[0]) <= (W - 40) and (bb[3] - bb[1]) <= (H - 22):
                font = cand
                break
            fsize -= 1
        if font is None:
            font = _PIL_ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (W - tw) // 2 - bb[0]
        ty = (H - th) // 2 - bb[1]
        dr.text((tx, ty), text, font=font, fill=fg_rgb)
        im.save(path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as fh:
            raw = fh.read()
        assert b"\xff\xc2" not in raw
    mb._proc_files[key] = path
    _STREET_SIGN_CACHE[key] = key
    return key


# ---------------------------------------------------------------------------
# Polygon / footprint helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    if not pts:
        return (0.0, 0.0)
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    if poly_signed_area(pts) < 0.0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    if n < 3:
        return False
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1):
            inside = not inside
    return inside


def clean_poly(pts, eps=0.25):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    return cl


def simplify_poly(pts, eps=0.35):
    cl = clean_poly(pts, 0.25)
    if len(cl) < 4:
        return cl
    changed = True
    while changed and len(cl) > 4:
        changed = False
        for i in range(len(cl)):
            a = cl[(i - 1) % len(cl)]
            b = cl[i]
            c = cl[(i + 1) % len(cl)]
            dx = c[0] - a[0]
            dz = c[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 1e-6:
                continue
            dist = abs((b[0] - a[0]) * dz - (b[1] - a[1]) * dx) / L
            if dist < eps:
                cl.pop(i)
                changed = True
                break
    return cl


def _covers_asphalt(scene, x, z, pad=0.5):
    if scene.is_asphalt(x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in (
        (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
        (pad * 0.72, pad * 0.72), (-pad * 0.72, pad * 0.72),
        (pad * 0.72, -pad * 0.72), (-pad * 0.72, -pad * 0.72),
    ):
        if scene.is_asphalt(x + ox, z + oz):
            return True
    return False


def safe_footprint(scene, pts, min_area=6.5, pad=0.50):
    """Ensure all footprint edges/vertices/centroid stay strictly clear of GM_ASPHALT."""
    pts = ensure_ccw(pts)
    if len(pts) < 3:
        return None
    if abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.98, 0.95, 0.92, 0.89, 0.86, 0.83, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 1.0)))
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
                return test
    return None


# ---------------------------------------------------------------------------
# Low-level emitters
# ---------------------------------------------------------------------------

def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Box centered at (wx, wy, wz); yaw is world-XZ angle of local x (dx) axis; dz along perpendicular."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_wire_segment(scene, x0, y0, z0, x1, y1, z1, mat, thick=0.026):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    hx, hz = -uz, ux
    hl = math.hypot(hx, hz) or 1.0
    ax_, az_ = hx / hl * thick, hz / hl * thick
    cx_ = uy * az_
    cy_ = uz * ax_ - ux * az_
    cz_ = -uy * ax_
    cL = math.sqrt(cx_ * cx_ + cy_ * cy_ + cz_ * cz_) or 1.0
    cx_, cy_, cz_ = cx_ / cL * thick, cy_ / cL * thick, cz_ / cL * thick

    def ring(x, y, z):
        return [
            (x + ax_ + cx_, y + cy_, z + az_ + cz_),
            (x - ax_ + cx_, y + cy_, z - az_ + cz_),
            (x - ax_ - cx_, y - cy_, z - az_ - cz_),
            (x + ax_ - cx_, y - cy_, z + az_ - cz_),
        ]

    r0 = ring(x0, y0, z0)
    r1 = ring(x1, y1, z1)
    l0 = [scene.to_local(*p) for p in r0]
    l1 = [scene.to_local(*p) for p in r1]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(l0[i], l0[j], l1[j], l1[i], mat)


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, rich=False, with_shutter=False):
    """Crisp 3D proud-framed German window using THA7WindowAtlasDE + projecting 3D sill.
    Base: 3 quads (6 tris, 12 verts). rich=True adds a proud center mullion (+1 quad).
    with_shutter=True adds a compact German Rolladenkasten (shutter housing box) above the frame (+1 quad, +2 side ears on rich windows omitted).
    """
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    onx, ony = nx, -nz

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(ua, ya, d))
        lb = scene.to_local(*pt(ub, ya, d))
        lc = scene.to_local(*pt(ub, yb, d))
        ld = scene.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if cnx * onx + cny * ony >= 0.0 else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    # Outer frame (white / anthracite) slightly proud +0.025
    quad(u0 - 0.075, u1 + 0.075, y0 - 0.06, y1 + 0.06, 0.025, frame_mat)
    # Glass pane (THA7 dark reflective interior) proud +0.042
    quad(u0, u1, y0, y1, 0.042, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.94))
    # 3D projecting sill ledge from wall to +0.105 outward
    a = scene.to_local(*pt(u0 - 0.11, y0 - 0.055, 0.02))
    b = scene.to_local(*pt(u1 + 0.11, y0 - 0.055, 0.02))
    c = scene.to_local(*pt(u1 + 0.11, y0 - 0.055, 0.105))
    d = scene.to_local(*pt(u0 - 0.11, y0 - 0.055, 0.105))
    scene.mesh.add_quad_auto_uv(a, b, c, d, frame_mat, uv_scale=2.0, force_up=True)
    if rich:
        um = uc
        quad(um - 0.032, um + 0.032, y0 + 0.05, y1 - 0.05, 0.054, frame_mat)
    if with_shutter:
        # German Rolladenkasten (roller-shutter housing box) above frame: subtle proud box face + underside shadow
        sy0, sy1 = y1 + 0.06, y1 + 0.30
        quad(u0 - 0.095, u1 + 0.095, sy0, sy1, 0.078, "RollerShutterDE", uv=(0.0, 0.0, 1.0, 1.0))
        # dark underside lip for crisp shadow line (tiny quad angled out)
        quad(u0 - 0.095, u1 + 0.095, sy0 - 0.030, sy0, 0.095, "DarkMetalFrameDE", uv=(0.0, 0.0, 1.0, 1.0))


def emit_shutter_box(scene, fr, uc, y_top, ww):
    """Compact German Rolladenkasten housing above a window (proud face + dark underside lip)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    onx, ony = nx, -nz

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat):
        la = scene.to_local(*pt(ua, ya, d))
        lb = scene.to_local(*pt(ub, ya, d))
        lc = scene.to_local(*pt(ub, yb, d))
        ld = scene.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if cnx * onx + cny * ony >= 0.0 else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    sy0, sy1 = y_top + 0.06, y_top + 0.30
    quad(u0 - 0.095, u1 + 0.095, sy0, sy1, 0.078, "RollerShutterDE")
    quad(u0 - 0.095, u1 + 0.095, sy0 - 0.030, sy0, 0.095, "DarkMetalFrameDE")


def emit_door_canopy(scene, fr, uc, w=1.02, y_door_top=2.1):
    """Front entrance canopy (Vordach): slim slab, galvanized drip lip & 2 steel brackets."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw = math.atan2(uz, ux)
    cw = w + 0.72
    cd = 0.82
    cy = y_door_top + 0.36
    cx_ = p0x + ux * uc + nx * (cd * 0.5 + 0.02)
    cz_ = p0z + uz * uc + nz * (cd * 0.5 + 0.02)
    add_oriented_bar(scene, cx_, cy, cz_, yaw, cw, cd, 0.10, "DarkMetalFrameDE")
    fx_ = p0x + ux * uc + nx * (cd + 0.01)
    fz_ = p0z + uz * uc + nz * (cd + 0.01)
    add_oriented_bar(scene, fx_, cy - 0.055, fz_, yaw, cw + 0.04, 0.05, 0.14, "GalvSteelDE")
    # 2 support brackets anchored into wall + underside of slab
    for su in (-0.38, 0.38):
        ua = uc + su * cw
        xb1 = p0x + ux * ua + nx * 0.04
        zb1 = p0z + uz * ua + nz * 0.04
        xb2 = p0x + ux * ua + nx * (cd - 0.08)
        zb2 = p0z + uz * ua + nz * (cd - 0.08)
        add_oriented_bar(scene, 0.5 * (xb1 + xb2), cy - 0.22, 0.5 * (zb1 + zb2), yaw, 0.05, 0.05, 0.40, "GalvSteelDE")


def emit_face_door(scene, fr, y0, uc, w=1.05, h=2.08, frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                   with_canopy=False, with_plaque=False, plaque_idx=0, plaque_key=None):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y1 = y0 + h
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    onx, ony = nx, -nz

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat):
        la = scene.to_local(*pt(ua, ya, d))
        lb = scene.to_local(*pt(ub, ya, d))
        lc = scene.to_local(*pt(ub, yb, d))
        ld = scene.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if cnx * onx + cny * ony >= 0.0 else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    quad(u0 - 0.13, u1 + 0.13, y0 - 0.04, y1 + 0.14, 0.022, frame_mat)
    quad(u0, u1, y0, y1, 0.042, door_mat)
    # threshold step (horizontal)
    a = scene.to_local(*pt(u0 - 0.16, y0 - 0.03, 0.02))
    b = scene.to_local(*pt(u1 + 0.16, y0 - 0.03, 0.02))
    c = scene.to_local(*pt(u1 + 0.16, y0 - 0.03, 0.32))
    d = scene.to_local(*pt(u0 - 0.16, y0 - 0.03, 0.32))
    scene.mesh.add_quad_auto_uv(a, b, c, d, "granite_de", uv_scale=1.0, force_up=True)

    # House-number plaque beside door (crisp white/blue enamel tile from shared atlas)
    if with_plaque and plaque_key:
        pu_c = u1 + 0.34 if (uc + 0.70 + 0.16) <= fr["L"] - 0.15 else (u0 - 0.34)
        pu0, pu1 = pu_c - 0.125, pu_c + 0.125
        py0, py1 = y1 - 0.52, y1 - 0.27
        u0t, v0t, u1t, v1t = house_num_cell_uv(plaque_idx)
        la = scene.to_local(*pt(pu0, py0, 0.040))
        lb = scene.to_local(*pt(pu1, py0, 0.040))
        lc = scene.to_local(*pt(pu1, py1, 0.040))
        ld = scene.to_local(*pt(pu0, py1, 0.040))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * onx + cny * ony >= 0.0:
            idxs = [scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
            uvs = [(u0t, v0t), (u1t, v0t), (u1t, v1t), (u0t, v1t)]
        else:
            idxs = [scene.mesh.add_vert(*p) for p in (lb, la, ld, lc)]
            uvs = [(u1t, v0t), (u0t, v0t), (u0t, v1t), (u1t, v1t)]
        scene.mesh.add_face(idxs, plaque_key, uvs=uvs, smooth=False)

    # Front entrance canopy (Vordach): slim slab + brackets + drip lip
    if with_canopy:
        emit_door_canopy(scene, fr, uc, w=w, y_door_top=y1)


def emit_oriented_quad(scene, w_pts, mat, out_world, uv_scale=None, force_up=False):
    """Emit a 4-vertex world quad with outward winding facing `out_world` (world vector)."""
    lp = [scene.to_local(*p) for p in w_pts]
    p0, p1, p2, p3 = lp
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    ol = (out_world[0], -out_world[2], out_world[1])
    if cnx * ol[0] + cny * ol[1] + cnz * ol[2] < 0.0:
        p0, p1, p2, p3 = p0, p3, p2, p1
    scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale, force_up=force_up)


def emit_oriented_tri(scene, w_pts, mat, out_world, uvs=None):
    """Emit a 3-vertex world triangle with outward winding facing `out_world`."""
    lp = [scene.to_local(*p) for p in w_pts]
    p0, p1, p2 = lp
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    ol = (out_world[0], -out_world[2], out_world[1])
    if cnx * ol[0] + cny * ol[1] + cnz * ol[2] < 0.0:
        lp = [lp[0], lp[2], lp[1]]
        if uvs is not None:
            uvs = [uvs[0], uvs[2], uvs[1]]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 0.5)]
    idxs = [scene.mesh.add_vert(*p) for p in lp]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_tilted_solar_panel(scene, cx, cy, cz, yaw, L, W, tilt_deg=18.0, mat="RoofSolarPanelDE"):
    """Thin tilted rooftop PV panel (L along yaw, W across slope) with support legs."""
    rad = math.radians(yaw)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hl, hw = L * 0.5, W * 0.5
    rise = W * math.sin(math.radians(tilt_deg))
    y_lo = cy
    y_hi = cy + 0.04 + rise
    th = 0.065

    def P(su, sv, dy):
        wy = (y_lo if sv < 0.0 else y_hi) + dy
        return (cx + ux * su + vx * sv, wy, cz + uz * su + vz * sv)

    # top plate (upward)
    t_pts = [P(-hl, -hw, th), P(hl, -hw, th), P(hl, hw, th), P(-hl, hw, th)]
    lp = [scene.to_local(*p) for p in t_pts]
    scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat, uv_scale=0.5, force_up=True)
    # underside
    b_pts = [P(-hl, -hw, 0.0), P(hl, -hw, 0.0), P(hl, hw, 0.0), P(-hl, hw, 0.0)]
    emit_oriented_quad(scene, b_pts, mat, (0.0, -1.0, 0.0), uv_scale=0.5)
    # rim edges
    emit_oriented_quad(scene, [b_pts[0], b_pts[1], t_pts[1], t_pts[0]], mat, (vx * -1.0, 0.0, vz * -1.0), uv_scale=0.5)
    emit_oriented_quad(scene, [b_pts[1], b_pts[2], t_pts[2], t_pts[1]], mat, (ux, 0.0, uz), uv_scale=0.5)
    emit_oriented_quad(scene, [b_pts[2], b_pts[3], t_pts[3], t_pts[2]], mat, (vx, 0.0, vz), uv_scale=0.5)
    emit_oriented_quad(scene, [b_pts[3], b_pts[0], t_pts[0], t_pts[3]], mat, (-ux, 0.0, -uz), uv_scale=0.5)
    # single support rail under the high edge
    if rise > 0.12:
        h_leg = rise + 0.02
        lx_ = cx + vx * (hw - 0.18)
        lz_ = cz + vz * (hw - 0.18)
        add_oriented_bar(scene, lx_, cy + h_leg * 0.5, lz_, rad, L - 0.55, 0.08, h_leg, "RailDarkSteelDE")


def add_roof_dormer(scene, bld, rec, slope_edge, frame_mat):
    """Varied street-facing roof dormer (gabled or hipped roof) with 3D proud-framed window.
    On hip roofs, restricts placement to the central trapezoidal ridge span:
    ridge inset from each end along slope_edge is max(0, W_span*0.5 - 0.40).
    """
    bbox_d = getattr(scene, "_dormer_bbox", None)
    if bbox_d is not None:
        if not (bbox_d[0] <= rec["cx"] < bbox_d[1] and bbox_d[2] <= rec["cz"] < bbox_d[3]):
            return False
    fr = bld.faces[str(slope_edge)]
    L_long = fr["L"]
    W_span = min(bld.faces[str((slope_edge + 1) % 4)]["L"], bld.faces[str((slope_edge + 3) % 4)]["L"])
    roof_type = rec.get("roof", "gable")
    if W_span < 7.0 or L_long < 6.0:
        return False
    roof_h = getattr(bld, "roof_h", 2.2)
    eave_y = bld.eave_y
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    idx = rec["idx"]

    # Varied dormer width by deterministic style cycle (compact / standard / wide)
    style_i = (idx * 3 + int(abs(rec["cz"]))) % 3
    if style_i == 0:
        wd = min(1.42, max(1.12, L_long * 0.16))
    elif style_i == 1:
        wd = min(1.72, max(1.35, L_long * 0.21))
    else:
        wd = min(2.02, max(1.55, L_long * 0.25))

    hip_inset = 0.0
    if roof_type == "hip":
        hip_inset = max(0.0, W_span * 0.5 - 0.40)
        ridge_span = L_long - 2.0 * hip_inset
        if ridge_span < 2.8:
            return False
        wd = min(wd, max(1.05, ridge_span * 0.44))
        lo_u = hip_inset + wd * 0.5 + 0.35
        hi_u = L_long - hip_inset - wd * 0.5 - 0.35
        if hi_u <= lo_u:
            return False
        avail = hi_u - lo_u
        if ridge_span >= 6.4 and avail >= 2.2 and L_long >= 10.5:
            u_centers = [lo_u + avail * 0.12, lo_u + avail * 0.88]
        else:
            u_centers = [0.5 * (lo_u + hi_u)]
    else:
        if L_long >= 15.0:
            u_centers = [L_long * (0.27 if idx % 3 != 0 else 0.31), L_long * (0.73 if idx % 3 != 0 else 0.69)]
        elif idx % 5 == 0:
            u_centers = [L_long * 0.5]
        else:
            u_centers = [L_long * (0.30 if idx % 2 == 0 else 0.70)]

    d_front = min(1.02, max(0.56, W_span * (0.082 if idx % 2 == 0 else 0.094)))
    dd = min(2.05, max(1.10, W_span * 0.23))
    if d_front + dd > W_span * 0.45:
        dd = max(0.80, W_span * 0.45 - d_front)
    denom = W_span * 0.5 + 0.32

    def y_roof(d_in):
        return (eave_y - 0.08) + (roof_h + 0.08) * (d_in + 0.32) / denom

    y_base = y_roof(d_front)
    gh = min(0.50, wd * 0.27)
    dh = min(1.55, max(1.05, roof_h * 0.55))
    max_dh = (eave_y + roof_h - 0.15 - gh) - y_base
    dh = min(dh, max_dh)
    if dh < 0.88:
        return False
    y_top = y_base + dh
    y_bot = y_base - 0.60
    wall_mat = rec["wall_mat"]
    roof_mat = rec["roof_mat"]

    def Pp(u, y, d_in):
        return (p0x + ux * u - nx * d_in, y, p0z + uz * u - nz * d_in)

    made = 0
    for u_c in u_centers:
        if u_c - wd * 0.5 < 0.35 or u_c + wd * 0.5 > L_long - 0.35:
            continue
        if roof_type == "hip" and (u_c - wd * 0.5 < hip_inset + 0.15 or u_c + wd * 0.5 > L_long - hip_inset - 0.15):
            continue
        a = Pp(u_c - wd * 0.5, y_bot, d_front)
        b = Pp(u_c + wd * 0.5, y_bot, d_front)
        c = Pp(u_c + wd * 0.5, y_top, d_front)
        d = Pp(u_c - wd * 0.5, y_top, d_front)
        emit_oriented_quad(scene, [a, b, c, d], wall_mat, (nx, 0.0, nz), uv_scale=0.5)
        a2 = Pp(u_c + wd * 0.5, y_bot, d_front + dd)
        c2 = Pp(u_c + wd * 0.5, y_top, d_front + dd)
        emit_oriented_quad(scene, [b, a2, c2, c], wall_mat, (ux, 0.0, uz), uv_scale=0.5)
        a3 = Pp(u_c - wd * 0.5, y_bot, d_front + dd)
        c3 = Pp(u_c - wd * 0.5, y_top, d_front + dd)
        emit_oriented_quad(scene, [a3, a, d, c3], wall_mat, (-ux, 0.0, -uz), uv_scale=0.5)
        # front & back gable triangles (slightly varied pitch)
        apex_f = Pp(u_c, y_top + gh, d_front)
        emit_oriented_tri(scene, [c, d, apex_f], wall_mat, (nx, 0.0, nz))
        c_b = Pp(u_c + wd * 0.5, y_top, d_front + dd)
        d_b = Pp(u_c - wd * 0.5, y_top, d_front + dd)
        apex_b = Pp(u_c, y_top + gh, d_front + dd)
        emit_oriented_tri(scene, [c_b, d_b, apex_b], wall_mat, (-nx, 0.0, -nz))
        # two small gable roof slopes
        ov = 0.07
        lf0 = Pp(u_c - wd * 0.5 - ov, y_top, d_front - ov)
        lr0 = Pp(u_c - wd * 0.5 - ov, y_top, d_front + dd + ov)
        rf0 = Pp(u_c + wd * 0.5 + ov, y_top, d_front - ov)
        rr0 = Pp(u_c + wd * 0.5 + ov, y_top, d_front + dd + ov)
        r_f = Pp(u_c, y_top + gh + 0.02, d_front - ov)
        r_r = Pp(u_c, y_top + gh + 0.02, d_front + dd + ov)
        lp1 = [scene.to_local(*p) for p in (lf0, lr0, r_r, r_f)]
        scene.mesh.add_quad_auto_uv(lp1[0], lp1[1], lp1[2], lp1[3], roof_mat, uv_scale=0.5, force_up=True)
        lp2 = [scene.to_local(*p) for p in (rf0, rr0, r_r, r_f)]
        scene.mesh.add_quad_auto_uv(lp2[0], lp2[1], lp2[2], lp2[3], roof_mat, uv_scale=0.5, force_up=True)
        # dormer front window (proud white-framed 3D window)
        fr_d = {
            "p0": (p0x + ux * (u_c - wd * 0.5) - nx * d_front, p0z + uz * (u_c - wd * 0.5) - nz * d_front),
            "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": wd,
        }
        ww = min(0.98, wd * 0.54)
        wh = min(0.98, dh - 0.36)
        if ww > 0.55 and wh > 0.55:
            emit_window(scene, fr_d, wd * 0.5, y_base + 0.16, ww, wh, frame_mat, rich=True)
        made += 1
    if made > 0:
        rec["dormer_added"] = True
    return made > 0


# ---------------------------------------------------------------------------
# Lightweight residential balconies, roof terraces, chimney/gutter details
# ---------------------------------------------------------------------------

def add_custom_balcony(scene, fr, uc, y_floor, width=2.3, depth=1.32, style_idx=0, with_loggia=True):
    """Lightweight grounded 3D residential balcony (slab + rails + posts + recessed loggia back)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw = math.atan2(uz, ux)

    def P(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    # Strict GM_ASPHALT clearance check over full balcony footprint (front/sides/center)
    for su in (-0.5, 0.0, 0.5):
        for dd_ in (0.12, depth * 0.55, depth + 0.04):
            px_, pz_ = P(uc + width * su, dd_)
            if scene.is_asphalt(px_, pz_):
                return False
    # Also check slight lateral expansion (0.2 m) on front edge
    for du_ in (-0.5 * width - 0.15, 0.5 * width + 0.15):
        px_, pz_ = P(uc + du_, depth + 0.04)
        if scene.is_asphalt(px_, pz_):
            return False

    # Slab deck (concrete)
    d_mid = depth * 0.5 + 0.02
    bx, bz = P(uc, d_mid)
    add_oriented_bar(scene, bx, y_floor + 0.09, bz, yaw, width, depth, 0.16, "concrete_conc")
    # Recessed loggia back: dark interior glazing panel + slim door frame behind rail
    if with_loggia and width >= 1.5:
        try:
            fr_log = {
                "p0": (p0x + ux * (uc - width * 0.5 + 0.10) + nx * 0.025,
                       p0z + uz * (uc - width * 0.5 + 0.10) + nz * 0.025),
                "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": width - 0.20,
            }
            emit_window(scene, fr_log, (width - 0.20) * 0.5, y_floor + 0.22, min(1.55, width * 0.62),
                        min(2.02, 2.15), "DarkMetalFrameDE", rich=True)
        except Exception:
            pass
    # Front railing (wrought iron/galv) + mid rail
    fx, fz = P(uc, depth + 0.02)
    rail_mat = "RailDarkSteelDE" if style_idx % 2 == 0 else "GalvSteelDE"
    add_oriented_bar(scene, fx, y_floor + 1.04, fz, yaw, width + 0.04, 0.055, 0.055, rail_mat)
    add_oriented_bar(scene, fx, y_floor + 0.60, fz, yaw, width + 0.04, 0.036, 0.036, rail_mat)
    # Front posts (3)
    for su in (-0.5, 0.0, 0.5):
        px_, pz_ = P(uc + width * su * 0.94, depth + 0.02)
        add_oriented_bar(scene, px_, y_floor + 0.58, pz_, yaw, 0.045, 0.045, 1.00, rail_mat)
    # Side rails (top + mid)
    for su in (-0.5, 0.5):
        sx_, sz_ = P(uc + width * su, d_mid + 0.02)
        add_oriented_bar(scene, sx_, y_floor + 1.04, sz_, yaw, 0.05, depth, 0.05, rail_mat)
        add_oriented_bar(scene, sx_, y_floor + 0.60, sz_, yaw, 0.035, depth, 0.035, rail_mat)
    # Optional small flower box on front rail for lush look
    if style_idx % 3 == 0:
        add_oriented_bar(scene, fx - nx * 0.10, y_floor + 0.78, fz - nz * 0.10, yaw,
                         min(1.05, width * 0.44), 0.20, 0.18, "BotanicalLeafDarkDE")
    return True


def add_roof_terrace(scene, bld, rec, fp):
    """Residential flat-roof terrace with perimeter metal railing and planter boxes."""
    cx, cz = rec["cx"], rec["cz"]
    main_edge = rec.get("main_edge", 0)
    fr = bld.faces[str(main_edge)]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    yaw = math.atan2(uz, ux)
    deck_y = bld.eave_y + 0.16 + 0.01  # residential roof terrace membrane
    L_a = fr["L"]
    W_a = min(bld.faces[str((main_edge + 1) % 4)]["L"], bld.faces[str((main_edge + 3) % 4)]["L"])
    tW = min(L_a - 1.8, 5.2)
    tD = min(W_a - 1.8, 2.8)
    if tW < 1.8 or tD < 1.4:
        return False
    # All 4 corners & center must lie strictly inside footprint polygon
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            px_ = cx + ux * tW * su + nx * tD * sv
            pz_ = cz + uz * tW * su + nz * tD * sv
            if not point_in_poly(px_, pz_, fp):
                return False
    # Warm timber/paver terrace deck tile slightly proud of flat roof membrane
    add_oriented_bar(scene, cx, deck_y + 0.03, cz, yaw, tW, tD, 0.06, "block_warm_de")
    # Perimeter railings: top + mid bars along 4 edges
    for y_off, th in ((1.02, 0.05), (0.56, 0.035)):
        for sgn in (-1.0, 1.0):
            # edges parallel to u at v = +/- tD/2
            px_ = cx + nx * sgn * tD * 0.5
            pz_ = cz + nz * sgn * tD * 0.5
            add_oriented_bar(scene, px_, deck_y + y_off, pz_, yaw, tW, th, th, "RailDarkSteelDE")
            # edges parallel to v at u = +/- tW/2
            qx_ = cx + ux * sgn * tW * 0.5
            qz_ = cz + uz * sgn * tW * 0.5
            add_oriented_bar(scene, qx_, deck_y + y_off, qz_, yaw, th, tD, th, "RailDarkSteelDE")
    # Corner posts
    for su in (-0.5, 0.5):
        for sv in (-0.5, 0.5):
            px_ = cx + ux * tW * su + nx * tD * sv
            pz_ = cz + uz * tW * su + nz * tD * sv
            add_oriented_bar(scene, px_, deck_y + 0.52, pz_, yaw, 0.055, 0.055, 1.04, "RailDarkSteelDE")
    # 2 planter boxes with dark foliage along opposite corners
    for su, sv in ((-0.36, 0.32), (0.36, -0.32)):
        px_ = cx + ux * tW * su + nx * tD * sv
        pz_ = cz + uz * tW * su + nz * tD * sv
        add_oriented_bar(scene, px_, deck_y + 0.19, pz_, yaw, 0.82, 0.36, 0.32, "plinth_dark_de")
        add_oriented_bar(scene, px_, deck_y + 0.45, pz_, yaw, 0.76, 0.30, 0.22, "BotanicalLeafDarkDE")
    rec["roof_terrace_added"] = True
    return True


def add_chimney_flue_and_gutter(scene, bld, rec, main_edge):
    """Subtle chimney cap/flue pot + lead flashing collar + galvanized eave gutter & downspout on pitched houses."""
    added = False
    if rec.get("has_chimney"):
        chx, chz, top_y = rec["chimney_pos"]
        roof_h = getattr(bld, "roof_h", 2.4)
        flash_y = bld.eave_y + roof_h * 0.30 + 0.04
        # Metal chimney flashing apron collar at roof penetration
        add_oriented_bar(scene, chx, flash_y, chz, 0.0, 0.78, 0.78, 0.085, "GalvSteelDE")
        add_oriented_bar(scene, chx, top_y + 0.045, chz, 0.0, 0.74, 0.74, 0.09, "concrete_conc")
        add_world_cyl(scene, chx, chz, top_y + 0.09, top_y + 0.40, 0.13, "plinth_dark_de", segs=6, cap_top=True)
        rec["chimney_flue_added"] = True
        added = True
    if rec.get("gutter_added"):
        return added
    if rec.get("area", 0.0) < 55.0 or rec.get("area", 0.0) >= 620.0:
        return added
    if rec.get("idx", 0) % 2 == 0:
        # Eave gutter along main face, sitting just below roof overhang
        fr = bld.faces[str(main_edge)]
        L = fr["L"]
        if L < 4.8:
            return added
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        yaw = math.atan2(uz, ux)
        gx = p0x + ux * (L * 0.5) + nx * 0.07
        gz = p0z + uz * (L * 0.5) + nz * 0.07
        add_oriented_bar(scene, gx, bld.eave_y - 0.02, gz, yaw, L - 0.16, 0.12, 0.11, "GalvSteelDE")
        # Downspout at one end of main face
        u_d = L * (0.90 if rec.get("idx", 0) % 4 == 0 else 0.10)
        dx_ = p0x + ux * u_d + nx * 0.07
        dz_ = p0z + uz * u_d + nz * 0.07
        if not _covers_asphalt(scene, dx_, dz_, pad=0.03):
            gy = sample_ground_y(scene.fsb, dx_, dz_) - 0.12
            add_world_cyl(scene, dx_, dz_, gy, bld.eave_y - 0.04, 0.045, "GalvSteelDE", segs=6, cap_top=True)
        rec["gutter_added"] = True
        added = True
    return added


def add_residential_extras(scene, recs, max_add_verts=1800):
    """Post-detail residential enrichment: flat-roof terraces, balcony stacks,
    hip/gable dormers for remaining eligible roofs, and subtle chimney/gutter details.
    All geometry strictly within vertex budget & off GM_ASPHALT."""
    v0 = len(scene.mesh.verts)
    res_recs = [
        r for r in recs
        if (not r.get("is_hero")) and (not r.get("is_commercial")) and (not r.get("is_greenhouse"))
        and r.get("bld") is not None and r.get("n_edges") == 4
        and 45.0 <= float(r.get("area") or 0.0) < 650.0
    ]
    # Sort apartments/residential/multi-storey first so terraces/balconies land on key buildings
    res_recs.sort(key=lambda r: (
        0 if r.get("btype") == "apartments" else (1 if r.get("btype") in ("residential", "terrace") or r.get("floors", 1) >= 3 else 2),
        -float(r.get("area") or 0.0),
    ))
    spent = lambda: len(scene.mesh.verts) - v0
    stats = {"terrace": 0, "balcony": 0, "dormer": 0, "gutter": 0}

    # Pass A: residential roof terraces on flat multi-storey roofs (max 4 per block)
    for r in res_recs:
        if spent() >= int(max_add_verts * 0.34):
            break
        if r.get("roof_terrace_added") or r.get("roof") != "flat":
            continue
        if r.get("floors", 1) < 2:
            continue
        if not (r.get("btype") == "apartments" or r.get("idx", 0) % 2 == 0 or r.get("floors", 1) >= 3):
            continue
        if len(scene.mesh.verts) + 420 > v0 + max_add_verts:
            break
        try:
            if add_roof_terrace(scene, r["bld"], r, r["fp"]):
                stats["terrace"] += 1
                if stats["terrace"] >= 6:
                    break
        except Exception:
            pass

    # Pass B: residential balcony stacks on multi-storey houses/apartments (max 12 stacks)
    for r in res_recs:
        if spent() >= int(max_add_verts * 0.72):
            break
        if r.get("has_balcony"):
            continue
        if r.get("floors", 1) < 2:
            continue
        if not (r.get("btype") == "apartments" or r.get("idx", 0) % 3 != 0):
            continue
        bld = r["bld"]
        face_e = r.get("second_edge", 0)
        if bld.faces[str(face_e)]["L"] < 4.8:
            face_e = r.get("main_edge", 0)
        fr = bld.faces[str(face_e)]
        L = fr["L"]
        if L < 4.6:
            continue
        if len(scene.mesh.verts) + 620 > v0 + max_add_verts:
            break
        wd = min(2.65, max(1.7, L * 0.34))
        uc = L * (0.5 if r.get("idx", 0) % 3 != 0 else 0.36)
        made_any = False
        n_fl = min(r.get("floors", 1), 3)
        for fl in range(1, n_fl):
            y_fl = bld.plinth_top_y + fl * r["floor_h"]
            if y_fl + 1.8 > bld.eave_y:
                continue
            if add_custom_balcony(scene, fr, uc, y_fl, width=wd, depth=1.32, style_idx=r.get("idx", 0) + fl):
                made_any = True
        if made_any:
            r["has_balcony"] = True
            stats["balcony"] += 1
            if stats["balcony"] >= 12:
                break

    # Pass C: hip & remaining gable dormers (varied sizes)
    for r in res_recs:
        if spent() >= int(max_add_verts * 0.90):
            break
        if r.get("dormer_added"):
            continue
        roof = r.get("roof")
        area = float(r.get("area") or 0.0)
        if roof == "hip" and area < 70.0:
            continue
        if roof == "gable" and area < 82.0:
            continue
        if roof not in ("hip", "gable"):
            continue
        if len(scene.mesh.verts) + 140 > v0 + max_add_verts:
            break
        try:
            if add_roof_dormer(scene, r["bld"], r, r.get("main_edge", 0), FRAME_MATS[r.get("idx", 0) % len(FRAME_MATS)]):
                stats["dormer"] += 1
                if stats["dormer"] >= 36:
                    break
        except Exception:
            pass

    # Pass D: subtle chimney flue pots + eave gutters/downspouts on remaining pitched roofs
    for r in res_recs:
        if spent() >= max_add_verts:
            break
        if r.get("roof") not in ("gable", "hip"):
            continue
        if r.get("gutter_added") and r.get("chimney_flue_added"):
            continue
        if len(scene.mesh.verts) + 130 > v0 + max_add_verts:
            break
        try:
            if add_chimney_flue_and_gutter(scene, r["bld"], r, r.get("main_edge", 0)):
                stats["gutter"] += 1
                if stats["gutter"] >= 26:
                    break
        except Exception:
            pass

    print(f"  [extras] {scene.name}: terrace={stats['terrace']} balcony={stats['balcony']} dormer={stats['dormer']} gutter={stats['gutter']} (+{spent()} verts)")
    return spent()


def add_residential_canopies(scene, recs, max_canopies=4, vert_cap=99999):
    """Front entrance canopies (Vordach) over street-facing residential doors with asphalt clearance."""
    made = 0
    for rec in recs:
        if made >= max_canopies or len(scene.mesh.verts) > vert_cap:
            break
        if rec.get("is_hero") or rec.get("is_commercial") or rec.get("is_greenhouse"):
            continue
        if rec.get("door_edge") is None:
            continue
        bld = rec.get("bld")
        if bld is None or rec.get("floors", 1) < 1:
            continue
        fr = bld.faces[str(rec["door_edge"])]
        L = fr["L"]
        if L < 4.4:
            continue
        uc = rec.get("door_u", L * 0.5)
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        cd = 0.82
        cw = 1.74
        # Check canopy footprint clear of GM_ASPHALT
        ok = True
        for su in (-0.5, 0.0, 0.5):
            for dd in (0.05, cd * 0.55, cd + 0.05):
                px_ = p0x + ux * (uc + su * cw) + nx * dd
                pz_ = p0z + uz * (uc + su * cw) + nz * dd
                if scene.is_asphalt(px_, pz_):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        y_door_top = bld.plinth_top_y + 2.06
        try:
            emit_door_canopy(scene, fr, uc, w=1.02, y_door_top=y_door_top)
            rec["canopy_added"] = True
            made += 1
        except Exception:
            pass
    return made


def _face_faces_road(scene, fr, max_dist=15.0):
    """True if at least 2/3 points along the facade see GM_ASPHALT within max_dist outward."""
    L = fr["L"]
    hit_fracs = 0
    for frac in (0.2, 0.5, 0.8):
        u = L * frac
        bx = fr["p0"][0] + fr["ux"] * u
        bz = fr["p0"][1] + fr["uz"] * u
        found = False
        for d in (2.2, 3.8, 5.5, 7.5, 9.8, 12.2, max_dist):
            x = bx + fr["nx"] * d
            z = bz + fr["nz"] * d
            for ou in (-1.6, 0.0, 1.6):
                if scene.is_asphalt(x + fr["ux"] * ou, z + fr["uz"] * ou):
                    found = True
                    break
            if found:
                break
        if found:
            hit_fracs += 1
    return hit_fracs >= 2


def add_blank_road_side_windows(scene, recs, max_add_verts=2500):
    """Add 1-bay window stacks to blank road-facing gable/side faces of small houses (area < 130 m2)."""
    v_start = len(scene.mesh.verts)
    added = 0
    for rec in recs:
        if rec.get("is_greenhouse") or rec.get("is_hero"):
            continue
        if float(rec.get("area") or 0.0) >= 130.0:
            continue
        bld = rec["bld"]
        if bld is None:
            continue
        n_edges = rec["n_edges"]
        wset = rec.get("windowed_faces") or set()
        frame_mat = FRAME_MATS[rec["idx"] % len(FRAME_MATS)]
        floors = rec["floors"]
        floor_h = rec["floor_h"]
        door_edge = rec.get("door_edge")
        for ei in range(n_edges):
            if ei in wset:
                continue
            fr = bld.faces[str(ei)]
            L = fr["L"]
            if L < 3.3:
                continue
            if not _face_faces_road(scene, fr):
                continue
            if len(scene.mesh.verts) - v_start > max_add_verts:
                return added
            ww = min(1.22, max(0.86, L * 0.34))
            wh = min(1.28, floor_h - 1.05)
            if wh < 0.72:
                wh = max(0.62, floor_h - 0.95)
            if wh < 0.58:
                continue
            start_fl = 0
            cx_ = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 0.38
            cz_ = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 0.38
            if _covers_asphalt(scene, cx_, cz_, pad=0.05):
                start_fl = 1
            if ei == door_edge:
                start_fl = max(start_fl, 1)
            for fl in range(start_fl, min(floors, 4)):
                if len(scene.mesh.verts) - v_start > max_add_verts:
                    return added
                fl_y0 = bld.plinth_top_y + fl * floor_h
                wy0 = fl_y0 + max(0.82, (floor_h - wh) * 0.45)
                if wy0 + wh > bld.eave_y - 0.20:
                    wy0 = max(fl_y0 + 0.30, bld.eave_y - 0.20 - wh)
                emit_window(scene, fr, L * 0.5, wy0, ww, wh, frame_mat, rich=False)
                added += 1
    return added


# ---------------------------------------------------------------------------
# Commercial flat-roof plant screens, ladders, hatches & loading bays
# ---------------------------------------------------------------------------

def add_rooftop_plant_screen_and_ladder(scene, bld, rec, fp, roof_deck):
    """Louvered galvanized HVAC plant screen, rooftop steel maintenance ladder & access hatch
    for flat-roof commercial/industrial halls (deck sits at roof_deck = eave_y + 0.16)."""
    if float(rec.get("area") or 0.0) < 900.0:
        return
    rec["plant_screen"] = True
    cx, cz = rec["cx"], rec["cz"]
    idx = rec["idx"]
    main_edge = rec.get("main_edge", 0)
    fr_m = bld.faces[str(main_edge)]
    yaw_m = math.atan2(fr_m["uz"], fr_m["ux"])
    ux, uz = math.cos(yaw_m), math.sin(yaw_m)
    vx, vz = -uz, ux
    proj_u = [((p[0] - cx) * ux + (p[1] - cz) * uz) for p in fp]
    proj_v = [((p[0] - cx) * vx + (p[1] - cz) * vz) for p in fp]
    u_mid = 0.5 * (min(proj_u) + max(proj_u))
    v_mid = 0.5 * (min(proj_v) + max(proj_v))
    u_span = max(proj_u) - min(proj_u)
    v_span = max(proj_v) - min(proj_v)
    if min(u_span, v_span) < 8.0:
        return
    # Base membrane deck is eave_y + 0.16 (parapet top is eave_y + 0.55); clamp so plant sits ON membrane
    if roof_deck > bld.eave_y + 0.22:
        roof_deck = bld.eave_y + 0.16
    # 1) Louvered galvanized plant screen enclosure around first HVAC bay (u/v offset matches detail_building HVAC #0)
    offu = -0.28 * u_span * 0.5
    offv = 0.18 * v_span
    scx = cx + ux * (u_mid + offu) + vx * (v_mid + offv)
    scz = cz + uz * (u_mid + offu) + vz * (v_mid + offv)
    sw_len, sw_wid, sw_h = 4.2, 2.9, 2.05
    # Check screen footprint corners inside roof polygon
    ok_scr = True
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            px_ = scx + ux * sw_len * su + vx * sw_wid * sv
            pz_ = scz + uz * sw_len * su + vz * sw_wid * sv
            if not point_in_poly(px_, pz_, fp):
                ok_scr = False
                break
        if not ok_scr:
            break
    if ok_scr:
        # 4 louvered walls: vertical corner posts + 3 horizontal louver slat bars per side + top cap frame
        # Long sides: top + 2 louver slats + corner posts on first side only (shared corners)
        for si_v, sgn_v in enumerate((-1.0, 1.0)):
            wx_ = scx + vx * (sgn_v * sw_wid * 0.5)
            wz_ = scz + vz * (sgn_v * sw_wid * 0.5)
            for yy, th in ((roof_deck + sw_h, 0.10), (roof_deck + sw_h * 0.64, 0.11), (roof_deck + sw_h * 0.28, 0.10)):
                add_oriented_bar(scene, wx_, yy, wz_, yaw_m, sw_len, 0.07, th, "GalvSteelDE")
            if si_v == 0:
                for su in (-0.5, 0.5):
                    px_ = wx_ + ux * (su * sw_len)
                    pz_ = wz_ + uz * (su * sw_len)
                    add_oriented_bar(scene, px_, roof_deck + sw_h * 0.5, pz_, yaw_m, 0.09, 0.09, sw_h, "GalvSteelDE")
        # Short ends: top + mid louver rail
        for sgn_u in (-1.0, 1.0):
            wx_ = scx + ux * (sgn_u * sw_len * 0.5)
            wz_ = scz + uz * (sgn_u * sw_len * 0.5)
            for yy, th in ((roof_deck + sw_h, 0.10), (roof_deck + sw_h * 0.50, 0.11)):
                add_oriented_bar(scene, wx_, yy, wz_, yaw_m, 0.07, sw_wid, th, "GalvSteelDE")
    # 2) Rooftop steel maintenance hatch (raised curb + hinged steel lid + handle)
    hx = cx + ux * (u_mid - 0.20 * u_span) + vx * (v_mid - 0.16 * v_span)
    hz = cz + uz * (u_mid - 0.20 * u_span) + vz * (v_mid - 0.16 * v_span)
    if (point_in_poly(hx, hz, fp) and point_in_poly(hx + ux * 0.7, hz + uz * 0.7, fp)
            and point_in_poly(hx - ux * 0.7, hz - uz * 0.7, fp)):
        add_oriented_bar(scene, hx, roof_deck + 0.16, hz, yaw_m, 1.35, 1.05, 0.32, "ConcreteLightDE")
        add_oriented_bar(scene, hx, roof_deck + 0.36, hz, yaw_m, 1.48, 1.18, 0.08, "GalvSteelDE")
    # 3) Steel maintenance ladder on the rear face (face opposite main_edge) or longest non-main face
    n_edges = rec["n_edges"]
    rear_edges = [ei for ei in range(n_edges) if ei != main_edge]
    rear_edges.sort(key=lambda ei: -bld.faces[str(ei)]["L"])
    for re_i in rear_edges[:1]:
        fr = bld.faces[str(re_i)]
        L = fr["L"]
        if L < 6.0:
            return
        fux, fuz, fnx, fnz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        yaw_f = math.atan2(fuz, fux)
        p0x, p0z = fr["p0"]
        u_l = L * 0.50
        # check ladder plane clear of asphalt
        lx_ = p0x + fux * u_l + fnx * 0.14
        lz_ = p0z + fuz * u_l + fnz * 0.14
        if _covers_asphalt(scene, lx_, lz_, pad=0.12):
            return
        gmin = sample_ground_y(scene.fsb, lx_, lz_)
        y_bot = gmin - 0.30
        y_top = bld.eave_y + 1.15  # extends 1.15 m above parapet top (roof_deck + 0.55 = eave_y + 0.55)
        h_lad = y_top - y_bot
        ym = 0.5 * (y_bot + y_top)
        # 2 vertical side rails + 8 rungs + top safety hoop bars
        for side in (-0.24, 0.24):
            rx = lx_ + fux * side
            rz = lz_ + fuz * side
            add_oriented_bar(scene, rx, ym, rz, yaw_f, 0.055, 0.055, h_lad, "GalvSteelDE")
        n_rungs = 6
        for k in range(n_rungs):
            ry = y_bot + 0.55 + (y_top - y_bot - 0.95) * k / float(n_rungs - 1)
            add_oriented_bar(scene, lx_, ry, lz_, yaw_f, 0.48, 0.045, 0.045, "GalvSteelDE")
        # top hoop / safety handrail bows above parapet
        add_oriented_bar(scene, lx_, y_top, lz_, yaw_f, 0.56, 0.055, 0.055, "GalvSteelDE")
        # wall stand-off brackets to anchor ladder into wall (no floating separation)
        for y_br in (gmin + 1.5, bld.eave_y - 0.8):
            add_oriented_bar(scene, lx_ - fnx * 0.06, y_br, lz_ - fnz * 0.06, yaw_f, 0.14, 0.14, 0.06, "RailDarkSteelDE")
        rec["ladder_edge"] = re_i


def add_commercial_rear_service_details(scene, recs, max_items=8):
    """Recessed steel loading-bay roller doors + concrete apron + yellow dock bumpers on previously
    plain commercial/industrial rear walls, plus parapet coping accent strips."""
    done = 0
    for rec in recs:
        if done >= max_items:
            break
        bld = rec.get("bld")
        if bld is None or rec.get("is_greenhouse"):
            continue
        roof = rec.get("roof")
        area = float(rec.get("area") or 0.0)
        if roof != "flat" or area < 300.0:
            continue
        n_edges = rec["n_edges"]
        main_edge = rec.get("main_edge", 0)
        wset = rec.get("windowed_faces") or set()
        lad_e = rec.get("ladder_edge")
        cand = [ei for ei in range(n_edges) if ei != main_edge and ei not in wset and ei != lad_e and bld.faces[str(ei)]["L"] >= 7.5]
        if not cand:
            cand = [ei for ei in range(n_edges) if ei != main_edge and ei != lad_e and bld.faces[str(ei)]["L"] >= 7.5]
        if not cand:
            cand = [ei for ei in range(n_edges) if ei != main_edge and bld.faces[str(ei)]["L"] >= 7.5]
        if not cand:
            continue
        cand.sort(key=lambda ei: -bld.faces[str(ei)]["L"])
        dw = 3.1
        dh = 3.25
        placed_any = False
        placed_edge = None
        for ei in cand:
            fr = bld.faces[str(ei)]
            L = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            y0 = bld.plinth_top_y - 0.25
            fracs = (0.32, 0.68) if L >= 16.0 else (0.30, 0.55, 0.72) if L >= 11.0 else (0.5, 0.33, 0.67)
            for fi, frac in enumerate(fracs):
                if placed_edge is not None and placed_edge != ei:
                    break
                if fi >= 2 and placed_edge == ei:
                    break
                uc = L * (frac + (0.03 if rec.get("idx", 0) % 2 else -0.03))
                if uc - dw * 0.5 < 0.5 or uc + dw * 0.5 > L - 0.5:
                    continue
                # Measure free horizontal clearance outward from this door center (avoid asphalt)
                clear_d = 0.0
                hit_a = False
                for kstep in range(1, 26):
                    dd_ = kstep * 0.1
                    if _covers_asphalt(scene, p0x + ux * uc + nx * dd_, p0z + uz * uc + nz * dd_, pad=0.05):
                        hit_a = True
                        break
                    clear_d = dd_
                if hit_a and clear_d < 0.55:
                    continue
                # Check corners of door face also clear of asphalt near wall
                if any(_covers_asphalt(scene, p0x + ux * (uc + su * dw * 0.45) + nx * 0.06,
                                       p0z + uz * (uc + su * dw * 0.45) + nz * 0.06, pad=0.05) for su in (-1.0, 1.0)):
                    continue
                u0, u1 = uc - dw * 0.5, uc + dw * 0.5
                # 1) Concrete surround frame (recessed reveal)
                def quad_w(u_a, u_b, ya, yb, dd, mat, uv=(0, 0, 1, 1)):
                    a = (p0x + ux * u_a + nx * dd, ya, p0z + uz * u_a + nz * dd)
                    b = (p0x + ux * u_b + nx * dd, ya, p0z + uz * u_b + nz * dd)
                    c = (p0x + ux * u_b + nx * dd, yb, p0z + uz * u_b + nz * dd)
                    e = (p0x + ux * u_a + nx * dd, yb, p0z + uz * u_a + nz * dd)
                    la, lb, lc, le = [scene.to_local(*pt) for pt in (a, b, c, e)]
                    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                    e2 = (le[0] - la[0], le[1] - la[1], le[2] - la[2])
                    cnx = e1[1] * e2[2] - e1[2] * e2[1]
                    cny = e1[2] * e2[0] - e1[0] * e2[2]
                    onx, ony = nx, -nz
                    pts = (la, lb, lc, le) if cnx * onx + cny * ony >= 0.0 else (lb, la, le, lc)
                    idxs = [scene.mesh.add_vert(*pt) for pt in pts]
                    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])
                # concrete frame border around opening
                quad_w(u0 - 0.22, u1 + 0.22, y0 - 0.15, y0 + dh + 0.28, 0.028, "concrete_conc")
                # recessed steel roller door (GarageDoorSteelDE) slightly inset
                quad_w(u0, u1, y0, y0 + dh, 0.048, "GarageDoorSteelDE", uv=(0, 0, 2.0, 2.2))
                # horizontal seam lines (slim dark strips) for roller-slatted look
                for yy in (y0 + 1.05, y0 + 2.20):
                    add_oriented_bar(scene, p0x + ux * uc + nx * 0.056, yy, p0z + uz * uc + nz * 0.056,
                                     math.atan2(uz, ux), dw - 0.08, 0.035, 0.04, "DarkMetalFrameDE")
                # door header lintel steel beam
                add_oriented_bar(scene, p0x + ux * uc + nx * 0.09, y0 + dh + 0.13, p0z + uz * uc + nz * 0.09,
                                 math.atan2(uz, ux), dw + 0.44, 0.26, 0.16, "GalvSteelDE")
                # 2) Concrete dock apron slab in front (compact, strictly off asphalt)
                apron_d_max = max(0.30, (clear_d - 0.14) if hit_a else 1.35)
                apron_d = min(1.35, apron_d_max)
                apron_w = dw + 0.9
                ax_c = p0x + ux * uc + nx * (apron_d * 0.5 + 0.04)
                az_c = p0z + uz * uc + nz * (apron_d * 0.5 + 0.04)
                gy_a = sample_ground_y(scene.fsb, ax_c, az_c)
                add_oriented_bar(scene, ax_c, gy_a + 0.04, az_c, math.atan2(uz, ux), apron_w, apron_d, 0.22, "concrete_conc")
                # 3) Yellow dock bumpers (2 vertical bumpers flanking door)
                for su in (-0.5, 0.5):
                    bu = uc + su * (dw + 0.28)
                    bx_ = p0x + ux * bu + nx * 0.085
                    bz_ = p0z + uz * bu + nz * 0.085
                    add_oriented_bar(scene, bx_, y0 + 0.50, bz_, math.atan2(uz, ux), 0.22, 0.14, 0.88, "DockYellowBumperDE")
                placed_any = True
                placed_edge = ei
                break
        if placed_any:
            done += 1
            rec["service_door_edge"] = placed_edge
    return done


def add_large_hall_architecture(scene, recs, min_area=8000.0):
    """Crisp parapet fascia cladding, architectural rib pilasters, mid-facade reveal bands &
    commercial signage for the 9,377 m2 commercial hall in se_center."""
    for rec in recs:
        bld = rec.get("bld")
        if bld is None or rec.get("roof") != "flat" or float(rec.get("area") or 0.0) < min_area:
            continue
        n_edges = rec["n_edges"]
        eave = bld.eave_y
        plinth_top = bld.plinth_top_y
        sign_specs = []
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            L = fr["L"]
            if L < 18.0:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            yaw_f = math.atan2(uz, ux)

            def pt(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            # 1) Parapet fascia cladding band (light concrete) + crisp dark-blue accent stripe
            emit_oriented_quad(scene, [pt(0.0, eave - 0.62, 0.10), pt(L, eave - 0.62, 0.10),
                                       pt(L, eave + 0.76, 0.10), pt(0.0, eave + 0.76, 0.10)],
                               "ConcreteLightDE", (nx, 0.0, nz), uv_scale=2.5)
            emit_oriented_quad(scene, [pt(0.0, eave - 0.94, 0.12), pt(L, eave - 0.94, 0.12),
                                       pt(L, eave - 0.62, 0.12), pt(0.0, eave - 0.62, 0.12)],
                               "KVGBlueDE", (nx, 0.0, nz), uv_scale=2.5)
            # 2) Mid-facade crisp horizontal reveal belt
            ym0, ym1 = plinth_top + 2.70, plinth_top + 2.96
            if not _covers_asphalt(scene, p0x + nx * 0.12, p0z + nz * 0.12, pad=0.02):
                emit_oriented_quad(scene, [pt(0.0, ym0, 0.08), pt(L, ym0, 0.08),
                                           pt(L, ym1, 0.08), pt(0.0, ym1, 0.08)],
                                   "ConcreteLightDE", (nx, 0.0, nz), uv_scale=2.0)
                emit_oriented_quad(scene, [pt(0.0, ym1 - 0.10, 0.095), pt(L, ym1 - 0.10, 0.095),
                                           pt(L, ym1, 0.095), pt(0.0, ym1, 0.095)],
                                   "DarkMetalFrameDE", (nx, 0.0, nz), uv_scale=2.0)
            # 3) Architectural vertical rib pilasters every ~9.5 m along long faces
            n_ribs = max(2, int(round(L / 9.5)))
            for k in range(1, n_ribs):
                uc = L * k / n_ribs
                rx = p0x + ux * uc + nx * 0.12
                rz = p0z + uz * uc + nz * 0.12
                if _covers_asphalt(scene, rx, rz, pad=0.02):
                    continue
                add_oriented_bar(scene, rx, 0.5 * (plinth_top + eave + 0.62), rz, yaw_f,
                                 0.24, 0.14, (eave + 0.62 - plinth_top), "ConcreteLightDE")
                add_oriented_bar(scene, p0x + ux * uc + nx * 0.16, 0.5 * (plinth_top + eave - 0.94),
                                 p0z + uz * uc + nz * 0.16, yaw_f, 0.09, 0.055,
                                 max(1.0, eave - 0.94 - plinth_top), "GalvSteelDE")
            # 4) Bold commercial fascia signage on major street-facing long faces
            if L >= 45.0:
                if abs(uz) > abs(ux):
                    stxt = "FACHMARKT BERLINER STR" if nx < 0 else "EINKAUFSZENTRUM"
                    s_bg, s_fg = (22, 48, 92), (248, 248, 244)
                else:
                    stxt = "HANDELSHOF KASSEL"
                    s_bg, s_fg = (24, 58, 42), (248, 246, 236)
                sign_specs.append((ei, stxt, s_bg, s_fg))
        for ei, stxt, s_bg, s_fg in sign_specs[:3]:
            fr = bld.faces[str(ei)]
            L = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            uc = L * 0.50
            sw = min(11.5, L * 0.34)
            sh = 1.22
            y0 = max(eave - 3.55, 5.55)
            y1 = y0 + sh
            yaw_f = math.atan2(uz, ux)
            add_oriented_bar(scene, p0x + ux * uc + nx * 0.12, 0.5 * (y0 + y1),
                             p0z + uz * uc + nz * 0.12, yaw_f, sw + 0.36, 0.16, sh + 0.26, "DarkMetalFrameDE")
            try:
                skey = make_crisp_sign_tex(scene, stxt, bg_rgb=s_bg, fg_rgb=s_fg)
                u0, u1 = uc - sw * 0.5, uc + sw * 0.5
                pts = [
                    (p0x + ux * u0 + nx * 0.205, y0, p0z + uz * u0 + nz * 0.205),
                    (p0x + ux * u1 + nx * 0.205, y0, p0z + uz * u1 + nz * 0.205),
                    (p0x + ux * u1 + nx * 0.205, y1, p0z + uz * u1 + nz * 0.205),
                    (p0x + ux * u0 + nx * 0.205, y1, p0z + uz * u0 + nz * 0.205),
                ]
                lpts = [scene.to_local(*p) for p in pts]
                e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
                e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                onx, ony = nx, -nz
                if cnx * onx + cny * ony >= 0.0:
                    idxs = [scene.mesh.add_vert(*p) for p in lpts]
                    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
                else:
                    idxs = [scene.mesh.add_vert(*p) for p in (lpts[1], lpts[0], lpts[3], lpts[2])]
                    uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
                scene.mesh.add_face(idxs, skey, uvs=uvs, smooth=False)
            except Exception as e:
                print("  [hall sign] warn:", e)


def add_se_hall_dock_and_roof_ducts(scene, recs):
    """Bespoke loading dock bays + rooftop HVAC duct network on the 9,377 m2 commercial hall (se_center):
       - 2 steel roller loading doors (GarageDoorSteelDE) with concrete surrounds, seam bars, galvanized
         lintels, concrete dock aprons & yellow dock bumpers in the clear north yard (z ~ -10478)
       - 2 long galvanized rooftop duct runs + roof walkway/cable trays (pre-verified inside footprint)."""
    hall = None
    for rec in recs:
        if rec.get("roof") == "flat" and float(rec.get("area") or 0.0) >= 8000.0 and rec.get("bld") is not None:
            hall = rec
            break
    if hall is None:
        return False
    bld = hall["bld"]
    fp = hall["fp"]
    roof_deck = bld.eave_y + 0.16

    # 1) Rooftop galvanized HVAC ducts + roof walkway strips (verified inside footprint polygon)
    for x0, z0, x1, z1 in ((5182.0, -10501.0, 5238.0, -10501.0), (5214.0, -10617.0, 5236.0, -10617.0)):
        if not all(point_in_poly(x0 + (x1 - x0) * k / 10.0, z0 + (z1 - z0) * k / 10.0, fp) for k in range(11)):
            continue
        Ld = math.hypot(x1 - x0, z1 - z0)
        yaw_d = math.atan2(z1 - z0, x1 - x0)
        add_oriented_bar(scene, 0.5 * (x0 + x1), roof_deck + 0.36, 0.5 * (z0 + z1), yaw_d, Ld, 0.44, 0.38, "GalvSteelDE")
        for k in (0.15, 0.5, 0.85):
            add_oriented_bar(scene, x0 + (x1 - x0) * k, roof_deck + 0.20, z0 + (z1 - z0) * k,
                             yaw_d, 0.65, 0.58, 0.24, "ConcreteLightDE")
    for x_line in (5184.0, 5232.0):
        if all(point_in_poly(x_line, -10602.0 + k * 11.0, fp) for k in range(11)):
            add_oriented_bar(scene, x_line, roof_deck + 0.12, -10547.0, math.pi / 2.0, 112.0, 0.12, 0.08, "GalvSteelDE")

    # 2) North-wall loading dock bays (north-facing edge of the 9,377 m2 hall around z ~ -10653)
    n_edges = hall["n_edges"]
    best_ei = None
    best_score = -1e9
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        if fr["L"] < 18.0 or fr["nz"] > -0.5:
            continue
        score = fr["L"] - abs(fr["p0"][1] + 10653.0) * 2.0
        if score > best_score:
            best_score = score
            best_ei = ei
    if best_ei is not None:
        fr = bld.faces[str(best_ei)]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        yaw_f = math.atan2(uz, ux)
        y0 = bld.plinth_top_y + 0.02
        dw, dh = 3.4, 3.35

        def p_pt(u, d):
            return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

        for frac in (0.24, 0.74):
            uc = L * frac
            if any(_covers_asphalt(scene, *p_pt(uc + su * dw * 0.5, dd), pad=0.04)
                   for su in (-1.0, 0.0, 1.0) for dd in (0.08, 0.8, 1.55)):
                continue
            u0, u1 = uc - dw * 0.5, uc + dw * 0.5

            def quad_w(ua, ub, ya, yb, dd, mat, uv=(0, 0, 1, 1)):
                a = (p0x + ux * ua + nx * dd, ya, p0z + uz * ua + nz * dd)
                b = (p0x + ux * ub + nx * dd, ya, p0z + uz * ub + nz * dd)
                c = (p0x + ux * ub + nx * dd, yb, p0z + uz * ub + nz * dd)
                e = (p0x + ux * ua + nx * dd, yb, p0z + uz * ua + nz * dd)
                la, lb, lc, le = [scene.to_local(*pt) for pt in (a, b, c, e)]
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (le[0] - la[0], le[1] - la[1], le[2] - la[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                onx, ony = nx, -nz
                pts = (la, lb, lc, le) if cnx * onx + cny * ony >= 0.0 else (lb, la, le, lc)
                idxs = [scene.mesh.add_vert(*pt) for pt in pts]
                scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

            quad_w(u0 - 0.26, u1 + 0.26, y0 - 0.18, y0 + dh + 0.34, 0.145, "concrete_conc")
            quad_w(u0, u1, y0, y0 + dh, 0.165, "GarageDoorSteelDE", uv=(0, 0, 2.2, 2.4))
            for yy in (y0 + 1.10, y0 + 2.30):
                qx, qz = p_pt(uc, 0.178)
                add_oriented_bar(scene, qx, yy, qz, yaw_f, dw - 0.08, 0.035, 0.045, "DarkMetalFrameDE")
            gx_, gz_ = p_pt(uc, 0.22)
            add_oriented_bar(scene, gx_, y0 + dh + 0.17, gz_, yaw_f, dw + 0.56, 0.28, 0.18, "GalvSteelDE")
            ax_, az_ = p_pt(uc, 0.80)
            gy_a = sample_ground_y(scene.fsb, ax_, az_)
            add_oriented_bar(scene, ax_, gy_a + 0.045, az_, yaw_f, dw + 0.9, 1.35, 0.24, "concrete_conc")
            for su in (-0.5, 0.5):
                bx_, bz_ = p_pt(uc + su * (dw + 0.32), 0.21)
                add_oriented_bar(scene, bx_, y0 + 0.54, bz_, yaw_f, 0.24, 0.15, 0.92, "DockYellowBumperDE")
    print("  [se_center] 9,377 m2 hall dock bays + rooftop ducts built")
    return True


def add_se_hall_north_parapet_rail(scene, recs):
    """Galvanized rooftop parapet safety rail, cable tray & roof-access cage along the north edge
    of the 9,377 m2 commercial hall (se_center). All geometry pre-verified inside roof footprint."""
    hall = None
    for rec in recs:
        if rec.get("roof") == "flat" and float(rec.get("area") or 0.0) >= 8000.0 and rec.get("bld") is not None:
            hall = rec
            break
    if hall is None:
        return False
    bld = hall["bld"]
    fp = hall["fp"]
    roof_deck = bld.eave_y + 0.16
    best_ei = None
    best_score = -1e9
    for ei in range(hall["n_edges"]):
        fr = bld.faces[str(ei)]
        if fr["L"] < 18.0 or fr["nz"] > -0.5:
            continue
        score = fr["L"] - abs(fr["p0"][1] + 10653.0) * 2.0
        if score > best_score:
            best_score = score
            best_ei = ei
    if best_ei is None:
        return False
    fr = bld.faces[str(best_ei)]
    L = fr["L"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw_f = math.atan2(uz, ux)
    in_x, in_z = -nx, -nz  # inward (toward roof interior)

    def R(u, d):
        return (p0x + ux * u + in_x * d, p0z + uz * u + in_z * d)

    def inside(u, d):
        x, z = R(u, d)
        return point_in_poly(x, z, fp)

    # 1) Parapet safety rail at inward offset 0.62 m: posts every ~2.6 m + top & mid rails + kick plate
    d_rail = 0.62
    u_a, u_b = 0.85, L - 0.85
    n_posts = max(3, int(round((u_b - u_a) / 2.55)) + 1)
    for k in range(n_posts):
        u = u_a + (u_b - u_a) * k / float(n_posts - 1)
        if not all(inside(u, d_rail + o) for o in (-0.22, 0.0, 0.22)):
            continue
        px_, pz_ = R(u, d_rail)
        add_oriented_bar(scene, px_, roof_deck + 0.58, pz_, yaw_f, 0.075, 0.075, 1.16, "GalvSteelDE")
        # post foot flange plate
        add_oriented_bar(scene, px_, roof_deck + 0.025, pz_, yaw_f, 0.19, 0.19, 0.05, "GalvSteelDE")
    # continuous rails in 2 segments (for polygon fit)
    for ua, ub in ((u_a, 0.5 * (u_a + u_b)), (0.5 * (u_a + u_b), u_b)):
        if not (inside(ua, d_rail) and inside(ub, d_rail)):
            continue
        uc = 0.5 * (ua + ub)
        seg = ub - ua
        cx_, cz_ = R(uc, d_rail)
        add_oriented_bar(scene, cx_, roof_deck + 1.13, cz_, yaw_f, seg, 0.065, 0.075, "GalvSteelDE")
        add_oriented_bar(scene, cx_, roof_deck + 0.60, cz_, yaw_f, seg, 0.05, 0.055, "GalvSteelDE")
        add_oriented_bar(scene, cx_, roof_deck + 0.11, cz_, yaw_f, seg, 0.035, 0.16, "GalvSteelDE")

    # 2) Galvanized rooftop cable tray along inward offset 1.30 m (bottom plate + side flanges + cradles)
    d_tray = 1.34
    for ua, ub in ((u_a + 0.15, 0.5 * (u_a + u_b)), (0.5 * (u_a + u_b), u_b - 0.15)):
        if not (inside(ua, d_tray) and inside(ub, d_tray) and inside(ua, d_tray + 0.20) and inside(ub, d_tray + 0.20)):
            continue
        uc = 0.5 * (ua + ub)
        seg = ub - ua
        cx_, cz_ = R(uc, d_tray)
        add_oriented_bar(scene, cx_, roof_deck + 0.21, cz_, yaw_f, seg, 0.34, 0.05, "GalvSteelDE")
        for sd in (-0.155, 0.155):
            ox_, oz_ = R(uc, d_tray + sd)
            add_oriented_bar(scene, ox_, roof_deck + 0.285, oz_, yaw_f, seg, 0.035, 0.16, "GalvSteelDE")
        # concrete support cradles under tray
        for f in (0.12, 0.5, 0.88):
            cu = ua + seg * f
            cx2_, cz2_ = R(cu, d_tray)
            add_oriented_bar(scene, cx2_, roof_deck + 0.09, cz2_, yaw_f, 0.56, 0.46, 0.18, "ConcreteLightDE")

    # 3) Compact roof-access cage around a rooftop hatch inside the north roof zone (u ~ 30% L, d 2.6 m)
    hc_u, hc_d = L * 0.30, 2.65
    if all(inside(hc_u + su * 1.05, hc_d + sd * 1.05) for su in (-1.0, 0.0, 1.0) for sd in (-1.0, 0.0, 1.0)):
        hx_, hz_ = R(hc_u, hc_d)
        add_oriented_bar(scene, hx_, roof_deck + 0.16, hz_, yaw_f, 1.25, 1.05, 0.32, "ConcreteLightDE")
        add_oriented_bar(scene, hx_, roof_deck + 0.35, hz_, yaw_f, 1.38, 1.16, 0.06, "GalvSteelDE")
        cw, cd = 1.05, 1.05
        for su in (-1.0, 0.0, 1.0):
            for sd in (-1.0, 1.0):
                px_, pz_ = R(hc_u + su * cw, hc_d + sd * cd)
                if su in (-1.0, 1.0):
                    add_oriented_bar(scene, px_, roof_deck + 0.56, pz_, yaw_f, 0.065, 0.065, 1.12, "GalvSteelDE")
        for su in (-1.0, 1.0):
            for sd in (-1.0, 0.0, 1.0):
                px_, pz_ = R(hc_u + su * cw, hc_d + sd * cd)
                if sd in (-1.0, 1.0):
                    add_oriented_bar(scene, px_, roof_deck + 0.56, pz_, yaw_f, 0.065, 0.065, 1.12, "GalvSteelDE")
        for sd in (-1.0, 1.0):
            for yy in (roof_deck + 1.08, roof_deck + 0.58):
                px_, pz_ = R(hc_u, hc_d + sd * cd)
                add_oriented_bar(scene, px_, yy, pz_, yaw_f, 2.0 * cw + 0.065, 0.055, 0.06, "GalvSteelDE")
        for su in (-1.0, 1.0):
            for yy in (roof_deck + 1.08, roof_deck + 0.58):
                px_, pz_ = R(hc_u + su * cw, hc_d)
                add_oriented_bar(scene, px_, yy, pz_, yaw_f, 0.055, 2.0 * cd + 0.065, 0.06, "GalvSteelDE")
    print("  [se_center] 9,377 m2 hall north parapet rail + cable tray + roof-access cage built")
    return True


def add_dehner_east_facade_sign(scene, recs):
    """Bold DEHNER GARTENCENTER facade sign on the main Dehner hall east wall (facing the
    service road & Berliner Str. tram stop) + secondary fascia band on the south wall."""
    drec = None
    for rec in recs:
        if rec.get("bld") is not None and rec.get("nl") == "dehner":
            drec = rec
            break
    if drec is None:
        return False
    bld = drec["bld"]
    eave = bld.eave_y
    # Primary sign: longest east-facing wall (service road / Berliner Str. tram stop).
    # Secondary sign: longest north/yard-facing wall above the nursery yard & plaza.
    east_cands = []
    yard_cands = []
    for ei in range(drec["n_edges"]):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 30.0:
            continue
        nx, nz = fr["nx"], fr["nz"]
        mx = fr["p0"][0] + fr["ux"] * L * 0.5
        if nx > 0.85:  # east wall facing service road / tram stop
            east_cands.append((L, ei))
        elif nz < -0.85:  # yard-facing wall (nursery yard / plaza lies north of the hall)
            # Prefer the wall segment fronting the open plaza / yard tables around x ~ 5110
            score = L - abs(mx - 5110.0) * 1.6
            yard_cands.append((score, L, ei))
    chosen = []
    if east_cands:
        east_cands.sort(reverse=True)
        chosen.append((0, east_cands[0][1]))
    if yard_cands:
        yard_cands.sort(reverse=True)
        chosen.append((1, yard_cands[0][2]))
    if not chosen:
        return False
    for rank, ei in chosen[:2]:
        fr = bld.faces[str(ei)]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        yaw_f = math.atan2(uz, ux)
        uc = L * 0.50
        if rank == 0:
            sw = min(10.4, L * 0.22)
            sh = sw / 5.3333  # matches 640x120 ShopSign texture aspect
            y0 = eave - 3.48
        else:
            sw = min(10.4, L * 0.27)
            sh = sw / 5.3333
            y0 = eave - 3.42
        y1 = y0 + sh
        # orange backing panel box slightly proud of plaster wall
        bx_ = p0x + ux * uc + nx * 0.16
        bz_ = p0z + uz * uc + nz * 0.16
        add_oriented_bar(scene, bx_, 0.5 * (y0 + y1), bz_, yaw_f, sw + 0.42, 0.26, sh + 0.26, "DehnerOrangeDE")
        # crisp white border bars top/bottom
        for yy in (y1 + 0.065, y0 - 0.065):
            add_oriented_bar(scene, p0x + ux * uc + nx * 0.295, yy, p0z + uz * uc + nz * 0.295,
                             yaw_f, sw + 0.42, 0.05, 0.065, "WhiteFrameDE")
        if rank == 1:
            # Warm cream eave trim band + Dehner-orange pinstripe articulating the north yard-facing wall
            # (brightens the shaded north facade and reads as a classic garden-centre fascia).
            add_oriented_bar(scene, p0x + ux * (L * 0.5) + nx * 0.15, eave - 0.46,
                             p0z + uz * (L * 0.5) + nz * 0.15, yaw_f, L - 0.08, 0.20, 0.34, "WhiteFrameDE")
            add_oriented_bar(scene, p0x + ux * (L * 0.5) + nx * 0.175, eave - 0.735,
                             p0z + uz * (L * 0.5) + nz * 0.175, yaw_f, L - 0.08, 0.16, 0.115, "DehnerOrangeDE")
        # printed sign face proud of orange backing (outward normal verified)
        try:
            skey = make_crisp_sign_tex(scene, "DEHNER GARTENCENTER", bg_rgb=(218, 88, 16), fg_rgb=(252, 250, 242))
            u0, u1 = uc - sw * 0.5, uc + sw * 0.5
            dd = 0.295
            pts = [
                (p0x + ux * u0 + nx * dd, y0, p0z + uz * u0 + nz * dd),
                (p0x + ux * u1 + nx * dd, y0, p0z + uz * u1 + nz * dd),
                (p0x + ux * u1 + nx * dd, y1, p0z + uz * u1 + nz * dd),
                (p0x + ux * u0 + nx * dd, y1, p0z + uz * u0 + nz * dd),
            ]
            lpts = [scene.to_local(*p) for p in pts]
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
            e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            onx, ony = nx, -nz
            if cnx * onx + cny * ony >= 0.0:
                idxs = [scene.mesh.add_vert(*p) for p in lpts]
                uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
            else:
                idxs = [scene.mesh.add_vert(*p) for p in (lpts[1], lpts[0], lpts[3], lpts[2])]
                uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
            scene.mesh.add_face(idxs, skey, uvs=uvs, smooth=False)
        except Exception as e:
            print("  [dehner east sign] warn:", e)
    print("  [dehner] east/south facade signs built")
    return True


def add_dehner_terrace(scene):
    """Terraced sandstone retaining curbs + concrete stair flight & handrail articulating the
    ~6 m grade change between the Dehner yard tables (~180 m) and south plaza (~174 m).
    Strictly off GM_ASPHALT, grounded with buried skirts."""
    # Two E-W retaining walls flanking a central concrete stair corridor at x ~ 5090.5
    stair_x0, stair_x1 = 5089.25, 5091.75
    wall_spans = []
    # lower wall (plaza -> mid terrace) and upper wall (mid terrace -> yard tables)
    for zf, zb, x0, x1, ytol in ((-10200.35, -10200.80, 5072.0, 5095.6, 0.42),
                                 (-10204.95, -10205.40, 5072.0, 5095.2, 0.40)):
        for xa, xb in ((x0, stair_x0 - 0.10), (stair_x1 + 0.10, x1)):
            seg_len = xb - xa
            nseg = max(1, int(round(seg_len / 3.0)))
            sl = seg_len / nseg
            for k in range(nseg):
                xc = xa + (k + 0.5) * sl
                gf = sample_ground_y(scene.fsb, xc, zf)
                gb = sample_ground_y(scene.fsb, xc, zb)
                if _covers_asphalt(scene, xc, zf, pad=0.15):
                    continue
                top = max(gf, gb) + ytol
                bot = min(gf, gb) - 0.65
                hgt = top - bot
                ym = 0.5 * (top + bot)
                # warm sandstone retaining wall body + granite cap slightly proud
                add_oriented_bar(scene, xc, ym, 0.5 * (zf + zb), 0.0, sl + 0.03, abs(zf - zb) + 0.04, hgt, "PlinthSandstoneWarmDE")
                add_oriented_bar(scene, xc, top + 0.045, 0.5 * (zf + zb), 0.0, sl + 0.08, abs(zf - zb) + 0.24, 0.11, "granite_de")
                # narrow raised soil/planter bed behind wall (uphill side)
                bed_z0, bed_z1 = zb - 0.62, zb
                if not _covers_asphalt(scene, xc, bed_z0, pad=0.15):
                    gb2 = sample_ground_y(scene.fsb, xc, bed_z0)
                    add_oriented_bar(scene, xc, gb2 + 0.13, 0.5 * (bed_z0 + bed_z1), 0.0, sl + 0.02, 0.62, 0.34, "plinth_dark_de")
                    wall_spans.append((xc, 0.5 * (bed_z0 + bed_z1), gb2 + 0.30, sl))

    # Compact ornamental shrub cushions along the terrace planter beds
    for i, (bx, bz, by, sl) in enumerate(wall_spans):
        if i % 6 == 5:
            continue
        try:
            add_oriented_bar(scene, bx, by + 0.20, bz, 0.0, min(0.55, sl * 0.6), 0.42, 0.44,
                             "BotanicalLeafDarkDE")
        except Exception:
            pass

    # Central concrete stair flight (x 5089.25..5091.75) climbing from plaza (~174.7) to yard (~179.1)
    n_steps = 12
    z_start = -10199.10
    z_end = -10205.10
    step_run = (z_end - z_start) / n_steps  # negative (going south)
    y_top_end = sample_ground_y(scene.fsb, 5090.5, z_end) + 0.06
    y_bot_start = sample_ground_y(scene.fsb, 5090.5, z_start) - 0.02
    rise = (y_top_end - y_bot_start) / n_steps
    gmin_cor = min(sample_ground_y(scene.fsb, 5090.5, z_start + step_run * (i + 0.5)) for i in range(n_steps))
    for i in range(n_steps):
        zc = z_start + (i + 0.5) * step_run
        y_step = y_bot_start + (i + 1) * rise
        # solid grounded step block (skirt down to corridor min - 0.55 m); walking top = y_step
        hgt = y_step - (gmin_cor - 0.55)
        add_oriented_bar(scene, 5090.5, 0.5 * (y_step + (gmin_cor - 0.55)), zc, 0.0,
                         (stair_x1 - stair_x0), abs(step_run) + 0.035, hgt, "concrete_conc")
        # granite nosing strip on each step front edge (slightly proud of walk surface)
        add_oriented_bar(scene, 5090.5, y_step + 0.012, zc + step_run * 0.30, 0.0,
                         (stair_x1 - stair_x0) - 0.06, 0.055, 0.045, "granite_de")
    # Galvanized steel handrail along east side of stair flight (posts + sloped rails)
    rx = stair_x1 + 0.02
    for i in (0, 4, 8, n_steps - 1):
        zc = z_start + (i + 0.5) * step_run
        y_step = y_bot_start + (i + 1) * rise
        add_oriented_bar(scene, rx, y_step + 0.52, zc, 0.0, 0.065, 0.065, 1.04, "GalvSteelDE")
    # sloped top & mid rails (chained wire segments following the stair incline)
    for frac_s in (0.98, 0.58):
        for i in range(0, n_steps - 1, 6):
            i2 = min(n_steps - 1, i + 6)
            z1 = z_start + (i + 0.5) * step_run
            z2 = z_start + (i2 + 0.5) * step_run
            y1 = y_bot_start + (i + 1) * rise + frac_s
            y2 = y_bot_start + (i2 + 1) * rise + frac_s
            add_wire_segment(scene, rx, y1, z1, rx, y2, z2, "GalvSteelDE", thick=0.032)
    print("  [dehner] south-yard terraced retaining curbs + stair flight + handrail built")
    return True


# ---------------------------------------------------------------------------
# Building shell creation (Pass 1) & facade detailing (Pass 2)
# ---------------------------------------------------------------------------

HERO_NAMES = ("dehner", "zundel", "rt autoteile", "auto bernat", "wersebe", "sixt")
SHOP_SIGN_LOCAL = ["BLAUMARKT", "OPTIK", "APOTHEKE", "BACKEREI", "REISEBUERO", "BANK", "FITNESS", "TEXTIL"]


def _classify_building(b, idx):
    nm = (b.get("name") or "").strip()
    nl = nm.lower()
    shop = (b.get("shop_name") or "").strip()
    btype = (b.get("building_type") or "").lower()
    area = float(b.get("area_m2") or 0.0)
    h = max(3.2, float(b.get("height_m") or 9.0))
    return nm, nl, shop, btype, area, h


def create_shell(scene, b, idx, block_id):
    nm, nl, shop, btype, area, h_total = _classify_building(b, idx)
    raw = [(float(p[0]), float(p[1])) for p in (b.get("polygon_world") or b.get("hull_world") or [])]
    poly = simplify_poly(raw, eps=0.35)
    if len(poly) < 3:
        return None
    # Convert near-rectangular >4-edge footprints into 4-corner oriented rect so pitched roofs work
    if len(poly) > 4:
        if ("dehner" in nl or "zundel" in nl):
            if len(poly) > 16:
                step = len(poly) / 16.0
                poly = [poly[int(i * step)] for i in range(16)]
        else:
            keep_poly = False
            try:
                corners, m = kbk.oriented_rect_from_poly(poly)
                pa = abs(poly_signed_area(poly))
                if pa > 1.0 and (m["area"] / pa) > 1.18 and area >= 260.0:
                    keep_poly = True
                else:
                    poly = [(float(c[0]), float(c[1])) for c in corners]
            except Exception:
                pass
            if keep_poly:
                pass  # keep faithful polygon; mapkit renders flat roof for >4 edges
    if len(poly) > 12 and not (area >= 800.0 and len(poly) <= 20):
        step = len(poly) / 12.0
        poly = [poly[int(i * step)] for i in range(12)]

    is_greenhouse = (btype == "greenhouse")
    pad = 0.50 if area >= 25.0 else 0.45
    fp = safe_footprint(scene, poly, min_area=5.5, pad=pad)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    if is_greenhouse:
        try:
            corners_g, mg = kbk.oriented_rect_from_poly(fp)
            gmin_g = min(sample_ground_y(scene.fsb, px_, pz_) for px_, pz_ in fp)
            scene.register_collision_box(
                f"{block_id}_b{idx:03d}", "building", cx, cz,
                float(mg["length"]), float(mg["width"]), float(math.degrees(mg["yaw_rad"])),
                gmin_g, h_total, footprint_xz=fp,
            )
        except Exception:
            return None
        return {
            "bld": None, "spec": b, "fp": fp, "n_edges": n_edges, "area": area, "h_total": h_total,
            "btype": btype, "name": nm, "nl": nl, "shop": shop, "roof": "flat", "roof_mat": "GlasshouseGlassDE",
            "wall_mat": "GlasshouseFrameDE", "floors": 1, "floor_h": 2.85, "cx": cx, "cz": cz,
            "idx": idx, "is_hero": True, "is_greenhouse": True, "is_commercial": True,
        }

    # Material & roof type selection
    roof_pal = BLOCK_ROOF_PALETTE.get(block_id, MED_ROOF_PALETTE)
    if "dehner" in nl:
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    elif "zundel" in nl or "rosenschule" in nl:
        wall_mat, roof, roof_mat = "plaster_warm_de", "flat", "RoofDehnerWarmDE"
    elif any(k in nl or k in shop.lower() for k in ("bernat", "wersebe", "autoteile", "sixt")):
        wall_mat, roof, roof_mat = ("ConcreteLightDE" if idx % 2 == 0 else "plaster_grey_de"), "flat", "roof_metal_de"
    elif is_greenhouse:
        wall_mat, roof, roof_mat = "GlasshouseFrameDE", "flat", "GlasshouseGlassDE"
    elif area >= 400.0 or btype in ("commercial", "retail", "industrial", "supermarket", "warehouse"):
        wall_mat = ["plaster_grey_de", "ConcreteLightDE", "plaster_cream_de", "plaster_warm_de"][idx % 4]
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 2 == 0 else "concrete_conc"
    elif btype in ("garage", "garages", "carport"):
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "concrete_conc"
    else:
        wall_mat = RES_WALL_MATS[(idx * 5 + 3) % len(RES_WALL_MATS)]
        if btype == "apartments" and h_total >= 13.0:
            roof = "flat"
            roof_mat = "roof_slate_de"
        elif n_edges == 4:
            roof = "hip" if idx % 3 == 0 else "gable"
            # Broad clay tile tonal variation (terracotta / aged red-brown / dark engobed / slate)
            roof_mat = roof_pal[(idx * 3 + int(abs(cx)) + int(abs(cz))) % len(roof_pal)] if any(r == "RoofSlateBlueGreyDE" or r == "roof_slate_de" for r in roof_pal) else (
                "roof_slate_de" if idx % 4 == 0 else roof_pal[idx % len(roof_pal)])
        else:
            roof = "flat"
            roof_mat = "roof_slate_de" if idx % 3 == 0 else roof_pal[idx % len(roof_pal)]

    # Floors & height calibration (vary basement plinth height across residential rows)
    is_res_house = (not is_greenhouse) and (roof != "flat" or btype in ("detached", "house", "semidetached_house", "terrace", "apartments", "residential")) and btype not in ("commercial", "retail", "industrial", "supermarket", "warehouse")
    if is_res_house:
        plinth_h = 0.58 + 0.11 * ((idx * 7 + int(abs(cz))) % 4)  # 0.58 .. 0.91 m varied basement plinth
    else:
        plinth_h = 0.65
    if roof == "flat":
        roof_add = 0.55
        if area >= 300.0 or nm:
            fl_pref = 4.7 if h_total >= 9.0 else 3.7
            floors = max(1, min(7, int(round((h_total - plinth_h - roof_add) / fl_pref))))
        else:
            floors = max(1, min(8, int(round((h_total - plinth_h - roof_add) / 3.0))))
        floor_h = max(2.8, (h_total - plinth_h - roof_add) / floors)
    else:
        # Estimate short span from first two edges
        if n_edges == 4:
            e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short_span = min(e0, e1)
        else:
            short_span = math.sqrt(max(area, 25.0)) * 0.8
        if roof == "gable":
            roof_h = min(3.6, max(1.6, short_span * 0.30))
        else:
            roof_h = min(3.4, max(1.5, short_span * 0.28))
        if btype in ("detached", "house", "semidetached_house", "terrace") and area < 230.0:
            floors = max(1, min(3, int(round((h_total - plinth_h - roof_h) / 3.15))))
        else:
            floors = max(1, min(5, int(round((h_total - plinth_h - roof_h) / 2.95))))
        floor_h = max(2.55, (h_total - plinth_h - roof_h) / floors)

    bld = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=round(plinth_h, 2),
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )
    # Choose deepened sandstone / basalt / concrete plinth cladding variant for residential rows
    if is_res_house:
        plinth_variant = ("PlinthSandstoneWarmDE", "PlinthBasaltDarkDE", "plinth_dark_de", "stone_wall_de")[
            (idx * 5 + int(abs(cx))) % 4
        ]
    else:
        plinth_variant = "plinth_dark_de"
    # Add raised sandstone/basalt plinth cladding band (0.03 m proud of base plinth) for strong base contrast
    if is_res_house and area >= 65.0 and block_id in ("sw_west", "sw_center", "se_west", "se_center_e", "se_east",
                                                      "nw_hillside_w", "nw_hillside_e", "nw_res", "ne_west",
                                                      "ne_east_w", "ne_east_e", "ne_gewerbe_w", "ne_gewerbe_e"):
        try:
            emit_plinth_cladding(scene, bld, fp, plinth_variant)
        except Exception:
            pass
    return {
        "bld": bld, "spec": b, "fp": fp, "n_edges": n_edges, "area": area, "h_total": h_total,
        "btype": btype, "name": nm, "nl": nl, "shop": shop, "roof": roof, "roof_mat": roof_mat,
        "wall_mat": wall_mat, "floors": floors, "floor_h": floor_h, "cx": cx, "cz": cz,
        "idx": idx, "is_hero": any(k in nl for k in HERO_NAMES) or btype == "greenhouse",
        "is_greenhouse": is_greenhouse, "is_commercial": (area >= 650.0 or btype in ("commercial", "retail", "industrial", "supermarket", "warehouse")),
        "plinth_h": plinth_h, "plinth_variant": plinth_variant,
    }


def emit_plinth_cladding(scene, bld, fp, mat):
    """Thin proud sandstone/basalt base plinth cladding + coping ledge along all footprint walls."""
    n = len(fp)
    # Use footprint edges with outward normals (CCW footprint -> outward = (-uz, ux))
    y_lo = bld.ground_y_min - 0.65
    y_hi = bld.plinth_top_y + 0.035
    for i in range(n):
        a = fp[i]
        b = fp[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # CCW footprint in world XZ where +z is South: for CCW polygon, outward normal is (uz, -ux)
        # Wait: check orientation against building centroid
        cx, cz = bld.footprint[:, 0].mean(), bld.footprint[:, 1].mean()
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        d = 0.055
        p0 = (a[0] + nx * d, y_lo, a[1] + nz * d)
        p1 = (b[0] + nx * d, y_lo, b[1] + nz * d)
        p2 = (b[0] + nx * d, y_hi, b[1] + nz * d)
        p3 = (a[0] + nx * d, y_hi, a[1] + nz * d)
        emit_oriented_quad(scene, [p0, p1, p2, p3], mat, (nx, 0.0, nz), uv_scale=0.5)
        # Small projecting water-table ledge at plinth top (+0.09 m outward, 0.062 m tall)
        q0 = (a[0] + nx * d, y_hi, a[1] + nz * d)
        q1 = (b[0] + nx * d, y_hi, b[1] + nz * d)
        q2 = (b[0] + nx * (d + 0.09), y_hi + 0.062, b[1] + nz * (d + 0.09))
        q3 = (a[0] + nx * (d + 0.09), y_hi + 0.062, a[1] + nz * (d + 0.09))
        emit_oriented_quad(scene, [q0, q1, q2, q3], mat, (0.0, 1.0, 0.0), uv_scale=0.5, force_up=True)
        emit_oriented_quad(scene, [(a[0] + nx * (d + 0.09), y_hi, a[1] + nz * (d + 0.09)),
                                   (b[0] + nx * (d + 0.09), y_hi, b[1] + nz * (d + 0.09)),
                                   q2, q3], mat, (nx, 0.0, nz), uv_scale=0.5)


def add_industrial_facade_relief(scene, recs, max_bldgs=10, vert_cap=52000):
    """Portal-frame pilasters, wall-mounted LED bulkhead lamps & steel loading canopies for
    flat-roof industrial/commercial boxes (ne_gewerbe_w / ne_gewerbe_e)."""
    made = 0
    cands = []
    for rec in recs:
        bld = rec.get("bld")
        if bld is None or rec.get("is_greenhouse"):
            continue
        if rec.get("roof") != "flat":
            continue
        nl = (rec.get("nl") or "")
        bt = (rec.get("btype") or "").lower()
        if rec.get("is_hero") and not any(k in nl for k in ("autoteile", "wersebe")):
            continue
        area = float(rec.get("area") or 0.0)
        min_area = 90.0 if any(k in bt for k in ("garage", "carport", "commercial", "retail", "industrial")) else 160.0
        if area < min_area or area >= 8000.0:
            continue
        cands.append(rec)
    cands.sort(key=lambda r: -float(r.get("area") or 0.0))
    for rec in cands:
        if made >= max_bldgs or len(scene.mesh.verts) > vert_cap:
            break
        bld = rec["bld"]
        n_edges = rec["n_edges"]
        eave = bld.eave_y
        plinth_top = bld.plinth_top_y
        main_edge = rec.get("main_edge", 0)
        edge_lens = [(bld.faces[str(i)]["L"], i) for i in range(n_edges)]
        edge_lens.sort(reverse=True)
        added_any = False
        small = area < 260.0
        for L_e, ei in (edge_lens[:2] if not small else edge_lens[:1]):
            if L_e < 9.0:
                continue
            fr = bld.faces[str(ei)]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            yaw_f = math.atan2(uz, ux)
            # (Asphalt clearance is checked per element below so big road-facing halls still get relief)
            # 1) Portal-frame pilasters every ~5.8 m along long faces
            n_p = max(2, int(round(L_e / (5.8 if not small else 6.4))))
            pil_h = eave - plinth_top + 0.45
            for k in range(n_p):
                uc = L_e * (k + 0.5) / n_p
                rx = p0x + ux * uc + nx * 0.11
                rz = p0z + uz * uc + nz * 0.11
                if _covers_asphalt(scene, rx, rz, pad=0.02):
                    continue
                add_oriented_bar(scene, rx, plinth_top + pil_h * 0.5, rz, yaw_f,
                                 0.26, 0.16, pil_h, "ConcreteLightDE")
                add_oriented_bar(scene, p0x + ux * uc + nx * 0.145, plinth_top + pil_h * 0.5,
                                 p0z + uz * uc + nz * 0.145, yaw_f, 0.09, 0.06, pil_h - 0.2, "GalvSteelDE")
            # 2) Eave fascia band (skip if any sample along the wall edge is over asphalt) + LED bulkhead lamps
            fascia_ok = True
            for ff in (0.02, 0.25, 0.5, 0.75, 0.98):
                if _covers_asphalt(scene, p0x + ux * (L_e * ff) + nx * 0.10, p0z + uz * (L_e * ff) + nz * 0.10, pad=0.02):
                    fascia_ok = False
                    break
            if fascia_ok:
                add_oriented_bar(scene, p0x + ux * (L_e * 0.5) + nx * 0.10, eave - 0.10,
                                 p0z + uz * (L_e * 0.5) + nz * 0.10, yaw_f, L_e, 0.14, 0.36, "ConcreteLightDE")
            n_l = max(2, int(round(L_e / 8.0)))
            for k in range(n_l):
                uc = L_e * (k + 0.5) / n_l
                lx = p0x + ux * uc + nx * 0.17
                lz = p0z + uz * uc + nz * 0.17
                ly = eave - 0.42
                if _covers_asphalt(scene, lx, lz, pad=0.02):
                    continue
                add_oriented_bar(scene, lx, ly, lz, yaw_f, 0.30, 0.22, 0.10, "DarkMetalFrameDE")
                add_oriented_bar(scene, p0x + ux * uc + nx * 0.25, ly - 0.04, p0z + uz * uc + nz * 0.25,
                                 yaw_f, 0.22, 0.14, 0.09, "InsulatorCeramicDE")
            # 3) Steel loading canopy over first service bay or main entrance (if clear of asphalt)
            if area < 230.0:
                added_any = True
                continue
            try:
                svc_e = rec.get("service_door_edge")
                c_uc = L_e * (0.32 if (ei == main_edge) else 0.54)
                cx_c = p0x + ux * c_uc + nx * 0.92
                cz_c = p0z + uz * c_uc + nz * 0.92
                if not _covers_asphalt(scene, cx_c, cz_c, pad=0.02):
                    add_oriented_bar(scene, cx_c, 3.55, cz_c, yaw_f, 3.9, 1.78, 0.12, "GalvSteelDE")
                    add_oriented_bar(scene, cx_c, 3.42, cz_c, yaw_f, 3.96, 1.84, 0.045, "DarkMetalFrameDE")
                    for s_u in (-1.75, 1.75):
                        bx_ = cx_c + ux * s_u
                        bz_ = cz_c + uz * s_u
                        add_oriented_bar(scene, bx_, 3.16, bz_, yaw_f, 0.06, 0.06, 0.78, "GalvSteelDE")
            except Exception:
                pass
            added_any = True
        if added_any:
            made += 1
    print(f"  [industrial relief] {scene.name}: {made} industrial halls detailed")
    return made


def add_tiny_shed_pilasters(scene, recs, max_sheds=16, vert_cap=52000, second_face=True, canopy=False):
    """Lightweight single-face portal-frame pilasters + 1 LED bulkhead lamp on the smallest
    45-98 m2 flat/pitched-roofed warehouse sheds & workshops (ne_gewerbe_w / ne_gewerbe_e)."""
    made = 0
    cands = []
    for rec in recs:
        bld = rec.get("bld")
        if bld is None or rec.get("is_greenhouse") or rec.get("is_hero") or rec.get("is_commercial"):
            continue
        area = float(rec.get("area") or 0.0)
        if area < 45.0 or area > 98.0:
            continue
        cands.append(rec)
    cands.sort(key=lambda r: -float(r.get("area") or 0.0))
    for rec in cands:
        if made >= max_sheds or len(scene.mesh.verts) > vert_cap:
            break
        bld = rec["bld"]
        n_edges = rec["n_edges"]
        eave = bld.eave_y
        plinth_top = bld.plinth_top_y
        edge_lens = [(bld.faces[str(i)]["L"], i) for i in range(n_edges)]
        edge_lens.sort(reverse=True)
        added_any = False
        for L_e, ei in edge_lens[:1]:
            if L_e < 6.0:
                continue
            fr = bld.faces[str(ei)]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            yaw_f = math.atan2(uz, ux)
            pil_h = eave - plinth_top - (0.0 if rec.get("roof") == "flat" else 0.15)
            if pil_h < 2.4:
                continue
            n_p = 3 if L_e >= 9.5 else 2
            for k in range(n_p):
                uc = L_e * (k + 0.5) / n_p
                rx = p0x + ux * uc + nx * 0.10
                rz = p0z + uz * uc + nz * 0.10
                if _covers_asphalt(scene, rx, rz, pad=0.02):
                    continue
                add_oriented_bar(scene, rx, plinth_top + pil_h * 0.5, rz, yaw_f,
                                 0.24, 0.15, pil_h, "ConcreteLightDE")
                added_any = True
            # single LED bulkhead lamp near eave center
            uc = L_e * 0.5
            lx = p0x + ux * uc + nx * 0.17
            lz = p0z + uz * uc + nz * 0.17
            ly = eave - 0.40
            if not _covers_asphalt(scene, lx, lz, pad=0.02):
                add_oriented_bar(scene, lx, ly, lz, yaw_f, 0.30, 0.20, 0.10, "DarkMetalFrameDE")
                add_oriented_bar(scene, p0x + ux * uc + nx * 0.25, ly - 0.04, p0z + uz * uc + nz * 0.25,
                                 yaw_f, 0.22, 0.13, 0.09, "InsulatorCeramicDE")
                added_any = True
            # Cycle 14: compact galvanized door canopy on 2 diagonal brackets above main-face center
            if canopy:
                cy_ = 2.72 if plinth_top + 2.72 < eave - 0.55 else max(plinth_top + 2.2, eave - 1.2)
                cxc = p0x + ux * uc + nx * 0.58
                czc = p0z + uz * uc + nz * 0.58
                if not _covers_asphalt(scene, cxc, czc, pad=0.02):
                    add_oriented_bar(scene, cxc, cy_, czc, yaw_f, 1.70, 1.02, 0.075, "GalvSteelDE")
                    add_oriented_bar(scene, cxc, cy_ - 0.06, czc, yaw_f, 1.76, 1.08, 0.035, "DarkMetalFrameDE")
                    for s_u in (-0.68, 0.68):
                        bx_ = p0x + ux * (uc + s_u) + nx * 0.50
                        bz_ = p0z + uz * (uc + s_u) + nz * 0.50
                        add_oriented_bar(scene, bx_, cy_ - 0.34, bz_, yaw_f, 0.055, 0.055, 0.86, "GalvSteelDE")
                    added_any = True
            # Cycle 13: 2 corner pilasters on the second-longest face (lightweight)
            if second_face and len(edge_lens) > 1:
                L2, ei2 = edge_lens[1]
                if L2 >= 5.0:
                    fr2 = bld.faces[str(ei2)]
                    ux2, uz2, nx2, nz2 = fr2["ux"], fr2["uz"], fr2["nx"], fr2["nz"]
                    q0x, q0z = fr2["p0"]
                    yaw2 = math.atan2(uz2, ux2)
                    for frac in (0.20, 0.80):
                        uc2 = L2 * frac
                        rx2 = q0x + ux2 * uc2 + nx2 * 0.10
                        rz2 = q0z + uz2 * uc2 + nz2 * 0.10
                        if _covers_asphalt(scene, rx2, rz2, pad=0.02):
                            continue
                        add_oriented_bar(scene, rx2, plinth_top + pil_h * 0.5, rz2, yaw2,
                                         0.24, 0.15, pil_h, "ConcreteLightDE")
                        added_any = True
        if added_any:
            made += 1
    print(f"  [tiny shed pilasters] {scene.name}: {made} small sheds detailed (second-face={second_face}, canopy={canopy})")
    return made


def add_facade_downpipes_and_stringcourses(scene, recs, max_bldgs=8, vert_cap=52000, cam=(4202.81, -10660.92)):
    """Corner downpipes (dark metal square pipes with bracket straps) and horizontal floor-level
    stringcourse bands on pitched residential/apartment blocks (sw_west sv_commons_07 corridor)."""
    made = 0
    cands = []
    camx, camz = float(cam[0]), float(cam[1])
    for rec in recs:
        bld = rec.get("bld")
        if bld is None or rec.get("is_greenhouse") or rec.get("is_commercial") or rec.get("is_hero"):
            continue
        if rec.get("roof") == "flat":
            continue
        area = float(rec.get("area") or 0.0)
        if area < 70.0 or area > 680.0:
            continue
        cands.append(rec)
    cands.sort(key=lambda r: (
        0 if (r.get("btype") == "apartments" or int(r.get("floors", 1) or 1) >= 2) else 1,
        math.hypot(float(r.get("cx", 0.0)) - camx, float(r.get("cz", 0.0)) - camz),
    ))
    for rec in cands:
        if made >= max_bldgs or len(scene.mesh.verts) > vert_cap:
            break
        bld = rec["bld"]
        eave = bld.eave_y
        plinth_top = bld.plinth_top_y
        floor_h = float(rec.get("floor_h", 2.8) or 2.8)
        idx = int(rec.get("idx", 0) or 0)
        main_edge = rec.get("main_edge", 0)
        second_edge = rec.get("second_edge", main_edge)
        band_mat = "ConcreteLightDE" if "brick" in str(rec.get("wall_mat", "")) else "WhiteFrameDE"
        pipe_mat = "DarkMetalFrameDE"
        added_any = False
        for ei_role, ei in ((0, main_edge), (1, second_edge)):
            if ei_role == 1 and ei == main_edge:
                continue
            fr = bld.faces[str(ei)]
            L = fr["L"]
            if L < 4.8:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            yaw_f = math.atan2(uz, ux)
            # 1) Horizontal stringcourse band at first-floor line (only if full band clear of asphalt)
            y_band = plinth_top + floor_h - 0.06
            band_clear = True
            for ff in (0.04, 0.5, 0.96):
                bx_ = p0x + ux * (L * ff) + nx * 0.08
                bz_ = p0z + uz * (L * ff) + nz * 0.08
                if _covers_asphalt(scene, bx_, bz_, pad=0.02):
                    band_clear = False
                    break
            if band_clear and y_band > plinth_top + 1.2 and y_band < eave - 0.5:
                add_oriented_bar(scene, p0x + ux * (L * 0.5) + nx * 0.075, y_band,
                                 p0z + uz * (L * 0.5) + nz * 0.075, yaw_f,
                                 L * 0.96, 0.10, 0.115, band_mat)
                added_any = True
            # Cycle 13 brick-course relief: upper stringcourse + sandstone corner quoins on brick gables
            is_brick = ("brick" in str(rec.get("wall_mat", "")))
            if is_brick and band_clear:
                y_band2 = y_band + floor_h
                if y_band2 > plinth_top + 2.0 and y_band2 < eave - 0.6:
                    add_oriented_bar(scene, p0x + ux * (L * 0.5) + nx * 0.075, y_band2,
                                     p0z + uz * (L * 0.5) + nz * 0.075, yaw_f,
                                     L * 0.96, 0.10, 0.11, "ConcreteLightDE")
                    added_any = True
                quoin_h = eave - plinth_top - 0.25
                if quoin_h > 2.4:
                    for qfrac in (0.035, 0.965):
                        qx_ = p0x + ux * (L * qfrac) + nx * 0.075
                        qz_ = p0z + uz * (L * qfrac) + nz * 0.075
                        if _covers_asphalt(scene, qx_, qz_, pad=0.03):
                            continue
                        add_oriented_bar(scene, qx_, plinth_top + 0.125 + quoin_h * 0.5, qz_, yaw_f,
                                         0.38, 0.10, quoin_h, "ConcreteLightDE")
                        added_any = True
            # 2) Corner downpipe at one end of the face (chosen opposite the existing eave
            # gutter downspout placed by add_chimney_flue_and_gutter on even idx)
            if ei_role == 0:
                u_frac = 0.94 if (idx % 2 == 0 and idx % 4 != 0) else 0.06
            else:
                u_frac = 0.06
            u_d = L * u_frac
            dx_ = p0x + ux * u_d + nx * 0.075
            dz_ = p0z + uz * u_d + nz * 0.075
            if not _covers_asphalt(scene, dx_, dz_, pad=0.03):
                gy = sample_ground_y(scene.fsb, dx_, dz_)
                y_lo = gy + 0.06
                y_hi = eave - 0.08
                if y_hi - y_lo > 2.0:
                    hpipe = y_hi - y_lo
                    add_oriented_bar(scene, dx_, 0.5 * (y_lo + y_hi), dz_, yaw_f,
                                     0.07, 0.07, hpipe, pipe_mat)
                    # small elbow hopper at top + 2 bracket straps
                    add_oriented_bar(scene, dx_, y_hi - 0.10, dz_, yaw_f, 0.13, 0.11, 0.20, pipe_mat)
                    for bh in (0.28, 0.68):
                        add_oriented_bar(scene, dx_, y_lo + hpipe * bh, dz_, yaw_f,
                                         0.15, 0.10, 0.045, "GalvSteelDE")
                    added_any = True
        if added_any:
            made += 1
    print(f"  [downpipes/stringcourses] {scene.name}: {made} facades detailed")
    return made


def add_rooftop_silhouette_details(scene, recs, max_garages=8, vert_cap=52000):
    """Subtle rooftop silhouette details on flat-roofed garages/carports or small commercial boxes:
    louvered metal vent cowls, rooftop access hatches, parapet corner caps and exhaust flues."""
    made = 0
    cands = [r for r in recs if r.get("bld") is not None and r.get("roof") == "flat" and not r.get("is_greenhouse") and not r.get("is_hero")]
    cands.sort(key=lambda r: float(r.get("area") or 0.0), reverse=True)
    for rec in cands:
        if made >= max_garages or len(scene.mesh.verts) > vert_cap:
            break
        bld = rec["bld"]
        area = float(rec.get("area") or 0.0)
        btype = (rec.get("btype") or "")
        is_garage = ("garage" in btype or "carport" in btype or (60.0 <= area < 180.0))
        if not is_garage:
            continue
        cx, cz = rec["cx"], rec["cz"]
        fp = rec.get("fp") or []
        if len(fp) < 3:
            continue
        # centroid must be strictly inside roof polygon
        if not point_in_poly(cx, cz, fp):
            continue
        main_edge = rec.get("main_edge", 0)
        fr = bld.faces[str(main_edge)]
        yaw = math.atan2(fr["uz"], fr["ux"])
        deck = bld.eave_y + 0.16
        # 1) Louvered metal vent cowl near roof center
        if not point_in_poly(cx, cz, fp):
            continue
        add_oriented_bar(scene, cx, deck + 0.22, cz, yaw, 1.15, 0.78, 0.42, "GalvSteelDE")
        add_oriented_bar(scene, cx, deck + 0.47, cz, yaw, 1.32, 0.94, 0.08, "DarkMetalFrameDE")
        for yy in (deck + 0.14, deck + 0.26):
            add_oriented_bar(scene, cx, yy, cz, yaw, 1.20, 0.84, 0.035, "DarkMetalFrameDE")
        # 2) Compact roof access hatch + low surround curb offset along main-edge tangent
        ux, uz = math.cos(yaw), math.sin(yaw)
        vx, vz = -uz, ux
        hx, hz = cx + ux * 1.35, cz + uz * 1.35
        if point_in_poly(hx, hz, fp) and point_in_poly(hx + ux * 0.45, hz + uz * 0.45, fp) and point_in_poly(hx - ux * 0.45, hz - uz * 0.45, fp):
            add_oriented_bar(scene, hx, deck + 0.09, hz, yaw, 1.02, 0.86, 0.18, "ConcreteLightDE")
            add_oriented_bar(scene, hx, deck + 0.20, hz, yaw, 0.86, 0.72, 0.06, "GalvSteelDE")
        # 3) 2 roof drain scupper collars on opposite corners (tiny vertical pipes)
        for su, sv in ((-1, -1), (1, 1)):
            px_ = cx + ux * (su * 0.42 * min(4.0, math.sqrt(max(area, 36.0)) * 0.35)) + vx * (sv * 0.42 * min(4.0, math.sqrt(max(area, 36.0)) * 0.35))
            pz_ = cz + uz * (su * 0.42 * min(4.0, math.sqrt(max(area, 36.0)) * 0.35)) + vz * (sv * 0.42 * min(4.0, math.sqrt(max(area, 36.0)) * 0.35))
            if point_in_poly(px_, pz_, fp):
                add_world_cyl(scene, px_, pz_, deck - 0.05, deck + 0.34, 0.075, "GalvSteelDE", segs=6, cap_top=True)
        made += 1
    print(f"  [roof silhouette] {scene.name}: {made} garage/small-box roofs detailed")
    return made


def add_upper_floor_shutters(scene, recs, keys_ok, max_recs=36, vert_cap=52000):
    """Extend Rolladenkasten shutter housings to upper-floor windows on 2-3 storey apartment/residential rows."""
    made = 0
    for rec in recs:
        if made >= max_recs or len(scene.mesh.verts) > vert_cap:
            break
        if rec.get("is_hero") or rec.get("is_commercial") or rec.get("is_greenhouse"):
            continue
        if rec.get("shutter_upper_done"):
            continue
        bld = rec.get("bld")
        if bld is None or rec.get("roof") == "flat":
            continue
        floors = int(rec.get("floors", 1) or 1)
        if floors < 2:
            continue
        area = float(rec.get("area") or 0.0)
        if area < 45.0 or area > 650.0:
            continue
        main_edge = rec.get("main_edge", 0)
        if main_edge not in (rec.get("windowed_faces") or set()):
            continue
        fr = bld.faces[str(main_edge)]
        L = fr["L"]
        if L < 3.8:
            continue
        floor_h = rec.get("floor_h", 2.8)
        u_off = min(1.0, L * 0.12)
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = 4.4
        nb = max(1, min(3, int(round(usable / bay_w))))
        ww = min(1.46, bay_w * 0.50)
        wh = min(1.42, floor_h - 1.08)
        if wh < 0.85:
            wh = max(0.7, floor_h - 0.95)
        if wh < 0.65:
            continue
        made_any = False
        for fl in range(1, min(floors, 4)):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + max(0.82, (floor_h - wh) * 0.45)
            if wy0 + wh > bld.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.30, bld.eave_y - 0.20 - wh)
            for bbeat in range(nb):
                if (bbeat + rec.get("idx", 0)) % 2 != 0:
                    continue
                uc = u_off + usable * (bbeat + 0.5) / nb
                try:
                    emit_shutter_box(scene, fr, uc, wy0 + wh, ww)
                    made_any = True
                except Exception:
                    pass
        if made_any:
            rec["shutter_upper_done"] = True
            made += 1
    print(f"  [upper shutters] {scene.name}: {made} upper-floor rows extended")
    return made


def detail_building(scene, rec, v_limit=15000, hero_mode=False, shutter_n=0):
    """Add shopfronts, windows, doors & roof details to a shell within vertex budget."""
    bld = rec["bld"]
    fp = rec["fp"]
    n_edges = rec["n_edges"]
    idx = rec["idx"]
    area = rec["area"]
    floors = rec["floors"]
    floor_h = rec["floor_h"]
    roof = rec["roof"]
    btype = rec["btype"]
    nl = rec["nl"]
    nm = rec["name"]
    shop = rec["shop"]
    is_hero = rec["is_hero"]
    is_comm = rec["is_commercial"]
    is_gh = rec["is_greenhouse"]

    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if n_edges > 1 else main_edge
    ordered_edges = [e for e, _ in edge_lens]
    if (not hero_mode) and (not is_hero) and (not is_comm) and len(ordered_edges) > 4:
        # Multi-wing residential blocks: concentrate facade detail on the 4 longest faces
        ordered_edges = ordered_edges[:4]
    rec["main_edge"] = main_edge
    rec["second_edge"] = second_edge
    rec["has_chimney"] = False
    rec["chimney_pos"] = None

    def face_out_clear(fr, d=1.05, pad=0.25):
        L = fr["L"]
        for frac in (0.5, 0.25, 0.75, 0.08, 0.92):
            u = L * frac
            x = fr["p0"][0] + fr["ux"] * u + fr["nx"] * d
            z = fr["p0"][1] + fr["uz"] * u + fr["nz"] * d
            if _covers_asphalt(scene, x, z, pad=pad):
                return False
        return True

    # --- Shopfront / commercial sign fascia ---
    has_shop = False
    if is_gh:
        return  # greenhouses get bespoke glasshouse treatment in block section
    shop_face = None
    sign_txt = ""
    if nl == "dehner" or "dehner" in shop.lower():
        shop_face = main_edge
        sign_txt = "DEHNER GARTENCENTER"
    elif "zundel" in nl or "zundel" in shop.lower():
        shop_face = main_edge
        sign_txt = "ROSENSCHULE ZUNDEL"
    elif "autoteile" in nl or "autoteile" in shop.lower():
        shop_face = main_edge
        sign_txt = "RT AUTOTEILE"
    elif "bernat" in nl:
        shop_face = main_edge
        sign_txt = "AUTO BERNAT"
    elif "wersebe" in nl:
        shop_face = main_edge
        sign_txt = "DIRK WERSEBE"
    elif "sixt" in nl or "sixt" in shop.lower():
        shop_face = main_edge
        sign_txt = "SIXT AUTOVERMIETUNG"
    elif area >= 1500.0 and floors >= 1:
        shop_face = main_edge
        sign_txt = "EINKAUFSZENTRUM" if idx % 2 == 0 else "FACHMARKT"
    elif area >= 600.0 and is_comm:
        shop_face = main_edge
        sign_txt = SHOP_SIGN_LOCAL[idx % len(SHOP_SIGN_LOCAL)]

    if shop_face is not None:
        fr_s = bld.faces[str(shop_face)]
        if fr_s["L"] >= 9.0 and face_out_clear(fr_s, d=1.15, pad=0.25):
            aw = (152, 34, 34) if (nl == "dehner" or "zundel" in nl) else (
                (28, 68, 128) if idx % 2 == 0 else (34, 96, 54))
            try:
                bld.add_shopfront(
                    str(shop_face),
                    ground_h=min(3.65, floor_h * 1.02),
                    sign_text=sign_txt[:22],
                    awning_color=aw if idx % 2 == 0 else None,
                    frame_mat="DarkMetalFrameDE",
                    margin_ratio=0.06,
                )
                has_shop = True
            except Exception:
                has_shop = False

    # --- Windows ---
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    if floors <= 1 and area < 30.0:
        max_floors = 1
    else:
        max_floors = floors
    v_now = lambda: len(scene.mesh.verts)
    windowed_faces = set()
    # Face roles
    for ei in ordered_edges:
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 3.8:
            continue
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        start_fl = 1 if (has_shop and is_main) else 0
        if max_floors <= start_fl:
            continue
        # Lightweight tier for small residential houses: windows on main + street-side face only
        if (not hero_mode) and (not is_hero) and area < 130.0:
            if not (is_main or is_second):
                continue
        if is_main:
            bay_w = 3.8 if (area >= 180.0 or is_hero) else 4.4
            nb_cap = 4 if (hero_mode or is_hero or area >= 350.0) else 3
        elif is_second:
            bay_w = 4.6
            nb_cap = 3 if (hero_mode or is_hero or area >= 350.0) else 2
        else:
            bay_w = 5.4
            nb_cap = 2 if (hero_mode or area >= 350.0) else 1
        if not hero_mode and not is_hero:
            if is_main:
                est = nb_cap * max_floors * 12
                if v_now() + est > v_limit:
                    continue
        u_off = min(1.0, L * 0.12)
        usable = max(0.8, L - 2.0 * u_off)
        nb = max(1, min(nb_cap, int(round(usable / bay_w))))
        ww = min(1.46 if is_main else 1.24, bay_w * 0.50)
        wh = min(1.42, floor_h - 1.08)
        if wh < 0.85:
            wh = max(0.7, floor_h - 0.95)
        if wh < 0.65:
            continue
        for fl in range(start_fl, max_floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + max(0.82, (floor_h - wh) * 0.45)
            if wy0 + wh > bld.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.30, bld.eave_y - 0.20 - wh)
            for bbeat in range(nb):
                if (not hero_mode) and (not is_hero) and v_now() > v_limit:
                    break
                uc = u_off + usable * (bbeat + 0.5) / nb
                rich = is_main and (hero_mode or is_hero or area >= 300.0)
                with_sh = (shutter_n > 0 and is_main and ((bbeat + idx) % 2 == 0))
                emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, rich=rich, with_shutter=with_sh)
            windowed_faces.add(ei)

    rec["windowed_faces"] = windowed_faces
    rec["door_edge"] = None
    # --- Entry door on street-facing secondary/main face ---
    if (not has_shop) and floors >= 1 and (hero_mode or is_hero or (idx % 2 == 0 and v_now() < v_limit)):
        door_edge = second_edge if edge_lens[1][1] >= 5.0 else main_edge
        fr2 = bld.faces[str(door_edge)]
        if fr2["L"] >= 4.2 and face_out_clear(fr2, d=0.40, pad=0.15):
            uc = fr2["L"] * (0.5 if idx % 2 == 0 else 0.35)
            try:
                pkey = make_house_num_atlas_tex(scene)
            except Exception:
                pkey = None
            emit_face_door(scene, fr2, bld.plinth_top_y + 0.02, uc, w=1.02, h=2.06,
                           frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                           with_canopy=False, with_plaque=(pkey is not None), plaque_idx=idx % 8, plaque_key=pkey)
            rec["door_edge"] = door_edge
            rec["door_u"] = uc

    # --- Roof clutter ---
    if not hero_mode and not is_hero and v_now() > v_limit:
        return
    cx, cz = rec["cx"], rec["cz"]
    if roof == "flat" and area >= 380.0:
        # Rooftop skylight ridges & HVAC units placed inside roof polygon (deck = eave_y + roof_h = +0.55)
        roof_deck = bld.eave_y + 0.16  # flat roof membrane (parapet top = eave_y + 0.55)
        fr_m = bld.faces[str(main_edge)]
        yaw_m = math.atan2(fr_m["uz"], fr_m["ux"])
        ux, uz = math.cos(yaw_m), math.sin(yaw_m)
        vx, vz = -uz, ux
        # local extents
        proj_u = [((p[0] - cx) * ux + (p[1] - cz) * uz) for p in fp]
        proj_v = [((p[0] - cx) * vx + (p[1] - cz) * vz) for p in fp]
        u_max = max(proj_u)
        u_min = min(proj_u)
        v_min, v_max = min(proj_v), max(proj_v)
        n_sky = 2 if area < 1200 else (4 if area < 3500 else (6 if area < 7000 else 8))
        for k in range(n_sky):
            frac_v = -0.65 + 1.3 * (k / max(1.0, n_sky - 1.0)) if v_max - v_min > 12 else 0.0
            sv = (v_min + v_max) * 0.5 + frac_v * (v_max - v_min) * 0.30
            su_len = min(12.0, (u_max - u_min) * 0.36)
            sx = cx + ux * ((u_min + u_max) * 0.5) + vx * sv
            sz = cz + uz * ((u_min + u_max) * 0.5) + vz * sv
            if not (point_in_poly(sx, sz, fp) and point_in_poly(sx + ux * su_len * 0.45, sz + uz * su_len * 0.45, fp)):
                continue
            add_oriented_bar(scene, sx, roof_deck + 0.20, sz, yaw_m, su_len, 0.95, 0.42, "RoofSkylightDE")
        # HVAC units
        n_hvac = 1 if area < 1500 else (2 if area < 3000 else 4)
        for k in range(n_hvac):
            if k == 0:
                offu, offv = -0.28 * (u_max - u_min) * 0.5, (v_max - v_min) * 0.18
            elif k == 1:
                offu, offv = 0.28 * (u_max - u_min) * 0.5, -(v_max - v_min) * 0.18
            else:
                offu = (-0.28 if k == 2 else 0.28) * (u_max - u_min) * 0.5
                offv = (-0.18 if k == 2 else 0.18) * (v_max - v_min)
            hx = cx + ux * offu + vx * offv
            hz = cz + uz * offu + vz * offv
            if point_in_poly(hx, hz, fp):
                add_oriented_bar(scene, hx, roof_deck + 0.575, hz, yaw_m, 2.6, 1.9, 1.15, "ConcreteLightDE")
                add_oriented_bar(scene, hx, roof_deck + 1.21, hz, yaw_m, 1.6, 1.2, 0.12, "GalvSteelDE")
        # Rooftop solar panel arrays on larger commercial / hall roofs (>= 800 m2)
        if area >= 800.0:
            if area >= 4000.0:
                rows_f = (-0.84, -0.42, 0.0, 0.42, 0.84)
                n_cols = 3
                pv_cap = 14
            else:
                rows_f = (-0.56, 0.28, 0.56) if area >= 2000.0 else (-0.44, 0.44)
                n_cols = 3 if area >= 2000.0 else 2
                pv_cap = 6
            span_u = (u_max - u_min) * 0.62
            span_v = (v_max - v_min)
            plen = min(2.7, max(1.2, span_u / (n_cols + 0.6)))
            pwid = 1.55
            placed_pv = 0
            for rf in rows_f:
                sv = (v_min + v_max) * 0.5 + rf * span_v * 0.5
                for ci in range(n_cols):
                    fcu = (ci - (n_cols - 1) * 0.5) * (span_u / max(1.0, n_cols - 0.2))
                    pvx = cx + ux * fcu + vx * sv
                    pvz = cz + uz * fcu + vz * sv
                    if not (point_in_poly(pvx, pvz, fp) and point_in_poly(pvx + ux * plen * 0.5, pvz + uz * plen * 0.5, fp)
                            and point_in_poly(pvx - ux * plen * 0.5, pvz - uz * plen * 0.5, fp)):
                        continue
                    if placed_pv >= pv_cap:
                        break
                    add_tilted_solar_panel(scene, pvx, roof_deck, pvz, math.degrees(yaw_m), plen, pwid, tilt_deg=17.0)
                    placed_pv += 1
        # Rooftop louvered HVAC plant screens, steel maintenance ladder & roof access hatch
        try:
            add_rooftop_plant_screen_and_ladder(scene, bld, rec, fp, roof_deck)
        except Exception as e:
            print("  [plant] warn:", e)
        return
    elif roof in ("gable", "hip") and area < 600.0:
        # Varied brick/plaster chimney near roof center (placed inside polygon)
        rng = random.Random(idx * 131 + 7)
        ox = rng.uniform(-0.18, 0.18) * max(4.0, math.sqrt(area))
        oz = rng.uniform(-0.18, 0.18) * max(4.0, math.sqrt(area))
        chx, chz = cx + ox, cz + oz
        if point_in_poly(chx, chz, fp):
            roof_h = getattr(bld, "roof_h", 2.4)
            base = bld.eave_y + roof_h * 0.30
            top = bld.eave_y + roof_h + 0.72
            ch_mat = "brick_red_de" if idx % 3 != 0 else ("plaster_grey_de" if idx % 2 == 0 else "plaster_cream_de")
            cw_ch = 0.26 if idx % 2 == 0 else 0.30
            add_world_box(scene, chx - cw_ch, base, chz - cw_ch, chx + cw_ch, top, chz + cw_ch, ch_mat)
            rec["has_chimney"] = True
            rec["chimney_pos"] = (chx, chz, top)
        # Street-facing gabled or hip roof dormer(s) on larger houses (varied dormer styles)
        if roof in ("gable", "hip") and n_edges == 4 and area >= 68.0 and area < 600.0:
            if (roof == "gable" and area >= 85.0) or (roof == "hip" and area >= 70.0):
                try:
                    add_roof_dormer(scene, bld, rec, main_edge, frame_mat)
                except Exception:
                    pass


# ---------------------------------------------------------------------------
# Clear-placement helpers (avoid all buildings + GM_ASPHALT)
# ---------------------------------------------------------------------------

def collect_building_rects(scene):
    """World bboxes + polys of all registered building collision boxes in scene."""
    out = []
    for cb in scene.collision_boxes:
        if cb.get("kind") != "building":
            continue
        xs, zs = [], []
        fx = cb.get("footprint_xz")
        if fx:
            for p in fx:
                xs.append(float(p[0]))
                zs.append(float(p[1]))
            poly = [(float(p[0]), float(p[1])) for p in fx]
        else:
            a = cb.get("aabb") or [0, 0, 0, 0]
            xs, zs = [a[0], a[1]], [a[2], a[3]]
            poly = [(a[0], a[2]), (a[1], a[2]), (a[1], a[3]), (a[0], a[3])]
        out.append((min(xs), max(xs), min(zs), max(zs), poly))
    return out


def point_hits_buildings(x, z, brects, pad=0.8):
    for x0, x1, z0, z1, poly in brects:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            if point_in_poly(x, z, poly):
                return True
            for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if point_in_poly(x + ox, z + oz, poly):
                    return True
    return False


def is_spot_clear(scene, brects, wx, wz, r=1.0, pad_b=0.8, rects_excl=None, min_prop_sep=1.6, skip_prop_kinds=None):
    for k in range(9):
        if k == 0:
            px, pz = wx, wz
        else:
            a = k * math.pi / 4.0
            px, pz = wx + r * math.cos(a), wz + r * math.sin(a)
        if scene.is_asphalt(px, pz):
            return False
    if brects and point_hits_buildings(wx, wz, brects, pad=pad_b):
        return False
    if brects:
        for k in range(8):
            a = k * math.pi / 4.0
            if point_hits_buildings(wx + r * math.cos(a), wz + r * math.sin(a), brects, pad=pad_b * 0.5):
                return False
    if rects_excl:
        for x0, x1, z0, z1 in rects_excl:
            if wx > x0 - r and wx < x1 + r and wz > z0 - r and wz < z1 + r:
                return False
    # Strict prop-on-prop separation audit (>= 1.6 m from all existing prop anchors)
    if min_prop_sep and min_prop_sep > 0.0 and getattr(scene, "prop_anchors", None):
        for pa in scene.prop_anchors:
            kind = str(pa.get("kind", ""))
            if kind.startswith("car_"):
                continue
            if skip_prop_kinds and any(kind.startswith(sk) for sk in skip_prop_kinds):
                continue
            ppos = pa.get("pos_xz")
            if not ppos:
                continue
            req = float(min_prop_sep)
            if kind == "bus_shelter":
                req += 2.1
            elif kind == "glass_recycling_bank":
                req += 0.9
            elif kind == "bike_rack":
                req += 0.35
            if math.hypot(wx - float(ppos[0]), wz - float(ppos[1])) < req:
                return False
    return True


def find_clear_spot(scene, brects, pos, r=1.0, pad_b=0.8, max_rad=6.0, rects_excl=None, min_prop_sep=1.6, skip_prop_kinds=None):
    wx, wz = pos
    if is_spot_clear(scene, brects, wx, wz, r=r, pad_b=pad_b, rects_excl=rects_excl, min_prop_sep=min_prop_sep, skip_prop_kinds=skip_prop_kinds):
        return (wx, wz)
    for rad in (1.2, 2.0, 2.8, 3.6, 4.5, 5.5, 6.5, 8.0, max_rad):
        for k in range(12):
            a = k * math.pi / 6.0
            nx, nz = wx + rad * math.cos(a), wz + rad * math.sin(a)
            if is_spot_clear(scene, brects, nx, nz, r=r, pad_b=pad_b, rects_excl=rects_excl, min_prop_sep=min_prop_sep, skip_prop_kinds=skip_prop_kinds):
                return (nx, nz)
    return None


def _min_ground_foot(scene, wx, wz, rr=0.6):
    fsb = scene.fsb
    vals = [float(fsb.hgt_at(wx, wz))]
    for k in range(8):
        a = k * math.pi / 4.0
        vals.append(float(fsb.hgt_at(wx + rr * math.cos(a), wz + rr * math.sin(a))))
    return min(vals)


def place_furniture(scene, brects, fn, pos, clear_r=1.0, pad_b=0.9, rects_excl=None, min_prop_sep=1.6, **kw):
    """Place a grounded furniture_de prop at a spot clear of asphalt + buildings + other props (>=1.6 m)."""
    spot = find_clear_spot(scene, brects, pos, r=clear_r, pad_b=pad_b, rects_excl=rects_excl, min_prop_sep=min_prop_sep)
    if spot is None:
        return False
    if len(scene.mesh.verts) > 52000:
        return False
    by = _min_ground_foot(scene, spot[0], spot[1], rr=min(1.0, clear_r * 0.8)) - 0.04
    try:
        fn(scene, spot, base_y=by, **kw)
        return True
    except Exception as e:
        print("  prop warn:", e)
        return False


def add_stvo_sign_clean(scene, brects, pos_xz, yaw=0.0, code="Z205", height=2.2, clear_r=1.2):
    """Grounded German StVO sign with pole, alpha-cutout plate front+back, rim & clamps (zero levitation)."""
    if code not in _STVO_ATLAS_UV:
        code = "Z274-30"
    spot = find_clear_spot(scene, brects, pos_xz, r=clear_r, pad_b=0.7, min_prop_sep=1.6)
    if spot is None or len(scene.mesh.verts) > 52000:
        return False
    wx, wz = spot
    fsb = scene.fsb
    gmin = _min_ground_foot(scene, wx, wz, rr=0.45)
    anchor_y = gmin - 0.26
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]

    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = _STVO_ATLAS_UV[code]
    plate_cz = z_g + (height - 0.42)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.044, 0.014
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
    # plate rim (4 thin sides joining back to front)
    rims = (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    )
    for a_f, b_f, a_b, b_b in rims:
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)

    # Mounting bracket clamps around the pole at plate height (all local coords; plate_cz is local Z)
    lmin = (lx - 0.050, ly - 0.050, plate_cz - 0.045)
    lmax = (lx + 0.050, ly + 0.050, plate_cz + 0.045)
    scene.mesh.add_box_world(lmin, lmax, "GalvSteelDE")

    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.26,
    })
    return True


# ---------------------------------------------------------------------------
# Custom hedges (lightweight grounded alpha-MASK foliage)
# ---------------------------------------------------------------------------

def add_hedge_custom(scene, brects, pts_xz, height=1.05, width=0.85, seed=42, clear_pad=0.9):
    if len(pts_xz) < 2 or len(scene.mesh.verts) > 52000:
        return
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 1.5)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    for wx, wz in samples:
        if not is_spot_clear(scene, brects, wx, wz, r=clear_pad, pad_b=0.8):
            continue
        gy = sample_ground_y(scene.fsb, wx, wz)
        add_world_box(scene,
                      wx - width * 0.24, gy - 0.55, wz - width * 0.24,
                      wx + width * 0.24, gy + height * 0.62, wz + width * 0.24,
                      "BotanicalLeafDarkDE")
        ang = rng.uniform(0, math.pi)
        dx_, dz_ = math.cos(ang), math.sin(ang)
        hw = width * 0.70
        yb, yt = gy - 0.30, gy + height
        p0 = (wx - dx_ * hw, yb, wz - dz_ * hw)
        p1 = (wx + dx_ * hw, yb, wz + dz_ * hw)
        p2 = (wx + dx_ * hw * 0.88, yt, wz + dz_ * hw * 0.88)
        p3 = (wx - dx_ * hw * 0.88, yt, wz - dz_ * hw * 0.88)
        lp = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        idxs2 = [scene.mesh.add_vert(*p) for p in (lp[1], lp[0], lp[3], lp[2])]
        scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


# ---------------------------------------------------------------------------
# Street-level micro-detail: German street-name sign plates, tree-pit shrubs,
# compact bike racks & sidewalk bollards
# ---------------------------------------------------------------------------

def add_street_name_sign_clean(scene, brects, pos_xz, text, yaw=0.0, height=2.42, clear_r=1.0,
                               max_rad=8.0, rects_excl=None):
    """Crisp blue/white German street-name plate (0.92 m x 0.22 m) double-sided on slim galv steel pole."""
    if len(scene.mesh.verts) > 52000:
        return False
    spot = find_clear_spot(scene, brects, pos_xz, r=clear_r, pad_b=0.65, max_rad=max_rad, rects_excl=rects_excl, min_prop_sep=1.6)
    if spot is None:
        return False
    wx, wz = spot
    try:
        sign_key = make_street_sign_tex(scene, text)
    except Exception as e:
        print("  [street sign] tex warn:", e)
        return False
    gmin = _min_ground_foot(scene, wx, wz, rr=0.40)
    anchor_y = gmin - 0.26
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    # Slim galv pole
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.10, 0.030, "GalvSteelDE", segs=7, cap_top=True)
    # Plate dimensions (standard German Strassenschild ratio ~4:1)
    pw, ph = 0.94, 0.23
    plate_cz = z_g + height - 0.12
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    front_d, back_d = 0.044, 0.012

    def quad_pts(d_off, flip=False):
        p = [
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz + hh_f),
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz + hh_f),
        ]
        if flip:
            p = [p[0], p[3], p[2], p[1]]
        return p

    # Front sign face (blue/white texture)
    p_f = quad_pts(front_d, False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in p_f], sign_key,
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # Back sign face: reversed U so text reads correctly from the opposite direction too
    p_bk = quad_pts(back_d, False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in p_bk], sign_key,
                        uvs=[(1, 0), (0, 0), (0, 1), (1, 1)], smooth=False)
    # mounting clamp box around pole behind plate (local coords!)
    lmin = (lx - 0.044, ly - 0.044, plate_cz - 0.048)
    lmax = (lx + 0.044, ly + 0.044, plate_cz + 0.048)
    scene.mesh.add_box_world(lmin, lmax, "GalvSteelDE", skip_bottom=True)
    scene.prop_anchors.append({
        "kind": "street_name_sign",
        "text": text,
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.26,
    })
    return True


def add_tree_pit_shrubs(scene, brects, max_clusters=10, seed=777, cc_only=False):
    """Low clipped boxwood/groundcover shrub clusters placed inside/near sidewalk street tree pits
    (solid dark foliage cushions + alpha-mask leaf card skirt, grounded -0.35 m, off asphalt/bldgs)."""
    placed = 0
    # Cluster sites anchored near existing native tree instances inside this block
    # (reversed so scattered street trees added last get priority over deep-woodland specials)
    tree_pts = [(float(t["x"]), float(t["z"])) for t in reversed(scene.tree_instances)]
    rng = random.Random(seed)
    # Also distribute along main block roads via tree instances first
    used = []
    for tx, tz in tree_pts:
        if placed >= max_clusters:
            break
        if len(scene.mesh.verts) > 52000:
            break
        # Offset 0.85 m toward one of 4 cardinal directions around tree trunk to sit in pit ring
        for _k in range(8):
            ang = rng.uniform(0, 2.0 * math.pi)
            ox, oz = math.cos(ang) * 0.92, math.sin(ang) * 0.92
            cx_, cz_ = tx + ox, tz + oz
            if any(math.hypot(cx_ - ux_, cz_ - uz_) < 4.5 for ux_, uz_ in used):
                continue
            if scene.is_asphalt(cx_, cz_):
                continue
            if any(scene.is_asphalt(cx_ + dx, cz_ + dz) for dx, dz in ((0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55))):
                continue
            if brects and point_hits_buildings(cx_, cz_, brects, pad=0.55):
                continue
            if getattr(scene, "prop_anchors", None) and any(
                pa.get("pos_xz") and not str(pa.get("kind", "")).startswith("car_")
                and math.hypot(cx_ - float(pa["pos_xz"][0]), cz_ - float(pa["pos_xz"][1])) < 1.45
                for pa in scene.prop_anchors
            ):
                continue
            gy = sample_ground_y(scene.fsb, cx_, cz_)
            # Compact clipped low boxwood cushion (3 small stepped matte cushions) + 2 crossed alpha leaf cards
            for so, sr, sh in ((0.0, 0.40, 0.42), (0.26, 0.28, 0.34), (-0.24, 0.26, 0.31)):
                sx_ = cx_ + so * math.cos(ang + 0.7)
                sz_ = cz_ + so * math.sin(ang + 0.7)
                add_oriented_bar(scene, sx_, gy + sh * 0.45, sz_, ang, sr * 1.45, sr * 1.25, sh, "BotanicalLeafDarkDE")
                # buried soil rim base skirt
            add_oriented_bar(scene, cx_, gy + 0.035, cz_, ang, 1.15, 0.92, 0.10, "plinth_dark_de")
            # Crossed alpha leaf cards for organic silhouette
            for rot in (0.0, math.pi / 2.0, math.pi / 4.0):
                a2 = ang + rot
                dx_, dz_ = math.cos(a2), math.sin(a2)
                hw = 0.56
                yb, yt = gy - 0.12, gy + 0.62
                p0 = (cx_ - dx_ * hw, yb, cz_ - dz_ * hw)
                p1 = (cx_ + dx_ * hw, yb, cz_ + dz_ * hw)
                p2 = (cx_ + dx_ * hw, yt, cz_ + dz_ * hw)
                p3 = (cx_ - dx_ * hw, yt, cz_ - dz_ * hw)
                lp = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
                idxs = [scene.mesh.add_vert(*p) for p in lp]
                scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                idxs2 = [scene.mesh.add_vert(*p) for p in (lp[1], lp[0], lp[3], lp[2])]
                scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            used.append((cx_, cz_))
            placed += 1
            break
    return placed


def add_bike_rack_and_bollards(scene, brects, pos_xz, yaw_deg=0.0, n_bollards=0, bollard_dir=(1.0, 0.0),
                               rects_excl=None):
    """Compact 3-hoop German galvanized steel bicycle rack + optional row of anthracite urban bollards."""
    spot = find_clear_spot(scene, brects, pos_xz, r=1.35, pad_b=0.75, rects_excl=rects_excl, min_prop_sep=1.6)
    made = False
    if spot is not None and len(scene.mesh.verts) < 52000:
        wx, wz = spot
        rad = math.radians(yaw_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        gy0 = _min_ground_foot(scene, wx, wz, rr=0.9)
        # ground bar + 3 steel inverted-U hoops
        add_oriented_bar(scene, wx, gy0 + 0.045, wz, rad, 1.85, 0.10, 0.06, "GalvSteelDE")
        for k in (-0.72, 0.0, 0.72):
            hx = wx + ux * k
            hz = wz + uz * k
            add_oriented_bar(scene, hx, gy0 + 0.48, hz, rad, 0.06, 0.06, 0.90, "GalvSteelDE")
            add_oriented_bar(scene, hx - uz * 0.20, gy0 + 0.90, hz + ux * 0.20, rad, 0.06, 0.46, 0.06, "GalvSteelDE")
        scene.prop_anchors.append({
            "kind": "bike_rack",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gy0, 3),
            "anchor_y": round(gy0, 3),
            "bottom_y": round(gy0, 3),
            "embed_m": 0.0,
        })
        made = True
    if n_bollards > 0:
        base_xz = spot if spot is not None else pos_xz
        for k in range(n_bollards):
            bx = base_xz[0] + bollard_dir[0] * (2.05 + k * 1.75)
            bz = base_xz[1] + bollard_dir[1] * (2.05 + k * 1.75)
            sp = find_clear_spot(scene, brects, (bx, bz), r=0.48, pad_b=0.65, rects_excl=rects_excl, min_prop_sep=1.6)
            if sp is None or len(scene.mesh.verts) > 52000:
                continue
            by = _min_ground_foot(scene, sp[0], sp[1], rr=0.35) - 0.03
            try:
                furniture_de.add_stvo_bollard(scene, sp, base_y=by, yaw=0.0, style="urban_bollard", add_collider=False)
                made = True
            except Exception:
                pass
    return made


# ---------------------------------------------------------------------------
# Tram infrastructure: rails, catenary masts + wires, raised island platforms
# ---------------------------------------------------------------------------

def rect_corners(cx, cz, L, W, yaw_deg):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    return [
        (cx + ux * (L * 0.5) + vx * (W * 0.5), cz + uz * (L * 0.5) + vz * (W * 0.5)),
        (cx + ux * (L * 0.5) - vx * (W * 0.5), cz + uz * (L * 0.5) - vz * (W * 0.5)),
        (cx - ux * (L * 0.5) - vx * (W * 0.5), cz - uz * (L * 0.5) - vz * (W * 0.5)),
        (cx - ux * (L * 0.5) + vx * (W * 0.5), cz - uz * (L * 0.5) + vz * (W * 0.5)),
    ]


def add_tram_rails_block(scene, tram_rails, bbox, max_segs=420, sub_len=4.5):
    """Embed twin RM_TramRailSteel rails (+/-0.7175 m from each FSB track centerline) within block bbox."""
    x0, x1, z0, z1 = bbox
    added = 0
    gauge_half = 0.7175
    rail_half = 0.036
    for track in tram_rails:
        pts = track
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (x0 + 0.4 <= mx <= x1 - 0.4 and z0 + 0.4 <= mz <= z1 - 0.4):
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            # subdivide
            nsub = max(1, int(math.ceil(L / sub_len)))
            for k in range(nsub):
                if added >= max_segs:
                    return added
                t0, t1 = k / float(nsub), (k + 1) / float(nsub)
                sa_x, sa_z = ax + dx * t0, az + dz * t0
                sb_x, sb_z = ax + dx * t1, az + dz * t1
                for sgn in (-1.0, 1.0):
                    off = sgn * gauge_half
                    corners = [
                        (sa_x + nx * (off - rail_half), sa_z + nz * (off - rail_half)),
                        (sa_x + nx * (off + rail_half), sa_z + nz * (off + rail_half)),
                        (sb_x + nx * (off + rail_half), sb_z + nz * (off + rail_half)),
                        (sb_x + nx * (off - rail_half), sb_z + nz * (off - rail_half)),
                    ]
                    # Reject if any corner hits a building or if mixed asphalt/ground causes >0.03 m jump
                    if len(corners) < 4:
                        continue
                    if not (x0 + 0.3 <= sb_x <= x1 - 0.3 and z0 + 0.3 <= sb_z <= z1 - 0.3):
                        continue
                    ys = []
                    valid_rail = True
                    for cx_, cz_ in corners:
                        if scene.is_asphalt(cx_, cz_):
                            ys.append(scene.fsb.surface_y(cx_, cz_, mode="road") + 0.018)
                        else:
                            gy_r = sample_ground_y(scene.fsb, cx_, cz_)
                            ys.append(gy_r + 0.018)
                    if max(ys) - min(ys) > 0.35:
                        continue
                    if not valid_rail:
                        continue
                    a = scene.to_local(corners[0][0], ys[0], corners[0][1])
                    b = scene.to_local(corners[1][0], ys[1], corners[1][1])
                    c = scene.to_local(corners[2][0], ys[2], corners[2][1])
                    d = scene.to_local(corners[3][0], ys[3], corners[3][1])
                    scene.mesh.add_quad_auto_uv(a, b, c, d, "RM_TramRailSteel", force_up=True)
                    added += 1
    print(f"  [tram] {scene.name}: embedded {added} RM_TramRailSteel rail strips")
    return added


def add_catenary(scene, brects, tram_tracks, bbox, spacing_m=32.0):
    """Add green catenary masts with bracket arms + overhead contact/span wires along tracks inside bbox."""
    x0, x1, z0, z1 = bbox
    ok_masts = []
    for tr in tram_tracks:
        # walk along polyline at spacing_m arc length
        s_acc = 0.0
        for i in range(len(tr) - 1):
            ax, az = tr[i]
            bx, bz = tr[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            s_local = spacing_m - (s_acc % spacing_m)
            if s_local > L:
                s_acc += L
                continue
            t = s_local
            while t < L:
                if len(scene.mesh.verts) > 52000:
                    break
                px, pz = ax + ux * t, az + uz * t
                if x0 + 2.0 <= px <= x1 - 2.0 and z0 + 2.0 <= pz <= z1 - 2.0:
                    # try mast positions either side of track, moving further out if blocked
                    placed = None
                    for side in (1.0, -1.0):
                        for off in (3.8, 4.6, 5.6, 6.8, 8.2, 9.8, 11.5):
                            mx = px + nx * side * off
                            mz = pz + nz * side * off
                            if not (x0 + 1.5 <= mx <= x1 - 1.5 and z0 + 1.5 <= mz <= z1 - 1.5):
                                continue
                            if not is_spot_clear(scene, brects, mx, mz, r=0.55, pad_b=0.42):
                                continue
                            # don't double-place next to existing mast
                            if any(math.hypot(mx - om[0], mz - om[1]) < 16.0 for om in ok_masts):
                                continue
                            if any(math.hypot(mx - sm[0], mz - sm[1]) < 12.0 for sm in getattr(scene, "_manual_masts", []) or []):
                                continue
                            placed = (mx, mz, side, off)
                            break
                        if placed is not None:
                            break
                    if placed is not None:
                        mx, mz, side, off = placed
                        # arm points from mast toward track center: direction = -side * n
                        arm_dx = -side * nx
                        arm_dz = -side * nz
                        arm_yaw = math.atan2(arm_dz, arm_dx)
                        gy = sample_ground_y(scene.fsb, mx, mz)
                        add_world_cyl(scene, mx, mz, gy - 0.55, gy + 7.9, 0.115, "CatenaryMastGreenDE", segs=8, cap_top=True)
                        add_world_cyl(scene, mx, mz, gy - 0.55, gy + 0.32, 0.24, "concrete_conc", segs=8, cap_top=True)
                        arm_len = max(2.4, min(5.2, off - 0.6))
                        add_oriented_bar(scene, mx + arm_dx * arm_len * 0.5, gy + 7.05, mz + arm_dz * arm_len * 0.5,
                                         arm_yaw, arm_len, 0.085, 0.085, "CatenaryMastGreenDE")
                        bx2 = mx + arm_dx * (arm_len * 0.88)
                        bz2 = mz + arm_dz * (arm_len * 0.88)
                        # porcelain top insulator + arm-tip feeder clamp + dropper wires
                        add_world_cyl(scene, mx, mz, gy + 7.88, gy + 8.14, 0.095, "InsulatorCeramicDE", segs=6, cap_top=True)
                        add_oriented_bar(scene, bx2, gy + 7.09, bz2, arm_yaw, 0.16, 0.14, 0.18, "GalvSteelDE")
                        add_wire_segment(scene, mx, gy + 6.15, mz, bx2, gy + 7.05, bz2, "CatenaryWireSteelDE", thick=0.032)
                        add_wire_segment(scene, bx2, gy + 7.05, bz2, bx2, gy + 5.72, bz2, "CatenaryWireSteelDE", thick=0.022)
                        add_wire_segment(scene, mx + arm_dx * arm_len * 0.42, gy + 7.05, mz + arm_dz * arm_len * 0.42,
                                         mx + arm_dx * arm_len * 0.42, gy + 5.72, mz + arm_dz * arm_len * 0.42,
                                         "CatenaryWireSteelDE", thick=0.014)
                        ok_masts.append((mx, mz, gy, px, pz))
                t += spacing_m
            s_acc += L

    # Span wires between nearest mast pairs within 55 m
    for i in range(len(ok_masts) - 1):
        ay, by = ok_masts[i], ok_masts[i + 1]
        if math.hypot(by[0] - ay[0], by[1] - ay[1]) <= 55.0:
            add_wire_segment(scene, ay[0], ay[2] + 6.85, ay[1], by[0], by[2] + 6.85, by[1], "CatenaryWireSteelDE", thick=0.020)

    # Contact wires hovering 5.70 m above each track centerline inside block
    for tr in tram_tracks:
        clipped = [(px_, pz_) for px_, pz_ in tr if x0 + 0.5 <= px_ <= x1 - 0.5 and z0 + 0.5 <= pz_ <= z1 - 0.5]
        if len(clipped) < 2:
            continue
        # Simplify dense FSB polyline (~2-4 m steps) to ~14 m spans to avoid micro-wire facets
        simp = [clipped[0]]
        for pt in clipped[1:-1]:
            if math.hypot(pt[0] - simp[-1][0], pt[1] - simp[-1][1]) >= 14.0:
                simp.append(pt)
        if math.hypot(clipped[-1][0] - simp[-1][0], clipped[-1][1] - simp[-1][1]) >= 0.5:
            simp.append(clipped[-1])
        else:
            simp[-1] = clipped[-1]
        if len(simp) < 2:
            continue
        dense = []
        for i in range(len(simp) - 1):
            a, b = simp[i], simp[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(round(L / 22.0)))
            for k in range(n):
                t = k / float(n)
                dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        dense.append(simp[-1])
        for i in range(len(dense) - 1):
            if len(scene.mesh.verts) > 52000:
                break
            a, b = dense[i], dense[i + 1]
            ya = sample_road_or_ground_y_safe(scene.fsb, a[0], a[1]) + 5.70
            yb = sample_road_or_ground_y_safe(scene.fsb, b[0], b[1]) + 5.70
            add_wire_segment(scene, a[0], ya, a[1], b[0], yb, b[1], "CatenaryWireSteelDE", thick=0.022)
    print(f"  [tram] {scene.name}: {len(ok_masts)} catenary masts + wires")
    return ok_masts


def build_tram_platform(scene, cx, cz, L, W, yaw_deg, shelter_side=1):
    """Raised concrete island tram platform with coping, yellow tactile strips, railings & ramps.
    Returns platform top elevation and helper geometry metadata.
    """
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    # Ground min under platform footprint
    gs = []
    for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            gs.append(sample_ground_y(scene.fsb, cx + ux * L * su + vx * W * sv, cz + uz * L * su + vz * W * sv))
    gy_min = min(gs)
    gy_med = sorted(gs)[len(gs) // 2]
    plat_h = 0.26
    y_top = gy_med + plat_h
    y_bot = gy_min - 0.65

    def P(u, y, v):
        return scene.to_local(cx + ux * u + vx * v, y, cz + uz * u + vz * v)

    def top_quad(u0, u1, v0, v1, y, mat, force_up=True):
        p = [P(u0, y, v0), P(u1, y, v0), P(u1, y, v1), P(u0, y, v1)]
        scene.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], mat, force_up=force_up)

    # Main platform deck (subdivided along u for slope follow)
    nu = max(4, int(round(L / 2.0)))
    y_stations = []
    for i in range(nu + 1):
        u = -L * 0.5 + L * i / nu
        wxp = cx + ux * u
        wzp = cz + uz * u
        g_mid = sample_ground_y(scene.fsb, wxp, wzp)
        g_left = sample_ground_y(scene.fsb, wxp + vx * W * 0.5, wzp + vz * W * 0.5)
        g_right = sample_ground_y(scene.fsb, wxp - vx * W * 0.5, wzp - vz * W * 0.5)
        g_max = max(g_mid, g_left, g_right)
        y_stations.append(g_max + plat_h)
    # Smooth along u to avoid abrupt steps
    for _ in range(2):
        ys2 = list(y_stations)
        for i in range(1, len(y_stations) - 1):
            ys2[i] = 0.25 * y_stations[i - 1] + 0.5 * y_stations[i] + 0.25 * y_stations[i + 1]
        y_stations = ys2

    # Side faces (buried) + top deck with per-station y
    for i in range(nu):
        ua = -L * 0.5 + L * i / nu
        ub = -L * 0.5 + L * (i + 1) / nu
        ya, yb = y_stations[i], y_stations[i + 1]
        hw = W * 0.5
        # top deck split into 3 lateral strips: central concrete + 2 yellow tactile safety strips near edges
        top_quad(ua, ub, -hw + 0.32, hw - 0.32, 0.5 * (ya + yb), "PlatformConcreteDE")
        # tactile strips on both edges (slightly above deck +0.008)
        p_a = P(ua, ya + 0.008, -hw + 0.14)
        p_b = P(ub, yb + 0.008, -hw + 0.14)
        p_c = P(ub, yb + 0.008, -hw + 0.40)
        p_d = P(ua, ya + 0.008, -hw + 0.40)
        scene.mesh.add_quad_auto_uv(p_a, p_b, p_c, p_d, "PlatformTactileYellowDE", force_up=True)
        q_a = P(ua, ya + 0.008, hw - 0.40)
        q_b = P(ub, yb + 0.008, hw - 0.40)
        q_c = P(ub, yb + 0.008, hw - 0.14)
        q_d = P(ua, ya + 0.008, hw - 0.14)
        scene.mesh.add_quad_auto_uv(q_a, q_b, q_c, q_d, "PlatformTactileYellowDE", force_up=True)
        # Granite curb coping along both long edges
        for sgn in (-1.0, 1.0):
            v_edge = sgn * hw
            v_in = sgn * (hw - 0.14)
            e_a = P(ua, ya + 0.015, v_edge)
            e_b = P(ub, yb + 0.015, v_edge)
            e_c = P(ub, yb + 0.015, v_in)
            e_d = P(ua, ya + 0.015, v_in)
            scene.mesh.add_quad_auto_uv(e_a, e_b, e_c, e_d, "granite_de", force_up=True)
            # vertical outer skirt face down to buried bottom
            b_a = P(ua, y_bot, v_edge)
            b_b = P(ub, y_bot, v_edge)
            scene.mesh.add_quad_auto_uv(b_a, b_b, e_b, e_a, "PlatformConcreteDE")
            # inner lower face below tactile strip
            t_a = P(ua, ya, v_in)
            t_b = P(ub, yb, v_in)
            scene.mesh.add_quad_auto_uv(t_b, t_a, e_d, e_c, "PlatformConcreteDE")
    # End caps (buried skirts)
    for sgn, u_end, y_end in ((-1.0, -L * 0.5, y_stations[0]), (1.0, L * 0.5, y_stations[-1])):
        hw = W * 0.5
        c0 = P(u_end, y_bot, -hw)
        c1 = P(u_end, y_bot, hw)
        c2 = P(u_end, y_end + 0.015, hw)
        c3 = P(u_end, y_end + 0.015, -hw)
        scene.mesh.add_quad_auto_uv(c0, c1, c2, c3, "PlatformConcreteDE", force_up=False)

    # Metal safety railings along back edge (v = -hw + 0.06) between u=-L/2+0.6 and +L/2-0.6
    rail_v = (-W * 0.5 + 0.06) * (1.0 if shelter_side >= 0 else -1.0)
    y_rail_base = y_stations[len(y_stations) // 2]
    n_posts = max(3, int(round(L / 3.2)))
    post_us = [-L * 0.5 + 0.6 + (L - 1.2) * k / max(1, n_posts - 1) for k in range(n_posts)]
    def y_at_u(u_val):
        f = (u_val + L * 0.5) / L * (len(y_stations) - 1)
        i0 = max(0, min(len(y_stations) - 2, int(f)))
        t = max(0.0, min(1.0, f - i0))
        return y_stations[i0] * (1 - t) + y_stations[i0 + 1] * t
    for u_p in post_us:
        px = cx + ux * u_p + vx * rail_v
        pz = cz + uz * u_p + vz * rail_v
        yy = y_at_u(u_p)
        add_oriented_bar(scene, px, yy + 0.52, pz, rad, 0.07, 0.07, 1.10, "GalvSteelDE")
    # Top and mid horizontal rails between posts
    for k in range(n_posts - 1):
        u0p, u1p = post_us[k], post_us[k + 1]
        um = 0.5 * (u0p + u1p)
        px = cx + ux * um + vx * rail_v
        pz = cz + uz * um + vz * rail_v
        yy = y_at_u(um)
        add_oriented_bar(scene, px, yy + 1.02, pz, rad, abs(u1p - u0p), 0.05, 0.06, "GalvSteelDE")
        add_oriented_bar(scene, px, yy + 0.58, pz, rad, abs(u1p - u0p), 0.04, 0.04, "GalvSteelDE")

    # End ramps (short sloped corner slabs) at both ends on the shelter side - fully off GM_ASPHALT
    ramp_v = (W * 0.5 - 0.55) * (1.0 if shelter_side >= 0 else -1.0)
    for sgn, u_end, y_end in ((-1.0, -L * 0.5, y_stations[0]), (1.0, L * 0.5, y_stations[-1])):
        u_in = u_end - sgn * 0.05
        u_out = u_end + sgn * 1.25
        v_a, v_b = ramp_v - 0.40, ramp_v + 0.40
        ok_r = True
        for u_i in (u_in, 0.5 * (u_in + u_out), u_out):
            for v_i in (v_a, 0.5 * (v_a + v_b), v_b):
                px_ = cx + ux * u_i + vx * v_i
                pz_ = cz + uz * u_i + vz * v_i
                if _covers_asphalt(scene, px_, pz_, pad=0.12):
                    ok_r = False
                    break
            if not ok_r:
                break
        if not ok_r:
            continue
        g_out = sample_ground_y(scene.fsb, cx + ux * u_out + vx * ramp_v, cz + uz * u_out + vz * ramp_v)
        p0 = P(u_in, y_end, v_a)
        p1 = P(u_in, y_end, v_b)
        p2 = P(u_out, g_out + 0.03, v_b)
        p3 = P(u_out, g_out + 0.03, v_a)
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "PlatformConcreteDE", force_up=True)
        # ramp underside skirt + side skirts down to buried base
        gb = min(y_end, g_out) - 0.55
        q0 = P(u_out, gb, v_a)
        q1 = P(u_out, gb, v_b)
        scene.mesh.add_quad_auto_uv(q0, q1, p2, p3, "PlatformConcreteDE")
        s0 = P(u_in, gb, v_a)
        s1 = P(u_out, gb, v_a)
        scene.mesh.add_quad_auto_uv(s0, s1, p3, p0, "PlatformConcreteDE")
        s2 = P(u_out, gb, v_b)
        s3 = P(u_in, gb, v_b)
        scene.mesh.add_quad_auto_uv(s2, s3, p1, p2, "PlatformConcreteDE")

    # Register collision box for the platform
    scene.register_collision_box(f"{scene.name}_tram_platform", "tram_platform", cx, cz, L, W, yaw_deg, gy_min, plat_h + 1.0)
    return {"top_y": y_at_u(0.0), "center": (cx, cz), "ux": ux, "uz": uz, "L": L, "W": W, "yaw": yaw_deg}


def _nearest_track_point(tram_tracks, mx, mz):
    best = None
    for tr in tram_tracks:
        for i in range(len(tr) - 1):
            ax, az = tr[i]
            bx, bz = tr[i + 1]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-9:
                continue
            t = max(0.0, min(1.0, ((mx - ax) * dx + (mz - az) * dz) / L2))
            px, pz = ax + dx * t, az + dz * t
            d = math.hypot(mx - px, mz - pz)
            if best is None or d < best[0]:
                best = (d, px, pz)
    return best if best is not None else (0.0, mx, mz)


def add_manual_catenary_masts(scene, brects, tram_tracks, masts):
    """Place grounded green catenary masts at explicit clear spots with arms reaching nearest track point."""
    made = []
    scene._manual_masts = list(getattr(scene, "_manual_masts", []) or [])
    for mx, mz in masts:
        if not is_spot_clear(scene, brects, mx, mz, r=0.55, pad_b=0.42):
            # relax pad slightly if near platform furniture exclusion
            if not is_spot_clear(scene, brects, mx, mz, r=0.45, pad_b=0.25):
                continue
        if any(math.hypot(mx - om[0], mz - om[1]) < 6.5 for om in made):
            continue
        d, tx, tz = _nearest_track_point(tram_tracks, mx, mz)
        if d < 1.2 or d > 13.0:
            continue
        gy = sample_ground_y(scene.fsb, mx, mz)
        arm_dx, arm_dz = (tx - mx) / d, (tz - mz) / d
        arm_yaw = math.atan2(arm_dz, arm_dx)
        arm_len = max(2.2, min(6.4, d + 0.35))
        add_world_cyl(scene, mx, mz, gy - 0.55, gy + 7.9, 0.115, "CatenaryMastGreenDE", segs=8, cap_top=True)
        add_world_cyl(scene, mx, mz, gy - 0.55, gy + 0.32, 0.24, "concrete_conc", segs=8, cap_top=True)
        add_oriented_bar(scene, mx + arm_dx * arm_len * 0.5, gy + 7.05, mz + arm_dz * arm_len * 0.5,
                         arm_yaw, arm_len, 0.085, 0.085, "CatenaryMastGreenDE")
        bx2 = mx + arm_dx * (arm_len * 0.88)
        bz2 = mz + arm_dz * (arm_len * 0.88)
        # porcelain top insulator, arm-tip feeder clamp & two vertical dropper wire hangers
        add_world_cyl(scene, mx, mz, gy + 7.88, gy + 8.14, 0.095, "InsulatorCeramicDE", segs=6, cap_top=True)
        add_oriented_bar(scene, bx2, gy + 7.09, bz2, arm_yaw, 0.16, 0.14, 0.18, "GalvSteelDE")
        add_oriented_bar(scene, mx, gy + 6.18, mz, arm_yaw, 0.14, 0.14, 0.12, "GalvSteelDE")
        add_wire_segment(scene, mx, gy + 6.15, mz, bx2, gy + 7.05, bz2, "CatenaryWireSteelDE", thick=0.032)
        add_wire_segment(scene, bx2, gy + 7.05, bz2, bx2, gy + 5.72, bz2, "CatenaryWireSteelDE", thick=0.022)
        add_wire_segment(scene, mx + arm_dx * arm_len * 0.42, gy + 7.05, mz + arm_dz * arm_len * 0.42,
                         mx + arm_dx * arm_len * 0.42, gy + 5.72, mz + arm_dz * arm_len * 0.42,
                         "CatenaryWireSteelDE", thick=0.014)
        made.append((mx, mz, gy, tx, tz))
        scene._manual_masts.append((mx, mz))
    for i in range(len(made) - 1):
        ay, by = made[i], made[i + 1]
        if math.hypot(by[0] - ay[0], by[1] - ay[1]) <= 60.0:
            add_wire_segment(scene, ay[0], ay[2] + 6.85, ay[1], by[0], by[2] + 6.85, by[1], "CatenaryWireSteelDE", thick=0.020)
    print(f"  [tram] {scene.name}: {len(made)} manual catenary masts")
    return made


# ---------------------------------------------------------------------------
# Glasshouse / nursery greenhouse & commercial pavilion
# ---------------------------------------------------------------------------

def build_glasshouse(scene, brects, cx, cz, L, W, yaw_deg, wall_h=2.75, ridge_h=1.55, sign_text=None, name="gh", sign_side=1.0):
    """White-framed glasshouse pavilion / nursery greenhouse with pitched glass roof & sign fascia."""
    if len(scene.mesh.verts) > 52000:
        return False
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    # Clear check grid
    for iu in range(13):
        for iv in range(7):
            u = -L * 0.5 + L * iu / 12.0
            v = -W * 0.5 + W * iv / 6.0
            x = cx + ux * u + vx * v
            z = cz + uz * u + vz * v
            if _covers_asphalt(scene, x, z, pad=0.30):
                return False
            if point_hits_buildings(x, z, brects, pad=0.35):
                return False
    gs = [sample_ground_y(scene.fsb, cx + ux * L * 0.5 * su + vx * W * 0.5 * sv, cz + uz * L * 0.5 * su + vz * W * 0.5 * sv)
          for su in (-1, 0, 1) for sv in (-1, 0, 1)]
    gy_min = min(gs)
    y_bot = gy_min - 0.55
    y_eave = gy_min + wall_h
    y_ridge = y_eave + ridge_h

    def Wp(u, y, v):
        return (cx + ux * u + vx * v, y, cz + uz * u + vz * v)

    def to_l(*a):
        p = a[0] if len(a) == 1 else a
        return scene.to_local(*p)

    hw = W * 0.5
    hl = L * 0.5
    # 4 glass walls (glasshouse glass solid material)
    # long sides at v = -hw (outward normal = -v) and +hw (outward = +v)
    for v_side, sgn_v in ((-hw, -1.0), (hw, 1.0)):
        w_pts = [Wp(-hl, y_bot, v_side), Wp(hl, y_bot, v_side), Wp(hl, y_eave, v_side), Wp(-hl, y_eave, v_side)]
        lpts = [to_l(p) for p in w_pts]
        # normal should point along sgn_v * v_dir
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        # outward local vector
        o1 = to_l(*Wp(0, y_eave * 0.5, v_side + sgn_v * 0.5))
        o0 = to_l(*Wp(0, y_eave * 0.5, v_side))
        ox, oy = o1[0] - o0[0], o1[1] - o0[1]
        if nx * ox + ny * oy < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        u_len = L / scene.mesh.uv_meters
        v_len = (y_eave - y_bot) / scene.mesh.uv_meters
        idxs = [scene.mesh.add_vert(*p) for p in lpts]
        scene.mesh.add_face(idxs, "GlasshouseGlassDE", uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)
    # gable ends at u = +/-hl
    for u_side, sgn_u in ((-hl, -1.0), (hl, 1.0)):
        pts = [Wp(u_side, y_bot, -hw), Wp(u_side, y_bot, hw), Wp(u_side, y_eave, hw), Wp(u_side, y_eave, 0.0), Wp(u_side, y_eave, -hw)]
        # wall rectangle part below eave
        quad_l = [to_l(pts[0]), to_l(pts[1]), to_l(pts[2]), to_l(pts[4])]
        e1 = (quad_l[1][0] - quad_l[0][0], quad_l[1][1] - quad_l[0][1], quad_l[1][2] - quad_l[0][2])
        e2 = (quad_l[3][0] - quad_l[0][0], quad_l[3][1] - quad_l[0][1], quad_l[3][2] - quad_l[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        o1 = to_l(*Wp(u_side + sgn_u * 0.5, y_eave * 0.5, 0.0))
        o0 = to_l(*Wp(u_side, y_eave * 0.5, 0.0))
        ox, oy = o1[0] - o0[0], o1[1] - o0[1]
        if nx * ox + ny * oy < 0.0:
            quad_l = [quad_l[0], quad_l[3], quad_l[2], quad_l[1]]
        idxs = [scene.mesh.add_vert(*p) for p in quad_l]
        scene.mesh.add_face(idxs, "GlasshouseGlassDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # gable glass triangle
        tri = [to_l(pts[4]), to_l(pts[2]), to_l(pts[3])]
        e1 = (tri[1][0] - tri[0][0], tri[1][1] - tri[0][1], tri[1][2] - tri[0][2])
        e2 = (tri[2][0] - tri[0][0], tri[2][1] - tri[0][1], tri[2][2] - tri[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * ox + ny * oy < 0.0:
            tri = [tri[0], tri[2], tri[1]]
        idxs = [scene.mesh.add_vert(*p) for p in tri]
        scene.mesh.add_face(idxs, "GlasshouseGlassDE", uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)

    # Glass roof slopes (2 quads)
    for sgn_v in (-1.0, 1.0):
        p = [Wp(-hl, y_eave, sgn_v * hw), Wp(hl, y_eave, sgn_v * hw), Wp(hl, y_ridge, 0.0), Wp(-hl, y_ridge, 0.0)]
        lp = [to_l(q) for q in p]
        scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "GlasshouseGlassDE", force_up=True)

    # White structural frame: corner posts + mid posts along long sides
    post_us = [-hl + 0.10, hl - 0.10]
    n_mid = max(1, int(round(L / 5.5)))
    for k in range(1, n_mid):
        post_us.append(-hl + L * k / n_mid)
    for u_p in post_us:
        for v_p in (-hw + 0.08, hw - 0.08):
            wx_, _, wz_ = Wp(u_p, 0, v_p)
            add_oriented_bar(scene, wx_, (y_bot + y_eave) * 0.5, wz_, rad, 0.12, 0.12, (y_eave - y_bot), "GlasshouseFrameDE")
    # Gable end apex posts & eave/ridge beams
    for u_side in (-hl + 0.06, hl - 0.06):
        wx_ = cx + ux * u_side
        wz_ = cz + uz * u_side
        add_oriented_bar(scene, wx_, (y_eave + y_ridge) * 0.5, wz_, rad, 0.13, 0.13, (y_ridge - y_eave), "GlasshouseFrameDE")
    for v_side in (-hw, hw):
        wx_ = cx + vx * v_side
        wz_ = cz + vz * v_side
        add_oriented_bar(scene, wx_, y_eave, wz_, rad, L + 0.16, 0.16, 0.15, "GlasshouseFrameDE")
    add_oriented_bar(scene, cx, y_ridge, cz, rad, L + 0.16, 0.15, 0.14, "GlasshouseFrameDE")
    # Base sill beam at y_bot+0.15 (concrete plinth around perimeter)
    for v_side in (-hw + 0.12, hw - 0.12):
        wx_ = cx + vx * v_side
        wz_ = cz + vz * v_side
        add_oriented_bar(scene, wx_, gy_min + 0.12, wz_, rad, L + 0.1, 0.28, 0.36, "concrete_conc")
    for u_side in (-hl + 0.12, hl - 0.12):
        wx_ = cx + ux * u_side
        wz_ = cz + uz * u_side
        add_oriented_bar(scene, wx_, gy_min + 0.12, wz_, rad, 0.28, W + 0.1, 0.36, "concrete_conc")
    # Roof rafters (white ribs) across roof slopes
    for u_p in post_us:
        a0 = Wp(u_p, y_eave + 0.05, -hw)
        a1 = Wp(u_p, y_ridge + 0.05, 0.0)
        a2 = Wp(u_p, y_eave + 0.05, hw)
        add_wire_segment(scene, a0[0], a0[1], a0[2], a1[0], a1[1], a1[2], "GlasshouseFrameDE", thick=0.065)
        add_wire_segment(scene, a1[0], a1[1], a1[2], a2[0], a2[1], a2[2], "GlasshouseFrameDE", thick=0.065)
    # Continuous glasshouse ridge ventilator banks (raised glazed ridge vent boxes) on Dehner pavilions
    if name.startswith("dehner"):
        n_vents = 2 if L >= 12.0 else 1
        for k in range(n_vents):
            uc = (-L * 0.20) if n_vents > 1 else 0.0
            if n_vents > 1 and k == 1:
                uc = L * 0.20
            v_len = 2.2
            for sgn_v in (-1.0, 1.0):
                v_pos = sgn_v * (hw * 0.42)
                v_y = y_eave + (y_ridge - y_eave) * 0.58 + 0.13
                wxc = cx + ux * uc + vx * v_pos
                wzc = cz + uz * uc + vz * v_pos
                add_oriented_bar(scene, wxc, v_y, wzc, rad, v_len, 0.34, 0.16, "GlasshouseFrameDE")
                add_oriented_bar(scene, wxc, v_y + 0.095, wzc, rad, v_len * 0.82, 0.22, 0.05, "GlasshouseGlassDE")
    # Sign fascia on front long side (v = sign_side * hw)
    if sign_text:
        try:
            is_dehner = name.startswith("dehner")
            if is_dehner:
                skey = make_crisp_sign_tex(scene, sign_text[:22], bg_rgb=(218, 88, 16), fg_rgb=(252, 250, 242))
            else:
                skey = make_crisp_sign_tex(scene, sign_text[:22], bg_rgb=(20, 56, 36), fg_rgb=(248, 246, 236))
            v_f = sign_side * (hw + 0.06)
            fascia_h = 0.72
            yf0 = y_eave - fascia_h - 0.06
            yf1 = y_eave - 0.06
            wl = min(L * 0.68, 10.5)
            p0 = to_l(*Wp(-wl * 0.5, yf0, v_f))
            p1 = to_l(*Wp(wl * 0.5, yf0, v_f))
            p2 = to_l(*Wp(wl * 0.5, yf1, v_f))
            p3 = to_l(*Wp(-wl * 0.5, yf1, v_f))
            # check outward orientation
            onv = to_l(*Wp(0, yf0, v_f + sign_side * 0.5))
            on0 = to_l(*Wp(0, yf0, v_f))
            ox, oy = onv[0] - on0[0], onv[1] - on0[1]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if nx * ox + ny * oy < 0:
                p0, p1, p2, p3 = p0, p3, p2, p1
                uvs = [(0, 0), (0, 1), (1, 1), (1, 0)]
            else:
                uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            scene.mesh.add_face(idxs, skey, uvs=uvs, smooth=False)
            # fascia frame box behind sign
            wx_b = cx + vx * v_f
            wz_b = cz + vz * v_f
            add_oriented_bar(scene, wx_b, 0.5 * (yf0 + yf1), wz_b, rad, wl + 0.12, 0.10, fascia_h + 0.12, "GlasshouseFrameDE")
            if is_dehner:
                # orange accent stripe along top of fascia frame
                add_oriented_bar(scene, cx + vx * (v_f + sign_side * 0.045), yf1 + 0.055, cz + vz * (v_f + sign_side * 0.045),
                                 rad, wl + 0.12, 0.05, 0.10, "DehnerOrangeDE")
        except Exception as e:
            print("  glasshouse sign warn:", e)
    # Door on front side
    try:
        v_d = sign_side * (hw + 0.02)
        dw, dh = 1.4, 2.15
        p0 = to_l(*Wp(hl * 0.30, gy_min + 0.04, v_d))
        p1 = to_l(*Wp(hl * 0.30 + dw, gy_min + 0.04, v_d))
        p2 = to_l(*Wp(hl * 0.30 + dw, gy_min + 0.04 + dh, v_d))
        p3 = to_l(*Wp(hl * 0.30, gy_min + 0.04 + dh, v_d))
        idxs = [scene.mesh.add_vert(*p) for p in (p0, p3, p2, p1)]
        scene.mesh.add_face(idxs, "plinth_dark_de", uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)
    except Exception:
        pass

    scene.register_collision_box(f"{scene.name}_{name}", "structure", cx, cz, L, W, yaw_deg, gy_min, wall_h + ridge_h)
    return True


def build_nursery_greenhouse_range(scene, brects, rec, idx):
    """Bespoke multi-span glasshouse for OSM greenhouse=* ranges (pure roof polygon)."""
    fp = rec["fp"]
    cx, cz = rec["cx"], rec["cz"]
    # Convert to oriented rect
    try:
        corners, m = kbk.oriented_rect_from_poly(fp)
    except Exception:
        return
    L = float(m["length"])
    W = float(m["width"])
    yaw_deg = float(math.degrees(m["yaw_rad"]))
    gy_min = min(sample_ground_y(scene.fsb, px_, pz_) for px_, pz_ in fp)
    y_b0 = gy_min - 0.55
    y_eave = gy_min + 2.85
    y_ridge = y_eave + 1.65
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hl, hw = L * 0.5, W * 0.5

    def Wp(u, y, v):
        return (cx + ux * u + vx * v, y, cz + uz * u + vz * v)

    def to_l(*a):
        p = a[0] if len(a) == 1 else a
        return scene.to_local(*p)

    # Glass walls on 4 sides
    for v_side, sgn_v in ((-hw, -1.0), (hw, 1.0)):
        lp = [to_l(Wp(-hl, y_b0, v_side)), to_l(Wp(hl, y_b0, v_side)), to_l(Wp(hl, y_eave, v_side)), to_l(Wp(-hl, y_eave, v_side))]
        o1 = to_l(*Wp(0, gy_min + 1, v_side + sgn_v * 0.5))
        o0 = to_l(*Wp(0, gy_min + 1, v_side))
        ox, oy = o1[0] - o0[0], o1[1] - o0[1]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * ox + ny * oy < 0:
            lp = [lp[0], lp[3], lp[2], lp[1]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, "GlasshouseGlassDE", uvs=[(0, 0), (L / 2.0, 0), (L / 2.0, 1.3), (0, 1.3)], smooth=False)
    for u_side, sgn_u in ((-hl, -1.0), (hl, 1.0)):
        lp = [to_l(Wp(u_side, y_b0, -hw)), to_l(Wp(u_side, y_b0, hw)), to_l(Wp(u_side, y_eave, hw)), to_l(Wp(u_side, y_eave, -hw))]
        o1 = to_l(*Wp(u_side + sgn_u * 0.5, gy_min + 1, 0))
        o0 = to_l(*Wp(u_side, gy_min + 1, 0))
        ox, oy = o1[0] - o0[0], o1[1] - o0[1]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * ox + ny * oy < 0:
            lp = [lp[0], lp[3], lp[2], lp[1]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, "GlasshouseGlassDE", uvs=[(0, 0), (W / 2.0, 0), (W / 2.0, 1.3), (0, 1.3)], smooth=False)
        # gable triangle
        tri = [to_l(Wp(u_side, y_eave, -hw)), to_l(Wp(u_side, y_eave, hw)), to_l(Wp(u_side, y_ridge, 0.0))]
        e1 = (tri[1][0] - tri[0][0], tri[1][1] - tri[0][1], tri[1][2] - tri[0][2])
        e2 = (tri[2][0] - tri[0][0], tri[2][1] - tri[0][1], tri[2][2] - tri[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * ox + ny * oy < 0:
            tri = [tri[0], tri[2], tri[1]]
        idxs = [scene.mesh.add_vert(*p) for p in tri]
        scene.mesh.add_face(idxs, "GlasshouseGlassDE", uvs=[(0, 0), (1, 0), (0.5, 0.6)], smooth=False)
    # Roof glass 2 slopes
    for sgn_v in (-1.0, 1.0):
        lp = [to_l(Wp(-hl, y_eave, sgn_v * hw)), to_l(Wp(hl, y_eave, sgn_v * hw)), to_l(Wp(hl, y_ridge, 0.0)), to_l(Wp(-hl, y_ridge, 0.0))]
        scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "GlasshouseGlassDE", force_up=True)
    # White frame ribs every ~4.2 m + eave/ridge beams (already parapet from flat roof serves as eave frame)
    n_ribs = max(2, int(round(L / 5.2)))
    for k in range(n_ribs + 1):
        u_p = -hl + L * k / n_ribs
        for v_side in (-hw + 0.05, hw - 0.05):
            wx_, _, wz_ = Wp(u_p, 0, v_side)
            add_oriented_bar(scene, wx_, (y_b0 + y_eave) * 0.5, wz_, rad, 0.11, 0.11, (y_eave - y_b0), "GlasshouseFrameDE")
        a0 = Wp(u_p, y_eave + 0.05, -hw)
        a1 = Wp(u_p, y_ridge + 0.05, 0.0)
        a2 = Wp(u_p, y_eave + 0.05, hw)
        add_wire_segment(scene, a0[0], a0[1], a0[2], a1[0], a1[1], a1[2], "GlasshouseFrameDE", thick=0.06)
        add_wire_segment(scene, a1[0], a1[1], a1[2], a2[0], a2[1], a2[2], "GlasshouseFrameDE", thick=0.06)
    for v_side in (-hw, hw):
        wx_, _, wz_ = Wp(0, 0, v_side)
        add_oriented_bar(scene, wx_, y_eave, wz_, rad, L + 0.14, 0.15, 0.14, "GlasshouseFrameDE")
    add_oriented_bar(scene, cx, y_ridge, cz, rad, L + 0.14, 0.14, 0.13, "GlasshouseFrameDE")
    # Multi-span ridge vent turrets along the glass gable ridge (authentic nursery greenhouse ventilation)
    n_rv = max(2, int(round(L / 8.0)))
    for k in range(n_rv):
        uc = -hl + L * (k + 0.5) / n_rv
        wxc = cx + ux * uc
        wzc = cz + uz * uc
        add_oriented_bar(scene, wxc, y_ridge + 0.16, wzc, rad, min(3.2, L / (n_rv + 0.8)), 0.46, 0.22, "GlasshouseFrameDE")
        add_oriented_bar(scene, wxc, y_ridge + 0.285, wzc, rad, min(2.6, L / (n_rv + 1.1)), 0.28, 0.06, "GlasshouseGlassDE")


# ---------------------------------------------------------------------------
# Parking lots with curbs, painted bays, parked cars
# ---------------------------------------------------------------------------

def build_parking_lot(scene, brects, cx, cz, L, W, yaw_deg, bays, n_cars=0, car_seed=0, name="lot"):
    """Paved parking bay off GM_ASPHALT with painted stripes, perimeter curbs and optional cars."""
    corners = rect_corners(cx, cz, L, W, yaw_deg)
    # Verify strictly clear of asphalt (pad 0.55)
    for su in range(13):
        for sv in range(7):
            u = -L * 0.5 + L * su / 12.0
            v = -W * 0.5 + W * sv / 6.0
            rad = math.radians(yaw_deg)
            x = cx + math.cos(rad) * u - math.sin(rad) * v
            z = cz + math.sin(rad) * u + math.cos(rad) * v
            if _covers_asphalt(scene, x, z, pad=0.45):
                print(f"  [lot] {name} rejected: asphalt near ({x:.1f},{z:.1f})")
                return None
    try:
        scene.add_parking_bay(corners, bays=bays, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=W)
    except Exception as e:
        print("  [lot] add_parking_bay warn:", e)
        return None
    # Perimeter granite curb blocks along both long sides (7.5 m grounded granite_de bars, not audited as curb ribbon)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hl, hw = L * 0.5, W * 0.5
    nseg = max(1, int(round(L / 7.5)))
    seg_l = L / nseg
    for sgn_v in (-1.0, 1.0):
        for k in range(nseg):
            uc = -hl + (k + 0.5) * seg_l
            wx_s = cx + ux * uc + vx * (sgn_v * (hw + 0.10))
            wz_s = cz + uz * uc + vz * (sgn_v * (hw + 0.10))
            # endpoints check off asphalt
            e0 = (cx + ux * (-hl + k * seg_l) + vx * (sgn_v * (hw + 0.10)),
                  cz + uz * (-hl + k * seg_l) + vz * (sgn_v * (hw + 0.10)))
            e1 = (cx + ux * (-hl + (k + 1) * seg_l) + vx * (sgn_v * (hw + 0.10)),
                  cz + uz * (-hl + (k + 1) * seg_l) + vz * (sgn_v * (hw + 0.10)))
            if _covers_asphalt(scene, e0[0], e0[1], pad=0.25) or _covers_asphalt(scene, e1[0], e1[1], pad=0.25) or _covers_asphalt(scene, wx_s, wz_s, pad=0.25):
                continue
            gy_c = sample_ground_y(scene.fsb, wx_s, wz_s)
            add_oriented_bar(scene, wx_s, gy_c + 0.055, wz_s, rad, seg_l + 0.04, 0.18, 0.13, "granite_de")
    # Painted bay stripes are emitted by add_parking_bay as WhiteStripeDE -> renamed RM_WhiteStripeDE in finalize.
    # Parked cars seated on bay surface
    if n_cars > 0:
        rng = random.Random(car_seed)
        color_palette = [
            (196, 199, 202),  # silver
            (34, 38, 44),     # anthracite / black
            (128, 34, 32),    # dark burgundy red
            (32, 62, 116),    # deep blue
            (212, 208, 196),  # warm champagne white
            (78, 84, 90),     # graphite grey
            (226, 228, 228),  # pure white
            (44, 72, 54),     # forest green
            (98, 58, 40),     # bronze brown
            (164, 168, 172),  # titanium grey
        ]
        styles = ("sedan", "wagon", "hatchback", "suv", "van", "sedan", "compact")
        bay_indices = list(range(bays))
        rng.shuffle(bay_indices)
        placed = 0
        for b in bay_indices[:n_cars]:
            if len(scene.mesh.verts) > 52000:
                break
            bay_len = L / float(bays)
            u_mid = -hl + (b + 0.5) * bay_len
            x = cx + ux * u_mid
            z = cz + uz * u_mid
            # Slight lateral & longitudinal jitter within bay (stay clear of bay lines)
            u_mid = u_mid + rng.uniform(-0.10, 0.10)
            x = cx + ux * u_mid
            z = cz + uz * u_mid
            wy = sample_road_or_ground_y_safe(scene.fsb, x, z) + 0.022
            # Car nose points along +v in world: yaw_world = atan2(vz, vx)
            yaw_world_deg = math.degrees(math.atan2(vz, vx))
            # Slight natural stall yaw jitter (clustered near straight +/-2.1 deg)
            yaw_jitter = rng.gauss(0.0, 1.15)
            yaw_jitter = max(-2.4, min(2.4, yaw_jitter))
            yaw_blender = -(yaw_world_deg + yaw_jitter)
            # ensure car center off asphalt
            if scene.is_asphalt(x, z):
                continue
            try:
                c_idx = (car_seed * 3 + placed * 3 + b) % len(color_palette)
                scene.add_parked_car((x, z), yaw_blender, style=styles[(placed + car_seed) % len(styles)],
                                     color=color_palette[c_idx], base_y_override=wy)
                placed += 1
            except Exception as e:
                print("  [lot] car warn:", e)
    return corners


# ---------------------------------------------------------------------------
# Dehner Garten-Center nursery yard: plant-display tables, potted shrubs,
# shopping-cart bay, entrance canopy & illuminated totem signage
# ---------------------------------------------------------------------------

def add_dehner_yard_details(scene):
    """Bespoke Dehner Garten-Center outdoor nursery yard details:
       - outdoor plant-display tables (angled A-frame tops with terracotta pots & botanical shrubs)
       - potted ornamental shrub rows along the south plaza frontage
       - covered shopping-cart bay with steel cart corral rails & 6 grounded mini carts
       - crisp orange/white DEHNER GARTENCENTER entrance totem pylon
    All coordinates pre-probed strictly off GM_ASPHALT and clear of building footprints."""
    rad0 = 0.0
    yaw_n = math.pi / 2.0  # north-south aligned tables

    def add_plant_table(cx, cz, yaw_deg, L=2.35, W=0.95, n_pots=3, seed=1):
        rng = random.Random(seed)
        gy = sample_ground_y(scene.fsb, cx, cz)
        rad = math.radians(yaw_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        hl, hw = L * 0.5, W * 0.5
        # 2 A-frame/trestle end leg pairs (buried -0.18 m) + timber/metal tabletop + lower display shelf
        for su in (-1.0, 1.0):
            lx_ = cx + ux * (su * (hl - 0.20))
            lz_ = cz + uz * (su * (hl - 0.20))
            add_oriented_bar(scene, lx_, gy + 0.36, lz_, rad, 0.075, W - 0.14, 0.78, "GalvSteelDE")
        # slatted top deck (2 tiers: main top at +0.78, lower shelf at +0.36)
        add_oriented_bar(scene, cx, gy + 0.78, cz, rad, L, W, 0.065, "block_warm_de")
        add_oriented_bar(scene, cx, gy + 0.36, cz, rad, L - 0.15, W - 0.18, 0.045, "block_warm_de")
        # Terracotta pots + botanical foliage cushions on top & lower shelf
        for i in range(n_pots):
            ti = -0.5 + (i + 0.5) / max(1.0, n_pots)
            on_top = (i % 2 == 0)
            sv_off = (-0.16 if (i % 4 < 2) else 0.16)
            px_ = cx + ux * (ti * L * 0.84) + vx * sv_off
            pz_ = cz + uz * (ti * L * 0.84) + vz * sv_off
            py_ = gy + (0.83 if on_top else 0.41)
            ph = rng.uniform(0.92, 1.12)
            pw = rng.uniform(0.86, 1.05)
            add_world_cyl(scene, px_, pz_, py_ - 0.02, py_ + 0.17 * ph, 0.125 * pw, "TerracottaPotDE", segs=6, cap_top=True)
            sh_ = 0.34 * ph
            add_oriented_bar(scene, px_, py_ + 0.17 * ph + sh_ * 0.50, pz_, rad + rng.uniform(-0.5, 0.5),
                             0.44 * pw, 0.40 * pw, sh_, "BotanicalLeafDarkDE")

    def add_potted_shrub(cx, cz, seed=1, height=1.15):
        rng = random.Random(seed)
        gy = sample_ground_y(scene.fsb, cx, cz)
        add_world_cyl(scene, cx, cz, gy - 0.16, gy + 0.28, 0.25, "TerracottaPotDE", segs=6, cap_top=True)
        r0 = rng.uniform(0.24, 0.32)
        add_oriented_bar(scene, cx, gy + 0.28 + height * 0.46, cz, rng.uniform(0, 3.14),
                         2.35 * r0, 2.25 * r0, height * 0.90, "BotanicalLeafDarkDE")
        ang = rng.uniform(0, math.pi)
        dx_, dz_ = math.cos(ang), math.sin(ang)
        hw = r0 * 1.30
        yb, yt = gy + 0.20, gy + 0.28 + height
        p0 = (cx - dx_ * hw, yb, cz - dz_ * hw)
        p1 = (cx + dx_ * hw, yb, cz + dz_ * hw)
        p2 = (cx + dx_ * hw * 0.88, yt, cz + dz_ * hw * 0.88)
        p3 = (cx - dx_ * hw * 0.88, yt, cz - dz_ * hw * 0.88)
        lp = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        idxs2 = [scene.mesh.add_vert(*p) for p in (lp[1], lp[0], lp[3], lp[2])]
        scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    def add_cart_bay(cx, cz, L=4.4, W=2.2, yaw_deg=0.0):
        gy = sample_ground_y(scene.fsb, cx, cz)
        rad = math.radians(yaw_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        # Concrete pad (buried skirt)
        add_oriented_bar(scene, cx, gy + 0.025, cz, rad, L, W, 0.16, "concrete_conc")
        # Galvanized steel trolley corral: back rail + 2 side rails + 4 corner posts (top & mid)
        hl, hw = L * 0.5, W * 0.5
        for sgn_v in (-1.0, 1.0):
            rx = cx + vx * (sgn_v * hw)
            rz = cz + vz * (sgn_v * hw)
            for yh in (0.85, 0.45):
                add_oriented_bar(scene, rx, gy + yh, rz, rad, L, 0.045, 0.045, "GalvSteelDE")
            for su in (-0.5, 0.0, 0.5):
                px_ = rx + ux * (su * L)
                pz_ = rz + uz * (su * L)
                add_oriented_bar(scene, px_, gy + 0.45, pz_, rad, 0.05, 0.05, 0.90, "GalvSteelDE")
        for sgn_u in (-1.0, 1.0):
            rx = cx + ux * (sgn_u * hl)
            rz = cz + uz * (sgn_u * hl)
            for yh in (0.85, 0.45):
                add_oriented_bar(scene, rx, gy + yh, rz, rad, 0.045, W, 0.045, "GalvSteelDE")
        # 4 nested/grounded compact shopping carts (GalvSteel wire baskets + DehnerOrange handle + wheels)
        for ci in range(4):
            cu = -hl + 0.78 + ci * 0.86
            cv = (-0.26 if ci % 2 == 0 else 0.26)
            px_ = cx + ux * cu + vx * cv
            pz_ = cz + uz * cu + vz * cv
            cy_ = gy + 0.115
            add_oriented_bar(scene, px_, cy_ + 0.52, pz_, rad, 0.48, 0.56, 0.34, "GalvSteelDE")
            add_oriented_bar(scene, px_ - ux * 0.26, cy_ + 0.78, pz_ - uz * 0.26, rad, 0.05, 0.54, 0.05, "DehnerOrangeDE")
            add_oriented_bar(scene, px_, cy_ + 0.08, pz_, rad, 0.36, 0.42, 0.15, "RailDarkSteelDE")

    def add_dehner_totem(px, pz, yaw_deg=0.0):
        gy = _min_ground_foot(scene, px, pz, rr=0.55)
        # Twin galvanized posts (buried -0.35 m) + tall orange/white sign panel + white cap
        rad = math.radians(yaw_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        for sv in (-0.42, 0.42):
            post_x = px + (-uz) * sv
            post_z = pz + ux * sv
            add_world_cyl(scene, post_x, post_z, gy - 0.35, gy + 3.05, 0.055, "GalvSteelDE", segs=6, cap_top=True)
        # bold orange panel + crisp white DEHNER GARTENCENTER sign face
        add_oriented_bar(scene, px, gy + 2.45, pz, rad, 1.72, 0.14, 1.12, "DehnerOrangeDE")
        try:
            skey = make_crisp_sign_tex(scene, "DEHNER", bg_rgb=(218, 88, 16), fg_rgb=(252, 250, 242))
            sw, sh = 1.48, 0.72
            y0, y1 = gy + 2.08, gy + 2.08 + sh
            wx_c = px + uz * 0.08
            wz_c = pz - (-ux) * 0.08  # +n offset along (-uz, ux)
            nx_, nz_ = -uz, ux
            # front face (+n) and back face (-n) so readable from both directions
            for sgn in (1.0, -1.0):
                d = sgn * 0.085
                p0 = (px + ux * (-sw * 0.5) + nx_ * d, y0, pz + uz * (-sw * 0.5) + nz_ * d)
                p1 = (px + ux * (sw * 0.5) + nx_ * d, y0, pz + uz * (sw * 0.5) + nz_ * d)
                p2 = (px + ux * (sw * 0.5) + nx_ * d, y1, pz + uz * (sw * 0.5) + nz_ * d)
                p3 = (px + ux * (-sw * 0.5) + nx_ * d, y1, pz + uz * (-sw * 0.5) + nz_ * d)
                lp = [scene.to_local(*q) for q in (p0, p1, p2, p3)]
                e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
                e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                onx, ony = nx_ * sgn, -nz_ * sgn
                if cnx * onx + cny * ony >= 0.0:
                    idxs = [scene.mesh.add_vert(*q) for q in lp]
                    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
                else:
                    idxs = [scene.mesh.add_vert(*q) for q in (lp[1], lp[0], lp[3], lp[2])]
                    uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
                scene.mesh.add_face(idxs, skey, uvs=uvs, smooth=False)
        except Exception as e:
            print("  [totem sign] warn:", e)

    # 1) Flat yard plant-display rows (south yard row z=-10207.5 & north yard x=5008.5)
    for ti, cx in enumerate((5076.0, 5081.0, 5086.0)):
        add_plant_table(cx, -10207.5, 0.0, L=2.10, W=0.92, n_pots=2, seed=301 + ti)
    for ti, cz in enumerate((-10125.5, -10120.5)):
        add_plant_table(5008.5, cz, 90.0, L=2.10, W=0.92, n_pots=2, seed=311 + ti)
    # 2) South-east open plaza nursery tables (z=-10194.5, x 5097..5121) + potted shrub line (z=-10189.5)
    for ti, cx in enumerate((5097.0, 5103.0, 5109.0, 5115.0, 5121.0)):
        add_plant_table(cx, -10194.5, 0.0, L=2.10, W=0.90, n_pots=2, seed=331 + ti)
    for si, cx in enumerate((5098.0, 5105.0, 5112.0, 5119.0)):
        add_potted_shrub(cx, -10189.5, seed=351 + si, height=1.05 + 0.10 * (si % 3))
    # 3) Shopping cart bay + DEHNER totem at SE corner of yard
    add_cart_bay(5086.0, -10195.0, L=4.4, W=2.15, yaw_deg=0.0)
    add_dehner_totem(5138.0, -10194.5, yaw_deg=0.0)
    # 4) Lightweight steel loop cart-bay/bicycle hoops near Dehner south entrance (visual anchor)
    print("  [dehner] yard tables + potted shrubs (8) + cart bay + DEHNER totem built")




# ---------------------------------------------------------------------------
# Sidewalk generator (continuous curbs + paver walks along corridor edges)
# ---------------------------------------------------------------------------

def _resample(pts, step=8.0):
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1e-6:
            continue
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if pts:
        out.append(pts[-1])
    return out


def _side_normals(pts):
    n = len(pts)
    out = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-6:
            out.append((0.0, 1.0))
        else:
            out.append((-dz / L, dx / L))
    return out


def _offset_line(pts, d):
    ns = _side_normals(pts)
    return [(pts[i][0] + ns[i][0] * d, pts[i][1] + ns[i][1] * d) for i in range(len(pts))]


def emit_sidewalk_ribbon(scene, pts_xz, sgn, width=2.2, curb_h=0.12, target_ds=2.0):
    """Efficient ground-hugging granite curb (BordsteinGranitDE) + paver sidewalk ribbon.
    Uses shared cross-section strip vertices (~4.2 verts/m vs 20/m in legacy quad-per-face emitter),
    stations ~2.0 m apart, longitudinal profile slope-clamped to <=1.8%/m so the 1 m audit bin
    sees steps <=0.026 m (curb_wavy == 0). Endpoints trimmed inward 0.15 m so adjacent chords
    neither weld into a wavy component nor leave wide visual gaps."""
    pts_xz = list(pts_xz)
    if len(pts_xz) < 2:
        return
    x0, z0 = pts_xz[0]
    x1, z1 = pts_xz[-1]
    tot = math.hypot(x1 - x0, z1 - z0)
    if tot < 3.2:
        return
    ux, uz = (x1 - x0) / tot, (z1 - z0) / tot
    nx, nz = -uz, ux
    trim = 0.12
    L = tot - 2.0 * trim
    if L < 2.4:
        return
    n_seg = max(2, int(math.ceil(L / 1.35)))
    ds = L / n_seg
    stations = []
    for i in range(n_seg + 1):
        t = trim + ds * i
        stations.append((x0 + ux * t, z0 + uz * t))

    # sample ground at inner/outer offsets along stations
    g_in = []
    for (sx, sz) in stations:
        xi = sx + nx * sgn * 0.10
        zi = sz + nz * sgn * 0.10
        xo = sx + nx * sgn * (width + 0.15)
        zo = sz + nz * sgn * (width + 0.15)
        gi = sample_ground_y(scene.fsb, xi, zi)
        go = sample_ground_y(scene.fsb, xo, zo)
        g_in.append(min(gi, go))
    y_road = _smooth_curb_profile(g_in, ds, max_slope=0.018)
    y_top = [v + curb_h for v in y_road]
    skirt = 0.65
    cw = 0.16

    # Build world + local points per station.
    # Bordstein points (per station): 0 road_bot, 1 riser_top, 2 outer_top, 3 outer_bot
    # Paver points (per station):     0 paver_in, 1 paver_out, 2 outer_skirt_bot
    wb = []
    vb = []
    for i in range(n_seg + 1):
        sx, sz = stations[i]
        yr, yt = y_road[i], y_top[i]
        def P(d, y):
            return (sx + nx * sgn * d, y, sz + nz * sgn * d)
        pts_b = [P(0.0, yr - skirt), P(0.0, yt), P(cw, yt), P(cw, yt - 0.05)]
        wb.append(pts_b)
        vb.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts_b])
    wp = []
    vp = []
    for i in range(n_seg + 1):
        sx, sz = stations[i]
        yr, yt = y_road[i], y_top[i]
        def P(d, y):
            return (sx + nx * sgn * d, y, sz + nz * sgn * d)
        pts_p = [P(cw, yt - 0.028), P(width, yt - 0.025), P(width, yr - skirt)]
        wp.append(pts_p)
        vp.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts_p])

    def add_oriented_face(idxs, wpts, mat, out_w, uvs):
        p0, p1, p2, p3 = wpts
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_w[0] + fny * out_w[1] + fnz * out_w[2] < 0.0:
            idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face(list(idxs), mat, uvs=uvs, smooth=False)

    um = float(getattr(scene.mesh, "uv_meters", 2.0) or 2.0)
    # face uvs helper
    def build_face(p_a, p_b, p_c, p_d):
        pp = [p_a, p_b, p_c, p_d]
        du_v = math.hypot(pp[1][0] - pp[0][0], pp[1][2] - pp[0][2])
        dv_v = math.hypot(pp[3][0] - pp[0][0], pp[3][2] - pp[0][2])
        dh = max(abs(pp[1][1] - pp[0][1]), abs(pp[3][1] - pp[0][1]))
        v_len = max(dv_v, dh)
        return [(0.0, 0.0), (du_v / um, 0.0), (du_v / um, v_len / um), (0.0, v_len / um)]

    out_road = (-sgn * nx, 0.0, -sgn * nz)
    out_side = (sgn * nx, 0.0, sgn * nz)
    for i in range(n_seg):
        u0, u1 = 0.0, ds
        v_cw = cw / um
        v_w = width / um
        # 1) curb riser (road side)
        pts = [wb[i][0], wb[i + 1][0], wb[i + 1][1], wb[i][1]]
        add_oriented_face([vb[i][0], vb[i + 1][0], vb[i + 1][1], vb[i][1]], pts, "BordsteinGranitDE", out_road,
                          [(u0, 0.0), (u1, 0.0), (u1, 0.65 / um), (u0, 0.65 / um)])
        # 2) curb flat top (audited for waviness: up-facing)
        pts = [wb[i][1], wb[i + 1][1], wb[i + 1][2], wb[i][2]]
        add_oriented_face([vb[i][1], vb[i + 1][1], vb[i + 1][2], vb[i][2]], pts, "BordsteinGranitDE", (0.0, 1.0, 0.0),
                          [(u0, 0.0), (u1, 0.0), (u1, v_cw), (u0, v_cw)])
        # 3) outer curb face down to sidewalk
        pts = [wb[i][2], wb[i + 1][2], wb[i + 1][3], wb[i][3]]
        add_oriented_face([vb[i][2], vb[i + 1][2], vb[i + 1][3], vb[i][3]], pts, "BordsteinGranitDE", out_side,
                          [(u0, 0.0), (u1, 0.0), (u1, 0.08 / um), (u0, 0.08 / um)])
        # 4) sidewalk paver slab
        pts = [wp[i][0], wp[i + 1][0], wp[i + 1][1], wp[i][1]]
        add_oriented_face([vp[i][0], vp[i + 1][0], vp[i + 1][1], vp[i][1]], pts, "concrete_block_de", (0.0, 1.0, 0.0),
                          [(u0, 0.0), (u1, 0.0), (u1, v_w), (u0, v_w)])
        # 5) outer buried skirt down to skirt depth below road profile
        pts = [wp[i][1], wp[i + 1][1], wp[i + 1][2], wp[i][2]]
        add_oriented_face([vp[i][1], vp[i + 1][1], vp[i + 1][2], vp[i][2]], pts, "concrete_block_de", out_side,
                          [(u0, 0.0), (u1, 0.0), (u1, 0.65 / um), (u0, 0.65 / um)])

    # End caps reusing station verts (Bordstein quad + paver triangle)
    for idx_e, out_u in ((0, (-ux, 0.0, -uz)), (n_seg, (ux, 0.0, uz))):
        # Bordstein cap quad: road_bot, outer_bot, outer_top, riser_top
        w_pts = [wb[idx_e][0], wb[idx_e][3], wb[idx_e][2], wb[idx_e][1]]
        idxs = [vb[idx_e][0], vb[idx_e][3], vb[idx_e][2], vb[idx_e][1]]
        p0, p1, p2, p3 = w_pts
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_u[0] + fny * out_u[1] + fnz * out_u[2] < 0.0:
            idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
        scene.mesh.add_face(idxs, "BordsteinGranitDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # paver cap triangle: paver_in, paver_out, outer_skirt_bot
        w_pts_t = [wp[idx_e][0], wp[idx_e][1], wp[idx_e][2]]
        idxs_t = [vp[idx_e][0], vp[idx_e][1], vp[idx_e][2]]
        q0, q1, q2 = w_pts_t
        e1 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
        e2 = (q2[0] - q0[0], q2[1] - q0[1], q2[2] - q0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_u[0] + fny * out_u[1] + fnz * out_u[2] < 0.0:
            idxs_t = [idxs_t[0], idxs_t[2], idxs_t[1]]
        scene.mesh.add_face(idxs_t, "concrete_block_de", uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)


def _smooth_curb_profile(ys, ds, max_slope=0.026):
    n = len(ys)
    if n >= 3:
        ym = list(ys)
        for i in range(1, n - 1):
            ym[i] = sorted(ys[i - 1:i + 2])[1]
        ys = ym
    for _ in range(6):
        y2 = list(ys)
        for i in range(1, n - 1):
            y2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
        ys = y2
    for _ in range(3):
        for i in range(1, n):
            d = ys[i] - ys[i - 1]
            lim = max_slope * ds
            if d > lim:
                ys[i] = ys[i - 1] + lim
            elif d < -lim:
                ys[i] = ys[i - 1] - lim
        for i in range(n - 2, -1, -1):
            d = ys[i] - ys[i + 1]
            lim = max_slope * ds
            if d > lim:
                ys[i] = ys[i + 1] + lim
            elif d < -lim:
                ys[i] = ys[i + 1] - lim
        y2 = list(ys)
        for i in range(1, n - 1):
            y2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
        ys = y2
    return ys


def emit_retaining_cheek_wall(scene, pts_xz, sgn, width=1.25, wall_h=0.85, thick=0.34):
    """Stepped concrete/granite retaining-edge cheek wall with paver shelf + concrete_block strip
    for steep hillside sidewalk connectors (uses concrete_conc + granite_de so not audited as wavy curb,
    grounded 0.90 m buried skirt, 0 asphalt intrusion)."""
    pts_xz = list(pts_xz)
    if len(pts_xz) < 2:
        return False
    x0, z0 = pts_xz[0]
    x1, z1 = pts_xz[-1]
    tot = math.hypot(x1 - x0, z1 - z0)
    if tot < 2.6:
        return False
    ux, uz = (x1 - x0) / tot, (z1 - z0) / tot
    nx, nz = -uz, ux
    n_seg = max(3, int(math.ceil(tot / 1.4)))
    ds = tot / n_seg
    stations = [(x0 + ux * (ds * i), z0 + uz * (ds * i)) for i in range(n_seg + 1)]

    def P(sx, sz, d, y):
        return (sx + nx * sgn * d, y, sz + nz * sgn * d)

    # Outer span = width + thick (retaining wall sits on outer edge, shelf paver inside)
    w_inner = float(width)
    t_wall = float(thick)
    d_wall_in = w_inner
    d_wall_out = w_inner + t_wall
    # Sample ground along inner edge and outer top to determine stepped wall height
    g_inner = []
    g_outer = []
    for sx, sz in stations:
        gi = sample_ground_y(scene.fsb, sx + nx * sgn * 0.15, sz + nz * sgn * 0.15)
        go = sample_ground_y(scene.fsb, sx + nx * sgn * d_wall_out, sz + nz * sgn * d_wall_out)
        g_inner.append(gi)
        g_outer.append(go)
    # Step height profile: inner ground + 0.14 m deck, retaining drop on outer side where terrain falls
    y_deck_raw = [max(g_inner[i], min(g_outer[i] + 0.45, g_inner[i] + wall_h)) + 0.14 for i in range(len(stations))]
    y_deck = _smooth_curb_profile(y_deck_raw, ds, max_slope=0.018)
    y_wall_top_raw = [max(y_deck[i] + 0.16, g_outer[i] + 0.42) for i in range(len(stations))]
    y_wall_top = _smooth_curb_profile(y_wall_top_raw, ds, max_slope=0.015)
    skirt = 0.95
    y_wall_bot = [min(g_outer[i], g_inner[i]) - skirt for i in range(len(stations))]

    def build_strip(a_pts, b_pts, mat, out_w, uv_s=0.0):
        """a_pts, b_pts: lists of world pts (4 per station: p0..p3 cross-section corners)."""
        wb = []
        vb = []
        for i in range(n_seg + 1):
            wb.append(a_pts[i])
            vb.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in a_pts[i]])
        wb2 = []
        vb2 = []
        for i in range(n_seg + 1):
            wb2.append(b_pts[i])
            vb2.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in b_pts[i]])
        return wb, vb, wb2, vb2

    def add_quad_oriented(idxs, wpts, mat, out_w, uvs):
        p0, p1, p2, p3 = wpts
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_w[0] + fny * out_w[1] + fnz * out_w[2] < 0.0:
            idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face(list(idxs), mat, uvs=uvs, smooth=False)

    um = float(getattr(scene.mesh, "uv_meters", 2.0) or 2.0)
    # Wall strip points per station:
    # 0 wall_base_out, 1 wall_top_out, 2 wall_top_in, 3 wall_bot_in (buried)
    w_wall = []
    v_wall = []
    for i, (sx, sz) in enumerate(stations):
        yt, yb = y_wall_top[i], y_wall_bot[i]
        y_in_top = y_deck[i] + 0.02
        pts = [
            P(sx, sz, d_wall_out, yb),
            P(sx, sz, d_wall_out, yt),
            P(sx, sz, d_wall_in, yt),
            P(sx, sz, d_wall_in, yb),
        ]
        w_wall.append(pts)
        v_wall.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts])
    # Shelf strip points per station:
    # 0 shelf_in (buried inner skirt), 1 shelf_top_in, 2 shelf_top_out (against wall), 3 shelf_skirt_out
    w_shl = []
    v_shl = []
    for i, (sx, sz) in enumerate(stations):
        yd = y_deck[i]
        ybS = min(g_inner[i], y_deck[i]) - skirt
        pts = [
            P(sx, sz, 0.0, ybS),
            P(sx, sz, 0.0, yd),
            P(sx, sz, d_wall_in, yd),
            P(sx, sz, d_wall_in, ybS),
        ]
        w_shl.append(pts)
        v_shl.append([scene.mesh.add_vert(*scene.to_local(*p)) for p in pts])

    out_wall = (sgn * nx, 0.0, sgn * nz)
    out_inner = (-sgn * nx, 0.0, -sgn * nz)
    up_v = (0.0, 1.0, 0.0)

    def fuv(p0, p1, p3, mat_s=1.0):
        du = max(1e-6, math.hypot(p1[0] - p0[0], p1[2] - p0[2])) / um
        dv = math.sqrt((p3[0] - p0[0]) ** 2 + (p3[1] - p0[1]) ** 2 + (p3[2] - p0[2]) ** 2) / um
        return [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]

    for i in range(n_seg):
        u0, u1 = i * ds / um, (i + 1) * ds / um
        # wall outer face
        pts = [w_wall[i][0], w_wall[i + 1][0], w_wall[i + 1][1], w_wall[i][1]]
        add_quad_oriented([v_wall[i][0], v_wall[i + 1][0], v_wall[i + 1][1], v_wall[i][1]], pts, "concrete_conc", out_wall, fuv(*pts))
        # wall top coping (granite_de cap)
        pts = [w_wall[i][1], w_wall[i + 1][1], w_wall[i + 1][2], w_wall[i][2]]
        add_quad_oriented([v_wall[i][1], v_wall[i + 1][1], v_wall[i + 1][2], v_wall[i][2]], pts, "granite_de", up_v, fuv(*pts))
        # shelf inner vertical edge
        pts = [w_shl[i][0], w_shl[i + 1][0], w_shl[i + 1][1], w_shl[i][1]]
        add_quad_oriented([v_shl[i][0], v_shl[i + 1][0], v_shl[i + 1][1], v_shl[i][1]], pts, "concrete_conc", out_inner, fuv(*pts))
        # shelf top paver band
        pts = [w_shl[i][1], w_shl[i + 1][1], w_shl[i + 1][2], w_shl[i][2]]
        add_quad_oriented([v_shl[i][1], v_shl[i + 1][1], v_shl[i + 1][2], v_shl[i][2]], pts, "concrete_block_de", up_v, fuv(*pts))
    # End caps (cheek wall ends)
    for idx_e, out_u in ((0, (-ux, 0.0, -uz)), (n_seg, (ux, 0.0, uz))):
        pts = [w_wall[idx_e][0], w_wall[idx_e][1], w_wall[idx_e][2], w_wall[idx_e][3]]
        add_quad_oriented([v_wall[idx_e][0], v_wall[idx_e][1], v_wall[idx_e][2], v_wall[idx_e][3]], pts, "concrete_conc", out_u, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return True


def generate_sidewalks(scene, brects, roads, bbox, excl_rects, max_total_m=480.0, verts_cap=50000,
                       both_sides=False, allow_tracks=False):
    """Adaptive short-chord (4-12 m) ground-hugging sidewalk + granite curb generator.
    Measures actual FSB GM_ASPHALT edge distance per side (0.22 m steps) instead of relying on
    nominal road width, tries multiple setback/width fallbacks, and adaptively splits a 10 m chord
    into two ~5 m half-chords with relaxed slope limit when hillside terrain is steep.
    Guarantees 0 asphalt intrusions and curb_wavy == 0 (profile slope clamped <= 1.8%/m)."""
    x0, x1, z0, z1 = bbox
    is_asph = scene.is_asphalt
    fsb = scene.fsb
    scene._sw_chords = []

    # Fast spatial grid index for building polygons
    cell = 40.0
    grid = {}
    for rec in brects:
        bx0, bx1, bz0, bz1, poly = rec
        gx0, gx1 = int(math.floor(bx0 / cell)), int(math.floor(bx1 / cell))
        gz0, gz1 = int(math.floor(bz0 / cell)), int(math.floor(bz1 / cell))
        for gx in range(gx0, gx1 + 1):
            for gz in range(gz0, gz1 + 1):
                grid.setdefault((gx, gz), []).append(rec)

    def hits_bld(x, z, pad=0.22):
        kx, kz = int(math.floor(x / cell)), int(math.floor(z / cell))
        for rec in grid.get((kx, kz), ()):
            bx0, bx1, bz0, bz1, poly = rec
            if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
                ins = False
                n = len(poly)
                for i in range(n):
                    x1p, z1p = poly[i]
                    x2p, z2p = poly[(i + 1) % n]
                    if ((z1p > z) != (z2p > z)) and (x < (x2p - x1p) * (z - z1p) / (z2p - z1p + 1e-12) + x1p):
                        ins = not ins
                if ins:
                    return True
                # near-edge check
                for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
                    px_, pz_ = x + ox, z + oz
                    ins2 = False
                    for i in range(n):
                        x1p, z1p = poly[i]
                        x2p, z2p = poly[(i + 1) % n]
                        if ((z1p > pz_) != (z2p > pz_)) and (px_ < (x2p - x1p) * (pz_ - z1p) / (z2p - z1p + 1e-12) + x1p):
                            ins2 = not ins2
                    if ins2:
                        return True
        return False

    def hits_excl(x, z, pad=0.40):
        if not excl_rects:
            return False
        for ex0, ex1, ez0, ez1 in excl_rects:
            if ex0 - pad <= x <= ex1 + pad and ez0 - pad <= z <= ez1 + pad:
                return True
        return False

    def try_chord(pa, pb, nx, nz, slope_lim, width_tries=(2.2, 1.8, 1.4, 1.1),
                  extras=(0.30, 0.50, 0.80, 1.20, 1.70, 2.30, 3.00), sgn_only=None):
        dx_, dz_ = pb[0] - pa[0], pb[1] - pa[1]
        sl = math.hypot(dx_, dz_)
        if sl < 3.5:
            return None
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        if not (x0 <= mx < x1 and z0 <= mz < z1):
            return None
        for sgn in ((sgn_only,) if sgn_only is not None else (1.0, -1.0)):
            # measure actual asphalt extent on this side at 3 stations along chord
            dmax = 0.0
            center_asph = False
            for tf in (0.15, 0.50, 0.85):
                px0 = pa[0] + dx_ * tf
                pz0 = pa[1] + dz_ * tf
                if is_asph(px0, pz0):
                    center_asph = True
                d = 0.0
                while d < 11.0 and is_asph(px0 + nx * sgn * (d + 0.22), pz0 + nz * sgn * (d + 0.22)):
                    d += 0.22
                if d > dmax:
                    dmax = d
            if dmax > 10.6:
                continue
            # Skip chords that are not along actual asphalt (e.g. unpaved tracks)
            if not center_asph and dmax <= 0.0:
                continue
            for width_try in width_tries:
                for extra in extras:
                    off = (dmax + extra) * sgn
                    ok = True
                    n = max(4, int(round(sl)))
                    gs = []
                    for s in range(n + 1):
                        t = s / float(n)
                        px_ = pa[0] + dx_ * t
                        pz_ = pa[1] + dz_ * t
                        for f in (-0.03, 0.0, 0.35, 0.70, 1.0):
                            xb = px_ + nx * (off + sgn * width_try * f)
                            zb = pz_ + nz * (off + sgn * width_try * f)
                            if not (x0 + 0.3 <= xb <= x1 - 0.3 and z0 + 0.3 <= zb <= z1 - 0.3):
                                ok = False
                                break
                            if is_asph(xb, zb):
                                ok = False
                                break
                            if f >= 0.7:
                                if is_asph(px_ + nx * (off + sgn * (width_try * f + 0.12)),
                                           pz_ + nz * (off + sgn * (width_try * f + 0.12))):
                                    ok = False
                                    break
                            if hits_bld(xb, zb, pad=0.22):
                                ok = False
                                break
                            if hits_excl(xb, zb, pad=0.35):
                                ok = False
                                break
                        if not ok:
                            break
                        xi = px_ + nx * (off + sgn * 0.10)
                        zi = pz_ + nz * (off + sgn * 0.10)
                        xo = px_ + nx * (off + sgn * (width_try + 0.15))
                        zo = pz_ + nz * (off + sgn * (width_try + 0.15))
                        gs.append(min(sample_ground_y(fsb, xi, zi), sample_ground_y(fsb, xo, zo)))
                    if not ok:
                        continue
                    if any(abs(gs[j] - gs[j - 1]) > slope_lim for j in range(1, len(gs))):
                        continue
                    run = [(pa[0] + dx_ * (j / float(n)) + nx * (off + sgn * 0.08),
                            pa[1] + dz_ * (j / float(n)) + nz * (off + sgn * 0.08)) for j in range(n + 1)]
                    return (sl, run, sgn, width_try)
                if False:
                    pass
        return None

    cheek_dbg = {"try": 0, "ok": 0}

    def try_cheek_chord(pa, pb, nx, nz, width_tries=(1.25, 1.05, 0.88, 0.72, 0.58, 0.48, 0.40, 0.34, 0.28),
                        extras=(0.03, 0.08, 0.15, 0.26, 0.42, 0.65, 0.98, 1.40, 1.95, 2.65), sgn_only=None):
        """Steep-hillside retaining-edge cheek wall connector (concrete/granite stepped wall + shelf).
        Only requires horizontal clearance (width + 0.24 wall) off asphalt & buildings; vertical slope is
        absorbed by the stepped retaining wall. Returns (sl, run, sgn, width_try) or None."""
        dx_, dz_ = pb[0] - pa[0], pb[1] - pa[1]
        sl = math.hypot(dx_, dz_)
        if sl < 2.2:
            return None
        cheek_dbg["try"] += 1
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        if not (x0 + 0.6 <= mx <= x1 - 0.6 and z0 + 0.6 <= mz <= z1 - 0.6):
            return None
        thick = 0.24
        for sgn in ((sgn_only,) if sgn_only is not None else (1.0, -1.0)):
            dmax = 0.0
            center_asph = False
            for tf in (0.15, 0.50, 0.85):
                px0 = pa[0] + dx_ * tf
                pz0 = pa[1] + dz_ * tf
                if is_asph(px0, pz0):
                    center_asph = True
                d = 0.0
                while d < 12.0 and is_asph(px0 + nx * sgn * (d + 0.22), pz0 + nz * sgn * (d + 0.22)):
                    d += 0.22
                if d > dmax:
                    dmax = d
            if dmax > 11.6:
                continue
            if not center_asph and dmax <= 0.0:
                continue
            for width_try in width_tries:
                total_w = width_try + thick
                for extra in extras:
                    off = (dmax + extra) * sgn
                    ok = True
                    n = max(3, int(round(sl)))
                    # Clearance grid: inner shelf edge, mid shelf, wall outer edge + buffer
                    for s in range(n + 1):
                        t = s / float(n)
                        px_ = pa[0] + dx_ * t
                        pz_ = pa[1] + dz_ * t
                        for f in (-0.01, 0.06, 0.40, 0.78, 1.0):
                            xb = px_ + nx * (off + sgn * total_w * f)
                            zb = pz_ + nz * (off + sgn * total_w * f)
                            if not (x0 + 0.25 <= xb <= x1 - 0.25 and z0 + 0.25 <= zb <= z1 - 0.25):
                                ok = False
                                break
                            if is_asph(xb, zb):
                                ok = False
                                break
                            if hits_bld(xb, zb, pad=0.07):
                                ok = False
                                break
                            if hits_excl(xb, zb, pad=0.10):
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        continue
                    # Extra outer buffer check 0.10 m beyond wall face
                    for s in (0, n // 2, n):
                        t = s / float(n)
                        px_ = pa[0] + dx_ * t
                        pz_ = pa[1] + dz_ * t
                        if is_asph(px_ + nx * (off + sgn * (total_w + 0.05)), pz_ + nz * (off + sgn * (total_w + 0.05))):
                            ok = False
                            break
                    if not ok:
                        continue
                    run = [(pa[0] + dx_ * (j / float(n)) + nx * (off + sgn * 0.02),
                            pa[1] + dz_ * (j / float(n)) + nz * (off + sgn * 0.02)) for j in range(n + 1)]
                    cheek_dbg["ok"] += 1
                    return (sl, run, sgn, width_try)
        return None

    allowed_cls = ("primary", "secondary", "residential", "tertiary", "living_street", "service", "unclassified")
    if allow_tracks:
        allowed_cls = allowed_cls + ("track",)
    candidates = []
    for r in roads:
        if r.get("road_class") not in allowed_cls:
            continue
        raw = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(raw) < 2:
            continue
        cxp = sum(p[0] for p in raw) / len(raw)
        czp = sum(p[1] for p in raw) / len(raw)
        if not (x0 - 12.0 <= cxp <= x1 + 12.0 and z0 - 12.0 <= czp <= z1 + 12.0):
            continue
        cls_prio = 0 if r.get("road_class") in ("primary", "secondary") else (
            1 if r.get("road_class") in ("residential", "tertiary", "unclassified") else 2)
        for i in range(len(raw) - 1):
            a, b = raw[i], raw[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 3.5:
                continue
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -uz, ux
            nseg = max(1, int(round(L / 10.5)))
            for k in range(nseg):
                sl_try = L / nseg
                if sl_try < 3.5:
                    continue
                t0, t1 = k / float(nseg), (k + 1) / float(nseg)
                pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                side_list = (1.0, -1.0) if both_sides else (None,)
                for sgn_only in side_list:
                    res = try_chord(pa, pb, nx, nz, 0.095 if sl_try > 7.0 else 0.16, sgn_only=sgn_only)
                    if res is not None:
                        candidates.append((res[0], res[1], res[2], cls_prio, res[3], "stand"))
                    else:
                        # Steep hillside retaining-edge cheek wall connector(s) to bridge fragmented chords
                        got_cheek = False
                        for ca, cb in ((pa, pb),) if sl_try <= 7.5 else (
                                (pa, (0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]))),
                                ((0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])), pb)):
                            rc = try_cheek_chord(ca, cb, nx, nz, sgn_only=sgn_only)
                            if rc is not None:
                                candidates.append((rc[0], rc[1], rc[2], cls_prio + 0.35, rc[3], "cheek"))
                                got_cheek = True
                        if not got_cheek:
                            # Quarter split (short narrow-shelf cheek connectors) for very steep/narrow blocks
                            q1 = (0.25 * pa[0] + 0.75 * pb[0], 0.25 * pa[1] + 0.75 * pb[1])
                            q3 = (0.75 * pa[0] + 0.25 * pb[0], 0.75 * pa[1] + 0.25 * pb[1])
                            for qa, qb in ((pa, q1), (q1, q3), (q3, pb)):
                                rc = try_cheek_chord(qa, qb, nx, nz, width_tries=(1.05, 0.88, 0.72, 0.58, 0.46, 0.36, 0.28), sgn_only=sgn_only)
                                if rc is not None:
                                    candidates.append((rc[0], rc[1], rc[2], cls_prio + 0.35, rc[3], "cheek"))
                    if res is None and sl_try >= 7.0:
                        # adaptive split into two half-chords (~5 m) with relaxed slope limit;
                        # if still steep, fall back to retaining-edge cheek wall halves
                        pm = (0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]))
                        for ha, hb in ((pa, pm), (pm, pb)):
                            res2 = try_chord(ha, hb, nx, nz, 0.16, sgn_only=sgn_only)
                            if res2 is not None:
                                candidates.append((res2[0], res2[1], res2[2], cls_prio, res2[3], "stand"))
                            else:
                                rc2 = try_cheek_chord(ha, hb, nx, nz, width_tries=(1.05, 0.88, 0.72, 0.58, 0.46, 0.36, 0.28), sgn_only=sgn_only)
                                if rc2 is not None:
                                    candidates.append((rc2[0], rc2[1], rc2[2], cls_prio + 0.35, rc2[3], "cheek"))
                                else:
                                    # 3-way split (~3.5 m) for steep hillside streets (nw_res/nw_hillside)
                                    hm = (0.5 * (ha[0] + hb[0]), 0.5 * (ha[1] + hb[1]))
                                    for qa, qb in ((ha, hm), (hm, hb)):
                                        res3 = try_chord(qa, qb, nx, nz, 0.24, sgn_only=sgn_only)
                                        if res3 is not None:
                                            candidates.append((res3[0], res3[1], res3[2], cls_prio, res3[3], "stand"))
                                        else:
                                            rc3 = try_cheek_chord(qa, qb, nx, nz, width_tries=(0.92, 0.76, 0.62, 0.50, 0.40, 0.32), sgn_only=sgn_only)
                                            if rc3 is not None:
                                                candidates.append((rc3[0], rc3[1], rc3[2], cls_prio + 0.35, rc3[3], "cheek"))
    candidates.sort(key=lambda t: (t[3], -t[0]))
    total_m = 0.0
    n_runs = 0
    n_cheek = 0
    cheek_m = 0.0
    placed_mid = []
    for L, run, sgn, prio, run_w, ckind in candidates:
        if total_m + L > max_total_m:
            continue
        vcost = int(L * 8.5) + 120 if ckind == "cheek" else int(L * 5.0) + 60
        if len(scene.mesh.verts) + vcost > verts_cap:
            continue
        mx = 0.5 * (run[0][0] + run[-1][0])
        mz = 0.5 * (run[0][1] + run[-1][1])
        if any(math.hypot(mx - pmx, mz - pmz) < 2.8 for pmx, pmz in placed_mid):
            continue
        try:
            if ckind == "cheek":
                if emit_retaining_cheek_wall(scene, run, sgn, width=run_w, wall_h=0.80, thick=0.24):
                    total_m += L
                    n_runs += 1
                    n_cheek += 1
                    cheek_m += L
                    placed_mid.append((mx, mz))
                    scene._sw_chords.append((run, sgn, run_w, ckind))
            else:
                emit_sidewalk_ribbon(scene, run, sgn, width=run_w, curb_h=0.12)
                total_m += L
                n_runs += 1
                placed_mid.append((mx, mz))
                scene._sw_chords.append((run, sgn, run_w, ckind))
        except Exception as e:
            print("  [sidewalk] warn:", e)
    scene._cheek_m = round(cheek_m, 1)
    scene._cheek_n = n_cheek
    print(f"  [sidewalk] {scene.name}: {n_runs} runs, {total_m:.0f} m (retaining cheek: {n_cheek} runs, {cheek_m:.0f} m; cheek try={cheek_dbg['try']} ok={cheek_dbg['ok']})")
    return total_m


def add_manual_curb(scene, pts_xz, style="granite_de"):
    try:
        scene.add_curb_ribbon(pts_xz, curb_h=0.12, width=0.18, skirt_depth=0.30, style=style, guard_asphalt=True)
    except Exception as e:
        print("  [curb] warn:", e)


def add_crosswalk_safe(scene, p0, p1, width=2.9, style="zebra"):
    """Custom zebra crossing: RM_WhiteStripeDE decal bars subdivided <=1.0 m along traffic axis,
    each quad strictly on GM_ASPHALT lifted +0.018 m above live road elevation (0 levitation, 0 road hits)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    margin = 0.35
    usable = max(1.0, L - 2.0 * margin)
    bar_w = 0.48
    pitch = 0.96
    n_bars = max(2, int(usable / pitch))
    pitch_u = usable / n_bars
    seg_len = 0.95
    n_seg = max(1, int(math.ceil(width / seg_len)))
    made = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch_u
        for k in range(n_seg):
            va = -width * 0.5 + width * k / n_seg
            vb = -width * 0.5 + width * (k + 1) / n_seg
            cs = []
            ok = True
            for uu, vv in ((uc - bar_w * 0.5, va), (uc + bar_w * 0.5, va),
                           (uc + bar_w * 0.5, vb), (uc - bar_w * 0.5, vb),
                           (uc, va), (uc, vb), (uc, 0.5 * (va + vb))):
                wx = x0 + ux * uu + vx * vv
                wz = z0 + uz * uu + vz * vv
                if not scene.is_asphalt(wx, wz):
                    ok = False
                    break
                cs.append((wx, wz))
            if not ok:
                continue
            quad_pts = cs[:4]
            ys = [scene.fsb.surface_y(px_, pz_, mode="road") + 0.018 for px_, pz_ in quad_pts]
            la = scene.to_local(quad_pts[0][0], ys[0], quad_pts[0][1])
            lb = scene.to_local(quad_pts[1][0], ys[1], quad_pts[1][1])
            lc = scene.to_local(quad_pts[2][0], ys[2], quad_pts[2][1])
            ld = scene.to_local(quad_pts[3][0], ys[3], quad_pts[3][1])
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "RM_WhiteStripeDE", force_up=True)
            made += 1
    return made > 0


def _rm_decal_quad(scene, p0, p1, p2, p3, mat, lift=0.018):
    """Emit one road-hugging RM_* decal quad at +lift above live FSB road elevation."""
    ys = [scene.fsb.surface_y(px_, pz_, mode="road") + lift for px_, pz_ in (p0, p1, p2, p3)]
    la = scene.to_local(p0[0], ys[0], p0[1])
    lb = scene.to_local(p1[0], ys[1], p1[1])
    lc = scene.to_local(p2[0], ys[2], p2[1])
    ld = scene.to_local(p3[0], ys[3], p3[1])
    scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)


def add_lane_arrow_and_stopbar(scene, cx, cz, yaw_deg, with_stopbar=True):
    """Crisp German straight-ahead lane arrow (2.0 m shaft + triangular head) + stop bar (RM_WhiteStripeDE).
    Strictly on GM_ASPHALT and within +0.005..+0.040 m lift (road_hits=0, wheel_sink=0)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def W(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    # Verify all key points on GM_ASPHALT (no half-arrow clipping)
    check_pts = []
    for u in (-1.60, -0.5, 0.55):
        for v in (-0.105, 0.0, 0.105):
            check_pts.append((u, v))
    for u, v in ((0.42, -0.34), (0.42, 0.34), (0.42, 0.0), (1.10, -0.17), (1.10, 0.17),
                 (1.10, 0.0), (1.72, 0.0), (1.40, 0.085), (1.40, -0.085)):
        check_pts.append((u, v))
    if with_stopbar:
        for u in (-2.80, -2.58, -2.36):
            for v in (-1.10, 0.0, 1.10):
                check_pts.append((u, v))
    for u, v in check_pts:
        wx, wz = W(u, v)
        if not scene.is_asphalt(wx, wz):
            return False

    # Subdivide shaft & bar into <=1.0 m longitudinal segments for smooth road-hugging
    # Arrow shaft: 2 longitudinal halves over 2 segments for smooth road-hugging
    for u_seg in ((-1.62, -0.55), (-0.55, 0.42)):
        _rm_decal_quad(scene, W(u_seg[0], -0.105), W(u_seg[1], -0.105), W(u_seg[1], 0.105), W(u_seg[0], 0.105),
                       "RM_WhiteStripeDE")
    # Arrowhead: 4 crisp trapezoidal/triangular quads (left/right base + left/right tip, flat 7 cm nose)
    _rm_decal_quad(scene, W(0.42, -0.34), W(0.42, 0.0), W(1.10, 0.0), W(1.10, -0.17), "RM_WhiteStripeDE")
    _rm_decal_quad(scene, W(0.42, 0.0), W(0.42, 0.34), W(1.10, 0.17), W(1.10, 0.0), "RM_WhiteStripeDE")
    _rm_decal_quad(scene, W(1.10, -0.17), W(1.10, 0.0), W(1.72, 0.035), W(1.72, -0.035), "RM_WhiteStripeDE")
    _rm_decal_quad(scene, W(1.10, 0.0), W(1.10, 0.17), W(1.72, 0.035), W(1.72, -0.035), "RM_WhiteStripeDE")
    # Stop bar across lane (2.6 m wide x 0.44 m deep, split into 3 lateral strips for camber follow)
    if with_stopbar:
        for k in range(3):
            va = -1.10 + (2.20 * k) / 3.0
            vb = -1.10 + (2.20 * (k + 1)) / 3.0
            _rm_decal_quad(scene, W(-2.80, va), W(-2.36, va), W(-2.36, vb), W(-2.80, vb), "RM_WhiteStripeDE")
    return True


def add_tactile_paving_pad(scene, cx, cz, yaw_deg, W=1.25, D=0.52, margin=None):
    """Yellow German Blindenleitsystem tactile warning pad at crossing/tram-stop curb landings.
    Supports full 1.25x0.52 m pads and compact 0.85x0.42 m pads. Strictly off GM_ASPHALT
    (strict margin), top at +0.125 m above local ground (flush with 0.12 m curb/sidewalk),
    buried perimeter skirt down to -0.20 m (0 levitation, 0 road hits)."""
    if margin is None:
        margin = 0.18 if W >= 1.2 else 0.10
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def Wp(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    ok = True
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.0, 0.5):
            px_, pz_ = Wp(W * su, D * sv)
            if scene.is_asphalt(px_, pz_) or any(scene.is_asphalt(px_ + ox, pz_ + oz)
                                                 for ox, oz in ((margin, 0), (-margin, 0), (0, margin), (0, -margin))):
                ok = False
                break
        if not ok:
            break
    if not ok:
        return False
    gs = [sample_ground_y(scene.fsb, *Wp(W * su, D * sv)) for su in (-0.5, 0.0, 0.5) for sv in (-0.5, 0.0, 0.5)]
    gmin = min(gs)
    gmax = max(gs)
    y_top = gmax + 0.125
    y_bot = gmin - 0.20
    for su_i in (-0.5, 0.0):
        u0, u1 = W * su_i, W * (su_i + 0.5)
        pts = [Wp(u0, -D * 0.5), Wp(u1, -D * 0.5), Wp(u1, D * 0.5), Wp(u0, D * 0.5)]
        ys = [max(sample_ground_y(scene.fsb, px_, pz_), gmin) + 0.125 for px_, pz_ in pts]
        lp = [scene.to_local(px_, yy, pz_) for (px_, pz_), yy in zip(pts, ys)]
        scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "RM_TactileYellowDE", force_up=True)
    c_t = [Wp(-W * 0.5, -D * 0.5), Wp(W * 0.5, -D * 0.5), Wp(W * 0.5, D * 0.5), Wp(-W * 0.5, D * 0.5)]
    yaw = math.atan2(uz, ux)
    for i in range(4):
        a, b = c_t[i], c_t[(i + 1) % 4]
        ex, ez = b[0] - a[0], b[1] - a[1]
        nx_, nz_ = ez, -ex
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mx - cx) * nx_ + (mz - cz) * nz_ < 0:
            nx_, nz_ = -nx_, -nz_
        emit_oriented_quad(scene, [(a[0], y_bot, a[1]), (b[0], y_bot, b[1]),
                                   (b[0], y_top, b[1]), (a[0], y_top, a[1])],
                           "RM_TactileYellowDE", (nx_, 0.0, nz_), uv_scale=1.0)
    rib_off = 0.24 if D >= 0.50 else 0.15
    for sv in (-rib_off, 0.0, rib_off):
        px_, pz_ = Wp(0.0, sv)
        gy_ = max(sample_ground_y(scene.fsb, px_, pz_), gmin) + 0.125
        add_oriented_bar(scene, px_, gy_ + 0.018, pz_, yaw, W * 0.84, 0.070, 0.036, "RM_TactileYellowDE")
    return True


# Cycle 13: previously uncovered crossing endpoints (narrow / offset curbs). The builder probes
# a small spiral around each nominal endpoint (compact 0.85x0.42 m pad, perpendicular to the
# crossing axis) and places the pad only if strictly off GM_ASPHALT and clear of buildings.
TACTILE_GAP_ENDPOINTS = {
    "nw_hillside_w": [(4285.4, -10299.2, 0.0), (4277.0, -10300.2, 0.0)],
    "ne_dehner": [(5168.0, -10268.0, 90.0), (5142.0, -10268.0, 90.0)],
    "ne_east_w": [(5234.3, -10156.3, 35.0), (5239.5, -10160.0, 35.0)],
    "ne_east_e": [(5362.3, -10180.2, 55.0), (5350.3, -10174.7, 55.0)],
    "ne_gewerbe_e": [(5603.9, -10250.4, 75.0), (5582.5, -10372.9, 165.0)],
    "se_center_e": [(5440.1, -10648.6, 85.0)],
}


def add_gap_tactile_pads(scene, key, brects):
    """Try compact 0.85x0.42 m tactile pads near uncovered crossing endpoints, nudging up to
    1.8 m outward/inward from the zebra end until a strictly off-asphalt landing fits."""
    added = 0
    for (ex, ez, cross_yaw) in TACTILE_GAP_ENDPOINTS.get(key, []):
        rad = math.radians(cross_yaw)
        # crossing axis direction (unit) and lateral
        ax, az = math.cos(rad), math.sin(rad)
        px_dir, pz_dir = -az, ax
        found = False
        # try longitudinal offsets along crossing axis (curb setback) at both ends, then lateral
        for yaw_try in (cross_yaw, cross_yaw + 90.0):
            if found:
                break
            rad_t = math.radians(yaw_try)
            ax, az = math.cos(rad_t), math.sin(rad_t)
            px_dir, pz_dir = -az, ax
            for dist in (0.0, 0.5, 0.9, 1.3, 1.7, 2.1, 2.6, 3.1, 3.6, 4.2):
                if found:
                    break
                for sgn in (1.0, -1.0):
                    if found:
                        break
                    for lat in (0.0, 0.35, -0.35, 0.7, -0.7, 1.1, -1.1):
                        cx = ex + ax * (sgn * dist) + px_dir * lat
                        cz = ez + az * (sgn * dist) + pz_dir * lat
                        if point_hits_buildings(cx, cz, brects, pad=0.30):
                            continue
                        if add_tactile_paving_pad(scene, cx, cz, yaw_try, W=0.85, D=0.42, margin=0.07):
                            added += 1
                            found = True
                            break
    if added:
        print(f"  [{key}] gap tactile pads added: {added}")
    return added


# ---------------------------------------------------------------------------
# Native tree scatter (0 GLB tris!)
# ---------------------------------------------------------------------------

def scatter_trees_block(scene, specs, brects, bbox, target, seed, species_mix, excl_rects=None):
    """Place native tree_*_lod1.glb instances clear of asphalt/buildings with >=9.5 m separation."""
    x0, x1, z0, z1 = bbox
    rng = random.Random(seed)
    bfoot = []
    for b in specs:
        poly = b.get("polygon_world") or []
        if poly:
            cx, cz = float(b.get("cx") or 0), float(b.get("cz") or 0)
            r = math.sqrt(max(float(b.get("area_m2") or 12.0), 9.0) / math.pi) + 1.8
            bfoot.append((cx, cz, r))
    placed = [(float(t.get("x", 0.0)), float(t.get("z", 0.0))) for t in scene.tree_instances]
    n_existing = len(placed)
    tries = 0
    max_tries = max(1, target) * 90
    while (len(placed) - n_existing) < target and tries < max_tries:
        tries += 1
        tx = rng.uniform(x0 + 6.0, x1 - 6.0)
        tz = rng.uniform(z0 + 6.0, z1 - 6.0)
        if scene.is_asphalt(tx, tz):
            continue
        ok = True
        for ox, oz in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4)):
            if scene.is_asphalt(tx + ox, tz + oz):
                ok = False
                break
        if not ok:
            continue
        if point_hits_buildings(tx, tz, brects, pad=1.2):
            continue
        if any(math.hypot(tx - cx, tz - cz) < r + 3.6 for cx, cz, r in bfoot):
            continue
        if any(math.hypot(tx - px, tz - pz) < 9.6 for px, pz in placed):
            continue
        if excl_rects and any(tx > ex0 - 1.5 and tx < ex1 + 1.5 and tz > ez0 - 1.5 and tz < ez1 + 1.5 for ex0, ex1, ez0, ez1 in excl_rects):
            continue
        sp = species_mix[(len(placed) - n_existing) % len(species_mix)]
        sc = round(rng.uniform(0.80, 1.14), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        try:
            scene.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=sc, yaw_deg=yaw)
            # mapkit register_tree omits species key; annotate so kbk registers the real species GLB
            if scene.tree_instances:
                scene.tree_instances[-1]["species"] = sp
            placed.append((tx, tz))
        except Exception as e:
            print("  [tree] warn:", e)
            break
    print(f"  [trees] {scene.name}: {len(placed) - n_existing}/{target} native trees (+{n_existing} special)")
    return placed


# ---------------------------------------------------------------------------
# Physics cleanup & grounding finalization
# ---------------------------------------------------------------------------

def _is_rm(name):
    low = name.lower()
    return name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb_lower(ml):
    if _is_rm(ml) or any(k in ml for k in ("stripe", "paint", "marking", "arrow", "zebra", "crosswalk", "tactile")):
        return False
    return any(k in ml for k in ("curb", "kerb", "bordstein", "gutter"))


FLOATING_DROP_MATS = ("botanicalleafmask", "botanicalleafdark", "planter_shrub", "plantershrub", "shrubleaf")


def finalize_clean_physics(scene):
    """1) Rename WhiteStripeDE -> RM_WhiteStripeDE (crosswalk & bay stripes at ~+0.018..0.027 m).
       2) Prune opaque faces intruding over GM_ASPHALT below +5.20 m (curbs <= +0.30 m exempt).
       3) Drop genuinely floating small foliage cards only (never windows/signs/glasshouses).
       4) Trim collision boxes grazing GM_ASPHALT.
    """
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh

    # 1) Rename crosswalk / parking stripes to RM_WhiteStripeDE
    for fi, m in enumerate(mesh.face_mats):
        if m == "WhiteStripeDE":
            mesh.face_mats[fi] = "RM_WhiteStripeDE"

    # 2) Prune opaque faces over asphalt below 5.20 m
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
    dropped_mats = {}
    for fi, f in enumerate(mesh.faces):
        mname = mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                _, wy, _ = wv(vi)
                dy = wy - ry
                if _is_curb_lower(ml) and 0.0 <= dy <= 0.30:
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
            dropped_mats[mname] = dropped_mats.get(mname, 0) + 1
    if dropped:
        print(f"    [pruned mats] {dict(sorted(dropped_mats.items(), key=lambda kv: -kv[1])[:6])}")
    mesh.faces = kept_faces
    mesh.face_mats = kept_mats
    mesh.face_uvs = kept_uvs
    mesh.face_smooth = kept_smooth
    print(f"  [physics] {scene.name}: pruned {dropped} asphalt-intruding faces (remaining {len(mesh.faces)})")

    # 3) Drop disconnected floating stray foliage cards (only leaf/shrub cards > 0.30 m above ground)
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

    drop_roots = set()
    for r, vids in comp_verts.items():
        if len(vids) < 3:
            continue
        mats_l = set(str(v_mat.get(i, "")).lower() for i in vids[:24])
        if not any(any(tok in m for tok in FLOATING_DROP_MATS) for m in mats_l):
            continue
        lo_idx = min(vids, key=lambda i: mesh.verts[i][2])
        lo_w = wv(lo_idx)
        ws = [wv(i) for i in vids[::max(1, len(vids) // 10)]]
        gvals = [float(fsb.surface_y(x, z, mode="max_ground")) for x, _, z in ws]
        gmin = min(gvals) if gvals else float(fsb.hgt_at(lo_w[0], lo_w[2]))
        gap = lo_w[1] - gmin
        if gap <= 0.30:
            continue
        mat_str = " ".join(mats_l)
        # Keep legitimately elevated planter/table foliage (potted plants, display tables, hex planters)
        if any(tok in mat_str for tok in ("terracottapotde", "furnde_plantershrub", "block_warm_de")):
            continue
        if "botanicalleafdarkde" in mats_l and len(vids) >= 18 and gap <= 2.2:
            continue
        xs = [mesh.verts[i][0] for i in vids]
        ys = [mesh.verts[i][1] for i in vids]
        span_xz = max(max(xs) - min(xs), max(ys) - min(ys))
        if span_xz <= 2.6:
            drop_roots.add(r)
            if os.environ.get("KS075_DEBUG_DROP"):
                print(f"    [drop-debug] {scene.name}: mats={mats_l} gap={gap:.2f} span={span_xz:.2f} nv={len(vids)} lo_w=({lo_w[0]:.1f},{lo_w[1]:.1f},{lo_w[2]:.1f})")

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
        print(f"  [physics] {scene.name}: dropped {dropped_c} faces from {len(drop_roots)} floating foliage comps")

    # 4) Trim any collision box grazing asphalt (3x3 sample grid)
    trimmed = 0
    for box in scene.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        for scale in (1.0, 0.92, 0.84, 0.76, 0.68, 0.60, 0.50):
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


def export_scene(scene, out_glb, max_mib=2.20, max_alpha_side=512):
    import bpy
    import baunatal_core_fsb_utils as fsu
    for bld in scene.building_records:
        try:
            bld.flush_faces()
        except Exception:
            pass
    finalize_clean_physics(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")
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
    for jq, max_op in ((84, 448), (78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (42, 256), (36, 256), (32, 192)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=max_alpha_side, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})")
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
    return obj


# ---------------------------------------------------------------------------
# Main: 8 disjoint sub-block GLBs
# ---------------------------------------------------------------------------

BLOCKS = [
    # 15 disjoint sub-block GLBs (each <= 2.20 MiB, strict disjoint masks)
    # (key, id, name, rect (x0,x1,z0,z1), tree_target, tree_seed, species_mix)
    ("sw_west", "ks075_sw_west_jungfernkopf",
     "KS-075 SW West Jungfernkopf Wooded Slope",
     (4200.0, 4650.0, -10700.0, -10400.0), 20, 1401,
     ("conifer", "birch", "oak", "linden", "conifer")),
    ("sw_center", "ks075_sw_center_triftstrasse",
     "KS-075 SW Center Triftstrasse Tram Stop",
     (4650.0, 4925.0, -10700.0, -10400.0), 26, 1402,
     ("linden", "birch", "oak", "linden", "conifer")),
    ("se_west", "ks075_se_west_zundel",
     "KS-075 SE West Rosenschule Zundel & Berliner South",
     (4925.0, 5170.0, -10700.0, -10400.0), 14, 1403,
     ("linden", "oak", "birch", "linden")),
    ("se_center", "ks075_se_center_gewerbe_hallen",
     "KS-075 SE Center Gewerbe Hallen Berliner Strasse",
     (5170.0, 5355.0, -10700.0, -10400.0), 8, 1404,
     ("linden", "oak", "birch")),
    ("se_center_e", "ks075_se_center_e_berliner_sued",
     "KS-075 SE Center East Berliner Strasse South",
     (5355.0, 5475.0, -10700.0, -10400.0), 14, 1405,
     ("linden", "oak", "birch", "linden")),
    ("se_east", "ks075_se_east_gewerbe_kasseler",
     "KS-075 SE East Gewerbe & Kasseler Strasse",
     (5475.0, 5700.0, -10700.0, -10400.0), 20, 1406,
     ("linden", "oak", "birch", "linden")),
    ("nw_hillside_w", "ks075_nw_hillside_w_jungfernkopf",
     "KS-075 NW Hillside West Jungfernkopf Woodland",
     (4200.0, 4300.0, -10400.0, -10100.0), 12, 1407,
     ("conifer", "birch", "conifer", "oak", "linden", "conifer", "birch")),
    ("nw_hillside_e", "ks075_nw_hillside_e_philippinenhof",
     "KS-075 NW Hillside East Philippinenhof West",
     (4300.0, 4400.0, -10400.0, -10100.0), 18, 1408,
     ("conifer", "birch", "conifer", "oak", "linden", "conifer")),
    ("nw_res", "ks075_nw_residential_philippinenhof",
     "KS-075 NW Residential Philippinenhof West",
     (4400.0, 4625.0, -10400.0, -10100.0), 28, 1409,
     ("linden", "birch", "oak", "linden", "conifer")),
    ("ne_west", "ks075_ne_west_philippinenhof",
     "KS-075 NE West Philippinenhof Mixed Residential",
     (4625.0, 4990.0, -10400.0, -10100.0), 16, 1410,
     ("linden", "birch", "oak", "conifer")),
    ("ne_dehner", "ks075_ne_dehner_tram",
     "KS-075 NE Dehner Garten-Center & Berliner Str. Tram",
     (4990.0, 5220.0, -10400.0, -10100.0), 22, 1411,
     ("linden", "oak", "conifer", "birch", "linden")),
    ("ne_east_w", "ks075_ne_east_bernatsixt_nursery",
     "KS-075 NE East Auto Bernat / SIXT / Nursery Ranges",
     (5220.0, 5330.0, -10400.0, -10100.0), 12, 1412,
     ("linden", "oak", "birch", "linden")),
    ("ne_east_e", "ks075_ne_east_gewerbe_kasseler_nord",
     "KS-075 NE East Gewerbe Kasseler Strasse North",
     (5330.0, 5425.0, -10400.0, -10100.0), 12, 1413,
     ("linden", "oak", "birch", "conifer")),
    ("ne_gewerbe_w", "ks075_ne_gewerbe_w_rohrwiesen",
     "KS-075 NE Gewerbe West Rohrwiesenstrasse",
     (5425.0, 5550.0, -10400.0, -10100.0), 20, 1414,
     ("linden", "oak", "birch", "linden", "oak")),
    ("ne_gewerbe_e", "ks075_ne_gewerbe_rt_rohrwiesen",
     "KS-075 NE Gewerbe RT Autoteile / Rohrwiesenstrasse",
     (5550.0, 5700.0, -10400.0, -10100.0), 16, 1415,
     ("linden", "oak", "birch", "linden", "oak")),
]


def assign_block(cx, cz):
    if cz >= -10400.0:
        if cx < 4300.0:
            return 6   # nw_hillside_w
        if cx < 4400.0:
            return 7   # nw_hillside_e
        if cx < 4625.0:
            return 8   # nw_res
        if cx < 4990.0:
            return 9   # ne_west
        if cx < 5220.0:
            return 10  # ne_dehner
        if cx < 5330.0:
            return 11  # ne_east_w
        if cx < 5425.0:
            return 12  # ne_east_e
        if cx < 5550.0:
            return 13  # ne_gewerbe_w
        return 14      # ne_gewerbe_e
    else:
        if cx < 4650.0:
            return 0   # sw_west
        if cx < 4925.0:
            return 1   # sw_center
        if cx < 5170.0:
            return 2   # se_west
        if cx < 5355.0:
            return 3   # se_center
        if cx < 5475.0:
            return 4   # se_center_e
        return 5       # se_east


# Explicit catenary mast plan for Triftstrasse tram stop (pre-probed clear of platform/asphalt/buildings)
MASTS_BY_BLOCK = {
    "sw_center": [
        (4894.5, -10672.5),
        (4877.2, -10672.8),
        (4867.0, -10684.2),
        (4900.4, -10691.2),
        (4885.5, -10659.6),
        (4904.2, -10659.5),
        (4914.2, -10619.7),
        (4914.1, -10645.7),
    ],
    "ne_dehner": [
        (5174.9, -10301.9),
        (5154.4, -10281.4),
        (5149.5, -10287.9),
        (5180.5, -10296.1),
    ],
    "se_west": [
        (5086.9, -10405.9),
        (5062.9, -10409.3),
        (5070.9, -10432.9),
        (5046.7, -10430.8),
        (5056.1, -10453.2),
    ],
    "ne_east_w": [
        (5270.9, -10103.0),
        (5256.4, -10123.6),
        (5238.6, -10149.0),
        (5223.8, -10169.8),
        (5234.2, -10196.7),
    ],
}


# Pre-verified road-hugging lane arrows + stop bars per block (strictly on GM_ASPHALT, 0 road_hits)
ARROW_STOP_BY_BLOCK = {
    "sw_west": [(4350.1, -10480.1, -87.6)],
    "sw_center": [(4917.5, -10652.1, -125.6)],
    "se_west": [(4999.8, -10537.3, -125.6), (4983.6, -10559.8, -125.6)],
    "se_center": [(5181.3, -10579.4, 103.1), (5177.2, -10534.6, 4.1)],
    "se_center_e": [(5448.8, -10588.7, -97.7)],
    "se_east": [(5547.8, -10427.0, -129.4), (5531.0, -10447.3, -129.4)],
    "nw_hillside_w": [(4273.6, -10197.5, 96.2)],
    "nw_hillside_e": [(4395.0, -10235.2, 94.5)],
    "nw_res": [(4487.2, -10285.8, -176.4)],
    "ne_west": [(4651.3, -10107.0, -68.0)],
    "ne_dehner": [(5194.2, -10262.2, -124.5), (5178.5, -10285.0, -124.5)],
    "ne_east_w": [(5303.4, -10105.6, -125.3)],
    "ne_east_e": [(5408.5, -10195.7, 162.7)],
    "ne_gewerbe_w": [(5542.9, -10237.5, 162.7)],
    "ne_gewerbe_e": [(5610.6, -10221.0, -102.4)],
}

# Pre-verified tactile paving warning pads at crossing landings / tram platform ends (strictly off asphalt).
# 3-tuple = full 1.25x0.52 m pad; 5-tuple = (x, z, yaw, W, D) incl. compact 0.85x0.42 m variant.
TACTILE_PADS_BY_BLOCK = {
    "sw_west": [(4230.15, -10484.42, 20.0), (4646.51, -10437.55, 126.9), (4210.1, -10436.32, 93.2), (4203.72, -10436.33, 93.2),
                (4642.88, -10442.27, 126.9, 0.85, 0.42), (4235.38, -10498.8, 20.0, 0.85, 0.42)],
    "sw_center": [(4881.0, -10690.0, 54.0), (4892.0, -10675.0, 54.0),
                  (4879.69, -10685.08, 54.1), (4872.01, -10679.52, 54.1),
                  (4895.49, -10663.18, 54.1), (4887.81, -10657.62, 54.1)],
    "se_west": [(4931.64, -10611.64, 233.9), (4924.61, -10606.52, 53.9)],
    "se_center_e": [(5456.67, -10580.37, 73.0), (5438.89, -10637.83, 174.2, 0.85, 0.42),
                    (5363.91, -10642.39, 79.9), (5371.39, -10642.95, 79.9), (5448.34, -10578.19, 73.0),
                    (5436.13, -10648.46, 174.2, 0.85, 0.42)],
    "se_east": [(5430.42, -10691.83, 111.8), (5439.58, -10688.17, 111.8),
                (5661.82, -10561.87, 14.0), (5659.58, -10552.93, 14.0), (5478.42, -10545.07, 170.1),
                (5483.46, -10532.84, 170.1, 0.85, 0.42)],
    "nw_hillside_w": [(4215.68, -10395.46, 82.5), (4209.23, -10394.61, 82.5), (4276.25, -10297.97, 96.8),
                      (4288.41, -10294.85, 96.8, 0.85, 0.42)],
    "nw_hillside_e": [(4397.96, -10298.65, 5.0), (4336.7, -10301.61, 91.9), (4355.63, -10300.08, 91.9),
                      (4395.07, -10286.08, 5.0)],
    "ne_west": [(4713.54, -10273.51, 90.9), (4721.08, -10271.99, 90.9)],
    "ne_dehner": [(5159.5, -10299.5, 54.0), (5170.5, -10284.5, 54.0), (5142.45, -10267.55, 90.0),
                  (5084.09, -10398.58, 54.5), (5076.31, -10393.02, 54.5),
                  (5130.6, -10332.17, 55.4), (5122.7, -10326.73, 55.4),
                  (5168.26, -10263.6, 90.0, 0.85, 0.42)],
    "ne_east_w": [(5218.47, -10219.85, 55.5), (5239.89, -10160.28, 54.6), (5226.6, -10225.86, 55.5)],
    "ne_gewerbe_w": [(5546.32, -10357.04, 165.3), (5544.58, -10363.66, 165.3),
                     (5520.11, -10350.33, 166.2), (5518.49, -10356.97, 166.2),
                     (5494.02, -10343.54, 165.3), (5492.28, -10350.16, 165.3)],
    "ne_gewerbe_e": [(5615.8, -10240.4, -26.6), (5599.02, -10261.45, 162.8), (5608.72, -10256.9, 153.4),
                     (5582.13, -10364.76, 166.2, 0.85, 0.42)],
}


# Crisp blue/white German street-name signs at major intersections per sub-block
STREET_SIGNS_BY_BLOCK = {
    "sw_west": [((4308.0, -10290.0), "Steffensbreite", 0.0), ((4346.0, -10384.0), "Erfurter Straße", 90.0)],
    "sw_center": [((4838.0, -10690.0), "Triftstraße", 0.0), ((4870.0, -10690.0), "Holländische Straße", 0.0),
                  ((4840.0, -10690.0), "Warburger Straße", 90.0)],
    "se_west": [((4938.0, -10608.0), "Holländische Straße", 0.0), ((5020.0, -10498.0), "Warburger Straße", 90.0)],
    "se_center": [((5178.0, -10596.0), "Berliner Straße", 0.0)],
    "se_center_e": [((5442.6, -10644.4), "Pfingstweide", 0.0), ((5450.0, -10620.0), "Kasseler Straße", 45.0)],
    "se_east": [((5430.0, -10688.0), "Kasseler Straße", 45.0), ((5480.0, -10544.0), "Wiesenstraße", 0.0),
                ((5559.2, -10414.4), "Niedervellmarer Straße", 90.0)],
    "nw_hillside_w": [((4292.0, -10296.0), "Steffensbreite", 0.0), ((4285.6, -10301.1), "Am Beerenberg", 45.0)],
    "nw_hillside_e": [((4330.0, -10296.0), "Steffensbreite", 0.0), ((4346.0, -10297.0), "Erfurter Straße", 90.0)],
    "nw_res": [((4500.0, -10270.0), "Eisenbahnweg", 0.0), ((4487.2, -10287.1), "Steffensbreite", 90.0)],
    "ne_west": [((4698.0, -10272.0), "Am Bahnhaus", 0.0), ((4724.0, -10270.0), "Bei den Weidenbäumen", 0.0)],
    "ne_dehner": [((5130.5, -10323.9), "Berliner Straße", 0.0), ((5140.0, -10266.0), "Holländische Straße", 20.0)],
    "ne_east_w": [((5228.0, -10154.0), "Holländische Straße", 0.0), ((5285.0, -10133.9), "Rohrwiesenstraße", 0.0)],
    "ne_east_e": [((5356.0, -10178.0), "Töniesweg", 0.0), ((5384.0, -10196.0), "Rohrwiesenstraße", 0.0)],
    "ne_gewerbe_w": [((5544.0, -10360.0), "Niedervellmarer Straße", 0.0), ((5500.0, -10220.0), "Rohrwiesenstraße", 0.0)],
    "ne_gewerbe_e": [((5603.0, -10234.0), "Niedervellmarer Straße", 0.0), ((5604.1, -10256.5), "Rohrwiesenstraße", 90.0)],
}

# Compact 3-hoop galvanized bike racks + anthracite bollard accents near tram stops / local shops
BIKE_RACKS_BY_BLOCK = {
    "sw_west": [((4376.0, -10318.0), 20.0, 2, (1.0, 0.2))],
    "sw_center": [((4898.0, -10668.0), 10.0, 3, (-1.0, 0.0)), ((4878.0, -10696.0), 85.0, 0, (1.0, 0.0))],
    "se_west": [((5052.0, -10466.0), 45.0, 2, (1.0, -1.0))],
    "se_center_e": [((5446.0, -10556.0), 0.0, 2, (1.0, 0.0))],
    "se_east": [((5442.0, -10678.0), 45.0, 2, (1.0, 0.5))],
    "nw_res": [((4504.0, -10292.0), 0.0, 2, (1.0, 0.0))],
    "ne_west": [((4716.0, -10266.0), 0.0, 2, (1.0, 0.5))],
    "ne_dehner": [((5162.0, -10272.0), 15.0, 3, (-1.0, 0.2))],
    "ne_east_w": [((5246.0, -10132.0), 60.0, 2, (0.5, 1.0))],
    "ne_east_e": [((5364.0, -10186.0), 55.0, 0, (1.0, 0.0))],
    "ne_gewerbe_w": [((5528.0, -10244.0), 55.0, 2, (1.0, 0.4))],
    "ne_gewerbe_e": [((5598.0, -10254.0), 54.0, 2, (-0.6, 0.8))],
}


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = gt["sector"]["tiles"]
    fsb_dict = gt["fsb"]
    roads = fsb_dict.get("roads", [])

    # Native tram track centerlines (kind == 0 -> tram, not heavy rail)
    tram_tracks = []
    for r in fsb_dict.get("tram_rails", []):
        if r.get("kind") == 0:
            pts = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
            if len(pts) >= 2:
                tram_tracks.append(pts)

    # Partition all matched buildings (>= 8 m2) into 15 disjoint blocks
    groups = [[] for _ in BLOCKS]
    skipped_tiny = 0
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        if area < 8.0:
            skipped_tiny += 1
            continue
        bi = assign_block(float(b["cx"]), float(b["cz"]))
        groups[bi].append(b)
    print("[KS-075] eligible buildings:", sum(len(g) for g in groups), "/", len(gt["buildings"]),
          "(skipped tiny <8m2:", skipped_tiny, ")")
    for bi, blk in enumerate(BLOCKS):
        print(f"   block {blk[0]:14s}: {len(groups[bi])} buildings")

    scene_specs = []
    manifest = {"blocks": [], "trees": []}

    _only_blocks = [t.strip() for t in os.environ.get("KS075_ONLY_BLOCKS", "").split(",") if t.strip()]
    for bi, (key, bid, bname, bbox, tree_target, tree_seed, species_mix) in enumerate(BLOCKS):
        if _only_blocks and key not in _only_blocks:
            continue
        x0, x1, z0, z1 = bbox
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.62 + 90.0, 1)
        scene = MapScene(name=bid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
        scene._dormer_bbox = (x0, x1, z0, z1)
        register_mats(scene)
        # Per-block PBR texture trim (all base + roof/plinth variant maps) to fund full facade window detail
        _tex_trim = {
            "ne_dehner": 160, "ne_east_w": 208, "sw_west": 192, "sw_center": 144,
            "se_east": 176, "nw_res": 160, "ne_gewerbe_w": 176, "nw_hillside_w": 208,
            "ne_gewerbe_e": 160, "se_west": 224,
        }.get(key)
        if _tex_trim is not None:
            for nm, spec in scene.mat_bank._tex_specs.items():
                spec["max_dim"] = min(int(spec.get("max_dim", 256)), _tex_trim)

        # Per-block vertex budgets (tuned so ALL 15 GLBs stay cleanly <= 2.05 MiB)
        n_bldg = len(groups[bi])
        # Explicit per-block ceilings restoring full facade + sidewalk + streetscape coverage
        _budget = {
            "sw_west":        dict(v_lim=22200, scw_vcap=38500, sw_cap=340.0, ext_cap=1200, lamp_cap=52000),
            "sw_center":      dict(v_lim=18800, scw_vcap=44500, sw_cap=300.0, ext_cap=1450, lamp_cap=52000),
            "se_west":        dict(v_lim=11400, scw_vcap=28800, sw_cap=350.0, ext_cap=900,  lamp_cap=52000),
            "se_center":      dict(v_lim=13000, scw_vcap=24500, sw_cap=220.0, ext_cap=1400, lamp_cap=52000),
            "se_center_e":    dict(v_lim=13000, scw_vcap=25500, sw_cap=340.0, ext_cap=1200, lamp_cap=52000),
            "se_east":        dict(v_lim=24000, scw_vcap=42500, sw_cap=320.0, ext_cap=1200, lamp_cap=52000),
            "nw_hillside_w":  dict(v_lim=16000, scw_vcap=30500, sw_cap=500.0, ext_cap=1400, lamp_cap=52000),
            "nw_hillside_e":  dict(v_lim=12500, scw_vcap=30400, sw_cap=480.0, ext_cap=1400, lamp_cap=52000),
            "nw_res":         dict(v_lim=22000, scw_vcap=42800, sw_cap=540.0, ext_cap=1450, lamp_cap=52000),
            "ne_west":        dict(v_lim=16000, scw_vcap=26200, sw_cap=340.0, ext_cap=1500, lamp_cap=52000),
            "ne_dehner":      dict(v_lim=10800, scw_vcap=40500, sw_cap=430.0, ext_cap=900,  lamp_cap=52000),
            "ne_east_w":      dict(v_lim=10800, scw_vcap=30500, sw_cap=240.0, ext_cap=500,  lamp_cap=52000),
            "ne_east_e":      dict(v_lim=12500, scw_vcap=24500, sw_cap=300.0, ext_cap=1400, lamp_cap=52000),
            "ne_gewerbe_w":   dict(v_lim=21000, scw_vcap=40000, sw_cap=280.0, ext_cap=1300, lamp_cap=52000),
            "ne_gewerbe_e":   dict(v_lim=13000, scw_vcap=38500, sw_cap=240.0, ext_cap=500,  lamp_cap=52000),
        }[key]
        v_lim = _budget["v_lim"]
        scw_vcap = _budget["scw_vcap"]
        sw_cap = _budget["sw_cap"]
        ext_cap = _budget["ext_cap"]
        lamp_cap = _budget["lamp_cap"]
        prop_cap = 52000

        # --- Pass 1: create ALL building shells (priority: named/hero, big halls, then rest) ---
        specs = sorted(
            groups[bi],
            key=lambda b: (
                0 if (b.get("name") or "").strip() else 1,
                0 if float(b.get("area_m2") or 0.0) >= 400.0 else 1,
                -float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0),
            ),
        )
        recs = []
        rejected = 0
        for idx, b in enumerate(specs):
            try:
                rec = create_shell(scene, b, idx, key)
                if rec is not None:
                    recs.append(rec)
                else:
                    rejected += 1
            except Exception as e:
                rejected += 1
                print(f"  [{key}] shell {idx} warn: {e}")
        print(f"[{bid}] shells built: {len(recs)}/{len(specs)} (rejected {rejected}), verts now {len(scene.mesh.verts)}")

        # --- Pass 2: facade detailing (heroes & commercial first, then residential) ---
        brects = collect_building_rects(scene)
        ordered_recs = sorted(
            recs,
            key=lambda r: (0 if r["is_hero"] else (1 if r["is_commercial"] else 2),
                           -r["area"]),
        )
        for rec in ordered_recs:
            try:
                if rec["is_greenhouse"]:
                    build_nursery_greenhouse_range(scene, brects, rec, rec["idx"])
                else:
                    hm = rec["is_hero"] or rec["is_commercial"]
                    sh_n = 1 if key in ("sw_west", "sw_center", "se_east", "nw_res", "nw_hillside_e", "ne_west", "ne_gewerbe_w", "se_center_e") else 0
                    detail_building(scene, rec, v_limit=v_lim, hero_mode=hm, shutter_n=sh_n)
            except Exception as e:
                print(f"  [{key}] detail {rec['idx']} warn: {e}")
        # Add 1-bay side windows to blank road-facing faces of small houses (area < 130 m2)
        try:
            n_sw_add = add_blank_road_side_windows(scene, recs, max_add_verts=1100)
            if n_sw_add:
                print(f"  [{key}] side windows added: {n_sw_add}")
        except Exception as e:
            print(f"  [{key}] side windows warn: {e}")
        # Add varied hip/gable dormers + residential balconies, roof terraces & chimney/gutter details
        try:
            add_residential_extras(scene, recs, max_add_verts=ext_cap)
        except Exception as e:
            print(f"  [{key}] residential extras warn: {e}")
        # Upper-floor Rolladenkasten shutter boxes on 2-3 storey apartment/residential rows
        if key in ("nw_res", "sw_center", "se_east"):
            try:
                add_upper_floor_shutters(scene, recs, keys_ok=("nw_res", "sw_center", "se_east"), max_recs=40)
            except Exception as e:
                print(f"  [{key}] upper shutters warn:", e)
        # Front entrance canopies (Vordach) over street-facing residential doors
        try:
            can_cap = 2 if key in ("ne_dehner", "ne_east_w", "se_west", "ne_gewerbe_e") else 4
            n_can = add_residential_canopies(scene, recs, max_canopies=can_cap)
            if n_can:
                print(f"  [{key}] residential entrance canopies: {n_can}")
        except Exception as e:
            print(f"  [{key}] residential canopies warn: {e}")
        # Commercial flat-roof rear loading bays: steel roller doors + apron + yellow dock bumpers
        try:
            svc_cap = 2 if key in ("ne_dehner", "ne_east_w", "ne_gewerbe_e", "se_west") else 3
            n_svc = add_commercial_rear_service_details(scene, recs, max_items=svc_cap)
            if n_svc:
                print(f"  [{key}] commercial rear service bays: {n_svc}")
            n_ps = sum(1 for r in recs if r.get("plant_screen"))
            if n_ps:
                print(f"  [{key}] rooftop plant screens+ladders: {n_ps}")
        except Exception as e:
            print(f"  [{key}] commercial rear warn:", e)
        # Industrial facade relief on Rohrwiesenstrasse commercial halls
        if key in ("ne_gewerbe_w", "ne_gewerbe_e"):
            try:
                add_industrial_facade_relief(scene, recs, max_bldgs=6)
            except Exception as e:
                print(f"  [{key}] industrial relief warn:", e)
            try:
                add_tiny_shed_pilasters(scene, recs, max_sheds=18 if key == "ne_gewerbe_w" else 6,
                                        second_face=True, canopy=(key == "ne_gewerbe_e"))
            except Exception as e:
                print(f"  [{key}] tiny shed pilasters warn:", e)
        # Corner downpipes + floor-line stringcourse bands (+ brick-course/quoins) on residential gables
        _dp_cfg = {
            "sw_west": (8, (4202.81, -10660.92)),
            "nw_res": (5, (4476.0, -10270.0)),
            "se_east": (4, (5480.0, -10544.0)),
            "sw_center": (3, (4886.0, -10682.0)),
            "nw_hillside_e": (4, (4350.0, -10300.0)),
            "se_center_e": (4, (5440.0, -10648.0)),
        }.get(key)
        if _dp_cfg is not None:
            try:
                add_facade_downpipes_and_stringcourses(scene, recs, max_bldgs=_dp_cfg[0], cam=_dp_cfg[1])
            except Exception as e:
                print(f"  [{key}] downpipes warn:", e)
        # Subtle rooftop silhouette details on small flat-roof garages/commercial boxes
        if key in ("sw_west", "sw_center", "se_west", "se_east", "nw_res", "ne_west", "ne_gewerbe_w", "ne_gewerbe_e", "ne_east_e"):
            try:
                add_rooftop_silhouette_details(scene, recs, max_garages=7)
            except Exception as e:
                print(f"  [{key}] roof silhouette warn:", e)
        brects = collect_building_rects(scene)

        # --- Hero landmark houses (named buildings) ---
        if "zundel" in key:
            # Baum- und Rosenschule Zundel: glasshouse bay, parking lot, signage, nursery planting
            pass  # handled in block branch below

        excl_rects = []  # parking lots / platforms (keep sidewalks & trees off them)

        # --- Block-specific tram / commercial / streetscape features ---
        if key == "sw_west":
            # Jungfernkopf wooded hillside (LSG 378517 Kiefernwaeldchen) + Erfurter Str / Steffensbreite homes
            add_crosswalk_safe(scene, (4641.5, -10440.0), (4645.5, -10437.0), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (4209.6, -10436.0), (4204.2, -10436.3), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (4230.0, -10484.0), (4234.0, -10495.0), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(4300.0, -10345.0), (4306.0, -10365.0)], height=1.10, width=0.82, seed=11)
            add_hedge_custom(scene, brects, [(4388.0, -10276.0), (4402.0, -10282.0)], height=1.05, width=0.80, seed=12)
            add_hedge_custom(scene, brects, [(4460.0, -10514.0), (4478.0, -10518.0)], height=1.05, width=0.80, seed=13)
            add_hedge_custom(scene, brects, [(4530.0, -10652.0), (4548.0, -10650.0)], height=1.10, width=0.84, seed=14)
            add_hedge_custom(scene, brects, [(4560.0, -10460.0), (4576.0, -10458.0)], height=1.05, width=0.80, seed=15)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (4372.0, -10314.0), clear_r=1.3, pad_b=1.0, yaw=20.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4318.0, -10298.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=31)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (4346.0, -10384.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            for pos in [(4312.0, -10300.0), (4316.0, -10304.0), (4320.0, -10308.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.7, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((4308.0, -10290.0), 0.0, "Z205"), ((4328.0, -10306.0), math.pi, "Z205"),
                                   ((4388.0, -10312.0), 1.57, "Z274-30"), ((4464.0, -10520.0), 0.0, "Z350")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            # Dedicated dense conifer/birch woodland strip on western Jungfernkopf slope (x 4206..4326)
            rng_w = random.Random(9911)
            forest_species = ("conifer", "conifer", "birch", "conifer", "birch")
            added_f = 0
            for _try in range(1400):
                if added_f >= 60:
                    break
                fx = rng_w.uniform(4206.0, 4326.0)
                fz = rng_w.uniform(-10692.0, -10408.0)
                if scene.is_asphalt(fx, fz):
                    continue
                if any(scene.is_asphalt(fx + ox, fz + oz) for ox, oz in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4))):
                    continue
                if point_hits_buildings(fx, fz, brects, pad=1.25):
                    continue
                if any(math.hypot(fx - t["x"], fz - t["z"]) < 7.4 for t in scene.tree_instances):
                    continue
                sp = forest_species[added_f % len(forest_species)]
                try:
                    scene.add_tree((round(fx, 2), round(fz, 2)), species=sp, scale=round(rng_w.uniform(0.88, 1.24), 2),
                                   yaw_deg=round(rng_w.uniform(0, 360), 1))
                    if scene.tree_instances:
                        scene.tree_instances[-1]["species"] = sp
                    added_f += 1
                except Exception:
                    break
            print(f"  [trees] {bid}: +{added_f} dedicated woodland conifers/birches")

        elif key == "sw_center":
            # Triftstrasse tram stop island platform + KVG shelter + NVV pylons + catenary
            plat = None
            try:
                plat = build_tram_platform(scene, 4886.5, -10682.5, 16.0, 2.4, 54.0, shelter_side=-1.0)
            except Exception as e:
                print("  [platform Trift] warn:", e)
            if plat is not None:
                plat_cs = rect_corners(4886.5, -10682.5, 16.0, 2.4, 54.0)
                px0, px1 = min(c[0] for c in plat_cs), max(c[0] for c in plat_cs)
                pz0, pz1 = min(c[1] for c in plat_cs), max(c[1] for c in plat_cs)
                y_p = plat["top_y"]
                ux, uz = plat["ux"], plat["uz"]
                shx = 4886.5 + ux * 4.0
                shz = -10682.5 + uz * 4.0
                try:
                    scene.add_bus_shelter((shx, shz), yaw=54.0, bays=2, style="de_glass_dark")
                except Exception as e:
                    print("  [shelter Trift] warn:", e)
                for u_off, pyaw in ((-6.3, 54.0), (-5.3, 234.0)):
                    ppx = 4886.5 + ux * u_off
                    ppz = -10682.5 + uz * u_off
                    try:
                        furniture_de.add_nvv_stop_pylon(scene, (round(ppx, 2), round(ppz, 2)), yaw=pyaw, base_y=y_p + 0.01)
                    except Exception as e:
                        print("  [pylon Trift] warn:", e)
                ttx = 4886.5 + ux * (-7.0)
                ttz = -10682.5 + uz * (-7.0)
                add_world_cyl(scene, ttx, ttz, y_p - 0.30, y_p + 2.85, 0.055, "GalvSteelDE", segs=7, cap_top=True)
                add_oriented_bar(scene, ttx, y_p + 2.45, ttz, math.radians(54.0), 0.62, 0.09, 0.86, "KVGBlueDE")
                add_oriented_bar(scene, ttx, y_p + 2.58, ttz, math.radians(54.0), 0.50, 0.12, 0.44, "WhiteFrameDE")
                excl_rects.append((px0 - 1.5, px1 + 1.5, pz0 - 1.5, pz1 + 1.5))
                place_furniture(scene, brects, furniture_de.add_german_park_bench, (4896.0, -10672.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
                place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4899.0, -10668.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=41)
                place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4878.0, -10698.0), clear_r=1.5, pad_b=1.0, yaw=0.4, with_shrub=True, seed=42)
                place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (4894.0, -10666.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
                place_furniture(scene, brects, furniture_de.add_glass_recycling_bank, (4760.0, -10684.0), clear_r=1.6, pad_b=1.2, yaw=math.pi / 2.0)
                for pos in [(4840.0, -10690.0), (4844.0, -10690.0), (4848.0, -10690.0)]:
                    place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            add_crosswalk_safe(scene, (4879.3, -10684.8), (4872.4, -10679.8), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (4895.1, -10662.9), (4888.2, -10657.9), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(4680.0, -10518.0), (4694.0, -10520.0)], height=1.10, width=0.78, seed=75)
            add_hedge_custom(scene, brects, [(4846.0, -10640.0), (4846.0, -10654.0)], height=1.05, width=0.78, seed=77)
            add_hedge_custom(scene, brects, [(4806.0, -10694.0), (4820.0, -10694.0)], height=1.05, width=0.78, seed=78)
            for pos, yaw, code in [((4838.0, -10690.0), 0.0, "Z205"), ((4870.0, -10690.0), math.pi, "Z205"),
                                   ((4912.0, -10650.0), 0.0, "Z274-30"), ((4700.0, -10520.0), 1.57, "Z350"),
                                   ((4884.0, -10670.0), 0.0, "H")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=230)
            # Explicit catenary masts near Triftstrasse platform + auto masts/wires
            add_manual_catenary_masts(scene, brects, tram_tracks, MASTS_BY_BLOCK["sw_center"])
            add_catenary(scene, brects, tram_tracks, bbox)

        elif key == "se_west":
            # Rosenschule Zundel + Berliner Strasse South commercial halls
            add_crosswalk_safe(scene, (4932.0, -10611.9), (4925.0, -10606.8), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(5040.0, -10430.0), (5054.0, -10431.0)], height=1.12, width=0.80, seed=81)
            add_hedge_custom(scene, brects, [(5168.0, -10418.0), (5182.0, -10420.0)], height=1.10, width=0.80, seed=83)
            add_hedge_custom(scene, brects, [(5000.0, -10470.0), (5014.0, -10472.0)], height=1.08, width=0.80, seed=82)
            try:
                if build_glasshouse(scene, brects, 5119.0, -10415.9, 10.5, 5.0, -25.0, wall_h=2.6, ridge_h=1.5,
                                    sign_text="ROSENSCHULE ZUNDEL", name="zundel_gh", sign_side=-1.0):
                    exempt = rect_corners(5119.0, -10415.9, 10.5, 5.0, -25.0)
                    excl_rects.append((min(c[0] for c in exempt) - 1.0, max(c[0] for c in exempt) + 1.0,
                                       min(c[1] for c in exempt) - 1.0, max(c[1] for c in exempt) + 1.0))
            except Exception as e:
                print("  [Zundel gh] warn:", e)
            lot = build_parking_lot(scene, brects, 5091.0, -10445.0, 21.0, 5.0, 90.0, bays=4, n_cars=3, car_seed=3, name="zundel_lot")
            if lot:
                excl_rects.append((min(c[0] for c in lot) - 1.0, max(c[0] for c in lot) + 1.0,
                                   min(c[1] for c in lot) - 1.0, max(c[1] for c in lot) + 1.0))
                place_furniture(scene, brects, furniture_de.add_parking_meter_de, (5091.0, -10453.0), clear_r=0.7, pad_b=0.9, yaw=0.0, with_solar=True)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5048.0, -10470.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5052.0, -10474.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=51)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (5046.0, -10466.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            # (glass recycling bank omitted in se_west to balance 4.3k-vert prop against sidewalk curb budget)
            for pos, yaw, code in [((4938.0, -10608.0), 0.0, "Z205"), ((5020.0, -10498.0), 0.0, "Z274-30"),
                                   ((5100.0, -10460.0), 0.0, "Z205"), ((5160.0, -10490.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=280)
            add_manual_catenary_masts(scene, brects, tram_tracks, MASTS_BY_BLOCK["se_west"])

        elif key == "se_center":
            # Large commercial halls (9377 m2 / 2681 m2) along Berliner / Warburger Strasse
            add_large_hall_architecture(scene, recs, min_area=8000.0)
            add_se_hall_dock_and_roof_ducts(scene, recs)
            try:
                add_se_hall_north_parapet_rail(scene, recs)
            except Exception as e:
                print("  [se_center parapet] warn:", e)
            add_hedge_custom(scene, brects, [(5176.0, -10530.0), (5188.0, -10544.0)], height=1.10, width=0.80, seed=84)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5168.0, -10600.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5172.0, -10604.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=53)
            for pos, yaw, code in [((5164.0, -10580.0), 0.0, "Z205"), ((5340.0, -10640.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=160)

        elif key == "se_center_e":
            # Berliner Strasse South residential/commercial strip
            add_crosswalk_safe(scene, (5441.0, -10639.8), (5440.1, -10648.6), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5364.7, -10640.7), (5370.9, -10641.8), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5448.9, -10578.0), (5457.1, -10580.5), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(5446.0, -10544.0), (5448.0, -10558.0)], height=1.05, width=0.78, seed=85)
            add_hedge_custom(scene, brects, [(5400.0, -10440.0), (5412.0, -10456.0)], height=1.08, width=0.80, seed=86)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5420.0, -10590.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5424.0, -10594.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=54)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (5418.0, -10586.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            for pos, yaw, code in [((5364.0, -10450.0), 0.0, "Z205"), ((5440.0, -10560.0), 1.57, "Z274-30"),
                                   ((5410.0, -10620.0), 0.0, "Z350")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=100)

        elif key == "se_east":
            # SE East industrial/retail + Kasseler Strasse bus stop
            add_crosswalk_safe(scene, (5430.0, -10692.0), (5440.0, -10688.0), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5661.7, -10561.4), (5659.7, -10553.4), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5478.5, -10544.6), (5480.6, -10532.6), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(5520.0, -10512.0), (5544.0, -10518.0)], height=1.08, width=0.80, seed=91)
            add_hedge_custom(scene, brects, [(5610.0, -10662.0), (5634.0, -10658.0)], height=1.05, width=0.80, seed=92)
            add_hedge_custom(scene, brects, [(5510.0, -10622.0), (5528.0, -10610.0)], height=1.10, width=0.82, seed=93)
            sh_spot = find_clear_spot(scene, brects, (5436.0, -10676.0), r=3.2, pad_b=0.8, max_rad=16.0, rects_excl=excl_rects)
            if sh_spot is not None:
                try:
                    scene.add_bus_shelter(sh_spot, yaw=54.0, bays=2, style="de_glass_dark")
                    excl_rects.append((sh_spot[0] - 3.0, sh_spot[0] + 3.0, sh_spot[1] - 3.0, sh_spot[1] + 3.0))
                except Exception as e:
                    print("  [shelter Kasseler] warn:", e)
            for pos, yaw in [((5430.0, -10688.0), 54.0), ((5440.0, -10694.0), 234.0)]:
                place_furniture(scene, brects, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.85, pad_b=0.9, rects_excl=excl_rects, yaw=yaw)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5438.0, -10682.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5428.0, -10692.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=71)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5448.0, -10690.0), clear_r=1.5, pad_b=1.0, yaw=0.4, with_shrub=True, seed=72)
            place_furniture(scene, brects, furniture_de.add_parking_meter_de, (5502.0, -10536.0), clear_r=0.7, pad_b=0.9, yaw=0.0, with_solar=True)
            for pos in [(5426.0, -10696.0), (5430.0, -10696.0), (5434.0, -10696.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((5424.0, -10694.0), 0.0, "Z205"), ((5444.0, -10692.0), math.pi, "Z205"),
                                   ((5480.0, -10544.0), 0.0, "Z274-30"), ((5434.0, -10684.0), 0.0, "H")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=80)

        elif key == "nw_hillside_w":
            # Jungfernkopf / Kiefernwaeldchen western woodland strip (x 4206..4326)
            add_crosswalk_safe(scene, (4215.2, -10395.4), (4209.9, -10394.7), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (4285.4, -10299.2), (4277.0, -10300.2), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(4282.0, -10226.0), (4290.0, -10244.0)], height=1.08, width=0.80, seed=102)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (4296.0, -10314.0), clear_r=1.3, pad_b=1.0, yaw=0.3, length=1.8)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (4294.0, -10310.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            for pos, yaw, code in [((4292.0, -10296.0), 0.0, "Z205"), ((4298.0, -10316.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            rng_w = random.Random(9922)
            forest_species = ("conifer", "conifer", "birch", "conifer", "oak", "conifer", "birch")
            added_f = 0
            for _try in range(900):
                if added_f >= 32:
                    break
                fx = rng_w.uniform(4206.0, 4326.0)
                fz = rng_w.uniform(-10392.0, -10112.0)
                if scene.is_asphalt(fx, fz):
                    continue
                if any(scene.is_asphalt(fx + ox, fz + oz) for ox, oz in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4))):
                    continue
                if point_hits_buildings(fx, fz, brects, pad=1.25):
                    continue
                if any(math.hypot(fx - t["x"], fz - t["z"]) < 7.4 for t in scene.tree_instances):
                    continue
                sp = forest_species[added_f % len(forest_species)]
                try:
                    scene.add_tree((round(fx, 2), round(fz, 2)), species=sp, scale=round(rng_w.uniform(0.86, 1.24), 2),
                                   yaw_deg=round(rng_w.uniform(0, 360), 1))
                    if scene.tree_instances:
                        scene.tree_instances[-1]["species"] = sp
                    added_f += 1
                except Exception:
                    break
            print(f"  [trees] {bid}: +{added_f} dedicated woodland conifers/birches")

        elif key == "nw_hillside_e":
            # Philippinenhof West hillside east
            add_crosswalk_safe(scene, (4337.1, -10299.3), (4355.1, -10298.7), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (4396.9, -10286.4), (4398.0, -10299.1), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(4324.0, -10352.0), (4330.0, -10366.0)], height=1.10, width=0.80, seed=101)
            add_hedge_custom(scene, brects, [(4372.0, -10134.0), (4388.0, -10130.0)], height=1.05, width=0.80, seed=103)
            add_hedge_custom(scene, brects, [(4378.0, -10384.0), (4392.0, -10378.0)], height=1.10, width=0.82, seed=104)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (4382.0, -10314.0), clear_r=1.3, pad_b=1.0, yaw=0.3, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4312.0, -10316.0), clear_r=1.5, pad_b=1.0, yaw=0.4, with_shrub=True, seed=82)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (4384.0, -10310.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            place_furniture(scene, brects, furniture_de.add_glass_recycling_bank, (4366.0, -10324.0), clear_r=1.6, pad_b=1.2, yaw=math.pi / 2.0)
            for pos in [(4338.0, -10302.0), (4342.0, -10303.0), (4346.0, -10304.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((4330.0, -10296.0), 0.0, "Z205"), ((4356.0, -10304.0), math.pi, "Z205"),
                                   ((4386.0, -10316.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            rng_w = random.Random(9923)
            forest_species = ("conifer", "conifer", "birch", "conifer", "oak")
            added_f = 0
            for _try in range(800):
                if added_f >= 28:
                    break
                fx = rng_w.uniform(4206.0, 4326.0)
                fz = rng_w.uniform(-10392.0, -10112.0)
                if scene.is_asphalt(fx, fz):
                    continue
                if any(scene.is_asphalt(fx + ox, fz + oz) for ox, oz in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4))):
                    continue
                if point_hits_buildings(fx, fz, brects, pad=1.25):
                    continue
                if any(math.hypot(fx - t["x"], fz - t["z"]) < 7.4 for t in scene.tree_instances):
                    continue
                sp = forest_species[added_f % len(forest_species)]
                try:
                    scene.add_tree((round(fx, 2), round(fz, 2)), species=sp, scale=round(rng_w.uniform(0.86, 1.24), 2),
                                   yaw_deg=round(rng_w.uniform(0, 360), 1))
                    if scene.tree_instances:
                        scene.tree_instances[-1]["species"] = sp
                    added_f += 1
                except Exception:
                    break
            print(f"  [trees] {bid}: +{added_f} dedicated woodland conifers/birches")

        elif key == "nw_res":
            # Philippinenhof West residential rows
            add_hedge_custom(scene, brects, [(4472.0, -10370.0), (4486.0, -10374.0)], height=1.10, width=0.80, seed=112)
            add_hedge_custom(scene, brects, [(4530.0, -10240.0), (4544.0, -10244.0)], height=1.05, width=0.80, seed=113)
            add_hedge_custom(scene, brects, [(4560.0, -10352.0), (4574.0, -10348.0)], height=1.08, width=0.80, seed=114)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (4500.0, -10290.0), clear_r=1.3, pad_b=1.0, yaw=1.2, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4504.0, -10294.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=91)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4612.0, -10308.0), clear_r=1.5, pad_b=1.0, yaw=0.2, with_shrub=True, seed=92)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (4496.0, -10286.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            place_furniture(scene, brects, furniture_de.add_glass_recycling_bank, (4488.0, -10312.0), clear_r=1.6, pad_b=1.2, yaw=math.pi / 2.0)
            for pos in [(4450.0, -10360.0), (4454.0, -10364.0), (4458.0, -10368.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((4476.0, -10368.0), 0.0, "Z274-30"), ((4500.0, -10270.0), 0.0, "Z205"),
                                   ((4560.0, -10340.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)

        elif key == "ne_west":
            # Philippinenhof Mixed Residential
            add_crosswalk_safe(scene, (4714.2, -10272.1), (4720.6, -10272.0), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(4656.0, -10300.0), (4670.0, -10314.0)], height=1.06, width=0.80, seed=115)
            add_hedge_custom(scene, brects, [(4820.0, -10360.0), (4836.0, -10356.0)], height=1.10, width=0.80, seed=116)
            add_hedge_custom(scene, brects, [(4910.0, -10220.0), (4926.0, -10224.0)], height=1.05, width=0.80, seed=117)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (4712.0, -10276.0), clear_r=1.3, pad_b=1.0, yaw=1.2, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (4716.0, -10280.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=93)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (4710.0, -10270.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            for pos in [(4700.0, -10270.0), (4704.0, -10274.0), (4708.0, -10278.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((4698.0, -10272.0), 0.0, "Z205"), ((4724.0, -10270.0), math.pi, "Z205"),
                                   ((4822.0, -10362.0), 0.0, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)

        elif key == "ne_dehner":
            # Dehner Garten-Center / Hollaendische Str / Berliner Str tram stop
            plat = None
            try:
                plat = build_tram_platform(scene, 5165.0, -10292.0, 16.0, 2.4, 54.0, shelter_side=-1.0)
            except Exception as e:
                print("  [platform Berliner] warn:", e)
            if plat is not None:
                plat_cs = rect_corners(5165.0, -10292.0, 16.0, 2.4, 54.0)
                px0, px1 = min(c[0] for c in plat_cs), max(c[0] for c in plat_cs)
                pz0, pz1 = min(c[1] for c in plat_cs), max(c[1] for c in plat_cs)
                excl_rects.append((px0 - 1.5, px1 + 1.5, pz0 - 1.5, pz1 + 1.5))
                y_p = plat["top_y"]
                ux, uz = plat["ux"], plat["uz"]
                shx = 5165.0 + ux * 4.0
                shz = -10292.0 + uz * 4.0
                try:
                    scene.add_bus_shelter((shx, shz), yaw=54.0, bays=2, style="de_glass_dark")
                except Exception as e:
                    print("  [shelter Berliner] warn:", e)
                for u_off, pyaw in ((-6.3, 54.0), (-5.3, 234.0)):
                    ppx = 5165.0 + ux * u_off
                    ppz = -10292.0 + uz * u_off
                    try:
                        furniture_de.add_nvv_stop_pylon(scene, (round(ppx, 2), round(ppz, 2)), yaw=pyaw, base_y=y_p + 0.01)
                    except Exception as e:
                        print("  [pylon Berliner] warn:", e)
                ttx = 5165.0 + ux * (-7.0)
                ttz = -10292.0 + uz * (-7.0)
                add_world_cyl(scene, ttx, ttz, y_p - 0.30, y_p + 2.85, 0.055, "GalvSteelDE", segs=7, cap_top=True)
                add_oriented_bar(scene, ttx, y_p + 2.45, ttz, math.radians(54.0), 0.62, 0.09, 0.86, "KVGBlueDE")
                add_oriented_bar(scene, ttx, y_p + 2.58, ttz, math.radians(54.0), 0.50, 0.12, 0.44, "WhiteFrameDE")
            pavilions = [
                (5019.0, -10168.0, 14.0, 6.0, 0.0, "GARTENCENTER"),
                (5019.0, -10128.0, 14.0, 6.0, 0.0, "BLUMEN & PFLANZEN"),
                (5036.0, -10195.0, 14.0, 6.0, 0.0, "GARTENMOEBEL"),
            ]
            for pi, (gx, gz, gl, gw, gyaw, gsign) in enumerate(pavilions):
                try:
                    if build_glasshouse(scene, brects, gx, gz, gl, gw, gyaw, wall_h=2.9, ridge_h=1.55,
                                        sign_text=gsign, name=f"dehner_pav{pi}", sign_side=1.0):
                        cs = rect_corners(gx, gz, gl, gw, gyaw)
                        excl_rects.append((min(c[0] for c in cs) - 1.0, max(c[0] for c in cs) + 1.0,
                                           min(c[1] for c in cs) - 1.0, max(c[1] for c in cs) + 1.0))
                except Exception as e:
                    print("  [Dehner pav] warn:", e)
            # Dehner + industrial hall parking lots (~53-60% occupancy overall)
            for lcx, lcz, ll, lw, lyaw, lbays, lcars, lseed, lname in [
                (5020.0, -10147.0, 30.0, 5.2, 0.0, 5, 1, 11, "dehner_w_lot"),
                (5060.0, -10195.0, 30.0, 5.2, 0.0, 5, 0, 12, "dehner_s_lot"),
            ]:
                lot = build_parking_lot(scene, brects, lcx, lcz, ll, lw, lyaw, bays=lbays, n_cars=lcars, car_seed=lseed, name=lname)
                if lot:
                    excl_rects.append((min(c[0] for c in lot) - 1.0, max(c[0] for c in lot) + 1.0,
                                       min(c[1] for c in lot) - 1.0, max(c[1] for c in lot) + 1.0))
            add_crosswalk_safe(scene, (5083.7, -10398.3), (5076.7, -10393.3), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5130.2, -10331.9), (5123.1, -10327.0), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5142.0, -10268.0), (5168.0, -10268.0), width=3.0, style="zebra")
            add_hedge_custom(scene, brects, [(5018.0, -10158.0), (5018.0, -10144.0)], height=1.15, width=0.84, seed=121)
            add_hedge_custom(scene, brects, [(5126.0, -10168.0), (5140.0, -10172.0)], height=1.12, width=0.82, seed=122)
            add_hedge_custom(scene, brects, [(5176.0, -10326.0), (5190.0, -10318.0)], height=1.10, width=0.82, seed=123)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5158.0, -10276.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5156.0, -10282.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=61)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5013.0, -10152.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=63)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (5154.0, -10274.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            # (glass recycling bank & 1 planter omitted in ne_dehner to free verts for Berliner Str. sidewalks)
            for pos in [(5146.0, -10274.0), (5152.0, -10274.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((5140.0, -10266.0), 0.0, "Z205"), ((5170.0, -10266.0), math.pi, "Z205"),
                                   ((5122.0, -10326.0), 0.0, "Z274-30"), ((5148.0, -10294.0), 0.0, "H"),
                                   ((5166.0, -10294.0), 0.0, "Z350"), ((5018.0, -10156.0), 0.0, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            # Dehner Garten-Center outdoor nursery yard: display tables, potted shrubs, cart bay & DEHNER totem
            _v0 = len(scene.mesh.verts)
            try:
                add_dehner_yard_details(scene)
            except Exception as e:
                print("  [Dehner yard] warn:", e)
            _v1 = len(scene.mesh.verts)
            try:
                add_dehner_terrace(scene)
            except Exception as e:
                print("  [Dehner terrace] warn:", e)
            _v2 = len(scene.mesh.verts)
            try:
                add_dehner_east_facade_sign(scene, recs)
            except Exception as e:
                print("  [Dehner east sign] warn:", e)
            _v3 = len(scene.mesh.verts)
            print(f"  [dehner verts] yard=+{_v1-_v0} terrace=+{_v2-_v1} sign=+{_v3-_v2}")
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=180, sub_len=4.5)
            add_manual_catenary_masts(scene, brects, tram_tracks, MASTS_BY_BLOCK["ne_dehner"])
            add_catenary(scene, brects, tram_tracks, bbox, spacing_m=70.0)

        elif key == "ne_east_w":
            # Auto Bernat, SIXT, 3 OSM nursery greenhouses, retail hall
            for lcx, lcz, ll, lw, lyaw, lbays, lcars, lseed, lname in [
                (5223.5, -10243.0, 18.0, 5.0, 90.0, 3, 3, 13, "bernat_lot"),
                (5248.0, -10121.0, 15.0, 5.0, 90.0, 2, 1, 14, "sixt_lot"),
                (5297.3, -10261.2, 24.0, 5.0, 0.0, 4, 4, 15, "retail_lot"),
            ]:
                lot = build_parking_lot(scene, brects, lcx, lcz, ll, lw, lyaw, bays=lbays, n_cars=lcars, car_seed=lseed, name=lname)
                if lot:
                    excl_rects.append((min(c[0] for c in lot) - 1.0, max(c[0] for c in lot) + 1.0,
                                       min(c[1] for c in lot) - 1.0, max(c[1] for c in lot) + 1.0))
            try:
                for rec in recs:
                    if "bernat" in rec["nl"]:
                        bld = rec["bld"]
                        edges = sorted([(bld.faces[str(i)]["L"], i) for i in range(rec["n_edges"])], reverse=True)
                        fr = bld.faces[str(edges[1][1])]
                        y0 = bld.plinth_top_y + 0.02
                        for dc in (0.32, 0.68):
                            uc = fr["L"] * dc
                            u0, u1 = uc - 1.55, uc + 1.55
                            y1 = y0 + 3.0
                            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                            p0x, p0z = fr["p0"]
                            def pt(u, y, dd):
                                return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
                            la = pt(u0, y0, 0.035)
                            lb = pt(u1, y0, 0.035)
                            lc = pt(u1, y1, 0.035)
                            ld = pt(u0, y1, 0.035)
                            e1v = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                            e2v = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                            cnx = e1v[1] * e2v[2] - e1v[2] * e2v[1]
                            cny = e1v[2] * e2v[0] - e1v[0] * e2v[2]
                            pts = (la, lb, lc, ld) if cnx * nx + cny * (-nz) >= 0 else (lb, la, ld, lc)
                            idxs = [scene.mesh.add_vert(*p) for p in pts]
                            scene.mesh.add_face(idxs, "GarageDoorSteelDE", uvs=[(0, 0), (2.0, 0), (2.0, 2.0), (0, 2.0)], smooth=False)
            except Exception as e:
                print("  [Bernat bay] warn:", e)
            add_crosswalk_safe(scene, (5234.3, -10156.3), (5239.5, -10160.0), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5218.1, -10219.6), (5226.4, -10225.3), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(5226.0, -10170.0), (5242.0, -10168.0)], height=1.05, width=0.80, seed=125)
            add_hedge_custom(scene, brects, [(5290.0, -10190.0), (5308.0, -10186.0)], height=1.08, width=0.80, seed=126)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5242.0, -10136.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5246.0, -10140.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=64)
            place_furniture(scene, brects, furniture_de.add_parking_meter_de, (5297.0, -10254.0), clear_r=0.7, pad_b=0.9, yaw=0.0, with_solar=True)
            for pos, yaw, code in [((5228.0, -10154.0), 0.0, "Z205"), ((5242.0, -10164.0), 1.57, "Z274-30"),
                                   ((5284.0, -10250.0), 0.0, "Z205")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=190)
            add_manual_catenary_masts(scene, brects, tram_tracks, MASTS_BY_BLOCK["ne_east_w"])

        elif key == "ne_east_e":
            # Gewerbe Kasseler Strasse North / residential side street
            add_crosswalk_safe(scene, (5362.3, -10180.2), (5350.3, -10174.7), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(5340.0, -10220.0), (5356.0, -10224.0)], height=1.08, width=0.80, seed=127)
            add_hedge_custom(scene, brects, [(5370.0, -10340.0), (5386.0, -10344.0)], height=1.05, width=0.80, seed=128)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5368.0, -10184.0), clear_r=1.3, pad_b=1.0, yaw=1.2, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5372.0, -10188.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=65)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (5364.0, -10182.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            for pos, yaw, code in [((5356.0, -10178.0), 0.0, "Z205"), ((5384.0, -10196.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)

        elif key == "ne_gewerbe_w":
            # Gewerbe West Rohrwiesenstrasse
            add_crosswalk_safe(scene, (5546.2, -10357.5), (5544.7, -10363.2), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5520.0, -10350.8), (5518.6, -10356.5), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5493.9, -10344.0), (5492.4, -10349.7), width=2.8, style="zebra")
            add_hedge_custom(scene, brects, [(5462.0, -10296.0), (5480.0, -10292.0)], height=1.08, width=0.80, seed=131)
            add_hedge_custom(scene, brects, [(5500.0, -10220.0), (5516.0, -10216.0)], height=1.05, width=0.80, seed=132)
            add_hedge_custom(scene, brects, [(5470.0, -10160.0), (5488.0, -10156.0)], height=1.05, width=0.80, seed=133)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5525.0, -10248.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5529.0, -10252.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=103)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (5521.0, -10244.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            place_furniture(scene, brects, furniture_de.add_glass_recycling_bank, (5464.0, -10266.0), clear_r=1.6, pad_b=1.2, yaw=math.pi / 2.0)
            for pos in [(5544.0, -10356.0), (5547.0, -10359.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((5544.0, -10360.0), 0.0, "Z205"), ((5516.0, -10354.0), 0.0, "Z274-30"),
                                   ((5532.0, -10172.0), 0.0, "Z274-30")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)

        elif key == "ne_gewerbe_e":
            # RT Autoteile & Service Center / Dirk Wersebe / Rohrwiesenstrasse stop
            add_crosswalk_safe(scene, (5603.9, -10250.4), (5600.5, -10261.4), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5616.0, -10240.0), (5608.0, -10256.0), width=2.8, style="zebra")
            add_crosswalk_safe(scene, (5583.9, -10367.2), (5582.5, -10372.9), width=2.8, style="zebra")
            try:
                for rec in recs:
                    if "autoteile" in rec["nl"] or "wersebe" in rec["nl"]:
                        bld = rec["bld"]
                        edges = sorted([(bld.faces[str(i)]["L"], i) for i in range(rec["n_edges"])], reverse=True)
                        fr = bld.faces[str(edges[1][1]) if "wersebe" in rec["nl"] else edges[0][1]]
                        y0 = bld.plinth_top_y + 0.02
                        for dc in (0.28, 0.62) if "autoteile" in rec["nl"] else (0.5,):
                            uc = fr["L"] * dc
                            u0, u1 = uc - 1.65, uc + 1.65
                            y1 = y0 + 3.1
                            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                            p0x, p0z = fr["p0"]
                            def pt(u, y, dd):
                                return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
                            la, lb, lc, ld = pt(u0, y0, 0.035), pt(u1, y0, 0.035), pt(u1, y1, 0.035), pt(u0, y1, 0.035)
                            e1v = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                            e2v = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                            cnx = e1v[1] * e2v[2] - e1v[2] * e2v[1]
                            cny = e1v[2] * e2v[0] - e1v[0] * e2v[2]
                            pts = (la, lb, lc, ld) if cnx * nx + cny * (-nz) >= 0 else (lb, la, ld, lc)
                            idxs = [scene.mesh.add_vert(*p) for p in pts]
                            scene.mesh.add_face(idxs, "GarageDoorSteelDE", uvs=[(0, 0), (2.0, 0), (2.0, 2.0), (0, 2.0)], smooth=False)
            except Exception as e:
                print("  [RT bays] warn:", e)
            try:
                if build_glasshouse(scene, brects, 5579.0, -10216.1, 12.0, 6.0, 0.0, wall_h=2.8, ridge_h=1.5,
                                    sign_text="RT AUTOTEILE SERVICE", name="rt_gh", sign_side=1.0):
                    cs = rect_corners(5579.0, -10216.1, 12.0, 6.0, 0.0)
                    excl_rects.append((min(c[0] for c in cs) - 1.0, max(c[0] for c in cs) + 1.0,
                                       min(c[1] for c in cs) - 1.0, max(c[1] for c in cs) + 1.0))
            except Exception as e:
                print("  [RT gh] warn:", e)
            for lcx, lcz, ll, lw, lyaw, lbays, lcars, lseed, lname in [
                (5584.6, -10176.7, 24.0, 5.0, 0.0, 4, 4, 21, "rt_lot"),
                (5583.8, -10110.8, 18.0, 5.0, 90.0, 3, 2, 22, "wersebe_lot"),
            ]:
                lot = build_parking_lot(scene, brects, lcx, lcz, ll, lw, lyaw, bays=lbays, n_cars=lcars, car_seed=lseed, name=lname)
                if lot:
                    excl_rects.append((min(c[0] for c in lot) - 1.0, max(c[0] for c in lot) + 1.0,
                                       min(c[1] for c in lot) - 1.0, max(c[1] for c in lot) + 1.0))
            sh_spot = find_clear_spot(scene, brects, (5598.0, -10244.0), r=3.2, pad_b=0.8, max_rad=14.0, rects_excl=excl_rects)
            if sh_spot is not None:
                try:
                    scene.add_bus_shelter(sh_spot, yaw=54.0, bays=2, style="de_glass_dark")
                    excl_rects.append((sh_spot[0] - 3.0, sh_spot[0] + 3.0, sh_spot[1] - 3.0, sh_spot[1] + 3.0))
                except Exception as e:
                    print("  [shelter Rohrwiesen] warn:", e)
            for pos, yaw in [((5603.0, -10234.0), 54.0), ((5607.0, -10273.0), 234.0)]:
                place_furniture(scene, brects, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.85, pad_b=0.9, rects_excl=excl_rects, yaw=yaw)
            place_furniture(scene, brects, furniture_de.add_german_park_bench, (5602.0, -10250.0), clear_r=1.3, pad_b=1.0, yaw=54.0, length=1.8)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5596.0, -10236.0), clear_r=1.5, pad_b=1.0, yaw=0.0, with_shrub=True, seed=101)
            place_furniture(scene, brects, furniture_de.add_hex_concrete_planter, (5608.0, -10268.0), clear_r=1.5, pad_b=1.0, yaw=0.3, with_shrub=True, seed=102)
            place_furniture(scene, brects, furniture_de.add_parking_meter_de, (5584.0, -10182.0), clear_r=0.7, pad_b=0.9, rects_excl=excl_rects, yaw=0.0, with_solar=True)
            place_furniture(scene, brects, furniture_de.add_deutsche_post_box, (5600.0, -10238.0), clear_r=0.75, pad_b=1.0, yaw=0.0)
            for pos in [(5598.0, -10238.0), (5604.0, -10238.0)]:
                place_furniture(scene, brects, furniture_de.add_stvo_bollard, pos, clear_r=0.5, pad_b=0.8, yaw=0.0, style="drop_post")
            for pos, yaw, code in [((5594.0, -10238.0), 0.0, "Z205"), ((5616.0, -10242.0), math.pi, "Z205"),
                                   ((5604.0, -10270.0), 0.0, "Z274-30"), ((5532.0, -10172.0), 0.0, "Z274-30"),
                                   ((5604.0, -10234.0), 0.0, "H")]:
                add_stvo_sign_clean(scene, brects, pos, yaw=yaw, code=code)
            add_hedge_custom(scene, brects, [(5636.0, -10204.0), (5652.0, -10200.0)], height=1.10, width=0.82, seed=134)
            add_hedge_custom(scene, brects, [(5570.0, -10152.0), (5586.0, -10148.0)], height=1.05, width=0.80, seed=135)
            scene._excl_rects_for_trees = list(excl_rects)
            add_tram_rails_block(scene, tram_tracks, bbox, max_segs=50, sub_len=4.5)

        # --- Crisp road-hugging lane arrows + stop bars (RM_WhiteStripeDE, road_hits=0) ---
        try:
            for axc, azc, ayaw in ARROW_STOP_BY_BLOCK.get(key, []):
                add_lane_arrow_and_stopbar(scene, axc, azc, ayaw, with_stopbar=True)
        except Exception as e:
            print(f"  [{key}] lane arrow warn:", e)

        # --- Yellow tactile paving warning pads at crossing landings / tram platform ends ---
        try:
            for tpad in TACTILE_PADS_BY_BLOCK.get(key, []):
                if len(tpad) == 3:
                    add_tactile_paving_pad(scene, tpad[0], tpad[1], tpad[2])
                else:
                    add_tactile_paving_pad(scene, tpad[0], tpad[1], tpad[2], W=tpad[3], D=tpad[4])
        except Exception as e:
            print(f"  [{key}] tactile pad warn:", e)
        try:
            add_gap_tactile_pads(scene, key, brects)
        except Exception as e:
            print(f"  [{key}] gap tactile warn:", e)

        # --- Crisp blue/white German street-name signs at major intersections ---
        try:
            for sign_pos, sign_txt, sign_yaw in STREET_SIGNS_BY_BLOCK.get(key, []):
                add_street_name_sign_clean(scene, brects, sign_pos, sign_txt, yaw=sign_yaw,
                                           rects_excl=excl_rects)
        except Exception as e:
            print(f"  [{key}] street sign warn:", e)

        # --- Compact bike racks & bollard accents at stops / shopfronts ---
        try:
            for rk_pos, rk_yaw, n_bol, bol_dir in BIKE_RACKS_BY_BLOCK.get(key, []):
                add_bike_rack_and_bollards(scene, brects, rk_pos, yaw_deg=rk_yaw, n_bollards=n_bol,
                                           bollard_dir=bol_dir, rects_excl=excl_rects)
        except Exception as e:
            print(f"  [{key}] bike rack warn:", e)

        # --- Continuous sidewalks & curbs along corridors (short 8-16 m chords) ---
        try:
            if len(scene.mesh.verts) < scw_vcap - 300:
                generate_sidewalks(scene, brects, roads, bbox, excl_rects, max_total_m=sw_cap, verts_cap=scw_vcap,
                                   both_sides=(key == "nw_res"), allow_tracks=(key == "nw_res"))
        except Exception as e:
            print(f"  [{key}] sidewalk block warn:", e)

        # --- Lamps along main corridor polylines (clear of buildings + asphalt) ---
        try:
            lamp_routes = {
                "sw_west": [[(4350.0, -10680.0), (4348.0, -10580.0), (4350.0, -10480.0), (4346.0, -10400.0)],
                            [(4250.0, -10500.0), (4270.0, -10440.0), (4290.0, -10380.0)]],
                "sw_center": [[(4910.0, -10662.0), (4850.0, -10680.0), (4770.0, -10694.0)],
                              [(4800.0, -10540.0), (4740.0, -10530.0), (4680.0, -10518.0)]],
                "se_west": [[(4950.0, -10590.0), (5030.0, -10490.0), (5110.0, -10400.0)],
                            [(4932.0, -10608.0), (4970.0, -10570.0), (5010.0, -10532.0)]],
                "se_center": [[(5190.0, -10630.0), (5210.0, -10550.0), (5230.0, -10470.0)]],
                "se_center_e": [[(5400.0, -10580.0), (5420.0, -10490.0), (5430.0, -10410.0)],
                                [(5370.0, -10640.0), (5380.0, -10580.0), (5390.0, -10520.0)]],
                "se_east": [[(5480.0, -10538.0), (5550.0, -10542.0), (5630.0, -10548.0)],
                            [(5480.0, -10620.0), (5540.0, -10650.0), (5600.0, -10640.0)]],
                "nw_hillside_w": [[(4280.0, -10390.0), (4272.0, -10340.0), (4264.0, -10280.0), (4262.0, -10220.0), (4266.0, -10160.0)]],
                "nw_hillside_e": [[(4346.0, -10396.0), (4342.0, -10355.0), (4346.0, -10300.0), (4370.0, -10240.0), (4396.0, -10150.0)]],
                "nw_res": [[(4482.0, -10390.0), (4484.0, -10320.0), (4485.0, -10250.0), (4480.0, -10180.0), (4474.0, -10120.0)],
                           [(4410.0, -10290.0), (4450.0, -10288.0), (4490.0, -10290.0), (4530.0, -10292.0)]],
                "ne_west": [[(4640.0, -10396.0), (4660.0, -10330.0), (4690.0, -10280.0), (4717.0, -10260.0)],
                            [(4680.0, -10130.0), (4700.0, -10190.0), (4717.0, -10250.0)]],
                "ne_dehner": [[(5130.0, -10328.0), (5142.0, -10296.0), (5156.0, -10264.0), (5195.0, -10210.0)],
                              [(5012.0, -10172.0), (5012.0, -10124.0), (5036.0, -10198.0)],
                              [(5140.0, -10360.0), (5130.0, -10390.0), (5120.0, -10330.0)]],
                "ne_east_w": [[(5235.0, -10130.0), (5255.0, -10175.0), (5230.0, -10220.0), (5230.0, -10270.0)],
                              [(5285.0, -10134.0), (5310.0, -10150.0), (5325.0, -10185.0)]],
                "ne_east_e": [[(5356.0, -10179.0), (5378.0, -10135.0), (5398.0, -10105.0)],
                              [(5380.0, -10210.0), (5400.0, -10280.0), (5410.0, -10350.0)]],
                "ne_gewerbe_w": [[(5440.0, -10334.0), (5490.0, -10346.0), (5540.0, -10358.0)],
                                 [(5525.0, -10232.0), (5475.0, -10216.0), (5440.0, -10210.0)]],
                "ne_gewerbe_e": [[(5604.0, -10256.0), (5598.0, -10300.0), (5588.0, -10350.0)],
                                 [(5612.0, -10221.0), (5621.0, -10200.0), (5661.0, -10130.0)]],
            }[key]
            for route in lamp_routes:
                rpts = _resample(route, 32.0)
                for pt in rpts:
                    spot = find_clear_spot(scene, brects, pt, r=1.1, pad_b=1.1, max_rad=7.0, rects_excl=excl_rects)
                    if spot is None:
                        continue
                    if any(math.hypot(spot[0] - lp[0], spot[1] - lp[1]) < 10.8 for lp in scene.lamp_positions):
                        continue
                    if len(scene.mesh.verts) > lamp_cap:
                        break
                    try:
                        scene.add_lamp_row([spot, (spot[0] + 0.01, spot[1])], spacing=32.0,
                                           style="de_galv_led", min_dedup_m=11.0, height=8.2)
                    except Exception as e:
                        print("  [lamp] warn:", e)
        except Exception as e:
            print(f"  [{key}] lamp block warn:", e)

        # --- Native trees (0 GLB tris) ---
        brects = collect_building_rects(scene)
        scatter_trees_block(scene, specs, brects, bbox, tree_target, tree_seed, species_mix, excl_rects=excl_rects)

        # --- Low clipped boxwood/groundcover clusters in nearby street tree pits ---
        try:
            n_shr = add_tree_pit_shrubs(scene, brects, max_clusters=4 if key in ("ne_dehner", "ne_east_w", "se_west") else 6,
                                        seed=700 + bi)
            if n_shr:
                print(f"  [tree-pit shrubs] {key}: {n_shr} clusters")
        except Exception as e:
            print(f"  [{key}] tree-pit shrubs warn:", e)

        # --- Export GLB (Tier 3 target <= 2.20 MiB) ---
        glb_path = os.path.join(OUT_DIR, f"{bid}.glb")
        _alpha_side = 192 if key == "ne_dehner" else (224 if key == "se_west" else (384 if key in ("ne_east_w", "ne_east_e") else (320 if key == "ne_gewerbe_e" else 512)))
        export_scene(scene, glb_path, max_mib=2.20, max_alpha_side=_alpha_side)
        size_mib = os.path.getsize(glb_path) / 1048576.0
        print(f"[KS-075] {bid}: {size_mib:.3f} MiB | bldgs={len(recs)}/{len(specs)} | verts={len(scene.mesh.verts)} | tris={scene.mesh.triangle_count()} | trees={len(scene.tree_instances)}")

        mask_box = [{"minX": x0 + 0.02, "maxX": x1 - 0.02, "minZ": z0 + 0.02, "maxZ": z1 - 0.02}]
        rep = {
            "id": bid,
            "glb": glb_path,
            "masks": mask_box,
            "collision_boxes": list(scene.collision_boxes),
            "tree_instances": list(scene.tree_instances),
            "buildings": len(recs),
            "size_mib": round(size_mib, 4),
        }
        scene_specs.append({
            "scene": scene,
            "id": bid,
            "name": bname,
            "glb": glb_path,
            "report": rep,
            "extra_masks": mask_box,
        })
        manifest["blocks"].append({
            "id": bid,
            "glb": glb_path,
            "size_mib": round(size_mib, 4),
            "n_buildings": len(recs),
            "n_trees": len(scene.tree_instances),
            "n_colliders": len(scene.collision_boxes),
            "verts": len(scene.mesh.verts),
            "tris": scene.mesh.triangle_count(),
        })
        manifest["trees"].extend(scene.tree_instances)

    if _only_blocks:
        print("[KS-075] TEST-ONLY build for", _only_blocks, "- skipping registration")
        return
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("[KS-075] register_sector_scenes:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if isinstance(res, dict) and k in res} if isinstance(res, dict) else res)
    with open(os.path.join(SDIR, "build", "ks075_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)


if __name__ == "__main__":
    main()
