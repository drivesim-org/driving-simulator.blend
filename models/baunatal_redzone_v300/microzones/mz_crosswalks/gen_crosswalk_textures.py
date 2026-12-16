#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_crosswalk_textures.py -- High-resolution PBR texture generator for the
Baunatal Red-Zone Road-Edge & Intersection Micro-Details module (mz_crosswalks).

Generates strictly baseline SOF0 JPEG maps (diffuse sRGB, tangent-space normal
OpenGL +Y, roughness grayscale) at 512x512 in textures/:
  - mz_tactile_blister_{diff,nor,rough}.jpg   (DIN 32984 Noppenplatte 0.30 m grid)
  - mz_tactile_ribbed_{diff,nor,rough}.jpg    (DIN 32984 Rippenplatte 0.30 m grid)
  - mz_gully_cast_iron_{diff,nor,rough}.jpg   (Strassenablauf 500x300 cast-iron grate)
  - mz_granite_bollard_{diff,nor,rough}.jpg   (speckled dark granite / concrete post)

Strictly ASCII / English (zero Cyrillic).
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


def _save_baseline_jpeg(im, path, quality=86):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q = min(int(quality), 84)
    im.convert("RGB").save(path, format="JPEG", quality=q, optimize=False, progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert raw[:2] == b"\xff\xd8" and b"\xff\xc2" not in raw, f"Non-baseline JPEG: {path}"


def _height_to_normal(h, strength=1.6):
    """Convert 2D height array (float, ~[0,1]) to OpenGL tangent-space normal RGB."""
    h = h.astype(np.float64)
    # Sobel-like finite differences with wrap
    dcol = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    drow = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    # nx = -dH/du (u right), ny = +dH/drow (v up = image row down), nz = 1
    nx = -dcol * strength * h.shape[0] / 64.0
    ny = drow * strength * h.shape[0] / 64.0
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln
    ny /= ln
    nz /= ln
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _add_aggregate_noise(arr, rng, amp=5.0):
    """Subtle per-pixel + low-freq aggregate speckle on an RGB float array."""
    h, w, _ = arr.shape
    fine = rng.normal(0.0, amp, size=(h, w, 1))
    coarse = rng.normal(0.0, amp * 0.6, size=(h // 8, w // 8, 1))
    coarse = np.repeat(np.repeat(coarse, 8, axis=0), 8, axis=1)
    if coarse.shape[:2] != (h, w):
        coarse = coarse[:h, :w]
    return np.clip(arr + fine + coarse, 0, 255)


# ==============================================================================
# 1. Tactile Blister Slabs (DIN 32984 Noppenplatte, 2x2 plates, 8 mm joints)
# ==============================================================================

def gen_tactile_blister():
    W = 512
    rng = np.random.default_rng(101)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    diff = np.zeros((W, W, 3), dtype=np.float64)
    rough = np.zeros((W, W), dtype=np.float64)
    height = np.zeros((W, W), dtype=np.float64)

    # 2x2 plates, each 256 px representing 0.305 m
    tiles = 2
    tp = W // tiles
    joint = 5  # px dark concrete joint between slabs

    # Concrete base color (light warm white concrete for tactile pavers)
    base = np.array([196.0, 194.0, 186.0])
    diff[:, :] = base
    rough[:, :] = 0.82

    # Subtle concrete mottling
    mot = rng.normal(0, 5.5, size=(W // 4, W // 4))
    mot = np.repeat(np.repeat(mot, 4, axis=0), 4, axis=1)
    for c in range(3):
        diff[:, :, c] += mot

    # Grid of 6x6 domes per plate (DIN 32984)
    n_dome = 6
    dome_r_px = 13.5      # top dome radius ~ 27 px dia (~32 mm dia visual)
    dome_h = 1.0          # normalized height
    for ty in range(tiles):
        for tx in range(tiles):
            x0 = tx * tp
            y0 = ty * tp
            # brighten off-white tactile top area slightly, keep border darker concrete
            inner0 = 10
            inner1 = tp - 10
            # plate field is brightened
            diff[y0 + inner0:y0 + inner1, x0 + inner0:x0 + inner1] = (228.0, 227.0, 220.0)
            rough[y0 + inner0:y0 + inner1, x0 + inner0:x0 + inner1] = 0.70
            # subtle border shading (recessed joint bevel)
            for k in range(8):
                sh = 1.0 - (8 - k) * 0.055
                diff[y0 + inner0 - 1 - k, x0 + inner0 - 1 - k: x0 + inner1 + 1 + k] *= (sh * 0.6 + 0.4)
            # 6x6 dome studs
            xxs = xx[y0:y0 + tp, x0:x0 + tp]
            yys = yy[y0:y0 + tp, x0:x0 + tp]
            margin = (tp - (n_dome - 1) * 36) / 2.0
            for iy in range(n_dome):
                for ix in range(n_dome):
                    cx = x0 + margin + ix * 36 + (tp - 2 * margin - (n_dome - 1) * 36) * 0.5
                    cy = y0 + margin + iy * 36 + (tp - 2 * margin - (n_dome - 1) * 36) * 0.5
                    r2 = ((xxs - cx) ** 2 + (yys - cy) ** 2) / (dome_r_px ** 2)
                    m = r2 < 1.0
                    # dome height profile: truncated spherical cap
                    hgt = np.clip(1.0 - 0.55 * r2, 0.0, 1.0) ** 0.6
                    hgt = np.where(m, hgt, 0.0)
                    height[y0:y0 + tp, x0:x0 + tp] = np.maximum(height[y0:y0 + tp, x0:x0 + tp], hgt * 1.0)
                    # diffuse shading: directional light from top-left (-1,-1)
                    nx_ = (xxs - cx) / dome_r_px
                    ny_ = (yys - cy) / dome_r_px
                    nz_ = np.sqrt(np.clip(1.0 - 0.85 * (nx_ * nx_ + ny_ * ny_), 0.05, 1.0))
                    light = np.clip(0.72 + 0.34 * (-0.55 * nx_ - 0.55 * ny_) / nz_ * 0.55, 0.45, 1.15)
                    # shadow ring in the gap just outside dome
                    ring = (r2 >= 1.0) & (r2 < 1.55)
                    tile_sub = diff[y0:y0 + tp, x0:x0 + tp].copy()
                    shade = np.where(m, 222.0 * light, np.where(ring, 196.0, 1.0))
                    tile_sub *= np.where(m | ring, shade, 1.0)[:, :, None]
                    tile_sub[:, :, 2] *= np.where(m, 0.985, 1.0)
                    diff[y0:y0 + tp, x0:x0 + tp] = tile_sub
                    rough[y0:y0 + tp, x0:x0 + tp] = np.where(
                        m, 0.52 + 0.10 * r2, rough[y0:y0 + tp, x0:x0 + tp]
                    )
            # joints between tiles (dark grey mortar line)
            for k in range(joint):
                gy = y0 + k
                diff[gy, x0:x0 + tp] = (86.0, 84.0, 80.0)
                rough[gy, x0:x0 + tp] = 0.92
                gx = x0 + k
                diff[y0:y0 + tp, gx] = (86.0, 84.0, 80.0)
                rough[y0:y0 + tp, gx] = 0.92

    diff = _add_aggregate_noise(diff, rng, amp=3.2)
    # paint chipping/wear along plate edges
    wear = rng.random((W, W)) < 0.015
    diff[wear] *= 0.86
    nor = _height_to_normal(height, strength=2.4)
    rim = os.path.join(TEX_DIR, "mz_tactile_blister")
    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), rim + "_diff.jpg", 86)
    _save_baseline_jpeg(Image.fromarray(nor), rim + "_nor.jpg", 88)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), rim + "_rough.jpg", 84)
    return rim


# ==============================================================================
# 2. Tactile Ribbed Slabs (DIN 32984 Rippenplatte, ribs along V / image vertical)
# ==============================================================================

def gen_tactile_ribbed():
    W = 512
    rng = np.random.default_rng(202)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    diff = np.zeros((W, W, 3), dtype=np.float64)
    rough = np.zeros((W, W), dtype=np.float64)
    height = np.zeros((W, W), dtype=np.float64)

    tiles = 2
    tp = W // tiles
    joint = 5
    base = np.array([196.0, 194.0, 186.0])
    diff[:, :] = base
    rough[:, :] = 0.82

    mot = rng.normal(0, 5.0, size=(W // 4, W // 4))
    mot = np.repeat(np.repeat(mot, 4, axis=0), 4, axis=1)
    for c in range(3):
        diff[:, :, c] += mot

    n_ribs = 4
    rib_w = 24.0   # ~30 mm rib width
    rib_h = 1.0
    for ty in range(tiles):
        for tx in range(tiles):
            x0 = tx * tp
            y0 = ty * tp
            inner0 = 10
            inner1 = tp - 10
            # bright tactile field
            field = np.full((tp, tp, 3), 228.0)
            field[:, :, 2] = 220.0
            field_r = np.full((tp, tp), 0.70)
            field_h = np.zeros((tp, tp))
            # 4 longitudinal ribs along V (image vertical -> walking direction)
            pitch = (tp - 40) / float(n_ribs)
            for ir in range(n_ribs):
                cx = 20 + pitch * (ir + 0.5)
                # rib spans full height of plate with rounded ends
                dx = xx[y0:y0 + tp, x0:x0 + tp] - x0 - cx
                dy = np.abs(yy[y0:y0 + tp, x0:x0 + tp] - y0 - tp * 0.5)
                in_y = np.clip((tp * 0.5 - 18) - dy, 0, 1)
                # rounded rectangle profile: max of |dx| and end cap
                prof = np.clip(1.0 - (dx / (rib_w * 0.5)) ** 2, 0.0, 1.0) ** 0.55
                prof *= in_y
                m = prof > 0.02
                # lighting from left/top
                sh = np.clip(0.82 - 0.28 * (dx / (rib_w * 0.5)), 0.58, 1.08)
                shd = np.clip(0.55 + 0.45 * np.abs(dx / (rib_w * 0.5)), 0.55, 1.0)
                # groove shadow right next to rib
                groove = (np.abs(dx) >= rib_w * 0.5) & (np.abs(dx) < rib_w * 0.5 + 5.0) & (dy < tp * 0.5 - 12)
                for c in range(3):
                    val = np.where(m, 222.0 * sh, np.where(groove, 186.0, field[:, :, c]))
                    val = np.where(dy >= tp * 0.5 - 18, field[:, :, c] * 0.98, val)
                    field[:, :, c] = val
                field_h = np.maximum(field_h, prof * rib_h)
                field_r = np.where(m, 0.50 + 0.12 * (1.0 - prof), np.where(groove, 0.85, field_r))
            diff[y0 + inner0:y0 + inner1, x0 + inner0:x0 + inner1] = field[inner0:inner1, inner0:inner1]
            height[y0 + inner0:y0 + inner1, x0 + inner0:x0 + inner1] = field_h[inner0:inner1, inner0:inner1]
            rough[y0 + inner0:y0 + inner1, x0 + inner0:x0 + inner1] = field_r[inner0:inner1, inner0:inner1]
            # dark joint
            for k in range(joint):
                gy = y0 + k
                diff[gy, x0:x0 + tp] = (86.0, 84.0, 80.0)
                rough[gy, x0:x0 + tp] = 0.92
                gx = x0 + k
                diff[y0:y0 + tp, gx] = (86.0, 84.0, 80.0)
                rough[y0:y0 + tp, gx] = 0.92

    diff = _add_aggregate_noise(diff, rng, amp=3.0)
    nor = _height_to_normal(height, strength=2.4)
    rim = os.path.join(TEX_DIR, "mz_tactile_ribbed")
    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), rim + "_diff.jpg", 86)
    _save_baseline_jpeg(Image.fromarray(nor), rim + "_nor.jpg", 88)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), rim + "_rough.jpg", 84)
    return rim


