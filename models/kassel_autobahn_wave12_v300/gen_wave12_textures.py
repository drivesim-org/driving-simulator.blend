#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture & 1024x1024 Autobahn/Autohof/Goethestern Signage Atlas
generator for Wave 12:
  1. Autobahn A 44 Fuldatalbruecke Bergshausen & Bergshausen village
  2. Autobahn A 7 / A 49 Autohof Lohfeldener Ruessel & Logistics Gateway
  3. Kassel-Wehlheiden / Goethestern & Adventskirche / Friedrich-Ebert-Strasse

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

# Atlas UV rects: (u0, v0, u1, v1) in OpenGL bottom-left UV space (PIL y=0 -> v=1.0)
W12_ATLAS_UVS = {
    "gantry_a44":         (0.002, 0.752, 0.498, 0.998),  # PIL (0..512, 0..256)
    "gantry_a7":          (0.502, 0.752, 0.998, 0.998),  # PIL (512..1024, 0..256)
    "autohof_fascia":     (0.002, 0.627, 0.498, 0.748),  # PIL (0..512, 256..384) 4:1
    "fuel_fascia":        (0.002, 0.502, 0.498, 0.623),  # PIL (0..512, 384..512) 4:1
    "pylon_rest":         (0.502, 0.502, 0.748, 0.748),  # PIL (512..768, 256..512) 1:1
    "pylon_fuel":         (0.752, 0.502, 0.998, 0.748),  # PIL (768..1024, 256..512) 1:1
    "pylon_top":          (0.002, 0.252, 0.248, 0.498),  # PIL (0..256, 512..768) 1:1
    "price_totem":        (0.252, 0.252, 0.498, 0.498),  # PIL (256..512, 512..768) 1:1
    "kvg_dfi_w12":        (0.502, 0.252, 0.998, 0.498),  # PIL (512..1024, 512..768) 2:1
    "bus_stop_h":         (0.002, 0.002, 0.248, 0.248),  # PIL (0..256, 768..1024) 1:1
    "burger_drivein":     (0.252, 0.127, 0.748, 0.248),  # PIL (256..768, 768..896) 4:1
    "goethe_cafe":        (0.252, 0.002, 0.748, 0.123),  # PIL (256..768, 896..1024) 4:1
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
    n1 = _tileable_noise(S, seed=1201)
    n2 = _tileable_noise(S, seed=1202, octaves=(16, 32, 64))
    y_t, x_t = np.arange(S)[:, None], np.arange(S)[None, :]

    # 1. Weathered Bridge Reinforced Concrete (Fuldatalbruecke valley piers & formwork joints!)
    bc = np.zeros((S, S, 3), dtype=np.float32)
    bc_h = np.full((S, S), 0.72, dtype=np.float32)
    # Subtle vertical rain weathering streaks + horizontal concrete pour lift seams every 64 px
    streak = _tileable_noise(S, seed=1209, octaves=(2, 4, 16))
    for ch, bv in enumerate((174, 172, 166)):
        bc[:, :, ch] = bv + (n1 - 0.5) * 24 + (streak - 0.5) * 18 + (n2 - 0.5) * 10
    seam_h = (y_t % 64 < 2)
    seam_v = (x_t % 128 < 2)
    bc = np.where((seam_h | seam_v)[:, :, None], bc * 0.78, bc)
    bc_h = np.where(seam_h | seam_v, 0.25, 0.72 + n2 * 0.14)
    _save_baseline_jpg(Image.fromarray(np.clip(bc, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w12_bridge_conc.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(bc_h, 2.4), os.path.join(TEX_DIR, "w12_bridge_conc_nor.jpg"), 76)

    # 2. Structural Slate-Blue Bridge Truss Steel & Crimson/Silver Corrugated Cladding
    st = np.zeros((S, S, 3), dtype=np.float32)
    for ch, bv in enumerate((62, 78, 92)):
        st[:, :, ch] = bv + (n1 - 0.5) * 18 + (n2 - 0.5) * 10
    _save_baseline_jpg(Image.fromarray(np.clip(st, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w12_truss_steel.jpg"), 80)

    rib = np.sin(x_t / 16.0 * 2.0 * math.pi) * 0.5 + 0.5
    _save_baseline_jpg(_height_to_normal(rib * 0.7 + n2 * 0.1, 3.0), os.path.join(TEX_DIR, "w12_corrugated_nor.jpg"), 76)
    for fname, rgb in [
        ("w12_autohof_red.jpg", (176, 26, 30)),
        ("w12_ind_silver.jpg",  (196, 200, 206)),
    ]:
        cl = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            cl[:, :, ch] = rgb[ch] * (0.86 + rib * 0.20) + (n1 - 0.5) * 12
        _save_baseline_jpg(Image.fromarray(np.clip(cl, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, fname), 80)

    # 3. Photovoltaic Solar Panel Array (Autohof Lohfeldener Ruessel sawtooth roofs!)
    pv = np.zeros((S, S, 3), dtype=np.float32)
    grid_x = (x_t % 32 < 2)
    grid_y = (y_t % 64 < 3)
    cell = (x_t % 16 < 1) | (y_t % 32 < 1)
    for ch, bv in enumerate((22, 34, 62)):
        pv[:, :, ch] = bv + (n1 - 0.5) * 12
    pv = np.where(cell[:, :, None], pv + 22, pv)
    pv = np.where((grid_x | grid_y)[:, :, None], np.array([170, 178, 188], dtype=np.float32), pv)
    _save_baseline_jpg(Image.fromarray(np.clip(pv, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w12_solar_pv.jpg"), 82)

    # 4. Adventskirche Weathered Sandstone Masonry + Iconic Postwar Diamond-Lattice Betonglas Facade!
    cs = np.zeros((S, S, 3), dtype=np.float32)
    cs_h = np.full((S, S), 0.78, dtype=np.float32)
    for row in range(16):
        y0, y1 = row * 32, (row + 1) * 32
        off = (row % 2) * 32
        for col in range(8):
            x0, x1 = (col * 64 + off) % S, ((col + 1) * 64 + off) % S
            tint = 0.88 + ((row * 7 + col * 13) % 11) * 0.022
            for xx in range(64):
                xi = (x0 + xx) % S
                jnt = (xx < 3)
                cs[y0:y1, xi, 0] = (156 if not jnt else 96) * tint
                cs[y0:y1, xi, 1] = (148 if not jnt else 92) * tint
                cs[y0:y1, xi, 2] = (132 if not jnt else 84) * tint
                cs_h[y0:y1, xi] = 0.80 if not jnt else 0.18
        cs[y0:y0 + 3, :, :] = (94, 90, 82)
        cs_h[y0:y0 + 3, :] = 0.18
    cs[:, :, 0] += (n1 - 0.5) * 26; cs[:, :, 1] += (n1 - 0.5) * 24; cs[:, :, 2] += (n1 - 0.5) * 20
    _save_baseline_jpg(Image.fromarray(np.clip(cs, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w12_church_stone.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(cs_h + n2 * 0.14, 2.8), os.path.join(TEX_DIR, "w12_church_stone_nor.jpg"), 76)

    # Adventskirche iconic diamond-lattice concrete + stained glass nave wall (07_wiki_goethestern_1.jpg!)
    lat_im = Image.new("RGB", (512, 512), (34, 52, 74))
    ld = ImageDraw.Draw(lat_im)
    glass_cols = [(36, 62, 102), (48, 86, 118), (62, 78, 92), (112, 86, 48), (44, 72, 88)]
    step_d = 64
    for gy in range(-step_d, 512 + step_d, step_d):
        for gx in range(-step_d, 512 + step_d, step_d):
            col = glass_cols[((gx // step_d) * 3 + (gy // step_d) * 5) % len(glass_cols)]
            pts = [(gx + step_d // 2, gy), (gx + step_d, gy + step_d // 2),
                   (gx + step_d // 2, gy + step_d), (gx, gy + step_d // 2)]
            ld.polygon(pts, fill=col, outline=(218, 212, 198))
            ld.line(pts + [pts[0]], fill=(216, 210, 196), width=8)
    for hy in range(0, 512, 128):
        ld.rectangle([0, hy, 512, hy + 10], fill=(198, 192, 178))
    _save_baseline_jpg(lat_im, os.path.join(TEX_DIR, "w12_advent_lattice.jpg"), 84)

    # 5. Gruenderzeit & Hessian Village Stucco Palette + Roof Tiles + Copper + Cobble
    for name, rgb in [
        ("w12_cream.jpg", (236, 228, 212)),
        ("w12_ochre.jpg", (224, 196, 144)),
        ("w12_terra.jpg", (210, 162, 132)),
        ("w12_sage.jpg",  (204, 212, 196)),
    ]:
        arr = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            arr[:, :, ch] = rgb[ch] + (n1 - 0.5) * 16 + (n2 - 0.5) * 10
        _save_baseline_jpg(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)
    _save_baseline_jpg(_height_to_normal(n2, 1.4), os.path.join(TEX_DIR, "w12_stucco_nor.jpg"), 76)

    row_i = y_t // 24
    col_off = (row_i % 2) * 12
    tile_h = ((y_t % 24) / 24.0) * 0.72 + np.sin(((x_t + col_off) % 24) / 24.0 * math.pi) * 0.28
    _save_baseline_jpg(_height_to_normal(tile_h, 3.2), os.path.join(TEX_DIR, "w12_roof_nor.jpg"), 76)
    for name, rgb in [("w12_roof_clay.jpg", (154, 68, 44)), ("w12_roof_slate.jpg", (54, 60, 68))]:
        rf = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            rf[:, :, ch] = rgb[ch] * (0.82 + tile_h * 0.28) + (n1 - 0.5) * 16
        _save_baseline_jpg(Image.fromarray(np.clip(rf, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, name), 80)

    cop = np.zeros((S, S, 3), dtype=np.float32)
    cop[:, :, 0] = 74 + (n1 - 0.5) * 30; cop[:, :, 1] = 148 + (n1 - 0.5) * 32; cop[:, :, 2] = 122 + (n1 - 0.5) * 26
    _save_baseline_jpg(Image.fromarray(np.clip(cop, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w12_copper.jpg"), 80)

    cob = np.zeros((S, S, 3), dtype=np.float32)
    ry = (y_t // 16) % 2
    seam = ((x_t + ry * 8) % 16 < 2) | (y_t % 16 < 2)
    for ch, bv in enumerate((122, 118, 112)):
        cob[:, :, ch] = np.where(seam, bv * 0.56, bv + (n1 - 0.5) * 30 + (n2 - 0.5) * 16)
    _save_baseline_jpg(Image.fromarray(np.clip(cob, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "w12_cobble.jpg"), 80)

    # 6. PolyHaven Concrete, Asphalt, Grass, Bark & 256px RGBA Foliage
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

    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "w12_concrete.jpg", 512, (0.92, 0.92, 0.90), 80)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "w12_concrete_nor.jpg", 512, (1, 1, 1), 76)
    bake_jpg(os.path.join(PH_CACHE, "clean_asphalt_diffuse_1k.jpg"), "w12_asphalt.jpg", 512, (0.82, 0.84, 0.86), 80)
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "w12_grass.jpg", 512, (0.72, 0.88, 0.52), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "w12_bark.jpg", 512, (1, 1, 1), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w12_leaf_deep.png", 256, (0.48, 0.78, 0.36))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w12_leaf_sun.png", 256, (0.84, 0.90, 0.42))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "w12_pine.png", 256, (0.26, 0.54, 0.25))

    # 7. 1024x1024 AUTOBAHN GANTRIES, AUTOHOF PYLON, FUEL TOTEM & GOETHESTERN ATLAS (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 244, 246, 255))
    ad = ImageDraw.Draw(atlas)

    AB_BLUE = (18, 86, 168)
    WHITE = (248, 250, 252)
    DARK = (26, 32, 40)
    RED = (196, 28, 34)
    YEL = (246, 204, 22)
    SHELL_RED = (212, 34, 34)
    GOLD = (224, 186, 72)

    # (0..512, 0..256): Authentic German Autobahn Blue Gantry Sign - A 44 Fuldatalbruecke Bergshausen!
    ad.rectangle([0, 0, 512, 256], fill=(*AB_BLUE, 255))
    ad.rectangle([10, 10, 502, 246], outline=(*WHITE, 255), width=8)
    # Autobahn shield '44' + '7'
    ad.rounded_rectangle([28, 28, 104, 82], radius=8, fill=(14, 66, 138, 255), outline=(*WHITE, 255), width=4)
    ad.text((66, 55), "44", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")
    ad.rounded_rectangle([408, 28, 484, 82], radius=8, fill=(14, 66, 138, 255), outline=(*WHITE, 255), width=4)
    ad.text((446, 55), "7", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")
    ad.text((256, 52), "FULDATALBRUECKE", fill=(*WHITE, 255), font=_font(24, True), anchor="mm")
    ad.text((256, 110), "Kassel-Sued  ·  Dortmund", fill=(*WHITE, 255), font=_font(28, True), anchor="mm")
    ad.text((256, 152), "Hannover  ·  Wuerzburg  ·  Eisenach", fill=(*WHITE, 255), font=_font(22, False), anchor="mm")
    # Downward white Autobahn lane arrows
    for ax in (130, 256, 382):
        ad.rectangle([ax - 6, 184, ax + 6, 218], fill=(*WHITE, 255))
        ad.polygon([(ax - 18, 212), (ax + 18, 212), (ax, 236)], fill=(*WHITE, 255))

    # (512..1024, 0..256): Authentic German Autobahn Blue Gantry Sign - A 7 Autohof Lohfeldener Ruessel!
    ad.rectangle([512, 0, 1024, 256], fill=(*AB_BLUE, 255))
    ad.rectangle([522, 10, 1014, 246], outline=(*WHITE, 255), width=8)
    ad.rounded_rectangle([540, 28, 616, 82], radius=8, fill=(14, 66, 138, 255), outline=(*WHITE, 255), width=4)
    ad.text((578, 55), "7", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")
    ad.rounded_rectangle([912, 28, 992, 82], radius=8, fill=(14, 66, 138, 255), outline=(*WHITE, 255), width=4)
    ad.text((952, 55), "49", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")
    ad.text((764, 52), "AUTOHOF KASSEL", fill=(*YEL, 255), font=_font(26, True), anchor="mm")
    ad.text((768, 108), "Lohfeldener Ruessel", fill=(*WHITE, 255), font=_font(30, True), anchor="mm")
    ad.text((768, 152), "Kassel-Mitte  ·  Baunatal  ·  VW Werk", fill=(*WHITE, 255), font=_font(21, False), anchor="mm")
    for ax in (642, 768, 894):
        ad.rectangle([ax - 6, 184, ax + 6, 218], fill=(*WHITE, 255))
        ad.polygon([(ax - 18, 212), (ax + 18, 212), (ax, 236)], fill=(*WHITE, 255))

    # (0..512, 256..384): Autohof Main Building Crimson/White Illuminated Fascia (4:1!)
    ad.rectangle([0, 256, 512, 384], fill=(*RED, 255))
    ad.rectangle([0, 366, 512, 384], fill=(*YEL, 255))
    ad.text((256, 296), "AUTOHOF LOHFELDENER RUESSEL", fill=(*WHITE, 255), font=_font(24, True), anchor="mm")
    ad.text((256, 338), "24H RESTAURANT  ·  SHOP  ·  LKW-PARKPLATZ", fill=(*YEL, 255), font=_font(17, True), anchor="mm")

    # (0..512, 384..512): Fuel Canopy Fascia (Shell/Autohof Yellow-Red-White 4:1!)
    ad.rectangle([0, 384, 512, 512], fill=(*YEL, 255))
    ad.rectangle([0, 482, 512, 512], fill=(*SHELL_RED, 255))
    ad.text((256, 434), "TANKSTELLE  ·  PKW & LKW  ·  24H", fill=(*SHELL_RED, 255), font=_font(24, True), anchor="mm")

    # (512..768, 256..512): Pylon Cube 1 - Autobahn Blue Knife & Fork Restaurant Cube (06_wiki_autohof_kassel_1!)
    ad.rectangle([512, 256, 768, 512], fill=(22, 74, 128, 255))
    ad.rectangle([522, 266, 758, 502], outline=(*WHITE, 255), width=6)
    # Bold stylized crossed fork & knife icon
    ad.line([(572, 464), (708, 304)], fill=(*WHITE, 255), width=18)
    ad.line([(708, 464), (572, 304)], fill=(*WHITE, 255), width=18)
    ad.text((640, 480), "RESTAURANT 24H", fill=(*WHITE, 255), font=_font(20, True), anchor="mm")

    # (768..1024, 256..512): Pylon Cube 2 - Bright Yellow/Red Fuel Shell Emblem Cube!
    ad.rectangle([768, 256, 1024, 512], fill=(238, 238, 234, 255))
    ad.rectangle([778, 266, 1014, 502], outline=(*SHELL_RED, 255), width=8)
    ad.ellipse([816, 296, 976, 456], fill=(*YEL, 255), outline=(*SHELL_RED, 255), width=14)
    ad.text((896, 376), "TANK", fill=(*SHELL_RED, 255), font=_font(38, True), anchor="mm")
    ad.text((896, 476), "DIESEL · AdBlue", fill=(*DARK, 255), font=_font(20, True), anchor="mm")

    # (0..256, 512..768): Pylon Top Beacon - Crimson 'Lohfeldener Ruessel' Crown Cube!
    ad.rectangle([0, 512, 256, 768], fill=(*RED, 255))
    ad.rectangle([10, 522, 246, 758], outline=(*YEL, 255), width=8)
    ad.text((128, 588), "AUTOHOF", fill=(*YEL, 255), font=_font(36, True), anchor="mm")
    ad.text((128, 646), "Lohfeldener", fill=(*WHITE, 255), font=_font(30, True), anchor="mm")
    ad.text((128, 692), "Ruessel", fill=(*WHITE, 255), font=_font(32, True), anchor="mm")

    # (256..512, 512..768): Illuminated LED Fuel Price Totem
    ad.rectangle([256, 512, 512, 768], fill=(18, 24, 34, 255))
    ad.rectangle([264, 520, 504, 760], outline=(*YEL, 255), width=6)
    ad.text((384, 550), "24H TANKSTELLE", fill=(*YEL, 255), font=_font(22, True), anchor="mm")
    for idx_f, (lbl, pr) in enumerate([("DIESEL", "1.61"), ("SUPER E10", "1.72"), ("SUPER E5", "1.78"), ("AdBlue", "0.99")]):
        yy = 598 + idx_f * 40
        ad.text((280, yy), lbl, fill=(*WHITE, 255), font=_font(18, True), anchor="lm")
        ad.text((490, yy), pr, fill=(96, 244, 132, 255), font=_font(22, True), anchor="rm")

    # (512..1024, 512..768): KVG Goethestern / Annastrasse LED DFI Board
    ad.rectangle([512, 512, 1024, 768], fill=(14, 22, 36, 255))
    ad.rectangle([520, 520, 1016, 760], outline=(62, 118, 186, 255), width=5)
    ad.text((768, 550), "KVG GOETHESTERN · ANNASTRASSE", fill=(116, 198, 255, 255), font=_font(21, True), anchor="mm")
    for idx_r, (ln, dest, mins) in enumerate([
        ("4", "Koenigsplatz",  "1 min"),
        ("4", "Druseltal",     "4 min"),
        ("8", "Hessenschanze", "6 min"),
        ("8", "Papierfabrik",  "8 min"),
    ]):
        yy = 598 + idx_r * 38
        ad.text((558, yy), ln, fill=(255, 194, 42, 255), font=_font(22, True), anchor="mm")
        ad.text((752, yy), dest, fill=(255, 214, 72, 255), font=_font(20, False), anchor="mm")
        ad.text((968, yy), mins, fill=(110, 240, 148, 255), font=_font(20, True), anchor="mm")

    # (0..256, 768..1024): German Haltestelle H sign
    ad.rectangle([0, 768, 256, 1024], fill=(*YEL, 255))
    ad.ellipse([22, 790, 234, 1002], fill=(*YEL, 255), outline=(22, 118, 54, 255), width=22)
    ad.text((128, 896), "H", fill=(22, 118, 54, 255), font=_font(132, True), anchor="mm")

    # (256..768, 768..896): Drive-In Burger & Cafe Fascia (4:1)
    ad.rectangle([256, 768, 768, 896], fill=(96, 24, 26, 255))
    ad.rectangle([256, 878, 768, 896], fill=(*YEL, 255))
    ad.text((512, 824), "BURGER & CAFE  ·  DRIVE-IN 24H", fill=(*YEL, 255), font=_font(26, True), anchor="mm")

    # (256..768, 896..1024): Goethestern Cafe / Baeckerei Storefront (4:1)
    ad.rectangle([256, 896, 768, 1024], fill=(48, 36, 30, 255))
    ad.text((512, 960), "GOETHESTERN CAFE  ·  BAECKEREI", fill=(*GOLD, 255), font=_font(25, True), anchor="mm")

    # (768..1024, 768..1024): Red & Cream Striped European Cafe Awning
    for sx in range(768, 1024, 32):
        c_aw = (176, 36, 40, 255) if ((sx - 768) // 32) % 2 == 0 else (244, 238, 224, 255)
        ad.rectangle([sx, 768, sx + 32, 1024], fill=c_aw)

    atlas.save(os.path.join(TEX_DIR, "w12_signage_atlas.png"), optimize=True)
    print(f"[W12-TEX] Generated all Wave 12 baseline-JPEG PBR textures + 1024px atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
