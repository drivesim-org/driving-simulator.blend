# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture & 1024x1024 Signage/Storefront/Tram Atlas generator
for Wave 8: Loewenburg Castle (Bergpark Wilhelmshoehe), Kongress Palais Kassel
(Stadthalle), and Kassel-Vorderer Westen / Bebelplatz.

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

VW8_ATLAS_UVS = {
    "kongress_palais_sign": (0.002, 0.806, 0.498, 0.944),   # PIL (0..512, 57..199) 3.6:1 crisp architrave strip
    "kvg_tram_side":        (0.502, 0.752, 0.998, 0.998),   # PIL (512..1024, 0..256)
    "kvg_dfi_vw":           (0.002, 0.502, 0.498, 0.748),   # PIL (0..512, 256..512)
    "bebelplatz_cafe":      (0.502, 0.502, 0.998, 0.748),   # PIL (512..1024, 256..512)
    "unesco_loewenburg":    (0.002, 0.002, 0.248, 0.498),   # PIL (0..256, 512..1024)
    "bus_stop_h":           (0.252, 0.252, 0.498, 0.498),   # PIL (256..512, 512..768)
    "litfass_poster":       (0.252, 0.002, 0.498, 0.248),   # PIL (256..512, 768..1024)
    "apotheke_shop":        (0.502, 0.252, 0.998, 0.498),   # PIL (512..1024, 512..768)
    "striped_awning":       (0.502, 0.002, 0.998, 0.248),   # PIL (512..1024, 768..1024)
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
        xi, yi = x.astype(np.int32) % freq, y.astype(np.int32) % freq
        xf, yf = (x - np.floor(x))[None, :], (y - np.floor(y))[:, None]
        x1, y1 = (xi + 1) % freq, (yi + 1) % freq
        u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
        acc += ((grid[yi[:, None], xi[None, :]] * (1 - u) + grid[yi[:, None], x1[None, :]] * u) * (1 - v)
                + (grid[y1[:, None], xi[None, :]] * (1 - u) + grid[y1[:, None], x1[None, :]] * u) * v) * amp
        tot += amp
        amp *= 0.52
    return acc / tot


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    S = 512
    n1 = _tileable_noise(S, seed=801)
    n2 = _tileable_noise(S, seed=802, octaves=(8, 16, 32, 64))

    # 1. LOEWENBURG MEDIEVAL WEATHERED GREY-TAN SANDSTONE ASHLAR (04_wiki_loewenburg_1.jpg!)
    cst = np.zeros((S, S, 3), dtype=np.float32)
    cst_h = np.zeros((S, S), dtype=np.float32)
    rows_c, cols_c = 12, 6
    rh, cw = S // rows_c, S // cols_c
    rng_c = np.random.RandomState(811)
    for r in range(rows_c):
        y0, y1 = r * rh, (S if r == rows_c - 1 else (r + 1) * rh)
        off_x = (cw // 2) if (r % 2 == 1) else 0
        for c in range(cols_c + 1):
            x0 = (c * cw - off_x) % S
            var = rng_c.uniform(-18.0, 18.0)
            for dx in range(cw):
                xx = (x0 + dx) % S
                jnt = (dx < 4)
                cst[y0:y1, xx, 0] = 142 + var if not jnt else 82
                cst[y0:y1, xx, 1] = 136 + var * 0.94 if not jnt else 78
                cst[y0:y1, xx, 2] = 118 + var * 0.85 if not jnt else 68
                cst_h[y0:y1, xx] = 0.82 if not jnt else 0.12
        cst[y0:y0 + 4, :, :] = (78, 74, 66)
        cst_h[y0:y0 + 4, :] = 0.10
    cst[:, :, 0] += (n1 - 0.5) * 28 + (n2 - 0.5) * 18
    cst[:, :, 1] += (n1 - 0.5) * 26 + (n2 - 0.5) * 16
    cst[:, :, 2] += (n1 - 0.5) * 22 + (n2 - 0.5) * 14
    _save_baseline_jpg(Image.fromarray(np.clip(cst, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "vw8_castle_stone.jpg"), 84)
    _save_baseline_jpg(_height_to_normal(cst_h + n2 * 0.30, 3.8), os.path.join(TEX_DIR, "vw8_castle_stone_nor.jpg"), 78)

    # 2. KONGRESS PALAIS / STADTHALLE WARM PALE-CREAM NEOCLASSICAL LIMESTONE
    lim = np.zeros((S, S, 3), dtype=np.float32)
    lim_h = np.zeros((S, S), dtype=np.float32)
    rows_l, cols_l = 10, 5
    rhl, cwl = S // rows_l, S // cols_l
    rng_l = np.random.RandomState(822)
    for r in range(rows_l):
        y0, y1 = r * rhl, (S if r == rows_l - 1 else (r + 1) * rhl)
        off_x = (cwl // 2) if (r % 2 == 1) else 0
        for c in range(cols_l + 1):
            x0 = (c * cwl - off_x) % S
            var = rng_l.uniform(-10.0, 10.0)
            for dx in range(cwl):
                xx = (x0 + dx) % S
                jnt = (dx < 3)
                lim[y0:y1, xx, 0] = 216 + var if not jnt else 174
                lim[y0:y1, xx, 1] = 204 + var * 0.92 if not jnt else 164
                lim[y0:y1, xx, 2] = 180 + var * 0.85 if not jnt else 144
                lim_h[y0:y1, xx] = 0.80 if not jnt else 0.22
        lim[y0:y0 + 3, :, :] = (172, 162, 142)
        lim_h[y0:y0 + 3, :] = 0.20
    lim[:, :, 0] += (n1 - 0.5) * 18; lim[:, :, 1] += (n1 - 0.5) * 16; lim[:, :, 2] += (n1 - 0.5) * 14
    _save_baseline_jpg(Image.fromarray(np.clip(lim, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "vw8_stadthalle_stone.jpg"), 84)
    _save_baseline_jpg(_height_to_normal(lim_h + n2 * 0.12, 2.6), os.path.join(TEX_DIR, "vw8_stadthalle_stone_nor.jpg"), 78)

    # 3. VORDERER WESTEN GRUENDERZEIT & JUGENDSTIL STUCCO PALETTE
    for name, rgb in [
        ("vw8_gruender_cream.jpg", (236, 228, 212)),
        ("vw8_gruender_ochre.jpg", (224, 198, 146)),
        ("vw8_gruender_terra.jpg", (212, 164, 134)),
        ("vw8_gruender_rose.jpg",  (222, 194, 184)),
    ]:
        st = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            st[:, :, ch] = rgb[ch] + (n1 - 0.5) * 16 + (n2 - 0.5) * 10
        _save_baseline_jpg(Image.fromarray(np.clip(st, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)
    _save_baseline_jpg(_height_to_normal(n2, 1.4), os.path.join(TEX_DIR, "vw8_stucco_nor.jpg"), 76)

    # 4. ROOF TILES, VERDIGRIS COPPER, GOTHIC STAINED GLASS, COBBLESTONE & GRAVEL
    y_t, x_t = np.arange(S)[:, None], np.arange(S)[None, :]
    row_i = y_t // 24
    col_off = (row_i % 2) * 12
    tile_h = ((y_t % 24) / 24.0) * 0.72 + np.sin(((x_t + col_off) % 24) / 24.0 * math.pi) * 0.28
    _save_baseline_jpg(_height_to_normal(tile_h, 3.2), os.path.join(TEX_DIR, "vw8_roof_nor.jpg"), 76)
    for name, rgb in [("vw8_roof_clay.jpg", (152, 68, 44)), ("vw8_roof_slate.jpg", (54, 60, 68))]:
        rf = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            rf[:, :, ch] = rgb[ch] * (0.82 + tile_h * 0.28) + (n1 - 0.5) * 16
        _save_baseline_jpg(Image.fromarray(np.clip(rf, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)

    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 74 + (n1 - 0.5) * 32; cop[:, :, 1] = 148 + (n1 - 0.5) * 34; cop[:, :, 2] = 122 + (n1 - 0.5) * 28
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "vw8_copper.jpg"), 82)

    # Gothic stained-glass lancet mosaic (Burgkapelle & Friedenskirche!)
    sg = Image.new("RGB", (256, 256), (26, 36, 68))
    sgd = ImageDraw.Draw(sg)
    cols_sg = [(36, 78, 168), (168, 42, 46), (218, 168, 36), (42, 124, 96), (112, 48, 138)]
    for gy in range(0, 256, 32):
        for gx in range(0, 256, 32):
            sgd.rectangle([gx + 2, gy + 2, gx + 29, gy + 29], fill=cols_sg[(gx // 32 + gy // 32) % len(cols_sg)], outline=(24, 24, 28), width=3)
    sgd.ellipse([48, 24, 208, 184], outline=(24, 24, 28), width=8)
    _save_baseline_jpg(sg, os.path.join(TEX_DIR, "vw8_stained_glass.jpg"), 84)

    # Cobblestone square & tram trackbed + gravel
    cob = np.zeros((S, S, 3), dtype=np.float32)
    ry = (y_t // 16) % 2
    seam = ((x_t + ry * 8) % 16 < 2) | (y_t % 16 < 2)
    for ch, bv in enumerate((122, 118, 112)):
        cob[:, :, ch] = np.where(seam, bv * 0.56, bv + (n1 - 0.5) * 32 + (n2 - 0.5) * 18)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "vw8_cobble.jpg"), 80)

    grav = np.zeros((S, S, 3), dtype=np.float32)
    grav[:, :, 0] = 198 + (n1 - 0.5) * 26; grav[:, :, 1] = 188 + (n1 - 0.5) * 24; grav[:, :, 2] = 166 + (n1 - 0.5) * 20
    _save_baseline_jpg(Image.fromarray(np.clip(grav, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "vw8_gravel.jpg"), 80)

    # 5. POLYHAVEN CONCRETE, ASPHALT, GRASS, BARK & 256px RGBA FOLIAGE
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

    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "vw8_concrete.jpg", 512, (0.94, 0.94, 0.92), 80)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "vw8_concrete_nor.jpg", 512, (1, 1, 1), 76)
    bake_jpg(os.path.join(PH_CACHE, "clean_asphalt_diffuse_1k.jpg"), "vw8_asphalt.jpg", 512, (0.84, 0.85, 0.87), 80)
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "vw8_grass.jpg", 512, (0.72, 0.88, 0.52), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "vw8_bark.jpg", 512, (1, 1, 1), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "vw8_leaf_deep.png", 256, (0.50, 0.78, 0.36))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "vw8_leaf_sun.png", 256, (0.86, 0.92, 0.44))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "vw8_pine.png", 256, (0.28, 0.56, 0.26))

    # 6. 1024x1024 SIGNAGE, KVG TRAM LIVERY, STOREFRONTS & STRIPED AWNING ATLAS (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 244, 246, 255))
    ad = ImageDraw.Draw(atlas)

    DARK = (30, 36, 44)
    WHITE = (248, 250, 252)
    GOLD = (224, 186, 76)
    KVG_BLUE = (34, 134, 212)
    KVG_YEL = (244, 206, 26)
    NAVY = (18, 40, 82)
    RED = (186, 36, 42)

    # (0..512, 0..256): KONGRESS PALAIS KASSEL · STADTHALLE classical limestone architrave (tight 3.6:1 band y=57..199!)
    ad.rectangle([0, 0, 512, 256], fill=(214, 202, 178, 255))
    ad.rectangle([0, 56, 512, 70], fill=(160, 148, 128, 255))
    ad.rectangle([0, 186, 512, 200], fill=(160, 148, 128, 255))
    ad.text((256, 108), "KONGRESS PALAIS KASSEL", fill=(42, 38, 34, 255), font=_serif_font(32), anchor="mm")
    ad.text((256, 156), "STADTHALLE  ·  HOLGER-BOERNER-PLATZ", fill=(92, 80, 62, 255), font=_font(18, True), anchor="mm")

    # (512..1024, 0..256): Authentic KVG Kassel DUEWAG Tram 4 sky-blue & yellow-door livery!
    ad.rectangle([512, 0, 1024, 256], fill=(*KVG_BLUE, 255))
    ad.rectangle([512, 214, 1024, 256], fill=(64, 68, 74, 255))
    ad.rectangle([512, 206, 1024, 214], fill=(*RED, 255))
    # Twin bright yellow passenger doors + dark tram windows
    for dx in (546, 742, 926):
        ad.rectangle([dx, 32, dx + 52, 206], fill=(*KVG_YEL, 255), outline=(*DARK, 255), width=3)
        ad.rectangle([dx + 8, 44, dx + 44, 132], fill=(26, 36, 48, 255))
    for wx in (610, 672, 808, 868):
        ad.rectangle([wx, 44, wx + 52, 132], fill=(26, 36, 48, 255), outline=(*DARK, 255), width=3)
    ad.text((768, 172), "KVG KASSEL  ·  LINIE 4", fill=(*WHITE, 255), font=_font(18, True), anchor="mm")

    # (0..512, 256..512): KVG Vorderer Westen / Kongress Palais / Bebelplatz LED DFI Board
    ad.rectangle([0, 256, 512, 512], fill=(14, 22, 36, 255))
    ad.rectangle([8, 264, 504, 504], outline=(62, 118, 186, 255), width=5)
    ad.text((256, 294), "KVG VORDERER WESTEN · TRAM", fill=(116, 198, 255, 255), font=_font(21, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("4", "Druseltal",       "2 min"),
        ("4", "Kaufungen",       "5 min"),
        ("8", "Hessenschanze",   "7 min"),
        ("8", "Papierfabrik",    "9 min"),
    ]):
        yy = 342 + idx_r * 38
        ad.text((46, yy), ln, fill=(255, 194, 42, 255), font=_font(22, True), anchor="mm")
        ad.text((240, yy), dest, fill=(255, 214, 72, 255), font=_font(20, False), anchor="mm")
        ad.text((456, yy), mins, fill=(110, 240, 148, 255), font=_font(20, True), anchor="mm")

    # (512..1024, 256..512): Bebelplatz Historic Cafe & Bistro Storefront
    ad.rectangle([512, 256, 1024, 512], fill=(232, 222, 206, 255))
    ad.rectangle([512, 256, 1024, 326], fill=(56, 38, 32, 255))
    ad.text((768, 291), "CAFE BEBELPLATZ · BISTRO · WEINBAR", fill=(*GOLD, 255), font=_font(21, True), anchor="mm")
    for gx in (528, 650, 772, 894):
        ad.rectangle([gx, 342, gx + 108, 496], fill=(38, 48, 60, 255), outline=(194, 178, 154, 255), width=5)

    # (0..256, 512..1024): UNESCO Welterbe Loewenburg Stele
    ad.rectangle([0, 512, 256, 1024], fill=(34, 40, 46, 255))
    ad.rectangle([10, 522, 246, 650], fill=(162, 128, 66, 255))
    ad.text((128, 564), "UNESCO", fill=(*WHITE, 255), font=_font(34, True), anchor="mm")
    ad.text((128, 612), "WELTERBE", fill=(*DARK, 255), font=_font(26, True), anchor="mm")
    ad.text((128, 704), "LOEWENBURG", fill=(*WHITE, 255), font=_font(26, True), anchor="mm")
    ad.text((128, 744), "BERGPARK KASSEL", fill=(224, 200, 134, 255), font=_font(20, True), anchor="mm")
    for idx_u, lbl in enumerate(["BERGFRIED · 1793", "BURGKAPELLE", "RITTERSAAL", "SCHLOSSPARK 9"]):
        yy = 804 + idx_u * 50
        ad.rectangle([18, yy - 16, 238, yy + 18], fill=(54, 64, 74, 255))
        ad.text((128, yy + 1), lbl, fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (256..512, 512..768): German Haltestelle H sign
    ad.rectangle([256, 512, 512, 768], fill=(*KVG_YEL, 255))
    ad.ellipse([278, 534, 490, 746], fill=(*KVG_YEL, 255), outline=(22, 118, 54, 255), width=22)
    ad.text((384, 640), "H", fill=(22, 118, 54, 255), font=_font(132, True), anchor="mm")

    # (256..512, 768..1024): German Litfasssaeule Poster Column Wrap
    ad.rectangle([256, 768, 512, 1024], fill=(242, 240, 234, 255))
    ad.rectangle([266, 782, 502, 858], fill=(*RED, 255))
    ad.text((384, 820), "KASSEL KULTUR", fill=(*WHITE, 255), font=_font(22, True), anchor="mm")
    ad.rectangle([266, 868, 502, 938], fill=(*NAVY, 255))
    ad.text((384, 903), "KONGRESS PALAIS", fill=(*KVG_YEL, 255), font=_font(20, True), anchor="mm")
    ad.rectangle([266, 948, 502, 1012], fill=(42, 128, 72, 255))
    ad.text((384, 980), "BERGPARK FEST", fill=(*WHITE, 255), font=_font(20, True), anchor="mm")

    # (512..1024, 512..768): Westend-Apotheke / Bookshop Storefront
    ad.rectangle([512, 512, 1024, 768], fill=(238, 236, 230, 255))
    ad.rectangle([512, 512, 1024, 582], fill=(28, 74, 54, 255))
    ad.text((768, 547), "WESTEND-APOTHEKE · BUCHHANDLUNG", fill=(*WHITE, 255), font=_font(20, True), anchor="mm")
    for gx in (528, 650, 772, 894):
        ad.rectangle([gx, 598, gx + 108, 750], fill=(34, 48, 62, 255), outline=(182, 186, 184, 255), width=5)

    # (512..1024, 768..1024): Striped Red-and-Cream European Cafe Awning!
    for sx in range(512, 1024, 32):
        col_a = RED if ((sx - 512) // 32) % 2 == 0 else (246, 240, 228)
        ad.rectangle([sx, 768, sx + 32, 1024], fill=(*col_a, 255))

    atlas.save(os.path.join(TEX_DIR, "vw8_signage_atlas.png"), optimize=True)
    print(f"[VW8-TEX] Generated all Wave 8 baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