# ==============================================================================
# 3. Cast-iron Stormwater Gully Grate (Strassenablauf 500 x 300 mm)
# ==============================================================================

def gen_gully_cast_iron():
    W = 512
    H = 512
    rng = np.random.default_rng(303)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    # U = along kerb (x, 500 mm), V = across (y, 300 mm) mapped square texture
    u = xx / float(W)
    v = yy / float(H)

    diff = np.zeros((H, W, 3), dtype=np.float64)
    rough = np.zeros((H, W), dtype=np.float64)
    height = np.zeros((H, W), dtype=np.float64)

    # Dark cavity background
    diff[:, :] = (18.0, 18.0, 20.0)
    rough[:, :] = 0.88
    height[:, :] = 0.0

    # Outer cast-iron frame border (u/v thickness ~ 0.065 in image coords)
    b = 0.070
    frame = (u < b) | (u > 1.0 - b) | (v < b) | (v > 1.0 - b)
    # inner bevelled lip ring
    lip = ((u >= b) & (u < b + 0.028) & (v >= b) & (v <= 1.0 - b)) | \
          ((u <= 1.0 - b) & (u > 1.0 - b - 0.028) & (v >= b) & (v <= 1.0 - b)) | \
          ((v >= b) & (v < b + 0.028) & (u >= b) & (u <= 1.0 - b)) | \
          ((v <= 1.0 - b) & (v > 1.0 - b - 0.028) & (u >= b) & (u <= 1.0 - b))
    frame_all = frame | lip
    diff[frame_all] = (86.0, 88.0, 92.0)
    rough[frame_all] = 0.52
    height[frame_all] = 0.85
    # bevel between frame and lip
    bev = ((u >= b) & (u < b + 0.012) & (v >= b) & (v <= 1.0 - b)) | \
          ((u <= 1.0 - b) & (u > 1.0 - b - 0.012) & (v >= b) & (v <= 1.0 - b)) | \
          ((v >= b) & (v < b + 0.012) & (u >= b) & (u <= 1.0 - b)) | \
          ((v <= 1.0 - b) & (v > 1.0 - b - 0.012) & (u >= b) & (u <= 1.0 - b))
    diff[bev] = (58.0, 60.0, 64.0)
    height[bev] = 0.55
    rough[bev] = 0.62

    # Inner grate field
    ib0 = b + 0.028
    ib1 = 1.0 - ib0
    inner = (u >= ib0) & (u <= ib1) & (v >= ib0) & (v <= ib1)
    # 7 longitudinal cast-iron bars along U (horizontal in image) with slots between
    n_bars = 7
    span_v = ib1 - ib0
    slot_w = 0.024
    bar_w = (span_v - (n_bars + 1) * slot_w) / float(n_bars)
    # default inner: cavity dark
    diff[inner] = (14.0, 14.0, 16.0)
    height[inner] = 0.0
    rough[inner] = 0.92
    # bars
    for i in range(n_bars):
        v0 = ib0 + slot_w + i * (bar_w + slot_w)
        v1 = v0 + bar_w
        bar = (u >= ib0 - 0.004) & (u <= ib1 + 0.004) & (v >= v0) & (v <= v1)
        # slightly darker along bar edges
        diff[bar] = (80.0, 82.0, 86.0)
        height[bar] = 0.72
        rough[bar] = 0.48
        # top bevel highlight (v near v0) and shadow (v near v1)
        hi = bar & (v < v0 + bar_w * 0.26)
        lo = bar & (v > v1 - bar_w * 0.26)
        diff[hi] = (104.0, 106.0, 110.0)
        diff[lo] = (58.0, 60.0, 64.0)
        height[hi] = 0.78
        height[lo] = 0.60
    # 2 transverse cross ribs at u ~ 0.31 and 0.69
    for cu in (0.31, 0.69):
        cr = (u >= cu - 0.016) & (u <= cu + 0.016) & (v >= ib0 - 0.006) & (v <= ib1 + 0.006)
        diff[cr] = (74.0, 76.0, 80.0)
        height[cr] = np.maximum(height[cr], 0.78)
        rough[cr] = 0.50
        cr_hi = cr & (u < cu - 0.008)
        diff[cr_hi] = (96.0, 98.0, 102.0)
    # 4 corner hex bolts on frame
    for bu in (0.042, 0.958):
        for bv in (0.11, 0.89):
            br = np.sqrt(((u - bu) * 1.0) ** 2 + ((v - bv) * 1.0) ** 2)
            bm = br < 0.024
            diff[bm] = (108.0, 110.0, 114.0)
            height[bm] = 0.98
            rough[bm] = 0.38
            # bolt slot cross dark
            slot = bm & ((np.abs(u - bu) < 0.004) | (np.abs(v - bv) < 0.004))
            diff[slot] = (46.0, 46.0, 48.0)
            height[slot] = 0.55

    # Cast-iron surface grain + subtle rust / road grime
    grain = rng.normal(0.0, 7.0, size=(H, W, 1))
    rust_n = rng.random((H // 16, W // 16))
    rust_n = np.repeat(np.repeat(rust_n, 16, axis=0), 16, axis=1)[:H, :W]
    rust_mask = (rust_n > 0.78).astype(np.float64) * 0.55
    # more grime near edges and slot edges
    edge_grime = np.clip(1.0 - np.minimum(np.minimum(u, 1.0 - u) / 0.18, np.minimum(v, 1.0 - v) / 0.18), 0, 1)
    rust_mask = np.clip(rust_mask + 0.22 * edge_grime * (0.5 + 0.5 * rust_n), 0.0, 0.75)
    rust_col = np.array([126.0, 84.0, 52.0])
    for c in range(3):
        diff[:, :, c] = diff[:, :, c] * (1.0 - rust_mask) + rust_col[c] * rust_mask + grain[:, :, 0]
    # slight sandy grit inside cavity slots
    grit = rng.random((H // 4, W // 4)) > 0.90
    grit = np.repeat(np.repeat(grit, 4, axis=0), 4, axis=1)[:H, :W]
    cavity = inner & (height < 0.05)
    diff[cavity & grit] = (56.0, 50.0, 42.0)
    rough = np.clip(rough + 0.12 * rust_mask, 0.0, 1.0)

    diff = np.clip(diff, 0, 255)
    nor = _height_to_normal(height, strength=2.8)
    rim = os.path.join(TEX_DIR, "mz_gully_cast_iron")
    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), rim + "_diff.jpg", 86)
    _save_baseline_jpeg(Image.fromarray(nor), rim + "_nor.jpg", 88)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), rim + "_rough.jpg", 84)
    return rim


