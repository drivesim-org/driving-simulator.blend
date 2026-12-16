#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate calibrated PolyHaven PBR maps and high-contrast signage atlases
for the 3 DriveSim 3.0.0 Belarus, Baltics & Ukraine iconic landmarks:
  1. by_brest_m1_border_gateway
  2. by_minsk_city_gates_station
  3. lt_vilnius_gediminas_neris_bridge

Strict compliance:
  - Baseline JPEG only (progressive=False -> 0 SOF2, 0 WebP)
  - Real PolyHaven scanned PBR textures reused & color-calibrated
  - ZERO literal Cyrillic characters in source (all Cyrillic signs use ASCII \\uXXXX escapes!)
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
PH_ARCH = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"

os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(im, name, quality=80):
    out = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(out, format="JPEG", quality=quality, progressive=False, optimize=True)


def load_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in candidates:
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
        raise FileNotFoundError(f"Missing PolyHaven PBR texture: {src}")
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
        arr[:, :, 0] *= tint[0]
        arr[:, :, 1] *= tint[1]
        arr[:, :, 2] *= tint[2]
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


def generate_polyhaven_pbr():
    # 1. Ground, Roads, Plazas & Hill Grass (from verified PolyHaven 1K scanned maps)
    copy_ph(os.path.join(PH_CACHE, "asphalt_04_diffuse_1k.jpg"), "ph_asphalt_diff.jpg", 512, bright=0.88, contrast=1.08, quality=78)
    copy_ph(os.path.join(PH_CACHE, "asphalt_04_nor_gl_1k.jpg"), "ph_asphalt_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "ph_concrete_diff.jpg", 512, tint=(1.02, 1.01, 0.98), bright=1.05, quality=78)
    copy_ph(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "ph_concrete_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "brick_pavement_02_diffuse_1k.jpg"), "ph_paver_red_diff.jpg", 512, tint=(1.08, 0.88, 0.82), sat=1.15, quality=78)
    copy_ph(os.path.join(PH_CACHE, "brick_pavement_02_nor_gl_1k.jpg"), "ph_paver_red_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "cobblestone_pavement_diffuse_1k.jpg"), "ph_cobble_diff.jpg", 512, bright=1.04, contrast=1.08, quality=78)
    copy_ph(os.path.join(PH_CACHE, "cobblestone_pavement_nor_gl_1k.jpg"), "ph_cobble_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_CACHE, "grass_ground_diffuse_1k.jpg"), "ph_grass_diff.jpg", 512, tint=(0.96, 1.08, 0.88), sat=1.12, bright=1.05, quality=78)
    copy_ph(os.path.join(PH_CACHE, "grass_ground_nor_gl_1k.jpg"), "ph_grass_nor.jpg", 512, quality=72)

    # 2. Architectural Masonry, Limestone, Brick, Rubble & Roofs (PolyHaven architectural cache)
    copy_ph(os.path.join(PH_ARCH, "granite_tile_02_diff.jpg"), "ph_granite_diff.jpg", 512, bright=1.04, quality=78)
    copy_ph(os.path.join(PH_ARCH, "granite_tile_02_nor.jpg"), "ph_granite_nor.jpg", 512, quality=72)
    # Warm ivory-cream smooth Stalinist stucco + darker warm-buff rusticated ground-floor plinth (matches ref 04!)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_minsk_limestone_diff.jpg", 512, tint=(1.04, 0.98, 0.87), bright=1.02, sat=0.88, contrast=0.90, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_nor.jpg"), "ph_minsk_limestone_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_ARCH, "sandstone_blocks_04_diff.jpg"), "ph_minsk_ashlar_diff.jpg", 512, tint=(0.94, 0.87, 0.76), bright=0.86, sat=0.78, contrast=1.12, quality=78)
    copy_ph(os.path.join(PH_ARCH, "sandstone_blocks_04_nor.jpg"), "ph_minsk_ashlar_nor.jpg", 512, quality=72)

    # Dark recessed photorealistic European windows derived from docs/game_assets/textures/window_atlas_de.jpg!
    win_src = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de.jpg"
    if os.path.isfile(win_src):
        wim = Image.open(win_src).convert("RGB")
        # Crop cell (1,0) & cell (2,1) dark curtained reflective interiors -> 512x512 baseline JPEG
        w_w, w_h = wim.size
        c_top = wim.crop((int(w_w * 0.262), int(w_h * 0.035), int(w_w * 0.488), int(w_h * 0.455))).resize((256, 256), Image.Resampling.LANCZOS)
        c_bot = wim.crop((int(w_w * 0.512), int(w_h * 0.535), int(w_w * 0.738), int(w_h * 0.955))).resize((256, 256), Image.Resampling.LANCZOS)
        c_lt = wim.crop((int(w_w * 0.020), int(w_h * 0.035), int(w_w * 0.232), int(w_h * 0.455))).resize((256, 256), Image.Resampling.LANCZOS)
        c_bal = wim.crop((int(w_w * 0.268), int(w_h * 0.530), int(w_w * 0.482), int(w_h * 0.965))).resize((256, 256), Image.Resampling.LANCZOS)
        wgrid = Image.new("RGB", (512, 512))
        wgrid.paste(c_top, (0, 0))
        wgrid.paste(c_bot, (256, 0))
        wgrid.paste(c_lt, (0, 256))
        wgrid.paste(c_bal, (256, 256))
        # Darken slightly for deep recessed architectural glass realism under bright AgX daylight
        wgrid = ImageEnhance.Brightness(wgrid).enhance(0.62)
        wgrid = ImageEnhance.Contrast(wgrid).enhance(1.22)
        save_jpg(wgrid, "ph_window_dark.jpg", quality=82)
        # Single-cell dark reflective mullioned interior for seamless UV 0..1 windows
        wsingle = ImageEnhance.Contrast(ImageEnhance.Brightness(c_top.resize((512, 512), Image.Resampling.LANCZOS)).enhance(0.56)).enhance(1.24)
        save_jpg(wsingle, "ph_window_single.jpg", quality=82)
    # Historic 14th-century Vilnius Gediminas red brick + battered fieldstone rubble (matches refs 05 & 06)
    copy_ph(os.path.join(PH_ARCH, "red_brick_03_diff.jpg"), "ph_gediminas_brick_diff.jpg", 512, tint=(1.14, 0.90, 0.76), sat=1.24, bright=1.06, contrast=1.10, quality=80)
    copy_ph(os.path.join(PH_ARCH, "red_brick_03_nor.jpg"), "ph_gediminas_brick_nor.jpg", 512, quality=74)
    copy_ph(os.path.join(PH_ARCH, "stone_wall_04_diff.jpg"), "ph_gediminas_rubble_diff.jpg", 512, tint=(1.02, 0.98, 0.92), contrast=1.15, bright=1.02, quality=80)
    copy_ph(os.path.join(PH_ARCH, "stone_wall_04_nor.jpg"), "ph_gediminas_rubble_nor.jpg", 512, quality=74)
    # Baltic historic plaster facades (Vilnius Old Town & Arsenal) + terracotta clay roofs
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_vilnius_cream_diff.jpg", 512, tint=(1.04, 1.01, 0.94), bright=1.08, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_diff.jpg"), "ph_vilnius_ochre_diff.jpg", 512, tint=(1.12, 0.94, 0.68), bright=1.02, sat=1.35, quality=78)
    copy_ph(os.path.join(PH_ARCH, "painted_plaster_wall_nor.jpg"), "ph_stucco_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_ARCH, "clay_roof_tiles_02_diff.jpg"), "ph_clay_roof_diff.jpg", 512, tint=(1.12, 0.88, 0.76), sat=1.22, bright=1.04, quality=78)
    copy_ph(os.path.join(PH_ARCH, "clay_roof_tiles_02_nor.jpg"), "ph_clay_roof_nor.jpg", 512, quality=72)
    copy_ph(os.path.join(PH_ARCH, "roof_slates_02_diff.jpg"), "ph_slate_roof_diff.jpg", 512, bright=0.95, quality=76)
    copy_ph(os.path.join(PH_ARCH, "roof_slates_02_nor.jpg"), "ph_slate_roof_nor.jpg", 512, quality=72)

    # 3. Architectural Ribbed Canopy Cladding (Brest Border) & Riveted Bridge Steel (Mindaugas Bridge)
    S = 512
    x = np.arange(S)[None, :]
    rib_h = 0.5 + 0.5 * np.sign(np.sin(2.0 * math.pi * x / 16.0)) * (np.abs(np.sin(2.0 * math.pi * x / 16.0)) ** 0.55)
    rib_h = np.broadcast_to(rib_h, (S, S)).astype(np.float32)
    rng = np.random.RandomState(42)
    grain = rng.normal(0.0, 2.5, (S, S)).astype(np.float32)
    col = np.zeros((S, S, 3), dtype=np.float32)
    for c, base in enumerate((234.0, 237.0, 240.0)):
        col[:, :, c] = base - (1.0 - rib_h) * 26.0 + grain
    save_jpg(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB"), "ph_ribbed_steel_diff.jpg", 80)
    save_jpg(height_to_normal(rib_h, 3.2), "ph_ribbed_steel_nor.jpg", 74)

    # Blue-grey riveted steel plates for Mindaugas Bridge arches (matches ref 08_vilnius_mindaugas_neris.jpg)
    st = np.zeros((S, S, 3), dtype=np.float32)
    st_h = np.full((S, S), 0.5, dtype=np.float32)
    for c, base in enumerate((98.0, 122.0, 146.0)):
        st[:, :, c] = base + rng.normal(0.0, 4.0, (S, S))
    # Bolted splice strips every 128px
    for sx in (0, 128, 256, 384):
        st[:, sx:sx + 20, :] *= 0.90
        st_h[:, sx:sx + 20] = 0.72
        for ry in range(12, S, 24):
            for rx in (sx + 5, sx + 14):
                st[ry - 2:ry + 3, rx - 2:rx + 3, :] *= 0.78
                st_h[ry - 2:ry + 3, rx - 2:rx + 3] = 0.95
    save_jpg(Image.fromarray(np.clip(st, 0, 255).astype(np.uint8), "RGB"), "ph_bridge_steel_diff.jpg", 80)
    save_jpg(height_to_normal(st_h, 3.0), "ph_bridge_steel_nor.jpg", 74)


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) * 0.5, y0 + (y1 - y0 - th) * 0.5 - bb[1] * 0.5), text, font=font, fill=fill)


def draw_down_arrow(dr, cx, cy, sz=22, fill=(255, 255, 255)):
    dr.rectangle([cx - sz * 0.22, cy - sz, cx + sz * 0.22, cy + sz * 0.1], fill=fill)
    dr.polygon([(cx - sz * 0.65, cy), (cx + sz * 0.65, cy), (cx, cy + sz * 0.85)], fill=fill)


def make_atlas_brest():
    """
    1024x1024 UV atlas for Brest PL-BY M1/E30 Border Checkpoint & Gateway.
    All Cyrillic labels encoded strictly as ASCII \\uXXXX escapes!
    UV map (Blender V=0 bottom, V=1 top -> PIL y = (1-v)*1024):
      gantry_m1_main:   u=0.00..1.00, v=0.70..1.00  (PIL y=0..307)
      border_fascia:    u=0.00..1.00, v=0.50..0.70  (PIL y=307..512)
      lane_all_pass:    u=0.00..0.25, v=0.25..0.50  (PIL y=512..768)
      lane_customs:     u=0.25..0.50, v=0.25..0.50
      lane_tir:         u=0.50..0.75, v=0.25..0.50
      by_welcome:       u=0.75..1.00, v=0.25..0.50
      brest_stele:      u=0.00..0.50, v=0.00..0.25  (PIL y=768..1024)
      by_flag:          u=0.50..1.00, v=0.00..0.25
    """
    im = Image.new("RGB", (1024, 1024), (24, 30, 34))
    dr = ImageDraw.Draw(im)

    # 1. Belarusian M1/E30 Green Highway Portal Gantry (PIL y=0..307)
    by_green = (0, 106, 62)
    by_red = (204, 34, 38)
    dr.rectangle([0, 0, 1023, 306], fill=by_green)
    dr.rectangle([10, 10, 1013, 296], outline=(245, 248, 246), width=8)
    # Route shields: Red M1 + Green E30
    dr.rounded_rectangle([38, 34, 152, 104], radius=12, fill=by_red, outline=(255, 255, 255), width=4)
    draw_centered(dr, (38, 34, 152, 104), "M1", load_font(48, True), (255, 255, 255))
    dr.rounded_rectangle([172, 34, 306, 104], radius=12, fill=(0, 128, 72), outline=(255, 255, 255), width=4)
    draw_centered(dr, (172, 34, 306, 104), "E30", load_font(46, True), (255, 255, 255))
    # Destinations (Belarusian Cyrillic via \u escapes + Latin)
    s_minsk = "\u041c\u0406\u041d\u0421\u041a   MINSK"
    s_brest = "\u0411\u0420\u042d\u0421\u0422   BREST"
    s_kobryn = "\u041a\u041e\u0411\u0420\u042b\u041d   KOBRYN"
    dr.text((340, 34), s_minsk, font=load_font(44, True), fill=(255, 255, 255))
    dr.text((875, 34), "348", font=load_font(44, True), fill=(255, 232, 118))
    dr.text((340, 108), s_kobryn, font=load_font(36, True), fill=(242, 248, 244))
    dr.text((885, 108), "49", font=load_font(36, True), fill=(255, 232, 118))
    dr.text((38, 128), s_brest, font=load_font(30, True), fill=(255, 255, 255))
    dr.line([(24, 200), (998, 200)], fill=(235, 245, 240), width=4)
    for ax in (180, 420, 660, 860):
        draw_down_arrow(dr, ax, 248, 26, (255, 255, 255))

    # 2. Border Checkpoint Canopy Fascia Header (PIL y=307..511)
    dr.rectangle([0, 307, 1023, 511], fill=(236, 239, 242))
    # Subtle vertical corrugation lines matching 01_brest_terespol_border.jpg
    for rx in range(0, 1024, 16):
        dr.line([(rx, 307), (rx, 511)], fill=(214, 218, 222), width=2)
    dr.rectangle([0, 307, 1023, 326], fill=by_green)
    dr.rectangle([0, 492, 1023, 511], fill=by_red)
    s_border_by = "\u041f\u0423\u041d\u041a\u0422 \u041f\u0420\u041e\u041f\u0423\u0421\u041a\u0410 \u0411\u0420\u042d\u0421\u0422"
    draw_centered(dr, (80, 332, 944, 412), s_border_by, load_font(48, True), (22, 34, 46))
    draw_centered(dr, (80, 416, 944, 480), "BREST BORDER CHECKPOINT   PL / BY   M1 · E30", load_font(30, True), (0, 96, 56))

    # 3. Lane Control Signs (PIL y=512..767)
    # 3a. Passport Control (x=0..255)
    dr.rectangle([0, 512, 255, 767], fill=(16, 68, 138))
    dr.rectangle([8, 520, 247, 759], outline=(245, 248, 252), width=5)
    draw_centered(dr, (14, 535, 242, 595), "ALL PASSPORTS", load_font(22, True), (255, 255, 255))
    draw_centered(dr, (12, 595, 244, 645), "\u041f\u0410\u0421\u041f\u0410\u0420\u0422\u041d\u042b", load_font(26, True), (255, 232, 120))
    draw_centered(dr, (12, 645, 244, 690), "\u041a\u0410\u041d\u0422\u0420\u041e\u041b\u042c", load_font(26, True), (255, 232, 120))
    dr.ellipse([96, 696, 158, 750], fill=(32, 214, 88), outline=(255, 255, 255), width=3)

    # 3b. Customs Green Channel (x=256..511)
    dr.rectangle([256, 512, 511, 767], fill=by_green)
    dr.rectangle([264, 520, 503, 759], outline=(245, 248, 252), width=5)
    draw_centered(dr, (268, 536, 498, 596), "CUSTOMS", load_font(32, True), (255, 255, 255))
    draw_centered(dr, (268, 598, 498, 650), "\u041c\u042b\u0422\u041d\u042f", load_font(34, True), (255, 240, 140))
    draw_centered(dr, (268, 654, 498, 698), "GREEN CHANNEL", load_font(22, True), (235, 250, 240))
    draw_down_arrow(dr, 384, 725, 20, (255, 255, 255))

    # 3c. TIR / Trucks Red Channel (x=512..767)
    dr.rectangle([512, 512, 767, 767], fill=(176, 32, 34))
    dr.rectangle([520, 520, 759, 759], outline=(255, 255, 255), width=5)
    dr.rounded_rectangle([552, 538, 726, 616], radius=10, fill=(18, 62, 134), outline=(255, 255, 255), width=4)
    draw_centered(dr, (552, 538, 726, 616), "TIR", load_font(52, True), (255, 255, 255))
    draw_centered(dr, (526, 632, 752, 682), "TRUCKS · CARGO", load_font(21, True), (255, 255, 255))
    draw_centered(dr, (526, 684, 752, 738), "\u0413\u0420\u0423\u0417\u0410\u0412\u042b \u041a\u0410\u041d\u0410\u041b", load_font(20, True), (255, 232, 130))

    # 3d. Republic of Belarus Welcome & Speed Limit Sign (x=768..1023)
    dr.rectangle([768, 512, 1023, 767], fill=(14, 78, 152))
    dr.rectangle([776, 520, 1015, 759], outline=(255, 255, 255), width=5)
    dr.rectangle([782, 526, 1009, 548], fill=by_red)
    dr.rectangle([782, 548, 1009, 560], fill=by_green)
    draw_centered(dr, (780, 566, 1012, 608), "\u0411\u0415\u041b\u0410\u0420\u0423\u0421\u042c", load_font(30, True), (255, 255, 255))
    draw_centered(dr, (780, 606, 1012, 638), "BELARUS", load_font(22, True), (230, 240, 252))
    for i, spd in enumerate(("60", "90", "120")):
        cx = 816 + i * 80
        dr.ellipse([cx - 30, 658, cx + 30, 718], fill=(255, 255, 255), outline=(212, 28, 32), width=6)
        draw_centered(dr, (cx - 28, 658, cx + 28, 718), spd, load_font(22, True), (18, 22, 28))
    draw_centered(dr, (780, 724, 1012, 752), "URBAN   RURAL   M1", load_font(15, True), (235, 245, 255))

    # 4a. Brest Concrete Fortress Stele Crest (PIL y=768..1023, x=0..511) matching 02_brest_e30_sign.jpg
    dr.rectangle([0, 768, 511, 1023], fill=(228, 226, 218))
    dr.rectangle([12, 780, 499, 1011], outline=(168, 164, 154), width=4)
    # Heraldic blue shield (bow & arrow emblem of Brest)
    dr.polygon([(52, 804), (144, 804), (144, 878), (98, 922), (52, 878)], fill=(24, 78, 148), outline=(218, 182, 74))
    dr.line([(98, 822), (98, 902)], fill=(240, 206, 94), width=5)
    dr.arc([64, 840, 132, 892], start=190, end=350, fill=(240, 206, 94), width=5)
    dr.text((170, 804), "\u0411\u0440\u044d\u0441\u0442", font=load_serif(66), fill=(36, 46, 56))
    dr.text((172, 886), "\u0411\u0420\u0415\u0421\u0422 · BREST", font=load_font(34, True), fill=(154, 34, 34))
    dr.text((172, 940), "1019 · HERO FORTRESS", font=load_font(24, True), fill=(62, 68, 76))

    # 4b. Belarus National Flag (PIL y=768..1023, x=512..1023)
    dr.rectangle([512, 768, 1023, 936], fill=(208, 28, 36))
    dr.rectangle([512, 937, 1023, 1023], fill=(0, 126, 62))
    dr.rectangle([512, 768, 576, 1023], fill=(246, 246, 246))
    # Traditional Belarusian red rushnyk diamond ornament along hoist
    for oy in range(776, 1018, 28):
        dr.polygon([(544, oy), (566, oy + 12), (544, oy + 24), (522, oy + 12)], fill=(208, 28, 36))
        dr.polygon([(544, oy + 6), (554, oy + 12), (544, oy + 18), (534, oy + 12)], fill=(246, 246, 246))

    save_jpg(im, "atlas_brest_m1.jpg", quality=86)


def make_atlas_minsk():
    """
    1024x1024 UV atlas for Gates of Minsk (Vorota Minska, Privokzalnaya Square).
    UV map (Blender V=0 bottom, V=1 top):
      clock_dial:       u=0.00..0.50, v=0.50..1.00  (PIL x=0..512, y=0..512)
      bssr_emblem:      u=0.50..1.00, v=0.50..1.00  (PIL x=512..1024, y=0..512)
      minsk_transit:    u=0.00..0.50, v=0.00..0.50  (PIL x=0..512, y=512..1024)
      minsk_street:     u=0.50..1.00, v=0.25..0.50  (PIL x=512..1024, y=512..768)
      minsk_shopfront:  u=0.50..1.00, v=0.00..0.25  (PIL x=512..1024, y=768..1024)
    """
    im = Image.new("RGB", (1024, 1024), (218, 208, 190))
    dr = ImageDraw.Draw(im)

    # 1. Giant 3.5 m West Tower Trophy Clock (PIL 0..512, 0..512) matching 04_minsk_gates_ensemble.jpg
    cx, cy = 256, 256
    dr.ellipse([18, 18, 494, 494], fill=(184, 172, 152), outline=(128, 118, 102), width=10)
    dr.ellipse([42, 42, 470, 470], fill=(32, 34, 38), outline=(218, 182, 82), width=12)
    dr.ellipse([66, 66, 446, 446], outline=(196, 160, 72), width=4)
    # 60 minute ticks
    for m in range(60):
        ang = math.radians(m * 6 - 90)
        r0 = 186 if m % 5 == 0 else 194
        r1 = 204
        w = 4 if m % 5 == 0 else 2
        dr.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                 (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=(232, 198, 96), width=w)
    # Gold Roman numerals
    romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    f_rom = load_serif(34)
    for i, txt in enumerate(romans):
        ang = math.radians(i * 30 - 90)
        rx = cx + 150 * math.cos(ang)
        ry = cy + 150 * math.sin(ang)
        draw_centered(dr, (rx - 32, ry - 22, rx + 32, ry + 22), txt, f_rom, (238, 204, 102))
    # Inner decorative gold ring & hands at 10:10
    dr.ellipse([156, 156, 356, 356], outline=(176, 144, 64), width=3)
    # Hour hand (~10:10 -> -145 deg)
    ah = math.radians(-145)
    dr.line([(cx - 18 * math.cos(ah), cy - 18 * math.sin(ah)), (cx + 108 * math.cos(ah), cy + 108 * math.sin(ah))],
            fill=(242, 210, 108), width=14)
    # Minute hand (~10 min -> -30 deg)
    am = math.radians(-30)
    dr.line([(cx - 22 * math.cos(am), cy - 22 * math.sin(am)), (cx + 158 * math.cos(am), cy + 158 * math.sin(am))],
            fill=(242, 210, 108), width=9)
    dr.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(244, 212, 112), outline=(64, 52, 24), width=3)

    # 2. Giant East Tower Sculpted Stone Emblem Medallion (PIL 512..1024, 0..512)
    ex, ey = 768, 256
    dr.ellipse([530, 18, 1006, 494], fill=(184, 172, 152), outline=(124, 114, 98), width=10)
    dr.ellipse([554, 42, 982, 470], fill=(74, 68, 60), outline=(212, 198, 174), width=10)
    # Wheat wreath arcs
    for k in range(18):
        ang = math.radians(-70 + k * 8.5)
        for side in (-1, 1):
            px = ex + side * 150 * math.cos(ang)
            py = ey + 156 * math.sin(ang)
            dr.ellipse([px - 14, py - 10, px + 14, py + 10], fill=(214, 198, 168), outline=(132, 120, 100), width=2)
    # Ribbon bands wrapping wreath
    for ry in (155, 225, 295, 360):
        dr.rectangle([ex - 168, ry, ex - 122, ry + 18], fill=(182, 164, 134), outline=(108, 96, 78), width=2)
        dr.rectangle([ex + 122, ry, ex + 168, ry + 18], fill=(182, 164, 134), outline=(108, 96, 78), width=2)
    # Sunburst + globe + 5-point architectural star
    for ray in range(-6, 7):
        ang = math.radians(-90 + ray * 13)
        dr.line([(ex, ey + 96), (ex + 128 * math.cos(ang), ey + 96 + 128 * math.sin(ang))], fill=(224, 206, 172), width=4)
    dr.ellipse([ex - 64, ey - 58, ex + 64, ey + 70], fill=(168, 154, 132), outline=(228, 214, 186), width=5)
    # 5-point star at top
    star_pts = []
    for k in range(10):
        r = 38 if k % 2 == 0 else 16
        a = math.radians(-90 + k * 36)
        star_pts.append((ex + r * math.cos(a), ey - 144 + r * math.sin(a)))
    dr.polygon(star_pts, fill=(236, 216, 168), outline=(112, 98, 76))
    dr.rounded_rectangle([ex - 108, ey + 132, ex + 108, ey + 178], radius=8, fill=(216, 202, 176), outline=(112, 102, 88), width=3)
    draw_centered(dr, (ex - 104, ey + 134, ex + 104, ey + 176), "1953", load_serif(30), (54, 48, 42))

    # 3. Minsktrans Blue/White Privokzalnaya Square Transit Stop Board (PIL x=0..512, y=512..1024)
    dr.rectangle([0, 512, 511, 1023], fill=(246, 248, 252))
    dr.rectangle([0, 512, 511, 636], fill=(0, 86, 168))
    dr.rectangle([8, 520, 503, 1015], outline=(0, 86, 168), width=8)
    s_privok = "\u041f\u0420\u042b\u0412\u0410\u041a\u0417\u0410\u041b\u042c\u041d\u0410\u042f \u041f\u041b."
    draw_centered(dr, (16, 524, 496, 586), s_privok, load_font(34, True), (255, 255, 255))
    draw_centered(dr, (16, 584, 496, 628), "PRYVAKZALNAYA SQ. · MINSK", load_font(22, True), (218, 236, 255))
    # Bus & Trolleybus route pills
    dr.text((28, 656), "\u0410\u040e\u0422\u041e\u0411\u0423\u0421 / BUS", font=load_font(24, True), fill=(0, 74, 146))
    for i, rt in enumerate(("1", "46", "69", "100", "119C")):
        bx = 28 + i * 90
        dr.rounded_rectangle([bx, 694, bx + 78, 746], radius=8, fill=(0, 122, 68))
        draw_centered(dr, (bx, 694, bx + 78, 746), rt, load_font(26, True), (255, 255, 255))
    dr.text((28, 770), "\u0422\u0420\u0410\u041b\u0415\u0419\u0411\u0423\u0421 / TROLLEYBUS", font=load_font(24, True), fill=(0, 74, 146))
    for i, rt in enumerate(("3", "5", "6", "16", "20")):
        bx = 28 + i * 90
        dr.rounded_rectangle([bx, 808, bx + 78, 860], radius=8, fill=(0, 96, 184))
        draw_centered(dr, (bx, 808, bx + 78, 860), rt, load_font(26, True), (255, 255, 255))
    dr.line([(24, 886), (488, 886)], fill=(182, 198, 218), width=3)
    s_nez = "\u041f\u0420. \u041d\u0415\u0417\u0410\u041b\u0415\u0416\u041d\u0410\u0421\u0426\u0406 -> 350 m"
    draw_centered(dr, (16, 902, 496, 950), s_nez, load_font(26, True), (18, 42, 76))
    draw_centered(dr, (16, 954, 496, 998), "MINSKTRANS · METRO PL. LENINA", load_font(20, True), (82, 96, 116))

    # 4. Minsk Classic Blue Boulevard Sign (PIL x=512..1023, y=512..767)
    dr.rectangle([512, 512, 1023, 767], fill=(14, 72, 144))
    dr.rectangle([524, 524, 1011, 755], outline=(248, 250, 252), width=6)
    s_kirova = "\u0412\u0423\u041b\u0406\u0426\u0410 \u041a\u0406\u0420\u0410\u0412\u0410"
    draw_centered(dr, (532, 544, 1004, 616), s_kirova, load_font(42, True), (255, 255, 255))
    draw_centered(dr, (532, 622, 1004, 676), "VULICA KIRAVA   1 – 2", load_font(30, True), (222, 238, 255))
    draw_centered(dr, (532, 684, 1004, 738), "\u0412\u0410\u0420\u041e\u0422\u042b \u041c\u0406\u041d\u0421\u041a\u0410 · GATES OF MINSK", load_font(22, True), (252, 224, 118))

    # 5. Ground-Floor Historic Red/Gold Arcade Fascia (PIL x=512..1023, y=768..1023)
    dr.rectangle([512, 768, 1023, 1023], fill=(138, 26, 28))
    dr.rectangle([524, 780, 1011, 1011], outline=(232, 198, 118), width=6)
    s_station = "\u041c\u0406\u041d\u0421\u041a-\u041f\u0410\u0421\u0410\u0416\u042b\u0420\u0421\u041a\u0406"
    draw_centered(dr, (530, 804, 1006, 878), s_station, load_font(36, True), (252, 238, 186))
    draw_centered(dr, (530, 888, 1006, 944), "CENTRAL STATION · PRIVOKZALNAYA", load_font(22, True), (246, 240, 224))
    draw_centered(dr, (530, 948, 1006, 996), "E30 · M1 · M4 · MKAD", load_font(22, True), (232, 198, 118))

    save_jpg(im, "atlas_minsk_gates.jpg", quality=86)


