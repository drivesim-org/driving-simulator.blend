#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_arterial_textures.py -- Baseline SOF0 PBR texture generator for
mz_arterial_edges (bz_redzone_arterial_edges).

Generates baseline JPEG maps (diff sRGB, nor OpenGL +Y, rough; all 384x384 to
keep the combined GLB comfortably under 2.20 MiB with 8 materials) plus an
RGBA leaf-card PNG (256x256) for alphaMode="MASK" groundcover shrubs:
  - ar_terracotta_cycle_{diff,nor,rough}.jpg  (#9A564C interlocking concrete pavers)
  - ar_concrete_divider_{diff,nor,rough}.jpg  (flush grey Trennstreifen divider)
  - ar_granite_bead_{diff,nor,rough}.jpg      (light speckled granite border curb)
  - ar_bark_mulch_{diff,nor,rough}.jpg        (dark bark/mulch median bed)
  - ar_manhole_castiron_{diff,nor,rough}.jpg  (cast-iron utility manhole cover)
  - ar_galv_steel_{diff,nor,rough}.jpg        (galvanized zinc spangle guardrail)
  - ar_groundcover_core_{diff,nor,rough}.jpg  (dark shrub foliage core mound)
  - ar_groundcover_mask.png                   (RGBA alphaMode="MASK" leaf cards)

All maps <= 384x384, baseline SOF0 JPEG q=72..78 (no SOF2, no WebP).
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


def _save_baseline_jpeg(im, path, quality=76):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q = min(int(quality), 84)
    im.convert("RGB").save(path, format="JPEG", quality=q, optimize=False, progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert raw[:2] == b"\xff\xd8" and b"\xff\xc2" not in raw, f"Non-baseline JPEG: {path}"


def _height_to_normal(h, strength=1.5):
    h = h.astype(np.float64)
    dcol = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    drow = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dcol * strength * h.shape[0] / 64.0
    ny = drow * strength * h.shape[0] / 64.0
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln; ny /= ln; nz /= ln
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _noise_field(rng, h, w, blocks, amp):
    n = rng.normal(0.0, amp, size=(max(1, h // blocks), max(1, w // blocks)))
    n = np.repeat(np.repeat(n, blocks, axis=0), blocks, axis=1)[:h, :w]
    if n.shape != (h, w):
        pad = np.zeros((h, w))
        pad[:n.shape[0], :n.shape[1]] = n
        n = pad
    return n


def _save_triplet(im_diff, height, rough, stem, strength=1.6, q_diff=76, q_nor=76, q_rough=72):
    os.makedirs(TEX_DIR, exist_ok=True)
    rim = os.path.join(TEX_DIR, stem)
    _save_baseline_jpeg(Image.fromarray(np.clip(im_diff, 0, 255).astype(np.uint8)), rim + "_diff.jpg", q_diff)
    nor = _height_to_normal(height, strength=strength)
    _save_baseline_jpeg(Image.fromarray(nor), rim + "_nor.jpg", q_nor)
    _save_baseline_jpeg(Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8)), rim + "_rough.jpg", q_rough)
    return rim


# ==============================================================================
# 1. Terracotta-red interlocking cycleway pavers (#9A564C, 1 tile = 1.0 x 1.0 m)
# ==============================================================================

def gen_terracotta_cycle(W=384):
    H = W
    rng = np.random.default_rng(1101)
    cols, rows = 5, 10
    bw = W / float(cols)
    bh = H / float(rows)
    joint = max(2.4, 3.2 * W / 512.0)

    diff = np.zeros((H, W, 3), dtype=np.float64)
    height = np.zeros((H, W), dtype=np.float64)
    rough = np.zeros((H, W), dtype=np.float64)
    diff[:, :] = (74.0, 66.0, 61.0)
    height[:, :] = 0.0
    rough[:, :] = 0.94

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    base_rgb = np.array([154.0, 86.0, 76.0])  # #9A564C muted terracotta-red

    for r in range(rows):
        y0 = r * bh
        xoff = (bw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(cols + 1):
            bx0 = c * bw + xoff
            dx = (xx - bx0) % W
            in_x = dx < bw
            in_y = (yy >= y0) & (yy < y0 + bh)
            jm = joint * 0.5
            inner = in_x & in_y & (dx >= jm) & (dx < bw - jm) & \
                    (yy >= y0 + jm) & (yy < y0 + bh - jm)
            xc = (bx0 + bw * 0.5) % W
            cidx = int(math.floor(xc / bw)) % cols
            rv = np.random.default_rng(5000 + r * 97 + cidx * 13)
            dv = rv.uniform(-13.0, 13.0)
            warm = rv.uniform(-4.5, 4.5)
            col = base_rgb + np.array([dv + warm * 0.4, dv * 0.78 + warm, dv * 0.70 - warm * 0.3])
            if inner.any():
                ex = np.minimum(dx - jm, bw - jm - dx)
                ey = np.minimum(yy - (y0 + jm), bh - jm - yy)
                ed = np.minimum(ex, ey)
                bev = np.clip(ed / 4.5, 0.0, 1.0)
                hval = 0.72 + 0.28 * bev
                grain = rng.normal(0.0, 3.4, size=(H, W))
                for k in range(3):
                    diff[:, :, k] = np.where(inner, col[k] + grain * (0.9 if k == 0 else 1.0), diff[:, :, k])
                height = np.where(inner, np.maximum(height, hval), height)
                rough = np.where(inner, 0.80 + 0.06 * (1.0 - bev) + rng.normal(0.0, 0.025, size=(H, W)), rough)
                edge_sh = in_x & in_y & (~inner) & ((dx < jm + 1.6) | (dx > bw - jm - 1.6)) & \
                          (yy >= y0 + jm) & (yy < y0 + bh - jm)
                diff[:, :, :] = np.where(edge_sh[:, :, None], diff * 0.72, diff)

    diff += _noise_field(rng, H, W, 8, 3.6)[:, :, None]
    diff += rng.normal(0.0, 2.6, size=(H, W, 1))
    joint_mask = height < 0.2
    diff[joint_mask] = np.clip(diff[joint_mask] + rng.normal(0.0, 3.5, size=(int(joint_mask.sum()), 1)), 0, 255)
    wear = rng.random((H, W)) < 0.012
    diff[wear] *= 0.88
    rough = np.clip(rough, 0.58, 0.98)
    return _save_triplet(diff, height, rough, "ar_terracotta_cycle", strength=1.8)


# ==============================================================================
# 2. Flush grey concrete divider stones (Trennstreifen, 0.5 x 0.5 m slabs)
# ==============================================================================

def gen_concrete_divider(W=384):
    H = W
    rng = np.random.default_rng(1202)
    diff = np.zeros((H, W, 3), dtype=np.float64)
    height = np.zeros((H, W), dtype=np.float64)
    rough = np.zeros((H, W), dtype=np.float64)
    base = np.array([178.0, 178.0, 172.0])
    diff[:, :] = base
    rough[:, :] = 0.85
    height[:, :] = 0.82

    for blocks, amp in ((4, 5.0), (16, 3.5), (48, 3.0)):
        n = _noise_field(rng, H, W, blocks, amp)
        diff += n[:, :, None]
        height += n * 0.015

    sp = rng.normal(0.0, 4.0, size=(H, W))
    diff += sp[:, :, None]
    dark_fl = rng.random((H, W)) < 0.022
    diff[dark_fl] *= 0.78
    light_fl = rng.random((H, W)) < 0.015
    diff[light_fl] = np.clip(diff[light_fl] * 1.08 + 8.0, 0, 255)

    jw = max(4, int(round(6 * W / 512.0)))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    joint_mask = (yy < jw) | (yy >= H - jw) | (xx < jw) | (xx >= W - jw)
    diff[joint_mask] = (96.0, 95.0, 90.0)
    height[joint_mask] = 0.05
    rough[joint_mask] = 0.93
    ex = np.minimum(xx, W - 1 - xx)
    ey = np.minimum(yy, H - 1 - yy)
    ed = np.minimum(ex, ey)
    bev = np.clip((ed - jw) / 5.0, 0.0, 1.0)
    height = np.where(joint_mask, height, 0.55 + 0.35 * bev)
    diff *= np.where(joint_mask, 1.0, 0.94 + 0.06 * bev)[:, :, None]
    streak = rng.normal(0.0, 2.4, size=(1, W))
    streak = np.convolve(streak[0], np.ones(3) / 3.0, mode="same").reshape(1, W, 1)
    diff += streak * 1.2
    rough = np.clip(rough + rng.normal(0.0, 0.03, size=(H, W)), 0.68, 0.98)
    return _save_triplet(diff, height, rough, "ar_concrete_divider", strength=1.35)


# ==============================================================================
# 3. Light speckled granite border curb stone (0.5 x 0.5 m tile)
# ==============================================================================

def gen_granite_bead(W=384):
    H = W
    rng = np.random.default_rng(1303)
    base = np.zeros((H, W, 3), dtype=np.float64)
    base[:, :] = (189.0, 189.0, 181.0)

    for scale, amp in ((1, 15.0), (2, 11.0), (4, 8.0)):
        gh, gw = max(1, H // scale), max(1, W // scale)
        n = rng.normal(0.0, amp, size=(gh, gw))
        n = np.repeat(np.repeat(n, scale, axis=0), scale, axis=1)[:H, :W]
        if n.shape != (H, W):
            pad = np.zeros((H, W))
            pad[:n.shape[0], :n.shape[1]] = n
            n = pad
        for k in range(3):
            base[:, :, k] += n * (1.0 if k < 2 else 1.03)

    flecks = rng.random((H, W)) < 0.050
    base[flecks] *= 0.62
    quartz = rng.random((H, W)) < 0.035
    base[quartz] = np.clip(base[quartz] * 1.20 + 14.0, 0, 255)
    feld = rng.random((H, W)) < 0.022
    base[feld] = np.clip(base[feld] + np.array([12.0, 7.0, -2.0]), 0, 255)
    mica = rng.random((H, W)) < 0.016
    base[mica] *= 0.45

    cloud = _noise_field(rng, H, W, 24, 6.0)
    base += cloud[:, :, None]
    height = _noise_field(rng, H, W, 2, 0.14) + _noise_field(rng, H, W, 8, 0.07)
    height = np.clip(0.5 + height + (base.mean(axis=2) - 190.0) / 500.0, 0.0, 1.0)

    jw = max(3, int(round(5 * W / 512.0)))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    joint_mask = (yy < jw) | (yy >= H - jw) | (xx < jw) | (xx >= W - jw)
    base[joint_mask] = (104.0, 102.0, 96.0)
    height[joint_mask] = 0.02
    rough = 0.74 + rng.normal(0.0, 0.04, size=(H, W)) + 0.14 * joint_mask
    rough = np.clip(rough, 0.50, 0.94)
    return _save_triplet(base, height, rough, "ar_granite_bead", strength=1.3)


# ==============================================================================
# 4. Dark bark / mulch median bed (1 tile = 0.8 x 0.8 m)
# ==============================================================================

def gen_bark_mulch(W=384):
    H = W
    rng = np.random.default_rng(1404)
    diff = np.zeros((H, W, 3), dtype=np.float64)
    height = np.zeros((H, W), dtype=np.float64)
    diff[:, :] = (36.0, 28.0, 21.0)
    height[:, :] = 0.12

    n_chips = 1100
    for _ in range(n_chips):
        cx = rng.uniform(0, W); cy = rng.uniform(0, H)
        length = rng.uniform(7.0, 24.0) * W / 512.0
        width = rng.uniform(2.8, 7.0) * W / 512.0
        ang = rng.uniform(0.0, math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        rmax = int(length) + 1
        x0 = int(cx) - rmax; y0 = int(cy) - rmax
        xs = np.arange(x0, x0 + 2 * rmax + 1); ys = np.arange(y0, y0 + 2 * rmax + 1)
        gx, gy = np.meshgrid(xs, ys)
        dx = gx - cx; dy = gy - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        taper = 1.0 - 0.35 * (np.abs(u) / (length * 0.5 + 1e-6)) ** 2
        m = (np.abs(u) < length * 0.5) & (np.abs(v) < width * 0.5 * taper)
        if not m.any():
            continue
        tone = rng.uniform(0.72, 1.25)
        rr = rng.random()
        if rr < 0.22:
            c = np.array([62.0, 44.0, 30.0]) * tone
        elif rr < 0.40:
            c = np.array([82.0, 66.0, 48.0]) * tone
        else:
            c = np.array([52.0, 38.0, 27.0]) * tone
        hv = 0.45 + 0.55 * np.clip(1.0 - (np.abs(v) / (width * 0.5 + 1e-6)) ** 2, 0.0, 1.0)
        hv *= np.clip(1.0 - (np.abs(u) / (length * 0.5 + 1e-6)) ** 4, 0.0, 1.0)
        for ox in (-W, 0, W):
            for oy in (-H, 0, H):
                ii = (gx + ox) % W
                jj = (gy + oy) % H
                jjs = jj[m]; iis = ii[m]
                cval = c + rng.normal(0, 2.5, size=3)
                diff[jjs, iis, 0] = cval[0]
                diff[jjs, iis, 1] = cval[1]
                diff[jjs, iis, 2] = cval[2]
                height[jjs, iis] = np.maximum(height[jjs, iis], hv[m] * rng.uniform(0.75, 1.0))

    diff += rng.normal(0.0, 3.5, size=(H, W, 1))
    height += _noise_field(rng, H, W, 2, 0.08)
    rough = 0.88 + rng.normal(0.0, 0.05, size=(H, W))
    rough = np.clip(rough, 0.75, 0.98)
    return _save_triplet(diff, height, rough, "ar_bark_mulch", strength=1.7)


# ==============================================================================
# 5. Cast-iron utility manhole cover
# ==============================================================================

def gen_manhole_castiron(W=384):
    H = W
    rng = np.random.default_rng(1505)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    u = (xx - (W - 1) * 0.5) / ((W - 1) * 0.5)
    v = (yy - (H - 1) * 0.5) / ((H - 1) * 0.5)
    r = np.sqrt(u * u + v * v)

    diff = np.zeros((H, W, 3), dtype=np.float64)
    height = np.zeros((H, W), dtype=np.float64)
    rough = np.zeros((H, W), dtype=np.float64)
    diff[:, :] = (58.0, 60.0, 64.0)
    height[:, :] = 0.35
    rough[:, :] = 0.62

    border = (np.abs(u) > 0.88) | (np.abs(v) > 0.88)
    diff[border] = (72.0, 74.0, 78.0)
    height[border] = 0.85
    rough[border] = 0.50

    rim = (r > 0.80) & (r <= 0.88)
    diff[rim] = (84.0, 86.0, 90.0)
    height[rim] = 0.95
    rough[rim] = 0.46
    groove = (r > 0.755) & (r <= 0.80)
    diff[groove] = (34.0, 35.0, 38.0)
    height[groove] = 0.15
    rough[groove] = 0.80

    disc = r <= 0.755
    gx = u * 9.0; gy = v * 9.0
    ix = np.floor(gx + 0.5); iy = np.floor(gy + 0.5)
    fx_ = gx - ix; fy_ = gy - iy
    lug = disc & ((np.abs(fx_) + np.abs(fy_)) < 0.40) & (r < 0.70)
    diff[lug] = (92.0, 94.0, 98.0)
    height[lug] = 0.88
    rough[lug] = 0.44
    rings = disc & (np.sin(r * 72.0) > 0.65) & (~lug)
    diff[rings] = (70.0, 72.0, 76.0)
    height[rings] = np.maximum(height[rings], 0.55)
    med = r < 0.17
    diff[med] = (78.0, 80.0, 84.0)
    height[med] = 0.74
    med_ring = (r > 0.14) & (r < 0.18)
    diff[med_ring] = (34.0, 35.0, 38.0)
    height[med_ring] = 0.25
    for bu in (-0.83, 0.83):
        for bv in (-0.83, 0.83):
            br = np.sqrt((u - bu) ** 2 + (v - bv) ** 2)
            bm = br < 0.055
            diff[bm] = (118.0, 120.0, 124.0)
            height[bm] = 1.0
            rough[bm] = 0.36
            slot = bm & ((np.abs(u - bu) < 0.010) | (np.abs(v - bv) < 0.010))
            diff[slot] = (44.0, 44.0, 46.0)
            height[slot] = 0.5

    diff += rng.normal(0.0, 5.5, size=(H, W, 1))
    rn = _noise_field(rng, H, W, 12, 1.0)
    rust_m = np.clip((rn - 0.35) * 1.2, 0.0, 0.65)
    rust_col = np.array([118.0, 80.0, 52.0])
    for k in range(3):
        diff[:, :, k] = diff[:, :, k] * (1.0 - rust_m) + rust_col[k] * rust_m
    rough = np.clip(rough + 0.18 * rust_m + rng.normal(0.0, 0.03, size=(H, W)), 0.30, 0.92)
    return _save_triplet(diff, height, rough, "ar_manhole_castiron", strength=2.0)


# ==============================================================================
# 6. Galvanized steel spangle (1 tile = 0.5 x 0.5 m)
# ==============================================================================

def gen_galv_steel(W=384):
    H = W
    rng = np.random.default_rng(1606)
    diff = np.zeros((H, W, 3), dtype=np.float64)
    diff[:, :] = (171.0, 175.0, 181.0)

    n = 180
    sx = rng.uniform(0, W, n); sy = rng.uniform(0, H, n)
    tones = rng.uniform(-10.0, 10.0, n)
    yy, xx = np.mgrid[0:H, 0:W]
    best_d = np.full((H, W), 1e18)
    best_t = np.zeros((H, W))
    for k in range(n):
        dx = np.abs(xx - sx[k]); dx = np.minimum(dx, W - dx)
        dy = np.abs(yy - sy[k]); dy = np.minimum(dy, H - dy)
        d = dx * dx + dy * dy
        m = d < best_d
        best_d[m] = d[m]
        best_t[m] = tones[k]
    diff += best_t[:, :, None]
    height = best_t / 30.0
    height += _noise_field(rng, H, W, 2, 0.05)
    diff += rng.normal(0.0, 2.0, size=(H, W, 1))
    streak = rng.normal(0.0, 2.0, size=(1, W))
    streak = np.convolve(streak[0], np.ones(5) / 5.0, mode="same").reshape(1, W, 1)
    diff += streak
    rough = 0.36 + 0.06 * (best_t / 11.0) + rng.normal(0.0, 0.02, size=(H, W))
    rough = np.clip(rough, 0.22, 0.56)
    return _save_triplet(diff, height, rough, "ar_galv_steel", strength=0.7)


# ==============================================================================
# 7. Groundcover shrub core mound + RGBA leaf card for MASK
# ==============================================================================

def gen_groundcover_core(W=384):
    H = W
    rng = np.random.default_rng(1707)
    diff = np.zeros((H, W, 3), dtype=np.float64)
    diff[:, :] = (34.0, 46.0, 26.0)
    for _ in range(1500):
        cx = rng.uniform(0, W); cy = rng.uniform(0, H)
        ang = rng.uniform(0, math.pi)
        L = rng.uniform(4.0, 10.0) * W / 512.0
        Wd = rng.uniform(2.0, 4.5) * W / 512.0
        x0 = max(0, int(cx - L - 1)); x1 = min(W, int(cx + L + 2))
        y0 = max(0, int(cy - L - 1)); y1 = min(H, int(cy + L + 2))
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) - cx, np.arange(y0, y1) - cy)
        u = gx * math.cos(ang) + gy * math.sin(ang)
        v = -gx * math.sin(ang) + gy * math.cos(ang)
        m = (np.abs(u) < L * 0.5) & (np.abs(v) < Wd * 0.5)
        if m.any():
            g = rng.uniform(0.82, 1.35)
            col = np.array([42.0 * g, 60.0 * g, 30.0 * g])
            if rng.random() < 0.15:
                col = np.array([64.0 * g, 54.0 * g, 30.0 * g])
            sub = diff[y0:y1, x0:x1]
            sub[m] = col + rng.normal(0, 3.5, size=3)
    diff += rng.normal(0.0, 3.5, size=(H, W, 1))
    height = _noise_field(rng, H, W, 4, 0.35) + _noise_field(rng, H, W, 16, 0.2)
    rough = np.clip(0.84 + rng.normal(0.0, 0.05, size=(H, W)), 0.65, 0.96)
    return _save_triplet(diff, height, rough, "ar_groundcover_core", strength=1.5)


def gen_groundcover_mask(W=320):
    """Organic privet/boxwood leaf-cluster alphaMode=MASK card (baseline RGBA PNG).
    Mirrors the Z3 EAM / MZ-29 privet foliage mask: dark woody twig skeleton +
    hundreds of overlapping pointed oval leaves concentrated in an organic central
    disc, crisp binary alpha for MASK cutoff 0.45."""
    import random as _random
    H = W
    rng = _random.Random(20261216)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    sc = W / 512.0
    # Subtle woody twig skeleton in center
    for _ in range(20):
        x0 = (140 + rng.randint(0, 232)) * sc
        y0 = (140 + rng.randint(0, 232)) * sc
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(65, 165) * sc
        x1 = x0 + math.cos(ang) * ln
        y1 = y0 + math.sin(ang) * ln
        draw.line([(x0, y0), (x1, y1)], fill=(46, 36, 24, 255), width=max(1, int(rng.randint(2, 5) * sc)))
    # 460 overlapping pointed privet leaves concentrated in organic central disc
    for i in range(460):
        r = rng.triangular(0, 232, 128) * sc
        ang = rng.uniform(0, math.tau)
        cx = W * 0.5 + math.cos(ang) * r
        cy = H * 0.5 + math.sin(ang) * r
        leaf_ang = ang + rng.uniform(-0.95, 0.95)
        L = rng.uniform(18, 37) * sc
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
        g_base = int(46 + depth * 60 + rng.randint(-12, 14))
        r_base = int(g_base * rng.uniform(0.52, 0.68))
        b_base = int(g_base * rng.uniform(0.24, 0.36))
        col = (max(12, min(220, r_base)), max(22, min(230, g_base)), max(10, min(140, b_base)), 255)
        draw.polygon(pts, fill=col)
        if depth > 0.45:
            mid_col = (min(240, r_base + 22), min(245, g_base + 26), min(170, b_base + 14), 255)
            draw.line([pts[0], pts[2]], fill=mid_col, width=1)
    arr = np.array(im).astype(np.uint8)
    a = arr[:, :, 3]
    a_bin = np.where(a >= 96, 255, 0).astype(np.uint8)
    arr[:, :, 3] = a_bin
    # bleed dark foliage color into transparent pixels to avoid mip/edge halos
    arr[a_bin == 0, 0] = 22
    arr[a_bin == 0, 1] = 34
    arr[a_bin == 0, 2] = 14
    os.makedirs(TEX_DIR, exist_ok=True)
    p = os.path.join(TEX_DIR, "ar_groundcover_mask.png")
    Image.fromarray(arr, mode="RGBA").save(p, format="PNG", optimize=True, compress_level=9)
    return os.path.join(TEX_DIR, "ar_groundcover_mask")


def generate_all():
    os.makedirs(TEX_DIR, exist_ok=True)
    paths = {
        "terracotta": gen_terracotta_cycle(),
        "divider": gen_concrete_divider(),
        "granite": gen_granite_bead(),
        "mulch": gen_bark_mulch(),
        "manhole": gen_manhole_castiron(),
        "galv": gen_galv_steel(),
        "core": gen_groundcover_core(),
        "mask": gen_groundcover_mask(),
    }
    total = 0.0
    for k, p in paths.items():
        if k == "mask":
            fp = p + ".png"
            sz = round(os.path.getsize(fp) / 1024.0, 1)
            total += sz
            print(f"[tex] {k}: {sz} KiB")
        else:
            sizes = []
            for suf in ("_diff.jpg", "_nor.jpg", "_rough.jpg"):
                fp = p + suf
                sizes.append(round(os.path.getsize(fp) / 1024.0, 1))
            total += sum(sizes)
            print(f"[tex] {k}: {sizes} KiB total={sum(sizes):.1f} KiB")
    print(f"[tex] TOTAL {total:.1f} KiB")
    return paths


if __name__ == "__main__":
    generate_all()
