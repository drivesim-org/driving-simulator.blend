#!/usr/bin/env python3
"""
Build 4 high-detail 3D VW Passat B5.5 (3BG) stock and tuning instrument clusters.

Exports compact baseline GLBs (<= 1.5 MiB, 0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic):
  - clusters/passat3bg_stock.glb
  - clusters/passat3bg_sport_r36.glb
  - clusters/passat3bg_digital_cockpit.glb
  - clusters/passat3bg_motorsport_race.glb

Coordinate system (glTF 2.0 Y-up, -Z forward, vehicle holder space):
  - Ground plane Y = 0 (raw passat3bg_lod0.glb is shifted up by +0.01315078 m in holder space)
  - gauge_cluster plane center (raw): X=-0.360, Y=0.83904, Z=-0.57430
  - gauge_cluster plane center (holder): X=-0.360, Y=0.85219078, Z=-0.57430
  - gauge_cluster dimensions: 0.270 m wide, 0.09838 m high, tilted -0.18 rad (-10.313 deg) around X
  - driver-facing normal: (0, +0.17903, +0.98384)

Local cluster frame (Cluster_Root):
  - +X local = right across dial
  - +Y local = up along dial
  - +Z local = out toward driver (surface normal)
  - Needles authored pointing along +Y local (12 o'clock) at local rotation = 0;
    rotate around local Z by negative degrees for clockwise sweep.
"""

import json
import math
import os
import re
import struct
import sys
import numpy as np

# Make Pillow available inside Blender's bundled Python
_SITE = "/home/user/.local/lib/python3.13/site-packages"
if _SITE not in sys.path:
    sys.path.append(_SITE)

from PIL import Image, ImageDraw, ImageFont, ImageFilter

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

# ============================================================================
# PATHS & CALIBRATION CONSTANTS
# ============================================================================
SRC_DIR = "/home/user/Documents/driving-simulator.blend/models/vw_passat_b5_gp_3bg"
OUT_DIR = "/home/user/Documents/driving-simulator.cpp/web/game_assets/clusters"
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/passat_parts_qa"
TEX_DIR = os.path.join(QA_DIR, "textures")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

ROOT_OFFSET_Y = 0.013150781393051147

# Exact measured gauge_cluster center in raw glTF and holder space
CLUSTER_CENTER_RAW = (-0.360, 0.83904, -0.57430)
CLUSTER_CENTER_HOLDER = (
    CLUSTER_CENTER_RAW[0],
    CLUSTER_CENTER_RAW[1] + ROOT_OFFSET_Y,
    CLUSTER_CENTER_RAW[2],
)
# Cycle 2: shift Cluster_Root +15 mm along local +o (toward driver) so the arched cluster
# bezel sits 100% cleanly INSIDE the curved Passat B5.5 dashboard binnacle opening (zero clipping).
CLUSTER_SHIFT_O = 0.015
# Blender world location corresponding to holder-space glTF (x, y, z) -> Blender (x, -z, y) when local root frame aligns
# We set the root with Blender rotation_euler (-0.18, 0, 0).
# In Blender: x_bl = g_x, y_bl = -g_z, z_bl = g_y
CLUSTER_BL_LOC = Vector((CLUSTER_CENTER_HOLDER[0], -CLUSTER_CENTER_HOLDER[2], CLUSTER_CENTER_HOLDER[1]))
CLUSTER_TILT_X = -0.18  # radians (-10.31324 deg), matches Merged_Interior_Cabin_v300 / gauge_cluster

# Safe arched top contour of outer cluster bezel in local (u, v) metres (right-half table, symmetric),
# tailored to clear both the dashboard cowl roof (o_orig = o_local + 0.015) and ArchTunnel lip with >2.5 mm margin.
CLUSTER_TOP_TABLE = [
    (0.000, 0.0370), (0.015, 0.0369), (0.030, 0.0360), (0.045, 0.0341),
    (0.060, 0.0312), (0.075, 0.0274), (0.090, 0.0224), (0.100, 0.0180),
    (0.110, 0.0114), (0.120, 0.0046), (0.124, 0.0010), (0.127, -0.0020),
]
CLUSTER_TOP_U = [p[0] for p in CLUSTER_TOP_TABLE]
CLUSTER_TOP_V = [p[1] for p in CLUSTER_TOP_TABLE]
CLUSTER_HU_OUT = 0.1270
CLUSTER_BOT_OUT = -0.0458
CLUSTER_RING_W = 0.0032


def cluster_outer_top(u):
    au = min(abs(u), CLUSTER_TOP_U[-1])
    return float(np.interp(au, CLUSTER_TOP_U, CLUSTER_TOP_V))

# Face mapping span used for dial textures (0.272 m x 0.100 m -> 1024 x 512 px)
FACE_W = 0.272
FACE_H = 0.100
TEX_W = 1024
TEX_H = 512

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def _font(size, bold=True, style="default"):
    if style == "mono":
        path = FONT_MONO
    elif bold:
        path = FONT_BOLD
    else:
        path = FONT_REG
    if os.path.exists(path):
        return ImageFont.truetype(path, int(round(size)))
    return ImageFont.load_default()


def _text_centered(dr, cx, cy, txt, font, fill, stroke_width=0, stroke_fill=None):
    bb = dr.textbbox((0, 0), txt, font=font, stroke_width=stroke_width)
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    dr.text((cx - w * 0.5 - bb[0], cy - h * 0.5 - bb[1]), txt, font=font, fill=fill,
            stroke_width=stroke_width, stroke_fill=stroke_fill)


def _save_image(img, filename, format_name="PNG", quality=92):
    path = os.path.join(TEX_DIR, filename)
    if format_name == "JPEG":
        img.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)
    else:
        img.save(path, format="PNG", optimize=True)
    return path


# ============================================================================
# PROCEDURAL & TEXTURE GENERATION (PILLOW / NUMPY)
# ============================================================================

def _make_carbon_tile(size=512):
    """Crisp 2x2 twill carbon fiber base color texture."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    period = 32.0
    u = (xx % period) / period * 4.0
    v = (yy % period) / period * 4.0
    phase = (np.floor(u) + np.floor(v)) % 4.0
    warp = (phase < 2.0).astype(np.float32)
    fu = (u % 1.0) * 2.0 - 1.0
    fv = (v % 1.0) * 2.0 - 1.0
    micro_u = 0.5 + 0.5 * np.sin(u * math.pi * 5.0)
    micro_v = 0.5 + 0.5 * np.sin(v * math.pi * 5.0)
    arch_warp = np.clip(1.0 - 0.62 * (fu ** 2), 0.18, 1.0) * np.clip(1.0 - 0.18 * (fv ** 2), 0.70, 1.0)
    arch_weft = np.clip(1.0 - 0.62 * (fv ** 2), 0.18, 1.0) * np.clip(1.0 - 0.18 * (fu ** 2), 0.70, 1.0)
    val_warp = 0.10 + 0.16 * arch_warp + 0.025 * micro_u
    val_weft = 0.035 + 0.065 * arch_weft + 0.012 * micro_v
    lum = warp * val_warp + (1.0 - warp) * val_weft
    seam_u = np.exp(-((1.0 - np.abs(fu)) / 0.10) ** 2)
    seam_v = np.exp(-((1.0 - np.abs(fv)) / 0.10) ** 2)
    seam = np.clip(seam_u + seam_v, 0.0, 1.0)
    lum *= (1.0 - 0.58 * seam)
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(lum * 0.92 * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(lum * 0.96 * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(lum * 1.06 * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def _make_grain_normal(size=256, strength=1.1, seed=77):
    """Subtle pebbled automotive black plastic normal map (baseline PNG)."""
    rng = np.random.default_rng(seed)
    # Generate tiled fine pebble cells using smoothed noise
    base = rng.random((size, size)).astype(np.float32)
    # Box-blur twice periodically to create soft pebble bumps
    for _ in range(2):
        base = (base + np.roll(base, 1, 0) + np.roll(base, -1, 0) +
                np.roll(base, 1, 1) + np.roll(base, -1, 1)) / 5.0
    base = (base - base.min()) / max(base.max() - base.min(), 1e-6)
    dx = (np.roll(base, -1, 1) - np.roll(base, 1, 1)) * 0.5 * strength
    dy = (np.roll(base, -1, 0) - np.roll(base, 1, 0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(base)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def _make_brushed_metal_tex(size=256):
    """Horizontal/tangential brushed satin aluminum texture."""
    rng = np.random.default_rng(123)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    streak = 0.82 + 0.12 * np.sin(yy * 1.9 + np.sin(xx * 0.04) * 1.5) + 0.06 * np.sin(yy * 0.47 + 0.8)
    noise = rng.normal(0.0, 0.025, (size, size)).astype(np.float32)
    lum = np.clip(streak + noise, 0.55, 1.0)
    rgb = np.stack([lum * 0.90, lum * 0.92, lum * 0.95], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB")


def _make_mesh_tex(size=512):
    """Deep dark hexagonal/slotted mesh texture for intake grilles."""
    img = Image.new("RGB", (size, size), (5, 6, 8))
    dr = ImageDraw.Draw(img)
    # Crisp dark gunmetal raised hex grid lines over near-black holes
    step_x = 32
    step_y = 28
    for row in range(-1, size // step_y + 2):
        for col in range(-1, size // step_x + 2):
            cx = col * step_x + (step_x * 0.5 if row % 2 else 0)
            cy = row * step_y
            r = 13.0
            pts = []
            for k in range(6):
                a = math.radians(60 * k + 30)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            dr.polygon(pts, fill=(22, 25, 30), outline=(36, 40, 47))
            dr.polygon([(cx + (px - cx) * 0.72, cy + (py - cy) * 0.72) for px, py in pts], fill=(4, 5, 7))
    return img


# ----------------------------------------------------------------------------
# Dial-face texture generators (drawn at 2x physical aspect 2048x752 -> resized 1024x512)
# ----------------------------------------------------------------------------
SS_W = 2048
SS_H = 752


def _ss_uv(u, v):
    """Map cluster local (u, v) in meters to supersampled 2048x752 pixel coords.
    u in [-0.136, +0.136], v in [-0.050, +0.050].
    """
    px = (u + FACE_W * 0.5) / FACE_W * SS_W
    py = (FACE_H * 0.5 - v) / FACE_H * SS_H
    return px, py


def _ss_r(r_m):
    return (r_m / FACE_W) * SS_W, (r_m / FACE_H) * SS_H


def _ss_ellipse(dr, u, v, r_m, **kwargs):
    cx, cy = _ss_uv(u, v)
    rx, ry = _ss_r(r_m)
    dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kwargs)


def _ss_arc(dr, u, v, r_m, a0_deg, a1_deg, **kwargs):
    """Draw arc measured clockwise from 12 o'clock (0 deg = top, 90 = right) in physical dial plane."""
    cx, cy = _ss_uv(u, v)
    rx, ry = _ss_r(r_m)
    # Pillow arc: 0 deg = 3 o'clock, clockwise. Clockwise-from-top angle theta -> Pillow angle = theta - 90
    start = a0_deg - 90.0
    end = a1_deg - 90.0
    dr.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=start, end=end, **kwargs)


def _ss_radial_tick(dr, u, v, r_in, r_out, angle_cw_deg, width_px, fill):
    """Draw radial tick line in physical dial plane at clockwise-from-12 angle."""
    rad = math.radians(angle_cw_deg)
    # Clockwise from 12: dx = +sin(a), dy_up = +cos(a)
    u0 = u + r_in * math.sin(rad)
    v0 = v + r_in * math.cos(rad)
    u1 = u + r_out * math.sin(rad)
    v1 = v + r_out * math.cos(rad)
    x0, y0 = _ss_uv(u0, v0)
    x1, y1 = _ss_uv(u1, v1)
    dr.line([(x0, y0), (x1, y1)], fill=fill, width=width_px)


