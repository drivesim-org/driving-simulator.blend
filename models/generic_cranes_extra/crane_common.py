# SPDX-License-Identifier: AGPL-3.0-only
"""
Shared geometry primitives, lattice BMesh batch builders, PBR material library,
procedural packed PNG textures, world-space BVH floating-part auditor, GLB
exporter, and EEVEE studio setup for `generic_cranes_extra`:
  - `loader_crane_truck` (Actros MP1 flatbed + behind-cab HIAB/Palfinger loader crane)
  - `tower_crane` (German Liebherr EC-B / Wolff top-slewing 50 m lattice tower crane)

Coordinate convention (Blender):
  +Y = forward (glTF -Z)
  -X = left / LHD driver side (glTF -X)
  +X = right (glTF +X)
  +Z = up (glTF +Y)
  Z = 0.0 = ground plane
"""

import math
import os
from collections import deque

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "export")
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")


# ---------------------------------------------------------------------------
# Color & scene helpers
# ---------------------------------------------------------------------------

def srgb_to_linear(c):
    """Convert a single sRGB channel [0, 1] to linear space."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_str, alpha=1.0):
    """Convert '#RRGGBB' hex color to Blender linear RGBA tuple."""
    h = hex_str.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def reset_scene():
    """Start from an empty Blender scene with all orphan datablocks cleared."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for store in (
        bpy.data.objects,
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.lights,
        bpy.data.cameras,
    ):
        for item in list(store):
            store.remove(item, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def get_or_create_collection(name, parent=None):
    """Return an existing collection or create and link a new one."""
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def make_empty(name, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
               col=None, parent=None, size=0.18):
    """Create a named Empty pivot object."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = size
    emp.location = location
    emp.rotation_euler = rotation
    if col is not None:
        col.objects.link(emp)
    else:
        bpy.context.scene.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


# ---------------------------------------------------------------------------
# Procedural packed PNG textures & crisp bitmap glyph renderer
# ---------------------------------------------------------------------------

_GLYPHS = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "t": ["00100", "00100", "01110", "00100", "00100", "00101", "00010"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10101", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _draw_text(rgba, text, cx, cy, scale, color):
    """Render bold pixel-font text centered at (cx, cy) into an RGBA uint8 image."""
    h, w, _ = rgba.shape
    char_w = 5 * scale
    gap = max(1, scale)
    total_w = len(text) * (char_w + gap) - gap
    total_h = 7 * scale
    x0 = int(cx - total_w * 0.5)
    y0 = int(cy - total_h * 0.5)
    for idx, ch in enumerate(text):
        g = _GLYPHS.get(ch, _GLYPHS.get(ch.upper(), _GLYPHS[" "]))
        gx = x0 + idx * (char_w + gap)
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    px0 = max(0, gx + c * scale)
                    px1 = min(w, gx + (c + 1) * scale)
                    py0 = max(0, y0 + r * scale)
                    py1 = min(h, y0 + (r + 1) * scale)
                    if px1 > px0 and py1 > py0:
                        rgba[py0:py1, px0:px1, 0:3] = color


def _create_packed_image(name, width, height, rgba_srgb_uint8):
    """Create a Blender image from a (H, W, 4) uint8 sRGB array, save to disk, and pack."""
    os.makedirs(TEX_DIR, exist_ok=True)
    if name in bpy.data.images:
        return bpy.data.images[name]
    img = bpy.data.images.new(name=name, width=width, height=height, alpha=True)
    arr = np.flipud(rgba_srgb_uint8).astype(np.float32) / 255.0
    img.pixels.foreach_set(arr.ravel())
    filepath = os.path.join(TEX_DIR, f"{name}.png")
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def ensure_warning_stripe_texture(name="tex_red_white_warning", red_white=True,
                                  width=512, height=128, stripes=8):
    """Generate crisp DIN 30710 diagonal warning stripes."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width]
    period = width / float(stripes)
    phase = ((xx + yy * 1.15) % period) / period
    mask = phase < 0.5
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 3] = 255
    if red_white:
        rgba[mask, 0:3] = [204, 24, 24]
        rgba[~mask, 0:3] = [242, 242, 238]
    else:
        rgba[mask, 0:3] = [232, 162, 18]
        rgba[~mask, 0:3] = [30, 33, 38]
    return _create_packed_image(name, width, height, rgba)


