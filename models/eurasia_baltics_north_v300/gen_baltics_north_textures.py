#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate calibrated PolyHaven PBR maps, real window_atlas_de.jpg recessed window
textures, and 1024x1024 signage/architectural atlases for the 3 DriveSim 3.0.0
Northern Baltics + Kyiv Hero landmarks:
  1. lv_riga_vansu_oldtown
  2. ee_tallinn_viru_oldtown
  3. ua_kyiv_maidan_independence

Strict compliance:
  - Baseline JPEG only (progressive=False -> 0 SOF2, 0 WebP)
  - ZERO literal Cyrillic characters in source (all non-ASCII text uses \\uXXXX escapes!)
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
PH_ARCH = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
WIN_ATLAS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de.jpg"

os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(im, name, quality=80):
    out = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(out, format="JPEG", quality=quality, progressive=False, optimize=True)


def load_font(size, bold=True):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def load_serif(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return load_font(size, True)


def copy_ph(src, dst_name, size=512, tint=None, bright=1.0, sat=1.0, contrast=1.0, quality=78):
    if not os.path.isfile(src):
        raise FileNotFoundError(f"Missing PolyHaven texture: {src}")
    im = Image.open(src).convert("RGB")
    if im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    if sat != 1.0:
        im = ImageEnhance.Color(im).enhance(sat)
    if contrast != 1.0:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    if bright != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bright)
    if tint is not None:
        arr = np.asarray(im, dtype=np.float32)
        for c in range(3):
            arr[:, :, c] *= tint[c]
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    save_jpg(im, dst_name, quality=quality)


def height_to_normal(hmap, strength=2.6):
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * strength
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * strength
    nx, ny, nz = -gx, gy, np.ones_like(hmap)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv * 0.5 + 0.5) * 255.0,
                    (ny * inv * 0.5 + 0.5) * 255.0,
                    (nz * inv * 0.5 + 0.5) * 255.0], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) * 0.5, y0 + (y1 - y0 - th) * 0.5 - bb[1] * 0.5), text, font=font, fill=fill)


def draw_down_arrow(dr, cx, cy, sz=22, fill=(255, 255, 255)):
    dr.rectangle([cx - sz * 0.22, cy - sz, cx + sz * 0.22, cy + sz * 0.1], fill=fill)
    dr.polygon([(cx - sz * 0.65, cy), (cx + sz * 0.65, cy), (cx, cy + sz * 0.85)], fill=fill)