def _add_glow_rim(img, u, v, r_m, color=(12, 55, 145), inner_color=(4, 18, 60), alpha_peak=0.85):
    """Add backlit luminous radial halo behind dial."""
    arr = np.asarray(img, dtype=np.float32)
    cx, cy = _ss_uv(u, v)
    rx, ry = _ss_r(r_m)
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]].astype(np.float32)
    dx = (xx - cx) / rx
    dy = (yy - cy) / ry
    rad = np.sqrt(dx * dx + dy * dy)
    # Radial glow strongest near outer rim of dial (0.65..1.0) and soft blue core
    glow = np.exp(-((rad - 0.86) / 0.16) ** 2) * 0.75 + np.exp(-((rad) / 0.85) ** 2) * 0.35
    glow *= (rad < 1.04)
    for ch in range(3):
        arr[..., ch] = np.clip(arr[..., ch] + glow * color[ch] * alpha_peak, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def gen_stock_dial_texture():
    """VW Passat B5.5 3BG Highline OEM cluster: vivid cobalt-blue illumination, chrome-ready dials.
    Cycle 2 layout tuned to fit cleanly inside the Passat B5.5 dashboard binnacle arch:
      Main dials: cu=+-0.0600, cv=-0.0070, r_dial=0.0298
      Mini dials: cu=+-0.0154, cv=+0.0175, r_dial=0.0104
    """
    img = Image.new("RGB", (SS_W, SS_H), (5, 7, 11))
    dr = ImageDraw.Draw(img)

    # Subtle dark charcoal satin backing with radial blue glow pools behind each dial
    for (cu, cv, cr) in [(-0.060, -0.007, 0.036), (0.060, -0.007, 0.036),
                         (-0.0154, 0.0175, 0.014), (0.0154, 0.0175, 0.014)]:
        img = _add_glow_rim(img, cu, cv, cr, color=(14, 68, 190), alpha_peak=0.62)
    dr = ImageDraw.Draw(img)

    # Subtle VW technical badge between mini dials
    bx, by = _ss_uv(0.0, 0.0055)
    _ss_ellipse(dr, 0.0, 0.0055, 0.0048, outline=(70, 130, 235), width=2)
    _text_centered(dr, bx, by - 1, "VW", _font(18, True), (165, 210, 255))

    # --- LEFT TACHOMETER: 0..6000 rpm (0..6 x1000), redline 4.5..6.0 ---
    cx_t, cy_t, r_t = -0.0600, -0.0070, 0.0298
    a_start, a_span = 225.0, 270.0

    _ss_ellipse(dr, cx_t, cy_t, r_t, fill=(3, 7, 18), outline=(32, 118, 240), width=5)
    _ss_ellipse(dr, cx_t, cy_t, r_t - 0.0018, outline=(18, 72, 175), width=2)

    # Redline band (4.5..6.0) glowing crimson arc inside rim
    red_a0 = a_start + (4.5 / 6.0) * a_span
    red_a1 = a_start + a_span
    _ss_arc(dr, cx_t, cy_t, r_t - 0.0030, red_a0, red_a1, fill=(235, 30, 28), width=14)

    # Minor ticks every 250 rpm (0.25), major every 500 (0.5), labeled every 1.0
    for i in range(0, 25):
        rpm_frac = i / 24.0
        ang = a_start + rpm_frac * a_span
        is_major = (i % 4 == 2 or i == 0 or i == 24)
        is_mid = (i % 2 == 0)
        is_red = (rpm_frac >= 4.49 / 6.0)
        col = (255, 70, 65) if is_red else ((95, 185, 255) if is_major else (42, 135, 245))
        r_out = r_t - 0.0032
        r_in = r_out - (0.0044 if is_major else (0.0032 if is_mid else 0.0022))
        w_px = 6 if is_major else (4 if is_mid else 3)
        _ss_radial_tick(dr, cx_t, cy_t, r_in, r_out, ang, w_px, col)

    # Numerals 0..6
    f_num = _font(46, True)
    for val in range(0, 7):
        frac = val / 6.0
        ang = math.radians(a_start + frac * a_span)
        ru = cx_t + 0.0198 * math.sin(ang)
        rv = cy_t + 0.0198 * math.cos(ang)
        px, py = _ss_uv(ru, rv)
        col = (255, 95, 85) if val >= 5 else (175, 225, 255)
        _text_centered(dr, px, py, str(val), f_num, col, stroke_width=2, stroke_fill=(10, 40, 110) if val < 5 else (90, 10, 10))

    px, py = _ss_uv(cx_t, cy_t - 0.0158)
    _text_centered(dr, px, py, "1/min x 1000", _font(22, True), (120, 195, 255))

    # --- RIGHT SPEEDOMETER: 0..260 km/h (iconic nonlinear VW B5.5 scale) ---
    cx_s, cy_s, r_s = 0.0600, -0.0070, 0.0298
    _ss_ellipse(dr, cx_s, cy_s, r_s, fill=(3, 7, 18), outline=(32, 118, 240), width=5)
    _ss_ellipse(dr, cx_s, cy_s, r_s - 0.0018, outline=(18, 72, 175), width=2)

    def speed_to_frac(v):
        if v <= 100.0:
            return 0.50 * (v / 100.0)
        return 0.50 + 0.50 * ((v - 100.0) / 160.0)

    major_speeds = {0, 20, 40, 60, 80, 100, 140, 180, 220, 260}
    for v in range(0, 265, 10):
        if v > 100 and v % 20 != 0:
            continue
        frac = speed_to_frac(v)
        ang = a_start + frac * a_span
        is_maj = v in major_speeds
        r_out = r_s - 0.0032
        r_in = r_out - (0.0044 if is_maj else 0.0024)
        _ss_radial_tick(dr, cx_s, cy_s, r_in, r_out, ang, 6 if is_maj else 3,
                        (95, 185, 255) if is_maj else (42, 135, 245))

    f_big = _font(40, True)
    f_med = _font(34, True)
    for v in sorted(major_speeds):
        frac = speed_to_frac(v)
        ang = math.radians(a_start + frac * a_span)
        is_big = v in (0, 20, 40, 60, 80, 100, 140, 180, 220, 260)
        f = f_big if is_big else f_med
        rt = 0.0196 if is_big else 0.0192
        ru = cx_s + rt * math.sin(ang)
        rv = cy_s + rt * math.cos(ang)
        px, py = _ss_uv(ru, rv)
        _text_centered(dr, px, py, str(v), f, (175, 225, 255), stroke_width=2, stroke_fill=(10, 40, 110))

    px, py = _ss_uv(cx_s, cy_s - 0.0158)
    _text_centered(dr, px, py, "km/h", _font(26, True), (120, 195, 255))

    # --- TOP MINI DIALS: Coolant Temp (left) & Fuel (right) ---
    cx_tc, cy_tc, r_md = -0.0154, 0.0175, 0.0104
    _ss_ellipse(dr, cx_tc, cy_tc, r_md, fill=(3, 7, 18), outline=(32, 118, 240), width=4)
    _ss_arc(dr, cx_tc, cy_tc, r_md - 0.0014, 225.0 + 0.78 * 270.0, 225.0 + 270.0, fill=(235, 32, 28), width=9)
    _ss_arc(dr, cx_tc, cy_tc, r_md - 0.0014, 225.0, 225.0 + 0.22 * 270.0, fill=(45, 145, 255), width=9)
    for k in range(9):
        ang = 225.0 + (k / 8.0) * 270.0
        col = (255, 75, 70) if k >= 7 else (100, 190, 255)
        _ss_radial_tick(dr, cx_tc, cy_tc, r_md - 0.0036, r_md - 0.0016, ang, 3, col)
    px, py = _ss_uv(cx_tc, cy_tc + 0.0042)
    _text_centered(dr, px, py, "°C", _font(26, True), (145, 210, 255))

    cx_fu, cy_fu = 0.0154, 0.0175
    _ss_ellipse(dr, cx_fu, cy_fu, r_md, fill=(3, 7, 18), outline=(32, 118, 240), width=4)
    _ss_arc(dr, cx_fu, cy_fu, r_md - 0.0014, 225.0, 225.0 + 0.22 * 270.0, fill=(235, 32, 28), width=9)
    for k in range(9):
        ang = 225.0 + (k / 8.0) * 270.0
        col = (255, 75, 70) if k <= 1 else (100, 190, 255)
        _ss_radial_tick(dr, cx_fu, cy_fu, r_md - 0.0036, r_md - 0.0016, ang, 3, col)
    px, py = _ss_uv(cx_fu, cy_fu + 0.0040)
    _text_centered(dr, px, py, "1/1", _font(22, True), (145, 210, 255))
    fx, fy = _ss_uv(cx_fu, cy_fu - 0.0172)
    dr.rectangle([fx - 11, fy - 14, fx + 3, fy + 2], outline=(110, 190, 255), width=3)
    dr.rectangle([fx + 2, fy - 8, fx + 11, fy - 2], outline=(110, 190, 255), width=3)
    dr.line([(fx - 8, fy - 7), (fx, fy - 7)], fill=(110, 190, 255), width=2)

    # Darken central MFD region (separate 3D Cluster_MFD_Screen mounts in front)
    u0, u1, v0, v1 = -0.0228, 0.0228, -0.0402, 0.0022
    xa, ya = _ss_uv(u0, v1)
    xb, yb = _ss_uv(u1, v0)
    dr.rounded_rectangle([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)], radius=14,
                         fill=(16, 4, 4), outline=(55, 95, 170), width=4)

    px, py = _ss_uv(0.0, -0.0432)
    _text_centered(dr, px, py, "PASSAT", _font(18, True), (80, 140, 220))

    out = img.resize((TEX_W, TEX_H), Image.Resampling.LANCZOS)
    return _save_image(out, "passat3bg_stock_dial.png", "PNG")


def gen_stock_mfd_texture():
    """VW Passat B5.5 red dot-matrix FIS/MFA center screen texture (512x512)."""
    S = 512
    img = Image.new("RGB", (S, S), (12, 4, 4))
    dr = ImageDraw.Draw(img)
    # Subtle dot-matrix LED grid overlay
    for y in range(4, S, 6):
        for x in range(4, S, 6):
            dr.rectangle([x, y, x + 2, y + 2], fill=(38, 8, 8))
    # Outer thin red bezel line
    dr.rounded_rectangle([10, 10, S - 10, S - 10], radius=16, outline=(160, 35, 25), width=4)
    # Top status bar
    dr.line([(24, 104), (S - 24, 104)], fill=(215, 42, 30), width=3)
    _text_centered(dr, 118, 58, "12:45", _font(46, True), (255, 78, 52))
    _text_centered(dr, 326, 58, "MFA", _font(42, True), (240, 68, 46))
    _text_centered(dr, 446, 58, "P", _font(44, True), (255, 95, 62))
    # Center trip data
    _text_centered(dr, S * 0.5, 162, "VERBRAUCH", _font(30, True), (230, 62, 44))
    _text_centered(dr, S * 0.5, 232, "5.4 l/100km", _font(62, True), (255, 92, 58))
    _text_centered(dr, S * 0.5, 322, "REICHWEITE", _font(28, True), (225, 60, 42))
    _text_centered(dr, S * 0.5, 372, "860 km", _font(46, True), (250, 80, 52))
    # Bottom bar
    dr.line([(24, 412), (S - 24, 412)], fill=(215, 42, 30), width=3)
    _text_centered(dr, 156, 456, "+18.5°C", _font(38, True), (255, 82, 54))
    _text_centered(dr, 356, 456, "OK", _font(42, True), (255, 92, 60))
    return _save_image(img, "passat3bg_stock_mfd.png", "PNG")


