#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core.py -- Core Scene, MaterialBank, and MeshAccumulator for mapkit.

Provides:
  - MapScene: wraps FSBSurfaceSampler, holds material bank, mesh accumulator,
    collision_boxes, masks, tree_instances, lamp_positions registries.
  - MaterialBank: loads Poly Haven PBR maps from pbr_lib/ and procedural PIL
    textures (strictly baseline SOF0 JPEG / PNG, 0 progressive SOF2), enforces
    DriveSim 3.0.0 window shader rules (THA7WindowAtlasDE rough 0.30-0.38,
    spec 0.16-0.20, dark interior; SpandrelPanelDE & GarageDoorSteelDE
    emissiveFactor == [0, 0, 0]).
  - MeshAccumulator: fast indexed mesh builder with per-face material, UVs
    scaled in meters, clean upward/outward normals, exports clean Blender
    objects and glTF/GLB.

Strictly 0 Cyrillic anywhere in this module.
"""

import hashlib
import math
import os
import random
import sys

# Ensure PIL and numpy are importable both inside and outside Blender
for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Determine directories relative to this file
MAPKIT_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(MAPKIT_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
PBR_LIB_DIR = os.path.join(REDZONE_DIR, "pbr_lib")
TEX_CACHE_DIR = os.path.join(MAPKIT_DIR, "_tex_cache")
LANDMARKS_GLB_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")

for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from baunatal_core_fsb_utils import FSBSurfaceSampler

# World origin of Baunatal Red Zone v3.0.0 (UTM 32N)
WORLD_ORIGIN_E = 528000.0
WORLD_ORIGIN_N = 5678000.0

os.makedirs(TEX_CACHE_DIR, exist_ok=True)


# ==============================================================================
# Coordinate conversion helpers
# ==============================================================================

def w2b(wx, wy, wz, anc_x, anc_y, anc_z):
    """Convert world (wx East, wy Up, wz South) to Blender local (X East, Y North, Z Up)."""
    return (float(wx) - float(anc_x), -(float(wz) - float(anc_z)), float(wy) - float(anc_y))


def b2w(lx, ly, lz, anc_x, anc_y, anc_z):
    """Convert Blender local (X East, Y North, Z Up) to world (wx, wy, wz)."""
    return (float(lx) + float(anc_x), float(lz) + float(anc_y), -float(ly) + float(anc_z))


def _load_font(size, bold=True):
    paths = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf",
        ]
    )
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _save_baseline_jpeg(im, path, quality=86):
    """Save strictly baseline SOF0 JPEG and assert zero SOF2 (0xFFC2) markers."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgb = im.convert("RGB") if im.mode != "RGB" else im
    rgb.save(path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {path}"
    return path


def _save_baseline_png(im, path):
    """Save baseline PNG (supports RGBA alpha)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


# ==============================================================================
# MaterialBank
# ==============================================================================

class MaterialBank:
    """
    Central material factory for mapkit.

    Guarantees:
      - Poly Haven PBR maps (diff + normal + roughness) cached at <= 512px baseline SOF0 JPEG.
      - Procedural PIL textures saved strictly as baseline SOF0 JPEG or PNG.
      - DriveSim 3.0.0 window shader contract:
          THA7WindowAtlasDE: roughness 0.34 (in 0.30-0.38), specular 0.18 (in 0.16-0.20), dark interior
          SpandrelPanelDE:   emissiveFactor = [0, 0, 0]
          GarageDoorSteelDE: emissiveFactor = [0, 0, 0]
      - Never bakes 3D trees; never emits forbidden Cyrillic in names.
    """

    def __init__(self, cache_dir=None):
        self.cache_dir = cache_dir or TEX_CACHE_DIR
        os.makedirs(self.cache_dir, exist_ok=True)
        self._blender_mats = {}
        self._tex_specs = {}
        self._proc_files = {}
        self._solid_specs = {
            "WhiteFrameDE": ((0.90, 0.90, 0.88), 0.42, 0.02, 0.34),
            "DarkMetalFrameDE": ((0.12, 0.13, 0.15), 0.38, 0.62, 0.38),
            "CarTireDE": ((0.042, 0.044, 0.048), 0.84, 0.0, 0.18),
            "CarRimDE": ((0.72, 0.74, 0.77), 0.26, 0.84, 0.48),
        }
        self._init_polyhaven_specs()

    def register_solid_mat(self, name, rgb, roughness=0.80, metallic=0.0, spec=0.25):
        """Register a procedural solid-color Principled BSDF material."""
        if name not in self._solid_specs:
            self._solid_specs[name] = (
                (float(rgb[0]), float(rgb[1]), float(rgb[2])),
                float(roughness),
                float(metallic),
                float(spec),
            )
        return name

    def register_car_paint(self, rgb_linear):
        """Register or return a deterministic metallic car paint material key."""
        r, g, b = rgb_linear[:3]
        key = f"CarPaint_{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
        if key not in self._solid_specs:
            self._solid_specs[key] = (
                (float(r), float(g), float(b)),
                0.26,
                0.42,
                0.42,
            )
        return key

    def _init_polyhaven_specs(self):
        """Register Poly Haven material recipes backed by pbr_lib/."""
        self._tex_specs = {
            # Streets & paving
            "granite_de": {
                "diff": "granite_tile_02_diff.jpg",
                "nor": "granite_tile_02_nor.jpg",
                "rough": "granite_tile_02_rough.jpg",
                "roughness": 0.78,
                "metallic": 0.02,
                "nor_strength": 0.70,
                "max_dim": 512,
            },
            "concrete_block_de": {
                "diff": "rectangular_paving_diff.jpg",
                "nor": "rectangular_paving_nor.jpg",
                "rough": "rectangular_paving_rough.jpg",
                "roughness": 0.84,
                "metallic": 0.0,
                "nor_strength": 0.75,
                "max_dim": 512,
            },
            "cobble_cool_de": {
                "diff": "cobblestone_03_diff.jpg",
                "nor": "cobblestone_03_nor.jpg",
                "rough": "cobblestone_03_rough.jpg",
                "roughness": 0.80,
                "metallic": 0.0,
                "nor_strength": 0.80,
                "max_dim": 512,
            },
            "cobble_blue_de": {
                "diff": "cobblestone_02_diff.jpg",
                "nor": "cobblestone_02_nor.jpg",
                "rough": "cobblestone_02_rough.jpg",
                "tint": (0.86, 0.90, 0.96),
                "roughness": 0.78,
                "metallic": 0.0,
                "nor_strength": 0.78,
                "max_dim": 512,
            },
            "block_warm_de": {
                "diff": "precast_stone_paving_diff.jpg",
                "nor": "precast_stone_paving_nor.jpg",
                "rough": None,
                "tint": (0.94, 0.90, 0.84),
                "roughness": 0.84,
                "metallic": 0.0,
                "nor_strength": 0.72,
                "max_dim": 512,
            },
            "basalt_cobble": {
                "diff": "cobblestone_05_diff.jpg",
                "nor": "cobblestone_05_nor.jpg",
                "rough": None,
                "tint": (0.72, 0.74, 0.78),
                "roughness": 0.82,
                "metallic": 0.0,
                "nor_strength": 0.80,
                "max_dim": 512,
            },
            "grass": {
                "diff": "park_grass_diff.jpg",
                "nor": "park_grass_nor.jpg",
                "rough": None,
                "tint": (0.82, 0.96, 0.68),
                "roughness": 0.92,
                "metallic": 0.0,
                "nor_strength": 0.55,
                "max_dim": 512,
            },
            "gully": {
                "diff": "metal_plate_diff.jpg",
                "nor": "metal_plate_nor.jpg",
                "rough": "metal_plate_rough.jpg",
                "tint": (0.70, 0.72, 0.75),
                "roughness": 0.68,
                "metallic": 0.65,
                "nor_strength": 0.85,
                "max_dim": 256,
            },
            # Building walls & plinths
            "plaster_cream_de": {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (1.22, 1.15, 0.99),
                "roughness": 0.86,
                "metallic": 0.0,
                "nor_strength": 0.55,
                "max_dim": 512,
            },
            "plaster_warm_de": {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (1.12, 0.98, 0.86),
                "roughness": 0.86,
                "metallic": 0.0,
                "nor_strength": 0.55,
                "max_dim": 512,
            },
            "plaster_grey_de": {
                "diff": "painted_plaster_wall_diff.jpg",
                "nor": "painted_plaster_wall_nor.jpg",
                "rough": "painted_plaster_wall_rough.jpg",
                "tint": (0.84, 0.86, 0.88),
                "roughness": 0.86,
                "metallic": 0.0,
                "nor_strength": 0.55,
                "max_dim": 512,
            },
            "brick_red_de": {
                "diff": "red_brick_03_diff.jpg",
                "nor": "red_brick_03_nor.jpg",
                "rough": "red_brick_03_rough.jpg",
                "tint": (0.95, 0.88, 0.82),
                "roughness": 0.84,
                "metallic": 0.0,
                "nor_strength": 0.80,
                "max_dim": 512,
            },
            "brick_sand_de": {
                "diff": "brick_wall_001_diff.jpg",
                "nor": "brick_wall_001_nor.jpg",
                "rough": "brick_wall_001_rough.jpg",
                "tint": (0.98, 0.93, 0.86),
                "roughness": 0.84,
                "metallic": 0.0,
                "nor_strength": 0.78,
                "max_dim": 512,
            },
            "plinth_dark_de": {
                "diff": "concrete_layers_02_diff.jpg",
                "nor": "concrete_layers_02_nor.jpg",
                "rough": "concrete_layers_02_rough.jpg",
                "tint": (0.58, 0.59, 0.61),
                "roughness": 0.88,
                "metallic": 0.0,
                "nor_strength": 0.75,
                "max_dim": 256,
            },
            "concrete_conc": {
                "diff": "concrete_wall_006_diff.jpg",
                "nor": "concrete_wall_006_nor.jpg",
                "rough": "concrete_wall_006_rough.jpg",
                "tint": (0.92, 0.92, 0.93),
                "roughness": 0.86,
                "metallic": 0.0,
                "nor_strength": 0.65,
                "max_dim": 512,
            },
            "stone_wall_de": {
                "diff": "sandstone_blocks_05_diff.jpg",
                "nor": "sandstone_blocks_05_nor.jpg",
                "rough": "sandstone_blocks_05_rough.jpg",
                "tint": (0.84, 0.82, 0.78),
                "roughness": 0.88,
                "metallic": 0.0,
                "nor_strength": 0.80,
                "max_dim": 512,
            },
            # Roofs
            "roof_clay_de": {
                "diff": "clay_roof_tiles_02_diff.jpg",
                "nor": "clay_roof_tiles_02_nor.jpg",
                "rough": "clay_roof_tiles_02_rough.jpg",
                "tint": (0.86, 0.70, 0.62),
                "roughness": 0.80,
                "metallic": 0.0,
                "nor_strength": 0.85,
                "max_dim": 512,
            },
            "roof_slate_de": {
                "diff": "roof_slates_02_diff.jpg",
                "nor": "roof_slates_02_nor.jpg",
                "rough": None,
                "tint": (0.82, 0.84, 0.88),
                "roughness": 0.70,
                "metallic": 0.04,
                "nor_strength": 0.80,
                "max_dim": 512,
            },
            "roof_metal_de": {
                "diff": "corrugated_iron_diff.jpg",
                "nor": "corrugated_iron_nor.jpg",
                "rough": "corrugated_iron_rough.jpg",
                "tint": (0.66, 0.68, 0.72),
                "roughness": 0.62,
                "metallic": 0.35,
                "nor_strength": 0.70,
                "max_dim": 256,
            },
        }

    def _cached_polyhaven(self, fname, max_dim=512, quality=84, tint=None):
        src = os.path.join(PBR_LIB_DIR, fname)
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing PBR texture in pbr_lib: {src}")
        stem, ext = os.path.splitext(fname)
        tag = f"mk_{stem}_{int(max_dim)}"
        if tint is not None:
            tag += f"_t{int(tint[0]*100)}_{int(tint[1]*100)}_{int(tint[2]*100)}"
        out_ext = ".png" if ext.lower() == ".png" else ".jpg"
        out_path = os.path.join(self.cache_dir, tag + out_ext)
        if os.path.exists(out_path):
            return out_path
        im = Image.open(src)
        if max(im.size) > max_dim:
            im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
        if tint is not None:
            arr = np.asarray(im.convert("RGB"), dtype=np.float32)
            arr[:, :, 0] = np.clip(arr[:, :, 0] * tint[0], 0, 255)
            arr[:, :, 1] = np.clip(arr[:, :, 1] * tint[1], 0, 255)
            arr[:, :, 2] = np.clip(arr[:, :, 2] * tint[2], 0, 255)
            im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        if out_ext == ".jpg":
            return _save_baseline_jpeg(im, out_path, quality=quality)
        return _save_baseline_png(im, out_path)

    # --------------------------------------------------------------------------
    # Procedural PIL textures (all strictly baseline SOF0 JPEG / PNG)
    # --------------------------------------------------------------------------

    def ensure_procedural_textures(self):
        """Generate all baseline procedural textures once into _tex_cache/."""
        self._ensure_tha7_window_tex()
        self._ensure_spandrel_tex()
        self._ensure_garage_tex()
        self._ensure_leaf_mask_tex()
        self._ensure_stvo_sign_atlas()
        self._ensure_cycle_red_tex()
        self._ensure_simple_surfaces()
        self._ensure_bordstein_granit_tex()
        return self._proc_files

    def _ensure_tha7_window_tex(self):
        path = os.path.join(self.cache_dir, "mk_tha7_windows_dark_de.jpg")
        self._proc_files["THA7WindowAtlasDE"] = path
        if os.path.exists(path):
            return path
        # Dark reflective German window interior panes (2x2 subtle pane atlas, 256x256)
        # Intentionally dark interior (no white PVC border: frames are real 3D geometry).
        W = 256
        im = Image.new("RGB", (W, W), (14, 18, 26))
        draw = ImageDraw.Draw(im)
        # Subtle vertical sky/reflection gradient inside each pane
        arr = np.zeros((W, W, 3), dtype=np.float32)
        yy = np.linspace(0.0, 1.0, W)[:, None]
        xx = np.linspace(0.0, 1.0, W)[None, :]
        # Deep steel-blue interior top -> darker charcoal bottom, subtle diagonal sheen
        sheen = np.exp(-((xx - 0.28 - 0.12 * yy) ** 2) / 0.015) * 14.0
        arr[:, :, 0] = 12.0 + 16.0 * (1.0 - yy) + sheen * 0.6
        arr[:, :, 1] = 17.0 + 22.0 * (1.0 - yy) + sheen * 0.8
        arr[:, :, 2] = 25.0 + 30.0 * (1.0 - yy) + sheen * 1.0
        # Subtle interior blind / curtain silhouettes near top of panes (dark, non-emissive)
        for col in (0, 1):
            px0 = col * 128 + 6
            px1 = col * 128 + 122
            arr[8:34, px0:px1, :] *= 0.68
        # Subtle 2x2 pane divider lines (very dark, still part of glass interior)
        arr[:, 126:130, :] *= 0.65
        arr[126:130, :, :] *= 0.65
        rng = np.random.default_rng(303)
        arr = np.clip(arr + rng.normal(0.0, 2.2, size=arr.shape), 4, 96)
        im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        return _save_baseline_jpeg(im, path, quality=86)

    def _ensure_spandrel_tex(self):
        path = os.path.join(self.cache_dir, "mk_spandrel_panel_de.jpg")
        self._proc_files["SpandrelPanelDE"] = path
        if os.path.exists(path):
            return path
        W = 256
        arr = np.zeros((W, W, 3), dtype=np.float32)
        base = np.array([26.0, 30.0, 36.0], dtype=np.float32)
        arr[:, :, :] = base
        # Subtle horizontal architectural panel joints
        for y in (0, 128):
            arr[y : y + 4, :, :] *= 0.55
        for x in (0, 128):
            arr[:, x : x + 3, :] *= 0.62
        rng = np.random.default_rng(404)
        arr = np.clip(arr + rng.normal(0.0, 2.4, size=arr.shape), 8, 80)
        im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        return _save_baseline_jpeg(im, path, quality=84)

    def _ensure_garage_tex(self):
        path = os.path.join(self.cache_dir, "mk_garage_door_steel_de.jpg")
        self._proc_files["GarageDoorSteelDE"] = path
        if os.path.exists(path):
            return path
        W = 256
        arr = np.full((W, W, 3), [104.0, 108.0, 114.0], dtype=np.float32)
        # Horizontal ribbed steel sections (garage sectional door)
        for y in range(W):
            section = y % 42
            if section < 4:
                arr[y, :, :] *= 0.46
            elif section < 8:
                arr[y, :, :] *= 0.78
            elif section > 36:
                arr[y, :, :] *= 1.12
            else:
                arr[y, :, :] *= 0.96 + 0.05 * math.sin(section * 0.25)
        rng = np.random.default_rng(505)
        arr = np.clip(arr + rng.normal(0.0, 3.0, size=arr.shape), 24, 185)
        im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        return _save_baseline_jpeg(im, path, quality=84)

    def _ensure_leaf_mask_tex(self):
        path = os.path.join(self.cache_dir, "mk_botanical_privet_leaf_mask.png")
        self._proc_files["BotanicalLeafMaskDE"] = path
        if os.path.exists(path):
            return path
        rng = random.Random(20261215)
        W = 512
        im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        draw = ImageDraw.Draw(im)
        # Subtle woody twig skeleton
        for _ in range(20):
            x0 = rng.randint(150, 360)
            y0 = rng.randint(150, 360)
            ang = rng.uniform(0, math.tau)
            ln = rng.uniform(65, 165)
            x1 = x0 + math.cos(ang) * ln
            y1 = y0 + math.sin(ang) * ln
            draw.line([(x0, y0), (x1, y1)], fill=(46, 36, 24, 255), width=rng.randint(2, 5))
        # 460 overlapping oval/pointed privet leaves concentrated in organic central disc
        for i in range(460):
            r = rng.triangular(0, 232, 128)
            ang = rng.uniform(0, math.tau)
            cx = W * 0.5 + math.cos(ang) * r
            cy = W * 0.5 + math.sin(ang) * r
            leaf_ang = ang + rng.uniform(-0.95, 0.95)
            L = rng.uniform(18, 37)
            wid = L * rng.uniform(0.38, 0.56)
            ca, sa = math.cos(leaf_ang), math.sin(leaf_ang)
            px, py = -sa, ca
            pts = [
                (cx - ca * L * 0.5, cy - sa * L * 0.5),
                (cx - ca * L * 0.1 + px * wid, cy - sa * L * 0.1 + py * wid),
                (cx + ca * L * 0.55, cy + sa * L * 0.55),
                (cx - ca * L * 0.1 - px * wid, cy - sa * L * 0.1 - py * wid),
            ]
            depth = i / 460.0
            g_base = int(54 + depth * 66 + rng.randint(-12, 14))
            r_base = int(g_base * rng.uniform(0.52, 0.70))
            b_base = int(g_base * rng.uniform(0.26, 0.40))
            col = (max(12, min(220, r_base)), max(22, min(230, g_base)), max(10, min(140, b_base)), 255)
            draw.polygon(pts, fill=col)
            if depth > 0.45:
                mid_col = (min(240, r_base + 22), min(245, g_base + 26), min(170, b_base + 14), 255)
                draw.line([pts[0], pts[2]], fill=mid_col, width=1)
        return _save_baseline_png(im, path)

    def _ensure_stvo_sign_atlas(self):
        path = os.path.join(self.cache_dir, "mk_stvo_signs_atlas.png")
        self._proc_files["StvoSignsAtlasDE"] = path
        if os.path.exists(path):
            return path
        # 4x2 grid of 256x256 cells = 1024x512 RGBA PNG (transparent outside shape)
        # Row 0 (top): Z205 (Yield), Z215 (Roundabout), Z274-30 (30), Z283 (No Stopping)
        # Row 1 (bottom): Z350 (Crosswalk), H (Bus Stop), Z101 (Caution), Z286 (Restricted No Parking)
        W, H = 1024, 512
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)

        # --- Cell (0, 0): Z205 Vorfahrt gewaehren (inverted red-bordered white triangle) ---
        x0, y0 = 0, 0
        dr.polygon([(x0 + 18, y0 + 24), (x0 + 238, y0 + 24), (x0 + 128, y0 + 236)], fill=(210, 26, 26, 255))
        dr.polygon([(x0 + 64, y0 + 54), (x0 + 192, y0 + 54), (x0 + 128, y0 + 186)], fill=(246, 246, 244, 255))

        # --- Cell (1, 0): Z215 Kreisverkehr (roundabout: blue disc, 3 white arrows) ---
        x0, y0 = 256, 0
        cx, cy = x0 + 128, y0 + 128
        dr.ellipse([cx - 114, cy - 114, cx + 114, cy + 114], fill=(246, 246, 246, 255))
        dr.ellipse([cx - 104, cy - 104, cx + 104, cy + 104], fill=(14, 74, 166, 255))
        # Circular ring arc
        dr.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], outline=(248, 248, 248, 255), width=16)
        # 3 arrows around circle
        for k in range(3):
            a0 = k * (math.tau / 3.0) - 0.35
            a1 = a0 + 0.70
            r_arr = 82
            ax, ay = cx + math.cos(a1) * r_arr, cy + math.sin(a1) * r_arr
            tx, ty = -math.sin(a1), math.cos(a1)
            nx, ny = math.cos(a1), math.sin(a1)
            dr.polygon(
                [
                    (ax - tx * 24 + nx * 18, ay - ty * 24 + ny * 18),
                    (ax - tx * 24 - nx * 18, ay - ty * 24 - ny * 18),
                    (ax + tx * 14, ay + ty * 14),
                ],
                fill=(248, 248, 248, 255),
            )
            px0, py0 = cx + math.cos(a0) * r_arr, cy + math.sin(a0) * r_arr
            px1, py1 = cx + math.cos(a1 - 0.1) * r_arr, cy + math.sin(a1 - 0.1) * r_arr
            dr.line([(px0, py0), (px1, py1)], fill=(248, 248, 248, 255), width=18)

        # --- Cell (2, 0): Z274-30 Geschwindigkeit 30 ---
        x0, y0 = 512, 0
        cx, cy = x0 + 128, y0 + 128
        dr.ellipse([cx - 114, cy - 114, cx + 114, cy + 114], fill=(210, 26, 26, 255))
        dr.ellipse([cx - 86, cy - 86, cx + 86, cy + 86], fill=(246, 246, 244, 255))
        _draw_centered(dr, (cx - 82, cy - 56, cx + 82, cy + 62), "30", _load_font(86), (18, 18, 20, 255))

        # --- Cell (3, 0): Z283 Absolutes Haltverbot ---
        x0, y0 = 768, 0
        cx, cy = x0 + 128, y0 + 128
        dr.ellipse([cx - 114, cy - 114, cx + 114, cy + 114], fill=(210, 26, 26, 255))
        dr.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(14, 74, 166, 255))
        dr.line([(cx - 56, cy - 56), (cx + 56, cy + 56)], fill=(210, 26, 26, 255), width=24)
        dr.line([(cx + 56, cy - 56), (cx - 56, cy + 56)], fill=(210, 26, 26, 255), width=24)

        # --- Cell (0, 1): Z350 Fussgaengerueberweg ---
        x0, y0 = 0, 256
        dr.rounded_rectangle([x0 + 20, y0 + 20, x0 + 236, y0 + 236], radius=16, fill=(14, 74, 166, 255), outline=(246, 246, 244, 255), width=8)
        dr.polygon([(x0 + 128, y0 + 40), (x0 + 216, y0 + 206), (x0 + 40, y0 + 206)], fill=(246, 246, 244, 255))
        for zb in range(5):
            zx = x0 + 78 + zb * 22
            dr.rectangle([zx, y0 + 178, zx + 11, y0 + 198], fill=(20, 20, 22, 255))
        pxc = x0 + 128
        dr.ellipse([pxc - 11, y0 + 94, pxc + 11, y0 + 116], fill=(20, 20, 22, 255))
        dr.line([(pxc, y0 + 118), (pxc, y0 + 156)], fill=(20, 20, 22, 255), width=11)
        dr.line([(pxc, y0 + 154), (pxc - 16, y0 + 188)], fill=(20, 20, 22, 255), width=8)
        dr.line([(pxc, y0 + 154), (pxc + 16, y0 + 188)], fill=(20, 20, 22, 255), width=8)
        dr.line([(pxc, y0 + 126), (pxc - 18, y0 + 144)], fill=(20, 20, 22, 255), width=7)
        dr.line([(pxc, y0 + 126), (pxc + 18, y0 + 142)], fill=(20, 20, 22, 255), width=7)

        # --- Cell (1, 1): H Haltestelle (green ring, yellow center, green H) ---
        x0, y0 = 256, 256
        cx, cy = x0 + 128, y0 + 128
        dr.ellipse([cx - 114, cy - 114, cx + 114, cy + 114], fill=(22, 132, 52, 255))
        dr.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], fill=(246, 196, 22, 255))
        _draw_centered(dr, (cx - 80, cy - 72, cx + 80, cy + 72), "H", _load_font(140), (22, 122, 48, 255))

        # --- Cell (2, 1): Z101 Gefahrstelle (red-bordered upright triangle with !) ---
        x0, y0 = 512, 256
        dr.polygon([(x0 + 128, y0 + 20), (x0 + 236, y0 + 224), (x0 + 20, y0 + 224)], fill=(210, 26, 26, 255))
        dr.polygon([(x0 + 128, y0 + 62), (x0 + 200, y0 + 194), (x0 + 56, y0 + 194)], fill=(246, 246, 244, 255))
        dr.rectangle([x0 + 118, y0 + 90, x0 + 138, y0 + 152], fill=(20, 20, 22, 255))
        dr.ellipse([x0 + 118, y0 + 162, x0 + 138, y0 + 182], fill=(20, 20, 22, 255))

        # --- Cell (3, 1): Z286 Eingeschraenktes Haltverbot ---
        x0, y0 = 768, 256
        cx, cy = x0 + 128, y0 + 128
        dr.ellipse([cx - 114, cy - 114, cx + 114, cy + 114], fill=(210, 26, 26, 255))
        dr.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(14, 74, 166, 255))
        dr.line([(cx - 58, cy - 58), (cx + 58, cy + 58)], fill=(210, 26, 26, 255), width=24)

        return _save_baseline_png(im, path)

    def _ensure_cycle_red_tex(self):
        path = os.path.join(self.cache_dir, "mk_cycle_crossing_red_de.jpg")
        self._proc_files["CycleCrossingRedDE"] = path
        if os.path.exists(path):
            return path
        W, H = 512, 512
        # Authentic German brick-red asphalt cycle crossing with white bicycle pictogram + stop bars
        arr = np.zeros((H, W, 3), dtype=np.float32)
        arr[:, :, 0] = 148.0
        arr[:, :, 1] = 44.0
        arr[:, :, 2] = 36.0
        rng = np.random.default_rng(808)
        arr = np.clip(arr + rng.normal(0.0, 10.0, size=arr.shape), 18, 230)
        im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        dr = ImageDraw.Draw(im)
        # Crisp white border lines along top & bottom (v axis)
        dr.rectangle([0, 10, W, 24], fill=(238, 238, 234))
        dr.rectangle([0, H - 24, W, H - 10], fill=(238, 238, 234))
        # Bold German white bicycle pictogram centered
        cx, cy = W // 2, H // 2
        # Rear wheel & front wheel
        r_w = 74
        dr.ellipse([cx - 175 - r_w, cy - r_w + 10, cx - 175 + r_w, cy + r_w + 10], outline=(242, 242, 238), width=14)
        dr.ellipse([cx + 175 - r_w, cy - r_w + 10, cx + 175 + r_w, cy + r_w + 10], outline=(242, 242, 238), width=14)
        # Frame triangle
        dr.line([(cx - 175, cy + 10), (cx - 52, cy - 46)], fill=(242, 242, 238), width=13)
        dr.line([(cx - 52, cy - 46), (cx + 48, cy + 10)], fill=(242, 242, 238), width=13)
        dr.line([(cx - 52, cy - 46), (cx - 8, cy + 10)], fill=(242, 242, 238), width=13)
        dr.line([(cx - 8, cy + 10), (cx + 48, cy + 10)], fill=(242, 242, 238), width=13)
        dr.line([(cx - 175, cy + 10), (cx - 8, cy + 10)], fill=(242, 242, 238), width=13)
        # Front fork & handlebars
        dr.line([(cx + 175, cy + 10), (cx + 98, cy - 68)], fill=(242, 242, 238), width=13)
        dr.line([(cx + 68, cy - 74), (cx + 132, cy - 62)], fill=(242, 242, 238), width=13)
        # Saddle
        dr.line([(cx - 74, cy - 66), (cx - 26, cy - 66)], fill=(242, 242, 238), width=15)
        # Forward directional chevrons on both sides
        for ox in (62, -62):
            dr.polygon([(cx + ox + 26, cy), (cx + ox - 18, cy - 34), (cx + ox - 18, cy + 34)], fill=(240, 240, 236))
        return _save_baseline_jpeg(im, path, quality=88)

    def _ensure_simple_surfaces(self):
        """Generate small clean baseline textures for asphalt/white paint/dark metal/car paint."""
        # Note: material names normalized to ASCII English/German
        # White road paint / zebra stripe (slight wear)
        p = os.path.join(self.cache_dir, "mk_white_stripe_de.jpg")
        self._proc_files["WhiteStripeDE"] = p
        if not os.path.exists(p):
            arr = np.full((128, 128, 3), [232.0, 232.0, 228.0], dtype=np.float32)
            rng = np.random.default_rng(111)
            arr = np.clip(arr + rng.normal(0.0, 5.0, size=arr.shape), 185, 252)
            _save_baseline_jpeg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), p, quality=84)

        # Asphalt mastic base for flush crossings
        p = os.path.join(self.cache_dir, "mk_asphalt_cross_de.jpg")
        self._proc_files["AsphaltCrossDE"] = p
        if not os.path.exists(p):
            arr = np.full((128, 128, 3), [42.0, 44.0, 48.0], dtype=np.float32)
            rng = np.random.default_rng(112)
            arr = np.clip(arr + rng.normal(0.0, 5.5, size=arr.shape), 16, 90)
            _save_baseline_jpeg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), p, quality=82)

        # Red steel for German bus shelter/accents (RAL 3020)
        p = os.path.join(self.cache_dir, "mk_red_steel_de.jpg")
        self._proc_files["RedSteelDE"] = p
        if not os.path.exists(p):
            arr = np.full((128, 128, 3), [142.0, 26.0, 24.0], dtype=np.float32)
            rng = np.random.default_rng(113)
            arr = np.clip(arr + rng.normal(0.0, 3.5, size=arr.shape), 60, 210)
            _save_baseline_jpeg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), p, quality=84)

        # Galvanized steel for lamp posts, sign backs
        p = os.path.join(self.cache_dir, "mk_galv_steel_de.jpg")
        self._proc_files["GalvSteelDE"] = p
        if not os.path.exists(p):
            arr = np.full((128, 128, 3), [124.0, 128.0, 134.0], dtype=np.float32)
            rng = np.random.default_rng(114)
            arr = np.clip(arr + rng.normal(0.0, 4.0, size=arr.shape), 60, 190)
            _save_baseline_jpeg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), p, quality=82)

        # Dark metallic sign back (grau-silber, matte)
        p = os.path.join(self.cache_dir, "mk_sign_back_de.jpg")
        self._proc_files["SignBackDE"] = p
        if not os.path.exists(p):
            arr = np.full((128, 128, 3), [74.0, 78.0, 82.0], dtype=np.float32)
            rng = np.random.default_rng(115)
            arr = np.clip(arr + rng.normal(0.0, 3.0, size=arr.shape), 35, 120)
            _save_baseline_jpeg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), p, quality=82)

    def _ensure_bordstein_granit_tex(self):
        """Generate crisp flamed light-grey German granite curbstone PBR texture
        (BordsteinGranitDE): 1.0 m tall tile along V/z-up with 1.0 m vertical stone joints
        along U/arc-length, subtle sawn bevel highlight, plus matching normal & roughness maps.
        All outputs are strictly baseline SOF0 JPEG (0 SOF2).
        """
        diff_path = os.path.join(self.cache_dir, "mk_bordstein_granit_de_diff.jpg")
        nor_path = os.path.join(self.cache_dir, "mk_bordstein_granit_de_nor.jpg")
        rough_path = os.path.join(self.cache_dir, "mk_bordstein_granit_de_rough.jpg")
        self._proc_files["BordsteinGranitDE"] = diff_path
        self._proc_files["BordsteinGranitDE_nor"] = nor_path
        self._proc_files["BordsteinGranitDE_rough"] = rough_path
        if os.path.exists(diff_path) and os.path.exists(nor_path) and os.path.exists(rough_path):
            return diff_path

        W = 256
        rng = np.random.default_rng(7501)
        # Flamed German granite base (~#9EA2A6 light cool grey)
        arr = np.full((W, W, 3), [158.0, 161.0, 165.0], dtype=np.float32)
        # Multi-scale granite speckle (flamed granite crystalline grain)
        coarse = rng.normal(0.0, 8.5, size=(W // 4, W // 4))
        coarse_im = Image.fromarray(np.clip(coarse * 8.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
        coarse_up = np.asarray(coarse_im.resize((W, W), Image.Resampling.BILINEAR), dtype=np.float32) - 128.0
        medium = rng.normal(0.0, 7.0, size=(W // 2, W // 2))
        medium_im = Image.fromarray(np.clip(medium * 8.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
        medium_up = np.asarray(medium_im.resize((W, W), Image.Resampling.BILINEAR), dtype=np.float32) - 128.0
        fine = rng.normal(0.0, 6.5, size=(W, W))
        grain = coarse_up * 0.45 + medium_up * 0.35 + fine * 0.55
        # Subtle dark/light mineral flecks
        fleck = rng.choice([-14.0, -7.0, 0.0, 0.0, 0.0, 7.0, 13.0], size=(W, W))
        grain += fleck
        # Slight warm/cool micro-variation per stone block
        arr[:, :, 0] += grain * 1.00
        arr[:, :, 1] += grain * 1.01
        arr[:, :, 2] += grain * 1.04
        # Subtle sawn top-edge highlight (v near 0/255 boundary) and bottom shadow
        for y in range(W):
            # Distance to block boundary in V (top=0/255)
            dv = min(y, W - 1 - y)
            if dv < 7:
                # Sawn bevel highlight band
                h = 1.0 - dv / 7.0
                arr[y, :, :] += 16.0 * h
            elif dv < 15:
                # Subtle micro-shoulder transition
                h = 1.0 - (dv - 7) / 8.0
                arr[y, :, :] += 4.0 * h
            elif W - dv < 14:
                arr[y, :, :] -= 7.0
        # Crisp vertical stone joints every 1.0 m (U=0 and U=1 boundary -> x=0..4 and x=W-4..W)
        joint = np.zeros((W, W), dtype=np.float32)
        for x in range(W):
            du = min(x, W - 1 - x)
            if du <= 3:
                # Deep dark mortar/joint (1.0-1.5 cm real joint at 1m/256px ~ 4px)
                joint[:, x] = 1.0 - du / 4.2
            elif du <= 8:
                # Slight chipped edge shadow beside joint
                joint[:, x] = 0.25 * (1.0 - (du - 4) / 5.0)
        # Add tiny sub-pixel irregularity to the joint line per stone
        arr *= (1.0 - 0.62 * np.clip(joint, 0.0, 1.0))[:, :, None]
        # Slight vertical bevel edge brightness right next to the vertical joint (chamfered stone edge)
        edge_hi = np.zeros((W, W), dtype=np.float32)
        for x in range(W):
            du = min(x, W - 1 - x)
            if 4 <= du <= 10:
                edge_hi[:, x] = (1.0 - abs(du - 6.5) / 2.5) * 11.0
        arr += edge_hi[:, :, None]
        # Subtle darkening near bottom of riser (dirt/road splash, y=W-1 is bottom)
        grad_y = np.linspace(1.02, 0.93, W)[:, None]
        arr *= grad_y[:, :, None]
        arr = np.clip(arr, 18.0, 245.0)
        _save_baseline_jpeg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), diff_path, quality=86)

        # Normal map: flat stone face, beveled shoulder at top/bottom, crisp groove at vertical joints
        height = np.full((W, W), 0.5, dtype=np.float32)
        # Fine granite surface roughness height
        height += np.clip(grain * 0.0022, -0.025, 0.025)
        # Vertical joint recess
        for x in range(W):
            du = min(x, W - 1 - x)
            if du <= 4:
                height[:, x] = 0.18 + du * 0.065
            elif du <= 9:
                t = (du - 4) / 5.0
                height[:, x] = 0.44 + t * 0.06
        # Top/bottom stone bevel ramp
        for y in range(W):
            dv = min(y, W - 1 - y)
            if dv <= 8:
                height[y, :] -= 0.16 * (1.0 - dv / 8.0) ** 1.4
        gx = np.zeros_like(height)
        gy = np.zeros_like(height)
        gx[:, 1:-1] = (height[:, 2:] - height[:, :-2]) * 1.8
        gy[1:-1, :] = (height[2:, :] - height[:-2, :]) * 1.8
        nx_ = -gx
        ny_ = -gy
        nz_ = np.ones_like(height)
        inv_len = 1.0 / np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
        nx_ *= inv_len
        ny_ *= inv_len
        nz_ *= inv_len
        n_rgb = np.zeros((W, W, 3), dtype=np.float32)
        n_rgb[:, :, 0] = (nx_ * 0.5 + 0.5) * 255.0
        n_rgb[:, :, 1] = (ny_ * 0.5 + 0.5) * 255.0
        n_rgb[:, :, 2] = (nz_ * 0.5 + 0.5) * 255.0
        _save_baseline_jpeg(Image.fromarray(np.clip(n_rgb, 0, 255).astype(np.uint8), mode="RGB"), nor_path, quality=86)

        # Roughness map: flamed granite ~0.78-0.88, dark mortar joints ~0.96, sawn bevel slightly smoother ~0.64
        rough = np.full((W, W), 0.80, dtype=np.float32) + np.clip(grain * 0.002, -0.05, 0.05)
        rough = np.clip(rough + np.clip(joint, 0.0, 1.0) * 0.16 - np.clip(edge_hi / 11.0, 0.0, 1.0) * 0.14, 0.45, 0.98)
        r_rgb = np.stack([rough * 255.0] * 3, axis=2)
        _save_baseline_jpeg(Image.fromarray(np.clip(r_rgb, 0, 255).astype(np.uint8), mode="RGB"), rough_path, quality=82)
        return diff_path

    def make_shop_sign_tex(self, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
        """Generate a crisp PIL shop fascia sign texture (baseline SOF0 JPEG)."""
        key = "ShopSign_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
        path = os.path.join(self.cache_dir, f"mk_{key}.jpg")
        self._proc_files[key] = path
        if not os.path.exists(path):
            W, H = 512, 96
            im = Image.new("RGB", (W, H), bg_rgb)
            dr = ImageDraw.Draw(im)
            dr.rectangle([4, 4, W - 5, H - 5], outline=fg_rgb, width=3)
            fsize = 48 if len(text) <= 18 else (38 if len(text) <= 24 else 30)
            _draw_centered(dr, (16, 8, W - 16, H - 8), text, _load_font(fsize), fg_rgb)
            _save_baseline_jpeg(im, path, quality=86)
        return key

    # --------------------------------------------------------------------------
    # Blender material creation
    # --------------------------------------------------------------------------

    def get(self, name):
        """
        Return a Blender material for `name`.

        Supports:
          - Poly Haven preset keys ("granite_de", "plaster_cream_de", "roof_clay_de", ...)
          - DriveSim standard window/panel names ("THA7WindowAtlasDE", "SpandrelPanelDE",
            "GarageDoorSteelDE")
          - Foliage mask ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE")
          - Procedural textures ("StvoSignsAtlasDE", "CycleCrossingRedDE", "WhiteStripeDE", ...)
          - Procedural shop sign keys returned by make_shop_sign_tex()
          - Solid-color fallback preset via (rgb, rough, metallic, spec) dict
        """
        import bpy

        if name in bpy.data.materials:
            self._blender_mats[name] = name
            return bpy.data.materials[name]

        self.ensure_procedural_textures()

        if name in self._tex_specs:
            mat = self._build_polyhaven_mat(name, self._tex_specs[name])
        elif name == "THA7WindowAtlasDE":
            mat = self._build_special_mat(
                name,
                tex_key="THA7WindowAtlasDE",
                roughness=0.34,
                metallic=0.08,
                spec=0.18,
                double_sided=False,
                dark_tint=(1.0, 1.0, 1.0, 1.0),
            )
        elif name == "SpandrelPanelDE":
            mat = self._build_special_mat(
                name,
                tex_key="SpandrelPanelDE",
                roughness=0.46,
                metallic=0.12,
                spec=0.30,
                double_sided=False,
                emissive_zero=True,
            )
        elif name == "GarageDoorSteelDE":
            mat = self._build_special_mat(
                name,
                tex_key="GarageDoorSteelDE",
                roughness=0.48,
                metallic=0.24,
                spec=0.32,
                double_sided=False,
                emissive_zero=True,
            )
        elif name in ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE"):
            mat = self._build_leaf_mask_mat(name)
        elif name == "BusShelterGlassDE":
            mat = self._build_bus_shelter_glass_mat(name)
        elif name in (
            "StvoSignsAtlasDE",
            "CycleCrossingRedDE",
            "WhiteStripeDE",
            "AsphaltCrossDE",
            "RedSteelDE",
            "GalvSteelDE",
            "SignBackDE",
            "BordsteinGranitDE",
        ):
            mat = self._build_proc_mat(name)
        elif name.startswith("ShopSign_"):
            mat = self._build_proc_mat(name)
        elif name in self._solid_specs:
            mat = self._build_solid_mat(name, self._solid_specs[name])
        else:
            raise KeyError(f"Unknown mapkit material: {name}")

        self._blender_mats[name] = name
        return mat

    def _build_solid_mat(self, name, spec):
        import bpy

        rgb, rough, metallic, sp = spec
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = float(rough)
        bsdf.inputs["Metallic"].default_value = float(metallic)
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = float(sp)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        # Subtle normal noise? Keep clean PBR solid for frames/paint/tires.
        return mat

    def _build_polyhaven_mat(self, name, spec):
        import bpy

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
        bsdf.inputs["Roughness"].default_value = float(spec.get("roughness", 0.82))
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        max_dim = int(spec.get("max_dim", 512))
        d_path = self._cached_polyhaven(spec["diff"], max_dim=max_dim, tint=spec.get("tint"))
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = bpy.data.images.load(d_path, check_existing=True)
        tex_d.image.colorspace_settings.name = "sRGB"
        nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

        if spec.get("nor") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["nor"])):
            n_path = self._cached_polyhaven(spec["nor"], max_dim=max_dim, quality=86)
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = bpy.data.images.load(n_path, check_existing=True)
            tex_n.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = float(spec.get("nor_strength", 0.75))
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if spec.get("rough") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["rough"])):
            r_path = self._cached_polyhaven(spec["rough"], max_dim=max_dim, quality=82)
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.image = bpy.data.images.load(r_path, check_existing=True)
            tex_r.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

        return mat

    def _build_special_mat(
        self, name, tex_key, roughness=0.34, metallic=0.08, spec=0.18,
        double_sided=False, dark_tint=(1.0, 1.0, 1.0, 1.0), emissive_zero=True,
    ):
        import bpy

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = float(metallic)
        bsdf.inputs["Roughness"].default_value = float(roughness)
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = float(spec)
        if emissive_zero and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_path = self._proc_files[tex_key]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(tex_path, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB"
        if dark_tint != (1.0, 1.0, 1.0, 1.0):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = dark_tint
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        return mat

    def _build_bus_shelter_glass_mat(self, name):
        """Translucent tinted safety glass for bus shelters (glTF alphaMode='BLEND')."""
        import bpy

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = False
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if hasattr(mat, "show_transparent_back"):
            mat.show_transparent_back = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.56, 0.74, 0.82, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.10
        bsdf.inputs["Metallic"].default_value = 0.04
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.78
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.75
            bsdf.inputs["Coat Roughness"].default_value = 0.05
        bsdf.inputs["Alpha"].default_value = 0.28
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def _build_leaf_mask_mat(self, name):
        import bpy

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
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_path = self._proc_files["BotanicalLeafMaskDE"]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(tex_path, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB"

        if name == "BotanicalLeafDarkDE":
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (0.76, 0.84, 0.72, 1.0)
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

    def _build_proc_mat(self, name):
        import bpy

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = False
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_path = self._proc_files.get(name)
        if tex_path and os.path.exists(tex_path):
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(tex_path, check_existing=True)
            tex.image.colorspace_settings.name = "sRGB"
            if name == "StvoSignsAtlasDE":
                # Sign atlas uses alpha cutouts for round/triangular shapes
                if hasattr(mat, "blend_method"):
                    mat.blend_method = "CLIP"
                if hasattr(mat, "alpha_threshold"):
                    mat.alpha_threshold = 0.45
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                gt = nt.nodes.new("ShaderNodeMath")
                gt.operation = "GREATER_THAN"
                gt.inputs[1].default_value = 0.45
                nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
                nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
                bsdf.inputs["Roughness"].default_value = 0.38
                bsdf.inputs["Metallic"].default_value = 0.08
            else:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                if name == "RedSteelDE":
                    bsdf.inputs["Roughness"].default_value = 0.42
                    bsdf.inputs["Metallic"].default_value = 0.35
                elif name in ("GalvSteelDE", "SignBackDE"):
                    bsdf.inputs["Roughness"].default_value = 0.44
                    bsdf.inputs["Metallic"].default_value = 0.65
                elif name == "WhiteStripeDE":
                    bsdf.inputs["Roughness"].default_value = 0.76
                    bsdf.inputs["Metallic"].default_value = 0.0
                elif name == "AsphaltCrossDE":
                    bsdf.inputs["Roughness"].default_value = 0.84
                    bsdf.inputs["Metallic"].default_value = 0.0
                elif name == "BordsteinGranitDE":
                    bsdf.inputs["Roughness"].default_value = 0.80
                    bsdf.inputs["Metallic"].default_value = 0.02
                    if "Specular IOR Level" in bsdf.inputs:
                        bsdf.inputs["Specular IOR Level"].default_value = 0.28
                    r_path = self._proc_files.get("BordsteinGranitDE_rough")
                    if r_path and os.path.exists(r_path):
                        tex_r = nt.nodes.new("ShaderNodeTexImage")
                        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
                        tex_r.image.colorspace_settings.name = "Non-Color"
                        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
                    n_path = self._proc_files.get("BordsteinGranitDE_nor")
                    if n_path and os.path.exists(n_path):
                        tex_n = nt.nodes.new("ShaderNodeTexImage")
                        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
                        tex_n.image.colorspace_settings.name = "Non-Color"
                        nmap = nt.nodes.new("ShaderNodeNormalMap")
                        nmap.inputs["Strength"].default_value = 0.65
                        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
                        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
                else:
                    bsdf.inputs["Roughness"].default_value = 0.44
                    bsdf.inputs["Metallic"].default_value = 0.05
        else:
            # Solid fallback
            bsdf.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.80
        return mat


# ==============================================================================
# MeshAccumulator -- Fast Indexed Mesh Builder with Meter-Scaled UVs
# ==============================================================================

class MeshAccumulator:
    """
    Fast indexed geometry accumulator for one or more materials.

    Vertices are stored in local Blender Z-up coordinates (X East, Y North, Z Up),
    matching w2b(wx, wy, wz, anc_x, anc_y, anc_z). Faces are quads or triangles with
    per-face material name and UV coordinates scaled in meters (1 UV unit = `uv_meters`).
    """

    def __init__(self, uv_meters=2.0):
        self.verts = []
        self.faces = []        # list of tuple of vertex indices (3 or 4)
        self.face_mats = []    # list of material name strings
        self.face_uvs = []     # list of tuple of (u, v) per corner
        self.face_smooth = []  # list of bool
        self.uv_meters = float(uv_meters)

    def add_vert(self, x, y, z):
        idx = len(self.verts)
        self.verts.append((float(x), float(y), float(z)))
        return idx

    def add_face(self, idxs, mat_name, uvs=None, smooth=False):
        self.faces.append(tuple(int(i) for i in idxs))
        self.face_mats.append(str(mat_name))
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(idxs)
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))

    def add_poly_world(self, pts_local, mat_name, uvs=None, smooth=False):
        """Add arbitrary 3/4-vertex polygon directly in local Blender coordinates."""
        idxs = [self.add_vert(p[0], p[1], p[2]) for p in pts_local]
        self.add_face(idxs, mat_name, uvs=uvs, smooth=smooth)

    def add_quad_auto_uv(self, p0, p1, p2, p3, mat_name, uv_scale=None, smooth=False, force_up=False):
        """
        Add a quad with automatic meter-scaled planar UVs derived from edge lengths.
        If force_up=True and polygon normal has negative Z (Blender Z up), flips winding.
        """
        u0 = float(uv_scale) if uv_scale is not None else (1.0 / self.uv_meters)
        a, b, c, d = [tuple(map(float, p)) for p in (p0, p1, p2, p3)]
        if force_up:
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nz < 0.0:
                b, d = d, b
        # Compute planar UVs from dominant plane
        e_u = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) * u0
        e_v = math.sqrt((d[0] - a[0]) ** 2 + (d[1] - a[1]) ** 2 + (d[2] - a[2]) ** 2) * u0
        uvs = [(0.0, 0.0), (e_u, 0.0), (e_u, e_v), (0.0, e_v)]
        idxs = [self.add_vert(p[0], p[1], p[2]) for p in (a, b, c, d)]
        self.add_face(idxs, mat_name, uvs=uvs, smooth=smooth)

    def add_tri_world(self, p0, p1, p2, mat_name, uvs=None, smooth=False):
        idxs = [self.add_vert(p[0], p[1], p[2]) for p in (p0, p1, p2)]
        self.add_face(idxs, mat_name, uvs=uvs, smooth=smooth)

    def add_box_world(self, p_min, p_max, mat_name, uv_scale=None, skip_bottom=False):
        """Add an axis-aligned local box with per-face meter-scaled UVs and outward normals."""
        x0, y0, z0 = map(float, p_min)
        x1, y1, z1 = map(float, p_max)
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        u0 = float(uv_scale) if uv_scale is not None else (1.0 / self.uv_meters)
        # 8 corners
        v000 = (x0, y0, z0)
        v100 = (x1, y0, z0)
        v110 = (x1, y1, z0)
        v010 = (x0, y1, z0)
        v001 = (x0, y0, z1)
        v101 = (x1, y0, z1)
        v111 = (x1, y1, z1)
        v011 = (x0, y1, z1)
        dx, dy, dz = (x1 - x0) * u0, (y1 - y0) * u0, (z1 - z0) * u0

        def quad(a, b, c, d, uw, vh):
            idxs = [self.add_vert(*p) for p in (a, b, c, d)]
            uvs = [(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)]
            self.add_face(idxs, mat_name, uvs=uvs, smooth=False)

        # +Z top
        quad(v001, v101, v111, v011, dx, dy)
        # -Z bottom
        if not skip_bottom:
            quad(v000, v010, v110, v100, dx, dy)
        # -Y south-east? (local -Y faces world +Z south)
        quad(v000, v100, v101, v001, dx, dz)
        # +Y north
        quad(v110, v010, v011, v111, dx, dz)
        # -X west
        quad(v010, v000, v001, v011, dy, dz)
        # +X east
        quad(v100, v110, v111, v101, dy, dz)

    def add_cylinder_world(self, cx, cy, z0, z1, radius, mat_name, segs=12, cap_top=True, cap_bottom=False, uv_scale=None):
        """Add a vertical cylinder in local coordinates."""
        u0 = float(uv_scale) if uv_scale is not None else (1.0 / self.uv_meters)
        ring_b = []
        ring_t = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            px = cx + math.cos(ang) * radius
            py = cy + math.sin(ang) * radius
            ring_b.append(self.add_vert(px, py, z0))
            ring_t.append(self.add_vert(px, py, z1))
        circ = 2.0 * math.pi * radius * u0
        h_uv = (z1 - z0) * u0
        for i in range(segs):
            jn = (i + 1) % segs
            u_a = circ * i / segs
            u_b = circ * (i + 1) / segs
            self.add_face(
                (ring_b[i], ring_b[jn], ring_t[jn], ring_t[i]),
                mat_name,
                uvs=[(u_a, 0.0), (u_b, 0.0), (u_b, h_uv), (u_a, h_uv)],
                smooth=True,
            )
        if cap_top:
            c_top = self.add_vert(cx, cy, z1)
            for i in range(segs):
                jn = (i + 1) % segs
                self.add_face((c_top, ring_t[i], ring_t[jn]), mat_name, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
        if cap_bottom:
            c_bot = self.add_vert(cx, cy, z0)
            for i in range(segs):
                jn = (i + 1) % segs
                self.add_face((c_bot, ring_b[jn], ring_b[i]), mat_name, uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)])

    def to_blender_object(self, obj_name, mat_bank):
        """Build a Blender mesh object with all accumulated faces and material slots."""
        import bpy

        mesh = bpy.data.meshes.new(obj_name + "_Mesh")
        mesh.from_pydata(self.verts, [], self.faces)

        # Collect unique material names in deterministic order
        uniq_mats = []
        mat_to_idx = {}
        for mn in self.face_mats:
            if mn not in mat_to_idx:
                mat_to_idx[mn] = len(uniq_mats)
                uniq_mats.append(mn)

        for mn in uniq_mats:
            mesh.materials.append(mat_bank.get(mn))

        # Create UV layer
        uv_layer = mesh.uv_layers.new(name="UVMap")

        # Assign material indices & smoothing
        n_polys = len(mesh.polygons)
        poly_mats = [mat_to_idx[mn] for mn in self.face_mats]
        mesh.polygons.foreach_set("material_index", poly_mats)
        mesh.polygons.foreach_set("use_smooth", self.face_smooth)

        # Flatten loop UVs in polygon loop order (from_pydata preserves face vertex order)
        loop_uvs = []
        for face_uvs in self.face_uvs:
            for (u, v) in face_uvs:
                loop_uvs.extend((u, v))
        uv_layer.data.foreach_set("uv", loop_uvs)

        mesh.update()
        mesh.validate(clean_customdata=False)

        obj = bpy.data.objects.new(obj_name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def triangle_count(self):
        return sum(len(f) - 2 for f in self.faces)


# ==============================================================================
# MapScene
# ==============================================================================

class MapScene:
    """
    High-level declarative 3D map-building scene wrapping FSBSurfaceSampler.

    Parameters
    ----------
    name : str
        ASCII identifier for the generated scene / GLB.
    tiles : list of (ix, iz)
        FSB tile coordinates for FSBSurfaceSampler.
    anchor_xz : (wx, wz)
        Local coordinate origin in world metres (DriveSim groundAnchor).
    radius : float
        Scene radius in metres (used for clean registry metadata & ROIs).
    mask_bounds : optional (minX, maxX, minZ, maxZ) or list of dicts
        Optional global mask bounds hint.
    """

    def __init__(self, name, tiles, anchor_xz, radius=220.0, mask_bounds=None, cell_size=4.0):
        self.name = str(name)
        self.tiles = list(tiles)
        self.anchor_x = float(anchor_xz[0])
        self.anchor_z = float(anchor_xz[1])
        self.radius = float(radius)
        self.mask_bounds = mask_bounds
        self.cell_size = float(cell_size)

        # Compute tight ROI around anchor for fast sampler loading
        r_pad = max(120.0, self.radius)
        roi = (
            self.anchor_x - r_pad,
            self.anchor_x + r_pad,
            self.anchor_z - r_pad,
            self.anchor_z + r_pad,
        )
        self.fsb = FSBSurfaceSampler(self.tiles, self.anchor_x, self.anchor_z, roi=roi, cell_size=cell_size)
        self.anchor_y = float(self.fsb.hgt_at(self.anchor_x, self.anchor_z))

        self.mat_bank = MaterialBank()
        self.mesh = MeshAccumulator(uv_meters=2.0)

        # Built-in registries for downstream DriveSim integration & self-audit
        self.collision_boxes = []
        self.masks = []
        self.tree_instances = []
        self.lamp_positions = []  # list of (wx, wz)

        # Internal telemetry registries for verify.py
        self.curb_profiles = []
        self.prop_anchors = []
        self.parking_surfaces = []
        self.roundabouts = []
        self.building_records = []

    # --------------------------------------------------------------------------
    # Coordinate & Terrain convenience wrappers
    # --------------------------------------------------------------------------

    def to_local(self, wx, wy, wz):
        """World (wx, wy, wz) -> local Blender (lx, ly, lz)."""
        return w2b(wx, wy, wz, self.anchor_x, self.anchor_y, self.anchor_z)

    def road_y(self, wx, wz):
        """Exact FSB asphalt elevation at (wx, wz)."""
        from .terrain_math import sample_asphalt_y
        return sample_asphalt_y(self.fsb, wx, wz)

    def ground_y(self, wx, wz):
        """Safe FSB ground elevation at (wx, wz)."""
        from .terrain_math import sample_ground_y
        return sample_ground_y(self.fsb, wx, wz)

    def is_asphalt(self, wx, wz):
        """True if (wx, wz) is on live GM_ASPHALT road."""
        from .terrain_math import is_asphalt
        return is_asphalt(self.fsb, wx, wz)

    # --------------------------------------------------------------------------
    # Registry helpers
    # --------------------------------------------------------------------------

    def register_collision_box(self, box_id, kind, cx, cz, length, width, yaw_deg, base_y, height, footprint_xz=None):
        hw = 0.5 * float(width)
        hl = 0.5 * float(length)
        rad = math.radians(float(yaw_deg))
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        rx = hl * c + hw * s
        rz = hl * s + hw * c
        aabb = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
        box = {
            "id": str(box_id),
            "kind": str(kind),
            "landmark_id": self.name,
            "cx": round(float(cx), 2),
            "cz": round(float(cz), 2),
            "length": round(float(length), 2),
            "width": round(float(width), 2),
            "yawDeg": round(float(yaw_deg), 2),
            "baseY": round(float(base_y), 3),
            "height": round(float(height), 3),
            "aabb": aabb,
        }
        if footprint_xz is not None:
            box["footprint_xz"] = [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in footprint_xz]
        self.collision_boxes.append(box)
        return box

    def register_mask(self, min_x, max_x, min_z, max_z, label=None):
        m = {
            "minX": round(float(min_x), 2),
            "maxX": round(float(max_x), 2),
            "minZ": round(float(min_z), 2),
            "maxZ": round(float(max_z), 2),
        }
        if label:
            m["label"] = str(label)
        self.masks.append(m)
        return m

    def register_tree(self, tree_id, wx, wz, species="linden", scale=0.85, yaw_deg=0.0, y_offset=-0.06):
        glb_map = {
            "linden": "tree_linden_lod1.glb",
            "oak": "tree_oak_lod1.glb",
            "birch": "tree_birch_lod1.glb",
            "broadleaf": "tree_broadleaf_lod1.glb",
            "conifer": "tree_conifer_lod1.glb",
            "spruce": "tree_conifer_lod1.glb",
        }
        if species not in glb_map:
            raise ValueError(f"Unsupported tree species: {species}")
        entry = {
            "id": str(tree_id),
            "species": str(species),
            "glb": glb_map[species],
            "x": round(float(wx), 2),
            "z": round(float(wz), 2),
            "yOffset": round(float(y_offset), 3),
            "groundAnchor": [round(float(wx), 2), round(float(wz), 2)],
            "yawDeg": round(float(yaw_deg), 2),
            "scale": round(float(scale), 3),
            "radius": round(float(self.radius), 1),
        }
        self.tree_instances.append(entry)
        return entry

    def register_lamp(self, wx, wz, min_dedup_m=11.0):
        """Attempt to register a lamp at (wx, wz). Returns True if added, False if deduped."""
        wx, wz = float(wx), float(wz)
        for lx, lz in self.lamp_positions:
            if math.hypot(wx - lx, wz - lz) < float(min_dedup_m):
                return False
        self.lamp_positions.append((wx, wz))
        return True

    def add_foliage_card(self, center_local, u_vec, v_vec, half_u, half_v, mat_name="BotanicalLeafMaskDE"):
        """Add a double-sided botanical leaf card quad to the mesh accumulator."""
        c = np.asarray(center_local, dtype=np.float64)
        u = np.asarray(u_vec, dtype=np.float64)
        v = np.asarray(v_vec, dtype=np.float64)
        p0 = tuple(c - u * half_u - v * half_v)
        p1 = tuple(c + u * half_u - v * half_v)
        p2 = tuple(c + u * half_u + v * half_v)
        p3 = tuple(c - u * half_u + v * half_v)
        idxs = [self.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
        self.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
