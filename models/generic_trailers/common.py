# SPDX-License-Identifier: AGPL-3.0-only
"""
Shared geometry primitives, PBR material library, procedural packed textures,
commercial trailer wheels, lighting clusters, world-space BVH floating-part auditor,
GLB exporter, and EEVEE studio setup for the German trailers pack (`generic_trailers`).

Strict coordinate convention across all 3 trailers:
  +Y = forward   (glTF -Z = forward)
  -X = left      (glTF -X = left)
  +X = right     (glTF +X = right)
  +Z = up        (glTF +Y = up)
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


def srgb_to_linear(c):
    """Convert a single sRGB channel [0, 1] to linear light space."""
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
    """Start from a completely empty Blender scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l, do_unlink=True)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c, do_unlink=True)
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
# Pure-NumPy SDF Vector Typography & Procedural Textures
# ---------------------------------------------------------------------------

# Clean geometric stroke definitions in normalized glyph box [0..1] x [0..1]
# where (0, 0) is top-left and (1, 1) is bottom-right.
_GLYPH_STROKES = {
    "D": [((0.12, 0.08), (0.12, 0.92)), ((0.12, 0.08), (0.56, 0.08)),
          ((0.56, 0.08), (0.82, 0.22)), ((0.82, 0.22), (0.88, 0.50)),
          ((0.88, 0.50), (0.82, 0.78)), ((0.82, 0.78), (0.56, 0.92)),
          ((0.56, 0.92), (0.12, 0.92))],
    "K": [((0.14, 0.08), (0.14, 0.92)), ((0.86, 0.08), (0.16, 0.54)),
          ((0.36, 0.42), (0.88, 0.92))],
    "S": [((0.82, 0.22), (0.64, 0.08)), ((0.64, 0.08), (0.34, 0.08)),
          ((0.34, 0.08), (0.16, 0.22)), ((0.16, 0.22), (0.18, 0.38)),
          ((0.18, 0.38), (0.42, 0.48)), ((0.42, 0.48), (0.72, 0.55)),
          ((0.72, 0.55), (0.86, 0.70)), ((0.86, 0.70), (0.78, 0.86)),
          ((0.78, 0.86), (0.52, 0.92)), ((0.52, 0.92), (0.26, 0.90)),
          ((0.26, 0.90), (0.14, 0.78))],
    "r": [((0.20, 0.34), (0.20, 0.92)), ((0.20, 0.52), (0.38, 0.36)),
          ((0.38, 0.36), (0.64, 0.34)), ((0.64, 0.34), (0.78, 0.40))],
    "i": [((0.50, 0.36), (0.50, 0.92)), ((0.50, 0.11), (0.50, 0.16))],
    "v": [((0.14, 0.35), (0.50, 0.92)), ((0.50, 0.92), (0.86, 0.35))],
    "e": [((0.16, 0.62), (0.84, 0.62)), ((0.84, 0.62), (0.82, 0.46)),
          ((0.82, 0.46), (0.66, 0.34)), ((0.66, 0.34), (0.36, 0.34)),
          ((0.36, 0.34), (0.18, 0.48)), ((0.18, 0.48), (0.16, 0.74)),
          ((0.16, 0.74), (0.34, 0.91)), ((0.34, 0.91), (0.66, 0.91)),
          ((0.66, 0.91), (0.82, 0.82))],
    "m": [((0.10, 0.34), (0.10, 0.92)), ((0.10, 0.48), (0.24, 0.35)),
          ((0.24, 0.35), (0.42, 0.35)), ((0.42, 0.35), (0.50, 0.48)),
          ((0.50, 0.48), (0.50, 0.92)), ((0.50, 0.48), (0.64, 0.35)),
          ((0.64, 0.35), (0.82, 0.35)), ((0.82, 0.35), (0.90, 0.48)),
          ((0.90, 0.48), (0.90, 0.92))],
    "o": [((0.50, 0.34), (0.76, 0.42)), ((0.76, 0.42), (0.86, 0.63)),
          ((0.86, 0.63), (0.76, 0.84)), ((0.76, 0.84), (0.50, 0.92)),
          ((0.50, 0.92), (0.24, 0.84)), ((0.24, 0.84), (0.14, 0.63)),
          ((0.14, 0.63), (0.24, 0.42)), ((0.24, 0.42), (0.50, 0.34))],
    "g": [((0.82, 0.34), (0.82, 0.96)), ((0.82, 0.96), (0.64, 1.08)),
          ((0.64, 1.08), (0.34, 1.08)), ((0.34, 1.08), (0.20, 1.00)),
          ((0.82, 0.50), (0.66, 0.35)), ((0.66, 0.35), (0.36, 0.35)),
          ((0.36, 0.35), (0.18, 0.52)), ((0.18, 0.52), (0.18, 0.74)),
          ((0.18, 0.74), (0.36, 0.89)), ((0.36, 0.89), (0.66, 0.89)),
          ((0.66, 0.89), (0.82, 0.76))],
    ".": [((0.46, 0.85), (0.54, 0.85)), ((0.50, 0.81), (0.50, 0.89))],
    "0": [((0.50, 0.08), (0.76, 0.18)), ((0.76, 0.18), (0.84, 0.50)),
          ((0.84, 0.50), (0.76, 0.82)), ((0.76, 0.82), (0.50, 0.92)),
          ((0.50, 0.92), (0.24, 0.82)), ((0.24, 0.82), (0.16, 0.50)),
          ((0.16, 0.50), (0.24, 0.18)), ((0.24, 0.18), (0.50, 0.08))],
    "1": [((0.26, 0.24), (0.54, 0.08)), ((0.54, 0.08), (0.54, 0.92)),
          ((0.26, 0.92), (0.80, 0.92))],
    "3": [((0.18, 0.18), (0.44, 0.08)), ((0.44, 0.08), (0.74, 0.14)),
          ((0.74, 0.14), (0.82, 0.32)), ((0.82, 0.32), (0.66, 0.48)),
          ((0.66, 0.48), (0.40, 0.48)), ((0.66, 0.48), (0.84, 0.64)),
          ((0.84, 0.64), (0.76, 0.84)), ((0.76, 0.84), (0.48, 0.92)),
          ((0.48, 0.92), (0.20, 0.84))],
    "4": [((0.68, 0.92), (0.68, 0.08)), ((0.68, 0.08), (0.14, 0.66)),
          ((0.14, 0.66), (0.86, 0.66))],
    "6": [((0.76, 0.16), (0.52, 0.08)), ((0.52, 0.08), (0.26, 0.22)),
          ((0.26, 0.22), (0.16, 0.54)), ((0.16, 0.54), (0.22, 0.82)),
          ((0.22, 0.82), (0.50, 0.92)), ((0.50, 0.92), (0.78, 0.82)),
          ((0.78, 0.82), (0.84, 0.62)), ((0.84, 0.62), (0.70, 0.46)),
          ((0.70, 0.46), (0.42, 0.46)), ((0.42, 0.46), (0.18, 0.58))],
    "8": [((0.50, 0.08), (0.76, 0.18)), ((0.76, 0.18), (0.76, 0.38)),
          ((0.76, 0.38), (0.50, 0.48)), ((0.50, 0.48), (0.24, 0.38)),
          ((0.24, 0.38), (0.24, 0.18)), ((0.24, 0.18), (0.50, 0.08)),
          ((0.50, 0.48), (0.82, 0.60)), ((0.82, 0.60), (0.82, 0.80)),
          ((0.82, 0.80), (0.50, 0.92)), ((0.50, 0.92), (0.18, 0.80)),
          ((0.18, 0.80), (0.18, 0.60)), ((0.18, 0.60), (0.50, 0.48))],
    " ": [],
}

