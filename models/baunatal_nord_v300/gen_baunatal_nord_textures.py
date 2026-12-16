# -*- coding: utf-8 -*-
"""
Baseline-JPEG PBR texture and RGBA PNG signage atlas generator for
Baunatal-Nord Connecting Corridor (Parkstadion Baunatal, AquaPark Baunatal,
Heinrich-Nordhoff-Strasse / Altenbauna Corridor, Porschestrasse VW Gateway).

Guarantees strictly baseline JPEG (progressive=False -> 0 SOF2) and compact PNG
(0 WebP) so every GLB stays well under 3.5 MB and loads cleanly via stb_image.

Strictly English/German identifiers, comments, and texture text (ZERO Cyrillic).
"""

import os
import math
import random
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
BAU_TEX = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_textures"

BN_ATLAS_UVS = {}


def _px_uv(x0, y0, x1, y1, size=1024.0, pad=2.0):
    return (
        (x0 + pad) / size,
        1.0 - (y1 - pad) / size,
        (x1 - pad) / size,
        1.0 - (y0 + pad) / size,
    )


def init_bn_atlas_uvs():
    BN_ATLAS_UVS["parkstadion_sign"] = _px_uv(0,   0,   512, 256)
    BN_ATLAS_UVS["aquapark_sign"]    = _px_uv(512, 0,   1024, 256)
    BN_ATLAS_UVS["scoreboard"]       = _px_uv(0,   256, 512, 512)
    BN_ATLAS_UVS["autohaus_sign"]    = _px_uv(512, 256, 1024, 512)
    BN_ATLAS_UVS["sportpark_totem"]  = _px_uv(0,   512, 256, 1024)
    BN_ATLAS_UVS["bus_stop"]         = _px_uv(256, 512, 512, 768)
    BN_ATLAS_UVS["tennishalle_sign"] = _px_uv(256, 768, 512, 1024)
    BN_ATLAS_UVS["shop_facade"]      = _px_uv(512, 512, 1024, 768)
    BN_ATLAS_UVS["garage_glass"]     = _px_uv(512, 768, 1024, 1024)


init_bn_atlas_uvs()


def _font(sz, bold=True):
    from PIL import ImageFont
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _save_baseline_jpg(im, path, quality=82):
    im.convert("RGB").save(path, format="JPEG", quality=quality, progressive=False, optimize=True)


