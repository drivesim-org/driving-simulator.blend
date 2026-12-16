#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture & 1024x1024 Fairy-Tale Towns Signage Atlas generator for Wave 21:
  1. Hofgeismar Historic Old Town (Altstaedter Kirche St. Marien, 1595 Rathaus, Apothekenmuseum)
  2. Wolfhagen Historic Half-Timbered Town (1657 Renaissance Rathaus, Gothic St. Anna, Maerchenbrunnen)
  3. Niestetal-Sandershausen (Ev. Kirche Sandershausen Welsche Haube, Rathaus Niestetal, NVV Bus 30/32/52)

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

W21_ATLAS_UVS = {
    "rathaus_hofgeismar":    (0.002, 0.877, 0.498, 0.998),  # PIL (0..512, 0..128) 4:1
    "apothekenmuseum":       (0.002, 0.752, 0.498, 0.873),  # PIL (0..512, 128..256) 4:1
    "rathaus_wolfhagen":     (0.502, 0.877, 0.998, 0.998),  # PIL (512..1024, 0..128) 4:1
    "maerchen_sign":         (0.502, 0.752, 0.998, 0.873),  # PIL (512..1024, 128..256) 4:1
    "rathaus_niestetal":     (0.002, 0.627, 0.498, 0.748),  # PIL (0..512, 256..384) 4:1
    "sandershausen_rewe":    (0.002, 0.502, 0.498, 0.623),  # PIL (0..512, 384..512) 4:1
    "nvv_bus_sandershausen": (0.502, 0.502, 0.998, 0.748),  # PIL (512..1024, 256..512) 2:1
    "clock_white":           (0.002, 0.252, 0.248, 0.498),  # PIL (0..256, 512..768) 1:1
    "clock_gold":            (0.252, 0.252, 0.498, 0.498),  # PIL (256..512, 512..768) 1:1
    "nvv_sign_header":       (0.502, 0.252, 0.998, 0.498),  # PIL (512..1024, 512..768) 2:1
    "bus_stop_h":            (0.002, 0.002, 0.248, 0.248),  # PIL (0..256, 768..1024) 1:1
    "wolfs_cafe_sign":       (0.252, 0.127, 0.748, 0.248),  # PIL (256..768, 768..896) 4:1
    "hof_gasthof_sign":      (0.252, 0.002, 0.748, 0.123),  # PIL (256..768, 896..1024) 4:1
    "striped_awning":        (0.752, 0.002, 0.998, 0.248),  # PIL (768..1024, 768..1024) 1:1
}


def _save_baseline_jpg(im, path, quality=80):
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


def _make_fachwerk_pair(S, n1, n2, beam_rgb, plaster_rgb, diff_path, nor_path):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (S, S), plaster_rgb)
    dr = ImageDraw.Draw(im)
    hmap = np.full((S, S), 0.34, dtype=np.float32)
    for hy in range(0, S, 128):
        dr.rectangle([0, hy, S, hy + 18], fill=beam_rgb)
        hmap[hy:min(S, hy + 18), :] = 0.86
        dr.rectangle([0, hy + 114, S, min(S, hy + 128)], fill=beam_rgb)
        hmap[hy + 114:min(S, hy + 128), :] = 0.86
    for vx in range(0, S, 128):
        dr.rectangle([vx, 0, vx + 16, S], fill=beam_rgb)
        hmap[:, vx:min(S, vx + 16)] = 0.86
        dr.rectangle([vx + 60, 0, vx + 70, S], fill=beam_rgb)
        hmap[:, vx + 60:min(S, vx + 70)] = 0.80
    for row in range(4):
        y0, y1 = row * 128 + 14, (row + 1) * 128 - 10
        for col in range(4):
            x0, x1 = col * 128 + 12, (col + 1) * 128 - 4
            if (row + col) % 2 == 0:
                dr.line([(x0, y1), (x0 + 52, y0)], fill=beam_rgb, width=10)
                dr.line([(x1, y1), (x1 - 52, y0)], fill=beam_rgb, width=10)
            else:
                dr.line([(x0, y0), (x0 + 52, y1)], fill=beam_rgb, width=10)
                dr.line([(x1, y0), (x1 - 52, y1)], fill=beam_rgb, width=10)
    arr = np.asarray(im, dtype=np.float32) + (n1[:, :, None] - 0.5) * 16.0
    _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), diff_path, 80)
    _save_baseline_jpg(_height_to_normal(hmap + n2 * 0.14, 2.7), nor_path, 74)


