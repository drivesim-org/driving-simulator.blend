#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-craft PBR texture generator for DriveSim v3.0.0 Logging Truck (`offroad_6x6` / Holztransporter):
  - Real 1K Poly Haven CC0 pine_bark & bark_brown_02 (albedo + tangent normal + roughness)
  - Harvester-scraped partially debarked spruce bark variant with golden exposed cambium patches
  - 4-quadrant 1024x1024 photorealistic sawn timber end-grain atlas (albedo + tangent normal)
    with dark gnarled bark collar, rich heartwood/sapwood contrast, irregular annual rings,
    chainsaw kerf striations, branching radial drying splits & authentic German forestry scaler marks
  - Weathered RAL 2011 European forestry orange steel paint + roughness map
  - High-visibility woven Spanngurt lashing strap, German Forstbetrieb door emblem & crane placard
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
PH_DIR = os.path.join(TEX_DIR, "polyhaven_src")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(size, bold=True):
    p = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def save_png(im, name):
    out = os.path.join(TEX_DIR, name)
    im.save(out, "PNG", optimize=True)
    return out


def fbm_tileable(h, w, freqs=(2, 4, 8, 16, 32), weights=(0.38, 0.26, 0.18, 0.11, 0.07), seed=42):
    """Generate smooth periodic/tileable 2D value noise via FFT-filtered random field."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    yy = np.linspace(0.0, 2.0 * math.pi, h, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 2.0 * math.pi, w, endpoint=False, dtype=np.float32)[None, :]
    for freq, wt in zip(freqs, weights):
        # Sum several random periodic harmonics for seamless tiling
        layer = np.zeros((h, w), dtype=np.float32)
        n_waves = 6
        for _ in range(n_waves):
            kx = int(rng.integers(-freq, freq + 1))
            ky = int(rng.integers(-freq, freq + 1))
            if kx == 0 and ky == 0:
                kx = freq
            ph = float(rng.uniform(0.0, 2.0 * math.pi))
            layer += np.sin(kx * xx + ky * yy + ph)
        layer = (layer / n_waves) * 0.5 + 0.5
        acc += layer * wt
        wsum += wt
    lo, hi = float(acc.min()), float(acc.max())
    return np.clip((acc - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def fbm_grid(h, w, scales=(4, 12, 32, 64), weights=(0.40, 0.30, 0.20, 0.10), seed=101):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for sc, wt in zip(scales, weights):
        gh = max(2, h // sc)
        gw = max(2, w // sc)
        grid = rng.random((gh, gw), dtype=np.float32)
        up = np.asarray(
            Image.fromarray((grid * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC),
            dtype=np.float32,
        ) / 255.0
        acc += up * wt
        wsum += wt
    return np.clip(acc / max(wsum, 1e-6), 0.0, 1.0)


def height_to_normal(height_01, strength=3.5):
    """Convert a [0..1] float32 heightmap into an OpenGL tangent-space RGB normal map."""
    gx = np.roll(height_01, -1, axis=1) - np.roll(height_01, 1, axis=1)
    gy = np.roll(height_01, -1, axis=0) - np.roll(height_01, 1, axis=0)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(height_01)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    r = np.clip((nx * inv_l * 0.5 + 0.5) * 255.0, 0, 255)
    g = np.clip((ny * inv_l * 0.5 + 0.5) * 255.0, 0, 255)
    b = np.clip((nz * inv_l * 0.5 + 0.5) * 255.0, 0, 255)
    return Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB")


def build_bark_pbr_sets():
    """
    Build two distinct 768x768 seamless Poly Haven CC0 bark PBR sets:
      1) holz_pine_bark_*     : Authentic European Scots pine / spruce scaly russet-brown bark
      2) holz_spruce_bark_*   : Deep dark Norway spruce bark with authentic harvester-scraped
                                partially debarked golden-amber inner-cambium strips!
    """
    S = 768
    RS = 512

    # --- SET 1: Rich European Scots Pine / Spruce Bark (from Poly Haven pine_bark 1K) ---
    p_alb = Image.open(os.path.join(PH_DIR, "pine_bark_diff_1k.jpg")).convert("RGB").resize((S, S), Image.LANCZOS)
    p_nor = Image.open(os.path.join(PH_DIR, "pine_bark_nor_1k.jpg")).convert("RGB").resize((S, S), Image.LANCZOS)
    p_rgh = Image.open(os.path.join(PH_DIR, "pine_bark_rough_1k.jpg")).convert("L").resize((RS, RS), Image.LANCZOS)

    # Enrich forestry depth & ensure deeply matte natural bark roughness (0.82..0.98)
    p_alb = ImageEnhance.Contrast(p_alb).enhance(1.16)
    p_alb = ImageEnhance.Color(p_alb).enhance(1.08)
    p_alb = ImageEnhance.Brightness(p_alb).enhance(0.92)
    save_png(p_alb, "holz_pine_bark_albedo.png")
    save_png(p_nor, "holz_pine_bark_nor.png")
    r_arr = np.asarray(p_rgh, dtype=np.float32) / 255.0
    r_arr = np.clip(0.80 + r_arr * 0.18, 0.80, 0.98) * 255.0
    save_png(Image.fromarray(r_arr.astype(np.uint8), "L"), "holz_pine_bark_rough.png")

    # --- SET 2: Dark Norway Spruce + Harvester-Scraped Partially Debarked Strips ---
    b_alb = Image.open(os.path.join(PH_DIR, "bark_brown_02_diff_1k.jpg")).convert("RGB").resize((S, S), Image.LANCZOS)
    b_nor = Image.open(os.path.join(PH_DIR, "bark_brown_02_nor_1k.jpg")).convert("RGB").resize((S, S), Image.LANCZOS)
    b_rgh = Image.open(os.path.join(PH_DIR, "bark_brown_02_rough_1k.jpg")).convert("L").resize((S, S), Image.LANCZOS)

    # Warm & neutralize any bright green moss patches into realistic dark forestry spruce brown
    arr = np.asarray(b_alb, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    moss_mask = np.clip((g - r * 0.96) / 24.0, 0.0, 1.0)
    r = r * (1.0 - 0.18 * moss_mask) + (r * 0.88 + 14.0) * (0.18 * moss_mask)
    g = g * (1.0 - 0.42 * moss_mask) + (r * 0.78) * (0.42 * moss_mask)
    b = b * (1.0 - 0.30 * moss_mask) + (r * 0.56) * (0.30 * moss_mask)
    # Slightly darken & warm for rugged freshly felled damp spruce bark
    arr = np.stack([r * 0.84, g * 0.78, b * 0.70], axis=-1)

    # Synthesize realistic vertical harvester-roller debarked scrape patches (~22% area)
    # exposing fibrous pale-golden inner sapwood/cambium with dark torn bark rim!
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = xx / S
    v = yy / S
    n_warp = fbm_tileable(S, S, freqs=(3, 6, 12), weights=(0.5, 0.3, 0.2), seed=303)
    n_fiber = fbm_grid(S, S, scales=(2, 8), weights=(0.6, 0.4), seed=304)
    # Fine vertical wood grain fibers along length (y axis)
    fiber_stripes = (
        0.5
        + 0.30 * np.sin((xx * 0.45 + n_warp * 8.0))
        + 0.20 * np.sin((xx * 1.15 + n_fiber * 4.5))
    )

    # 4 jagged harvester-scraped longitudinal bark-strip scars (sharp splintered fibrous edges!)
    n_splint = fbm_grid(S, S, scales=(2, 5, 14), weights=(0.50, 0.35, 0.15), seed=319)
    n_long = fbm_grid(S, S, scales=(4, 16, 48), weights=(0.45, 0.35, 0.20), seed=321)
    # Stretch splinter noise vertically so tears follow longitudinal bark grain!
    n_tear = np.asarray(
        Image.fromarray((n_splint * 255).astype(np.uint8), "L")
        .resize((S, S // 4), Image.BICUBIC)
        .resize((S, S), Image.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    scrape = np.zeros((S, S), dtype=np.float32)
    patches = [
        (0.19, 0.34, 0.036, 0.24),
        (0.24, 0.40, 0.022, 0.17),
        (0.66, 0.72, 0.042, 0.28),
        (0.47, 0.14, 0.030, 0.16),
    ]
    for cu, cv, wu, hv in patches:
        du = np.abs(((u - cu + 0.5) % 1.0) - 0.5)
        dv = np.abs(((v - cv + 0.5) % 1.0) - 0.5)
        # Sharp jagged vertical splintered tear contour (NOT smooth egg ovals!)
        dist = np.hypot(du / wu, dv / hv) + (n_warp - 0.5) * 0.42 + (n_tear - 0.5) * 0.85 + (n_long - 0.5) * 0.35
        scrape = np.maximum(scrape, np.clip((1.0 - dist) * 14.0, 0.0, 1.0))

    # Crisp narrow torn inner-bark cambium fringe (sharp 1-3px edge, NOT wide airbrush halo!)
    cambium_edge = np.clip((1.0 - np.abs(scrape - 0.42) * 5.2), 0.0, 1.0) * (scrape > 0.04)
    wood_inner = np.clip((scrape - 0.50) * 6.0, 0.0, 1.0)

    # Weathered golden-tan scraped spruce sapwood with sharp longitudinal grain fibers & dirt scuffs
    sap_dirt = 0.82 + 0.22 * n_long
    sap_r = (168.0 + (fiber_stripes - 0.5) * 38.0 + (n_fiber - 0.5) * 22.0) * sap_dirt
    sap_g = (132.0 + (fiber_stripes - 0.5) * 32.0 + (n_fiber - 0.5) * 18.0) * sap_dirt
    sap_b = (84.0 + (fiber_stripes - 0.5) * 22.0 + (n_fiber - 0.5) * 14.0) * sap_dirt
    sap_rgb = np.stack([sap_r, sap_g, sap_b], axis=-1)

    # Dark crisp torn bark lip shadow
    camb_rgb = np.stack([
        np.full((S, S), 64.0, dtype=np.float32),
        np.full((S, S), 36.0, dtype=np.float32),
        np.full((S, S), 18.0, dtype=np.float32),
    ], axis=-1)

    out_alb = arr * (1.0 - wood_inner[:, :, None]) + sap_rgb * wood_inner[:, :, None]
    out_alb = out_alb * (1.0 - cambium_edge[:, :, None] * 0.72) + camb_rgb * (cambium_edge[:, :, None] * 0.72)
    save_png(Image.fromarray(np.clip(out_alb, 0, 255).astype(np.uint8), "RGB"), "holz_spruce_bark_albedo.png")

    # Blend bark normal map with smoother longitudinal wood-fiber normal + sharp torn bark step edge!
    nor_arr = np.asarray(b_nor, dtype=np.float32)
    step_h = (1.0 - wood_inner) * 0.75 + fiber_stripes * 0.08 * wood_inner
    step_nor = np.asarray(height_to_normal(step_h, strength=5.0), dtype=np.float32)
    # Inside debarked region, use smoother fiber + step edge normal; outside keep crisp Poly Haven bark normal
    blend_n = np.clip(wood_inner * 0.88 + cambium_edge * 0.65, 0.0, 0.92)[:, :, None]
    out_nor = nor_arr * (1.0 - blend_n) + step_nor * blend_n
    save_png(Image.fromarray(np.clip(out_nor, 0, 255).astype(np.uint8), "RGB"), "holz_spruce_bark_nor.png")

    r2_arr = np.asarray(b_rgh, dtype=np.float32) / 255.0
    r2_arr = np.clip(0.84 + r2_arr * 0.14 - wood_inner * 0.12, 0.72, 0.98) * 255.0
    r2_im = Image.fromarray(r2_arr.astype(np.uint8), "L").resize((RS, RS), Image.LANCZOS)
    save_png(r2_im, "holz_spruce_bark_rough.png")


def _render_single_endgrain(S, seed, ring_count, heart_tint, pith_off, crack_specs, mark_kind):
    """
    Synthesize one ultra-realistic 512x512 sawn timber log cross-section (albedo RGB + height [0..1]):
      - Deep dark gnarled outer bark collar rim (r > 0.84)
      - Warm reddish inner cambium ring
      - Rich honey-amber heartwood transitioning organically into creamy sapwood
      - Irregular slow/fast growth rings, radial medullary rays & chainsaw bar kerf chatter
      - Realistic tapered branching radial drying cracks
      - Optional authentic German forestry log-scaler mark (spray dot, crayon number, timber tag)
    """
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx = S * (0.5 + pith_off[0])
    cy = S * (0.5 + pith_off[1])
    dx = (xx - S * 0.5) / (S * 0.48)
    dy = (yy - S * 0.5) / (S * 0.48)
    r_outer = np.hypot(dx, dy)
    ang_o = np.arctan2(dy, dx)

    dxp = (xx - cx) / (S * 0.48)
    dyp = (yy - cy) / (S * 0.48)
    r_pith = np.hypot(dxp, dyp)
    ang = np.arctan2(dyp, dxp)

    n_big = fbm_grid(S, S, scales=(16, 40, 80), weights=(0.45, 0.35, 0.20), seed=seed)
    n_med = fbm_grid(S, S, scales=(4, 12, 24), weights=(0.45, 0.35, 0.20), seed=seed + 17)
    n_fine = fbm_grid(S, S, scales=(1, 3, 7), weights=(0.45, 0.35, 0.20), seed=seed + 31)

    # Organic non-circular trunk cross-section wobble
    r_wob = np.maximum(
        r_pith
        + (n_big - 0.5) * 0.085
        + 0.024 * np.sin(ang * 3.0 + seed * 0.7)
        + 0.015 * np.cos(ang * 5.0 - seed * 1.3)
        + 0.008 * np.sin(ang * 8.0 + seed * 2.1),
        0.001,
    )

    # Non-uniform ring spacing (tighter outer rings, wider juvenile inner rings!)
    r_mapped = (r_wob ** 1.18) * ring_count + (n_med - 0.5) * 0.55 + (n_fine - 0.5) * 0.18
    ring_frac = r_mapped % 1.0
    # Sharp transition into dark latewood band, gentle fade into earlywood
    latewood = np.clip((ring_frac - 0.68) / 0.26, 0.0, 1.0) ** 1.4
    ring_dark = latewood * (0.75 + 0.35 * n_med)

    # Radial medullary wood rays (fine subtle streaks radiating from pith)
    rays = (0.5 + 0.5 * np.sin(ang * 84.0 + n_med * 3.2)) * np.clip(r_pith * 1.4, 0.0, 1.0) * 0.07

    # Authentic diagonal chainsaw cross-cut kerf chatter striations
    saw_angle = 0.28 + (seed % 5) * 0.31
    saw_u = xx * math.cos(saw_angle) + yy * math.sin(saw_angle)
    saw_kerf = (
        0.55 * np.sin(saw_u * 0.55 + n_fine * 2.2)
        + 0.45 * np.sin(saw_u * 1.35 - n_med * 1.8)
    ) * 0.5 + 0.5

    # Heartwood core (warmer darker amber-brown) vs brighter creamy sapwood outer ring
    heart_r = 0.52 + (n_big - 0.5) * 0.14
    heart_mask = 1.0 / (1.0 + np.exp((r_wob - heart_r) * 14.0))
    pith_dark = np.exp(-((r_pith / 0.055) ** 2.0)) * 0.62

    # Dark gnarled outer bark rim collar (r_outer > 0.835 -> clearly visible around cut!)
    bark_edge = 0.835 + (n_big - 0.5) * 0.055 + 0.018 * np.sin(ang_o * 9.0 + seed)
    bark_rim = np.clip((r_outer - bark_edge) / 0.022, 0.0, 1.0)
    cambium_ring = np.exp(-(((r_outer - (bark_edge - 0.015)) / 0.016) ** 2.0)) * (1.0 - bark_rim)

    # Realistic tapered, slightly meandering radial drying cracks (checks)
    crack = np.zeros((S, S), dtype=np.float32)
    for ca, clen, cw in crack_specs:
        meander = (n_med - 0.5) * 0.14 * np.clip(r_pith / max(clen, 0.1), 0.0, 1.0)
        da = np.abs(np.arctan2(np.sin(ang - ca + meander), np.cos(ang - ca + meander)))
        # Taper from wide near pith to sharp tip; also subtle edge-checks near outer sapwood
        taper = np.clip(1.0 - (r_pith / clen) ** 1.25, 0.0, 1.0)
        w_eff = np.maximum(cw * taper / np.maximum(r_pith, 0.045), 0.002)
        c_val = np.clip(1.0 - da / w_eff, 0.0, 1.0) * (r_pith < clen) * (1.0 - bark_rim)
        crack = np.maximum(crack, c_val)

    # Base wood color: warm realistic European spruce/pine (never chalky bleached white!)
    base_r = 208.0 * heart_tint[0]
    base_g = 166.0 * heart_tint[1]
    base_b = 108.0 * heart_tint[2]

    w_r = base_r - heart_mask * 36.0 - ring_dark * 56.0 - pith_dark * 105.0 - rays * 30.0 - saw_kerf * 16.0 + (n_fine - 0.5) * 20.0
    w_g = base_g - heart_mask * 38.0 - ring_dark * 54.0 - pith_dark * 96.0 - rays * 26.0 - saw_kerf * 15.0 + (n_fine - 0.5) * 17.0
    w_b = base_b - heart_mask * 32.0 - ring_dark * 44.0 - pith_dark * 72.0 - rays * 20.0 - saw_kerf * 12.0 + (n_fine - 0.5) * 14.0

    # Apply dark cambium ring & deep dark ambient-occluded drying splits
    w_r = w_r * (1.0 - cambium_ring * 0.35) * (1.0 - crack * 0.82)
    w_g = w_g * (1.0 - cambium_ring * 0.50) * (1.0 - crack * 0.85)
    w_b = w_b * (1.0 - cambium_ring * 0.58) * (1.0 - crack * 0.86)

    # Rough dark spruce/pine outer bark collar (r_outer > bark_edge)
    bark_fiss = fbm_grid(S, S, scales=(2, 6, 16), weights=(0.5, 0.3, 0.2), seed=seed + 77)
    b_r = 46.0 + bark_fiss * 38.0
    b_g = 33.0 + bark_fiss * 27.0
    b_b = 24.0 + bark_fiss * 18.0

    rgb = np.stack([w_r, w_g, w_b], axis=-1) * (1.0 - bark_rim[:, :, None]) + np.stack([b_r, b_g, b_b], axis=-1) * bark_rim[:, :, None]
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")

    # Heightmap for tangent normal map (grooved latewood rings, deep cracks, saw kerf, rugged bark rim)
    hmap = np.clip(
        0.55
        - ring_dark * 0.14
        - crack * 0.48
        + (saw_kerf - 0.5) * 0.12
        + bark_rim * (0.20 + (bark_fiss - 0.5) * 0.32)
        + (n_fine - 0.5) * 0.08,
        0.0,
        1.0,
    )

    # Authentic German forestry log-scaler markings (Forstmarkierung) with realistic grain bleed
    mark_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(mark_layer, "RGBA")
    if mark_kind == "orange_dot":
        mx, my = int(S * 0.36), int(S * 0.62)
        for rad, alp in [(36, 36), (25, 76), (16, 120)]:
            dr.ellipse([mx - rad, my - rad, mx + rad, my + rad], fill=(224, 68, 18, alp))
        mark_layer = mark_layer.filter(ImageFilter.GaussianBlur(radius=2.2))
    elif mark_kind == "red_num":
        f_num = _font(int(S * 0.145), bold=True)
        dr.text((int(S * 0.33), int(S * 0.53)), "42", fill=(168, 28, 22, 138), font=f_num)
        mx, my = int(S * 0.66), int(S * 0.33)
        for rad, alp in [(24, 34), (15, 74)]:
            dr.ellipse([mx - rad, my - rad, mx + rad, my + rad], fill=(28, 86, 176, alp))
        mark_layer = mark_layer.filter(ImageFilter.GaussianBlur(radius=1.2))
    elif mark_kind == "tag_plakette":
        tx0, ty0, tx1, ty1 = int(S * 0.54), int(S * 0.56), int(S * 0.71), int(S * 0.65)
        dr.rounded_rectangle([tx0, ty0, tx1, ty1], radius=5, fill=(238, 206, 36, 242), outline=(45, 38, 22, 228), width=2)
        dr.text((tx0 + 8, ty0 + 7), "KS 17", fill=(20, 22, 26, 245), font=_font(int(S * 0.044), bold=True))
    elif mark_kind == "green_mark":
        f_num = _font(int(S * 0.125), bold=True)
        dr.text((int(S * 0.50), int(S * 0.28)), "B6", fill=(24, 108, 48, 128), font=f_num)
        mark_layer = mark_layer.filter(ImageFilter.GaussianBlur(radius=1.2))
    # Modulate paint/crayon alpha by wood grain roughness so cracks & rings show through naturally
    if mark_kind != "tag_plakette":
        m_arr = np.asarray(mark_layer, dtype=np.float32)
        m_arr[:, :, 3] *= np.clip(0.55 + 0.45 * n_fine - crack * 0.85, 0.0, 1.0)
        mark_layer = Image.fromarray(np.clip(m_arr, 0, 255).astype(np.uint8), "RGBA")
    im = Image.alpha_composite(im.convert("RGBA"), mark_layer).convert("RGB")

    return im, hmap


def build_endgrain_atlas():
    """Compose a 1024x1024 2x2 atlas of 4 distinct photorealistic sawn log cross-sections + tangent normal map."""
    Q = 512
    atlas_alb = Image.new("RGB", (Q * 2, Q * 2))
    atlas_h = np.zeros((Q * 2, Q * 2), dtype=np.float32)

    quads = [
        (
            (0, 0), 701, 30.0, (1.02, 1.00, 0.96), (-0.03, 0.02),
            [(0.42, 0.74, 0.018), (2.38, 0.60, 0.015), (-1.58, 0.50, 0.012), (-0.72, 0.36, 0.010)],
            "orange_dot",
        ),
        (
            (1, 0), 709, 36.0, (0.94, 0.88, 0.82), (0.05, -0.04),
            [(1.15, 0.78, 0.020), (-2.12, 0.66, 0.016), (-0.30, 0.44, 0.011), (2.75, 0.42, 0.010)],
            "red_num",
        ),
        (
            (0, 1), 719, 26.0, (1.06, 1.04, 1.02), (-0.02, -0.05),
            [(0.12, 0.70, 0.019), (2.95, 0.64, 0.015), (-1.18, 0.56, 0.014)],
            "tag_plakette",
        ),
        (
            (1, 1), 733, 42.0, (0.90, 0.84, 0.76), (0.04, 0.05),
            [(0.82, 0.80, 0.022), (-1.95, 0.72, 0.017), (2.18, 0.52, 0.013), (-0.52, 0.48, 0.011)],
            "green_mark",
        ),
    ]
    for (qx, qy), seed, rings, tint, poff, cracks, mk in quads:
        im_q, h_q = _render_single_endgrain(Q, seed, rings, tint, poff, cracks, mk)
        atlas_alb.paste(im_q, (qx * Q, qy * Q))
        atlas_h[qy * Q:(qy + 1) * Q, qx * Q:(qx + 1) * Q] = h_q

    save_png(atlas_alb, "holz_endgrain_atlas_albedo.png")
    save_png(height_to_normal(atlas_h, strength=4.2), "holz_endgrain_atlas_nor.png")


def build_forestry_truck_textures():
    """Build weathered RAL 2011 forestry cab paint, German Forstbetrieb livery decal, lashing strap & crane sign."""
    # 1. Weathered RAL 2011 European Forestry Orange-Ochre steel paint (512x512)
    S = 512
    n_big = fbm_tileable(S, S, freqs=(2, 5, 10), weights=(0.5, 0.3, 0.2), seed=801)
    n_fine = fbm_grid(S, S, scales=(2, 6, 16), weights=(0.45, 0.35, 0.20), seed=802)
    # Deeper, less neon-plastic RAL 2011 Tief-Orange with subtle dust/mud grime speckles
    grime = np.clip((n_big - 0.56) * 2.2, 0.0, 1.0) * 0.24 + np.clip((n_fine - 0.72) * 3.0, 0.0, 1.0) * 0.14
    r = 198.0 * (1.0 - grime) + 86.0 * grime + (n_fine - 0.5) * 10.0
    g = 86.0 * (1.0 - grime) + 64.0 * grime + (n_fine - 0.5) * 7.0
    b = 20.0 * (1.0 - grime) + 46.0 * grime + (n_fine - 0.5) * 5.0
    save_png(Image.fromarray(np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8), "RGB"), "holz_paint_albedo.png")
    # Roughness: semi-satin industrial enamel (0.36) roughened to 0.74 on dusty grime patches
    rough = np.clip(0.36 + grime * 1.15 + (n_fine - 0.5) * 0.08, 0.30, 0.82) * 255.0
    save_png(Image.fromarray(rough.astype(np.uint8), "L"), "holz_paint_rough.png")

    # 2. Authentic German Forestry Door Livery Plate ("FORSTBETRIEB KASSEL / HOLZTRANSPORT 6x6")
    W, H = 512, 192
    im = Image.new("RGB", (W, H), (186, 80, 18))
    d = ImageDraw.Draw(im)
    # Subtle anthracite plaque frame with yellow-gold forestry stripe
    d.rounded_rectangle([8, 8, W - 9, H - 9], radius=12, fill=(28, 32, 36), outline=(232, 178, 28), width=5)
    d.rectangle([16, H - 46, W - 17, H - 16], fill=(32, 92, 46))
    # Stylized European conifer crest on left
    cx_t = 68
    for tier, (ty, tw, th) in enumerate([(26, 22, 32), (48, 32, 38), (74, 42, 42)]):
        d.polygon([(cx_t, ty), (cx_t - tw, ty + th), (cx_t + tw, ty + th)], fill=(42, 138, 64), outline=(230, 238, 228))
    d.rectangle([cx_t - 7, 116, cx_t + 7, 138], fill=(116, 78, 42))
    d.text((126, 26), "FORSTBETRIEB", fill=(246, 248, 250), font=_font(38, bold=True))
    d.text((128, 76), "KASSEL - HABICHTSWALD", fill=(242, 192, 42), font=_font(23, bold=True))
    f_sub = _font(19, bold=True)
    sub_txt = "HOLZTRANSPORT 6x6  |  LADEKRAN"
    bb = d.textbbox((0, 0), sub_txt, font=f_sub)
    d.text(((W - (bb[2] - bb[0])) // 2, 150), sub_txt, fill=(242, 246, 242), font=f_sub)
    save_png(im, "holz_cab_decal.png")

    # 3. High-Visibility Woven Orange Forestry Lashing Strap (Spanngurt EN 12195-2, 512x128)
    SW, SH = 512, 128
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    weave = (0.5 + 0.5 * np.sin(xx * 1.15) * np.sin(yy * 1.15)) * 0.16
    s_r = np.full((SH, SW), 236.0, dtype=np.float32) * (0.88 + weave)
    s_g = np.full((SH, SW), 92.0, dtype=np.float32) * (0.88 + weave)
    s_b = np.full((SH, SW), 12.0, dtype=np.float32) * (0.88 + weave)
    # 3 classic black tonnage tracer stripes running along strap length (x)
    for sy0, sy1 in [(18, 26), (59, 69), (102, 110)]:
        s_r[sy0:sy1, :] *= 0.14
        s_g[sy0:sy1, :] *= 0.14
        s_b[sy0:sy1, :] *= 0.14
    # Dark edge selvedge piping
    s_r[:6, :] *= 0.45; s_g[:6, :] *= 0.45; s_b[:6, :] *= 0.45
    s_r[-6:, :] *= 0.45; s_g[-6:, :] *= 0.45; s_b[-6:, :] *= 0.45
    save_png(Image.fromarray(np.clip(np.stack([s_r, s_g, s_b], axis=-1), 0, 255).astype(np.uint8), "RGB"), "holz_strap_albedo.png")

    # 4. Crane Boom Graphic ("EPSILON Q150Z" + Safety Warning Sign, 512x128)
    cm = Image.new("RGB", (512, 128), (186, 24, 22))
    dc = ImageDraw.Draw(cm)
    dc.rectangle([0, 0, 512, 128], fill=(186, 24, 22))
    dc.rectangle([0, 96, 512, 128], fill=(24, 26, 30))
    dc.text((22, 18), "EPSILON", fill=(248, 250, 252), font=_font(56, bold=True))
    dc.text((302, 28), "Q150Z", fill=(248, 206, 32), font=_font(44, bold=True))
    f_warn = _font(16, bold=True)
    wtxt = "ACHTUNG SCHWENKBEREICH 20 m  -  FORSTKRAN"
    bb = dc.textbbox((0, 0), wtxt, font=f_warn)
    dc.text(((512 - (bb[2] - bb[0])) // 2, 103), wtxt, fill=(245, 222, 68), font=f_warn)
    save_png(cm, "holz_crane_decal.png")


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    build_bark_pbr_sets()
    build_endgrain_atlas()
    build_forestry_truck_textures()
    print("[HOLZTRANSPORTER TEXTURES] Generated all Poly Haven CC0 bark, 2x2 endgrain atlas, paint, decal & Spanngurt maps.")


if __name__ == "__main__":
    main()