def _height_to_normal(h_arr, strength=2.4):
    from PIL import Image
    gx = (np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h_arr)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def _tileable_noise(sz, rng_np, octaves=(4, 12, 32, 96)):
    from PIL import Image
    acc = np.zeros((sz, sz), dtype=np.float32)
    wsum = 0.0
    for fi, freq in enumerate(octaves):
        w = 0.55 ** fi
        g = rng_np.uniform(0.0, 1.0, size=(freq, freq)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8), "L").resize((sz, sz), Image.BICUBIC)
        acc += (np.array(im, dtype=np.float32) / 255.0) * w
        wsum += w
    return acc / wsum


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    rng_np = np.random.default_rng(3422588)
    S = 512
    n_base = _tileable_noise(S, rng_np, (4, 14, 48, 128))

    # 1. FIFA FOOTBALL PITCH TURF WITH MOWING STRIPES & CRISP WHITE MARKINGS (512x768)
    PW, PH = 512, 768
    yy_p = np.linspace(0, 1, PH)[:, None]
    xx_p = np.linspace(0, 1, PW)[None, :]
    stripes = ((np.floor(yy_p * 18.0) % 2) * 2.0 - 1.0) * 11.0
    n_p = np.array(Image.fromarray((n_base * 255).astype(np.uint8)).resize((PW, PH), Image.BICUBIC), dtype=np.float32) / 255.0
    turf = np.stack([
        58 + stripes * 0.55 + (n_p - 0.5) * 22,
        122 + stripes * 1.15 + (n_p - 0.5) * 26,
        42 + stripes * 0.40 + (n_p - 0.5) * 18,
    ], axis=-1)
    im_pitch = Image.fromarray(np.clip(turf, 18, 210).astype(np.uint8), "RGB")
    pd = ImageDraw.Draw(im_pitch)
    WLINE = (244, 246, 244)
    # Outer touchlines & goal lines (pad 26 px)
    x0, y0, x1, y1 = 28, 28, PW - 28, PH - 28
    pd.rectangle([x0, y0, x1, y1], outline=WLINE, width=4)
    # Halfway line + center circle + spot
    ym = (y0 + y1) // 2
    xm = (x0 + x1) // 2
    pd.line([(x0, ym), (x1, ym)], fill=WLINE, width=4)
    rc = 58
    pd.ellipse([xm - rc, ym - rc, xm + rc, ym + rc], outline=WLINE, width=4)
    pd.ellipse([xm - 5, ym - 5, xm + 5, ym + 5], fill=WLINE)
    # Top & Bottom penalty boxes, 6-yard boxes, penalty spots & arcs
    pw_box, ph_box = 140, 110
    gw_box, gh_box = 66, 38
    pd.rectangle([xm - pw_box, y0, xm + pw_box, y0 + ph_box], outline=WLINE, width=4)
    pd.rectangle([xm - gw_box, y0, xm + gw_box, y0 + gh_box], outline=WLINE, width=4)
    pd.ellipse([xm - 4, y0 + 74 - 4, xm + 4, y0 + 74 + 4], fill=WLINE)
    pd.arc([xm - 48, y0 + 74 - 48, xm + 48, y0 + 74 + 48], start=36, end=144, fill=WLINE, width=4)
    pd.rectangle([xm - pw_box, y1 - ph_box, xm + pw_box, y1], outline=WLINE, width=4)
    pd.rectangle([xm - gw_box, y1 - gh_box, xm + gw_box, y1], outline=WLINE, width=4)
    pd.ellipse([xm - 4, y1 - 74 - 4, xm + 4, y1 - 74 + 4], fill=WLINE)
    pd.arc([xm - 48, y1 - 74 - 48, xm + 48, y1 - 74 + 48], start=216, end=324, fill=WLINE, width=4)
    _save_baseline_jpg(im_pitch, os.path.join(TEX_DIR, "bn_pitch_turf.jpg"), 86)

    # 2. RED 8-LANE TARTAN ATHLETICS TRACK (brick-red rubber + white lane lines)
    tar = np.stack([
        172 + (n_base - 0.5) * 26 + rng_np.normal(0, 6.0, (S, S)),
        76 + (n_base - 0.5) * 18 + rng_np.normal(0, 4.0, (S, S)),
        62 + (n_base - 0.5) * 16 + rng_np.normal(0, 4.0, (S, S)),
    ], axis=-1)
    # 8 crisp white lane dividers across U (X axis)
    for lx in range(0, S, 64):
        tar[:, lx:lx + 3, :] = np.array([238, 240, 242])
    tar[:, S - 3:S, :] = np.array([238, 240, 242])
    _save_baseline_jpg(Image.fromarray(np.clip(tar, 20, 250).astype(np.uint8)), os.path.join(TEX_DIR, "bn_tartan_track.jpg"), 84)

    # 3. RED-CLAY TENNIS COURT (Ascheplatz with white lines)
    clay = np.stack([
        186 + (n_base - 0.5) * 32,
        96 + (n_base - 0.5) * 24,
        66 + (n_base - 0.5) * 20,
    ], axis=-1)
    im_tc = Image.fromarray(np.clip(clay, 30, 240).astype(np.uint8), "RGB")
    td = ImageDraw.Draw(im_tc)
    td.rectangle([52, 42, S - 52, S - 42], outline=(245, 245, 242), width=4)
    td.rectangle([92, 42, S - 92, S - 42], outline=(245, 245, 242), width=3)
    td.line([(92, 138), (S - 92, 138)], fill=(245, 245, 242), width=3)
    td.line([(92, S - 138), (S - 92, S - 138)], fill=(245, 245, 242), width=3)
    td.line([(S // 2, 138), (S // 2, S - 138)], fill=(245, 245, 242), width=3)
    td.line([(46, S // 2), (S - 46, S // 2)], fill=(220, 224, 228), width=5)
    _save_baseline_jpg(im_tc, os.path.join(TEX_DIR, "bn_clay_tennis.jpg"), 84)

    # 4. CRYSTAL-TURQUOISE SWIMMING POOL WATER WITH CAUSTIC RIPPLES & LANE LINES
    xx = np.linspace(0, 2 * math.pi, S, endpoint=False)
    yy = np.linspace(0, 2 * math.pi, S, endpoint=False)
    X, Y = np.meshgrid(xx, yy)
    caustic = 0.5 + 0.5 * np.sin(X * 6 + np.sin(Y * 5) * 1.4) * np.cos(Y * 7 + np.cos(X * 4) * 1.3)
    wat = np.stack([
        34 + caustic * 46 + n_base * 22,
        178 + caustic * 44 + n_base * 18,
        222 + caustic * 28 + n_base * 12,
    ], axis=-1)
    # 6 dark-blue underwater tile lane stripes
    for lx in range(42, S, 84):
        wat[32:S - 32, lx:lx + 6, 0] *= 0.45
        wat[32:S - 32, lx:lx + 6, 1] *= 0.55
        wat[32:S - 32, lx:lx + 6, 2] *= 0.72
    _save_baseline_jpg(Image.fromarray(np.clip(wat, 10, 255).astype(np.uint8)), os.path.join(TEX_DIR, "bn_pool_water.jpg"), 84)

    # 5. HESSIAN STUCCO PLASTERS (Cream, Warm Ochre, Cool Light Grey) + Normal Map
    grit = rng_np.normal(0.0, 4.5, (S, S, 1)).astype(np.float32)
    for fname, base_rgb in [
        ("bn_stucco_cream.jpg", (228, 222, 208)),
        ("bn_stucco_ochre.jpg", (224, 200, 152)),
        ("bn_stucco_grey.jpg",  (196, 200, 204)),
    ]:
        st = np.stack([
            base_rgb[0] + (n_base - 0.5) * 18,
            base_rgb[1] + (n_base - 0.5) * 18,
            base_rgb[2] + (n_base - 0.5) * 18,
        ], axis=-1) + grit
        _save_baseline_jpg(Image.fromarray(np.clip(st, 40, 248).astype(np.uint8)), os.path.join(TEX_DIR, fname), 82)
    _save_baseline_jpg(_height_to_normal((n_base * 0.65 + rng_np.uniform(0, 0.35, (S, S))).astype(np.float32), 1.4),
                       os.path.join(TEX_DIR, "bn_stucco_nor.jpg"), 76)

    # 6. GERMAN INTERLOCKING CLAY ROOF TILES & ANTHRACITE SLATE ROOF TILES + Normal Map
    wave_x = 0.5 + 0.5 * np.sin(X * 18.0)
    step_y = ((Y / (2 * math.pi)) * 16.0) % 1.0
    tile_h = (wave_x * 0.45 + (1.0 - step_y) * 0.55).astype(np.float32)
    shade_t = 0.80 + 0.28 * tile_h
    clay_r = np.stack([
        (168 + (n_base - 0.5) * 28) * shade_t,
        (78 + (n_base - 0.5) * 18) * shade_t,
        (54 + (n_base - 0.5) * 14) * shade_t,
    ], axis=-1)
    _save_baseline_jpg(Image.fromarray(np.clip(clay_r, 24, 230).astype(np.uint8)), os.path.join(TEX_DIR, "bn_roof_clay.jpg"), 82)
    slate_r = np.stack([
        (68 + (n_base - 0.5) * 16) * shade_t,
        (72 + (n_base - 0.5) * 16) * shade_t,
        (78 + (n_base - 0.5) * 16) * shade_t,
    ], axis=-1)
    _save_baseline_jpg(Image.fromarray(np.clip(slate_r, 20, 140).astype(np.uint8)), os.path.join(TEX_DIR, "bn_roof_slate.jpg"), 82)
    _save_baseline_jpg(_height_to_normal(tile_h, 2.8), os.path.join(TEX_DIR, "bn_roof_nor.jpg"), 76)

    # 7. ROOFTOP PV SOLAR ARRAY
    pv = np.zeros((S, S, 3), dtype=np.float32)
    pv[:, :, 0] = 20 + n_base * 10
    pv[:, :, 1] = 32 + n_base * 14
    pv[:, :, 2] = 56 + n_base * 22
    for xc in range(0, S, 16):
        pv[:, xc:xc + 1, :] = (95, 110, 130)
    for yc in range(0, S, 32):
        pv[yc:yc + 1, :, :] = (95, 110, 130)
    for xf in range(0, S, 128):
        pv[:, xf:xf + 4, :] = (176, 184, 192)
    for yf in range(0, S, 128):
        pv[yf:yf + 4, :, :] = (176, 184, 192)
    _save_baseline_jpg(Image.fromarray(np.clip(pv, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "bn_solar_pv.jpg"), 84)

    # 8. CONCRETE, ASPHALT, GRASS, BARK, FOLIAGE (strictly baseline JPEG & RGBA PNG!)
    def bake_jpg(src_p, dst_name, size=512, tint=(1.0, 1.0, 1.0), quality=80):
        if not os.path.exists(src_p):
            return False
        im = Image.open(src_p).convert("RGB").resize((size, size), Image.LANCZOS)
        if tint != (1.0, 1.0, 1.0):
            arr = np.array(im, dtype=np.float32)
            arr[:, :, 0] *= tint[0]; arr[:, :, 1] *= tint[1]; arr[:, :, 2] *= tint[2]
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        _save_baseline_jpg(im, os.path.join(TEX_DIR, dst_name), quality)
        return True

    def bake_alpha(src_p, dst_name, size=384, tint=(1.0, 1.0, 1.0)):
        if not os.path.exists(src_p):
            return False
        im = Image.open(src_p).convert("RGBA").resize((size, size), Image.LANCZOS)
        arr = np.array(im, dtype=np.float32)
        arr[:, :, 0] *= tint[0]; arr[:, :, 1] *= tint[1]; arr[:, :, 2] *= tint[2]
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(TEX_DIR, dst_name), optimize=True)
        return True

    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "bn_concrete.jpg", 512, (0.95, 0.95, 0.93), 80)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "bn_concrete_nor.jpg", 512, (1, 1, 1), 76)
    bake_jpg(os.path.join(PH_CACHE, "clean_asphalt_diffuse_1k.jpg"), "bn_asphalt.jpg", 512, (0.84, 0.85, 0.87), 80)
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "bn_grass.jpg", 512, (0.74, 0.90, 0.54), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "bn_bark.jpg", 512, (1, 1, 1), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "bn_leaf_deep.png", 256, (0.60, 0.86, 0.40))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "bn_leaf_sun.png", 256, (0.90, 0.95, 0.46))

    # 9. CRISP 1024x1024 BAUNATAL-NORD SIGNAGE & STOREFRONT ATLAS (RGBA PNG)
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 245, 248, 255))
    ad = ImageDraw.Draw(atlas)

    ORANGE = (224, 92, 18)
    DARK = (32, 38, 46)
    WHITE = (248, 250, 252)
    AQUA = (0, 148, 198)
    NAVY = (10, 42, 98)
    RED = (196, 30, 38)
    YELLOW = (240, 196, 22)

    # (0..512, 0..256): PARKSTADION BAUNATAL entrance header
    ad.rectangle([0, 0, 512, 256], fill=(*ORANGE, 255))
    ad.rectangle([0, 0, 512, 26], fill=(*DARK, 255))
    ad.rectangle([0, 230, 512, 256], fill=(*DARK, 255))
    ad.text((256, 98), "PARKSTADION", fill=(*WHITE, 255), font=_font(54, True), anchor="mm")
    ad.text((256, 174), "BAUNATAL · KSV BAUNATAL", fill=(*DARK, 255), font=_font(28, True), anchor="mm")

    # (512..1024, 0..256): AQUAPARK BAUNATAL fascia banner
    ad.rectangle([512, 0, 1024, 256], fill=(*AQUA, 255))
    ad.rectangle([512, 0, 1024, 24], fill=(*RED, 255))
    ad.rectangle([512, 212, 1024, 256], fill=(*NAVY, 255))
    ad.text((768, 96), "AQUAPARK", fill=(*WHITE, 255), font=_font(60, True), anchor="mm")
    ad.text((768, 166), "BAUNATAL · ERLEBNISBAD", fill=(*WHITE, 255), font=_font(26, True), anchor="mm")
    ad.text((768, 234), "SCHWIMMEN · SAUNA · WELLNESS", fill=(180, 230, 255, 255), font=_font(18, True), anchor="mm")

    # (0..512, 256..512): Stadium LED Scoreboard
    ad.rectangle([0, 256, 512, 512], fill=(16, 20, 24, 255))
    ad.rectangle([10, 266, 502, 502], outline=(90, 98, 108, 255), width=6)
    ad.text((256, 304), "PARKSTADION BAUNATAL", fill=(255, 168, 32, 255), font=_font(24, True), anchor="mm")
    ad.text((102, 382), "BAUNATAL", fill=(*WHITE, 255), font=_font(22, True), anchor="mm")
    ad.text((256, 382), "2 : 0", fill=(255, 218, 40, 255), font=_font(44, True), anchor="mm")
    ad.text((412, 382), "KASSEL", fill=(*WHITE, 255), font=_font(22, True), anchor="mm")
    ad.text((256, 456), "74:12  ·  HESSENLIGA", fill=(110, 232, 140, 255), font=_font(24, True), anchor="mm")

    # (512..1024, 256..512): AUTOHAUS BAUNATAL dealership fascia
    ad.rectangle([512, 256, 1024, 512], fill=(*WHITE, 255))
    ad.rectangle([512, 256, 1024, 282], fill=(*NAVY, 255))
    ad.rectangle([512, 486, 1024, 512], fill=(*NAVY, 255))
    ad.text((768, 344), "AUTOHAUS BAUNATAL", fill=(*NAVY, 255), font=_font(38, True), anchor="mm")
    ad.text((768, 402), "VW · AUDI · SEAT · CUPRA", fill=(42, 92, 168, 255), font=_font(26, True), anchor="mm")
    ad.text((768, 450), "NEUWAGEN · SERVICE · PORSCHESTR.", fill=(76, 84, 96, 255), font=_font(20, True), anchor="mm")

    # (0..256, 512..1024): Vertical Sportpark Baunatal directional totem
    ad.rectangle([0, 512, 256, 1024], fill=(*DARK, 255))
    ad.rectangle([8, 520, 248, 628], fill=(*AQUA, 255))
    ad.text((128, 560), "SPORTPARK", fill=(*WHITE, 255), font=_font(30, True), anchor="mm")
    ad.text((128, 600), "BAUNATAL", fill=(*WHITE, 255), font=_font(26, True), anchor="mm")
    for idx_i, (lbl, col_b) in enumerate([
        ("PARKSTADION", ORANGE), ("AQUAPARK", AQUA), ("RUNDSPORTHALLE", RED), ("TENNISPARK", (62, 148, 72))
    ]):
        yy = 650 + idx_i * 88
        ad.rectangle([16, yy, 240, yy + 68], fill=(*col_b, 255))
        ad.text((128, yy + 34), lbl, fill=(*WHITE, 255), font=_font(18, True), anchor="mm")

    # (256..512, 512..768): German Haltestelle H sign
    ad.rectangle([256, 512, 512, 768], fill=(*YELLOW, 255))
    ad.ellipse([278, 534, 490, 746], fill=(*YELLOW, 255), outline=(22, 118, 54, 255), width=22)
    ad.text((384, 640), "H", fill=(22, 118, 54, 255), font=_font(132, True), anchor="mm")

    # (256..512, 768..1024): Tennishalle Baunatal sign
    ad.rectangle([256, 768, 512, 1024], fill=(166, 72, 46, 255))
    ad.rectangle([264, 776, 504, 1016], outline=(*WHITE, 255), width=6)
    ad.text((384, 868), "TENNISPARK", fill=(*WHITE, 255), font=_font(30, True), anchor="mm")
    ad.text((384, 924), "BAUNATAL", fill=(*YELLOW, 255), font=_font(30, True), anchor="mm")

    # (512..1024, 512..768): German Neighborhood Retail Storefront (Altenbauna / Heinrich-Nordhoff!)
    ad.rectangle([512, 512, 1024, 768], fill=(232, 228, 220, 255))
    ad.rectangle([512, 512, 1024, 578], fill=(42, 54, 70, 255))
    ad.text((768, 546), "BAECKEREI · CAFE · MARKT ALTENBAUNA", fill=(*WHITE, 255), font=_font(22, True), anchor="mm")
    for gx in (528, 650, 772, 894):
        ad.rectangle([gx, 594, gx + 108, 750], fill=(38, 54, 70, 255), outline=(190, 194, 198, 255), width=5)

    # (512..1024, 768..1024): Modern Glazed Automotive Service Workshop Sectional Door
    ad.rectangle([512, 768, 1024, 1024], fill=(64, 70, 78, 255))
    for py in range(784, 1016, 46):
        ad.rectangle([528, py, 1008, py + 40], fill=(168, 174, 182, 255), outline=(44, 48, 54, 255), width=3)
        if py in (830, 876):
            for gx in range(542, 920, 92):
                ad.rectangle([gx, py + 6, gx + 76, py + 34], fill=(28, 42, 58, 255))

    atlas.save(os.path.join(TEX_DIR, "bn_signage_atlas.png"), optimize=True)
    print(f"[BN-TEX] Generated all baseline-JPEG PBR textures + 1024px signage atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