def _make_ashlar_stone(S, n1, n2, palette_fn, mortar_rgb, seed, diff_path, nor_path):
    from PIL import Image
    rng = np.random.RandomState(seed)
    rs = np.zeros((S, S, 3), dtype=np.float32)
    hmap = np.full((S, S), 0.78, dtype=np.float32)
    rows = 16
    for row in range(rows):
        y0 = int(row * S / rows); y1 = int((row + 1) * S / rows)
        off = (row % 2) * 32
        for col in range(8):
            x0 = (col * 64 + off) % S
            c = palette_fn(rng)
            for xx in range(64):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                rs[y0:y1, xi, :] = mortar_rgb if jnt else c
                hmap[y0:y1, xi] = 0.20 if jnt else 0.80
        rs[y0:min(S, y0 + 3), :, :] = mortar_rgb
        hmap[y0:min(S, y0 + 3), :] = 0.20
    rs += (n1[:, :, None] - 0.5) * 22.0
    _save_baseline_jpg(Image.fromarray(np.clip(rs, 0, 255).astype(np.uint8)), diff_path, 80)
    _save_baseline_jpg(_height_to_normal(hmap + n2 * 0.15, 2.7), nor_path, 74)


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    S = 512
    n1 = _tileable_noise(S, seed=2101)
    n2 = _tileable_noise(S, seed=2102, octaves=(16, 32, 64))
    y_t, x_t = np.arange(S)[:, None], np.arange(S)[None, :]

    # 1. Authentic 1657 Wolfhagen & Hofgeismar Burgundy-Red Oak Fachwerk on Warm White Limewash!
    _make_fachwerk_pair(
        S, n1, n2, (108, 30, 26), (242, 238, 230),
        os.path.join(TEX_DIR, "w21_fachwerk_burgundy.jpg"),
        os.path.join(TEX_DIR, "w21_fachwerk_nor.jpg"),
    )
    # 2. Classic Dark-Timber Hessian Fachwerk on Cream Plaster
    _make_fachwerk_pair(
        S, n1, n2, (36, 28, 22), (236, 230, 218),
        os.path.join(TEX_DIR, "w21_fachwerk_dark.jpg"),
        os.path.join(TEX_DIR, "w21_fachwerk_dark_nor.jpg"),
    )

    # 3. Weathered Golden-Buff & Grey Gothic Ashlar Sandstone (St. Anna Wolfhagen & St. Marien Hofgeismar!)
    def _gothic_blk(r):
        s = r.uniform(0.84, 1.12)
        base = (176, 158, 128) if r.rand() < 0.65 else (142, 138, 132)
        return (base[0] * s, base[1] * s, base[2] * s)

    _make_ashlar_stone(
        S, n1, n2, _gothic_blk,
        (118, 114, 106), 2103,
        os.path.join(TEX_DIR, "w21_gothic_sandstone.jpg"),
        os.path.join(TEX_DIR, "w21_gothic_sandstone_nor.jpg"),
    )

    # 4. Weser / North-Hesse Red Buntsandstein (Maerchenbrunnen, plinths, quoins)
    def _red_blk(r):
        s = r.uniform(0.86, 1.10)
        return (152 * s, 86 * s, 72 * s)

    _make_ashlar_stone(
        S, n1, n2, _red_blk,
        (124, 114, 108), 2104,
        os.path.join(TEX_DIR, "w21_red_sandstone.jpg"),
        os.path.join(TEX_DIR, "w21_red_sandstone_nor.jpg"),
    )

    # 5. Stucco & Plaster Palette (Hofgeismar Apricot-Ochre Rathaus, Baroque Yellow Kirche, Cream, Sage)
    stucco_n = _height_to_normal(n1 * 0.5 + n2 * 0.5, 1.5)
    _save_baseline_jpg(stucco_n, os.path.join(TEX_DIR, "w21_stucco_nor.jpg"), 74)
    for fn, rgb in [
        ("w21_hof_ochre.jpg",      (214, 148, 96)),   # 04_wiki_hofgeismar_1.jpg Rathaus Hofgeismar!
        ("w21_baroque_yellow.jpg", (232, 202, 126)),  # Ev. Kirche Sandershausen Baroque nave!
        ("w21_cream.jpg",          (236, 230, 214)),
        ("w21_sage.jpg",           (194, 206, 186)),
    ]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = rgb[c] + (n1 - 0.5) * 16.0 + (n2 - 0.5) * 8.0
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, fn), 80)

    # 6. Roof Tiles (Bright Hessian Terracotta Clay & Historic Dark Blue-Grey Slate)
    wave_x = 0.5 + 0.5 * np.sin(2.0 * math.pi * x_t / 18.0)
    step_y = ((y_t % 24) / 24.0)
    rf_h = wave_x * 0.45 + step_y * 0.55
    _save_baseline_jpg(_height_to_normal(rf_h + n2 * 0.14, 2.8), os.path.join(TEX_DIR, "w21_roof_nor.jpg"), 74)
    for fn, base in [("w21_roof_clay.jpg", (176, 68, 42)), ("w21_roof_slate.jpg", (68, 74, 84))]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = base[c] * (0.82 + 0.30 * rf_h) + (n1 - 0.5) * 18.0
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, fn), 80)

    # 7. Patinated Copper & Hessian Market Cobblestone
    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 68 + n1 * 40; cop[:, :, 1] = 148 + n1 * 36; cop[:, :, 2] = 128 + n2 * 28
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w21_copper.jpg"), 78)

    cob = np.zeros((S, S, 3), dtype=np.float32)
    cob_h = np.full((S, S), 0.72, dtype=np.float32)
    for row in range(32):
        y0 = row * 16; off = (row % 2) * 12
        for col in range(22):
            x0 = (col * 24 + off) % S
            is_warm = ((row * 7 + col * 11) % 5 == 0)
            v = 114 + ((row * 13 + col * 19) % 34)
            c_rgb = (v + 16, v - 6, v - 14) if is_warm else (v, v - 2, v - 6)
            for xx in range(24):
                xi = (x0 + xx) % S
                jnt = (xx < 2)
                cob[y0:y0 + 16, xi, :] = (76, 74, 70) if jnt else c_rgb
                cob_h[y0:y0 + 16, xi] = 0.22 if jnt else 0.76
        cob[y0:y0 + 2, :, :] = (74, 72, 68)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w21_cobble.jpg"), 78)

    # 8. Reuse PolyHaven PBR concrete, grass, bark & compact RGBA leaf cards (baseline JPEG / 256px PNG)
    for src, dst in [
        (os.path.join(PH_CACHE, "concrete_floor_worn_001_diff_1k.jpg"), "w21_concrete.jpg"),
        (os.path.join(PH_CACHE, "concrete_floor_worn_001_nor_gl_1k.jpg"), "w21_concrete_nor.jpg"),
        (os.path.join(PH_CACHE, "coast_sand_01_diff_1k.jpg"), "w21_grass.jpg"),
        (os.path.join(PH_CACHE, "bark_brown_02_diff_1k.jpg"), "w21_bark.jpg"),
    ]:
        if os.path.exists(src):
            im = Image.open(src).convert("RGB").resize((512, 512), Image.LANCZOS)
            if "grass" in dst:
                a = np.asarray(im, dtype=np.float32)
                a[:, :, 0] *= 0.42; a[:, :, 1] *= 0.68; a[:, :, 2] *= 0.30
                im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
            _save_baseline_jpg(im, os.path.join(TEX_DIR, dst), 76)
        else:
            fb = Image.new("RGB", (256, 256), (92, 128, 62) if "grass" in dst else (152, 150, 144))
            _save_baseline_jpg(fb, os.path.join(TEX_DIR, dst), 76)

    for src_n, dst_n in [
        ("tree_leaf_deep.png", "w21_leaf_deep.png"),
        ("tree_leaf_sun.png", "w21_leaf_sun.png"),
        ("tree_pine_branch.png", "w21_pine.png"),
    ]:
        sp = os.path.join(BAU_TEX, src_n)
        if os.path.exists(sp):
            Image.open(sp).convert("RGBA").resize((256, 256), Image.LANCZOS).save(os.path.join(TEX_DIR, dst_n), optimize=True)
        else:
            im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse([24, 24, 232, 232], fill=(56, 114, 46, 255))
            im.save(os.path.join(TEX_DIR, dst_n), optimize=True)

    # 9. Crisp 1024x1024 Signage & Clock Atlas (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (28, 32, 38, 255))
    ad = ImageDraw.Draw(atlas)
    WHITE = (248, 250, 252)
    DARK = (24, 28, 34)
    NAVY = (20, 48, 96)
    BURG = (104, 24, 26)
    RED = (196, 28, 34)
    GOLD = (234, 194, 62)
    YEL = (246, 204, 22)
    GREEN = (24, 126, 62)

    # (0..512, 0..128): RATHAUS HOFGEISMAR
    ad.rectangle([0, 0, 512, 128], fill=(*BURG, 255))
    ad.rectangle([6, 6, 506, 122], outline=(*GOLD, 255), width=4)
    ad.text((256, 46), "RATHAUS HOFGEISMAR", fill=(*WHITE, 255), font=_serif_font(28), anchor="mm")
    ad.text((256, 92), "ANNO 1595  ·  MARKTPLATZ 1  ·  STADT HOFGEISMAR", fill=(*GOLD, 255), font=_font(14, True), anchor="mm")

    # (0..512, 128..256): APOTHEKENMUSEUM HOFGEISMAR
    ad.rectangle([0, 128, 512, 256], fill=(38, 34, 30, 255))
    ad.rectangle([6, 134, 506, 250], outline=(*GOLD, 255), width=4)
    ad.text((256, 174), "APOTHEKENMUSEUM", fill=(*GOLD, 255), font=_serif_font(28), anchor="mm")
    ad.text((256, 220), "HISTORISCHE ALTSTADT  ·  HOFGEISMAR", fill=(*WHITE, 255), font=_font(15, True), anchor="mm")

    # (512..1024, 0..128): RATHAUS WOLFHAGEN
    ad.rectangle([512, 0, 1024, 128], fill=(*BURG, 255))
    ad.rectangle([518, 6, 1018, 122], outline=(*GOLD, 255), width=4)
    ad.text((768, 46), "RATHAUS WOLFHAGEN", fill=(*WHITE, 255), font=_serif_font(28), anchor="mm")
    ad.text((768, 92), "ANNO 1657  ·  FACHWERKSTADT  ·  MARKTPLATZ", fill=(*GOLD, 255), font=_font(14, True), anchor="mm")

    # (512..1024, 128..256): MAERCHENBRUNNEN WOLFHAGEN
    ad.rectangle([512, 128, 1024, 256], fill=(*NAVY, 255))
    ad.rectangle([518, 134, 1018, 250], outline=(*GOLD, 255), width=4)
    ad.text((768, 174), "MAERCHENBRUNNEN", fill=(*GOLD, 255), font=_serif_font(28), anchor="mm")
    ad.text((768, 220), "BRUEDER GRIMM  ·  WOLFHAGEN ALTSTADT", fill=(*WHITE, 255), font=_font(15, True), anchor="mm")

    # (0..512, 256..384): RATHAUS NIESTETAL
    ad.rectangle([0, 256, 512, 384], fill=(*NAVY, 255))
    ad.rectangle([6, 262, 506, 378], outline=(*GOLD, 255), width=4)
    ad.text((256, 302), "RATHAUS NIESTETAL", fill=(*WHITE, 255), font=_serif_font(29), anchor="mm")
    ad.text((256, 348), "HEILIGENROEDER STRASSE  ·  SANDERSHAUSEN", fill=(*GOLD, 255), font=_font(15, True), anchor="mm")

    # (0..512, 384..512): REWE / BAECKEREI / APOTHEKE SANDERSHAUSEN
    ad.rectangle([0, 384, 512, 512], fill=(*RED, 255))
    ad.text((256, 430), "REWE  ·  BAECKEREI", fill=(*WHITE, 255), font=_font(33, True), anchor="mm")
    ad.text((256, 478), "APOTHEKE  ·  HANNOVERSCHE STRASSE", fill=(*YEL, 255), font=_font(16, True), anchor="mm")

    # (512..1024, 256..512): NVV / KVG BUS 30 / 32 / 52 SANDERSHAUSEN KIRCHE LED DFI
    ad.rectangle([512, 256, 1024, 512], fill=(14, 22, 36, 255))
    ad.rectangle([520, 264, 1016, 504], outline=(42, 128, 212, 255), width=6)
    ad.text((768, 294), "NVV BUS · SANDERSHAUSEN KIRCHE", fill=(118, 214, 255, 255), font=_font(19, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("30", "Kassel Koenigsplatz", "3 min"),
        ("32", "Heiligenrode / Mitte", "6 min"),
        ("52", "Bettenhausen / A 7",  "9 min"),
        ("30", "Niestetal / Rathaus", "14 min"),
    ]):
        yy = 342 + idx_r * 38
        ad.text((558, yy), ln, fill=(255, 198, 44, 255), font=_font(22, True), anchor="mm")
        ad.text((754, yy), dest, fill=(255, 222, 82, 255), font=_font(19, False), anchor="mm")
        ad.text((968, yy), mins, fill=(110, 240, 148, 255), font=_font(19, True), anchor="mm")

    # (0..256, 512..768): Gothic White-Dial Clock (St. Anna Wolfhagen, 05_wiki_wolfhagen_2.jpg!)
    ad.rectangle([0, 512, 256, 768], fill=(38, 40, 44, 255))
    ad.ellipse([14, 526, 242, 754], fill=(244, 244, 240, 255), outline=(*DARK, 255), width=10)
    cx_w, cy_w = 128, 640
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        ad.line([(cx_w + math.cos(ang) * 82, cy_w + math.sin(ang) * 82),
                 (cx_w + math.cos(ang) * 102, cy_w + math.sin(ang) * 102)], fill=(*DARK, 255), width=6)
    ad.line([(cx_w, cy_w), (cx_w, cy_w - 72)], fill=(*DARK, 255), width=8)
    ad.line([(cx_w, cy_w), (cx_w + 54, cy_w + 26)], fill=(*DARK, 255), width=7)

    # (256..512, 512..768): Gold-on-Black Historic Clock (Rathaus Hofgeismar & Ev. Kirche Sandershausen!)
    ad.rectangle([256, 512, 512, 768], fill=(28, 30, 34, 255))
    ad.ellipse([270, 526, 498, 754], fill=(22, 24, 28, 255), outline=(*GOLD, 255), width=10)
    cx_g, cy_g = 384, 640
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        ad.line([(cx_g + math.cos(ang) * 82, cy_g + math.sin(ang) * 82),
                 (cx_g + math.cos(ang) * 102, cy_g + math.sin(ang) * 102)], fill=(*GOLD, 255), width=6)
    ad.line([(cx_g, cy_g), (cx_g, cy_g - 74)], fill=(*GOLD, 255), width=8)
    ad.line([(cx_g, cy_g), (cx_g + 56, cy_g + 22)], fill=(*GOLD, 255), width=7)

    # (512..1024, 512..768): German Yellow Highway Sign (B 83 / B 251 / Niestetal)
    ad.rectangle([512, 512, 1024, 768], fill=(*YEL, 255))
    ad.rectangle([522, 522, 1014, 758], outline=(*DARK, 255), width=8)
    ad.rounded_rectangle([542, 542, 636, 600], radius=8, fill=(*YEL, 255), outline=(*DARK, 255), width=6)
    ad.text((589, 571), "83", fill=(*DARK, 255), font=_font(32, True), anchor="mm")
    ad.text((820, 571), "Hofgeismar · Altstadt", fill=(*DARK, 255), font=_font(24, True), anchor="mm")
    ad.text((768, 642), "Kassel  ·  Bad Karlshafen", fill=(*DARK, 255), font=_font(24, True), anchor="mm")
    ad.text((768, 704), "Maerchenland Reinhardswald", fill=(*DARK, 255), font=_font(21, True), anchor="mm")

    # (0..256, 768..1024): German Bus Stop H Emblem
    ad.rectangle([0, 768, 256, 1024], fill=(*YEL, 255))
    ad.ellipse([20, 788, 236, 1004], fill=(*YEL, 255), outline=(*GREEN, 255), width=22)
    ad.text((128, 896), "H", fill=(*GREEN, 255), font=_font(128, True), anchor="mm")

    # (256..768, 768..896): Wolfhagen Market Cafe / Konditorei
    ad.rectangle([256, 768, 768, 896], fill=(54, 34, 24, 255))
    ad.rectangle([262, 774, 762, 890], outline=(*GOLD, 255), width=4)
    ad.text((512, 814), "CAFE AM MARKT · WOLFHAGEN", fill=(*GOLD, 255), font=_serif_font(22), anchor="mm")
    ad.text((512, 860), "KONDITOREI  ·  EISCAFE  ·  FACHWERKHAUS", fill=(*WHITE, 255), font=_font(14, True), anchor="mm")

    # (256..768, 896..1024): Hofgeismar Ratskeller / Gasthof
    ad.rectangle([256, 896, 768, 1024], fill=(42, 32, 26, 255))
    ad.rectangle([262, 902, 762, 1018], outline=(*GOLD, 255), width=4)
    ad.text((512, 942), "RATSKELLER HOFGEISMAR", fill=(*GOLD, 255), font=_serif_font(23), anchor="mm")
    ad.text((512, 988), "GASTHOF  ·  MARKTPLATZ  ·  ANNO 1595", fill=(*WHITE, 255), font=_font(14, True), anchor="mm")

    # (768..1024, 768..1024): Burgundy-and-Cream Striped Market Cafe Awning
    for i in range(8):
        x0_s = 768 + i * 32
        ad.rectangle([x0_s, 768, x0_s + 32, 1024], fill=(156, 30, 32, 255) if i % 2 == 0 else (246, 240, 228, 255))

    atlas.save(os.path.join(TEX_DIR, "w21_signage_atlas.png"), optimize=True)
    print(f"[W21-TEX] Generated all Wave 21 baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
