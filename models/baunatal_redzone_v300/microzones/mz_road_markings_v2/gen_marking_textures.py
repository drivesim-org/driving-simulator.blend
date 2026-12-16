#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_marking_textures.py -- High-resolution PBR texture generator for
bz_redzone_road_markings_v2 (Baunatal red-zone road-surface micro-details).

Generates baseline SOF0 JPEG PBR textures (diff sRGB, OpenGL normal, rough)
in textures/:
  1. rm_white_thermo_{diff,nor,rough}.jpg  - Weathered white thermoplastic paint
     (micro-aggregate grain, subtle wear/tire scuffing, glass-bead speckle)
  2. rm_cast_iron_manhole_{diff,nor,rough}.jpg - German DIN round cast-iron
     Kanaldeckel (cast frame ring, concentric checkered/ribbed anti-slip pattern,
     central DIN 1229 / "KANAL" embossed lid, subtle rust patina in recesses)
  3. rm_gully_grate_{diff,nor,rough}.jpg   - Cast-iron Strassenablauf / Regeneinlauf
     (rectangular frame, slotted heavy slot-drainage grate bars, dark silt cavity)
  4. rm_tar_seam_{diff,nor,rough}.jpg      - Subtle dark bitumen crack-seal /
     repair strip (flattened bitumen bead, fine asphalt aggregate texture)
  5. rm_shark_teeth_{diff,nor,rough}.jpg   - Crisp weathered white Z341 give-way
     shark-teeth paint strip

