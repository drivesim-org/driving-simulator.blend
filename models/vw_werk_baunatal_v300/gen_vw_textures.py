# -*- coding: utf-8 -*-
"""
Procedural and photo-blended PBR texture + signage atlas generator for
Volkswagen Werk Kassel (Baunatal, Dr.-Rudolf-Leiding-Platz 1).

Generates compact baseline JPEG and RGBA PNG textures (zero WebP) so every
modular sector GLB stays well below 3.2 MB while preserving razor-sharp
architectural detail.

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

# Atlas UV helper (1024x1024 image, pixel y=0 at top -> Blender v=1 at top)
ATLAS_UVS = {}


def _px_uv(x0, y0, x1, y1, size=1024.0, pad=2.0):
    return (
        (x0 + pad) / size,
        1.0 - (y1 - pad) / size,
        (x1 - pad) / size,
        1.0 - (y0 + pad) / size,
    )


def init_atlas_uvs():
    # Top-left: Iconic circular VW emblem (blue disc + crisp white VW logo)
    ATLAS_UVS["vw_logo_blue"]  = _px_uv(0,   0,   512, 512)
    # Top-right: VOLKSWAGEN Werk Kassel header banner (white bg, deep VW blue text)
    ATLAS_UVS["vw_wordmark"]   = _px_uv(512, 0,   1024, 256)
    # Upper-mid-right: Original Teile Center OTC signage
    ATLAS_UVS["vw_otc_sign"]   = _px_uv(512, 256, 1024, 512)
    # Row 2 (y=512..768): Hall numbers & Gate signs (4 columns x 2 sub-rows = 8 signs)
    ATLAS_UVS["halle_1"]       = _px_uv(0,   512, 256, 640)
    ATLAS_UVS["halle_2"]       = _px_uv(256, 512, 512, 640)
    ATLAS_UVS["halle_3"]       = _px_uv(512, 512, 768, 640)
    ATLAS_UVS["halle_4"]       = _px_uv(768, 512, 1024, 640)
    ATLAS_UVS["halle_6"]       = _px_uv(0,   640, 256, 768)
    ATLAS_UVS["tor_1"]         = _px_uv(256, 640, 512, 768)
    ATLAS_UVS["tor_2"]         = _px_uv(512, 640, 768, 768)
    ATLAS_UVS["park_nord"]     = _px_uv(768, 640, 1024, 768)
    # Row 3 (y=768..1024): Sectional dock door, HI-CUBE railcar side, StVO signs, VW flag
    ATLAS_UVS["dock_door"]     = _px_uv(0,   768, 256, 1024)
    ATLAS_UVS["railcar_hicube"]= _px_uv(256, 768, 640, 896)
    ATLAS_UVS["railcar_blue"]  = _px_uv(256, 896, 640, 1024)
    ATLAS_UVS["stvo_no_truck"] = _px_uv(640, 768, 768, 896)
    ATLAS_UVS["stvo_no_uturn"] = _px_uv(768, 768, 896, 896)
    ATLAS_UVS["stvo_werk_frei"]= _px_uv(640, 896, 896, 1024)
    ATLAS_UVS["vw_flag"]       = _px_uv(896, 768, 1024, 1024)


init_atlas_uvs()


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


def height_to_normal(h_arr, strength=2.4):
    from PIL import Image
    gx = (np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(h_arr)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def tileable_noise(sz, rng_np, octaves=(4, 12, 32, 96)):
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


def draw_vw_emblem(img_rgba, cx, cy, radius, bg_rgb=(0, 38, 100), fg_rgb=(244, 247, 252)):
    """Draws a razor-sharp supersampled geometric circular VW emblem."""
    from PIL import Image, ImageDraw
    ss = 4
    S = int(radius * 2 * ss + 16)
    tmp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    c = S * 0.5
    R = radius * ss

    # Outer deep VW blue disc + crisp white metallic border ring
    d.ellipse([c - R, c - R, c + R, c + R], fill=(*bg_rgb, 255))
    r_ring_out = R * 0.94
    r_ring_in = R * 0.855
    d.ellipse([c - r_ring_out, c - r_ring_out, c + r_ring_out, c + r_ring_out], fill=(*fg_rgb, 255))
    d.ellipse([c - r_ring_in, c - r_ring_in, c + r_ring_in, c + r_ring_in], fill=(*bg_rgb, 255))

    # Crisp geometric V (upper) and W (lower) strokes matching official VW proportions
    w_s = int(R * 0.115)
    # Upper V: from (-0.43R, -0.78R) down to (0, -0.04R) up to (+0.43R, -0.78R)
    v_pts = [(c - 0.42 * R, c - 0.77 * R), (c, c - 0.04 * R), (c + 0.42 * R, c - 0.77 * R)]
    d.line(v_pts, fill=(*fg_rgb, 255), width=w_s, joint="curve")

    # Lower W: left leg from (-0.70R, -0.52R) -> (-0.30R, +0.76R) -> (0, +0.10R) -> (+0.30R, +0.76R) -> (+0.70R, -0.52R)
    w_pts = [
        (c - 0.71 * R, c - 0.51 * R),
        (c - 0.29 * R, c + 0.77 * R),
        (c,            c + 0.11 * R),
        (c + 0.29 * R, c + 0.77 * R),
        (c + 0.71 * R, c - 0.51 * R),
    ]
    d.line(w_pts, fill=(*fg_rgb, 255), width=w_s, joint="curve")

    # Clean horizontal gap bar between V tip and W center apex
    d.rectangle([c - 0.22 * R, c - 0.025 * R, c + 0.22 * R, c + 0.045 * R], fill=(*bg_rgb, 255))

    # Re-stamp crisp outer ring clip so line ends merge seamlessly into circle ring!
    ring_mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(ring_mask)
    md.ellipse([c - r_ring_out, c - r_ring_out, c + r_ring_out, c + r_ring_out], fill=255)
    ring_clip = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ring_clip.paste(tmp, (0, 0), ring_mask)
    # Draw smooth outer blue halo + white ring on top
    rd = ImageDraw.Draw(ring_clip)
    rd.ellipse([c - R, c - R, c + R, c + R], outline=(*bg_rgb, 255), width=max(4, int(R * 0.065)))
    rd.ellipse([c - r_ring_out, c - r_ring_out, c + r_ring_out, c + r_ring_out], outline=(*fg_rgb, 255), width=max(4, int(R * 0.088)))

    down = ring_clip.resize((int(S / ss), int(S / ss)), Image.LANCZOS)
    ox = int(cx - down.width * 0.5)
    oy = int(cy - down.height * 0.5)
    img_rgba.alpha_composite(down, (ox, oy))


def generate_all_textures():
    from PIL import Image, ImageDraw
    os.makedirs(TEX_DIR, exist_ok=True)
    rng_np = np.random.default_rng(3422501)
    rng = random.Random(3422501)

    S = 512

    # ------------------------------------------------------------------
    # 1. WARM RED-BROWN HESSIAN KLINKER BRICK (Nordrandbau & Kraftwerk!)
    # ------------------------------------------------------------------
    brick = np.zeros((S, S, 3), dtype=np.float32)
    bh = np.full((S, S), 0.78, dtype=np.float32)
    rows = 16
    cols = 8
    rh = S // rows
    cw = S // cols
    mortar_col = np.array([154.0, 146.0, 136.0], dtype=np.float32)
    n_b = tileable_noise(S, rng_np, (6, 20, 64))
    brick[:, :] = mortar_col
    bh[:, :] = 0.25
    for r in range(rows):
        off_x = (cw // 2) if (r % 2 == 1) else 0
        y0 = r * rh + 2
        y1 = (r + 1) * rh - 1
        for c in range(cols + 1):
            x0 = (c * cw + off_x) % S
            # Pick warm terracotta / burnt sienna / dark red-brown Klinker variation
            tone = rng.uniform(0.84, 1.14)
            shift = rng.uniform(-10.0, 10.0)
            col = np.array([
                min(220, max(92, 148 * tone + shift)),
                min(135, max(48, 72 * tone + shift * 0.5)),
                min(108, max(38, 56 * tone + shift * 0.3)),
            ], dtype=np.float32)
            for dx in range(2, cw - 1):
                px = (x0 + dx) % S
                brick[y0:y1, px] = col
                bh[y0:y1, px] = 0.80 + (n_b[y0:y1, px] - 0.5) * 0.14
    brick = np.clip(brick * (0.90 + 0.18 * n_b[:, :, None]) + rng_np.normal(0, 3.2, (S, S, 1)), 25, 235)
    Image.fromarray(brick.astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "vw_klinker_brick.jpg"), quality=84)
    height_to_normal(bh, strength=2.6).save(os.path.join(TEX_DIR, "vw_klinker_brick_nor.jpg"), quality=78)

    # ------------------------------------------------------------------
    # 2. CORRUGATED INDUSTRIAL TRAPEZBLECH CLADDING (Light Grey, Dark Charcoal, Clean White)
    # ------------------------------------------------------------------
    xx = np.linspace(0, 1, S, endpoint=False)
    yy = np.linspace(0, 1, S, endpoint=False)
    X, Y = np.meshgrid(xx, yy)
    # Sharp trapezoidal vertical ribs (32 ribs per tile) + subtle horizontal sheet joint every 1/4 height
    phase = (X * 32.0) % 1.0
    trap = np.clip(np.minimum(phase * 5.0, (1.0 - phase) * 5.0), 0.0, 1.0)
    # Slightly flatten tops and valleys for authentic Trapezblech profile
    trap = np.where(phase < 0.18, 0.0, np.where(phase < 0.30, (phase - 0.18) / 0.12,
           np.where(phase < 0.70, 1.0, np.where(phase < 0.82, (0.82 - phase) / 0.12, 0.0))))
    h_trap = trap.astype(np.float32)
    # Horizontal panel overlap seam lines
    seam = np.zeros_like(h_trap)
    for sy in (0, 128, 256, 384):
        seam[sy:sy + 2, :] = 1.0
    h_trap_n = np.clip(h_trap * 0.85 - seam * 0.25, 0.0, 1.0)
    n_m = tileable_noise(S, rng_np, (4, 14, 48))

    # Light-grey cool industrial siding (Halle 1-4 walls, matching 13_sv_west_halle1_rail!)
    shade_l = 0.88 + 0.16 * trap - 0.10 * seam
    arr_l = np.stack([
        (178 + (n_m - 0.5) * 14) * shade_l,
        (181 + (n_m - 0.5) * 14) * shade_l,
        (183 + (n_m - 0.5) * 14) * shade_l,
    ], axis=-1)
    Image.fromarray(np.clip(arr_l, 40, 240).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_trapezblech_light.jpg"), quality=84
    )
    # Dark charcoal-anthracite siding (stair towers & industrial trims)
    arr_d = np.stack([
        (64 + (n_m - 0.5) * 10) * shade_l,
        (68 + (n_m - 0.5) * 10) * shade_l,
        (74 + (n_m - 0.5) * 10) * shade_l,
    ], axis=-1)
    Image.fromarray(np.clip(arr_d, 20, 130).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_trapezblech_dark.jpg"), quality=84
    )
    # Bright crisp off-white ribbed cladding (OTC 1 silos & Kraftwerk white annex)
    arr_w = np.stack([
        (224 + (n_m - 0.5) * 10) * shade_l,
        (226 + (n_m - 0.5) * 10) * shade_l,
        (229 + (n_m - 0.5) * 10) * shade_l,
    ], axis=-1)
    Image.fromarray(np.clip(arr_w, 90, 248).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_trapezblech_white.jpg"), quality=84
    )
    height_to_normal(h_trap_n, strength=3.0).save(os.path.join(TEX_DIR, "vw_trapezblech_nor.jpg"), quality=78)

    # ------------------------------------------------------------------
    # 3. SAWTOOTH METAL ROOF DECKING & WEATHERED FOUNDRY ROOF
    # ------------------------------------------------------------------
    n_r = tileable_noise(S, rng_np, (4, 16, 48, 128))
    rib_r = 0.5 + 0.5 * np.sin(X * 2.0 * math.pi * 24.0)
    arr_roof = np.stack([
        (158 + (n_r - 0.5) * 34) * (0.93 + 0.09 * rib_r),
        (161 + (n_r - 0.5) * 32) * (0.93 + 0.09 * rib_r),
        (164 + (n_r - 0.5) * 30) * (0.93 + 0.09 * rib_r),
    ], axis=-1)
    Image.fromarray(np.clip(arr_roof, 55, 225).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_sawtooth_roof.jpg"), quality=82
    )
    height_to_normal((rib_r * 0.55 + n_r * 0.25).astype(np.float32), strength=2.2).save(
        os.path.join(TEX_DIR, "vw_sawtooth_roof_nor.jpg"), quality=76
    )

    # Warm weathered concrete/bitumen roof for Halle 6 (Giesserei) & Kraftwerk flat roofs
    arr_f = np.stack([
        142 + (n_r - 0.5) * 44,
        136 + (n_r - 0.5) * 40,
        126 + (n_r - 0.5) * 38,
    ], axis=-1)
    # Subtle tar-felt panel seams
    for gpos in range(0, S, 64):
        arr_f[gpos:gpos + 2, :, :] *= 0.82
    Image.fromarray(np.clip(arr_f, 45, 215).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_foundry_roof.jpg"), quality=82
    )

    # Bright white TPO membrane roof with dense rectangular skylight grid (OTC 1, matching 05_sat_otc1_east!)
    arr_otc = np.stack([
        226 + (n_r - 0.5) * 16,
        228 + (n_r - 0.5) * 15,
        229 + (n_r - 0.5) * 15,
    ], axis=-1)
    for gpos in range(0, S, 64):
        arr_otc[:, gpos:gpos + 2, :] *= 0.90
        arr_otc[gpos:gpos + 2, :, :] *= 0.90
    # Crisp rectangular bluish-grey skylight domes recessed in grid cells
    for ry in range(16, S, 64):
        for rx in range(12, S, 64):
            arr_otc[ry:ry + 28, rx:rx + 40, 0] = 132
            arr_otc[ry:ry + 28, rx:rx + 40, 1] = 148
            arr_otc[ry:ry + 28, rx:rx + 40, 2] = 166
            arr_otc[ry + 3:ry + 25, rx + 3:rx + 37, 0] = 164
            arr_otc[ry + 3:ry + 25, rx + 3:rx + 37, 1] = 178
            arr_otc[ry + 3:ry + 25, rx + 3:rx + 37, 2] = 192
    Image.fromarray(np.clip(arr_otc, 40, 248).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_otc_roof_white.jpg"), quality=84
    )

    # ------------------------------------------------------------------
    # 4. ROOFTOP PHOTOVOLTAIC SOLAR ARRAY (Halle 4 SE & OTC 1 East!)
    # ------------------------------------------------------------------
    pv = np.zeros((S, S, 3), dtype=np.float32)
    pv_h = np.full((S, S), 0.72, dtype=np.float32)
    # Deep monocrystalline dark navy/charcoal blue silicon cells
    pv[:, :, 0] = 18 + n_r * 10
    pv[:, :, 1] = 28 + n_r * 14
    pv[:, :, 2] = 48 + n_r * 22
    # Thin silver cell grid (16x8 subcells per panel)
    for x_c in range(0, S, 16):
        pv[:, x_c:x_c + 1, :] = np.array([95, 110, 130])
    for y_c in range(0, S, 32):
        pv[y_c:y_c + 1, :, :] = np.array([95, 110, 130])
    # Bold aluminum module frames (4x4 panels per tile)
    for x_f in range(0, S, 128):
        pv[:, x_f:x_f + 4, :] = np.array([175, 182, 190])
        pv_h[:, x_f:x_f + 4] = 0.92
    for y_f in range(0, S, 128):
        pv[y_f:y_f + 4, :, :] = np.array([175, 182, 190])
        pv_h[y_f:y_f + 4, :] = 0.92
    Image.fromarray(np.clip(pv, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_solar_pv.jpg"), quality=84
    )
    height_to_normal(pv_h, strength=1.8).save(os.path.join(TEX_DIR, "vw_solar_pv_nor.jpg"), quality=76)

    # ------------------------------------------------------------------
    # 5. ARCHITECTURAL CONCRETE, ASPHALT, BALLAST, GRASS, FOLIAGE
    # ------------------------------------------------------------------
    def bake_jpg(src_path, dst_name, size=512, tint=(1.0, 1.0, 1.0), quality=82):
        if not os.path.exists(src_path):
            return False
        im = Image.open(src_path).convert("RGB").resize((size, size), Image.LANCZOS)
        if tint != (1.0, 1.0, 1.0):
            arr = np.array(im, dtype=np.float32)
            arr[:, :, 0] *= tint[0]
            arr[:, :, 1] *= tint[1]
            arr[:, :, 2] *= tint[2]
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        im.save(os.path.join(TEX_DIR, dst_name), quality=quality)
        return True

    def bake_alpha(src_path, dst_name, size=384, tint=(1.0, 1.0, 1.0)):
        if not os.path.exists(src_path):
            return False
        im = Image.open(src_path).convert("RGBA").resize((size, size), Image.LANCZOS)
        arr = np.array(im, dtype=np.float32)
        arr[:, :, 0] *= tint[0]
        arr[:, :, 1] *= tint[1]
        arr[:, :, 2] *= tint[2]
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(
            os.path.join(TEX_DIR, dst_name), optimize=True
        )
        return True

    if not bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_diffuse_1k.jpg"), "vw_concrete_slab.jpg", 512, (0.94, 0.94, 0.92), 82):
        arr_c = np.stack([165 + (n_r - 0.5) * 28] * 3, axis=-1)
        Image.fromarray(np.clip(arr_c, 80, 225).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "vw_concrete_slab.jpg"), quality=82)
    bake_jpg(os.path.join(PH_CACHE, "concrete_floor_02_nor_gl_1k.jpg"), "vw_concrete_nor.jpg", 512, (1, 1, 1), 76)

    if not bake_jpg(os.path.join(PH_CACHE, "clean_asphalt_diffuse_1k.jpg"), "vw_asphalt_yard.jpg", 512, (0.84, 0.85, 0.87), 82):
        arr_a = np.stack([88 + (n_r - 0.5) * 24] * 3, axis=-1)
        Image.fromarray(np.clip(arr_a, 45, 145).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "vw_asphalt_yard.jpg"), quality=82)
    bake_jpg(os.path.join(PH_CACHE, "clean_asphalt_nor_gl_1k.jpg"), "vw_asphalt_nor.jpg", 512, (1, 1, 1), 76)

    # Realistic light-grey German crushed granite railway track ballast
    bal_arr = np.stack([
        136 + (n_r - 0.5) * 46,
        134 + (n_r - 0.5) * 44,
        130 + (n_r - 0.5) * 42,
    ], axis=-1) + rng_np.normal(0, 14.0, (S, S, 1)).astype(np.float32)
    # Subtle sleeper/tie shadow stripes every 32 px
    for sy in range(0, S, 32):
        bal_arr[sy:sy + 7, :, :] *= 0.78
    Image.fromarray(np.clip(bal_arr, 40, 215).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "vw_rail_ballast.jpg"), quality=82
    )
    height_to_normal((n_r * 0.65 + rng_np.uniform(0, 0.35, (S, S))).astype(np.float32), strength=2.2).save(
        os.path.join(TEX_DIR, "vw_rail_ballast_nor.jpg"), quality=76
    )
    bake_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "vw_grass_verge.jpg", 512, (0.74, 0.90, 0.54), 80)
    bake_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "vw_bark.jpg", 512, (1.0, 1.0, 1.0), 80)
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "vw_leaf_deep.png", 384, (0.62, 0.86, 0.40))
    bake_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "vw_leaf_sun.png", 384, (0.90, 0.94, 0.44))

    # ------------------------------------------------------------------
    # 6. CRISP 1024x1024 VOLKSWAGEN BRAND, HALL, GATE, DOCK & RAIL ATLAS
    # ------------------------------------------------------------------
    A = 1024
    atlas = Image.new("RGBA", (A, A), (242, 245, 249, 255))
    ad = ImageDraw.Draw(atlas)

    VW_NAVY = (0, 34, 92)
    VW_BLUE = (0, 68, 148)
    WHITE = (246, 249, 253)
    RED_DE = (196, 28, 34)
    YELLOW_H = (232, 184, 24)
    DARK_G = (38, 44, 52)

    # Cell (0..512, 0..512): Circular VW Emblem on crisp VW blue square background
    ad.rectangle([0, 0, 512, 512], fill=(*VW_NAVY, 255))
    draw_vw_emblem(atlas, 256, 256, 224, bg_rgb=VW_BLUE, fg_rgb=WHITE)

    # Cell (512..1024, 0..256): VOLKSWAGEN Werk Kassel Facade Banner
    ad.rectangle([512, 0, 1024, 256], fill=(*WHITE, 255))
    ad.rectangle([512, 0, 1024, 22], fill=(*VW_BLUE, 255))
    ad.rectangle([512, 234, 1024, 256], fill=(*VW_BLUE, 255))
    f_vw = _font(54, True)
    f_sub = _font(28, True)
    ad.text((768, 96), "VOLKSWAGEN", fill=(*VW_NAVY, 255), font=f_vw, anchor="mm")
    ad.text((768, 174), "WERK KASSEL · BAUNATAL", fill=(*VW_BLUE, 255), font=f_sub, anchor="mm")

    # Cell (512..1024, 256..512): Original Teile Center OTC 1 Facade Sign
    ad.rectangle([512, 256, 1024, 512], fill=(*WHITE, 255))
    ad.rectangle([512, 256, 1024, 276], fill=(*VW_NAVY, 255))
    ad.rectangle([512, 492, 1024, 512], fill=(*VW_BLUE, 255))
    draw_vw_emblem(atlas, 594, 384, 62, bg_rgb=VW_BLUE, fg_rgb=WHITE)
    ad.text((842, 342), "VOLKSWAGEN", fill=(*VW_NAVY, 255), font=_font(34, True), anchor="mm")
    ad.text((842, 392), "Original Teile Center", fill=(*VW_BLUE, 255), font=_font(23, True), anchor="mm")
    ad.text((842, 442), "OTC 1 · BAUNATAL", fill=(72, 82, 96, 255), font=_font(22, True), anchor="mm")

    # Row 2 (y=512..768): 8 Crisp Industrial Hall & Gate Plates
    def draw_plate(x0, y0, title, subtitle, bg=VW_NAVY, accent=WHITE, sub_col=(185, 212, 245)):
        ad.rectangle([x0, y0, x0 + 256, y0 + 128], fill=(*bg, 255))
        ad.rectangle([x0 + 6, y0 + 6, x0 + 250, y0 + 122], outline=(*accent, 255), width=4)
        ad.text((x0 + 128, y0 + 48), title, fill=(*accent, 255), font=_font(40, True), anchor="mm")
        ad.text((x0 + 128, y0 + 96), subtitle, fill=(*sub_col, 255), font=_font(20, True), anchor="mm")

    draw_plate(0,   512, "HALLE 1", "GETRIEBEBAU", VW_NAVY, WHITE)
    draw_plate(256, 512, "HALLE 2", "PRESSWERK", VW_NAVY, WHITE)
    draw_plate(512, 512, "HALLE 3", "KOMPONENTE", VW_NAVY, WHITE)
    draw_plate(768, 512, "HALLE 4", "E-ANTRIEB", VW_NAVY, WHITE)
    draw_plate(0,   640, "HALLE 6", "GIESSEREI", (54, 62, 74), WHITE, (230, 175, 65))
    draw_plate(256, 640, "TOR 1", "HAUPTEINGANG", VW_BLUE, WHITE)
    draw_plate(512, 640, "TOR 2", "LIEFERANTEN", (42, 48, 58), YELLOW_H, WHITE)
    # Parkplatz Nord 1 blue German P sign
    ad.rectangle([768, 640, 1024, 768], fill=(*VW_BLUE, 255))
    ad.rectangle([774, 646, 1018, 762], outline=(*WHITE, 255), width=5)
    ad.text((818, 704), "P", fill=(*WHITE, 255), font=_font(70, True), anchor="mm")
    ad.text((932, 686), "PARKPLATZ", fill=(*WHITE, 255), font=_font(20, True), anchor="mm")
    ad.text((932, 722), "NORD 1", fill=(*WHITE, 255), font=_font(26, True), anchor="mm")

    # Row 3 Cell 0 (0..256, 768..1024): Sectional Industrial Truck Loading Dock Door
    ad.rectangle([0, 768, 256, 1024], fill=(42, 46, 52, 255))
    # Yellow/black safety frame stripes along left & right edges
    for yy in range(768, 1024, 24):
        ad.rectangle([0, yy, 16, min(1024, yy + 12)], fill=(*YELLOW_H, 255))
        ad.rectangle([240, yy, 256, min(1024, yy + 12)], fill=(*YELLOW_H, 255))
    # Ribbed silver-grey sectional overhead door panels
    for py in range(780, 1016, 26):
        ad.rectangle([20, py, 236, py + 23], fill=(168, 174, 180, 255), outline=(105, 112, 120, 255), width=2)
    # Recessed vision glass strip at eye-height row
    for gx in (34, 86, 138, 190):
        ad.rectangle([gx, 862, gx + 38, 878], fill=(32, 44, 58, 255), outline=(64, 70, 78, 255), width=2)
    # Dock number header
    ad.rectangle([20, 768, 236, 784], fill=(*VW_NAVY, 255))
    ad.text((128, 776), "RAMPE · LKW", fill=(*WHITE, 255), font=_font(12, True), anchor="mm")

    # Row 3 Cell 1a (256..640, 768..896): HI-CUBE white/grey automotive freight boxcar livery (13_sv_west!)
    ad.rectangle([256, 768, 640, 896], fill=(214, 218, 222, 255))
    ad.rectangle([256, 866, 640, 896], fill=(64, 70, 78, 255))
    for rx in range(264, 636, 22):
        ad.line([(rx, 772), (rx, 864)], fill=(176, 182, 188, 255), width=3)
    ad.rectangle([256, 774, 640, 792], fill=(*VW_BLUE, 255))
    ad.text((448, 828), "HI-CUBE · VW LOGISTIK", fill=(*VW_NAVY, 255), font=_font(26, True), anchor="mm")

    # Row 3 Cell 1b (256..640, 896..1024): DB Cargo / VW deep blue sliding-wall freight railcar
    ad.rectangle([256, 896, 640, 1024], fill=(34, 68, 122, 255))
    ad.rectangle([256, 994, 640, 1024], fill=(48, 52, 58, 255))
    for rx in range(268, 632, 32):
        ad.line([(rx, 902), (rx, 992)], fill=(24, 50, 94, 255), width=4)
    ad.text((448, 948), "DB CARGO · KASSEL", fill=(235, 240, 248, 255), font=_font(26, True), anchor="mm")

    # Row 3 Cell 2 (640..896, 768..1024): StVO Signs from Tor 1 Street View (12_sv_skybridge_plaza!)
    # Top-left (640..768, 768..896): Zeichen 253 (Verbot fuer Kraftfahrzeuge >3.5t / LKW)
    ad.rectangle([640, 768, 768, 896], fill=(*WHITE, 255))
    ad.ellipse([648, 776, 760, 888], fill=(*WHITE, 255), outline=(*RED_DE, 255), width=14)
    ad.rectangle([672, 816, 722, 846], fill=(22, 24, 28, 255))
    ad.rectangle([722, 824, 740, 846], fill=(22, 24, 28, 255))
    ad.ellipse([678, 842, 694, 858], fill=(22, 24, 28, 255))
    ad.ellipse([722, 842, 738, 858], fill=(22, 24, 28, 255))

    # Top-right (768..896, 768..896): Zeichen 272 (Wendeverbot)
    ad.rectangle([768, 768, 896, 896], fill=(*WHITE, 255))
    ad.ellipse([776, 776, 888, 888], fill=(*WHITE, 255), outline=(*RED_DE, 255), width=14)
    ad.arc([806, 804, 858, 856], start=180, end=0, fill=(22, 24, 28, 255), width=9)
    ad.line([(810, 830), (810, 862)], fill=(22, 24, 28, 255), width=9)
    ad.line([(854, 830), (854, 858)], fill=(22, 24, 28, 255), width=9)
    ad.line([(792, 792), (872, 872)], fill=(*RED_DE, 255), width=10)

    # Bottom (640..896, 896..1024): Zusatzzeichen "Werksverkehr frei"
    ad.rectangle([640, 896, 896, 1024], fill=(*WHITE, 255))
    ad.rectangle([648, 904, 888, 1016], outline=(22, 24, 28, 255), width=6)
    ad.text((768, 942), "Werksverkehr", fill=(22, 24, 28, 255), font=_font(25, True), anchor="mm")
    ad.text((768, 984), "frei", fill=(22, 24, 28, 255), font=_font(28, True), anchor="mm")

    # Row 3 Cell 3 (896..1024, 768..1024): Vertical VW Corporate Flag
    ad.rectangle([896, 768, 1024, 1024], fill=(*WHITE, 255))
    ad.rectangle([896, 768, 1024, 804], fill=(*VW_NAVY, 255))
    ad.rectangle([896, 988, 1024, 1024], fill=(*VW_BLUE, 255))
    draw_vw_emblem(atlas, 960, 892, 46, bg_rgb=VW_BLUE, fg_rgb=WHITE)

    atlas.save(os.path.join(TEX_DIR, "vw_brand_signage_atlas.png"), optimize=True)
    print(f"[VW-TEX] Generated all PBR textures + 1024px VW brand/signage atlas in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