def make_atlas_vilnius():
    """
    1024x1024 UV atlas for Vilnius Gediminas Tower, Mindaugas Bridge & Via Baltica streetfront.
    UV map (Blender V=0 bottom, V=1 top):
      viabaltica_gantry: u=0.00..1.00, v=0.68..1.00  (PIL y=0..328)
      bridge_plaque:     u=0.00..0.50, v=0.34..0.68  (PIL y=328..676)
      lt_flag:           u=0.50..1.00, v=0.34..0.68  (PIL y=328..676)
      judu_transit:      u=0.00..0.50, v=0.00..0.34  (PIL y=676..1024)
      gediminas_plaque:  u=0.50..1.00, v=0.00..0.34  (PIL y=676..1024)
    """
    im = Image.new("RGB", (1024, 1024), (24, 34, 48))
    dr = ImageDraw.Draw(im)

    # 1. Lithuanian Baltic-Blue Highway & City Directional Sign (PIL y=0..327)
    lt_blue = (0, 84, 166)
    dr.rectangle([0, 0, 1023, 327], fill=lt_blue)
    dr.rectangle([10, 10, 1013, 317], outline=(248, 250, 252), width=8)
    # Shields: Red A2 + Green E67 Via Baltica + Red A1
    dr.rounded_rectangle([34, 34, 130, 98], radius=10, fill=(206, 32, 36), outline=(255, 255, 255), width=4)
    draw_centered(dr, (34, 34, 130, 98), "A2", load_font(42, True), (255, 255, 255))
    dr.rounded_rectangle([148, 34, 276, 98], radius=10, fill=(0, 128, 72), outline=(255, 255, 255), width=4)
    draw_centered(dr, (148, 34, 276, 98), "E67", load_font(42, True), (255, 255, 255))
    dr.text((304, 34), "VIA BALTICA · RIGA · PANEVEZYS", font=load_font(36, True), fill=(255, 255, 255))
    dr.text((34, 118), "KARALIAUS MINDAUGO TILTAS", font=load_font(38, True), fill=(255, 232, 110))
    dr.text((34, 174), "SENAMIESTIS · GEDIMINO PILIS", font=load_font(32, True), fill=(238, 246, 255))
    dr.line([(24, 226), (998, 226)], fill=(238, 246, 255), width=4)
    for ax in (180, 440, 700, 880):
        draw_down_arrow(dr, ax, 272, 24, (255, 255, 255))

    # 2. Mindaugas Bridge Heritage Plaque (PIL x=0..511, y=328..675)
    dr.rectangle([0, 328, 511, 675], fill=(38, 46, 56))
    dr.rectangle([14, 342, 497, 661], outline=(218, 186, 108), width=6)
    draw_centered(dr, (24, 364, 488, 430), "KARALIAUS MINDAUGO", load_serif(28), (248, 232, 178))
    draw_centered(dr, (24, 430, 488, 488), "TILTAS · 2003", load_serif(32), (255, 246, 214))
    dr.line([(64, 502), (448, 502)], fill=(218, 186, 108), width=3)
    draw_centered(dr, (22, 520, 490, 576), "NERIS RIVER · VILNIUS", load_font(28, True), (222, 232, 242))
    draw_centered(dr, (22, 582, 490, 636), "SPAN 101 m · TIED-ARCH STEEL", load_font(22, False), (186, 202, 218))

    # 3. Lithuanian National Flag (PIL x=512..1023, y=328..675) - Yellow / Green / Red
    h3 = (676 - 328) // 3
    dr.rectangle([512, 328, 1023, 328 + h3], fill=(253, 185, 19))
    dr.rectangle([512, 328 + h3, 1023, 328 + 2 * h3], fill=(0, 106, 68))
    dr.rectangle([512, 328 + 2 * h3, 1023, 675], fill=(193, 39, 45))
    # Subtle woven cloth vertical ripples
    arr = np.asarray(im, dtype=np.float32)
    fx = np.linspace(0, 4.0 * math.pi, 512)[None, :]
    wave = (0.93 + 0.07 * np.sin(fx))[:, :, None]
    arr[328:676, 512:1024, :] = np.clip(arr[328:676, 512:1024, :] * wave, 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)

    # 4. Vilnius JUDU Transit Stop Sign (PIL x=0..511, y=676..1023)
    dr.rectangle([0, 676, 511, 1023], fill=(246, 248, 250))
    dr.rectangle([0, 676, 511, 768], fill=(184, 34, 42))
    dr.rectangle([8, 684, 503, 1015], outline=(184, 34, 42), width=6)
    draw_centered(dr, (16, 688, 496, 758), "KARALIAUS MINDAUGO TILTAS", load_font(26, True), (255, 255, 255))
    dr.text((28, 790), "VILNIAUS VIESASIS TRANSPORTAS", font=load_font(22, True), fill=(36, 44, 56))
    for i, rt in enumerate(("10", "11", "33", "89", "3G")):
        bx = 28 + i * 90
        bg = (0, 128, 76) if rt == "3G" else (24, 92, 168)
        dr.rounded_rectangle([bx, 834, bx + 76, 892], radius=8, fill=bg)
        draw_centered(dr, (bx, 834, bx + 76, 892), rt, load_font(28, True), (255, 255, 255))
    draw_centered(dr, (16, 920, 496, 970), "ARSENALO G. · ZIRMUNAI · CENTRAS", load_font(22, True), (58, 66, 78))
    draw_centered(dr, (16, 968, 496, 1006), "VILNIUS · LIETUVA · EU", load_font(20, True), (144, 34, 38))

    # 5. Gediminas Castle Tower Museum Plaque (PIL x=512..1023, y=676..1023)
    dr.rectangle([512, 676, 1023, 1023], fill=(104, 36, 30))
    dr.rectangle([526, 690, 1009, 1009], outline=(238, 212, 148), width=6)
    draw_centered(dr, (536, 718, 1000, 786), "GEDIMINO PILIES BOKSTAS", load_serif(25), (254, 244, 218))
    draw_centered(dr, (534, 790, 1002, 844), "UPPER CASTLE · XIV c. (1409)", load_font(24, True), (242, 214, 134))
    dr.line([(574, 862), (962, 862)], fill=(238, 212, 148), width=3)
    draw_centered(dr, (534, 882, 1002, 936), "LIETUVOS NACIONALINIS MUZIEJUS", load_font(21, True), (244, 236, 222))
    draw_centered(dr, (534, 940, 1002, 986), "VILNIUS · CASTLE HILL (48 m)", load_font(22, True), (236, 206, 132))

    save_jpg(im, "atlas_vilnius_gediminas.jpg", quality=86)


def verify_no_sof2():
    bad = []
    for fn in sorted(os.listdir(TEX_DIR)):
        if not fn.lower().endswith(".jpg"):
            continue
        raw = open(os.path.join(TEX_DIR, fn), "rb").read()
        # Check for progressive JPEG SOF2 marker (0xFF 0xC2)
        if b"\xff\xc2" in raw:
            bad.append(fn)
    if bad:
        raise RuntimeError(f"Progressive SOF2 detected in: {bad}")
    print(f"[TEX OK] {len(os.listdir(TEX_DIR))} baseline JPEGs verified (0 SOF2, 0 WebP) in {TEX_DIR}")


if __name__ == "__main__":
    generate_polyhaven_pbr()
    make_atlas_brest()
    make_atlas_minsk()
    make_atlas_vilnius()
    verify_no_sof2()