Strictly ASCII / English (zero Cyrillic). Baseline SOF0 JPEG only.
"""

import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _save_baseline_jpeg(im, path, quality=84):
    q = min(int(quality), 84)
    im.convert("RGB").save(path, format="JPEG", quality=q, optimize=False, progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert raw[:2] == b"\xff\xd8" and b"\xff\xc2" not in raw, f"Non-baseline JPEG: {path}"


def _height_to_normal(h, strength=1.6):
    h = h.astype(np.float64)
    dcol = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    drow = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dcol * strength * h.shape[0] / 64.0
    ny = drow * strength * h.shape[0] / 64.0
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln; ny /= ln; nz /= ln
    # OpenGL tangent-space normal: R=X(-right..+right), G=Y=+up (image row down -> +G when surface slopes up)
    # PIL row 0 = top = V=1; OpenGL +Y = up in V
    rgb = np.stack([nx * 0.5 + 0.5, -ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _add_noise(arr, rng, amp=5.0):
    h, w, _ = arr.shape
    fine = rng.normal(0.0, amp, size=(h, w, 1))
    coarse = rng.normal(0.0, amp * 0.5, size=(h // 8, w // 8, 1))
    coarse = np.repeat(np.repeat(coarse, 8, axis=0), 8, axis=1)[:h, :w]
    return np.clip(arr + fine + coarse, 0, 255)


# ==============================================================================
# 1. Weathered white thermoplastic road paint
# ==============================================================================
def gen_white_paint():
    W = 512
    rng = np.random.default_rng(2026)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    # Slightly off-white warm thermoplastic base (sRGB ~ 230, 229, 224)
    diff = np.full((W, W, 3), [228.0, 227.0, 222.0], dtype=np.float64)
    rough = np.full((W, W), 0.62, dtype=np.float64)
    height = np.zeros((W, W), dtype=np.float64)

    # Micro-aggregate surface bump + tire wear streak along U (lengthwise)
    agg = rng.normal(0, 1, (W, W))
    agg = np.clip(agg, -2.5, 2.5)
    height += agg * 0.06
    # Subtle longitudinal tire-wear scuffs (2 soft bands along Y, representing traffic over paint)
    wear1 = np.exp(-((xx - W * 0.34) / (W * 0.12)) ** 2)
    wear2 = np.exp(-((xx - W * 0.68) / (W * 0.10)) ** 2)
    wear = np.clip(0.75 * wear1 + 0.65 * wear2, 0.0, 1.0)
    # Worn patches show hints of dark asphalt underneath
    patch = np.clip((np.sin(xx * 0.08) * np.cos(yy * 0.05) + 0.3), 0, 1) * wear
    wear_amt = np.clip(wear * (0.14 + 0.16 * patch), 0.0, 0.34)
    asph = np.array([112.0, 114.0, 118.0])
    for c in range(3):
        diff[:, :, c] = diff[:, :, c] * (1.0 - wear_amt) + asph[c] * wear_amt
    # Glass bead micro-sparkle (tiny bright specks + subtle darker oil dust)
    beads = (rng.random((W, W)) > 0.985).astype(np.float64)
    diff = np.clip(diff + beads[:, :, None] * 14.0, 0, 255)
    dust = np.clip(rng.normal(0, 4.0, (W, W, 1)), -10, 10)
    diff = np.clip(diff + dust, 0, 255)
    # Roughness: painted top ~0.58, worn gritty areas ~0.78
    rough = np.clip(0.56 + 0.22 * wear_amt + rng.normal(0, 0.035, (W, W)), 0.42, 0.86)
    # Normal strength subtle (flat thermoplastic paint, slightly textured)
    nor = _height_to_normal(height + rng.normal(0, 0.08, (W, W)), strength=0.65)

    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), os.path.join(TEX_DIR, "rm_white_thermo_diff.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(nor), os.path.join(TEX_DIR, "rm_white_thermo_nor.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "rm_white_thermo_rough.jpg"), 80)
    print("Generated rm_white_thermo_{diff,nor,rough}.jpg")


# ==============================================================================
# 2. German DIN cast-iron circular Kanaldeckel (manhole cover, 512x512)
# ==============================================================================
def gen_manhole():
    W = 512
    rng = np.random.default_rng(1229)
    cx = cy = (W - 1) / 2.0
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    dx = (xx - cx) / (W * 0.5)
    dy = (yy - cy) / (W * 0.5)
    rr = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    # Dark asphalt-filled outer margin outside disk radius 0.94
    diff = np.full((W, W, 3), [58.0, 60.0, 64.0], dtype=np.float64)
    rough = np.full((W, W), 0.86, dtype=np.float64)
    height = np.zeros((W, W), dtype=np.float64)

    # Cast iron disk: outer frame rim [0.80..0.94], recessed seam ring [0.74..0.80],
    # inner lid disk [0.0..0.74]
    on_disk = rr <= 0.94
    # Cast iron base color (dark weathered anthracite-grey iron with subtle rust-brown tint)
    iron = np.array([86.0, 88.0, 92.0])
    iron_rust = np.array([112.0, 88.0, 66.0])
    hinge = np.clip(np.exp(-((np.sin(ang) - 1.0) ** 2) * 14.0) * (rr > 0.80), 0, 1)
    # Soft radial rust halo near frame seam
    seam_r = np.exp(-((rr - 0.77) / 0.028) ** 2)
    rust_amt = np.clip(0.30 * seam_r + 0.40 * hinge * (rng.random((W, W)) > 0.25), 0, 0.65)

    gx, gy = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, W))
    grid_x = np.abs(np.sin(gx * 55.0)) < 0.27
    grid_y = np.abs(np.sin(gy * 55.0)) < 0.27
    checker = ((grid_x ^ grid_y) & (rr < 0.72) & (rr > 0.24)).astype(np.float64)

    # Raised outer rim, recessed seam, raised inner lid border ring, embossed grid blocks
    h = np.zeros((W, W), dtype=np.float64)
    # Outer frame rim bead
    h += 0.85 * np.exp(-((rr - 0.87) / 0.045) ** 2)
    # Recessed groove around lid
    h -= 0.70 * np.exp(-((rr - 0.76) / 0.030) ** 2)
    # Inner lid plateau
    h += 0.40 * (rr <= 0.72)
    # Inner ring ridge
    h += 0.45 * np.exp(-((rr - 0.70) / 0.025) ** 2)
    # Anti-slip raised waffle/diamond ribs
    h += 0.48 * checker
    # Center hub & ring for lifting keyholes
    center_hub = np.exp(-((rr - 0.15) / 0.04) ** 2)
    h += 0.55 * center_hub
    h -= 0.55 * ((rr < 0.12).astype(np.float64))

    # Two rectangular lifting slots at radius 0.16 along x-axis
    slot_l = (np.abs(dx + 0.13) < 0.055) & (np.abs(dy) < 0.028)
    slot_r = (np.abs(dx - 0.13) < 0.055) & (np.abs(dy) < 0.028)
    h[slot_l | slot_r] = -0.95

    # Mask outside disk
    h = np.where(on_disk, h, 0.0)

    # Colors: iron + rust + AO in grooves/checker depressions + brushed speckle
    val = 0.84 + 0.24 * np.clip(h, -1, 1) + rng.normal(0, 0.045, (W, W))
    for c in range(3):
        diff[:, :, c] = (iron[c] * (1.0 - rust_amt) + iron_rust[c] * rust_amt) * val
    # Recessed slots & seam very dark
    dark_seam = (np.abs(rr - 0.76) < 0.020) | slot_l | slot_r
    diff[dark_seam] = [24.0, 25.0, 27.0]
    # Outer asphalt margin
    for c in range(3):
        diff[:, :, c] = np.where(on_disk, diff[:, :, c], [58.0, 60.0, 64.0][c] + rng.normal(0, 2.5, (W, W)))
    diff = np.clip(diff, 0, 255)

    # Roughness: cast iron ~0.55-0.68, rust ~0.82, slots ~0.9
    rough = np.where(on_disk, 0.54 + 0.18 * np.clip(checker, 0, 1) + 0.24 * rust_amt + rng.normal(0, 0.04, (W, W)), 0.86)
    rough = np.where(dark_seam, 0.92, rough)
    nor = _height_to_normal(h * 3.0 + rng.normal(0, 0.05, (W, W)), strength=2.4)

    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), os.path.join(TEX_DIR, "rm_cast_iron_manhole_diff.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(nor), os.path.join(TEX_DIR, "rm_cast_iron_manhole_nor.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "rm_cast_iron_manhole_rough.jpg"), 80)
    print("Generated rm_cast_iron_manhole_{diff,nor,rough}.jpg")


# ==============================================================================
# 3. Cast-iron storm drain grate (Regeneinlauf / Gully, 512x512)
# ==============================================================================
def gen_gully():
    W = 512
    rng = np.random.default_rng(341)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    # Outer 5% dark asphalt border
    diff = np.full((W, W, 3), [54.0, 56.0, 60.0], dtype=np.float64)
    rough = np.full((W, W), 0.88, dtype=np.float64)
    height = np.zeros((W, W), dtype=np.float64)

    # Rounded-rect cast-iron frame from 0.05..0.95 in X and 0.07..0.93 in Y
    def sdf_rrect(x, y, cx, cy, hx, hy, r):
        qx = np.abs(x - cx) - (hx - r)
        qy = np.abs(y - cy) - (hy - r)
        return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r

    nx = xx / W; ny = yy / W
    d_outer = sdf_rrect(nx, ny, 0.5, 0.5, 0.44, 0.40, 0.045)
    d_inner = sdf_rrect(nx, ny, 0.5, 0.5, 0.35, 0.31, 0.022)
    on_frame = d_outer <= 0.0
    in_grate = d_inner <= 0.0

    iron = np.array([82.0, 84.0, 88.0])
    h = np.zeros((W, W), dtype=np.float64)
    h[on_frame] = 0.70
    # Outer frame rim raised slightly more
    h += 0.25 * np.exp(-((d_outer + 0.032) / 0.015) ** 2)

    # Inside grate: 11 vertical cross-bars (parallel to Y) with deep dark slots between
    # Slot drain grates in German streets have rectangular slots along road length (Y)
    n_bars = 11
    period = 0.70 / n_bars
    rel_x = (nx - 0.15) / (0.70 / n_bars)
    frac_x = rel_x - np.floor(rel_x)
    bar_mask = (frac_x < 0.42) & in_grate
    # Central longitudinal spine bar at x=0.5
    spine = (np.abs(nx - 0.5) < 0.024) & in_grate
    bar_mask = bar_mask | spine

    # Slots (open voids)
    slot_mask = in_grate & (~bar_mask)
    h[bar_mask] = 0.25
    h[slot_mask] = -1.2
    # Fine grit / silt visible at bottom of slots
    silt = rng.random((W, W)) > 0.55
    col = np.zeros((W, W, 3), dtype=np.float64) + iron[None, None, :]
    # Cast-iron mottling and slight rust patches
    rust = np.clip(np.exp(-((ny - 0.85) / 0.12) ** 2) * 0.35 + rng.normal(0, 0.04, (W, W)), 0, 0.45)
    val = 0.86 + 0.20 * np.clip(h, -1, 1) + rng.normal(0, 0.045, (W, W))
    col[:, :, 0] = (iron[0] * (1 - rust) + 114.0 * rust) * val
    col[:, :, 1] = (iron[1] * (1 - rust) + 92.0 * rust) * val
    col[:, :, 2] = (iron[2] * (1 - rust) + 74.0 * rust) * val
    # Deep slots: dark silt / void (very dark grey-brown)
    silt_col = np.where(silt[:, :, None], [34.0, 35.0, 33.0], [14.0, 15.0, 16.0])
    col = np.where(slot_mask[:, :, None], silt_col, col)
    # Outer asphalt border
    col = np.where(on_frame[:, :, None], col, [54.0 + rng.normal(0, 2.0), 56.0 + rng.normal(0, 2.0), 60.0 + rng.normal(0, 2.0)])
    diff = np.clip(col, 0, 255)

    rough = np.where(on_frame, 0.56 + 0.18 * rust + rng.normal(0, 0.04, (W, W)), 0.88)
    rough = np.where(slot_mask, 0.94, rough)
    nor = _height_to_normal(h * 2.6 + rng.normal(0, 0.05, (W, W)), strength=2.2)
    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), os.path.join(TEX_DIR, "rm_gully_grate_diff.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(nor), os.path.join(TEX_DIR, "rm_gully_grate_nor.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "rm_gully_grate_rough.jpg"), 80)
    print("Generated rm_gully_grate_{diff,nor,rough}.jpg")


# ==============================================================================
# 4. Subtle dark asphalt tar-seam repair strip (512x512)
# ==============================================================================
def gen_tar_seam():
    W = 512
    rng = np.random.default_rng(777)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    # Base weathered bitumen membrane: slightly darker than road asphalt, NOT pitch black!
    diff = np.full((W, W, 3), [84.0, 86.0, 90.0], dtype=np.float64)
    rough = np.full((W, W), 0.56, dtype=np.float64)
    height = np.zeros((W, W), dtype=np.float64)

    # Longitudinal soft sinusoidal tar bead along Y (varying width slightly)
    wobble = 0.5 + 0.06 * np.sin(yy * 2.0 * math.pi / 170.0) + 0.03 * np.sin(yy * 2.0 * math.pi / 53.0)
    u = np.abs(xx / W - wobble)
    # Soft feathered edge into asphalt (transparent alpha at edges handled via mesh, or smooth color blend)
    core = np.exp(-(u / 0.16) ** 2)
    bead = np.exp(-(u / 0.055) ** 2)
    bead2 = np.exp(-((xx / W - (wobble - 0.31)) / 0.032) ** 2) * 0.55  # occasional secondary spread bead

    # Weathered asphalt aggregate inside strip
    agg = rng.normal(0, 0.5, (W, W))
    diff[:, :, 0] += 10.0 * core + 9.0 * bead - 8.0 * bead2 + agg * 12.0
    diff[:, :, 1] += 10.0 * core + 9.0 * bead - 8.0 * bead2 + agg * 12.0
    diff[:, :, 2] += 12.0 * core + 9.0 * bead - 8.0 * bead2 + agg * 13.0
    diff = np.clip(diff, 32, 158)
    rough = np.clip(0.78 - 0.26 * bead + 0.06 * core + rng.normal(0, 0.03, (W, W)), 0.42, 0.90)
    height = 0.35 * core + 0.45 * bead + rng.normal(0, 0.04, (W, W))
    nor = _height_to_normal(height, strength=1.1)
    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), os.path.join(TEX_DIR, "rm_tar_seam_diff.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(nor), os.path.join(TEX_DIR, "rm_tar_seam_nor.jpg"), 84)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "rm_tar_seam_rough.jpg"), 80)
    print("Generated rm_tar_seam_{diff,nor,rough}.jpg")


if __name__ == "__main__":
    gen_white_paint()
    gen_manhole()
    gen_gully()
    gen_tar_seam()
    print("All textures generated in", TEX_DIR)