def gen_sport_r36_dial_texture():
    """VW R36 / Sport cluster: dark carbon backing, pure white sport markings, redline glow.
    Cycle 2 arched layout: main cu=+-0.0600, cv=-0.0070, r=0.0298; mini cu=+-0.0154, cv=+0.0175, r=0.0104.
    """
    img = _make_carbon_tile(SS_W).crop((0, 0, SS_W, SS_H)).resize((SS_W, SS_H))
    arr = np.asarray(img, dtype=np.float32) * 1.65
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    for (cu, cv, cr) in [(-0.060, -0.007, 0.036), (0.060, -0.007, 0.036)]:
        _ss_ellipse(dr, cu, cv, cr, fill=(10, 12, 16), outline=(60, 66, 78), width=4)

    bx, by = _ss_uv(0.0, 0.0052)
    _text_centered(dr, bx, by, "R36", _font(38, True), (235, 240, 250))

    a_start, a_span = 225.0, 270.0

    # --- LEFT TACHOMETER: 0..8000 rpm sport white markings ---
    cx_t, cy_t, r_t = -0.0600, -0.0070, 0.0298
    _ss_ellipse(dr, cx_t, cy_t, r_t, fill=(8, 9, 12), outline=(225, 230, 240), width=5)
    _ss_ellipse(dr, cx_t, cy_t, r_t - 0.0019, outline=(120, 128, 142), width=2)

    red_a0 = a_start + (6.8 / 8.0) * a_span
    _ss_arc(dr, cx_t, cy_t, r_t - 0.0030, red_a0, a_start + a_span, fill=(235, 28, 30), width=15)

    for i in range(0, 33):
        frac = i / 32.0
        ang = a_start + frac * a_span
        is_major = (i % 4 == 0)
        is_mid = (i % 2 == 0)
        is_red = (frac >= 6.79 / 8.0)
        col = (255, 55, 55) if is_red else (242, 246, 252)
        r_out = r_t - 0.0032
        r_in = r_out - (0.0044 if is_major else (0.0030 if is_mid else 0.0020))
        _ss_radial_tick(dr, cx_t, cy_t, r_in, r_out, ang, 5 if is_major else (4 if is_mid else 2), col)

    for val in range(0, 9):
        frac = val / 8.0
        ang = math.radians(a_start + frac * a_span)
        ru = cx_t + 0.0196 * math.sin(ang)
        rv = cy_t + 0.0196 * math.cos(ang)
        px, py = _ss_uv(ru, rv)
        col = (255, 75, 70) if val >= 7 else (245, 248, 255)
        _text_centered(dr, px, py, str(val), _font(42, True), col)

    px, py = _ss_uv(cx_t, cy_t - 0.0158)
    _text_centered(dr, px, py, "1/min x 1000", _font(22, True), (205, 212, 224))

    # --- RIGHT SPEEDOMETER: 0..300 km/h linear sport scale ---
    cx_s, cy_s, r_s = 0.0600, -0.0070, 0.0298
    _ss_ellipse(dr, cx_s, cy_s, r_s, fill=(8, 9, 12), outline=(225, 230, 240), width=5)
    _ss_ellipse(dr, cx_s, cy_s, r_s - 0.0019, outline=(120, 128, 142), width=2)
    for v in range(0, 305, 10):
        frac = v / 300.0
        ang = a_start + frac * a_span
        is_major = (v % 20 == 0)
        r_out = r_s - 0.0032
        r_in = r_out - (0.0044 if is_major else 0.0022)
        _ss_radial_tick(dr, cx_s, cy_s, r_in, r_out, ang, 5 if is_major else 2, (242, 246, 252))
    for v in range(0, 301, 20):
        frac = v / 300.0
        ang = math.radians(a_start + frac * a_span)
        ru = cx_s + 0.0194 * math.sin(ang)
        rv = cy_s + 0.0194 * math.cos(ang)
        px, py = _ss_uv(ru, rv)
        _text_centered(dr, px, py, str(v), _font(31, True), (245, 248, 255))
    px, py = _ss_uv(cx_s, cy_s - 0.0158)
    _text_centered(dr, px, py, "km/h", _font(25, True), (205, 212, 224))

    # --- TOP MINI DIALS: Temp & Fuel ---
    for (cu, cv, lbl, red_left) in [(-0.0154, 0.0175, "°C", False), (0.0154, 0.0175, "FUEL", True)]:
        _ss_ellipse(dr, cu, cv, 0.0104, fill=(8, 9, 12), outline=(220, 225, 235), width=4)
        if red_left:
            _ss_arc(dr, cu, cv, 0.0092, 225.0, 225.0 + 0.22 * 270.0, fill=(235, 32, 32), width=8)
        else:
            _ss_arc(dr, cu, cv, 0.0092, 225.0 + 0.78 * 270.0, 225.0 + 270.0, fill=(235, 32, 32), width=8)
        for k in range(9):
            ang = 225.0 + (k / 8.0) * 270.0
            _ss_radial_tick(dr, cu, cv, 0.0072, 0.0091, ang, 3, (240, 244, 250))
        px, py = _ss_uv(cu, cv + 0.0040)
        _text_centered(dr, px, py, lbl, _font(22, True), (220, 226, 236))

    # Darken central MFD region
    xa, ya = _ss_uv(-0.0225, 0.0020)
    xb, yb = _ss_uv(0.0225, -0.0398)
    dr.rounded_rectangle([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)], radius=12,
                         fill=(8, 9, 12), outline=(165, 172, 184), width=4)

    out = img.resize((TEX_W, TEX_H), Image.Resampling.LANCZOS)
    return _save_image(out, "passat3bg_sport_r36_dial.png", "PNG")


def gen_sport_r36_mfd_texture():
    """Crisp white-on-black R36 sport MFD display (512x512)."""
    S = 512
    img = Image.new("RGB", (S, S), (6, 7, 10))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, S - 8, S - 8], radius=16, outline=(180, 190, 205), width=4)
    dr.rectangle([20, 20, S - 20, 98], fill=(24, 28, 36))
    _text_centered(dr, 118, 58, "R-LINE", _font(40, True), (235, 242, 255))
    _text_centered(dr, 366, 58, "Gear 6", _font(44, True), (120, 200, 255))
    dr.line([(24, 104), (S - 24, 104)], fill=(105, 115, 130), width=3)
    _text_centered(dr, S * 0.5, 168, "SPORT", _font(64, True), (250, 252, 255))
    _text_centered(dr, S * 0.5, 250, "DYNAUDIO", _font(46, True), (200, 210, 225))
    _text_centered(dr, S * 0.5, 326, "OIL 92°C   BOOST 0.8", _font(30, True), (210, 218, 230))
    dr.line([(24, 386), (S - 24, 386)], fill=(105, 115, 130), width=3)
    _text_centered(dr, S * 0.5, 446, "12:45   +18.5°C", _font(42, True), (235, 242, 252))
    return _save_image(img, "passat3bg_sport_r36_mfd.png", "PNG")


def gen_digital_cockpit_screen_texture():
    """Modern Virtual Digital Cockpit full-width screen graphic.
    Physical screen: 0.204 m x 0.054 m (aspect 3.7778:1) centered at (0.0, -0.0125) inside arched bezel.
    Drawn on 1024x271 canvas -> resized to 1024x512 so circular gauge arcs map undistorted onto Cluster_MFD_Screen.
    Physical gauge centers: u=+-0.0630, v=+0.0018; radius=0.0192 m.
    """
    W, H = 1024, 271
    img = Image.new("RGB", (W, H), (5, 8, 14))
    dr = ImageDraw.Draw(img)

    arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * 0.5) / (W * 0.55)) ** 2 + ((yy - H * 0.5) / (H * 0.70)) ** 2)
    glow = np.clip(1.0 - d, 0.0, 1.0) ** 1.8
    arr[..., 0] = np.clip(arr[..., 0] + glow * 12, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] + glow * 32, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] + glow * 65, 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    dr.rounded_rectangle([6, 6, W - 6, H - 6], radius=16, outline=(35, 95, 185), width=3)

    # --- LEFT VIRTUAL TACH CIRCULAR ARC (0..8000 rpm) ---
    lcx, lcy, lr = 208, 136, 96
    dr.arc([lcx - lr, lcy - lr, lcx + lr, lcy + lr], start=140, end=400, fill=(22, 38, 64), width=11)
    dr.arc([lcx - lr, lcy - lr, lcx + lr, lcy + lr], start=140, end=244, fill=(45, 160, 255), width=11)
    dr.arc([lcx - lr, lcy - lr, lcx + lr, lcy + lr], start=361, end=400, fill=(255, 45, 45), width=11)
    for i in range(9):
        a = math.radians(140 + (i / 8.0) * 260)
        x0, y0 = lcx + (lr - 17) * math.cos(a), lcy + (lr - 17) * math.sin(a)
        x1, y1 = lcx + (lr - 3) * math.cos(a), lcy + (lr - 3) * math.sin(a)
        dr.line([(x0, y0), (x1, y1)], fill=(195, 225, 255), width=3)
        tx, ty = lcx + (lr + 14) * math.cos(a), lcy + (lr + 14) * math.sin(a)
        _text_centered(dr, tx, ty, str(i), _font(18, True), (190, 220, 250))
    _text_centered(dr, lcx, lcy - 2, "3200", _font(42, True), (240, 248, 255))
    _text_centered(dr, lcx, lcy + 32, "1/min x 1000", _font(14, True), (120, 175, 230))

    # --- CENTER NAVIGATION MAP TILE ---
    mx0, my0, mx1, my1 = 406, 34, 648, 236
    dr.rounded_rectangle([mx0, my0, mx1, my1], radius=10, fill=(10, 18, 28), outline=(55, 125, 210), width=2)
    for (p0, p1, col, wid) in [
        ((416, 94), (638, 74), (35, 65, 95), 7),
        ((420, 160), (634, 140), (35, 65, 95), 8),
        ((446, 46), (408, 226), (38, 72, 104), 7),
        ((584, 42), (620, 230), (38, 72, 104), 7),
        ((416, 210), (638, 190), (30, 56, 82), 6),
    ]:
        dr.line([p0, p1], fill=col, width=wid)
    route = [(527, 226), (527, 184), (566, 132), (566, 86), (518, 54)]
    dr.line(route, fill=(35, 168, 255), width=7, joint="curve")
    dr.ellipse([518 - 7, 54 - 7, 518 + 7, 54 + 7], fill=(255, 250, 245), outline=(35, 168, 255), width=3)
    dr.polygon([(566, 112), (555, 136), (566, 129), (577, 136)], fill=(80, 205, 255))
    dr.ellipse([418, 46, 462, 90], fill=(245, 248, 252), outline=(220, 30, 30), width=5)
    _text_centered(dr, 440, 68, "50", _font(22, True), (15, 18, 24))

    # --- RIGHT VIRTUAL SPEED CIRCULAR ARC (0..280 km/h) ---
    rcx, rcy, rr = 816, 136, 96
    dr.arc([rcx - rr, rcy - rr, rcx + rr, rcy + rr], start=140, end=400, fill=(22, 38, 64), width=11)
    dr.arc([rcx - rr, rcy - rr, rcx + rr, rcy + rr], start=140, end=250, fill=(55, 175, 255), width=11)
    for i in range(15):
        a = math.radians(140 + (i / 14.0) * 260)
        x0, y0 = rcx + (rr - 17) * math.cos(a), rcy + (rr - 17) * math.sin(a)
        x1, y1 = rcx + (rr - 3) * math.cos(a), rcy + (rr - 3) * math.sin(a)
        dr.line([(x0, y0), (x1, y1)], fill=(195, 225, 255), width=3)
    _text_centered(dr, rcx, rcy - 3, "118", _font(46, True), (246, 252, 255))
    _text_centered(dr, rcx, rcy + 32, "km/h", _font(17, True), (130, 190, 245))

    # --- TOP STATUS BAR ---
    dr.line([(20, 28), (W - 20, 28)], fill=(40, 92, 165), width=2)
    _text_centered(dr, 86, 17, "21:45", _font(17, True), (205, 228, 255))
    _text_centered(dr, 527, 17, "D5", _font(20, True), (80, 205, 255))
    _text_centered(dr, 930, 17, "+18.5°C", _font(17, True), (205, 228, 255))

    # --- BOTTOM BAR: ODO, RANGE, FUEL & OIL TEMP MINI GAUGES ---
    dr.line([(20, 244), (W - 20, 244)], fill=(40, 92, 165), width=2)
    _text_centered(dr, 370, 257, "128,450 km", _font(14, True), (185, 212, 240))
    _text_centered(dr, 530, 257, "860 km", _font(14, True), (130, 205, 255))
    dr.arc([48 - 11, 246 - 11, 48 + 11, 246 + 11], start=140, end=400, fill=(70, 120, 190), width=3)
    dr.arc([48 - 11, 246 - 11, 48 + 11, 246 + 11], start=366, end=400, fill=(255, 60, 50), width=3)
    dr.arc([976 - 11, 246 - 11, 976 + 11, 246 + 11], start=140, end=400, fill=(70, 120, 190), width=3)
    dr.arc([976 - 11, 246 - 11, 976 + 11, 246 + 11], start=140, end=168, fill=(255, 60, 50), width=3)
    dr.polygon([(40, 118), (20, 130), (40, 142)], fill=(40, 150, 230))
    dr.polygon([(W - 40, 118), (W - 20, 130), (W - 40, 142)], fill=(40, 150, 230))

    out = img.resize((1024, 512), Image.Resampling.LANCZOS)
    return _save_image(out, "passat3bg_digital_cockpit_screen.png", "PNG")