_GLYPH_ADVANCE = {
    "i": 0.45,
    ".": 0.42,
    "r": 0.72,
    "m": 1.12,
    "1": 0.76,
    " ": 0.52,
}


def _draw_sdf_segment(rgba, x0, y0, x1, y1, radius, color_rgb):
    """Draw an antialiased rounded capsule segment onto an RGBA uint8 image."""
    h, w, _ = rgba.shape
    pad = int(math.ceil(radius + 2.5))
    ix0 = max(0, int(math.floor(min(x0, x1))) - pad)
    ix1 = min(w, int(math.ceil(max(x0, x1))) + pad + 1)
    iy0 = max(0, int(math.floor(min(y0, y1))) - pad)
    iy1 = min(h, int(math.ceil(max(y0, y1))) + pad + 1)
    if ix0 >= ix1 or iy0 >= iy1:
        return

    yy, xx = np.mgrid[iy0:iy1, ix0:ix1].astype(np.float32)
    dx = x1 - x0
    dy = y1 - y0
    denom = dx * dx + dy * dy
    if denom < 1e-6:
        dist = np.sqrt((xx - x0) ** 2 + (yy - y0) ** 2)
    else:
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / denom, 0.0, 1.0)
        px = x0 + t * dx
        py = y0 + t * dy
        dist = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)

    alpha = np.clip(radius + 0.75 - dist, 0.0, 1.5) / 1.5
    patch = rgba[iy0:iy1, ix0:ix1, 0:3].astype(np.float32)
    col = np.array(color_rgb, dtype=np.float32)
    out = patch * (1.0 - alpha[:, :, None]) + col[None, None, :] * alpha[:, :, None]
    rgba[iy0:iy1, ix0:ix1, 0:3] = np.clip(out, 0, 255).astype(np.uint8)


def _draw_text_centered(rgba, text, cx, cy, char_h, stroke_r, color_rgb, tracking=0.14, max_width=None):
    """Render crisp vector-stroke typography centered at (cx, cy), auto-fitting max_width if given."""
    char_w = char_h * 0.68
    advances = [_GLYPH_ADVANCE.get(ch, 0.92) * char_w for ch in text]
    total_w = sum(advances) + max(0, len(text) - 1) * (char_w * tracking)
    if max_width is not None and total_w > max_width:
        scale = max_width / total_w
        char_h *= scale
        char_w *= scale
        stroke_r = max(1.6, stroke_r * scale)
        advances = [a * scale for a in advances]
        total_w = max_width
    cur_x = cx - total_w * 0.5
    top_y = cy - char_h * 0.5
    for ch, adv in zip(text, advances):
        strokes = _GLYPH_STROKES.get(ch, [])
        gw = adv
        for (ax, ay), (bx, by) in strokes:
            _draw_sdf_segment(
                rgba,
                cur_x + ax * gw, top_y + ay * char_h,
                cur_x + bx * gw, top_y + by * char_h,
                stroke_r, color_rgb
            )
        cur_x += adv + char_w * tracking
    return total_w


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


