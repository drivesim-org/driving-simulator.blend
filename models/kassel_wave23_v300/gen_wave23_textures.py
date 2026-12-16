#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture & 1024x1024 Heritage Atlas generator for Wave 23:
  1. Edertalsperre 1914 Masonry Gravity Dam & Kraftwerk Hemfurth
  2. Schloss Waldeck & Historic Cliffside Town above Lake Edersee
  3. Bad Wildungen Baroque Schloss Friedrichstein & Alt-Wildungen

Strictly baseline JPEG (progressive=False -> 0 SOF2) & compact RGBA PNG (0 WebP).
Strictly English/German strings and comments (ZERO Cyrillic).
"""

import os
import math
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"

W23_ATLAS_UVS = {
    "edertalsperre_plaque": (0.002, 0.877, 0.498, 0.998),  # PIL (0..512, 0..128) 4:1
    "kraftwerk_hemfurth":   (0.002, 0.752, 0.498, 0.873),  # PIL (0..512, 128..256) 4:1
    "schloss_waldeck":      (0.502, 0.877, 0.998, 0.998),  # PIL (512..1024, 0..128) 4:1
    "waldecker_bergbahn":   (0.502, 0.752, 0.998, 0.873),  # PIL (512..1024, 128..256) 4:1
    "schloss_friedrich":    (0.002, 0.627, 0.498, 0.748),  # PIL (0..512, 256..384) 4:1
    "alt_wildungen_cafe":   (0.002, 0.502, 0.498, 0.623),  # PIL (0..512, 384..512) 4:1
    "prussian_crest_1914":  (0.502, 0.502, 0.748, 0.748),  # PIL (512..768, 256..512) 1:1
    "clock_gold":           (0.752, 0.502, 0.998, 0.748),  # PIL (768..1024, 256..512) 1:1
    "edersee_info_sign":    (0.002, 0.252, 0.498, 0.498),  # PIL (0..512, 512..768) 2:1
    "waldeck_crest":        (0.502, 0.252, 0.748, 0.498),  # PIL (512..768, 512..768) 1:1
    "clock_white":          (0.752, 0.252, 0.998, 0.498),  # PIL (768..1024, 512..768) 1:1
    "striped_awning":       (0.752, 0.002, 0.998, 0.248),  # PIL (768..1024, 768..1024) 1:1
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


def _make_quarry_stone(S, n1, n2, palette_fn, mortar_rgb, rows, cols, seed, diff_path, nor_path, streak=False):
    from PIL import Image
    rng = np.random.RandomState(seed)
    rs = np.zeros((S, S, 3), dtype=np.float32)
    hmap = np.full((S, S), 0.78, dtype=np.float32)
    cw = S // cols
    for row in range(rows):
        y0 = int(row * S / rows); y1 = int((row + 1) * S / rows)
        off = (row % 2) * (cw // 2)
        for col in range(cols):
            x0 = (col * cw + off) % S
            c = palette_fn(rng)
            for xx in range(cw):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                rs[y0:y1, xi, :] = mortar_rgb if jnt else c
                hmap[y0:y1, xi] = 0.20 if jnt else 0.80
        rs[y0:min(S, y0 + 3), :, :] = mortar_rgb
        hmap[y0:min(S, y0 + 3), :] = 0.20
    rs += (n1[:, :, None] - 0.5) * 20.0
    if streak:
        # Authentic vertical weathered limestone/calcium water streaks on 1914 Edertalsperre face!
        v_str = _tileable_noise(S, seed=seed + 99, octaves=(8, 16))
        v_col = v_str[0:1, :]
        rs = rs * (0.86 + 0.24 * v_col[:, :, None]) + (v_col[:, :, None] > 0.68) * 18.0
    _save_baseline_jpg(Image.fromarray(np.clip(rs, 0, 255).astype(np.uint8)), diff_path, 80)
    _save_baseline_jpg(_height_to_normal(hmap + n2 * 0.16, 2.8), nor_path, 74)


def _make_fachwerk_pair(S, n1, n2, beam_rgb, plaster_rgb, diff_path, nor_path):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (S, S), plaster_rgb)
    dr = ImageDraw.Draw(im)
    hmap = np.full((S, S), 0.34, dtype=np.float32)
    for hy in range(0, S, 128):
        dr.rectangle([0, hy, S, hy + 18], fill=beam_rgb)
        hmap[hy:min(S, hy + 18), :] = 0.86
    for vx in range(0, S, 128):
        dr.rectangle([vx, 0, vx + 16, S], fill=beam_rgb)
        hmap[:, vx:min(S, vx + 16)] = 0.86
        dr.rectangle([vx + 60, 0, vx + 70, S], fill=beam_rgb)
        hmap[:, vx + 60:min(S, vx + 70)] = 0.80
    for row in range(4):
        y0, y1 = row * 128 + 14, (row + 1) * 128 - 10
        for col in range(4):
            x0, x1 = col * 128 + 12, (col + 1) * 128 - 4
            dr.line([(x0, y1), (x0 + 50, y0)], fill=beam_rgb, width=10)
            dr.line([(x1, y1), (x1 - 50, y0)], fill=beam_rgb, width=10)
    arr = np.asarray(im, dtype=np.float32) + (n1[:, :, None] - 0.5) * 16.0
    _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), diff_path, 80)
    _save_baseline_jpg(_height_to_normal(hmap + n2 * 0.14, 2.7), nor_path, 74)


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    S = 512
    n1 = _tileable_noise(S, seed=2301)
    n2 = _tileable_noise(S, seed=2302, octaves=(16, 32, 64))
    y_t, x_t = np.arange(S)[:, None], np.arange(S)[None, :]

    # 1. 1914 Edertalsperre Greywacke Quarry-Stone Masonry w/ Subtle Vertical Water Streaking (05_wiki_waldeck_2!)
    def _dam_blk(r):
        s = r.uniform(0.82, 1.14)
        base = (128, 122, 112) if r.rand() < 0.6 else (106, 104, 100)
        return (base[0] * s, base[1] * s, base[2] * s)

    _make_quarry_stone(
        S, n1, n2, _dam_blk, (84, 82, 78), 20, 10, 2303,
        os.path.join(TEX_DIR, "w23_dam_greywacke.jpg"),
        os.path.join(TEX_DIR, "w23_dam_greywacke_nor.jpg"),
        streak=True,
    )

    # 2. Medieval Basalt & Sandstone Castle Bastion Masonry (Schloss Waldeck cliff walls!)
    def _castle_blk(r):
        s = r.uniform(0.84, 1.12)
        base = (154, 140, 118) if r.rand() < 0.55 else (118, 114, 108)
        return (base[0] * s, base[1] * s, base[2] * s)

    _make_quarry_stone(
        S, n1, n2, _castle_blk, (96, 92, 86), 16, 8, 2304,
        os.path.join(TEX_DIR, "w23_castle_stone.jpg"),
        os.path.join(TEX_DIR, "w23_castle_stone_nor.jpg"),
        streak=False,
    )

    # 3. Authentic Hessian Dark-Timber Fachwerk (Waldeck & Alt-Wildungen hillside villages)
    _make_fachwerk_pair(
        S, n1, n2, (36, 28, 22), (238, 232, 220),
        os.path.join(TEX_DIR, "w23_fachwerk.jpg"),
        os.path.join(TEX_DIR, "w23_fachwerk_nor.jpg"),
    )

    # 4. Baroque Golden-Yellow Palace Plaster (Schloss Friedrichstein, 06_wiki_friedrichstein_2!) + Cream + Ochre
    stucco_n = _height_to_normal(n1 * 0.5 + n2 * 0.5, 1.5)
    _save_baseline_jpg(stucco_n, os.path.join(TEX_DIR, "w23_stucco_nor.jpg"), 74)
    for fn, rgb in [
        ("w23_baroque_gold.jpg", (236, 198, 108)),  # Vibrant golden-yellow Schloss Friedrichstein!
        ("w23_waldeck_ochre.jpg",(216, 194, 152)),  # Warm castle stucco
        ("w23_cream.jpg",        (238, 232, 218)),
        ("w23_terra_brick.jpg",  (174, 92, 66)),    # Baroque chimneys & warm roofs
    ]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = rgb[c] + (n1 - 0.5) * 16.0 + (n2 - 0.5) * 8.0
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, fn), 80)

    # 5. Roof Tiles (Historic Waldeck Dark Blue-Grey Slate & Hessian Red Clay)
    wave_x = 0.5 + 0.5 * np.sin(2.0 * math.pi * x_t / 18.0)
    step_y = ((y_t % 24) / 24.0)
    rf_h = wave_x * 0.45 + step_y * 0.55
    _save_baseline_jpg(_height_to_normal(rf_h + n2 * 0.14, 2.8), os.path.join(TEX_DIR, "w23_roof_nor.jpg"), 74)
    for fn, base in [("w23_roof_slate.jpg", (62, 68, 78)), ("w23_roof_clay.jpg", (174, 70, 44))]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = base[c] * (0.82 + 0.30 * rf_h) + (n1 - 0.5) * 18.0
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, fn), 80)

    # 6. Copper, Cobblestone & Foaming White Waterfall Chute Texture
    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 66 + n1 * 38; cop[:, :, 1] = 148 + n1 * 36; cop[:, :, 2] = 126 + n2 * 28
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w23_copper.jpg"), 78)

    foam = np.zeros((S, S, 3), dtype=np.float32)
    v_str = _tileable_noise(S, seed=2399, octaves=(8, 24))
    w_mix = np.clip(0.55 + 0.55 * v_str[0:1, :] + 0.25 * (n2 - 0.5), 0.0, 1.0)
    foam[:, :, 0] = 145 + 108 * w_mix
    foam[:, :, 1] = 198 + 56 * w_mix
    foam[:, :, 2] = 216 + 38 * w_mix
    _save_baseline_jpg(Image.fromarray(np.clip(foam, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w23_waterfall_foam.jpg"), 80)

    cob = np.zeros((S, S, 3), dtype=np.float32)
    for row in range(32):
        y0 = row * 16; off = (row % 2) * 12
        for col in range(22):
            x0 = (col * 24 + off) % S
            v = 116 + ((row * 13 + col * 19) % 30)
            for xx in range(24):
                xi = (x0 + xx) % S
                cob[y0:y0 + 16, xi, :] = (78, 76, 72) if xx < 2 else (v, v - 2, v - 6)
        cob[y0:y0 + 2, :, :] = (76, 74, 70)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w23_cobble.jpg"), 78)

    for src, dst in [
        (os.path.join(PH_CACHE, "concrete_floor_worn_001_diff_1k.jpg"), "w23_concrete.jpg"),
        (os.path.join(PH_CACHE, "concrete_floor_worn_001_nor_gl_1k.jpg"), "w23_concrete_nor.jpg"),
    ]:
        if os.path.exists(src):
            _save_baseline_jpg(Image.open(src).convert("RGB").resize((512, 512), Image.LANCZOS), os.path.join(TEX_DIR, dst), 76)
        else:
            _save_baseline_jpg(Image.new("RGB", (256, 256), (154, 152, 146)), os.path.join(TEX_DIR, dst), 76)

    # 7. Crisp 1024x1024 Heritage Plaque, Prussian Relief & Clock Atlas (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (28, 32, 38, 255))
    ad = ImageDraw.Draw(atlas)
    WHITE = (248, 250, 252)
    DARK = (24, 28, 34)
    NAVY = (18, 44, 86)
    STONE = (68, 62, 54)
    GOLD = (232, 192, 64)
    SAND = (204, 182, 138)
    BURG = (108, 26, 28)

    # (0..512, 0..128): EDERTALSPERRE ANNO 1914
    ad.rectangle([0, 0, 512, 128], fill=(*STONE, 255))
    ad.rectangle([6, 6, 506, 122], outline=(*GOLD, 255), width=4)
    ad.text((256, 46), "EDERTALSPERRE · 1914", fill=(*WHITE, 255), font=_serif_font(29), anchor="mm")
    ad.text((256, 92), "SPERRMAUER EDERSEE  ·  400 M × 47 M", fill=(*GOLD, 255), font=_font(15, True), anchor="mm")

    # (0..512, 128..256): KRAFTWERK HEMFURTH
    ad.rectangle([0, 128, 512, 256], fill=(*NAVY, 255))
    ad.rectangle([6, 134, 506, 250], outline=(*GOLD, 255), width=4)
    ad.text((256, 174), "KRAFTWERK HEMFURTH", fill=(*WHITE, 255), font=_serif_font(27), anchor="mm")
    ad.text((256, 220), "WASSERKRAFTWERK EDERTALSPERRE", fill=(*GOLD, 255), font=_font(15, True), anchor="mm")

    # (512..1024, 0..128): SCHLOSS WALDECK ANNO 1120
    ad.rectangle([512, 0, 1024, 128], fill=(*BURG, 255))
    ad.rectangle([518, 6, 1018, 122], outline=(*GOLD, 255), width=4)
    ad.text((768, 46), "SCHLOSS WALDECK", fill=(*WHITE, 255), font=_serif_font(30), anchor="mm")
    ad.text((768, 92), "ANNO 1120  ·  HOCH UEBER DEM EDERSEE", fill=(*GOLD, 255), font=_font(15, True), anchor="mm")

    # (512..1024, 128..256): WALDECKER BERGBAHN
    ad.rectangle([512, 128, 1024, 256], fill=(22, 92, 54, 255))
    ad.rectangle([518, 134, 1018, 250], outline=(*WHITE, 255), width=4)
    ad.text((768, 174), "WALDECKER BERGBAHN", fill=(*WHITE, 255), font=_font(28, True), anchor="mm")
    ad.text((768, 220), "BERGSTATION  ·  SCHLOSS WALDECK", fill=(*GOLD, 255), font=_font(15, True), anchor="mm")

    # (0..512, 256..384): SCHLOSS FRIEDRICHSTEIN
    ad.rectangle([0, 256, 512, 384], fill=(*NAVY, 255))
    ad.rectangle([6, 262, 506, 378], outline=(*GOLD, 255), width=4)
    ad.text((256, 302), "SCHLOSS FRIEDRICHSTEIN", fill=(*GOLD, 255), font=_serif_font(25), anchor="mm")
    ad.text((256, 348), "BAROCKSCHLOSS  ·  BAD WILDUNGEN", fill=(*WHITE, 255), font=_font(15, True), anchor="mm")

    # (0..512, 384..512): ALT-WILDUNGEN SCHLOSSCAFE
    ad.rectangle([0, 384, 512, 512], fill=(54, 34, 24, 255))
    ad.rectangle([6, 390, 506, 506], outline=(*GOLD, 255), width=4)
    ad.text((256, 430), "SCHLOSSCAFE ALT-WILDUNGEN", fill=(*GOLD, 255), font=_serif_font(21), anchor="mm")
    ad.text((256, 476), "HISTORISCHE ALTSTADT  ·  SCHLOSSSTRASSE", fill=(*WHITE, 255), font=_font(14, True), anchor="mm")

    # (512..768, 256..512): Carved Sandstone 1914 Relief Tablet on Edertalsperre Gatehouse Towers!
    ad.rectangle([512, 256, 768, 512], fill=(*SAND, 255))
    ad.rectangle([524, 268, 756, 500], outline=(112, 98, 74, 255), width=8)
    ad.text((640, 318), "ANNO", fill=(82, 70, 52, 255), font=_serif_font(28), anchor="mm")
    ad.text((640, 376), "1914", fill=(72, 60, 44, 255), font=_serif_font(54), anchor="mm")
    ad.text((640, 446), "EDERTALSPERRE", fill=(82, 70, 52, 255), font=_serif_font(19), anchor="mm")

    # (768..1024, 256..512): Gold-on-Black Clock
    ad.rectangle([768, 256, 1024, 512], fill=(28, 30, 34, 255))
    ad.ellipse([782, 270, 1010, 498], fill=(22, 24, 28, 255), outline=(*GOLD, 255), width=10)
    cx_g, cy_g = 896, 384
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        ad.line([(cx_g + math.cos(ang) * 82, cy_g + math.sin(ang) * 82),
                 (cx_g + math.cos(ang) * 102, cy_g + math.sin(ang) * 102)], fill=(*GOLD, 255), width=6)
    ad.line([(cx_g, cy_g), (cx_g, cy_g - 74)], fill=(*GOLD, 255), width=8)
    ad.line([(cx_g, cy_g), (cx_g + 56, cy_g + 22)], fill=(*GOLD, 255), width=7)

    # (0..512, 512..768): Edersee Promenade Info Board
    ad.rectangle([0, 512, 512, 768], fill=(*NAVY, 255))
    ad.rectangle([10, 522, 502, 758], outline=(*GOLD, 255), width=6)
    ad.text((256, 566), "NATURPARK KELLERWALD-EDERSEE", fill=(*GOLD, 255), font=_font(20, True), anchor="mm")
    ad.text((256, 622), "EDERTALSPERRE  ·  SPERRMAUER", fill=(*WHITE, 255), font=_serif_font(23), anchor="mm")
    ad.text((256, 678), "Stauvolumen 199 Mio. m3  ·  Bauzeit 1908-1914", fill=(214, 228, 244, 255), font=_font(16, False), anchor="mm")
    ad.text((256, 722), "Schloss Waldeck  ·  Hemfurth  ·  Nationalpark", fill=(*GOLD, 255), font=_font(15, True), anchor="mm")

    # (512..768, 512..768): Waldeck 8-Pointed Star Heritage Crest
    ad.rectangle([512, 512, 768, 768], fill=(238, 198, 42, 255))
    ad.rectangle([522, 522, 758, 758], outline=(*DARK, 255), width=8)
    for k in range(8):
        a0 = math.radians(k * 45)
        a1 = math.radians(k * 45 + 22.5)
        a2 = math.radians(k * 45 - 22.5)
        ad.polygon([(640 + math.cos(a0) * 86, 640 + math.sin(a0) * 86),
                    (640 + math.cos(a1) * 32, 640 + math.sin(a1) * 32),
                    (640, 640),
                    (640 + math.cos(a2) * 32, 640 + math.sin(a2) * 32)], fill=(*DARK, 255))

    # (768..1024, 512..768): White-Dial Clock
    ad.rectangle([768, 512, 1024, 768], fill=(38, 40, 44, 255))
    ad.ellipse([782, 526, 1010, 754], fill=(244, 244, 240, 255), outline=(*DARK, 255), width=10)
    cx_w, cy_w = 896, 640
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        ad.line([(cx_w + math.cos(ang) * 82, cy_w + math.sin(ang) * 82),
                 (cx_w + math.cos(ang) * 102, cy_w + math.sin(ang) * 102)], fill=(*DARK, 255), width=6)
    ad.line([(cx_w, cy_w), (cx_w, cy_w - 72)], fill=(*DARK, 255), width=8)
    ad.line([(cx_w, cy_w), (cx_w + 54, cy_w + 26)], fill=(*DARK, 255), width=7)

    # (768..1024, 768..1024): Striped Awning
    for i in range(8):
        x0_s = 768 + i * 32
        ad.rectangle([x0_s, 768, x0_s + 32, 1024], fill=(156, 30, 32, 255) if i % 2 == 0 else (246, 240, 228, 255))

    atlas.save(os.path.join(TEX_DIR, "w23_signage_atlas.png"), optimize=True)
    print(f"[W23-TEX] Generated all Wave 23 baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
