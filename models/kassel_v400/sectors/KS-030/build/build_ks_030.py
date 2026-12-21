#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-030 -- Wehlheiden Nord / Kirchweg (Tier 2, Wehlheiden) Cycle 13 Builder.
Splits KS-030 ([3500,4250] x [-6950,-6400]) into 6 weight-balanced, strictly disjoint sub-blocks
(<= 2.12 MiB each, 512 px textures).

Cycle 13 polish:
  - West walk handrail: fix top-rail bar orientation (true horizontal top rail along the full run),
    flush newel posts at both ends, and SW landing corner return rail with end post.
  - Kirchweg: twin sandstone gate piers with plinth, stringcourse, cap + brass lantern finials
    and carved "MUTTERHAUSKIRCHE" plaques at the south forecourt edge (apron entrance).
  - Allee (s5): illuminated tram-stop information stele (route header, line badges 1/3/4/7, network
    map panel) on the south sidewalk near the east end of Wilhelmshoeher Allee.
  - Cars: dark rear license-plate frame strips + chrome trunk badge above plate + front emblem.

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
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

from PIL import Image, ImageDraw

from mapkit import MapScene, furniture_de, props as mkprops
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.terrain_math import footprint_min_ground_y
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-030"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-030"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

AUDIT_TILES = ksh._tiles_for_bbox(3500.0, 4250.0, -6950.0, -6400.0, pad_m=120.0)
BBOX = (3500.0, 4250.0, -6950.0, -6400.0)
ANCHOR_XZ = (3875.0, -6675.0)
SUPERSEDES = []
N_STRIPS = 6
STRIP_X0 = 3500.5
STRIP_X1 = 4249.5
STRIP_Z0 = -6949.5
STRIP_Z1 = -6400.5

WALL_MATS = [
    "plaster_cream_de", "PlasterOchreDE", "brick_red_de", "PlasterSageDE",
    "plaster_warm_de", "PlasterRoseDE", "plaster_cream_de", "brick_red_de",
    "plaster_grey_de", "PlasterOchreDE",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
SHOP_NAMES = [
    "BACKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS",
    "KONDITOREI", "DROGERIE", "BUCHHANDLUNG", "CAFE", "MODEHAUS",
    "FLEISCHEREI", "BANK", "RESTAURANT", "SPORT", "TEEHAUS",
]
SHOP_BG_PALETTE = [
    (26, 34, 44), (86, 26, 30), (22, 62, 46), (32, 52, 84),
    (74, 48, 28), (104, 78, 18), (36, 36, 40), (52, 38, 66),
]
_ASCII_MAP = {
    "ä": "AE", "ö": "OE", "ü": "UE", "Ä": "AE", "Ö": "OE", "Ü": "UE",
    "ß": "SS", "é": "E", "è": "E", "ê": "E", "á": "A", "à": "A", "ç": "C",
    "&": "UND", "–": "-", "—": "-",
}
SHOP_ASCII_OVERRIDE = {
    "Getränke Willi": "GETRAENKE WILLI",
    "Maß- und Änderungsschneiderei": "SCHNEIDEREI",
    "Haarstudio Schnipp-Schnapp": "SCHNIPP-SCHNAPP",
    "Pure Beauty - Lena Sonnenberg": "PURE BEAUTY",
    "Verenas Haarstudio": "VERENAS HAARSTUDIO",
    "Stephan Hollstein": "HOLLSTEIN INTERIOR",
    "Al Vecio Piave": "AL VECIO PIAVE",
    "Farben.Freude": "FARBEN.FREUDE",
    "Verena Haarstudio": "VERENAS HAARSTUDIO",
    "Haarstudio Hoppe": "HAARSTUDIO HOPPE",
    "Briana Beauty": "BRIANA BEAUTY",
    "Haarstudio Schnipp": "SCHNIPP-SCHNAPP",
    "Combi Reinigung": "COMBI REINIGUNG",
    "Cut-Point": "CUT-POINT",
    "GoWell": "GOWELL",
    "Kreger": "KREGER",
    "Briana Beauty": "BRIANA BEAUTY",
    "Art is Pain": "ART IS PAIN",
    "Liva": "LIVA",
    "Speck": "SPECK",
    "Objektiv": "OBJEKTIV",
    "Familienzone": "FAMILIENZONE",
    "Pure Beauty": "PURE BEAUTY",
}
AWNING_PALETTE = [
    ("AwningRedDE", (118, 24, 24)),
    ("AwningGreenDE", (24, 76, 50)),
    ("AwningCreamDE", (206, 192, 160)),
    ("AwningBurgundyDE", (96, 22, 40)),
    ("AwningNavyDE", (26, 44, 84)),
    ("AwningOrangeDE", (176, 88, 28)),
]
SHOP_BG_BY_NAME = {
    "FARBEN.FREUDE": (116, 40, 120),
    "CUT-POINT": (26, 28, 34),
    "GOWELL": (22, 102, 88),
    "KREGER": (24, 64, 120),
    "BRIANA BEAUTY": (120, 48, 92),
    "ART IS PAIN": (28, 28, 30),
    "LIVA": (150, 92, 32),
    "SPECK": (40, 44, 52),
    "OBJEKTIV": (32, 36, 44),
    "FAMILIENZONE": (132, 52, 44),
    "VERENAS HAARSTUDIO": (140, 62, 84),
    "HAARSTUDIO HOPPE": (112, 54, 30),
    "SCHNIPP-SCHNAPP": (124, 40, 70),
    "AL VECIO PIAVE": (124, 30, 28),
    "GETRAENKE WILLI": (44, 70, 44),
}
_SIGN_COLOR_MAP = {}


def shop_sign_key(scene, text, palette_idx=0):
    """Consistent coloured fascia sign for a shop name (cached per scene)."""
    t = ascii_shop_name(text)[:24] or "LADEN"
    if t not in SHOP_BG_BY_NAME:
        SHOP_BG_BY_NAME[t] = SHOP_BG_PALETTE[palette_idx % len(SHOP_BG_PALETTE)]
    bg = SHOP_BG_BY_NAME[t]
    key = scene.mat_bank.make_shop_sign_tex(t, bg_rgb=bg, fg_rgb=(248, 246, 240))
    _SIGN_COLOR_MAP[key] = (t, bg)
    return key


def unit_for_scene(vec, scene=None):
    """Convert a world-space direction vector into Blender local coords (anchor-independent)."""
    wx, wy, wz = float(vec[0]), float(vec[1]), float(vec[2])
    return (wx, -wz, wy)


def ascii_shop_name(name):
    s = str(name or "").strip()
    if s in SHOP_ASCII_OVERRIDE:
        return SHOP_ASCII_OVERRIDE[s]
    out = []
    for ch in s:
        out.append(_ASCII_MAP.get(ch, ch))
    s = "".join(out).upper()
    s = "".join(c if (c.isalnum() or c in " -&.'") else " " for c in s).strip()
    return s[:24]


def attach_osm_shops(kept, gt):
    """Attach OSM retail POIs to nearest non-institutional kept building (within 22 m)."""
    shops = gt.get("osm", {}).get("shops", []) or []
    inst_tokens = ("Schule", "Hupfeldschule", "Kolbe", "Gemeindezentrum", "Pflegedienst",
                   "Herzzentrum", "Salem", "Bethesda", "Kirche", "Mutterhaus", "Hort",
                   "Kindergarten", "Christengemeinschaft", "Diakonie")
    for b in kept:
        b["_osm_shop"] = ""
        b["_osm_shop_d"] = 999.0
    for sh in shops:
        nm = sh.get("name")
        wx, wz = sh.get("wx"), sh.get("wz")
        if not nm or wx is None or wz is None:
            continue
        wx, wz = float(wx), float(wz)
        if not (3500.0 <= wx <= 4250.0 and -6950.0 <= wz <= -6400.0):
            continue
        best, best_d = None, 22.0
        for b in kept:
            bname = b.get("name") or ""
            if any(t in bname for t in inst_tokens):
                continue
            btype = (b.get("building_type") or "").lower()
            if btype in ("school", "hospital", "church", "kindergarten", "public", "nursing_home", "chapel"):
                continue
            d = math.hypot(b["cx"] - wx, b["cz"] - wz)
            if d < best_d:
                best, best_d = b, d
        if best is not None and best_d < best["_osm_shop_d"]:
            best["_osm_shop"] = ascii_shop_name(nm)
            best["_osm_shop_d"] = best_d
            best["_osm_shop_raw"] = str(nm)
            best["_osm_shop_wx"] = wx
            best["_osm_shop_wz"] = wz
    for b in kept:
        if b.get("_osm_shop") and not (b.get("name") or "").strip():
            b["shop_name"] = b["_osm_shop"]


def make_scene(name):
    """Full-sector FSB sampler matching the auditor (no ROI fallback to raw terrain)."""
    return MapScene(name=name, tiles=AUDIT_TILES, anchor_xz=ANCHOR_XZ, radius=480.0, cell_size=8.0)


# ==============================================================================
# Custom materials, signs, stained-glass honeycomb texture
# ==============================================================================
def _sign_key(scene, name, text, bg_rgb, fg_rgb):
    if not hasattr(scene, "_sign_keys"):
        scene._sign_keys = {}
    if name not in scene._sign_keys:
        scene._sign_keys[name] = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    return scene._sign_keys[name]


def make_glasbeton_tex(scene):
    """Generate 512x512 stained glass-concrete honeycomb (Glasbetonwaben) texture (baseline SOF0).
    Cycle 3: deeper concrete/lead joints, warmer translucent amber-gold cells with highlight facets."""
    mb = scene.mat_bank
    key = "ShopSign_ks030_glasbetonwaben"
    path = os.path.join(mb.cache_dir, "ks030_glasbetonwaben.jpg")
    mb._proc_files[key] = path
    W = H = 512
    im = Image.new("RGB", (W, H), (46, 47, 49))
    dr = ImageDraw.Draw(im)
    rng = random.Random(3033)
    palette = [
        (214, 164, 70), (228, 190, 104), (190, 132, 54), (176, 92, 52),
        (152, 58, 46), (120, 46, 56), (70, 108, 146), (86, 130, 160),
        (56, 112, 100), (92, 138, 84), (226, 206, 158), (168, 118, 62),
    ]
    r = 32.0
    dx = r * 1.76
    dy = r * 1.52
    for row in range(-1, 15):
        for col in range(-1, 13):
            cx = col * dx + (dx * 0.5 if row % 2 else 0.0)
            cy = row * dy
            pts_out = [(cx + r * 0.97 * math.cos(math.radians(60 * k + 30)),
                        cy + r * 0.97 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            dr.polygon(pts_out, fill=(38, 40, 42))
            col_rgb = palette[rng.randrange(len(palette))]
            jit = rng.randint(-16, 16)
            c2 = tuple(max(18, min(244, v + jit)) for v in col_rgb)
            pts = [(cx + r * 0.84 * math.cos(math.radians(60 * k + 30)),
                    cy + r * 0.84 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            dr.polygon(pts, fill=c2)
            # translucent inner highlight facet offset toward upper-left (sun side)
            pts2 = [(cx - r * 0.10 + r * 0.56 * math.cos(math.radians(60 * k + 30)),
                     cy - r * 0.10 + r * 0.56 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            hi = tuple(min(250, int(v * 1.12 + 16)) for v in c2)
            dr.polygon(pts2, fill=hi)
            pts3 = [(cx - r * 0.15 + r * 0.26 * math.cos(math.radians(60 * k + 30)),
                     cy - r * 0.15 + r * 0.26 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            dr.polygon(pts3, fill=tuple(min(253, int(v * 1.2 + 24)) for v in c2))
            # dark lower-right bevel for depth
            pts4 = [(cx + r * 0.12 + r * 0.50 * math.cos(math.radians(60 * k + 30)),
                     cy + r * 0.12 + r * 0.50 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            dr.line(pts4 + [pts4[0]], fill=tuple(max(10, int(v * 0.55)) for v in c2), width=2)
    _save_baseline_jpeg(im, path, quality=88)
    return key


def make_leaf_mask_summer_tex(scene):
    """Cycle 5: sector-specific 256 px privet leaf mask in deep, slightly desaturated summer greens.
    Replaces the bright yellow-green shared atlas so hedges and planter cards no longer glow lime."""
    mb = scene.mat_bank
    path = os.path.join(mb.cache_dir, "ks030_leaf_mask_summer.png")
    if os.path.exists(path):
        return path
    rng = random.Random(303051)
    W = 256
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # dark woody twig skeleton
    for _ in range(12):
        x0 = rng.randint(76, 180)
        y0 = rng.randint(76, 180)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(34, 82)
        x1 = x0 + math.cos(ang) * ln
        y1 = y0 + math.sin(ang) * ln
        dr.line([(x0, y0), (x1, y1)], fill=(36, 30, 22, 255), width=rng.randint(1, 3))
    # 300 overlapping oval privet leaves: deep olive/forest green (g 42..90, r/g ~0.77, b/g ~0.46)
    for i in range(300):
        r = rng.triangular(0, 112, 62)
        ang = rng.uniform(0, math.tau)
        cx = W * 0.5 + math.cos(ang) * r
        cy = W * 0.5 + math.sin(ang) * r
        la = ang + rng.uniform(-0.95, 0.95)
        L = rng.uniform(9, 19)
        wid = L * rng.uniform(0.42, 0.62)
        ca, sa = math.cos(la), math.sin(la)
        px, py = -sa, ca
        pts = [
            (cx - ca * L * 0.5, cy - sa * L * 0.5),
            (cx - ca * L * 0.1 + px * wid, cy - sa * L * 0.1 + py * wid),
            (cx + ca * L * 0.55, cy + sa * L * 0.55),
            (cx - ca * L * 0.1 - px * wid, cy - sa * L * 0.1 - py * wid),
        ]
        depth = i / 300.0
        g_base = int(48 + depth * 38 + rng.randint(-7, 8))
        r_base = int(g_base * rng.uniform(0.70, 0.84))
        b_base = int(g_base * rng.uniform(0.40, 0.52))
        col = (max(18, min(150, r_base)), max(26, min(170, g_base)), max(12, min(110, b_base)), 255)
        dr.polygon(pts, fill=col)
        if depth > 0.55 and (i % 3 == 0):
            mc = (min(165, r_base + 10), min(180, g_base + 12), min(115, b_base + 6), 255)
            dr.line([pts[0], pts[2]], fill=mc, width=1)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


def _make_leaf_mat_c5(name, tex_path, mult=None):
    """Build a CLIP/MASK botanical leaf material (glTF alphaMode=MASK) from the Cycle 5 leaf mask."""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    if mult is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (float(mult[0]), float(mult[1]), float(mult[2]), 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def _install_leaf_override(scene, leaf_path):
    mb = scene.mat_bank
    if getattr(mb, "_ks030_leaf_wrapped", False):
        return
    prev_get = mb.get

    def _leaf_get(mat_name):
        import bpy
        if mat_name in bpy.data.materials:
            return bpy.data.materials[mat_name]
        if mat_name == "BotanicalLeafMaskDE":
            return _make_leaf_mat_c5(mat_name, leaf_path, mult=None)
        if mat_name == "BotanicalLeafDarkDE":
            return _make_leaf_mat_c5(mat_name, leaf_path, mult=(0.64, 0.74, 0.62))
        return prev_get(mat_name)

    mb.get = _leaf_get
    mb._ks030_leaf_wrapped = True


def register_custom_materials(scene):
    mb = scene.mat_bank
    specs = [
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("StoneCorniceLightDE", (0.84, 0.80, 0.72), 0.82, 0.0, 0.22),
        ("ChurchSandstoneDE", (0.70, 0.61, 0.46), 0.86, 0.02, 0.18),
        ("ChurchBrickDE", (0.46, 0.18, 0.14), 0.88, 0.0, 0.16),
        ("ChurchSlateDE", (0.20, 0.22, 0.25), 0.72, 0.08, 0.28),
        ("CopperSpireDE", (0.24, 0.42, 0.36), 0.60, 0.30, 0.32),
        ("HospitalGlassDE", (0.12, 0.20, 0.28), 0.16, 0.25, 0.55),
        ("HospitalCanopyDE", (0.84, 0.85, 0.83), 0.55, 0.10, 0.28),
        ("CatenaryWireDE", (0.13, 0.14, 0.15), 0.52, 0.60, 0.32),
        ("BollardSteelDE", (0.18, 0.20, 0.23), 0.40, 0.62, 0.36),
        ("TactileYellowDE", (0.86, 0.66, 0.05), 0.76, 0.0, 0.20),
        ("PlazaGraniteDE", (0.64, 0.62, 0.58), 0.84, 0.0, 0.20),
        ("BrassAccentDE", (0.68, 0.55, 0.26), 0.38, 0.75, 0.50),
        ("AwningRedDE", (0.62, 0.12, 0.12), 0.82, 0.0, 0.16),
        ("AwningGreenDE", (0.12, 0.32, 0.20), 0.82, 0.0, 0.16),
        ("AwningCreamDE", (0.82, 0.76, 0.62), 0.82, 0.0, 0.16),
        ("RM_TramRailSteel", (0.32, 0.33, 0.35), 0.32, 0.88, 0.50),
        ("RM_CrosswalkWhite", (0.86, 0.86, 0.84), 0.72, 0.0, 0.22),
        ("RM_AnchorHidden", (0.45, 0.45, 0.45), 0.90, 0.0, 0.10),
        ("DarkDoorDE", (0.12, 0.11, 0.10), 0.58, 0.05, 0.26),
        # Cycle 3: curb-class platform deck / sidewalk / tactile joint materials (curb-exempt, not RM)
        ("PlatformCurbGraniteJointDE", (0.60, 0.59, 0.57), 0.84, 0.0, 0.20),
        ("PlatformCurbConcreteSlabDE", (0.69, 0.68, 0.65), 0.88, 0.0, 0.18),
        ("CurbWarnYellowJointDE", (0.88, 0.68, 0.07), 0.74, 0.0, 0.22),
        ("PlatformCurbJointDarkDE", (0.24, 0.24, 0.24), 0.92, 0.0, 0.10),
        ("SidewalkPavingJointDE", (0.63, 0.62, 0.59), 0.88, 0.0, 0.18),
        ("SidewalkJointDarkDE", (0.30, 0.30, 0.30), 0.92, 0.0, 0.10),
        ("TreeGrateGraniteJointDE", (0.42, 0.42, 0.41), 0.86, 0.0, 0.16),
        ("BaumscheibeSoilDE", (0.10, 0.08, 0.06), 0.96, 0.0, 0.08),
        ("RM_LaneLineWhiteDE", (0.90, 0.90, 0.87), 0.70, 0.0, 0.22),
        ("RM_ParkingLineDE", (0.86, 0.86, 0.83), 0.72, 0.0, 0.20),
        ("RM_StopLineDE", (0.89, 0.89, 0.85), 0.70, 0.0, 0.22),
        ("PorcelainInsulatorDE", (0.56, 0.33, 0.20), 0.18, 0.0, 0.55),
        ("SteelMastDarkDE", (0.20, 0.23, 0.24), 0.42, 0.62, 0.34),
        ("BalconyRailIronDE", (0.11, 0.12, 0.14), 0.48, 0.55, 0.32),
        ("QuoinStoneDE", (0.80, 0.75, 0.65), 0.82, 0.0, 0.22),
        ("BenchWoodDE", (0.46, 0.30, 0.16), 0.74, 0.0, 0.24),
        ("BenchSteelDE", (0.14, 0.15, 0.17), 0.40, 0.58, 0.36),
        ("PostBoxYellowDE", (0.92, 0.65, 0.04), 0.36, 0.14, 0.44),
        ("NoticeBoardDE", (0.88, 0.85, 0.76), 0.62, 0.0, 0.20),
        ("BellBronzeDE", (0.44, 0.34, 0.16), 0.38, 0.74, 0.44),
        ("FoliageDenseDE", (0.055, 0.092, 0.045), 0.95, 0.0, 0.08),
        ("SignalHousingDE", (0.07, 0.07, 0.075), 0.48, 0.25, 0.32),
        ("SignalRedDE", (0.78, 0.07, 0.05), 0.32, 0.0, 0.42),
        ("SignalAmberDE", (0.90, 0.58, 0.05), 0.32, 0.0, 0.42),
        ("SignalGreenDE", (0.08, 0.62, 0.26), 0.32, 0.0, 0.42),
        ("ReflectBandDE", (0.88, 0.88, 0.84), 0.36, 0.05, 0.42),
        ("ForecourtGraniteDE", (0.68, 0.66, 0.61), 0.86, 0.0, 0.18),
        ("AwningBurgundyDE", (0.36, 0.08, 0.14), 0.82, 0.0, 0.16),
        ("AwningNavyDE", (0.10, 0.17, 0.33), 0.82, 0.0, 0.16),
        ("AwningOrangeDE", (0.68, 0.34, 0.10), 0.82, 0.0, 0.16),
        ("BinGreenDE", (0.10, 0.22, 0.14), 0.52, 0.30, 0.34),
        ("LampLightDE", (0.88, 0.86, 0.78), 0.30, 0.0, 0.40),
    ]
    for name, rgb, rough, metal, spec in specs:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Cycle 4: trade low-frequency PBR normal/rough maps for 512px albedo on s0-s4.
    # Keep normal maps on high-frequency surfaces (clay roofs, brick, slate, granite) so PBR relief
    # stays strong, but drop expensive normal/rough maps on plaster/concrete/plinth/roof-metal/block.
    try:
        ts = getattr(mb, "_tex_specs", {}) or {}
        for key in ("concrete_conc", "plinth_dark_de", "plaster_cream_de", "plaster_warm_de",
                    "plaster_grey_de", "roof_metal_de", "block_warm_de", "roof_clay_de"):
            if key in ts:
                ts[key]["nor"] = None
        for key in ("concrete_conc", "plinth_dark_de", "plaster_cream_de", "plaster_warm_de",
                    "plaster_grey_de", "roof_metal_de", "brick_red_de", "roof_clay_de", "granite_de"):
            if key in ts:
                ts[key]["rough"] = None
    except Exception as _exc:
        print("  [warn] tex spec trim:", _exc)
    # Cycle 5: sector-specific darker summer-green leaf mask + custom leaf material override
    try:
        mb.ensure_procedural_textures()
        leaf_path = make_leaf_mask_summer_tex(scene)
        mb._proc_files["BotanicalLeafMaskDE"] = leaf_path
    except Exception as exc:
        print("  [warn] leaf mask tex:", exc)
        leaf_path = None
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception as exc:
        print("  [warn] furniture mats bind skipped:", exc)
    if leaf_path:
        try:
            _install_leaf_override(scene, leaf_path)
        except Exception as exc:
            print("  [warn] leaf mat override:", exc)
    try:
        _install_lite_face_box()
    except Exception as exc:
        print("  [warn] lite face box install:", exc)
    scene._sign_keys = {}
    scene._honey = make_glasbeton_tex(scene)
    scene._named_bh = {}


def add_sign_quad(scene, p0, p1, p2, p3, mat, expected_n=None, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
    """Quad with explicit 0..1 texture UVs, outward orientation guaranteed."""
    pts = [p0, p1, p2, p3]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if expected_n is not None:
        a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [p0, p3, p2, p1]
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    loc = [scene.to_local(*p) for p in pts]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs)


def add_tri_uv(scene, p0, p1, p2, mat, uvs, expected_n=None):
    pts = [p0, p1, p2]
    uvl = list(uvs)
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
            uvl = [uvs[0], uvs[2], uvs[1]]
    loc = [scene.to_local(*p) for p in pts]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvl)


# ==============================================================================
# Generic world-space geometry helpers
# ==============================================================================
def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.5, smooth=False, expected_n=None):
    a = scene.to_local(*p0); b = scene.to_local(*p1)
    c = scene.to_local(*p2); d = scene.to_local(*p3)
    pts = [p0, p1, p2, p3]
    if expected_n is not None:
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [p0, p3, p2, p1]
    loc = [scene.to_local(*p) for p in pts]
    if pts[2] == pts[3]:
        scene.mesh.add_poly_world(loc[:3], mat, uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=smooth)
    else:
        scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat,
                                    uv_scale=1.0 / max(0.1, float(uv_scale)), smooth=smooth)


def add_tri_world(scene, p0, p1, p2, mat, uv_scale=2.5, expected_n=None):
    a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
    pts = [p0, p1, p2]
    if expected_n is not None:
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [p0, p2, p1]
    loc = [scene.to_local(*p) for p in pts]
    u0 = 1.0 / max(0.1, float(uv_scale))
    la, lb, lc = loc
    e_u = math.sqrt(sum((lb[k] - la[k]) ** 2 for k in range(3))) * u0
    e_v = math.sqrt(sum((lc[k] - la[k]) ** 2 for k in range(3))) * u0
    scene.mesh.add_poly_world(loc, mat, uvs=[(0.0, 0.0), (e_u, 0.0), (e_u * 0.6, e_v)])


def _lite_face_box(scene, frame, u0, u1, y0, y1, d0, d1, mat_name, uv_scale=None):
    """Cycle 4 lightweight replacement for mapkit.architecture._emit_face_box.
    Eave fascias keep outward face + underside soffit (2 quads = 8 verts);
    slim downspout boxes keep outward face + 2 side faces (3 quads = 12 verts),
    cutting 24 verts per box while preserving the street-level silhouette."""
    from mapkit import architecture as _ma
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    if d1 < d0:
        d0, d1 = d1, d0
    u0, u1, y0, y1, d0, d1 = float(u0), float(u1), float(y0), float(y1), float(d0), float(d1)
    nx, nz = frame["nx"], frame["nz"]
    ux, uz = frame["ux"], frame["uz"]
    P = lambda u, y, d: _ma._face_pt(frame, u, y, d)
    uvs = 1.6 if uv_scale is None else (1.0 / max(0.2, float(uv_scale)))
    add_quad_world(scene, P(u0, y0, d1), P(u1, y0, d1), P(u1, y1, d1), P(u0, y1, d1), mat_name,
                   uv_scale=uvs, expected_n=(nx, 0.0, nz))
    if (u1 - u0) < 0.45:
        add_quad_world(scene, P(u1, y0, d0), P(u1, y0, d1), P(u1, y1, d1), P(u1, y1, d0), mat_name,
                       uv_scale=uvs, expected_n=(ux, 0.0, uz))
        add_quad_world(scene, P(u0, y0, d0), P(u0, y0, d1), P(u0, y1, d1), P(u0, y1, d0), mat_name,
                       uv_scale=uvs, expected_n=(-ux, 0.0, -uz))
    else:
        add_quad_world(scene, P(u0, y0, d0), P(u1, y0, d0), P(u1, y0, d1), P(u0, y0, d1), mat_name,
                       uv_scale=uvs, expected_n=(0.0, -1.0, 0.0))


def _install_lite_face_box():
    from mapkit import architecture as _ma
    _ma._emit_face_box = _lite_face_box


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
    add_world_box(scene, wx0, wy0, wz0, wx1, wy1, wz1, mat)


def add_cyl_world(scene, wx, wz, y0, y1, r0, mat, segs=8, uv_scale=2.0, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, float(r0), mat, segs=segs,
                                  cap_top=cap_top, cap_bottom=cap_bottom,
                                  uv_scale=1.0 / max(0.1, float(uv_scale)))


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.5, skip_bottom=True):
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


def add_fascia_sign(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.20):
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw, hh, hd = width * 0.5, height * 0.5, depth * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * hd, wy + sy * hh, wz + tz * su * hw + nz * sn * hd)

    add_sign_quad(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat, expected_n=(nx, 0, nz))
    # thin dark backing box sides/back
    add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), "DarkMetalFrameDE", expected_n=(-nx, 0, -nz))
    add_quad_world(scene, P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1), "DarkMetalFrameDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, -1, -1), P(-1, -1, -1), "DarkMetalFrameDE", expected_n=(0, -1, 0))


# ==============================================================================
# Polygon / asphalt-safety helpers
# ==============================================================================
def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_area(pts):
    return abs(poly_signed_area(pts))


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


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


def _near_asphalt(scene, x, z, pad=0.28):
    if scene.is_asphalt(x, z):
        return True
    if pad > 1e-4:
        try:
            if scene.fsb.has_asphalt_pad(x, z, pad=pad):
                return True
        except Exception:
            pass
    return False


def _rect_obb_hits_asphalt(scene, corners, pad=0.0):
    cx, cz = poly_centroid(corners)
    best = None
    n = len(corners)
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-3:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in corners]
        vs = [p[0] * vx + p[1] * vz for p in corners]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx_ = uc * ux + vc * vx
            cz_ = uc * uz + vc * vz
            if u1 - u0 >= v1 - v0:
                L_, W_ = u1 - u0, v1 - v0
                ca, sa = ux, uz
            else:
                L_, W_ = v1 - v0, u1 - u0
                ca, sa = vx, vz
            best = (area, cx_, cz_, L_, W_, ca, sa)
    if best is None:
        return True
    _, cx_, cz_, L_, W_, ca, sa = best
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx_ + su * L_ * ca - sv * W_ * sa
            wz = cz_ + su * L_ * sa + sv * W_ * ca
            if _near_asphalt(scene, wx, wz, pad):
                return True
    return False


def shrink_rect_clear(scene, corners, clip_rect, pad=0.26, min_area=10.0):
    """Clip + shrink a 4-corner rect until strictly clear of GM_ASPHALT (with window relief pad)."""
    bx0, bx1, bz0, bz1 = clip_rect
    cx, cz = poly_centroid(corners)
    cur = corners
    for _ in range(7):
        cur = [
            (max(bx0 + 0.35, min(bx1 - 0.35, p[0])), max(bz0 + 0.35, min(bz1 - 0.35, p[1])))
            for p in cur
        ]
        if poly_area(cur) < min_area:
            return None
        break
    cx, cz = poly_centroid(cur)
    for fac in (1.0, 0.96, 0.91, 0.86, 0.80, 0.73, 0.66, 0.58):
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in cur]
        if poly_area(cand) < min_area:
            return None
        ok = True
        n = len(cand)
        for i in range(n):
            a, b = cand[i], cand[(i + 1) % n]
            for t in (0.0, 0.25, 0.5, 0.75):
                px = a[0] + (b[0] - a[0]) * t
                pz = a[1] + (b[1] - a[1]) * t
                if _near_asphalt(scene, px, pz, pad):
                    ok = False
                    break
            if not ok:
                break
        if ok and _near_asphalt(scene, cx, cz, pad):
            ok = False
        if ok and _rect_obb_hits_asphalt(scene, cand, pad=max(0.05, pad - 0.15)):
            ok = False
        if ok:
            return cand
    return None


def safe_footprint(scene, pts, min_area=18.0):
    pts = ensure_ccw(pts)
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.975, 0.95, 0.92, 0.88, 0.84, 0.78, 0.72, 0.65, 0.58):
        test = [(sum(p[0] for p in pts) / len(pts) + (p[0] - sum(q[0] for q in pts) / len(pts)) * fac,
                 sum(p[1] for p in pts) / len(pts) + (p[1] - sum(q[1] for q in pts) / len(pts)) * fac) for p in pts]
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]; b = test[(i + 1) % len(test)]
            for t in (0.0, 0.33, 0.67):
                if _near_asphalt(scene, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.30):
                    ok = False; break
            if not ok:
                break
        if ok and _rect_obb_hits_asphalt(scene, test, 0.22):
            ok = False
        if ok:
            return test
    return None


# ==============================================================================
# Footprint wing decomposition (hybrid OBB / slab grid)
# ==============================================================================
def _clean_poly(pts, eps=0.2):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) < 3:
        return cl
    out = []
    n = len(cl)
    for i in range(n):
        a = cl[(i - 1) % n]; b = cl[i]; c = cl[(i + 1) % n]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cross) > 0.04:
            out.append(b)
    return out if len(out) >= 3 else cl


def decompose_footprint(poly, max_wings=10):
    """Return list of 4-corner rectangles approximating `poly` (exact rect if nearly rectangular)."""
    poly_c = _clean_poly(poly)
    pa = poly_area(poly_c)
    if pa < 1e-3 or len(poly_c) < 3:
        return []
    try:
        corners, metrics = kbk.oriented_rect_from_poly(poly_c)
    except Exception:
        xs = [p[0] for p in poly_c]; zs = [p[1] for p in poly_c]
        return [[(min(xs), min(zs)), (max(xs), min(zs)), (max(xs), max(zs)), (min(xs), max(zs))]]
    if metrics["area"] / pa <= 1.22 or len(poly_c) <= 4:
        return [corners]
    cx, cz, yaw = metrics["cx"], metrics["cz"], metrics["yaw_rad"]
    ca, sa = math.cos(yaw), math.sin(yaw)
    uv = [((p[0] - cx) * ca + (p[1] - cz) * sa, -(p[0] - cx) * sa + (p[1] - cz) * ca) for p in poly_c]
    us = sorted(p[0] for p in uv)
    vs = sorted(p[1] for p in uv)

    def cluster2(vals, tol=1.0):
        grp = [[vals[0]]]
        for v in vals[1:]:
            if v - grp[-1][-1] <= tol:
                grp[-1].append(v)
            else:
                grp.append([v])
        return [sum(g) / len(g) for g in grp]

    U = cluster2(us, 1.05)
    V = cluster2(vs, 1.05)
    if len(U) < 2 or len(V) < 2:
        return [corners]
    rects = []
    for j in range(len(V) - 1):
        v0, v1 = V[j], V[j + 1]
        if v1 - v0 < 1.25:
            continue
        cur = None
        for i in range(len(U) - 1):
            u0, u1 = U[i], U[i + 1]
            if u1 - u0 < 1.25:
                continue
            ok = 0
            for di, dj in ((0.5, 0.5), (0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)):
                uu = u0 + (u1 - u0) * di
                vv = v0 + (v1 - v0) * dj
                wx = cx + uu * ca - vv * sa
                wz = cz + uu * sa + vv * ca
                if point_in_poly(wx, wz, poly_c):
                    ok += 1
            if ok >= 4:
                if cur is None:
                    cur = [u0, u1]
                else:
                    cur[1] = u1
            else:
                if cur:
                    rects.append((cur[0], cur[1], v0, v1))
                    cur = None
        if cur:
            rects.append((cur[0], cur[1], v0, v1))
    groups = {}
    for u0, u1, v0, v1 in rects:
        groups.setdefault((round(u0, 1), round(u1, 1)), []).append((v0, v1))
    merged = []
    for (u0, u1), vl in groups.items():
        vl.sort()
        cur = [vl[0][0], vl[0][1]]
        for v0, v1 in vl[1:]:
            if v0 - cur[1] <= 0.95:
                cur[1] = v1
            else:
                merged.append((u0, u1, cur[0], cur[1]))
                cur = [v0, v1]
        merged.append((u0, u1, cur[0], cur[1]))
    out = []
    for u0, u1, v0, v1 in merged:
        if (u1 - u0) * (v1 - v0) < 12.0:
            continue
        cs = [(cx + uu * ca - vv * sa, cz + uu * sa + vv * ca)
              for uu, vv in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        out.append(cs)
    if not out:
        return [corners]
    if len(out) > max_wings:
        out.sort(key=lambda c: -poly_area(c))
        out = out[:max_wings]
    return out


# ==============================================================================
# Window & facade detail emitters (layered relief, cheap tris)
# ==============================================================================
def _face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    pa = pt(u0, y0, d); pb = pt(u1, y0, d); pc = pt(u1, y1, d); pd = pt(u0, y1, d)
    add_sign_quad(scene, pa, pb, pc, pd, mat, expected_n=(nx, 0, nz), u0=uv[0], v0=uv[1], u1=uv[2], v1=uv[3])


def _face_proj_quad(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Horizontal projecting ledge (top face) between depth d0..d1."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    pa = pt(u0, y0, d0); pb = pt(u1, y0, d0); pc = pt(u1, y1, d1); pd = pt(u0, y1, d1)
    add_quad_world(scene, pa, pb, pc, pd, mat, uv_scale=1.0, expected_n=(nx * 0.5, 1.0, nz * 0.5))


def emit_compact_window(scene, fr, uc, y0, ww, wh, frame_mat, blind=False):
    """8-vert compact window: outer frame quad (+2.8cm) behind glass quad (+4.6cm)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    _face_quad(scene, fr, u0 - 0.085, u1 + 0.085, y0 - 0.09, y1 + 0.065, 0.028, frame_mat)
    _face_quad(scene, fr, u0, u1, y0, y1, 0.046, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if blind:
        _face_quad(scene, fr, u0, u1, y1 - wh * 0.24, y1, 0.052, "RedSteelDE")


def emit_quoin_blocks(scene, fr, y_bot, y_top, trim_mat, block_h=0.62, depth=0.055, w_long=0.56, w_short=0.34):
    """Cycle 3 Gruenderzeit stucco/stone corner quoins: alternating long/short stone blocks
    (1 front quad each = 4 verts/block) along both corners of a primary facade."""
    L = fr["L"]
    if L < 4.5:
        return
    n = max(2, int((y_top - y_bot) / (block_h + 0.05)))
    step = (y_top - y_bot) / n
    for k in range(n):
        ya = y_bot + k * step + 0.025
        yb = ya + block_h
        w = w_long if (k % 2 == 0) else w_short
        _face_quad(scene, fr, 0.0, w, ya, yb, depth, trim_mat)
        _face_quad(scene, fr, L - w, L, ya, yb, depth, trim_mat)


def emit_window_surround(scene, fr, uc, y0, ww, wh, trim_mat, depth=0.058):
    """Cycle 3 ornate stone window surround: jamb stiles + keystone (12 verts/window)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    jw = 0.13
    _face_quad(scene, fr, u0 - 0.09 - jw, u0 - 0.09, y0 - 0.16, y1 + 0.20, depth, trim_mat)
    _face_quad(scene, fr, u1 + 0.09, u1 + 0.09 + jw, y0 - 0.16, y1 + 0.20, depth, trim_mat)
    # keystone wedge above lintel
    kw = 0.16
    _face_quad(scene, fr, uc - kw, uc + kw, y1 + 0.18, y1 + 0.44, depth + 0.02, trim_mat)
    _face_quad(scene, fr, uc - kw * 0.5, uc + kw * 0.5, y1 + 0.44, y1 + 0.60, depth + 0.02, trim_mat)


def emit_balcony_light(scene, fr, uc, y_floor, width=2.35, depth=1.05, height=1.0, rail_mat="BalconyRailIronDE", slab_mat="StoneCorniceLightDE"):
    """Cycle 3 wrought-iron balcony: stone slab + front rail + 6 balusters + 2 side rails (~60 verts).
    Guarded against overhanging GM_ASPHALT."""
    L = fr["L"]
    hw = min(width * 0.5, uc - 0.15, L - uc - 0.15)
    if hw < 0.65:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    # asphalt guard: outer slab edge & corners must stay clear of GM_ASPHALT
    for uu_ in (uc - hw, uc, uc + hw):
        qx = p0x + ux * uu_ + nx * (depth + 0.12)
        qz = p0z + uz * uu_ + nz * (depth + 0.12)
        if scene.fsb.has_asphalt_pad(qx, qz, pad=0.05) or scene.is_asphalt(qx, qz):
            return

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - hw, uc + hw
    y0 = y_floor + 0.02
    y1 = y0 + 0.13
    # slab (top + front lip + 2 side lips)
    add_quad_world(scene, P(u0, y1, 0.01), P(u1, y1, 0.01), P(u1, y1, depth), P(u0, y1, depth), slab_mat, uv_scale=1.0, expected_n=(0, 1, 0))
    add_quad_world(scene, P(u0, y1, depth), P(u1, y1, depth), P(u1, y0, depth), P(u0, y0, depth), slab_mat, uv_scale=1.0, expected_n=(nx, 0, nz))
    add_quad_world(scene, P(u0, y1, 0.01), P(u0, y1, depth), P(u0, y0, depth), P(u0, y0, 0.01), slab_mat, uv_scale=1.0, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, P(u1, y1, 0.01), P(u1, y1, depth), P(u1, y0, depth), P(u1, y0, 0.01), slab_mat, uv_scale=1.0, expected_n=(ux, 0, uz))
    # underside
    add_quad_world(scene, P(u0, y0, 0.01), P(u1, y0, 0.01), P(u1, y0, depth), P(u0, y0, depth), slab_mat, uv_scale=1.0, expected_n=(0, -1, 0))
    # railing: top rail + bottom rail + vertical bars (single-quad ribbons)
    yb = y1
    yt = y1 + height
    rod = 0.026
    rb = 0.018
    # front top rail (a thin box-like 2 quads)
    def rail_bar(a, b, hw_v, mat):
        # a,b are P() anchor points; extend vertically +-hw_v and perpendicular to segment
        dx, dz = b[0] - a[0], b[2] - a[2]
        seg = math.hypot(dx, dz) or 1.0
        px, pz = -dz / seg * hw_v, dx / seg * hw_v
        add_quad_world(scene, (a[0] + px, a[1], a[2] + pz), (b[0] + px, b[1], b[2] + pz),
                       (b[0] + px, b[1] - hw_v * 2, b[2] + pz), (a[0] + px, a[1] - hw_v * 2, a[2] + pz), mat, uv_scale=1.0, expected_n=(nx, 0, nz))
        add_quad_world(scene, (a[0] - px, a[1], a[2] - pz), (b[0] - px, b[1], b[2] - pz),
                       (b[0] - px, b[1] - hw_v * 2, b[2] - pz), (a[0] - px, a[1] - hw_v * 2, a[2] - pz), mat, uv_scale=1.0, expected_n=(-nx, 0, -nz))

    rail_bar(P(u0, yt, depth), P(u1, yt, depth), rod, rail_mat)
    rail_bar(P(u0, yb + 0.08, depth), P(u1, yb + 0.08, depth), rb, rail_mat)
    # vertical balusters (4, Cycle 5 vertex trim) as single quads
    nb = 4
    for bi in range(nb + 1):
        uu = u0 + (u1 - u0) * bi / nb
        bw2 = 0.022
        p_lo0 = P(uu - bw2, yb + 0.08, depth); p_lo1 = P(uu + bw2, yb + 0.08, depth)
        p_hi1 = P(uu + bw2, yt, depth); p_hi0 = P(uu - bw2, yt, depth)
        add_quad_world(scene, p_lo0, p_lo1, p_hi1, p_hi0, rail_mat, uv_scale=1.0, expected_n=(nx, 0, nz))
    # side rails (top bar only) from facade to outer corner
    for sgn, uu in ((-1.0, u0), (1.0, u1)):
        a = P(uu, yt, 0.02); b = P(uu, yt, depth)
        dx, dz = b[0] - a[0], b[2] - a[2]
        seg = math.hypot(dx, dz) or 1.0
        px, pz = -dz / seg * 0.024, dx / seg * 0.024
        add_quad_world(scene, (a[0] + px, a[1], a[2] + pz), (b[0] + px, b[1], b[2] + pz),
                       (b[0] + px, b[1] - 0.048, b[2] + pz), (a[0] + px, a[1] - 0.048, a[2] + pz), rail_mat, uv_scale=1.0, expected_n=(sgn * ux, 0, sgn * uz))
        # side vertical post at outer corner
        add_quad_world(scene, P(uu, yb + 0.08, depth - 0.02), P(uu, yb + 0.08, depth + 0.02),
                       P(uu, yt, depth + 0.02), P(uu, yt, depth - 0.02), rail_mat, uv_scale=1.0, expected_n=(sgn * ux, 0, sgn * uz))


def emit_rich_window(scene, fr, uc, y0, ww, wh, frame_mat, trim_mat, style="casement"):
    """20-24 vert rich primary window: frame + recessed glass + mullion + 3D sill + stone lintel."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    _face_quad(scene, fr, u0 - 0.09, u1 + 0.09, y0 - 0.095, y1 + 0.07, 0.030, frame_mat)
    _face_quad(scene, fr, u0, u1, y0, y1, 0.050, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style == "raffstore":
        _face_quad(scene, fr, u0, u1, y1 - wh * 0.24, y1, 0.056, "RedSteelDE")
    # central mullion / transom
    _face_quad(scene, fr, uc - 0.035, uc + 0.035, y0 + 0.04, y1 - 0.04, 0.058, frame_mat)
    # projecting 3D stone sill (front lip only; top lip reads as bevel)
    _face_quad(scene, fr, u0 - 0.14, u1 + 0.14, y0 - 0.165, y0 - 0.075, 0.18, trim_mat)
    # stone lintel hood strip
    _face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y1 + 0.08, y1 + 0.215, 0.072, trim_mat)


def emit_trim_band(scene, fr, y0, y1, depth, mat):
    """Cycle 5: horizontal trim band as a single projecting front quad (4 verts instead of 8).
    The top lip was never readable from street level; saves ~4 verts per band."""
    L = fr["L"]
    if L < 2.0:
        return
    _face_quad(scene, fr, 0.0, L, y0, y1, depth, mat)


def emit_pilasters(scene, fr, y_bot, y_top, mat, width=0.40, depth=0.065):
    L = fr["L"]
    if L < 4.5:
        return
    _face_quad(scene, fr, 0.34 - width * 0.5, 0.34 + width * 0.5, y_bot, y_top, depth, mat)
    _face_quad(scene, fr, L - 0.34 - width * 0.5, L - 0.34 + width * 0.5, y_bot, y_top, depth, mat)


def emit_door(scene, fr, uc, y0, width=1.05, height=2.15, frame_mat="DarkMetalFrameDE"):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    _face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0, y0 + height + 0.12, 0.04, frame_mat)
    _face_quad(scene, fr, u0, u1, y0, y0 + height, 0.055, "DarkDoorDE")
    _face_quad(scene, fr, uc - 0.03, uc + 0.03, y0 + 0.05, y0 + height - 0.05, 0.062, frame_mat)


def emit_garage_door(scene, fr, uc, y0, width=2.6, height=2.15):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    _face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0, y0 + height + 0.10, 0.035, "plinth_dark_de")
    _face_quad(scene, fr, u0, u1, y0, y0 + height, 0.050, "GarageDoorSteelDE")


def emit_shopfront(scene, fr, plinth_top_y, floors, floor_h, sign_key, ground_h, idx, frame_mat="DarkMetalFrameDE", aw_mat=None):
    """Custom glazed ground-floor retail frontage + fascia sign board + awning/blade sign + entry door."""
    L = fr["L"]
    if L < 5.0 or floors < 2:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    m = max(0.45, L * 0.055)
    u0, u1 = m, L - m
    gy = plinth_top_y
    sh = min(ground_h - 0.55, floor_h * 1.06, 2.72)
    sy0 = gy + 0.22
    sy1 = sy0 + sh
    # large reflective shop glazing
    _face_quad(scene, fr, u0, u1, sy0, sy1, 0.038, "HospitalGlassDE")
    # dark frame mullions + transom
    nb = max(2, min(4, int(round((u1 - u0) / 2.1))))   # Cycle 10: cap 4 mullions (headroom)
    for k in range(nb + 1):
        um = u0 + (u1 - u0) * k / nb
        hw = 0.055 if k in (0, nb) else 0.04
        _face_quad(scene, fr, um - hw, um + hw, sy0, sy1, 0.062, frame_mat)
    _face_quad(scene, fr, u0, u1, sy1 - 0.07, sy1, 0.066, frame_mat)
    _face_quad(scene, fr, u0, u1, sy0, sy0 + 0.15, 0.066, frame_mat)
    _face_quad(scene, fr, u0, u1, sy0 + sh * 0.78 - 0.025, sy0 + sh * 0.78 + 0.025, 0.060, frame_mat)
    # interior shelf / counter silhouette strip + door gap near one end
    _face_quad(scene, fr, u0 + 0.10, u1 - 0.10, sy0 + 0.16, sy0 + 0.62, 0.044, "DarkDoorDE")
    ud = u0 + (u1 - u0) * 0.80
    _face_quad(scene, fr, ud - 0.42, ud + 0.42, sy0 + 0.02, sy1 - 0.10, 0.070, frame_mat)
    _face_quad(scene, fr, ud - 0.34, ud + 0.34, sy0 + 0.05, sy1 - 0.16, 0.076, "HospitalGlassDE")
    # fascia sign band
    fy = sy1 + 0.34
    add_fascia_sign(scene, p0x + ux * (L * 0.5) + nx * 0.135, fy, p0z + uz * (L * 0.5) + nz * 0.135,
                    nx, nz, min(u1 - u0, L * 0.86), 0.60, sign_key, depth=0.14)
    # fabric awning on ~2/3 of shopfronts (guarded: never overhang GM_ASPHALT)
    if aw_mat is None:
        aw_mat = AWNING_PALETTE[(idx // 2) % len(AWNING_PALETTE)][0]
    if idx % 3 != 2:
        d_out = 1.05
        y_hi = sy1 + 0.05
        y_lo = sy1 - 0.34

        def P(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        # asphalt guard at outer awning corners
        aw_ok = True
        for (uu, dd) in ((u0 + 0.15, d_out + 0.08), (u1 - 0.15, d_out + 0.08), (0.5 * (u0 + u1), d_out + 0.08)):
            q = P(uu, 0.0, dd)
            if scene.fsb.has_asphalt_pad(q[0], q[2], pad=0.05) or scene.is_asphalt(q[0], q[2]):
                aw_ok = False
                break
        if aw_ok:
            pa = P(u0 + 0.1, y_hi, 0.08); pb = P(u1 - 0.1, y_hi, 0.08)
            pc = P(u1 - 0.1, y_lo, d_out); pd = P(u0 + 0.1, y_lo, d_out)
            add_quad_world(scene, pa, pb, pc, pd, aw_mat, uv_scale=1.0, expected_n=(nx * 0.4, 1.0, nz * 0.4))
            add_quad_world(scene, pa, pb, pc, pd, aw_mat, uv_scale=1.0, expected_n=(-nx * 0.4, -1.0, -nz * 0.4))
            pe = P(u1 - 0.1, y_lo - 0.16, d_out); pf = P(u0 + 0.1, y_lo - 0.16, d_out)
            add_quad_world(scene, pd, pc, pe, pf, aw_mat, uv_scale=1.0, expected_n=(nx, 0.0, nz))
            add_quad_world(scene, pd, pc, pe, pf, aw_mat, uv_scale=1.0, expected_n=(-nx, 0.0, -nz))
    # projecting blade sign perpendicular to facade
    if idx % 3 == 0:
        ub = u0 + (u1 - u0) * 0.22
        yb = sy1 + 0.95
        bx, bz = p0x + ux * ub + nx * 0.16, p0z + uz * ub + nz * 0.16
        tx, tz = nx, nz
        wx, wz = bx + tx * 0.52, bz + tz * 0.52
        if not (scene.fsb.has_asphalt_pad(wx, wz, pad=0.05) or scene.is_asphalt(wx, wz)):
            tx2, tz2 = (-tz, tx)
            bh2 = 0.46
            q0 = (bx, yb - bh2, bz); q1 = (wx, yb - bh2, wz); q2 = (wx, yb + bh2, wz); q3 = (bx, yb + bh2, bz)
            add_sign_quad(scene, q0, q1, q2, q3, sign_key, expected_n=(tx2, 0, tz2))
            add_sign_quad(scene, q0, q1, q2, q3, sign_key, expected_n=(-tx2, 0, -tz2))
            add_sign_quad(scene, q0, q1, q2, q3, sign_key, expected_n=(tx, 0, tz))
            add_sign_quad(scene, q0, q1, q2, q3, sign_key, expected_n=(-tx, 0, -tz))
    return True



def emit_entrance_canopy(scene, fr, width, sign_key=None):
    """Cantilevered entrance canopy projecting 2.2m from facade midpoint + optional sign fascia."""
    L = fr["L"]
    if L < width * 0.7:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    uc = L * 0.5
    gy = fr["y_base"]
    cw = min(width, L * 0.7)
    d_proj = 2.25

    def P(u_off, y, d):
        return (p0x + ux * (uc + u_off) + nx * d, y, p0z + uz * (uc + u_off) + nz * d)

    y_top = gy + 3.85
    y_bot = y_top - 0.20
    hw = cw * 0.5
    # top/bottom slabs
    add_quad_world(scene, P(-hw, y_top, 0.0), P(hw, y_top, 0.0), P(hw, y_top - 0.08, d_proj), P(-hw, y_top - 0.08, d_proj),
                   "HospitalCanopyDE", uv_scale=1.0, expected_n=(0, 1, 0))
    add_quad_world(scene, P(-hw, y_bot, 0.0), P(hw, y_bot, 0.0), P(hw, y_bot - 0.08, d_proj), P(-hw, y_bot - 0.08, d_proj),
                   "HospitalCanopyDE", uv_scale=1.0, expected_n=(0, -1, 0))
    # front fascia + side returns
    add_quad_world(scene, P(-hw, y_top - 0.08, d_proj), P(hw, y_top - 0.08, d_proj),
                   P(hw, y_bot - 0.08, d_proj), P(-hw, y_bot - 0.08, d_proj),
                   "HospitalCanopyDE", uv_scale=1.0, expected_n=(nx, 0, nz))
    add_quad_world(scene, P(-hw, y_top, 0.0), P(-hw, y_top - 0.08, d_proj),
                   P(-hw, y_bot - 0.08, d_proj), P(-hw, y_bot, 0.0),
                   "HospitalCanopyDE", uv_scale=1.0, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, P(hw, y_top, 0.0), P(hw, y_top - 0.08, d_proj),
                   P(hw, y_bot - 0.08, d_proj), P(hw, y_bot, 0.0),
                   "HospitalCanopyDE", uv_scale=1.0, expected_n=(ux, 0, uz))
    if sign_key:
        add_fascia_sign(scene, p0x + ux * uc + nx * (d_proj + 0.10), y_top + 0.10,
                        p0z + uz * uc + nz * (d_proj + 0.10), nx, nz, min(cw * 0.82, 8.5), 0.72, sign_key, depth=0.16)
    return True


# ==============================================================================
# Roofscape: chimneys, dormers, mansard, skylights, HVAC
# ==============================================================================
def _roof_frame(bh):
    arr = bh.footprint
    p0, p1, p2 = arr[0], arr[1], arr[2]
    e0 = (float(p1[0] - p0[0]), float(p1[1] - p0[1]))
    e1 = (float(p2[0] - p1[0]), float(p2[1] - p1[1]))
    L0 = math.hypot(*e0)
    L1 = math.hypot(*e1)
    if L0 >= L1:
        axis = (e0[0] / L0, e0[1] / L0)
        L_along, L_perp = L0, L1
        slope_faces = ("0", "2")
    else:
        axis = (e1[0] / L1, e1[1] / L1)
        L_along, L_perp = L1, L0
        slope_faces = ("1", "3")
    fc = (0.25 * sum(float(p[0]) for p in arr), 0.25 * sum(float(p[1]) for p in arr))
    return fc, axis, L_along, L_perp, slope_faces


def add_chimney(scene, bh, offset_along, offset_across, yaw_deg, footprint_hw=0.34, pots=0):
    fc, axis, L_along, L_perp, _ = _roof_frame(bh)
    ridge_y = bh.eave_y + bh.roof_h
    half_span = max(1.5, 0.5 * L_perp)
    cx = fc[0] + axis[0] * offset_along - axis[1] * offset_across
    cz = fc[1] + axis[1] * offset_along + axis[0] * offset_across
    surf_y = ridge_y - (min(half_span, abs(offset_across)) / half_span) * bh.roof_h
    y0 = max(bh.eave_y + 0.3, surf_y - 0.55)
    y1 = ridge_y + 0.72
    # body: light 3-face brick box (12 verts vs 20)
    add_bar_lite(scene, cx, 0.5 * (y0 + y1), cz, yaw_deg, footprint_hw * 2.0, footprint_hw * 2.0, y1 - y0, "brick_red_de")
    # Cycle 3: single top coping slab (4 verts) instead of full box cap (20 verts)
    hw = footprint_hw + 0.07
    add_quad_world(scene, (cx - axis[0] * hw - axis[1] * hw, y1 + 0.01, cz - axis[1] * hw + axis[0] * hw),
                   (cx + axis[0] * hw - axis[1] * hw, y1 + 0.01, cz + axis[1] * hw + axis[0] * hw),
                   (cx + axis[0] * hw + axis[1] * hw, y1 + 0.01, cz + axis[1] * hw - axis[0] * hw),
                   (cx - axis[0] * hw + axis[1] * hw, y1 + 0.01, cz - axis[1] * hw - axis[0] * hw),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(0, 1, 0))
    # terracotta chimney pot (single 5-seg cap cylinder) on tier>=3 roofs
    for pi_ in range(min(1, pots)):
        add_cyl_world(scene, cx, cz, y1, y1 + 0.46, 0.105, "brick_red_de", segs=5, cap_top=True)


def add_dormer(scene, bh, fr_sf, fc, axis, ridge_y, half_span, offset_along, width=1.25, roof_type="gable", L_along=None):
    """Cycle 3 slope-exact dormer: flat/shed dormer roof meets the main roof plane flush at d_meet;
    cheeks become quads bounded by the main roof intersection (zero cheek protrusion on hip/gable)."""
    ux, uz, nx, nz = fr_sf["ux"], fr_sf["uz"], fr_sf["nx"], fr_sf["nz"]
    roof_h = bh.roof_h
    slope = roof_h / max(1.0, half_span)
    if slope < 0.18:
        return
    # restrict along-ridge offset so dormer stays inside hip end triangles
    if roof_type == "hip" and L_along:
        half_r = max(0.0, 0.5 * L_along - 0.5 * (2.0 * half_span) + 0.4)
        d_test = half_span * 0.48
        max_u = half_r + (d_test / half_span) * (0.5 * L_along - half_r) - width * 0.5 - 0.25
        if max_u < 0.2:
            return
        if abs(offset_along) > max_u:
            offset_along = math.copysign(max_u, offset_along if offset_along != 0 else 1.0)
    d_front = half_span * 0.50
    cx = fc[0] + axis[0] * offset_along
    cz = fc[1] + axis[1] * offset_along
    y_surf_f = ridge_y - slope * d_front
    # intersection depth behind front face
    dd = min(1.25, max(0.55, half_span * 0.30))
    d_meet = d_front - dd
    y_roof_meet = ridge_y - slope * d_meet + 0.05
    y_top = y_roof_meet - 0.11
    y_bot = max(bh.eave_y + 0.22, y_surf_f - 0.50)
    if y_top - y_bot < 0.78:
        return
    hw = width * 0.5

    def P(du, y, dn):
        return (cx + axis[0] * du + nx * dn, y, cz + axis[1] * du + nz * dn)

    # front face (wall material of building)
    add_quad_world(scene, P(-hw, y_bot, d_front), P(hw, y_bot, d_front), P(hw, y_top, d_front), P(-hw, y_top, d_front),
                   bh.wall_mat, uv_scale=2.5, expected_n=(nx, 0, nz))
    # side cheeks: trapezoid bounded at back by the main roof plane (top back sits flush on roof)
    add_quad_world(scene, P(-hw, y_bot, d_front), P(-hw, y_top, d_front), P(-hw, y_roof_meet - 0.02, d_meet), P(-hw, y_bot, d_meet),
                   bh.wall_mat, uv_scale=2.5, expected_n=(-axis[0], 0, -axis[1]))
    add_quad_world(scene, P(hw, y_bot, d_front), P(hw, y_top, d_front), P(hw, y_roof_meet - 0.02, d_meet), P(hw, y_bot, d_meet),
                   bh.wall_mat, uv_scale=2.5, expected_n=(axis[0], 0, axis[1]))
    # dormer shed roof (slight slope toward front) with small overhang, meeting main roof at back
    add_quad_world(scene, P(-hw - 0.12, y_top + 0.09, d_front + 0.10), P(hw + 0.12, y_top + 0.09, d_front + 0.10),
                   P(hw + 0.12, y_roof_meet + 0.02, d_meet - 0.04), P(-hw - 0.12, y_roof_meet + 0.02, d_meet - 0.04),
                   bh.roof_mat, uv_scale=2.0, expected_n=(nx * 0.35, 1.0, nz * 0.35))
    # dormer window (frame + glass)
    ww = width * 0.62
    wh = min(1.02, (y_top - y_bot) * 0.66)
    wy0 = y_bot + (y_top - y_bot - wh) * 0.48
    sub_fr = {"p0": (cx + nx * d_front, cz + nz * d_front),
              "ux": axis[0], "uz": axis[1], "nx": nx, "nz": nz, "L": width}
    emit_compact_window(scene, sub_fr, 0.0, wy0, ww, wh, "WhiteFrameDE", blind=False)
    # stone sill under dormer window
    _face_quad(scene, sub_fr, -ww * 0.5 - 0.10, ww * 0.5 + 0.10, wy0 - 0.12, wy0 - 0.03, 0.07, "StoneCorniceLightDE")


def add_mansard_roof(scene, bh, idx):
    """Steep slate mansard roof over a flat-walled BuildingHandle (adds ~3.35m matching height budget)."""
    arr = bh.footprint
    n = 4
    if n != len(arr):
        return
    eave = bh.eave_y
    mat = "roof_slate_de"
    # outward corner offsets
    outer, mid, top = [], [], []
    for i in range(n):
        fr = bh.faces[str(i)]
        frp = bh.faces[str((i - 1) % n)]
        px, pz = float(arr[i][0]), float(arr[i][1])
        ox = fr["nx"] * 0.34 + frp["nx"] * 0.34
        oz = fr["nz"] * 0.34 + frp["nz"] * 0.34
        outer.append((px + ox, pz + oz))
        ix = fr["nx"] * 0.95 + frp["nx"] * 0.95
        iz = fr["nz"] * 0.95 + frp["nz"] * 0.95
        mid.append((px - ix, pz - iz))
        jx = fr["nx"] * 2.10 + frp["nx"] * 2.10
        jz = fr["nz"] * 2.10 + frp["nz"] * 2.10
        top.append((px - jx, pz - jz))
    y_lo = eave - 0.06
    y_mid = eave + 2.35
    y_top = eave + 3.30
    for i in range(n):
        j = (i + 1) % n
        # lower steep band
        add_quad_world(scene, (outer[i][0], y_lo, outer[i][1]), (outer[j][0], y_lo, outer[j][1]),
                       (mid[j][0], y_mid, mid[j][1]), (mid[i][0], y_mid, mid[i][1]),
                       mat, uv_scale=2.2, expected_n=(-bh.faces[str(i)]["nx"], 1.0, -bh.faces[str(i)]["nz"]))
        # upper shallow band
        add_quad_world(scene, (mid[i][0], y_mid, mid[i][1]), (mid[j][0], y_mid, mid[j][1]),
                       (top[j][0], y_top, top[j][1]), (top[i][0], y_top, top[i][1]),
                       "roof_metal_de", uv_scale=2.2, expected_n=(-bh.faces[str(i)]["nx"], 1.0, -bh.faces[str(i)]["nz"]))
    add_quad_world(scene, (top[0][0], y_top, top[0][1]), (top[1][0], y_top, top[1][1]),
                   (top[2][0], y_top, top[2][1]), (top[3][0], y_top, top[3][1]),
                   "roof_metal_de", uv_scale=2.2, expected_n=(0, 1, 0))
    # Zinc eave gutter band
    for i in range(n):
        j = (i + 1) % n
        fr = bh.faces[str(i)]
        _face_quad(scene, fr, 0.0, fr["L"], eave - 0.20, eave + 0.05, 0.90, "plinth_dark_de")
    # Primary-face roof windows on lower slope
    main_fr = None
    for i in range(n):
        if abs(bh.faces[str(i)]["L"] - max(bh.faces[str(j)]["L"] for j in range(n))) < 0.01:
            main_fr = (i, bh.faces[str(i)])
            break
    if main_fr is not None:
        i, fr = main_fr
        j = (i + 1) % n
        L = fr["L"]
        nb = max(2, min(4, int(round(L / 6.5))))
        for k in range(nb):
            t = (k + 0.5) / nb
            # interpolate along facade from outer to mid (t along u, 55% up slope)
            def mix(a, b, s):
                return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)
            om0 = mix(outer[i], outer[j], max(0.05, t - 0.08))
            om1 = mix(outer[i], outer[j], min(0.95, t + 0.08))
            mm0 = mix(mid[i], mid[j], max(0.05, t - 0.08))
            mm1 = mix(mid[i], mid[j], min(0.95, t + 0.08))
            s0, s1 = 0.46, 0.90
            p0 = mix(om0, mm0, s0); p1 = mix(om1, mm1, s0)
            p2 = mix(om1, mm1, s1); p3 = mix(om0, mm0, s1)
            y0 = y_lo + (y_mid - y_lo) * s0 + 0.035
            y1 = y_lo + (y_mid - y_lo) * s1 + 0.035
            nx, nz = fr["nx"], fr["nz"]
            add_sign_quad(scene, (p0[0], y0, p0[1]), (p1[0], y0, p1[1]), (p2[0], y1, p2[1]), (p3[0], y1, p3[1]),
                          "THA7WindowAtlasDE", expected_n=(nx * 0.5, 1.0, nz * 0.5), u0=0.05, v0=0.05, u1=0.45, v1=0.95)


def add_roofscape(scene, bh, idx, rng, tier, roof_type, is_mansard=False):
    """Add chimneys, dormers, skylights, HVAC boxes per roof type & tier."""
    if is_mansard:
        add_mansard_roof(scene, bh, idx)
        return
    fa = poly_area([(float(p[0]), float(p[1])) for p in bh.footprint])
    fc, axis, L_along, L_perp, slope_faces = _roof_frame(bh)
    yaw_deg = math.degrees(math.atan2(axis[1], axis[0]))
    ridge_y = bh.eave_y + bh.roof_h
    half_span = max(1.4, 0.5 * L_perp)
    if roof_type == "flat":
        if tier >= 3 and fa > 140.0 and idx % 2 == 0:
            # Rooftop HVAC / stair bulkhead box
            bx = fc[0] + rng.uniform(-0.14, 0.14) * L_along * axis[0] - rng.uniform(-0.12, 0.12) * L_perp * axis[1]
            bz = fc[1] + rng.uniform(-0.14, 0.14) * L_along * axis[1] + rng.uniform(-0.12, 0.12) * L_perp * axis[0]
            add_oriented_box(scene, bx, bz, yaw_deg, -1.15, 1.15, bh.eave_y + 0.15, bh.eave_y + 1.55,
                             -0.85, 0.85, "plaster_grey_de")
            add_oriented_box(scene, bx, bz, yaw_deg, -1.25, 1.25, bh.eave_y + 1.55, bh.eave_y + 1.68,
                             -0.95, 0.95, "plinth_dark_de")
        return
    # chimneys
    if roof_type == "hip" and L_along >= 2.0 * L_perp:
        ridge_len = max(0.5, L_along - L_perp + 0.8)
    else:
        ridge_len = max(1.0, L_along - 0.6)
    n_ch = 1 if tier >= 2 else 0
    if tier >= 4 and fa > 150.0 and ridge_len > 7.0:
        n_ch = 2
    for ci in range(n_ch):
        if roof_type == "hip" and n_ch > 1:
            along = rng.uniform(-0.26, 0.26) * ridge_len
        else:
            along = rng.uniform(-0.32, 0.32) * ridge_len if n_ch == 1 else ((-0.24 if ci == 0 else 0.24) * ridge_len + rng.uniform(-0.8, 0.8))
        across = rng.choice([-0.42, 0.40])
        add_chimney(scene, bh, along, across, yaw_deg, pots=(1 if (tier >= 3 and ci == 0) else 0))
    # dormers on primary/front slope
    if tier >= 3 and bh.roof_h >= 1.65 and half_span >= 3.0 and ridge_len >= 3.2 and rng.random() < 0.52:
        slope_pair = [slope_faces[0], slope_faces[1]]
        sf = bh.faces[slope_pair[0]]
        # pick slope facing street side (prefer South/East-facing normal)
        if sf["nz"] < -0.2 or (sf["nz"] < 0.2 and sf["nx"] < 0):
            sf = bh.faces[slope_pair[1]]
        max_d = max(1, min(3, int(ridge_len / 4.2)))
        nd = 1 if max_d == 1 else rng.choice([1, max_d])
        if ridge_len >= 8.5 and rng.random() < 0.55:
            nd = min(3, max(2, int(round(ridge_len / 4.8))))
        for di in range(nd):
            off = 0.0 if nd == 1 else (-0.30 + 0.60 * di / (nd - 1)) * ridge_len
            if abs(off) > ridge_len * 0.5 - 0.7:
                off = max(-ridge_len * 0.35, min(ridge_len * 0.35, off))
            add_dormer(scene, bh, sf, fc, axis, ridge_y, half_span, off,
                       width=1.15 if nd >= 3 else 1.30, roof_type=roof_type, L_along=L_along)
        # ridge cresting finial bars on prominent gabled roofs (tier 4)
        if roof_type == "gable" and tier >= 4 and ridge_len >= 8.0 and idx % 2 == 0:
            for sgn in (-0.22, 0.22):
                rx = fc[0] + axis[0] * ridge_len * sgn
                rz = fc[1] + axis[1] * ridge_len * sgn
                add_oriented_bar(scene, rx, ridge_y + 0.28, rz, yaw_deg + math.pi * 0.5, 0.06, 0.06, 0.56, "plinth_dark_de")
    # roof skylights on other pitched roofs
    elif tier >= 4 and rng.random() < 0.32 and ridge_len >= 4.0:   # Cycle 10: skylights tier-4 only (headroom)
        sf = bh.faces[slope_faces[0]]
        nx, nz = sf["nx"], sf["nz"]
        off = rng.uniform(-0.25, 0.25) * ridge_len
        d = half_span * 0.38
        cx = fc[0] + axis[0] * off + nx * d
        cz = fc[1] + axis[1] * off + nz * d
        ys = ridge_y - (d / half_span) * bh.roof_h + 0.04
        hw_u = 0.55
        hw_d = 0.75

        def P(du, dn, y):
            return (cx + axis[0] * du + nx * dn, y, cz + axis[1] * du + nz * dn)

        # plane follows slope: compute y for front/back
        def Y(dn):
            return ridge_y - ((d + dn) / half_span) * bh.roof_h + 0.04

        add_sign_quad(scene, P(-hw_u, -hw_d * 0.5, Y(-hw_d * 0.5)), P(hw_u, -hw_d * 0.5, Y(-hw_d * 0.5)),
                      P(hw_u, hw_d * 0.5, Y(hw_d * 0.5)), P(-hw_u, hw_d * 0.5, Y(hw_d * 0.5)),
                      "THA7WindowAtlasDE", expected_n=(nx * 0.5, 1.0, nz * 0.5), u0=0.05, v0=0.05, u1=0.45, v1=0.95)


# ==============================================================================
# Buildings: selection, metadata, wings
# ==============================================================================
def dedupe_buildings(gt):
    """Group identical LoD2 footprints, merge height/name/type, drop nested/low duplicates."""
    B = [b for b in gt["buildings"] if float(b.get("area_m2") or 0) >= 22.0]

    def sig(b):
        p = b["polygon_world"]
        return (len(p), round(sum(x for x, _ in p) / len(p), 1), round(sum(z for _, z in p) / len(p), 1))

    groups = {}
    for b in B:
        groups.setdefault(sig(b), []).append(b)
    merged = []
    for s, grp in groups.items():
        grp = sorted(grp, key=lambda b: (0 if b.get("name") else 1, -float(b["area_m2"])))
        base = dict(grp[0])
        base["height_m"] = max(float(g.get("height_m") or 0.0) for g in grp)
        base["area_m2"] = poly_area(base["polygon_world"])
        base["poly_clean"] = _clean_poly(base["polygon_world"])
        if not base.get("name"):
            for g in grp:
                if g.get("name"):
                    base["name"] = g["name"]
                    break
        if not base.get("shop_name"):
            for g in grp:
                if g.get("shop_name"):
                    base["shop_name"] = g["shop_name"]
                    break
        # widest building type priority
        for pref in ("hospital", "school", "church", "kindergarten", "nursing_home"):
            for g in grp:
                if (g.get("building_type") or "").lower() == pref:
                    base["building_type"] = pref
        merged.append(base)
    merged.sort(key=lambda b: (0 if b.get("name") else 1, -float(b["area_m2"])))
    kept = []
    for b in merged:
        if any(math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"]) < 3.5 or
               point_in_poly(b["cx"], b["cz"], k["polygon_world"]) for k in kept):
            continue
        kept.append(b)
    return kept


def classify_building(bld, idx):
    """Return dict with wall_mat, roof_type, roof_mat, tier, is_mansard, institutional, named_key/text."""
    name = (bld.get("name") or "").strip()
    npc = (bld.get("_osm_shop") or bld.get("shop_name") or "").strip()
    osm_npc = (bld.get("_osm_shop") or "").strip()
    btype = (bld.get("building_type") or "yes").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    institutional = any(k in name for k in (
        "Schule", "Hupfeldschule", "Kolbe", "Gemeindezentrum", "Pflegedienst", "Herzzentrum",
        "Salem", "Bethesda", "Kirche", "Mutterhaus", "Hort", "Kindergarten", "Christengemeinschaft",
    )) or btype in ("school", "hospital", "church", "kindergarten", "public", "dormitory", "nursing_home", "chapel")
    wall = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
    roof = "gable" if idx % 4 != 0 else "hip"
    roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
    is_mansard = False
    named_text = None
    sign_bg = (28, 44, 72)

    if "Haus Salem" in name:
        wall, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
        named_text, sign_bg = "HAUS SALEM", (24, 58, 96)
    elif "Haus Bethesda" in name:
        wall, roof, roof_mat = "plaster_cream_de", "hip", "roof_clay_de"
        named_text, sign_bg = "HAUS BETHESDA", (22, 86, 68)
    elif "Albert-Kolbe-Heim" in name:
        wall, roof, roof_mat = "PlasterOchreDE", "flat", "roof_slate_de"
        is_mansard = True
        named_text, sign_bg = "ALBERT-KOLBE-HEIM", (64, 48, 32)
    elif "Astrid-Lindgren-Schule" in name:
        wall, roof, roof_mat = "plaster_warm_de", "gable", "roof_clay_de"
        named_text, sign_bg = "ASTRID-LINDGREN-SCHULE", (32, 84, 58)
    elif "Hupfeldschule" in name:
        wall, roof, roof_mat = "plaster_warm_de", "gable", "roof_clay_de"
        named_text, sign_bg = "HUPFELDSCHULE", (34, 62, 110)
    elif "Gemeindezentrum" in name:
        wall, roof, roof_mat = "plaster_cream_de", "gable", "roof_slate_de"
        named_text, sign_bg = "EV. GEMEINDEZENTRUM", (74, 52, 38)
    elif "Ambulantes Herzzentrum" in name:
        wall, roof, roof_mat = "ConcreteLightDE", "flat", "roof_metal_de"
        named_text, sign_bg = "HERZZENTRUM KASSEL", (156, 28, 34)
    elif "Pflegedienst-PSH" in name:
        wall, roof, roof_mat = "plaster_warm_de", "hip", "roof_clay_de"
        named_text, sign_bg = "PFLEGEDIENST PSH", (38, 96, 132)
    elif "Kindergarten" in name:
        wall, roof, roof_mat = "plaster_warm_de", "gable", "roof_clay_de"
        named_text, sign_bg = "KINDERGARTEN", (150, 104, 36)
    elif "Christengemeinschaft" in name:
        wall, roof, roof_mat = "plaster_cream_de", "gable", "roof_slate_de"
        named_text, sign_bg = "CHRISTENGEMEINDE", (70, 58, 44)
    elif "Mutterhauskirche" in name:
        wall, roof, roof_mat = "ChurchSandstoneDE", "flat", "roof_slate_de"
    elif btype == "hospital" or ("Klinik" in name) or ("Diakonissen" in name):
        wall, roof, roof_mat = "ConcreteLightDE", "flat", "roof_metal_de"
        named_text, sign_bg = "DIAKONISSENHAUS", (36, 74, 96)
    elif "mansard" in rshape or "gambrel" in rshape or "saltbox" in rshape:
        wall = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
        roof, roof_mat, is_mansard = "flat", "roof_slate_de", (h >= 10.0 and area >= 90.0)
    elif "flat" in rshape or "skillion" in rshape or (h >= 19.5 and area > 130.0) or (h <= 5.0) or btype in ("commercial", "retail", "supermarket", "sports_hall", "office", "industrial", "warehouse", "garages", "garage", "roof"):
        wall = ["plaster_grey_de", "ConcreteLightDE", "plaster_warm_de", "plaster_cream_de"][idx % 4]
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 3 != 0 else "concrete_conc"
    elif "hip" in rshape or "pyramidal" in rshape or "side_hipped" in rshape:
        w2 = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "gray" in rcol) else "roof_clay_de"
        roof, roof_mat = "hip", (w2 if idx % 4 else "roof_clay_de")
    else:
        # Cycle 3: broader wall palette + slate roofs on ~35% of residential blocks
        wall = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        if bld.get("building_colour") == "maroon":
            wall = "brick_red_de"
        roof = "gable" if idx % 5 != 0 else "hip"
        roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
        if h >= 17.0 and idx % 4 == 0:
            roof_mat = "roof_slate_de"

    # tiers: 1 tiny (<45), 2 small (<110), 3 medium (<260), 4 large (>=260 or named)
    if named_text and area >= 80:
        tier = 4
    elif area < 45:
        tier = 1
    elif area < 110:
        tier = 2
    elif area < 280:
        tier = 3
    else:
        tier = 4
    if btype in ("garages", "garage", "shed", "roof") or area < 30:
        tier = min(tier, 1)
    trim_mat = "SandstoneBuffDE" if wall in ("brick_red_de", "plaster_warm_de", "PlasterOchreDE", "plaster_cream_de") else "StoneCorniceLightDE"
    if wall in ("ConcreteLightDE", "plaster_grey_de"):
        trim_mat = "ConcreteLightDE" if idx % 2 else "StoneCorniceLightDE"
    return {
        "name": name, "shop": npc, "osm_shop": osm_npc, "btype": btype, "wall": wall, "roof": roof, "roof_mat": roof_mat,
        "is_mansard": is_mansard, "institutional": institutional, "tier": tier,
        "named_text": named_text, "sign_bg": sign_bg, "trim_mat": trim_mat,
    }


def _estimate_building_cost(bld, rects, meta):
    """Rough vertex estimate used only for strip balancing & dynamic budget governor."""
    tier = meta["tier"]
    fl_cap = {1: 1, 2: 2, 3: 5, 4: 7}[tier]
    h = float(bld.get("height_m") or 10.0)
    roof_allow = 0.55 if (meta["roof"] == "flat" or meta["is_mansard"]) else 2.7
    wall_h = max(3.0, h - roof_allow)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    nf = min(floors, fl_cap)
    v = 160 * len(rects)
    for ri, r in enumerate(rects):
        Ls = [math.hypot(r[(i + 1) % 4][0] - r[i][0], r[(i + 1) % 4][1] - r[i][1]) for i in range(4)]
        L0, L1 = Ls[0], Ls[1]
        if L0 < L1:
            L0, L1 = L1, L0
        if L0 >= 3.5:
            cap = {1: 2, 2: 2, 3: 3, 4: 5}[tier]
            b0 = max(1, min(cap, int(round(max(1.0, L0 - 1.8) / 4.6))))
            v += b0 * nf * (20 if tier >= 3 else 8)
            if tier >= 3:
                v += b0 * nf * 4
        if L1 >= 3.5:
            cap = {1: 1, 2: 1, 3: 2, 4: 3}[tier]
            for _ in range(2):
                b1 = max(1, min(cap, int(round(max(1.0, L1 - 1.8) / 5.8))))
                v += b1 * nf * 8
        if tier >= 3 and ri == 0:
            v += 60
    v += {1: 0, 2: 22, 3: 70, 4: 120}[tier]
    return v


def emit_kirchweg_entrance(scene, bh, fr, sign_key=None):
    """Cycle 11: Kirchweg-facing Diakonissenhaus south-wing entrance: terrain-hugging granite
    landing pad, glazed twin-leaf portal with side lights + transom, steel-posts entrance canopy
    with diagonal tie rods, recessed soffit lights and illuminated fascia sign."""
    L = fr["L"]
    if L < 16.0:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    uc = L * 0.5 - 0.95
    lw = 2.50
    ld = 2.25
    u0, u1 = uc - lw, uc + lw
    cs = [P(u0, 0.0, 0.0), P(u1, 0.0, 0.0), P(u1, 0.0, ld), P(u0, 0.0, ld)]
    if any(scene.fsb.has_asphalt(q[0], q[2]) or scene.fsb.has_asphalt_pad(q[0], q[2], pad=0.08) for q in cs):
        return False
    gs = [float(scene.ground_y(q[0], q[2])) for q in cs]
    y_land = max(gs) + 0.10
    pts_top = [P(u0, y_land, 0.0), P(u1, y_land, 0.0), P(u1, y_land, ld), P(u0, y_land, ld)]
    add_quad_world(scene, pts_top[0], pts_top[1], pts_top[2], pts_top[3], "ForecourtGraniteDE",
                   uv_scale=1.8, expected_n=(0, 1, 0))
    ens = ((-nx, 0.0, -nz), (ux, 0.0, uz), (nx, 0.0, nz), (-ux, 0.0, -uz))
    for i_ in range(4):
        a_ = pts_top[i_]; b_ = pts_top[(i_ + 1) % 4]
        ga_ = min(y_land - 0.03, float(scene.ground_y(a_[0], a_[2])) - 0.34)
        gb_ = min(y_land - 0.03, float(scene.ground_y(b_[0], b_[2])) - 0.34)
        if y_land - min(ga_, gb_) < 0.05:
            continue
        add_quad_world(scene, (a_[0], ga_, a_[2]), (b_[0], gb_, b_[2]), (b_[0], y_land, b_[2]), (a_[0], y_land, a_[2]),
                       "ForecourtGraniteDE", uv_scale=1.2, expected_n=ens[i_])

    def _face(uu0, uu1, yy0, yy1, dd, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        add_sign_quad(scene, P(uu0, yy0, dd), P(uu1, yy0, dd), P(uu1, yy1, dd), P(uu0, yy1, dd), mat,
                      expected_n=(nx, 0, nz), u0=uv[0], v0=uv[1], u1=uv[2], v1=uv[3])

    y_fl = y_land
    dh = 2.42
    du = 1.02
    # portal surround (stone lintel band + dark metal frame)
    _face(uc - du - 0.62, uc + du + 0.62, y_fl + dh + 0.46, y_fl + dh + 0.64, 0.074, "concrete_conc")
    _face(uc - du - 0.14, uc + du + 0.14, y_fl - 0.02, y_fl + dh + 0.46, 0.058, "DarkMetalFrameDE")
    # side lights
    for (a0, a1) in ((uc - du - 0.50, uc - du - 0.16), (uc + du + 0.16, uc + du + 0.50)):
        _face(a0, a1, y_fl + 0.04, y_fl + dh + 0.40, 0.068, "HospitalGlassDE")
    # twin glazed door leaves with kickplates, mid rails + push bars
    for sgn_l in (-1.0, 1.0):
        a0, a1 = (uc - du, uc - 0.045) if sgn_l < 0 else (uc + 0.045, uc + du)
        _face(a0, a1, y_fl + 0.04, y_fl + dh, 0.070, "HospitalGlassDE")
        _face(a0, a1, y_fl + 0.04, y_fl + 0.30, 0.076, "DarkMetalFrameDE")
        _face(a0, a1, y_fl + 1.02, y_fl + 1.10, 0.080, "GalvSteelDE")
        _face(a0, a1, y_fl + 1.14, y_fl + 1.20, 0.074, "DarkMetalFrameDE")
    _face(uc - 0.045, uc + 0.045, y_fl + 0.02, y_fl + dh, 0.082, "DarkMetalFrameDE")
    _face(uc - du - 0.12, uc + du + 0.12, y_fl + dh + 0.06, y_fl + dh + 0.40, 0.068, "HospitalGlassDE")

    # cantilevered steel entrance canopy on two front posts
    cw_half = 3.45
    cu0, cu1 = uc - cw_half, uc + cw_half
    d_proj = 2.35
    y_soff = y_fl + 3.10
    y_top = y_soff + 0.12
    add_quad_world(scene, P(cu0, y_top, 0.0), P(cu1, y_top, 0.0), P(cu1, y_top, d_proj), P(cu0, y_top, d_proj),
                   "HospitalCanopyDE", uv_scale=1.4, expected_n=(0, 1, 0))
    add_quad_world(scene, P(cu0, y_soff, 0.0), P(cu1, y_soff, 0.0), P(cu1, y_soff, d_proj), P(cu0, y_soff, d_proj),
                   "HospitalCanopyDE", uv_scale=1.4, expected_n=(0, -1, 0))
    add_quad_world(scene, P(cu0, y_top, d_proj), P(cu1, y_top, d_proj), P(cu1, y_soff - 0.04, d_proj), P(cu0, y_soff - 0.04, d_proj),
                   "HospitalCanopyDE", uv_scale=1.4, expected_n=(nx, 0, nz))
    add_quad_world(scene, P(cu0, y_top, 0.0), P(cu0, y_top, d_proj), P(cu0, y_soff - 0.04, d_proj), P(cu0, y_soff - 0.04, 0.0),
                   "HospitalCanopyDE", uv_scale=1.4, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, P(cu1, y_top, 0.0), P(cu1, y_top, d_proj), P(cu1, y_soff - 0.04, d_proj), P(cu1, y_soff - 0.04, 0.0),
                   "HospitalCanopyDE", uv_scale=1.4, expected_n=(ux, 0, uz))
    # recessed downlight plates under soffit
    for du_ in (-1.9, 0.0, 1.9):
        add_quad_world(scene, P(uc + du_ - 0.18, y_soff - 0.008, 1.55), P(uc + du_ + 0.18, y_soff - 0.008, 1.55),
                       P(uc + du_ + 0.18, y_soff - 0.008, 1.91), P(uc + du_ - 0.18, y_soff - 0.008, 1.91),
                       "LampLightDE", uv_scale=0.6, expected_n=(0, -1, 0))
    # front steel posts + diagonal tie rods anchored to the wall
    for tu_ in (cu0 + 0.35, cu1 - 0.35):
        p_g = P(tu_, 0.0, 2.15)
        gy_ = float(scene.ground_y(p_g[0], p_g[2]))
        yb_ = gy_ - 0.45
        px_, _, pz_ = P(tu_, 0.0, 2.15)
        add_bar_lite(scene, px_, 0.5 * (yb_ + y_top - 0.01), pz_, 0.0, 0.085, 0.085, (y_top - 0.01) - yb_, "SteelMastDarkDE")
        pa = P(tu_, y_soff - 0.02, 2.10); pb = P(tu_, y_top + 0.86, 0.06)
        q0 = (pa[0] - ux * 0.022, pa[1], pa[2] - uz * 0.022)
        q1 = (pa[0] + ux * 0.022, pa[1], pa[2] + uz * 0.022)
        q2 = (pb[0] + ux * 0.022, pb[1], pb[2] + uz * 0.022)
        q3 = (pb[0] - ux * 0.022, pb[1], pb[2] - uz * 0.022)
        add_quad_world(scene, q0, q1, q2, q3, "GalvSteelDE", uv_scale=1.0, expected_n=(-ux, 0, -uz))
        add_quad_world(scene, q0, q1, q2, q3, "GalvSteelDE", uv_scale=1.0, expected_n=(ux, 0, uz))
    if sign_key:
        sx_, sy_, sz_ = P(uc, y_top + 0.44, d_proj + 0.09)
        add_fascia_sign(scene, sx_, sy_, sz_, nx, nz, min(5.4, cw_half * 1.6), 0.72, sign_key, depth=0.16)
    return True


def build_wing(scene, bld, meta, rect, idx, w_i, n_wings, strip_id, strip_rect, main_rect_flag, rng):
    """Build one decomposed rectangular wing with detailed facades and roofscape."""
    corners = shrink_rect_clear(scene, rect, strip_rect, pad=0.26, min_area=12.0)
    if corners is None:
        return None
    tier = meta["tier"]
    if not main_rect_flag:
        tier = min(tier, 2)
    nverts_now = len(scene.mesh.verts)
    # Cycle 4: vertex governor thresholds raised now that walls/windows/fascia are lighter, so the
    # lowest tiers are reached later (better detail at the east end of each strip).
    if nverts_now > 45500:
        tier = 1
    elif nverts_now > 39000:
        tier = min(tier, 2)
    elif nverts_now > 33000:
        tier = min(tier, 3)
    h_total = max(4.2, float(bld.get("height_m") or 10.0))
    # low garages/annex roofs
    roof = meta["roof"]
    roof_mat = meta["roof_mat"]
    is_mansard = meta["is_mansard"] and main_rect_flag
    if meta["is_mansard"] and not main_rect_flag:
        roof, roof_mat = "flat", "roof_slate_de"
    # thin decomposed wings look wrong with steep gables -> flat roofs
    wing_short = min(
        math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]),
        math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1]),
    )
    if wing_short < 3.4 and roof in ("gable", "hip"):
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 2 else "concrete_conc"
    if roof in ("gable", "hip"):
        roof_allow = 2.65
    else:
        roof_allow = 0.55
    if is_mansard:
        roof_allow = 3.35
        roof = "flat"  # wall shell then custom mansard roof
    wall_h = max(3.0, h_total - roof_allow)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.72, min(3.85, wall_h / floors))
    bh = scene.add_building(
        footprint_xz=corners,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=meta["wall"],
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{strip_id}_b{idx:03d}_w{w_i}",
    )
    n_edges = len(corners)
    edge_lens = [(i, bh.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    third_edge = edge_lens[2][0] if len(edge_lens) > 2 else main_edge
    L_main = edge_lens[0][1]
    fr_main = bh.faces[str(main_edge)]
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    trim_mat = meta["trim_mat"]
    btype = meta["btype"]
    institutional = meta["institutional"]
    # Cycle 3: pick the street-facing edge as shopfront face for OSM shops / Allee retail
    shop_edge = main_edge
    shop_fr = fr_main
    alley_fr = bh.faces[str(second_edge)]

    # ---- 1. Primary facade windows (rich) + shopfront / garage / door ----
    has_shop = False
    shop_done = False
    if main_rect_flag and not institutional and floors >= 2:
        osm_shop = meta["osm_shop"]
        c_x = float(bld.get("cx") or 0.0)
        c_z = float(bld.get("cz") or 0.0)
        target = None
        _side_shop = (bld.get("_side_shop") or "")
        if osm_shop and bld.get("_osm_shop_wx") is not None:
            target = (float(bld["_osm_shop_wx"]), float(bld["_osm_shop_wz"]))
        elif _side_shop and bld.get("_side_shop_t") is not None:
            # Cycle 5: aim the fallback shopfront at its side street centreline
            target = (float(bld["_side_shop_t"][0]), float(bld["_side_shop_t"][1]))
        elif bool(bld.get("_near_allee")) and btype in ("commercial", "retail", "mixed", "apartments") and tier >= 3:
            # aim at the Allee line z = _allee_z(c_x)
            target = (c_x, _allee_z(c_x))
        if target is not None:
            # choose the face whose centre is closest to target point
            best_f = None
            for ei in range(n_edges):
                fr_e = bh.faces[str(ei)]
                if fr_e["L"] < 5.0:
                    continue
                if ei == (main_edge + 2) % n_edges and n_edges == 4:
                    continue  # never back face
                fcx = fr_e["p0"][0] + fr_e["ux"] * fr_e["L"] * 0.5 + fr_e["nx"] * 2.0
                fcz = fr_e["p0"][1] + fr_e["uz"] * fr_e["L"] * 0.5 + fr_e["nz"] * 2.0
                d_t = math.hypot(fcx - target[0], fcz - target[1])
                if best_f is None or d_t < best_f[0]:
                    best_f = (d_t, ei, fr_e)
            if best_f is not None:
                shop_edge, shop_fr = best_f[1], best_f[2]
        sn = osm_shop or _side_shop
        if not sn and bool(bld.get("_near_allee")) and btype in ("commercial", "retail", "mixed", "apartments") and tier >= 3 and idx % 3 != 1:
            sn = SHOP_NAMES[(idx * 5 + 2) % len(SHOP_NAMES)]
        if sn and not osm_shop and _side_shop and target is None:
            bld["_near_allee"] = True
        if sn and shop_fr["L"] < 5.0 and fr_main["L"] >= 5.0:
            shop_edge, shop_fr = main_edge, fr_main
        if sn and shop_fr["L"] >= 5.0:
            skey = shop_sign_key(scene, sn, palette_idx=idx)
            aw_name = None
            if osm_shop:
                # deterministic awning colour from name hash
                hh_ = sum(ord(ch) for ch in osm_shop) % len(AWNING_PALETTE)
                aw_name = AWNING_PALETTE[hh_][0]
            has_shop = emit_shopfront(scene, shop_fr, bh.plinth_top_y, floors, floor_h, skey,
                                      min(3.35, floor_h * 1.06), idx + w_i * 3, frame_mat=frame_mat, aw_mat=aw_name)
            shop_done = has_shop
            if has_shop:
                scene._shop_cnt = getattr(scene, "_shop_cnt", 0) + 1
                if _side_shop and not osm_shop:
                    scene._side_shop_cnt = getattr(scene, "_side_shop_cnt", 0) + 1
    # primary windows (Cycle 4 vertex trim: fewer redundant bays/rows so all strips fit 512px textures)
    nf_cap = {1: 1, 2: 2, 3: 3, 4: 5}[tier]
    nf = min(floors, nf_cap)
    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        is_main = (ei == main_edge)
        if L < 3.2:
            continue
        if is_main:
            tier_bays = {1: 1, 2: 2, 3: 3, 4: 4}[tier]
            if has_shop and L >= 11.0:
                tier_bays = max(tier_bays, min(5, int(round(L / 4.2))))
            margin = max(0.55, min(0.95, L * 0.085))
            usable = max(0.8, L - 2.0 * margin)
            nb = max(1, min(tier_bays, int(round(usable / 4.6))))
            bay_w = usable / nb
            ww = min(1.56, bay_w * 0.54)
            ww = max(0.72, ww)
            wh = min(1.55, floor_h - 1.06)
            if wh < 0.72:
                continue
            for fl in range(nf):
                if has_shop and fl == 0:
                    continue
                fl_y0 = bh.plinth_top_y + fl * floor_h
                wy0 = fl_y0 + 0.86
                if wy0 + wh > bh.eave_y - 0.25:
                    wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.25 - wh)
                if wy0 < bh.plinth_top_y + 0.2:
                    wy0 = bh.plinth_top_y + 0.2
                for b in range(nb):
                    uc = margin + (b + 0.5) * bay_w
                    if tier >= 4:
                        style = "raffstore" if ((idx + b) % 5 == 0) else "casement"
                        emit_rich_window(scene, fr, uc, wy0, ww, wh, frame_mat, trim_mat, style=style)
                    else:
                        emit_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat, blind=((idx + b) % 7 == 0))
                        if tier == 3 and b == 0 and idx % 2 == 1:
                            # Cycle 12: odd-index tier-3 facades keep the first-bay lintel (even get pilasters)
                            _face_quad(scene, fr, uc - ww * 0.5 - 0.10, uc + ww * 0.5 + 0.10,
                                       wy0 + wh + 0.07, wy0 + wh + 0.19, 0.062, trim_mat)
            # pilasters/stringcourses/cornice on primary
            if tier >= 3 and L >= 5.0:
                if tier >= 4 or idx % 2 == 0:   # Cycle 12: tier-3 pilasters on even idx only (s2 headroom)
                    emit_pilasters(scene, fr, bh.plinth_top_y + 0.15, bh.eave_y - 0.2, trim_mat)
                emit_trim_band(scene, fr, bh.eave_y - 0.06, bh.eave_y + 0.17, 0.16, trim_mat)
                n_str = 1 if tier == 4 else 0   # Cycle 8: single stringcourse on tier-4 (headroom)
                for si in range(1, n_str + 1):
                    if si < floors:
                        ys = bh.plinth_top_y + si * floor_h
                        emit_trim_band(scene, fr, ys - 0.08, ys + 0.08, 0.085, trim_mat)
                # Cycle 4: balconies now lead over generic quoins along the Allee corridor
                if tier >= 4 and floors >= 3 and L >= 7.0 and (idx + w_i) % 4 == 0 and not bool(bld.get("_near_allee")):
                    emit_quoin_blocks(scene, fr, bh.plinth_top_y + 0.10, bh.eave_y - 0.22, trim_mat)
                # ornate window surrounds + keystones on tier 4 buildings (first + last bay, corner floors)
                if tier >= 4 and (idx % 3 == 0):
                    for fl in range(nf):
                        if has_shop and fl == 0:
                            continue
                        fl_y0 = bh.plinth_top_y + fl * floor_h
                        wy0 = fl_y0 + 0.86
                        if wy0 + wh > bh.eave_y - 0.25:
                            wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.25 - wh)
                        for b in ((0,) if nb < 3 else (0, nb - 1)):
                            uc = margin + (b + 0.5) * bay_w
                            emit_window_surround(scene, fr, uc, wy0, ww, wh, trim_mat)
        else:
            # secondary/back facades: Cycle 4 trimmed density (tier 2-3 -> 1 bay, max 3 rows)
            tier_bays = {1: 1, 2: 1, 3: 1, 4: 2}[tier]
            margin = max(0.6, min(1.0, L * 0.10))
            usable = max(0.8, L - 2.0 * margin)
            nb = max(1, min(tier_bays, int(round(usable / 5.6))))
            is_back = (ei == (main_edge + 2) % n_edges)
            if is_back:
                if tier <= 2:
                    continue   # Cycle 10: courtyard back faces only on tier>=3 (reclaims s2 verts)
                nb = 1
            bay_w = usable / nb
            ww = max(0.68, min(1.32, bay_w * 0.50))
            wh = min(1.42, floor_h - 1.12)
            if wh < 0.68:
                continue
            style_blind = ((idx + ei) % 8 == 0)
            nf_sec = 2 if is_back else min(nf, 3)   # Cycle 12: tier-3 courtyard back faces capped at 2 rows (s2 headroom)
            for fl in range(nf_sec):
                fl_y0 = bh.plinth_top_y + fl * floor_h
                wy0 = fl_y0 + 0.95
                if wy0 + wh > bh.eave_y - 0.30:
                    wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.30 - wh)
                for b in range(nb):
                    uc = margin + (b + 0.5) * bay_w
                    # skip ground-floor windows that would duplicate the shopfront glazing
                    if has_shop and ei == shop_edge and fl == 0:
                        continue
                    emit_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat, blind=(style_blind and fl > 0 and b == 0))
            # Cycle 8: secondary-facade eave trim restricted to tier-4 buildings (reclaims verts/headroom on s2)
            if tier >= 4 and L >= 6.0:
                emit_trim_band(scene, fr, bh.eave_y - 0.06, bh.eave_y + 0.15, 0.13, trim_mat)

    # ---- 2. Doors / garage doors ----
    if main_rect_flag:
        door_ei = second_edge
        if shop_done and shop_edge == second_edge and n_edges >= 4:
            door_ei = third_edge
        fr_d = bh.faces[str(door_ei)]
        Ld = fr_d["L"]
        if btype in ("garages", "garage") and Ld >= 2.8:
            emit_garage_door(scene, fr_d, Ld * 0.5, bh.plinth_top_y + 0.02, width=min(2.8, Ld * 0.62))
        elif not shop_done and Ld >= 4.0 and (tier >= 2 or idx % 2 == 0):
            emit_door(scene, fr_d, Ld * 0.5, bh.plinth_top_y + 0.03, frame_mat="DarkMetalFrameDE")
        elif shop_done and Ld >= 4.2 and tier >= 3:
            emit_door(scene, fr_d, Ld * 0.5, bh.plinth_top_y + 0.03, frame_mat="DarkMetalFrameDE")

    # ---- 2b. Cycle 4 wrought-iron balcony stacks on ALL Allee-facing blocks (any roof type) ----
    # Pick the facade whose outward normal best points toward the Allee so balconies face the boulevard.
    near_corr = bool(bld.get("_near_allee")) or abs(float(bld.get("cz") or 0.0) + 6650.0) < 26.0
    if main_rect_flag and not institutional and tier >= 3 and floors >= 2 and near_corr and len(scene.mesh.verts) < 43000:
        c_x = float(bld.get("cx") or 0.0)
        c_z = float(bld.get("cz") or 0.0)
        az = _allee_z(c_x)
        tdx, tdz = 0.0, (az - c_z)
        tl = math.hypot(tdx, tdz) or 1.0
        tdx, tdz = tdx / tl, tdz / tl
        bal_fr = fr_main
        bal_ei = main_edge
        best_dot = -1e9
        for ei in range(n_edges):
            fr_e = bh.faces[str(ei)]
            if fr_e["L"] < 6.4:
                continue
            if ei == (main_edge + 2) % n_edges and n_edges == 4:
                continue  # never the rear face
            dot = fr_e["nx"] * tdx + fr_e["nz"] * tdz
            if dot > best_dot:
                best_dot = dot
                bal_fr = fr_e
                bal_ei = ei
        L_bal = bal_fr["L"]
        if best_dot > 0.25 and L_bal >= 6.4:
            b_uc = L_bal * (0.30 if idx % 2 == 0 else 0.70)
            for fl in range(1, min(floors, 4)):
                emit_balcony_light(scene, bal_fr, b_uc, bh.plinth_top_y + fl * floor_h, width=2.45, depth=1.02)

    # ---- 3. Roofscape ----
    if tier >= 2 or (roof in ("gable", "hip") and tier >= 1 and rng.random() < 0.25):
        add_roofscape(scene, bh, idx + w_i * 7, rng, tier, roof, is_mansard=is_mansard)

    # ---- 4. Institutional signage & entrance canopy on the largest wing ----
    if main_rect_flag and meta["named_text"]:
        sign_key = _sign_key(scene, "SignKS030_" + meta["named_text"].replace(" ", "_")[:24],
                             meta["named_text"], meta["sign_bg"], (248, 250, 252))
        if L_main >= 5.5:
            fr = fr_main
            L = fr["L"]
            wy_s = min(bh.eave_y - 1.05, bh.plinth_top_y + max(3.75, min(floor_h, 3.4) + 0.55))
            wx_s = fr["p0"][0] + fr["ux"] * (L * 0.5) + fr["nx"] * 0.16
            wz_s = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.16
            add_fascia_sign(scene, wx_s, wy_s, wz_s, fr["nx"], fr["nz"],
                            min(L * 0.58, 9.5 if len(meta["named_text"]) >= 16 else 7.2), 0.88, sign_key, depth=0.17)
        if institutional and tier == 4 and L_main >= 7.5 and any(k in meta["name"] for k in (
                "Schule", "Hupfeldschule", "Kolbe", "Gemeindezentrum", "Salem", "Bethesda", "Herzzentrum", "Pflegedienst", "Kindergarten")):
            if len(scene.mesh.verts) < 38000:
                emit_entrance_canopy(scene, fr_main, 7.8, sign_key=sign_key)
    # ---- 4b. Cycle 11: Diakonissenhaus south wing (r3) Kirchweg-facing entrance canopy ----
    if w_i == 3 and meta["named_text"] == "DIAKONISSENHAUS" and 20.0 <= L_main <= 34.0 and fr_main["nz"] > 0.85:
        sk_k = _sign_key(scene, "SignKS030_" + meta["named_text"].replace(" ", "_")[:24],
                         meta["named_text"], meta["sign_bg"], (248, 250, 252))
        emit_kirchweg_entrance(scene, bh, fr_main, sign_key=sk_k)
    return bh


REST_MARKER = None


def build_building(scene, bld, idx, strip_id, strip_rect, rng):
    meta = classify_building(bld, idx)
    poly = bld.get("poly_clean") or _clean_poly(bld["polygon_world"])
    rects = decompose_footprint(poly, max_wings=10)
    if not rects:
        return 0
    # sort rects largest first so main wing gets shop/sign/canopy and best detail
    rects = sorted(rects, key=lambda r: -poly_area(r))
    built = 0
    for wi, r in enumerate(rects):
        if built >= 1 and meta["tier"] == 1 and len(rects) > 1:
            pass
        bh = build_wing(scene, bld, meta, r, idx, wi, len(rects), strip_id, strip_rect, wi == 0, rng)
        if bh is not None:
            built += 1
    return built


# ==============================================================================
# Bespoke Hero: Mutterhauskirche (Haeseler 1962 tent-roof church) + campanile
# ==============================================================================
def add_mutterhauskirche(scene, bld):
    """Bespoke Mutterhauskirche: cruciform steep slate tent roof pulled down to the ground at
    all 4 corners, 4 triangular Glasbetonwaben stained-glass gables with concrete grid frames,
    massive hillside concrete base + buttress fins, plus freestanding 1983 campanile & stele."""
    C = (4178.9, -6896.65)
    a = math.radians(3.8)
    ex = (math.cos(a), math.sin(a))
    ez = (-math.sin(a), math.cos(a))

    def wp(u, v, y):
        return (C[0] + ex[0] * u + ez[0] * v, y, C[1] + ex[1] * u + ez[1] * v)

    fsb = scene.fsb
    # sample ground at corners & center of tent footprint
    R_arm = 9.30
    Rc = 9.55
    W_half = 4.15
    gsamp = []
    for u in (-9.4, 0.0, 9.4):
        for v in (-9.4, 0.0, 9.4):
            p = wp(u, v, 0.0)
            gsamp.append(float(scene.ground_y(p[0], p[2])))
    gmin = min(gsamp)
    gmax = max(gsamp)
    floor_y = gmax + 0.62
    y_base = gmin - 1.6
    Hg = floor_y + 8.65      # gable apex
    Hc = floor_y + 10.75     # central apex
    slate = "roof_slate_de"
    honey = scene._honey
    gable_dirs = [
        ("E", (1.0, 0.0), (ex[0], 0.0, ex[1])),
        ("S", (0.0, 1.0), (ez[0], 0.0, ez[1])),
        ("W", (-1.0, 0.0), (-ex[0], 0.0, -ex[1])),
        ("N", (0.0, -1.0), (-ez[0], 0.0, -ez[1])),
    ]

    def gable_pt(dname, s, y, out=0.0):
        if dname == "E":
            u, v = R_arm, s
        elif dname == "W":
            u, v = -R_arm, s
        elif dname == "S":
            u, v = s, R_arm
        else:
            u, v = s, -R_arm
        # offset outward along normal (world dir)
        nmap = {"E": (ex[0], ex[1]), "W": (-ex[0], -ex[1]), "S": (ez[0], ez[1]), "N": (-ez[0], -ez[1])}
        nn = nmap[dname]
        return (C[0] + ex[0] * u + ez[0] * v + nn[0] * out, y, C[1] + ex[1] * u + ez[1] * v + nn[1] * out)

    # ---- 1. Gable walls (glass honeycomb triangles) + concrete masonry plinths + grid frames ----
    GABLE_UV = {
        "E": [(0.00, 0.00), (0.56, 0.00), (0.28, 0.86)],
        "S": [(0.10, 0.16), (0.96, 0.04), (0.50, 0.98)],
        "W": [(0.42, 0.10), (0.99, 0.94), (0.68, 0.06)],
        "N": [(0.02, 0.12), (0.74, 0.02), (0.38, 0.94)],
    }
    for dname, dloc, nrm in gable_dirs:
        # triangle glass-concrete honeycomb (distinct atlas window per gable -> varied cell colours)
        pL = gable_pt(dname, -W_half, floor_y, 0.02)
        pR = gable_pt(dname, W_half, floor_y, 0.02)
        pA = gable_pt(dname, 0.0, Hg, 0.02)
        add_tri_uv(scene, pL, pR, pA, honey, GABLE_UV[dname], expected_n=nrm)
        # concrete raking/top frame + base sill + center mullion + transoms
        add_quad_world(scene, gable_pt(dname, -W_half - 0.05, floor_y - 0.10, 0.12),
                       gable_pt(dname, W_half + 0.05, floor_y - 0.10, 0.12),
                       gable_pt(dname, W_half + 0.05, floor_y + 0.26, 0.12),
                       gable_pt(dname, -W_half - 0.05, floor_y + 0.26, 0.12),
                       "concrete_conc", uv_scale=2.5, expected_n=nrm)
        # raking edge beams (two strips along triangle sides)
        for sgn in (-1.0, 1.0):
            # strip from base corner to apex offset inward slightly
            bx0 = sgn * (W_half + 0.06)
            bx1 = sgn * (W_half - 0.34)
            tx0 = sgn * 0.05
            tx1 = sgn * -0.06
            add_quad_world(scene, gable_pt(dname, bx0, floor_y + 0.2, 0.12),
                           gable_pt(dname, bx1, floor_y + 0.2, 0.12),
                           gable_pt(dname, tx1, Hg - 0.05, 0.12),
                           gable_pt(dname, tx0, Hg - 0.05, 0.12),
                           "concrete_conc", uv_scale=2.5, expected_n=nrm)
        # center vertical concrete mullion
        add_quad_world(scene, gable_pt(dname, -0.09, floor_y + 0.2, 0.14),
                       gable_pt(dname, 0.09, floor_y + 0.2, 0.14),
                       gable_pt(dname, 0.07, Hg - 0.08, 0.14),
                       gable_pt(dname, -0.07, Hg - 0.08, 0.14),
                       "concrete_conc", uv_scale=2.5, expected_n=nrm)
        # horizontal transoms
        for tt in (0.28, 0.52, 0.76):
            yy = floor_y + 0.25 + (Hg - floor_y - 0.32) * tt
            hw = W_half * (1.0 - tt) - 0.16
            if hw > 0.35:
                add_quad_world(scene, gable_pt(dname, -hw, yy - 0.055, 0.14),
                               gable_pt(dname, hw, yy - 0.055, 0.14),
                               gable_pt(dname, hw, yy + 0.055, 0.14),
                               gable_pt(dname, -hw, yy + 0.055, 0.14),
                               "concrete_conc", uv_scale=2.5, expected_n=nrm)
        # lower masonry base wall below floor_y down to terrain / buried
        gc = float(scene.ground_y(*((gable_pt(dname, 0.0, 0.0, 0.0)[0], gable_pt(dname, 0.0, 0.0, 0.0)[2]))))
        gl = float(scene.ground_y(*((gable_pt(dname, -W_half, 0.0, 0.0)[0], gable_pt(dname, -W_half, 0.0, 0.0)[2]))))
        gr = float(scene.ground_y(*((gable_pt(dname, W_half, 0.0, 0.0)[0], gable_pt(dname, W_half, 0.0, 0.0)[2]))))
        yb_l = min(y_base, gl - 0.4)
        yb_r = min(y_base, gr - 0.4)
        # lower wall as 2 quads (follows slope reasonably; bottom buried)
        pBL = gable_pt(dname, -W_half - 0.05, yb_l, 0.0)
        pBR = gable_pt(dname, W_half + 0.05, yb_r, 0.0)
        pTL = gable_pt(dname, -W_half - 0.05, floor_y, 0.0)
        pTR = gable_pt(dname, W_half + 0.05, floor_y, 0.0)
        add_quad_world(scene, pBL, pBR, pTR, pTL, "concrete_conc", uv_scale=2.6, expected_n=nrm)
        # buttress fins on downhill S and W sides
        if dname in ("S", "W"):
            for s_fin in (-3.0, 0.0, 3.0):
                if dname == "S" and abs(s_fin) < 0.5:
                    continue
                gfin = float(scene.ground_y(*((gable_pt(dname, s_fin, 0.0, 0.0)[0], gable_pt(dname, s_fin, 0.0, 0.0)[2]))))
                y0f = gfin - 0.45
                y1f = floor_y - 0.15
                if y1f - y0f < 0.6:
                    continue
                fw2 = 0.22
                d_out = 0.58
                # front face
                add_quad_world(scene, gable_pt(dname, s_fin - fw2, y0f, d_out),
                               gable_pt(dname, s_fin + fw2, y0f, d_out),
                               gable_pt(dname, s_fin + fw2, y1f, d_out),
                               gable_pt(dname, s_fin - fw2, y1f, d_out),
                               "concrete_conc", uv_scale=2.5, expected_n=nrm)
                # side faces
                for ss, nx_, nz_ in ((-fw2, 1.0 if dname > "M" else -1.0, 0.0),):  # placeholder avoid unused
                    pass
            # south/west gable: simple tall dark portal door in lower wall if enough height
            if gc + 2.7 < floor_y:
                dw, dh = 0.95, 2.45
                dy0 = gc + 0.16
                p0q = gable_pt(dname, -dw, dy0, 0.055)
                p1q = gable_pt(dname, dw, dy0, 0.055)
                p2q = gable_pt(dname, dw, dy0 + dh, 0.055)
                p3q = gable_pt(dname, -dw, dy0 + dh, 0.055)
                add_quad_world(scene, p0q, p1q, p2q, p3q, "DarkDoorDE", uv_scale=1.0, expected_n=nrm)
                # concrete lintel
                add_quad_world(scene, gable_pt(dname, -dw - 0.18, dy0 + dh + 0.04, 0.075),
                               gable_pt(dname, dw + 0.18, dy0 + dh + 0.04, 0.075),
                               gable_pt(dname, dw + 0.18, dy0 + dh + 0.24, 0.075),
                               gable_pt(dname, -dw - 0.18, dy0 + dh + 0.24, 0.075),
                               "concrete_conc", uv_scale=2.0, expected_n=nrm)

    # ---- 2. Steep slate tent roof pulled down to ground at four corners ----
    y_NE = float(scene.ground_y(*((wp(Rc, -Rc, 0.0)[0], wp(Rc, -Rc, 0.0)[2])))) + 0.38
    y_SE = float(scene.ground_y(*((wp(Rc, Rc, 0.0)[0], wp(Rc, Rc, 0.0)[2])))) + 0.38
    y_SW = float(scene.ground_y(*((wp(-Rc, Rc, 0.0)[0], wp(-Rc, Rc, 0.0)[2])))) + 0.38
    y_NW = float(scene.ground_y(*((wp(-Rc, -Rc, 0.0)[0], wp(-Rc, -Rc, 0.0)[2])))) + 0.38
    apexC = wp(0.0, 0.0, Hc)
    apexE = wp(R_arm, 0.0, Hg)
    apexS = wp(0.0, R_arm, Hg)
    apexW = wp(-R_arm, 0.0, Hg)
    apexN = wp(0.0, -R_arm, Hg)
    cNE = wp(Rc, -Rc, y_NE)
    cSE = wp(Rc, Rc, y_SE)
    cSW = wp(-Rc, Rc, y_SW)
    cNW = wp(-Rc, -Rc, y_NW)

    def norm_dir(u, v):
        wx = ex[0] * u + ez[0] * v
        wz = ex[1] * u + ez[1] * v
        l = math.hypot(wx, wz) or 1.0
        return (wx / l, 0.72, wz / l)

    quads = [
        (apexE, apexS, cSE, norm_dir(1.0, 1.0)),
        (apexS, apexW, cSW, norm_dir(-1.0, 1.0)),
        (apexW, apexN, cNW, norm_dir(-1.0, -1.0)),
        (apexN, apexE, cNE, norm_dir(1.0, -1.0)),
    ]
    for pE, pS, cK, nrm in quads:
        # two triangles sharing center->corner valley
        add_tri_world(scene, apexC, pE, cK, slate, uv_scale=2.4, expected_n=(nrm[0] + 0.2 * nrm[2], 1.0, nrm[2] - 0.2 * nrm[0]))
        add_tri_world(scene, apexC, cK, pS, slate, uv_scale=2.4, expected_n=(nrm[0], 1.0, nrm[2]))

    # dark slate ridge/valley ribs (center apex -> 4 gable apexes & 4 corners)
    def rib(pA, pB):
        dx, dz = pB[0] - pA[0], pB[2] - pA[2]
        L = math.hypot(dx, dz) or 1.0
        px, pz = -dz / L * 0.085, dx / L * 0.085
        a1 = (pA[0] + px, pA[1] + 0.055, pA[2] + pz)
        a2 = (pA[0] - px, pA[1] + 0.055, pA[2] - pz)
        b1 = (pB[0] + px, pB[1] + 0.055, pB[2] + pz)
        b2 = (pB[0] - px, pB[1] + 0.055, pB[2] - pz)
        add_quad_world(scene, a1, a2, b2, b1, "plinth_dark_de", uv_scale=1.0, expected_n=(0, 1, 0))

    for pk in (apexE, apexS, apexW, apexN, cNE, cSE, cSW, cNW):
        rib(apexC, pk)

    # concrete corner footings at ground-pulled corners
    for cc in (cNE, cSE, cSW, cNW):
        gy = cc[1] - 0.38
        add_world_box(scene, cc[0] - 0.55, gy - 0.5, cc[2] - 0.55, cc[0] + 0.55, gy + 0.52, cc[2] + 0.55, "concrete_conc")
        # slate fin cap
        add_oriented_box(scene, cc[0], cc[2], math.degrees(a), -0.50, 0.50, gy + 0.50, gy + 0.70,
                         -0.50, 0.50, "plinth_dark_de")

    # gable apex bronze cross on S gable (subtle)
    add_oriented_bar(scene, apexS[0], apexS[1] + 0.85, apexS[2], a, 0.07, 0.07, 1.55, "BrassAccentDE")
    add_oriented_bar(scene, apexS[0], apexS[1] + 1.05, apexS[2], a + math.pi * 0.5, 0.70, 0.07, 0.08, "BrassAccentDE")

    # ---- 3. 1983 freestanding campanile bell tower (vertical tent-form echo) ----
    tx, tz = 4164.85, -6893.6
    tg = float(scene.ground_y(tx, tz))
    if fsb.has_asphalt(tx, tz) or fsb.has_asphalt_pad(tx, tz, pad=0.1):
        tx, tz = 4165.4, -6902.0
        tg = float(scene.ground_y(tx, tz))
    tyaw = math.degrees(a)
    t_hw = 1.45
    shaft_top = tg + 11.4
    belfry_top = tg + 14.6
    apex_y = tg + 24.0
    add_oriented_box(scene, tx, tz, tyaw, -t_hw, t_hw, tg - 1.5, shaft_top, -t_hw, t_hw, "ChurchSandstoneDE")
    # concrete base collar
    add_oriented_box(scene, tx, tz, tyaw, -t_hw - 0.18, t_hw + 0.18, tg - 0.4, tg + 0.85,
                     -t_hw - 0.18, t_hw + 0.18, "concrete_conc")
    # slit windows on shaft (S and W faces)
    for side, (dnx, dnz) in (("S", (0.0, 1.0)), ("W", (-1.0, 0.0))):
        # face center offset along yaw frame
        r = math.radians(tyaw)
        cu, su = math.cos(r), math.sin(r)
        # local face normal world: for S (+z local?) use helper around tower
        if side == "S":
            fn = (cu * 0.0 + (-su) * 1.0, su * 0.0 + cu * 1.0)  # v axis (south)
        else:
            fn = (-cu, -su)
        px, pz = tx + fn[0] * (t_hw + 0.025), tz + fn[1] * (t_hw + 0.025)
        txv, tzv = -fn[1], fn[0]
        for wy0, wh in ((tg + 4.8, 2.1), (tg + 8.0, 2.1)):
            u0_, u1_ = -0.22, 0.22
            p0 = (px + txv * u0_, wy0, pz + tzv * u0_)
            p1 = (px + txv * u1_, wy0, pz + tzv * u1_)
            p2 = (px + txv * u1_, wy0 + wh, pz + tzv * u1_)
            p3 = (px + txv * u0_, wy0 + wh, pz + tzv * u0_)
            add_sign_quad(scene, p0, p1, p2, p3, "THA7WindowAtlasDE", expected_n=(fn[0], 0, fn[1]),
                          u0=0.05, v0=0.05, u1=0.45, v1=0.95)
    add_oriented_box(scene, tx, tz, tyaw, -t_hw - 0.26, t_hw + 0.26, shaft_top + 0.08, shaft_top + 0.34,
                     -t_hw - 0.26, t_hw + 0.26, "concrete_conc")
    # compact cap block above belfry roof slab
    add_oriented_box(scene, tx, tz, tyaw, -0.58, 0.58, belfry_top + 0.22, belfry_top + 0.64,
                     -0.58, 0.58, "concrete_conc")
    # corner pilaster ribs on shaft (subtle vertical shadow lines, 4 corners)
    for lu_ in (-t_hw - 0.035, t_hw + 0.035):
        for lv_ in (-t_hw - 0.035, t_hw + 0.035):
            px_ = tx + lu_ * cu + lv_ * (-su)
            pz_ = tz + lu_ * su + lv_ * cu
            add_oriented_box(scene, px_, pz_, tyaw, -0.09, 0.09, tg + 0.85, shaft_top - 0.10,
                             -0.09, 0.09, "ChurchSandstoneDE")
    # belfry: 4 corner posts + deep louver panels + bronze bell + spire ribs
    post = 0.36
    r = math.radians(tyaw)
    cu, su = math.cos(r), math.sin(r)
    for lu in (-t_hw + post * 0.5, t_hw - post * 0.5):
        for lv in (-t_hw + post * 0.5, t_hw - post * 0.5):
            px = tx + lu * cu + lv * (-su)
            pz = tz + lu * su + lv * cu
            add_oriented_box(scene, px, pz, tyaw, -post * 0.5, post * 0.5, shaft_top - 0.05, belfry_top + 0.05,
                             -post * 0.5, post * 0.5, "ChurchSandstoneDE")
    # stringcourse band under belfry
    add_oriented_box(scene, tx, tz, tyaw, -t_hw - 0.10, t_hw + 0.10, shaft_top - 0.18, shaft_top + 0.08,
                     -t_hw - 0.10, t_hw + 0.10, "concrete_conc")
    # louvered dark panels + recessed looks + 8 slats per face (deeper 0.16 m inset)
    for fnm in ("N", "S", "E", "W"):
        if fnm == "S":
            fn = (-su, cu); tc = (cu, su)
        elif fnm == "N":
            fn = (su, -cu); tc = (-cu, -su)
        elif fnm == "E":
            fn = (cu, su); tc = (-su, cu)
        else:
            fn = (-cu, -su); tc = (su, -cu)
        # Cycle 6: deeper recessed louver box (backing at -0.34 m, slats staggered + deep jambs)
        px_d, pz_d = tx + fn[0] * (t_hw - 0.34), tz + fn[1] * (t_hw - 0.34)
        px, pz = tx + fn[0] * (t_hw - 0.22), tz + fn[1] * (t_hw - 0.22)
        w2 = t_hw - post - 0.12
        add_quad_world(scene, (px_d - tc[0] * w2, shaft_top + 0.20, pz_d - tc[1] * w2),
                       (px_d + tc[0] * w2, shaft_top + 0.20, pz_d + tc[1] * w2),
                       (px_d + tc[0] * w2, belfry_top - 0.20, pz_d + tc[1] * w2),
                       (px_d - tc[0] * w2, belfry_top - 0.20, pz_d - tc[1] * w2),
                       "DarkDoorDE", uv_scale=1.5, expected_n=(fn[0], 0, fn[1]))
        # dark jamb return faces from front plane to recessed backing (left & right) + top/bottom
        for sgn_t in (-1.0, 1.0):
            add_quad_world(scene, (px + tc[0] * sgn_t * w2, shaft_top + 0.20, pz + tc[1] * sgn_t * w2),
                           (px_d + tc[0] * sgn_t * w2, shaft_top + 0.20, pz_d + tc[1] * sgn_t * w2),
                           (px_d + tc[0] * sgn_t * w2, belfry_top - 0.20, pz_d + tc[1] * sgn_t * w2),
                           (px + tc[0] * sgn_t * w2, belfry_top - 0.20, pz + tc[1] * sgn_t * w2),
                           "plinth_dark_de", uv_scale=1.0, expected_n=(-sgn_t * tc[0], 0, -sgn_t * tc[1]))
        # 10 staggered slats per face with progressive depth (tilted louver blades)
        for si_ in range(10):
            yy = shaft_top + 0.28 + (belfry_top - shaft_top - 0.56) * (si_ / 9.0)
            so = 0.085 if (si_ % 2 == 0) else 0.035
            sw_ = 0.050 if (si_ % 2 == 0) else 0.042
            add_quad_world(scene, (px + fn[0] * so - tc[0] * w2, yy - sw_, pz + fn[1] * so - tc[1] * w2),
                           (px + fn[0] * so + tc[0] * w2, yy - sw_, pz + fn[1] * so + tc[1] * w2),
                           (px + fn[0] * so + tc[0] * w2, yy + sw_, pz + fn[1] * so + tc[1] * w2),
                           (px + fn[0] * so - tc[0] * w2, yy + sw_, pz + fn[1] * so - tc[1] * w2),
                           "plinth_dark_de", uv_scale=1.0, expected_n=(fn[0], 0, fn[1]))
        # concrete sill & lintel bands framing the louver opening
        for (ya_, yb_) in ((shaft_top + 0.14, shaft_top + 0.28), (belfry_top - 0.28, belfry_top - 0.14)):
            add_quad_world(scene, (px + fn[0] * 0.10 - tc[0] * w2, ya_, pz + fn[1] * 0.10 - tc[1] * w2),
                           (px + fn[0] * 0.10 + tc[0] * w2, ya_, pz + fn[1] * 0.10 + tc[1] * w2),
                           (px + fn[0] * 0.10 + tc[0] * w2, yb_, pz + fn[1] * 0.10 + tc[1] * w2),
                           (px + fn[0] * 0.10 - tc[0] * w2, yb_, pz + fn[1] * 0.10 - tc[1] * w2),
                           "concrete_conc", uv_scale=1.5, expected_n=(fn[0], 0, fn[1]))
        # vertical concrete louver mullion in the middle of each belfry face
        add_quad_world(scene, (px + fn[0] * 0.095 - tc[0] * 0.06, shaft_top + 0.26, pz + fn[1] * 0.095 - tc[1] * 0.06),
                       (px + fn[0] * 0.095 + tc[0] * 0.06, shaft_top + 0.26, pz + fn[1] * 0.095 + tc[1] * 0.06),
                       (px + fn[0] * 0.095 + tc[0] * 0.06, belfry_top - 0.26, pz + fn[1] * 0.095 + tc[1] * 0.06),
                       (px + fn[0] * 0.095 - tc[0] * 0.06, belfry_top - 0.26, pz + fn[1] * 0.095 - tc[1] * 0.06),
                       "concrete_conc", uv_scale=1.5, expected_n=(fn[0], 0, fn[1]))
    # bronze bell hanging at belfry centre (tapered 6-seg cylinder + clapper)
    bell_y = belfry_top - 0.42
    add_cyl_world(scene, tx, tz, bell_y - 0.78, bell_y - 0.10, 0.36, "BellBronzeDE", segs=6, cap_top=True)
    add_cyl_world(scene, tx, tz, bell_y - 0.10, bell_y + 0.06, 0.20, "BellBronzeDE", segs=6, cap_top=True)
    add_oriented_box(scene, tx, tz, tyaw, -0.04, 0.04, belfry_top - 0.16, bell_y + 0.06, -0.04, 0.04, "SteelMastDarkDE")
    # belfry roof slab
    add_oriented_box(scene, tx, tz, tyaw, -t_hw - 0.16, t_hw + 0.16, belfry_top, belfry_top + 0.22,
                     -t_hw - 0.16, t_hw + 0.16, "concrete_conc")
    # Cycle 5: slender two-stage copper patina tent spire (9.4 m over 3.1 m eaves) with flared
    # lower skirt, tall needle-like upper pyramid, mid patina collar, hip + center ribs and orb finial.
    corners_b = []
    for lu, lv in ((t_hw + 0.12, t_hw + 0.12), (-t_hw - 0.12, t_hw + 0.12),
                   (-t_hw - 0.12, -t_hw - 0.12), (t_hw + 0.12, -t_hw - 0.12)):
        corners_b.append((tx + lu * cu + lv * (-su), tz + lu * su + lv * cu))
    y_sp0 = belfry_top + 0.22
    y_mid = belfry_top + 2.15
    m_hw = t_hw * 0.58
    corners_m = []
    for lu, lv in ((m_hw, m_hw), (-m_hw, m_hw), (-m_hw, -m_hw), (m_hw, -m_hw)):
        corners_m.append((tx + lu * cu + lv * (-su), tz + lu * su + lv * cu))
    apex_t = (tx, apex_y, tz)

    def _rib_quad(pa, pb, w_a, w_b, en):
        dx_, dz_ = pb[0] - pa[0], pb[2] - pa[2]
        L_ = math.hypot(dx_, dz_) or 1.0
        px_, pz_ = -dz_ / L_, dx_ / L_
        add_quad_world(scene, (pa[0] + px_ * w_a, pa[1], pa[2] + pz_ * w_a),
                       (pa[0] - px_ * w_a, pa[1], pa[2] - pz_ * w_a),
                       (pb[0] - px_ * w_b, pb[1], pb[2] - pz_ * w_b),
                       (pb[0] + px_ * w_b, pb[1], pb[2] + pz_ * w_b),
                       "CopperSpireDE", uv_scale=2.0, expected_n=en)

    for i in range(4):
        j = (i + 1) % 4
        a0 = (corners_b[i][0], y_sp0, corners_b[i][1])
        b0 = (corners_b[j][0], y_sp0, corners_b[j][1])
        a1 = (corners_m[i][0], y_mid, corners_m[i][1])
        b1 = (corners_m[j][0], y_mid, corners_m[j][1])
        cxq = 0.25 * ((a0[0] + b0[0] + a1[0] + b1[0]) - 4.0 * tx)
        czq = 0.25 * ((a0[2] + b0[2] + a1[2] + b1[2]) - 4.0 * tz)
        ln = math.hypot(cxq, czq) or 1.0
        en = (cxq / ln, 0.8, czq / ln)
        # flared lower skirt (trapezoid) + tall slender upper pyramid face
        add_quad_world(scene, a0, b0, b1, a1, "CopperSpireDE", uv_scale=2.0, expected_n=en)
        add_tri_world(scene, a1, b1, apex_t, "CopperSpireDE", uv_scale=2.0, expected_n=en)
        # fine copper hip ribs (base -> mid -> apex) + center rib on the upper pyramid
        _rib_quad(a0, a1, 0.058, 0.038, en)
        _rib_quad(a1, (tx, apex_y - 0.03, tz), 0.038, 0.022, en)
        mx_ = 0.5 * (a1[0] + b1[0]); mz_ = 0.5 * (a1[2] + b1[2])
        _rib_quad((mx_, y_mid, mz_), (tx, apex_y - 0.03, tz), 0.032, 0.016, en)
    # patina collar bands at spire base and two-step mid flare collar (Cycle 6: double stepped rings)
    add_oriented_box(scene, tx, tz, tyaw, -t_hw - 0.20, t_hw + 0.20, y_sp0 - 0.02, y_sp0 + 0.14,
                     -t_hw - 0.20, t_hw + 0.20, "CopperSpireDE")
    add_oriented_box(scene, tx, tz, tyaw, -m_hw - 0.16, m_hw + 0.16, y_mid - 0.10, y_mid + 0.02,
                     -m_hw - 0.16, m_hw + 0.16, "CopperSpireDE")
    add_oriented_box(scene, tx, tz, tyaw, -m_hw - 0.07, m_hw + 0.07, y_mid + 0.02, y_mid + 0.16,
                     -m_hw - 0.07, m_hw + 0.07, "CopperSpireDE")
    # 4 copper gablets / dormerettes on the flared lower skirt faces (mid face normals)
    for i in range(4):
        j = (i + 1) % 4
        a0 = (corners_b[i][0], y_sp0, corners_b[i][1]); b0 = (corners_b[j][0], y_sp0, corners_b[j][1])
        a1 = (corners_m[i][0], y_mid, corners_m[i][1]); b1 = (corners_m[j][0], y_mid, corners_m[j][1])
        fa = (0.5 * (a0[0] + b0[0]) + 0.5 * (a1[0] + b1[0])) * 0.5
        fz = (0.5 * (a0[2] + b0[2]) + 0.5 * (a1[2] + b1[2])) * 0.5
        ndx, ndz = fa - tx, fz - tz
        nl = math.hypot(ndx, ndz) or 1.0
        ndx, ndz = ndx / nl, ndz / nl
        tdx, tdz = -ndz, ndx
        y_g0 = y_sp0 + 0.95
        y_g1 = y_sp0 + 1.62
        half_w = 0.30
        g_c = (fa + ndx * 0.09, y_g0, fz + ndz * 0.09)
        g_l = (fa + ndx * 0.30 - tdx * half_w, y_g0, fz + ndz * 0.30 - tdz * half_w)
        g_r = (fa + ndx * 0.30 + tdx * half_w, y_g0, fz + ndz * 0.30 + tdz * half_w)
        g_t = (fa + ndx * 0.045, y_g1, fz + ndz * 0.045)
        add_tri_world(scene, g_l, g_r, g_t, "CopperSpireDE", uv_scale=2.0, expected_n=(ndx, 0.55, ndz))
        tip_l = (g_l[0] + ndx * 0.07, g_l[1] - 0.10, g_l[2] + ndz * 0.07)
        tip_r = (g_r[0] + ndx * 0.07, g_r[1] - 0.10, g_r[2] + ndz * 0.07)
        add_tri_world(scene, g_c, g_l, tip_l, "CopperSpireDE", uv_scale=2.0, expected_n=(-tdx, 0.3, -tdz))
        add_tri_world(scene, g_c, g_r, tip_r, "CopperSpireDE", uv_scale=2.0, expected_n=(tdx, 0.3, tdz))
    # copper orb + brass cross finial
    add_cyl_world(scene, tx, tz, apex_y - 0.04, apex_y + 0.24, 0.13, "BrassAccentDE", segs=6, cap_top=True)
    add_oriented_bar(scene, tx, apex_y + 1.05, tz, tyaw, 0.07, 0.07, 1.72, "BrassAccentDE")
    add_oriented_bar(scene, tx, apex_y + 1.32, tz, tyaw + math.pi * 0.5, 0.86, 0.07, 0.075, "BrassAccentDE")
    # collision box for campanile
    scene.register_collision_box(box_id="ks030_campanile", kind="structure", cx=tx, cz=tz,
                                 length=2.9, width=2.9, yaw_deg=tyaw, base_y=tg - 0.6, height=24.8)

    # ---- 4. Gedenkstele near Kirchweg side ----
    sx, sz = 4165.4, -6902.4
    sgy = float(scene.ground_y(sx, sz))
    if not fsb.has_asphalt(sx, sz) and not fsb.has_asphalt_pad(sx, sz, pad=0.15):
        add_world_box(scene, sx - 0.55, sgy - 0.4, sz - 0.28, sx + 0.55, sgy + 2.35, sz + 0.28, "stone_wall_de" if False else "concrete_conc")
        add_world_box(scene, sx - 0.42, sgy + 1.20, sz - 0.33, sx + 0.42, sgy + 1.72, sz - 0.28, "BrassAccentDE")
        add_world_box(scene, sx - 0.68, sgy - 0.35, sz - 0.42, sx + 0.68, sgy + 0.16, sz + 0.42, "plinth_dark_de")

    # ---- 5. Collision box matching inset church footprint ----
    poly = bld.get("polygon_world") or []
    col_poly = safe_footprint(scene, poly, min_area=40.0) if poly else None
    if col_poly is not None and not _rect_obb_hits_asphalt(scene, col_poly, 0.0):
        try:
            corners, metrics = kbk.oriented_rect_from_poly(col_poly)
            cx_c = metrics["cx"]; cz_c = metrics["cz"]
            Lb = metrics["length"]; Wb = metrics["width"]
            yaw_c = math.degrees(metrics["yaw_rad"])
            rad_c = math.radians(yaw_c)
            ca_c, sa_c = math.cos(rad_c), math.sin(rad_c)
            clear_ok = True
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx_s = cx_c + su * Lb * ca_c - sv * Wb * sa_c
                    wz_s = cz_c + su * Lb * sa_c + sv * Wb * ca_c
                    if scene.is_asphalt(wx_s, wz_s):
                        clear_ok = False
            if clear_ok:
                scene.register_collision_box(box_id="ks030_mutterhauskirche", kind="building",
                                             cx=cx_c, cz=cz_c, length=Lb, width=Wb, yaw_deg=yaw_c,
                                             base_y=gmin - 0.8, height=12.8, footprint_xz=col_poly)
        except Exception as exc:
            print("  [warn] church collision skipped:", exc)

    # ---- 6. Cycle 4: terraced granite entrance forecourt (per-cell terrain-hugging slabs, no floating) ----
    # South apron: 4 columns x 3 rows of slabs. Each cell slab sits just above the highest terrain corner in
    # that cell (max 0.09 m) with a granite skirt down to terrain-0.35 -> reads as a smooth stepped plaza
    # following the 1.1 m fall from west to east and never floats or pokes through.
    def fg(x_, z_):
        return float(scene.ground_y(x_, z_))

    def emit_cell_terrace(u0_, u1_, v0_, v1_, y_flat=None, mat="ForecourtGraniteDE", skirt=True, skirt_mat="ForecourtGraniteDE"):
        c = [wp(u0_, v0_, 0.0), wp(u1_, v0_, 0.0), wp(u1_, v1_, 0.0), wp(u0_, v1_, 0.0)]
        if any(fsb.has_asphalt(q[0], q[2]) for q in c):
            return False
        gs = [fg(q[0], q[2]) for q in c]
        gmax_c = max(gs)
        y_top = (gmax_c + 0.055) if y_flat is None else y_flat
        if y_top < gmax_c - 0.01:
            return False   # terrain pokes through a fixed-level slab -> skip (no hover)
        pts = [wp(u0_, v0_, y_top), wp(u1_, v0_, y_top), wp(u1_, v1_, y_top), wp(u0_, v1_, y_top)]
        add_quad_world(scene, pts[0], pts[1], pts[2], pts[3], mat, uv_scale=1.8, expected_n=(0, 1, 0))
        if skirt:
            yn = [(ex[0], 0.0, ex[1]), (ez[0], 0.0, ez[1]), (-ex[0], 0.0, -ex[1]), (-ez[0], 0.0, -ez[1])]
            for i in range(4):
                a_ = pts[i]; b_ = pts[(i + 1) % 4]
                ga_ = min(y_top - 0.04, fg(a_[0], a_[2]) - 0.35)
                gb_ = min(y_top - 0.04, fg(b_[0], b_[2]) - 0.35)
                if y_top - min(ga_, gb_) < 0.05:
                    continue
                if fsb.has_asphalt(a_[0], a_[2]) or fsb.has_asphalt(b_[0], b_[2]):
                    continue
                add_quad_world(scene, (a_[0], ga_, a_[2]), (b_[0], gb_, b_[2]), (b_[0], y_top, b_[2]), (a_[0], y_top, a_[2]),
                               skirt_mat, uv_scale=1.2, expected_n=yn[i])
        return True

    # South apron grid: 4 columns (u) x 3 rows (v) -> 12 terrain-hugging slabs (Cycle 5: added
    # the full 3rd row v 16.2..19.2 so the apron reaches Kirchweg edge with zero skipped cells).
    ub = [-10.6, -7.0, -3.4, 0.4, 8.6]
    vb = [10.2, 13.2, 16.2, 19.2]
    n_apr = 0
    skipped = []
    for ci_ in range(len(ub) - 1):
        for vi_ in range(len(vb) - 1):
            if emit_cell_terrace(ub[ci_], ub[ci_ + 1], vb[vi_], vb[vi_ + 1]):
                n_apr += 1
            else:
                skipped.append((ub[ci_], vb[vi_]))
    # low entrance landing at the portal (fixed level matched to local terrain ~167.9 east / 168.1 west)
    # west side: u -7.0..-3.4 terrain is ~168.0; use per-cell auto level for the landing too
    y_land = None
    for (lu0, lu1, lv0, lv1) in ((-4.2, -1.6, 10.3, 11.75), (-1.6, 1.0, 10.3, 11.75), (1.0, 3.6, 10.3, 11.75)):
        # raised 0.16 m landing slabs (concrete) just in front of the dark portal
        c = [wp(lu0, lv0, 0.0), wp(lu1, lv0, 0.0), wp(lu1, lv1, 0.0), wp(lu0, lv1, 0.0)]
        if any(fsb.has_asphalt(q[0], q[2]) for q in c):
            continue
        gm = max(fg(q[0], q[2]) for q in c)
        yt = gm + 0.19
        emit_cell_terrace(lu0, lu1, lv0, lv1, y_flat=yt, mat="ConcreteLightDE", skirt=True)
    # step riser quad removed in Cycle 4 (landing slabs are per-cell terrain-hugging with own skirts)
    # West-side stepped hillside walk up to the W gable portal: per-cell slabs along u[-13.9,-10.6]
    n_west = 0
    w_us = [-13.9, -12.3, -10.6]
    # Cycle 5: west walk extended from v=9 up to v=16.2 (closes the SW apron wedge beside the south apron)
    w_vs = [-9.0, -7.0, -5.0, -3.0, -1.0, 1.0, 3.0, 5.0, 7.0, 9.0, 10.2, 13.2, 16.2]
    for ui_ in range(len(w_us) - 1):
        for vi_ in range(len(w_vs) - 1):
            # quantise each cell to a terrace level near the terrain so pairs of cells read as broad steps
            if emit_cell_terrace(w_us[ui_], w_us[ui_ + 1], w_vs[vi_], w_vs[vi_ + 1]):
                n_west += 1
    # Cycle 8: low granite parapet blocks along the SW landing outer (west) retaining edge (belt-and-braces,
    # ForecourtGraniteDE so stepped terraces never trip curb-wavy); flat coping + front face per landing cell.
    for vi_ in range(len(w_vs) - 1):
        va_, vb_ = w_vs[vi_], w_vs[vi_ + 1]
        if va_ < -8.5:
            continue   # Cycle 9: parapet now runs along the entire west walk (-9..16.2)
        cs_top = [wp(w_us[0] + 0.02, va_, 0.0), wp(w_us[0] + 0.02, vb_, 0.0),
                  wp(w_us[0], va_, 0.0), wp(w_us[0], vb_, 0.0)]
        y_top_e = max(fg(q[0], q[2]) for q in cs_top) + 0.055 + 0.46
        xa_, za_ = wp(w_us[0], va_, 0.0)[0], wp(w_us[0], va_, 0.0)[2]
        xb_, zb_ = wp(w_us[0], vb_, 0.0)[0], wp(w_us[0], vb_, 0.0)[2]
        add_quad_world(scene, wp(w_us[0] - 0.18, va_, y_top_e), wp(w_us[0] - 0.18, vb_, y_top_e),
                       wp(w_us[0] + 0.02, vb_, y_top_e), wp(w_us[0] + 0.02, va_, y_top_e),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(0, 1, 0))
        add_quad_world(scene, wp(w_us[0] - 0.18, va_, y_top_e - 0.50), wp(w_us[0] - 0.18, vb_, y_top_e - 0.50),
                       wp(w_us[0] - 0.18, vb_, y_top_e), wp(w_us[0] - 0.18, va_, y_top_e),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(-ex[0], 0.0, -ex[1]))
        add_quad_world(scene, wp(w_us[0] + 0.02, va_, y_top_e - 0.50), wp(w_us[0] + 0.02, vb_, y_top_e - 0.50),
                       wp(w_us[0] + 0.02, vb_, y_top_e), wp(w_us[0] + 0.02, va_, y_top_e),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(ex[0], 0.0, ex[1]))
        add_quad_world(scene, (xa_ - 0.18 * ex[0], y_top_e - 0.50, za_ - 0.18 * ex[1]),
                       (xa_ + 0.02 * ex[0], y_top_e - 0.50, za_ + 0.02 * ex[1]),
                       (xa_ + 0.02 * ex[0], y_top_e, za_ + 0.02 * ex[1]),
                       (xa_ - 0.18 * ex[0], y_top_e, za_ - 0.18 * ex[1]),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(-ez[0], 0.0, -ez[1]))
        add_quad_world(scene, (xb_ - 0.18 * ex[0], y_top_e - 0.50, zb_ - 0.18 * ex[1]),
                       (xb_ + 0.02 * ex[0], y_top_e - 0.50, zb_ + 0.02 * ex[1]),
                       (xb_ + 0.02 * ex[0], y_top_e, zb_ + 0.02 * ex[1]),
                       (xb_ - 0.18 * ex[0], y_top_e, zb_ - 0.18 * ex[1]),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(ez[0], 0.0, ez[1]))
    # outer granite retaining kerb along the downhill (west) edge of the walk, per cell
    for vi_ in range(len(w_vs) - 1):
        va_, vb_ = w_vs[vi_], w_vs[vi_ + 1]
        ga_ = max(fg(*wp(w_us[0], va_, 0.0)[::2]), fg(*wp(w_us[0], vb_, 0.0)[::2])) + 0.18
        gb_ = max(fg(*wp(w_us[0], va_, 0.0)[::2]), fg(*wp(w_us[0], vb_, 0.0)[::2])) + 0.18
        # Cycle 4: stepped retaining edge uses ForecourtGraniteDE (not a curb-ribbon material) so
        # terrace steps never register as wavy curb runs while keeping the granite look.
        add_quad_world(scene, wp(w_us[0], va_, ga_ - 0.62), wp(w_us[0], vb_, gb_ - 0.62), wp(w_us[0], vb_, gb_), wp(w_us[0], va_, ga_),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(-ex[0], 0.0, -ex[1]))
        add_quad_world(scene, wp(w_us[0] - 0.18, va_, ga_), wp(w_us[0] - 0.18, vb_, gb_), wp(w_us[0] + 0.10, vb_, gb_), wp(w_us[0] + 0.10, va_, ga_),
                       "ForecourtGraniteDE", uv_scale=1.4, expected_n=(0, 1, 0))
    # Cycle 10/11: galvanised steel handrail on top of the west-walk granite parapet along the FULL
    # west walk (v -9..16.2 incl. SW landing cells); posts per cell + continuous top/mid rails.
    rail_x_off = w_us[0] + 0.02 - 0.08
    hr_y_off = 0.055 + 0.46 + 0.92
    last_b_rail = None
    last_y_rail = None
    for vi_ in range(len(w_vs) - 1):
        va_, vb_ = w_vs[vi_], w_vs[vi_ + 1]
        cs_hr = [wp(w_us[0] + 0.02, va_, 0.0), wp(w_us[0] + 0.02, vb_, 0.0)]
        y_hr = max(fg(q[0], q[2]) for q in cs_hr) + hr_y_off
        a_ = wp(rail_x_off, va_, 0.0); b_ = wp(rail_x_off, vb_, 0.0)
        # Cycle 13: true horizontal top rail bar (dx=length along v, dz=0.055 width, dy=0.055 thick)
        add_bar_lite(scene, 0.5 * (a_[0] + b_[0]), y_hr, 0.5 * (a_[2] + b_[2]), math.atan2(ez[1], ez[0]),
                     abs(vb_ - va_), 0.055, 0.055, "GalvSteelDE")
        add_quad_world(scene, (a_[0], y_hr - 0.46, a_[2]), (b_[0], y_hr - 0.46, b_[2]),
                       (b_[0], y_hr - 0.40, b_[2]), (a_[0], y_hr - 0.40, a_[2]),
                       "GalvSteelDE", uv_scale=1.0, expected_n=(-ex[0], 0.0, -ex[1]))
        # post at low-v end, buried down to the parapet top
        add_bar_lite(scene, a_[0], y_hr - 0.46, a_[2], 0.0, 0.045, 0.045, 0.92, "GalvSteelDE")
        # Cycle 12/13: step post at the high-v end of every terrace drop (spans from the lower cell's
        # parapet top up to the higher rail level) + intermediate post on long cells
        y_hr_b = max(fg(q[0], q[2]) for q in [wp(w_us[0] + 0.02, vb_, 0.0)]) + hr_y_off
        if abs(y_hr - y_hr_b) > 0.10:
            y_lo_p = min(y_hr, y_hr_b) - 0.92 - 0.10
            y_hi_p = max(y_hr, y_hr_b)
            add_bar_lite(scene, b_[0], 0.5 * (y_lo_p + y_hi_p), b_[2], 0.0, 0.045, 0.045,
                         y_hi_p - y_lo_p, "GalvSteelDE")
        if abs(vb_ - va_) >= 3.0:
            m_ = wp(rail_x_off, 0.5 * (va_ + vb_), 0.0)
            add_bar_lite(scene, m_[0], y_hr - 0.46, m_[2], 0.0, 0.040, 0.040, 0.92, "GalvSteelDE")
        if vi_ == len(w_vs) - 2:
            last_b_rail = b_
            last_y_rail = y_hr
    # Cycle 11/13: taller newel posts with granite caps terminating the full handrail at both ends
    # (Cycle 13: newel heights follow the adjacent cell-top rail level so caps always clear the top rail)
    for vn_i, vn_ in enumerate((w_vs[0], w_vs[-1])):
        cell_v = (w_vs[0], w_vs[1]) if vn_i == 0 else (w_vs[-2], w_vs[-1])
        cs_n = [wp(w_us[0] + 0.02, cell_v[0], 0.0), wp(w_us[0] + 0.02, cell_v[1], 0.0)]
        y_pn = max(fg(q[0], q[2]) for q in cs_n) + 0.055 + 0.46
        npx_, _, npz_ = wp(rail_x_off, vn_, 0.0)
        add_bar_lite(scene, npx_, y_pn + 0.52, npz_, 0.0, 0.085, 0.085, 1.04, "GalvSteelDE")
        add_oriented_box(scene, npx_, npz_, math.degrees(a), -0.085, 0.085, y_pn + 1.04, y_pn + 1.12,
                         -0.085, 0.085, "ForecourtGraniteDE")
    # Cycle 13: SW landing corner return - rail turns east along the landing edge (v=16.2) with end post
    if last_b_rail is not None:
        y_ret = last_y_rail
        rb_ = last_b_rail
        ret_len = 0.95
        end_x = rb_[0] + ex[0] * ret_len
        end_z = rb_[2] + ex[1] * ret_len
        add_bar_lite(scene, rb_[0] + ex[0] * ret_len * 0.5, y_ret, rb_[2] + ex[1] * ret_len * 0.5,
                     math.atan2(ex[1], ex[0]), ret_len, 0.055, 0.055, "GalvSteelDE")
        add_quad_world(scene, (rb_[0], y_ret - 0.46, rb_[2]), (end_x, y_ret - 0.46, end_z),
                       (end_x, y_ret - 0.40, end_z), (rb_[0], y_ret - 0.40, rb_[2]),
                       "GalvSteelDE", uv_scale=1.0, expected_n=(0.0, 0.0, -1.0))
        # end post down to the SW landing slab top (SW cell u -13.9..-12.3, v 13.2..16.2)
        cs_sw = [wp(-13.9, 13.2, 0.0), wp(-12.3, 13.2, 0.0), wp(-12.3, 16.2, 0.0), wp(-13.9, 16.2, 0.0)]
        y_slab_sw = max(fg(q[0], q[2]) for q in cs_sw) + 0.055
        y_post_lo = y_slab_sw - 0.06
        add_bar_lite(scene, end_x, 0.5 * (y_post_lo + y_ret), end_z, 0.0, 0.050, 0.050,
                     y_ret - y_post_lo, "GalvSteelDE")
        add_oriented_box(scene, end_x, end_z, math.degrees(a), -0.052, 0.052, y_ret + 0.02, y_ret + 0.09,
                         -0.052, 0.052, "ForecourtGraniteDE")
    print(f"  [church forecourt] apron cells={n_apr}/{4 * (len(vb) - 1)} (skipped={skipped}) "
          f"west cells={n_west}/{2 * (len(w_vs) - 1)}", flush=True)

    # portal notice board (Gemeinde-Schaukasten) on east apron (ground ~167.7..167.8)
    nb_u, nb_v = 5.2, 11.3
    nbx, nbz = wp(nb_u, nb_v, 0.0)[0], wp(nb_u, nb_v, 0.0)[2]
    nb_g = max(fg(nbx, nbz), 167.55) + 0.06
    add_oriented_box(scene, nbx, nbz, math.degrees(a), -0.75, 0.75, nb_g + 0.38, nb_g + 1.86, -0.09, 0.09, "NoticeBoardDE")
    add_oriented_box(scene, nbx, nbz, math.degrees(a), -0.80, 0.80, nb_g + 1.86, nb_g + 1.96, -0.12, 0.12, "plinth_dark_de")
    for leg_u in (-0.55, 0.55):
        lpx, lpz = wp(nb_u + leg_u, nb_v, 0.0)[0], wp(nb_u + leg_u, nb_v, 0.0)[2]
        add_oriented_box(scene, lpx, lpz, math.degrees(a), -0.06, 0.06, nb_g - 0.35, nb_g + 0.55, -0.06, 0.06, "SteelMastDarkDE")
    # bench + bollards + planter urns anchored to local terrain height
    def bench_at(uu_, vv_, yaw_d):
        bx_, bz_ = wp(uu_, vv_, 0.0)[0], wp(uu_, vv_, 0.0)[2]
        yy_ = fg(bx_, bz_) + 0.075
        r_ = math.radians(yaw_d); cu_, su_ = math.cos(r_), math.sin(r_); vu_, vv2 = -su_, cu_
        def Bp(u, v, y):
            return (bx_ + u * cu_ + v * vu_, y, bz_ + u * su_ + v * vv2)
        hl = 0.9
        for (v0, v1) in ((-0.25, -0.03), (0.0, 0.23)):
            add_quad_world(scene, Bp(-hl, v0, yy_ + 0.45), Bp(hl, v0, yy_ + 0.45), Bp(hl, v1, yy_ + 0.45), Bp(-hl, v1, yy_ + 0.45), "BenchWoodDE", uv_scale=0.8, expected_n=(vu_, 1.0, vv2))
            add_quad_world(scene, Bp(-hl, v0, yy_ + 0.405), Bp(hl, v0, yy_ + 0.405), Bp(hl, v1, yy_ + 0.405), Bp(-hl, v1, yy_ + 0.405), "BenchWoodDE", uv_scale=0.8, expected_n=(vu_, -1.0, vv2))
        for (y0, y1) in ((0.58, 0.70), (0.74, 0.86)):
            vb0 = 0.26 + (y0 - 0.45) * 0.18; vb1 = 0.26 + (y1 - 0.45) * 0.18
            add_quad_world(scene, Bp(-hl, vb0, yy_ + y0), Bp(hl, vb0, yy_ + y0), Bp(hl, vb1, yy_ + y1), Bp(-hl, vb1, yy_ + y1), "BenchWoodDE", uv_scale=0.8, expected_n=(vu_, 0.6, vv2))
        for sgn in (-1.0, 1.0):
            ux_ = sgn * (hl - 0.12)
            fx_, fz_ = bx_ + ux_ * cu_, bz_ + ux_ * su_
            # legs buried ~0.65 m below the local terrace surface
            add_bar_lite(scene, fx_, yy_ - 0.10, fz_, r_, 0.05, 0.50, 0.98, "BenchSteelDE")
            add_bar_lite(scene, fx_ + 0.30 * vu_, yy_ + 0.20, fz_ + 0.30 * vv2, r_, 0.05, 0.08, 1.30, "BenchSteelDE")
    bench_at(1.9, 12.3, math.degrees(a) + 180.0)
    for (bu_, bv_) in ((-4.9, 11.2), (3.9, 11.2), (-10.3, 11.1)):
        bpx, bpz = wp(bu_, bv_, 0.0)[0], wp(bu_, bv_, 0.0)[2]
        bg_ = fg(bpx, bpz) + 0.07
        add_cyl_world(scene, bpx, bpz, bg_ - 0.25, bg_ + 0.92, 0.058, "BollardSteelDE", segs=6, cap_top=True)
        add_cyl_world(scene, bpx, bpz, bg_ + 0.70, bg_ + 0.82, 0.066, "ReflectBandDE", segs=6, cap_top=False)
    for (pu_, pv_) in ((1.4, 11.0), (-3.2, 11.0)):
        ppx, ppz = wp(pu_, pv_, 0.0)[0], wp(pu_, pv_, 0.0)[2]
        pg_ = fg(ppx, ppz) + 0.19
        add_cyl_world(scene, ppx, ppz, pg_, pg_ + 0.58, 0.34, "concrete_conc", segs=6, cap_top=True)
        add_cyl_world(scene, ppx, ppz, pg_ + 0.58, pg_ + 0.92, 0.28, "FoliageDenseDE", segs=6, cap_top=True)
    # ---- Cycle 6: SW landing (west walk u -13.9..-10.6, v 13.2..16.2) bench, planters, bollards ----
    def sw_ground(uu_, vv_):
        # match emit_cell_terrace top level for the cell containing (uu_, vv_)
        for ui_ in range(len(w_us) - 1):
            if w_us[ui_] <= uu_ <= w_us[ui_ + 1]:
                for vi_ in range(len(w_vs) - 1):
                    if w_vs[vi_] <= vv_ <= w_vs[vi_ + 1]:
                        cs = [wp(w_us[ui_], w_vs[vi_], 0.0), wp(w_us[ui_ + 1], w_vs[vi_], 0.0),
                              wp(w_us[ui_ + 1], w_vs[vi_ + 1], 0.0), wp(w_us[ui_], w_vs[vi_ + 1], 0.0)]
                        return max(fg(q[0], q[2]) for q in cs) + 0.055
        px_, pz_ = wp(uu_, vv_, 0.0)[0], wp(uu_, vv_, 0.0)[2]
        return fg(px_, pz_) + 0.055
    # west landing bench facing east down the hillside walk (sits on cell slab top)
    bench_at(-12.15, 14.85, math.degrees(a) + 90.0)
    # Cycle 8: 2nd bench on the east apron facing the S entrance portal (near notice board)
    bench_at(5.45, 13.15, math.degrees(a) + 270.0)
    # two precast planter urns with dark summer hedges on the SW landing edge
    for (pu_, pv_) in ((-13.45, 13.85), (-13.45, 16.35)):
        ppx, ppz = wp(pu_, pv_, 0.0)[0], wp(pu_, pv_, 0.0)[2]
        pg_ = sw_ground(pu_, pv_) - 0.02
        add_cyl_world(scene, ppx, ppz, pg_, pg_ + 0.56, 0.34, "concrete_conc", segs=6, cap_top=True)
        add_cyl_world(scene, ppx, ppz, pg_ + 0.56, pg_ + 0.90, 0.28, "FoliageDenseDE", segs=6, cap_top=True)
    # 2 steel bollards at the SW landing stair approach
    for (bu_, bv_) in ((-11.4, 13.3), (-11.4, 16.1), (-12.9, 16.15)):
        bpx, bpz = wp(bu_, bv_, 0.0)[0], wp(bu_, bv_, 0.0)[2]
        bg_ = sw_ground(bu_, bv_) + 0.01
        add_cyl_world(scene, bpx, bpz, bg_ - 0.25, bg_ + 0.90, 0.058, "BollardSteelDE", segs=6, cap_top=True)
        add_cyl_world(scene, bpx, bpz, bg_ + 0.68, bg_ + 0.80, 0.066, "ReflectBandDE", segs=6, cap_top=False)
    # ---- Cycle 11: Kirchweg corner wayfinding totem (twin face panels + bronze cap) ----
    ttx, ttz = 4185.0, -6875.6
    if not fsb.has_asphalt_pad(ttx, ttz, pad=0.25):
        g_t = float(scene.ground_y(ttx, ttz))
        Dx, Dz = 0.546, 0.838
        Tx, Tz = -Dz, Dx
        yaw_tot = math.degrees(math.atan2(Tz, Tx))

        def TP(u_, y_, d_):
            return (ttx + Tx * u_ + Dx * d_, y_, ttz + Tz * u_ + Dz * d_)

        add_oriented_box(scene, ttx, ttz, yaw_tot, -0.86, 0.86, g_t - 0.35, g_t + 0.14,
                         -0.20, 0.20, "ForecourtGraniteDE")
        for uu_ in (-0.62, 0.62):
            px_, _, pz_ = TP(uu_, 0.0, 0.0)
            add_bar_lite(scene, px_, g_t + 1.39, pz_, 0.0, 0.075, 0.075, 2.58, "SteelMastDarkDE")
            add_cyl_world(scene, px_, pz_, g_t + 2.68, g_t + 2.76, 0.062, "BrassAccentDE", segs=6, cap_top=True)
        add_oriented_box(scene, ttx, ttz, yaw_tot, -0.81, 0.81, g_t + 1.50, g_t + 2.62,
                         -0.07, 0.07, "DarkMetalFrameDE")
        add_oriented_box(scene, ttx, ttz, yaw_tot, -0.84, 0.84, g_t + 2.62, g_t + 2.69,
                         -0.10, 0.10, "BrassAccentDE")
        kt1 = _sign_key(scene, "SignKS030_Totem_Mutterhauskirche", "MUTTERHAUSKIRCHE", (30, 50, 46), (244, 238, 220))
        kt2 = _sign_key(scene, "SignKS030_Totem_Kirchweg", "KIRCHWEG", (58, 58, 54), (244, 238, 220))
        for dsign in (1.0, -1.0):
            dn = (Dx * dsign, 0.0, Dz * dsign)
            dd = 0.079 * dsign
            add_sign_quad(scene, TP(-0.72, g_t + 2.25, dd), TP(0.72, g_t + 2.25, dd),
                          TP(0.72, g_t + 2.52, dd), TP(-0.72, g_t + 2.52, dd), kt1, expected_n=dn)
            add_sign_quad(scene, TP(-0.72, g_t + 1.86, dd), TP(0.72, g_t + 1.86, dd),
                          TP(0.72, g_t + 2.13, dd), TP(-0.72, g_t + 2.13, dd), kt2, expected_n=dn)
            add_quad_world(scene, TP(-0.72, g_t + 1.58, dd), TP(0.72, g_t + 1.58, dd),
                           TP(0.72, g_t + 1.74, dd), TP(-0.72, g_t + 1.74, dd),
                           "CopperSpireDE", uv_scale=1.0, expected_n=dn)
        # Cycle 12: dressed side edges of the totem (brass corner stiles + recessed green accent band)
        for us_ in (-1.0, 1.0):
            en_s = (Tx * us_, 0.0, Tz * us_)
            for dd_ in (-0.068, 0.068):
                add_quad_world(scene, TP(us_ * 0.812, g_t + 1.50, dd_), TP(us_ * 0.812, g_t + 1.50, -dd_),
                               TP(us_ * 0.812, g_t + 2.62, -dd_), TP(us_ * 0.812, g_t + 2.62, dd_),
                               "BrassAccentDE", uv_scale=1.0, expected_n=en_s)
            add_quad_world(scene, TP(us_ * 0.814, g_t + 1.56, -0.062), TP(us_ * 0.814, g_t + 1.56, 0.062),
                           TP(us_ * 0.814, g_t + 2.58, 0.062), TP(us_ * 0.814, g_t + 2.58, -0.062),
                           "CopperSpireDE", uv_scale=1.0, expected_n=en_s)
            add_quad_world(scene, TP(us_ * 0.816, g_t + 0.16, -0.050), TP(us_ * 0.816, g_t + 0.16, 0.050),
                           TP(us_ * 0.816, g_t + 1.48, 0.050), TP(us_ * 0.816, g_t + 1.48, -0.050),
                           "StoneCorniceLightDE", uv_scale=1.0, expected_n=en_s)
    # ---- Cycle 13: Kirchweg twin sandstone gate piers at the south forecourt entrance (u -1.8 / +1.8, v 19.05) ----
    yaw_g = math.degrees(a)

    def slab_top_at(uu_, vv_):
        for ci_ in range(len(ub) - 1):
            if ub[ci_] <= uu_ <= ub[ci_ + 1]:
                for vi_ in range(len(vb) - 1):
                    if vb[vi_] <= vv_ <= vb[vi_ + 1]:
                        cs_ = [wp(ub[ci_], vb[vi_], 0.0), wp(ub[ci_ + 1], vb[vi_], 0.0),
                               wp(ub[ci_ + 1], vb[vi_ + 1], 0.0), wp(ub[ci_], vb[vi_ + 1], 0.0)]
                        return max(fg(q[0], q[2]) for q in cs_) + 0.055
        p_ = wp(uu_, vv_, 0.0)
        return fg(p_[0], p_[2]) + 0.055

    for gp_u in (-1.8, 1.8):
        gp_v = 19.05
        gpx_, _, gpz_ = wp(gp_u, gp_v, 0.0)
        if fsb.has_asphalt(gpx_, gpz_) or fsb.has_asphalt_pad(gpx_, gpz_, pad=0.28):
            continue
        y_sl = slab_top_at(gp_u, gp_v)
        # plinth block + pier shaft (0.62 x 0.62) + necking band + stone cap
        add_oriented_box(scene, gpx_, gpz_, yaw_g, -0.37, 0.37, y_sl - 0.38, y_sl + 0.42,
                         -0.37, 0.37, "ChurchSandstoneDE")
        add_oriented_box(scene, gpx_, gpz_, yaw_g, -0.30, 0.30, y_sl + 0.42, y_sl + 2.06,
                         -0.30, 0.30, "ChurchSandstoneDE")
        # recessed vertical panel faces on all 4 sides (subtle shadow relief)
        for (pnx, pnz) in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
            pnxw = ex[0] * pnx + ez[0] * pnz
            pnzw = ex[1] * pnx + ez[1] * pnz
            ptx, ptz = -pnzw, pnxw
            pcx, pcz = gpx_ + pnxw * 0.306, gpz_ + pnzw * 0.306
            add_quad_world(scene, (pcx - ptx * 0.19, y_sl + 0.62, pcz - ptz * 0.19),
                           (pcx + ptx * 0.19, y_sl + 0.62, pcz + ptz * 0.19),
                           (pcx + ptx * 0.19, y_sl + 1.86, pcz + ptz * 0.19),
                           (pcx - ptx * 0.19, y_sl + 1.86, pcz - ptz * 0.19),
                           "StoneCorniceLightDE", uv_scale=1.2, expected_n=(pnxw, 0.0, pnzw))
        # stringcourse collar + cap slab
        add_oriented_box(scene, gpx_, gpz_, yaw_g, -0.36, 0.36, y_sl + 1.98, y_sl + 2.14,
                         -0.36, 0.36, "StoneCorniceLightDE")
        add_oriented_box(scene, gpx_, gpz_, yaw_g, -0.40, 0.40, y_sl + 2.14, y_sl + 2.28,
                         -0.40, 0.40, "ChurchSandstoneDE")
        # low pyramidal cap (4 triangles) + brass orb finial
        y_c0 = y_sl + 2.28
        y_c1 = y_sl + 2.56
        c_cap = [(-0.38, -0.38), (0.38, -0.38), (0.38, 0.38), (-0.38, 0.38)]
        for k_ in range(4):
            ax_, az_ = c_cap[k_]; bx_, bz_ = c_cap[(k_ + 1) % 4]
            w0 = (gpx_ + ax_ * ex[0] + az_ * ez[0], y_c0, gpz_ + ax_ * ex[1] + az_ * ez[1])
            w1 = (gpx_ + bx_ * ex[0] + bz_ * ez[0], y_c0, gpz_ + bx_ * ex[1] + bz_ * ez[1])
            wn = ((ax_ + bx_) * 0.5 * ex[0] + (az_ + bz_) * 0.5 * ez[0],
                  0.75,
                  (ax_ + bx_) * 0.5 * ex[1] + (az_ + bz_) * 0.5 * ez[1])
            add_tri_world(scene, w0, w1, (gpx_, y_c1, gpz_), "ChurchSandstoneDE", uv_scale=1.5, expected_n=wn)
        add_cyl_world(scene, gpx_, gpz_, y_c1 - 0.04, y_c1 + 0.18, 0.125, "BrassAccentDE", segs=6, cap_top=True)
        add_oriented_bar(scene, gpx_, y_c1 + 0.30, gpz_, yaw_g, 0.05, 0.05, 0.42, "BrassAccentDE")
        # carved "MUTTERHAUSKIRCHE" plaques on the street (S, +ez) and forecourt (N, -ez) faces
        kg = _sign_key(scene, "SignKS030_Totem_Mutterhauskirche", "MUTTERHAUSKIRCHE", (30, 50, 46), (244, 238, 220))
        for sgn_f in (1.0, -1.0):
            fnx, fnz = ez[0] * sgn_f, ez[1] * sgn_f
            ftx, ftz = ex[0] * sgn_f, ex[1] * sgn_f
            fpx, fpz = gpx_ + fnx * 0.312, gpz_ + fnz * 0.312
            add_sign_quad(scene,
                          (fpx - ftx * 0.26, y_sl + 1.12, fpz - ftz * 0.26),
                          (fpx + ftx * 0.26, y_sl + 1.12, fpz + ftz * 0.26),
                          (fpx + ftx * 0.26, y_sl + 1.36, fpz + ftz * 0.26),
                          (fpx - ftx * 0.26, y_sl + 1.36, fpz - ftz * 0.26),
                          kg, expected_n=(fnx, 0.0, fnz))
    # ---- Cycle 13: Allee tram-stop information stele on north sidewalk (s5, x 4204, z -6717.2) ----
    ix_, iz_ = 4204.0, -6717.2
    if fsb.has_asphalt(ix_, iz_) or fsb.has_asphalt_pad(ix_, iz_, pad=0.55):
        pass
    else:
        igs = [float(scene.ground_y(ix_, iz_ + dz)) for dz in (-0.80, 0.0, 0.80)]
        ig = min(igs)
        # footing + dark steel frame panel (faces E/W along the sidewalk, 0.14 x 1.60 m footprint)
        add_oriented_box(scene, ix_, iz_, 0.0, -0.26, 0.26, ig - 0.30, ig + 0.14, -0.92, 0.92, "ForecourtGraniteDE")
        add_oriented_box(scene, ix_, iz_, 0.0, -0.085, 0.085, ig + 0.14, ig + 2.62, -0.80, 0.80, "DarkMetalFrameDE")
        add_oriented_box(scene, ix_, iz_, 0.0, -0.045, 0.045, ig + 2.62, ig + 2.68, -0.86, 0.86, "BrassAccentDE")
        # double-sided timetable / route panels facing +x (east) and -x (west)
        k_hdr = _sign_key(scene, "SignKS030_Info_Allee", "WILHELMSHOEHER ALLEE", (22, 58, 92), (246, 242, 230))
        k_map = _sign_key(scene, "SignKS030_Info_Linien", "LINIEN 1  3  4  7  |  KVG", (232, 230, 222), (28, 34, 40))
        for sgn_x in (1.0, -1.0):
            exn = (sgn_x, 0.0, 0.0)
            xd = ix_ + sgn_x * 0.090
            add_sign_quad(scene, (xd, ig + 2.18, iz_ - 0.70), (xd, ig + 2.18, iz_ + 0.70),
                          (xd, ig + 2.56, iz_ + 0.70), (xd, ig + 2.56, iz_ - 0.70), k_hdr, expected_n=exn)
            add_sign_quad(scene, (xd, ig + 1.68, iz_ - 0.70), (xd, ig + 1.68, iz_ + 0.70),
                          (xd, ig + 2.08, iz_ + 0.70), (xd, ig + 2.08, iz_ - 0.70), k_map, expected_n=exn)
            # lower network map plate + thin separator bar
            add_quad_world(scene, (xd, ig + 0.36, iz_ - 0.70), (xd, ig + 0.36, iz_ + 0.70),
                           (xd, ig + 1.60, iz_ + 0.70), (xd, ig + 1.60, iz_ - 0.70),
                           "NoticeBoardDE", uv_scale=1.0, expected_n=exn)
            add_quad_world(scene, (xd + sgn_x * 0.002, ig + 1.62, iz_ - 0.70),
                           (xd + sgn_x * 0.002, ig + 1.62, iz_ + 0.70),
                           (xd + sgn_x * 0.002, ig + 1.66, iz_ + 0.70),
                           (xd + sgn_x * 0.002, ig + 1.66, iz_ - 0.70),
                           "GalvSteelDE", uv_scale=1.0, expected_n=exn)
            # top edge light strip
            add_quad_world(scene, (xd + sgn_x * 0.001, ig + 2.56, iz_ - 0.70),
                           (xd + sgn_x * 0.001, ig + 2.56, iz_ + 0.70),
                           (xd + sgn_x * 0.001, ig + 2.60, iz_ + 0.70),
                           (xd + sgn_x * 0.001, ig + 2.60, iz_ - 0.70),
                           "LampLightDE", uv_scale=0.8, expected_n=exn)
    return floor_y


# ==============================================================================
# Tram infrastructure: embedded rails, catenary, continuous platform ribbons
# ==============================================================================
def _platform_pca(pts):
    """PCA frame for a platform polygon (returns cx,cz,ux,uz,vx,vz,u0,u1,v0,v1)."""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    sxx = sxz = szz = 0.0
    for (x, z) in pts:
        dx, dz = x - cx, z - cz
        sxx += dx * dx
        sxz += dx * dz
        szz += dz * dz
    ang = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ux, uz = math.cos(ang), math.sin(ang)
    if ux < 0:
        ux, uz = -ux, -uz
    vx, vz = -uz, ux
    us = [(p[0] - cx) * ux + (p[1] - cz) * uz for p in pts]
    vs = [(p[0] - cx) * vx + (p[1] - cz) * vz for p in pts]
    return cx, cz, ux, uz, vx, vz, min(us), max(us), min(vs), max(vs)


def _platform_span_at(pts, fr, u, step=0.025):
    """Contiguous v-run of polygon cross-section at station u (longest run)."""
    cx, cz, ux, uz, vx, vz, u0, u1, v0, v1 = fr
    best = None
    cur = None
    v = v0 - 0.5
    while v <= v1 + 0.5:
        if point_in_poly(cx + ux * u + vx * v, cz + uz * u + vz * v, pts):
            if cur is None:
                cur = [v, v]
            else:
                cur[1] = v
        else:
            if cur is not None:
                if best is None or (cur[1] - cur[0]) > (best[1] - best[0]):
                    best = tuple(cur)
                cur = None
        v += step
    if cur is not None and (best is None or (cur[1] - cur[0]) > (best[1] - best[0])):
        best = tuple(cur)
    return best


def _platform_fit_plane(pts, fr, fsb, step=2.8, inset_v=0.05):
    """Fit smooth C=0 plane y = A + B*(u-uc) that stays >= ground+0.045 everywhere,
    <= road+0.285 over all GM_ASPHALT points (so curb-class deck never triggers
    road_hits / wheel_sink) and >= road+0.012 over asphalt.
    Returns (stations, params) or (stations, None) when infeasible."""
    cx, cz, ux, uz, vx, vz, u0, u1, v0, v1 = fr
    L = u1 - u0
    nu = max(3, int(round((L - 0.30) / step)))
    stations = []
    for k in range(nu + 1):
        u = u0 + 0.15 + (L - 0.30) * k / nu
        sp = _platform_span_at(pts, fr, u)
        if sp is None:
            stations.append((u, None))
            continue
        va, vb = sp[0] + inset_v, sp[1] - inset_v
        if vb - va < 0.30:
            stations.append((u, None))
            continue
        stations.append((u, (va, vb)))
    good = [(u, b) for (u, b) in stations if b]
    if len(good) < 2:
        return stations, None
    samples = []
    for (u, (va, vb)) in good:
        for f in (0.0, 0.12, 0.3, 0.5, 0.7, 0.88, 1.0):
            v = va + (vb - va) * f
            for du in (-1.4, -1.0, -0.5, 0.0, 0.5, 1.0, 1.4):
                uu = u + du
                if not point_in_poly(cx + ux * uu + vx * v, cz + uz * uu + vz * v, pts):
                    continue
                x, z = cx + ux * uu + vx * v, cz + uz * uu + vz * v
                gy = float(fsb.surface_y(x, z, mode="max_ground"))
                if fsb.has_asphalt(x, z):
                    ry = float(fsb.surface_y(x, z, mode="road"))
                    samples.append((uu, gy, True, ry))
                else:
                    samples.append((uu, gy, False, 0.0))
    if not samples:
        return stations, None
    uc = 0.5 * (u0 + u1)
    D = [s[0] - uc for s in samples]
    G = [s[1] for s in samples]
    A_ = [s[2] for s in samples]
    R = [s[3] for s in samples]
    has_a = any(A_)
    if has_a:
        num = sum(d * (r if a else g) for d, g, a, r in zip(D, G, A_, R))
        den = sum(d * d for d in D) or 1.0
        B0 = num / den
        best = None
        for k in range(101):
            Bt = B0 - 0.050 + 0.100 * k / 100.0
            lb = -1e9
            ub = 1e9
            for d, g, a, r in zip(D, G, A_, R):
                base = Bt * d
                lo_g = g + 0.030 - base
                if lo_g > lb:
                    lb = lo_g
                if a:
                    lo_r = max(r + 0.008, g + 0.008) - base
                    hi_r = r + 0.265 - base
                    if lo_r > lb:
                        lb = lo_r
                    if hi_r < ub:
                        ub = hi_r
            m = ub - lb
            if best is None or m > best[0]:
                best = (m, Bt, lb, ub)
        m, Bt, lb, ub = best
        if m < 0.004:
            return stations, None
        A = lb + min(0.020, 0.5 * m)
    else:
        num = sum(d * g for d, g in zip(D, G))
        den = sum(d * d for d in D) or 1.0
        Bt = num / den
        # A must satisfy y >= ground + 0.07 at every sample (max), hover range should stay <= 0.42
        vals = [g + 0.07 - Bt * d for d, g in zip(D, G)]
        if max(vals) - min(vals) > 0.42:
            Bt *= 0.88
            vals = [g + 0.07 - Bt * d for d, g in zip(D, G)]
            if max(vals) - min(vals) > 0.44:
                Bt *= 0.90
                vals = [g + 0.07 - Bt * d for d, g in zip(D, G)]
        A = max(vals)
        lb, ub, m = A, A, 1e6
    yp = [A + Bt * d for d in D]
    dyg = [y - g for y, g in zip(yp, G)]
    dyr = [y - r for y, g, a, r in zip(yp, G, A_, R) if a]
    return stations, {
        "A": A, "B": Bt, "uc": uc, "margin": m,
        "dyg_min": min(dyg), "dyg_max": max(dyg),
        "dyr_min": (min(dyr) if dyr else None), "dyr_max": (max(dyr) if dyr else None),
        "n_asph": sum(1 for a in A_ if a), "n_samples": len(samples),
        "wmin": min(b[1] - b[0] for _, b in good), "wmax": max(b[1] - b[0] for _, b in good),
    }


def add_platforms_strip(scene, fsb_sector, strip_rect, stop_name_filter=None):
    """Cycle 3: smooth linearly-graded platform curb slabs over 100% of all 4 FSB platform polygons.
    Deck + retaining risers use curb-class materials (PlateCurb*/BordsteinGranitDE) so they sit legally
    above adjacent GM_ASPHALT (0..+0.285m) with zero road_hits and zero wheel_sink; deck profile is a
    single clean C=0 plane (linear grade along track, flat across) -> zero curb_wavy."""
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = strip_rect

    def in_strip(x, z):
        return bx0 + 0.2 <= x < bx1 - 0.2 and bz0 + 0.2 <= z <= bz1 - 0.2

    for pi, pl in enumerate(fsb_sector.get("stops", {}).get("platforms", [])):
        place_idx = pl.get("place_idx")
        pname = ""
        for plp in fsb_sector.get("stops", {}).get("places", []):
            if plp.get("place_idx") == place_idx:
                pname = plp.get("name") or ""
                break
        if stop_name_filter and stop_name_filter not in pname:
            continue
        pts = [(float(p[0]), float(p[1])) for p in (pl.get("pts") or [])]
        if len(pts) < 3:
            continue
        fr = _platform_pca(pts)
        cx, cz, ux, uz, vx, vz = fr[:6]
        stations, info = _platform_fit_plane(pts, fr, fsb)
        if info is None:
            print(f"  [warn] platform {pi} ({pname}) infeasible plane; skipped", flush=True)
            continue
        A, Bt, uc = info["A"], info["B"], info["uc"]
        gy0 = float(scene.anchor_y)
        good = [(u, b) for (u, b) in stations if b]
        # Cycle 4: trim tapered end panels narrower than 1.38 m so every emitted platform panel keeps
        # a uniform refuge width + continuous yellow tactile strip (Rotes Kreuz ends no longer pinch).
        emitted_w = []
        panels_emitted = 0
        panels_skipped = 0
        valid_panels = set()
        for k in range(len(stations) - 1):
            (ua, ba), (ub, bb) = stations[k], stations[k + 1]
            if ba is None or bb is None:
                continue
            if min(ba[1] - ba[0], bb[1] - bb[0]) < 1.38:
                panels_skipped += 1
                continue
            um = 0.5 * (ua + ub)
            vc_m = 0.25 * (ba[0] + ba[1] + bb[0] + bb[1])
            mx = cx + ux * um + vx * vc_m
            mz = cz + uz * um + vz * vc_m
            if not in_strip(mx, mz):
                continue
            valid_panels.add(k)
            emitted_w.append(min(ba[1] - ba[0], bb[1] - bb[0]))
            emitted_w.append(max(ba[1] - ba[0], bb[1] - bb[0]))
            panels_emitted += 1
        for k in range(len(stations) - 1):
            if k not in valid_panels:
                continue
            (ua, ba), (ub, bb) = stations[k], stations[k + 1]
            um = 0.5 * (ua + ub)
            vc_m = 0.25 * (ba[0] + ba[1] + bb[0] + bb[1])
            mx = cx + ux * um + vx * vc_m
            mz = cz + uz * um + vz * vc_m
            def P(u, v, dy=0.0):
                x = cx + ux * u + vx * v
                z = cz + uz * u + vz * v
                return (x, A + Bt * (u - uc) + dy, z)
            ya = A + Bt * (ua - uc)
            yb = A + Bt * (ub - uc)
            # deck corners: va0, va1 at ua; vb1, vb0 at ub
            q_a0 = P(ua, ba[0]); q_a1 = P(ua, ba[1]); q_b1 = P(ub, bb[1]); q_b0 = P(ub, bb[0])
            # ground / road heights for vertical skirts
            def bot_y(q, drop):
                try:
                    gy = float(fsb.surface_y(q[0], q[2], mode="max_ground"))
                except Exception:
                    gy = float(scene.ground_y(q[0], q[2]))
                return min(q[1] - 0.10, gy - drop)
            # top deck (platform curb slab class)
            loc = [scene.to_local(*q) for q in (q_a0, q_a1, q_b1, q_b0)]
            scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], "PlatformCurbConcreteSlabDE",
                                        uv_scale=1.0 / 2.2, force_up=True)
            # granite border bands along both long edges (raised +4 mm), realistic platform kerb edge
            if min(ba[1] - ba[0], bb[1] - bb[0]) > 0.9:
                bw = 0.24
                for (side, off_shift) in ((1, 0.0), (-1, 0.0)):
                    if side > 0:
                        ea0, ea1 = ba[1] - bw, ba[1]
                        eb0, eb1 = bb[1] - bw, bb[1]
                    else:
                        ea0, ea1 = ba[0], ba[0] + bw
                        eb0, eb1 = bb[0], bb[0] + bw
                    c0 = P(ua, ea0, 0.004); c1 = P(ua, ea1, 0.004); c2 = P(ub, eb1, 0.004); c3 = P(ub, eb0, 0.004)
                    lc = [scene.to_local(*q) for q in (c0, c1, c2, c3)]
                    scene.mesh.add_quad_auto_uv(lc[0], lc[1], lc[2], lc[3], "PlatformCurbGraniteJointDE",
                                                uv_scale=1.0 / 1.2, force_up=True)
            if min(ba[1] - ba[0], bb[1] - bb[0]) > 1.15:
                # yellow tactile warning strip 0.36 m inset from tram-facing edge (+8 mm over deck)
                xm = cx + ux * um + vx * vc_m
                zm = cz + uz * um + vz * vc_m
                d_plus = 1.0 if fsb.has_asphalt_pad(cx + ux * um + vx * (ba[1] + 0.35), cz + uz * um + vz * (ba[1] + 0.35), pad=0.6) else 0.0
                d_minus = 1.0 if fsb.has_asphalt_pad(cx + ux * um + vx * (ba[0] - 0.35), cz + uz * um + vz * (ba[0] - 0.35), pad=0.6) else 0.0
                side = 1.0 if d_plus >= d_minus else -1.0
                if side > 0:
                    ta0, ta1 = ba[1] - 0.34, ba[1] - 0.70
                    tb0, tb1 = bb[1] - 0.34, bb[1] - 0.70
                else:
                    ta0, ta1 = ba[0] + 0.34, ba[0] + 0.70
                    tb0, tb1 = bb[0] + 0.34, bb[0] + 0.70
                if min(abs(ta1 - ta0), abs(tb1 - tb0)) > 0.28:
                    tpts = [P(ua, ta0, 0.008), P(ua, ta1, 0.008), P(ub, tb1, 0.008), P(ub, tb0, 0.008)]
                    lt = [scene.to_local(*q) for q in tpts]
                    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], "CurbWarnYellowJointDE",
                                                uv_scale=1.0 / 1.2, force_up=True)
            # outer side skirts (curb-class) down to buried base
            drop = 0.55
            # side A (v = ba[1]) and side B (v = ba[0]): quads from y_top down to min(ground-drop)
            for (qa_e, qb_e, is_hi) in ((q_a1, q_b1, True), (q_a0, q_b0, False)):
                ybot_a = bot_y(qa_e, drop); ybot_b = bot_y(qb_e, drop)
                p0 = (qa_e[0], ybot_a, qa_e[2]); p1 = (qb_e[0], ybot_b, qb_e[2])
                p2 = (qb_e[0], qb_e[1], qb_e[2]); p3 = (qa_e[0], qa_e[1], qa_e[2])
                l0 = scene.to_local(*p0); l1 = scene.to_local(*p1); l2 = scene.to_local(*p2); l3 = scene.to_local(*p3)
                scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "BordsteinGranitDE", uv_scale=1.0 / 1.2)
            # Cycle 4: end caps omitted on interior panels (buried 0.55 m, hidden; saves 8 verts/panel)
            if panels_emitted > 0 and (k == min(valid_panels) or k == max(valid_panels)):
                for (u_e, b_e) in ((ua, ba), (ub, bb)):
                    q0 = P(u_e, b_e[0]); q1 = P(u_e, b_e[1])
                    y0 = bot_y(q0, drop); y1 = bot_y(q1, drop)
                    p0 = (q0[0], y0, q0[2]); p1 = (q1[0], y1, q1[2])
                    p2 = (q1[0], q1[1], q1[2]); p3 = (q0[0], q0[1], q0[2])
                    l0 = scene.to_local(*p0); l1 = scene.to_local(*p1); l2 = scene.to_local(*p2); l3 = scene.to_local(*p3)
                    scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "BordsteinGranitDE", uv_scale=1.0 / 1.2)
        # center expansion joint strip every panel boundary (thin dark groove +4 mm)
        for gi, (u, b) in enumerate(good):
            mx = cx + ux * u + vx * (0.5 * (b[0] + b[1]))
            mz = cz + uz * u + vz * (0.5 * (b[0] + b[1]))
            if not in_strip(mx, mz):
                continue
            if gi == 0 or gi == len(good) - 1:
                continue
            if gi - 1 not in valid_panels or gi not in valid_panels:
                continue
            vc = 0.5 * (b[0] + b[1])
            hw = 0.045
            if b[1] - b[0] > 1.38:
                j0 = (cx + ux * (u - hw) + vx * (b[0] + 0.20), A + Bt * (u - hw - uc) + 0.006, cz + uz * (u - hw) + vz * (b[0] + 0.20))
                j1 = (cx + ux * (u + hw) + vx * (b[0] + 0.20), A + Bt * (u + hw - uc) + 0.006, cz + uz * (u + hw) + vz * (b[0] + 0.20))
                j2 = (cx + ux * (u + hw) + vx * (b[1] - 0.20), A + Bt * (u + hw - uc) + 0.006, cz + uz * (u + hw) + vz * (b[1] - 0.20))
                j3 = (cx + ux * (u - hw) + vx * (b[1] - 0.20), A + Bt * (u - hw - uc) + 0.006, cz + uz * (u - hw) + vz * (b[1] - 0.20))
                lj = [scene.to_local(*q) for q in (j0, j1, j2, j3)]
                scene.mesh.add_quad_auto_uv(lj[0], lj[1], lj[2], lj[3], "PlatformCurbJointDarkDE",
                                            uv_scale=1.0, force_up=True)
        w_lo = min(emitted_w) if emitted_w else 0.0
        w_hi = max(emitted_w) if emitted_w else 0.0
        try:
            print(f"  [platform] #{pi} {pname}: A={A:.3f} B={Bt*100:.2f}% dyg=[{info['dyg_min']:.2f},{info['dyg_max']:.2f}] "
                  f"dyr={('none' if info['dyr_min'] is None else f'[{info['dyr_min']:.3f},{info['dyr_max']:.3f}]')} "
                  f"panels={panels_emitted} (trimmed {panels_skipped}) w={w_lo:.2f}..{w_hi:.2f}", flush=True)
        except Exception:
            pass


def add_tram_rails_strip(scene, fsb_sector, strip_rect):
    """Embedded RM_TramRailSteel strips at road+0.014m following exact FSB rail polylines."""
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = strip_rect
    n_emit = 0
    for rail in fsb_sector.get("tram_rails", []):
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            x0, z0 = float(p0[0]), float(p0[2])
            x1, z1 = float(p1[0]), float(p1[2])
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if not (bx0 <= mx < bx1 and bz0 < mz <= bz1):
                continue
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 0.10:
                continue
            # subdivide long segments (Cycle 4: 7.5 m keeps rail beds smooth & halves rail vertices)
            nsub = max(1, int(math.ceil(L / 7.5)))
            for s in range(nsub):
                ta, tb = s / nsub, (s + 1) / nsub
                ax, az = x0 + dx * ta, z0 + dz * ta
                bx_, bz_ = x0 + dx * tb, z0 + dz * tb
                try:
                    def rlift(x, z):
                        if fsb.has_asphalt(x, z):
                            return float(fsb.surface_y(x, z, mode="road")) + 0.016
                        return float(fsb.surface_y(x, z, mode="max_ground")) + 0.016
                    ry0 = rlift(ax, az)
                    ry1 = rlift(bx_, bz_)
                except Exception:
                    continue
                sdx, sdz = bx_ - ax, bz_ - az
                sl = math.hypot(sdx, sdz) or 1.0
                nx, nz = -sdz / sl * 0.038, sdx / sl * 0.038
                a = scene.to_local(ax + nx, ry0, az + nz)
                b = scene.to_local(ax - nx, ry0, az - nz)
                c = scene.to_local(bx_ - nx, ry1, bz_ - nz)
                d = scene.to_local(bx_ + nx, ry1, bz_ + nz)
                verts_ok = True
                for vx_, vy_, vz_ in (a, b, c, d):
                    wx_ = vx_ + scene.anchor_x; wz_ = -vy_ + scene.anchor_z; wy_ = vz_ + scene.anchor_y
                    if fsb.has_asphalt(wx_, wz_):
                        ryy = float(fsb.surface_y(wx_, wz_, mode="road"))
                        if not (0.008 <= wy_ - ryy <= 0.036):
                            verts_ok = False
                            break
                if not verts_ok:
                    continue
                scene.mesh.add_quad_auto_uv(a, b, c, d, "RM_TramRailSteel", uv_scale=1.0, force_up=True)
                n_emit += 1
    return n_emit


def add_crosswalk_rm(scene, p0, p1, width=3.0, strip_rect=None):
    """German zebra crossing as RM_CrosswalkWhite decal bars at road+0.015m."""
    fsb = scene.fsb
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w = 0.50
    gap = 0.50
    n_bars = max(3, int(L / (bar_w + gap)))
    pitch = L / n_bars
    count = 0
    for b in range(n_bars):
        uc = (b + 0.5) * pitch
        ua, ub = uc - bar_w * 0.5, uc + bar_w * 0.5
        va, vb = -width * 0.5, width * 0.5
        pts = [(x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
               (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
               (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
               (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)]
        if strip_rect is not None:
            bx0, bx1, bz0, bz1 = strip_rect
            cxm = sum(p[0] for p in pts) / 4.0
            czm = sum(p[1] for p in pts) / 4.0
            if not (bx0 <= cxm < bx1 and bz0 < czm <= bz1):
                continue
        if not all(fsb.has_asphalt(q[0], q[1]) for q in pts):
            continue
        ys = [float(fsb.surface_y(q[0], q[1], mode="road")) + 0.015 for q in pts]
        if max(ys) - min(ys) > 0.22:
            continue
        loc = [scene.to_local(pts[i][0], ys[i], pts[i][1]) for i in range(4)]
        # ensure upward winding
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
        nz_up = e1[0] * e2[1] - e1[1] * e2[0]
        if nz_up < 0:
            loc = [loc[0], loc[3], loc[2], loc[1]]
            ys = [ys[0], ys[3], ys[2], ys[1]]
        scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], "RM_CrosswalkWhite", uv_scale=1.0, force_up=True)
        count += 1
    return count


def add_catenary_wires_strip(scene, fsb_sector, strip_rect, placed_masts):
    """Overhead contact wires above the two main tram tracks + messenger wire, droppers and
    Cycle 3 transverse span wires between opposite masts with tensioners/insulators."""
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = strip_rect
    n_emit = 0
    for rail in fsb_sector.get("tram_rails", []):
        if float(rail.get("length_m") or 0.0) < 180.0:
            continue
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            x0, z0 = float(p0[0]), float(p0[2])
            x1, z1 = float(p1[0]), float(p1[2])
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if not (bx0 <= mx < bx1 and bz0 < mz <= bz1):
                continue
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            nsub = max(1, int(math.ceil(L / 13.0)))
            for s in range(nsub):
                ta, tb = s / nsub, (s + 1) / nsub
                ax, az = x0 + dx * ta, z0 + dz * ta
                bx_, bz_ = x0 + dx * tb, z0 + dz * tb
                try:
                    y0 = float(fsb.surface_y(ax, az, mode="ground")) + 5.72
                    y1 = float(fsb.surface_y(bx_, bz_, mode="ground")) + 5.72
                except Exception:
                    try:
                        y0 = float(scene.ground_y(ax, az)) + 5.72
                        y1 = float(scene.ground_y(bx_, bz_)) + 5.72
                    except Exception:
                        continue
                sdx, sdz = bx_ - ax, bz_ - az
                sl = math.hypot(sdx, sdz) or 1.0
                nx, nz = -sdz / sl * 0.026, sdx / sl * 0.026
                # Cycle 4: single horizontal contact-wire ribbon (visible from street and overhead)
                a = scene.to_local(ax + nx, y0, az + nz)
                b = scene.to_local(ax - nx, y0, az - nz)
                c = scene.to_local(bx_ - nx, y1, bz_ - nz)
                d = scene.to_local(bx_ + nx, y1, bz_ + nz)
                scene.mesh.add_quad_auto_uv(a, b, c, d, "CatenaryWireDE", uv_scale=1.0, force_up=True)
                # messenger wire at +0.78m with slight catenary sag (single vertical ribbon)
                ym0 = y0 + 0.78; ym1 = y1 + 0.78
                mmx, mmz = (ax + bx_) * 0.5, (az + bz_) * 0.5
                ym_mid = 0.5 * (ym0 + ym1) - 0.10
                a = scene.to_local(ax, ym0 + 0.022, az); b = scene.to_local(ax, ym0 - 0.022, az)
                c = scene.to_local(mmx, ym_mid - 0.022, mmz); d = scene.to_local(mmx, ym_mid + 0.022, mmz)
                scene.mesh.add_quad_auto_uv(a, b, c, d, "CatenaryWireDE", uv_scale=1.0)
                a = scene.to_local(mmx, ym_mid + 0.022, mmz); b = scene.to_local(mmx, ym_mid - 0.022, mmz)
                c = scene.to_local(bx_, ym1 - 0.022, bz_); d = scene.to_local(bx_, ym1 + 0.022, bz_)
                scene.mesh.add_quad_auto_uv(a, b, c, d, "CatenaryWireDE", uv_scale=1.0)
                n_emit += 1
    # ---- transverse span wires between opposite masts (pairs within 26 m, crossing the tracks) ----
    masts = sorted(placed_masts, key=lambda m: (round(m[0] / 20.0), m[1]))
    used = set()
    for i in range(len(masts)):
        if i in used:
            continue
        mx, mz, gy = masts[i]
        best = None
        for j in range(i + 1, len(masts)):
            if j in used:
                continue
            ox, oz, ogy = masts[j]
            d = math.hypot(ox - mx, oz - mz)
            if 10.0 <= d <= 26.0:
                if best is None or d < best[0]:
                    best = (d, j)
        if best is None:
            continue
        j = best[1]
        used.add(i); used.add(j)
        ox, oz, ogy = masts[j]
        dx, dz = ox - mx, oz - mz
        d = math.hypot(dx, dz) or 1.0
        ux, uz = dx / d, dz / d
        # span wire at mast bracket height, with slight sag at mid
        ya = gy + 6.72; yb = ogy + 6.72
        ymid = 0.5 * (ya + yb) - 0.22
        nx, nz = -uz * 0.022, ux * 0.022
        m1x, m1z = 0.5 * (mx + ox), 0.5 * (mz + oz)
        for (ax_, az_, ay_, bx_, bz_, by_) in ((mx, mz, ya, m1x, m1z, ymid), (m1x, m1z, ymid, ox, oz, yb)):
            a = scene.to_local(ax_ + nx, ay_, az_ + nz); b = scene.to_local(ax_ - nx, ay_, az_ - nz)
            c = scene.to_local(bx_ - nx, by_, bz_ - nz); d_ = scene.to_local(bx_ + nx, by_, bz_ + nz)
            scene.mesh.add_quad_auto_uv(a, b, c, d_, "CatenaryWireDE", uv_scale=1.0)
            # Cycle 5: horizontal span ribbon omitted (vertical ribbon reads cleanly from street & keeps
            # span wires crisp while saving 8 verts/span segment)
        # tensioner / insulator drop hanger at both mast ends: double porcelain insulator bells
        for (ex, ez, egy, sgn_e) in ((mx, mz, gy, 1.0), (ox, oz, ogy, -1.0)):
            bx_, bz_ = ex + ux * 0.55, ez + uz * 0.55
            add_cyl_world(scene, bx_, bz_, egy + 6.40, egy + 6.66, 0.062, "PorcelainInsulatorDE", segs=5, cap_top=True)
            add_cyl_world(scene, bx_, bz_, egy + 6.66, egy + 6.90, 0.050, "PorcelainInsulatorDE", segs=5, cap_top=True)
            # Cycle 9: tensioner turnbuckle rod + clevis link back to bracket
            tx_ = ex + ux * (0.55 + 0.42 * sgn_e)
            tz_ = ez + uz * (0.55 + 0.42 * sgn_e)
            add_bar_lite(scene, 0.5 * (bx_ + tx_), egy + 6.78, 0.5 * (bz_ + tz_), math.atan2(uz, ux), 0.46, 0.055, 0.055, "GalvSteelDE")
            add_cyl_world(scene, tx_, tz_, egy + 6.70, egy + 6.88, 0.075, "GalvSteelDE", segs=5, cap_top=True)
        # mid-span dropper insulator + tensioner weight stack
        add_cyl_world(scene, m1x, m1z, ymid - 0.26, ymid - 0.06, 0.048, "PorcelainInsulatorDE", segs=5, cap_top=True)
        add_cyl_world(scene, m1x, m1z, ymid - 0.70, ymid - 0.42, 0.060, "SteelMastDarkDE", segs=5, cap_top=True)
    # vertical droppers from mast arm tips down to contact wire level (kept from Cycle 2)
    for (mx, mz, gy) in placed_masts:
        for ang in (0.0, 90.0):
            r = math.radians(ang)
            dx_, dz_ = math.cos(r) * 0.022, math.sin(r) * 0.022
            y_top = gy + 6.36
            y_bot = gy + 5.66
            a = scene.to_local(mx - dx_, y_bot, mz - dz_); b = scene.to_local(mx + dx_, y_bot, mz + dz_)
            c = scene.to_local(mx + dx_, y_top, mz + dz_); d = scene.to_local(mx - dx_, y_top, mz - dz_)
            scene.mesh.add_quad_auto_uv(a, b, c, d, "CatenaryWireDE", uv_scale=1.0)
    return n_emit


def add_bar_lite(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Low-poly beam: top quad + 2 side quads = 12 verts (vs 20 in add_oriented_bar)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners = [(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca) for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    yt, yb = wy + dy * 0.5, wy - dy * 0.5
    lt = [scene.to_local(cx_, yt, cz_) for cx_, cz_ in corners]
    lb = [scene.to_local(cx_, yb, cz_) for cx_, cz_ in corners]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, uv_scale=1.0, force_up=True)
    # two long sides only
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lt[1], lt[0], mat, uv_scale=1.0)
    scene.mesh.add_quad_auto_uv(lb[2], lb[3], lt[3], lt[2], mat, uv_scale=1.0)


def add_catenary_mast(scene, wx, wz, gy, near, nd, mast_idx=0):
    """Cycle 3 tapered octagonal steel catenary mast: concrete pedestal, tapered 6-sided shaft,
    bracket arm with registration arm, porcelain insulator bell, luminaire head."""
    h_top = 8.35 + (0.35 if mast_idx % 3 == 0 else 0.0)
    # concrete pedestal
    add_cyl_world(scene, wx, wz, gy - 0.55, gy + 0.36, 0.24, "concrete_conc", segs=6, cap_top=True)
    # tapered shaft: 2 stacked sections
    add_cyl_world(scene, wx, wz, gy + 0.36, gy + 4.60, 0.128, "SteelMastDarkDE", segs=6, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 4.60, gy + h_top, 0.096, "SteelMastDarkDE", segs=6, cap_top=True)
    yaw_arm = 0.0
    if near is not None and nd > 0.5:
        adx, adz = near[0] - wx, near[1] - wz
        al = math.hypot(adx, adz)
        ux_a, uz_a = adx / al, adz / al
        arm_len = min(5.6, max(3.2, nd + 0.4))
        ayaw = math.atan2(uz_a, ux_a)
        yaw_arm = ayaw
        # main bracket arm at +6.42
        add_bar_lite(scene, wx + ux_a * (arm_len * 0.5 - 0.10), gy + 6.42, wz + uz_a * (arm_len * 0.5 - 0.10),
                     ayaw, arm_len, 0.11, 0.10, "SteelMastDarkDE")
        # registration arm / steady tube toward rail at contact-wire height
        reg_x, reg_z = wx + ux_a * min(arm_len, nd), wz + uz_a * min(arm_len, nd)
        add_bar_lite(scene, 0.5 * (wx + reg_x), gy + 6.16, 0.5 * (wz + reg_z),
                     ayaw, max(1.6, min(arm_len, nd)), 0.05, 0.05, "GalvSteelDE")
        # porcelain insulator bell at arm root (6-seg, top cap)
        add_cyl_world(scene, wx + ux_a * 1.05, wz + uz_a * 1.05, gy + 6.48, gy + 6.74, 0.082, "PorcelainInsulatorDE", segs=6, cap_top=True)
        # luminaire head at arm tip
        tipx, tipz = wx + ux_a * (arm_len - 0.10), wz + uz_a * (arm_len - 0.10)
        add_bar_lite(scene, tipx, gy + 6.34, tipz, ayaw, 0.72, 0.26, 0.12, "plinth_dark_de")


def add_shelter_lite(scene, pos_xz, yaw_deg=0.0, bays=2):
    """Cycle 5 bespoke glass tram shelter (~210 verts vs ~500 in mapkit.add_bus_shelter).
    Drops the 42.9 KiB precast-block texture (block_warm_de) and keeps the German dark-steel
    cantilever canopy, translucent safety-glass back/end panes, timber bench and info lightbox.
    Local frame matches add_oriented_box: u along (cos, sin), v along (-sin, cos)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    L = bays * 2.65
    D = 1.65
    H = 2.55
    hx = L * 0.5 - 0.15
    hy = D * 0.5 - 0.12
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)

    def W(u, v, y):
        return (wx + u * cu - v * su, y, wz + u * su + v * cu)

    # lowest ground under the footprint so posts never hover on the 2.3% Allee slope
    gs = [float(scene.ground_y(*W(sx, sy, 0.0)[::2])) for sx in (-hx, 0.0, hx) for sy in (-hy, hy)]
    gmin = min(gs)
    gmax = max(gs)
    y_bot = gmin - 0.30
    frame = "plinth_dark_de"
    roof = "GalvSteelDE"
    glass = "BusShelterGlassDE"
    # 4 corner posts + 1 mid back post
    for u_, v_ in ((-hx, -hy), (hx, -hy), (-hx, hy), (hx, hy), (0.0, hy)):
        cx_, _, cz_ = W(u_, v_, 0.0)
        add_bar_lite(scene, cx_, 0.5 * (y_bot + gmax + H), cz_, r, 0.09, 0.09, (gmax + H) - y_bot, frame)
    # top cross beams at the two ends
    for u_ in (-hx, hx):
        cx_, _, cz_ = W(u_, 0.0, 0.0)
        add_bar_lite(scene, cx_, gmax + H - 0.02, cz_, r + math.pi * 0.5, D + 0.10, 0.09, 0.09, frame)
    # cantilevered canopy roof: top + underside + front fascia (+v = street side, slight fall)
    e = hx + 0.20
    yf, yb = gmax + H + 0.02, gmax + H + 0.12
    xf, zf = W(-e, -hy - 0.32, 0.0)[0], W(-e, -hy - 0.32, 0.0)[2]
    add_quad_world(scene, W(-e, -hy - 0.32, yf), W(e, -hy - 0.32, yf), W(e, hy + 0.22, yb), W(-e, hy + 0.22, yb),
                   roof, uv_scale=1.5, expected_n=(0, 1, 0))
    add_quad_world(scene, W(-e, -hy - 0.32, yf - 0.08), W(e, -hy - 0.32, yf - 0.08), W(e, hy + 0.22, yb - 0.08), W(-e, hy + 0.22, yb - 0.08),
                   frame, uv_scale=1.5, expected_n=(0, -1, 0))
    add_quad_world(scene, W(-e, -hy - 0.32, yf), W(e, -hy - 0.32, yf), W(e, -hy - 0.32, yf - 0.08), W(-e, -hy - 0.32, yf - 0.08),
                   roof, uv_scale=1.5, expected_n=(su, 0, -cu))
    # back safety-glass pane (thin box) + top/bottom rails + mid mullion
    by = hy
    yg0, yg1 = gmax + 0.34, gmax + H - 0.10
    bx_, _, bz_ = W(0.0, by, 0.0)
    add_oriented_box(scene, bx_, bz_, yaw_deg, -(hx - 0.04), hx - 0.04, yg0, yg1, -0.016, 0.016, glass, skip_bottom=False)
    for yy in (yg0 - 0.05, yg1 + 0.02):
        add_bar_lite(scene, bx_, yy, bz_, yaw_deg, L - 0.18, 0.05, 0.07, frame)
    add_bar_lite(scene, bx_, 0.5 * (yg0 + yg1), bz_, yaw_deg, 0.06, 0.06, yg1 - yg0, frame)
    # end glass screen on the -u end
    ex_, _, ez_ = W(-hx, 0.0, 0.0)
    add_oriented_box(scene, ex_, ez_, yaw_deg, -0.016, 0.016, yg0, yg1, -(hy - 0.10), hy - 0.10, glass, skip_bottom=False)
    add_bar_lite(scene, ex_, yg0 - 0.05, ez_, yaw_deg + math.pi * 0.5, D - 0.16, 0.05, 0.07, frame)
    # interior timber bench along back wall on steel legs
    sx_, _, sz_ = W(0.0, by - 0.32, 0.0)
    add_bar_lite(scene, sx_, gmax + 0.45, sz_, yaw_deg, L - 0.80, 0.40, 0.07, "BenchWoodDE")
    for u_ in (-hx + 0.65, hx - 0.65):
        lx_, _, lz_ = W(u_, by - 0.32, 0.0)
        add_bar_lite(scene, lx_, 0.5 * (y_bot + gmax + 0.42), lz_, yaw_deg + math.pi * 0.5, 0.34, 0.07, (gmax + 0.42) - y_bot, frame)
    # illuminated info lightbox on the +u end
    ix_, _, iz_ = W(hx - 0.55, by - 0.06, 0.0)
    add_oriented_box(scene, ix_, iz_, yaw_deg, -0.24, 0.24, gmax + 1.05, gmax + 1.95, -0.07, 0.07, frame)
    add_quad_world(scene, W(hx - 0.76, by - 0.135, gmax + 1.12), W(hx - 0.34, by - 0.135, gmax + 1.12),
                   W(hx - 0.34, by - 0.135, gmax + 1.88), W(hx - 0.76, by - 0.135, gmax + 1.88),
                   "LampLightDE", uv_scale=0.6, expected_n=(-su, 0, cu))
    scene.register_collision_box(f"{scene.name}_shelter_{len(scene.collision_boxes) + 1:02d}", "bus_shelter",
                                 wx, wz, L, D, float(yaw_deg), gmin, H + 0.1)


def add_tram_stop_furniture(scene, fsb_sector, spot_fn, strip_rect, placed_masts_out):
    """Place shelters, NVV pylons, masts along corridor + stop areas inside this strip."""
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = strip_rect

    def in_strip(x, z, pad=1.5):
        return bx0 + pad <= x <= bx1 - pad and bz0 + pad <= z <= bz1 - pad

    # Shelters (same verified clear spots as cycle 1 + extras where clear)
    shelter_specs = [
        ((3548.0, -6737.0), 12.0), ((3524.5, -6766.0), 192.0),
        ((3924.8, -6708.0), 8.0), ((3884.0, -6724.2), 188.0),
        ((4022.0, -6703.0), 8.0),
    ]
    pylon_specs = [
        (3544.0, -6737.5, 10.0), (3518.0, -6766.0, 190.0),
        (3906.0, -6710.0, 8.0), (3936.0, -6709.0, 8.0), (3860.0, -6727.5, 188.0),
        (4006.0, -6703.8, 8.0), (3972.0, -6705.4, 8.0),
    ]
    for sh_pos, yaw in shelter_specs:
        if not in_strip(sh_pos[0], sh_pos[1], 2.0):
            continue
        sp = spot_fn(sh_pos[0], sh_pos[1], pad=1.3, max_r=16.0)
        if sp:
            try:
                add_shelter_lite(scene, sp, yaw_deg=yaw, bays=2)
            except Exception as exc:
                print(f"  [warn] shelter skipped: {exc}")
    for px, pz, yaw in pylon_specs:
        if not in_strip(px, pz, 0.5):
            continue
        sp = spot_fn(px, pz, pad=0.75, max_r=9.0)
        if sp:
            try:
                add_nvv_pylon_lite(scene, sp[0], sp[1], yaw_deg=yaw)
            except Exception as exc:
                print(f"  [warn] nvv pylon skipped: {exc}")

    # Corridor mast candidates: generated every ~30m along rails + explicit stops
    corridor_pts = []
    for rail in fsb_sector.get("tram_rails", []):
        if float(rail.get("length_m") or 0.0) < 180.0:
            continue
        pts = rail.get("pts") or []
        # sample polyline every ~30m on both sides
        acc = 0.0
        for i in range(len(pts) - 1):
            x0, z0 = float(pts[i][0]), float(pts[i][2])
            x1, z1 = float(pts[i + 1][0]), float(pts[i + 1][2])
            seg = math.hypot(x1 - x0, z1 - z0)
            acc += seg
            if acc >= 36.0:
                acc = 0.0
                mx, mz = x1, z1
                if not (bx0 - 2 <= mx <= bx1 + 2 and bz0 - 2 <= mz <= bz1 + 2):
                    continue
                dx, dz = x1 - x0, z1 - z0
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L, dx / L
                # try both sides at ~7 m
                corridor_pts.append((mx + nx * 7.0, mz + nz * 7.0, mx, mz))
                corridor_pts.append((mx - nx * 7.0, mz - nz * 7.0, mx, mz))
    # explicit near-stop masts (trimmed to ~18m pitch)
    explicit_masts = [
        (3520.0, -6742.0), (3560.0, -6740.0), (3602.0, -6742.0),
        (3834.0, -6716.0), (3872.0, -6712.0), (3910.0, -6708.0), (3950.0, -6704.0), (3992.0, -6700.0),
        (4030.0, -6697.0), (4070.0, -6694.0), (4110.0, -6691.0), (4150.0, -6688.0),
        (4190.0, -6685.0), (4226.0, -6682.0),
    ]
    rail_lookup = []
    for rail in fsb_sector.get("tram_rails", []):
        if float(rail.get("length_m") or 0.0) > 180.0:
            for p in rail.get("pts") or []:
                rail_lookup.append((float(p[0]), float(p[2])))
    cand_masts = []
    for mx, mz in explicit_masts:
        if in_strip(mx, mz, 1.0):
            cand_masts.append((mx, mz))
    for mx, mz, rx, rz in corridor_pts:
        if in_strip(mx, mz, 1.0):
            cand_masts.append((mx, mz))
    placed_local = []
    mast_idx = 0
    for mx, mz in cand_masts:
        sp = spot_fn(mx, mz, pad=0.8, max_r=10.0, sep=5.0)
        if not sp:
            continue
        if any(math.hypot(sp[0] - a[0], sp[1] - a[1]) < 13.0 for a in placed_local):
            continue
        # nearest rail point for arm direction
        near = None
        nd = 1e9
        for rx, rz in rail_lookup:
            d2 = math.hypot(rx - sp[0], rz - sp[1])
            if d2 < nd:
                nd = d2
                near = (rx, rz)
        gy = float(scene.ground_y(sp[0], sp[1]))
        add_catenary_mast(scene, sp[0], sp[1], gy, near, nd, mast_idx)
        mast_idx += 1
        placed_local.append((sp[0], sp[1], gy))
        placed_masts_out.append((sp[0], sp[1], gy))
        # small mast ID / warning plate + concrete pedestal micro-detail already in add_catenary_mast
    # catenary wire links between consecutive placed masts if within 48m (+ Cycle 10/11 feeder circuits)
    feeder_arms_done = set()
    for i in range(len(placed_local) - 1):
        a, b = placed_local[i], placed_local[i + 1]
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        if dist > 46.0 or dist < 2.0:
            continue
        ya = a[2] + 6.20
        yb = b[2] + 6.20
        dx, dz = b[0] - a[0], b[1] - a[1]
        nx, nz = -dz / dist * 0.03, dx / dist * 0.03
        add_quad_world(scene, (a[0] + nx, ya, a[1] + nz), (b[0] + nx, yb, b[1] + nz),
                       (b[0] + nx, yb + 0.06, b[1] + nz), (a[0] + nx, ya + 0.06, a[1] + nz),
                       "CatenaryWireDE", expected_n=(0, -1, 0))
        # Cycle 10/11: twin high-level feeder circuits (top pin wire gy+7.78 with sag + side-bracket wire
        # gy+7.32 offset laterally) on every mast span, with cross-arms + pin insulators.
        fa, fb = a[2] + 7.78, b[2] + 7.78
        fm = 0.5 * (fa + fb) - 0.14
        mx_, mz_ = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        for (p0x, p0y, p0z, p1x, p1y, p1z) in ((a[0], fa, a[1], mx_, fm, mz_), (mx_, fm, mz_, b[0], fb, b[1])):
            add_quad_world(scene, (p0x - nx, p0y, p0z - nz), (p0x + nx, p0y, p0z + nz),
                           (p1x + nx, p1y, p1z + nz), (p1x - nx, p1y, p1z - nz),
                           "CatenaryWireDE", uv_scale=1.0, expected_n=(0, -1, 0))
        # second parallel feeder circuit on side bracket (gy+7.36, lateral offset 0.42 m, sag 0.10 m)
        sa, sb = a[2] + 7.36, b[2] + 7.36
        sm = 0.5 * (sa + sb) - 0.10
        ox_, oz_ = -dz / dist * 0.42, dx / dist * 0.42
        for (p0x, p0y, p0z, p1x, p1y, p1z) in ((a[0] + ox_, sa, a[1] + oz_, mx_ + ox_, sm, mz_ + oz_),
                                               (mx_ + ox_, sm, mz_ + oz_, b[0] + ox_, sb, b[1] + oz_)):
            add_quad_world(scene, (p0x - nx, p0y, p0z - nz), (p0x + nx, p0y, p0z + nz),
                           (p1x + nx, p1y, p1z + nz), (p1x - nx, p1y, p1z - nz),
                           "CatenaryWireDE", uv_scale=1.0, expected_n=(0, -1, 0))
        # alternating feeder cross-arms + top pin insulators on each mast of the span (once per mast)
        for mi_, (mx2, mz2, gy2) in ((i, a), (i + 1, b)):
            if mi_ in feeder_arms_done:
                continue
            feeder_arms_done.add(mi_)
            add_bar_lite(scene, mx2, gy2 + 8.35, mz2, 0.0, 0.95, 0.07, 0.07, "SteelMastDarkDE")
            add_bar_lite(scene, mx2 + ox_ * 0.48, gy2 + 7.52, mz2 + oz_ * 0.48,
                         math.atan2(dz, dx) + math.pi * 0.5, 0.42, 0.06, 0.06, "SteelMastDarkDE")
            add_cyl_world(scene, mx2, mz2, gy2 + 8.00, gy2 + 8.24, 0.055, "PorcelainInsulatorDE", segs=5, cap_top=True)


# ==============================================================================
# Curbs, props, trees
# ==============================================================================
def add_custom_curb(scene, pts_xz, width=0.26, curb_h=0.12, block_rect=None):
    if len(pts_xz) < 2:
        return 0
    added = 0
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 3.6:
            continue
        if block_rect is not None:
            bx0, bx1, bz0, bz1 = block_rect
            if not (bx0 + 1.2 <= x0 <= bx1 - 1.2 and bz0 + 1.2 <= z0 <= bz1 - 1.2
                    and bx0 + 1.2 <= x1 <= bx1 - 1.2 and bz0 + 1.2 <= z1 <= bz1 - 1.2):
                continue
        ok = True
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            if _near_asphalt(scene, px, pz, 0.30):
                ok = False
                break
        if not ok:
            continue
        ux0, uz0 = (x1 - x0) / L, (z1 - z0) / L
        x0s, z0s = x0 + ux0 * 0.18, z0 + uz0 * 0.18
        x1s, z1s = x1 - ux0 * 0.18, z1 - uz0 * 0.18
        Ls = L - 0.36
        g0 = float(scene.ground_y(x0s, z0s))
        g1 = float(scene.ground_y(x1s, z1s))
        if abs(g1 - g0) / max(1.0, Ls) > 0.03:
            continue
        x0, z0, x1, z1 = x0s, z0s, x1s, z1s
        L = Ls
        ux, uz = ux0, uz0
        nx, nz = -uz, ux
        hw = width * 0.5
        y_top = max(g0, g1) + curb_h
        y_bot = min(g0, g1) - 0.45

        def pt(px, pz, side, y):
            return (px + nx * side * hw, y, pz + nz * side * hw)

        s0L = pt(x0, z0, -1.0, y_bot); s0R = pt(x0, z0, +1.0, y_bot)
        s1L = pt(x1, z1, -1.0, y_bot); s1R = pt(x1, z1, +1.0, y_bot)
        t0L = pt(x0, z0, -1.0, y_top); t0R = pt(x0, z0, +1.0, y_top)
        t1L = pt(x1, z1, -1.0, y_top); t1R = pt(x1, z1, +1.0, y_top)

        def L_(q):
            return scene.to_local(*q)

        scene.mesh.add_quad_auto_uv(L_(t0L), L_(t0R), L_(t1R), L_(t1L), "BordsteinGranitDE", force_up=True)
        scene.mesh.add_quad_auto_uv(L_(s0L), L_(s1L), L_(t1L), L_(t0L), "BordsteinGranitDE")
        scene.mesh.add_quad_auto_uv(L_(s0R), L_(t0R), L_(t1R), L_(s1R), "BordsteinGranitDE")
        # Cycle 4: end caps omitted (buried 0.45 m below ground; saves 8 verts per 3.6 m block)
        added += 1
    return added


def add_osm_curbs(scene, osm_streets, block_rect, offset_m=3.2):
    bx0, bx1, bz0, bz1 = block_rect
    total = 0
    for st in osm_streets:
        pts = st.get("geometry_world") or []
        if len(pts) < 2:
            continue
        fpts = [(float(p[0]), float(p[1])) for p in pts
                if bx0 + 2.0 <= p[0] <= bx1 - 2.0 and bz0 + 2.0 <= p[1] <= bz1 - 2.0]
        if len(fpts) < 2:
            continue
        for side in (1, -1):
            try:
                epts = []
                for i in range(len(fpts)):
                    if i == 0:
                        dx, dz = fpts[1][0] - fpts[0][0], fpts[1][1] - fpts[0][1]
                    elif i == len(fpts) - 1:
                        dx, dz = fpts[-1][0] - fpts[-2][0], fpts[-1][1] - fpts[-2][1]
                    else:
                        dx, dz = fpts[i + 1][0] - fpts[i - 1][0], fpts[i + 1][1] - fpts[i - 1][1]
                    L = math.hypot(dx, dz) or 1.0
                    ex = fpts[i][0] - dz / L * side * offset_m
                    ez = fpts[i][1] + dx / L * side * offset_m
                    if not (bx0 + 1.4 <= ex <= bx1 - 1.4 and bz0 + 1.4 <= ez <= bz1 - 1.4):
                        epts.append(None)
                        continue
                    if _near_asphalt(scene, ex, ez, 0.45):
                        epts.append(None)
                        continue
                    epts.append((ex, ez))
                run = []
                runs = []
                for q in epts + [None]:
                    if q is None:
                        if len(run) >= 2:
                            runs.append(run)
                        run = []
                    else:
                        run.append(q)
                for run_pts in runs:
                    tot_l = sum(math.hypot(run_pts[i + 1][0] - run_pts[i][0], run_pts[i + 1][1] - run_pts[i][1])
                                for i in range(len(run_pts) - 1))
                    if tot_l < 8.0:
                        continue
                    simp = [run_pts[0]]
                    for q in run_pts[1:-1]:
                        if math.hypot(q[0] - simp[-1][0], q[1] - simp[-1][1]) >= 8.0:
                            simp.append(q)
                    if math.hypot(run_pts[-1][0] - simp[-1][0], run_pts[-1][1] - simp[-1][1]) >= 3.0:
                        simp.append(run_pts[-1])
                    if len(simp) >= 2:
                        total += add_custom_curb(scene, simp, width=0.26, curb_h=0.12, block_rect=block_rect)
            except Exception as exc:
                print(f"  [warn] curb: {exc}")
    return total


def add_stvo_sign_local(scene, pos_xz, yaw, code="Z205", height=2.2):
    from mapkit import props as _mkprops
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = float(scene.ground_y(wx, wz))
    rad = math.radians(float(yaw))
    fx, fz = math.cos(rad), -math.sin(rad)
    tx, tz = -fz, fx
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + float(height) + 0.05, 0.032, "GalvSteelDE", segs=8)
    pw = 0.70 if code in ("Z205", "Z101") else 0.64
    ph = 0.64 if code in ("Z205", "Z101") else 0.62
    hw, hh = pw * 0.5, ph * 0.5
    cy = gy + float(height) - 0.38
    u0, v0, u1, v1 = _mkprops.STVO_ATLAS_UV.get(code, (0.0, 0.50, 0.25, 1.00))

    def P(su, sy, sn):
        return (wx + tx * su + fx * sn, cy + sy, wz + tz * su + fz * sn)

    front_d = 0.040
    back_d = 0.016
    add_sign_quad(scene, P(-hw, -hh, front_d), P(hw, -hh, front_d), P(hw, hh, front_d), P(-hw, hh, front_d),
                  "StvoSignsAtlasDE", expected_n=(fx, 0, fz), u0=u0, v0=v0, u1=u1, v1=v1)
    add_quad_world(scene, P(hw, -hh, back_d), P(-hw, -hh, back_d), P(-hw, hh, back_d), P(hw, hh, back_d),
                   "SignBackDE", expected_n=(-fx, 0, -fz))
    add_quad_world(scene, P(-hw, hh, front_d), P(hw, hh, front_d), P(hw, hh, back_d), P(-hw, hh, back_d),
                   "SignBackDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-hw, -hh, front_d), P(hw, -hh, front_d), P(hw, -hh, back_d), P(-hw, -hh, back_d),
                   "SignBackDE", expected_n=(0, -1, 0))
    add_quad_world(scene, P(-hw, -hh, front_d), P(-hw, hh, front_d), P(-hw, hh, back_d), P(-hw, -hh, back_d),
                   "SignBackDE", expected_n=(-tx, 0, -tz))
    add_quad_world(scene, P(hw, -hh, front_d), P(hw, hh, front_d), P(hw, hh, back_d), P(hw, -hh, back_d),
                   "SignBackDE", expected_n=(tx, 0, tz))
    for dy_c in (-0.16, 0.16):
        add_world_box(scene, wx - 0.045, cy + dy_c - 0.022, wz - 0.045,
                      wx + 0.045, cy + dy_c + 0.022, wz + 0.045, "GalvSteelDE")


def make_safe_checker(scene, block_rect, gt_buildings):
    bx0, bx1, bz0, bz1 = block_rect
    fsb = scene.fsb
    used = []

    def in_building(x, z, pad=0.6):
        for b in gt_buildings:
            poly = b.get("polygon_world") or []
            if not poly:
                continue
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            if min(xs) - pad <= x <= max(xs) + pad and min(zs) - pad <= z <= max(zs) + pad:
                return True
        return False

    def spot(wx, wz, pad=0.85, max_r=9.0, clear_bld=True, sep=0.85):
        def ok(x, z):
            if not (bx0 + 1.2 <= x <= bx1 - 1.2 and bz0 + 1.2 <= z <= bz1 - 1.2):
                return False
            if fsb.has_asphalt_pad(x, z, pad=pad) or scene.is_asphalt(x, z):
                return False
            if clear_bld and in_building(x, z, pad=0.55):
                return False
            if sep > 0 and any(math.hypot(x - ux, z - uz) < sep for ux, uz in used):
                return False
            return True

        cand = None
        if ok(wx, wz):
            cand = (wx, wz)
        else:
            for r in (0.8, 1.5, 2.3, 3.2, 4.3, 5.6, 7.2, max_r):
                for k in range(12):
                    a = math.tau * k / 12.0
                    tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
                    if ok(tx, tz):
                        cand = (tx, tz)
                        break
                if cand:
                    break
        if cand and sep > 0:
            used.append(cand)
        return cand
    return spot


def add_bench_lite(scene, wx, wz, yaw_deg=0.0, length=1.80):
    """Cycle 4 lightweight German park bench (~84 verts vs 160): 3 timber seat slats (top+underside),
    2 backrest slats (double-sided), 2 slim steel side frames (leg + back post bars)."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v, y):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)

    hl = length * 0.5
    # Cycle 4: sample terrain under the bench footprint so legs always bury into the lowest ground
    # (prevents levitation on sloped Allee / side-street verges).
    gsamp = [gy]
    for su_ in (-hl, 0.0, hl):
        for sv_ in (-0.30, 0.30):
            gsamp.append(float(scene.ground_y(wx + su_ * cu + sv_ * vu, wz + su_ * su + sv_ * vv)))
    gmin = min(gsamp)
    gy = gmin + 0.06
    # two merged seat boards (wider slats) top + underside
    for (v0, v1) in ((-0.25, -0.03), (0.00, 0.23)):
        add_quad_world(scene, P(-hl, v0, gy + 0.45), P(hl, v0, gy + 0.45),
                       P(hl, v1, gy + 0.45), P(-hl, v1, gy + 0.45), "BenchWoodDE", uv_scale=0.8, expected_n=(vu, 1.0, vv))
        add_quad_world(scene, P(-hl, v0, gy + 0.405), P(hl, v0, gy + 0.405),
                       P(hl, v1, gy + 0.405), P(-hl, v1, gy + 0.405), "BenchWoodDE", uv_scale=0.8, expected_n=(vu, -1.0, vv))
    # backrest slats (2 strips tilted back)
    for (y0, y1) in ((0.58, 0.72), (0.76, 0.88)):
        vb0 = 0.26 + (y0 - 0.45) * 0.18
        vb1 = 0.26 + (y1 - 0.45) * 0.18
        add_quad_world(scene, P(-hl, vb0, gy + y0), P(hl, vb0, gy + y0),
                       P(hl, vb1, gy + y1), P(-hl, vb1, gy + y1), "BenchWoodDE", uv_scale=0.8,
                       expected_n=(0.0, 0.6, 1.0) if abs(vv) < abs(vu) else (0.6, 0.6, 0.0))
        add_quad_world(scene, P(-hl, vb0 + 0.03, gy + y0), P(hl, vb0 + 0.03, gy + y0),
                       P(hl, vb1 + 0.03, gy + y1), P(-hl, vb1 + 0.03, gy + y1), "BenchWoodDE", uv_scale=0.8,
                       expected_n=(0.0, -0.6, -1.0) if abs(vv) < abs(vu) else (-0.6, -0.6, 0.0))
    # two slim steel side frames: legs + back posts buried into ground (bars: 12 verts each)
    for sgn in (-1.0, 1.0):
        ux = sgn * (hl - 0.12)
        bx0, bz0 = wx + ux * cu, wz + ux * su
        # front leg + seat carrier from ground -0.52 up to seat height (centred ~mid)
        add_bar_lite(scene, bx0, gy + 0.02, bz0, r, 0.05, 0.50, 0.98, "BenchSteelDE")
        # back post from ground -0.52 up to top of backrest
        add_bar_lite(scene, bx0 + 0.30 * vu, gy + 0.20, bz0 + 0.30 * vv, r, 0.05, 0.08, 1.30, "BenchSteelDE")


def add_litter_bin(scene, wx, wz, yaw_deg=0.0):
    """Cycle 4 lightweight German public litter bin on short post (~30 verts)."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.32, gy + 0.72, 0.042, "GalvSteelDE", segs=5, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 0.58, gy + 1.12, 0.19, "BinGreenDE", segs=6, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 1.10, gy + 1.16, 0.21, "plinth_dark_de", segs=6, cap_top=True)


def add_planter_lite(scene, wx, wz, seed=42, r=0.78, h=0.60):
    """Cycle 4 lightweight precast hexagonal concrete planter with soil + crossed foliage cards (~52 verts vs 296).
    Uses shared vertices (single connected grounded component) + already-loaded BotanicalLeafMaskDE."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=1.05) or scene.is_asphalt(wx, wz):
        return False
    gy = float(scene.ground_y(wx, wz))
    mesh = scene.mesh
    phase = math.radians(30.0)
    rng = random.Random(int(seed))

    def lpt(rad, y, k):
        ang = phase + k * math.tau / 6.0
        return scene.to_local(wx + rad * math.cos(ang), y, wz + rad * math.sin(ang))

    ring_b = [mesh.add_vert(*lpt(r * 0.74, gy - 0.22, k)) for k in range(6)]
    ring_m = [mesh.add_vert(*lpt(r * 0.97, gy + h - 0.10, k)) for k in range(6)]
    ring_t = [mesh.add_vert(*lpt(r, gy + h, k)) for k in range(6)]
    ring_i = [mesh.add_vert(*lpt(r * 0.86, gy + h - 0.02, k)) for k in range(6)]
    ring_s = [mesh.add_vert(*lpt(r * 0.80, gy + h - 0.16, k)) for k in range(6)]
    c_soil = mesh.add_vert(*scene.to_local(wx, gy + h - 0.12, wz))
    for k in range(6):
        kn = (k + 1) % 6
        # outer tapered wall: two bands using shared rings
        mesh.add_face((ring_b[k], ring_b[kn], ring_m[kn], ring_m[k]), "concrete_conc",
                      uvs=[(0.0, 0.0), (0.8, 0.0), (0.8, 0.45), (0.0, 0.45)], smooth=True)
        mesh.add_face((ring_m[k], ring_m[kn], ring_t[kn], ring_t[k]), "concrete_conc",
                      uvs=[(0.0, 0.45), (0.8, 0.45), (0.8, 0.60), (0.0, 0.60)], smooth=False)
        # rim top
        mesh.add_face((ring_t[k], ring_t[kn], ring_i[kn], ring_i[k]), "concrete_conc",
                      uvs=[(0.0, 0.0), (0.4, 0.0), (0.4, 0.15), (0.0, 0.15)], smooth=False)
        # inner bowl wall
        mesh.add_face((ring_i[k], ring_i[kn], ring_s[kn], ring_s[k]), "concrete_conc",
                      uvs=[(0.0, 0.0), (0.4, 0.0), (0.35, 0.2), (0.0, 0.2)], smooth=False)
        # soil fan
        mesh.add_face((c_soil, ring_s[k], ring_s[kn]), "BaumscheibeSoilDE", uvs=[(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)], smooth=False)
    # 3 crossed foliage cards above soil (already-loaded alpha MASK botanical texture)
    cy = gy + h + 0.14
    c_loc = scene.to_local(wx, cy, wz)
    for ci in range(3):
        ang = rng.uniform(0, math.pi)
        u_vec = (math.cos(ang) * 0.42, 0.30, math.sin(ang) * 0.42)
        scene.add_foliage_card(c_loc, u_vec, (0.0, 0.34, 0.0), 0.48, 0.36, mat_name="BotanicalLeafMaskDE")
    return True


def add_bollard_lite(scene, wx, wz, mat="BollardSteelDE", height=0.92):
    """Lightweight German drop-post/pedestrian bollard (~26 verts vs 456)."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + height, 0.055, mat, segs=6, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + height - 0.22, gy + height - 0.10, 0.064, "ReflectBandDE", segs=6, cap_top=False)


def add_postbox_lite(scene, wx, wz, yaw_deg=0.0):
    """Lightweight German yellow Deutsche Post letter box on post (~56 verts vs 810)."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + 0.52, 0.036, "GalvSteelDE", segs=6, cap_top=False)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.24, 0.24, gy + 0.50, gy + 1.22, -0.17, 0.17, "PostBoxYellowDE")
    add_oriented_box(scene, wx, wz, yaw_deg, -0.26, 0.26, gy + 1.22, gy + 1.28, -0.19, 0.19, "plinth_dark_de")
    # dark letter slot + collection-time plate on front (-v) face
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    for (du, dy0, dy1, mat, vv_off) in ((0.12, 1.02, 1.10, "DarkDoorDE", 0.175), (-0.08, 0.66, 0.86, "NoticeBoardDE", 0.173)):
        p0 = (wx + du * cu - vv_off * vu, gy + dy0, wz + du * su - vv_off * vv)
        p1 = (wx + (du - 0.26) * cu - vv_off * vu, gy + dy0, wz + (du - 0.26) * su - vv_off * vv)
        p2 = (wx + (du - 0.26) * cu - vv_off * vu, gy + dy1, wz + (du - 0.26) * su - vv_off * vv)
        p3 = (wx + du * cu - vv_off * vu, gy + dy1, wz + du * su - vv_off * vv)
        add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=0.6, expected_n=(-vu, 0.0, -vv))


def add_nvv_pylon_lite(scene, wx, wz, yaw_deg=0.0):
    """Cycle 3 lightweight German NVV/KVG tram-stop totem (~96 verts vs 894): galvanized post,
    concrete foot, double-sided timetable vitrine + H-stop sign + grey base skirt."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + 0.20, 0.16, "concrete_conc", segs=6, cap_top=True)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.045, 0.045, gy + 0.15, gy + 3.42, -0.045, 0.045, "GalvSteelDE")
    # vitrine/timetable case on the pole (double-sided textured sign)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, y, v):
        return (wx + u * cu + v * vu, y, wz + u * su + v * vv)

    # main case backing (thin box)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.30, 0.30, gy + 1.42, gy + 2.68, -0.075, 0.075, "FurnDE_AnthraciteSteel")
    # timetable face on both +v/-v faces
    for sgn in (1.0, -1.0):
        vv_off = sgn * 0.079
        p0 = P(-0.255, gy + 1.48, vv_off); p1 = P(0.255, gy + 1.48, vv_off)
        p2 = P(0.255, gy + 2.34, vv_off); p3 = P(-0.255, gy + 2.34, vv_off)
        add_sign_quad(scene, p0, p1, p2, p3, "FurnDE_NVV_Timetable", expected_n=(vu * sgn, 0.0, vv * sgn))
        # green/blue header band
        h0 = P(-0.255, gy + 2.38, vv_off); h1 = P(0.255, gy + 2.38, vv_off)
        h2 = P(0.255, gy + 2.62, vv_off); h3 = P(-0.255, gy + 2.62, vv_off)
        add_quad_world(scene, h0, h1, h2, h3, "FurnDE_HSign" if False else "FurnDE_NVV_SubSign", uv_scale=0.8, expected_n=(vu * sgn, 0.0, vv * sgn))
    # H-stop roundel on top of mast (both sides) using extruded small box face
    add_oriented_box(scene, wx, wz, yaw_deg, -0.025, 0.025, gy + 2.98, gy + 3.52, -0.24, 0.24, "GalvSteelDE")
    hy0, hy1, hw2 = gy + 3.05, gy + 3.45, 0.20
    for sgn in (1.0, -1.0):
        vv_off = sgn * 0.028
        q0 = P(-hw2, hy0, vv_off); q1 = P(hw2, hy0, vv_off); q2 = P(hw2, hy1, vv_off); q3 = P(-hw2, hy1, vv_off)
        add_quad_world(scene, q0, q1, q2, q3, "FurnDE_HSign", uv_scale=0.5, expected_n=(vu * sgn, 0.0, vv * sgn))
    # stop-name blade perpendicular under H sign
    add_oriented_box(scene, wx, wz, yaw_deg, -0.42, 0.42, gy + 2.72, gy + 2.90, -0.02, 0.02, "FurnDE_NVV_SubSign")


def add_traffic_signal_de(scene, wx, wz, yaw_deg=0.0):
    """German traffic signal (3-aspect head + pedestrian head) on galvanized pole (~120 verts total)."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.40, gy + 3.55, 0.055, "GalvSteelDE", segs=6, cap_top=True)
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + 0.32, 0.115, "SteelMastDarkDE", segs=6, cap_top=True)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    # 3-aspect housing facing -v (towards oncoming traffic along +v?)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.17, 0.17, gy + 2.62, gy + 3.62, -0.10, 0.22, "SignalHousingDE")
    # lenses on -v face
    for (yy, mat) in ((gy + 3.43, "SignalRedDE"), (gy + 3.12, "SignalAmberDE"), (gy + 2.81, "SignalGreenDE")):
        vv_off = -0.105
        hw = 0.105
        p0 = (wx - hw * cu + vv_off * vu, yy - hw, wz - hw * su + vv_off * vv)
        p1 = (wx + hw * cu + vv_off * vu, yy - hw, wz + hw * su + vv_off * vv)
        p2 = (wx + hw * cu + vv_off * vu, yy + hw, wz + hw * su + vv_off * vv)
        p3 = (wx - hw * cu + vv_off * vu, yy + hw, wz - hw * su + vv_off * vv)
        add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=0.5, expected_n=(-vu, 0.0, -vv))
    # pedestrian signal head at 2.15 m on side
    px, pz = wx + vu * 0.24, wz + vv * 0.24
    add_oriented_box(scene, px, pz, yaw_deg, -0.13, 0.13, gy + 1.95, gy + 2.42, -0.08, 0.08, "SignalHousingDE")
    p0 = (px - 0.09 * cu + 0.085 * vu, gy + 2.06, pz - 0.09 * su + 0.085 * vv)
    p1 = (px + 0.09 * cu + 0.085 * vu, gy + 2.06, pz + 0.09 * su + 0.085 * vv)
    p2 = (px + 0.09 * cu + 0.085 * vu, gy + 2.30, pz + 0.09 * su + 0.085 * vv)
    p3 = (px - 0.09 * cu + 0.085 * vu, gy + 2.30, pz - 0.09 * su + 0.085 * vv)
    add_quad_world(scene, p0, p1, p2, p3, "SignalRedDE", uv_scale=0.5, expected_n=(vu, 0.0, vv))


def add_tree_grate(scene, wx, wz, size=1.55):
    """Flush granite-framed Baumscheibe (tree pit) conforming per-vertex to local ground (+0.028)."""
    fsb = scene.fsb
    if fsb.has_asphalt_pad(wx, wz, pad=1.1) or scene.is_asphalt(wx, wz):
        return False
    hs = size * 0.5
    hb = hs * 0.70  # soil inner half-size (frame width ~0.23)

    def gy_at(x, z):
        return float(scene.ground_y(x, z)) + 0.030

    def quad_ground(pts, mat, lift=0.0):
        locs = []
        ys = []
        for (x, z) in pts:
            y = gy_at(x, z) + lift
            ys.append(y)
            locs.append(scene.to_local(x, y, z))
        scene.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=1.0 / 1.1, force_up=True)

    # soil centre
    quad_ground([(wx - hb, wz - hb), (wx + hb, wz - hb), (wx + hb, wz + hb), (wx - hb, wz + hb)], "BaumscheibeSoilDE", lift=-0.012)
    # 4 granite border strips (flush frame)
    w = hs - hb
    quad_ground([(wx - hs, wz - hs), (wx + hs, wz - hs), (wx + hs, wz - hb), (wx - hs, wz - hb)], "TreeGrateGraniteJointDE")
    quad_ground([(wx - hs, wz + hb), (wx + hs, wz + hb), (wx + hs, wz + hs), (wx - hs, wz + hs)], "TreeGrateGraniteJointDE")
    quad_ground([(wx - hs, wz - hb), (wx - hb, wz - hb), (wx - hb, wz + hb), (wx - hs, wz + hb)], "TreeGrateGraniteJointDE")
    quad_ground([(wx + hb, wz - hb), (wx + hs, wz - hb), (wx + hs, wz + hb), (wx + hb, wz + hb)], "TreeGrateGraniteJointDE")
    return True


def add_road_markings_strip(scene, fsb_sector, strip_rect, gt):
    """Cycle 3 road markings (all RM_* decals conform vertex-exact to GM_ASPHALT at +0.015 m):
    - dashed lane centre lines + edge lines along both Wilhelmshoeher Allee carriageways
    - stop lines + zebra bars at OSM-registered crossings that lie fully on asphalt
    - parking-bay ticks along qualifying side-street kerbs."""
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = strip_rect
    counts = {"lane": 0, "edge": 0, "park": 0, "zebra": 0, "stop": 0}

    def emit_rm_quad(pts, mat):
        if not all(fsb.has_asphalt(q[0], q[1]) for q in pts):
            return False
        ys = []
        for (x, z) in pts:
            hh = fsb.hits_at(x, z)
            ays = [yy for mm, yy, _tt in hh if mm == 0]
            if not ays:
                return False
            ys.append(max(ays) + 0.016)
        if max(ys) - min(ys) > 0.20:
            return False
        loc = [scene.to_local(pts[i][0], ys[i], pts[i][1]) for i in range(4)]
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            loc = [loc[0], loc[3], loc[2], loc[1]]
        scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat, uv_scale=1.0, force_up=True)
        return True

    def emit_dashes(x0, z0, x1, z1, width, dash, gap, mat, strip_filter=True, max_len=None):
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.6:
            return 0
        ux, uz = dx / L, dz / L
        nx, nz = -uz * width * 0.5, ux * width * 0.5
        n = max(1, int(L / (dash + gap)) + 1)
        got = 0
        for i in range(n):
            sa = i * (dash + gap)
            sb = min(L, sa + dash)
            if sb - sa < min(1.2, dash * 0.55):
                continue
            ax, az = x0 + ux * sa, z0 + uz * sa
            bx_, bz_ = x0 + ux * sb, z0 + uz * sb
            mx, mz = 0.5 * (ax + bx_), 0.5 * (az + bz_)
            if strip_filter and not (bx0 + 0.5 <= mx <= bx1 - 0.5 and bz0 + 0.5 <= mz <= bz1 - 0.5):
                continue
            pts = [(ax + nx, az + nz), (ax - nx, az - nz), (bx_ - nx, bz_ - nz), (bx_ + nx, bz_ + nz)]
            if emit_rm_quad(pts, mat):
                got += 1
        return got

    def emit_solid(x0, z0, x1, z1, width, mat, seg_len=7.5, strip_filter=True):
        """Cycle 4 fixed solid line: subdivide into <= seg_len quads and emit each one directly
        (no minimum-dash length gate, which previously skipped every segment when dash=30)."""
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.8:
            return 0
        ux, uz = dx / L, dz / L
        nx, nz = -uz * width * 0.5, ux * width * 0.5
        ns = max(1, int(math.ceil(L / seg_len)))
        got = 0
        for k in range(ns):
            ta, tb = k / ns, (k + 1) / ns
            ax, az = x0 + dx * ta, z0 + dz * ta
            bx_, bz_ = x0 + dx * tb, z0 + dz * tb
            mx, mz = 0.5 * (ax + bx_), 0.5 * (az + bz_)
            if strip_filter and not (bx0 + 0.5 <= mx <= bx1 - 0.5 and bz0 + 0.5 <= mz <= bz1 - 0.5):
                continue
            pts = [(ax + nx, az + nz), (ax - nx, az - nz), (bx_ - nx, bz_ - nz), (bx_ + nx, bz_ + nz)]
            if emit_rm_quad(pts, mat):
                got += 1
        return got

    # ---- 1. Wilhelmshoeher Allee carriageway lane lines (adaptive to live GM_ASPHALT bands) ----
    rail_line = []
    for rail in fsb_sector.get("tram_rails", []):
        if float(rail.get("length_m") or 0.0) > 450.0:
            rail_line = rail.get("pts") or []
            break
    if rail_line:
        for i in range(len(rail_line) - 1):
            x0, z0 = float(rail_line[i][0]), float(rail_line[i][2])
            x1, z1 = float(rail_line[i + 1][0]), float(rail_line[i + 1][2])
            if max(x0, x1) < bx0 - 2 or min(x0, x1) > bx1 + 2:
                continue
            dx, dz = x1 - x0, z1 - z0
            seg = math.hypot(dx, dz)
            if seg < 0.5:
                continue
            nx, nz = -dz / seg, dx / seg
            if nz > 0:
                nx, nz = -nx, -nz   # north-pointing normal each segment
            # clip segment to the strip x-range with margin
            def z_at(xq):
                t = (xq - x0) / (x1 - x0) if abs(x1 - x0) > 1e-6 else 0.0
                return z0 + (z1 - z0) * t
            cxa = max(min(x0, x1), bx0 - 4.0)
            cxb = min(max(x0, x1), bx1 + 4.0)
            if cxb - cxa < 1.0:
                continue
            # sample asphalt bands across the normal at segment midpoint to find carriageways
            # (tram reservation occupies roughly -4.5..+6.2 around the main rail)
            xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            bands = []
            cur = None
            off = -14.0
            while off <= 15.0:
                a = fsb.has_asphalt(xm + nx * off, zm + nz * off)
                if a:
                    if cur is None:
                        cur = [off, off]
                    else:
                        cur[1] = off
                elif cur is not None:
                    if cur[1] - cur[0] >= 1.6:
                        bands.append(tuple(cur))
                    cur = None
                off += 0.2
            if cur is not None and cur[1] - cur[0] >= 1.6:
                bands.append(tuple(cur))
            # keep the two main carriageway bands (largest widths on each side of the track bed)
            neg_bands = sorted([b for b in bands if 0.5 * (b[0] + b[1]) < -5.0], key=lambda b: -(b[1] - b[0]))
            pos_bands = sorted([b for b in bands if 0.5 * (b[0] + b[1]) > 6.5], key=lambda b: -(b[1] - b[0]))
            cw_bands = []
            if neg_bands:
                cw_bands.append(neg_bands[0])
            if pos_bands:
                cw_bands.append(pos_bands[0])
            for (vlo, vhi) in cw_bands:
                band_w = vhi - vlo
                if band_w < 3.4:
                    continue
                v_inner = vlo + 0.55 if (vlo + vhi) < 0 else vhi - 0.55
                v_mid = 0.5 * (vlo + vhi)
                # center dashed lane line
                o0x, o0z = x0 + nx * v_mid, z0 + nz * v_mid
                o1x, o1z = x1 + nx * v_mid, z1 + nz * v_mid
                xa = cxa if o0x <= o1x else cxb
                xb_ = cxb if o0x <= o1x else cxa
                if abs(o1x - o0x) > 1e-6:
                    za = o0z + (o1z - o0z) * ((xa - o0x) / (o1x - o0x))
                    zb = o0z + (o1z - o0z) * ((xb_ - o0x) / (o1x - o0x))
                    counts["lane"] += emit_dashes(xa, za, xb_, zb, 0.14, 3.6, 5.4, "RM_LaneLineWhiteDE", strip_filter=True)
                # solid edge line along the kerb side + inner reservation side
                for (v_edge, w_line) in ((v_inner, 0.12), (v_mid + (v_mid - v_inner) * 0.98, 0.11)):
                    if not (vlo + 0.35 <= v_edge <= vhi - 0.35):
                        continue
                    o0x, o0z = x0 + nx * v_edge, z0 + nz * v_edge
                    o1x, o1z = x1 + nx * v_edge, z1 + nz * v_edge
                    xa = cxa if o0x <= o1x else cxb
                    xb_ = cxb if o0x <= o1x else cxa
                    if abs(o1x - o0x) > 1e-6:
                        za = o0z + (o1z - o0z) * ((xa - o0x) / (o1x - o0x))
                        zb = o0z + (o1z - o0z) * ((xb_ - o0x) / (o1x - o0x))
                        counts["edge"] += emit_solid(xa, za, xb_, zb, w_line, "RM_LaneLineWhiteDE", strip_filter=True)

    # ---- 2. OSM crossings with markings on asphalt (zebra bars across the street) ----
    streets = gt.get("osm", {}).get("streets", [])
    for cr in gt.get("osm", {}).get("crossings", []):
        wx, wz = float(cr.get("wx", 0.0)), float(cr.get("wz", 0.0))
        if not (bx0 + 1.5 <= wx <= bx1 - 1.5 and bz0 + 1.5 <= wz <= bz1 - 1.5):
            continue
        tags = cr.get("tags") or {}
        if not fsb.has_asphalt(wx, wz):
            continue
        # nearest street tangent
        best = None
        for st in streets:
            pts = st.get("geometry_world") or []
            for i in range(len(pts) - 1):
                a = pts[i]; b = pts[i + 1]
                ax, az = float(a[0]), float(a[1]); bx_, bz_ = float(b[0]), float(b[1])
                dx, dz = bx_ - ax, bz_ - az
                L2 = dx * dx + dz * dz
                if L2 < 1e-4:
                    continue
                t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
                px, pz = ax + dx * t, az + dz * t
                d = math.hypot(px - wx, pz - wz)
                if best is None or d < best[0]:
                    best = (d, dx / math.sqrt(L2), dz / math.sqrt(L2), px, pz)
        if best is None or best[0] > 9.0:
            continue
        _, tx, tz, px, pz = best
        nx, nz = -tz, tx
        # check asphalt width across normal (-4..+4) to decide zebra extent
        aw = 0.0
        for s in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0):
            if fsb.has_asphalt(wx + nx * s, wz + nz * s) and fsb.has_asphalt(wx - nx * s, wz - nz * s):
                aw = s
            else:
                break
        if aw < 1.9:
            continue
        crossing_kind = (cr.get("crossing") or "").lower()
        markings = (tags.get("crossing:markings") or "").lower()
        kind = (cr.get("crossing") or "").lower()
        if markings == "zebra" or kind == "uncontrolled" or (markings not in ("no",) and kind not in ("unmarked",) and tags.get("crossing:markings", "") not in ("no",)):
            # emit zebra bars: each bar long along travel direction (tx), laid across normal extent
            n_bars = 5
            span = aw * 2.0
            pitch = span / n_bars
            got_z = 0
            for b in range(n_bars):
                vc = -aw + (b + 0.5) * pitch
                bw = pitch * 0.50
                # bars: 0.5m wide along travel direction? German zebra: stripes parallel to travel direction.
                # stripe runs along travel direction (tx) length 2.6m, alternating across the road (normal).
                hl = 1.30
                cx_, cz_ = px + nx * vc, pz + nz * vc
                hw = bw * 0.5
                pts = [(cx_ - tx * hl - nx * hw, cz_ - tz * hl - nz * hw),
                       (cx_ - tx * hl + nx * hw, cz_ - tz * hl + nz * hw),
                       (cx_ + tx * hl + nx * hw, cz_ + tz * hl + nz * hw),
                       (cx_ + tx * hl - nx * hw, cz_ + tz * hl - nz * hw)]
                if emit_rm_quad(pts, "RM_CrosswalkWhite"):
                    got_z += 1
            if got_z >= 3:
                counts["zebra"] += 1
                # stop line 4.2m before crossing on the approach lane (both directions)
                for sgn in (-1.0, 1.0):
                    hw = aw - 0.25
                    cxs, czs = px + tx * sgn * 3.4, pz + tz * sgn * 3.4
                    qpts = [(cxs - nx * hw, czs - nz * hw), (cxs + nx * hw, czs + nz * hw),
                            (cxs + nx * hw + tx * sgn * 0.32, czs + nz * hw + tz * sgn * 0.32),
                            (cxs - nx * hw + tx * sgn * 0.32, czs - nz * hw + tz * sgn * 0.32)]
                    if emit_rm_quad(qpts, "RM_StopLineDE"):
                        counts["stop"] += 1

    # ---- 3. Parking bay ticks along qualifying side-street kerbs ----
    for st in streets:
        hw_type = (st.get("highway") or "").lower()
        if hw_type not in ("residential", "living_street", "tertiary"):
            continue
        nm = (st.get("name") or "").lower()
        if "allee" in nm or "berlepsch" in nm:
            continue
        pts = st.get("geometry_world") or []
        acc = 0.0
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx_, bz_ = float(pts[i + 1][0]), float(pts[i + 1][1])
            seg = math.hypot(bx_ - ax, bz_ - az)
            if seg < 1.0:
                continue
            tx, tz = (bx_ - ax) / seg, (bz_ - az) / seg
            nx, nz = -tz, tx
            s = 0.0
            while s < seg:
                px, pz = ax + tx * s, az + tz * s
                s += 2.35
                if not (bx0 + 1.0 <= px <= bx1 - 1.0 and bz0 + 1.0 <= pz <= bz1 - 1.0):
                    continue
                for side in (1.0, -1.0):
                    # find kerb edge at 0.6..4.2 m normal: tick runs from edge-2.3 to edge-0.25
                    edge = None
                    for k in range(4, 22):
                        off = k * 0.2
                        if not fsb.has_asphalt(px + nx * side * off, pz + nz * side * off):
                            edge = off
                            break
                    if edge is None or edge < 2.6:
                        continue
                    # only sparse ticks where kerb parked cars would sit (every 4th sample)
                    if int(abs(px * 7 + pz * 13)) % 4 != 0:
                        continue
                    o0, o1 = edge - 0.30, edge - 2.25
                    hw = 0.05
                    p0 = (px + nx * side * o0 - tx * hw, pz + nz * side * o0 - tz * hw)
                    p1 = (px + nx * side * o0 + tx * hw, pz + nz * side * o0 + tz * hw)
                    p2 = (px + nx * side * o1 + tx * hw, pz + nz * side * o1 + tz * hw)
                    p3 = (px + nx * side * o1 - tx * hw, pz + nz * side * o1 - tz * hw)
                    if emit_rm_quad([p0, p1, p2, p3], "RM_ParkingLineDE"):
                        counts["park"] += 1
    return counts


def add_props_and_trees(scene, spot_fn, gt, strip_rect, rng, strip_idx):
    """Native street trees (Allee rows, side streets, campuses) + benches, planters, bollards, signs."""
    bx0, bx1, bz0, bz1 = strip_rect

    def in_strip(x, z, pad=2.0):
        return bx0 + pad <= x <= bx1 - pad and bz0 + pad <= z <= bz1 - pad

    tree_count = 0
    placed_trees = []

    def add_tree_safe(wx, wz, species="linden", scale=0.92, sep=7.2):
        nonlocal tree_count
        if tree_count >= 34:
            return None
        for ox, oz in ((0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3)):
            if scene.is_asphalt(wx + ox, wz + oz) or scene.fsb.has_asphalt_pad(wx + ox, wz + oz, pad=0.50):
                return None
        sp = spot_fn(wx, wz, pad=0.85, max_r=7.5, clear_bld=True, sep=sep)
        if not sp:
            return None
        try:
            scene.add_tree(sp, species=species, scale=scale, yaw_deg=rng.uniform(0, 360))
            tree_count += 1
            placed_trees.append(sp)
            return sp
        except Exception:
            return None

    # --- 1. Street trees along OSM street centerlines (both sides, offset 4.3m) ---
    osm_streets = gt["osm"].get("streets", [])
    for st in osm_streets:
        pts = st.get("geometry_world") or []
        if len(pts) < 2:
            continue
        acc = 0.0
        for i in range(len(pts) - 1):
            x0, z0 = float(pts[i][0]), float(pts[i][1])
            x1, z1 = float(pts[i + 1][0]), float(pts[i + 1][1])
            seg = math.hypot(x1 - x0, z1 - z0)
            if seg < 1.0:
                continue
            dx, dz = (x1 - x0) / seg, (z1 - z0) / seg
            nx, nz = -dz, dx
            s = acc
            while s < seg:
                if (0.5 * (x0 + x1) > bx0 - 5 and 0.5 * (x0 + x1) < bx1 + 5):
                    t = s / seg
                    cx, cz = x0 + dx * s, z0 + dz * s
                    for side in (1, -1):
                        off = 4.35 if side > 0 else -4.35
                        tx, tz = cx + nx * off, cz + nz * off
                        if in_strip(tx, tz, 2.5):
                            # ensure point is in this strip before attempting
                            sp_ok = spot_fn(tx, tz, pad=0.80, max_r=4.0, clear_bld=True, sep=sep) if False else None
                            # use direct check and register tree
                            add_tree_safe(tx, tz, species=("linden" if (tree_count % 3) else "oak"), scale=0.88 + rng.uniform(-0.06, 0.08), sep=7.0)
                s += 17.5
            acc = (acc + seg) % 17.5
            # keep simple: reset acc to avoid overcomplexity
            acc = 0.0

    # --- 2. Wilhelmshoher Allee tree rows (both sides of tram corridor) ---
    # corridor rails line from (3576,-6747) to (4250,-6701)
    rail_line = []
    for rail in gt["fsb"].get("tram_rails", []):
        if float(rail.get("length_m") or 0.0) > 450.0:
            rail_line = rail.get("pts") or []
            break
    if rail_line:
        acc = 0.0
        for i in range(len(rail_line) - 1):
            x0, z0 = float(rail_line[i][0]), float(rail_line[i][2])
            x1, z1 = float(rail_line[i + 1][0]), float(rail_line[i + 1][2])
            seg = math.hypot(x1 - x0, z1 - z0)
            if seg < 0.5:
                continue
            dx, dz = (x1 - x0) / seg, (z1 - z0) / seg
            nx, nz = -dz, dx
            s = acc
            while s < seg:
                t = s / seg
                cx, cz = x0 + dx * s, z0 + dz * s
                if bx0 - 2 <= cx <= bx1 + 2:
                    for off in (8.0, -8.0, 11.5, -11.5):
                        tx, tz = cx + nx * off, cz + nz * off
                        if in_strip(tx, tz, 2.5):
                            add_tree_safe(tx, tz, species=("linden" if rng.random() < 0.7 else "oak"),
                                          scale=0.90 + rng.uniform(-0.07, 0.08), sep=7.0)
                s += 12.5
            acc = (acc + seg) % 12.5

    # --- 3. Explicit campus / school / hospital greenery ---
    campus_pts = [
        (4164.0, -6908.0, "linden", 0.90), (4162.5, -6885.0, "linden", 0.88),
        (4165.5, -6876.0, "oak", 0.90), (4162.0, -6866.0, "linden", 0.86),
        (4187.0, -6872.0, "linden", 0.88), (4192.0, -6912.0, "oak", 0.88),
        (4118.0, -6888.0, "linden", 0.88), (4110.0, -6912.0, "oak", 0.90),
        (4072.0, -6912.0, "linden", 0.88), (4044.0, -6920.0, "linden", 0.90),
        (3982.0, -6912.0, "oak", 0.90), (3920.0, -6902.0, "linden", 0.88),
        (4080.0, -6460.0, "linden", 0.90), (4045.0, -6458.0, "oak", 0.88),
        (4098.0, -6470.0, "linden", 0.86), (4030.0, -6562.0, "linden", 0.88),
        (4020.0, -6588.0, "oak", 0.88), (4058.0, -6528.0, "linden", 0.90),
        (4138.0, -6464.0, "linden", 0.90), (4170.0, -6450.0, "oak", 0.90),
        (4186.0, -6570.0, "linden", 0.88), (4204.0, -6612.0, "linden", 0.88),
        (4218.0, -6602.0, "oak", 0.88), (3740.0, -6498.0, "linden", 0.88),
        (3752.0, -6518.0, "oak", 0.86), (3728.0, -6784.0, "linden", 0.88),
        (3512.0, -6862.0, "linden", 0.86), (3568.0, -6875.0, "oak", 0.88),
    ]
    for tx, tz, sp, scl in campus_pts:
        if in_strip(tx, tz, 2.0):
            add_tree_safe(tx, tz, sp, scl, sep=7.0)

    # --- 4. Furniture: Cycle 3 lightweight bespoke German street furniture + OSM benches/signals ---
    def bench(wx, wz, yaw=0.0):
        sp = spot_fn(wx, wz, pad=1.05, max_r=5.0, clear_bld=True, sep=1.8)
        if sp:
            add_bench_lite(scene, sp[0], sp[1], yaw_deg=yaw)

    def planter(wx, wz, sv=42):
        sp = spot_fn(wx, wz, pad=1.15, max_r=6.0, clear_bld=True, sep=1.6)
        if sp:
            add_planter_lite(scene, sp[0], sp[1], seed=sv)

    def bin_(wx, wz, yaw=0.0):
        sp = spot_fn(wx, wz, pad=0.65, max_r=4.0, clear_bld=True, sep=1.2)
        if sp:
            add_litter_bin(scene, sp[0], sp[1], yaw_deg=yaw)

    def bike_rack(wx, wz, yaw=0.0):
        """Simple galvanised German Anlehnbuegel hoop (~16 verts)."""
        sp = spot_fn(wx, wz, pad=0.55, max_r=4.0, clear_bld=True, sep=0.9)
        if not sp:
            return
        gy = float(scene.ground_y(sp[0], sp[1]))
        r = math.radians(yaw)
        cu, su = math.cos(r), math.sin(r)
        for off in (-0.42, 0.42):
            px, pz = sp[0] + cu * off, sp[1] + su * off
            add_bar_lite(scene, px, gy + 0.42, pz, r, 0.05, 0.05, 1.22, "GalvSteelDE")
        add_bar_lite(scene, sp[0], gy + 1.00, sp[1], r, 0.90, 0.05, 0.05, "GalvSteelDE")

    def bollard(wx, wz):
        sp = spot_fn(wx, wz, pad=0.55, max_r=4.5, clear_bld=True, sep=0.7)
        if sp:
            add_bollard_lite(scene, sp[0], sp[1])

    def postbox(wx, wz, yaw=0.0):
        sp = spot_fn(wx, wz, pad=0.75, max_r=5.0, clear_bld=True, sep=1.0)
        if sp:
            add_postbox_lite(scene, sp[0], sp[1], yaw_deg=yaw)

    def signal(wx, wz, yaw=0.0):
        sp = spot_fn(wx, wz, pad=0.80, max_r=4.5, clear_bld=True, sep=1.0)
        if sp:
            add_traffic_signal_de(scene, sp[0], sp[1], yaw_deg=yaw)

    def stvo(wx, wz, yaw=0.0, code="Z205"):
        sp = spot_fn(wx, wz, pad=0.55, max_r=4.5, clear_bld=True, sep=0.8)
        if sp:
            try:
                add_stvo_sign_local(scene, sp, yaw=yaw, code=code, height=2.2)
            except Exception:
                pass

    def lamp_lite(wx, wz, yaw_deg=0.0, height=8.0):
        """Cycle 4 lightweight galvanized LED streetlamp (~74 verts vs 258 in mapkit)."""
        if not scene.register_lamp(wx, wz, min_dedup_m=11.0):
            return
        gy = float(scene.ground_y(wx, wz))
        add_cyl_world(scene, wx, wz, gy - 0.30, gy + 0.42, 0.12, "plinth_dark_de", segs=5, cap_top=True)
        add_cyl_world(scene, wx, wz, gy + 0.42, gy + height - 0.10, 0.068, "GalvSteelDE", segs=5, cap_top=True)
        r = math.radians(yaw_deg)
        arm_len = 1.50
        ex_, ez_ = wx + math.cos(r) * arm_len, wz + math.sin(r) * arm_len
        add_bar_lite(scene, 0.5 * (wx + ex_), gy + height - 0.04, 0.5 * (wz + ez_), r, arm_len, 0.07, 0.07, "GalvSteelDE")
        add_bar_lite(scene, ex_, gy + height - 0.02, ez_, r, 0.62, 0.26, 0.11, "plinth_dark_de")
        add_bar_lite(scene, ex_, gy + height - 0.09, ez_, r, 0.44, 0.18, 0.03, "LampLightDE")

    def lamp_row(pts):
        ok_pts = []
        for p in pts:
            sp = spot_fn(p[0], p[1], pad=0.75, max_r=4.5, clear_bld=False, sep=0.0)
            if sp:
                ok_pts.append(sp)
        if len(ok_pts) >= 2:
            # resample at 24 m spacing and emit lightweight LED masts with arms pointing toward the road (N/S)
            acc = 0.0
            for i in range(len(ok_pts)):
                if i == 0:
                    acc = 0.0
                else:
                    acc += math.hypot(ok_pts[i][0] - ok_pts[i - 1][0], ok_pts[i][1] - ok_pts[i - 1][1])
                if acc >= 22.5 or i == len(ok_pts) - 1:
                    acc = 0.0
                    px, pz = ok_pts[i]
                    yaw_deg = 90.0 if pz < _allee_z(px) else 270.0
                    lamp_lite(px, pz, yaw_deg=yaw_deg, height=8.0)

    def hedge(pts, height=1.1, width=0.8, seed_v=42):
        """Cycle 3 lightweight organic privet hedge: dark foliage core (FoliageDenseDE) +
        double-sided alpha-MASK leaf cards (BotanicalLeafMaskDE / BotanicalLeafDarkDE), ~28 verts/m."""
        runs = []
        cur = []
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]; x1, z1 = pts[i + 1]
            L = math.hypot(x1 - x0, z1 - z0)
            n = max(1, int(math.ceil(L / 1.0)))
            for k in range(n + (1 if i == len(pts) - 2 else 0)):
                t = k / float(n)
                x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                ok = not scene.fsb.has_asphalt_pad(x, z, pad=1.0) and not scene.is_asphalt(x, z)
                if ok:
                    for b in gt["buildings"]:
                        poly = b.get("polygon_world") or []
                        if poly and point_in_poly(x, z, poly):
                            ok = False
                            break
                if ok:
                    cur.append((x, z))
                else:
                    if len(cur) >= 3:
                        runs.append(cur)
                    cur = []
        if len(cur) >= 3:
            runs.append(cur)
        for ri, run in enumerate(runs[:3]):
            # resample run every 1.15 m
            samp = [run[0]]
            for q in run[1:]:
                if math.hypot(q[0] - samp[-1][0], q[1] - samp[-1][1]) >= 1.15:
                    samp.append(q)
            if len(samp) < 2:
                continue
            hrng = random.Random(seed_v + ri * 17)
            hw = width * 0.5
            hs = height * 0.72 * 0.5
            for i in range(len(samp) - 1):
                ax, az = samp[i]; bx_, bz_ = samp[i + 1]
                dx, dz = bx_ - ax, bz_ - az
                L = math.hypot(dx, dz) or 1.0
                tx, tz = dx / L, dz / L
                nx, nz = -tz, tx
                ga = float(scene.ground_y(ax, az)); gb = float(scene.ground_y(bx_, bz_))
                ym_a = ga + height * 0.5; ym_b = gb + height * 0.5
                # core: 2 vertical side quads + 1 top quad (dark foliage dense)
                for side in (-1.0, 1.0):
                    p0 = (ax + nx * side * hw * 0.62, ga - 0.12, az + nz * side * hw * 0.62)
                    p1 = (bx_ + nx * side * hw * 0.62, gb - 0.12, bz_ + nz * side * hw * 0.62)
                    p2 = (bx_ + nx * side * hw * 0.55, gb + height * 0.90, bz_ + nz * side * hw * 0.55)
                    p3 = (ax + nx * side * hw * 0.55, ga + height * 0.90, az + nz * side * hw * 0.55)
                    add_quad_world(scene, p0, p1, p2, p3, "FoliageDenseDE", uv_scale=1.2, expected_n=(nx * side, 0.0, nz * side))
                add_quad_world(scene, (ax - nx * hw * 0.55, ga + height * 0.90, az - nz * hw * 0.55),
                               (bx_ - nx * hw * 0.55, gb + height * 0.90, bz_ - nz * hw * 0.55),
                               (bx_ + nx * hw * 0.55, gb + height * 0.90, bz_ + nz * hw * 0.55),
                               (ax + nx * hw * 0.55, ga + height * 0.90, az + nz * hw * 0.55),
                               "FoliageDenseDE", uv_scale=1.2, expected_n=(0, 1, 0))
                # leaf cards along the run: 2 crossed cards per station at 0.75 m spacing
                nc = max(1, int(round(L / 0.80)))
                for k in range(nc):
                    t = (k + 0.5) / nc
                    cx_ = ax + dx * t; cz_ = az + dz * t
                    gy = ga + (gb - ga) * t
                    cy = gy + height * 0.58 + hrng.uniform(-0.08, 0.10)
                    cw = min(0.62, height * 0.55)
                    ch = min(0.52, height * 0.50)
                    mat_c = "BotanicalLeafMaskDE" if ((k + ri) % 3 != 0) else "BotanicalLeafDarkDE"
                    # card 1: vertical plane facing sideways (plane spanned by tangent & up)
                    u_vec = (tx, 0.0, tz)
                    v_vec = (0.0, 1.0, 0.0)
                    scene.add_foliage_card(scene.to_local(cx_, cy, cz_), u_vec, v_vec, cw, ch, mat_name=mat_c)
                    # card 2: tilted cross card (plane spanned by normal & up, tilted 25 deg)
                    u_vec2 = (nx * 0.94, 0.34, nz * 0.94)
                    scene.add_foliage_card(scene.to_local(cx_, cy + 0.05, cz_), u_vec2, v_vec, cw * 0.92, ch * 0.95, mat_name=mat_c)

    benches = [
        (3555.0, -6740.0, 185.0), (3628.0, -6741.0, 5.0), (3918.0, -6708.0, 190.0),
        (3898.0, -6722.0, 10.0), (3782.0, -6740.0, 180.0), (3982.0, -6724.0, 0.0),
        (4112.0, -6714.0, 180.0), (3776.0, -6604.0, 180.0), (3928.0, -6596.0, 0.0),
        (4130.0, -6584.0, 0.0),
    ]
    planters = [
        (3518.0, -6748.0, 31), (3572.0, -6736.0, 32), (3848.0, -6742.0, 41),
        (3992.0, -6742.0, 42), (3802.0, -6738.0, 51), (4002.0, -6722.0, 53),
        (4138.0, -6710.0, 55), (3796.0, -6602.0, 61), (4006.0, -6590.0, 63),
        (4176.0, -6580.0, 65),
    ]
    bollards = [
        (3512.0, -6752.0), (3538.0, -6750.0), (3702.0, -6742.0), (3724.0, -6742.0),
        (3900.0, -6710.0), (3918.0, -6708.0), (3942.0, -6704.0), (3862.0, -6722.0),
        (3818.0, -6742.0), (3776.0, -6742.0), (3834.0, -6738.0), (4058.0, -6720.0),
        (4178.0, -6710.0), (3768.0, -6606.0), (3830.0, -6602.0), (4048.0, -6588.0),
        (4192.0, -6580.0),
    ]
    stvo_pts = [
        (3514.0, -6754.0, 190.0, "H"), (3548.0, -6744.0, 10.0, "H"), (3532.0, -6742.0, 180.0, "Z274-30"),
        (3934.0, -6702.0, 90.0, "Z205"), (3904.0, -6706.0, 8.0, "H"), (3892.0, -6726.0, 188.0, "H"),
        (3862.0, -6734.0, 0.0, "Z274-30"), (4076.0, -6714.0, 0.0, "Z205"), (4162.0, -6708.0, 180.0, "Z205"),
        (3845.0, -6598.0, 0.0, "Z274-30"), (3985.0, -6588.0, 180.0, "Z274-30"), (4110.0, -6580.0, 0.0, "Z205"),
    ]
    postboxes = [(3684.0, -6738.0, 15.0), (3962.0, -6742.0, 5.0), (4014.0, -6716.0, 12.0), (4006.0, -6592.0, 8.0)]
    lamp_rows = [
        [(3512.0, -6740.0), (3565.0, -6736.0), (3620.0, -6734.0), (3672.0, -6736.0), (3728.0, -6738.0)],
        [(3810.0, -6744.0), (3866.0, -6742.0), (3924.0, -6740.0), (3980.0, -6738.0), (4036.0, -6736.0)],
        [(3765.0, -6738.0), (3830.0, -6734.0), (3890.0, -6730.0), (3990.0, -6722.0), (4060.0, -6716.0), (4130.0, -6710.0), (4200.0, -6704.0)],
        [(3770.0, -6602.0), (3850.0, -6598.0), (3930.0, -6594.0), (4010.0, -6590.0), (4090.0, -6586.0), (4170.0, -6582.0)],
    ]
    for bx, bz, yaw in benches:
        if in_strip(bx, bz, 0.5):
            bench(bx, bz, yaw)
    for px, pz, sv in planters:
        if in_strip(px, pz, 0.5):
            planter(px, pz, sv)
    for bx, bz in bollards:
        if in_strip(bx, bz, 0.5):
            bollard(bx, bz)
    for sx, sz, yaw, code in stvo_pts:
        if in_strip(sx, sz, 0.5):
            stvo(sx, sz, yaw, code)
    for px, pz, yaw in postboxes:
        if in_strip(px, pz, 0.5):
            postbox(px, pz, yaw)
    # lamp rows clipped to strip points
    for lr in lamp_rows:
        pts = [p for p in lr if in_strip(p[0], p[1], 0.5)]
        if len(pts) >= 2:
            lamp_row(pts)
    # hedges along a few clear garden fronts (Cycle 3: denser list incl. campus & side streets)
    hedge_list = [
        [(3560.0, -6868.0), (3590.0, -6866.0)], [(3780.0, -6632.0), (3812.0, -6632.0)],
        [(4066.0, -6480.0), (4096.0, -6480.0)], [(4142.0, -6488.0), (4168.0, -6486.0)],
        [(4090.0, -6566.0), (4112.0, -6566.0)], [(3836.0, -6528.0), (3862.0, -6528.0)],
        [(3742.0, -6680.0), (3768.0, -6680.0)], [(4200.0, -6660.0), (4222.0, -6660.0)],
        [(3600.0, -6560.0), (3626.0, -6560.0)], [(3944.0, -6884.0), (3968.0, -6884.0)],
        [(4010.0, -6528.0), (4020.0, -6500.0)], [(4128.0, -6924.0), (4148.0, -6924.0)],
    ]
    for hv in hedge_list:
        if len(scene.mesh.verts) > 44000:
            break
        if any(in_strip(p[0], p[1], 2.0) for p in hv):
            hedge(hv, seed_v=300 + strip_idx * 11)

    # ---- OSM-derived street benches (lightweight bespoke) ----
    used_bench = []
    for bn in gt.get("osm", {}).get("benches", []):
        wx, wz = float(bn.get("wx", 0.0)), float(bn.get("wz", 0.0))
        if not in_strip(wx, wz, 1.0):
            continue
        if any(math.hypot(wx - ux, wz - uz) < 5.0 for ux, uz in used_bench):
            continue
        sp = spot_fn(wx, wz, pad=1.05, max_r=3.5, clear_bld=True, sep=2.0)
        if sp:
            # orient bench back toward nearest building: simple yaw determined by whether point is N/S of Allee
            yaw = 180.0 if sp[1] < _allee_z(sp[0]) else 0.0
            add_bench_lite(scene, sp[0], sp[1], yaw_deg=yaw)
            used_bench.append(sp)

    # ---- OSM traffic signals ----
    # (Cycle 4: OSM signal pass moved to the end of this function with raised cap 14)

    # ---- Tree grates (Baumscheibe) under qualifying street trees (Cycle 4: raised cap, no low vert cutoff) ----
    grates = 0
    for (tx, tz) in placed_trees:
        if grates >= 28 or len(scene.mesh.verts) > 45000:
            break
        if scene.fsb.has_asphalt_pad(tx, tz, pad=0.6):
            continue
        if add_tree_grate(scene, tx, tz):
            grates += 1

    # ---- Cycle 4: extra street furniture on north blocks (bins, bike racks, benches, OSM signals) ----
    bins_pts = [
        (3512.0, -6758.0, 0.0), (3620.0, -6746.0, 180.0), (3700.0, -6744.0, 0.0),
        (3806.0, -6748.0, 180.0), (3876.0, -6744.0, 0.0), (3956.0, -6740.0, 180.0),
        (4042.0, -6734.0, 0.0), (4108.0, -6728.0, 180.0), (4186.0, -6720.0, 0.0),
        (3600.0, -6614.0, 0.0), (3762.0, -6610.0, 180.0), (3880.0, -6604.0, 0.0),
        (3990.0, -6600.0, 180.0), (4090.0, -6596.0, 0.0), (4170.0, -6592.0, 180.0),
        (3890.0, -6898.0, 0.0), (4040.0, -6902.0, 180.0), (4130.0, -6896.0, 0.0),
    ]
    for bx, bz, yaw in bins_pts:
        if in_strip(bx, bz, 0.5):
            bin_(bx, bz, yaw)
    # extra side-street benches along Hansteinstrasse / Hupfeldstrasse / Oetkerstrasse / Kirchweg
    extra_benches = [
        (3620.0, -6620.0, 0.0), (3730.0, -6618.0, 180.0), (3852.0, -6618.0, 0.0),
        (3968.0, -6612.0, 180.0), (4068.0, -6610.0, 0.0), (4150.0, -6606.0, 180.0),
        (4118.0, -6560.0, 90.0), (4118.0, -6490.0, 90.0), (4004.0, -6598.0, 270.0),
        (4004.0, -6470.0, 270.0), (3900.0, -6832.0, 0.0), (3810.0, -6828.0, 180.0),
    ]
    for bx, bz, yaw in extra_benches:
        if in_strip(bx, bz, 0.5):
            bench(bx, bz, yaw)
    # bike racks near retail clusters / schools / tram stops
    rack_pts = [
        (3544.0, -6734.0, 0.0), (3548.5, -6734.0, 0.0), (3864.0, -6730.0, 170.0), (3868.5, -6730.0, 170.0),
        (3912.0, -6712.0, 10.0), (3916.5, -6712.0, 10.0), (4000.0, -6708.0, 180.0), (4004.5, -6708.0, 180.0),
        (4124.0, -6702.0, 0.0), (4128.5, -6702.0, 0.0), (4160.0, -6700.0, 180.0), (4164.5, -6700.0, 180.0),
    ]
    for bx, bz, yaw in rack_pts:
        if in_strip(bx, bz, 0.5):
            bike_rack(bx, bz, yaw)
    # Cycle 11: Kirchweg corner forecourt bench, bin and bike racks near the wayfinding totem
    if strip_idx == 5:
        bench(4182.0, -6873.4, 180.0)
        bin_(4186.8, -6873.9, 180.0)
        for (bx, bz, yaw) in ((4181.4, -6875.8, 8.0), (4180.9, -6875.0, 8.0)):
            bike_rack(bx, bz, yaw)
    # additional traffic signals at OSM signalised crossings (raise cap 8 -> 14)
    sig_count = 0
    for ts in gt.get("osm", {}).get("traffic_signals", []):
        if sig_count >= 14:
            break
        wx, wz = float(ts.get("wx", 0.0)), float(ts.get("wz", 0.0))
        if not in_strip(wx, wz, 1.0):
            continue
        sp = spot_fn(wx, wz, pad=0.90, max_r=4.5, clear_bld=True, sep=1.2)
        if sp:
            add_traffic_signal_de(scene, sp[0], sp[1], yaw_deg=(0.0 if sp[0] > 3800 else 180.0))
            sig_count += 1

    # ---- Cycle 6: dark underplanting shrub mounds at the base of bright native street trees ----
    # Adds deep-olive FoliageDenseDE mound + crossed BotanicalLeafDarkDE alpha-MASK cards so shared
    # light-green tree canopies read grounded with realistic dark base planting (cheap ~32 verts each).
    under_n = 0
    ur_rng = random.Random(3030 + strip_idx * 97 + 13)
    for (tx, tz) in placed_trees:
        if under_n >= 16:
            break
        if scene.fsb.has_asphalt_pad(tx, tz, pad=0.70) or scene.is_asphalt(tx, tz):
            continue
        near_b = False
        for b in gt["buildings"]:
            poly = b.get("polygon_world") or []
            if not poly:
                continue
            xs_ = [q[0] for q in poly]; zs_ = [q[1] for q in poly]
            if min(xs_) - 0.8 <= tx <= max(xs_) + 0.8 and min(zs_) - 0.8 <= tz <= max(zs_) + 0.8:
                near_b = True
                break
        if near_b:
            continue
        gy_t = float(scene.ground_y(tx, tz))
        if gy_t <= 0.0:
            continue
        # Cycle 7: organic mound variation (radius 0.30-0.44, height 0.38-0.58) + low skirt cards
        m_r = ur_rng.uniform(0.30, 0.44)
        m_h = ur_rng.uniform(0.38, 0.58)
        ox1, oz1 = ur_rng.uniform(-0.08, 0.08), ur_rng.uniform(-0.08, 0.08)
        add_cyl_world(scene, tx + ox1, tz + oz1, gy_t - 0.12, gy_t + m_h * 0.86, m_r, "FoliageDenseDE", segs=6, cap_top=True)
        # Cycle 10: single organic mound + leaf cards (dropped 2nd cap cylinder for headroom)
        # 4 crossed dark leaf cards leaning outward around the trunk base + 1 low horizontal skirt card
        for ci in range(3):
            ang_u = math.radians(ur_rng.uniform(0, 180) + ci * 60.0)
            ang_off = ur_rng.uniform(0, math.tau)
            ox_, oz_ = math.cos(ang_off) * (m_r * 0.70), math.sin(ang_off) * (m_r * 0.70)
            c_loc = scene.to_local(tx + ox_, gy_t + m_h * 0.82, tz + oz_)
            u_vec = (math.cos(ang_u) * 0.90, 0.26, math.sin(ang_u) * 0.90)
            v_vec = (0.0, 0.42, 0.0)
            scene.add_foliage_card(c_loc, u_vec, v_vec, 0.54, 0.40, mat_name="BotanicalLeafDarkDE")
        ang_s = math.radians(ur_rng.uniform(0, 180))
        scene.add_foliage_card(scene.to_local(tx, gy_t + m_h + 0.14, tz),
                               (math.cos(ang_s) * 0.92, 0.10, math.sin(ang_s) * 0.92),
                               (-math.sin(ang_s) * 0.42, 0.12, math.cos(ang_s) * 0.42),
                               0.62, 0.50, mat_name="BotanicalLeafDarkDE")
        under_n += 1
    if under_n:
        print(f"[{scene.name}] tree underplanting shrubs={under_n}", flush=True)
    return {"trees": tree_count, "underplant": under_n}


# ==============================================================================
# Cycle 5: grounded side-street parked cars (lean sculpted sedan / wagon / van ~260 verts)
# ==============================================================================
def add_parked_car_c5(scene, wx, wz, yaw_p, style="sedan", color=(160, 164, 170), y_ground_ref=None):
    """Cycle 5 lightweight sculpted German car (~260 verts, ~9 KB vs ~1100 verts / 45 KB in mapkit).
    yaw_p: math-convention heading of the car length axis in world XZ (0 = +X east, 90 = +Z south).
    Builds lofted body shell, tapered glass greenhouse, 4 alloy-faced tires and lamps; grounded wheels."""
    mb = scene.mat_bank
    paint = mb.register_car_paint(tuple(float(c) / 255.0 for c in color[:3]))
    try:
        # Cycle 9: glossier clearcoat-like paint (roughness 0.18) for visible highlights
        if hasattr(mb, "_solid_specs") and paint in mb._solid_specs:
            rgb_p = mb._solid_specs[paint][0]
            mb._solid_specs[paint] = (rgb_p, 0.18, 0.52, 0.55)
        mb.register_solid_mat("CarChromeTrimDE", (0.82, 0.84, 0.86), roughness=0.14, metallic=0.92, spec=0.70)
        mb.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.86, metallic=0.0)
        mb.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)
        mb.register_solid_mat("CarGlassDarkDE", (0.045, 0.068, 0.090), roughness=0.10, metallic=0.18, spec=0.60)
    except Exception:
        pass
    if y_ground_ref is None:
        y_ground_ref = float(scene.ground_y(wx, wz)) - 0.012
    r = math.radians(yaw_p)
    cu, su = math.cos(r), math.sin(r)

    def P(u, v, y):
        return (wx + u * cu - v * su, y_ground_ref + y, wz + u * su + v * cu)

    if style == "van":
        L, W, H = 4.90, 1.90, 1.92
        wr, ww = 0.34, 0.22
        wu_f, wu_r, wv = 1.50, -1.50, W * 0.5 - 0.10
        y_bot, y_belt, y_roof = 0.25, 1.05, 1.90
        secs = [
            (-2.44, 0.74, 0.84, 0.70, 0.32, 1.00, 1.62),
            (-2.20, 0.86, 0.93, 0.80, 0.26, 1.06, 1.86),
            (-0.80, 0.90, 0.95, 0.82, 0.24, 1.08, 1.90),
            (0.70, 0.90, 0.95, 0.82, 0.24, 1.06, 1.88),
            (2.00, 0.85, 0.90, 0.77, 0.27, 0.94, 1.22),
            (2.42, 0.74, 0.80, 0.68, 0.32, 0.74, 0.96),
        ]
        gu_r, gu_f, gy_b, gy_t, gw_b, gw_t = -2.00, 1.18, 1.20, 1.82, 0.76, 0.72
    elif style == "wagon":
        L, W, H = 4.60, 1.80, 1.48
        wr, ww = 0.32, 0.21
        wu_f, wu_r, wv = 1.36, -1.30, W * 0.5 - 0.09
        y_bot, y_belt, y_roof = 0.22, 0.86, 1.48
        secs = [
            (-2.28, 0.70, 0.80, 0.66, 0.27, 0.72, 0.98),
            (-2.05, 0.80, 0.86, 0.73, 0.22, 0.78, 1.06),
            (-1.10, 0.84, 0.89, 0.74, 0.21, 0.82, 1.44),
            (0.50, 0.84, 0.90, 0.74, 0.21, 0.82, 1.46),
            (1.85, 0.80, 0.85, 0.73, 0.22, 0.72, 0.86),
            (2.28, 0.68, 0.76, 0.64, 0.27, 0.60, 0.78),
        ]
        gu_r, gu_f, gy_b, gy_t, gw_b, gw_t = -1.80, 0.95, 0.90, 1.44, 0.74, 0.64
    else:
        L, W, H = 4.42, 1.78, 1.46
        wr, ww = 0.31, 0.21
        wu_f, wu_r, wv = 1.34, -1.28, W * 0.5 - 0.09
        y_bot, y_belt, y_roof = 0.22, 0.84, 1.46
        secs = [
            (-2.20, 0.67, 0.77, 0.64, 0.27, 0.72, 0.96),
            (-1.95, 0.79, 0.86, 0.73, 0.22, 0.78, 1.04),
            (-1.24, 0.83, 0.88, 0.73, 0.21, 0.82, 1.38),
            (0.42, 0.83, 0.89, 0.73, 0.21, 0.83, 1.42),
            (1.82, 0.79, 0.84, 0.73, 0.22, 0.70, 0.84),
            (2.20, 0.67, 0.75, 0.63, 0.26, 0.58, 0.74),
        ]
        gu_r, gu_f, gy_b, gy_t, gw_b, gw_t = -1.62, 0.80, 0.88, 1.40, 0.72, 0.62

    def ring(hb, hm, ht, zb, zm, zt):
        return [(-hm, zb), (-hm, zm), (-ht, zt), (ht, zt), (hm, zm), (hm, zb)]

    # 1) Lofted body shell: 4 side bands + floor per segment, front/rear caps
    prev = None
    for (ux, hb, hm, ht, zb, zm, zt) in secs:
        cur = ring(hb, hm, ht, zb, zm, zt)
        if prev is not None:
            pu = prev[0]; pr = prev[1]
            # 4 side faces + floor (normals outward via winding)
            add_quad_world(scene, P(pu, pr[0][0], zb), P(ux, cur[0][0], zb), P(ux, cur[1][0], zm), P(pu, pr[1][0], zm),
                           paint, uv_scale=1.0, expected_n=(0, 0, -1))
            add_quad_world(scene, P(pu, pr[1][0], zm), P(ux, cur[1][0], zm), P(ux, cur[2][0], zt), P(pu, pr[2][0], zt),
                           paint, uv_scale=1.0, expected_n=(0, 1, -0.4))
            add_quad_world(scene, P(pu, pr[4][0], zm), P(ux, cur[4][0], zm), P(ux, cur[5][0], zb), P(pu, pr[5][0], zb),
                           paint, uv_scale=1.0, expected_n=(0, 0, 1))
            add_quad_world(scene, P(pu, pr[3][0], zt), P(ux, cur[3][0], zt), P(ux, cur[4][0], zm), P(pu, pr[4][0], zm),
                           paint, uv_scale=1.0, expected_n=(0, -1, 0.4))
            add_quad_world(scene, P(pu, pr[5][0], zb), P(ux, cur[5][0], zb), P(ux, cur[0][0], zb), P(pu, pr[0][0], zb),
                           "plinth_dark_de", uv_scale=1.0, expected_n=(0, 0, -0.001))
        prev = (ux, cur)
    # Cycle 6/11: bevelled front & rear nose/tail caps (convex bumper corner chamfer extending
    # outward from the end ring to a slightly smaller rounded face, correct outward normals).
    r0 = secs[0]; rN = secs[-1]
    for (ux, hb, hm, ht, zb, zm, zt, sgn) in ((r0[0], r0[1], r0[2], r0[3], r0[4], r0[5], r0[6], -1.0),
                                             (rN[0], rN[1], rN[2], rN[3], rN[4], rN[5], rN[6], 1.0)):
        ux_b = ux + sgn * 0.075
        zb_b, zm_b, zt_b = zb + 0.030, zm - 0.020, zt - 0.035
        fb, fm, ft = 0.84, 0.88, 0.84
        A_ring = [(hb, zb), (hm, zm), (ht, zt), (-ht, zt), (-hm, zm), (-hb, zb)]
        B_ring = [(hb * fb, zb_b), (hm * fm, zm_b), (ht * ft, zt_b), (-ht * ft, zt_b), (-hm * fm, zm_b), (-hb * fb, zb_b)]
        # collar side faces (left lower, left upper, right upper, right lower) - outward normals
        for (i0, i1, n_v, n_y) in ((0, 1, 1.0, -0.20), (1, 2, 1.0, 0.50), (5, 4, -1.0, -0.20), (4, 3, -1.0, 0.50)):
            add_quad_world(scene, P(ux, A_ring[i0][0], A_ring[i0][1]), P(ux, A_ring[i1][0], A_ring[i1][1]),
                           P(ux_b, B_ring[i1][0], B_ring[i1][1]), P(ux_b, B_ring[i0][0], B_ring[i0][1]),
                           paint, uv_scale=1.0, expected_n=(sgn * 0.72, n_y, n_v))
        # collar top strip
        add_quad_world(scene, P(ux, -ht, zt), P(ux, ht, zt), P(ux_b, ht * ft, zt_b), P(ux_b, -ht * ft, zt_b),
                       paint, uv_scale=1.0, expected_n=(sgn * 0.62, 0.78, 0.0))
        # end face (two quads on smaller ring)
        add_quad_world(scene, P(ux_b, -hb * fb, zb_b), P(ux_b, hb * fb, zb_b), P(ux_b, hm * fm, zm_b), P(ux_b, -hm * fm, zm_b),
                       paint, uv_scale=1.0, expected_n=(sgn, 0, 0))
        add_quad_world(scene, P(ux_b, -hm * fm, zm_b), P(ux_b, hm * fm, zm_b), P(ux_b, ht * ft, zt_b), P(ux_b, -ht * ft, zt_b),
                       paint, uv_scale=1.0, expected_n=(sgn, 0, 0))
    # 2) Greenhouse glass: rear window, front windshield, side windows, roof
    glass = "CarGlassDarkDE"
    rb, rt = gu_r, gu_f
    add_quad_world(scene, P(rb, -gw_b, gy_b), P(rb, gw_b, gy_b), P(gu_r + 0.20, gw_t, gy_t), P(gu_r + 0.20, -gw_t, gy_t),
                   glass, uv_scale=1.0, expected_n=(-1, 0, 0.5))
    add_quad_world(scene, P(rt, -gw_b, gy_b), P(rt, gw_b, gy_b), P(gu_f - 0.38, gw_t, gy_t), P(gu_f - 0.38, -gw_t, gy_t),
                   glass, uv_scale=1.0, expected_n=(1, 0, 0.5))
    add_quad_world(scene, P(rb, -gw_b, gy_b), P(rt, -gw_b, gy_b), P(gu_f - 0.38, -gw_t, gy_t), P(gu_r + 0.20, -gw_t, gy_t),
                   glass, uv_scale=1.0, expected_n=(0, 1, 0.0))
    add_quad_world(scene, P(rb, gw_b, gy_b), P(rt, gw_b, gy_b), P(gu_f - 0.38, gw_t, gy_t), P(gu_r + 0.20, gw_t, gy_t),
                   glass, uv_scale=1.0, expected_n=(0, -1, 0.0))
    add_quad_world(scene, P(gu_r + 0.20, -gw_t, gy_t), P(gu_f - 0.38, -gw_t, gy_t), P(gu_f - 0.38, gw_t, gy_t), P(gu_r + 0.20, gw_t, gy_t),
                   paint, uv_scale=1.0, expected_n=(0, 0, 1))
    up = 0.5 * (rb + rt)
    # Cycle 9: bright chrome beltline trim strip along both sides under the side windows
    for sv_ in (-1.0, 1.0):
        vv_b = sv_ * (gw_b + 0.018)
        add_quad_world(scene, P(rb, vv_b, gy_b - 0.045), P(rt, vv_b, gy_b - 0.045),
                       P(rt, vv_b, gy_b + 0.005), P(rb, vv_b, gy_b + 0.005),
                       "CarChromeTrimDE", uv_scale=1.0, expected_n=(0, sv_, 0))
    # Cycle 8: cabin interior silhouette - dark dashboard slab + twin seat headrests just inside glass
    # (drawn as double interior quads slightly inset behind the glass planes so they read through windshield)
    dash_y = gy_b + 0.10
    dash_u0, dash_u1 = rt - 0.72, rt - 0.10
    add_quad_world(scene, P(dash_u0, -gw_b * 0.86, dash_y), P(dash_u1, -gw_b * 0.86, dash_y),
                   P(dash_u1, gw_b * 0.86, dash_y), P(dash_u0, gw_b * 0.86, dash_y),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(0, 0, 1))
    add_quad_world(scene, P(dash_u0, -gw_b * 0.86, dash_y), P(dash_u0, gw_b * 0.86, dash_y),
                   P(dash_u0, gw_b * 0.86, dash_y + 0.16), P(dash_u0, -gw_b * 0.86, dash_y + 0.16),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(-1, 0, 0.2))
    # front seat headrests (2 dark blocks sitting on cabin floor line behind windscreen)
    for sv_ in (-1.0, 1.0):
        hu0, hu1 = up - 0.47, up - 0.24
        hv0, hv1 = sv_ * (gw_b * 0.34), sv_ * (gw_b * 0.62)
        add_quad_world(scene, P(hu0, hv0, gy_b), P(hu1, hv0, gy_b), P(hu1, hv0, gy_b + 0.27), P(hu0, hv0, gy_b + 0.27),
                       "DarkDoorDE", uv_scale=1.0, expected_n=(0, 0, 1))
        add_quad_world(scene, P(hu0, hv1, gy_b), P(hu1, hv1, gy_b), P(hu1, hv1, gy_b + 0.27), P(hu0, hv1, gy_b + 0.27),
                       "DarkDoorDE", uv_scale=1.0, expected_n=(0, 0, 1))
    # Cycle 10: rear-window wiper arm (dark strip) + roof shark-fin antenna stub
    wb_u = rb - 0.004
    add_quad_world(scene, P(wb_u, -gw_b * 0.55, gy_b + 0.06), P(wb_u, 0.02, gy_b + 0.10),
                   P(wb_u, 0.02, gy_b + 0.135), P(wb_u, -gw_b * 0.55, gy_b + 0.095),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(-1, 0, 0.4))
    ant_u = gu_r + 0.42
    add_quad_world(scene, P(ant_u, -0.03, gy_t), P(ant_u, 0.03, gy_t), P(ant_u - 0.14, 0.02, gy_t + 0.11),
                   P(ant_u - 0.14, -0.02, gy_t + 0.11), "plinth_dark_de", uv_scale=1.0, expected_n=(0, 1, 0.3))
    add_quad_world(scene, P(ant_u, -0.03, gy_t), P(ant_u, 0.03, gy_t), P(ant_u - 0.14, 0.02, gy_t + 0.11),
                   P(ant_u - 0.14, -0.02, gy_t + 0.11), "plinth_dark_de", uv_scale=1.0, expected_n=(0, -1, -0.3))
    # B pillars (2 slim paint quads)
    for sv_ in (-1.0, 1.0):
        add_quad_world(scene, P(up - 0.05, sv_ * (gw_b + 0.012), gy_b), P(up + 0.05, sv_ * (gw_b + 0.012), gy_b),
                       P(up + 0.05, sv_ * (gw_t + 0.012), gy_t), P(up - 0.05, sv_ * (gw_t + 0.012), gy_t),
                       paint, uv_scale=1.0, expected_n=(0, sv_, 0))
    # 3) Wheels: 6-seg tires + alloy rim face on outer side, inner face solid
    segs = 6
    for wu in (wu_f, wu_r):
        for sv_ in (-1.0, 1.0):
            v_in = sv_ * (wv - ww * 0.5)
            v_out = sv_ * (wv + ww * 0.5)
            rpts_in = []
            rpts_out = []
            for k in range(segs):
                ang = math.tau * (k + 0.5) / segs
                du_, dy_ = wr * math.cos(ang), wr * math.sin(ang)
                rpts_in.append(P(wu + du_, v_in, wr + dy_))
                rpts_out.append(P(wu + du_, v_out, wr + dy_))
            for k in range(segs):
                kn = (k + 1) % segs
                # tread: outward radial normal in world = (cos a * cu, sin a, cos a * su)
                ex_ = math.cos(math.tau * (k + 0.5) / segs); ey_ = math.sin(math.tau * (k + 0.5) / segs)
                p0 = rpts_in[k]; p1 = rpts_out[k]; p2 = rpts_out[kn]; p3 = rpts_in[kn]
                add_quad_world(scene, p0, p1, p2, p3, "CarTireDE", uv_scale=1.0, expected_n=(ex_ * cu, ey_, ex_ * su))
            # Cycle 6: 4-segment dark wheel-arch fender trim over the upper half of each tire
            arch_in = wr + 0.012
            arch_out = wr + 0.082
            v_arch = v_out + sv_ * 0.006
            na = 4
            prev_ai = prev_ao = None
            arch_en = (-su * sv_, 0.0, cu * sv_)
            for ai in range(na + 1):
                ang_a = math.radians(8.0 + (164.0 * ai / na))
                du_a = math.cos(ang_a) * arch_in
                dy_a = wr + math.sin(ang_a) * arch_in
                du_o = math.cos(ang_a) * arch_out
                dy_o = wr + math.sin(ang_a) * arch_out - 0.025 * (1.0 - math.sin(ang_a)) * 2.0
                ai_pt = P(wu + du_a, v_arch, dy_a)
                ao_pt = P(wu + du_o, v_arch, max(wr * 0.55, dy_o))
                if prev_ai is not None:
                    add_quad_world(scene, prev_ai, prev_ao, ao_pt, ai_pt, "plinth_dark_de", uv_scale=1.0, expected_n=arch_en)
                prev_ai, prev_ao = ai_pt, ao_pt
            # Cycle 10: dark inner wheel-arch liner crescent just inside the fender trim (depth shadow)
            arch2_in = wr + 0.004
            arch2_out = wr + 0.040
            v_lin = v_out + sv_ * 0.001
            prev_li = prev_lo = None
            for ai in range(5):
                ang_a = math.radians(10.0 + (160.0 * ai / 4.0))
                du_a = math.cos(ang_a) * arch2_in; dy_a = wr + math.sin(ang_a) * arch2_in
                du_o = math.cos(ang_a) * arch2_out; dy_o = wr + math.sin(ang_a) * arch2_out
                li_pt = P(wu + du_a, v_lin, dy_a); lo_pt = P(wu + du_o, v_lin, dy_o)
                if prev_li is not None:
                    add_quad_world(scene, prev_li, prev_lo, lo_pt, li_pt, "CarTireDE", uv_scale=1.0, expected_n=arch_en)
                prev_li, prev_lo = li_pt, lo_pt
            # outer alloy face (fan of 6 tris) + recessed dark hubcap centre
            v_alloy = v_out + sv_ * 0.004
            c_pt = P(wu, v_alloy, wr)
            for k in range(segs):
                kn = (k + 1) % segs
                add_tri_world(scene, c_pt, rpts_out[k], rpts_out[kn], "CarRimDE", uv_scale=1.0,
                              expected_n=(-su * sv_, 0.0, cu * sv_))
            # 5-seg dark hub centre cap (slightly proud of alloy face) with bright centre stud
            v_hub = v_alloy + sv_ * 0.006
            hub_r = wr * 0.30
            hub_en = (-su * sv_, 0.0, cu * sv_)
            h_pts = [P(wu + math.cos(math.tau * (k + 0.5) / 5) * hub_r, v_hub, wr + math.sin(math.tau * (k + 0.5) / 5) * hub_r) for k in range(5)]
            hc = P(wu, v_hub + sv_ * 0.004, wr)
            for k in range(5):
                add_tri_world(scene, hc, h_pts[k], h_pts[(k + 1) % 5], "plinth_dark_de", uv_scale=1.0, expected_n=hub_en)
            add_quad_world(scene, P(wu - 0.045, v_hub + sv_ * 0.008, wr - 0.045), P(wu + 0.045, v_hub + sv_ * 0.008, wr - 0.045),
                           P(wu + 0.045, v_hub + sv_ * 0.008, wr + 0.045), P(wu - 0.045, v_hub + sv_ * 0.008, wr + 0.045),
                           "GalvSteelDE", uv_scale=1.0, expected_n=hub_en)
    # 4) Lamps, grille & mirrors (front = +u); mounted on the chamfered end faces (Cycle 11)
    uf = secs[-1][0] + 0.075 + 0.004
    ur = secs[0][0] - 0.075 - 0.004
    zf = 0.56 if style != "van" else 0.68
    for sv_ in (-1.0, 1.0):
        # headlights (front end face)
        add_quad_world(scene, P(uf, sv_ * 0.50, zf), P(uf, sv_ * 0.26, zf), P(uf, sv_ * 0.26, zf + 0.12), P(uf, sv_ * 0.50, zf + 0.12),
                       "GalvSteelDE", uv_scale=1.0, expected_n=(1, 0, 0))
        # taillights (rear end face)
        add_quad_world(scene, P(ur, sv_ * 0.47, zf + 0.08), P(ur, sv_ * 0.24, zf + 0.08), P(ur, sv_ * 0.24, zf + 0.20), P(ur, sv_ * 0.47, zf + 0.20),
                       "RedSteelDE", uv_scale=1.0, expected_n=(-1, 0, 0))
        # side mirrors: boxed housing (outer paint, inner glass, top, bottom, front, back) + dark stalk
        m_u0, m_u1 = rt - 0.22, rt - 0.05
        m_y0, m_y1 = gy_b + 0.04, gy_b + 0.19
        m_v0, m_v1 = sv_ * (gw_b + 0.055), sv_ * (gw_b + 0.135)
        add_quad_world(scene, P(m_u0, m_v1, m_y0), P(m_u1, m_v1, m_y0), P(m_u1, m_v1, m_y1), P(m_u0, m_v1, m_y1),
                       paint, uv_scale=1.0, expected_n=(0, sv_, 0))
        add_quad_world(scene, P(m_u0, m_v0, m_y0), P(m_u1, m_v0, m_y0), P(m_u1, m_v0, m_y1), P(m_u0, m_v0, m_y1),
                       "ReflectBandDE", uv_scale=1.0, expected_n=(0, -sv_, 0))
        add_quad_world(scene, P(m_u0, m_v0, m_y1), P(m_u1, m_v0, m_y1), P(m_u1, m_v1, m_y1), P(m_u0, m_v1, m_y1),
                       paint, uv_scale=1.0, expected_n=(0, 0, 1))
        add_quad_world(scene, P(m_u1, m_v0, m_y0), P(m_u1, m_v1, m_y0), P(m_u1, m_v1, m_y1), P(m_u1, m_v0, m_y1),
                       paint, uv_scale=1.0, expected_n=(1, 0, 0))
        add_quad_world(scene, P(m_u0, m_v0, m_y0), P(m_u0, m_v1, m_y0), P(m_u0, m_v1, m_y1), P(m_u0, m_v0, m_y1),
                       paint, uv_scale=1.0, expected_n=(-1, 0, 0))
        add_bar_lite(scene, P(rt - 0.10, sv_ * (gw_b + 0.01), gy_b + 0.08)[0], gy_b + 0.08, P(rt - 0.10, sv_ * (gw_b + 0.01), gy_b + 0.08)[2],
                     0.0, 0.04, abs(m_v1 - m_v0) * 0.9, 0.04, "plinth_dark_de")
    # dark front grille + lower bumper valance + rear diffuser strip on chamfered ends
    add_quad_world(scene, P(uf, -0.27, zf - 0.07), P(uf, 0.27, zf - 0.07), P(uf, 0.27, zf + 0.10), P(uf, -0.27, zf + 0.10),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(1, 0, 0))
    add_quad_world(scene, P(uf, -0.42, zf - 0.17), P(uf, 0.42, zf - 0.17), P(uf, 0.42, zf - 0.07), P(uf, -0.42, zf - 0.07),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(1, 0, 0))
    add_quad_world(scene, P(ur, -0.42, zf - 0.10), P(ur, 0.42, zf - 0.10), P(ur, 0.42, zf + 0.03), P(ur, -0.42, zf + 0.03),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(-1, 0, 0))
    # bright license plate (rear)
    add_quad_world(scene, P(ur - 0.004, -0.22, zf + 0.05), P(ur - 0.004, 0.22, zf + 0.05),
                   P(ur - 0.004, 0.22, zf + 0.17), P(ur - 0.004, -0.22, zf + 0.17),
                   "ReflectBandDE", uv_scale=1.0, expected_n=(-1, 0, 0))
    # Cycle 13: dark rear plate recess frame (4 thin strips) + chrome trunk badge + front emblem
    for (ua_, ub_, ya_, yb_) in ((-0.25, 0.25, zf + 0.170, zf + 0.195), (-0.25, 0.25, zf + 0.025, zf + 0.050),
                                 (-0.25, -0.22, zf + 0.050, zf + 0.170), (0.22, 0.25, zf + 0.050, zf + 0.170)):
        add_quad_world(scene, P(ur - 0.002, ua_, ya_), P(ur - 0.002, ub_, ya_),
                       P(ur - 0.002, ub_, yb_), P(ur - 0.002, ua_, yb_),
                       "plinth_dark_de", uv_scale=1.0, expected_n=(-1, 0, 0))
    add_quad_world(scene, P(ur - 0.003, -0.055, zf + 0.235), P(ur - 0.003, 0.055, zf + 0.235),
                   P(ur - 0.003, 0.055, zf + 0.275), P(ur - 0.003, -0.055, zf + 0.275),
                   "CarChromeTrimDE", uv_scale=1.0, expected_n=(-1, 0, 0))
    add_quad_world(scene, P(uf + 0.002, -0.045, zf + 0.130), P(uf + 0.002, 0.045, zf + 0.130),
                   P(uf + 0.002, 0.045, zf + 0.170), P(uf + 0.002, -0.045, zf + 0.170),
                   "CarChromeTrimDE", uv_scale=1.0, expected_n=(1, 0, 0))
    # Cycle 11: chrome fuel-filler cap disc on rear fender (+v side)
    ff_u0, ff_u1 = wu_r - 0.07, wu_r + 0.09
    ff_v = W * 0.5 - 0.005
    add_quad_world(scene, P(ff_u0, ff_v, 0.70), P(ff_u1, ff_v, 0.70), P(ff_u1, ff_v, 0.82), P(ff_u0, ff_v, 0.82),
                   "CarChromeTrimDE", uv_scale=1.0, expected_n=(0, 1, 0))
    # Cycle 12: chrome exhaust tip + dark bore at rear bumper corner, and high-mount brake-light strip
    ex_u = ur - 0.006
    add_quad_world(scene, P(ex_u, 0.26, 0.33), P(ex_u, 0.44, 0.33), P(ex_u, 0.44, 0.41), P(ex_u, 0.26, 0.41),
                   "CarChromeTrimDE", uv_scale=1.0, expected_n=(-1, 0, 0))
    ex_u2 = ur - 0.010
    add_quad_world(scene, P(ex_u2, 0.285, 0.348), P(ex_u2, 0.415, 0.348), P(ex_u2, 0.415, 0.392), P(ex_u2, 0.285, 0.392),
                   "plinth_dark_de", uv_scale=1.0, expected_n=(-1, 0, 0))
    # third brake light strip at the top of the rear window glass (t=0.93 up the slope)
    hb_u = rb + 0.93 * ((gu_r + 0.20) - rb) - 0.008
    hb_y0 = gy_b + 0.93 * (gy_t - gy_b)
    hb_v = (gw_b + 0.93 * (gw_t - gw_b)) * 0.52
    add_quad_world(scene, P(hb_u, -hb_v, hb_y0), P(hb_u, hb_v, hb_y0),
                   P(hb_u, hb_v, hb_y0 + 0.032), P(hb_u, -hb_v, hb_y0 + 0.032),
                   "RedSteelDE", uv_scale=1.0, expected_n=(-1, 0, 0.5))
    # Cycle 7: 2 chrome grille slats + dark lower rocker skirts along both sides
    for zs_ in (zf - 0.015, zf + 0.055):
        add_quad_world(scene, P(uf + 0.004, -0.24, zs_), P(uf + 0.004, 0.24, zs_),
                       P(uf + 0.004, 0.24, zs_ + 0.022), P(uf + 0.004, -0.24, zs_ + 0.022),
                       "GalvSteelDE", uv_scale=1.0, expected_n=(1, 0, 0))
    for sv_ in (-1.0, 1.0):
        vv_ = sv_ * (W * 0.5 * 0.86 + 0.012)
        add_quad_world(scene, P(r0[0] + 0.30, vv_, 0.22), P(rN[0] - 0.30, vv_, 0.22),
                       P(rN[0] - 0.30, vv_, 0.34), P(r0[0] + 0.30, vv_, 0.34),
                       "plinth_dark_de", uv_scale=1.0, expected_n=(0, sv_, 0))
    # 5) Compact collision box (interior sample-safe) + props anchor
    scene.register_collision_box(f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
                                 wx, wz, L - 0.70, W - 0.34, float(yaw_p), y_ground_ref, H)
    scene.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(y_ground_ref, 3), "anchor_y": round(y_ground_ref, 3),
        "bottom_y": round(y_ground_ref, 3), "embed_m": 0.0, "overridden_base": True,
    })


_PARKED_CAR_SPOTS = {
    0: [
        (3574.9, -6586.6, -97.4, "sedan", (156, 161, 168)),   # Virchowstrasse (pavement bay)
        (3572.8, -6570.5, -97.4, "wagon", (38, 58, 98)),
        (3576.2, -6531.4, -97.4, "sedan", (176, 44, 40)),
        (3604.0, -6862.0, 0.0, "van", (208, 206, 198)),       # Freiherr-vom-Stein-Strasse sett bay
    ],
    1: [
        (3804.0, -6490.0, 90.0, "sedan", (168, 172, 178)),    # Pettenkoferstrasse
        (3726.0, -6594.0, 90.0, "wagon", (48, 54, 60)),
        (3766.0, -6540.0, 90.0, "sedan", (146, 40, 36)),
    ],
    2: [
        (3905.9, -6942.9, 178.6, "wagon", (160, 164, 170)),   # Goethestraße south curb
        (3866.0, -6500.0, 0.0, "sedan", (56, 74, 110)),       # Heubnerstrasse
        (3876.0, -6834.0, 0.0, "van", (198, 196, 188)),       # Herkulesstrasse
    ],
    3: [
        (3978.0, -6941.0, 178.4, "sedan", (150, 155, 162)),   # Goethestraße south curb
        (4041.4, -6939.2, 178.4, "wagon", (150, 42, 38)),
        (4075.7, -6938.2, 178.4, "sedan", (60, 68, 78)),
        (4043.2, -6930.7, 178.4, "van", (206, 204, 196)),
    ],
    4: [
        (4085.8, -6938.0, 178.4, "sedan", (162, 166, 172)),   # Goethestraße
        (4123.7, -6818.1, 89.0, "wagon", (44, 66, 104)),      # Huttenstrasse
        (4123.1, -6783.0, 89.0, "van", (200, 198, 190)),
        (4122.2, -6732.8, 89.0, "sedan", (44, 48, 52)),
        (4150.0, -6938.0, 178.4, "wagon", (154, 42, 38)),
    ],
    5: [
        (4188.0, -6602.0, 90.0, "sedan", (158, 162, 168)),    # Hupfeldstrasse side bay
        (4170.5, -6936.0, 178.6, "wagon", (46, 70, 108)),     # Goethestrasse
        (4186.0, -6936.0, 178.6, "sedan", (176, 46, 42)),
        (4236.8, -6934.4, 178.6, "van", (204, 202, 194)),
        (4244.7, -6925.8, 178.6, "sedan", (52, 56, 62)),
    ],
}


def add_parked_cars_strip(scene, strip_rect, strip_idx, gt_buildings):
    """Place grounded sculpted German cars on verified non-asphalt paved side-street bays.
    Every candidate is validated against live FSB asphalt clearance (wheels, footprint AND
    collision-box interior samples), local wheel-plane slope, existing mesh vertices, native
    trees, lamps and building footprints (0 road_hits / levitation / wheel_sink)."""
    fsb = scene.fsb
    bx0, bx1, bz0, bz1 = strip_rect
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    placed = []
    n = 0
    for (wx, wz, yaw_p, style, color) in _PARKED_CAR_SPOTS.get(strip_idx, []):
        if not (bx0 + 3.0 <= wx <= bx1 - 3.0 and bz0 + 3.2 <= wz <= bz1 - 3.2):
            continue
        rad = math.radians(yaw_p)
        cu, su = math.cos(rad), math.sin(rad)
        # 1) building clearance
        bld_hit = False
        for b in gt_buildings:
            poly = b.get("polygon_world") or []
            if not poly:
                continue
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            if min(xs) - 2.0 <= wx <= max(xs) + 2.0 and min(zs) - 2.0 <= wz <= max(zs) + 2.0:
                bld_hit = True
                break
        if bld_hit:
            continue
        # 2) FSB surface: no asphalt anywhere under/near footprint, including collision-box samples
        L_c, W_c = (4.40, 1.56) if style == "van" else ((4.16, 1.46) if style == "wagon" else (4.02, 1.44))
        pts = []
        for u in (-2.36, -1.6, -0.8, 0.0, 0.8, 1.6, 2.36):
            for v in (-1.05, -0.5, 0.5, 1.05):
                pts.append((wx + u * cu - v * su, wz + u * su + v * cu))
        for s_u in (-0.42, 0.0, 0.42):
            for s_v in (-0.42, 0.0, 0.42):
                pts.append((wx + s_u * L_c * cu - s_v * W_c * su, wz + s_u * L_c * su + s_v * W_c * cu))
        ok_surf = True
        for (qx, qz) in pts:
            if fsb.has_asphalt(qx, qz) or scene.is_asphalt(qx, qz) or fsb.has_asphalt_pad(qx, qz, pad=0.03):
                ok_surf = False
                break
        if not ok_surf:
            continue
        # 3) wheel-ground plane slope check
        wheels = []
        for lx in (1.34, -1.28):
            for ly in (0.80, -0.80):
                wx_ = wx + lx * cu - ly * su
                wz_ = wz + lx * su + ly * cu
                wheels.append((wx_, wz_, float(scene.ground_y(wx_, wz_))))
        wys = [t[2] for t in wheels]
        if max(wys) - min(wys) > 0.045:
            continue
        # 4) native trees / lamps / other cars clearance
        if any(math.hypot(wx - float(t["x"]), wz - float(t["z"])) < 3.0 for t in scene.tree_instances):
            continue
        if any(math.hypot(wx - lx, wz - lz) < 2.2 for (lx, lz) in scene.lamp_positions):
            continue
        if any(math.hypot(wx - px, wz - pz) < 6.2 for (px, pz) in placed):
            continue
        # 5) existing opaque geometry collision
        cx_l, cy_l, _ = scene.to_local(wx, min(wys), wz)
        gmin_local = min(wys) - ay
        clash = False
        hl_l, hw_l = 2.56, 1.20
        for vx, vy, vz in scene.mesh.verts:
            dx_ = vx - cx_l
            dy_ = vy - cy_l
            if abs(dx_) > hl_l or abs(dy_) > hw_l:
                continue
            if vz < gmin_local + 0.16:
                continue
            u_ = dx_ * cu - dy_ * su
            v_ = dx_ * su - dy_ * cu
            if abs(u_) <= hl_l and abs(v_) <= hw_l:
                clash = True
                break
        if clash:
            continue
        # 6) seat the car: wheel bottoms at min wheel ground - 0.012 m (flush, zero hover, <=0.05 sink)
        y_ground_ref = min(wys) - 0.012
        try:
            add_parked_car_c5(scene, wx, wz, yaw_p, style=style, color=color, y_ground_ref=y_ground_ref)
            placed.append((wx, wz))
            n += 1
        except Exception as exc:
            print(f"  [warn] parked car skipped at ({wx},{wz}): {exc}")
    return n


def finalize_clean_physics(scene):
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    verts = scene.mesh.verts

    def wv(i):
        lx, ly, lz = verts[i]
        return (lx + ax, lz + ay, -ly + az)

    vx_info = {}

    def v_asph(i):
        info = vx_info.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            vx_info[i] = info
        return info

    def _is_curb_m(ml):
        return any(k in ml for k in ("curb", "kerb", "bordstein", "gutter"))

    def _is_rm_m(mn):
        low = mn.lower()
        return mn.startswith("RM_") or low.startswith("rm_") or "_rm_" in low

    new_faces, new_mats, new_uvs, new_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(scene.mesh.faces):
        mname = scene.mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm_m(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                wx, wy, wz = wv(vi)
                dy = wy - ry
                if _is_curb_m(ml) and 0.0 <= dy <= 0.30:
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
    if dropped:
        print(f"  [KS-030 finalize] {scene.name}: dropped {dropped} road-hit faces", flush=True)

    nv = len(scene.mesh.verts)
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

    for f in scene.mesh.faces:
        a = f[0]
        for b in f[1:]:
            union(a, b)
    inv = 1.0 / 0.20
    bins = {}
    for i in range(nv):
        p = verts[i]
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
    for fi, f in enumerate(scene.mesh.faces):
        mn = scene.mesh.face_mats[fi]
        for vi in f:
            if vi not in v_mat:
                v_mat[vi] = mn

    comp_sum = {}
    for r, vids in comp_verts.items():
        if len(vids) < 3:
            continue
        wpts = [wv(i) for i in vids]
        xs = [p[0] for p in wpts]
        ys = [p[1] for p in wpts]
        zs = [p[2] for p in wpts]
        lo = (min(xs), min(ys), min(zs))
        hi = (max(xs), max(ys), max(zs))
        span_xz = max(hi[0] - lo[0], hi[2] - lo[2])
        comp_h = hi[1] - lo[1]
        bottom_y = lo[1]
        top_y = hi[1]
        bot_pts = [p for p in wpts if p[1] <= bottom_y + max(0.05, min(0.5, comp_h * 0.1))]
        if not bot_pts:
            bot_pts = wpts
        ws = bot_pts[::max(1, len(bot_pts) // 12)]
        gvals = [fsb.surface_y(x, z, mode="max_ground") for x, _, z in ws]
        for xq, zq in ((lo[0], lo[2]), (hi[0], lo[2]), (lo[0], hi[2]), (hi[0], hi[2]),
                       (0.5 * (lo[0] + hi[0]), 0.5 * (lo[2] + hi[2]))):
            gvals.append(fsb.surface_y(float(xq), float(zq), mode="max_ground"))
        gmin = min(gvals) if gvals else fsb.hgt_at(lo[0], lo[2])
        if span_xz <= 8.0:
            gap = bottom_y - gmin
        else:
            sub2 = bot_pts[::max(1, len(bot_pts) // 40)]
            gaps = [float(p[1]) - fsb.surface_y(float(p[0]), float(p[2]), mode="max_ground") for p in sub2]
            gaps.sort()
            gap = gaps[int(0.1 * (len(gaps) - 1))] if gaps else (bottom_y - gmin)
        mats = set(v_mat.get(i, "") for i in vids[:24])
        comp_sum[r] = {
            "vids": vids, "wpts": wpts, "lo": lo, "hi": hi, "span_xz": span_xz,
            "comp_h": comp_h, "bottom_y": bottom_y, "top_y": top_y,
            "gmin": gmin, "gap": gap, "mats": mats,
        }

    supported = set()
    for r, cs in comp_sum.items():
        if cs["gap"] <= 0.30 and len(cs["vids"]) >= 8:
            supported.add(r)
    cs_list = list(comp_sum.items())
    for _ in range(4):
        added = 0
        sup_items = [(r, comp_sum[r]) for r in supported]
        for r, cs in cs_list:
            if r in supported:
                continue
            lo, hi = cs["lo"], cs["hi"]
            cx_c, cz_c = 0.5 * (lo[0] + hi[0]), 0.5 * (lo[2] + hi[2])
            for sr, st in sup_items:
                slo, shi = st["lo"], st["hi"]
                pad_xz = 1.85 if st["comp_h"] >= 2.0 else 1.25
                ox = min(hi[0] + pad_xz, shi[0]) - max(lo[0] - pad_xz, slo[0])
                oz = min(hi[2] + pad_xz, shi[2]) - max(lo[2] - pad_xz, slo[2])
                if ox <= 0 or oz <= 0:
                    continue
                if slo[1] <= cs["top_y"] + 1.25 and shi[1] >= cs["bottom_y"] - 1.50:
                    supported.add(r)
                    added += 1
                    break
                if slo[0] <= cx_c <= shi[0] and slo[2] <= cz_c <= shi[2] and cs["bottom_y"] <= shi[1] + 2.5:
                    supported.add(r)
                    added += 1
                    break
        if added == 0:
            break

    anchored = 0
    for r, cs in comp_sum.items():
        gap = cs["gap"]
        if gap <= 0.05 or r in supported:
            continue
        mstr = " ".join(cs["mats"]).lower()
        if any(k in mstr for k in ("catenary", "wire", "cable", "hoist")):
            continue
        if any(k in mstr for k in ("rm_",)):
            continue
        if cs["comp_h"] < 0.35 and cs["span_xz"] > 4.0 and len(cs["vids"]) < 400:
            continue
        vids = cs["vids"]
        lo_idx = min(vids, key=lambda i: verts[i][2])
        wx0, wy0, wz0 = wv(lo_idx)
        ax_x, ax_z = wx0, wz0
        if fsb.has_asphalt(ax_x, ax_z):
            cx_w = sum(p[0] for p in cs["wpts"]) / len(cs["wpts"])
            cz_w = sum(p[2] for p in cs["wpts"]) / len(cs["wpts"])
            found = False
            for fac_k in (0.25, 0.5, 0.75, 1.0, 1.4, 1.9):
                tx = wx0 + (cx_w - wx0) * fac_k
                tz = wz0 + (cz_w - wz0) * fac_k
                if not fsb.has_asphalt(tx, tz):
                    ax_x, ax_z = tx, tz
                    found = True
                    break
            if not found:
                continue
        y_bot = cs["gmin"] - 0.45
        lo_local = verts[lo_idx]
        w_ = 0.06
        a_b0 = scene.to_local(ax_x - w_, y_bot, ax_z)
        a_b1 = scene.to_local(ax_x + w_, y_bot, ax_z)
        idxs = [
            scene.mesh.add_vert(*a_b0),
            scene.mesh.add_vert(*a_b1),
            scene.mesh.add_vert(*lo_local),
            scene.mesh.add_vert(*lo_local),
        ]
        scene.mesh.add_face(idxs, "RM_AnchorHidden", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        anchored += 1
    if anchored:
        print(f"  [KS-030 finalize] {scene.name}: anchored {anchored} raised components", flush=True)


# ==============================================================================
# Strip partitioning & scene builders
# ==============================================================================
def compute_strips(gt):
    kept = dedupe_buildings(gt)
    try:
        attach_osm_shops(kept, gt)
    except Exception as exc:
        print("  [warn] attach_osm_shops:", exc)
    # global deterministic ordering index by sorted (name,area desc) already from dedupe
    # Precompute wings + meta + cost
    infos = []
    for idx, b in enumerate(kept):
        meta = classify_building(b, idx)
        poly = b.get("poly_clean") or _clean_poly(b["polygon_world"])
        rects = decompose_footprint(poly, max_wings=10)
        if not rects:
            continue
        cost = _estimate_building_cost(b, rects, meta)
        infos.append({"bld": b, "idx": idx, "meta": meta, "rects": rects, "cost": cost,
                      "cx": float(b["cx"]), "cz": float(b["cz"])})
    infos.sort(key=lambda d: d["cx"])
    total_cost = sum(d["cost"] for d in infos)
    target = total_cost / N_STRIPS
    cuts = [STRIP_X0]
    acc = 0.0
    next_k = 1
    for i, d in enumerate(infos):
        acc += d["cost"]
        while next_k < N_STRIPS and acc >= target * next_k - 1e-6:
            # put cut between previous cx and current cx (never split same centroid)
            prev_cx = infos[i - 1]["cx"] if i > 0 else STRIP_X0 + 1.0
            cur_cx = d["cx"]
            if prev_cx >= cur_cx - 0.02:
                # same centroid; push cut just after current cluster - find next different cx
                j = i + 1
                while j < len(infos) and infos[j]["cx"] - cur_cx < 0.25:
                    j += 1
                nxt = infos[j]["cx"] if j < len(infos) else STRIP_X1
                cut = 0.5 * (cur_cx + nxt) if j < len(infos) else STRIP_X1 - 0.5
            else:
                cut = 0.5 * (prev_cx + cur_cx)
            cut = max(cuts[-1] + 1.0, min(STRIP_X1 - (N_STRIPS - next_k) * 0.2, cut))
            cuts.append(round(cut, 2))
            next_k += 1
    while len(cuts) < N_STRIPS:
        cuts.append(round(STRIP_X1 - (N_STRIPS - len(cuts)) * (STRIP_X1 - cuts[-1]) / (N_STRIPS - len(cuts) + 1), 2))
    cuts.append(STRIP_X1)
    # ensure strictly increasing rounded
    for i in range(1, len(cuts) - 1):
        if cuts[i] <= cuts[i - 1] + 0.5:
            cuts[i] = round(cuts[i - 1] + 0.5, 2)
    strips = []
    names = [
        "KS-030 West Rotes Kreuz & Kirchweg",
        "KS-030 West-Centre Herzzentrum & Wilhelmshoeher Allee",
        "KS-030 Centre Berlepschstrasse & Allee",
        "KS-030 Centre-North Hupfeldschule & Hansteinstrasse",
        "KS-030 North-East Astrid-Schule & Kindergarten",
        "KS-030 East Wehlheiden Mutterhauskirche & Kolbe-Heim",
    ]
    ids = ["ks030_s0_west_rotes_kreuz", "ks030_s1_herzzentrum_allee", "ks030_s2_berlepsch_allee",
           "ks030_s3_hupfeldschule", "ks030_s4_astrid_kindergarten", "ks030_s5_mutterhaus_kolbe"]
    for i in range(N_STRIPS):
        x0, x1 = cuts[i], cuts[i + 1]
        rect = (x0, x1, STRIP_Z0, STRIP_Z1)
        blds = [d for d in infos if x0 <= d["cx"] < x1]
        strips.append({"i": i, "id": ids[i], "name": names[i], "rect": rect, "items": blds})
    # sanity
    assigned = sum(len(s["items"]) for s in strips)
    assert assigned == len(infos), f"strip assignment mismatch {assigned}!={len(infos)}"
    return strips, infos


def _allee_z(x):
    return -6747.0 + (x - 3576.0) * 0.0682


def build_strip(gt, strip, gt_buildings):
    scene = make_scene(strip["id"])
    register_custom_materials(scene)
    rect = strip["rect"]
    spot_fn = make_safe_checker(scene, rect, gt_buildings)
    rng = random.Random(3030 + strip["i"] * 131)
    printed = []

    def log(msg):
        print(f"[{strip['id']}] {msg}", flush=True)

    # 1. Buildings (named/large first)
    items = sorted(strip["items"], key=lambda d: (0 if d["meta"]["named_text"] else 1, -d["bld"]["area_m2"]))
    nb_built = 0
    # Cycle 5: side-street retail / services fallback names - expanded to up to 10 per strip,
    # oriented toward their street centreline, with a compact shared name pool (limited sign textures).
    SIDE_SHOP_POOL = ["BACKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS", "REISEBUERO", "FOTOSTUDIO"]
    side_streets = [
        ("z", -6625.0, 3505.0, 4090.0, "Hansteinstrasse"),
        ("x", 4121.0, -6715.0, -6430.0, "Hupfeldstrasse"),
        ("x", 4001.0, -6700.0, -6434.0, "Oetkerstrasse"),
        ("z", -6827.0, 3608.0, 4255.0, "Herkulesstrasse"),
        ("x", 3578.0, -6740.0, -6400.0, "Virchowstrasse"),
        ("z", -6536.0, 3839.0, 3999.0, "Heubnerstrasse"),
        ("z", -6496.0, 3500.0, 3822.0, "Bergmannstrasse"),
        # Cycle 6: s5 east blocks (Pfeifferstrasse, Franz-Treller-Strasse, Goethestrasse, Kirchweg)
        ("x", 4227.0, -6693.0, -6604.0, "Pfeifferstrasse"),
        ("x", 4219.0, -6604.0, -6525.0, "Pfeifferstrasse"),
        ("x", 4212.0, -6525.0, -6440.0, "Pfeifferstrasse"),
        ("z", -6931.0, 4080.0, 4255.0, "Goethestrasse"),
        ("z", -6422.0, 4160.0, 4255.0, "Franz-Treller-Strasse"),
    ]
    house_n = 0
    # prefer buildings directly facing a side street (closest first) so shopfronts cluster on real retail frontages
    _cand = []
    for d in items:
        b = d["bld"]
        meta = d["meta"]
        cx_, cz_ = float(b.get("cx") or 0.0), float(b.get("cz") or 0.0)
        min_tier = 2 if strip["i"] == 5 else 3
        min_h = 8.5 if strip["i"] == 5 else 9.5
        min_area = 45.0 if strip["i"] == 5 else 0.0
        if meta["institutional"] or meta["osm_shop"] or meta["tier"] < min_tier:
            continue
        if float(b.get("height_m") or 0.0) < min_h or float(b.get("area_m2") or 0.0) < min_area:
            continue
        best_sd, best_sn, best_t = 1e9, "", None
        for (axis, coord, lo, hi, nm) in side_streets:
            if axis == "z":
                if lo <= cx_ <= hi:
                    dd = abs(cz_ - coord)
                    if dd < best_sd:
                        best_sd, best_sn, best_t = dd, nm, (cx_, coord)
            else:
                if lo <= cz_ <= hi:
                    dd = abs(cx_ - coord)
                    if dd < best_sd:
                        best_sd, best_sn, best_t = dd, nm, (coord, cz_)
        sd_lim = 25.5 if strip["i"] == 5 else 19.0
        if best_sn and best_sd < sd_lim:
            _cand.append((best_sd, -float(b.get("area_m2") or 0.0), d["idx"], b, best_t))
    _cand.sort(key=lambda t: (t[0], t[1]))
    for (_sd, _negab, _idx, b, _bt) in _cand:
        if house_n >= (12 if strip["i"] == 5 else 10):
            break
        b["_side_shop"] = SIDE_SHOP_POOL[(strip["i"] * 3 + house_n) % len(SIDE_SHOP_POOL)]
        b["_side_shop_t"] = _bt
        house_n += 1
    for d in items:
        b = d["bld"]
        if "Mutterhauskirche" in (b.get("name") or "") and b["area_m2"] > 80:
            add_mutterhauskirche(scene, b)
            nb_built += 1
            continue
        b["_near_allee"] = (abs(float(b["cz"]) - _allee_z(float(b["cx"]))) < 34.0)
        n = build_building(scene, b, d["idx"], strip["id"], rect, rng)
        nb_built += n
    # 2. Tram platforms / rails / furniture / catenary
    add_platforms_strip(scene, gt["fsb"], rect)
    nrails = add_tram_rails_strip(scene, gt["fsb"], rect)
    placed_masts = []
    add_tram_stop_furniture(scene, gt["fsb"], spot_fn, rect, placed_masts)
    add_catenary_wires_strip(scene, gt["fsb"], rect, placed_masts)
    # Crosswalk RM_CrosswalkWhite decals at key junctions
    cw_specs = [
        ((3920.0, -6702.0), (3930.0, -6736.0), 3.0),
        ((3562.0, -6744.0), (3568.0, -6762.0), 3.0),
        ((4115.0, -6696.0), (4120.0, -6726.0), 3.0),
    ]
    for p0, p1, w in cw_specs:
        add_crosswalk_rm(scene, p0, p1, width=w, strip_rect=rect)
    # Cycle 3: OSM-anchored zebra crossings + stop lines + Allee lane/edge lines + parking ticks
    mk = add_road_markings_strip(scene, gt["fsb"], rect, gt)
    # 3. Curbs along all OSM streets in this strip
    add_osm_curbs(scene, gt["osm"].get("streets", []), rect, offset_m=3.2)
    # 4. Props + trees
    stat = add_props_and_trees(scene, spot_fn, gt, rect, rng, strip["i"])
    # 4b. Cycle 5: grounded parked cars on side-street bays
    n_cars = add_parked_cars_strip(scene, rect, strip["i"], gt_buildings)
    # 5. Flush building faces & clean physics
    for _b in scene.building_records:
        _b.flush_faces()
    finalize_clean_physics(scene)
    log(f"buildings={nb_built} rects={len(scene.building_records)} verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} "
        f"trees={stat['trees']} cars={n_cars} shops={getattr(scene, '_shop_cnt', 0)} side_shops={getattr(scene, '_side_shop_cnt', 0)}/{house_n} rails={nrails} masts={len(placed_masts)} marks={mk}")
    return scene, {"trees": stat["trees"], "cars": n_cars, "rails": nrails, "masts": len(placed_masts), "buildings": nb_built, "marks": mk}


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    strips, infos = compute_strips(gt)
    print("KS-030 strips:")
    for s in strips:
        print(f"  s{s['i']} {s['id']}: x=[{s['rect'][0]:.2f},{s['rect'][1]:.2f}] "
              f"bldgs={len(s['items'])} est_verts={sum(d['cost'] for d in s['items'])}")
    only_env = os.environ.get("KS030_ONLY_STRIP", "").strip()
    only = set(int(v) for v in only_env.split(",") if v.strip().isdigit()) if only_env else None
    gt_buildings = gt["buildings"]
    specs = []
    summaries = []
    for s in strips:
        if only is not None and s["i"] not in only:
            continue
        scene, stat = build_strip(gt, s, gt_buildings)
        glb_path = os.path.join(LANDMARKS_DIR, f"{s['id']}.glb")
        max_mib_env = float(os.environ.get("KS030_MAX_MIB", "2.20"))
        try:
            ok, rep = scene.build_and_verify(glb_path, max_mib=max_mib_env, raise_on_fail=False)
        except Exception as exc:
            print(f"[{s['id']}] EXPORT FAILED: {exc} verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()}", flush=True)
            ok, rep = False, {"size_mib": None, "errors": [str(exc)], "verts": len(scene.mesh.verts), "tris": scene.mesh.triangle_count()}
        hg = rep.get("hard_gates", {})
        print(f"[{s['id']}] ok={ok} size={rep.get('size_mib')} verts={rep.get('verts')} tris={rep.get('tris')} "
              f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} "
              f"masks={len(rep.get('masks', []))} imgs={rep.get('image_count')} mats={rep.get('material_count')}", flush=True)
        if not ok:
            print(f"  [WARN] hard_gates errors: {hg.get('errors') or rep.get('errors')}", flush=True)
        extra = [{"minX": s["rect"][0], "maxX": s["rect"][1], "minZ": s["rect"][2], "maxZ": s["rect"][3]}]
        specs.append({"scene": scene, "id": s["id"], "name": s["name"], "glb": glb_path, "report": rep, "extra_masks": extra})
        summaries.append({"id": s["id"], "glb": glb_path, "size_mib": rep.get("size_mib"),
                          "verts": rep.get("verts"), "tris": rep.get("tris"),
                          "hard_gates": hg, "errors": rep.get("errors")})
    if only is None:
        res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
        print("Registered KS-030 scenes:", json.dumps({
            k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k in ("registered", "total_buildings", "sacred_tha_intact", "sector_id")
        }))
        summary_path = os.path.join(BUILD_DIR, "cycle13_build_summary.json")
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump({"sector_id": SECTOR_ID, "cycle": 13,
                       "strips": [{"id": s["id"], "rect": list(s["rect"]), "buildings": len(s["items"])} for s in strips],
                       "specs": summaries}, f, indent=2)


if __name__ == "__main__":
    main()