# ==============================================================================
# 4. Granite Corner Bollard (speckled dark granite / weathered grey stone)
# ==============================================================================

def gen_granite_bollard():
    W = 512
    H = 512
    rng = np.random.default_rng(404)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)

    # Base weathered granite grey
    base = np.zeros((H, W, 3), dtype=np.float64)
    base[:, :] = (118.0, 120.0, 124.0)

    # Mineral speckle: fine mica/feldspar/quartz grains
    for scale, amp, col in ((1, 26.0, None), (2, 20.0, None), (3, 16.0, None)):
        gh = max(1, H // scale)
        gw = max(1, W // scale)
        n = rng.normal(0.0, amp, size=(gh, gw))
        n = np.repeat(np.repeat(n, scale, axis=0), scale, axis=1)[:H, :W]
        if n.shape != (H, W):
            pad = np.zeros((H, W))
            pad[:n.shape[0], :n.shape[1]] = n
            n = pad
        for c in range(3):
            base[:, :, c] += n * (1.0 if c < 2 else 1.04)
    # dark mica flecks
    flecks = rng.random((H, W)) < 0.055
    base[flecks] *= 0.52
    # bright quartz flecks
    quartz = rng.random((H, W)) < 0.030
    base[quartz] = np.clip(base[quartz] * 1.45 + 22.0, 0, 255)
    # subtle warm feldspar flecks
    feld = rng.random((H, W)) < 0.020
    base[feld] = np.clip(base[feld] + np.array([16.0, 8.0, -4.0]), 0, 255)

    # Low-frequency weathering clouding
    cloud = rng.normal(0.0, 10.0, size=(H // 32, W // 32))
    cloud = np.repeat(np.repeat(cloud, 32, axis=0), 32, axis=1)[:H, :W]
    base += cloud[:, :, None]

    # Vertical rain/soot streaking + moss/dirt near base (image bottom = bollard base)
    v = yy / float(H)
    streak = rng.normal(0.0, 1.0, size=(1, W))
    streak = np.convolve(streak[0], np.ones(5) / 5.0, mode="same").reshape(1, W, 1)
    base += streak * 8.0 * (0.3 + 0.7 * v[:, :, None])
    dirt = np.clip((v - 0.72) / 0.28, 0.0, 1.0) ** 1.4
    dirt_col = np.array([72.0, 70.0, 62.0])
    for c in range(3):
        base[:, :, c] = base[:, :, c] * (1.0 - 0.55 * dirt) + dirt_col[c] * 0.55 * dirt
    # Some greenish moss low patches
    moss = (np.clip((v - 0.84) / 0.16, 0, 1) * (rng.random((H, W)) > 0.35)).astype(np.float64)
    moss_col = np.array([72.0, 88.0, 52.0])
    for c in range(3):
        base[:, :, c] = base[:, :, c] * (1.0 - 0.25 * moss) + moss_col[c] * 0.25 * moss

    # Subtle chiseled hornfels/granite relief height
    height = rng.normal(0.0, 0.12, size=(H, W))
    height = np.clip(height + (base.mean(axis=2) - 120.0) / 400.0, -0.6, 0.6)
    rough = 0.68 + 0.12 * (rng.random((H // 8, W // 8)).repeat(8, axis=0).repeat(8, axis=1)[:H, :W] - 0.5)
    rough = np.clip(rough + 0.18 * dirt + 0.10 * moss, 0.45, 0.95)

    # A carved reflective white/silver band near top? Keep stone pure granite;
    # reflective band is separate geometry.
    diff = np.clip(base, 0, 255)
    nor = _height_to_normal(height, strength=1.2)
    rim = os.path.join(TEX_DIR, "mz_granite_bollard")
    _save_baseline_jpeg(Image.fromarray(diff.astype(np.uint8)), rim + "_diff.jpg", 88)
    _save_baseline_jpeg(Image.fromarray(nor), rim + "_nor.jpg", 88)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)), rim + "_rough.jpg", 84)
    return rim


def generate_all():
    os.makedirs(TEX_DIR, exist_ok=True)
    paths = {
        "tactile_blister": gen_tactile_blister(),
        "tactile_ribbed": gen_tactile_ribbed(),
        "gully": gen_gully_cast_iron(),
        "granite": gen_granite_bollard(),
    }
    for k, p in paths.items():
        sizes = []
        for suf in ("_diff.jpg", "_nor.jpg", "_rough.jpg"):
            fp = p + suf
            sizes.append(round(os.path.getsize(fp) / 1024.0, 1))
        print(f"[tex] {k}: {sizes} KiB total={sum(sizes):.1f} KiB")
    return paths


if __name__ == "__main__":
    generate_all()