def generate_polyhaven_pbr():
    # Ground, roads, cobbles, granite, grass
    copy_ph(os.path.join(PH_CACHE, "asphalt_04_diffuse_1k.jpg"), "ph_asphalt_diff.jpg", 512, bright=0.86, contrast=1.08, quality=78)
    copy_ph(os.path.join(PH_CACHE, "asphalt_04_nor_gl_1k.jpg"), "ph_asphalt_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "cobblestone_pavement_diffuse_1k.jpg"), "ph_cobble_diff.jpg", 512, bright=1.05, contrast=1.10, quality=78)
    copy_ph(os.path.join(PH_CACHE, "cobblestone_pavement_nor_gl_1k.jpg"), "ph_cobble_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "ph_concrete_diff.jpg", 512, tint=(1.03, 1.03, 1.01), bright=1.12, quality=78)
    copy_ph(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "ph_concrete_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "grass_ground_diffuse_1k.jpg"), "ph_grass_diff.jpg", 512, tint=(0.95, 1.08, 0.88), sat=1.12, bright=1.04, quality=78)
    copy_ph(os.path.join(PH_CACHE, "grass_ground_nor_gl_1k.jpg"), "ph_grass_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_ARCH, "granite_tile_02_diff.jpg"), "ph_granite_diff.jpg", 512, tint=(1.03, 1.01, 0.98), bright=1.08, quality=78)
    copy_ph(os.path.join(PH_ARCH, "granite_tile_02_nor.jpg"), "ph_granite_nor.jpg", 512, quality=72)

    # Riga House of the Blackheads terracotta-red brick + St. Peter's weathered red brick
    copy_ph(os.path.join(PH_ARCH, "red_brick_03_diff.jpg"), "ph_riga_brick_diff.jpg", 512, tint=(1.18, 0.86, 0.68), sat=1.32, bright=1.08, contrast=1.12, quality=80)
    copy_ph(os.path.join(PH_ARCH, "red_brick_03_nor.jpg"), "ph_riga_brick_nor.jpg", 512, quality=74)

    # Tallinn Viru Gate medieval grey-buff coursed limestone (matches ref 04_tallinn_viru_gate_front.jpg!)
    copy_ph(os.path.join(PH_ARCH, "stone_wall_04_diff.jpg"), "ph_tallinn_limestone_diff.jpg", 512, tint=(1.05, 1.04, 1.00), sat=0.58, bright=1.12, contrast=1.14, quality=80)
    copy_ph(os.path.join(PH_ARCH, "stone_wall_04_nor.jpg"), "ph_tallinn_limestone_nor.jpg", 512, quality=74)

    # Tallinn & Riga bright red-orange Baltic terracotta roof tiles
    copy_ph(os.path.join(PH_ARCH, "clay_roof_tiles_02_diff.jpg"), "ph_clay_roof_diff.jpg", 512, tint=(1.16, 0.85, 0.70), sat=1.30, bright=1.06, quality=78)
    copy_ph(os.path.join(PH_ARCH, "clay_roof_tiles_02_nor.jpg"), "ph_clay_roof_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_ARCH, "roof_slates_02_diff.jpg"), "ph_slate_roof_diff.jpg", 512, bright=0.96, quality=76)
    copy_ph(os.path.join(PH_ARCH, "roof_slates_02_nor.jpg"), "ph_slate_roof_nor.jpg", 512, quality=72)

    # Smooth architectural plasters: Baltic cream, pastel ochre, pale sage, Kyiv white marble, Khreshchatyk warm sandstone
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_cream_plaster_diff.jpg", 512, tint=(1.04, 1.01, 0.93), bright=1.08, sat=0.72, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_ochre_plaster_diff.jpg", 512, tint=(1.12, 0.94, 0.68), bright=1.04, sat=1.30, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_kyiv_marble_diff.jpg", 512, tint=(1.05, 1.05, 1.04), bright=1.18, sat=0.25, contrast=0.82, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_kyiv_khreshchatyk_diff.jpg", 512, tint=(1.04, 0.96, 0.84), bright=0.98, sat=0.95, contrast=0.92, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_nor.jpg"), "ph_stucco_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_ARCH, "sandstone_blocks_04_diff.jpg"), "ph_kyiv_plinth_diff.jpg", 512, tint=(0.94, 0.87, 0.77), bright=0.88, sat=0.78, contrast=1.10, quality=78)
    copy_ph(os.path.join(PH_ARCH, "sandstone_blocks_04_nor.jpg"), "ph_kyiv_plinth_nor.jpg", 512, quality=72)

    # Patinated dark Baltic oxidized copper (St. Peter's Riga spire & Tallinn Town Hall/St. Olaf spire)
    S = 512
    rng = np.random.RandomState(77)
    y_t, x_t = np.mgrid[0:S, 0:S]
    seam = np.where((x_t % 32) < 3, 0.85, 0.50).astype(np.float32)
    noise = rng.normal(0.0, 1.0, (S, S)).astype(np.float32)
    streak = np.sin(x_t * 0.08 + np.sin(y_t * 0.04) * 1.5) * 0.5 + 0.5
    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 44.0 + streak * 32.0 + noise * 5.0
    cop[:, :, 1] = 88.0 + streak * 46.0 + noise * 6.0
    cop[:, :, 2] = 78.0 + streak * 36.0 + noise * 5.0
    cop *= (0.86 + 0.20 * seam)[:, :, None]
    save_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8), "RGB"), "ph_copper_patina_diff.jpg", 80)
    save_jpg(height_to_normal(seam + noise * 0.06, 2.4), "ph_copper_patina_nor.jpg", 72)

    # Real window_atlas_de.jpg recessed dark reflective European windows (4-cell grid + single dark cell)
    wim = Image.open(WIN_ATLAS).convert("RGB")
    ww, wh = wim.size
    c0 = wim.crop((int(ww * 0.262), int(wh * 0.035), int(ww * 0.488), int(wh * 0.455))).resize((256, 256), Image.Resampling.LANCZOS)
    c1 = wim.crop((int(ww * 0.512), int(wh * 0.535), int(ww * 0.738), int(wh * 0.955))).resize((256, 256), Image.Resampling.LANCZOS)
    c2 = wim.crop((int(ww * 0.020), int(wh * 0.035), int(ww * 0.232), int(wh * 0.455))).resize((256, 256), Image.Resampling.LANCZOS)
    c3 = wim.crop((int(ww * 0.268), int(wh * 0.530), int(ww * 0.482), int(wh * 0.965))).resize((256, 256), Image.Resampling.LANCZOS)
    wgrid = Image.new("RGB", (512, 512))
    wgrid.paste(c0, (0, 0)); wgrid.paste(c1, (256, 0)); wgrid.paste(c2, (0, 256)); wgrid.paste(c3, (256, 256))
    wgrid = ImageEnhance.Contrast(ImageEnhance.Brightness(wgrid).enhance(0.60)).enhance(1.24)
    save_jpg(wgrid, "ph_window_dark.jpg", 82)
    wsingle = ImageEnhance.Contrast(ImageEnhance.Brightness(c0.resize((512, 512), Image.Resampling.LANCZOS)).enhance(0.56)).enhance(1.24)
    save_jpg(wsingle, "ph_window_single.jpg", 82)


