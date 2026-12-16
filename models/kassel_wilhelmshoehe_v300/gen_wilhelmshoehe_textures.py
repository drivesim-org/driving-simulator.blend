# -*- coding: utf-8 -*-
"""
Procedural + PolyHaven baseline-JPEG PBR texture & 1024x1024 Signage Atlas
generator for Kassel-Wilhelmshoehe, Wilhelmshoeher Allee, Schloss Wilhelmshoehe,
and Herkules Monument / Oktogon / Wasserkaskaden.

Strictly baseline JPEG (progressive=False -> 0 SOF2) & RGBA PNG (0 WebP).
Strictly English/German strings and comments (ZERO Cyrillic).
"""

import os
import math
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
BAU_TEX = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_textures"

# Exact UV rectangles (u0, v0, u1, v1) in Blender bottom-left UV origin for kw_signage_atlas.png (1024x1024)
# Note: PIL top-left Y -> Blender UV v = 1.0 - y / 1024.0
KW_ATLAS_UVS = {
    "db_bahnhof_sign": (0.002, 0.752, 0.498, 0.998),   # PIL (0..512, 0..256)
    "schloss_frieze":  (0.502, 0.752, 0.998, 0.998),   # PIL (512..1024, 0..256)
    "kvg_dfi":         (0.002, 0.502, 0.498, 0.748),   # PIL (0..512, 256..512)
    "db_gleis":        (0.502, 0.502, 0.998, 0.748),   # PIL (512..1024, 256..512)
    "unesco_bergpark": (0.002, 0.002, 0.248, 0.498),   # PIL (0..256, 512..1024)
    "bus_stop_h":      (0.252, 0.252, 0.498, 0.498),   # PIL (256..512, 512..768)
    "atrium_sign":     (0.252, 0.002, 0.498, 0.248),   # PIL (256..512, 768..1024)
    "cafe_allee":      (0.502, 0.252, 0.998, 0.498),   # PIL (512..1024, 512..768)
    "ice_side":        (0.502, 0.002, 0.998, 0.248),   # PIL (512..1024, 768..1024)
}


def _save_baseline_jpg(im, path, quality=82):
    """Saves strictly baseline JPEG (SOF0 only, progressive=False -> 0 SOF2 markers)."""
    im.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)