def gen_motorsport_race_dial_texture():
    """Motorsport / Drift raw-carbon racing pod dial texture: central 9000 rpm tach.
    Cycle 2 arched layout:
      Central tach: (0.0, -0.0070), r=0.0300
      Left speedo: (-0.0760, +0.0015), r=0.0166
      Right top oil: (+0.0760, +0.0040), r=0.0142
      Right bottom fuel: (+0.0760, -0.0235), r=0.0142
      Bottom-left LCD: (-0.0760, -0.0305), 0.060 x 0.021
    """
    img = _make_carbon_tile(SS_W).crop((0, 0, SS_W, SS_H))
    arr = np.asarray(img, dtype=np.float32) * 1.35
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    a_start, a_span = 225.0, 270.0

    # --- HUGE CENTRAL 9000 RPM TACHOMETER ---
    cx_c, cy_c, r_c = 0.000, -0.0070, 0.0300
    _ss_ellipse(dr, cx_c, cy_c, r_c, fill=(8, 9, 11), outline=(230, 178, 28), width=6)
    _ss_ellipse(dr, cx_c, cy_c, r_c - 0.0020, outline=(95, 98, 106), width=2)

    red_a0 = a_start + (7.5 / 9.0) * a_span
    _ss_arc(dr, cx_c, cy_c, r_c - 0.0032, red_a0, a_start + a_span, fill=(240, 28, 24), width=18)
    _ss_arc(dr, cx_c, cy_c, r_c - 0.0032, a_start + (6.5 / 9.0) * a_span, red_a0, fill=(250, 185, 18), width=11)

    for i in range(0, 37):
        frac = i / 36.0
        ang = a_start + frac * a_span
        is_major = (i % 4 == 0)
        is_mid = (i % 2 == 0)
        col = (255, 72, 62) if frac >= 7.49 / 9.0 else ((255, 255, 255) if is_major else (205, 210, 218))
        r_out = r_c - 0.0036
        r_in = r_out - (0.0052 if is_major else (0.0036 if is_mid else 0.0022))
        _ss_radial_tick(dr, cx_c, cy_c, r_in, r_out, ang, 6 if is_major else (4 if is_mid else 2), col)

    for val in range(0, 10):
        frac = val / 9.0
        ang = math.radians(a_start + frac * a_span)
        ru = cx_c + 0.0198 * math.sin(ang)
        rv = cy_c + 0.0198 * math.cos(ang)
        px, py = _ss_uv(ru, rv)
        col = (255, 80, 68) if val >= 8 else (255, 255, 255)
        _text_centered(dr, px, py, str(val), _font(46, True), col)
    px, py = _ss_uv(cx_c, cy_c - 0.0158)
    _text_centered(dr, px, py, "RPM x 1000", _font(22, True), (245, 190, 30))

    # --- LEFT SPEEDOMETER 0..260 km/h ---
    cx_s, cy_s, r_s = -0.0760, 0.0015, 0.0166
    _ss_ellipse(dr, cx_s, cy_s, r_s, fill=(8, 9, 11), outline=(195, 200, 210), width=4)
    for v in range(0, 265, 20):
        frac = v / 260.0
        ang = a_start + frac * a_span
        is_maj = (v % 40 == 0 or v == 260)
        r_out = r_s - 0.0022
        r_in = r_out - (0.0036 if is_maj else 0.0020)
        _ss_radial_tick(dr, cx_s, cy_s, r_in, r_out, ang, 4 if is_maj else 2, (240, 244, 250))
        if is_maj:
            rad = math.radians(ang)
            ru = cx_s + 0.0116 * math.sin(rad)
            rv = cy_s + 0.0116 * math.cos(rad)
            px, py = _ss_uv(ru, rv)
            _text_centered(dr, px, py, str(v), _font(24, True), (245, 248, 255))
    px, py = _ss_uv(cx_s, cy_s - 0.0078)
    _text_centered(dr, px, py, "km/h", _font(20, True), (210, 215, 225))

    # --- RIGHT TOP OIL TEMP & BOTTOM FUEL ---
    cx_o, cy_o, r_o = 0.0760, 0.0040, 0.0142
    _ss_ellipse(dr, cx_o, cy_o, r_o, fill=(8, 9, 11), outline=(195, 200, 210), width=4)
    _ss_arc(dr, cx_o, cy_o, r_o - 0.0016, a_start + 0.78 * a_span, a_start + a_span, fill=(240, 32, 28), width=8)
    for k in range(7):
        ang = a_start + (k / 6.0) * a_span
        _ss_radial_tick(dr, cx_o, cy_o, r_o - 0.0046, r_o - 0.0024, ang, 3, (240, 244, 250))
    px, py = _ss_uv(cx_o, cy_o + 0.0050)
    _text_centered(dr, px, py, "OIL °C", _font(19, True), (235, 190, 35))

    cx_f, cy_f, r_f = 0.0760, -0.0235, 0.0142
    _ss_ellipse(dr, cx_f, cy_f, r_f, fill=(8, 9, 11), outline=(195, 200, 210), width=4)
    _ss_arc(dr, cx_f, cy_f, r_f - 0.0016, a_start, a_start + 0.22 * a_span, fill=(240, 32, 28), width=8)
    for k in range(7):
        ang = a_start + (k / 6.0) * a_span
        _ss_radial_tick(dr, cx_f, cy_f, r_f - 0.0046, r_f - 0.0024, ang, 3, (240, 244, 250))
    px, py = _ss_uv(cx_f, cy_f + 0.0050)
    _text_centered(dr, px, py, "FUEL", _font(19, True), (235, 190, 35))

    # Compact telemetry LCD zone bottom-left (separate Cluster_MFD_Screen mounts here)
    xa, ya = _ss_uv(-0.1090, -0.0195)
    xb, yb = _ss_uv(-0.0430, -0.0415)
    dr.rounded_rectangle([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)], radius=10,
                         fill=(6, 9, 12), outline=(235, 180, 28), width=4)

    # Bottom right LED boost bar backing zone
    xa, ya = _ss_uv(0.042, -0.0425)
    xb, yb = _ss_uv(0.110, -0.0205)
    dr.rounded_rectangle([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)], radius=8,
                         fill=(7, 8, 10), outline=(85, 90, 98), width=3)
    px, py = _ss_uv(0.0760, -0.0285)
    _text_centered(dr, px, py, "BOOST 1.4 BAR", _font(18, True), (245, 190, 35))

    out = img.resize((TEX_W, TEX_H), Image.Resampling.LANCZOS)
    return _save_image(out, "passat3bg_motorsport_race_dial.png", "PNG")


def gen_motorsport_telemetry_texture():
    """Compact motorsport telemetry LCD texture (drawn 512x179 [2.857:1 aspect] -> resized 512x256)."""
    W, H = 512, 179
    img = Image.new("RGB", (W, H), (5, 8, 11))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([5, 5, W - 5, H - 5], radius=10, outline=(40, 180, 255), width=3)
    dr.rectangle([11, 11, W - 11, 45], fill=(12, 32, 52))
    _text_centered(dr, 124, 28, "LAP 02", _font(22, True), (255, 200, 30))
    _text_centered(dr, 348, 28, "1:42.8", _font(24, True), (80, 220, 255))
    dr.line([(13, 50), (W - 13, 50)], fill=(40, 140, 210), width=2)
    _text_centered(dr, 128, 80, "GEAR  4", _font(25, True), (255, 255, 255))
    _text_centered(dr, 372, 80, "G-FORCE 1.2", _font(19, True), (80, 225, 255))
    _text_centered(dr, 128, 118, "OIL 108°C", _font(21, True), (255, 150, 40))
    _text_centered(dr, 372, 118, "COOL 88°C", _font(21, True), (110, 220, 255))
    for i in range(10):
        col = (60, 235, 100) if i < 4 else ((255, 195, 25) if i < 7 else (255, 40, 35))
        dr.rounded_rectangle([24 + i * 47, 146, 58 + i * 47, 168], radius=3, fill=col)
    out = img.resize((512, 256), Image.Resampling.LANCZOS)
    return _save_image(out, "passat3bg_motorsport_lcd.png", "PNG")


# ============================================================================
# BLENDER MATERIAL HELPERS
# ============================================================================

