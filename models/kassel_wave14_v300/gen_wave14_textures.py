#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture & 1024x1024 Civic/Church/Storefront Signage Atlas
generator for Wave 14:
  1. Kassel-Waldau Historic Village (Ev. Kirche Waldau, Fachwerk core, Rathaus Waldau)
  2. Lohfelden Town Center (Rathaus Lohfelden, Buergerhaus, Ev. Kirche Crumbach, Hauptstr.)
  3. Kassel-Harleshausen (Ev. Erloeserkirche, Fachwerk village core, Harleshaeuser Str.)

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

W14_ATLAS_UVS = {
    "rathaus_lohfelden":  (0.002, 0.877, 0.498, 0.998),  # PIL (0..512, 0..128) 4:1
    "rathaus_waldau":     (0.002, 0.752, 0.498, 0.873),  # PIL (0..512, 128..256) 4:1
    "waldau_gewerbe":     (0.502, 0.752, 0.998, 0.998),  # PIL (512..1024, 0..256) 2:1
    "rewe_markt":         (0.002, 0.627, 0.498, 0.748),  # PIL (0..512, 256..384) 4:1
    "sparkasse_apo":      (0.002, 0.502, 0.498, 0.623),  # PIL (0..512, 384..512) 4:1
    "kvg_dfi_w14":        (0.502, 0.502, 0.998, 0.748),  # PIL (512..1024, 256..512) 2:1
    "clock_waldau":       (0.002, 0.252, 0.248, 0.498),  # PIL (0..256, 512..768) 1:1
    "clock_harleshausen": (0.252, 0.252, 0.498, 0.498),  # PIL (256..512, 512..768) 1:1
    "rose_window":        (0.502, 0.252, 0.748, 0.498),  # PIL (512..768, 512..768) 1:1
    "bus_stop_h":         (0.752, 0.252, 0.998, 0.498),  # PIL (768..1024, 512..768) 1:1
    "harles_cafe":        (0.002, 0.127, 0.498, 0.248),  # PIL (0..512, 768..896) 4:1
    "buergerhaus_sign":   (0.002, 0.002, 0.498, 0.123),  # PIL (0..512, 896..1024) 4:1
    "striped_awning":     (0.502, 0.002, 0.998, 0.248),  # PIL (512..1024, 768..1024) 2:1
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
    n1 = _tileable_noise(S, seed=1401)
    n2 = _tileable_noise(S, seed=1402, octaves=(16, 32, 64))
    y_t, x_t = np.arange(S)[:, None], np.arange(S)[None, :]

    # 1. Authentic Hessian Black-Timber-on-White Fachwerk Texture + Normal (04_wiki_waldau_1.jpg!)
    fw_im = Image.new("RGB", (S, S), (236, 232, 224))
    fwd = ImageDraw.Draw(fw_im)
    fw_h = np.full((S, S), 0.35, dtype=np.float32)
    TIMB = (36, 30, 26)
    # Horizontal timber beams (floor sill/plate every 128 px) + vertical posts every 128 px + diagonal Hessian X-braces!
    for hy in range(0, S, 128):
        fwd.rectangle([0, hy, S, hy + 16], fill=TIMB)
        fw_h[hy:min(S, hy + 16), :] = 0.85
    for vx in range(0, S, 128):
        fwd.rectangle([vx, 0, vx + 16, S], fill=TIMB)
        fw_h[:, vx:min(S, vx + 16)] = 0.85
    # Diagonal timber corner braces (Streben) in alternating bays!
    for row in range(4):
        for col in range(4):
            bx0, by0 = col * 128 + 8, row * 128 + 8
            if (row + col) % 2 == 0:
                fwd.line([(bx0, by0 + 116), (bx0 + 116, by0)], fill=TIMB, width=12)
            else:
                fwd.line([(bx0, by0), (bx0 + 116, by0 + 116)], fill=TIMB, width=12)
    arr_fw = np.array(fw_im, dtype=np.float32)
    arr_fw += (n1[:, :, None] - 0.5) * 16 + (n2[:, :, None] - 0.5) * 8
    _save_baseline_jpg(Image.fromarray(np.clip(arr_fw, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w14_fachwerk.jpg"), 84)
    _save_baseline_jpg(_height_to_normal(fw_h + n2 * 0.10, 2.4), os.path.join(TEX_DIR, "w14_fachwerk_nor.jpg"), 76)

    # 2. Rugged Dark Brown-Ochre Quarry Stone Masonry (Ev. Kirche Waldau Wehrturm, 04_wiki_waldau_1.jpg!)
    qs = np.zeros((S, S, 3), dtype=np.float32)
    qs_h = np.full((S, S), 0.78, dtype=np.float32)
    rng_s = np.random.RandomState(1410)
    for row in range(20):
        y0 = int(row * S / 20); y1 = int((row + 1) * S / 20)
        off = (row % 2) * 28
        for col in range(9):
            x0 = (col * 58 + off) % S
            tint = rng_s.uniform(0.76, 1.18)
            warm = rng_s.uniform(-10, 14)
            for xx in range(58):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                qs[y0:y1, xi, 0] = (144 + warm if not jnt else 98) * tint
                qs[y0:y1, xi, 1] = (128 + warm * 0.6 if not jnt else 92) * tint
                qs[y0:y1, xi, 2] = (106 if not jnt else 82) * tint
                qs_h[y0:y1, xi] = 0.80 if not jnt else 0.16
        qs[y0:min(S, y0 + 3), :, :] = (94, 88, 78)
        qs_h[y0:min(S, y0 + 3), :] = 0.16
    qs[:, :, 0] += (n1 - 0.5) * 28; qs[:, :, 1] += (n1 - 0.5) * 24; qs[:, :, 2] += (n1 - 0.5) * 20
    _save_baseline_jpg(Image.fromarray(np.clip(qs, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w14_quarry_stone.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(qs_h + n2 * 0.16, 3.0), os.path.join(TEX_DIR, "w14_quarry_stone_nor.jpg"), 76)

    # 3. Grey Sandstone Quoin Ashlar (Erloeserkirche Eckquaderung & Rathaus plinths)
    sq = np.zeros((S, S, 3), dtype=np.float32)
    sq_h = np.full((S, S), 0.78, dtype=np.float32)
    for row in range(16):
        y0, y1 = row * 32, (row + 1) * 32
        off = (row % 2) * 32
        for col in range(8):
            x0 = (col * 64 + off) % S
            tint = 0.90 + ((row * 5 + col * 11) % 9) * 0.022
            for xx in range(64):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                sq[y0:y1, xi, 0] = (152 if not jnt else 98) * tint
                sq[y0:y1, xi, 1] = (148 if not jnt else 95) * tint
                sq[y0:y1, xi, 2] = (138 if not jnt else 88) * tint
                sq_h[y0:y1, xi] = 0.80 if not jnt else 0.20
        sq[y0:y0 + 3, :, :] = (96, 93, 86)
        sq_h[y0:y0 + 3, :] = 0.20
    sq += (n1[:, :, None] - 0.5) * 20
    _save_baseline_jpg(Image.fromarray(np.clip(sq, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w14_sandstone.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(sq_h + n2 * 0.12, 2.6), os.path.join(TEX_DIR, "w14_sandstone_nor.jpg"), 76)

    # 4. Hessian Village & Civic Stucco Palette + Clay & Slate Roof Tiles + Brick + Copper + Cobble
    for name, rgb in [
        ("w14_cream.jpg", (238, 232, 220)),
        ("w14_ochre.jpg", (226, 198, 146)),
        ("w14_terra.jpg", (212, 168, 138)),
        ("w14_sage.jpg",  (204, 214, 198)),
    ]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            arr[:, :, ch] = rgb[ch] + (n1 - 0.5) * 16 + (n2 - 0.5) * 10
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)
    _save_baseline_jpg(_height_to_normal(n2, 1.4), os.path.join(TEX_DIR, "w14_stucco_nor.jpg"), 76)

    row_i = y_t // 24
    col_off = (row_i % 2) * 12
    tile_h = ((y_t % 24) / 24.0) * 0.72 + np.sin(((x_t + col_off) % 24) / 24.0 * math.pi) * 0.28
    _save_baseline_jpg(_height_to_normal(tile_h, 3.2), os.path.join(TEX_DIR, "w14_roof_nor.jpg"), 76)
    for name, rgb in [("w14_roof_clay.jpg", (162, 68, 42)), ("w14_roof_slate.jpg", (50, 56, 64))]:
        rf = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            rf[:, :, ch] = rgb[ch] * (0.82 + tile_h * 0.28) + (n1 - 0.5) * 16
        _save_baseline_jpg(Image.fromarray(np.clip(rf, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)

    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 74 + (n1 - 0.5) * 30; cop[:, :, 1] = 148 + (n1 - 0.5) * 32; cop[:, :, 2] = 122 + (n1 - 0.5) * 26
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w14_copper.jpg"), 80)

    cob = np.zeros((S, S, 3), dtype=np.float32)
    ry = (y_t // 16) % 2
    seam = ((x_t + ry * 8) % 16 < 2) | (y_t % 16 < 2)
    for ch, bv in enumerate((126, 122, 116)):
        cob[:, :, ch] = np.where(seam, bv * 0.56, bv + (n1 - 0.5) * 30 + (n2 - 0.5) * 16)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w14_cobble.jpg"), 80)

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

    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "w14_concrete.jpg", 512, (0.93, 0.93, 0.91), 80)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "w14_concrete_nor.jpg", 512, (1, 1, 1), 76)
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "w14_grass.jpg", 512, (0.72, 0.88, 0.52), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "w14_bark.jpg", 512, (1, 1, 1), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w14_leaf_deep.png", 256, (0.48, 0.78, 0.36))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w14_leaf_sun.png", 256, (0.84, 0.90, 0.42))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w14_pine.png", 256, (0.26, 0.54, 0.25))

    # 6. 1024x1024 CIVIC, CHURCH CLOCKS, ROSE WINDOW & STOREFRONT ATLAS (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 244, 246, 255))
    ad = ImageDraw.Draw(atlas)

    WHITE = (248, 250, 252)
    DARK = (26, 32, 40)
    NAVY = (20, 44, 86)
    RED = (196, 28, 34)
    GOLD = (232, 192, 64)
    YEL = (246, 204, 22)
    GREEN = (24, 124, 62)

    # (0..512, 0..128): RATHAUS LOHFELDEN civic sign (4:1)
    ad.rectangle([0, 0, 512, 128], fill=(*NAVY, 255))
    ad.rectangle([6, 6, 506, 122], outline=(*GOLD, 255), width=4)
    ad.text((256, 46), "RATHAUS LOHFELDEN", fill=(*WHITE, 255), font=_serif_font(30), anchor="mm")
    ad.text((256, 92), "GEMEINDE LOHFELDEN  ·  LANGE STRASSE", fill=(*GOLD, 255), font=_font(16, True), anchor="mm")

    # (0..512, 128..256): RATHAUS WALDAU historic village sign (4:1)
    ad.rectangle([0, 128, 512, 256], fill=(54, 38, 30, 255))
    ad.rectangle([6, 134, 506, 250], outline=(*GOLD, 255), width=4)
    ad.text((256, 174), "RATHAUS WALDAU", fill=(*GOLD, 255), font=_serif_font(30), anchor="mm")
    ad.text((256, 220), "HISTORISCHER ORTSKERN  ·  SEIT 1293", fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (512..1024, 0..256): KASSEL-WALDAU GEWERBEGEBIET German Yellow/Blue Gateway Sign (2:1)
    ad.rectangle([512, 0, 1024, 256], fill=(*YEL, 255))
    ad.rectangle([522, 10, 1014, 246], outline=(*DARK, 255), width=8)
    ad.text((768, 68), "Kassel-Waldau", fill=(*DARK, 255), font=_font(44, True), anchor="mm")
    ad.text((768, 130), "Stadtteil Waldau  ·  Ortskern", fill=(*DARK, 255), font=_font(24, True), anchor="mm")
    ad.rectangle([552, 166, 984, 226], fill=(22, 86, 164, 255))
    ad.text((768, 196), "GEWERBEGEBIET WALDAU -> A 49 / A 7", fill=(*WHITE, 255), font=_font(19, True), anchor="mm")

    # (0..512, 256..384): REWE MARKT storefront (4:1)
    ad.rectangle([0, 256, 512, 384], fill=(*RED, 255))
    ad.text((256, 304), "REWE  MARKT", fill=(*WHITE, 255), font=_font(38, True), anchor="mm")
    ad.text((256, 352), "BAECKEREI  ·  FRISCHEMARKT  ·  LOHFELDEN", fill=(*YEL, 255), font=_font(16, True), anchor="mm")

    # (0..512, 384..512): SPARKASSE & APOTHEKE storefront (4:1)
    ad.rectangle([0, 384, 512, 512], fill=(238, 240, 244, 255))
    ad.rectangle([0, 384, 256, 512], fill=(214, 22, 28, 255))
    ad.text((128, 448), "Sparkasse", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")
    ad.text((384, 448), "APOTHEKE", fill=(*RED, 255), font=_font(32, True), anchor="mm")

    # (512..1024, 256..512): KVG Bus LED DFI Board (2:1)
    ad.rectangle([512, 256, 1024, 512], fill=(14, 22, 36, 255))
    ad.rectangle([520, 264, 1016, 504], outline=(62, 118, 186, 255), width=5)
    ad.text((768, 294), "KVG KASSEL · BUS", fill=(116, 198, 255, 255), font=_font(22, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("37", "Kassel Innenstadt", "3 min"),
        ("37", "Lohfelden Mitte",   "7 min"),
        ("10", "Harleshausen",      "5 min"),
        ("17", "Waldau / Messe",    "9 min"),
    ]):
        yy = 342 + idx_r * 38
        ad.text((558, yy), ln, fill=(255, 194, 42, 255), font=_font(22, True), anchor="mm")
        ad.text((752, yy), dest, fill=(255, 214, 72, 255), font=_font(20, False), anchor="mm")
        ad.text((968, yy), mins, fill=(110, 240, 148, 255), font=_font(20, True), anchor="mm")

    # (0..256, 512..768): Ev. Kirche Waldau Gold-on-Navy Round Tower Clock (04_wiki_waldau_1.jpg!)
    ad.rectangle([0, 512, 256, 768], fill=(124, 114, 98, 255))
    ad.ellipse([16, 528, 240, 752], fill=(22, 36, 62, 255), outline=(*GOLD, 255), width=10)
    for kh in range(12):
        a = math.radians(kh * 30.0 - 90.0)
        x_a, y_a = 128 + math.cos(a) * 86, 640 + math.sin(a) * 86
        x_b, y_b = 128 + math.cos(a) * 102, 640 + math.sin(a) * 102
        ad.line([(x_a, y_a), (x_b, y_b)], fill=(*GOLD, 255), width=6)
    ad.line([(128, 640), (128, 574)], fill=(*GOLD, 255), width=8)
    ad.line([(128, 640), (186, 658)], fill=(*GOLD, 255), width=6)

    # (256..512, 512..768): Erloeserkirche Harleshausen Crisp White Roman-Numeral Spire Clock (06_wiki_harleshausen_1.jpg!)
    ad.rectangle([256, 512, 512, 768], fill=(50, 56, 64, 255))
    ad.ellipse([272, 528, 496, 752], fill=(246, 248, 250, 255), outline=(*DARK, 255), width=10)
    for kh in range(12):
        a = math.radians(kh * 30.0 - 90.0)
        x_a, y_a = 384 + math.cos(a) * 84, 640 + math.sin(a) * 84
        x_b, y_b = 384 + math.cos(a) * 102, 640 + math.sin(a) * 102
        ad.line([(x_a, y_a), (x_b, y_b)], fill=(*DARK, 255), width=6)
    ad.line([(384, 640), (384, 570)], fill=(*DARK, 255), width=8)
    ad.line([(384, 640), (442, 622)], fill=(*DARK, 255), width=6)

    # (512..768, 512..768): Erloeserkirche Sandstone & Stained-Glass Circular Rose Window (06_wiki_harleshausen_1.jpg!)
    ad.rectangle([512, 512, 768, 768], fill=(236, 232, 224, 255))
    ad.ellipse([524, 524, 756, 756], fill=(38, 62, 108, 255), outline=(136, 132, 122, 255), width=14)
    for ks in range(12):
        a = math.radians(ks * 30.0)
        ad.line([(640, 640), (640 + math.cos(a) * 108, 640 + math.sin(a) * 108)], fill=(156, 152, 142, 255), width=6)
    ad.ellipse([604, 604, 676, 676], fill=(178, 54, 48, 255), outline=(156, 152, 142, 255), width=6)

    # (768..1024, 512..768): German Haltestelle H Sign
    ad.rectangle([768, 512, 1024, 768], fill=(*YEL, 255))
    ad.ellipse([790, 534, 1002, 746], fill=(*YEL, 255), outline=(*GREEN, 255), width=22)
    ad.text((896, 640), "H", fill=(*GREEN, 255), font=_font(132, True), anchor="mm")

    # (0..512, 768..896): HARLESHAUSEN BAECKEREI & CAFE storefront (4:1)
    ad.rectangle([0, 768, 512, 896], fill=(56, 40, 32, 255))
    ad.text((256, 816), "HARLESHAUSEN BAECKEREI", fill=(*GOLD, 255), font=_font(28, True), anchor="mm")
    ad.text((256, 860), "CAFE  ·  APOTHEKE  ·  WOLFHAGER STRASSE", fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (0..512, 896..1024): BUERGERHAUS LOHFELDEN civic sign (4:1)
    ad.rectangle([0, 896, 512, 1024], fill=(42, 54, 72, 255))
    ad.rectangle([6, 902, 506, 1018], outline=(*WHITE, 255), width=4)
    ad.text((256, 944), "BUERGERHAUS LOHFELDEN", fill=(*WHITE, 255), font=_font(28, True), anchor="mm")
    ad.text((256, 988), "KULTUR  ·  VERANSTALTUNGEN  ·  STADTMITTE", fill=(*GOLD, 255), font=_font(16, True), anchor="mm")

    # (512..1024, 768..1024): Red & Cream Striped European Cafe/Bakery Awning
    for sx in range(512, 1024, 32):
        c_aw = (176, 36, 40, 255) if ((sx - 512) // 32) % 2 == 0 else (244, 238, 224, 255)
        ad.rectangle([sx, 768, sx + 32, 1024], fill=c_aw)

    atlas.save(os.path.join(TEX_DIR, "w14_signage_atlas.png"), optimize=True)
    print(f"[W14-TEX] Generated all Wave 14 baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