def _font(size, bold=True):
    from PIL import ImageFont
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _serif_font(size):
    from PIL import ImageFont
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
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
    amp = 1.0
    tot = 0.0
    for freq in octaves:
        grid = rng.rand(freq, freq).astype(np.float32)
        y = np.linspace(0, freq, size, endpoint=False)
        x = np.linspace(0, freq, size, endpoint=False)
        xi = x.astype(np.int32) % freq
        yi = y.astype(np.int32) % freq
        xf = (x - np.floor(x))[None, :]
        yf = (y - np.floor(y))[:, None]
        x1 = (xi + 1) % freq
        y1 = (yi + 1) % freq
        v00 = grid[yi[:, None], xi[None, :]]
        v10 = grid[yi[:, None], x1[None, :]]
        v01 = grid[y1[:, None], xi[None, :]]
        v11 = grid[y1[:, None], x1[None, :]]
        u = xf * xf * (3 - 2 * xf)
        v = yf * yf * (3 - 2 * yf)
        acc += ((v00 * (1 - u) + v10 * u) * (1 - v) + (v01 * (1 - u) + v11 * u) * v) * amp
        tot += amp
        amp *= 0.52
    return acc / tot


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    S = 512
    n1 = _tileable_noise(S, seed=601)
    n2 = _tileable_noise(S, seed=602, octaves=(8, 16, 32, 64))

    # 1. SCHLOSS WILHELMSHOEHE WARM ROSE-OCHRE HESSIAN ASHLAR SANDSTONE (diffuse + normal)
    sand = np.zeros((S, S, 3), dtype=np.float32)
    sand_h = np.zeros((S, S), dtype=np.float32)
    rows_s = 12
    cols_s = 6
    rh = S // rows_s
    cw = S // cols_s
    rng_s = np.random.RandomState(611)
    for r in range(rows_s):
        y0 = r * rh
        y1 = S if r == rows_s - 1 else (r + 1) * rh
        off_x = (cw // 2) if (r % 2 == 1) else 0
        for c in range(cols_s + 1):
            x0 = (c * cw - off_x) % S
            var = rng_s.uniform(-14.0, 14.0)
            tint_r = rng_s.uniform(-6.0, 10.0)
            # Fill block wrap-safe
            for dx in range(cw):
                xx = (x0 + dx) % S
                is_joint = (dx < 3)
                sand[y0:y1, xx, 0] = 172 + var + tint_r if not is_joint else 132
                sand[y0:y1, xx, 1] = 144 + var * 0.85 if not is_joint else 112
                sand[y0:y1, xx, 2] = 114 + var * 0.72 if not is_joint else 90
                sand_h[y0:y1, xx] = 0.78 if not is_joint else 0.20
        sand[y0:y0 + 3, :, :] = (130, 110, 88)
        sand_h[y0:y0 + 3, :] = 0.18
    sand[:, :, 0] += (n1 - 0.5) * 26 + (n2 - 0.5) * 14
    sand[:, :, 1] += (n1 - 0.5) * 22 + (n2 - 0.5) * 12
    sand[:, :, 2] += (n1 - 0.5) * 18 + (n2 - 0.5) * 10
    _save_baseline_jpg(Image.fromarray(np.clip(sand, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_sandstone_schloss.jpg"), 84)
    _save_baseline_jpg(_height_to_normal(sand_h + n2 * 0.14, 3.0), os.path.join(TEX_DIR, "kw_sandstone_schloss_nor.jpg"), 78)

    # 2. HERKULES & OKTOGON DARK HABICHTSWALD VOLCANIC TUFF STONE (rusticated Baroque ashlar + subtle moss!)
    tuff = np.zeros((S, S, 3), dtype=np.float32)
    tuff_h = np.zeros((S, S), dtype=np.float32)
    rows_t = 10
    cols_t = 5
    rht = S // rows_t
    cwt = S // cols_t
    rng_t = np.random.RandomState(622)
    for r in range(rows_t):
        y0 = r * rht
        y1 = S if r == rows_t - 1 else (r + 1) * rht
        off_x = (cwt // 2) if (r % 2 == 1) else 0
        for c in range(cols_t + 1):
            x0 = (c * cwt - off_x) % S
            var = rng_t.uniform(-16.0, 16.0)
            for dx in range(cwt):
                xx = (x0 + dx) % S
                jnt = (dx < 4)
                tuff[y0:y1, xx, 0] = 104 + var if not jnt else 56
                tuff[y0:y1, xx, 1] = 100 + var * 0.95 if not jnt else 54
                tuff[y0:y1, xx, 2] = 90 + var * 0.85 if not jnt else 48
                tuff_h[y0:y1, xx] = 0.85 if not jnt else 0.10
        tuff[y0:y0 + 4, :, :] = (54, 52, 46)
        tuff_h[y0:y0 + 4, :] = 0.08
    # Weathered dark streaks + subtle lichen/moss warmth
    moss = np.clip((n1 - 0.62) * 2.5, 0.0, 1.0)
    tuff[:, :, 0] += (n2 - 0.5) * 34 - moss * 14
    tuff[:, :, 1] += (n2 - 0.5) * 32 + moss * 10
    tuff[:, :, 2] += (n2 - 0.5) * 28 - moss * 18
    _save_baseline_jpg(Image.fromarray(np.clip(tuff, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_tuff_herkules.jpg"), 84)
    _save_baseline_jpg(_height_to_normal(tuff_h + n2 * 0.35, 4.2), os.path.join(TEX_DIR, "kw_tuff_herkules_nor.jpg"), 78)

    # 3. PATINATED VERDIGRIS COPPER-GREEN (Herkules Statue + Schloss Cupola Dome!)
    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 74 + (n1 - 0.5) * 34 + (n2 - 0.5) * 18
    cop[:, :, 1] = 148 + (n1 - 0.5) * 38 + (n2 - 0.5) * 18
    cop[:, :, 2] = 122 + (n1 - 0.5) * 30 + (n2 - 0.5) * 14
    # Subtle vertical patina wash streaks
    for x in range(0, S, 16):
        cop[:, x:x + 2, :] *= 0.88
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_copper_patina.jpg"), 84)

    # 4. BAROQUE WASSERKASKADEN FOAMING TURQUOISE-WHITE WATER
    wat = np.zeros((S, S, 3), dtype=np.float32)
    yy = np.linspace(0, 6 * math.pi, S)[:, None]
    xx = np.linspace(0, 4 * math.pi, S)[None, :]
    rip = 0.5 + 0.5 * np.sin(yy + n1 * 7.0) * np.cos(xx * 0.5 + n2 * 4.0)
    foam = np.clip((n2 * 0.65 + rip * 0.55 - 0.52) * 2.6, 0.0, 1.0)
    wat[:, :, 0] = 56 + foam * 182
    wat[:, :, 1] = 136 + foam * 112
    wat[:, :, 2] = 148 + foam * 102
    _save_baseline_jpg(Image.fromarray(np.clip(wat, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_cascade_water.jpg"), 84)

    # 5. BAHNHOF KASSEL-WILHELMSHOEHE GOLDEN-OCHRE SANDSTONE PANELS & RIBBED CANOPY METAL
    och = np.zeros((S, S, 3), dtype=np.float32)
    och[:, :, 0] = 198 + (n1 - 0.5) * 24 + (n2 - 0.5) * 10
    och[:, :, 1] = 160 + (n1 - 0.5) * 20 + (n2 - 0.5) * 8
    och[:, :, 2] = 102 + (n1 - 0.5) * 16 + (n2 - 0.5) * 6
    for y in range(0, S, 64):
        och[y:y + 3, :, :] *= 0.78
    for x in range(0, S, 128):
        och[:, x:x + 3, :] *= 0.80
    _save_baseline_jpg(Image.fromarray(np.clip(och, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_ochre_station.jpg"), 82)

    met = np.zeros((S, S, 3), dtype=np.float32)
    rib = np.sin(np.linspace(0, 48 * math.pi, S))[None, :]
    met[:, :, 0] = 148 + rib * 16 + (n2 - 0.5) * 12
    met[:, :, 1] = 146 + rib * 15 + (n2 - 0.5) * 12
    met[:, :, 2] = 142 + rib * 14 + (n2 - 0.5) * 12
    _save_baseline_jpg(Image.fromarray(np.clip(met, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_canopy_metal.jpg"), 82)

    # 6. BAD WILHELMSHOEHE GRUENDERZEIT & JUGENDSTIL VILLA STUCCO & ROOF TILES
    for name, base_rgb in [
        ("kw_stucco_cream.jpg", (236, 229, 214)),
        ("kw_stucco_rose.jpg",  (222, 198, 184)),
        ("kw_stucco_ochre.jpg", (226, 206, 162)),
    ]:
        st = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            st[:, :, ch] = base_rgb[ch] + (n1 - 0.5) * 16 + (n2 - 0.5) * 10
        _save_baseline_jpg(Image.fromarray(np.clip(st, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)
    _save_baseline_jpg(_height_to_normal(n2, 1.4), os.path.join(TEX_DIR, "kw_stucco_nor.jpg"), 76)

    # Mansard dark-slate & Hessian red-clay roof tiles
    y_t = np.arange(S)[:, None]
    x_t = np.arange(S)[None, :]
    row_i = y_t // 24
    col_off = (row_i % 2) * 12
    tile_h = ((y_t % 24) / 24.0) * 0.72 + np.sin(((x_t + col_off) % 24) / 24.0 * math.pi) * 0.28
    _save_baseline_jpg(_height_to_normal(tile_h, 3.2), os.path.join(TEX_DIR, "kw_roof_nor.jpg"), 76)
    for name, rgb in [("kw_roof_clay.jpg", (158, 66, 44)), ("kw_roof_slate.jpg", (54, 60, 68))]:
        rf = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            rf[:, :, ch] = rgb[ch] * (0.82 + tile_h * 0.28) + (n1 - 0.5) * 16
        _save_baseline_jpg(Image.fromarray(np.clip(rf, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)

    # 7. COBBLESTONE TRAM TRACKBED + CRUSHED BERGPARK GRAVEL
    cob = np.zeros((S, S, 3), dtype=np.float32)
    ry = (y_t // 16) % 2
    cx_c = (x_t + ry * 8) % 16
    cy_c = y_t % 16
    seam = (cx_c < 2) | (cy_c < 2)
    for ch, bv in enumerate((116, 114, 110)):
        cob[:, :, ch] = np.where(seam, bv * 0.55, bv + (n1 - 0.5) * 32 + (n2 - 0.5) * 18)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_cobble_tram.jpg"), 80)

    grav = np.zeros((S, S, 3), dtype=np.float32)
    grav[:, :, 0] = 198 + (n1 - 0.5) * 26 + (n2 - 0.5) * 22
    grav[:, :, 1] = 188 + (n1 - 0.5) * 24 + (n2 - 0.5) * 20
    grav[:, :, 2] = 168 + (n1 - 0.5) * 22 + (n2 - 0.5) * 18
    _save_baseline_jpg(Image.fromarray(np.clip(grav, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "kw_gravel_park.jpg"), 80)

    # 8. CONCRETE, ASPHALT, GRASS, BARK, FOLIAGE (256px RGBA PNGs for lean GLB size!)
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

    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "kw_concrete.jpg", 512, (0.94, 0.94, 0.92), 80)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "kw_concrete_nor.jpg", 512, (1, 1, 1), 76)
    bake_jpg(os.path.join(PH_CACHE, "clean_asphalt_diffuse_1k.jpg"), "kw_asphalt.jpg", 512, (0.84, 0.85, 0.87), 80)
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "kw_grass.jpg", 512, (0.72, 0.88, 0.52), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "kw_bark.jpg", 512, (1, 1, 1), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "kw_leaf_deep.png", 256, (0.52, 0.80, 0.36))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "kw_leaf_sun.png", 256, (0.84, 0.92, 0.44))
    # Dark Habichtswald evergreen pine/spruce foliage card (256px RGBA PNG)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "kw_pine_needle.png", 256, (0.28, 0.56, 0.26))

    # 9. CRISP 1024x1024 SIGNAGE, FRIEZE & ICE TRAIN LIVERY ATLAS (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 245, 248, 255))
    ad = ImageDraw.Draw(atlas)

    NAVY = (14, 34, 78)
    DB_RED = (218, 20, 32)
    WHITE = (248, 250, 252)
    DARK = (30, 36, 44)
    YELLOW = (242, 198, 24)
    GOLD = (232, 196, 86)
    SAND = (176, 146, 118)

    # (0..512, 0..256): DB Bahnhof Kassel-Wilhelmshoehe header sign
    ad.rectangle([0, 0, 512, 256], fill=(*NAVY, 255))
    ad.rectangle([18, 72, 118, 152], fill=(*DB_RED, 255), outline=(*WHITE, 255), width=6)
    ad.text((68, 112), "DB", fill=(*WHITE, 255), font=_font(42, True), anchor="mm")
    ad.text((314, 96), "Kassel-Wilhelmshoehe", fill=(*WHITE, 255), font=_font(26, True), anchor="mm")
    ad.text((314, 156), "ICE-BAHNHOF · FERNVERKEHR · TRAM", fill=(186, 212, 248, 255), font=_font(16, True), anchor="mm")

    # (512..1024, 0..256): Exact Schloss Wilhelmshoehe gilded Roman inscription frieze!
    ad.rectangle([512, 0, 1024, 256], fill=(*SAND, 255))
    ad.rectangle([512, 0, 1024, 34], fill=(138, 112, 90, 255))
    ad.rectangle([512, 222, 1024, 256], fill=(138, 112, 90, 255))
    ad.text((768, 128), "WILHELMVS · I · EL · CONDIDIT", fill=(*GOLD, 255), font=_serif_font(26), anchor="mm")

    # (0..512, 256..512): KVG Tram Bahnhofsplatz LED DFI Departure Board
    ad.rectangle([0, 256, 512, 512], fill=(14, 22, 36, 255))
    ad.rectangle([8, 264, 504, 504], outline=(62, 118, 186, 255), width=5)
    ad.text((256, 294), "KVG BAHNHOF WILHELMSHOEHE", fill=(116, 198, 255, 255), font=_font(22, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("1", "Wilhelmshoehe Park", "2 min"),
        ("3", "Mattenberg",         "4 min"),
        ("4", "Kaufungen",          "6 min"),
        ("RT4", "Wolfhagen",        "9 min"),
    ]):
        yy = 342 + idx_r * 38
        ad.text((46, yy), ln, fill=(255, 194, 42, 255), font=_font(22, True), anchor="mm")
        ad.text((240, yy), dest, fill=(255, 214, 72, 255), font=_font(20, False), anchor="mm")
        ad.text((456, yy), mins, fill=(110, 240, 148, 255), font=_font(20, True), anchor="mm")

    # (512..1024, 256..512): DB Platform Gleis 1/2 ICE Indicator
    ad.rectangle([512, 256, 1024, 512], fill=(*NAVY, 255))
    ad.rectangle([524, 268, 1012, 500], outline=(*WHITE, 255), width=4)
    ad.text((596, 360), "3", fill=(*WHITE, 255), font=_font(96, True), anchor="mm")
    ad.rectangle([660, 286, 994, 344], fill=(*WHITE, 255))
    ad.text((827, 315), "ICE 78  ->  Frankfurt (M) Hbf", fill=(*NAVY, 255), font=_font(18, True), anchor="mm")
    ad.text((827, 395), "Abfahrt 11:24 · Abschnitt A - G", fill=(210, 228, 255, 255), font=_font(17, True), anchor="mm")
    ad.text((827, 456), "Kassel-Wilhelmshoehe", fill=(*WHITE, 255), font=_font(22, True), anchor="mm")

    # (0..256, 512..1024): UNESCO Welterbe Bergpark Wilhelmshoehe Stele
    ad.rectangle([0, 512, 256, 1024], fill=(34, 40, 46, 255))
    ad.rectangle([10, 522, 246, 650], fill=(162, 128, 66, 255))
    ad.text((128, 564), "UNESCO", fill=(*WHITE, 255), font=_font(34, True), anchor="mm")
    ad.text((128, 612), "WELTERBE", fill=(*DARK, 255), font=_font(26, True), anchor="mm")
    ad.text((128, 704), "BERGPARK", fill=(*WHITE, 255), font=_font(28, True), anchor="mm")
    ad.text((128, 744), "WILHELMSHOEHE", fill=(224, 200, 134, 255), font=_font(22, True), anchor="mm")
    for idx_u, lbl in enumerate(["HERKULES & OKTOGON", "WASSERKASKADEN", "SCHLOSS & LAC", "KASSEL · HESSEN"]):
        yy = 804 + idx_u * 50
        ad.rectangle([18, yy - 16, 238, yy + 18], fill=(54, 64, 74, 255))
        ad.text((128, yy + 1), lbl, fill=(*WHITE, 255), font=_font(16, True), anchor="mm")

    # (256..512, 512..768): German Haltestelle H sign
    ad.rectangle([256, 512, 512, 768], fill=(*YELLOW, 255))
    ad.ellipse([278, 534, 490, 746], fill=(*YELLOW, 255), outline=(22, 118, 54, 255), width=22)
    ad.text((384, 640), "H", fill=(22, 118, 54, 255), font=_font(132, True), anchor="mm")

    # (256..512, 768..1024): Atrium Wilhelmshoehe Shopping/Office sign
    ad.rectangle([256, 768, 512, 1024], fill=(240, 244, 248, 255))
    ad.rectangle([256, 768, 512, 804], fill=(*NAVY, 255))
    ad.rectangle([256, 988, 512, 1024], fill=(*DB_RED, 255))
    ad.text((384, 872), "ATRIUM", fill=(*NAVY, 255), font=_font(44, True), anchor="mm")
    ad.text((384, 932), "WILHELMSHOEHE", fill=(64, 76, 92, 255), font=_font(22, True), anchor="mm")

    # (512..1024, 512..768): Historic Bad Wilhelmshoehe Cafe / Boutique Storefront
    ad.rectangle([512, 512, 1024, 768], fill=(236, 226, 210, 255))
    ad.rectangle([512, 512, 1024, 582], fill=(64, 42, 34, 255))
    ad.text((768, 547), "CAFE WILHELMSHOEHE · KONDITOREI", fill=(*GOLD, 255), font=_font(22, True), anchor="mm")
    for gx in (528, 650, 772, 894):
        ad.rectangle([gx, 598, gx + 108, 750], fill=(36, 48, 62, 255), outline=(194, 178, 154, 255), width=5)

    # (512..1024, 768..1024): Sleek White DB ICE 4 High-Speed Train Side Livery!
    ad.rectangle([512, 768, 1024, 1024], fill=(244, 246, 248, 255))
    ad.rectangle([512, 956, 1024, 1024], fill=(82, 88, 96, 255))  # bogie skirt
    ad.rectangle([512, 916, 1024, 944], fill=(*DB_RED, 255))      # iconic traffic-red DB ICE stripe!
    # Continuous dark tinted high-speed window ribbon with sleek mullions
    ad.rectangle([520, 826, 1016, 896], fill=(22, 30, 42, 255))
    for wx in range(568, 1008, 56):
        ad.rectangle([wx, 826, wx + 8, 896], fill=(210, 216, 222, 255))
    ad.text((768, 796), "ICE   ·   DEUTSCHE BAHN", fill=(*DB_RED, 255), font=_font(20, True), anchor="mm")

    atlas.save(os.path.join(TEX_DIR, "kw_signage_atlas.png"), optimize=True)
    print(f"[KW-TEX] Generated all Kassel-Wilhelmshoehe baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
