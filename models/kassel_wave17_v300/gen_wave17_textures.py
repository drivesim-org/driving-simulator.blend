#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture & 1024x1024 Civic/Abbey/B3/KVG Signage Atlas generator
for Wave 17:
  1. Vellmar Town Center (Rathausplatz, Kulturhalle Piazza, Ahnepark, KVG Tram 1)
  2. Oberkaufungen (1017 Romanesque Imperial Abbey Stiftskirche Oberkaufungen & Fachwerk)
  3. Kassel-Fasanenhof / Ihringshaeuser Strasse (B 3, Versoehnungskirche, KVG Tram 3/6/7)

Strictly baseline JPEG (progressive=False -> 0 SOF2) & compact RGBA PNG (0 WebP).
Strictly English/German strings and comments (ZERO Cyrillic).
"""

import os
import math
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
BAU_TEX = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_textures"

W17_ATLAS_UVS = {
    "rathaus_vellmar":    (0.002, 0.877, 0.498, 0.998),  # PIL (0..512, 0..128) 4:1
    "piazza_vellmar":     (0.002, 0.752, 0.498, 0.873),  # PIL (0..512, 128..256) 4:1
    "b3_fuldatal_sign":   (0.502, 0.752, 0.998, 0.998),  # PIL (512..1024, 0..256) 2:1
    "rewe_markt":         (0.002, 0.627, 0.498, 0.748),  # PIL (0..512, 256..384) 4:1
    "sparkasse_apo":      (0.002, 0.502, 0.498, 0.623),  # PIL (0..512, 384..512) 4:1
    "kvg_dfi_tram1":      (0.502, 0.502, 0.998, 0.748),  # PIL (512..1024, 256..512) 2:1
    "kvg_dfi_tram367":    (0.502, 0.252, 0.998, 0.498),  # PIL (512..1024, 512..768) 2:1
    "stiftskirche_stele": (0.002, 0.252, 0.248, 0.498),  # PIL (0..256, 512..768) 1:1
    "clock_stiftskirche": (0.252, 0.252, 0.498, 0.498),  # PIL (256..512, 512..768) 1:1
    "bus_stop_h":         (0.002, 0.002, 0.248, 0.248),  # PIL (0..256, 768..1024) 1:1
    "oberkauf_rathaus":   (0.252, 0.127, 0.748, 0.248),  # PIL (256..768, 768..896) 4:1
    "fasan_baeckerei":    (0.252, 0.002, 0.748, 0.123),  # PIL (256..768, 896..1024) 4:1
    "striped_awning":     (0.752, 0.002, 0.998, 0.248),  # PIL (768..1024, 768..1024) 1:1
}


def _save_baseline_jpg(im, path, quality=82):
    im.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)


def _font(size, bold=True):
    from PIL import ImageFont
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _serif_font(size):
    from PIL import ImageFont
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _height_to_normal(hmap, strength=2.6):
    from PIL import Image
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * strength
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * strength
    nx, ny, nz = -gx, gy, np.ones_like(hmap)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv * 0.5 + 0.5) * 255, (ny * inv * 0.5 + 0.5) * 255, (nz * inv * 0.5 + 0.5) * 255], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def _tileable_noise(size, seed=1, octaves=(4, 8, 16, 32)):
    rng = np.random.RandomState(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp, tot = 1.0, 0.0
    for freq in octaves:
        grid = rng.rand(freq, freq).astype(np.float32)
        y = np.linspace(0, freq, size, endpoint=False)
        x = np.linspace(0, freq, size, endpoint=False)
        iy = np.floor(y).astype(int); fy = (y - iy)[:, None]
        ix = np.floor(x).astype(int); fx = (x - ix)[None, :]
        sy = fy * fy * (3 - 2 * fy)
        sx = fx * fx * (3 - 2 * fx)
        i1 = (iy + 1) % freq; j1 = (ix + 1) % freq
        v = ((1 - sy) * ((1 - sx) * grid[iy[:, None], ix[None, :]] + sx * grid[iy[:, None], j1[None, :]]) +
             sy * ((1 - sx) * grid[i1[:, None], ix[None, :]] + sx * grid[i1[:, None], j1[None, :]]))
        acc += v * amp
        tot += amp
        amp *= 0.5
    return acc / tot


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    S = 512
    n1 = _tileable_noise(S, seed=1701)
    n2 = _tileable_noise(S, seed=1702, octaves=(16, 32, 64))
    y_t, x_t = np.arange(S)[:, None], np.arange(S)[None, :]

    # 1. Warm Terracotta Civic Brick (Rathaus Vellmar & Kulturhalle Piazza!)
    bk = np.zeros((S, S, 3), dtype=np.float32)
    bk_h = np.full((S, S), 0.78, dtype=np.float32)
    for row in range(32):
        y0, y1 = row * 16, (row + 1) * 16
        off = (row % 2) * 24
        for col in range(11):
            x0 = (col * 48 + off) % S
            tint = 0.88 + ((row * 5 + col * 11) % 9) * 0.025
            for xx in range(48):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                bk[y0:y1, xi, 0] = (168 if not jnt else 172) * tint
                bk[y0:y1, xi, 1] = (78 if not jnt else 166) * tint
                bk[y0:y1, xi, 2] = (54 if not jnt else 154) * tint
                bk_h[y0:y1, xi] = 0.82 if not jnt else 0.20
        bk[y0:y0 + 2, :, :] = (168, 162, 150)
        bk_h[y0:y0 + 2, :] = 0.20
    bk += (n1[:, :, None] - 0.5) * 18
    _save_baseline_jpg(Image.fromarray(np.clip(bk, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w17_civic_brick.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(bk_h + n2 * 0.12, 2.8), os.path.join(TEX_DIR, "w17_civic_brick_nor.jpg"), 76)

    # 2. 1017 Romanesque Ochre & Red-Speckled Sandstone Rubble (Stiftskirche Oberkaufungen, 05_wiki_kaufungen_2!)
    rs = np.zeros((S, S, 3), dtype=np.float32)
    rs_h = np.full((S, S), 0.78, dtype=np.float32)
    rng_s = np.random.RandomState(1017)
    for row in range(18):
        y0 = int(row * S / 18); y1 = int((row + 1) * S / 18)
        off = (row % 2) * 32
        for col in range(8):
            x0 = (col * 64 + off) % S
            tint = rng_s.uniform(0.80, 1.15)
            is_red = (rng_s.rand() < 0.28)
            base_c = (168, 118, 96) if is_red else (186, 164, 132)
            for xx in range(64):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                rs[y0:y1, xi, 0] = (base_c[0] if not jnt else 132) * tint
                rs[y0:y1, xi, 1] = (base_c[1] if not jnt else 124) * tint
                rs[y0:y1, xi, 2] = (base_c[2] if not jnt else 108) * tint
                rs_h[y0:y1, xi] = 0.80 if not jnt else 0.18
        rs[y0:min(S, y0 + 3), :, :] = (130, 122, 108)
        rs_h[y0:min(S, y0 + 3), :] = 0.18
    rs += (n1[:, :, None] - 0.5) * 24
    _save_baseline_jpg(Image.fromarray(np.clip(rs, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w17_romanesque_stone.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(rs_h + n2 * 0.16, 2.8), os.path.join(TEX_DIR, "w17_romanesque_stone_nor.jpg"), 76)

    # 3. Authentic Medieval Hessian Black-Timber-on-White Fachwerk (05_wiki_kaufungen_2.jpg foreground left!)
    fw_im = Image.new("RGB", (S, S), (238, 234, 226))
    fwd = ImageDraw.Draw(fw_im)
    fw_h = np.full((S, S), 0.35, dtype=np.float32)
    TIMB = (34, 28, 24)
    for hy in range(0, S, 128):
        fwd.rectangle([0, hy, S, hy + 16], fill=TIMB)
        fw_h[hy:min(S, hy + 16), :] = 0.85
    for vx in range(0, S, 128):
        fwd.rectangle([vx, 0, vx + 16, S], fill=TIMB)
        fw_h[:, vx:min(S, vx + 16)] = 0.85
    for row in range(4):
        for col in range(4):
            bx0, by0 = col * 128 + 8, row * 128 + 8
            if (row + col) % 2 == 0:
                fwd.line([(bx0, by0 + 116), (bx0 + 116, by0)], fill=TIMB, width=12)
            else:
                fwd.line([(bx0, by0), (bx0 + 116, by0 + 116)], fill=TIMB, width=12)
    arr_fw = np.array(fw_im, dtype=np.float32) + (n1[:, :, None] - 0.5) * 16 + (n2[:, :, None] - 0.5) * 8
    _save_baseline_jpg(Image.fromarray(np.clip(arr_fw, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w17_fachwerk.jpg"), 84)
    _save_baseline_jpg(_height_to_normal(fw_h + n2 * 0.10, 2.4), os.path.join(TEX_DIR, "w17_fachwerk_nor.jpg"), 76)

    # 4. Town Stucco Palette + Clay & Slate Roof Tiles + Copper + Cobble
    for name, rgb in [
        ("w17_cream.jpg", (238, 232, 218)),
        ("w17_ochre.jpg", (226, 196, 142)),
        ("w17_terra.jpg", (210, 166, 138)),
        ("w17_sage.jpg",  (204, 212, 198)),
    ]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            arr[:, :, ch] = rgb[ch] + (n1 - 0.5) * 16 + (n2 - 0.5) * 10
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)
    _save_baseline_jpg(_height_to_normal(n2, 1.4), os.path.join(TEX_DIR, "w17_stucco_nor.jpg"), 76)

    row_i = y_t // 24
    col_off = (row_i % 2) * 12
    tile_h = ((y_t % 24) / 24.0) * 0.72 + np.sin(((x_t + col_off) % 24) / 24.0 * math.pi) * 0.28
    _save_baseline_jpg(_height_to_normal(tile_h, 3.2), os.path.join(TEX_DIR, "w17_roof_nor.jpg"), 76)
    for name, rgb in [("w17_roof_clay.jpg", (162, 68, 42)), ("w17_roof_slate.jpg", (50, 56, 64))]:
        rf = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            rf[:, :, ch] = rgb[ch] * (0.82 + tile_h * 0.28) + (n1 - 0.5) * 16
        _save_baseline_jpg(Image.fromarray(np.clip(rf, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)

    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 74 + (n1 - 0.5) * 30; cop[:, :, 1] = 148 + (n1 - 0.5) * 32; cop[:, :, 2] = 122 + (n1 - 0.5) * 26
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w17_copper.jpg"), 80)

    cob = np.zeros((S, S, 3), dtype=np.float32)
    ry = (y_t // 16) % 2
    seam = ((x_t + ry * 8) % 16 < 2) | (y_t % 16 < 2)
    for ch, bv in enumerate((126, 122, 116)):
        cob[:, :, ch] = np.where(seam, bv * 0.56, bv + (n1 - 0.5) * 30 + (n2 - 0.5) * 16)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w17_cobble.jpg"), 80)

    # 5. PolyHaven Concrete, Grass, Bark & 256px RGBA Foliage
    def bake_jpg(src_p, dst_name, size=512, tint=(1.0, 1.0, 1.0), quality=80):
        if not os.path.exists(src_p):
            return
        im = Image.open(src_p).convert("RGB").resize((size, size), Image.LANCZOS)
        if tint != (1.0, 1.0, 1.0):
            arr = np.array(im, dtype=np.float32)
            arr[:, :, 0] *= tint[0]; arr[:, :, 1] *= tint[1]; arr[:, :, 2] *= tint[2]
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        _save_baseline_jpg(im, os.path.join(TEX_DIR, dst_name), quality)

    def bake_alpha(src_p, dst_name, size=256, tint=(1.0, 1.0, 1.0)):
        if not os.path.exists(src_p):
            return
        im = Image.open(src_p).convert("RGBA").resize((size, size), Image.LANCZOS)
        arr = np.array(im, dtype=np.float32)
        arr[:, :, 0] *= tint[0]; arr[:, :, 1] *= tint[1]; arr[:, :, 2] *= tint[2]
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(TEX_DIR, dst_name), optimize=True)

    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "w17_concrete.jpg", 512, (0.93, 0.93, 0.91), 80)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "w17_concrete_nor.jpg", 512, (1, 1, 1), 76)
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "w17_grass.jpg", 512, (0.72, 0.88, 0.52), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "w17_bark.jpg", 512, (1, 1, 1), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w17_leaf_deep.png", 256, (0.48, 0.78, 0.36))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w17_leaf_sun.png", 256, (0.84, 0.90, 0.42))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w17_pine.png", 256, (0.26, 0.54, 0.25))

    # 6. 1024x1024 VELLMAR / OBERKAUFUNGEN 1017 / FASANENHOF B 3 SIGNAGE ATLAS (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 244, 246, 255))
    ad = ImageDraw.Draw(atlas)

    WHITE = (248, 250, 252)
    DARK = (26, 32, 40)
    NAVY = (20, 46, 92)
    RED = (196, 28, 34)
    GOLD = (232, 192, 64)
    YEL = (246, 204, 22)
    GREEN = (24, 124, 62)

    # (0..512, 0..128): RATHAUS VELLMAR civic fascia (4:1)
    ad.rectangle([0, 0, 512, 128], fill=(*NAVY, 255))
    ad.rectangle([6, 6, 506, 122], outline=(*GOLD, 255), width=4)
    ad.text((256, 46), "RATHAUS VELLMAR", fill=(*WHITE, 255), font=_serif_font(32), anchor="mm")
    ad.text((256, 92), "STADT VELLMAR  ·  RATHAUSPLATZ 1", fill=(*GOLD, 255), font=_font(16, True), anchor="mm")

    # (0..512, 128..256): KULTURHALLE PIAZZA / AHNEPARK (4:1)
    ad.rectangle([0, 128, 512, 256], fill=(52, 38, 34, 255))
    ad.rectangle([6, 134, 506, 250], outline=(*GOLD, 255), width=4)
    ad.text((256, 174), "PIAZZA  ·  AHNEPARK", fill=(*GOLD, 255), font=_serif_font(30), anchor="mm")
    ad.text((256, 220), "KULTURHALLE  ·  FESTPLATZ VELLMAR", fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (512..1024, 0..256): German Yellow Bundesstrasse B 3 Fuldatal / Hann. Muenden Sign (2:1)
    ad.rectangle([512, 0, 1024, 256], fill=(*YEL, 255))
    ad.rectangle([522, 10, 1014, 246], outline=(*DARK, 255), width=8)
    ad.rounded_rectangle([540, 30, 616, 90], radius=8, fill=(*YEL, 255), outline=(*DARK, 255), width=6)
    ad.text((578, 60), "3", fill=(*DARK, 255), font=_font(36, True), anchor="mm")
    ad.text((818, 60), "Fuldatal-Ihringshausen", fill=(*DARK, 255), font=_font(24, True), anchor="mm")
    ad.text((768, 126), "Hann. Muenden  ·  Goettingen", fill=(*DARK, 255), font=_font(26, True), anchor="mm")
    ad.text((768, 186), "Kassel-Fasanenhof  ·  A 7  ->", fill=(*DARK, 255), font=_font(22, True), anchor="mm")

    # (0..512, 256..384): REWE MARKT storefront (4:1)
    ad.rectangle([0, 256, 512, 384], fill=(*RED, 255))
    ad.text((256, 304), "REWE  MARKT", fill=(*WHITE, 255), font=_font(38, True), anchor="mm")
    ad.text((256, 352), "FRISCHEMARKT  ·  BAECKEREI  ·  CAFE", fill=(*YEL, 255), font=_font(16, True), anchor="mm")

    # (0..512, 384..512): Sparkasse & APOTHEKE storefront (4:1)
    ad.rectangle([0, 384, 512, 512], fill=(238, 240, 244, 255))
    ad.rectangle([0, 384, 256, 512], fill=(214, 22, 28, 255))
    ad.text((128, 448), "Sparkasse", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")
    ad.text((384, 448), "APOTHEKE", fill=(*RED, 255), font=_font(32, True), anchor="mm")

    # (512..1024, 256..512): KVG Tram 1 Vellmar-Nord / Rathaus LED DFI Board (2:1)
    ad.rectangle([512, 256, 1024, 512], fill=(14, 22, 36, 255))
    ad.rectangle([520, 264, 1016, 504], outline=(62, 118, 186, 255), width=5)
    ad.text((768, 294), "KVG TRAM 1 · VELLMAR RATHAUS", fill=(116, 198, 255, 255), font=_font(20, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("1", "Vellmar Nord",      "2 min"),
        ("1", "Wilhelmshoehe",     "5 min"),
        ("1", "Koenigsplatz",      "8 min"),
        ("44", "Ahnepark / West",  "11 min"),
    ]):
        yy = 342 + idx_r * 38
        ad.text((558, yy), ln, fill=(255, 194, 42, 255), font=_font(22, True), anchor="mm")
        ad.text((752, yy), dest, fill=(255, 214, 72, 255), font=_font(20, False), anchor="mm")
        ad.text((968, yy), mins, fill=(110, 240, 148, 255), font=_font(20, True), anchor="mm")

    # (512..1024, 512..768): KVG Tram 3/6/7 Ihringshaeuser Strasse Terminus LED DFI Board (2:1)
    ad.rectangle([512, 512, 1024, 768], fill=(14, 22, 36, 255))
    ad.rectangle([520, 520, 1016, 760], outline=(62, 118, 186, 255), width=5)
    ad.text((768, 550), "KVG TRAM · IHRINGSHAEUSER STR.", fill=(116, 198, 255, 255), font=_font(20, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("3", "Mattenberg",       "2 min"),
        ("6", "Brueckenhof",      "5 min"),
        ("7", "Koenigsplatz",     "7 min"),
        ("40", "Fuldatal / B 3",  "9 min"),
    ]):
        yy = 598 + idx_r * 38
        ad.text((558, yy), ln, fill=(255, 194, 42, 255), font=_font(22, True), anchor="mm")
        ad.text((752, yy), dest, fill=(255, 214, 72, 255), font=_font(20, False), anchor="mm")
        ad.text((968, yy), mins, fill=(110, 240, 148, 255), font=_font(20, True), anchor="mm")

    # (0..256, 512..768): 1017 Stiftskirche Oberkaufungen Heritage Abbey Stele (1:1)
    ad.rectangle([0, 512, 256, 768], fill=(42, 36, 32, 255))
    ad.rectangle([10, 522, 246, 758], outline=(*GOLD, 255), width=6)
    ad.text((128, 562), "ANNO 1017", fill=(*GOLD, 255), font=_serif_font(28), anchor="mm")
    ad.text((128, 616), "STIFTSKIRCHE", fill=(*WHITE, 255), font=_serif_font(23), anchor="mm")
    ad.text((128, 654), "OBERKAUFUNGEN", fill=(*WHITE, 255), font=_font(20, True), anchor="mm")
    ad.text((128, 706), "KAISERIN KUNIGUNDE", fill=(*GOLD, 255), font=_font(16, True), anchor="mm")
    ad.text((128, 734), "STIFTSFREIHEIT", fill=(*WHITE, 255), font=_font(15, True), anchor="mm")

    # (256..512, 512..768): Stiftskirche Gold-on-Black Romanesque Tower Clock (05_wiki_kaufungen_2.jpg!)
    ad.rectangle([256, 512, 512, 768], fill=(32, 34, 38, 255))
    ad.ellipse([272, 528, 496, 752], fill=(22, 24, 28, 255), outline=(*GOLD, 255), width=10)
    for kh in range(12):
        a = math.radians(kh * 30.0 - 90.0)
        ad.line([(384 + math.cos(a) * 82, 640 + math.sin(a) * 82), (384 + math.cos(a) * 102, 640 + math.sin(a) * 102)], fill=(*GOLD, 255), width=6)
    ad.line([(384, 640), (384, 572)], fill=(*GOLD, 255), width=8)
    ad.line([(384, 640), (442, 656)], fill=(*GOLD, 255), width=6)

    # (0..256, 768..1024): German Haltestelle H Sign (1:1)
    ad.rectangle([0, 768, 256, 1024], fill=(*YEL, 255))
    ad.ellipse([22, 790, 234, 1002], fill=(*YEL, 255), outline=(*GREEN, 255), width=22)
    ad.text((128, 896), "H", fill=(*GREEN, 255), font=_font(132, True), anchor="mm")

    # (256..768, 768..896): OBERKAUFUNGEN HISTORISCHES RATHAUS / STIFTSFREIHEIT (4:1)
    ad.rectangle([256, 768, 768, 896], fill=(56, 38, 30, 255))
    ad.rectangle([262, 774, 762, 890], outline=(*GOLD, 255), width=4)
    ad.text((512, 816), "STIFTSFREIHEIT OBERKAUFUNGEN", fill=(*GOLD, 255), font=_serif_font(22), anchor="mm")
    ad.text((512, 860), "RATHAUS  ·  GASTHOF  ·  TRAM 4", fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (256..768, 896..1024): FASANENHOF BAECKEREI & CAFE (4:1)
    ad.rectangle([256, 896, 768, 1024], fill=(48, 36, 30, 255))
    ad.text((512, 944), "FASANENHOF BAECKEREI", fill=(*GOLD, 255), font=_font(28, True), anchor="mm")
    ad.text((512, 988), "CAFE  ·  APOTHEKE  ·  IHRINGSHAEUSER STR.", fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (768..1024, 768..1024): Striped Red & Cream Awning (1:1)
    for sx in range(768, 1024, 32):
        c_aw = (176, 36, 40, 255) if ((sx - 768) // 32) % 2 == 0 else (244, 238, 224, 255)
        ad.rectangle([sx, 768, sx + 32, 1024], fill=c_aw)

    atlas.save(os.path.join(TEX_DIR, "w17_signage_atlas.png"), optimize=True)
    print(f"[W17-TEX] Generated all Wave 17 baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