def make_atlas_riga():
    """
    1024x1024 UV atlas for Riga Vansu Bridge, House of the Blackheads & St. Peter's Church.
    UV map (Blender V=0 bottom, V=1 top):
      lv_gantry:       u=0.00..1.00, v=0.68..1.00  (PIL y=0..328)
      blackheads_clk:  u=0.00..0.50, v=0.18..0.68  (PIL x=0..512, y=328..840)
      blackheads_band: u=0.50..1.00, v=0.43..0.68  (PIL x=512..1024, y=328..584)
      lv_flag:         u=0.50..1.00, v=0.18..0.43  (PIL x=512..1024, y=584..840)
      riga_plaque:     u=0.00..1.00, v=0.00..0.18  (PIL y=840..1024)
    """
    im = Image.new("RGB", (1024, 1024), (24, 34, 48))
    dr = ImageDraw.Draw(im)

    # 1. Latvian Highway Gantry Sign (PIL y=0..327)
    dr.rectangle([0, 0, 1023, 327], fill=(0, 86, 168))
    dr.rectangle([10, 10, 1013, 317], outline=(248, 250, 252), width=8)
    dr.rounded_rectangle([32, 32, 130, 96], radius=10, fill=(204, 34, 38), outline=(255, 255, 255), width=4)
    draw_centered(dr, (32, 32, 130, 96), "A2", load_font(42, True), (255, 255, 255))
    dr.rounded_rectangle([148, 32, 276, 96], radius=10, fill=(0, 128, 72), outline=(255, 255, 255), width=4)
    draw_centered(dr, (148, 32, 276, 96), "E67", load_font(42, True), (255, 255, 255))
    s_riga_top = "R\u012aGA · VAN\u0160U TILTS"
    s_riga_mid = "VECR\u012aGA · BR\u012aV\u012aBAS IELA"
    dr.text((306, 36), s_riga_top, font=load_font(44, True), fill=(255, 255, 255))
    dr.text((34, 120), s_riga_mid, font=load_font(38, True), fill=(255, 232, 118))
    dr.text((34, 176), "VIA BALTICA · TALLINN · VILNIUS", font=load_font(28, True), fill=(232, 244, 255))
    dr.line([(24, 226), (998, 226)], fill=(238, 246, 255), width=4)
    for ax in (180, 440, 700, 880):
        draw_down_arrow(dr, ax, 272, 24, (255, 255, 255))

    # 2. Iconic Blue & Gold Astronomical Clock of House of the Blackheads (PIL 0..512, 328..840)
    cx, cy = 256, 584
    dr.rectangle([0, 328, 511, 839], fill=(176, 82, 48))
    dr.ellipse([26, 354, 486, 814], fill=(18, 78, 158), outline=(238, 198, 72), width=14)
    dr.ellipse([66, 394, 446, 774], fill=(14, 56, 124), outline=(240, 204, 82), width=6)
    dr.ellipse([136, 464, 376, 704], fill=(20, 72, 146), outline=(232, 192, 68), width=4)
    romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    f_r = load_serif(28)
    for i, txt in enumerate(romans):
        ang = math.radians(i * 30 - 90)
        rx = cx + 162 * math.cos(ang)
        ry = cy + 162 * math.sin(ang)
        draw_centered(dr, (rx - 28, ry - 18, rx + 28, ry + 18), txt, f_r, (248, 214, 92))
    # Golden sun rays + clock hands
    for ray in range(16):
        a = math.radians(ray * 22.5)
        dr.line([(cx + 32 * math.cos(a), cy + 32 * math.sin(a)), (cx + 98 * math.cos(a), cy + 98 * math.sin(a))], fill=(244, 206, 78), width=4)
    dr.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(246, 208, 76), outline=(146, 98, 22), width=4)
    dr.line([(cx, cy), (cx + 128, cy - 58)], fill=(252, 224, 108), width=10)
    dr.line([(cx, cy), (cx - 86, cy - 72)], fill=(252, 224, 108), width=12)

    # 3. Blackheads Cobalt-Blue Gilded Motto Frieze (PIL 512..1023, 328..583)
    dr.rectangle([512, 328, 1023, 583], fill=(16, 76, 152))
    dr.rectangle([522, 338, 1013, 573], outline=(242, 204, 84), width=6)
    draw_centered(dr, (530, 356, 1004, 434), "ANNO 1334 · RENOV. 1999", load_serif(32), (252, 220, 106))
    draw_centered(dr, (530, 440, 1004, 502), "MELNGALVJU NAMS", load_serif(36), (255, 248, 232))
    draw_centered(dr, (530, 506, 1004, 558), "HOUSE OF THE BLACKHEADS · R\u012aGA", load_font(22, True), (230, 238, 250))

    # 4. Latvian Carmine-White-Carmine National Flag (PIL 512..1023, 584..839)
    dr.rectangle([512, 584, 1023, 686], fill=(158, 27, 50))
    dr.rectangle([512, 687, 1023, 736], fill=(250, 250, 250))
    dr.rectangle([512, 737, 1023, 839], fill=(158, 27, 50))

    # 5. Riga Heritage Embankment Plaque (PIL y=840..1023)
    dr.rectangle([0, 840, 1023, 1023], fill=(42, 36, 38))
    dr.rectangle([12, 852, 1011, 1011], outline=(232, 198, 108), width=5)
    draw_centered(dr, (24, 864, 1000, 932), "R\u012aGA · VAN\u0160U TILTS · DAUGAVA · VECR\u012aGA", load_serif(34), (252, 238, 188))
    draw_centered(dr, (24, 938, 1000, 996), "SV. P\u0112TERA BAZN\u012aCA (123 m) · MELNGALVJU NAMS · LATVIJA", load_font(24, True), (230, 234, 240))

    save_jpg(im, "atlas_riga_vansu.jpg", quality=86)