def make_mat(name, base=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.5,
             emission=None, emission_strength=0.0, alpha=1.0,
             base_tex=None, emission_tex=None, normal_tex=None, coat=0.0):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.05

    if base_tex is not None:
        img = bpy.data.images.load(base_tex, check_existing=True)
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if normal_tex is not None:
        img_n = bpy.data.images.load(normal_tex, check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        img_n.pack()
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.45
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and emission_strength > 0.0:
        if emission_tex is not None:
            img_e = bpy.data.images.load(emission_tex, check_existing=True)
            img_e.pack()
            tex_e = nt.nodes.new("ShaderNodeTexImage")
            tex_e.image = img_e
            nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        else:
            bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if alpha < 0.999:
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass
    return mat


# ============================================================================
# GEOMETRY HELPERS (LOCAL CLUSTER FRAME: P(u, v, o) -> Blender (u, -o, v))
# ============================================================================

def cl_pt(u, v, o):
    """Cluster local point: u=right, v=up, o=out toward driver."""
    return Vector((u, -o, v))


def make_mesh_obj(name, bm, mat=None, parent=None, location=(0.0, 0.0, 0.0), smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def rounded_rect_points(hu, hv, r, n_corner=6):
    """Return CCW 2D rounded rectangle contour points in (u, v)."""
    r = min(r, hu * 0.45, hv * 0.85)
    corners = [
        (hu - r, hv - r, 0.0, math.pi * 0.5),
        (-hu + r, hv - r, math.pi * 0.5, math.pi),
        (-hu + r, -hv + r, math.pi, math.pi * 1.5),
        (hu - r, -hv + r, math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for k in range(n_corner + 1):
            t = k / n_corner
            a = a0 + (a1 - a0) * t
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def arched_cluster_points(hu=0.1270, bot_v=-0.0458, top_inset=0.0, n_top=28, n_corner=4, n_bot=5, r_corner=0.008):
    """Closed CCW 2D arched contour matching the VW Passat B5.5 curved dashboard binnacle opening."""
    r = min(r_corner, hu * 0.14, abs(bot_v - (-0.005)) * 0.30)
    pts = []
    # Top arch: left (-hu) -> right (+hu)
    for k in range(n_top + 1):
        u = -hu + 2.0 * hu * k / n_top
        pts.append((u, cluster_outer_top(u) - top_inset))
    # Right lower arc: from (hu, bot_v+r) [angle 0] down to (hu-r, bot_v) [angle -pi/2]
    cxr, czr = hu - r, bot_v + r
    for k in range(1, n_corner + 1):
        a = -0.5 * math.pi * k / n_corner
        pts.append((cxr + r * math.cos(a), czr + r * math.sin(a)))
    # Bottom edge: from (hu-r, bot_v) leftwards to (-hu+r, bot_v)
    for k in range(1, n_bot + 1):
        u = (hu - r) - (2.0 * (hu - r)) * k / (n_bot + 1)
        pts.append((u, bot_v))
    # Bottom-left arc: from (-hu+r, bot_v) [angle -pi/2] to (-hu, bot_v+r) [angle -pi]
    cxl = -hu + r
    for k in range(1, n_corner + 1):
        a = -0.5 * math.pi - 0.5 * math.pi * k / n_corner
        pts.append((cxl + r * math.cos(a), czr + r * math.sin(a)))
    return pts


def add_bevel_ring_bezier(bm, pts_2d, profile_oz, mat_idx=0, closed=True):
    """Loft a 2D closed contour (u,v) through an (o, inset) profile list to form a sculpted 3D bezel frame.
    profile_oz: list of (o, inset_u_v) where inset shrinks contour outward/inward smoothly.
    """
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n = len(pts_2d)
    rings = []
    # compute centroid for inward normal
    cu = sum(p[0] for p in pts_2d) / n
    cv = sum(p[1] for p in pts_2d) / n
    for (o, offset) in profile_oz:
        ring = []
        for (u, v) in pts_2d:
            # offset along outward unit radial from centroid (approx for rounded rect)
            rx, ry = u - cu, v - cv
            # distance to boundary projected
            L = math.hypot(rx, ry)
            if L > 1e-6:
                # compute normal from rounded rect box: push inward/outward within bounds
                du = u + (offset * (rx / L))
                dv = v + (offset * (ry / L))
            else:
                du, dv = u, v
            ring.append(bm.verts.new(cl_pt(du, dv, o)))
        rings.append(ring)
    nm = len(rings)
    for ir in range(nm):
        r0 = rings[ir]
        r1 = rings[(ir + 1) % nm]
        o0 = profile_oz[ir][0]
        o1 = profile_oz[(ir + 1) % nm][0]
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = mat_idx
            # planar-like UV
            f.loops[0][uv_layer].uv = ((pts_2d[i][0] + 0.14) / 0.28, (pts_2d[i][1] + 0.06) / 0.12)
            f.loops[1][uv_layer].uv = ((pts_2d[j][0] + 0.14) / 0.28, (pts_2d[j][1] + 0.06) / 0.12)
            f.loops[2][uv_layer].uv = ((pts_2d[j][0] + 0.14) / 0.28, (pts_2d[j][1] + 0.06) / 0.12)
            f.loops[3][uv_layer].uv = ((pts_2d[i][0] + 0.14) / 0.28, (pts_2d[i][1] + 0.06) / 0.12)


def make_circular_bezel_ring(name, parent, cu, cv, r_in, r_out, o_front, o_back,
                             bevel=0.0012, segments=40, mat=None, profile_style="chrome"):
    """Sculpted 3D circular bezel ring with beveled cross-section (not just flat cylinder)."""
    bm = bmesh.new()
    # Cross-section profile (r, o) going from back-inner -> back-outer -> front-outer -> front-inner -> back-inner
    r_mid = (r_in + r_out) * 0.5
    w = r_out - r_in
    bev = min(bevel, w * 0.36, (o_front - o_back) * 0.36)
    if profile_style == "chrome":
        prof = [
            (r_in, o_back),
            (r_out, o_back),
            (r_out, o_front - bev),
            (r_out - bev, o_front),
            (r_mid, o_front + 0.0008),
            (r_in + bev, o_front),
            (r_in, o_front - bev),
        ]
    elif profile_style == "satin_alu":
        prof = [
            (r_in, o_back),
            (r_out, o_back),
            (r_out, o_front),
            (r_out - bev * 0.7, o_front + 0.0005),
            (r_in + bev * 0.7, o_front + 0.0005),
            (r_in, o_front),
        ]
    else:
        # matte rounded plastic bezel
        prof = [
            (r_in, o_back),
            (r_out, o_back),
            (r_out, o_front - bev),
            (r_out - bev, o_front),
            (r_in + bev, o_front),
            (r_in, o_front - bev),
        ]
    rings = []
    for (r, o) in prof:
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            ring.append(bm.verts.new(cl_pt(cu + r * math.cos(a), cv + r * math.sin(a), o)))
        rings.append(ring)
    nm = len(rings)
    for ir in range(nm):
        r0 = rings[ir]
        r1 = rings[(ir + 1) % nm]
        for k in range(segments):
            kn = (k + 1) % segments
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    return make_mesh_obj(name, bm, mat, parent, smooth=True)


def make_needle(name, parent, cu, cv, o_needle, length, tail, width_base, hub_r,
                thickness=0.0012, mat=None, hub_mat=None, style="classic"):
    """3D sculpted needle centered at local (cu, cv, o_needle), pointing UP (+Z_bl = +Y_gltf)."""
    bm = bmesh.new()
    # Tapered 3D blade cross-section along Z_bl from -tail to +length
    pts_z = [-tail, -tail * 0.25, length * 0.45, length * 0.86, length]
    widths = [width_base * 0.72, width_base * 0.95, width_base * 0.68, width_base * 0.38, max(0.0005, width_base * 0.14)]
    thicks = [thickness * 0.55, thickness * 1.0, thickness * 0.85, thickness * 0.60, thickness * 0.35]
    rings = []
    for z, w, t in zip(pts_z, widths, thicks):
        # 6-point diamond/lenticular cross-section for crisp automotive pointer facets
        y0 = 0.0  # blade sits centered at y=0 in needle local space
        ring = [
            bm.verts.new((-w * 0.5, y0, z)),
            bm.verts.new((0.0, y0 - t * 0.5, z)),
            bm.verts.new((w * 0.5, y0, z)),
            bm.verts.new((0.0, y0 + t * 0.55, z)),
        ]
        rings.append(ring)
    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = 0
    # Cap ends
    bm.faces.new(rings[0][::-1]).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    # Central hub cap cylinder sitting on top of blade near o=+0.0005
    hub_segs = 20
    hub_o0 = -thickness * 0.45
    hub_o1 = thickness * 1.15
    v_bot = [bm.verts.new(cl_pt(hub_r * math.cos(2 * math.pi * k / hub_segs),
                                hub_r * math.sin(2 * math.pi * k / hub_segs), hub_o0)) for k in range(hub_segs)]
    v_mid = [bm.verts.new(cl_pt(hub_r * 0.96 * math.cos(2 * math.pi * k / hub_segs),
                                hub_r * 0.96 * math.sin(2 * math.pi * k / hub_segs), hub_o1 - hub_r * 0.22)) for k in range(hub_segs)]
    v_top = [bm.verts.new(cl_pt(hub_r * 0.68 * math.cos(2 * math.pi * k / hub_segs),
                                hub_r * 0.68 * math.sin(2 * math.pi * k / hub_segs), hub_o1)) for k in range(hub_segs)]
    for k in range(hub_segs):
        kn = (k + 1) % hub_segs
        f1 = bm.faces.new((v_bot[k], v_bot[kn], v_mid[kn], v_mid[k]))
        f1.material_index = 1
        f2 = bm.faces.new((v_mid[k], v_mid[kn], v_top[kn], v_top[k]))
        f2.material_index = 1
    f_top = bm.faces.new(v_top)
    f_top.material_index = 1
    f_bot = bm.faces.new(v_bot[::-1])
    f_bot.material_index = 1

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if mat:
        mesh.materials.append(mat)
    if hub_mat:
        mesh.materials.append(hub_mat)
    obj = bpy.data.objects.new(name, mesh)
    # Location in cluster local Blender coords: (cu, -o_needle, cv)
    obj.location = Vector((cu, -o_needle, cv))
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_dial_face_plate(parent, mat_dial, o_plane=-0.0016, u_half=0.136, v_half=0.050):
    """Planar dial face plate mapped cleanly [0,1]x[0,1] onto FACE_W x FACE_H."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Subdivide slightly for clean normals/lighting (4x2 grid)
    nu, nv = 4, 2
    verts = []
    uvs = []
    for j in range(nv + 1):
        row = []
        row_uv = []
        v = -v_half + (2 * v_half) * j / nv
        for i in range(nu + 1):
            u = -u_half + (2 * u_half) * i / nu
            row.append(bm.verts.new(cl_pt(u, v, o_plane)))
            # Blender UV (0,0 bottom-left -> glTF (0,1) bottom-left; top gets v=1 -> glTF v=0 top-left)
            row_uv.append(((u + FACE_W * 0.5) / FACE_W, (v + FACE_H * 0.5) / FACE_H))
        verts.append(row)
        uvs.append(row_uv)
    for j in range(nv):
        for i in range(nu):
            # Winding so normal faces -Y_bl (+Z_gltf toward driver): BL -> BR -> TR -> TL
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.loops[0][uv_layer].uv = uvs[j][i]
            f.loops[1][uv_layer].uv = uvs[j][i + 1]
            f.loops[2][uv_layer].uv = uvs[j + 1][i + 1]
            f.loops[3][uv_layer].uv = uvs[j + 1][i]
    bm.normal_update()
    mesh = bpy.data.meshes.new("Dial_Face_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_dial)
    obj = bpy.data.objects.new("Dial_Face", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def make_mfd_screen(parent, name, cu, cv, o_screen, width, height, mat_screen):
    """Clean screen quad object named Cluster_MFD_Screen centered at (cu, cv, o_screen),
    local geometry centered at (0,0,0) in X-Z_bl plane facing -Y_bl (+Z_gltf), UV [0,1]x[0,1].
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    # Local vertices (x, y=0, z) where local +Z = up, normal -Y = toward driver
    v_bl = bm.verts.new((-hw, 0.0, -hh))
    v_br = bm.verts.new((+hw, 0.0, -hh))
    v_tr = bm.verts.new((+hw, 0.0, +hh))
    v_tl = bm.verts.new((-hw, 0.0, +hh))
    f = bm.faces.new((v_bl, v_br, v_tr, v_tl))
    f.loops[0][uv_layer].uv = (0.0, 0.0)
    f.loops[1][uv_layer].uv = (1.0, 0.0)
    f.loops[2][uv_layer].uv = (1.0, 1.0)
    f.loops[3][uv_layer].uv = (0.0, 1.0)
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_screen)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((cu, -o_screen, cv))
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def make_rounded_box_bezel(name, parent, cu, cv, w, h, r, o_front, o_back, depth_bevel, mat):
    """Sculpted rounded-rectangle bezel frame (for MFD surround, digital cockpit frame, etc.)."""
    bm = bmesh.new()
    # Outer contour at back, outer at front-bevel, bevel-in, inner at front-bevel, inner at back
    n_outer = 28
    bm_p = []
    outer = rounded_rect_points(w * 0.5, h * 0.5, r, n_corner=4)
    inner_inset = min(w, h) * 0.11
    inner = rounded_rect_points(w * 0.5 - inner_inset, h * 0.5 - inner_inset, max(0.002, r - inner_inset * 0.6), n_corner=4)
    # build frame ring loft
    make_ring_loft(bm, cu, cv, outer, inner, o_front, o_back, depth_bevel)
    return make_mesh_obj(name, bm, mat, parent, smooth=True)


def make_ring_loft(bm, cu, cv, outer_pts, inner_pts, o_front, o_back, bevel=0.0012):
    """Loft an annular frame between outer_pts and inner_pts in depth with bevel."""
    uv_layer = bm.loops.layers.uv.new("UVMap")
    if len(inner_pts) != len(outer_pts):
        def _resample(pts, n):
            m = len(pts)
            res = []
            for k in range(n):
                t = k * m / n
                i0 = int(math.floor(t)) % m
                t0 = t - math.floor(t)
                i1 = (i0 + 1) % m
                res.append((pts[i0][0] * (1 - t0) + pts[i1][0] * t0,
                            pts[i0][1] * (1 - t0) + pts[i1][1] * t0))
            return res
        n = max(len(outer_pts), len(inner_pts))
        outer_pts = _resample(outer_pts, n)
        inner_pts = _resample(inner_pts, n)
    n = len(outer_pts)
    # 6 cross-section layers around the frame:
    # 0: outer back, 1: outer mid-back, 2: outer front-bevel, 3: outer front, 4: inner front, 5: inner front-bevel, 6: inner back
    # Simpler clean 4-wall loft:
    def mk_ring(pts, off_ratio, o):
        ring = []
        for (u, v) in pts:
            # interpolate from outer to inner if off_ratio > 0
            ring.append(None)
        return ring
    # Build explicit layer contours: (outer contour, inner contour, o, bevel_shift)
    def shift_pts(pts, duv):
        return [(u + duv, v + duv) for (u, v) in pts]

    # Use radial centroid interpolation outer->inner
    def blend_pts(pts_a, pts_b, t):
        return [(a[0] * (1 - t) + b[0] * t, a[1] * (1 - t) + b[1] * t) for a, b in zip(pts_a, pts_b)]

    layers = [
        (outer_pts, o_back),
        (outer_pts, o_front - bevel),
        (blend_pts(outer_pts, inner_pts, 0.14), o_front),
        (blend_pts(outer_pts, inner_pts, 0.86), o_front),
        (inner_pts, o_front - bevel),
        (inner_pts, o_back),
    ]
    rings = []
    for (pts, o) in layers:
        ring = [bm.verts.new(cl_pt(cu + u, cv + v, o)) for (u, v) in pts]
        rings.append(ring)
    for ir in range(len(rings)):
        r0 = rings[ir]
        r1 = rings[(ir + 1) % len(rings)]
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            # basic UV
            f.loops[0][uv_layer].uv = ((i) / n, ir / len(rings))
            f.loops[1][uv_layer].uv = ((i + 1) / n, ir / len(rings))
            f.loops[2][uv_layer].uv = ((i + 1) / n, (ir + 1) / len(rings))
            f.loops[3][uv_layer].uv = ((i) / n, (ir + 1) / len(rings))


def make_glass_lens(parent, mat_glass, u_half=0.134, v_half=0.049, o=0.0115, curve=0.004):
    """Subtle curved protective anti-glare glass lens inside binnacle bezel."""
    bm = bmesh.new()
    nu, nv = 14, 8
    verts = []
    for j in range(nv + 1):
        v = -v_half + (2 * v_half) * j / nv
        row = []
        for i in range(nu + 1):
            u = -u_half + (2 * u_half) * i / nu
            # subtle cylindrical crown along width for realistic lens reflections
            un = u / u_half
            vn = v / v_half
            oo = o + curve * max(0.0, 1.0 - un * un * 0.75 - vn * vn * 0.55)
            row.append(bm.verts.new(cl_pt(u, v, oo)))
        verts.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    return make_mesh_obj("Cluster_Glass_Lens", bm, mat_glass, parent, smooth=True)


def make_cylinder_stalk(name, parent, u, v, o0, o1, radius, mat):
    bm = bmesh.new()
    segs = 12
    r0 = [bm.verts.new(cl_pt(u + radius * math.cos(2 * math.pi * k / segs),
                             v + radius * math.sin(2 * math.pi * k / segs), o0)) for k in range(segs)]
    r1 = [bm.verts.new(cl_pt(u + radius * 0.86 * math.cos(2 * math.pi * k / segs),
                             v + radius * 0.86 * math.sin(2 * math.pi * k / segs), o1)) for k in range(segs)]
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(r1)
    bm.faces.new(r0[::-1])
    return make_mesh_obj(name, bm, mat, parent, smooth=True)


def make_hex_bolt(name, parent, u, v, o, radius=0.0030, height=0.0024, mat=None):
    """Machined billet 3D hex bolt head centered at (u,v,o) protruding +o."""
    bm = bmesh.new()
    segs = 6
    r0 = [bm.verts.new(cl_pt(u + radius * math.cos(2 * math.pi * k / segs),
                             v + radius * math.sin(2 * math.pi * k / segs), o)) for k in range(segs)]
    r1 = [bm.verts.new(cl_pt(u + radius * 0.86 * math.cos(2 * math.pi * k / segs),
                             v + radius * 0.86 * math.sin(2 * math.pi * k / segs), o + height)) for k in range(segs)]
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(r1)
    return make_mesh_obj(name, bm, mat, parent, smooth=False)


def make_square_box(name, parent, cu, cv, o, size_u, size_v, depth_o, mat):
    bm = bmesh.new()
    # box from o - depth_o to o
    p0 = cl_pt(cu - size_u * 0.5, cv - size_v * 0.5, o - depth_o)
    p1 = cl_pt(cu + size_u * 0.5, cv - size_v * 0.5, o - depth_o)
    p2 = cl_pt(cu + size_u * 0.5, cv + size_v * 0.5, o - depth_o)
    p3 = cl_pt(cu - size_u * 0.5, cv + size_v * 0.5, o - depth_o)
    p4 = p0 + Vector((0, -depth_o, 0))
    p5 = p1 + Vector((0, -depth_o, 0))
    p6 = p2 + Vector((0, -depth_o, 0))
    p7 = p3 + Vector((0, -depth_o, 0))
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
    faces = [
        (0, 1, 2, 3), (7, 6, 5, 4),
        (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0),
    ]
    for q in faces:
        bm.faces.new([vs[i] for i in q])
    return make_mesh_obj(name, bm, mat, parent, smooth=False)


# ============================================================================
# EXPORT & VALIDATION HELPERS
# ============================================================================

def audit_glb(path):
    data = open(path, "rb").read()
    size_mib = len(data) / 1048576.0
    jlen = struct.unpack_from("<I", data, 12)[0]
    jbytes = data[20:20 + jlen]
    j = json.loads(jbytes.decode("utf-8"))
    cyr = bool(re.search(r"[\u0400-\u04FF]", jbytes.decode("utf-8", errors="ignore")))
    draco = any("draco" in e.lower() for e in (j.get("extensionsUsed", []) + j.get("extensionsRequired", [])))
    webp = any("webp" in e.lower() for e in (j.get("extensionsUsed", []) + j.get("extensionsRequired", [])))
    sof2 = 0
    for img in j.get("images", []):
        mime = (img.get("mimeType") or "").lower()
        if mime == "image/webp":
            webp = True
    print(f"[AUDIT] {os.path.basename(path):36s} {size_mib*1024:7.1f} KiB | nodes={len(j.get('nodes',[])):3d} "
          f"mats={len(j.get('materials',[])):2d} imgs={len(j.get('images',[]))} | SOF2={sof2} WebP={webp} Draco={draco} Cyr={cyr}")
    return j


def export_cluster_glb(root_obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    root_obj.select_set(True)
    for ch in root_obj.children_recursive:
        ch.hide_viewport = False
        ch.hide_render = False
        ch.select_set(True)
    bpy.context.view_layer.objects.active = root_obj
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
        export_yup=True,
    )
    return audit_glb(filepath)


def cleanup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ============================================================================
# CLUSTER BUILDERS
# ============================================================================

def _build_common_assets(style):
    """Create shared textures/materials per cluster style (NO milky glass overlay - crisp dark contrast)."""
    if style == "stock":
        dial_tex = gen_stock_dial_texture()
        mfd_tex = gen_stock_mfd_texture()
        m_dial = make_mat("cluster_dial_stock", (1, 1, 1, 1), 0.0, 0.22,
                          emission=(1.0, 1.0, 1.0), emission_strength=0.95,
                          base_tex=dial_tex, emission_tex=dial_tex)
        m_mfd = make_mat("cluster_telemetry_screen", (1, 1, 1, 1), 0.0, 0.16,
                         emission=(1.0, 1.0, 1.0), emission_strength=1.35,
                         base_tex=mfd_tex, emission_tex=mfd_tex)
        grain = _save_image(_make_grain_normal(256, 1.1, 77), "grain_normal.png", "PNG")
        m_surround = make_mat("cluster_surround_matte", (0.015, 0.016, 0.018, 1), 0.0, 0.62,
                              normal_tex=grain)
        m_ring = make_mat("cluster_chrome_ring", (0.94, 0.96, 0.99, 1), 1.0, 0.05, coat=0.4)
        m_needle = make_mat("needle_glow_red", (0.95, 0.08, 0.05, 1), 0.1, 0.25,
                            emission=(1.0, 0.10, 0.04), emission_strength=2.3)
        m_hub = make_mat("needle_hub_dark", (0.04, 0.045, 0.05, 1), 0.7, 0.25)
        m_stalk = make_mat("cluster_stalk_black", (0.025, 0.026, 0.03, 1), 0.15, 0.35)
        return dict(dial=m_dial, mfd=m_mfd, surround=m_surround, ring=m_ring,
                    needle=m_needle, hub=m_hub, stalk=m_stalk)

    if style == "sport_r36":
        dial_tex = gen_sport_r36_dial_texture()
        mfd_tex = gen_sport_r36_mfd_texture()
        m_dial = make_mat("cluster_dial_sport_r36", (1, 1, 1, 1), 0.05, 0.20,
                          emission=(0.9, 0.94, 1.0), emission_strength=0.62,
                          base_tex=dial_tex, emission_tex=dial_tex)
        m_mfd = make_mat("cluster_telemetry_screen", (1, 1, 1, 1), 0.0, 0.15,
                         emission=(1.0, 1.0, 1.0), emission_strength=1.25,
                         base_tex=mfd_tex, emission_tex=mfd_tex)
        grain = _save_image(_make_grain_normal(256, 1.0, 88), "grain_normal.png", "PNG")
        m_surround = make_mat("cluster_surround_carbon", (0.03, 0.035, 0.042, 1), 0.15, 0.32,
                              normal_tex=grain)
        brushed = _save_image(_make_brushed_metal_tex(256), "brushed_alu.png", "PNG")
        m_ring = make_mat("cluster_satin_aluminum_ring", (1, 1, 1, 1), 0.94, 0.22, base_tex=brushed)
        m_needle = make_mat("needle_glow_rblue", (0.04, 0.42, 1.0, 1), 0.45, 0.18,
                            emission=(0.06, 0.52, 1.0), emission_strength=2.5)
        m_hub = make_mat("needle_hub_titanium", (0.12, 0.14, 0.18, 1), 0.85, 0.22)
        m_stalk = make_mat("cluster_stalk_alu", (0.55, 0.58, 0.63, 1), 0.9, 0.25)
        return dict(dial=m_dial, mfd=m_mfd, surround=m_surround, ring=m_ring,
                    needle=m_needle, hub=m_hub, stalk=m_stalk)

    if style == "digital_cockpit":
        scr_tex = gen_digital_cockpit_screen_texture()
        carbon_tex = _save_image(_make_carbon_tile(512), "carbon_twill.png", "JPEG")
        grain = _save_image(_make_grain_normal(256, 0.9, 99), "grain_normal.png", "PNG")
        m_screen = make_mat("cluster_telemetry_screen", (1, 1, 1, 1), 0.0, 0.12,
                            emission=(1.0, 1.0, 1.0), emission_strength=1.35,
                            base_tex=scr_tex, emission_tex=scr_tex)
        m_surround = make_mat("cluster_surround_carbon", (1, 1, 1, 1), 0.15, 0.28, base_tex=carbon_tex)
        m_dark_chrome = make_mat("cluster_dark_chrome_trim", (0.16, 0.18, 0.21, 1), 0.96, 0.16, coat=0.5)
        # Opaque satin-black inner lip (no translucent alpha haze over the screen!)
        m_glass_bezel = make_mat("cluster_dark_glass", (0.010, 0.012, 0.016, 1.0), 0.25, 0.18, coat=0.35)
        m_led_green = make_mat("shift_led_green", (0.1, 0.95, 0.25, 1), 0.0, 0.2, emission=(0.08, 1.0, 0.22), emission_strength=2.6)
        m_led_amber = make_mat("shift_led_amber", (1.0, 0.62, 0.05, 1), 0.0, 0.2, emission=(1.0, 0.58, 0.04), emission_strength=2.6)
        m_led_red = make_mat("shift_led_red", (1.0, 0.10, 0.05, 1), 0.0, 0.2, emission=(1.0, 0.08, 0.03), emission_strength=2.8)
        m_needle = make_mat("needle_glow_cyan", (0.12, 0.72, 1.0, 1), 0.3, 0.2,
                            emission=(0.15, 0.78, 1.0), emission_strength=2.2)
        m_hub = make_mat("needle_hub_dark", (0.08, 0.10, 0.14, 1), 0.9, 0.2)
        return dict(screen=m_screen, surround=m_surround, dark_chrome=m_dark_chrome,
                    glass_bezel=m_glass_bezel,
                    led_green=m_led_green, led_amber=m_led_amber, led_red=m_led_red,
                    needle=m_needle, hub=m_hub)

    # motorsport_race
    dial_tex = gen_motorsport_race_dial_texture()
    lcd_tex = gen_motorsport_telemetry_texture()
    carbon_tex = _save_image(_make_carbon_tile(512), "carbon_twill.png", "JPEG")
    m_dial = make_mat("cluster_dial_motorsport", (1, 1, 1, 1), 0.05, 0.24,
                      emission=(1.0, 0.92, 0.78), emission_strength=0.62,
                      base_tex=dial_tex, emission_tex=dial_tex)
    m_lcd = make_mat("cluster_telemetry_screen", (1, 1, 1, 1), 0.0, 0.14,
                     emission=(1.0, 1.0, 1.0), emission_strength=1.35,
                     base_tex=lcd_tex, emission_tex=lcd_tex)
    m_carbon = make_mat("cluster_carbon", (1, 1, 1, 1), 0.16, 0.24, base_tex=carbon_tex, coat=0.45)
    m_billet = make_mat("cluster_billet_bolt", (0.86, 0.58, 0.16, 1), 0.95, 0.22)
    m_matte = make_mat("cluster_pod_matte", (0.022, 0.023, 0.026, 1), 0.05, 0.72)
    m_needle = make_mat("needle_glow_yellow", (1.0, 0.82, 0.05, 1), 0.1, 0.22,
                        emission=(1.0, 0.78, 0.04), emission_strength=2.4)
    m_hub = make_mat("needle_hub_billet", (0.10, 0.11, 0.13, 1), 0.88, 0.24)
    m_led_green = make_mat("shift_led_green", (0.1, 0.95, 0.25, 1), 0.0, 0.2, emission=(0.08, 1.0, 0.22), emission_strength=2.6)
    m_led_amber = make_mat("shift_led_amber", (1.0, 0.62, 0.05, 1), 0.0, 0.2, emission=(1.0, 0.58, 0.04), emission_strength=2.6)
    m_led_red = make_mat("shift_led_red", (1.0, 0.10, 0.05, 1), 0.0, 0.2, emission=(1.0, 0.08, 0.03), emission_strength=2.8)
    return dict(dial=m_dial, lcd=m_lcd, carbon=m_carbon, billet=m_billet, matte=m_matte,
                needle=m_needle, hub=m_hub, led_green=m_led_green, led_amber=m_led_amber, led_red=m_led_red)


def _make_cluster_root():
    root = bpy.data.objects.new("Cluster_Root", None)
    root.empty_display_size = 0.04
    ct, st = math.cos(CLUSTER_TILT_X), math.sin(CLUSTER_TILT_X)
    root.location = CLUSTER_BL_LOC + Vector((0.0, -ct, -st)) * CLUSTER_SHIFT_O
    root.rotation_euler = Euler((CLUSTER_TILT_X, 0.0, 0.0), "XYZ")
    bpy.context.scene.collection.objects.link(root)
    return root


def _add_shift_leds(parent, count, u_span, v_pos, o_pos, mats_cycle, size_u=0.0048, size_v=0.0036):
    """3D RGB LED shift-light bar along top of cluster."""
    for i in range(count):
        t = (i / max(count - 1, 1)) * 2.0 - 1.0
        u = t * (u_span * 0.5)
        frac = i / max(count - 1, 1)
        if frac < 0.55:
            mat = mats_cycle[0]
        elif frac < 0.80:
            mat = mats_cycle[1]
        else:
            mat = mats_cycle[2]
        make_square_box(f"ShiftLED_{i+1:02d}", parent, u, v_pos, o_pos, size_u, size_v, 0.003, mat)


def _add_arched_housing(root, mat, o_front=0.0060, o_back=-0.0095, bevel=0.0018):
    """Build sculpted arched surround bezel + closed back housing inside Passat B5.5 binnacle."""
    bm_h = bmesh.new()
    outer = arched_cluster_points(CLUSTER_HU_OUT, CLUSTER_BOT_OUT, top_inset=0.0)
    inner = arched_cluster_points(CLUSTER_HU_OUT - CLUSTER_RING_W, CLUSTER_BOT_OUT + CLUSTER_RING_W,
                                  top_inset=CLUSTER_RING_W)
    make_ring_loft(bm_h, 0.0, 0.0, outer, inner, o_front=o_front, o_back=o_back, bevel=bevel)
    # Back closed housing wall (inset inside contour)
    hu_b = CLUSTER_HU_OUT - 0.0015
    top_b = cluster_outer_top(hu_b) - 0.0025
    bot_b = CLUSTER_BOT_OUT + 0.0015
    corners = [(-hu_b, -0.004, -0.0105), (hu_b, -0.004, -0.0105),
               (hu_b, bot_b, -0.0105), (-hu_b, bot_b, -0.0105)]
    v_back = [bm_h.verts.new(cl_pt(u, v, o)) for (u, v, o) in corners]
    v_front = [bm_h.verts.new(cl_pt(u, v, -0.0010)) for (u, v, o) in corners]
    bm_h.faces.new(v_back[::-1])
    for k in range(4):
        kn = (k + 1) % 4
        bm_h.faces.new((v_back[k], v_back[kn], v_front[kn], v_front[k]))
    return make_mesh_obj("Bezel_Housing", bm_h, mat, root, smooth=True)


def _add_top_cowl_brow(root, mat, v_half=0.008, o_lo=0.0040, o_hi=0.0105):
    """Slim anti-glare upper brow hugging the arched outer contour without touching the dash roof."""
    bm_b = bmesh.new()
    top_pts = []
    nr = 15
    for idx in range(nr):
        u = CLUSTER_HU_OUT * 0.92 * (-1.0 + 2.0 * idx / (nr - 1))
        # keep brow above min dials / MFD (v >= v_half) and below cluster_outer_top(u)
        v_top = cluster_outer_top(u) - 0.0008
        v_bot = min(v_top - 0.0075, v_half)
        top_pts.append((u, v_top, v_bot))
    r_back = [bm_b.verts.new(cl_pt(u, vt, o_lo)) for (u, vt, vb) in top_pts]
    r_mid = [bm_b.verts.new(cl_pt(u, vt, o_hi - 0.0012)) for (u, vt, vb) in top_pts]
    r_lip = [bm_b.verts.new(cl_pt(u * 0.995, vt - 0.0015, o_hi)) for (u, vt, vb) in top_pts]
    r_in = [bm_b.verts.new(cl_pt(u * 0.985, vt - 0.0080, o_lo)) for (u, vt, vb) in top_pts]
    for i in range(nr - 1):
        bm_b.faces.new((r_back[i], r_back[i + 1], r_mid[i + 1], r_mid[i]))
        bm_b.faces.new((r_mid[i], r_mid[i + 1], r_lip[i + 1], r_lip[i]))
        bm_b.faces.new((r_lip[i], r_lip[i + 1], r_in[i + 1], r_in[i]))
    return make_mesh_obj("Bezel_TopCowl", bm_b, mat, root, smooth=True)


def build_stock_cluster():
    cleanup_scene()
    assets = _build_common_assets("stock")
    root = _make_cluster_root()

    # 1. Dial face plate with 1024x512 OEM cobalt-blue dial texture
    make_dial_face_plate(root, assets["dial"], o_plane=-0.0016)

    # 2. Sculpted arched outer matte bezel frame + back housing
    _add_arched_housing(root, assets["surround"], o_front=0.0060, o_back=-0.0095, bevel=0.0018)
    _add_top_cowl_brow(root, assets["surround"], v_half=0.0290)

    # 3. Highline polished chrome circular bezels around all 4 dials
    for nm, cu, cv in [("Bezel_Chrome_Tach", -0.0600, -0.0070), ("Bezel_Chrome_Speed", 0.0600, -0.0070)]:
        make_circular_bezel_ring(nm, root, cu, cv, 0.0302, 0.0334,
                                 o_front=0.0074, o_back=-0.0012, bevel=0.0014,
                                 segments=48, mat=assets["ring"], profile_style="chrome")
    for nm, cu, cv in [("Bezel_Chrome_Temp", -0.0154, 0.0175), ("Bezel_Chrome_Fuel", 0.0154, 0.0175)]:
        make_circular_bezel_ring(nm, root, cu, cv, 0.0108, 0.0134,
                                 o_front=0.0066, o_back=-0.0012, bevel=0.0009,
                                 segments=32, mat=assets["ring"], profile_style="chrome")

    # Sculpted dark bezel frame around center MFD
    make_rounded_box_bezel("Bezel_MFD_Frame", root, 0.0, -0.0185, 0.049, 0.046, 0.0060,
                           o_front=0.0056, o_back=-0.0015, depth_bevel=0.0012, mat=assets["surround"])

    # 4. Trip-reset / clock adjustment stalks inside lower frame
    make_cylinder_stalk("Stalk_Clock", root, -0.0310, -0.0365, 0.001, 0.0135, 0.0022, assets["stalk"])
    make_cylinder_stalk("Stalk_Trip", root, 0.0310, -0.0365, 0.001, 0.0135, 0.0022, assets["stalk"])

    # 5. Center FIS/MFA red dot-matrix screen (Cluster_MFD_Screen)
    make_mfd_screen(root, "Cluster_MFD_Screen", 0.0, -0.0185, o_screen=0.0020,
                    width=0.0440, height=0.0400, mat_screen=assets["mfd"])

    # 6. 3D pivotable needles authored pointing UP (+Y local, 12 o'clock)
    make_needle("Needle_RPM", root, -0.0600, -0.0070, o_needle=0.0018,
                length=0.0258, tail=0.0052, width_base=0.0024, hub_r=0.0030,
                thickness=0.0013, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Speed", root, 0.0600, -0.0070, o_needle=0.0018,
                length=0.0258, tail=0.0052, width_base=0.0024, hub_r=0.0030,
                thickness=0.0013, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Temp", root, -0.0154, 0.0175, o_needle=0.0016,
                length=0.0088, tail=0.0021, width_base=0.0014, hub_r=0.0016,
                thickness=0.0009, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Fuel", root, 0.0154, 0.0175, o_needle=0.0016,
                length=0.0088, tail=0.0021, width_base=0.0014, hub_r=0.0016,
                thickness=0.0009, mat=assets["needle"], hub_mat=assets["hub"])

    # NOTE: No translucent glass lens plane (keeps dials razor sharp & rich dark in Blender + GLES3).
    out_path = os.path.join(OUT_DIR, "passat3bg_stock.glb")
    export_cluster_glb(root, out_path)


def build_sport_r36_cluster():
    cleanup_scene()
    assets = _build_common_assets("sport_r36")
    root = _make_cluster_root()

    make_dial_face_plate(root, assets["dial"], o_plane=-0.0016)
    _add_arched_housing(root, assets["surround"], o_front=0.0062, o_back=-0.0095, bevel=0.0018)

    # Brushed satin aluminum trim rings around dials
    for nm, cu, cv in [("Bezel_Alu_Tach", -0.0600, -0.0070), ("Bezel_Alu_Speed", 0.0600, -0.0070)]:
        make_circular_bezel_ring(nm, root, cu, cv, 0.0302, 0.0336,
                                 o_front=0.0076, o_back=-0.0012, bevel=0.0013,
                                 segments=48, mat=assets["ring"], profile_style="satin_alu")
    for nm, cu, cv in [("Bezel_Alu_Temp", -0.0154, 0.0175), ("Bezel_Alu_Fuel", 0.0154, 0.0175)]:
        make_circular_bezel_ring(nm, root, cu, cv, 0.0108, 0.0135,
                                 o_front=0.0070, o_back=-0.0012, bevel=0.0009,
                                 segments=32, mat=assets["ring"], profile_style="satin_alu")

    make_rounded_box_bezel("Bezel_MFD_Frame", root, 0.0, -0.0185, 0.049, 0.046, 0.0060,
                           o_front=0.0060, o_back=-0.0015, depth_bevel=0.0012, mat=assets["ring"])

    make_cylinder_stalk("Stalk_Clock", root, -0.0310, -0.0365, 0.001, 0.0135, 0.0022, assets["stalk"])
    make_cylinder_stalk("Stalk_Trip", root, 0.0310, -0.0365, 0.001, 0.0135, 0.0022, assets["stalk"])

    make_mfd_screen(root, "Cluster_MFD_Screen", 0.0, -0.0185, o_screen=0.0021,
                    width=0.0440, height=0.0400, mat_screen=assets["mfd"])

    make_needle("Needle_RPM", root, -0.0600, -0.0070, o_needle=0.0020,
                length=0.0260, tail=0.0050, width_base=0.0022, hub_r=0.0029,
                thickness=0.0013, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Speed", root, 0.0600, -0.0070, o_needle=0.0020,
                length=0.0260, tail=0.0050, width_base=0.0022, hub_r=0.0029,
                thickness=0.0013, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Temp", root, -0.0154, 0.0175, o_needle=0.0017,
                length=0.0088, tail=0.0020, width_base=0.0013, hub_r=0.0015,
                thickness=0.0009, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Fuel", root, 0.0154, 0.0175, o_needle=0.0017,
                length=0.0088, tail=0.0020, width_base=0.0013, hub_r=0.0015,
                thickness=0.0009, mat=assets["needle"], hub_mat=assets["hub"])

    out_path = os.path.join(OUT_DIR, "passat3bg_sport_r36.glb")
    export_cluster_glb(root, out_path)


def build_digital_cockpit():
    cleanup_scene()
    assets = _build_common_assets("digital_cockpit")
    root = _make_cluster_root()

    # 1. Carbon surround backing + arched housing
    _add_arched_housing(root, assets["surround"], o_front=0.0052, o_back=-0.0095, bevel=0.0018)

    # 2. Brushed dark-chrome slim outer trim ring
    bm_tr = bmesh.new()
    outer_t = arched_cluster_points(CLUSTER_HU_OUT - 0.0008, CLUSTER_BOT_OUT + 0.0008, top_inset=0.0004)
    inner_t = arched_cluster_points(CLUSTER_HU_OUT - 0.0034, CLUSTER_BOT_OUT + 0.0034, top_inset=0.0030)
    make_ring_loft(bm_tr, 0.0, 0.0, outer_t, inner_t, o_front=0.0072, o_back=0.0018, bevel=0.0011)
    make_mesh_obj("Bezel_DarkChromeTrim", bm_tr, assets["dark_chrome"], root, smooth=True)

    # 3. Inner satin-black opaque frame lip (clean dark border around arched screen, zero alpha haze)
    bm_gb = bmesh.new()
    outer_g = arched_cluster_points(CLUSTER_HU_OUT - 0.0040, CLUSTER_BOT_OUT + 0.0040, top_inset=0.0038)
    inner_g = arched_cluster_points(CLUSTER_HU_OUT - 0.0074, CLUSTER_BOT_OUT + 0.0074, top_inset=0.0070)
    make_ring_loft(bm_gb, 0.0, 0.0, outer_g, inner_g, o_front=0.0058, o_back=0.0005, bevel=0.0010)
    make_mesh_obj("Bezel_DarkGlassFrame", bm_gb, assets["glass_bezel"], root, smooth=True)

    # 4. Subtle top RGB shift-light LED bar (16 3D LEDs)
    make_square_box("ShiftLight_Housing", root, 0.0, 0.0228, 0.0056, 0.124, 0.0056, 0.0042, assets["dark_chrome"])
    _add_shift_leds(root, 16, u_span=0.110, v_pos=0.0228, o_pos=0.0082,
                    mats_cycle=(assets["led_green"], assets["led_amber"], assets["led_red"]),
                    size_u=0.0046, size_v=0.0026)

    # 5. Full-width Virtual Digital Cockpit screen (Cluster_MFD_Screen) - UV [0,1]x[0,1]
    # Physical screen: 0.204 m x 0.054 m centered at (0.0, -0.0125)
    make_mfd_screen(root, "Cluster_MFD_Screen", 0.0, -0.0125, o_screen=0.0018,
                    width=0.204, height=0.054, mat_screen=assets["screen"])

    # 6. Slim 3D digital arc pointer needles aligned to gauge centers on screen:
    #   left tach pixel (208,136) -> u=-0.0630, v=+0.0018; right speed pixel (816,136) -> u=+0.0632, v=+0.0018
    #   mini oil temp pixel (48,246) -> u=-0.0949, v=-0.0355; mini fuel pixel (976,246) -> u=+0.0899, v=-0.0355
    make_needle("Needle_RPM", root, -0.0630, 0.0018, o_needle=0.0032,
                length=0.0165, tail=0.0024, width_base=0.0010, hub_r=0.0013,
                thickness=0.0007, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Speed", root, 0.0632, 0.0018, o_needle=0.0032,
                length=0.0165, tail=0.0024, width_base=0.0010, hub_r=0.0013,
                thickness=0.0007, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Temp", root, -0.0949, -0.0355, o_needle=0.0032,
                length=0.0024, tail=0.0007, width_base=0.0006, hub_r=0.0007,
                thickness=0.0005, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Fuel", root, 0.0899, -0.0355, o_needle=0.0032,
                length=0.0024, tail=0.0007, width_base=0.0006, hub_r=0.0007,
                thickness=0.0005, mat=assets["needle"], hub_mat=assets["hub"])

    out_path = os.path.join(OUT_DIR, "passat3bg_digital_cockpit.glb")
    export_cluster_glb(root, out_path)


def build_motorsport_race_cluster():
    cleanup_scene()
    assets = _build_common_assets("motorsport_race")
    root = _make_cluster_root()

    # 1. Raw-carbon dial face plate with central 9000 rpm tach
    make_dial_face_plate(root, assets["dial"], o_plane=-0.0015)

    # 2. Sculpted raw-carbon racing pod housing (arched contour + closed housing)
    _add_arched_housing(root, assets["carbon"], o_front=0.0062, o_back=-0.0095, bevel=0.0018)

    # Deep anti-glare matte black upper hood hugging the arch
    _add_top_cowl_brow(root, assets["matte"], v_half=0.0300, o_lo=0.0040, o_hi=0.0100)

    # 3. Central billet bezel ring around tachometer + slim secondary gauge rings
    make_circular_bezel_ring("Bezel_Billet_Tach", root, 0.0, -0.0070, 0.0306, 0.0340,
                             o_front=0.0082, o_back=-0.0012, bevel=0.0012,
                             segments=48, mat=assets["billet"], profile_style="satin_alu")
    make_circular_bezel_ring("Bezel_Dark_Speed", root, -0.0760, 0.0015, 0.0168, 0.0192,
                             o_front=0.0064, o_back=-0.0012, bevel=0.0009,
                             segments=36, mat=assets["matte"], profile_style="matte")
    make_circular_bezel_ring("Bezel_Dark_Oil", root, 0.0760, 0.0040, 0.0144, 0.0166,
                             o_front=0.0062, o_back=-0.0012, bevel=0.0008,
                             segments=32, mat=assets["matte"], profile_style="matte")
    make_circular_bezel_ring("Bezel_Dark_Fuel", root, 0.0760, -0.0235, 0.0144, 0.0166,
                             o_front=0.0062, o_back=-0.0012, bevel=0.0008,
                             segments=32, mat=assets["matte"], profile_style="matte")

    # 4. Machined billet anodized hex bolts around carbon pod perimeter
    bolt_coords = [
        (-0.100, 0.0178), (-0.052, 0.0322), (0.000, 0.0348), (0.052, 0.0322), (0.100, 0.0178),
        (-0.1235, -0.0040), (0.1235, -0.0040),
        (-0.1235, -0.0250), (0.1235, -0.0250),
        (-0.096, -0.0425), (-0.048, -0.0438), (0.000, -0.0438), (0.048, -0.0438), (0.096, -0.0425),
    ]
    for idx, (bu, bv) in enumerate(bolt_coords):
        make_hex_bolt(f"Billet_Bolt_{idx+1:02d}", root, bu, bv, o=0.0064,
                      radius=0.0022, height=0.0022, mat=assets["billet"])

    # 5. Top LED shift-light strip (10 3D LEDs in slim channel above central tach)
    make_square_box("ShiftLight_Channel", root, 0.0, 0.0318, 0.0062, 0.088, 0.0038, 0.0038, assets["matte"])
    _add_shift_leds(root, 10, u_span=0.072, v_pos=0.0318, o_pos=0.0088,
                    mats_cycle=(assets["led_green"], assets["led_amber"], assets["led_red"]),
                    size_u=0.0042, size_v=0.0024)

    # 6. Compact telemetry LCD (Cluster_MFD_Screen) bottom-left
    make_mfd_screen(root, "Cluster_MFD_Screen", -0.0760, -0.0305, o_screen=0.0018,
                    width=0.060, height=0.021, mat_screen=assets["lcd"])
    make_rounded_box_bezel("Bezel_LCD_Frame", root, -0.0760, -0.0305, 0.0645, 0.0255, 0.0026,
                           o_front=0.0054, o_back=0.0005, depth_bevel=0.0008, mat=assets["matte"])

    # 7. Motorsport yellow 3D needles
    make_needle("Needle_RPM", root, 0.0, -0.0070, o_needle=0.0022,
                length=0.0262, tail=0.0060, width_base=0.0026, hub_r=0.0034,
                thickness=0.0014, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Speed", root, -0.0760, 0.0015, o_needle=0.0018,
                length=0.0144, tail=0.0034, width_base=0.0018, hub_r=0.0021,
                thickness=0.0011, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Temp", root, 0.0760, 0.0040, o_needle=0.0017,
                length=0.0122, tail=0.0028, width_base=0.0015, hub_r=0.0017,
                thickness=0.0009, mat=assets["needle"], hub_mat=assets["hub"])
    make_needle("Needle_Fuel", root, 0.0760, -0.0235, o_needle=0.0017,
                length=0.0122, tail=0.0028, width_base=0.0015, hub_r=0.0017,
                thickness=0.0009, mat=assets["needle"], hub_mat=assets["hub"])

    out_path = os.path.join(OUT_DIR, "passat3bg_motorsport_race.glb")
    export_cluster_glb(root, out_path)


def main():
    print("=== BUILDING VW PASSAT B5.5 (3BG) CLUSTERS ===")
    build_stock_cluster()
    build_sport_r36_cluster()
    build_digital_cockpit()
    build_motorsport_race_cluster()
    print("=== CLUSTERS COMPLETE ===")


if __name__ == "__main__":
    main()