def ensure_phenolic_floor_texture(name="tex_phenolic_floor", width=512, height=512):
    """Generate authentic dark-brown German Siebdruckplatte anti-slip phenolic plywood texture."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    u = xx / width
    v = yy / height
    # Subtle wood veneer grain + anti-slip diamond wire-mesh hex imprint
    grain = 0.5 + 0.25 * np.sin((u * 18.0 + 0.3 * np.sin(v * 7.0)) * math.pi * 2.0)
    mesh_a = np.abs(np.sin((xx + yy) * (math.pi / 12.0)))
    mesh_b = np.abs(np.sin((xx - yy) * (math.pi / 12.0)))
    grid = np.clip((mesh_a * mesh_b) ** 0.45, 0.0, 1.0)
    tone = 0.70 * grid + 0.30 * grain

    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(64 + tone * 34, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(44 + tone * 26, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(34 + tone * 20, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    # Panel butt joint seams
    for row in (0, 256):
        rgba[row:row + 3, :, 0:3] = (rgba[row:row + 3, :, 0:3] * 0.45).astype(np.uint8)
    return _create_packed_image(name, width, height, rgba)


def ensure_hardwood_deck_texture(name="tex_hardwood_deck", width=512, height=512):
    """Generate heavy commercial truck trailer hardwood plank deck with omega steel strips."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    u = xx / width
    v = yy / height
    plank_idx = (xx // 64).astype(np.int32)
    plank_shift = (plank_idx * 0.37) % 1.0
    grain = (
        0.50
        + 0.22 * np.sin(((u * 32.0) + 0.4 * np.sin((v + plank_shift) * 8.0)) * math.pi * 2.0)
        + 0.14 * np.sin(((u * 80.0) + 0.2 * np.cos(v * 14.0)) * math.pi * 2.0)
    )
    grain = np.clip(grain, 0.0, 1.0)
    plank_var = 0.92 + 0.14 * ((plank_idx * 37 % 7) / 6.0)
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip((144 + grain * 48) * plank_var, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip((102 + grain * 38) * plank_var, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip((62 + grain * 24) * plank_var, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    # Galvanized omega steel rail strips between every second plank + dark plank joints
    for col in range(0, width, 64):
        if (col // 64) % 2 == 0:
            rgba[:, col:col + 5, 0:3] = [138, 144, 150]
            rgba[:, col:col + 1, 0:3] = [52, 46, 40]
            rgba[:, col + 4:col + 5, 0:3] = [52, 46, 40]
        else:
            rgba[:, col:col + 2, 0:3] = [56, 42, 30]
    return _create_packed_image(name, width, height, rgba)


def ensure_ece_r70_texture(name="tex_ece_r70_trailer", width=512, height=192):
    """Generate authentic European ECE R70 heavy trailer marker board (yellow center, red retroreflective border)."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 3] = 255
    # Outer retroreflective signal red border (#D41616)
    rgba[:, :, 0:3] = [212, 22, 22]
    # Subtle silver aluminum rim hairline
    rgba[0:4, :, 0:3] = [195, 200, 205]
    rgba[-4:, :, 0:3] = [195, 200, 205]
    rgba[:, 0:4, 0:3] = [195, 200, 205]
    rgba[:, -4:, 0:3] = [195, 200, 205]
    # Fluorescent yellow inner panel (#F6D418) per ECE R70 Class 2/4 trailer plate
    bw = 34
    rgba[bw:-bw, bw:-bw, 0:3] = [246, 212, 24]
    # Micro-prismatic retroreflective subtle diamond pattern
    yy, xx = np.mgrid[0:height, 0:width]
    prism = (((xx + yy) % 10 < 2) | ((xx - yy) % 10 < 2)).astype(np.float32) * 0.05
    rgba[:, :, 0:3] = np.clip(rgba[:, :, 0:3].astype(np.float32) * (1.0 - prism[:, :, None]), 0, 255).astype(np.uint8)
    return _create_packed_image(name, width, height, rgba)


def ensure_license_plate_texture(name, code_text, width=512, height=112):
    """Generate authentic German Euro-band license plate (e.g. 'K DS 140')."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0:3] = [238, 240, 242]
    rgba[:, :, 3] = 255
    # Black outer border
    b = 5
    rgba[0:b, :, 0:3] = [22, 24, 28]
    rgba[-b:, :, 0:3] = [22, 24, 28]
    rgba[:, 0:b, 0:3] = [22, 24, 28]
    rgba[:, -b:, 0:3] = [22, 24, 28]
    # EU blue band on left (#0E4496)
    eu_w = 54
    rgba[b:-b, b:eu_w, 0:3] = [14, 68, 150]
    # Yellow EU star ring
    cx_s, cy_s, rad = 30.0, 38.0, 14.0
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        _draw_sdf_segment(rgba, cx_s + rad * math.cos(a), cy_s + rad * math.sin(a),
                          cx_s + rad * math.cos(a), cy_s + rad * math.sin(a), 1.8, (245, 212, 32))
    # White 'D' at bottom of blue band
    _draw_text_centered(rgba, "D", 30.0, 82.0, 26.0, 2.6, (242, 245, 248))
    # Small TÜV & state seal circles after first letter
    for sy, scol in ((36.0, (215, 165, 32)), (74.0, (185, 36, 36))):
        _draw_sdf_segment(rgba, 132.0, sy, 132.0, sy, 11.0, scol)
        _draw_sdf_segment(rgba, 132.0, sy, 132.0, sy, 6.0, (236, 238, 240))
    # Main German DIN registration characters
    _draw_text_centered(rgba, code_text, 286.0, 56.0, 68.0, 5.2, (20, 22, 26), tracking=0.18)
    return _create_packed_image(name, width, height, rgba)


def ensure_drivesim_livery_texture(name, style="drawbar", width=1024, height=320):
    """Generate clean modern white/blue DriveSim.org commercial fleet side stripe & typography."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 3] = 255
    # Exact alpine fleet white matching Paint (#EEF1F5)
    rgba[:, :, 0:3] = [238, 241, 245]

    blue_deep = (18, 72, 142)
    blue_mid = (36, 118, 206)
    slate = (68, 78, 90)
    white = (244, 246, 249)

    if style == "drawbar":
        # Clean horizontal navy/blue lower fleet stripe + crisp DriveSim.org branding
        rgba[214:276, :, 0:3] = blue_deep
        rgba[200:212, :, 0:3] = blue_mid
        rgba[278:286, :, 0:3] = slate
        # Subtle forward diagonal accent slash
        yy, xx = np.mgrid[0:height, 0:width]
        diag = (xx > 740) & (xx < 835) & ((xx - 740) + (yy - 200) * 0.85 > 35) & ((xx - 740) + (yy - 200) * 0.85 < 88) & (yy >= 200) & (yy <= 276)
        rgba[diag, 0:3] = white
        _draw_text_centered(
            rgba, "DriveSim.org", width * 0.50, 122.0, 86.0, 6.4, blue_deep,
            tracking=0.14, max_width=width * 0.80
        )
        rgba[178:185, 160:864, 0:3] = blue_mid
    elif style == "semi":
        # Subtle clean modern European Profi Liner curtainsider fleet livery
        for x in range(64, width, 96):
            rgba[:, x:x + 2, 0:3] = [224, 228, 234]
        rgba[228:266, 36:-36, 0:3] = blue_deep
        rgba[216:225, 36:-36, 0:3] = blue_mid
        # Crisp clean DriveSim.org logotype shifted slightly right of geometric chevron emblem
        tw = _draw_text_centered(
            rgba, "DriveSim.org", width * 0.55, 134.0, 88.0, 6.6, blue_deep,
            tracking=0.15, max_width=width * 0.66
        )
        # Geometric double-chevron emblem cleanly to the left of the text with generous gap
        em_x = int(width * 0.55 - tw * 0.5 - 88)
        for dx_off, col in ((0, blue_mid), (28, blue_deep)):
            _draw_sdf_segment(rgba, em_x + dx_off, 94, em_x + 38 + dx_off, 134, 7.8, col)
            _draw_sdf_segment(rgba, em_x + 38 + dx_off, 134, em_x + dx_off, 174, 7.8, col)
    else:
        # Compact header / side badge banner (auto-fitted cleanly inside margins!)
        rgba[0:12, :, 0:3] = blue_deep
        rgba[-12:, :, 0:3] = blue_mid
        _draw_text_centered(
            rgba, "DriveSim.org", width * 0.50, height * 0.50, height * 0.44, 4.6, blue_deep,
            tracking=0.14, max_width=width * 0.82
        )

    return _create_packed_image(name, width, height, rgba)


def ensure_speed_disc_texture(name="tex_speed_80", speed_text="80", width=192, height=192):
    """Generate German circular white-and-black 80 km/h trailer speed sign disc."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0:3] = [242, 244, 246]
    rgba[:, :, 3] = 255
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    r = np.sqrt((xx - width * 0.5) ** 2 + (yy - height * 0.5) ** 2)
    ring = (r >= width * 0.41) & (r <= width * 0.48)
    rgba[ring, 0:3] = [22, 24, 28]
    _draw_text_centered(rgba, speed_text, width * 0.5, height * 0.5, height * 0.48, 6.2, (20, 22, 26), tracking=0.10)
    return _create_packed_image(name, width, height, rgba)


# ---------------------------------------------------------------------------
# PBR Material Library (ExpVehicleRig Compatible!)
# ---------------------------------------------------------------------------

def get_material(name):
    """Return a cached or newly created PBR material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    defs = {
        # Primary recolorable body paint (matches VehicleStream::isVehicleRecolorMaterial)
        "Paint": dict(
            base_color=hex_to_linear("#EEF1F5"), metallic=0.04, roughness=0.24,
            coat=0.65, coat_rough=0.07
        ),
        # Live emissive lamps (matched automatically by ExpVehicleRig::setLamps)
        "TailLight": dict(
            base_color=hex_to_linear("#B81212"), metallic=0.0, roughness=0.08,
            coat=0.9, coat_rough=0.03,
            emission=hex_to_linear("#D61818"), emission_strength=0.75
        ),
        "BrakeLight": dict(
            base_color=hex_to_linear("#DC1612"), metallic=0.0, roughness=0.08,
            coat=0.9, coat_rough=0.03,
            emission=hex_to_linear("#EE2218"), emission_strength=1.15
        ),
        "Blinker_L": dict(
            base_color=hex_to_linear("#E88208"), metallic=0.0, roughness=0.10,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#F28E0A"), emission_strength=0.55
        ),
        "Blinker_R": dict(
            base_color=hex_to_linear("#E88208"), metallic=0.0, roughness=0.10,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#F28E0A"), emission_strength=0.55
        ),
        "ReverseLight": dict(
            base_color=hex_to_linear("#EAEEF2"), metallic=0.0, roughness=0.08,
            coat=0.9, coat_rough=0.03,
            emission=hex_to_linear("#F8FAFC"), emission_strength=0.35
        ),
        # Non-recolorable metals, chassis, plastics, rubbers
        "ChassisSteel": dict(
            base_color=hex_to_linear("#2B3036"), metallic=0.52, roughness=0.40,
            coat=0.18, coat_rough=0.16
        ),
        "ChassisRedOxide": dict(
            base_color=hex_to_linear("#7E241C"), metallic=0.25, roughness=0.42
        ),
        "GalvanizedSteel": dict(
            base_color=hex_to_linear("#ACB3BC"), metallic=0.84, roughness=0.34
        ),
        "AluminumExtrusion": dict(
            base_color=hex_to_linear("#CBD1D8"), metallic=0.88, roughness=0.24,
            coat=0.22, coat_rough=0.10
        ),
        "StainlessSteel": dict(
            base_color=hex_to_linear("#DCE1E7"), metallic=0.96, roughness=0.15,
            coat=0.20, coat_rough=0.05
        ),
        "ForgedSteel": dict(
            base_color=hex_to_linear("#3E444B"), metallic=0.88, roughness=0.32
        ),
        "RimSilver": dict(
            base_color=hex_to_linear("#B8BFC7"), metallic=0.78, roughness=0.26,
            coat=0.32, coat_rough=0.09
        ),
        "TireRubber": dict(
            base_color=hex_to_linear("#1A1C1F"), metallic=0.0, roughness=0.78
        ),
        "RubberBumper": dict(
            base_color=hex_to_linear("#17191C"), metallic=0.0, roughness=0.68
        ),
        "BlackPlastic": dict(
            base_color=hex_to_linear("#202327"), metallic=0.02, roughness=0.46
        ),
        "AirHoseRed": dict(
            base_color=hex_to_linear("#CC201C"), metallic=0.02, roughness=0.34,
            coat=0.25, coat_rough=0.12
        ),
        "AirHoseYellow": dict(
            base_color=hex_to_linear("#E8AA14"), metallic=0.02, roughness=0.34,
            coat=0.25, coat_rough=0.12
        ),
        "CableBlack": dict(
            base_color=hex_to_linear("#16181B"), metallic=0.04, roughness=0.48
        ),
        "MarkerAmber": dict(
            base_color=hex_to_linear("#F28A0A"), metallic=0.0, roughness=0.12,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#F59010"), emission_strength=0.60
        ),
        "MarkerWhite": dict(
            base_color=hex_to_linear("#F2F5F8"), metallic=0.0, roughness=0.10,
            coat=0.9, coat_rough=0.04,
            emission=hex_to_linear("#F8FAFF"), emission_strength=0.55
        ),
        "ReflectorRed": dict(
            base_color=hex_to_linear("#D61414"), metallic=0.08, roughness=0.12,
            coat=1.0, coat_rough=0.03,
            emission=hex_to_linear("#B81010"), emission_strength=0.22
        ),
        "ReflectorWhite": dict(
            base_color=hex_to_linear("#F4F6F9"), metallic=0.12, roughness=0.10,
            coat=1.0, coat_rough=0.02,
            emission=hex_to_linear("#E4E8EE"), emission_strength=0.25
        ),
        "ContourYellow": dict(
            base_color=hex_to_linear("#F2CA16"), metallic=0.15, roughness=0.16,
            coat=0.85, coat_rough=0.05,
            emission=hex_to_linear("#E8BE10"), emission_strength=0.14
        ),
        "ContourWhite": dict(
            base_color=hex_to_linear("#F0F3F6"), metallic=0.15, roughness=0.16,
            coat=0.85, coat_rough=0.05,
            emission=hex_to_linear("#DCE2E8"), emission_strength=0.12
        ),
        "FleetBlue": dict(
            base_color=hex_to_linear("#1554A0"), metallic=0.06, roughness=0.24,
            coat=0.60, coat_rough=0.08
        ),
        "InteriorWall": dict(
            base_color=hex_to_linear("#E4E7EA"), metallic=0.02, roughness=0.54
        ),
        "RoofTranslucent": dict(
            base_color=hex_to_linear("#E8EEF2"), metallic=0.0, roughness=0.22,
            ior=1.48, alpha=0.82, coat=0.35, coat_rough=0.08
        ),
        # Textured materials (packed PNGs for clean GLB export)
        "PhenolicWoodFloor": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.64,
            image_fn=lambda: ensure_phenolic_floor_texture("tex_phenolic_floor")
        ),
        "HardwoodDeck": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.62,
            image_fn=lambda: ensure_hardwood_deck_texture("tex_hardwood_deck")
        ),
        "ECE_R70_Plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.08, roughness=0.20,
            coat=0.70, coat_rough=0.06,
            image_fn=lambda: ensure_ece_r70_texture("tex_ece_r70_trailer")
        ),
        "LicensePlate_Car": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.26,
            coat=0.45, coat_rough=0.08,
            image_fn=lambda: ensure_license_plate_texture("tex_plate_car", "K DS 140")
        ),
        "LicensePlate_Drawbar": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.26,
            coat=0.45, coat_rough=0.08,
            image_fn=lambda: ensure_license_plate_texture("tex_plate_drawbar", "K DS 600")
        ),
        "LicensePlate_Semi": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.12, roughness=0.26,
            coat=0.45, coat_rough=0.08,
            image_fn=lambda: ensure_license_plate_texture("tex_plate_semi", "K DS 136")
        ),
        "Livery_DrawbarSide": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.24,
            coat=0.65, coat_rough=0.07,
            image_fn=lambda: ensure_drivesim_livery_texture("tex_livery_drawbar", style="drawbar")
        ),
        "Livery_SemiSide": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.24,
            coat=0.65, coat_rough=0.07,
            image_fn=lambda: ensure_drivesim_livery_texture("tex_livery_semi", style="semi")
        ),
        "Livery_Banner": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.24,
            coat=0.65, coat_rough=0.07,
            image_fn=lambda: ensure_drivesim_livery_texture("tex_livery_banner", style="banner", width=512, height=160)
        ),
        "SpeedDisc_80": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.05, roughness=0.24,
            coat=0.55, coat_rough=0.08,
            image_fn=lambda: ensure_speed_disc_texture("tex_speed_80", "80")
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
        tex_node.extension = "REPEAT" if ("Floor" in name or "Deck" in name) else "EXTEND"
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False

    return mat


# ---------------------------------------------------------------------------
# Core Mesh & UV Primitives
# ---------------------------------------------------------------------------

def set_smooth(mesh, smooth=True):
    """Set per-polygon smooth shading cleanly in Blender 5.3."""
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
    """Assign clean tri-planar box UVs."""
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


def create_mesh_object(name, bm, mat_name="ChassisSteel", col=None, parent=None,
                       smooth=True, edge_split_deg=35.0, location=(0.0, 0.0, 0.0),
                       rotation=(0.0, 0.0, 0.0)):
    """Finalize a BMesh into a Blender mesh object with consistent outward normals."""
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
    return obj


def make_box(name, size=(1.0, 1.0, 1.0), location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
             bevel=0.0, bevel_segs=2, mat_name="ChassisSteel", col=None, parent=None,
             box_uv_scale=0.0):
    """Create a beveled box primitive."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs,
                        affect="EDGES", clamp_overlap=True)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def make_cylinder(name, radius=0.05, depth=0.1, segments=24, axis="Z",
                  location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                  cap_ends=True, bevel=0.0, mat_name="ForgedSteel",
                  col=None, parent=None, r_top=None):
    """Create a cylinder or frustum aligned along axis X, Y, or Z."""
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


def make_hollow_cylinder(name, r_outer=0.05, r_inner=0.035, depth=0.1, segments=28,
                         axis="Z", location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                         mat_name="ForgedSteel", col=None, parent=None):
    """Create a thick-walled hollow cylinder / sleeve / towing eye."""
    bm = bmesh.new()
    h = depth * 0.5
    ro_b, ro_t, ri_b, ri_t = [], [], [], []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        ro_b.append(bm.verts.new((r_outer * ca, r_outer * sa, -h)))
        ro_t.append(bm.verts.new((r_outer * ca, r_outer * sa, h)))
        ri_b.append(bm.verts.new((r_inner * ca, r_inner * sa, -h)))
        ri_t.append(bm.verts.new((r_inner * ca, r_inner * sa, h)))
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((ro_b[k], ro_b[k2], ro_t[k2], ro_t[k]))
        bm.faces.new((ri_t[k], ri_t[k2], ri_b[k2], ri_b[k]))
        bm.faces.new((ro_t[k], ro_t[k2], ri_t[k2], ri_t[k]))
        bm.faces.new((ri_b[k], ri_b[k2], ro_b[k2], ro_b[k]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_rod(name, p1, p2, radius=0.02, segments=14, mat_name="ForgedSteel",
             col=None, parent=None, bevel=0.0):
    """Create a cylinder spanning strictly from 3D point p1 to p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_cylinder(name, radius=radius, depth=length, segments=segments, axis="Z",
                         location=mid, rotation=rot, bevel=bevel, mat_name=mat_name,
                         col=col, parent=parent)


def make_beam(name, p1, p2, width=0.05, height=0.05, bevel=0.004,
              mat_name="ChassisSteel", col=None, parent=None):
    """Create a rectangular beam spanning strictly from 3D point p1 to p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_box(name, size=(width, height, length), location=mid, rotation=rot,
                    bevel=bevel, mat_name=mat_name, col=col, parent=parent)


def make_extruded_polygon_2d(name, pts_2d, depth=0.1, axis="X", bevel=0.0,
                             location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                             mat_name="ChassisSteel", col=None, parent=None,
                             box_uv_scale=0.0):
    """Extrude a 2D polygon centered across [-depth/2, +depth/2] along X, Y, or Z."""
    bm = bmesh.new()
    h = depth * 0.5
    v_bot, v_top = [], []
    for (u, v) in pts_2d:
        if axis == "Z":
            v_bot.append(bm.verts.new((u, v, -h)))
            v_top.append(bm.verts.new((u, v, h)))
        elif axis == "X":
            v_bot.append(bm.verts.new((-h, u, v)))
            v_top.append(bm.verts.new((h, u, v)))
        else:
            v_bot.append(bm.verts.new((u, -h, v)))
            v_top.append(bm.verts.new((u, h, v)))
    n = len(pts_2d)
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((v_bot[k], v_bot[k2], v_top[k2], v_top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2,
                        affect="EDGES", clamp_overlap=True)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def catmull_rom(pts, t):
    """Evaluate a Catmull-Rom spline at t in [0, 1]."""
    n = len(pts)
    if n == 1:
        return Vector(pts[0])
    t = max(0.0, min(1.0, t))
    seg = t * (n - 1)
    i = min(int(seg), n - 2)
    u = seg - i
    p0 = Vector(pts[max(i - 1, 0)])
    p1 = Vector(pts[i])
    p2 = Vector(pts[i + 1])
    p3 = Vector(pts[min(i + 2, n - 1)])
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


def make_tube_along_points(name, points, radius=0.012, segments=10, samples=28,
                           closed=False, cap_ends=True, mat_name="CableBlack",
                           col=None, parent=None, use_spline=True):
    """Sweep a circular cross-section tube along a 3D polyline or Catmull-Rom curve."""
    if use_spline and len(points) > 2:
        pts = [catmull_rom(points, i / max(1, samples - 1)) for i in range(samples)]
    else:
        pts = [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_n = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0.0, 1.0, 0.0))
        if abs(tang.dot(prev_n)) > 0.94:
            prev_n = Vector((1.0, 0.0, 0.0))
        bn = tang.cross(prev_n).normalized()
        nm = bn.cross(tang).normalized()
        prev_n = nm
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            pt = p + (nm * math.cos(a) + bn * math.sin(a)) * radius
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n_pts - 1):
        r1, r2 = rings[i], rings[i + 1]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    if closed and n_pts > 2:
        r1, r2 = rings[-1], rings[0]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    elif cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=45.0)


def make_coil_hose(name, ctrl_pts, coil_radius=0.028, tube_radius=0.008, turns=12,
                   samples_per_turn=10, mat_name="AirHoseRed", col=None, parent=None):
    """Build a coiled pneumatic air hose or spiral electrical cable sweeping along ctrl_pts."""
    total_samples = max(24, turns * samples_per_turn)
    center_pts = [catmull_rom(ctrl_pts, i / (total_samples - 1)) for i in range(total_samples)]
    helical_pts = []
    prev_n = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(center_pts):
        t = i / (total_samples - 1)
        if i == 0:
            tang = (center_pts[1] - center_pts[0]).normalized()
        elif i == total_samples - 1:
            tang = (center_pts[-1] - center_pts[-2]).normalized()
        else:
            tang = (center_pts[i + 1] - center_pts[i - 1]).normalized()
        if abs(tang.dot(prev_n)) > 0.94:
            prev_n = Vector((1.0, 0.0, 0.0))
        bn = tang.cross(prev_n).normalized()
        nm = bn.cross(tang).normalized()
        prev_n = nm
        # Smoothly taper coil radius at start and end so terminations dock cleanly
        env = min(1.0, min(t * 9.0, (1.0 - t) * 9.0))
        ang = 2.0 * math.pi * turns * t
        offset = (nm * math.cos(ang) + bn * math.sin(ang)) * (coil_radius * env)
        helical_pts.append(p + offset)
    return make_tube_along_points(
        name, helical_pts, radius=tube_radius, segments=8,
        use_spline=False, mat_name=mat_name, col=col, parent=parent
    )


def make_decal_plate(name, width, height, thickness=0.006, facing="-Y",
                     location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                     mat_name="ECE_R70_Plate", col=None, parent=None,
                     u_scale=1.0, v_scale=1.0):
    """Create a flat textured plate with verified left-to-right outward UVs."""
    bm = bmesh.new()
    if facing in ("+Y", "-Y"):
        size = (width, thickness, height)
        axis = "Y"
        flip_x = (facing == "+Y")
    elif facing in ("+X", "-X"):
        size = (thickness, width, height)
        axis = "X"
        flip_x = (facing == "-X")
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


# ---------------------------------------------------------------------------
# Commercial & Passenger Trailer Components
# ---------------------------------------------------------------------------

def _build_single_tire_bmesh(tire_r, tire_w, rim_r, x_center=0.0, segs_c=36, tread_blocks=32):
    """Construct a radial trailer tire + circumferential tread ribs & shoulder lugs in BMesh."""
    bm = bmesh.new()
    hw = tire_w * 0.5
    # Tire carcass profile: outermost tread sits cleanly at exact tire_r
    prof = [
        (-hw * 0.80, rim_r * 0.96),
        (-hw * 0.98, rim_r + (tire_r - rim_r) * 0.36),
        (-hw * 1.00, rim_r + (tire_r - rim_r) * 0.72),
        (-hw * 0.88, tire_r - 0.007),
        (-hw * 0.45, tire_r - 0.005),
        (0.0,        tire_r - 0.004),
        (hw * 0.45,  tire_r - 0.005),
        (hw * 0.88,  tire_r - 0.007),
        (hw * 1.00,  rim_r + (tire_r - rim_r) * 0.72),
        (hw * 0.98,  rim_r + (tire_r - rim_r) * 0.36),
        (hw * 0.80,  rim_r * 0.96),
    ]
    rings = []
    for k in range(segs_c):
        a = 2.0 * math.pi * k / segs_c
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for px, pr in prof:
            ring.append(bm.verts.new((x_center + px, pr * ca, pr * sa)))
        rings.append(ring)
    n_p = len(prof)
    for k in range(segs_c):
        k2 = (k + 1) % segs_c
        for j in range(n_p):
            j2 = (j + 1) % n_p
            bm.faces.new((rings[k][j], rings[k2][j], rings[k2][j2], rings[k][j2]))

    # Molded commercial circumferential tread ribs + shoulder sipes (exact max radius == tire_r)
    lug_h = 0.006
    lug_r = tire_r - lug_h * 0.5
    lug_len = (2.0 * math.pi * tire_r / tread_blocks) * 0.72
    rib_specs = [
        (-hw * 0.66, hw * 0.36),
        (-hw * 0.22, hw * 0.32),
        ( hw * 0.22, hw * 0.32),
        ( hw * 0.66, hw * 0.36),
    ]
    for i in range(tread_blocks):
        a = 2.0 * math.pi * i / tread_blocks
        rot_m = Matrix.Rotation(a, 3, "X")
        for x_off, lw in rib_specs:
            res = bmesh.ops.create_cube(bm, size=1.0)
            verts = res["verts"]
            bmesh.ops.scale(bm, vec=Vector((lw, lug_len, lug_h + 0.004)), verts=verts)
            bmesh.ops.rotate(bm, matrix=rot_m, verts=verts)
            center = Vector((x_center + x_off, -math.sin(a) * (lug_r - 0.002), math.cos(a) * (lug_r - 0.002)))
            bmesh.ops.translate(bm, vec=center, verts=verts)
    return bm


def make_trailer_wheel(prefix, tire_r=0.40, tire_w=0.22, rim_r=0.23, dual=False,
                       dual_gap=0.032, lug_count=8, side_sign=1.0,
                       col=None, parent=None, add_brake_drum=True):
    """
    Build a detailed single, dual-twin, or super-single commercial trailer wheel
    centered at local (0, 0, 0) under its Wheel_* pivot.
    Outermost tire radius is strictly `tire_r` so wheel hub at Z = tire_r sits cleanly on Z = 0.0.
    """
    if dual:
        offsets = [-(tire_w * 0.5 + dual_gap * 0.5), +(tire_w * 0.5 + dual_gap * 0.5)]
    else:
        offsets = [0.0]

    for idx, xo in enumerate(offsets):
        tag = f"_{idx}" if dual else ""
        bm_t = _build_single_tire_bmesh(tire_r, tire_w, rim_r, x_center=xo,
                                        segs_c=36, tread_blocks=30)
        create_mesh_object(f"{prefix}_Tire{tag}", bm_t, mat_name="TireRubber",
                           col=col, parent=parent, smooth=True, edge_split_deg=45.0)
        # Rim barrel
        make_hollow_cylinder(
            f"{prefix}_RimBarrel{tag}", r_outer=rim_r * 1.03, r_inner=rim_r * 0.87,
            depth=tire_w * 0.82, segments=28, axis="X",
            location=(xo, 0.0, 0.0), mat_name="RimSilver", col=col, parent=parent
        )

    # Outer rim face disc & deep commercial offset dish
    outer_x = side_sign * (tire_w * 0.5 + dual_gap * 0.5 if dual else tire_w * 0.22)
    dish_x = outer_x - side_sign * (0.04 if dual else 0.02)
    make_cylinder(
        f"{prefix}_RimDisc", radius=rim_r * 0.90, depth=0.032, segments=28, axis="X",
        location=(dish_x, 0.0, 0.0), bevel=0.004, mat_name="RimSilver", col=col, parent=parent
    )
    if dual:
        # Inner wheel steel mounting disc bolted face-to-face onto the hub flange
        inner_x = -side_sign * (tire_w * 0.5 + dual_gap * 0.5)
        make_cylinder(
            f"{prefix}_RimDiscInner", radius=rim_r * 0.90, depth=0.032, segments=28, axis="X",
            location=(inner_x + side_sign * 0.04, 0.0, 0.0), bevel=0.004,
            mat_name="RimSilver", col=col, parent=parent
        )

    # Ventilation holes (dark recessed circular pockets on rim face)
    bm_vent = bmesh.new()
    n_vents = max(5, lug_count)
    for k in range(n_vents):
        a = 2.0 * math.pi * k / n_vents + math.pi / n_vents
        res = bmesh.ops.create_cone(bm_vent, cap_ends=True, cap_tris=False, segments=10,
                                    radius1=rim_r * 0.095, radius2=rim_r * 0.095, depth=0.016)
        verts = res["verts"]
        bmesh.ops.rotate(bm_vent, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=verts)
        bmesh.ops.translate(
            bm_vent,
            vec=Vector((dish_x + side_sign * 0.012, rim_r * 0.72 * math.cos(a), rim_r * 0.72 * math.sin(a))),
            verts=verts
        )
    create_mesh_object(f"{prefix}_RimVents", bm_vent, mat_name="ChassisSteel",
                       col=col, parent=parent, smooth=False, edge_split_deg=None)

    # Inner hub bridge connecting dual rims or single rim to axle spindle
    total_w = (2.0 * tire_w + dual_gap) if dual else tire_w
    make_cylinder(
        f"{prefix}_HubTube", radius=rim_r * 0.42, depth=total_w * 0.86, segments=22, axis="X",
        location=(0.0, 0.0, 0.0), mat_name="ChassisSteel", col=col, parent=parent
    )

    # Outer axle hub grease cap
    cap_x = dish_x + side_sign * 0.048
    make_cylinder(
        f"{prefix}_HubCap", radius=rim_r * 0.30, r_top=rim_r * 0.27, depth=0.082,
        segments=20, axis="X", location=(cap_x, 0.0, 0.0), bevel=0.005,
        mat_name="ChassisSteel", col=col, parent=parent
    )

    # Hex lug nuts ring
    bm_lug = bmesh.new()
    lug_r = 0.012 if rim_r < 0.20 else 0.016
    for k in range(lug_count):
        a = 2.0 * math.pi * k / lug_count
        res = bmesh.ops.create_cone(bm_lug, cap_ends=True, cap_tris=False, segments=6,
                                    radius1=lug_r, radius2=lug_r, depth=0.028)
        verts = res["verts"]
        bmesh.ops.rotate(bm_lug, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=verts)
        bmesh.ops.translate(
            bm_lug,
            vec=Vector((dish_x + side_sign * 0.024, rim_r * 0.50 * math.cos(a), rim_r * 0.50 * math.sin(a))),
            verts=verts
        )
    create_mesh_object(f"{prefix}_LugNuts", bm_lug, mat_name="ForgedSteel",
                       col=col, parent=parent, smooth=False, edge_split_deg=None)

    # Inner brake drum / disc hub for solid connection to axle spindle
    if add_brake_drum:
        drum_x = -side_sign * (total_w * 0.36)
        make_cylinder(
            f"{prefix}_BrakeDrum", radius=rim_r * 0.72, depth=0.11, segments=22, axis="X",
            location=(drum_x, 0.0, 0.0), bevel=0.004, mat_name="ForgedSteel",
            col=col, parent=parent
        )


def make_lamp_cluster(prefix, location, side_sign=-1.0, scale=1.0, col=None, parent=None):
    """
    Build a German commercial multi-chamber rear trailer lamp assembly facing -Y.
    Uses exact ExpVehicleRig material names: TailLight, BrakeLight, Blinker_L/R, ReverseLight.
    """
    loc = Vector(location)
    s = scale
    blinker_mat = "Blinker_L" if side_sign < 0 else "Blinker_R"

    # Rugged black ABS housing box
    w_tot = 0.38 * s
    h_tot = 0.13 * s
    d_tot = 0.068 * s
    make_box(f"{prefix}_Housing", size=(w_tot, d_tot, h_tot),
             location=loc + Vector((0.0, d_tot * 0.35, 0.0)), bevel=0.006 * s,
             mat_name="BlackPlastic", col=col, parent=parent)

    # 4 distinct chambers arranged outer-to-inner:
    # Outer: Blinker (amber) | Next: Brake (bright red) | Next: Tail (ruby red) | Inner: Reverse (white)
    ch_w = (w_tot - 0.036 * s) * 0.25
    ch_h = h_tot - 0.026 * s
    ch_d = 0.018 * s
    # Order left-to-right depending on side so blinker is always outermost
    specs = [
        ("Blinker", blinker_mat),
        ("Brake",   "BrakeLight"),
        ("Tail",    "TailLight"),
        ("Reverse", "ReverseLight"),
    ]
    if side_sign > 0:
        specs = list(reversed(specs))
    start_x = -0.5 * (w_tot - 0.036 * s) + ch_w * 0.5
    for idx, (tag, mname) in enumerate(specs):
        cx = start_x + idx * ch_w
        make_box(f"{prefix}_{tag}", size=(ch_w - 0.006 * s, ch_d, ch_h),
                 location=loc + Vector((cx, -0.004 * s, 0.0)), bevel=0.003 * s,
                 mat_name=mname, col=col, parent=parent)


def make_triangle_reflector(prefix, location, size=0.15, mat_name="ReflectorRed",
                            col=None, parent=None):
    """Build an authentic German equilateral triangular trailer retroreflector facing -Y."""
    loc = Vector(location)
    h = size * math.sqrt(3.0) * 0.5
    # Outer dark rubber/plastic triangular bezel
    r_out = size * 0.56
    pts_bezel = [
        (-r_out, -h * 0.36),
        ( r_out, -h * 0.36),
        ( 0.0,    h * 0.72),
    ]
    make_extruded_polygon_2d(
        f"{prefix}_Bezel", pts_bezel, depth=0.022, axis="Y", bevel=0.003,
        location=loc + Vector((0.0, 0.006, 0.0)), mat_name="BlackPlastic",
        col=col, parent=parent
    )
    # Inner bright retroreflective triangle prism lens
    r_in = size * 0.45
    pts_lens = [
        (-r_in, -h * 0.28),
        ( r_in, -h * 0.28),
        ( 0.0,   h * 0.58),
    ]
    make_extruded_polygon_2d(
        f"{prefix}_Prism", pts_lens, depth=0.014, axis="Y", bevel=0.002,
        location=loc + Vector((0.0, -0.004, 0.0)), mat_name=mat_name,
        col=col, parent=parent
    )


def make_air_spring_bellows(prefix, location, radius=0.145, height=0.30, col=None, parent=None):
    """Build a commercial ribbed rubber air-suspension bellows with steel top/bottom plates."""
    loc = Vector(location)
    make_cylinder(f"{prefix}_TopPlate", radius=radius * 1.06, depth=0.024, segments=20,
                  axis="Z", location=loc + Vector((0.0, 0.0, height * 0.5 - 0.012)),
                  mat_name="ChassisSteel", col=col, parent=parent)
    make_cylinder(f"{prefix}_BotPiston", radius=radius * 0.86, depth=0.065, segments=20,
                  axis="Z", location=loc + Vector((0.0, 0.0, -height * 0.5 + 0.032)),
                  mat_name="ChassisSteel", col=col, parent=parent)
    # Convoluted rubber air bag body
    bm = bmesh.new()
    segs = 22
    z_prof = [
        (-height * 0.42, radius * 0.85),
        (-height * 0.25, radius * 1.02),
        (-height * 0.04, radius * 0.96),
        ( height * 0.16, radius * 1.03),
        ( height * 0.36, radius * 0.98),
        ( height * 0.46, radius * 0.90),
    ]
    rings = []
    for pz, pr in z_prof:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((pr * math.cos(a), pr * math.sin(a), pz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    create_mesh_object(f"{prefix}_RubberBag", bm, mat_name="TireRubber",
                       col=col, parent=parent, smooth=True, edge_split_deg=45.0, location=loc)


def make_curved_mudguard(prefix, wheel_center, radius=0.54, width=0.44, thickness=0.016,
                         arc_deg=176.0, chassis_x=0.64, side_sign=1.0,
                         add_flap=False, flap_len=0.34, col=None, parent=None):
    """Build an individual semicircular commercial thermoplastic mudguard with tubular chassis stays."""
    wc = Vector(wheel_center)
    bm = bmesh.new()
    segs = 20
    a0 = math.radians(90.0 - arc_deg * 0.5)
    a1 = math.radians(90.0 + arc_deg * 0.5)
    hw = width * 0.5
    r_in = radius
    r_out = radius + thickness

    v_l_in, v_r_in, v_l_out, v_r_out = [], [], [], []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / segs)
        ca, sa = math.cos(a), math.sin(a)
        v_l_in.append(bm.verts.new((-hw, r_in * ca, r_in * sa)))
        v_r_in.append(bm.verts.new(( hw, r_in * ca, r_in * sa)))
        v_l_out.append(bm.verts.new((-hw, r_out * ca, r_out * sa)))
        v_r_out.append(bm.verts.new(( hw, r_out * ca, r_out * sa)))

    for k in range(segs):
        bm.faces.new((v_l_out[k], v_r_out[k], v_r_out[k + 1], v_l_out[k + 1]))
        bm.faces.new((v_l_in[k + 1], v_r_in[k + 1], v_r_in[k], v_l_in[k]))
        bm.faces.new((v_l_in[k], v_l_out[k], v_l_out[k + 1], v_l_in[k + 1]))
        bm.faces.new((v_r_out[k], v_r_in[k], v_r_in[k + 1], v_r_out[k + 1]))
    # End caps
    bm.faces.new((v_l_in[0], v_r_in[0], v_r_out[0], v_l_out[0]))
    bm.faces.new((v_l_out[-1], v_r_out[-1], v_r_in[-1], v_l_in[-1]))

    create_mesh_object(f"{prefix}_Arch", bm, mat_name="BlackPlastic",
                       col=col, parent=parent, smooth=True, edge_split_deg=45.0, location=wc)

    # Twin tubular galvanized mounting stays connecting inner arch directly into chassis rail
    for st_tag, ang_d in (("StayF", 38.0), ("StayR", 142.0)):
        a = math.radians(ang_d)
        p_arch = wc + Vector((-side_sign * hw * 0.25, radius * math.cos(a), radius * math.sin(a)))
        p_ch = Vector((side_sign * chassis_x, p_arch.y, max(p_arch.z, wc.z + 0.45)))
        make_rod(f"{prefix}_{st_tag}", p_arch, p_ch, radius=0.018, segments=10,
                 mat_name="GalvanizedSteel", col=col, parent=parent)

    # Optional hanging anti-spray mudflap at rear lip (-Y edge of mudguard)
    if add_flap:
        a_rear = a1
        flap_top = wc + Vector((0.0, (radius + thickness * 0.5) * math.cos(a_rear),
                                (radius + thickness * 0.5) * math.sin(a_rear)))
        make_box(f"{prefix}_Mudflap", size=(width * 0.94, 0.012, flap_len),
                 location=flap_top + Vector((0.0, 0.0, -flap_len * 0.5 + 0.025)),
                 bevel=0.002, mat_name="RubberBumper", col=col, parent=parent)


def make_door_lock_rod(prefix, x_pos, y_face, z_bot, z_top, handle_z,
                       handle_dir=1.0, col=None, parent=None):
    """Build a stainless-steel external vertical rear-door espagnolette locking bar & handle."""
    rod_y = y_face - 0.024
    # Full-height vertical stainless locking tube
    make_rod(f"{prefix}_Bar", (x_pos, rod_y, z_bot), (x_pos, rod_y, z_top),
             radius=0.013, segments=12, mat_name="StainlessSteel", col=col, parent=parent)
    # 4 guide mounting brackets bolted into the door outer face
    for idx, frac in enumerate((0.08, 0.34, 0.66, 0.92)):
        zb = z_bot + (z_top - z_bot) * frac
        make_box(f"{prefix}_Guide_{idx}", size=(0.048, 0.036, 0.042),
                 location=(x_pos, y_face - 0.014, zb), bevel=0.003,
                 mat_name="StainlessSteel", col=col, parent=parent)
    # Top and bottom forged cam-lock claws
    for tag, zc in (("CamBot", z_bot), ("CamTop", z_top)):
        make_box(f"{prefix}_{tag}", size=(0.042, 0.042, 0.048),
                 location=(x_pos, y_face - 0.016, zc), bevel=0.004,
                 mat_name="StainlessSteel", col=col, parent=parent)
    # Swivel latch handle arm with black rubber grip & keeper pocket
    make_box(f"{prefix}_HandlePivot", size=(0.046, 0.042, 0.056),
             location=(x_pos, rod_y, handle_z), bevel=0.004,
             mat_name="StainlessSteel", col=col, parent=parent)
    make_box(f"{prefix}_HandleArm", size=(0.24, 0.016, 0.032),
             location=(x_pos + handle_dir * 0.12, rod_y - 0.014, handle_z), bevel=0.003,
             mat_name="StainlessSteel", col=col, parent=parent)
    make_box(f"{prefix}_HandleGrip", size=(0.11, 0.026, 0.038),
             location=(x_pos + handle_dir * 0.19, rod_y - 0.014, handle_z), bevel=0.005,
             mat_name="BlackPlastic", col=col, parent=parent)
    make_box(f"{prefix}_Keeper", size=(0.042, 0.034, 0.068),
             location=(x_pos + handle_dir * 0.22, y_face - 0.014, handle_z), bevel=0.003,
             mat_name="StainlessSteel", col=col, parent=parent)


def make_tie_down_ring(prefix, location, col=None, parent=None):
    """Build a recessed galvanized cargo floor tie-down D-ring (Zurröse)."""
    loc = Vector(location)
    make_box(f"{prefix}_Cup", size=(0.095, 0.095, 0.014),
             location=loc + Vector((0.0, 0.0, 0.003)), bevel=0.002,
             mat_name="GalvanizedSteel", col=col, parent=parent)
    make_box(f"{prefix}_Ring", size=(0.058, 0.052, 0.012),
             location=loc + Vector((0.0, 0.0, 0.012)), bevel=0.003,
             mat_name="StainlessSteel", col=col, parent=parent)


# ---------------------------------------------------------------------------
# World-Space BVH Floating-Part Audit, Stats, GLB Export, & Studio Setup
# ---------------------------------------------------------------------------

def compute_model_stats(skip_prefixes=("Studio_", "Showcase_", "Audit_")):
    """Return mesh count, vertex count, triangle count, and world-space bounding box."""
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


def run_world_space_bvh_audit(model_label="Model", threshold=0.010):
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
            print(f"    - {na:40s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print(f"  Connected components: {len(components)} (sizes: {[len(c) for c in components[:10]]})")
    if len(components) > 1:
        for idx, comp in enumerate(components[1:10], start=2):
            print(f"    Island #{idx} ({len(comp)} meshes): {', '.join(comp[:6])}")
    print("=" * 72 + "\n")
    return floating, components, stats


def export_clean_glb(glb_filename):
    """Export only the trailer model objects (before attaching studio scene) as a single .glb file."""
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


def setup_studio(cam_loc, cam_tgt, lens=38.0, floor_size=44.0, light_scale=1.0):
    """Attach a clean EEVEE studio environment, soft area lights, floor, and hero camera."""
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
    scene.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.17, 0.21, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.48, 0.52, 0.58, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.76, 0.80, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.90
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
    bsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    fl_obj = create_mesh_object("Studio_Floor", bm_fl, mat_name=fl_mat, col=col_st,
                                smooth=False, edge_split_deg=None)

    s = light_scale
    tgt = Vector(cam_tgt)

    def add_area(name, loc_offset, energy, sx, sy, rgb=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy * (s * s)
        ld.shape = "RECTANGLE"
        ld.size = sx * s
        ld.size_y = sy * s
        ld.color = rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = tgt + Vector(loc_offset) * s
        lo.rotation_euler = (tgt - lo.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    add_area("Studio_Overhead",   ( 0.0,  0.0, 5.8), 400, 5.0, 7.5, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-5.2,  5.2, 3.6), 520, 4.2, 3.2, (1.00, 0.97, 0.93))
    add_area("Studio_FillFrontR", ( 5.2,  4.5, 3.2), 310, 4.0, 3.0, (0.90, 0.95, 1.00))
    add_area("Studio_RimRearR",   ( 4.8, -5.2, 3.4), 440, 4.2, 3.2, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-4.6, -5.0, 3.0), 340, 4.0, 3.0, (0.94, 0.97, 1.00))

    cd = bpy.data.cameras.new("Studio_Hero_Cam")
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 220.0
    cam = bpy.data.objects.new("Studio_Hero_Cam", cd)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl_obj


def save_blend(blend_filename):
    """Pack all generated textures and save the .blend file cleanly."""
    blend_path = os.path.join(BASE_DIR, blend_filename)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] Blend: {blend_path} ({os.path.getsize(blend_path) / 1024.0:.1f} KB)")
    return blend_path