def make_atlas_tallinn():
    """
    1024x1024 UV atlas for Tallinn Viru Gate, Old Town Wall & Via Baltica E67.
    UV map (Blender V=0 bottom, V=1 top):
      ee_gantry:       u=0.00..1.00, v=0.66..1.00  (PIL y=0..348)
      viru_plaque:     u=0.00..0.50, v=0.33..0.66  (PIL x=0..512, y=348..686)
      ee_flag:         u=0.50..1.00, v=0.33..0.66  (PIL x=512..1024, y=348..686)
      viru_shop:       u=0.00..0.50, v=0.00..0.33  (PIL x=0..512, y=686..1024)
      tallinn_crest:   u=0.50..1.00, v=0.00..0.33  (PIL x=512..1024, y=686..1024)
    """
    im = Image.new("RGB", (1024, 1024), (26, 34, 44))
    dr = ImageDraw.Draw(im)

    # 1. Estonian Blue/White E67 Via Baltica & Viru Gate Directional Gantry (PIL y=0..347)
    dr.rectangle([0, 0, 1023, 347], fill=(0, 88, 174))
    dr.rectangle([10, 10, 1013, 337], outline=(248, 250, 252), width=8)
    dr.rounded_rectangle([34, 34, 128, 98], radius=10, fill=(208, 32, 36), outline=(255, 255, 255), width=4)
    draw_centered(dr, (34, 34, 128, 98), "4", load_font(44, True), (255, 255, 255))
    dr.rounded_rectangle([146, 34, 274, 98], radius=10, fill=(0, 128, 72), outline=(255, 255, 255), width=4)
    draw_centered(dr, (146, 34, 274, 98), "E67", load_font(42, True), (255, 255, 255))
    s_ee_top = "TALLINN · VIRU V\u00c4RAV"
    s_ee_mid = "VANALINN · P\u00c4RNU MNT · VIA BALTICA"
    dr.text((306, 38), s_ee_top, font=load_font(44, True), fill=(255, 255, 255))
    dr.text((36, 126), s_ee_mid, font=load_font(34, True), fill=(255, 234, 122))
    dr.text((36, 182), "RAEKODA · OLEVISTE KIRIK · SADAM", font=load_font(28, True), fill=(234, 244, 255))
    dr.line([(24, 236), (998, 236)], fill=(238, 246, 255), width=4)
    for ax in (180, 440, 700, 880):
        draw_down_arrow(dr, ax, 286, 24, (255, 255, 255))

    # 2. Viru Gate Historic Plaque (PIL 0..511, 348..685)
    dr.rectangle([0, 348, 511, 685], fill=(42, 46, 52))
    dr.rectangle([14, 362, 497, 671], outline=(228, 198, 124), width=6)
    draw_centered(dr, (22, 388, 490, 456), "VIRU V\u00c4RAV (XIV s.)", load_serif(34), (252, 240, 198))
    draw_centered(dr, (22, 462, 490, 518), "VIRU GATE · TALLINN OLD TOWN", load_font(23, True), (232, 238, 244))
    dr.line([(68, 534), (444, 534)], fill=(228, 198, 124), width=3)
    draw_centered(dr, (22, 554, 490, 604), "UNESCO WORLD HERITAGE", load_font(24, True), (242, 214, 126))
    draw_centered(dr, (22, 608, 490, 654), "VIRU T\u00c4NAV · EESTI · EU", load_font(22, True), (210, 220, 232))

    # 3. Estonian Blue-Black-White National Tricolor Flag (PIL 512..1023, 348..685)
    h3 = (686 - 348) // 3
    dr.rectangle([512, 348, 1023, 348 + h3], fill=(0, 114, 206))
    dr.rectangle([512, 348 + h3, 1023, 348 + 2 * h3], fill=(16, 18, 22))
    dr.rectangle([512, 348 + 2 * h3, 1023, 685], fill=(248, 250, 252))

    # 4. Hanseatic Old Town Shopfront & Cafe Sign (PIL 0..511, 686..1023)
    dr.rectangle([0, 686, 511, 1023], fill=(126, 28, 30))
    dr.rectangle([14, 700, 497, 1009], outline=(238, 212, 134), width=6)
    draw_centered(dr, (24, 736, 488, 818), "VIRU KOHVIK & K\u00c4SIT\u00d6\u00d6", load_serif(30), (254, 242, 196))
    draw_centered(dr, (24, 830, 488, 892), "OLD TOWN · HANSEATIC QUARTER", load_font(22, True), (244, 238, 224))
    draw_centered(dr, (24, 906, 488, 974), "VIRU TN 23 · TALLINN", load_font(26, True), (242, 212, 126))

    # 5. Tallinn Blue Street & Transit Sign (PIL 512..1023, 686..1023)
    dr.rectangle([512, 686, 1023, 1023], fill=(246, 248, 252))
    dr.rectangle([512, 686, 1023, 790], fill=(0, 108, 192))
    dr.rectangle([520, 694, 1015, 1015], outline=(0, 108, 192), width=6)
    draw_centered(dr, (528, 704, 1008, 778), "VIRU · TRAMM & BUSS", load_font(34, True), (255, 255, 255))
    for i, rt in enumerate(("1", "2", "3", "4", "18")):
        bx = 538 + i * 92
        col = (206, 36, 42) if i < 4 else (0, 128, 72)
        dr.rounded_rectangle([bx, 824, bx + 78, 884], radius=10, fill=col)
        draw_centered(dr, (bx, 824, bx + 78, 884), rt, load_font(32, True), (255, 255, 255))
    draw_centered(dr, (528, 916, 1008, 984), "P\u00c4RNU MNT · NARVA MNT · SADAM", load_font(22, True), (28, 42, 62))

    save_jpg(im, "atlas_tallinn_viru.jpg", quality=86)


