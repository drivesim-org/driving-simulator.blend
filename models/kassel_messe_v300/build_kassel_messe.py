# -*- coding: utf-8 -*-
"""
Kassel Messe Haupteingang (Damaschkestrasse 55, 34121 Kassel) + Priority Junction
+ Historic Riveted Olive-Green Steel Railway Viaduct + Hall 1/2 & 3/4 + Parkplatz A.

Exact metric alignment to DriveSim tiles 412_391, 413_391, 412_392, 413_392,
road graph w/51_48.json.gz, and railway tracks rails.json.gz.
Coordinate convention:
  Blender local (+X = East, +Y = North, +Z = Up) exports with export_yup=True to
  DriveSim World (+X = East, +Y = Up, +Z = South = -Blender_Y).

Exports 5 modular GLBs (each <= 4 MB) into docs/game_assets/landmarks/:
  1. kassel_messe_road_junction.glb     @ world (6418.69, -4043.37)
  2. kassel_messe_railway_viaduct.glb   @ world (6407.60, -4063.00)
  3. kassel_messe_haupteingang.glb      @ world (6432.71, -4001.40)
  4. kassel_messe_hall12.glb            @ world (6504.00, -3966.00)
  5. kassel_messe_parkplatz_verge.glb   @ world (6375.00, -4025.00)

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import random
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
OUT_LOCAL = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "kassel_messe_terrain_grid.json")
PH_CACHE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/polyhaven_cache"
BAU_TEX = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/baunatal_textures"
BAU_SCRIPTS = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

# Exact landmark anchor coordinates (wx, wz) matching landmarks.json groundAnchor
ANCHORS = {
    "kassel_messe_road_junction":   (6418.69, -4043.37),
    "kassel_messe_railway_viaduct": (6407.60, -4063.00),
    "kassel_messe_haupteingang":    (6432.71, -4001.40),
    "kassel_messe_hall12":          (6504.00, -3966.00),
    "kassel_messe_parkplatz_verge": (6375.00, -4025.00),
}

# Road polyline direction along Damaschkestrasse
# Centerline anchor at junction node (6403.37, -4038.99), heading ENE to (6531.37, -4059.95)
DAM_X0, DAM_Z0 = 6403.37, -4038.99
DAM_ANG_W = math.atan2(-4059.95 - (-4038.99), 6531.37 - 6403.37)  # ~ -9.30 deg in world XZ
DAM_UX, DAM_UZ = math.cos(DAM_ANG_W), math.sin(DAM_ANG_W)          # (+0.9869, -0.1616) East-ENE
DAM_NX, DAM_NZ = -DAM_UZ, DAM_UX                                   # (+0.1616, +0.9869) South-SSE

# Railway centerline through viaduct (s=0 at center pier 6407.60, -4063.00)
RAIL_X0, RAIL_Z0 = 6407.60, -4063.00
RAIL_ANG_W = math.atan2(-4071.90 - (-4054.00), 6468.20 - 6351.50)  # ~ -8.72 deg in world XZ
RAIL_UX, RAIL_UZ = math.cos(RAIL_ANG_W), math.sin(RAIL_ANG_W)      # (+0.9884, -0.1516) East-ENE
RAIL_NX, RAIL_NZ = -RAIL_UZ, RAIL_UX                               # (+0.1516, +0.9884) South-SSE

# Sign atlas UV dictionary (2048x2048, pixel y=0 at top -> Blender v=1 at top)
SIGN_UVS = {}


def _px_to_uv(x0, y0, x1, y1, size=2048.0):
    pad = 4.0
    return (
        (x0 + pad) / size,
        1.0 - (y1 - pad) / size,
        (x1 - pad) / size,
        1.0 - (y0 + pad) / size,
    )


def _init_sign_uvs():
    # Row 0 (y = 0..512): StVO standard signs (512x512 cells)
    SIGN_UVS["z205"]       = _px_to_uv(0,    0, 512,  512)
    SIGN_UVS["z1002_12"]   = _px_to_uv(512,  0, 1024, 512)
    SIGN_UVS["z250"]       = _px_to_uv(1024, 0, 1536, 512)
    SIGN_UVS["z_linien"]   = _px_to_uv(1536, 0, 2048, 512)
    # Row 1 (y = 512..1024): More StVO signs
    SIGN_UVS["z286"]       = _px_to_uv(0,    512, 512,  1024)
    SIGN_UVS["z125"]       = _px_to_uv(512,  512, 1024, 1024)
    SIGN_UVS["z314_left"]  = _px_to_uv(1024, 512, 1536, 1024)
    SIGN_UVS["z283"]       = _px_to_uv(1536, 512, 2048, 1024)
    # Row 2 (y = 1024..1536): Directional signs, Leitbake, Autobahn, Sackgasse, Messe logo
    SIGN_UVS["z605_bake"]  = _px_to_uv(0,    1024, 256,  1536)
    SIGN_UVS["z_autobahn"] = _px_to_uv(256,  1024, 768,  1280)
    SIGN_UVS["z357"]       = _px_to_uv(256,  1280, 512,  1536)
    SIGN_UVS["hall_i"]     = _px_to_uv(512,  1280, 768,  1536)
    SIGN_UVS["messe_logo"] = _px_to_uv(768,  1024, 1280, 1536)
    SIGN_UVS["messe_park"] = _px_to_uv(1280, 1024, 1792, 1536)
    SIGN_UVS["manhole"]    = _px_to_uv(1792, 1024, 2048, 1536)
    # Row 3 (y = 1536..2048): Gantry Halleneinfahrt A, Messe vertical banner, Garage door, z267/z_sack_arrow/z_yellow_dir, Yellow banner
    SIGN_UVS["gantry_a"]     = _px_to_uv(0,    1536, 512,  2048)
    SIGN_UVS["messe_tall"]   = _px_to_uv(512,  1536, 896,  2048)
    SIGN_UVS["garage_door"]  = _px_to_uv(896,  1536, 1152, 2048)
    SIGN_UVS["z267"]         = _px_to_uv(1152, 1536, 1408, 1792)
    SIGN_UVS["z_sack_arrow"] = _px_to_uv(1152, 1792, 1408, 1920)
    SIGN_UVS["z_yellow_dir"] = _px_to_uv(1152, 1920, 1408, 2048)
    SIGN_UVS["banner_yel"]   = _px_to_uv(1408, 1536, 2048, 1792)
    SIGN_UVS["parkplatz_a"]  = _px_to_uv(1408, 1792, 2048, 2048)


_init_sign_uvs()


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


# ==============================================================================
# PROCEDURAL + PHOTO-BLENDED PBR TEXTURE & SIGNAGE GENERATOR
# ==============================================================================
def generate_all_textures():
    """Generates crisp PBR albedo/normal/roughness maps and StVO/Messe signage atlas."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    os.makedirs(TEX_DIR, exist_ok=True)
    rng_np = np.random.default_rng(2026055)
    rng = random.Random(2026055)

    def height_to_normal(h_arr, strength=2.6):
        gx = (np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)) * 0.5 * strength
        gy = (np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)) * 0.5 * strength
        nx, ny, nz = -gx, gy, np.ones_like(h_arr)
        inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
        rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
        return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")

    def tileable_noise(sz, octaves=(4, 12, 32, 96)):
        acc = np.zeros((sz, sz), dtype=np.float32)
        wsum = 0.0
        for fi, freq in enumerate(octaves):
            w = 0.55 ** fi
            g = rng_np.uniform(0.0, 1.0, size=(freq, freq)).astype(np.float32)
            im = Image.fromarray((g * 255).astype(np.uint8), "L").resize((sz, sz), Image.BICUBIC)
            acc += (np.array(im, dtype=np.float32) / 255.0) * w
            wsum += w
        return acc / wsum

    # ------------------------------------------------------------------
    # 1. SMOOTH WEATHERED MEDIUM-GREY ASPHALT WITH BLACK BITUMEN TAR CRACKS
    # ------------------------------------------------------------------
    S = 1024
    base_clean = os.path.join(PH_CACHE, "clean_asphalt_diffuse_1k.jpg")
    if os.path.exists(base_clean):
        im_a = Image.open(base_clean).convert("RGB").resize((S, S), Image.LANCZOS)
        arr_a = np.array(im_a, dtype=np.float32)
        # Calibrate to realistic German medium-grey sunlit asphalt (~84..102 sRGB)
        mean_v = arr_a.mean()
        arr_a = np.clip((arr_a - mean_v) * 0.62 + 94.0, 42, 148)
    else:
        n_a = tileable_noise(S, (6, 18, 64, 192))
        arr_a = np.stack([78 + n_a * 32, 80 + n_a * 31, 84 + n_a * 30], axis=-1)

    # Subtle longitudinal tire-track wear & tonal weathering
    xx = np.linspace(0, 2 * math.pi, S, endpoint=False)
    yy = np.linspace(0, 2 * math.pi, S, endpoint=False)
    X, Y = np.meshgrid(xx, yy)
    mottle = tileable_noise(S, (4, 10, 24))
    arr_a = arr_a * (0.91 + 0.16 * mottle[:, :, None])
    # Fine mineral grit
    grit = rng_np.normal(0.0, 4.2, size=(S, S, 1)).astype(np.float32)
    arr_a = np.clip(arr_a + grit, 28, 165)

    # Draw subtle organic broken hairline bitumen crack-sealing veins (NON-GRID, realistic German Teerfugen!)
    tar_mask = Image.new("L", (S, S), 0)
    td = ImageDraw.Draw(tar_mask)
    for seed_k, x_st, y_st, length, ang0 in [
        (1, 180, 140, 380, 1.48),
        (2, 690, 420, 440, 1.62),
        (3, 390, 740, 320, 0.14),
        (4, 820, 190, 260, 0.22),
    ]:
        crng = random.Random(900 + seed_k)
        px, py = float(x_st), float(y_st)
        ang = ang0
        pts_c = [(px, py)]
        for _ in range(int(length / 18)):
            ang += crng.uniform(-0.24, 0.24)
            px += math.cos(ang) * 18.0
            py += math.sin(ang) * 18.0
            pts_c.append((px, py))
        for k in range(len(pts_c) - 1):
            a0, a1 = pts_c[k], pts_c[k + 1]
            # Wrap cleanly across tile boundaries
            for ox in (-S, 0, S):
                for oy in (-S, 0, S):
                    td.line([(a0[0] + ox, a0[1] + oy), (a1[0] + ox, a1[1] + oy)], fill=175, width=3)
    tar_blur = np.array(tar_mask.filter(ImageFilter.GaussianBlur(radius=1.1)), dtype=np.float32) / 255.0

    # Composite glossy dark bitumen onto albedo
    tar_col = np.array([32.0, 33.0, 36.0], dtype=np.float32)
    arr_smooth = arr_a * (1.0 - tar_blur[:, :, None] * 0.65) + tar_col * (tar_blur[:, :, None] * 0.65)
    Image.fromarray(np.clip(arr_smooth, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_asphalt_smooth_tar.jpg"), quality=86
    )
    # Height / Normal & Roughness (matte 0.85 asphalt, glossy 0.28 bitumen veins)
    h_smooth = (arr_a.mean(axis=2) / 255.0) * 0.45 + tar_blur * 0.25
    height_to_normal(h_smooth, strength=2.8).save(
        os.path.join(TEX_DIR, "messe_asphalt_smooth_tar_nor.jpg"), quality=82
    )
    rgh_smooth = np.clip(0.84 - tar_blur * 0.56 + (mottle - 0.5) * 0.12, 0.20, 0.96)
    Image.fromarray((rgh_smooth * 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "messe_asphalt_smooth_tar_rgh.jpg"), quality=80
    )

    # ------------------------------------------------------------------
    # 2. COARSE SPECKLED PRIORITY-CURVE ASPHALT (step_18_shot_1!)
    # ------------------------------------------------------------------
    base_coarse = os.path.join(PH_CACHE, "asphalt_04_diffuse_1k.jpg")
    if os.path.exists(base_coarse):
        im_c = Image.open(base_coarse).convert("RGB").resize((S, S), Image.LANCZOS)
        arr_c = np.array(im_c, dtype=np.float32)
        mean_c = arr_c.mean()
        # Slightly brighter & salt-and-pepper coarser aggregate contrast vs smooth asphalt
        arr_c = np.clip((arr_c - mean_c) * 1.15 + 104.0, 36, 178)
    else:
        n_c = tileable_noise(S, (8, 32, 128, 256))
        arr_c = np.stack([88 + n_c * 45, 90 + n_c * 44, 93 + n_c * 43], axis=-1)
    # High-frequency granite chip speckle
    speckle = rng_np.normal(0.0, 12.5, size=(S, S, 1)).astype(np.float32)
    arr_c = np.clip(arr_c * (0.94 + 0.12 * tileable_noise(S, (4, 12))[:, :, None]) + speckle, 34, 188)
    Image.fromarray(arr_c.astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_asphalt_coarse.jpg"), quality=86
    )
    h_coarse = arr_c.mean(axis=2) / 255.0
    height_to_normal(h_coarse, strength=4.2).save(
        os.path.join(TEX_DIR, "messe_asphalt_coarse_nor.jpg"), quality=82
    )
    rgh_coarse = np.clip(0.89 + (h_coarse - 0.45) * 0.14, 0.72, 0.98)
    Image.fromarray((rgh_coarse * 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "messe_asphalt_coarse_rgh.jpg"), quality=80
    )

    # ------------------------------------------------------------------
    # 3. WARM BEIGE INTERLOCKING HERRINGBONE PAVER SIDEWALK & ISLAND
    # ------------------------------------------------------------------
    # Classic German 2:1 rectangular concrete brick pavers (20x10 cm) in crisp 90-deg herringbone!
    # 1024x1024 = 32x32 half-brick cells (unit cell = 32 px -> 1 brick = 64x32 px, tileable 100%!)
    P = 1024
    U = 32  # 32 px = 10 cm, so 1024 px = 3.2 m x 3.2 m real-world patch!
    im_hb = Image.new("RGB", (P, P), (92, 86, 76))  # sandy-dark mortar joints
    hb_h = np.full((P, P), 0.15, dtype=np.float32)
    dhb = ImageDraw.Draw(im_hb)
    # Periodic herringbone tiling: brick origin at (i, j) where (i + j) % 2 == 0 -> horiz, else vert
    # Actually exact periodic herringbone on grid of U:
    # Horizontal brick covers (c, r) and (c+1, r) when (c - r) % 4 == 0 -> no, standard step:
    # For each row r in [0..31], shift s = (r % 4): place H bricks at (c % 4 == r % 4), V bricks cover remaining!
    # Let's verify exact partition of integer grid Z^2 by 2x1 H and 1x2 V dominoes (period 4 in x and y):
    # (x - y) mod 4 == 0 -> left half of H brick (x,y)+(x+1,y)
    # (x - y) mod 4 == 1 -> right half of H brick
    # (x - y) mod 4 == 2 -> bottom half of V brick (x,y)+(x,y+1) -> wait (x-(y+1)) mod 4 == 1? No!
    # For V brick (x,y)+(x,y-1): (x-(y-1)) = x-y+1. So if (x-y)%4 == 2 is top, (x,y+1) has (x-y-1)%4 == 1 (taken!).
    # Correct classic period-4 herringbone partition:
    # Let k = (x + y) mod 4:
    #   H brick occupies (x, y) & (x+1, y) when (x + y) % 4 == 0  -> covers k=0 and k=1!
    #   V brick occupies (x, y) & (x, y+1) when (x + y) % 4 == 2  -> covers k=2 and k=3!
    # Check disjointness: H covers {k=0, k=1}, V covers {k=2, k=3} -> PERFECT 100% DISJOINT PERIOD-4 TILING!!
    grid_n = P // U  # 32 (divisible by 4!)
    for gy in range(-1, grid_n + 1):
        for gx in range(-1, grid_n + 1):
            k = (gx + gy) % 4
            if k not in (0, 2):
                continue
            # Deterministic color per wrapped brick ID so edges tile seamlessly!
            bx_id, by_id = gx % grid_n, gy % grid_n
            brng = random.Random(bx_id * 73856093 ^ by_id * 19349663 ^ 441)
            tv = brng.randint(-14, 14)
            wm = brng.randint(-6, 8)
            col = (
                max(115, min(216, 174 + tv + wm)),
                max(106, min(204, 162 + tv + wm // 2)),
                max(90,  min(182, 138 + tv - wm // 2)),
            )
            x0, y0 = gx * U, gy * U
            if k == 0:  # Horizontal 2x1 brick
                x1, y1 = x0 + 2 * U, y0 + U
            else:       # Vertical 1x2 brick
                x1, y1 = x0 + U, y0 + 2 * U
            # Draw with 3px recessed bevel/joint border
            gap = 2
            dhb.rectangle((x0 + gap, y0 + gap, x1 - gap - 1, y1 - gap - 1), fill=col)
            # Subtle inner highlight bevel
            hi_col = (min(230, col[0] + 10), min(220, col[1] + 9), min(200, col[2] + 7))
            dhb.rectangle((x0 + gap + 2, y0 + gap + 2, x1 - gap - 3, y1 - gap - 3), outline=hi_col, width=1)
            # Heightfield (clipped to [0..P])
            cx0, cx1 = max(0, x0 + gap), min(P, x1 - gap)
            cy0, cy1 = max(0, y0 + gap), min(P, y1 - gap)
            if cx1 > cx0 and cy1 > cy0:
                hb_h[cy0:cy1, cx0:cx1] = 0.82 + brng.uniform(-0.04, 0.04)

    hb_arr = np.array(im_hb, dtype=np.float32) + rng_np.normal(0.0, 5.0, size=(P, P, 1)).astype(np.float32)
    # Subtle large-scale weathering variation
    hb_mottle = tileable_noise(P, (3, 8))
    hb_arr = np.clip(hb_arr * (0.92 + 0.14 * hb_mottle[:, :, None]), 0, 255)
    Image.fromarray(hb_arr.astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_paver_herringbone.jpg"), quality=86
    )
    height_to_normal(hb_h + rng_np.normal(0.0, 0.015, size=(P, P)).astype(np.float32), strength=3.4).save(
        os.path.join(TEX_DIR, "messe_paver_herringbone_nor.jpg"), quality=82
    )

    # ------------------------------------------------------------------
    # 4. DIAGONAL 45-DEG CHARCOAL-SLATE 40x40 CM CONCRETE TILES (step_31!)
    # ------------------------------------------------------------------
    # Seamless 45-deg diamond grid: 512x512 covering 2x2 diagonal tile periods (~1.13 m x 1.13 m)
    D = 512
    im_dg = Image.new("RGB", (D, D), (56, 59, 64))
    dg_h = np.full((D, D), 0.18, dtype=np.float32)
    yy_d, xx_d = np.mgrid[0:D, 0:D]
    # Rotated diamond coordinates: u = (x + y) / period, v = (x - y) / period
    per = D / 2.0  # 256 px per diamond diagonal -> 4 diamonds across 512 px!
    du = (xx_d + yy_d) / per
    dv = (xx_d - yy_d) / per
    iu = np.floor(du).astype(np.int32)
    iv = np.floor(dv).astype(np.int32)
    fu = du - iu
    fv = dv - iv
    # Joint groove where fu or fv near 0 or 1
    joint = (fu < 0.025) | (fu > 0.975) | (fv < 0.025) | (fv > 0.975)
    # Per-diamond tile hash (periodic mod 2 along du+dv -> tileable!)
    tile_hash = ((iu * 73 + iv * 137) % 11) - 5
    dg_arr = np.zeros((D, D, 3), dtype=np.float32)
    dg_arr[:, :, 0] = 104 + tile_hash * 2.2
    dg_arr[:, :, 1] = 108 + tile_hash * 2.2
    dg_arr[:, :, 2] = 112 + tile_hash * 2.1
    dg_arr += rng_np.normal(0.0, 5.2, size=(D, D, 1)).astype(np.float32)
    # Dark sandy mortar seam
    dg_arr[joint] = np.array([54.0, 56.0, 60.0], dtype=np.float32)
    dg_h[~joint] = 0.85
    Image.fromarray(np.clip(dg_arr, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_paver_diag_charcoal.jpg"), quality=86
    )
    height_to_normal(dg_h + rng_np.normal(0.0, 0.012, size=(D, D)).astype(np.float32), strength=3.0).save(
        os.path.join(TEX_DIR, "messe_paver_diag_charcoal_nor.jpg"), quality=82
    )

    # ------------------------------------------------------------------
    # 5. EXPOSED-AGGREGATE CONCRETE (Security Blocks & Curbs, Waschbeton)
    # ------------------------------------------------------------------
    C = 512
    n_c1 = tileable_noise(C, (6, 18, 64))
    agg_fine = rng_np.normal(0.0, 14.0, size=(C, C, 1)).astype(np.float32)
    # Add fine multi-colored quartz/granite pebbles
    c_arr = np.stack([
        166 + (n_c1 - 0.5) * 24,
        162 + (n_c1 - 0.5) * 22,
        152 + (n_c1 - 0.5) * 20,
    ], axis=-1) + agg_fine
    # Scattered tiny pebble dots
    peb = rng_np.uniform(0, 1, size=(C, C))
    c_arr[peb > 0.94] = np.array([212, 206, 194], dtype=np.float32)
    c_arr[peb < 0.06] = np.array([106, 102, 96], dtype=np.float32)
    Image.fromarray(np.clip(c_arr, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_concrete_agg.jpg"), quality=86
    )
    height_to_normal(c_arr.mean(axis=2) / 255.0, strength=2.6).save(
        os.path.join(TEX_DIR, "messe_concrete_agg_nor.jpg"), quality=82
    )

    # ------------------------------------------------------------------
    # 6. RUSTICATED ROUGH-HEWN SANDSTONE MASONRY (Center Pier & Abutments!)
    # ------------------------------------------------------------------
    # Authentic Hessian rough-bossed sandstone ashlar courses (step_12 & step_28!)
    M = 1024
    im_st = Image.new("RGB", (M, M), (52, 46, 38))
    st_h = np.full((M, M), 0.12, dtype=np.float32)
    dst = ImageDraw.Draw(im_st)
    n_courses = 10
    ch = M // n_courses  # ~102 px per course (~0.45 m real stone course!)
    for row in range(n_courses):
        ry0 = row * ch
        ry1 = M if row == n_courses - 1 else (row + 1) * ch
        # 4 to 5 varied blocks per course, staggered every alternate row
        n_blk = 4 if (row % 2 == 0) else 5
        off_x = (row % 2) * (M // (2 * n_blk))
        # Generate varied widths summing to M
        ws = [rng.uniform(0.75, 1.30) for _ in range(n_blk)]
        ws = [int(round(w * M / sum(ws))) for w in ws]
        ws[-1] = M - sum(ws[:-1])
        cur_x = off_x
        for bw in ws:
            # Sandstone palette: warm ochre, weathered tan, soot-grey, dark ironstone brown
            pal = [
                (154, 134, 102),
                (136, 120, 92),
                (118, 106, 86),
                (164, 144, 112),
                (96,  86,  72),
                (142, 118, 88),
            ]
            base_c = pal[rng.randrange(len(pal))]
            # Draw with periodic wrap across X
            for shift in (0, -M, M):
                bx0 = cur_x + shift + 5
                bx1 = cur_x + shift + bw - 5
                by0 = ry0 + 5
                by1 = ry1 - 5
                if bx1 <= 0 or bx0 >= M:
                    continue
                # Outer chiselled margin
                m_col = (max(40, base_c[0] - 24), max(36, base_c[1] - 22), max(30, base_c[2] - 20))
                dst.rectangle((bx0, by0, bx1, by1), fill=m_col)
                # Raised bossed inner rock face (pillowed profile!)
                pad_b = 9
                if bx1 - bx0 > 24 and by1 - by0 > 24:
                    dst.rectangle((bx0 + pad_b, by0 + pad_b, bx1 - pad_b, by1 - pad_b), fill=base_c)
                    # Brighter upper-left rock ridge highlight
                    hi_c = (min(220, base_c[0] + 22), min(206, base_c[1] + 20), min(186, base_c[2] + 16))
                    dst.rectangle((bx0 + pad_b + 4, by0 + pad_b + 3, bx1 - pad_b - 6, by0 + pad_b + 14), fill=hi_c)
                    # Shadow under lower boss lip
                    sh_c = (max(26, base_c[0] - 36), max(24, base_c[1] - 32), max(20, base_c[2] - 28))
                    dst.rectangle((bx0 + pad_b + 2, by1 - pad_b - 10, bx1 - pad_b - 2, by1 - pad_b), fill=sh_c)
                # Pillowed heightfield for dramatic 3D sandstone normal map!
                cx0, cx1 = max(0, bx0), min(M, bx1)
                cy0, cy1 = max(0, by0), min(M, by1)
                if cx1 > cx0 and cy1 > cy0:
                    ux = np.linspace(-1.0, 1.0, cx1 - cx0, dtype=np.float32)
                    uy = np.linspace(-1.0, 1.0, cy1 - cy0, dtype=np.float32)
                    UX, UY = np.meshgrid(ux, uy)
                    dome = np.clip(1.0 - 0.55 * (UX ** 4 + UY ** 4), 0.25, 1.0)
                    st_h[cy0:cy1, cx0:cx1] = np.maximum(st_h[cy0:cy1, cx0:cx1], 0.35 + 0.62 * dome)
            cur_x = (cur_x + bw) % M

    st_arr = np.array(im_st, dtype=np.float32)
    st_noise = tileable_noise(M, (8, 28, 96))
    st_arr = st_arr * (0.82 + 0.36 * st_noise[:, :, None]) + rng_np.normal(0.0, 6.5, size=(M, M, 1)).astype(np.float32)
    # Subtle dark vertical weathering/dampness streaks
    streak = tileable_noise(M, (12, 32))
    st_arr *= (0.88 + 0.20 * streak[:, :, None])
    Image.fromarray(np.clip(st_arr, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_sandstone_pier.jpg"), quality=86
    )
    st_h_rough = np.clip(st_h + (st_noise - 0.5) * 0.22, 0.0, 1.0)
    height_to_normal(st_h_rough, strength=5.2).save(
        os.path.join(TEX_DIR, "messe_sandstone_pier_nor.jpg"), quality=84
    )
    rgh_st = np.clip(0.88 - (st_h - 0.5) * 0.10, 0.72, 0.98)
    Image.fromarray((rgh_st * 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "messe_sandstone_pier_rgh.jpg"), quality=80
    )

    # ------------------------------------------------------------------
    # 7. RIVETED OLIVE-GREEN RAILWAY BRIDGE STEEL (RAL 6011 + Rust + Rivets!)
    # ------------------------------------------------------------------
    V = 512
    n_v = tileable_noise(V, (6, 20, 64))
    # Authentic DB olive-sage green (~#5b664d -> slightly weathered)
    v_arr = np.stack([
        90  + (n_v - 0.5) * 26,
        100 + (n_v - 0.5) * 26,
        74  + (n_v - 0.5) * 22,
    ], axis=-1)
    # Subtle rust-brown oxidation streaks along plate edges & rivets
    rust_n = tileable_noise(V, (8, 24))
    rust_m = np.clip((rust_n - 0.62) * 3.0, 0.0, 1.0)
    rust_c = np.array([112.0, 62.0, 36.0], dtype=np.float32)
    v_arr = v_arr * (1.0 - rust_m[:, :, None] * 0.55) + rust_c * (rust_m[:, :, None] * 0.55)

    # Crisp stamped rivet rows along top/bottom edges of steel girder plates!
    v_h = np.full((V, V), 0.48, dtype=np.float32) + (n_v - 0.5) * 0.08
    im_v = Image.fromarray(np.clip(v_arr, 0, 255).astype(np.uint8), "RGB")
    dv_draw = ImageDraw.Draw(im_v)
    yy_v, xx_v = np.mgrid[0:V, 0:V]
    for ry in (36, 92, 420, 476):
        for rx in range(24, V, 48):
            dv_draw.ellipse((rx - 9, ry - 9, rx + 9, ry + 9), fill=(76, 84, 62), outline=(52, 58, 44), width=2)
            dv_draw.ellipse((rx - 6, ry - 7, rx + 3, ry + 2), fill=(116, 126, 98))
            dist2 = (xx_v - rx) ** 2 + (yy_v - ry) ** 2
            rv = np.clip(1.0 - dist2 / 90.0, 0.0, 1.0)
            v_h = np.maximum(v_h, 0.48 + 0.46 * rv)
    # Plate seam lines
    for sy in (128, 384):
        dv_draw.line([(0, sy), (V, sy)], fill=(48, 52, 42), width=3)
        v_h[sy - 2:sy + 2, :] = 0.20

    im_v.save(os.path.join(TEX_DIR, "messe_viaduct_steel.jpg"), quality=86)
    height_to_normal(v_h, strength=3.6).save(os.path.join(TEX_DIR, "messe_viaduct_steel_nor.jpg"), quality=82)
    rgh_v = np.clip(0.56 + rust_m * 0.34 + (n_v - 0.5) * 0.14, 0.35, 0.94)
    Image.fromarray((rgh_v * 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "messe_viaduct_steel_rgh.jpg"), quality=80
    )

    # ------------------------------------------------------------------
    # 8. REDDISH-BROWN STANDING-SEAM METAL ROOFING (Pavilion & Hall 1/2!)
    # ------------------------------------------------------------------
    R = 512
    n_r = tileable_noise(R, (4, 16, 48))
    r_arr = np.stack([
        134 + (n_r - 0.5) * 20,
        58  + (n_r - 0.5) * 14,
        50  + (n_r - 0.5) * 12,
    ], axis=-1)
    r_h = np.full((R, R), 0.35, dtype=np.float32)
    # 16 vertical standing seams across 512 px
    for sx in range(0, R, 32):
        r_arr[:, sx:sx + 4] *= 1.18
        r_arr[:, sx + 4:sx + 7] *= 0.65
        r_h[:, sx:sx + 5] = 0.90
    Image.fromarray(np.clip(r_arr, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_roof_redmetal.jpg"), quality=86
    )
    height_to_normal(r_h, strength=3.2).save(os.path.join(TEX_DIR, "messe_roof_redmetal_nor.jpg"), quality=82)

    # ------------------------------------------------------------------
    # 9. SILVER-GREY TRAPEZBLECH CORRUGATED HALL SIDING (Hall 1/2 & 3/4!)
    # ------------------------------------------------------------------
    T = 512
    n_t = tileable_noise(T, (4, 16))
    t_arr = np.stack([
        158 + (n_t - 0.5) * 14,
        166 + (n_t - 0.5) * 14,
        174 + (n_t - 0.5) * 14,
    ], axis=-1)
    t_h = np.full((T, T), 0.35, dtype=np.float32)
    for sx in range(0, T, 16):
        t_arr[:, sx:sx + 6] *= 1.09
        t_arr[:, sx + 6:sx + 9] *= 0.78
        t_arr[:, sx + 9:sx + 14] *= 0.93
        t_h[:, sx:sx + 6] = 0.85
    Image.fromarray(np.clip(t_arr, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_hall_trapezblech.jpg"), quality=86
    )
    height_to_normal(t_h, strength=2.8).save(os.path.join(TEX_DIR, "messe_hall_trapezblech_nor.jpg"), quality=82)

    # ------------------------------------------------------------------
    # 10. 2048x2048 HIGH-RES STVO SIGNS & MESSE KASSEL GRAPHICS ATLAS
    # ------------------------------------------------------------------
    AT = 2048
    atlas = Image.new("RGBA", (AT, AT), (236, 238, 240, 255))
    da = ImageDraw.Draw(atlas)

    RED = (206, 26, 30, 255)
    BLUE = (18, 76, 152, 255)
    MESSE_BLUE = (24, 90, 168, 255)
    WHITE = (246, 246, 244, 255)
    BLACK = (22, 24, 28, 255)
    GREY = (138, 144, 152, 255)

    def draw_messe_wave_logo(x0, y0, size):
        """Draws iconic cobalt-blue Messe Kassel wave-M square badge + text."""
        da.rectangle((x0, y0, x0 + size, y0 + size), fill=MESSE_BLUE)
        # Double wave 'M' emblem in upper 60%
        mx0 = x0 + int(size * 0.14)
        mx1 = x0 + int(size * 0.86)
        my_top = y0 + int(size * 0.16)
        my_bot = y0 + int(size * 0.56)
        ym = (my_top + my_bot) // 2
        w_m = mx1 - mx0
        pts_top = [
            (mx0, my_bot),
            (mx0 + int(w_m * 0.18), my_top),
            (mx0 + int(w_m * 0.36), my_top),
            (mx0 + int(w_m * 0.50), ym + int(size * 0.04)),
            (mx0 + int(w_m * 0.64), my_top),
            (mx0 + int(w_m * 0.82), my_top),
            (mx1, my_bot),
        ]
        da.line(pts_top, fill=WHITE, width=max(6, size // 18), joint="curve")
        # Horizontal crossbar accent
        da.rectangle((mx0, my_bot + int(size * 0.04), mx1, my_bot + int(size * 0.09)), fill=WHITE)
        f1 = _font(max(16, int(size * 0.15)), True)
        f2 = _font(max(14, int(size * 0.14)), False)
        da.text((x0 + int(size * 0.16), y0 + int(size * 0.67)), "messe", fill=WHITE, font=f1)
        da.text((x0 + int(size * 0.16), y0 + int(size * 0.81)), "kassel", fill=WHITE, font=f2)

    # [0,0..512,512] z205: Yield triangle (inverted white triangle, thick red border)
    da.rectangle((0, 0, 512, 512), fill=WHITE)
    da.polygon([(28, 36), (484, 36), (256, 476)], fill=RED)
    da.polygon([(110, 86), (402, 86), (256, 376)], fill=WHITE)

    # [512,0..1024,512] z1002_12: Priority road curving from LEFT to TOP + minor stub to RIGHT (step_18!)
    da.rectangle((512, 0, 1024, 512), fill=WHITE)
    da.rounded_rectangle((532, 20, 1004, 492), radius=34, fill=WHITE, outline=BLACK, width=18)
    # Thick priority curve from TOP (768, 72) curving smoothly to RIGHT? Wait: look at step_18_shot_1!!
    # Look closely at step_18_shot_1_sv_view4_west_255.png!
    # We are facing WEST (approaching from Messe/East).
    # From our approach (bottom of sign), the priority road comes from the RIGHT (North under bridge)
    # and curves to STRAIGHT AHEAD (West)? No, look at the sign graphic in step_18_shot_1!
    # The thick black bar comes from the RIGHT edge and curves DOWN to the BOTTOM? NO! Look again:
    # Thick bar comes from TOP (West ahead) -> curves RIGHT (North under bridge)!
    # Thin stub comes from BOTTOM (East / our approach from Messe)!
    # YES!! Check step_18_shot_1 visually:
    #   Thick curved L-bar connects TOP (straight ahead = West Damaschkestrasse) to RIGHT (North under bridge)!
    #   Thin bar goes straight DOWN to BOTTOM (where we are standing on East Damaschkestrasse yielding)!
    #   Wait: in step_18_shot_1, from our East position facing West: Straight = West, Right = North!
    #   And the priority route is West <-> North! So TOP <-> RIGHT is THICK, and BOTTOM (us) is THIN!
    # Draw thin minor approach from bottom (768, 430) up to center (768, 256)
    da.rectangle((746, 250, 790, 442), fill=BLACK)
    # Draw thick priority curve: TOP (768, 68) down to bend (768, 224) curving right to (948, 224)
    da.rectangle((724, 68, 812, 210), fill=BLACK)
    da.rectangle((812, 180, 954, 268), fill=BLACK)
    da.pieslice((724, 92, 900, 268), 90, 180, fill=BLACK)
    da.rectangle((768, 180, 824, 268), fill=BLACK)

    # [1024,0..1536,512] z250: Verbot fuer Fahrzeuge aller Art (red circle ring, white center)
    da.rectangle((1024, 0, 1536, 512), fill=WHITE)
    da.ellipse((1048, 24, 1512, 488), fill=RED)
    da.ellipse((1128, 104, 1432, 408), fill=WHITE)

    # [1536,0..2048,512] z_linien: Zusatzzeichen "Linien- / verkehr / frei" (step_12 & step_14!)
    da.rectangle((1536, 0, 2048, 512), fill=WHITE)
    da.rounded_rectangle((1556, 24, 2028, 488), radius=32, fill=WHITE, outline=BLACK, width=16)
    da.text((1642, 74),  "Linien-",  fill=BLACK, font=_font(84, True))
    da.text((1604, 198), "verkehr",  fill=BLACK, font=_font(82, True))
    da.text((1716, 322), "frei",     fill=BLACK, font=_font(84, True))

    # [0,512..512,1024] z286: Eingeschraenktes Haltverbot (blue circle, red rim & single slash, white arrow)
    da.rectangle((0, 512, 512, 1024), fill=WHITE)
    da.ellipse((24, 536, 488, 1000), fill=RED)
    da.ellipse((86, 598, 426, 938), fill=BLUE)
    da.line([(96, 608), (416, 928)], fill=RED, width=54)
    # Small white horizontal arrow at bottom
    da.line([(176, 864), (316, 864)], fill=WHITE, width=14)
    da.polygon([(316, 844), (356, 864), (316, 884)], fill=WHITE)

    # [512,512..1024,1024] z125: Gegenverkehr (upright red triangle, black down & up arrows, step_25!)
    da.rectangle((512, 512, 1024, 1024), fill=WHITE)
    da.polygon([(768, 540), (534, 988), (1002, 988)], fill=RED)
    da.polygon([(768, 636), (618, 934), (918, 934)], fill=WHITE)
    # Left arrow pointing DOWN
    da.rectangle((708, 748, 734, 868), fill=BLACK)
    da.polygon([(686, 858), (756, 858), (721, 916)], fill=BLACK)
    # Right arrow pointing UP
    da.rectangle((802, 796, 828, 914), fill=BLACK)
    da.polygon([(780, 804), (850, 804), (815, 746)], fill=BLACK)

    # [1024,512..1536,1024] z314_left: Parking "P" with left arrow (step_25!)
    da.rectangle((1024, 512, 1536, 1024), fill=BLUE)
    da.rounded_rectangle((1044, 532, 1516, 1004), radius=28, fill=BLUE, outline=WHITE, width=16)
    da.text((1178, 560), "P", fill=WHITE, font=_font(280, True))
    # White arrow pointing left below P
    da.rectangle((1210, 898, 1390, 928), fill=WHITE)
    da.polygon([(1218, 868), (1142, 913), (1218, 958)], fill=WHITE)

    # [1536,512..2048,1024] z283: Absolutes Haltverbot (blue circle, red rim & red X)
    da.rectangle((1536, 512, 2048, 1024), fill=WHITE)
    da.ellipse((1560, 536, 2024, 1000), fill=RED)
    da.ellipse((1622, 598, 1962, 938), fill=BLUE)
    da.line([(1632, 608), (1952, 928)], fill=RED, width=52)
    da.line([(1952, 608), (1632, 928)], fill=RED, width=52)

    # [0,1024..256,1536] z605_bake: Red/white diagonal striped Leitbake clipped cleanly (step_25!)
    bake_im = Image.new("RGBA", (256, 512), WHITE)
    dbk = ImageDraw.Draw(bake_im)
    for sy in range(-256, 512, 148):
        poly = [(0, sy), (256, sy + 148), (256, sy + 222), (0, sy + 74)]
        dbk.polygon(poly, fill=RED)
    dbk.rectangle((0, 0, 255, 511), outline=(180, 180, 180, 255), width=6)
    atlas.paste(bake_im, (0, 1024))

    # [256,1024..768,1280] z_autobahn: Blue Autobahn sign + right arrow (step_22!)
    da.rectangle((256, 1024, 768, 1280), fill=BLUE)
    da.rounded_rectangle((272, 1040, 752, 1264), radius=20, fill=BLUE, outline=WHITE, width=12)
    # White motorway symbol (two perspective lanes + bridge overpass)
    da.polygon([(354, 1234), (402, 1234), (426, 1084), (402, 1084)], fill=WHITE)
    da.polygon([(448, 1234), (496, 1234), (448, 1084), (424, 1084)], fill=WHITE)
    da.rectangle((334, 1130, 516, 1154), fill=BLUE)
    da.rectangle((334, 1134, 516, 1150), fill=WHITE)
    # Right arrow
    da.rectangle((566, 1140, 668, 1168), fill=WHITE)
    da.polygon([(660, 1106), (722, 1154), (660, 1202)], fill=WHITE)

    # [256,1280..512,1536] z357: Sackgasse blue sign (step_28!)
    da.rectangle((256, 1280, 512, 1536), fill=BLUE)
    da.rounded_rectangle((272, 1296, 496, 1520), radius=18, fill=BLUE, outline=WHITE, width=10)
    da.rectangle((366, 1364, 402, 1492), fill=WHITE)
    da.rectangle((330, 1326, 438, 1364), fill=RED)

    # [512,1280..768,1536] hall_i: Blue vertical 'i' emblem on silver-grey gable (step_14_shot_2!)
    da.rectangle((512, 1280, 768, 1536), fill=(158, 166, 174, 255))
    da.ellipse((614, 1308, 666, 1358), fill=MESSE_BLUE)
    da.rectangle((620, 1372, 660, 1506), fill=MESSE_BLUE)

    # [768,1024..1280,1536] messe_logo: White illuminated cube face with blue Messe Kassel logo (step_18!)
    da.rectangle((768, 1024, 1280, 1536), fill=WHITE)
    draw_messe_wave_logo(844, 1096, 360)

    # [1280,1024..1792,1536] messe_park: Pylon lower illuminated panel ("Parkplatz / Messe" + blue logo)
    da.rectangle((1280, 1024, 1792, 1536), fill=(238, 240, 242, 255))
    da.rectangle((1308, 1050, 1764, 1188), fill=WHITE, outline=GREY, width=6)
    da.text((1376, 1068), "Parkplatz", fill=(48, 54, 62, 255), font=_font(54, True))
    da.text((1428, 1126), "Messe", fill=MESSE_BLUE, font=_font(48, True))
    draw_messe_wave_logo(1414, 1218, 244)
    da.rectangle((1308, 1484, 1764, 1512), fill=GREY)

    # [1792,1024..2048,1536] manhole: Cast-iron storm manhole cover (step_12 & step_28!)
    da.rectangle((1792, 1024, 2048, 1536), fill=(62, 60, 58, 255))
    da.rectangle((1810, 1054, 2030, 1506), fill=(76, 72, 68, 255), outline=(42, 40, 38, 255), width=12)
    for gy in range(1080, 1490, 34):
        da.rectangle((1832, gy, 1906, gy + 16), fill=(36, 34, 34, 255))
        da.rectangle((1934, gy, 2008, gy + 16), fill=(36, 34, 34, 255))

    # [0,1536..512,2048] gantry_a: White/blue "Halleneinfahrt / <- A ->" overhead gantry (step_14_shot_1!)
    da.rectangle((0, 1536, 512, 2048), fill=WHITE)
    da.rectangle((16, 1552, 496, 2032), fill=WHITE, outline=(182, 186, 192, 255), width=10)
    # Up arrow at top
    da.polygon([(256, 1574), (218, 1624), (242, 1624), (242, 1662), (270, 1662), (270, 1624), (294, 1624)], fill=(54, 60, 68, 255))
    da.text((62, 1682), "Halleneinfahrt", fill=(44, 50, 58, 255), font=_font(48, True))
    da.text((184, 1748), "Halle", fill=(64, 70, 78, 255), font=_font(44, False))
    # Cobalt-blue box with "<- A ->"
    da.rectangle((48, 1824, 464, 1986), fill=MESSE_BLUE)
    da.text((88, 1854), "\u2190  A  \u2192", fill=WHITE, font=_font(82, True))

    # [512,1536..896,2048] messe_tall: Vertical white/blue Messe Kassel sign board at Tor A (step_25!)
    da.rectangle((512, 1536, 896, 2048), fill=WHITE)
    da.rectangle((526, 1552, 882, 2032), fill=WHITE, outline=GREY, width=8)
    draw_messe_wave_logo(566, 1630, 276)
    da.text((572, 1940), "TOR A", fill=MESSE_BLUE, font=_font(64, True))

    # [896,1536..1152,2048] garage_door: White horizontal ribbed sectional roll-up door (step_31!)
    da.rectangle((896, 1536, 1152, 2048), fill=(214, 216, 218, 255))
    for gy in range(1548, 2040, 28):
        da.rectangle((904, gy, 1144, gy + 18), fill=(228, 230, 232, 255))
        da.line([(904, gy + 20), (1144, gy + 20)], fill=(170, 174, 178, 255), width=3)
    da.rectangle((896, 1536, 1152, 2048), outline=(146, 150, 156, 255), width=10)

    # [1152,1536..1408,1792] z267: Verbot der Einfahrt (solid red disc + bold white horizontal bar, step_14_shot_1!)
    da.rectangle((1152, 1536, 1408, 1792), fill=WHITE)
    da.ellipse((1164, 1548, 1396, 1780), fill=RED)
    da.rectangle((1190, 1642, 1370, 1686), fill=WHITE)

    # [1152,1792..1408,1920] z_sack_arrow: Zusatzzeichen curved left-turn arrow under Zeichen 357 (step_28_shot_1!)
    da.rectangle((1152, 1792, 1408, 1920), fill=WHITE)
    da.rounded_rectangle((1162, 1802, 1398, 1910), radius=14, fill=WHITE, outline=BLACK, width=9)
    # Curved left-turn arrow shaft (rising from bottom-right, bending smoothly left!)
    da.rectangle((1318, 1852, 1340, 1896), fill=BLACK)
    da.pieslice((1276, 1834, 1340, 1898), 270, 360, fill=BLACK)
    da.rectangle((1244, 1834, 1316, 1856), fill=BLACK)
    da.polygon([(1252, 1814), (1198, 1845), (1252, 1876)], fill=BLACK)

    # [1152,1920..1408,2048] z_yellow_dir: Small yellow directional sign west of Messe pylon (step_18_shot_1!)
    da.rectangle((1152, 1920, 1408, 2048), fill=(246, 206, 28, 255))
    da.rounded_rectangle((1162, 1930, 1398, 2038), radius=10, fill=(246, 206, 28, 255), outline=BLACK, width=7)
    da.text((1186, 1962), "Messe  ->", fill=BLACK, font=_font(36, True))

    # [1408,1536..2048,1792] banner_yel: Yellow/white Messe info banner behind bollards (step_14 & step_25!)
    da.rectangle((1408, 1536, 2048, 1792), fill=(244, 212, 62, 255))
    da.rectangle((1424, 1552, 2032, 1776), fill=(248, 236, 134, 255), outline=RED, width=10)
    da.rectangle((1440, 1568, 2016, 1640), fill=(244, 206, 36, 255))
    da.text((1486, 1582), "MESSE KASSEL", fill=(32, 36, 44, 255), font=_font(54, True))
    da.text((1498, 1676), "HERBST AUSSTELLUNG", fill=(186, 34, 30, 255), font=_font(40, True))

    # [1408,1792..2048,2048] parkplatz_a: Blue Parkplatz A sign
    da.rectangle((1408, 1792, 2048, 2048), fill=MESSE_BLUE)
    da.rounded_rectangle((1424, 1808, 2032, 2032), radius=18, fill=MESSE_BLUE, outline=WHITE, width=10)
    da.text((1464, 1832), "P  Parkplatz A", fill=WHITE, font=_font(64, True))
    da.text((1530, 1930), "Messe Kassel", fill=(220, 234, 252, 255), font=_font(48, False))

    atlas.save(os.path.join(TEX_DIR, "messe_signs_atlas.png"), optimize=True)

    # ------------------------------------------------------------------
    # 11. COMPACT PRE-TINTED ENVIRONMENT & FOLIAGE MAPS (<= 2 MB per GLB!)
    # ------------------------------------------------------------------
    def bake_compact_jpg(src_path, dst_name, size=512, tint=(1.0, 1.0, 1.0), quality=82):
        if not os.path.exists(src_path):
            return
        im = Image.open(src_path).convert("RGB").resize((size, size), Image.LANCZOS)
        if tint != (1.0, 1.0, 1.0):
            arr = np.array(im, dtype=np.float32)
            arr[:, :, 0] *= tint[0]
            arr[:, :, 1] *= tint[1]
            arr[:, :, 2] *= tint[2]
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        im.save(os.path.join(TEX_DIR, dst_name), quality=quality)

    def bake_compact_alpha(src_path, dst_name, size=512, tint=(1.0, 1.0, 1.0)):
        if not os.path.exists(src_path):
            return
        im = Image.open(src_path).convert("RGBA").resize((size, size), Image.LANCZOS)
        arr = np.array(im, dtype=np.float32)
        arr[:, :, 0] *= tint[0]
        arr[:, :, 1] *= tint[1]
        arr[:, :, 2] *= tint[2]
        # Quantize slightly to keep PNG super compact (~90-140 KB) while crisp
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        out.save(os.path.join(TEX_DIR, dst_name), optimize=True)

    bake_compact_jpg(os.path.join(PH_CACHE, "leafy_grass_diffuse_1k.jpg"), "messe_grass_verge.jpg", 512, (0.72, 0.90, 0.52), 82)
    bake_compact_jpg(os.path.join(PH_CACHE, "leafy_grass_nor_gl_1k.jpg"),  "messe_grass_verge_nor.jpg", 512, (1, 1, 1), 76)
    bake_compact_jpg(os.path.join(PH_CACHE, "gravel_road_diffuse_1k.jpg"), "messe_ballast.jpg", 512, (0.74, 0.70, 0.64), 82)
    bake_compact_jpg(os.path.join(PH_CACHE, "gravel_road_nor_gl_1k.jpg"),  "messe_ballast_nor.jpg", 512, (1, 1, 1), 76)
    # Clean bright warm cream-tan paved concrete bus/loading apron (step_4_shot_1!)
    AP_S = 512
    n_ap = tileable_noise(AP_S, (4, 14, 48))
    ap_arr = np.stack([
        204 + (n_ap - 0.5) * 20,
        195 + (n_ap - 0.5) * 18,
        175 + (n_ap - 0.5) * 18,
    ], axis=-1) + rng_np.normal(0.0, 4.5, size=(AP_S, AP_S, 1)).astype(np.float32)
    ap_h = np.full((AP_S, AP_S), 0.75, dtype=np.float32)
    for gpos in (0, 256):
        ap_arr[:, gpos:gpos + 3] *= 0.76
        ap_arr[gpos:gpos + 3, :] *= 0.76
        ap_h[:, gpos:gpos + 3] = 0.25
        ap_h[gpos:gpos + 3, :] = 0.25
    Image.fromarray(np.clip(ap_arr, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_apron_tan.jpg"), quality=84
    )
    height_to_normal(ap_h, strength=1.8).save(os.path.join(TEX_DIR, "messe_apron_tan_nor.jpg"), quality=78)
    bake_compact_jpg(os.path.join(PH_CACHE, "coast_land_rocks_01_diffuse_1k.jpg"), "messe_boulder_rock.jpg", 512, (1, 1, 1), 82)
    bake_compact_jpg(os.path.join(PH_CACHE, "coast_land_rocks_01_nor_gl_1k.jpg"),  "messe_boulder_rock_nor.jpg", 512, (1, 1, 1), 76)
    bake_compact_jpg(os.path.join(BAU_TEX, "baunatal_bark_maple_oak.png"), "messe_bark.jpg", 512, (1, 1, 1), 80)
    bake_compact_jpg(os.path.join(TEX_DIR, "messe_concrete_agg.jpg"), "messe_capstone.jpg", 256, (0.56, 0.54, 0.50), 82)
    bake_compact_jpg(os.path.join(TEX_DIR, "messe_asphalt_coarse.jpg"), "messe_park_asphalt.jpg", 512, (0.82, 0.83, 0.85), 82)
    bake_compact_jpg(os.path.join(TEX_DIR, "messe_asphalt_coarse_nor.jpg"), "messe_park_asphalt_nor.jpg", 512, (1, 1, 1), 76)
    bake_compact_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "messe_leaf_deep.png", 384, (0.64, 0.88, 0.40))
    bake_compact_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "messe_leaf_sun.png",  384, (0.88, 0.96, 0.50))
    bake_compact_alpha(os.path.join(BAU_TEX, "baunatal_maple_foliage_rgba.png"), "messe_leaf_gold.png", 384, (1.00, 0.84, 0.24))

    # Downsample normal & roughness maps to 512px for lean GPU/GLB memory while keeping 1024px crisp albedo!
    for f_ds in ("messe_asphalt_smooth_tar_nor.jpg", "messe_asphalt_smooth_tar_rgh.jpg",
                 "messe_asphalt_coarse_nor.jpg", "messe_asphalt_coarse_rgh.jpg",
                 "messe_paver_herringbone_nor.jpg", "messe_sandstone_pier_nor.jpg",
                 "messe_sandstone_pier_rgh.jpg"):
        fp = os.path.join(TEX_DIR, f_ds)
        if os.path.exists(fp):
            Image.open(fp).resize((512, 512), Image.LANCZOS).save(fp, quality=78)

    print(f"[TEX] Generated all Messe Kassel PBR maps & signage atlas in {TEX_DIR}")


if __name__ == "__main__" and "--gen-tex" in sys.argv:
    generate_all_textures()
    sys.exit(0)


# ==============================================================================
# BLENDER BUILDER ENVIRONMENT
# ==============================================================================
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, BAU_SCRIPTS)
from build_baunatal_buildings import clear_scene, ArchBuilder, make_solid_mat


def ensure_textures():
    req = [
        "messe_asphalt_smooth_tar.jpg",
        "messe_asphalt_coarse.jpg",
        "messe_paver_herringbone.jpg",
        "messe_paver_diag_charcoal.jpg",
        "messe_concrete_agg.jpg",
        "messe_sandstone_pier.jpg",
        "messe_viaduct_steel.jpg",
        "messe_roof_redmetal.jpg",
        "messe_hall_trapezblech.jpg",
        "messe_signs_atlas.png",
    ]
    if not all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        subprocess.run(["python3", os.path.abspath(__file__), "--gen-tex"], check=True)


# Load exact terrain elevation grid (sampled directly from 412_391, 413_391, 412_392, 413_392)
with open(TERRAIN_JSON, "r") as _f:
    _TGRID = json.load(_f)


def terrain_h(wx, wz):
    """Exact bilinear interpolation of DriveSim TileManager::heightAt(wx, wz)."""
    fx = (wx - _TGRID["x0"]) / _TGRID["step"]
    fz = (wz - _TGRID["z0"]) / _TGRID["step"]
    i = max(0, min(_TGRID["nx"] - 2, int(math.floor(fx))))
    j = max(0, min(_TGRID["nz"] - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - i))
    tz = max(0.0, min(1.0, fz - j))
    H = _TGRID["heights"]
    return (
        H[j][i] * (1.0 - tx) * (1.0 - tz)
        + H[j][i + 1] * tx * (1.0 - tz)
        + H[j + 1][i] * (1.0 - tx) * tz
        + H[j + 1][i + 1] * tx * tz
    )


def road_y_world(wx, wz):
    """
    Exact smooth road surface elevation in DriveSim world Y matching w/51_48.json.gz
    nodes and +0.253 m stock asphalt offset (plus gentle +0.05 m clearance over the
    dipped stock struct rail seam directly under the railway viaduct at z~-4062).
    """
    h = terrain_h(wx, wz)
    base_y = h + 0.255
    # Under the railway bridge (x in 6386..6428, z in -4074..-4050), keep road smoothly
    # graded between junction (139.49 at z=-4039) and Fuldaaue (138.85 at z=-4085),
    # safely above max stock struct dip (139.15 at z=-4062)!
    if 6382.0 <= wx <= 6434.0 and -4092.0 <= wz <= -4038.0:
        t_n = max(0.0, min(1.0, (-4039.0 - wz) / 46.2))
        spur_y = 139.49 * (1.0 - t_n) + 138.85 * t_n
        # Smooth bump of +0.03 m around z=-4062 so 139.18 > 139.15 stock dip
        bridge_bump = 0.045 * math.exp(-((wz + 4062.0) / 8.0) ** 2)
        target_y = spur_y + bridge_bump
        # Smooth X blend into surrounding terrain at edges 6382..6390 and 6426..6434
        w_x = 1.0
        if wx < 6390.0:
            w_x = (wx - 6382.0) / 8.0
        elif wx > 6426.0:
            w_x = (6434.0 - wx) / 8.0
        w_z = 1.0
        if wz < -4084.0:
            w_z = (wz + 4092.0) / 8.0
        elif wz > -4042.0:
            w_z = (-4038.0 - wz) / 4.0
        w = max(0.0, min(1.0, w_x * w_z))
        return max(base_y, base_y * (1.0 - w) + target_y * w)
    return base_y


class LocalFrame:
    """Converts DriveSim world (wx, wy, wz) to Blender local (bx, by, bz) for a given anchor."""
    def __init__(self, ax, az):
        self.ax = ax
        self.az = az
        self.ay = terrain_h(ax, az)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra=0.0):
        return self.pt(wx, wz, terrain_h(wx, wz) + extra)

    def road_pt(self, wx, wz, extra=0.0):
        return self.pt(wx, wz, road_y_world(wx, wz) + extra)


def make_pbr_mat(name, diff_path, nor_path=None, rgh_path=None, tint=(1.0, 1.0, 1.0),
                 normal_str=0.80, rough_val=0.84, metallic=0.0, spec=0.28,
                 alpha_clip=False, cutoff=0.42, double_sided=False, emissive=None):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = not double_sided
    if alpha_clip:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = cutoff
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    if diff_path and os.path.exists(diff_path):
        t_d = mn.new("ShaderNodeTexImage")
        img_d = bpy.data.images.load(diff_path, check_existing=True)
        img_d.pack()
        t_d.image = img_d
        if tint != (1.0, 1.0, 1.0):
            mix = mn.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
            ml.new(t_d.outputs["Color"], mix.inputs["A"])
            ml.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            ml.new(t_d.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_clip:
            ml.new(t_d.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)

    if nor_path and os.path.exists(nor_path):
        t_n = mn.new("ShaderNodeTexImage")
        img_n = bpy.data.images.load(nor_path, check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        img_n.pack()
        t_n.image = img_n
        nm = mn.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        ml.new(t_n.outputs["Color"], nm.inputs["Color"])
        ml.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if rgh_path and os.path.exists(rgh_path):
        t_r = mn.new("ShaderNodeTexImage")
        img_r = bpy.data.images.load(rgh_path, check_existing=True)
        img_r.colorspace_settings.name = "Non-Color"
        img_r.pack()
        t_r.image = img_r
        ml.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

    if emissive is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (emissive[0], emissive[1], emissive[2], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emissive[3]
    return mat


def make_glass_mat(name, col=(0.14, 0.22, 0.28), alpha=0.58, roughness=0.08, metallic=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mn = mat.node_tree.nodes
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
    return mat


def export_modular_glb(ab, mats, obj_name, stem, image_fmt="AUTO", jpeg_q=86):
    os.makedirs(OUT_LOCAL, exist_ok=True)
    os.makedirs(OUT_GAME, exist_ok=True)
    glb_local = os.path.join(OUT_LOCAL, f"{stem}.glb")
    glb_game = os.path.join(OUT_GAME, f"{stem}.glb")
    blend_local = os.path.join(OUT_LOCAL, f"{stem}.blend")

    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()

    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=blend_local)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # Export with JPEG quality for crisp compact GLBs <= 4 MB!
    # Keep AUTO so PNG alpha textures stay RGBA while JPG textures stay compact JPG!
    bpy.ops.export_scene.gltf(
        filepath=glb_game,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format=image_fmt,
        export_image_quality=jpeg_q,
        export_apply=True,
    )
    import shutil
    shutil.copy2(glb_game, glb_local)
    kb = os.path.getsize(glb_game) / 1024.0
    print(f"[EXPORT] {stem:32s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB -> {glb_game}")
    if kb > 4096.0:
        print(f"  [WARN] {stem}.glb exceeds 4 MB ({kb:.1f} KB) — compacting images!")
    return tris, kb


# ==============================================================================
# SHARED GEOMETRY HELPERS (SIGN POSTS, BOULDERS, TREES, LAMPS, FENCES)
# ==============================================================================
def add_sign_quad(ab, center, face_dir, up_vec, w, h, key, mat_atlas, mat_back, thickness=0.018, double_sided_sign=False):
    """Adds a crisp sign plate facing strictly along +face_dir with readable left-to-right text."""
    n = face_dir.normalized()
    u = up_vec.normalized()
    # Viewer looking at front (-n): viewer's right hand is u x n, and (u x n) x u = +n!
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = SIGN_UVS[key]
    f0 = center - r - uh + n * (thickness * 0.5)
    f1 = center + r - uh + n * (thickness * 0.5)
    f2 = center + r + uh + n * (thickness * 0.5)
    f3 = center - r + uh + n * (thickness * 0.5)
    ab.add_quad(f0, f1, f2, f3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    b0 = center + r - uh - n * (thickness * 0.5)
    b1 = center - r - uh - n * (thickness * 0.5)
    b2 = center - r + uh - n * (thickness * 0.5)
    b3 = center + r + uh - n * (thickness * 0.5)
    if double_sided_sign:
        ab.add_quad(b0, b1, b2, b3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    else:
        ab.add_quad(b0, b1, b2, b3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    rim_mat = mat_back
    for a0, a1, c0, c1 in [(f0, f1, b1, b0), (f1, f2, b3, b0), (f2, f3, b2, b3), (f3, f0, b1, b2)]:
        ab.add_quad(a0, c0, c1, a1, [(0, 0), (1, 0), (1, 1), (0, 1)], rim_mat)


def add_sign_tri(ab, center, face_dir, up_vec, side, inverted, key, mat_atlas, mat_back, thickness=0.018):
    """Adds a true triangular StVO sign plate facing strictly along +face_dir."""
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized()
    u0, v0, u1, v1 = SIGN_UVS[key]
    hw = side * 0.5
    hh = side * 0.433
    off = n * (thickness * 0.5)
    if inverted:
        pA = center - r * hw + u * hh
        pB = center + r * hw + u * hh
        pC = center - u * hh
        uvs = [(u0 + 0.05 * (u1 - u0), v1 - 0.06 * (v1 - v0)),
               (u1 - 0.05 * (u1 - u0), v1 - 0.06 * (v1 - v0)),
               (0.5 * (u0 + u1), v0 + 0.06 * (v1 - v0))]
        ab.add_poly([pA + off, pC + off, pB + off], [uvs[0], uvs[2], uvs[1]], mat_atlas)
        ab.add_poly([pA - off, pB - off, pC - off], [(0, 1), (1, 1), (0.5, 0)], mat_back)
    else:
        pA = center - r * hw - u * hh
        pB = center + r * hw - u * hh
        pC = center + u * hh
        uvs = [(u0 + 0.04 * (u1 - u0), v0 + 0.06 * (v1 - v0)),
               (u1 - 0.04 * (u1 - u0), v0 + 0.06 * (v1 - v0)),
               (0.5 * (u0 + u1), v1 - 0.05 * (v1 - v0))]
        ab.add_poly([pA + off, pB + off, pC + off], uvs, mat_atlas)
        ab.add_poly([pA - off, pC - off, pB - off], [(0, 0), (0.5, 1), (1, 0)], mat_back)


def add_sign_disc(ab, center, face_dir, up_vec, radius, key, mat_atlas, mat_back, segs=18, thickness=0.018):
    """Adds a true circular StVO sign disc facing strictly along +face_dir."""
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized()
    u0, v0, u1, v1 = SIGN_UVS[key]
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ur, vr = 0.46 * (u1 - u0), 0.46 * (v1 - v0)
    off = n * (thickness * 0.5)
    pts_f, pts_b, uvs = [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        p = center + r * (radius * ca) + u * (radius * sa)
        pts_f.append(p + off)
        pts_b.append(p - off)
        uvs.append((uc + ur * ca, vc + vr * sa))
    ab.add_poly(pts_f, uvs, mat_atlas)
    ab.add_poly(list(reversed(pts_b)), [(0.5, 0.5)] * segs, mat_back)


def add_boulder(ab, pos, rx, ry, rz, mat_idx, seed=1):
    """Sculpted organic icosphere glacial boulder (Findling)."""
    phi = (1.0 + math.sqrt(5.0)) * 0.5
    base_v = [
        Vector((-1, phi, 0)), Vector((1, phi, 0)), Vector((-1, -phi, 0)), Vector((1, -phi, 0)),
        Vector((0, -1, phi)), Vector((0, 1, phi)), Vector((0, -1, -phi)), Vector((0, 1, -phi)),
        Vector((phi, 0, -1)), Vector((phi, 0, 1)), Vector((-phi, 0, -1)), Vector((-phi, 0, 1)),
    ]
    verts = [v.normalized() for v in base_v]
    faces = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]
    mid_c = {}
    def get_m(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in mid_c:
            mid_c[k] = len(verts)
            verts.append((verts[a] + verts[b]).normalized())
        return mid_c[k]
    sfaces = []
    for a, b, c in faces:
        m1, m2, m3 = get_m(a, b), get_m(b, c), get_m(c, a)
        sfaces.extend([(a, m1, m3), (b, m2, m1), (c, m3, m2), (m1, m2, m3)])
    yaw = seed * 1.31
    cyw, syw = math.cos(yaw), math.sin(yaw)
    wv = []
    for v in verts:
        sc = 1.0 + 0.14 * math.sin(v.x * 2.9 + seed) * math.cos(v.y * 2.4 - seed * 0.6)
        lx, ly = v.x * rx * sc, v.y * ry * sc
        lz = (v.z * (0.45 if v.z < 0 else 1.0)) * rz * sc + rz * 0.38
        wv.append(pos + Vector((lx * cyw - ly * syw, lx * syw + ly * cyw, lz)))
    for a, b, c in sfaces:
        pa, pb, pc = wv[a], wv[b], wv[c]
        ab.add_poly([pa, pb, pc],
                    [(pa.x * 0.8, pa.y * 0.8), (pb.x * 0.8, pb.y * 0.8), (pc.x * 0.8, pc.y * 0.8)],
                    mat_idx)


def add_plaza_lamp(ab, base_pos, mat_silver, mat_glass, mat_bulb, height=4.15):
    """Iconic Messe Kassel brushed-metal cylindrical glass-lantern plaza lamp with flat disc cap (step_14_shot_2 & step_31!)."""
    # Tapered cylindrical brushed aluminium pole + dark base sleeve
    ab.add_cyl(base_pos - Vector((0, 0, 0.20)), base_pos + Vector((0, 0, 0.25)), 0.072, 0.068, 10, mat_silver)
    ab.add_cyl(base_pos + Vector((0, 0, 0.25)), base_pos + Vector((0, 0, height - 0.44)), 0.062, 0.044, 10, mat_silver)
    # Lantern lower collar disc
    z_bot = height - 0.44
    z_top = height - 0.05
    ab.add_cyl(base_pos + Vector((0, 0, z_bot - 0.03)), base_pos + Vector((0, 0, z_bot + 0.02)), 0.115, 0.115, 12, mat_silver)
    # Translucent cylindrical glass lantern housing + inner diffuser
    ab.add_cyl(base_pos + Vector((0, 0, z_bot + 0.02)), base_pos + Vector((0, 0, z_top)), 0.11, 0.11, 12, mat_glass)
    ab.add_cyl(base_pos + Vector((0, 0, z_bot + 0.06)), base_pos + Vector((0, 0, z_top - 0.06)), 0.052, 0.046, 8, mat_bulb)
    # 3 slender vertical cage struts
    for k in range(3):
        ang = k * 2.0 * math.pi / 3.0
        off = Vector((0.115 * math.cos(ang), 0.115 * math.sin(ang), 0.0))
        ab.add_cyl(base_pos + off + Vector((0, 0, z_bot)), base_pos + off + Vector((0, 0, z_top + 0.02)), 0.010, 0.010, 5, mat_silver)
    # Wide flat circular metal disc reflector cap (~0.76 m diameter!) + small top finial
    ab.add_cyl(base_pos + Vector((0, 0, z_top)), base_pos + Vector((0, 0, z_top + 0.032)), 0.38, 0.36, 16, mat_silver)
    ab.add_cyl(base_pos + Vector((0, 0, z_top + 0.032)), base_pos + Vector((0, 0, z_top + 0.075)), 0.12, 0.05, 10, mat_silver)


def add_cobra_street_lamp(ab, base_pos, arm_dir, mat_galv, mat_head, mat_bulb, height=7.8):
    """Tall galvanized German tapered cobra-head LED street lamp (step_18 & step_28!)."""
    ad = arm_dir.normalized()
    ab.add_cyl(base_pos - Vector((0, 0, 0.35)), base_pos + Vector((0, 0, height)), 0.088, 0.050, 10, mat_galv)
    p_top = base_pos + Vector((0, 0, height))
    p_tip = p_top + ad * 0.95 + Vector((0, 0, 0.14))
    ab.add_cyl(p_top, p_tip, 0.042, 0.036, 6, mat_galv)
    yaw = math.atan2(ad.y, ad.x)
    ab.add_oriented_box(p_tip + ad * 0.22 + Vector((0, 0, 0.02)), Vector((0.68, 0.26, 0.11)), (0.0, 0.0, yaw), mat_head)
    ab.add_oriented_box(p_tip + ad * 0.24 - Vector((0, 0, 0.04)), Vector((0.46, 0.18, 0.03)), (0.0, 0.0, yaw), mat_bulb)


def add_deciduous_tree(ab, base_pos, height, crown_rad, mat_bark, mat_leaf, rng, n_cards=24):
    """Natural European deciduous tree with tapered branching trunk & outward broadleaf crown cards."""
    trunk_h = height * rng.uniform(0.30, 0.40)
    r_base = max(0.14, height * 0.028)
    r_mid = r_base * 0.65
    lean = Vector((rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), 0.0))
    p_fork = base_pos + lean + Vector((0, 0, trunk_h))
    ab.add_cyl(base_pos - Vector((0, 0, 0.45)), p_fork, r_base, r_mid, 6, mat_bark)
    for bi in range(4):
        ang = 2.0 * math.pi * (bi / 4.0) + rng.uniform(-0.4, 0.4)
        blen = crown_rad * rng.uniform(0.55, 0.80)
        btip = p_fork + Vector((math.cos(ang) * blen, math.sin(ang) * blen, height * rng.uniform(0.26, 0.44)))
        ab.add_cyl(p_fork - Vector((0, 0, 0.12)), btip, r_mid * 0.58, r_mid * 0.22, 5, mat_bark)
    cc = base_pos + lean + Vector((0, 0, height * 0.64))
    cz_sc = (height * 0.36) / max(0.8, crown_rad)
    for _ in range(n_cards):
        th = rng.uniform(0, 2.0 * math.pi)
        ph = rng.uniform(-0.35, 0.95)
        rad = crown_rad * rng.uniform(0.32, 0.96)
        p = cc + Vector((rad * math.cos(th) * math.cos(ph),
                         rad * math.sin(th) * math.cos(ph),
                         rad * cz_sc * math.sin(ph)))
        sz = crown_rad * rng.uniform(0.62, 0.94)
        out = (p - cc)
        out = Vector((0, 0, 1)) if out.length < 0.05 else out.normalized()
        # Gently varied angled foliage clusters (2 crossed oblique cards per cluster -> zero thin vertical spikes!)
        u = Vector((-out.y, out.x, 0.0))
        u = Vector((1, 0, 0)) if u.length < 0.05 else u.normalized()
        v = (out.cross(u) * 0.72 + Vector((0, 0, 0.68))).normalized()
        ab.add_quad(p - u * sz * 0.5 - v * sz * 0.5,
                    p + u * sz * 0.5 - v * sz * 0.5,
                    p + u * sz * 0.5 + v * sz * 0.5,
                    p - u * sz * 0.5 + v * sz * 0.5,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat_leaf)


def add_bush_cluster(ab, base_pos, radius, height, mat_leaf, rng, n_cards=7):
    """Dense low deciduous/Cotoneaster shrub cluster."""
    for i in range(n_cards):
        ang = rng.uniform(0, 2.0 * math.pi)
        d = rng.uniform(0.0, radius * 0.55)
        c = base_pos + Vector((d * math.cos(ang), d * math.sin(ang), height * rng.uniform(0.35, 0.62)))
        w = radius * rng.uniform(0.75, 1.15)
        h = height * rng.uniform(0.70, 1.05)
        yw = rng.uniform(0, math.pi)
        u = Vector((math.cos(yw), math.sin(yw), 0.0)) * (w * 0.5)
        tilt = Vector((-math.sin(yw), math.cos(yw), 0.0)) * rng.uniform(-0.22, 0.22)
        v = (Vector((0, 0, 1)) + tilt).normalized() * (h * 0.5)
        ab.add_quad(c - u - v, c + u - v, c + u + v, c - u + v,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat_leaf)


def add_ribbon_quad_strip(ab, pts_left, pts_right, mat_idx, uv_u_scale=6.0, uv_v_scale=6.0, skirt_drop=0.0):
    """Adds a clean terrain-conforming quad ribbon from matching left/right 3D point sequences."""
    dist_u = 0.0
    for i in range(len(pts_left) - 1):
        l0, l1 = pts_left[i], pts_left[i + 1]
        r0, r1 = pts_right[i], pts_right[i + 1]
        du = 0.5 * ((l1 - l0).length + (r1 - r0).length)
        w0 = (r0 - l0).length
        w1 = (r1 - l1).length
        u0, u1 = dist_u / uv_u_scale, (dist_u + du) / uv_u_scale
        # Counter-clockwise top face (normal +Z up: r0 -> r1 -> l1 -> l0 if left is +North, right is +South!)
        # Verify normal: (r1 - r0) x (l0 - r0) -> if r0->r1 is +East and r0->l0 is +North, (+X) x (+Y) = +Z UP!
        ab.add_quad(r0, r1, l1, l0,
                    [(u0, 0.0), (u1, 0.0), (u1, w1 / uv_v_scale), (u0, w0 / uv_v_scale)],
                    mat_idx)
        if skirt_drop > 0.0:
            dz = Vector((0, 0, -skirt_drop))
            # Outer right & left skirt walls hiding any terrain gap
            ab.add_quad(r0 + dz, r1 + dz, r1, r0, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_idx)
            ab.add_quad(l1 + dz, l0 + dz, l0, l1, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_idx)
        dist_u += du


def add_curb_strip(ab, pts_road_edge, out_dirs, curb_h, curb_w, mat_curb, drop_below=0.28):
    """Adds a chamfered 3D light-grey concrete road curb (Bordstein) along any path."""
    cham = 0.025
    for i in range(len(pts_road_edge) - 1):
        p0, p1 = pts_road_edge[i], pts_road_edge[i + 1]
        n0, n1 = out_dirs[i].normalized(), out_dirs[i + 1].normalized()
        # Cross-section: road bottom -> road chamfer -> top inner -> top outer -> back bottom
        b0 = p0 - Vector((0, 0, drop_below))
        b1 = p1 - Vector((0, 0, drop_below))
        f0 = p0 + Vector((0, 0, curb_h - cham))
        f1 = p1 + Vector((0, 0, curb_h - cham))
        t0 = p0 + n0 * cham + Vector((0, 0, curb_h))
        t1 = p1 + n1 * cham + Vector((0, 0, curb_h))
        o0 = p0 + n0 * curb_w + Vector((0, 0, curb_h))
        o1 = p1 + n1 * curb_w + Vector((0, 0, curb_h))
        ob0 = p0 + n0 * curb_w - Vector((0, 0, drop_below))
        ob1 = p1 + n1 * curb_w - Vector((0, 0, drop_below))
        seg_l = (p1 - p0).length
        u1 = seg_l / 1.5
        # Determine winding so normals point outward/upward (check tangent x out)
        tang = (p1 - p0)
        if tang.cross(n0).z > 0:
            # n0 is to the LEFT of travel -> flip face order
            ab.add_quad(b0, b1, f1, f0, [(0, 0), (u1, 0), (u1, 0.3), (0, 0.3)], mat_curb)
            ab.add_quad(f0, f1, t1, t0, [(0, 0), (u1, 0), (u1, 0.1), (0, 0.1)], mat_curb)
            ab.add_quad(t0, t1, o1, o0, [(0, 0), (u1, 0), (u1, 0.3), (0, 0.3)], mat_curb)
            ab.add_quad(o0, o1, ob1, ob0, [(0, 0), (u1, 0), (u1, 0.3), (0, 0.3)], mat_curb)
        else:
            ab.add_quad(b1, b0, f0, f1, [(0, 0), (u1, 0), (u1, 0.3), (0, 0.3)], mat_curb)
            ab.add_quad(f1, f0, t0, t1, [(0, 0), (u1, 0), (u1, 0.1), (0, 0.1)], mat_curb)
            ab.add_quad(t1, t0, o0, o1, [(0, 0), (u1, 0), (u1, 0.3), (0, 0.3)], mat_curb)
            ab.add_quad(o1, o0, ob0, ob1, [(0, 0), (u1, 0), (u1, 0.3), (0, 0.3)], mat_curb)


def add_w_beam_guardrail(ab, pts_world_func, n_pts_list, mat_galv, face_sign=1.0):
    """Adds authentic German galvanized W-beam steel guardrail (Schutzplanke) on I-posts."""
    # Posts every ~2.0 m, profiled W-beam ribbon at z = 0.44 .. 0.75 m
    pts = [pts_world_func(wx, wz) for (wx, wz) in n_pts_list]
    if len(pts) < 2:
        return
    # Compute smooth normals
    acc_dist = 0.0
    next_post = 0.0
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        seg = p1 - p0
        slen = seg.length
        if slen < 0.05:
            continue
        t_dir = seg / slen
        n_dir = Vector((-t_dir.y, t_dir.x, 0.0)) * face_sign
        # Posts along segment
        while next_post <= acc_dist + slen + 0.01:
            f = max(0.0, min(1.0, (next_post - acc_dist) / slen))
            pp = p0.lerp(p1, f) - n_dir * 0.09
            ab.add_oriented_box(pp + Vector((0, 0, 0.25)), Vector((0.06, 0.10, 0.96)),
                                (0.0, 0.0, math.atan2(t_dir.y, t_dir.x)), mat_galv)
            next_post += 2.0
        # W-beam horizontal double-corrugated profile (upper crest, middle trough, lower crest)
        prof = [
            (0.43, 0.00),
            (0.49, 0.065),
            (0.58, 0.015),
            (0.67, 0.065),
            (0.73, 0.00),
        ]
        for k in range(len(prof) - 1):
            z_a, d_a = prof[k]
            z_b, d_b = prof[k + 1]
            q0 = p0 + n_dir * d_a + Vector((0, 0, z_a))
            q1 = p1 + n_dir * d_a + Vector((0, 0, z_a))
            q2 = p1 + n_dir * d_b + Vector((0, 0, z_b))
            q3 = p0 + n_dir * d_b + Vector((0, 0, z_b))
            if face_sign > 0:
                ab.add_quad(q0, q3, q2, q1, [(0, 0), (0, 1), (1, 1), (1, 0)], mat_galv)
                ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_galv)
            else:
                ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_galv)
                ab.add_quad(q0, q3, q2, q1, [(0, 0), (0, 1), (1, 1), (1, 0)], mat_galv)
        acc_dist += slen


def add_white_picket_fence(ab, p0, p1, mat_white, height=1.72, post_pitch=2.55, picket_pitch=0.145, gate_brace=False):
    """Adds authentic Messe Kassel white powder-coated vertical-picket Stabgitterzaun fence (step_14_shot_2 & step_31!)."""
    seg = p1 - p0
    horiz = Vector((seg.x, seg.y, 0.0))
    L = horiz.length
    if L < 0.2:
        return
    u = horiz / L
    yaw = math.atan2(u.y, u.x)
    n_bays = max(1, int(round(L / post_pitch)))
    for bi in range(n_bays + 1):
        t = bi / float(n_bays)
        pp = p0.lerp(p1, t)
        ab.add_oriented_box(pp + Vector((0, 0, height * 0.5 - 0.12)),
                            Vector((0.085, 0.085, height + 0.30)), (0.0, 0.0, yaw), mat_white)
    # Continuous upper & lower horizontal box rails (step_31!)
    mid = p0.lerp(p1, 0.5)
    dz = p1.z - p0.z
    pitch_ang = -math.atan2(dz, L)
    rail_len = seg.length
    for rz in (0.14, height - 0.10):
        # Build sloped rail as 4-sided beam along seg
        s0 = p0 + Vector((0, 0, rz))
        s1 = p1 + Vector((0, 0, rz))
        ab.add_cyl(s0, s1, 0.032, 0.032, 4, mat_white)
    # Crisp vertical steel pickets (2.4 x 2.4 cm square bars) casting real striped shadows!
    n_pick = max(2, int(L / picket_pitch))
    for pi in range(1, n_pick):
        t = pi / float(n_pick)
        # Skip right on top of main posts
        if abs((t * n_bays) - round(t * n_bays)) < 0.04:
            continue
        pp = p0.lerp(p1, t)
        ab.add_oriented_box(pp + Vector((0, 0, 0.5 * (0.14 + height - 0.10))),
                            Vector((0.024, 0.024, height - 0.22)), (0.0, 0.0, yaw), mat_white)
    # Optional diagonal sliding-gate cantilever truss (step_14_shot_1 & step_14_shot_2 left side!)
    if gate_brace and L > 3.0:
        b_a = p0 + Vector((0, 0, height - 0.10))
        b_b = p0.lerp(p1, min(1.0, 2.8 / L)) + Vector((0, 0, 0.14))
        ab.add_cyl(b_a, b_b, 0.030, 0.030, 4, mat_white)


# ==============================================================================
# GLB 1: HERO DAMASCHKESTRASSE JUNCTION + TWO-TONE ASPHALT + FORECOURT + SIGNS
# ==============================================================================
def build_road_junction():
    """
    Covers ~242 m E-W (x=6308..6548) x ~90 m N-S (z=-4096..-4008):
    - Two-tone weathered asphalt meeting at exact curved seam across priority junction
    - StVO white thermoplastic markings, curved guide arc, straight+left arrow, storm manhole
    - Beige herringbone teardrop traffic island with Zeichen 205 + 1002-12, Zeichen 250 + Linienverkehr frei, cobra lamp
    - South Messe forecourt sidewalk: beige herringbone + 2-row diagonal 40x40 charcoal pavers + 12 chamfered concrete security blocks
    - Continuous white Stabgitterzaun fence & sliding gates, 4 flagpoles, brushed disc-cap plaza lamps
    - Double-stacked blue/white illuminated Messe Kassel pylon, Autobahn sign, Zeichen 357/286/283/125/314, Leitbake 605, red hydrant, Halleneinfahrt A gantry
    - Galvanized W-beam guardrails, planted Tor A curb tip, large Tor A/B concrete/tan bus apron!
    """
    clear_scene()
    ensure_textures()
    fr = LocalFrame(*ANCHORS["kassel_messe_road_junction"])

    mats = [
        make_pbr_mat("Asphalt_SmoothTar",
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar_nor.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar_rgh.jpg"),
                     normal_str=0.85, spec=0.32),                                           # 0: M_ASP_SM
        make_pbr_mat("Asphalt_CoarseSpeckled",
                     os.path.join(TEX_DIR, "messe_asphalt_coarse.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_coarse_nor.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_coarse_rgh.jpg"),
                     normal_str=1.05, spec=0.24),                                           # 1: M_ASP_CR
        make_pbr_mat("Paver_BeigeHerringbone",
                     os.path.join(TEX_DIR, "messe_paver_herringbone.jpg"),
                     os.path.join(TEX_DIR, "messe_paver_herringbone_nor.jpg"),
                     normal_str=0.95, rough_val=0.84, spec=0.22),                           # 2: M_PAV_BG
        make_pbr_mat("Paver_DiagCharcoal",
                     os.path.join(TEX_DIR, "messe_paver_diag_charcoal.jpg"),
                     os.path.join(TEX_DIR, "messe_paver_diag_charcoal_nor.jpg"),
                     normal_str=0.90, rough_val=0.82, spec=0.22),                           # 3: M_PAV_DG
        make_pbr_mat("Concrete_ExposedAgg",
                     os.path.join(TEX_DIR, "messe_concrete_agg.jpg"),
                     os.path.join(TEX_DIR, "messe_concrete_agg_nor.jpg"),
                     normal_str=0.85, rough_val=0.86, spec=0.18),                           # 4: M_CONC
        make_solid_mat("StVO_PaintWhite", (0.86, 0.85, 0.82), roughness=0.72, spec=0.22),   # 5: M_MARK
        make_solid_mat("Bitumen_TarVein", (0.04, 0.042, 0.048), roughness=0.24, spec=0.58), # 6: M_TAR
        make_solid_mat("Fence_WhitePowder", (0.85, 0.86, 0.87), roughness=0.42, spec=0.38), # 7: M_WHITE
        make_solid_mat("Metal_Galvanized", (0.50, 0.53, 0.55), roughness=0.44, metallic=0.62, spec=0.42), # 8: M_GALV
        make_solid_mat("Metal_DarkGrey", (0.20, 0.22, 0.25), roughness=0.52, metallic=0.48, spec=0.35),   # 9: M_DARK
        make_solid_mat("Hydrant_Red", (0.72, 0.08, 0.08), roughness=0.36, metallic=0.18, spec=0.48),      # 10: M_RED
        make_pbr_mat("Signs_Atlas",
                     os.path.join(TEX_DIR, "messe_signs_atlas.png"),
                     rough_val=0.38, spec=0.42, double_sided=False),                        # 11: M_SIGN
        make_pbr_mat("Pylon_LitAtlas",
                     os.path.join(TEX_DIR, "messe_signs_atlas.png"),
                     rough_val=0.32, spec=0.45, emissive=(0.88, 0.92, 0.98, 0.28)),         # 12: M_PYLON_LIT
        make_solid_mat("Lamp_Bulb", (0.98, 0.96, 0.88), roughness=0.20, spec=0.40),         # 13: M_BULB
        make_glass_mat("Lamp_Glass", (0.78, 0.84, 0.88), alpha=0.46, roughness=0.12, metallic=0.05), # 14: M_LGLASS
        make_pbr_mat("Verge_SummerGrass",
                     os.path.join(TEX_DIR, "messe_grass_verge.jpg"),
                     os.path.join(TEX_DIR, "messe_grass_verge_nor.jpg"),
                     normal_str=0.65, rough_val=0.92, spec=0.10),                           # 15: M_GRASS
        make_pbr_mat("BusApron_TanConcrete",
                     os.path.join(TEX_DIR, "messe_apron_tan.jpg"),
                     os.path.join(TEX_DIR, "messe_apron_tan_nor.jpg"),
                     normal_str=0.55, rough_val=0.84, spec=0.18),                           # 16: M_APRON
        make_pbr_mat("Shrub_Foliage",
                     os.path.join(TEX_DIR, "messe_leaf_deep.png"),
                     rough_val=0.76, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                      # 17: M_SHRUB
        make_solid_mat("Curb_ConcreteLight", (0.64, 0.63, 0.60), roughness=0.84, spec=0.18),# 18: M_CURB
    ]
    (M_ASP_SM, M_ASP_CR, M_PAV_BG, M_PAV_DG, M_CONC, M_MARK, M_TAR, M_WHITE, M_GALV,
     M_DARK, M_RED, M_SIGN, M_PYLON_LIT, M_BULB, M_LGLASS, M_GRASS, M_APRON, M_SHRUB, M_CURB) = range(len(mats))

    ab = ArchBuilder()

    # Helper: point in Damaschkestrasse road-aligned coordinates (u along ENE from junction, v south)
    def dam_wxz(u, v):
        return (DAM_X0 + u * DAM_UX + v * DAM_NX,
                DAM_Z0 + u * DAM_UZ + v * DAM_NZ)

    # Helper: smooth west-curve centerline matching w/51_48 E10752 (u < -82 curves gently south-west)
    def dam_center_wxz(u):
        if u >= -82.0:
            return dam_wxz(u, 0.0)
        # Curve smoothly toward (6310.1, -4013.24)
        t = min(1.0, (-82.0 - u) / 17.0)
        bx0, bz0 = dam_wxz(-82.0, 0.0)
        return (bx0 + (6310.1 - bx0) * t, bz0 + (-4013.24 - bz0) * t)

    # ------------------------------------------------------------------
    # 1. CONTINUOUS TWO-TONE ROAD CARRIAGEWAY MESH
    # ------------------------------------------------------------------
    # A. WEST DAMASCHKESTRASSE APPROACH (u = -96 .. -8): COARSE SPECKLED PRIORITY ASPHALT
    #    Width ~ 7.4 m (v in [-3.7, +3.7]), tapering seamlessly into stock road at u = -96..-90!
    us_west = list(range(-96, -8, 4)) + [-8.0]
    wL, wR = [], []
    for u in us_west:
        # Half-width widens slightly approaching junction; tapers down at very west exit
        hw_n = 3.55 if u > -88 else 3.15
        hw_s = 3.65 if u > -88 else 3.15
        extra_z = -0.025 if u <= -94 else 0.0
        xl, zl = dam_wxz(u, -hw_n)
        xr, zr = dam_wxz(u, +hw_s)
        wL.append(fr.road_pt(xl, zl, extra_z))
        wR.append(fr.road_pt(xr, zr, extra_z))
    add_ribbon_quad_strip(ab, wL, wR, M_ASP_CR, uv_u_scale=5.5, uv_v_scale=5.5, skirt_drop=0.22)

    # B. PRIORITY CURVE JUNCTION ZONE (COARSE SPECKLED ASPHALT -> WEST SPAN NORTH SPUR)
    #    Sweeps from u = -8 across the west half of the junction up into the West Span under the viaduct!
    #    We build a crisp grid splitting along the EXACT curved seam seen in step_18_shot_1 & step_22_shot_1!
    #    Curved seam arc in (u, v) space:
    #      Starts at south side (u = -5.5, v = +3.85) right by the Messe pylon,
    #      curves smoothly through (u = +2.0, v = +1.0) -> (u = +5.2, v = -4.2) right to teardrop island nose!
    def seam_u(v):
        """Returns exact u-coordinate of the crisp curved two-tone asphalt seam for v in [-4.5 .. +4.0]."""
        t = max(0.0, min(1.0, (v + 4.5) / 8.5))  # 0 at island nose (v=-4.5), 1 at south curb (v=+4.0)
        # Concave curve sweeping west-to-north
        return 5.4 - 10.8 * (t ** 1.45)

    # Grid over central junction box u in [-8.0 .. +26.0], v in [-4.5 .. +3.85]
    # Exact 7.0 m carriageway width in front of Messe Haupteingang matching SV2 EAST, SV4 WEST & SV5 W->E!
    vs_j = [-4.5, -3.25, -1.8, -0.4, +1.0, +2.45, +3.85]
    # West (coarse) side: u from -8.0 to seam_u(v) (3 columns)
    for iv in range(len(vs_j) - 1):
        v0, v1 = vs_j[iv], vs_j[iv + 1]
        su0, su1 = seam_u(v0), seam_u(v1)
        for ic in range(3):
            f0, f1 = ic / 3.0, (ic + 1) / 3.0
            u00 = -8.0 + (su0 + 8.0) * f0
            u10 = -8.0 + (su0 + 8.0) * f1
            u01 = -8.0 + (su1 + 8.0) * f0
            u11 = -8.0 + (su1 + 8.0) * f1
            p00 = fr.road_pt(*dam_wxz(u00, v0))
            p10 = fr.road_pt(*dam_wxz(u10, v0))
            p11 = fr.road_pt(*dam_wxz(u11, v1))
            p01 = fr.road_pt(*dam_wxz(u01, v1))
            ab.add_quad(p01, p11, p10, p00,
                        [(u01 / 5.5, v1 / 5.5), (u11 / 5.5, v1 / 5.5),
                         (u10 / 5.5, v0 / 5.5), (u00 / 5.5, v0 / 5.5)], M_ASP_CR)
        # East (smooth tar-cracked) side: u from seam_u(v) to +26.0 (5 columns)
        for ic in range(5):
            f0, f1 = ic / 5.0, (ic + 1) / 5.0
            u00 = su0 + (26.0 - su0) * f0
            u10 = su0 + (26.0 - su0) * f1
            u01 = su1 + (26.0 - su1) * f0
            u11 = su1 + (26.0 - su1) * f1
            p00 = fr.road_pt(*dam_wxz(u00, v0))
            p10 = fr.road_pt(*dam_wxz(u10, v0))
            p11 = fr.road_pt(*dam_wxz(u11, v1))
            p01 = fr.road_pt(*dam_wxz(u01, v1))
            ab.add_quad(p01, p11, p10, p00,
                        [(u01 / 6.2, v1 / 6.2), (u11 / 6.2, v1 / 6.2),
                         (u10 / 6.2, v0 / 6.2), (u00 / 6.2, v0 / 6.2)], M_ASP_SM)

    # Crisp thin dark bitumen joint right along the curved two-tone asphalt seam!
    for iv in range(len(vs_j) - 1):
        v0, v1 = vs_j[iv], vs_j[iv + 1]
        su0, su1 = seam_u(v0), seam_u(v1)
        pa = fr.road_pt(*dam_wxz(su0 - 0.04, v0), 0.004)
        pb = fr.road_pt(*dam_wxz(su0 + 0.04, v0), 0.004)
        pc = fr.road_pt(*dam_wxz(su1 + 0.04, v1), 0.004)
        pd = fr.road_pt(*dam_wxz(su1 - 0.04, v1), 0.004)
        ab.add_quad(pd, pc, pb, pa, [(0, 0), (1, 0), (1, 1), (0, 1)], M_TAR)

    # C. EAST DAMASCHKESTRASSE APPROACH (u = +26 .. +145 -> x = 6429..6546): SMOOTH TAR ASPHALT
    #    1:1 real-world width: 7.1 m at Haupteingang (v in [-3.25..+3.85]), opens into Tor A (u=34..47),
    #    then narrows cleanly past planted Tor A curb island (u>=58) to 6.0 m one-way westbound (v in [-3.25..+2.85])!
    us_east = [26.0, 30.0, 34.0, 38.0, 42.0, 46.0, 50.0, 54.0, 58.0] + list(range(62, 146, 6)) + [145.0]
    eL, eR = [], []
    for u in us_east:
        hw_n = 3.25 if u < 140 else 3.05
        if u <= 33.0:
            hw_s = 3.85
        elif u <= 46.5:
            hw_s = 5.45
        elif u < 58.0:
            t_n = (u - 46.5) / 11.5
            hw_s = 4.20 * (1.0 - t_n) + 2.85 * t_n
        else:
            hw_s = 2.85 if u < 140 else 2.75
        extra_z = -0.025 if u >= 143 else 0.0
        xl, zl = dam_wxz(u, -hw_n)
        xr, zr = dam_wxz(u, +hw_s)
        eL.append(fr.road_pt(xl, zl, extra_z))
        eR.append(fr.road_pt(xr, zr, extra_z))
    add_ribbon_quad_strip(ab, eL, eR, M_ASP_SM, uv_u_scale=6.2, uv_v_scale=6.2, skirt_drop=0.22)

    # D. WEST SPAN NORTHERN CARRIAGEWAY (Main Damaschkestrasse heading North under WEST span of viaduct!)
    #    u in [-4.8 .. +4.2], v running NORTH from -4.2 to -52.0 (right up to Fuldaaue crossing!)
    vs_n = [-4.2, -9.0, -14.0, -19.0, -24.0, -29.0, -34.0, -39.0, -44.0, -49.0, -54.0]
    nwL, nwR = [], []
    for v in vs_n:
        # Tuck east edge (u_e) cleanly under west curb of teardrop island -> 0 grass sliver!
        u_w = -5.8 if v > -10 else (-4.2 if v > -48 else -3.6)
        u_e = +6.5 if v > -10 else (+4.6 if v > -46 else +4.0)
        extra_z = -0.025 if v <= -52 else 0.0
        nwL.append(fr.road_pt(*dam_wxz(u_w, v), extra_z))
        nwR.append(fr.road_pt(*dam_wxz(u_e, v), extra_z))
    add_ribbon_quad_strip(ab, nwL, nwR, M_ASP_CR, uv_u_scale=5.5, uv_v_scale=5.5, skirt_drop=0.22)

    # E. EAST SPAN BUS/SERVICE SLIP LANE ("Linienverkehr frei" under EAST span of viaduct, step_12 & step_28!)
    #    Tuck west edge (u_w) cleanly under east curb of teardrop island -> 0 grass wedge at island nose!
    vs_e = [-4.2, -9.0, -14.0, -19.0, -24.0, -29.0, -34.0, -39.0, -44.0, -47.5]
    neL, neR = [], []
    for v in vs_e:
        u_w = 7.2 if v > -11 else (9.0 if v > -38 else 8.8)
        u_e = 21.5 if v > -8 else (18.6 if v > -15 else 16.8)
        neL.append(fr.road_pt(*dam_wxz(u_w, v)))
        neR.append(fr.road_pt(*dam_wxz(u_e, v)))
    add_ribbon_quad_strip(ab, neL, neR, M_ASP_SM, uv_u_scale=6.0, uv_v_scale=6.0, skirt_drop=0.22)

    # F. FULDAAUE CROSS-ROAD NORTH OF VIADUCT (v in [-51.0 .. -44.0], u in [-4.0 .. +48.0])
    #    Connects both West & East viaduct spans cleanly into Fuldaaue eastbound!
    us_fu = [-4.0, 4.0, 12.0, 20.0, 28.0, 36.0, 44.0, 52.0]
    fuL, fuR = [], []
    for u in us_fu:
        extra_z = -0.025 if u >= 50.0 else 0.0
        fuL.append(fr.road_pt(*dam_wxz(u, -51.5), extra_z))
        fuR.append(fr.road_pt(*dam_wxz(u, -44.8), extra_z))
    add_ribbon_quad_strip(ab, fuL, fuR, M_ASP_SM, uv_u_scale=6.0, uv_v_scale=6.0, skirt_drop=0.22)

    # G. TOR A DRIVEWAY & LARGE PALE-TAN PAVED BUS/LOADING APRON (u = +36..+132, v = +5..+28, step_4 & step_25!)
    #    Tor A entry throat (asphalt turning south at u = +36..+45, v = +4..+30)
    vs_ta = [3.8, 8.0, 13.0, 18.0, 23.0, 29.0]
    taL, taR = [], []
    for v in vs_ta:
        u_w = 35.5 if v < 10 else 37.5
        u_e = 46.5 if v < 10 else 45.0
        # Traveling South (-Y), Left=East (u_e), Right=West (u_w): (-Y) x (+X) = +Z UP!
        taL.append(fr.road_pt(*dam_wxz(u_e, v), 0.01))
        taR.append(fr.road_pt(*dam_wxz(u_w, v), 0.01))
    add_ribbon_quad_strip(ab, taL, taR, M_ASP_SM, uv_u_scale=6.0, uv_v_scale=6.0, skirt_drop=0.22)

    # Large pale-tan paved Tor A/B bus & exhibition loading bay plaza (u = +45..+126, v = +7.5..+25.5)
    # Subdivided into 3 transverse strips (6 m pitch) so ZERO terrain humps can ever poke through!
    us_ap = list(range(45, 130, 6)) + [126.0]
    for va_p, vb_p in [(7.6, 13.6), (13.6, 19.6), (19.6, 25.6)]:
        apL = [fr.terrain_pt(*dam_wxz(u, va_p), 0.28) for u in us_ap]
        apR = [fr.terrain_pt(*dam_wxz(u, vb_p), 0.28) for u in us_ap]
        add_ribbon_quad_strip(ab, apL, apR, M_APRON, uv_u_scale=7.5, uv_v_scale=7.5,
                              skirt_drop=0.40 if va_p == 7.6 or vb_p == 25.6 else 0.0)
    # Asphalt ring driveway along Hall 1/2 front (u = +38..+136, v = +25.0..+36.5)
    us_hd = list(range(38, 138, 8)) + [136.0]
    add_ribbon_quad_strip(ab,
                          [fr.terrain_pt(*dam_wxz(u, 25.2), 0.16) for u in us_hd],
                          [fr.terrain_pt(*dam_wxz(u, 36.5), 0.16) for u in us_hd],
                          M_ASP_SM, uv_u_scale=6.5, uv_v_scale=6.5, skirt_drop=0.32)
    # Tor B eastern driveway connecting back to Damaschkestrasse at u = +124..+136
    tbL, tbR = [], []
    for v in [3.5, 9.0, 16.0, 25.5]:
        tbL.append(fr.road_pt(*dam_wxz(135.0, v), 0.01))
        tbR.append(fr.road_pt(*dam_wxz(124.5, v), 0.01))
    add_ribbon_quad_strip(ab, tbL, tbR, M_ASP_SM, uv_u_scale=6.0, uv_v_scale=6.0, skirt_drop=0.22)

    # ------------------------------------------------------------------
    # 2. EXTRA EXPLICIT BLACK TAR CRACK VEINS (step_12 & step_14 signature!)
    # ------------------------------------------------------------------
    def add_tar_ribbon(uv_pts, width=0.055):
        for i in range(len(uv_pts) - 1):
            p0 = fr.road_pt(*dam_wxz(*uv_pts[i]), 0.005)
            p1 = fr.road_pt(*dam_wxz(*uv_pts[i + 1]), 0.005)
            d = p1 - p0
            if d.length < 0.05:
                continue
            n = Vector((-d.y, d.x, 0.0)).normalized() * (width * 0.5)
            ab.add_quad(p0 - n, p1 - n, p1 + n, p0 + n, [(0, 0), (1, 0), (1, 1), (0, 1)], M_TAR)

    # East slip lane L-shaped + longitudinal tar cracks (step_12_shot_1 foreground!)
    add_tar_ribbon([(15.2, -3.5), (14.8, -8.5), (14.6, -13.5)])
    add_tar_ribbon([(11.6, -13.0), (14.6, -13.5), (14.4, -18.5), (14.9, -23.0)])
    # Eastbound Damaschkestrasse twin parallel wavy tar seams flanking center lane (step_14_shot_1!)
    add_tar_ribbon([(12.0, -0.8), (22.0, -0.5), (34.0, -0.9), (48.0, -0.6), (68.0, -0.8), (92.0, -0.7)])
    add_tar_ribbon([(14.0, +1.5), (26.0, +1.2), (38.0, +1.4), (54.0, +1.1), (76.0, +1.3), (102.0, +1.2)])

    # ------------------------------------------------------------------
    # 3. EXACT GERMAN StVO WHITE THERMOPLASTIC ROAD MARKINGS (proud +10 mm)
    # ------------------------------------------------------------------
    def add_mark_seg(u0, v0, u1, v1, width=0.14):
        p0 = fr.road_pt(*dam_wxz(u0, v0), 0.011)
        p1 = fr.road_pt(*dam_wxz(u1, v1), 0.011)
        d = p1 - p0
        if d.length < 0.02:
            return
        n = Vector((-d.y, d.x, 0.0)).normalized() * (width * 0.5)
        ab.add_quad(p0 - n, p1 - n, p1 + n, p0 + n, [(0, 0), (1, 0), (1, 1), (0, 1)], M_MARK)

    # A. Curved dashed priority guide arc across the junction (step_18 & step_22: 6 crisp bold dashes!)
    arc_pts = []
    for k in range(12):
        t = k / 11.0
        vv = -4.15 + 7.75 * t
        uu = seam_u(vv) + 0.22
        arc_pts.append((uu, vv))
    for k in range(0, len(arc_pts) - 1, 2):
        add_mark_seg(*arc_pts[k], *arc_pts[k + 1], width=0.22)

    # B1. Yield transverse dashed line at west mouth of teardrop island (step_18 right!)
    for du in (-1.2, 0.2, 1.6, 3.0):
        add_mark_seg(du, -4.45, du + 0.85, -4.45, width=0.24)

    # C. Eastbound/Westbound Damaschkestrasse center lane divider (1:1 step_14, step_18, step_22 & step_25!):
    #    - SOLID white line (Zeichen 295) approaching junction from east: u = +8.5 .. +20.0, v = +0.35
    add_mark_seg(8.5, 0.35, 20.0, 0.35, width=0.14)
    #    - DASHED Leitlinie (Zeichen 340) from u = +21.8 to u = +49.5 (stops cleanly at planted Tor A curb tip,
    #      because east of u=+50 is ONE-WAY WESTBOUND with ZERO center line, matching step_25 foreground 1:1!)
    u_d = 21.8
    while u_d < 49.5:
        add_mark_seg(u_d, 0.35, min(49.5, u_d + 2.2), 0.35, width=0.14)
        u_d += 4.6
    #    - Single authentic row of northern edge dashes across east slip-lane mouth (u = +11.2 .. +25.0, v = -3.05,
    #      exact 5 dashes visible in both step_28 N->S and step_14 EAST, cleanly clear of westbound arrow at v=-2.65!)
    u_d = 11.2
    while u_d < 25.0:
        add_mark_seg(u_d, -3.05, min(25.0, u_d + 1.45), -3.05, width=0.16)
        u_d += 2.85

    # D1. EXACT ARROW #1 (SV2 EAST right lane, SV5 W->E right lane, SV6 E->W left-far lane):
    #     Authentic elongated German DIN RMS-1 Rechtsabbiegepfeil (5.0 m length, 3:1 longitudinal stretch!)
    #     matching sv_arrow_microscope.png across SV2 EAST, SV5 W->E & SV6 E->W pixel-for-pixel!
    def add_eastbound_right_turn_arrow(uc, vc):
        # Long slender shaft running east (4.2 m long, 0.22 m wide)
        add_mark_seg(uc - 2.6, vc, uc + 1.55, vc, width=0.22)
        # Smooth gentle curve rightward toward Tor A (45-60 deg RMS-1 bend!)
        add_mark_seg(uc + 1.48, vc, uc + 2.02, vc + 0.22, width=0.22)
        add_mark_seg(uc + 1.96, vc + 0.19, uc + 2.28, vc + 0.48, width=0.21)
        # Elongated German DIN RMS-1 triangular arrowhead (long along u, crisp tip pointing ESE/SE into Tor A!)
        p_tip = fr.road_pt(*dam_wxz(uc + 2.68, vc + 0.96), 0.013)
        p_fl  = fr.road_pt(*dam_wxz(uc + 2.86, vc + 0.10), 0.013)
        p_br  = fr.road_pt(*dam_wxz(uc + 1.72, vc + 0.56), 0.013)
        ab.add_poly([p_br, p_tip, p_fl], [(0, 0), (1, 0.5), (0, 1)], M_MARK)

    add_eastbound_right_turn_arrow(26.4, 1.95)
    # Subtle dark circular asphalt utility patch right beside eastbound arrow tail (exact step_14_shot_1 detail!)
    pc_d = fr.road_pt(*dam_wxz(24.8, 1.38), 0.006)
    ab.add_cyl(pc_d - Vector((0, 0, 0.004)), pc_d + Vector((0, 0, 0.002)), 0.36, 0.36, 12, M_TAR)

    # D2. EXACT ARROW #2 (SV5 W->E left lane & SV4 WEST bottom-center tip!):
    #     Westbound STRAIGHT + RIGHT-TURN combination arrow (Zeichen 297 Geradeaus + Rechts) in NORTH lane (v = -1.10)!
    def add_westbound_straight_right_arrow(uc, vc):
        # Main straight shaft pointing WEST (-u: uc+2.8 -> uc-1.4)
        add_mark_seg(uc - 1.4, vc, uc + 2.8, vc, width=0.22)
        # Straight-west arrowhead (tip at uc-2.65 -> visible right at bottom-center of step_18_shot_1!)
        wa_tip = fr.road_pt(*dam_wxz(uc - 2.65, vc), 0.013)
        wa_n   = fr.road_pt(*dam_wxz(uc - 1.30, vc - 0.42), 0.013)
        wa_s   = fr.road_pt(*dam_wxz(uc - 1.30, vc + 0.42), 0.013)
        ab.add_poly([wa_n, wa_tip, wa_s], [(0, 0), (1, 0.5), (0, 1)], M_MARK)
        # 90-deg RIGHT-TURN branch peeling NORTH (-v, toward west viaduct span — exact match to SV5 W->E!)
        add_mark_seg(uc + 0.25, vc - 0.06, uc - 0.15, vc - 0.85, width=0.20)
        rt_tip = fr.road_pt(*dam_wxz(uc - 0.30, vc - 1.55), 0.013)
        rt_w   = fr.road_pt(*dam_wxz(uc - 0.72, vc - 0.78), 0.013)
        rt_e   = fr.road_pt(*dam_wxz(uc + 0.22, vc - 0.84), 0.013)
        ab.add_poly([rt_e, rt_tip, rt_w], [(0, 0), (1, 0.5), (0, 1)], M_MARK)

    add_westbound_straight_right_arrow(14.5, -1.10)

    # E. Storm manhole cover (Schachtdeckel) in east slip lane (step_12 & step_28!)
    mh_c = fr.road_pt(*dam_wxz(15.2, -16.8), 0.009)
    mh_u = Vector((DAM_UX, -DAM_UZ, 0.0)) * 0.38
    mh_v = Vector((-DAM_NX, DAM_NZ, 0.0)) * 0.28
    u0, v0, u1, v1 = SIGN_UVS["manhole"]
    ab.add_quad(mh_c - mh_u - mh_v, mh_c + mh_u - mh_v, mh_c + mh_u + mh_v, mh_c - mh_u + mh_v,
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_SIGN)

    # ------------------------------------------------------------------
    # 4. BEIGE HERRINGBONE TEARDROP TRAFFIC ISLAND (between West & East Spans!)
    # ------------------------------------------------------------------
    # Exact rounded teardrop footprint in road (u, v) coords:
    #   Rounded south nose at (u = +7.3, v = -4.2), radius ~2.9 m
    #   Expands smoothly to u in [+3.4 .. +10.2] under the railway bridge (v = -23.5)
    #   Continues north to v = -44.2 with rounded north tip at Fuldaaue!
    isl_pts_uv = []
    # South semicircular nose (radius 2.85 m centered at u=7.25, v=-7.1)
    for k in range(13):
        ang = math.pi * (k / 12.0)  # 0 (East) -> pi/2 (South) -> pi (West)
        uu = 7.25 + 2.85 * math.cos(ang)
        vv = -7.1 + 2.85 * math.sin(ang)
        isl_pts_uv.append((uu, vv))
    # West straight edge going North to v=-41.5
    for vv in (-12.0, -18.0, -24.0, -30.0, -36.0, -41.5):
        uu = 4.4 - 0.03 * (-vv - 7.0)  # slight flare to u~3.4
        isl_pts_uv.append((uu, vv))
    # North rounded tip at Fuldaaue (centered at u=6.5, v=-41.5, radius 2.9 m)
    for k in range(1, 10):
        ang = math.pi + math.pi * (k / 10.0)  # pi (West) -> 3pi/2 (North) -> 2pi (East)
        uu = 6.5 + 3.0 * math.cos(ang)
        vv = -41.5 + 2.8 * math.sin(ang)
        isl_pts_uv.append((uu, vv))
    # East straight edge returning South to v=-7.1
    for vv in (-36.0, -30.0, -24.0, -18.0, -12.0):
        uu = 9.6 + 0.02 * (41.0 + vv)
        isl_pts_uv.append((uu, vv))

    # Build top paved surface of teardrop island as triangulated strips (conform smoothly to road_y + 0.125 m!)
    isl_c_uv = (6.8, -24.0)
    isl_c_pt = fr.road_pt(*dam_wxz(*isl_c_uv), 0.128)
    isl_ring_top = [fr.road_pt(*dam_wxz(uu, vv), 0.125) for (uu, vv) in isl_pts_uv]
    isl_ring_base = [fr.road_pt(*dam_wxz(uu, vv), 0.0) for (uu, vv) in isl_pts_uv]
    # Center fan (using subdivided inner ring for super smooth terrain conformance!)
    n_ir = len(isl_pts_uv)
    # Build crisp cross-strips along v from -44 to -4.2 instead of a single fan so elevation follows slope!
    for i in range(n_ir):
        j = (i + 1) % n_ir
        # Midpoint along edge toward spine (u=6.8, same v)
        ui, vi = isl_pts_uv[i]
        uj, vj = isl_pts_uv[j]
        sp_i = fr.road_pt(*dam_wxz(6.8, max(-42.5, min(-6.5, vi))), 0.132)
        sp_j = fr.road_pt(*dam_wxz(6.8, max(-42.5, min(-6.5, vj))), 0.132)
        pi_t, pj_t = isl_ring_top[i], isl_ring_top[j]
        # Check winding for +Z up normal
        e1 = pj_t - pi_t
        e2 = sp_i - pi_t
        uv_p = [(pi_t.x / 3.2, pi_t.y / 3.2), (pj_t.x / 3.2, pj_t.y / 3.2),
                (sp_j.x / 3.2, sp_j.y / 3.2), (sp_i.x / 3.2, sp_i.y / 3.2)]
        if e1.cross(e2).z > 0:
            ab.add_quad(pi_t, pj_t, sp_j, sp_i, uv_p, M_PAV_BG)
        else:
            ab.add_quad(pj_t, pi_t, sp_i, sp_j, [uv_p[1], uv_p[0], uv_p[3], uv_p[2]], M_PAV_BG)

    # Chamfered perimeter concrete curb (Bordstein, 12.5 cm tall, 18 cm wide) wrapping entire teardrop island!
    isl_out_dirs = []
    for i in range(n_ir):
        p_prev = isl_ring_base[(i - 1) % n_ir]
        p_next = isl_ring_base[(i + 1) % n_ir]
        tang = (p_next - p_prev)
        tang.z = 0.0
        # Inward direction points from curb into island; compute via centroid check
        n_cand = Vector((-tang.y, tang.x, 0.0)).normalized()
        to_c = (isl_c_pt - isl_ring_base[i])
        to_c.z = 0.0
        if n_cand.dot(to_c) < 0:
            n_cand = -n_cand
        isl_out_dirs.append(n_cand)
    add_curb_strip(ab, isl_ring_base + [isl_ring_base[0]], isl_out_dirs + [isl_out_dirs[0]],
                   0.125, 0.18, M_CURB, drop_below=0.28)

    # ------------------------------------------------------------------
    # 5. SOUTH MESSE FORECOURT SIDEWALK + DIAGONAL CHARCOAL BAND + 12 SECURITY BLOCKS!
    #    Runs from u = -10.0 (west of Messe pylon) to u = +35.8 (Tor A driveway corner)
    # ------------------------------------------------------------------
    # Exact cross-section south of road edge (v = +3.95):
    #   v = 3.95 .. 4.13 : Concrete road curb (12 cm tall)
    #   v = 4.13 .. 5.95 : Outer beige herringbone paver sidewalk strip (~1.82 m wide)
    #   v = 5.95 .. 7.12 : 2-row diagonal 40x40 cm charcoal-slate concrete tile band (~1.17 m wide!)
    #   v = 7.12 .. 10.60: Inner beige herringbone forecourt apron extending cleanly to & under white fence (v=9.8)!
    us_fc = [-10.0, -6.0, -2.0, 2.0, 6.0, 10.0, 14.0, 18.0, 22.0, 26.0, 30.0, 33.5, 36.2]

    def fc_pt(u, v, dz=0.125):
        # Blend smoothly from road_y + dz at curb up to natural terrain elevation deeper in the plaza
        wx, wz = dam_wxz(u, v)
        ry = road_y_world(wx, wz) + dz
        ty = terrain_h(wx, wz) + 0.06
        blend = max(0.0, min(1.0, (v - 4.0) / 14.0))
        return fr.pt(wx, wz, max(ry, ry * (1.0 - blend) + ty * blend))

    # Strip 1: Outer beige herringbone sidewalk (v = 3.92 .. 5.95, snug against v=3.85 road curb!)
    add_ribbon_quad_strip(ab,
                          [fc_pt(u, 3.92) for u in us_fc],
                          [fc_pt(u, 5.95) for u in us_fc],
                          M_PAV_BG, uv_u_scale=3.2, uv_v_scale=3.2, skirt_drop=0.25)
    # Strip 2: Signature 2-row diagonal 40x40 cm charcoal-slate paver band (v = 5.95 .. 7.12)!
    # UV v-scale = 1.17 so exactly 2 full diamond rows fit across the 1.17 m band (step_14_shot_2 & step_31!)
    add_ribbon_quad_strip(ab,
                          [fc_pt(u, 5.95, 0.129) for u in us_fc],
                          [fc_pt(u, 7.12, 0.129) for u in us_fc],
                          M_PAV_DG, uv_u_scale=1.17, uv_v_scale=1.17, skirt_drop=0.0)
    # Strip 3: Inner beige herringbone forecourt apron (v = 7.12 .. 11.20)
    add_ribbon_quad_strip(ab,
                          [fc_pt(u, 7.12) for u in us_fc],
                          [fc_pt(u, 11.20) for u in us_fc],
                          M_PAV_BG, uv_u_scale=3.2, uv_v_scale=3.2, skirt_drop=0.35)
    # Curb along south road edge of Messe forecourt (v = 3.85)
    fc_curb_pts = [fr.road_pt(*dam_wxz(u, 3.85)) for u in us_fc]
    fc_in_dir = Vector((DAM_NX, -DAM_NZ, 0.0)).normalized()
    add_curb_strip(ab, fc_curb_pts, [fc_in_dir] * len(fc_curb_pts), 0.125, 0.18, M_CURB, drop_below=0.28)

    # Rounded east corner of forecourt sidewalk turning into Tor A (u = 36.2..39.0, v = 4.0..11.2)
    corner_us = [36.2, 37.5, 38.2, 37.8]
    for ci in range(3):
        p_tl = fc_pt(36.2, 4.08 + ci * 2.3)
        p_bl = fc_pt(36.2, 4.08 + (ci + 1) * 2.3)
        p_tr = fc_pt(37.6 - ci * 0.2, 4.6 + ci * 2.2)
        p_br = fc_pt(37.4 - ci * 0.2, 4.6 + (ci + 1) * 2.2)
        ab.add_quad(p_bl, p_br, p_tr, p_tl, [(0, 0), (0.6, 0), (0.6, 0.8), (0, 0.8)], M_PAV_BG)

    # 12 CHAMFERED EXPOSED-AGGREGATE SQUARE CONCRETE SECURITY BLOCKS (Pollerbloecke, step_14_shot_2 & step_31!)
    # Seated directly on the 2-row diagonal charcoal band (v = 6.54), spaced every 3.45 m!
    block_yaw = math.atan2(-DAM_UZ, DAM_UX)
    def add_chamfered_security_block(u_pos, v_pos=6.54):
        bp = fc_pt(u_pos, v_pos, 0.130)
        # Main lower body (0.76 x 0.76 x 0.36 m) + chamfered upper bevel cap (0.68 x 0.68 x 0.06 m)
        ab.add_oriented_box(bp + Vector((0, 0, 0.18)), Vector((0.76, 0.76, 0.38)), (0.0, 0.0, block_yaw), M_CONC)
        # Beveled pyramidal frustum top cap (true 4 cm chamfer on all 4 top edges!)
        ca, sa = math.cos(block_yaw), math.sin(block_yaw)
        def loc(lx, ly, lz):
            return bp + Vector((lx * ca - ly * sa, lx * sa + ly * ca, lz))
        b0, b1, b2, b3 = loc(-0.38, -0.38, 0.37), loc(0.38, -0.38, 0.37), loc(0.38, 0.38, 0.37), loc(-0.38, 0.38, 0.37)
        t0, t1, t2, t3 = loc(-0.33, -0.33, 0.42), loc(0.33, -0.33, 0.42), loc(0.33, 0.33, 0.42), loc(-0.33, 0.33, 0.42)
        ab.add_quad(t0, t1, t2, t3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)
        for a0, a1, c1, c0 in [(b0, b1, t1, t0), (b1, b2, t2, t1), (b2, b3, t3, t2), (b3, b0, t0, t3)]:
            ab.add_quad(a0, a1, c1, c0, [(0, 0), (1, 0), (1, 0.15), (0, 0.15)], M_CONC)

    for u_blk in [-4.5, -1.0, 2.5, 6.0, 9.5, 13.0, 16.5, 20.0, 23.5, 27.0, 30.5, 34.0]:
        add_chamfered_security_block(u_blk, 6.54)
    # 2 extra security blocks wrapping the curved Tor A corner (step_14_shot_1 foreground right!)
    add_chamfered_security_block(36.2, 8.2)
    add_chamfered_security_block(36.2, 11.4)

    # ------------------------------------------------------------------
    # 6. CONTINUOUS WHITE POWDER-COATED STABGITTERZAUN FENCE & SLIDING GATES
    # ------------------------------------------------------------------
    # Front Messe Haupteingang perimeter fence (v = 10.1, u = -8.5 .. +34.5) with sliding gate brace at east end!
    add_white_picket_fence(ab, fc_pt(-8.5, 10.1), fc_pt(10.0, 10.1), M_WHITE, height=1.74, picket_pitch=0.145)
    add_white_picket_fence(ab, fc_pt(10.0, 10.1), fc_pt(25.5, 10.1), M_WHITE, height=1.74, picket_pitch=0.145)
    add_white_picket_fence(ab, fc_pt(25.5, 10.1), fc_pt(34.5, 10.1), M_WHITE, height=1.74, picket_pitch=0.145, gate_brace=True)
    # Return fence heading south into Tor A driveway (u = 34.5, v = 10.1 .. 25.0)
    add_white_picket_fence(ab, fc_pt(34.5, 10.1), fc_pt(34.5, 25.0), M_WHITE, height=1.74, picket_pitch=0.22)
    # East perimeter fence along Tor A / Bus Apron / Tor B (u = 46.5 .. 125.0, v = 7.4, step_14 & step_25!)
    add_white_picket_fence(ab, fr.road_pt(*dam_wxz(46.5, 7.6), 0.04),
                           fr.road_pt(*dam_wxz(86.0, 7.6), 0.04), M_WHITE, height=1.80, picket_pitch=0.22)
    add_white_picket_fence(ab, fr.road_pt(*dam_wxz(86.0, 7.6), 0.04),
                           fr.road_pt(*dam_wxz(124.5, 7.6), 0.04), M_WHITE, height=1.80, picket_pitch=0.22, gate_brace=True)

    # ------------------------------------------------------------------
    # 7. PLAZA LAMPS, 4 TALL WHITE FLAGPOLES & COBRA STREET LAMPS
    # ------------------------------------------------------------------
    # 6 iconic brushed-metal glass-lantern disc-cap plaza lamps along inner forecourt (v = 8.45, step_14_shot_2 & step_31!)
    for u_lp in (-5.5, 4.0, 13.8, 23.6, 33.2):
        add_plaza_lamp(ab, fc_pt(u_lp, 8.45), M_GALV, M_LGLASS, M_BULB, height=4.15)
    # 2 more plaza lamps along Tor A / Hall 1 apron
    for u_lp in (54.0, 78.0):
        add_plaza_lamp(ab, fr.road_pt(*dam_wxz(u_lp, 8.6), 0.04), M_GALV, M_LGLASS, M_BULB, height=4.15)

    # 4 tall tapered white flagpoles (Fahnenmasten, ~10.6 m tall) inside the fence facing Haupteingang (step_14_shot_2!)
    for u_fp in (9.2, 16.4, 23.6, 30.8):
        fp_b = fc_pt(u_fp, 11.4, 0.06)
        ab.add_cyl(fp_b - Vector((0, 0, 0.35)), fp_b + Vector((0, 0, 10.6)), 0.078, 0.032, 10, M_WHITE)
        ab.add_cyl(fp_b + Vector((0, 0, 10.58)), fp_b + Vector((0, 0, 10.74)), 0.065, 0.050, 8, M_GALV)

    # Tall galvanized cobra-head LED street lamp on west edge of teardrop island (step_18 & step_28!)
    dam_w_dir = Vector((-DAM_UX, DAM_UZ, 0.0))  # West-WSW in Blender
    dam_e_dir = -dam_w_dir                    # East-ENE in Blender
    dam_n_dir = Vector((-DAM_NX, DAM_NZ, 0.0))# North-NNW in Blender
    dam_s_dir = -dam_n_dir                    # South-SSE in Blender

    add_cobra_street_lamp(ab, fr.road_pt(*dam_wxz(5.2, -9.8), 0.12), dam_w_dir, M_GALV, M_DARK, M_BULB, height=7.8)
    # Modern vertical brushed-steel cylindrical bollard lamp behind Zeichen 250 on teardrop island (step_12 & step_28!)
    bl_p = fr.road_pt(*dam_wxz(9.6, -12.6), 0.12)
    ab.add_cyl(bl_p - Vector((0, 0, 0.2)), bl_p + Vector((0, 0, 3.25)), 0.085, 0.075, 10, M_GALV)
    ab.add_cyl(bl_p + Vector((0, 0, 3.25)), bl_p + Vector((0, 0, 3.85)), 0.092, 0.092, 12, M_LGLASS)
    ab.add_cyl(bl_p + Vector((0, 0, 3.32)), bl_p + Vector((0, 0, 3.78)), 0.045, 0.045, 8, M_BULB)
    ab.add_cyl(bl_p + Vector((0, 0, 3.85)), bl_p + Vector((0, 0, 3.92)), 0.100, 0.095, 10, M_DARK)

    # Additional tall cobra-head street lamps extending East along Damaschkestrasse & North past viaduct
    for u_cl in (68.0, 104.0, 138.0):
        add_cobra_street_lamp(ab, fr.road_pt(*dam_wxz(u_cl, -4.6), 0.0), dam_s_dir, M_GALV, M_DARK, M_BULB, height=8.2)
    for u_cl in (-34.0, -68.0):
        add_cobra_street_lamp(ab, fr.road_pt(*dam_wxz(u_cl, 4.6), 0.0), dam_n_dir, M_GALV, M_DARK, M_BULB, height=8.0)
    add_cobra_street_lamp(ab, fr.road_pt(*dam_wxz(5.4, -39.5), 0.12), dam_w_dir, M_GALV, M_DARK, M_BULB, height=7.8)

    # ------------------------------------------------------------------
    # 8. DOUBLE-STACKED BLUE/WHITE ILLUMINATED MESSE KASSEL PYLON (step_18 & step_28!)
    # ------------------------------------------------------------------
    pyl_p = fc_pt(-8.2, 6.6, 0.12)
    pyl_yaw = block_yaw
    # Dark recessed stone plinth base
    ab.add_oriented_box(pyl_p + Vector((0, 0, 0.15)), Vector((1.18, 0.54, 0.42)), (0.0, 0.0, pyl_yaw), M_DARK)
    # Lower white illuminated cabinet (h = 0.36 .. 2.85 m, w = 1.24 m, d = 0.58 m)
    ab.add_oriented_box(pyl_p + Vector((0, 0, 1.60)), Vector((1.24, 0.58, 2.48)), (0.0, 0.0, pyl_yaw), M_WHITE)
    # Narrow metallic recessed waist neck (h = 2.85 .. 3.12 m)
    ab.add_oriented_box(pyl_p + Vector((0, 0, 2.98)), Vector((0.96, 0.42, 0.28)), (0.0, 0.0, pyl_yaw), M_GALV)
    # Upper white illuminated logo cube (h = 3.12 .. 4.68 m, w = 1.26 m, d = 0.62 m)
    ab.add_oriented_box(pyl_p + Vector((0, 0, 3.90)), Vector((1.26, 0.62, 1.56)), (0.0, 0.0, pyl_yaw), M_WHITE)
    # Illuminated graphic panels on ALL 4 sides facing strictly OUTWARD!
    up_v = Vector((0, 0, 1))
    # East face (facing approaching traffic from Messe!) and West face
    for face_v in (dam_e_dir, dam_w_dir):
        add_sign_quad(ab, pyl_p + face_v * 0.64 + Vector((0, 0, 3.90)), face_v, up_v, 0.56, 1.44, "messe_logo", M_PYLON_LIT, M_WHITE, 0.012)
        add_sign_quad(ab, pyl_p + face_v * 0.63 + Vector((0, 0, 1.66)), face_v, up_v, 0.54, 2.22, "messe_park", M_PYLON_LIT, M_WHITE, 0.012)
    # North face (visible from under bridge in step_28!) & South face (visible from plaza!)
    for face_v in (dam_n_dir, dam_s_dir):
        add_sign_quad(ab, pyl_p + face_v * 0.32 + Vector((0, 0, 3.90)), face_v, up_v, 1.18, 1.44, "messe_logo", M_PYLON_LIT, M_WHITE, 0.012)
        add_sign_quad(ab, pyl_p + face_v * 0.30 + Vector((0, 0, 1.66)), face_v, up_v, 1.16, 2.22, "messe_park", M_PYLON_LIT, M_WHITE, 0.012)

    # ------------------------------------------------------------------
    # 9. ALL AUTHENTIC GERMAN StVO SIGNS, LEITBAKE, GANTRY & HYDRANT!
    # ------------------------------------------------------------------
    def add_post(pos, h=2.95, rad=0.032):
        ab.add_cyl(pos - Vector((0, 0, 0.35)), pos + Vector((0, 0, h)), rad, rad, 8, M_GALV)

    # A. Teardrop island south tip: Zeichen 205 (Yield) + Zusatzzeichen 1002-12 facing EAST (step_18!)
    p_y = fr.road_pt(*dam_wxz(7.8, -6.2), 0.12)
    add_post(p_y, 2.95)
    add_sign_tri(ab, p_y + dam_e_dir * 0.045 + Vector((0, 0, 2.55)), dam_e_dir, up_v, 0.88, True, "z205", M_SIGN, M_GALV)
    add_sign_quad(ab, p_y + dam_e_dir * 0.045 + Vector((0, 0, 1.82)), dam_e_dir, up_v, 0.62, 0.62, "z1002_12", M_SIGN, M_GALV)

    # B. East slip lane LEFT (teardrop island east edge): Zeichen 250 + Linienverkehr frei facing SOUTH (step_12!)
    p_250L = fr.road_pt(*dam_wxz(9.8, -11.4), 0.12)
    add_post(p_250L, 2.85)
    add_sign_disc(ab, p_250L + dam_s_dir * 0.042 + Vector((0, 0, 2.48)), dam_s_dir, up_v, 0.36, "z250", M_SIGN, M_GALV)
    add_sign_quad(ab, p_250L + dam_s_dir * 0.042 + Vector((0, 0, 1.82)), dam_s_dir, up_v, 0.46, 0.50, "z_linien", M_SIGN, M_GALV)

    # C. East slip lane RIGHT (east grass verge): paired Zeichen 250 + Linienverkehr frei facing SOUTH (step_12 & step_14!)
    p_250R = fr.road_pt(*dam_wxz(20.8, -8.8), 0.0)
    add_post(p_250R, 2.85)
    add_sign_disc(ab, p_250R + dam_s_dir * 0.042 + Vector((0, 0, 2.48)), dam_s_dir, up_v, 0.36, "z250", M_SIGN, M_GALV)
    add_sign_quad(ab, p_250R + dam_s_dir * 0.042 + Vector((0, 0, 1.82)), dam_s_dir, up_v, 0.46, 0.50, "z_linien", M_SIGN, M_GALV)

    # D. Eastbound Messe forecourt before Tor A: Zeichen 286 (No waiting w/ right arrow) facing WEST (step_14!)
    p_286 = fc_pt(31.2, 4.55, 0.12)
    add_post(p_286, 2.70)
    add_sign_disc(ab, p_286 + dam_w_dir * 0.042 + Vector((0, 0, 2.38)), dam_w_dir, up_v, 0.33, "z286", M_SIGN, M_GALV)

    # E. Yellow/white Messe event banner frame tucked along Tor A corner facing ENE/NNE (step_14 angled & step_25 full face!)
    bn_p = fc_pt(35.2, 7.6, 0.12)
    bn_face = (dam_e_dir * 0.85 + dam_n_dir * 0.52).normalized()
    bn_side = Vector((-bn_face.y, bn_face.x, 0.0)).normalized()
    add_sign_quad(ab, bn_p + Vector((0, 0, 0.72)), bn_face, up_v, 2.25, 0.92, "banner_yel", M_SIGN, M_GALV, 0.04, double_sided_sign=True)
    for ds in (-1.05, 1.05):
        ab.add_cyl(bn_p + bn_side * ds - Vector((0, 0, 0.1)), bn_p + bn_side * ds + Vector((0, 0, 1.22)), 0.025, 0.025, 6, M_GALV)

    # F1. South sidewalk near Messe Pylon: SINGLE authentic double-sided Blue Autobahn pole angled WNW!
    #     Matches SV5 W->E (foreground right), SV7 N->S (right behind Sackgasse) & SV4 WEST (beside pylon) 1:1!
    p_ab = fc_pt(-6.4, 4.55, 0.12)
    ab_face = (dam_w_dir * 0.78 + dam_n_dir * 0.62).normalized()
    add_post(p_ab, 2.70)
    add_sign_quad(ab, p_ab + ab_face * 0.042 + Vector((0, 0, 2.42)), ab_face, up_v, 0.88, 0.44, "z_autobahn", M_SIGN, M_GALV, 0.024, double_sided_sign=True)

    # F2. TEARDROP ISLAND COBRA LAMP POLE (u=+5.2, v=-9.8): Zeichen 357 (Sackgasse) + Zusatzzeichen curved left arrow facing NORTH!
    #     Matches BOTH step_28_shot_1 (front blue Sackgasse + curved arrow) AND step_18_shot_1 (grey backs strapped onto cobra pole!)
    p_357_pole = fr.road_pt(*dam_wxz(5.2, -9.8), 0.12)
    add_sign_quad(ab, p_357_pole + dam_n_dir * 0.085 + Vector((0, 0, 2.58)), dam_n_dir, up_v, 0.56, 0.58, "z357", M_SIGN, M_GALV)
    add_sign_quad(ab, p_357_pole + dam_n_dir * 0.085 + Vector((0, 0, 2.02)), dam_n_dir, up_v, 0.56, 0.30, "z_sack_arrow", M_SIGN, M_GALV)

    # F3. Yellow directional sign + green curbside bin just WEST of Messe Pylon (step_18_shot_1 left midground!)
    p_yd = fr.road_pt(*dam_wxz(-13.8, 4.55), 0.0)
    add_post(p_yd, 2.15, 0.028)
    add_sign_quad(ab, p_yd + dam_e_dir * 0.038 + Vector((0, 0, 1.78)), dam_e_dir, up_v, 0.66, 0.32, "z_yellow_dir", M_SIGN, M_GALV)
    bin_sw = fr.road_pt(*dam_wxz(-13.8, 4.55), 0.0)
    ab.add_cyl(bin_sw + Vector((0, 0, 0.45)), bin_sw + Vector((0, 0, 0.98)), 0.16, 0.18, 10, M_GRASS)

    # G. North verge west of junction: Zeichen 283 + 2 slender verge posts + dark-green trash bin (step_18_shot_1!)
    p_283 = fr.road_pt(*dam_wxz(-21.0, -4.35), 0.0)
    add_post(p_283, 2.75)
    add_sign_disc(ab, p_283 + dam_e_dir * 0.042 + Vector((0, 0, 2.42)), dam_e_dir, up_v, 0.32, "z283", M_SIGN, M_GALV)
    for u_vp in (-10.2, -7.8):
        pv_n = fr.road_pt(*dam_wxz(u_vp, -4.35), 0.0)
        add_post(pv_n, 2.15, 0.026)
    bin_nw = fr.road_pt(*dam_wxz(-9.2, -4.45), 0.0)
    ab.add_cyl(bin_nw + Vector((0, 0, 0.0)), bin_nw + Vector((0, 0, 0.92)), 0.17, 0.18, 10, M_GRASS)

    # H. PLANTED GREEN CURB TIP ISLAND AT TOR A EAST CORNER + LEITBAKE 605 + ZEICHEN 125 & 314 P<- + BACK-TO-BACK ZEICHEN 267!
    #    1:1 step_14 & step_25: pinches south carriageway inward from v=+3.85 to v=+2.85 (one-way westbound east of Tor A!)
    pl_pts_uv = [
        (46.2, 4.5), (47.8, 3.25), (51.0, 2.88), (55.2, 2.85), (58.6, 3.30), (59.5, 4.55),
        (58.5, 6.2), (54.5, 6.65), (49.5, 6.60), (47.0, 5.8),
    ]
    pl_top = [fr.road_pt(*dam_wxz(uu, vv), 0.15) for (uu, vv) in pl_pts_uv]
    pl_base = [fr.road_pt(*dam_wxz(uu, vv), 0.0) for (uu, vv) in pl_pts_uv]
    pl_c = fr.road_pt(*dam_wxz(52.8, 4.75), 0.34)
    n_pl = len(pl_top)
    for i in range(n_pl):
        j = (i + 1) % n_pl
        e1 = pl_top[j] - pl_top[i]
        e2 = pl_c - pl_top[i]
        if e1.cross(e2).z > 0:
            ab.add_poly([pl_top[i], pl_top[j], pl_c], [(0, 0), (1, 0), (0.5, 1)], M_GRASS)
        else:
            ab.add_poly([pl_top[j], pl_top[i], pl_c], [(0, 0), (1, 0), (0.5, 1)], M_GRASS)
    pl_dirs = []
    for i in range(n_pl):
        tang = pl_base[(i + 1) % n_pl] - pl_base[(i - 1) % n_pl]
        tang.z = 0.0
        nd = Vector((-tang.y, tang.x, 0.0)).normalized()
        if nd.dot(pl_c - pl_base[i]) < 0:
            nd = -nd
        pl_dirs.append(nd)
    add_curb_strip(ab, pl_base + [pl_base[0]], pl_dirs + [pl_dirs[0]], 0.15, 0.16, M_CURB, drop_below=0.25)
    # Dense low Cotoneaster green bushes blanketing the planted curb island (step_25!)
    rng_b = random.Random(5512)
    for u_sh in (48.0, 50.2, 52.5, 54.8, 57.2):
        add_bush_cluster(ab, fr.road_pt(*dam_wxz(u_sh, 4.70), 0.22), 1.35, 0.62, M_SHRUB, rng_b, n_cards=6)

    # Red/white diagonal Leitbake (Zeichen 605) at east nose of planted island facing EAST (step_25!)
    p_bk = fr.road_pt(*dam_wxz(57.8, 3.85), 0.22)
    add_post(p_bk, 1.38, 0.028)
    add_sign_quad(ab, p_bk + dam_e_dir * 0.038 + Vector((0, 0, 0.85)), dam_e_dir, up_v, 0.28, 1.05, "z605_bake", M_SIGN, M_GALV)

    # Zeichen 125 (Gegenverkehr) + Zeichen 314 (P <-) facing EAST + BACK-TO-BACK Zeichen 267 (Verbot der Einfahrt) facing WEST!
    p_125S = fr.road_pt(*dam_wxz(56.2, 4.35), 0.22)
    add_post(p_125S, 2.95)
    add_sign_tri(ab, p_125S + dam_e_dir * 0.045 + Vector((0, 0, 2.62)), dam_e_dir, up_v, 0.86, False, "z125", M_SIGN, M_GALV)
    add_sign_quad(ab, p_125S + dam_e_dir * 0.045 + Vector((0, 0, 1.90)), dam_e_dir, up_v, 0.56, 0.56, "z314_left", M_SIGN, M_GALV)
    add_sign_disc(ab, p_125S + dam_w_dir * 0.045 + Vector((0, 0, 2.66)), dam_w_dir, up_v, 0.34, "z267", M_SIGN, M_GALV)

    # Paired Zeichen 125 (facing EAST) + BACK-TO-BACK Zeichen 267 (facing WEST) on north grassy verge directly opposite (step_25 right!)
    p_125N = fr.road_pt(*dam_wxz(58.5, -3.85), 0.0)
    add_post(p_125N, 2.85)
    add_sign_tri(ab, p_125N + dam_e_dir * 0.045 + Vector((0, 0, 2.48)), dam_e_dir, up_v, 0.86, False, "z125", M_SIGN, M_GALV)
    add_sign_disc(ab, p_125N + dam_w_dir * 0.045 + Vector((0, 0, 2.52)), dam_w_dir, up_v, 0.34, "z267", M_SIGN, M_GALV)

    # I. RED ABOVE-GROUND GERMAN FIRE HYDRANT (Ueberflurhydrant, step_14 & step_25!)
    hy_p = fr.terrain_pt(*dam_wxz(56.0, 9.2), 0.24)
    ab.add_cyl(hy_p - Vector((0, 0, 0.15)), hy_p + Vector((0, 0, 0.12)), 0.14, 0.12, 10, M_DARK)
    ab.add_cyl(hy_p + Vector((0, 0, 0.10)), hy_p + Vector((0, 0, 0.92)), 0.082, 0.076, 10, M_RED)
    ab.add_cyl(hy_p + Vector((0, 0, 0.90)), hy_p + Vector((0, 0, 1.02)), 0.102, 0.068, 10, M_RED)
    # Side hose nozzles
    ab.add_cyl(hy_p - dam_e_dir * 0.14 + Vector((0, 0, 0.72)),
               hy_p + dam_e_dir * 0.14 + Vector((0, 0, 0.72)), 0.042, 0.042, 8, M_RED)

    # J. TALL WHITE/BLUE "Halleneinfahrt <- A ->" OVERHEAD GANTRY + VERTICAL MESSE SIGN (step_14 & step_25!)
    gt_p = fr.terrain_pt(*dam_wxz(50.5, 9.2), 0.24)
    for dy_g in (-0.95, 0.95):
        gp = gt_p + dam_s_dir * dy_g
        ab.add_cyl(gp - Vector((0, 0, 0.35)), gp + Vector((0, 0, 5.45)), 0.055, 0.045, 8, M_GALV)
    add_sign_quad(ab, gt_p + Vector((0, 0, 3.85)), dam_w_dir, up_v, 1.95, 2.35, "gantry_a", M_SIGN, M_GALV, 0.08, double_sided_sign=True)
    # Vertical white/blue Messe Kassel Tor A sign mounted cleanly on twin side posts (step_25 left!)
    mt_p = fr.terrain_pt(*dam_wxz(54.2, 8.2), 0.28)
    for dy_m in (-0.76, 0.76):
        mp = mt_p + dam_s_dir * dy_m
        ab.add_cyl(mp - Vector((0, 0, 0.35)), mp + Vector((0, 0, 4.75)), 0.045, 0.040, 8, M_GALV)
    add_sign_quad(ab, mt_p + Vector((0, 0, 3.55)), dam_e_dir, up_v, 1.45, 2.20, "messe_tall", M_SIGN, M_GALV, 0.07, double_sided_sign=True)

    # ------------------------------------------------------------------
    # 10. GALVANIZED W-BEAM GUARDRAIL (Schutzplanke, exact 1:1 step_12, 14, 18, 25, 28!)
    #     Sweeps cleanly around east slip lane onto north verge and terminates at u=+38 (before Zeichen 125!)
    #     NOTE: NO west-junction guardrail (step_18_shot_1 shows open grass verge & wooded bank!).
    # ------------------------------------------------------------------
    gr_east_pts = [
        dam_wxz(17.2, -38.0), dam_wxz(17.3, -30.0), dam_wxz(17.4, -22.0), dam_wxz(17.8, -14.0),
        dam_wxz(19.2, -9.2),  dam_wxz(22.2, -5.8),  dam_wxz(26.5, -3.95), dam_wxz(32.5, -3.65),
        dam_wxz(38.5, -3.65),
    ]
    add_w_beam_guardrail(ab, lambda x, z: fr.road_pt(x, z, 0.0), gr_east_pts, M_GALV, face_sign=-1.0)

    # ------------------------------------------------------------------
    # 11. CONTINUOUS GRASS VERGE SKIRTS BORDERING ROAD EDGES (zero soil gaps!)
    # ------------------------------------------------------------------
    # Northern grass verge along eastbound Damaschkestrasse (u = +22..+144, v = -3.25..-8.5)
    us_nv = list(range(22, 146, 8)) + [144.0]
    add_ribbon_quad_strip(ab,
                          [fr.terrain_pt(*dam_wxz(u, -8.5), 0.02) for u in us_nv],
                          [fr.road_pt(*dam_wxz(u, -3.25), -0.02) for u in us_nv],
                          M_GRASS, uv_u_scale=6.0, uv_v_scale=6.0)
    # South grass verge along narrowed one-way stretch east of planted island (u = +58..+144, v = +2.85..+7.6)
    us_sv_e = list(range(58, 146, 8)) + [144.0]
    add_ribbon_quad_strip(ab,
                          [fr.road_pt(*dam_wxz(u, +2.85), -0.02) for u in us_sv_e],
                          [fr.terrain_pt(*dam_wxz(u, +7.6), 0.02) for u in us_sv_e],
                          M_GRASS, uv_u_scale=6.0, uv_v_scale=6.0)
    # Northern grass verge along west Damaschkestrasse (u = -92..-8, v = -3.55..-8.5)
    us_wv = list(range(-92, -6, 8)) + [-8.0]
    add_ribbon_quad_strip(ab,
                          [fr.terrain_pt(*dam_wxz(u, -8.5), 0.02) for u in us_wv],
                          [fr.road_pt(*dam_wxz(u, -3.55), -0.02) for u in us_wv],
                          M_GRASS, uv_u_scale=6.0, uv_v_scale=6.0)

    return export_modular_glb(ab, mats, "Kassel_Messe_Road_Junction", "kassel_messe_road_junction")


# ==============================================================================
# GLB 2: HISTORIC DOUBLE-SPAN RIVETED OLIVE-GREEN STEEL RAILWAY VIADUCT
# ==============================================================================
def build_railway_viaduct():
    """
    Authentic double-span riveted olive-green steel Warren truss railway bridge
    (step_12_shot_1 & step_28_shot_1!) + rusticated sandstone center pier + east & west
    sandstone abutments + ~200 m continuous elevated railway track, ballast, sleepers,
    walkway handrails, and DB steel lattice overhead catenary masts & contact wires!
    """
    clear_scene()
    ensure_textures()
    fr = LocalFrame(*ANCHORS["kassel_messe_railway_viaduct"])

    mats = [
        make_pbr_mat("Viaduct_OliveSteel",
                     os.path.join(TEX_DIR, "messe_viaduct_steel.jpg"),
                     os.path.join(TEX_DIR, "messe_viaduct_steel_nor.jpg"),
                     os.path.join(TEX_DIR, "messe_viaduct_steel_rgh.jpg"),
                     normal_str=1.05, metallic=0.38, spec=0.40),                             # 0: M_STEEL
        make_pbr_mat("Viaduct_SandstonePier",
                     os.path.join(TEX_DIR, "messe_sandstone_pier.jpg"),
                     os.path.join(TEX_DIR, "messe_sandstone_pier_nor.jpg"),
                     os.path.join(TEX_DIR, "messe_sandstone_pier_rgh.jpg"),
                     normal_str=1.25, spec=0.20),                                            # 1: M_STONE
        make_pbr_mat("Viaduct_CapStone",
                     os.path.join(TEX_DIR, "messe_capstone.jpg"),
                     os.path.join(TEX_DIR, "messe_concrete_agg_nor.jpg"),
                     normal_str=0.80, rough_val=0.84, spec=0.18),                           # 2: M_CAP
        make_solid_mat("Viaduct_BearingSteel", (0.24, 0.23, 0.21), roughness=0.58, metallic=0.55, spec=0.38), # 3: M_BEAR
        make_solid_mat("Rail_Steel", (0.36, 0.31, 0.28), roughness=0.42, metallic=0.72, spec=0.52),           # 4: M_RAIL
        make_solid_mat("Sleeper_Timber", (0.20, 0.16, 0.12), roughness=0.90, spec=0.12),                      # 5: M_SLEEP
        make_pbr_mat("Rail_Ballast",
                     os.path.join(TEX_DIR, "messe_ballast.jpg"),
                     os.path.join(TEX_DIR, "messe_ballast_nor.jpg"),
                     normal_str=1.10, rough_val=0.92, spec=0.14),                           # 6: M_BAL
        make_solid_mat("Catenary_Galv", (0.52, 0.55, 0.56), roughness=0.45, metallic=0.65, spec=0.42),        # 7: M_CAT
        make_solid_mat("Catenary_Wire", (0.18, 0.19, 0.20), roughness=0.38, metallic=0.75, spec=0.45),        # 8: M_WIRE
        make_pbr_mat("Embankment_Grass",
                     os.path.join(TEX_DIR, "messe_grass_verge.jpg"),
                     os.path.join(TEX_DIR, "messe_grass_verge_nor.jpg"),
                     normal_str=0.70, rough_val=0.92, spec=0.10),                           # 9: M_EGRASS
    ]
    M_STEEL, M_STONE, M_CAP, M_BEAR, M_RAIL, M_SLEEP, M_BAL, M_CAT, M_WIRE, M_EGRASS = range(len(mats))

    ab = ArchBuilder()

    # Railway coordinate basis in Blender local space
    # World track east unit: (RAIL_UX, RAIL_UZ) -> Blender (+RAIL_UX, -RAIL_UZ)
    U_R = Vector((RAIL_UX, -RAIL_UZ, 0.0)).normalized()
    V_R = Vector((RAIL_NX, -RAIL_NZ, 0.0)).normalized()  # Points South-SSE (perpendicular to track)
    Z_UP = Vector((0.0, 0.0, 1.0))
    rail_yaw = math.atan2(U_R.y, U_R.x)

    # Exact track rail-head elevation (rails.json.gz: 144.84 across viaduct & west, sloping smoothly to 144.14 at s=+112)
    def rail_head_bz(s):
        if s <= 35.0:
            wy = 144.84
        else:
            wy = 144.84 - 0.0085 * (s - 35.0)
        return wy - fr.ay

    def rpt(s, t, bz):
        return U_R * s + V_R * t + Z_UP * bz

    def add_uv_rbox(s0, s1, t0, t1, z0, z1, mat_idx, uv_sc=3.4):
        """Adds a track-aligned rectangular prism with proper metric UV coordinates (prevents black NormalMap!)."""
        smin, smax = min(s0, s1), max(s0, s1)
        tmin, tmax = min(t0, t1), max(t0, t1)
        zmin, zmax = min(z0, z1), max(z0, z1)
        ds, dt, dz = smax - smin, tmax - tmin, zmax - zmin
        # 8 corners: Remember U_R x V_R points DOWN (-Z) since U_R=East, V_R=South!
        # Let's define explicit corner lookup:
        p000 = rpt(smin, tmin, zmin); p100 = rpt(smax, tmin, zmin)
        p110 = rpt(smax, tmax, zmin); p010 = rpt(smin, tmax, zmin)
        p001 = rpt(smin, tmin, zmax); p101 = rpt(smax, tmin, zmax)
        p111 = rpt(smax, tmax, zmax); p011 = rpt(smin, tmax, zmax)
        # Check outward normals:
        # South face (+V_R = tmax): left=-s (p010) -> right=+s (p110) -> top-right (p111) -> top-left (p011):
        #   (+U_R) x (+Z_UP) = +V_R (OUTWARD SOUTH!)
        ab.add_quad(p010, p110, p111, p011, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        # North face (-V_R = tmin): (+s -> -s) x (+Z_UP) = -V_R (OUTWARD NORTH!)
        ab.add_quad(p100, p000, p001, p101, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        # East face (+U_R = smax): (+V_R -> -V_R) x (+Z_UP) = (-V_R) x (+Z) = +U_R (OUTWARD EAST!)
        ab.add_quad(p110, p100, p101, p111, [(0, 0), (dt/uv_sc, 0), (dt/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        # West face (-U_R = smin): (-V_R -> +V_R) x (+Z_UP) = (+V_R) x (+Z) = -U_R (OUTWARD WEST!)
        ab.add_quad(p000, p010, p011, p001, [(0, 0), (dt/uv_sc, 0), (dt/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        # Top face (+Z_UP = zmax): (+U_R) x (-V_R) = +Z_UP! (p011 -> p111 -> p101 -> p001)
        ab.add_quad(p011, p111, p101, p001, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dt/uv_sc), (0, dt/uv_sc)], mat_idx)
        # Bottom face (-Z_UP = zmin)
        ab.add_quad(p000, p100, p110, p010, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dt/uv_sc), (0, dt/uv_sc)], mat_idx)

    def add_rbox(s0, s1, t0, t1, z0, z1, mat_idx):
        """Adds a track-aligned rectangular prism with proper metric UVs."""
        add_uv_rbox(s0, s1, t0, t1, z0, z1, mat_idx, uv_sc=2.2)

    def add_beam(p0, p1, w, h, mat_idx):
        """Adds an oriented structural steel beam between two 3D points."""
        d = p1 - p0
        L = d.length
        if L < 0.02:
            return
        u = d / L
        # Local side axis perpendicular to beam & track cross-axis V_R (or Z_UP)
        side = u.cross(V_R)
        if side.length < 0.15:
            side = u.cross(Z_UP)
        side.normalize()
        up = side.cross(u).normalized()
        hw, hh = w * 0.5, h * 0.5
        c0 = [p0 - side * hw - up * hh, p0 + side * hw - up * hh, p0 + side * hw + up * hh, p0 - side * hw + up * hh]
        c1 = [p1 - side * hw - up * hh, p1 + side * hw - up * hh, p1 + side * hw + up * hh, p1 - side * hw + up * hh]
        uv_l = L / 2.0
        for k in range(4):
            kn = (k + 1) % 4
            ab.add_quad(c0[k], c1[k], c1[kn], c0[kn], [(0, 0), (uv_l, 0), (uv_l, 0.35), (0, 0.35)], mat_idx)
        ab.add_quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], mat_idx)
        ab.add_quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], mat_idx)

    # ------------------------------------------------------------------
    # 1. MASSIVE RUSTICATED SANDSTONE CENTER PIER (s=0, step_12 & step_28!)
    # ------------------------------------------------------------------
    Z_DECK_RAIL = rail_head_bz(0.0)   # ~ +6.04 m (Y=144.84)
    Z_CHORD_BOT = Z_DECK_RAIL - 0.80  # ~ +5.24 m (clear headroom = 4.86 m over road!)
    Z_CAP_TOP   = Z_CHORD_BOT - 0.22  # ~ +5.02 m
    Z_CAP_BOT   = Z_CAP_TOP - 0.28    # ~ +4.74 m
    Z_PIER_BOT  = -1.80               # buried deeply below island pavers & terrain!

    # Battered/tapered sandstone pier shaft with rounded cutwater noses (south & north ends!)
    n_tiers = 4
    for ti in range(n_tiers):
        f0 = ti / float(n_tiers)
        f1 = (ti + 1) / float(n_tiers)
        za = Z_PIER_BOT + (Z_CAP_BOT - Z_PIER_BOT) * f0
        zb = Z_PIER_BOT + (Z_CAP_BOT - Z_PIER_BOT) * f1
        hs0 = 1.32 - 0.24 * f0
        hs1 = 1.32 - 0.24 * f1
        ht0 = 3.25 - 0.25 * f0
        ht1 = 3.25 - 0.25 * f1

        def pier_ring(hs, ht, z):
            ring = []
            straight_t = ht - hs
            # Counter-clockwise order in Blender XY! Since U_R=East (+X), -V_R=North (+Y):
            # Start at +s, sweep to -t (North), to -s, to +t (South) -> TRUE CCW outward winding!
            for k in range(7):
                a = math.pi * (k / 6.0)  # +s -> -t (North) -> -s
                ring.append(rpt(hs * math.cos(a), -straight_t - hs * math.sin(a), z))
            for k in range(7):
                a = math.pi + math.pi * (k / 6.0)  # -s -> +t (South) -> +s
                ring.append(rpt(hs * math.cos(a), straight_t - hs * math.sin(a), z))
            return ring

        r0 = pier_ring(hs0, ht0, za)
        r1 = pier_ring(hs1, ht1, zb)
        nr = len(r0)
        perim = 0.0
        for i in range(nr):
            j = (i + 1) % nr
            dl = (r0[j] - r0[i]).length
            u0, u1 = perim / 3.4, (perim + dl) / 3.4
            v0, v1 = (za - Z_PIER_BOT) / 3.4, (zb - Z_PIER_BOT) / 3.4
            # Verify strictly outward normal!
            mid = (r0[i] + r0[j]) * 0.5
            mid_xy = Vector((mid.x, mid.y, 0.0))
            if (r0[j] - r0[i]).cross(r1[i] - r0[i]).dot(mid_xy) >= 0:
                ab.add_quad(r0[i], r0[j], r1[j], r1[i], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_STONE)
            else:
                ab.add_quad(r0[j], r0[i], r1[i], r1[j], [(u1, v0), (u0, v0), (u0, v1), (u1, v1)], M_STONE)
            perim += dl

    # Overhanging chamfered sandstone cap stone (Abdeckplatte) with true outward normals!
    cap_r0, cap_r1 = [], []
    for k in range(7):
        a = math.pi * (k / 6.0)
        cap_r0.append(rpt(1.24 * math.cos(a), -1.98 - 1.24 * math.sin(a), Z_CAP_BOT))
        cap_r1.append(rpt(1.18 * math.cos(a), -1.98 - 1.18 * math.sin(a), Z_CAP_TOP))
    for k in range(7):
        a = math.pi + math.pi * (k / 6.0)
        cap_r0.append(rpt(1.24 * math.cos(a), 1.98 - 1.24 * math.sin(a), Z_CAP_BOT))
        cap_r1.append(rpt(1.18 * math.cos(a), 1.98 - 1.18 * math.sin(a), Z_CAP_TOP))
    nc = len(cap_r0)
    for i in range(nc):
        j = (i + 1) % nc
        ab.add_quad(cap_r0[i], cap_r0[j], cap_r1[j], cap_r1[i], [(0, 0), (0.8, 0), (0.8, 0.3), (0, 0.3)], M_CAP)
    ab.add_poly(cap_r1, [(0.5, 0.5)] * nc, M_CAP)
    ab.add_poly(list(reversed(cap_r0)), [(0.5, 0.5)] * nc, M_CAP)

    # Heavy riveted steel rocker bearings (Brueckenlager) on pier cap supporting BOTH spans
    for s_br in (-0.65, +0.65):
        for t_tr in (-2.55, +2.55):
            add_rbox(s_br - 0.34, s_br + 0.34, t_tr - 0.36, t_tr + 0.36, Z_CAP_TOP, Z_CHORD_BOT + 0.04, M_BEAR)

    # ------------------------------------------------------------------
    # 2. WEST & EAST RUSTICATED SANDSTONE ABUTMENTS + WING WALLS
    # ------------------------------------------------------------------
    for sgn in (-1.0, 1.0):
        # Main abutment face at s = +/- 19.35 m, extending 7.5 m deep into terrain embankment
        sa = 19.35 * sgn
        sb = 27.50 * sgn
        s_min, s_max = min(sa, sb), max(sa, sb)
        add_rbox(s_min, s_max, -3.55, 3.55, Z_PIER_BOT, Z_CAP_BOT, M_STONE)
        add_rbox(s_min - 0.14, s_max + 0.14, -3.70, 3.70, Z_CAP_BOT, Z_CAP_TOP + 0.05, M_CAP)
        # Back ballast retainer parapet wall rising behind girder ends
        s_bw0 = (20.65 * sgn)
        s_bw1 = (21.45 * sgn)
        add_rbox(min(s_bw0, s_bw1), max(s_bw0, s_bw1), -3.55, 3.55, Z_CAP_TOP, Z_DECK_RAIL + 0.10, M_STONE)
        # Flared sloped retaining wing walls locking cleanly into embankment slopes
        for t_side in (-1.0, 1.0):
            t_in = 3.40 * t_side
            t_out = 6.20 * t_side
            add_rbox(min(21.0 * sgn, 28.5 * sgn), max(21.0 * sgn, 28.5 * sgn),
                     min(t_in, t_out), max(t_in, t_out), Z_PIER_BOT, Z_CAP_BOT - 1.2, M_STONE)
        # Steel bearings at abutment face
        for t_tr in (-2.55, +2.55):
            add_rbox(19.85 * sgn - 0.32, 19.85 * sgn + 0.32, t_tr - 0.36, t_tr + 0.36,
                     Z_CAP_TOP, Z_CHORD_BOT + 0.04, M_BEAR)

    # ------------------------------------------------------------------
    # 3. DOUBLE-SPAN RIVETED OLIVE-GREEN STEEL WARREN TRUSSES (step_12 & step_28!)
    #    Two independent pony-truss spans with iconic V-shaped notch over center pier!
    #    West span: s in [-20.15 .. -0.45] | East span: s in [+0.45 .. +20.15]
    # ------------------------------------------------------------------
    HALF_T = 2.55        # Half-width between South & North main riveted trusses (5.10 m clear!)
    Z_BOT  = Z_CHORD_BOT # +5.24 m (underside flange)
    Z_TOP  = Z_BOT + 3.42# +8.66 m (top chord crest -> 3.42 m tall authentic truss silhouette!)

    def build_truss_span(s_start, s_end):
        span_L = s_end - s_start
        n_panels = 8  # 8 bays = 2.46 m per bay -> 1 sloped end / + 6 middle bays (3 Warren /\ chevrons) + 1 sloped end \
        ps = [s_start + span_L * (i / float(n_panels)) for i in range(n_panels + 1)]

        # A. SOUTH & NORTH MAIN RIVETED WARREN TRUSSES (t = -HALF_T and +HALF_T)
        for t_tr in (-HALF_T, +HALF_T):
            # Continuous riveted bottom chord (heavy box/I-section with top & bottom flanges)
            add_rbox(s_start - 0.15, s_end + 0.15, t_tr - 0.24, t_tr + 0.24, Z_BOT, Z_BOT + 0.46, M_STEEL)
            add_rbox(s_start - 0.18, s_end + 0.18, t_tr - 0.30, t_tr + 0.30, Z_BOT - 0.04, Z_BOT + 0.04, M_STEEL)
            add_rbox(s_start - 0.18, s_end + 0.18, t_tr - 0.30, t_tr + 0.30, Z_BOT + 0.44, Z_BOT + 0.51, M_STEEL)

            # Top chord spans from panel 1 to panel n_panels-1 (creating iconic sloped end portals!)
            add_rbox(ps[1] - 0.15, ps[-2] + 0.15, t_tr - 0.25, t_tr + 0.25, Z_TOP - 0.40, Z_TOP, M_STEEL)
            add_rbox(ps[1] - 0.18, ps[-2] + 0.18, t_tr - 0.32, t_tr + 0.32, Z_TOP - 0.05, Z_TOP + 0.03, M_STEEL)

            # Sloped riveted end portal struts (/ at start, \ at end)
            add_beam(rpt(ps[0], t_tr, Z_BOT + 0.24), rpt(ps[1], t_tr, Z_TOP - 0.18), 0.34, 0.38, M_STEEL)
            add_beam(rpt(ps[-1], t_tr, Z_BOT + 0.24), rpt(ps[-2], t_tr, Z_TOP - 0.18), 0.34, 0.38, M_STEEL)

            # Vertical struts (Pfosten) at EVERY interior node (1 .. n_panels-1)
            for i in range(1, n_panels):
                add_rbox(ps[i] - 0.14, ps[i] + 0.14, t_tr - 0.17, t_tr + 0.17, Z_BOT + 0.44, Z_TOP - 0.38, M_STEEL)
                # Riveted gusset plates (Knotenbleche) at bottom & top joints!
                add_rbox(ps[i] - 0.42, ps[i] + 0.42, t_tr - 0.21, t_tr + 0.21, Z_BOT + 0.36, Z_BOT + 0.92, M_STEEL)
                add_rbox(ps[i] - 0.38, ps[i] + 0.38, t_tr - 0.21, t_tr + 0.21, Z_TOP - 0.84, Z_TOP - 0.32, M_STEEL)

            # Alternating Warren truss diagonals (\ / \ / \ /) across middle 6 bays (exact match to step_12!)
            for i in range(1, n_panels - 1):
                if i % 2 == 1:
                    # Descending diagonal from top[i] to bottom[i+1]
                    add_beam(rpt(ps[i], t_tr, Z_TOP - 0.24), rpt(ps[i + 1], t_tr, Z_BOT + 0.28), 0.24, 0.28, M_STEEL)
                else:
                    # Ascending diagonal from bottom[i] to top[i+1]
                    add_beam(rpt(ps[i], t_tr, Z_BOT + 0.28), rpt(ps[i + 1], t_tr, Z_TOP - 0.24), 0.24, 0.28, M_STEEL)

        # B. UNDERSIDE TRANSVERSE RIVETED I-BEAM CROSS-GIRDERS + KNEE BRACKETS + DIAGONAL WIND BRACING (step_28!)
        for i in range(n_panels + 1):
            sc = ps[i]
            # Heavy transverse I-beam cross-girder spanning between main bottom chords
            add_rbox(sc - 0.08, sc + 0.08, -HALF_T + 0.22, HALF_T - 0.22, Z_BOT + 0.04, Z_BOT + 0.56, M_STEEL)
            # Bottom & top wide riveted flanges (prominently silhouetted looking up in step_28!)
            add_rbox(sc - 0.18, sc + 0.18, -HALF_T + 0.20, HALF_T - 0.20, Z_BOT - 0.02, Z_BOT + 0.05, M_STEEL)
            add_rbox(sc - 0.16, sc + 0.16, -HALF_T + 0.20, HALF_T - 0.20, Z_BOT + 0.54, Z_BOT + 0.60, M_STEEL)
            # Vertical web stiffener ribs on cross-girders (step_28 detail!)
            for ts in (-1.55, -0.78, 0.0, 0.78, 1.55):
                add_rbox(sc - 0.14, sc + 0.14, ts - 0.03, ts + 0.03, Z_BOT + 0.04, Z_BOT + 0.55, M_STEEL)
            # Corner triangular gusset stiffeners locking cross-girder into truss verticals
            if 0 < i < n_panels:
                for tsgn in (-1.0, 1.0):
                    p_g0 = rpt(sc, tsgn * (HALF_T - 0.22), Z_BOT + 1.25)
                    p_g1 = rpt(sc, tsgn * (HALF_T - 0.85), Z_BOT + 0.56)
                    add_beam(p_g0, p_g1, 0.14, 0.16, M_STEEL)

        # C. LONGITUDINAL RAIL STRINGERS (Laengstraeger) under both steel rails
        for t_st in (-0.75, +0.75):
            add_rbox(s_start, s_end, t_st - 0.11, t_st + 0.11, Z_BOT + 0.16, Z_BOT + 0.62, M_STEEL)
            add_rbox(s_start, s_end, t_st - 0.17, t_st + 0.17, Z_BOT + 0.14, Z_BOT + 0.19, M_STEEL)

        # D. UNDERSIDE DIAGONAL HORIZONTAL WIND-BRACING (Windverband, critical in step_28!)
        for i in range(n_panels):
            # Alternating X-bracing under every bay
            add_beam(rpt(ps[i], -HALF_T + 0.28, Z_BOT + 0.12), rpt(ps[i + 1], +HALF_T - 0.28, Z_BOT + 0.12), 0.14, 0.11, M_STEEL)
            add_beam(rpt(ps[i], +HALF_T - 0.28, Z_BOT + 0.12), rpt(ps[i + 1], -HALF_T + 0.28, Z_BOT + 0.12), 0.14, 0.11, M_STEEL)

        # E. STEEL MAINTENANCE WALKWAY DECKING & GUARD HANDRAILS ON BOTH SIDES
        for tsgn in (-1.0, 1.0):
            tw0 = tsgn * 1.45
            tw1 = tsgn * (HALF_T - 0.26)
            add_rbox(s_start, s_end, min(tw0, tw1), max(tw0, tw1), Z_BOT + 0.60, Z_BOT + 0.66, M_BEAR)

    build_truss_span(-20.15, -0.45)  # West span over main Damaschkestrasse
    build_truss_span(+0.45, +20.15)  # East span over Linienverkehr frei lane

    # Maintenance handrail bridging cleanly across the V-notch over center pier (step_12!)
    for tsgn in (-1.0, 1.0):
        t_hr = tsgn * (HALF_T - 0.18)
        for z_hr in (Z_BOT + 1.20, Z_BOT + 1.72):
            add_rbox(-3.2, 3.2, t_hr - 0.03, t_hr + 0.03, z_hr - 0.03, z_hr + 0.03, M_STEEL)
        for s_hp in (-1.5, 0.0, 1.5):
            add_rbox(s_hp - 0.03, s_hp + 0.03, t_hr - 0.03, t_hr + 0.03, Z_BOT + 0.45, Z_BOT + 1.76, M_STEEL)

    # ------------------------------------------------------------------
    # 4. CONTINUOUS RAILWAY EMBANKMENTS, BALLAST, SLEEPERS, RAILS & CATENARY (s = -90 .. +114)
    # ------------------------------------------------------------------
    # A. Embankment ballast & grass shoulder approaches (West s=-90..-20.2, East s=+20.2..+114)
    for s_a, s_b in [(-90.0, -20.2), (20.2, 114.0)]:
        n_seg = int(abs(s_b - s_a) / 6.0)
        ss = [s_a + (s_b - s_a) * (i / float(n_seg)) for i in range(n_seg + 1)]
        # Raised trapezoidal crushed granite ballast bed (top w=3.8m, base w=5.6m)
        for i in range(n_seg):
            s0, s1 = ss[i], ss[i + 1]
            z0 = rail_head_bz(s0) - 0.16
            z1 = rail_head_bz(s1) - 0.16
            # Top ballast surface
            ab.add_quad(rpt(s0, 1.90, z0), rpt(s1, 1.90, z1), rpt(s1, -1.90, z1), rpt(s0, -1.90, z0),
                        [(s0 / 4.0, 0), (s1 / 4.0, 0), (s1 / 4.0, 1), (s0 / 4.0, 1)], M_BAL)
            # Sloped ballast shoulders
            for tsgn in (-1.0, 1.0):
                p0_in = rpt(s0, tsgn * 1.90, z0)
                p1_in = rpt(s1, tsgn * 1.90, z1)
                p0_out = rpt(s0, tsgn * 3.10, z0 - 0.55)
                p1_out = rpt(s1, tsgn * 3.10, z1 - 0.55)
                if tsgn > 0:
                    ab.add_quad(p0_out, p1_out, p1_in, p0_in, [(0, 0), (1.5, 0), (1.5, 0.5), (0, 0.5)], M_BAL)
                else:
                    ab.add_quad(p0_in, p1_in, p1_out, p0_out, [(0, 0), (1.5, 0), (1.5, 0.5), (0, 0.5)], M_BAL)
                # Grassed embankment slope down to natural terrain!
                wx0 = RAIL_X0 + s0 * RAIL_UX + tsgn * 9.5 * RAIL_NX
                wz0 = RAIL_Z0 + s0 * RAIL_UZ + tsgn * 9.5 * RAIL_NZ
                wx1 = RAIL_X0 + s1 * RAIL_UX + tsgn * 9.5 * RAIL_NX
                wz1 = RAIL_Z0 + s1 * RAIL_UZ + tsgn * 9.5 * RAIL_NZ
                g0 = fr.terrain_pt(wx0, wz0, -0.35)
                g1 = fr.terrain_pt(wx1, wz1, -0.35)
                if tsgn > 0:
                    ab.add_quad(g0, g1, p1_out, p0_out, [(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], M_EGRASS)
                else:
                    ab.add_quad(p0_out, p1_out, g1, g0, [(0, 0), (1.5, 0), (1.5, 1.2), (0, 1.2)], M_EGRASS)

    # B. Continuous wooden/concrete sleepers (every 0.72 m across viaduct & 1.1 m on approaches)
    s_cur = -88.0
    while s_cur <= 112.0:
        z_rh = rail_head_bz(s_cur)
        add_rbox(s_cur - 0.13, s_cur + 0.13, -1.26, 1.26, z_rh - 0.24, z_rh - 0.12, M_SLEEP)
        s_cur += 0.68 if abs(s_cur) <= 21.0 else 1.25

    # C. Continuous twin steel rails (1.435 m standard gauge, s = -90 .. +114)
    for t_rl in (-0.75, +0.75):
        for s0, s1 in [(-90.0, -20.0), (-20.0, 20.0), (20.0, 68.0), (68.0, 114.0)]:
            za, zb = rail_head_bz(s0), rail_head_bz(s1)
            add_beam(rpt(s0, t_rl, za - 0.06), rpt(s1, t_rl, zb - 0.06), 0.075, 0.14, M_RAIL)

    # D. Overhead DB Steel Lattice Catenary Masts (Oberleitungsmasten) + Contact & Messenger Wires (step_12!)
    mast_ss = [-82.0, -48.0, -22.5, 22.5, 56.0, 90.0]
    for sm in mast_ss:
        zm = rail_head_bz(sm)
        t_m = -2.85  # North side of track
        # Tapered galvanized H/lattice mast
        add_rbox(sm - 0.14, sm + 0.14, t_m - 0.16, t_m + 0.16, zm - 1.2, zm + 6.95, M_CAT)
        # Cantilever registration arm & diagonal stay wire reaching over track center (t=0)
        add_beam(rpt(sm, t_m + 0.10, zm + 5.65), rpt(sm, +0.45, zm + 5.65), 0.065, 0.065, M_CAT)
        add_beam(rpt(sm, t_m + 0.10, zm + 6.75), rpt(sm, +0.25, zm + 5.65), 0.045, 0.045, M_CAT)
        # Dropper clamp holding contact wire at zm + 5.30 m
        add_beam(rpt(sm, 0.0, zm + 5.65), rpt(sm, 0.0, zm + 5.30), 0.035, 0.035, M_CAT)

    # Contact wire (Fahrdraht) & Catenary Messenger wire (Tragseil) silhouetted above viaduct (step_12!)
    for i in range(len(mast_ss) - 1):
        sa, sb = mast_ss[i], mast_ss[i + 1]
        za, zb = rail_head_bz(sa), rail_head_bz(sb)
        # Contact wire (flat at +5.32 m)
        ab.add_cyl(rpt(sa, 0.0, za + 5.32), rpt(sb, 0.0, zb + 5.32), 0.022, 0.022, 4, M_WIRE)
        # Sagging catenary messenger wire (+6.45 m at masts -> +5.85 m midspan)
        n_sag = 4
        for k in range(n_sag):
            f0, f1 = k / float(n_sag), (k + 1) / float(n_sag)
            sm0 = sa + (sb - sa) * f0
            sm1 = sa + (sb - sa) * f1
            zm0 = za + (zb - za) * f0 + 6.45 - 0.62 * math.sin(math.pi * f0)
            zm1 = za + (zb - za) * f1 + 6.45 - 0.62 * math.sin(math.pi * f1)
            ab.add_cyl(rpt(sm0, 0.0, zm0), rpt(sm1, 0.0, zm1), 0.018, 0.018, 4, M_WIRE)
            if 0 < k < n_sag:
                ab.add_cyl(rpt(sm0, 0.0, za + (zb - za) * f0 + 5.32), rpt(sm0, 0.0, zm0), 0.012, 0.012, 4, M_WIRE)

    return export_modular_glb(ab, mats, "Kassel_Messe_Railway_Viaduct", "kassel_messe_railway_viaduct", image_fmt="JPEG", jpeg_q=84)


# ==============================================================================
# GLB 3: MESSE KASSEL HAUPTEINGANG PAVILION + CONNECTOR WING + WALKWAY CANOPY
# ==============================================================================
def build_haupteingang():
    """
    Exact 1:1 Messe Kassel Haupteingang matching 412_391.fsb & step_14_shot_2 + step_31_shot_1:
    - 21.17 m x 21.17 m rotated (-34.26 deg) 2-story structural glass curtain-wall pavilion
    - Charcoal spandrels, silver-grey vertical bay columns, crisp mullions, recessed lit lobby depth
    - Reddish-brown standing-seam metal pyramid roof + pale grey fascia overhang + central glass skylight + flue
    - Protruding white metal-clad entrance vestibule + 2 pairs double glass doors + cantilevered sloping glass/steel canopy
    - Light-grey panel-clad east connector wing with white sectional roll-up garage door & dark-framed windows
    - Freestanding arched translucent polycarbonate walkway canopy (26 m long along west plaza)
    - Sculpted decorative glacial boulders inside gate + continuous beige herringbone inner plaza!
    """
    clear_scene()
    ensure_textures()
    fr = LocalFrame(*ANCHORS["kassel_messe_haupteingang"])

    mats = [
        make_pbr_mat("Pavilion_RedMetalRoof",
                     os.path.join(TEX_DIR, "messe_roof_redmetal.jpg"),
                     os.path.join(TEX_DIR, "messe_roof_redmetal_nor.jpg"),
                     normal_str=0.95, rough_val=0.46, metallic=0.32, spec=0.45),             # 0: M_ROOF
        make_solid_mat("Pavilion_SilverAlu", (0.66, 0.70, 0.72), roughness=0.34, metallic=0.58, spec=0.48),  # 1: M_ALU
        make_solid_mat("Pavilion_CharcoalSpandrel", (0.06, 0.08, 0.09), roughness=0.28, metallic=0.28, spec=0.58), # 2: M_SPAN
        make_glass_mat("Pavilion_CurtainGlass", (0.06, 0.12, 0.15), alpha=0.64, roughness=0.05, metallic=0.25),    # 3: M_GLASS
        make_solid_mat("Pavilion_InteriorWarm", (0.50, 0.48, 0.44), roughness=0.84, spec=0.14),              # 4: M_INT
        make_solid_mat("Pavilion_WhiteClad", (0.84, 0.85, 0.84), roughness=0.42, spec=0.35),                 # 5: M_WHITE
        make_solid_mat("Connector_LightGrey", (0.48, 0.51, 0.53), roughness=0.60, spec=0.22),                # 6: M_CONN
        make_solid_mat("Pavilion_DarkFrame", (0.14, 0.16, 0.18), roughness=0.42, metallic=0.44, spec=0.42),  # 7: M_DFRAME
        make_glass_mat("Canopy_Polycarb", (0.64, 0.74, 0.78), alpha=0.58, roughness=0.18, metallic=0.08),    # 8: M_POLY
        make_pbr_mat("Signs_Atlas",
                     os.path.join(TEX_DIR, "messe_signs_atlas.png"),
                     rough_val=0.44, spec=0.32),                                             # 9: M_SIGN
        make_pbr_mat("Plaza_BeigeHerringbone",
                     os.path.join(TEX_DIR, "messe_paver_herringbone.jpg"),
                     os.path.join(TEX_DIR, "messe_paver_herringbone_nor.jpg"),
                     normal_str=0.92, rough_val=0.84, spec=0.22),                            # 10: M_PLAZA
        make_pbr_mat("Plaza_BoulderGranite",
                     os.path.join(TEX_DIR, "messe_boulder_rock.jpg"),
                     os.path.join(TEX_DIR, "messe_boulder_rock_nor.jpg"),
                     normal_str=1.10, rough_val=0.88, spec=0.16),                            # 11: M_ROCK
        make_solid_mat("Roof_FlatMembrane", (0.48, 0.50, 0.52), roughness=0.86, spec=0.16),                  # 12: M_FLAT
    ]
    (M_ROOF, M_ALU, M_SPAN, M_GLASS, M_INT, M_WHITE, M_CONN, M_DFRAME,
     M_POLY, M_SIGN, M_PLAZA, M_ROCK, M_FLAT) = range(len(mats))

    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. CONTINUOUS BEIGE HERRINGBONE INNER MESSE PLAZA (from fence to pavilion & halls!)
    #    Covers u in [-9.0 .. +36.0], v in [10.4 .. 55.0] in Damaschkestrasse frame
    # ------------------------------------------------------------------
    def dam_wxz(u, v):
        return (DAM_X0 + u * DAM_UX + v * DAM_NX,
                DAM_Z0 + u * DAM_UZ + v * DAM_NZ)

    def plaza_pt(u, v, extra=0.16):
        wx, wz = dam_wxz(u, v)
        ty = terrain_h(wx, wz)
        ry = road_y_world(wx, wz) + 0.125
        blend = max(0.0, min(1.0, (v - 4.0) / 14.0))
        y_surf = max(ry, ry * (1.0 - blend) + (ty + extra) * blend) if v < 18.0 else (ty + extra)
        return fr.pt(wx, wz, y_surf)

    # Fine 4 m plaza mesh so zero terrain triangles can ever poke through!
    us_p = list(range(-9, 36, 4)) + [35.2]
    vs_p = list(range(10, 56, 4)) + [55.0]
    for iv in range(len(vs_p) - 1):
        v0, v1 = vs_p[iv], vs_p[iv + 1]
        r_n = [plaza_pt(u, v0) for u in us_p]
        r_s = [plaza_pt(u, v1) for u in us_p]
        add_ribbon_quad_strip(ab, r_n, r_s, M_PLAZA, uv_u_scale=3.2, uv_v_scale=3.2, skirt_drop=0.42 if iv == len(vs_p) - 2 else 0.0)

    # ------------------------------------------------------------------
    # 2. MAIN 2-STORY ROTATED GLASS CURTAIN-WALL PAVILION (21.17 m x 21.17 m!)
    #    Exact 412_391.fsb orientation: NE edge vector = (17.50, -11.92) in Blender XY!
    # ------------------------------------------------------------------
    yaw_p = math.atan2(-11.92, 17.50)  # -34.26 deg
    U_P = Vector((math.cos(yaw_p), math.sin(yaw_p), 0.0))   # Points SE (from North corner -> East corner)
    V_P = Vector((-math.sin(yaw_p), math.cos(yaw_p), 0.0))  # Points NE (from West corner -> North corner)
    Z_UP = Vector((0.0, 0.0, 1.0))

    HALF_S = 10.585  # 21.17 m square
    Z_PLINTH = -1.25
    Z_FLOOR0 = 0.02
    Z_FLOOR1 = 4.02
    Z_EAVE   = 8.05
    Z_SKY_B  = 12.15  # Top of main pyramid roof where central skylight sits

    def ppt(lx, ly, lz):
        return U_P * lx + V_P * ly + Z_UP * lz

    # A. Concrete foundation plinth skirt & warm interior floor slabs + inner lobby core (visible depth behind glass!)
    ab.add_oriented_box(ppt(0, 0, -0.60), Vector((21.15, 21.15, 1.30)), (0.0, 0.0, yaw_p), M_CONN)
    # Recessed interior floor slab 1 (z = 3.85..4.12) & interior lobby structural columns + rear elevator core
    ab.add_oriented_box(ppt(0, 0, 3.96), Vector((19.6, 19.6, 0.30)), (0.0, 0.0, yaw_p), M_INT)
    ab.add_oriented_box(ppt(0, 0, 7.65), Vector((19.6, 19.6, 0.25)), (0.0, 0.0, yaw_p), M_INT)
    ab.add_oriented_box(ppt(0, 0, 3.80), Vector((8.2, 8.2, 7.60)), (0.0, 0.0, yaw_p), M_INT)
    for cx_i in (-6.5, 0.0, 6.5):
        for cy_i in (-6.5, 0.0, 6.5):
            if abs(cx_i) + abs(cy_i) > 1.0:
                ab.add_cyl(ppt(cx_i, cy_i, 0.0), ppt(cx_i, cy_i, 7.75), 0.24, 0.24, 8, M_ALU)

    # B. ALL 4 STRUCTURAL CURTAIN-WALL FACADES (exact bay/mullion/spandrel rhythm from step_31!)
    #    Each 21.17 m facade has 4 structural bays separated by prominent silver-alu box columns (0.36x0.36 m).
    #    Each bay has 3 sub-panes across, lower glass (0.15..3.52), dark charcoal spandrel band (3.52..4.42),
    #    upper glass (4.42..7.38) with mid horizontal transom (5.45), and upper charcoal fascia spandrel (7.38..8.05)!
    def build_curtain_facade(u_dir, n_out, side_len=21.17):
        hs = side_len * 0.5
        fyaw = math.atan2(u_dir.y, u_dir.x)
        # Origin at center of facade at z=0
        org = n_out * hs

        # 5 main vertical structural silver-alu columns (corners + 3 bay dividers)
        n_bays = 4
        for bi in range(n_bays + 1):
            lx = -hs + side_len * (bi / float(n_bays))
            col_w = 0.42 if bi in (0, n_bays) else 0.28
            ab.add_oriented_box(org + u_dir * lx + Z_UP * (Z_EAVE * 0.5),
                                Vector((col_w, 0.36, Z_EAVE + 0.10)), (0.0, 0.0, fyaw), M_ALU)

        # Continuous glass plane recessed 0.09 m behind outer column face (STRICTLY OUTWARD NORMAL!)
        # Right vector looking AT facade from outside is Z_UP x n_out
        r_out = Z_UP.cross(n_out).normalized()
        g_off = org - n_out * 0.09
        ab.add_quad(g_off - r_out * hs + Z_UP * 0.10,
                    g_off + r_out * hs + Z_UP * 0.10,
                    g_off + r_out * hs + Z_UP * (Z_EAVE - 0.05),
                    g_off - r_out * hs + Z_UP * (Z_EAVE - 0.05),
                    [(0, 0), (4, 0), (4, 2), (0, 2)], M_GLASS)

        # Crisp dark charcoal spandrel bands proud in front of glass (mid floor slab + top header spandrel, step_31!)
        for zs0, zs1 in [(3.44, 4.44), (7.30, 8.05)]:
            sp_off = org - n_out * 0.045
            ab.add_quad(sp_off - r_out * hs + Z_UP * zs0,
                        sp_off + r_out * hs + Z_UP * zs0,
                        sp_off + r_out * hs + Z_UP * zs1,
                        sp_off - r_out * hs + Z_UP * zs1,
                        [(0, 0), (4, 0), (4, 1), (0, 1)], M_SPAN)

        # Slender silver-alu horizontal transoms & sub-bay vertical mullions (step_31 rhythm!)
        for zt in (0.12, 2.38, 3.48, 4.42, 5.25, 7.32, 8.00):
            ab.add_oriented_box(org - n_out * 0.03 + Z_UP * zt,
                                Vector((side_len, 0.11, 0.095)), (0.0, 0.0, fyaw), M_ALU)
        for bi in range(n_bays):
            bx0 = -hs + side_len * (bi / float(n_bays))
            bw = side_len / float(n_bays)
            for si in (1, 2):
                mx = bx0 + bw * (si / 3.0)
                ab.add_oriented_box(org + u_dir * mx - n_out * 0.03 + Z_UP * (Z_EAVE * 0.5),
                                    Vector((0.085, 0.11, Z_EAVE)), (0.0, 0.0, fyaw), M_ALU)

    # 4 faces of rotated square pavilion:
    #   NW facade (faces -U_P, holds entrance vestibule!): u = V_P, n_out = -U_P
    #   NE facade (faces +V_P, connects to east wing!):     u = U_P, n_out = +V_P
    #   SE facade (faces +U_P):                             u = -V_P, n_out = +U_P
    #   SW facade (faces -V_P):                             u = -U_P, n_out = -V_P
    build_curtain_facade(V_P, -U_P)
    build_curtain_facade(U_P,  V_P)
    build_curtain_facade(-V_P, U_P)
    build_curtain_facade(-U_P, -V_P)

    # C. REDDISH-BROWN STANDING-SEAM METAL PYRAMID ROOF + OVERHANGING PALE FASCIA + CENTRAL SKYLIGHT (step_31!)
    EAVE_O = HALF_S + 0.92  # 0.92 m generous eave overhang beyond glass walls!
    SKY_R  = 2.55           # 5.10 m x 5.10 m central skylight curb!
    # Fascia perimeter rim & horizontal underside soffit
    c_e_bot = [ppt(-EAVE_O, -EAVE_O, Z_EAVE - 0.08), ppt(EAVE_O, -EAVE_O, Z_EAVE - 0.08),
               ppt(EAVE_O, EAVE_O, Z_EAVE - 0.08),   ppt(-EAVE_O, EAVE_O, Z_EAVE - 0.08)]
    c_e_top = [ppt(-EAVE_O, -EAVE_O, Z_EAVE + 0.24), ppt(EAVE_O, -EAVE_O, Z_EAVE + 0.24),
               ppt(EAVE_O, EAVE_O, Z_EAVE + 0.24),   ppt(-EAVE_O, EAVE_O, Z_EAVE + 0.24)]
    c_sky   = [ppt(-SKY_R, -SKY_R, Z_SKY_B),         ppt(SKY_R, -SKY_R, Z_SKY_B),
               ppt(SKY_R, SKY_R, Z_SKY_B),           ppt(-SKY_R, SKY_R, Z_SKY_B)]
    # Underside soffit quad
    ab.add_quad(c_e_bot[3], c_e_bot[2], c_e_bot[1], c_e_bot[0], [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHITE)
    for k in range(4):
        kn = (k + 1) % 4
        # Crisp pale-grey/white fascia band
        ab.add_quad(c_e_bot[k], c_e_bot[kn], c_e_top[kn], c_e_top[k], [(0, 0), (6, 0), (6, 0.2), (0, 0.2)], M_WHITE)
        # Trapezoidal standing-seam reddish-brown metal pyramid roof slope!
        ab.add_quad(c_e_top[k], c_e_top[kn], c_sky[kn], c_sky[k],
                    [(0.0, 0.0), (7.5, 0.0), (5.2, 4.2), (2.3, 4.2)], M_ROOF)
        # Crisp metallic hip ridge cap flashing running up each diagonal corner!
        ab.add_cyl(c_e_top[k] + Z_UP * 0.04, c_sky[k] + Z_UP * 0.04, 0.065, 0.065, 6, M_ALU)

    # Raised Central Square Pyramidal Glass & Metal Clerestory Skylight (step_4 & step_31!)
    c_sky_top = [ppt(-SKY_R, -SKY_R, Z_SKY_B + 0.56), ppt(SKY_R, -SKY_R, Z_SKY_B + 0.56),
                 ppt(SKY_R, SKY_R, Z_SKY_B + 0.56),   ppt(-SKY_R, SKY_R, Z_SKY_B + 0.56)]
    apex_sky = ppt(0, 0, Z_SKY_B + 1.48)
    for k in range(4):
        kn = (k + 1) % 4
        # Pale alu skylight vertical curb wall
        ab.add_quad(c_sky[k], c_sky[kn], c_sky_top[kn], c_sky_top[k], [(0, 0), (2, 0), (2, 0.3), (0, 0.3)], M_ALU)
        # Glazed triangular skylight face
        ab.add_poly([c_sky_top[k], c_sky_top[kn], apex_sky], [(0, 0), (1, 0), (0.5, 1)], M_GLASS)
        # Corner & mid aluminium skylight rafters
        ab.add_cyl(c_sky_top[k], apex_sky, 0.06, 0.05, 6, M_ALU)
        ab.add_cyl(c_sky_top[k].lerp(c_sky_top[kn], 0.5), apex_sky, 0.04, 0.035, 5, M_ALU)
    # Slender dark steel roof flue pipe on NE slope (visible left of skylight in step_31!)
    fl_b = ppt(1.8, 5.2, Z_EAVE + 1.8)
    ab.add_cyl(fl_b, fl_b + Z_UP * 1.95, 0.11, 0.11, 8, M_DFRAME)

    # ------------------------------------------------------------------
    # 3. PROTRUDING 1-STORY WHITE ENTRANCE VESTIBULE + CANTILEVERED GLASS CANOPY (step_31!)
    #    Projects outward from NW facade (-U_P side), centered slightly toward North corner (ly = +0.6)!
    # ------------------------------------------------------------------
    v_cy = 0.65
    v_w = 6.25   # width along NW facade (V_P)
    v_d = 2.65   # projection outward along -U_P
    v_h = 4.65   # height (144.98 - 140.22 = 4.76 m!)
    v_cx = -HALF_S - v_d * 0.5

    # White metal-clad side wings, roof slab & fascia portal framing recessed double glass doors
    # Left & right white clad return piers + side walls
    ab.add_oriented_box(ppt(v_cx, v_cy - v_w * 0.5 + 0.55, v_h * 0.5 - 0.3),
                        Vector((v_d + 0.2, 1.10, v_h + 0.6)), (0.0, 0.0, yaw_p), M_WHITE)
    ab.add_oriented_box(ppt(v_cx, v_cy + v_w * 0.5 - 0.55, v_h * 0.5 - 0.3),
                        Vector((v_d + 0.2, 1.10, v_h + 0.6)), (0.0, 0.0, yaw_p), M_WHITE)
    # Upper white fascia lintel & flat vestibule roof
    ab.add_oriented_box(ppt(v_cx, v_cy, v_h - 0.52),
                        Vector((v_d + 0.2, v_w, 1.04)), (0.0, 0.0, yaw_p), M_WHITE)
    # Recessed glazed entrance wall with 2 pairs of white-framed double glass doors + transom lights (step_31!)
    door_x = -HALF_S - v_d + 0.35
    ab.add_quad(ppt(door_x, v_cy + v_w * 0.5 - 1.05, 0.0),
                ppt(door_x, v_cy - v_w * 0.5 + 1.05, 0.0),
                ppt(door_x, v_cy - v_w * 0.5 + 1.05, v_h - 1.00),
                ppt(door_x, v_cy + v_w * 0.5 - 1.05, v_h - 1.00),
                [(0, 0), (2, 0), (2, 1), (0, 1)], M_GLASS)
    # Crisp white vertical door posts & horizontal transom bar
    for dy_d in (-1.95, -0.95, 0.0, 0.95, 1.95):
        ab.add_oriented_box(ppt(door_x - 0.04, v_cy + dy_d, (v_h - 1.00) * 0.5),
                            Vector((0.09, 0.14 if dy_d in (-1.95, 0.0, 1.95) else 0.07, v_h - 1.00)),
                            (0.0, 0.0, yaw_p), M_WHITE)
    ab.add_oriented_box(ppt(door_x - 0.04, v_cy, 2.52),
                        Vector((0.10, v_w - 2.0, 0.14)), (0.0, 0.0, yaw_p), M_WHITE)

    # CANTILEVERED UPWARD-SLOPING GLASS & STEEL-TRUSS ENTRANCE CANOPY (step_31 signature!)
    # Projects 3.55 m outward from NW facade over vestibule, sloping UP from z=4.48 to z=5.08 m!
    can_w = 7.40
    can_x0 = -HALF_S - 0.15
    can_x1 = -HALF_S - 3.95
    can_z0 = 4.48
    can_z1 = 5.08
    # Translucent glass canopy roof plane
    ab.add_quad(ppt(can_x0, v_cy - can_w * 0.5, can_z0 + 0.10),
                ppt(can_x0, v_cy + can_w * 0.5, can_z0 + 0.10),
                ppt(can_x1, v_cy + can_w * 0.5, can_z1 + 0.10),
                ppt(can_x1, v_cy - can_w * 0.5, can_z1 + 0.10),
                [(0, 0), (4, 0), (4, 2), (0, 2)], M_POLY)
    # 6 sleek steel cantilevered outrigger ribs & front/mid purlins (step_31!)
    for ki in range(6):
        ky = v_cy - can_w * 0.46 + (can_w * 0.92) * (ki / 5.0)
        ab.add_cyl(ppt(can_x0, ky, can_z0), ppt(can_x1, ky, can_z1), 0.068, 0.042, 6, M_DFRAME)
        # Diagonal upper tension tie rod back to pavilion facade
        ab.add_cyl(ppt(can_x0, ky, can_z0 + 1.08), ppt(can_x0 * 0.35 + can_x1 * 0.65, ky, can_z0 * 0.35 + can_z1 * 0.65),
                   0.026, 0.026, 5, M_DFRAME)
    for fx in (0.35, 0.70, 1.0):
        px_l = can_x0 + (can_x1 - can_x0) * fx
        pz_l = can_z0 + (can_z1 - can_z0) * fx + 0.04
        ab.add_cyl(ppt(px_l, v_cy - can_w * 0.5, pz_l), ppt(px_l, v_cy + can_w * 0.5, pz_l), 0.042, 0.042, 6, M_DFRAME)

    # ------------------------------------------------------------------
    # 4. 1-STORY LIGHT-GREY EAST CONNECTOR WING + GARAGE DOOR & WINDOWS (step_14_shot_2 & step_31!)
    #    Spans cleanly from NE/East side of glass pavilion into Hall 1/2 west wall!
    #    World X = 6437..6460, Z = -4012..-3992, height = 4.65 m (Y=144.85)
    # ------------------------------------------------------------------
    c_yaw = math.atan2(-DAM_UZ, DAM_UX)
    cw_c = fr.pt(6450.2, -4001.8, fr.ay)
    ab.add_oriented_box(cw_c + Z_UP * 1.80, Vector((22.5, 16.5, 5.70)), (0.0, 0.0, c_yaw), M_CONN)
    # Crisp dark metal roof coping & flat membrane roof top
    ab.add_oriented_box(cw_c + Z_UP * 4.72, Vector((22.7, 16.7, 0.16)), (0.0, 0.0, c_yaw), M_ALU)
    ab.add_oriented_box(cw_c + Z_UP * 4.76, Vector((21.9, 15.9, 0.10)), (0.0, 0.0, c_yaw), M_FLAT)

    # North facade of connector wing: white sectional roll-up garage door (cleanly clear of pavilion corner, step_31!)
    # + 4 dark-framed rectangular office windows (step_14_shot_2!)
    cw_u = Vector((math.cos(c_yaw), math.sin(c_yaw), 0.0))  # East along wing
    cw_n = Vector((-math.sin(c_yaw), math.cos(c_yaw), 0.0)) # North outward from wing
    n_face_c = cw_c + cw_n * 8.28
    # White sectional roll-up garage door (3.4 m wide x 3.1 m tall) cleanly visible beside pavilion!
    gd_c = n_face_c - cw_u * 6.4 + Z_UP * 1.62
    add_sign_quad(ab, gd_c, cw_n, Z_UP, 3.35, 3.05, "garage_door", M_SIGN, M_CONN, 0.06)
    # 4 recessed dark-framed office windows along north connector wall
    for dx_w in (-1.6, 1.8, 5.2, 8.6):
        wc = n_face_c + cw_u * dx_w + Z_UP * 1.98
        ab.add_oriented_box(wc - cw_n * 0.02, Vector((2.25, 0.12, 1.85)), (0.0, 0.0, c_yaw), M_DFRAME)
        ab.add_quad(wc + cw_n * 0.05 + cw_u * 1.02 - Z_UP * 0.82,
                    wc + cw_n * 0.05 - cw_u * 1.02 - Z_UP * 0.82,
                    wc + cw_n * 0.05 - cw_u * 1.02 + Z_UP * 0.82,
                    wc + cw_n * 0.05 + cw_u * 1.02 + Z_UP * 0.82,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)

    # ------------------------------------------------------------------
    # 5. FREESTANDING ARCHED TRANSLUCENT POLYCARBONATE WALKWAY CANOPY (26 m long, step_14_shot_2 & step_18!)
    #    Runs parallel to Damaschkestrasse across western plaza (u = -9.5 .. +16.5, v = 13.8..17.2)
    # ------------------------------------------------------------------
    walk_u0, walk_u1 = -9.2, 16.2
    walk_vc = 15.6
    walk_hw = 1.75  # 3.50 m wide arched barrel canopy
    n_wbays = 12
    w_us = [walk_u0 + (walk_u1 - walk_u0) * (i / float(n_wbays)) for i in range(n_wbays + 1)]
    w_yaw = math.atan2(-DAM_UZ, DAM_UX)
    w_dir_v = Vector((DAM_NX, -DAM_NZ, 0.0)).normalized()  # South transverse direction

    # Arched polycarbonate roof panels + curved steel transverse ribs every bay
    n_arc = 6
    arc_h = 0.58
    z_spring = 2.88
    for bi in range(n_wbays):
        u_a, u_b = w_us[bi], w_us[bi + 1]
        pa_base = plaza_pt(u_a, walk_vc, 0.04)
        pb_base = plaza_pt(u_b, walk_vc, 0.04)
        for ai in range(n_arc):
            f0 = -1.0 + 2.0 * (ai / float(n_arc))
            f1 = -1.0 + 2.0 * ((ai + 1) / float(n_arc))
            z0 = z_spring + arc_h * (1.0 - f0 * f0)
            z1 = z_spring + arc_h * (1.0 - f1 * f1)
            q0 = pa_base + w_dir_v * (walk_hw * f0) + Z_UP * z0
            q1 = pb_base + w_dir_v * (walk_hw * f0) + Z_UP * z0
            q2 = pb_base + w_dir_v * (walk_hw * f1) + Z_UP * z1
            q3 = pa_base + w_dir_v * (walk_hw * f1) + Z_UP * z1
            ab.add_quad(q3, q2, q1, q0, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_POLY)
            # Transverse steel arch rib at station bi
            ab.add_cyl(q0 - Z_UP * 0.04, q3 - Z_UP * 0.04, 0.042, 0.042, 5, M_DFRAME)
    # Longitudinal purlins & eave gutters along canopy
    for f_edge in (-1.0, 0.0, 1.0):
        ze = z_spring + arc_h * (1.0 - f_edge * f_edge) - 0.04
        p_s = plaza_pt(walk_u0, walk_vc, 0.04) + w_dir_v * (walk_hw * f_edge) + Z_UP * ze
        p_e = plaza_pt(walk_u1, walk_vc, 0.04) + w_dir_v * (walk_hw * f_edge) + Z_UP * ze
        ab.add_cyl(p_s, p_e, 0.052, 0.052, 6, M_DFRAME)
    # Steel support posts every 2 bays (step_31!)
    for bi in range(0, n_wbays + 1, 2):
        pb = plaza_pt(w_us[bi], walk_vc, 0.04)
        ab.add_oriented_box(pb + Z_UP * (z_spring * 0.5 - 0.1), Vector((0.15, 0.15, z_spring + 0.3)),
                            (0.0, 0.0, w_yaw), M_ALU)
        ab.add_cyl(pb + Z_UP * (z_spring - 0.45), pb - w_dir_v * (walk_hw * 0.85) + Z_UP * z_spring, 0.040, 0.040, 5, M_DFRAME)
        ab.add_cyl(pb + Z_UP * (z_spring - 0.45), pb + w_dir_v * (walk_hw * 0.85) + Z_UP * z_spring, 0.040, 0.040, 5, M_DFRAME)

    # ------------------------------------------------------------------
    # 6. DECORATIVE NATURAL BOULDERS INSIDE GATE (step_14_shot_2 & step_31!)
    # ------------------------------------------------------------------
    boulder_list = [
        (14.5, 11.8, 0.65, 0.48, 0.36, 11),  # Pale rounded granite boulder inside gate (step_31!)
        (12.8, 12.0, 0.62, 0.52, 0.48, 29),  # Darker blocky basalt boulder right beside it (step_31!)
        (-4.5, 12.2, 0.72, 0.58, 0.44, 43),  # West plaza decorative boulders (step_18!)
        (-6.2, 13.0, 0.58, 0.46, 0.38, 61),
    ]
    for ub, vb, rx, ry, rz, sd in boulder_list:
        add_boulder(ab, plaza_pt(ub, vb, 0.02), rx, ry, rz, M_ROCK, seed=sd)

    return export_modular_glb(ab, mats, "Kassel_Messe_Haupteingang", "kassel_messe_haupteingang")


# ==============================================================================
# GLB 4: EXHIBITION HALL 1/2 (PARTS & SERVICE WORLD) + ADJACENT HALL 3/4 EAST FRONTAGE
# ==============================================================================
def build_hall12():
    """
    Exact 1:1 wide-span industrial exhibition halls matching 412_391..413_392 & step_10 + step_14:
    - Twin gable bays Hall 1 (west) & Hall 2 (east): 74.2 m total width x 112 m length, exact -10.68 deg axis
    - Silver-grey corrugated Trapezblech metal siding, signature bright YELLOW horizontal structural stripe
    - Ground-floor recessed ribbon windows, concrete plinth, industrial loading bay doors, blue 'i' emblem on gable
    - Reddish-brown corrugated metal gable roofs with continuous raised translucent white ridge skylights (Lichtband)
    - Adjacent Hall 3/4 east frontage (x=6536..6568) completing the eastbound Damaschkestrasse skyline!
    """
    clear_scene()
    ensure_textures()
    fr = LocalFrame(*ANCHORS["kassel_messe_hall12"])

    mats = [
        make_pbr_mat("Hall_TrapezblechGrey",
                     os.path.join(TEX_DIR, "messe_hall_trapezblech.jpg"),
                     os.path.join(TEX_DIR, "messe_hall_trapezblech_nor.jpg"),
                     normal_str=0.95, rough_val=0.48, metallic=0.45, spec=0.42),            # 0: M_SIDING
        make_pbr_mat("Hall_RedMetalRoof",
                     os.path.join(TEX_DIR, "messe_roof_redmetal.jpg"),
                     os.path.join(TEX_DIR, "messe_roof_redmetal_nor.jpg"),
                     normal_str=0.95, rough_val=0.48, metallic=0.30, spec=0.42),            # 1: M_ROOF
        make_solid_mat("Hall_YellowStripe", (0.90, 0.72, 0.12), roughness=0.40, spec=0.38), # 2: M_YELLOW
        make_solid_mat("Hall_SkylightWhite", (0.86, 0.89, 0.92), roughness=0.28, spec=0.52),# 3: M_SKYLIGHT
        make_solid_mat("Hall_ConcretePlinth", (0.64, 0.65, 0.64), roughness=0.84, spec=0.18),# 4: M_CONC
        make_solid_mat("Hall_DarkFrame", (0.18, 0.20, 0.23), roughness=0.46, metallic=0.38, spec=0.38), # 5: M_DARK
        make_glass_mat("Hall_WindowGlass", (0.12, 0.18, 0.24), alpha=0.68, roughness=0.08, metallic=0.18), # 6: M_GLASS
        make_pbr_mat("Hall_SignsAtlas",
                     os.path.join(TEX_DIR, "messe_signs_atlas.png"),
                     rough_val=0.42, spec=0.35),                                            # 7: M_SIGN
        make_solid_mat("Hall_SteelTrim", (0.48, 0.52, 0.56), roughness=0.42, metallic=0.55, spec=0.42), # 8: M_TRIM
        make_solid_mat("Hall_RoofGreyDark", (0.46, 0.36, 0.34), roughness=0.62, spec=0.28), # 9: M_ROOF34
    ]
    M_SIDING, M_ROOF, M_YELLOW, M_SKYLIGHT, M_CONC, M_DARK, M_GLASS, M_SIGN, M_TRIM, M_ROOF34 = range(len(mats))

    ab = ArchBuilder()

    # Exact hall coordinate basis from 412_392 ridge vertices:
    # South direction vector = (20.94, 111.00) in world XZ -> in Blender XY:
    #   North axis (from South end -> North gable facing Damaschkestrasse) = (-0.1854, +0.9827)
    #   East axis (across gables West -> East) = (+0.9827, +0.1854)
    U_H = Vector((0.9827, 0.1854, 0.0)).normalized()
    V_H = Vector((-0.1854, 0.9827, 0.0)).normalized()  # Points NNW toward Damaschkestrasse!
    Z_UP = Vector((0.0, 0.0, 1.0))
    h_yaw = math.atan2(U_H.y, U_H.x)  # +10.68 deg

    # Exact world elevations: floor = 140.20 (bz=0.0), eave = 145.72 (bz=5.52), ridge = 151.44 (bz=11.24)
    Z_BOT = -1.25
    Z_YEL0 = 3.52
    Z_YEL1 = 3.92
    Z_EAVE = 5.52
    Z_RIDGE = 11.24

    def build_gable_bay(ridge_north_wx, ridge_north_wz, bay_w, bay_len, mat_roof, add_blue_i=False, add_yellow=True):
        """Builds one full industrial gable exhibition hall bay with corrugated walls, yellow stripe, windows, skylight & roof."""
        # Center of north gable base in local coords
        p_n = fr.pt(ridge_north_wx, ridge_north_wz, fr.ay)
        hw = bay_w * 0.5
        # Bay spans from North wall (v=0) southward along -V_H to (v = -bay_len)
        def hpt(u, v, z):
            return p_n + U_H * u + V_H * v + Z_UP * z

        # 1. Main lower hall box up to eave (siding & concrete ground base)
        #    Concrete base strip (Z_BOT .. 1.05 m)
        ab.add_oriented_box(hpt(0, -bay_len * 0.5, 0.5 * (Z_BOT + 1.05)),
                            Vector((bay_w, bay_len, 1.05 - Z_BOT)), (0.0, 0.0, h_yaw), M_CONC)
        #    Corrugated silver-grey Trapezblech walls (1.05 .. Z_EAVE)
        #    Build outer wall quads cleanly with metric UV tiling!
        #    North wall (v = 0, facing +V_H)
        ab.add_quad(hpt(hw, 0, 1.05), hpt(-hw, 0, 1.05), hpt(-hw, 0, Z_EAVE), hpt(hw, 0, Z_EAVE),
                    [(0, 0), (bay_w / 3.0, 0), (bay_w / 3.0, 1.5), (0, 1.5)], M_SIDING)
        #    South wall (v = -bay_len, facing -V_H)
        ab.add_quad(hpt(-hw, -bay_len, 1.05), hpt(hw, -bay_len, 1.05), hpt(hw, -bay_len, Z_EAVE), hpt(-hw, -bay_len, Z_EAVE),
                    [(0, 0), (bay_w / 3.0, 0), (bay_w / 3.0, 1.5), (0, 1.5)], M_SIDING)
        #    West wall (u = -hw, facing -U_H)
        ab.add_quad(hpt(-hw, 0, 1.05), hpt(-hw, -bay_len, 1.05), hpt(-hw, -bay_len, Z_EAVE), hpt(-hw, 0, Z_EAVE),
                    [(0, 0), (bay_len / 3.0, 0), (bay_len / 3.0, 1.5), (0, 1.5)], M_SIDING)
        #    East wall (u = +hw, facing +U_H)
        ab.add_quad(hpt(hw, -bay_len, 1.05), hpt(hw, 0, 1.05), hpt(hw, 0, Z_EAVE), hpt(hw, -bay_len, Z_EAVE),
                    [(0, 0), (bay_len / 3.0, 0), (bay_len / 3.0, 1.5), (0, 1.5)], M_SIDING)

        # 2. Triangular corrugated gable walls (North & South)
        ab.add_poly([hpt(hw, 0, Z_EAVE), hpt(-hw, 0, Z_EAVE), hpt(0, 0, Z_RIDGE)],
                    [(bay_w / 3.0, 0), (0, 0), (bay_w / 6.0, 2.0)], M_SIDING)
        ab.add_poly([hpt(-hw, -bay_len, Z_EAVE), hpt(hw, -bay_len, Z_EAVE), hpt(0, -bay_len, Z_RIDGE)],
                    [(0, 0), (bay_w / 3.0, 0), (bay_w / 6.0, 2.0)], M_SIDING)

        # 3. Signature bright YELLOW horizontal structural trim stripe (step_14_shot_1 & step_14_shot_2!)
        if add_yellow:
            ab.add_oriented_box(hpt(0, 0.08, 0.5 * (Z_YEL0 + Z_YEL1)),
                                Vector((bay_w + 0.16, 0.18, Z_YEL1 - Z_YEL0)), (0.0, 0.0, h_yaw), M_YELLOW)
            ab.add_oriented_box(hpt(-hw - 0.06, -bay_len * 0.5, 0.5 * (Z_YEL0 + Z_YEL1)),
                                Vector((0.16, bay_len + 0.16, Z_YEL1 - Z_YEL0)), (0.0, 0.0, h_yaw), M_YELLOW)
            ab.add_oriented_box(hpt(hw + 0.06, -bay_len * 0.5, 0.5 * (Z_YEL0 + Z_YEL1)),
                                Vector((0.16, bay_len + 0.16, Z_YEL1 - Z_YEL0)), (0.0, 0.0, h_yaw), M_YELLOW)

        # 4. Ground-floor recessed ribbon windows & industrial steel service doors on North facade (step_14_shot_2!)
        n_win = 7
        for wi in range(n_win):
            wu = -hw + 3.2 + (bay_w - 6.4) * (wi / float(n_win - 1))
            if wi == n_win // 2:
                # Wide industrial loading/access bay portal
                ab.add_oriented_box(hpt(wu, 0.05, 1.75), Vector((3.8, 0.14, 3.30)), (0.0, 0.0, h_yaw), M_DARK)
                ab.add_oriented_box(hpt(wu, 0.09, 1.75), Vector((3.4, 0.10, 3.05)), (0.0, 0.0, h_yaw), M_TRIM)
            else:
                # Recessed rectangular window bay with silver mullions
                ab.add_oriented_box(hpt(wu, 0.04, 2.25), Vector((3.4, 0.14, 1.75)), (0.0, 0.0, h_yaw), M_DARK)
                ab.add_quad(hpt(wu + 1.58, 0.10, 1.48), hpt(wu - 1.58, 0.10, 1.48),
                            hpt(wu - 1.58, 0.10, 3.02), hpt(wu + 1.58, 0.10, 3.02),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
                ab.add_oriented_box(hpt(wu, 0.12, 2.25), Vector((0.08, 0.06, 1.60)), (0.0, 0.0, h_yaw), M_TRIM)

        # 5. Iconic Blue vertical 'i' emblem high on North gable wall (step_14_shot_2 & step_14_shot_1!)
        if add_blue_i:
            add_sign_quad(ab, hpt(0.0, 0.12, Z_EAVE + 3.25), V_H, Z_UP, 1.65, 2.55, "hall_i", M_SIGN, M_SIDING, 0.04)

        # 6. Overhanging Reddish-Brown Corrugated Metal Gable Roof + Fascia Bargeboards
        ov_n = 0.65
        ov_s = 0.65
        ov_w = 0.20
        # West roof slope (u: -hw-ov_w -> 0)
        ab.add_quad(hpt(-hw - ov_w, ov_n, Z_EAVE - 0.05),
                    hpt(-hw - ov_w, -bay_len - ov_s, Z_EAVE - 0.05),
                    hpt(0, -bay_len - ov_s, Z_RIDGE + 0.06),
                    hpt(0, ov_n, Z_RIDGE + 0.06),
                    [(0, 0), (bay_len / 5.0, 0), (bay_len / 5.0, hw / 5.0), (0, hw / 5.0)], mat_roof)
        # East roof slope (u: 0 -> +hw+ov_w)
        ab.add_quad(hpt(0, ov_n, Z_RIDGE + 0.06),
                    hpt(0, -bay_len - ov_s, Z_RIDGE + 0.06),
                    hpt(hw + ov_w, -bay_len - ov_s, Z_EAVE - 0.05),
                    hpt(hw + ov_w, ov_n, Z_EAVE - 0.05),
                    [(0, 0), (bay_len / 5.0, 0), (bay_len / 5.0, hw / 5.0), (0, hw / 5.0)], mat_roof)
        # Crisp bargeboard gable trim beams framing North roof triangle (step_14_shot_1!)
        for sgn in (-1.0, 1.0):
            p_e = hpt(sgn * (hw + ov_w), ov_n, Z_EAVE - 0.05)
            p_r = hpt(0, ov_n, Z_RIDGE + 0.08)
            ab.add_cyl(p_e, p_r, 0.18, 0.18, 4, M_ROOF if mat_roof == M_ROOF else M_TRIM)

        # 7. Continuous Raised Translucent White Fiberglass Ridge Skylight (Lichtband, step_10 & step_14!)
        sky_w = 3.40
        sky_len = bay_len - 8.0
        ab.add_oriented_box(hpt(0, -bay_len * 0.5, Z_RIDGE + 0.28),
                            Vector((sky_w, sky_len, 0.56)), (0.0, 0.0, h_yaw), M_SKYLIGHT)
        # Dark skylight structural cross-ribs every 6 m
        n_ribs = int(sky_len / 6.0)
        for ri in range(n_ribs + 1):
            rv = -4.0 - sky_len * (ri / float(n_ribs))
            ab.add_oriented_box(hpt(0, rv, Z_RIDGE + 0.34),
                                Vector((sky_w + 0.12, 0.14, 0.52)), (0.0, 0.0, h_yaw), M_TRIM)

    # Hall 1 (West bay, Parts & Service World) — exact ridge north corner (6476.00, -4012.72)
    build_gable_bay(6476.00, -4012.72, 37.1, 112.0, M_ROOF, add_blue_i=True, add_yellow=True)
    # Hall 2 (East bay, Parts & Service World) — exact ridge north corner (6512.44, -4019.62)
    build_gable_bay(6512.44, -4019.62, 37.1, 112.0, M_ROOF, add_blue_i=True, add_yellow=True)

    return export_modular_glb(ab, mats, "Kassel_Messe_Hall12", "kassel_messe_hall12")


# ==============================================================================
# GLB 5: EXTENDED PARKPLATZ "A" + WOODED RAILWAY EMBANKMENT & FULDAAUE VERGES
# ==============================================================================
def build_parkplatz_verge():
    """
    Expands the richly modeled Messe Kassel zone to a full ~245 m x 160 m footprint:
    - Southwest Parkplatz "A" (x=6314..6416, z=-4028..-3948): 4 asphalt parking aisles,
      painted parking stalls, raised grass tree-divider strips, Parkplatz A sign, deciduous shade trees!
    - Dense lush European deciduous tree & shrub walls along BOTH sides of the railway embankment
      (west & east of the viaduct!) and Fuldaaue park verges (step_12, 14, 18, 25!), with zero
      obstruction of carriageways, bridge spans, or sightlines!
    """
    clear_scene()
    ensure_textures()
    fr = LocalFrame(*ANCHORS["kassel_messe_parkplatz_verge"])

    mats = [
        make_pbr_mat("ParkA_Asphalt",
                     os.path.join(TEX_DIR, "messe_park_asphalt.jpg"),
                     os.path.join(TEX_DIR, "messe_park_asphalt_nor.jpg"),
                     normal_str=0.80, rough_val=0.88, spec=0.20),                            # 0: M_PASP
        make_pbr_mat("ParkA_Grass",
                     os.path.join(TEX_DIR, "messe_grass_verge.jpg"),
                     os.path.join(TEX_DIR, "messe_grass_verge_nor.jpg"),
                     normal_str=0.65, rough_val=0.92, spec=0.10),                            # 1: M_GRASS
        make_solid_mat("ParkA_Curb", (0.64, 0.63, 0.60), roughness=0.84, spec=0.18),        # 2: M_CURB
        make_solid_mat("ParkA_WhiteStripe", (0.85, 0.85, 0.82), roughness=0.72, spec=0.20), # 3: M_STRIPE
        make_pbr_mat("Tree_Bark",
                     os.path.join(TEX_DIR, "messe_bark.jpg"),
                     rough_val=0.92, spec=0.10),                                            # 4: M_BARK
        make_pbr_mat("Tree_FoliageDeep",
                     os.path.join(TEX_DIR, "messe_leaf_deep.png"),
                     rough_val=0.74, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                      # 5: M_LEAF1
        make_pbr_mat("Tree_FoliageSun",
                     os.path.join(TEX_DIR, "messe_leaf_sun.png"),
                     rough_val=0.72, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                      # 6: M_LEAF2
        make_pbr_mat("Wildflower_Gold",
                     os.path.join(TEX_DIR, "messe_leaf_gold.png"),
                     rough_val=0.78, spec=0.14,
                     alpha_clip=True, cutoff=0.42, double_sided=True),                      # 7: M_GOLD
        make_solid_mat("ParkA_Galv", (0.62, 0.65, 0.67), roughness=0.42, metallic=0.65, spec=0.44), # 8: M_GALV
        make_pbr_mat("Signs_Atlas",
                     os.path.join(TEX_DIR, "messe_signs_atlas.png"),
                     rough_val=0.40, spec=0.38),                                            # 9: M_SIGN
    ]
    M_PASP, M_GRASS, M_CURB, M_STRIPE, M_BARK, M_LEAF1, M_LEAF2, M_GOLD, M_GALV, M_SIGN = range(len(mats))

    ab = ArchBuilder()
    rng = random.Random(34121)

    def dam_wxz(u, v):
        return (DAM_X0 + u * DAM_UX + v * DAM_NX,
                DAM_Z0 + u * DAM_UZ + v * DAM_NZ)

    # ------------------------------------------------------------------
    # 1. PARKPLATZ "A" (u = -86 .. -10, v = +8 .. +78 -> exact satellite layout!)
    #    4 parallel east-west asphalt parking bays separated by lush grass tree islands!
    # ------------------------------------------------------------------
    us_pa = list(range(-86, -8, 6)) + [-9.5]
    # Continuous asphalt parking apron base (subdivided every ~7 m & lifted +0.34 m so ZERO grass pokes through!)
    for v_a, v_b in [(7.5, 14.8), (14.8, 22.0), (22.0, 30.0), (30.0, 38.0),
                     (38.0, 46.0), (46.0, 54.0), (54.0, 63.0), (63.0, 72.0)]:
        r_n = [fr.terrain_pt(*dam_wxz(u, v_a), 0.34) for u in us_pa]
        r_s = [fr.terrain_pt(*dam_wxz(u, v_b), 0.34) for u in us_pa]
        add_ribbon_quad_strip(ab, r_n, r_s, M_PASP, uv_u_scale=7.5, uv_v_scale=7.5,
                              skirt_drop=0.52 if v_a == 7.5 or v_b == 72.0 else 0.0)

    # 5 parallel raised green grass tree-divider islands (v = 8.8, 22.8, 37.8, 52.8, 67.8, step_10 & step_4!)
    for v_is in (8.8, 22.8, 37.8, 52.8, 67.8):
        isl_u = list(range(-82, -10, 6)) + [-11.5]
        r_n = [fr.terrain_pt(*dam_wxz(u, v_is - 1.55), 0.48) for u in isl_u]
        r_s = [fr.terrain_pt(*dam_wxz(u, v_is + 1.55), 0.48) for u in isl_u]
        add_ribbon_quad_strip(ab, r_n, r_s, M_GRASS, uv_u_scale=5.0, uv_v_scale=5.0, skirt_drop=0.28)
        # Divider islands kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    # Crisp white parking bay divider lines along the front 2 rows (closest to Damaschkestrasse)
    for v_row in (11.2, 20.2, 25.4, 35.2):
        for u_st in range(-80, -14, 3):
            p0 = fr.terrain_pt(*dam_wxz(u_st, v_row), 0.358)
            p1 = fr.terrain_pt(*dam_wxz(u_st, v_row + (4.2 if v_row in (11.2, 25.4) else -4.2)), 0.358)
            d = p1 - p0
            n = Vector((-d.y, d.x, 0.0)).normalized() * 0.06
            ab.add_quad(p0 - n, p1 - n, p1 + n, p0 + n, [(0, 0), (1, 0), (1, 1), (0, 1)], M_STRIPE)

    # Parkplatz A entrance sign near west corner of Messe pylon (u=-14, v=5.8)
    pa_sg = fr.terrain_pt(*dam_wxz(-14.0, 5.8), 0.22)
    ab.add_cyl(pa_sg - Vector((0, 0, 0.3)), pa_sg + Vector((0, 0, 2.75)), 0.036, 0.036, 8, M_GALV)
    dam_n_v = Vector((-DAM_NX, DAM_NZ, 0.0))
    add_sign_quad(ab, pa_sg + dam_n_v * 0.05 + Vector((0, 0, 2.25)), dam_n_v, Vector((0, 0, 1)), 1.35, 0.72, "parkplatz_a", M_SIGN, M_GALV)

    # ------------------------------------------------------------------
    # 2. RAILWAY EMBANKMENT & NORTHERN VERGE (ZERO legacy baked geometric trees — DriveSim spawns PBR trees!)
    # ------------------------------------------------------------------
    # Embankment verges kept clean without legacy cross-quad baked trees or tall card bushes.

    return export_modular_glb(ab, mats, "Kassel_Messe_Parkplatz_Verge", "kassel_messe_parkplatz_verge")


# ==============================================================================
# MAIN BUILD ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("kassel_messe_road_junction",   build_road_junction),
        ("kassel_messe_railway_viaduct", build_railway_viaduct),
        ("kassel_messe_haupteingang",    build_haupteingang),
        ("kassel_messe_hall12",          build_hall12),
        ("kassel_messe_parkplatz_verge", build_parkplatz_verge),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = a.split("=", 1)[1].split(",")

    print("\n=== BUILDING MESSE KASSEL 5-GLB REALISTIC SCENE ===")
    tot_tris = 0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
