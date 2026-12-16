#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Procedural PBR texture generator for DriveSim v3.0.0 upgraded utility & off-road fleet:
  - kastenwagen  (Mercedes-Benz Sprinter 901 3.5t High-Roof Cargo Van)
  - offroad_4x4  (Heavy Expedition 4x4, G-Class W463 / Defender style)
  - offroad_6x6  (Heavy 6x6 Off-Road Logging Truck, MAN KAT1 / Ural style)
  - offroad_8x8  (Extreme 8x8 Recovery & Arctic Rescue Truck, Tatra / MAN HX style)

Generates crisp albedo, bump/height, and roughness maps (<= 1024 px) using NumPy + PIL.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def _font(size, bold=True, mono=False):
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fbm_noise(h, w, scales=(4, 8, 16, 32, 64), weights=(0.45, 0.25, 0.15, 0.10, 0.05), seed=42):
    """Fast tileable multi-octave value noise via bilinear upsampling."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for sc, wt in zip(scales, weights):
        gh = max(2, h // sc)
        gw = max(2, w // sc)
        grid = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((grid * 255.0).astype(np.uint8), mode="L")
        up = np.asarray(im.resize((w, h), Image.BICUBIC), dtype=np.float32) / 255.0
        acc += up * wt
        wsum += wt
    acc /= max(wsum, 1e-6)
    return np.clip(acc, 0.0, 1.0)


def save_rgb(arr, name):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(os.path.join(OUT_DIR, name), "PNG", optimize=True)


def save_gray(arr, name):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="L").save(os.path.join(OUT_DIR, name), "PNG", optimize=True)


# ---------------------------------------------------------------------------
# 1. German DIN 1451 Euro License Plates (Albedo + Embossed Bump)
# ---------------------------------------------------------------------------
def gen_license_plate(city, letters, digits, prefix):
    W, H = 512, 112
    img = Image.new("RGB", (W, H), (242, 243, 240))
    d = ImageDraw.Draw(img)
    bump = Image.new("L", (W, H), 120)
    db = ImageDraw.Draw(bump)

    # Outer black stamped border
    d.rounded_rectangle([2, 2, W - 3, H - 3], radius=8, outline=(18, 20, 24), width=5)
    db.rounded_rectangle([2, 2, W - 3, H - 3], radius=8, outline=220, width=5)

    # Blue Euro band on left
    d.rectangle([6, 6, 56, H - 7], fill=(16, 54, 148))
    # 12 yellow EU stars in circle
    cx, cy, r = 31, 34, 15
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        sx = cx + r * math.cos(a)
        sy = cy + r * math.sin(a)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(246, 208, 32))
    f_d = _font(28, bold=True)
    d.text((19, 66), "D", fill=(248, 248, 248), font=f_d)

    # City code + seals + registration letters & digits
    f_pl = _font(64, bold=True)
    d.text((70, 18), city, fill=(14, 16, 18), font=f_pl)
    db.text((70, 18), city, fill=245, font=f_pl)

    # Hessen coat-of-arms seal (lower) & TUV HU sticker (upper)
    sx = 186
    d.ellipse([sx - 12, 22, sx + 12, 46], fill=(230, 168, 24), outline=(40, 40, 44), width=2)
    d.ellipse([sx - 13, 56, sx + 13, 82], fill=(205, 34, 34), outline=(220, 220, 220), width=2)
    d.ellipse([sx - 7, 62, sx + 7, 76], fill=(26, 86, 175))

    reg = f"{letters} {digits}"
    d.text((216, 18), reg, fill=(14, 16, 18), font=f_pl)
    db.text((216, 18), reg, fill=245, font=f_pl)

    # Subtle reflective sheen grain
    n = fbm_noise(H, W, scales=(2, 4), weights=(0.6, 0.4), seed=hash(prefix) & 0xFFFF)
    arr = np.asarray(img, dtype=np.float32)
    arr *= (0.96 + 0.05 * n[:, :, None])
    save_rgb(arr, f"plate_{prefix}_albedo.png")
    bump.filter(ImageFilter.GaussianBlur(radius=0.8)).save(os.path.join(OUT_DIR, f"plate_{prefix}_bump.png"), "PNG")


# ---------------------------------------------------------------------------
# 2. DriveSim.org Commercial Branding Decal & Warning Chevrons
# ---------------------------------------------------------------------------
def gen_decals_and_chevrons():
    # DriveSim.org white-background / blue-red commercial van decal (512x160)
    W, H = 512, 160
    img = Image.new("RGB", (W, H), (235, 238, 241))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, W - 9, H - 9], radius=12, fill=(242, 244, 247), outline=(26, 68, 138), width=4)
    f_big = _font(58, bold=True)
    f_sub = _font(22, bold=True)
    d.text((28, 26), "DriveSim", fill=(20, 62, 138), font=f_big)
    d.text((318, 26), ".org", fill=(204, 38, 32), font=f_big)
    d.rectangle([28, 96, 310, 104], fill=(20, 62, 138))
    d.rectangle([314, 96, 480, 104], fill=(204, 38, 32))
    d.text((30, 114), "LOGISTIK & FAHRSCHULE  |  3.5t", fill=(54, 62, 74), font=f_sub)
    img.save(os.path.join(OUT_DIR, "decal_drivesim_van.png"), "PNG")

    # Red-white German DIN 30710 reflective warning chevron strip (512x256)
    W, H = 512, 256
    rw = Image.new("RGB", (W, H), (238, 240, 242))
    drw = ImageDraw.Draw(rw)
    step = 64
    for x in range(-H, W + H, step * 2):
        pts = [(x, H), (x + step, H), (x + step + H, 0), (x + H, 0)]
        drw.polygon(pts, fill=(214, 26, 22))
    arr = np.asarray(rw, dtype=np.float32)
    # Reflective diamond micro-prism pattern
    yy, xx = np.mgrid[0:H, 0:W]
    prism = 0.94 + 0.08 * np.sin(xx * 0.45) * np.sin(yy * 0.45)
    save_rgb(arr * prism[:, :, None], "chevron_red_white.png")

    # Yellow-black heavy recovery hazard chevron strip (512x256)
    yb = Image.new("RGB", (W, H), (236, 178, 16))
    dyb = ImageDraw.Draw(yb)
    for x in range(-H, W + H, step * 2):
        pts = [(x, H), (x + step, H), (x + step + H, 0), (x + H, 0)]
        dyb.polygon(pts, fill=(22, 24, 28))
    n = fbm_noise(H, W, scales=(4, 16), weights=(0.6, 0.4), seed=77)
    arr2 = np.asarray(yb, dtype=np.float32) * (0.90 + 0.14 * n[:, :, None])
    save_rgb(arr2, "chevron_yellow_black.png")


# ---------------------------------------------------------------------------
# 3. Crystal Headlights, Multi-Reflector Optics & Prismatic Taillights
# ---------------------------------------------------------------------------
def gen_lamp_textures():
    # Headlight fluted crystal bump & reflector albedo (512x512)
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # Vertical optical flutes with horizontal step bands
    flutes = 0.5 + 0.5 * np.sin(xx * (2.0 * math.pi / 12.0))
    bands = 0.5 + 0.5 * np.sin(yy * (2.0 * math.pi / 64.0))
    # Central circular clear projector / H4 bulb zone
    r = np.hypot(xx - S * 0.5, yy - S * 0.5) / (S * 0.45)
    clear_mask = np.clip((r - 0.25) / 0.25, 0.0, 1.0)
    bump = 128.0 + (flutes * 78.0 + bands * 24.0 - 50.0) * (0.35 + 0.65 * clear_mask)
    save_gray(bump, "headlight_flute_bump.png")

    # Round crystal headlight reflector face (for 4x4 / 6x6 / 8x8)
    rad = np.hypot((xx - S * 0.5) / (S * 0.5), (yy - S * 0.5) / (S * 0.5))
    ang = np.arctan2(yy - S * 0.5, xx - S * 0.5)
    ring_ref = 0.55 + 0.35 * np.cos(rad * 14.0) * np.exp(-rad * 0.9)
    radial_facets = 0.5 + 0.5 * np.cos(ang * 24.0)
    core_glow = np.exp(-(rad / 0.26) ** 2)
    base = np.clip(0.68 + 0.24 * ring_ref + 0.08 * radial_facets + 0.25 * core_glow, 0.0, 1.0)
    # Dark outer housing bezel ring
    bezel = np.clip((rad - 0.88) / 0.06, 0.0, 1.0)
    rgb = np.stack([base * 248.0, base * 244.0, base * 232.0], axis=-1)
    rgb = rgb * (1.0 - bezel[:, :, None]) + np.array([28.0, 30.0, 34.0]) * bezel[:, :, None]
    save_rgb(rgb, "headlight_round_crystal.png")

    # Rectangular Sprinter 901 headlight + amber corner blinker atlas (512x256)
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (225, 228, 230))
    d = ImageDraw.Draw(im)
    # Left 72%: multi-reflector main beam + high beam crystal chambers
    d.rounded_rectangle([6, 6, 366, H - 7], radius=14, fill=(215, 220, 225), outline=(42, 46, 52), width=6)
    # Parabolic reflector bowls
    for cx, cy, rx, ry in [(115, 128, 86, 86), (275, 128, 72, 76)]:
        for k in range(18, 0, -1):
            f = k / 18.0
            v = int(165 + 88 * (1.0 - f * 0.65))
            d.ellipse([cx - rx * f, cy - ry * f, cx + rx * f, cy + ry * f], fill=(v, v, int(v * 0.97)))
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(252, 248, 232), outline=(140, 145, 152), width=3)
    # Right 28%: amber wrap-around turn signal
    d.rounded_rectangle([372, 6, W - 7, H - 7], radius=12, fill=(228, 122, 14), outline=(42, 46, 52), width=6)
    for y_row in range(18, H - 18, 16):
        d.line([(380, y_row), (W - 14, y_row)], fill=(246, 154, 34), width=4)
    im.save(os.path.join(OUT_DIR, "headlight_sprinter_atlas.png"), "PNG")

    # Prismatic taillight bump (256x512)
    W, H = 256, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cell = (np.abs(((xx % 14) - 7.0) / 7.0) + np.abs(((yy % 14) - 7.0) / 7.0)) * 0.5
    save_gray(60.0 + cell * 175.0, "taillight_prism_bump.png")

    # Sprinter vertical taillight multi-chamber atlas (256x512)
    tl = Image.new("RGB", (W, H), (28, 28, 32))
    dt = ImageDraw.Draw(tl)
    # Top chamber: Brake / Fog Red
    dt.rounded_rectangle([14, 14, W - 15, 178], radius=12, fill=(182, 16, 14), outline=(22, 22, 26), width=5)
    # Second: Amber turn signal
    dt.rounded_rectangle([14, 186, W - 15, 294], radius=10, fill=(224, 124, 14), outline=(22, 22, 26), width=5)
    # Third: White reverse lamp
    dt.rounded_rectangle([14, 302, W - 15, 392], radius=10, fill=(224, 228, 232), outline=(22, 22, 26), width=5)
    # Bottom: Tail running / reflector red
    dt.rounded_rectangle([14, 400, W - 15, H - 15], radius=12, fill=(168, 14, 12), outline=(22, 22, 26), width=5)
    # Internal Fresnel horizontal ribs
    for y in range(24, H - 20, 12):
        dt.line([(20, y), (W - 21, y)], fill=(255, 255, 255), width=1)
    arr_tl = np.asarray(tl, dtype=np.float32)
    arr_tl *= (0.86 + 0.20 * cell[:, :, None])
    save_rgb(arr_tl, "taillight_sprinter_atlas.png")


# ---------------------------------------------------------------------------
# 4. Tires, Diamond Plate, Brake Rotor, Cargo Floor & Plywood
# ---------------------------------------------------------------------------
def gen_mechanical_textures():
    # Commercial van tire tread bump & albedo (512x512)
    # U in [0.24..0.76] = tread crown; U < 0.24 and U > 0.76 = smooth satin rubber sidewalls!
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u_norm = xx / S
    crown_mask = np.clip((u_norm - 0.21) / 0.04, 0.0, 1.0) * np.clip((0.79 - u_norm) / 0.04, 0.0, 1.0)
    groove = np.ones((S, S), dtype=np.float32)
    for gx in (0.33, 0.44, 0.56, 0.67):
        dist = np.abs(u_norm - gx)
        groove *= np.clip((dist - 0.012) / 0.010, 0.0, 1.0)
    sipe = np.clip(np.abs(np.sin((yy + xx * 0.22) * (2.0 * math.pi / 26.0))) * 2.2, 0.30, 1.0)
    tread = groove * sipe
    # Clean concentric sidewall bead ridge at u=0.12 and u=0.88
    sw_ring = np.exp(-((u_norm - 0.12) / 0.012) ** 2) + np.exp(-((u_norm - 0.88) / 0.012) ** 2)
    n = fbm_noise(S, S, scales=(4, 12), weights=(0.6, 0.4), seed=101)
    bump_van = 110.0 + (tread - 0.5) * 145.0 * crown_mask + sw_ring * 42.0 + (n - 0.5) * 10.0
    save_gray(bump_van, "tire_van_tread_bump.png")
    base_v = 24.0 + (tread * 12.0 * crown_mask) + (n - 0.5) * 6.0
    save_rgb(np.stack([base_v, base_v * 1.02, base_v * 1.06], axis=-1), "tire_van_albedo.png")

    # Deep-chevron off-road mud-terrain tire (clean dark rubber sidewalls, mud dust ONLY in crown tread!)
    u = u_norm - 0.5
    v = yy / S
    crown_m = np.clip((u_norm - 0.22) / 0.05, 0.0, 1.0) * np.clip((0.78 - u_norm) / 0.05, 0.0, 1.0)
    chev = np.sin((v * 18.0 + np.abs(u) * 5.2) * 2.0 * math.pi)
    center_gap = np.clip((np.abs(u) - 0.020) / 0.018, 0.0, 1.0)
    lug_mask = np.clip((chev + 0.12) * 3.0, 0.0, 1.0) * (0.35 + 0.65 * center_gap)
    n_mud = fbm_noise(S, S, scales=(6, 18, 36), weights=(0.5, 0.35, 0.15), seed=202)
    bump_mud = 100.0 + (lug_mask - 0.4) * 185.0 * crown_m + sw_ring * 52.0 + (n_mud - 0.5) * 10.0
    save_gray(bump_mud, "tire_mud_bump.png")
    # Subtle dry dust strictly inside recessed tread grooves on crown, clean dark vulcanized sidewall!
    mud_amt = crown_m * (1.0 - lug_mask) * np.clip((n_mud - 0.35) * 1.15, 0.0, 0.48)
    base_rub = np.array([25.0, 26.0, 28.0])[None, None, :] + (lug_mask * crown_m)[:, :, None] * 9.0
    mud_col = np.array([86.0, 72.0, 56.0])[None, None, :]
    mud_rgb = base_rub * (1.0 - mud_amt[:, :, None]) + mud_col * mud_amt[:, :, None]
    save_rgb(mud_rgb, "tire_mud_albedo.png")

    # Diamond treadplate (Riffelblech) bump & albedo (512x512)
    tile = 32
    tx = (xx % tile) / tile - 0.5
    ty = (yy % tile) / tile - 0.5
    cell_id = (xx // tile + yy // tile) % 2
    # Alternating orthogonal elongated lozenges
    rx = np.where(cell_id == 0, tx, ty)
    ry = np.where(cell_id == 0, ty, tx)
    loz = np.clip(1.0 - (np.abs(rx) / 0.36 + np.abs(ry) / 0.12), 0.0, 1.0)
    n_m = fbm_noise(S, S, scales=(4, 16, 32), weights=(0.45, 0.35, 0.20), seed=303)
    save_gray(95.0 + loz * 145.0 + (n_m - 0.5) * 16.0, "diamond_plate_bump.png")
    dp_v = 112.0 + loz * 48.0 + (n_m - 0.5) * 28.0
    save_rgb(np.stack([dp_v * 0.98, dp_v * 1.00, dp_v * 1.03], axis=-1), "diamond_plate_albedo.png")

    # Ventilated brake rotor radial brushed texture (512x512)
    rad = np.hypot(xx - S * 0.5, yy - S * 0.5) / (S * 0.5)
    ang = np.arctan2(yy - S * 0.5, xx - S * 0.5)
    grooves = 0.5 + 0.5 * np.sin(rad * 190.0)
    disc_zone = (rad > 0.44) & (rad < 0.96)
    v_rot = np.where(disc_zone, 152.0 + grooves * 44.0 + 14.0 * np.sin(ang * 8.0), 66.0)
    # Rust edge lip
    rust = np.clip((rad - 0.94) * 20.0, 0.0, 1.0)
    r_ch = v_rot * (1.0 - rust) + 108.0 * rust
    g_ch = v_rot * (1.0 - rust) + 74.0 * rust
    b_ch = v_rot * (1.0 - rust) + 56.0 * rust
    save_rgb(np.stack([r_ch, g_ch, b_ch], axis=-1), "brake_rotor_tex.png")

    # Anti-slip phenolic cargo plywood floor (Siebdruckplatte) + aluminum seam ribs (512x512)
    mesh_pat = (np.sin(xx * 0.78) * np.sin(yy * 0.78)) * 0.5 + 0.5
    plank_seam = ((np.abs((xx % 170) - 2) < 2) | (np.abs((yy % 256) - 2) < 2)).astype(np.float32)
    n_w = fbm_noise(S, S, scales=(4, 16, 48), weights=(0.45, 0.35, 0.20), seed=404)
    scuff = np.clip((n_w - 0.55) * 2.2, 0.0, 1.0)
    base_p = np.stack([
        74.0 + scuff * 36.0 + mesh_pat * 10.0,
        52.0 + scuff * 28.0 + mesh_pat * 7.0,
        38.0 + scuff * 22.0 + mesh_pat * 5.0,
    ], axis=-1)
    base_p *= (1.0 - 0.55 * plank_seam[:, :, None])
    save_rgb(base_p, "cargo_plywood_albedo.png")
    save_gray(110.0 + mesh_pat * 70.0 - plank_seam * 85.0 + (n_w - 0.5) * 24.0, "cargo_plywood_bump.png")

    # Birch plywood cargo side lining (512x512)
    grain = np.sin(yy * 0.08 + fbm_noise(S, S, scales=(8, 32), weights=(0.6, 0.4), seed=409) * 10.0) * 0.5 + 0.5
    n_b = fbm_noise(S, S, scales=(4, 24), weights=(0.5, 0.5), seed=410)
    birch = np.stack([
        186.0 + grain * 24.0 + (n_b - 0.5) * 22.0,
        154.0 + grain * 20.0 + (n_b - 0.5) * 18.0,
        112.0 + grain * 16.0 + (n_b - 0.5) * 16.0,
    ], axis=-1)
    save_rgb(birch, "cargo_birch_wall.png")


# ---------------------------------------------------------------------------
# 5. Realistic Spruce Bark + Sawn Log End-Grain + Weathered Paints & Canvas
# ---------------------------------------------------------------------------
def gen_organic_and_weathered_textures():
    # Realistic fissured European Spruce Bark (1024x1024 -> crisp close-up logs!)
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # Longitudinal deep bark furrows along V (yy) with scaly horizontal cracks
    warp = fbm_noise(S, S, scales=(8, 24, 64), weights=(0.5, 0.35, 0.15), seed=511)
    fine = fbm_noise(S, S, scales=(2, 6, 16), weights=(0.5, 0.35, 0.15), seed=512)
    # Multi-frequency vertical ridges
    ridg1 = np.abs(np.sin((xx / S * 22.0 + warp * 2.2) * math.pi))
    ridg2 = np.abs(np.sin((xx / S * 47.0 - warp * 3.1) * math.pi))
    scales_h = 0.5 + 0.5 * np.sin((yy / S * 19.0 + warp * 4.0) * 2.0 * math.pi)
    bark_h = np.clip(0.45 * (ridg1 ** 0.65) + 0.30 * (ridg2 ** 0.8) + 0.25 * fine * (0.55 + 0.45 * scales_h), 0.0, 1.0)
    # Deep dark fissures, reddish-brown outer scales, subtle lichen/gray-green patches
    lichen = np.clip((fbm_noise(S, S, scales=(12, 32), weights=(0.6, 0.4), seed=513) - 0.68) * 3.8, 0.0, 0.55)
    r_ch = 34.0 + bark_h * 76.0 + fine * 16.0
    g_ch = 24.0 + bark_h * 52.0 + fine * 12.0
    b_ch = 17.0 + bark_h * 34.0 + fine * 9.0
    rgb_bark = np.stack([r_ch, g_ch, b_ch], axis=-1)
    lichen_col = np.array([108.0, 118.0, 92.0])[None, None, :]
    rgb_bark = rgb_bark * (1.0 - lichen[:, :, None]) + lichen_col * lichen[:, :, None]
    save_rgb(rgb_bark, "spruce_bark_albedo.png")
    save_gray(bark_h * 245.0, "spruce_bark_bump.png")

    # Sawn Spruce Log End-Grain with concentric annual rings + radial drying checks (512x512)
    cx, cy = S * 0.5, S * 0.5
    ang = np.arctan2(yy - cy, xx - cx)
    n_ring = fbm_noise(S, S, scales=(8, 24), weights=(0.65, 0.35), seed=520)
    r = np.hypot(xx - cx, yy - cy) / (S * 0.48)
    r_wob = r + (n_ring - 0.5) * 0.06
    rings = 0.5 + 0.5 * np.sin(r_wob * 58.0)
    # Heartwood slightly darker than sapwood, dark bark rim at r > 0.90
    heart = np.exp(-(r_wob / 0.45) ** 2) * 0.16
    bark_rim = np.clip((r_wob - 0.89) / 0.04, 0.0, 1.0)
    # 3 thin radial drying cracks
    crack = np.zeros((S, S), dtype=np.float32)
    for ca in (0.4, 2.3, -1.7):
        da = np.abs(np.arctan2(np.sin(ang - ca), np.cos(ang - ca)))
        crack = np.maximum(crack, np.clip(1.0 - da / 0.018, 0.0, 1.0) * np.clip(1.0 - r_wob / 0.78, 0.0, 1.0))
    wood_r = (212.0 - heart * 68.0 - rings * 34.0) * (1.0 - crack * 0.65)
    wood_g = (176.0 - heart * 62.0 - rings * 36.0) * (1.0 - crack * 0.65)
    wood_b = (122.0 - heart * 52.0 - rings * 32.0) * (1.0 - crack * 0.65)
    end_rgb = np.stack([wood_r, wood_g, wood_b], axis=-1)
    rim_col = np.array([56.0, 38.0, 26.0])[None, None, :]
    end_rgb = end_rgb * (1.0 - bark_rim[:, :, None]) + rim_col * bark_rim[:, :, None]
    save_rgb(end_rgb, "spruce_endgrain_albedo.png")

    # Smooth Satin Expedition Alpine Olive Metallic Paint (4x4) with refined subtle micro-wear
    n1 = fbm_noise(S, S, scales=(8, 24, 64), weights=(0.45, 0.35, 0.20), seed=601)
    n2 = fbm_noise(S, S, scales=(4, 12), weights=(0.60, 0.40), seed=602)
    ol_r = 54.0 + (n1 - 0.5) * 8.0 + (n2 - 0.5) * 4.0
    ol_g = 76.0 + (n1 - 0.5) * 10.0 + (n2 - 0.5) * 5.0
    ol_b = 52.0 + (n1 - 0.5) * 8.0 + (n2 - 0.5) * 4.0
    save_rgb(np.stack([ol_r, ol_g, ol_b], axis=-1), "offroad4x4_paint_albedo.png")
    save_gray(102.0 + (n1 - 0.5) * 28.0 + (n2 - 0.5) * 14.0, "offroad4x4_paint_rough.png")

    # Refined Heavy Industrial Powder-Coated Steel (winch bumper, chassis, crane) — crisp dark gunmetal
    n_s = fbm_noise(S, S, scales=(8, 24, 64), weights=(0.45, 0.35, 0.20), seed=610)
    scratches = fbm_noise(S, S, scales=(3, 8), weights=(0.65, 0.35), seed=611)
    steel_v = 40.0 + (n_s - 0.5) * 14.0 + np.clip((scratches - 0.78) * 3.5, 0.0, 1.0) * 26.0
    st_rgb = np.stack([steel_v, steel_v * 1.03, steel_v * 1.07], axis=-1)
    save_rgb(st_rgb, "weathered_steel_albedo.png")
    save_gray(124.0 + (0.5 - n_s) * 34.0, "weathered_steel_rough.png")

    # 6x6 Forestry Truck Satin Signal-Orange Enamel Steel (clean subtle weathering, zero repeating blotch)
    n6 = fbm_noise(S, S, scales=(8, 24, 64), weights=(0.45, 0.35, 0.20), seed=620)
    p6 = np.stack([
        204.0 + (n6 - 0.5) * 14.0,
        84.0 + (n6 - 0.5) * 10.0,
        20.0 + (n6 - 0.5) * 6.0,
    ], axis=-1)
    save_rgb(p6, "truck6x6_paint_albedo.png")

    # 8x8 Arctic Recovery Deep Navy Blue Enamel Steel (refined subtle satin variation)
    n8 = fbm_noise(S, S, scales=(8, 24, 64), weights=(0.45, 0.35, 0.20), seed=630)
    p8 = np.stack([
        28.0 + (n8 - 0.5) * 8.0,
        56.0 + (n8 - 0.5) * 12.0,
        98.0 + (n8 - 0.5) * 14.0,
    ], axis=-1)
    save_rgb(p8, "truck8x8_paint_albedo.png")

    # Heavy Military Olive Canvas Tarp (soft natural waterproof fabric folds)
    weave = (np.sin(xx * 1.8) + np.sin(yy * 1.8)) * 0.18 + 0.5
    folds = 0.5 + 0.5 * np.sin((xx / S * 2.5 + fbm_noise(S, S, scales=(24, 64), weights=(0.6, 0.4), seed=640) * 1.2) * math.pi)
    n_c = fbm_noise(S, S, scales=(8, 32), weights=(0.6, 0.4), seed=641)
    tarp = np.stack([
        76.0 + folds * 18.0 + weave * 5.0 + (n_c - 0.5) * 10.0,
        84.0 + folds * 18.0 + weave * 5.0 + (n_c - 0.5) * 10.0,
        62.0 + folds * 14.0 + weave * 4.0 + (n_c - 0.5) * 8.0,
    ], axis=-1)
    save_rgb(tarp, "canvas_tarp_albedo.png")
    save_gray(90.0 + folds * 95.0 + weave * 18.0, "canvas_tarp_bump.png")

    # Woven dark commercial seat fabric (256x256)
    S2 = 256
    yy2, xx2 = np.mgrid[0:S2, 0:S2].astype(np.float32)
    twill = 0.5 + 0.5 * np.sin((xx2 + yy2) * 0.85) * np.cos((xx2 - yy2) * 0.42)
    speck = fbm_noise(S2, S2, scales=(2, 6), weights=(0.6, 0.4), seed=650)
    fab = np.stack([
        48.0 + twill * 18.0 + speck * 14.0,
        52.0 + twill * 20.0 + speck * 16.0,
        60.0 + twill * 24.0 + speck * 20.0,
    ], axis=-1)
    save_rgb(fab, "seat_fabric_albedo.png")
    save_gray(85.0 + twill * 115.0, "seat_fabric_bump.png")

    # Dashboard soft-grain vinyl bump (256x256)
    grain_d = fbm_noise(S2, S2, scales=(1, 2, 4), weights=(0.45, 0.35, 0.20), seed=660)
    save_gray(grain_d * 255.0, "dash_grain_bump.png")


# ---------------------------------------------------------------------------
# 6. Cockpit Instrument Clusters, Radios, HVAC & Off-Road Topo NavScreen
# ---------------------------------------------------------------------------
def _draw_analog_dial(d, cx, cy, r_outer, ticks, labels, start_deg, end_deg, needle_frac,
                      red_from_frac=None, unit_txt="", sub_txt="", ring_col=(72, 78, 88), needle_col=(252, 74, 24)):
    d.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
              fill=(10, 12, 16), outline=ring_col, width=4)
    d.ellipse([cx - r_outer + 7, cy - r_outer + 7, cx + r_outer - 7, cy + r_outer - 7],
              fill=(13, 15, 20), outline=(34, 38, 46), width=2)
    if red_from_frac is not None:
        for k in range(28):
            f0 = red_from_frac + (1.0 - red_from_frac) * (k / 28.0)
            f1 = red_from_frac + (1.0 - red_from_frac) * ((k + 1) / 28.0)
            a0 = math.radians(start_deg + (end_deg - start_deg) * f0)
            a1 = math.radians(start_deg + (end_deg - start_deg) * f1)
            pts = [
                (cx + (r_outer - 12) * math.cos(a0), cy + (r_outer - 12) * math.sin(a0)),
                (cx + (r_outer - 24) * math.cos(a0), cy + (r_outer - 24) * math.sin(a0)),
                (cx + (r_outer - 24) * math.cos(a1), cy + (r_outer - 24) * math.sin(a1)),
                (cx + (r_outer - 12) * math.cos(a1), cy + (r_outer - 12) * math.sin(a1)),
            ]
            d.polygon(pts, fill=(215, 36, 28))
    n_minor = (ticks - 1) * 2
    for k in range(n_minor + 1):
        frac = k / max(n_minor, 1)
        ang = math.radians(start_deg + (end_deg - start_deg) * frac)
        is_maj = (k % 2 == 0)
        r0 = r_outer - 11
        r1 = r_outer - (28 if is_maj else 19)
        in_red = red_from_frac is not None and frac >= red_from_frac
        col = (242, 54, 42) if in_red else ((238, 240, 246) if is_maj else (228, 162, 62))
        d.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=col, width=3 if is_maj else 2)
    f_num = _font(max(13, int(r_outer * 0.16)), bold=True)
    for i, lbl in enumerate(labels):
        frac = i / max(len(labels) - 1, 1)
        ang = math.radians(start_deg + (end_deg - start_deg) * frac)
        rn = r_outer - int(r_outer * 0.35)
        tx = cx + rn * math.cos(ang)
        ty = cy + rn * math.sin(ang)
        bb = d.textbbox((0, 0), lbl, font=f_num)
        in_red = red_from_frac is not None and frac >= red_from_frac
        col = (245, 72, 56) if in_red else (240, 244, 248)
        d.text((tx - (bb[2] - bb[0]) * 0.5, ty - (bb[3] - bb[1]) * 0.5 - 2), lbl, fill=col, font=f_num)
    if unit_txt:
        fu = _font(max(11, int(r_outer * 0.11)), bold=True)
        bb = d.textbbox((0, 0), unit_txt, font=fu)
        d.text((cx - (bb[2] - bb[0]) * 0.5, cy - int(r_outer * 0.26)), unit_txt, fill=(195, 200, 210), font=fu)
    if sub_txt:
        fs = _font(max(10, int(r_outer * 0.095)), bold=False)
        bb = d.textbbox((0, 0), sub_txt, font=fs)
        d.text((cx - (bb[2] - bb[0]) * 0.5, cy + int(r_outer * 0.34)), sub_txt, fill=(176, 182, 192), font=fs)
    na = math.radians(start_deg + (end_deg - start_deg) * needle_frac)
    ca, sa = math.cos(na), math.sin(na)
    px, py = -sa, ca
    tip = (cx + (r_outer - 18) * ca, cy + (r_outer - 18) * sa)
    tail = (cx - 18 * ca, cy - 18 * sa)
    d.polygon([tail, (cx + px * 4.5, cy + py * 4.5), tip, (cx - px * 4.5, cy - py * 4.5)], fill=needle_col)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(28, 32, 38), outline=(88, 92, 102), width=2)


def gen_cockpit_textures():
    # 1. Mercedes-Benz Sprinter W901 CDI Instrument Cluster (1024x384)
    W, H = 1024, 384
    im = Image.new("RGB", (W, H), (14, 16, 20))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 12, W - 13, H - 13], radius=24, fill=(18, 20, 25), outline=(52, 56, 66), width=3)
    _draw_analog_dial(d, 246, 200, 148, 10, ["0", "20", "40", "60", "80", "100", "120", "140", "160", "180"],
                      135.0, 405.0, 0.0, unit_txt="km/h", sub_txt="VDO  CDI")
    _draw_analog_dial(d, 778, 200, 148, 6, ["0", "1", "2", "3", "4", "5"],
                      135.0, 405.0, 0.17, red_from_frac=0.84, unit_txt="1/min x1000", sub_txt="316 CDI")
    # Warning icons + amber ASSYST LCD + diesel/coolant bars
    d.rounded_rectangle([418, 32, 606, 78], radius=8, fill=(12, 14, 18), outline=(48, 52, 62), width=2)
    d.polygon([(442, 55), (458, 44), (458, 66)], fill=(42, 178, 72))
    d.polygon([(582, 55), (566, 44), (566, 66)], fill=(42, 178, 72))
    fw = _font(15, bold=True)
    d.text((474, 46), "(P)", fill=(235, 42, 34), font=fw)
    d.text((516, 46), "ASR", fill=(238, 162, 28), font=fw)
    d.rounded_rectangle([422, 96, 602, 212], radius=8, fill=(28, 16, 6), outline=(74, 78, 88), width=3)
    d.rounded_rectangle([430, 104, 594, 204], radius=5, fill=(238, 128, 18))
    d.text((442, 114), "248 612", fill=(22, 12, 4), font=_font(24, bold=True))
    d.text((554, 122), "km", fill=(32, 18, 8), font=_font(15, bold=True))
    d.line([(438, 148), (586, 148)], fill=(120, 56, 10), width=2)
    d.text((442, 156), "14:35", fill=(22, 12, 4), font=_font(15, bold=True))
    d.text((516, 156), "+18.5C", fill=(22, 12, 4), font=_font(15, bold=True))
    d.text((442, 180), "TRIP 184.2", fill=(38, 20, 8), font=_font(14, bold=True))
    for y0, title, frac, lr in [(228, "DIESEL", 0.72, ("R", "1/1")), (302, "TEMP C", 0.52, ("40", "120"))]:
        d.rounded_rectangle([420, y0, 604, y0 + 62], radius=6, fill=(14, 16, 20), outline=(54, 58, 68), width=2)
        d.text((428, y0 + 5), title, fill=(215, 220, 228), font=_font(13, bold=True))
        for k in range(8):
            sx0 = 430 + k * 20
            col = (238, 140, 28) if k / 8.0 < frac else (38, 42, 48)
            d.rectangle([sx0, y0 + 26, sx0 + 16, y0 + 42], fill=col)
        d.text((430, y0 + 45), lr[0], fill=(180, 185, 195), font=_font(11, bold=False))
        d.text((572, y0 + 45), lr[1], fill=(180, 185, 195), font=_font(11, bold=False))
    im.save(os.path.join(OUT_DIR, "sprinter_cluster_cdi.png"), "PNG")

    # 2. MB Sound 30 Radio & HVAC panel (512x160)
    RW, RH = 512, 160
    rad_im = Image.new("RGB", (RW, RH), (20, 22, 26))
    dr = ImageDraw.Draw(rad_im)
    dr.rounded_rectangle([4, 4, RW - 5, RH - 5], radius=8, fill=(24, 26, 32), outline=(62, 66, 76), width=3)
    dr.rounded_rectangle([96, 14, 416, 26], radius=4, fill=(8, 9, 12), outline=(48, 52, 60), width=2)
    dr.text((14, 12), "MB SOUND 30", fill=(208, 212, 220), font=_font(12, bold=True))
    dr.rounded_rectangle([104, 38, 408, 98], radius=6, fill=(24, 14, 6), outline=(66, 70, 80), width=2)
    dr.rounded_rectangle([110, 44, 402, 92], radius=4, fill=(234, 128, 20))
    dr.text((122, 49), "FM1  HR3  89.5 MHz", fill=(24, 12, 4), font=_font(19, bold=True))
    dr.text((124, 74), "RDS   TP   STEREO", fill=(45, 22, 8), font=_font(12, bold=True))
    dr.ellipse([24, 52, 82, 110], fill=(16, 18, 22), outline=(92, 96, 108), width=3)
    for k in range(6):
        bx = 108 + k * 50
        dr.rounded_rectangle([bx, 112, bx + 42, 142], radius=4, fill=(32, 36, 44), outline=(74, 78, 88), width=2)
        dr.text((bx + 16, 119), str(k + 1), fill=(236, 152, 54), font=_font(13, bold=True))
    rad_im.save(os.path.join(OUT_DIR, "sprinter_sound30_radio.png"), "PNG")

    # 3. Off-Road 4x4 Expedition VDO Cluster + Diff-Lock Panel (1024x384)
    im4 = Image.new("RGB", (W, H), (16, 18, 19))
    d4 = ImageDraw.Draw(im4)
    d4.rounded_rectangle([12, 12, W - 13, H - 13], radius=20, fill=(20, 23, 24), outline=(66, 74, 68), width=4)
    _draw_analog_dial(d4, 210, 198, 138, 10, ["0", "20", "40", "60", "80", "100", "120", "140", "160", "180"],
                      135.0, 405.0, 0.0, unit_txt="km/h", sub_txt="G 300 TD", ring_col=(140, 146, 152))
    _draw_analog_dial(d4, 512, 198, 138, 7, ["0", "1", "2", "3", "4", "5", "6"],
                      135.0, 405.0, 0.14, red_from_frac=0.80, unit_txt="RPM x1000", sub_txt="VDO", ring_col=(140, 146, 152))
    _draw_analog_dial(d4, 760, 122, 74, 5, ["E", "", "1/2", "", "F"], 150.0, 390.0, 0.78, unit_txt="FUEL", ring_col=(120, 126, 132))
    _draw_analog_dial(d4, 916, 122, 74, 5, ["40", "", "80", "", "120"], 150.0, 390.0, 0.50, red_from_frac=0.82, unit_txt="TEMP", ring_col=(120, 126, 132))
    # 3 Differential lock indicator switches (Center / Rear / Front)
    for idx, lbl in enumerate(["DIFF C", "DIFF R", "DIFF F"]):
        bx = 696 + idx * 102
        d4.rounded_rectangle([bx, 238, bx + 90, 336], radius=8, fill=(28, 30, 34), outline=(92, 98, 106), width=2)
        d4.rectangle([bx + 18, 254, bx + 72, 268], fill=(238, 148, 24) if idx == 0 else (64, 42, 20))
        d4.text((bx + 14, 286), lbl, fill=(224, 228, 232), font=_font(16, bold=True))
        d4.text((bx + 22, 310), "LOCK", fill=(214, 62, 42), font=_font(13, bold=True))
    im4.save(os.path.join(OUT_DIR, "offroad4x4_cluster.png"), "PNG")

    # 4. Heavy 6x6 / 8x8 Truck Multi-Gauge Air-Brake & Tachograph Cluster (1024x384)
    im6 = Image.new("RGB", (W, H), (16, 18, 22))
    d6 = ImageDraw.Draw(im6)
    d6.rounded_rectangle([10, 10, W - 11, H - 11], radius=16, fill=(20, 22, 28), outline=(72, 78, 88), width=4)
    _draw_analog_dial(d6, 185, 196, 132, 7, ["0", "20", "40", "60", "80", "100", "120"],
                      135.0, 405.0, 0.0, unit_txt="km/h", sub_txt="TACHOGRAPH", ring_col=(130, 136, 144))
    _draw_analog_dial(d6, 470, 196, 132, 7, ["0", "5", "10", "15", "20", "25", "30"],
                      135.0, 405.0, 0.22, red_from_frac=0.78, unit_txt="x100 RPM", sub_txt="V8 DIESEL", ring_col=(130, 136, 144))
    _draw_analog_dial(d6, 725, 118, 76, 6, ["0", "2", "4", "6", "8", "10"], 145.0, 395.0, 0.82, unit_txt="AIR 1 BAR", needle_col=(246, 188, 28))
    _draw_analog_dial(d6, 902, 118, 76, 6, ["0", "2", "4", "6", "8", "10"], 145.0, 395.0, 0.80, unit_txt="AIR 2 BAR", needle_col=(246, 188, 28))
    _draw_analog_dial(d6, 725, 284, 72, 5, ["0", "", "4", "", "8"], 150.0, 390.0, 0.56, unit_txt="OIL BAR")
    _draw_analog_dial(d6, 902, 284, 72, 5, ["18", "", "24", "", "30"], 150.0, 390.0, 0.62, unit_txt="24V BATT")
    im6.save(os.path.join(OUT_DIR, "heavy_truck_cluster.png"), "PNG")

    # 5. Off-Road Topographic GPS & Inclinometer NavScreen (512x320)
    NW, NH = 512, 320
    nav = Image.new("RGB", (NW, NH), (14, 24, 30))
    dn = ImageDraw.Draw(nav)
    # Subtle topo contour lines
    yy, xx = np.mgrid[0:NH, 0:NW].astype(np.float32)
    topo = fbm_noise(NH, NW, scales=(24, 64), weights=(0.6, 0.4), seed=707)
    contour = (np.abs((topo * 12.0) % 1.0 - 0.5) < 0.045).astype(np.float32)
    nav_arr = np.asarray(nav, dtype=np.float32)
    nav_arr[:, :, 0] += contour * 34.0
    nav_arr[:, :, 1] += contour * 92.0
    nav_arr[:, :, 2] += contour * 68.0
    nav = Image.fromarray(np.clip(nav_arr, 0, 255).astype(np.uint8))
    dn = ImageDraw.Draw(nav)
    # Route line + waypoint arrow
    dn.line([(48, 276), (148, 212), (256, 168), (344, 102), (442, 48)], fill=(48, 218, 255), width=5)
    dn.polygon([(256, 146), (242, 180), (256, 172), (270, 180)], fill=(255, 198, 28))
    # Header & telemetry HUD bar
    dn.rectangle([0, 0, NW, 38], fill=(10, 18, 24))
    dn.text((14, 9), "DRIVESIM NAV  |  N51.25 E9.42", fill=(180, 232, 248), font=_font(16, bold=True))
    dn.rectangle([0, NH - 44, NW, NH], fill=(10, 18, 24))
    dn.text((16, NH - 32), "PITCH +2.4   ROLL -1.1   AWD LOCK   ALT 342m", fill=(238, 196, 62), font=_font(15, bold=True))
    nav.save(os.path.join(OUT_DIR, "offroad_nav_topo.png"), "PNG")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    gen_license_plate("KS", "DS", "901", "ks_ds_901")
    gen_license_plate("KS", "OR", "404", "ks_or_404")
    gen_license_plate("KS", "OR", "606", "ks_or_606")
    gen_license_plate("KS", "OR", "808", "ks_or_808")
    gen_decals_and_chevrons()
    gen_lamp_textures()
    gen_mechanical_textures()
    gen_organic_and_weathered_textures()
    gen_cockpit_textures()
    files = sorted(os.listdir(OUT_DIR))
    print(f"[TEXTURES] Generated {len(files)} PBR texture files in {OUT_DIR}")
    for fn in files:
        sz = os.path.getsize(os.path.join(OUT_DIR, fn)) // 1024
        print(f"  - {fn:34s} ({sz:4d} KB)")


if __name__ == "__main__":
    main()