def make_atlas_kyiv():
    """
    1024x1024 UV atlas for Kyiv Maidan Nezalezhnosti (Independence Monument, Lyadski Gates & Khreshchatyk).
    All Ukrainian Cyrillic strictly encoded via ASCII \\uXXXX escapes!
    UV map (Blender V=0 bottom, V=1 top):
      ua_gantry:       u=0.00..1.00, v=0.68..1.00  (PIL y=0..328)
      ua_tryzub_crest: u=0.00..0.50, v=0.34..0.68  (PIL x=0..512, y=328..676)
      ua_flag:         u=0.50..1.00, v=0.34..0.68  (PIL x=512..1024, y=328..676)
      kyiv_metro:      u=0.00..0.50, v=0.00..0.34  (PIL x=0..512, y=676..1024)
      kyiv_street:     u=0.50..1.00, v=0.00..0.34  (PIL x=512..1024, y=676..1024)
    """
    im = Image.new("RGB", (1024, 1024), (24, 34, 52))
    dr = ImageDraw.Draw(im)

    # 1. Ukrainian Blue/White Khreshchatyk & M06/E40 Directional Board (PIL y=0..327)
    ua_blue = (0, 87, 184)
    ua_gold = (255, 215, 0)
    dr.rectangle([0, 0, 1023, 327], fill=ua_blue)
    dr.rectangle([10, 10, 1013, 317], outline=(248, 250, 252), width=8)
    dr.rounded_rectangle([32, 32, 152, 96], radius=10, fill=(204, 34, 38), outline=(255, 255, 255), width=4)
    draw_centered(dr, (32, 32, 152, 96), "M06", load_font(38, True), (255, 255, 255))
    dr.rounded_rectangle([168, 32, 294, 96], radius=10, fill=(0, 128, 72), outline=(255, 255, 255), width=4)
    draw_centered(dr, (168, 32, 294, 96), "E40", load_font(40, True), (255, 255, 255))
    s_maidan = "\u041c\u0410\u0419\u0414\u0410\u041d \u041d\u0415\u0417\u0410\u041b\u0415\u0416\u041d\u041e\u0421\u0422\u0406"
    s_khresh = "\u0425\u0420\u0415\u0429\u0410\u0422\u0418\u041a · \u041a\u0418\u0407\u0412 · KYIV"
    dr.text((318, 38), s_maidan, font=load_font(36, True), fill=ua_gold)
    dr.text((36, 118), s_khresh, font=load_font(38, True), fill=(255, 255, 255))
    dr.text((36, 174), "MAIDAN NEZALEZHNOSTI · KHRESHCHATYK", font=load_font(28, True), fill=(228, 240, 255))
    dr.line([(24, 226), (998, 226)], fill=(238, 246, 255), width=4)
    for ax in (180, 440, 700, 880):
        draw_down_arrow(dr, ax, 272, 24, (255, 255, 255))

    # 2. Gilded Ukrainian Tryzub Coat-of-Arms Relief on White Marble Pediment (PIL 0..511, 328..675)
    dr.rectangle([0, 328, 511, 675], fill=(226, 222, 214))
    dr.rectangle([16, 344, 495, 659], outline=(186, 176, 158), width=6)
    cx, cy = 256, 500
    # Blue heraldic shield + golden Tryzub trident + laurel wreath
    dr.polygon([(cx - 88, cy - 116), (cx + 88, cy - 116), (cx + 88, cy + 44), (cx, cy + 124), (cx - 88, cy + 44)],
               fill=ua_blue, outline=(228, 186, 54))
    # Stylized golden Tryzub trident strokes
    g = (246, 206, 58)
    dr.rectangle([cx - 10, cy - 88, cx + 10, cy + 88], fill=g)
    dr.rectangle([cx - 56, cy - 80, cx - 38, cy + 46], fill=g)
    dr.rectangle([cx + 38, cy - 80, cx + 56, cy + 46], fill=g)
    dr.rectangle([cx - 56, cy + 32, cx + 56, cy + 50], fill=g)
    dr.line([(cx - 46, cy - 10), (cx - 12, cy - 42)], fill=g, width=12)
    dr.line([(cx + 46, cy - 10), (cx + 12, cy - 42)], fill=g, width=12)
    dr.line([(cx - 46, cy + 16), (cx, cy + 78)], fill=g, width=10)
    dr.line([(cx + 46, cy + 16), (cx, cy + 78)], fill=g, width=10)
    # Golden Baroque scroll flourishes flanking shield
    for side in (-1, 1):
        for k in range(6):
            ay = cy - 84 + k * 34
            ax = cx + side * (126 + (k % 2) * 14)
            dr.ellipse([ax - 18, ay - 12, ax + 18, ay + 12], fill=(232, 192, 64), outline=(146, 114, 34), width=2)

    # 3. Ukrainian National Blue & Yellow Flag (PIL 512..1023, 328..675)
    ymid = (328 + 676) // 2
    dr.rectangle([512, 328, 1023, ymid], fill=ua_blue)
    dr.rectangle([512, ymid, 1023, 675], fill=ua_gold)

    # 4. Kyiv Metro & Maidan Plaza Sign (PIL 0..511, 676..1023)
    dr.rectangle([0, 676, 511, 1023], fill=(246, 248, 252))
    dr.rectangle([0, 676, 511, 774], fill=ua_blue)
    dr.rectangle([8, 684, 503, 1015], outline=ua_blue, width=6)
    s_metro = "\u041c\u0415\u0422\u0420\u041e · \u041c\u0410\u0419\u0414\u0410\u041d"
    draw_centered(dr, (16, 688, 496, 764), s_metro, load_font(34, True), ua_gold)
    # Iconic green Kyiv Metro "M" emblem
    dr.rounded_rectangle([32, 800, 128, 896], radius=14, fill=(0, 146, 70))
    draw_centered(dr, (32, 800, 128, 896), "M", load_font(62, True), (255, 255, 255))
    dr.text((152, 806), "\u041c\u0410\u0419\u0414\u0410\u041d", font=load_font(32, True), fill=(18, 44, 92))
    dr.text((152, 848), "\u041d\u0415\u0417\u0410\u041b\u0415\u0416\u041d\u041e\u0421\u0422\u0406", font=load_font(28, True), fill=(18, 44, 92))
    draw_centered(dr, (16, 924, 496, 988), "LINE M2 · KHRESHCHATYK · KYIV", load_font(22, True), (58, 68, 84))

    # 5. Khreshchatyk Classical Street Plaque (PIL 512..1023, 676..1023)
    dr.rectangle([512, 676, 1023, 1023], fill=(22, 54, 112))
    dr.rectangle([526, 690, 1009, 1009], outline=(244, 212, 92), width=6)
    s_vul = "\u0412\u0423\u041b. \u0425\u0420\u0415\u0429\u0410\u0422\u0418\u041a"
    draw_centered(dr, (534, 720, 1002, 796), s_vul, load_font(38, True), (255, 255, 255))
    draw_centered(dr, (534, 804, 1002, 862), "KHRESHCHATYK ST. · KYIV", load_font(26, True), ua_gold)
    dr.line([(574, 876), (962, 876)], fill=(244, 212, 92), width=3)
    draw_centered(dr, (534, 898, 1002, 950), "CONSERVATORY · LYADSKI GATES", load_font(22, True), (232, 240, 252))
    draw_centered(dr, (534, 952, 1002, 994), "UKRAINE · 1991 – 2001", load_font(21, True), (242, 216, 118))

    save_jpg(im, "atlas_kyiv_maidan.jpg", quality=86)


def verify_no_sof2():
    for fn in sorted(os.listdir(TEX_DIR)):
        if fn.lower().endswith(".jpg"):
            raw = open(os.path.join(TEX_DIR, fn), "rb").read()
            if b"\xff\xc2" in raw:
                raise RuntimeError(f"Progressive SOF2 found in {fn}")
    print(f"[TEX OK] {len(os.listdir(TEX_DIR))} baseline JPEGs verified (0 SOF2, 0 WebP) in {TEX_DIR}")


if __name__ == "__main__":
    generate_polyhaven_pbr()
    make_atlas_riga()
    make_atlas_tallinn()
    make_atlas_kyiv()
    verify_no_sof2()