def ensure_timber_deck_texture(name="tex_timber_deck", width=512, height=512):
    """Generate weathered European larch/oak flatbed timber plank deck texture."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    u = xx / width
    v = yy / height
    # 8 lengthwise planks running along V (truck Y axis)
    n_planks = 8
    plank_idx = np.floor(u * n_planks).astype(np.int32)
    plank_tint = ((plank_idx * 37 + 13) % 11) / 11.0 - 0.5
    grain = (
        0.5
        + 0.22 * np.sin((u * 90.0 + 0.35 * np.sin(v * 14.0 + plank_idx)) * math.pi * 2.0)
        + 0.14 * np.sin((u * 210.0 + 0.15 * np.cos(v * 23.0)) * math.pi * 2.0)
        + 0.10 * np.sin((v * 5.0 + plank_idx * 0.7) * math.pi)
    )
    grain = np.clip(grain + plank_tint * 0.18, 0.0, 1.0)
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(122 + grain * 56, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(88 + grain * 44, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(52 + grain * 28, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    # Dark plank seam lines & galvanized steel bolt rows
    seam_w = width // n_planks
    for k in range(n_planks):
        x0 = k * seam_w
        rgba[:, x0:x0 + 3, 0:3] = (rgba[:, x0:x0 + 3, 0:3] * 0.35).astype(np.uint8)
    return _create_packed_image(name, width, height, rgba)


def ensure_concrete_texture(name="tex_concrete_ballast", width=512, height=512):
    """Generate realistic poured precast concrete with multi-scale isotropic mottling (no striping)."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rng = np.random.default_rng(42)

    def _smooth_noise(grid_h, grid_w):
        coarse = rng.normal(0.0, 1.0, size=(grid_h, grid_w)).astype(np.float32)
        # Bilinear upsample via numpy repeat + separable box-blur passes
        ry = max(1, height // grid_h)
        rx = max(1, width // grid_w)
        up = np.repeat(np.repeat(coarse, ry, axis=0), rx, axis=1)[:height, :width]
        for _ in range(3):
            up = 0.25 * (np.roll(up, 1, axis=0) + np.roll(up, -1, axis=0) +
                         np.roll(up, 1, axis=1) + np.roll(up, -1, axis=1))
        return up

    n_macro = _smooth_noise(16, 16) * 0.055
    n_med = _smooth_noise(64, 64) * 0.038
    n_fine = rng.normal(0.0, 0.032, size=(height, width)).astype(np.float32)
    # Subtle horizontal formwork pour seam lines (very faint)
    yy = np.arange(height, dtype=np.float32)[:, None]
    seams = -0.025 * ((yy % 128) < 2).astype(np.float32)
    val = np.clip(0.56 + n_macro + n_med + n_fine + seams, 0.28, 0.82)
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(val * 238, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(val * 234, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(val * 224, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    return _create_packed_image(name, width, height, rgba)


def ensure_galv_grating_texture(name="tex_galv_grating", width=256, height=256):
    """Generate industrial galvanized catwalk mesh grating texture."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width]
    bar_x = (xx % 16) < 4
    bar_y = (yy % 16) < 4
    grid = bar_x | bar_y
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 3] = 255
    rgba[grid, 0:3] = [178, 184, 190]
    rgba[~grid, 0:3] = [56, 60, 66]
    return _create_packed_image(name, width, height, rgba)


def ensure_sign_plate_texture(name, text, bg_rgb=(245, 245, 240), fg_rgb=(20, 22, 26),
                              border_rgb=(232, 162, 18), width=512, height=256):
    """Generate a high-contrast industrial crane load capacity or model sign plate."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0:3] = bg_rgb
    rgba[:, :, 3] = 255
    b = 14
    rgba[0:b, :, 0:3] = border_rgb
    rgba[-b:, :, 0:3] = border_rgb
    rgba[:, 0:b, 0:3] = border_rgb
    rgba[:, -b:, 0:3] = border_rgb
    # Choose largest integer scale fitting nicely inside the border
    max_scale_x = max(2, int((width - 4 * b) / max(1, len(text) * 6)))
    max_scale_y = max(2, int((height - 4 * b) / 8))
    scale = min(max_scale_x, max_scale_y)
    _draw_text(rgba, text, width * 0.5, height * 0.5, scale, fg_rgb)
    return _create_packed_image(name, width, height, rgba)


def ensure_german_plate_texture(name="tex_plate_de_crane", text="S-KR 1408",
                                width=512, height=112):
    """Generate a German Euro license plate (blue EU strip + crisp black lettering)."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0:3] = [242, 244, 246]
    rgba[:, :, 3] = 255
    # Black border
    rgba[0:5, :, 0:3] = [22, 24, 28]
    rgba[-5:, :, 0:3] = [22, 24, 28]
    rgba[:, 0:5, 0:3] = [22, 24, 28]
    rgba[:, -5:, 0:3] = [22, 24, 28]
    # Left EU blue strip
    rgba[5:-5, 5:58, 0:3] = [18, 62, 154]
    _draw_text(rgba, "D", 31, height * 0.72, 4, (242, 244, 246))
    # Yellow ring hint
    rgba[18:36, 22:40, 0:3] = [240, 200, 30]
    rgba[22:32, 26:36, 0:3] = [18, 62, 154]
    _draw_text(rgba, text, 58 + (width - 63) * 0.5, height * 0.52, 9, (18, 20, 24))
    return _create_packed_image(name, width, height, rgba)


def ensure_lmi_display_texture(name="tex_lmi_display", width=256, height=192):
    """Generate an illuminated digital crane LMI load-moment display screen."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0:3] = [14, 24, 32]
    rgba[:, :, 3] = 255
    # Header bar
    rgba[8:34, 8:-8, 0:3] = [24, 68, 96]
    _draw_text(rgba, "LMI 6.0T", width * 0.5, 21, 3, (220, 248, 255))
    # Load utilization bar graph (green -> amber -> red)
    rgba[54:78, 16:140, 0:3] = [44, 210, 88]
    rgba[54:78, 142:190, 0:3] = [240, 178, 22]
    rgba[54:78, 192:236, 0:3] = [55, 36, 36]
    # Numeric telemetry rows
    _draw_text(rgba, "R 18.0M", 128, 108, 3, (120, 242, 165))
    _draw_text(rgba, "H 31.0M", 128, 146, 3, (240, 215, 110))
    return _create_packed_image(name, width, height, rgba)


# ---------------------------------------------------------------------------
# PBR Material Library
# ---------------------------------------------------------------------------

def get_material(name):
    """Return a cached or newly created PBR material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    defs = {
        # Loader crane livery (HIAB / Palfinger orange-yellow + signal red + charcoal)
        "crane_orange_yellow": dict(
            base_color=hex_to_linear("#E89D10"), metallic=0.10, roughness=0.25,
            coat=0.70, coat_rough=0.07
        ),
        "crane_signal_red": dict(
            base_color=hex_to_linear("#C4241A"), metallic=0.06, roughness=0.32,
            coat=0.30, coat_rough=0.14
        ),
        "crane_charcoal": dict(
            base_color=hex_to_linear("#23272C"), metallic=0.52, roughness=0.40,
            coat=0.16, coat_rough=0.16
        ),
        # Tower crane livery (Liebherr EC-B / Wolff construction yellow + white cab + red accents)
        "tower_yellow": dict(
            base_color=hex_to_linear("#F0B40C"), metallic=0.10, roughness=0.28,
            coat=0.55, coat_rough=0.10
        ),
        "tower_yellow_satin": dict(
            base_color=hex_to_linear("#DDA20A"), metallic=0.10, roughness=0.38,
            coat=0.25, coat_rough=0.15
        ),
        "cab_white": dict(
            base_color=hex_to_linear("#ECEEEB"), metallic=0.04, roughness=0.24,
            coat=0.75, coat_rough=0.06
        ),
        "cab_interior_grey": dict(
            base_color=hex_to_linear("#43484F"), metallic=0.04, roughness=0.68
        ),
        # Structural metals
        "chassis_steel": dict(
            base_color=hex_to_linear("#262A30"), metallic=0.55, roughness=0.44
        ),
        "dark_steel": dict(
            base_color=hex_to_linear("#31363D"), metallic=0.72, roughness=0.38
        ),
        "forged_steel": dict(
            base_color=hex_to_linear("#4B5159"), metallic=0.86, roughness=0.34
        ),
        "galvanized_steel": dict(
            base_color=hex_to_linear("#A6AEB6"), metallic=0.84, roughness=0.34
        ),
        "aluminum_tank": dict(
            base_color=hex_to_linear("#BCC4CC"), metallic=0.88, roughness=0.26
        ),
        "chrome": dict(
            base_color=(0.94, 0.95, 0.97, 1.0), metallic=1.0, roughness=0.04,
            coat=0.20, coat_rough=0.02
        ),
        "bronze_wear_pad": dict(
            base_color=hex_to_linear("#9E7735"), metallic=0.82, roughness=0.34
        ),
        "winch_motor_blue": dict(
            base_color=hex_to_linear("#2B4D70"), metallic=0.35, roughness=0.38,
            coat=0.25, coat_rough=0.14
        ),
        "steel_wire_rope": dict(
            base_color=hex_to_linear("#282B2F"), metallic=0.75, roughness=0.46
        ),
        # Rubber, plastics, fabrics
        "tire_rubber": dict(
            base_color=hex_to_linear("#1B1D20"), metallic=0.0, roughness=0.78
        ),
        "rubber_black": dict(
            base_color=hex_to_linear("#1D2024"), metallic=0.0, roughness=0.68
        ),
        "hydraulic_hose": dict(
            base_color=hex_to_linear("#16181B"), metallic=0.04, roughness=0.56
        ),
        "black_plastic": dict(
            base_color=hex_to_linear("#1F2328"), metallic=0.02, roughness=0.48
        ),
        "seat_fabric": dict(
            base_color=hex_to_linear("#2B3038"), metallic=0.0, roughness=0.86
        ),
        "lever_red": dict(
            base_color=hex_to_linear("#D02018"), metallic=0.04, roughness=0.28
        ),
        "pad_steel_black": dict(
            base_color=hex_to_linear("#24272B"), metallic=0.50, roughness=0.52
        ),
        # Glass
        "cab_glass": dict(
            base_color=hex_to_linear("#89B0BE"), metallic=0.0, roughness=0.05,
            ior=1.50, alpha=0.22, coat=0.95, coat_rough=0.02
        ),
        # Game lamp materials (EXACT names matched by ExpVehicleRig::bindPivots)
        "HeadLight": dict(
            base_color=(0.98, 0.97, 0.92, 1.0), metallic=0.0, roughness=0.08,
            emission=(1.0, 0.96, 0.86, 1.0), emission_strength=1.1
        ),
        "TailLight": dict(
            base_color=hex_to_linear("#C41614"), metallic=0.0, roughness=0.10,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#C81814"), emission_strength=0.65
        ),
        "BrakeLight": dict(
            base_color=hex_to_linear("#D91814"), metallic=0.0, roughness=0.09,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#E82018"), emission_strength=0.85
        ),
        "Blinker_L": dict(
            base_color=hex_to_linear("#E88208"), metallic=0.0, roughness=0.10,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#F28E10"), emission_strength=0.55
        ),
        "Blinker_R": dict(
            base_color=hex_to_linear("#E88208"), metallic=0.0, roughness=0.10,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#F28E10"), emission_strength=0.55
        ),
        "ReverseLight": dict(
            base_color=hex_to_linear("#E4E8EC"), metallic=0.0, roughness=0.10,
            coat=0.85, coat_rough=0.04
        ),
        "beacon_amber": dict(
            base_color=hex_to_linear("#FF7E00"), metallic=0.0, roughness=0.10,
            ior=1.50, alpha=0.86, coat=1.0, coat_rough=0.03,
            emission=hex_to_linear("#FF8800"), emission_strength=1.8
        ),
        "aviation_beacon_red": dict(
            base_color=hex_to_linear("#E61C12"), metallic=0.0, roughness=0.10,
            coat=0.95, coat_rough=0.03,
            emission=hex_to_linear("#FF2414"), emission_strength=2.6
        ),
        "work_floodlight": dict(
            base_color=(0.98, 0.99, 1.0, 1.0), metallic=0.0, roughness=0.06,
            emission=(1.0, 0.98, 0.92, 1.0), emission_strength=1.8
        ),
        # Packed-texture PBR materials
        "warning_red_white": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.28,
            coat=0.35, coat_rough=0.08,
            image_fn=lambda: ensure_warning_stripe_texture("tex_red_white_warning", True)
        ),
        "hazard_yellow_black": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.30,
            coat=0.25, coat_rough=0.10,
            image_fn=lambda: ensure_warning_stripe_texture("tex_yellow_black_hazard", False)
        ),
        "timber_deck": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.72,
            image_fn=lambda: ensure_timber_deck_texture("tex_timber_deck")
        ),
        "concrete_ballast": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.86,
            image_fn=lambda: ensure_concrete_texture("tex_concrete_ballast")
        ),
        "galvanized_grating": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.78, roughness=0.38,
            image_fn=lambda: ensure_galv_grating_texture("tex_galv_grating")
        ),
        "sign_6t": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.30,
            image_fn=lambda: ensure_sign_plate_texture(
                "tex_sign_6t", "6.0 t", bg_rgb=(246, 246, 240),
                fg_rgb=(20, 22, 26), border_rgb=(206, 28, 22)
            )
        ),
        "sign_1_6t": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.30,
            image_fn=lambda: ensure_sign_plate_texture(
                "tex_sign_1_6t", "1.6 t", bg_rgb=(246, 246, 240),
                fg_rgb=(20, 22, 26), border_rgb=(206, 28, 22)
            )
        ),
        "sign_14tm": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.10, roughness=0.30,
            image_fn=lambda: ensure_sign_plate_texture(
                "tex_sign_14tm", "14 tm", bg_rgb=(32, 35, 40),
                fg_rgb=(242, 178, 22), border_rgb=(206, 28, 22)
            )
        ),
        "sign_kran_brand": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.28,
            image_fn=lambda: ensure_sign_plate_texture(
                "tex_sign_kran_brand", "KRANBAU", bg_rgb=(242, 182, 16),
                fg_rgb=(24, 26, 30), border_rgb=(24, 26, 30), width=640, height=192
            )
        ),
        "plate_rear_de": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.26,
            image_fn=lambda: ensure_german_plate_texture("tex_plate_de_crane", "S-KR 1408")
        ),
        "lmi_screen": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.16,
            emission=(0.75, 0.95, 0.85, 1.0), emission_strength=1.2,
            image_fn=lambda: ensure_lmi_display_texture("tex_lmi_display")
        ),
    }

    cfg = defs.get(name, dict(base_color=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.5))
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = cfg.get("base_color", (0.5, 0.5, 0.5, 1.0))
    bsdf.inputs["Metallic"].default_value = cfg.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = cfg.get("roughness", 0.5)
    bsdf.inputs["IOR"].default_value = cfg.get("ior", 1.45)
    alpha = cfg.get("alpha", 1.0)
    bsdf.inputs["Alpha"].default_value = alpha

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = cfg.get("coat", 0.0)
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = cfg.get("coat_rough", 0.08)
    if "Emission Color" in bsdf.inputs and "emission" in cfg:
        bsdf.inputs["Emission Color"].default_value = cfg["emission"]
    if "Emission Strength" in bsdf.inputs and "emission_strength" in cfg:
        bsdf.inputs["Emission Strength"].default_value = cfg["emission_strength"]

    if "image_fn" in cfg:
        img = cfg["image_fn"]()
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        tex_node.extension = "REPEAT"
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        if name == "lmi_screen" and "Emission Color" in bsdf.inputs:
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])

    if alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False

    return mat


# ---------------------------------------------------------------------------
# Mesh & primitive builders
# ---------------------------------------------------------------------------

def set_smooth(mesh, smooth=True):
    """Set per-polygon smooth shading in Blender 5.3."""
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * n)
    mesh.update()


def assign_planar_uv(mesh, axis="Y", flip_x=False, u_scale=1.0, v_scale=1.0):
    """Assign normalized planar UVs onto a mesh."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    verts = mesh.vertices
    if not verts:
        return
    coords = []
    for v in verts:
        if axis == "Y":
            coords.append((v.co.x, v.co.z))
        elif axis == "X":
            coords.append((v.co.y, v.co.z))
        else:
            coords.append((v.co.x, v.co.y))
    us = [c[0] for c in coords]
    vs = [c[1] for c in coords]
    umin, umax = min(us), max(us)
    vmin, vmax = min(vs), max(vs)
    du = max(umax - umin, 1e-6)
    dv = max(vmax - vmin, 1e-6)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            u = (coords[vi][0] - umin) / du
            v = (coords[vi][1] - vmin) / dv
            if flip_x:
                u = 1.0 - u
            uv_layer.data[li].uv = (u * u_scale, v * v_scale)


def assign_box_uv(mesh, scale=1.0):
    """Assign tri-planar box UVs to a mesh."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv = (v.x * scale, v.y * scale)
            elif ax >= ay:
                uv = (v.y * scale, v.z * scale)
            else:
                uv = (v.x * scale, v.z * scale)
            uv_layer.data[li].uv = uv


def create_mesh_object(name, bm, mat_name="crane_charcoal", col=None, parent=None,
                       smooth=True, edge_split_deg=35.0, location=(0.0, 0.0, 0.0),
                       rotation=(0.0, 0.0, 0.0), box_uv_scale=0.0):
    """Finalize a BMesh into a Blender mesh object with outward normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth=smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat_name:
        mat = get_material(mat_name) if isinstance(mat_name, str) else mat_name
        obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if smooth and edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(edge_split_deg)
        mod.use_edge_sharp = True
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def make_box(name, size=(1.0, 1.0, 1.0), location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
             bevel=0.0, bevel_segs=2, mat_name="crane_charcoal", col=None, parent=None,
             box_uv_scale=0.0, smooth=None):
    """Create an optionally beveled box primitive."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs,
                        affect="EDGES", clamp_overlap=True)
    use_smooth = (bevel > 0.0) if smooth is None else smooth
    edge_deg = 35.0 if use_smooth else None
    return create_mesh_object(
        name, bm, mat_name=mat_name, col=col, parent=parent,
        smooth=use_smooth, edge_split_deg=edge_deg, location=location,
        rotation=rotation, box_uv_scale=box_uv_scale
    )


def make_box_bounds(name, x0, x1, y0, y1, z0, z1, bevel=0.0, bevel_segs=2,
                    mat_name="crane_charcoal", col=None, parent=None,
                    box_uv_scale=0.0, smooth=None):
    """Create a box specified directly by corner coordinates."""
    sx = abs(x1 - x0)
    sy = abs(y1 - y0)
    sz = abs(z1 - z0)
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    cz = 0.5 * (z0 + z1)
    return make_box(
        name, size=(sx, sy, sz), location=(cx, cy, cz),
        bevel=bevel, bevel_segs=bevel_segs, mat_name=mat_name,
        col=col, parent=parent, box_uv_scale=box_uv_scale, smooth=smooth
    )


def make_cylinder(name, radius=0.05, depth=0.1, segments=20, axis="Z",
                  location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                  cap_ends=True, bevel=0.0, mat_name="dark_steel",
                  col=None, parent=None, r_top=None):
    """Create a cylinder or frustum aligned along X, Y, or Z."""
    bm = bmesh.new()
    rt = radius if r_top is None else r_top
    bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segments,
        radius1=radius, radius2=rt, depth=depth
    )
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    if bevel > 0.0 and cap_ends:
        cap_edges = [
            e for e in bm.edges
            if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5
        ]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2,
                            affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_beam(name, p0, p1, width=0.06, height=0.06, bevel=0.0,
              mat_name="crane_charcoal", col=None, parent=None):
    """Create a rectangular bar oriented from p0 to p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-5:
        return None
    mid = 0.5 * (v0 + v1)
    quat = d.normalized().to_track_quat("Z", "Y")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((width, height, length)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2,
                        affect="EDGES", clamp_overlap=True)
    use_smooth = bevel > 0.0
    return create_mesh_object(
        name, bm, mat_name=mat_name, col=col, parent=parent,
        smooth=use_smooth, edge_split_deg=35.0 if use_smooth else None,
        location=mid, rotation=quat.to_euler()
    )


def make_rod(name, p0, p1, radius=0.03, segments=12,
             mat_name="dark_steel", col=None, parent=None):
    """Create a cylindrical rod from p0 to p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-5:
        return None
    mid = 0.5 * (v0 + v1)
    quat = d.normalized().to_track_quat("Z", "Y")
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=length
    )
    return create_mesh_object(
        name, bm, mat_name=mat_name, col=col, parent=parent,
        smooth=True, edge_split_deg=35.0, location=mid, rotation=quat.to_euler()
    )


def make_tube_path(name, points, radius=0.015, segments=8,
                   mat_name="hydraulic_hose", col=None, parent=None):
    """Sweep a smooth circular tube along a 3D polyline."""
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return None
    bm = bmesh.new()
    rings = []
    for i, pt in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            t1 = (pts[i] - pts[i - 1]).normalized()
            t2 = (pts[i + 1] - pts[i]).normalized()
            tang = (t1 + t2)
            tang = tang.normalized() if tang.length > 1e-5 else t2
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        bx = tang.cross(up_ref).normalized()
        by = tang.cross(bx).normalized()
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            offset = (bx * math.cos(a) + by * math.sin(a)) * radius
            ring.append(bm.verts.new(pt + offset))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def make_sign_plate(name, width, height, thickness=0.014, facing="+X",
                    location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                    mat_name="sign_6t", col=None, parent=None, u_scale=1.0, v_scale=1.0):
    """Create a planar UV-mapped sign plate facing +/-X, +/-Y, or +Z."""
    bm = bmesh.new()
    if facing in ("+X", "-X"):
        size = (thickness, width, height)
        axis = "X"
        flip_x = (facing == "-X")
    elif facing in ("+Y", "-Y"):
        size = (width, thickness, height)
        axis = "Y"
        flip_x = (facing == "+Y")
    else:
        size = (width, height, thickness)
        axis = "Z"
        flip_x = False
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=False, edge_split_deg=None, location=location, rotation=rotation)
    assign_planar_uv(obj.data, axis=axis, flip_x=flip_x, u_scale=u_scale, v_scale=v_scale)
    return obj


def make_tapered_box(name, y0, y1, w0, h0, w1, h1, z0_off=0.0, z1_off=0.0,
                     bevel=0.012, mat_name="crane_orange_yellow", col=None, parent=None):
    """Create a tapered rectangular steel boom section along +Y from y0 to y1."""
    bm = bmesh.new()
    hw0, hh0 = w0 * 0.5, h0 * 0.5
    hw1, hh1 = w1 * 0.5, h1 * 0.5
    v0 = [
        bm.verts.new((-hw0, y0, z0_off - hh0)),
        bm.verts.new(( hw0, y0, z0_off - hh0)),
        bm.verts.new(( hw0, y0, z0_off + hh0)),
        bm.verts.new((-hw0, y0, z0_off + hh0)),
    ]
    v1 = [
        bm.verts.new((-hw1, y1, z1_off - hh1)),
        bm.verts.new(( hw1, y1, z1_off - hh1)),
        bm.verts.new(( hw1, y1, z1_off + hh1)),
        bm.verts.new((-hw1, y1, z1_off + hh1)),
    ]
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    for k in range(4):
        k2 = (k + 1) % 4
        bm.faces.new((v0[k], v0[k2], v1[k2], v1[k]))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2,
                        affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def make_operator_seat(prefix, location=(0.0, 0.0, 0.0), col=None, parent=None, scale=1.0):
    """Build a suspended crane operator seat facing +Y."""
    loc = Vector(location)
    s = scale
    make_box(f"{prefix}_Pedestal", size=(0.28 * s, 0.30 * s, 0.18 * s),
             location=loc + Vector((0, 0, 0.09 * s)), bevel=0.010 * s,
             mat_name="crane_charcoal", col=col, parent=parent)
    make_box(f"{prefix}_BasePan", size=(0.44 * s, 0.42 * s, 0.04 * s),
             location=loc + Vector((0, 0.02 * s, 0.19 * s)), bevel=0.008 * s,
             mat_name="dark_steel", col=col, parent=parent)
    make_box(f"{prefix}_Cushion", size=(0.45 * s, 0.44 * s, 0.11 * s),
             location=loc + Vector((0, 0.03 * s, 0.25 * s)), bevel=0.030 * s,
             mat_name="seat_fabric", col=col, parent=parent)
    for sx, tag in ((-1, "L"), (1, "R")):
        make_box(f"{prefix}_Bolster_{tag}", size=(0.08 * s, 0.41 * s, 0.11 * s),
                 location=loc + Vector((sx * 0.20 * s, 0.02 * s, 0.27 * s)), bevel=0.022 * s,
                 mat_name="seat_fabric", col=col, parent=parent)
    make_box(f"{prefix}_BackShell", size=(0.42 * s, 0.05 * s, 0.50 * s),
             location=loc + Vector((0, -0.19 * s, 0.49 * s)),
             rotation=(math.radians(10.0), 0.0, 0.0), bevel=0.012 * s,
             mat_name="black_plastic", col=col, parent=parent)
    make_box(f"{prefix}_BackPad", size=(0.43 * s, 0.09 * s, 0.48 * s),
             location=loc + Vector((0, -0.15 * s, 0.49 * s)),
             rotation=(math.radians(10.0), 0.0, 0.0), bevel=0.026 * s,
             mat_name="seat_fabric", col=col, parent=parent)
    for sx, tag in ((-1, "L"), (1, "R")):
        make_box(f"{prefix}_HeadPost_{tag}", size=(0.020 * s, 0.020 * s, 0.22 * s),
                 location=loc + Vector((sx * 0.07 * s, -0.22 * s, 0.72 * s)),
                 rotation=(math.radians(10.0), 0.0, 0.0),
                 mat_name="chrome", col=col, parent=parent)
    make_box(f"{prefix}_Headrest", size=(0.24 * s, 0.08 * s, 0.15 * s),
             location=loc + Vector((0.0, -0.24 * s, 0.84 * s)),
             rotation=(math.radians(10.0), 0.0, 0.0), bevel=0.024 * s,
             mat_name="seat_fabric", col=col, parent=parent)


# ---------------------------------------------------------------------------
# Fast merged BMesh batch builder (ideal for crisp crane lattice structures)
# ---------------------------------------------------------------------------

class MeshBatch:
    """Accumulates boxes, structural lattice bars, and rods into a single clean BMesh."""

    def __init__(self):
        self.bm = bmesh.new()

    def add_box(self, x0, x1, y0, y1, z0, z1):
        sx = abs(x1 - x0)
        sy = abs(y1 - y0)
        sz = abs(z1 - z0)
        if sx < 1e-5 or sy < 1e-5 or sz < 1e-5:
            return
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(self.bm, vec=Vector((sx, sy, sz)), verts=verts)
        bmesh.ops.translate(self.bm, vec=Vector((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))), verts=verts)

    def add_bar(self, p0, p1, width, height=None):
        v0 = Vector(p0)
        v1 = Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-5:
            return
        h = width if height is None else height
        mid = 0.5 * (v0 + v1)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix()
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(self.bm, vec=Vector((width, h, length)), verts=verts)
        bmesh.ops.rotate(self.bm, matrix=rot, verts=verts)
        bmesh.ops.translate(self.bm, vec=mid, verts=verts)

    def add_rod(self, p0, p1, radius, segments=6):
        v0 = Vector(p0)
        v1 = Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-5:
            return
        mid = 0.5 * (v0 + v1)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix()
        res = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius, depth=length
        )
        verts = res["verts"]
        bmesh.ops.rotate(self.bm, matrix=rot, verts=verts)
        bmesh.ops.translate(self.bm, vec=mid, verts=verts)

    def add_cyl(self, center, radius, depth, axis="Z", segments=12):
        res = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius, depth=depth
        )
        verts = res["verts"]
        if axis == "X":
            bmesh.ops.rotate(self.bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=verts)
        elif axis == "Y":
            bmesh.ops.rotate(self.bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=verts)
        bmesh.ops.translate(self.bm, vec=Vector(center), verts=verts)

    def build(self, name, mat_name="tower_yellow", col=None, parent=None,
              smooth=False, edge_split_deg=None, box_uv_scale=0.0):
        return create_mesh_object(
            name, self.bm, mat_name=mat_name, col=col, parent=parent,
            smooth=smooth, edge_split_deg=edge_split_deg, box_uv_scale=box_uv_scale
        )


# ---------------------------------------------------------------------------
# Audit, GLB Export, Studio Setup & Save
# ---------------------------------------------------------------------------

def compute_model_stats(skip_prefixes=("Studio_", "Showcase_", "Audit_")):
    """Return mesh count, vertex count, triangle count, and world-space bounding box."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    n_meshes = 0
    n_verts = 0
    n_tris = 0
    min_pt = Vector((1e9, 1e9, 1e9))
    max_pt = Vector((-1e9, -1e9, -1e9))

    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(obj.name.startswith(p) for p in skip_prefixes):
            continue
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        me.calc_loop_triangles()
        n_meshes += 1
        n_verts += len(me.vertices)
        n_tris += len(me.loop_triangles)
        mw = eo.matrix_world
        for v in me.vertices:
            wco = mw @ v.co
            min_pt.x = min(min_pt.x, wco.x)
            min_pt.y = min(min_pt.y, wco.y)
            min_pt.z = min(min_pt.z, wco.z)
            max_pt.x = max(max_pt.x, wco.x)
            max_pt.y = max(max_pt.y, wco.y)
            max_pt.z = max(max_pt.z, wco.z)
        eo.to_mesh_clear()

    return {
        "meshes": n_meshes,
        "verts": n_verts,
        "tris": n_tris,
        "bbox_min": min_pt,
        "bbox_max": max_pt,
        "size": max_pt - min_pt,
    }


def run_world_space_bvh_audit(model_label="Model", threshold=0.012):
    """
    Audit every non-studio mesh in world space using BVH overlap and nearest-point queries.
    Returns (floating_list, connected_components, stats_dict).
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith(("Studio_", "Audit_", "Showcase_")):
            continue
        objs.append(o)

    bboxes = {}
    bvhs = {}
    for o in objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(eo.matrix_world)
        eo.to_mesh_clear()
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        bboxes[o.name] = (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs))))
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        bm.free()

    names = list(bvhs.keys())
    adj = {n: set() for n in names}
    min_dists = {n: 999.0 for n in names}
    margin = threshold * 2.5

    for i in range(len(names)):
        na = names[i]
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        for j in range(i + 1, len(names)):
            nb = names[j]
            bmin_b, bmax_b = bboxes[nb]
            if (bmax_a.x + margin < bmin_b.x or bmin_a.x - margin > bmax_b.x or
                bmax_a.y + margin < bmin_b.y or bmin_a.y - margin > bmax_b.y or
                bmax_a.z + margin < bmin_b.z or bmin_a.z - margin > bmax_b.z):
                continue
            if bvh_a.overlap(bvhs[nb]):
                adj[na].add(nb)
                adj[nb].add(na)
                min_dists[na] = 0.0
                min_dists[nb] = 0.0
                continue
            d = 999.0
            ca = 0.5 * (bmin_a + bmax_a)
            cb = 0.5 * (bmin_b + bmax_b)
            cm = 0.5 * (
                Vector((max(bmin_a.x, bmin_b.x), max(bmin_a.y, bmin_b.y), max(bmin_a.z, bmin_b.z))) +
                Vector((min(bmax_a.x, bmax_b.x), min(bmax_a.y, bmax_b.y), min(bmax_a.z, bmax_b.z)))
            )
            for seed in (ca, cb, cm):
                h1 = bvhs[nb].find_nearest(seed)
                if h1[0] is not None:
                    h2 = bvh_a.find_nearest(h1[0])
                    if h2[0] is not None:
                        d = min(d, (h1[0] - h2[0]).length)
                h3 = bvh_a.find_nearest(seed)
                if h3[0] is not None:
                    h4 = bvhs[nb].find_nearest(h3[0])
                    if h4[0] is not None:
                        d = min(d, (h3[0] - h4[0]).length)
            if d < min_dists[na]:
                min_dists[na] = d
            if d < min_dists[nb]:
                min_dists[nb] = d
            if d <= threshold:
                adj[na].add(nb)
                adj[nb].add(na)

    floating = []
    for na in names:
        if not adj[na]:
            floating.append((na, min_dists[na], bboxes[na]))

    visited = set()
    components = []
    for n in names:
        if n in visited:
            continue
        comp = []
        q = deque([n])
        visited.add(n)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        components.append(comp)
    components.sort(key=lambda c: -len(c))

    stats = compute_model_stats()
    print(f"\n========== BVH AUDIT: {model_label} ({len(names)} meshes, {stats['tris']:,} tris) ==========")
    print(f"  Bounds: X=[{stats['bbox_min'].x:+.3f}, {stats['bbox_max'].x:+.3f}] "
          f"Y=[{stats['bbox_min'].y:+.3f}, {stats['bbox_max'].y:+.3f}] "
          f"Z=[{stats['bbox_min'].z:+.3f}, {stats['bbox_max'].z:+.3f}] "
          f"(W={stats['size'].x:.2f}m, L={stats['size'].y:.2f}m, H={stats['size'].z:.2f}m)")
    if not floating:
        print(f"  [PASS] 0 floating parts (every mesh connected within {threshold * 1000:.0f} mm).")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [FAIL] {len(floating)} floating parts detected:")
        for na, d, (b0, b1) in floating[:30]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:40s} dist={d * 1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print(f"  Connected components: {len(components)} (sizes: {[len(c) for c in components[:10]]})")
    if len(components) > 1:
        for idx, comp in enumerate(components[1:10], start=2):
            print(f"    Island #{idx} ({len(comp)} meshes): {', '.join(comp[:6])}")
    print("=" * 72 + "\n")
    return floating, components, stats


def export_clean_glb(glb_filename):
    """Export only model objects (before attaching studio lights/floor/cameras) to .glb."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_DIR, glb_filename)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB: {glb_path} ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")
    return glb_path


def setup_studio(cam_loc, cam_tgt, lens=38.0, floor_size=40.0, light_scale=1.0,
                 clip_end=350.0, sky_mode="studio"):
    """Attach a clean EEVEE studio or bright daylight environment, lights, floor, and camera."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25 if sky_mode == "studio" else -0.30

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if sky_mode == "outdoor":
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.24, 0.27, 0.30, 1.0)
        ramp.color_ramp.elements[1].position = 0.49
        ramp.color_ramp.elements[1].color = (0.64, 0.74, 0.86, 1.0)
        e2 = ramp.color_ramp.elements.new(0.85)
        e2.color = (0.22, 0.44, 0.76, 1.0)
        bg_strength = 1.15
    else:
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.16, 0.19, 0.23, 1.0)
        ramp.color_ramp.elements[1].position = 0.46
        ramp.color_ramp.elements[1].color = (0.50, 0.55, 0.62, 1.0)
        e2 = ramp.color_ramp.elements.new(0.88)
        e2.color = (0.78, 0.83, 0.89, 1.0)
        bg_strength = 0.95
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = bg_strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=2, y_segments=2, size=floor_size * 0.5)
    bmesh.ops.translate(bm_fl, vec=Vector((0.0, 0.0, -0.001)), verts=bm_fl.verts)
    fl_mat = bpy.data.materials.new("StudioFloor_Mat")
    fl_mat.use_nodes = True
    bsdf = fl_mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.22, 0.24, 0.26, 1.0) if sky_mode == "studio" else (0.24, 0.25, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55 if sky_mode == "studio" else 0.78
    fl_obj = create_mesh_object("Studio_Floor", bm_fl, mat_name=fl_mat, col=col_st,
                                smooth=False, edge_split_deg=None)

    tgt = Vector(cam_tgt)
    if sky_mode == "outdoor":
        # Crisp sunlight + soft fill for 50 m tall outdoor tower crane
        sun_d = bpy.data.lights.new("Studio_SunKey", type="SUN")
        sun_d.energy = 4.2
        sun_d.angle = math.radians(1.2)
        sun_d.color = (1.00, 0.96, 0.90)
        sun_o = bpy.data.objects.new("Studio_SunKey", sun_d)
        sun_o.location = Vector((-25.0, 30.0, 55.0))
        sun_o.rotation_euler = (Vector((0.0, 12.0, 20.0)) - sun_o.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(sun_o)

        fill_d = bpy.data.lights.new("Studio_SkyFill", type="SUN")
        fill_d.energy = 1.4
        fill_d.angle = math.radians(15.0)
        fill_d.color = (0.82, 0.91, 1.00)
        fill_o = bpy.data.objects.new("Studio_SkyFill", fill_d)
        fill_o.location = Vector((30.0, -20.0, 35.0))
        fill_o.rotation_euler = (Vector((0.0, 12.0, 20.0)) - fill_o.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(fill_o)
    else:
        s = light_scale

        def add_area(name, loc, target, energy, sx, sy, rgb=(1.0, 1.0, 1.0)):
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy * (s * s)
            ld.shape = "RECTANGLE"
            ld.size = sx * s
            ld.size_y = sy * s
            ld.color = rgb
            lo = bpy.data.objects.new(name, ld)
            lo.location = Vector(loc) * s
            lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
            col_st.objects.link(lo)
            return lo

        add_area("Studio_Overhead",   ( 0.0,  0.0, 6.8), tgt, 460, 6.0, 9.0, (0.98, 0.99, 1.00))
        add_area("Studio_KeyFrontL",  (-6.5,  6.2, 4.2), tgt, 640, 4.8, 3.8, (1.00, 0.97, 0.93))
        add_area("Studio_FillFrontR", ( 6.5,  5.5, 3.6), tgt, 380, 4.4, 3.4, (0.90, 0.95, 1.00))
        add_area("Studio_RimRear",    ( 5.8, -6.5, 4.2), tgt, 520, 4.6, 3.6, (0.96, 0.98, 1.00))
        add_area("Studio_FillRearL",  (-5.8, -5.8, 3.4), tgt, 340, 4.2, 3.4, (0.94, 0.97, 1.00))

    cd = bpy.data.cameras.new("Studio_Hero_Cam")
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = clip_end
    cam = bpy.data.objects.new("Studio_Hero_Cam", cd)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl_obj


def save_blend(blend_filename):
    """Pack all textures and save the .blend file."""
    blend_path = os.path.join(BASE_DIR, blend_filename)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] Blend: {blend_path} ({os.path.getsize(blend_path) / 1024.0:.1f} KB)")
    return blend_path
