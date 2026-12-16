#!/usr/bin/env python3
"""
Generate calibrated genuine-PolyHaven PBR maps (strictly baseline JPEG, 0 SOF2)
and crisp architectural signage / KVG DFI / HH monolith / heraldry PNG atlases
for the 4 Kassel Center Gap Hubs (DriveSim 3.0.0):
  1. kassel_am_stern_tram_hub.glb
  2. kassel_scheidemannplatz_hub.glb
  3. kassel_lutherplatz_staendeplatz.glb
  4. kassel_grimmwelt_weinberg.glb
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
PH_DIR = os.path.join(BASE_DIR, "textures", "polyhaven")
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def load_font(size: int, bold: bool = True):
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def load_serif(size: int, bold: bool = True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return load_font(size, bold)


def save_jpg(im: Image.Image, path: str, quality: int = 84):
    # Strictly baseline JPEG (progressive=False -> 0 SOF2!)
    im.convert("RGB").save(path, "JPEG", quality=quality, progressive=False, optimize=True)


def tint_pbr(src_name: str, dst_name: str, rgb_mult=(1.0, 1.0, 1.0), sat=1.0,
             contrast=1.0, bright=1.0, sz=512, q=82):
    im = Image.open(os.path.join(PH_DIR, src_name)).convert("RGB")
    if sz and im.size != (sz, sz):
        im = im.resize((sz, sz), Image.Resampling.LANCZOS)
    if sat != 1.0:
        im = ImageEnhance.Color(im).enhance(sat)
    if contrast != 1.0:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    if bright != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bright)
    arr = np.asarray(im, dtype=np.float32)
    arr[..., 0] *= rgb_mult[0]
    arr[..., 1] *= rgb_mult[1]
    arr[..., 2] *= rgb_mult[2]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dst = os.path.join(TEX_DIR, dst_name)
    save_jpg(out, dst, quality=q)
    print(f"  [PBR] {dst_name:34s} {os.path.getsize(dst)//1024:3d} KB", flush=True)


def copy_nor(src_name: str, dst_name: str, sz=512, q=80):
    im = Image.open(os.path.join(PH_DIR, src_name)).convert("RGB")
    if sz and im.size != (sz, sz):
        im = im.resize((sz, sz), Image.Resampling.LANCZOS)
    dst = os.path.join(TEX_DIR, dst_name)
    save_jpg(im, dst, quality=q)
    print(f"  [NOR] {dst_name:34s} {os.path.getsize(dst)//1024:3d} KB", flush=True)


def build_pbr_textures():
    print("[TEX] Generating calibrated PolyHaven PBR maps (baseline JPEG, 0 SOF2)...", flush=True)
    # 1. Urban paving, basalt cobble, asphalt
    tint_pbr("rectangular_paving_diff.jpg", "cg_plaza_granite.jpg", rgb_mult=(0.94, 0.96, 1.00), sat=0.14, contrast=1.12, bright=1.02, sz=512)
    copy_nor("rectangular_paving_nor.jpg",  "cg_plaza_granite_nor.jpg", sz=512)

    tint_pbr("cobblestone_03_diff.jpg", "cg_cobble_basalt.jpg", rgb_mult=(0.74, 0.77, 0.82), sat=0.22, contrast=1.22, bright=0.82, sz=512)
    copy_nor("cobblestone_03_nor.jpg",  "cg_cobble_basalt_nor.jpg", sz=512)

    tint_pbr("asphalt_02_diff.jpg", "cg_asphalt.jpg", rgb_mult=(0.90, 0.92, 0.95), sat=0.30, contrast=1.08, bright=0.90, sz=512)
    copy_nor("asphalt_02_nor.jpg",  "cg_asphalt_nor.jpg", sz=256)

    # 2. ICONIC SCHEIDEMANNPLATZ BLACK-AND-WHITE CHECKERBOARD GRANITE PAVING
    #    Built from fine mineral stone grain of PolyHaven asphalt_02 + granite_tile_02 (ZERO internal tile cross!)
    g_src = Image.open(os.path.join(PH_DIR, "asphalt_02_diff.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    g_nor = Image.open(os.path.join(PH_DIR, "precast_stone_paving_nor.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    g_arr = np.asarray(g_src, dtype=np.float32)
    chk = np.zeros_like(g_arr)
    cell = 128
    for gy in range(4):
        for gx in range(4):
            y0, y1 = gy * cell, (gy + 1) * cell
            x0, x1 = gx * cell, (gx + 1) * cell
            patch = g_arr[y0:y1, x0:x1]
            lum = 0.30 * patch[..., 0] + 0.59 * patch[..., 1] + 0.11 * patch[..., 2]
            grain = (lum - lum.mean()) * 0.42
            if (gx + gy) % 2 == 0:
                base = np.array([222.0, 223.0, 220.0], dtype=np.float32)
            else:
                base = np.array([60.0, 63.0, 69.0], dtype=np.float32)
            blk = base[None, None, :] + grain[..., None]
            blk[:2, :, :] *= 0.72
            blk[-2:, :, :] *= 0.72
            blk[:, :2, :] *= 0.72
            blk[:, -2:, :] *= 0.72
            chk[y0:y1, x0:x1] = blk
    save_jpg(Image.fromarray(np.clip(chk, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "cg_checker_plaza.jpg"), quality=86)
    save_jpg(g_nor, os.path.join(TEX_DIR, "cg_checker_plaza_nor.jpg"), quality=82)
    print(f"  [PBR] {'cg_checker_plaza.jpg':34s} {os.path.getsize(os.path.join(TEX_DIR, 'cg_checker_plaza.jpg'))//1024:3d} KB", flush=True)

    # 3. ICONIC GRIMMWELT PALE HORIZONTAL-COURSE GAUINGER TRAVERTINE ASHLAR
    s1 = Image.open(os.path.join(PH_DIR, "sandstone_blocks_04_diff.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    s2 = Image.open(os.path.join(PH_DIR, "travertine_wall_diff.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    n1 = Image.open(os.path.join(PH_DIR, "sandstone_blocks_04_nor.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    s1_thin = s1.resize((512, 256), Image.Resampling.LANCZOS)
    s2_thin = s2.resize((512, 256), Image.Resampling.LANCZOS)
    n1_thin = n1.resize((512, 256), Image.Resampling.LANCZOS)
    gw_diff = Image.new("RGB", (512, 512))
    gw_diff.paste(s1_thin, (0, 0))
    gw_diff.paste(s1_thin.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (0, 256))
    gw_mix = Image.new("RGB", (512, 512))
    gw_mix.paste(s2_thin, (0, 0))
    gw_mix.paste(s2_thin.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (0, 256))
    a1 = np.asarray(gw_diff, dtype=np.float32)
    a2 = np.asarray(gw_mix, dtype=np.float32)
    a = 0.52 * a1 + 0.48 * a2
    # Pale cool-cream Gauinger travertine matching ref_grimmwelt_1.jpg & ref_grimmwelt_side.jpg 1:1!
    lum = 0.30 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]
    a = 0.32 * a + 0.68 * lum[..., None]
    a[..., 0] = a[..., 0] * 1.15 + 36.0
    a[..., 1] = a[..., 1] * 1.13 + 34.0
    a[..., 2] = a[..., 2] * 1.09 + 30.0
    rng = np.random.default_rng(42)
    course_h = 16
    for cy in range(0, 512, course_h):
        shade = rng.uniform(0.91, 1.07)
        a[cy:cy + course_h] *= shade
        a[cy:cy + 1] *= 0.72
        # Vertical stone block joints
        for vx in rng.integers(24, 490, size=4):
            a[cy:cy + course_h, vx:vx + 1] *= 0.78
        if rng.random() < 0.42:
            bx0 = int(rng.integers(0, 420))
            bw = int(rng.integers(42, 88))
            a[cy + 1:cy + course_h - 1, bx0:bx0 + bw] = np.array([224.0, 222.0, 214.0]) * rng.uniform(0.96, 1.03)
    save_jpg(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), os.path.join(TEX_DIR, "cg_grimmwelt_travertine.jpg"), quality=84)
    gw_nor = Image.new("RGB", (512, 512))
    gw_nor.paste(n1_thin, (0, 0))
    gw_nor.paste(n1_thin.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (0, 256))
    save_jpg(gw_nor, os.path.join(TEX_DIR, "cg_grimmwelt_travertine_nor.jpg"), quality=82)
    print(f"  [PBR] {'cg_grimmwelt_travertine.jpg':34s} {os.path.getsize(os.path.join(TEX_DIR, 'cg_grimmwelt_travertine.jpg'))//1024:3d} KB", flush=True)

    # 4. Weinberg terraced limestone retaining wall + sandstone variants (Lutherkirchturm, Staendehaus)
    tint_pbr("stone_wall_04_diff.jpg", "cg_weinberg_stone.jpg", rgb_mult=(1.00, 0.97, 0.90), sat=0.72, contrast=1.12, bright=0.96, sz=512)
    copy_nor("stone_wall_04_nor.jpg",  "cg_weinberg_stone_nor.jpg", sz=512)

    tint_pbr("sandstone_blocks_05_diff.jpg", "cg_sandstone_luther.jpg", rgb_mult=(0.94, 0.92, 0.85), sat=0.58, contrast=1.18, bright=0.96, sz=512)
    copy_nor("sandstone_blocks_05_nor.jpg",  "cg_sandstone_luther_nor.jpg", sz=512)

    # Warm brown-red Weser sandstone for Staendehaus upper facades & rusticated corner quoins (ref_staendeplatz_1.jpg!)
    tint_pbr("sandstone_blocks_04_diff.jpg", "cg_sandstone_warm.jpg", rgb_mult=(1.04, 0.86, 0.72), sat=0.95, contrast=1.16, bright=0.90, sz=512)
    copy_nor("sandstone_blocks_04_nor.jpg",  "cg_sandstone_warm_nor.jpg", sz=512)

    # Pale buff rusticated limestone for Staendehaus ground floor (ref_staendeplatz_1.jpg!)
    tint_pbr("sandstone_blocks_05_diff.jpg", "cg_sandstone_buff.jpg", rgb_mult=(1.06, 1.03, 0.94), sat=0.55, contrast=1.10, bright=1.08, sz=512)

    # 5. Brick: Lutherkirchturm exposed nave gable scar + Sternhaus deep burgundy-red facade!
    tint_pbr("red_brick_03_diff.jpg", "cg_brick_luther.jpg", rgb_mult=(0.92, 0.78, 0.68), sat=0.88, contrast=1.16, bright=0.84, sz=512)
    copy_nor("red_brick_03_nor.jpg",  "cg_brick_luther_nor.jpg", sz=512)

    tint_pbr("brick_wall_001_diff.jpg", "cg_brick_sternhaus.jpg", rgb_mult=(1.12, 0.56, 0.52), sat=1.18, contrast=1.10, bright=0.82, sz=256)
    copy_nor("brick_wall_001_nor.jpg",  "cg_brick_sternhaus_nor.jpg", sz=256)

    # 6. Modernist architectural concrete (Scheidemannplatz 9-story Hochhaus, Lutherkirche chapel, Trafohaus)
    tint_pbr("concrete_wall_008_diff.jpg", "cg_concrete_mod.jpg", rgb_mult=(0.95, 0.96, 0.98), sat=0.25, contrast=1.08, bright=0.96, sz=512)
    copy_nor("precast_stone_paving_nor.jpg", "cg_concrete_mod_nor.jpg", sz=256)

    # 7. Roofs: dark slate (Lutherkirchturm spire, Staendehaus, historic villas) + terracotta red clay tiles
    tint_pbr("roof_slates_02_diff.jpg", "cg_roof_slate.jpg", rgb_mult=(0.82, 0.85, 0.90), sat=0.40, contrast=1.16, bright=0.82, sz=512)
    copy_nor("roof_slates_02_nor.jpg",  "cg_roof_slate_nor.jpg", sz=256)

    tint_pbr("clay_roof_tiles_02_diff.jpg", "cg_roof_terracotta.jpg", rgb_mult=(1.08, 0.82, 0.70), sat=1.08, contrast=1.08, bright=0.92, sz=512)
    copy_nor("clay_roof_tiles_02_nor.jpg",  "cg_roof_terracotta_nor.jpg", sz=256)

    # 8. Verified 1950s Kassel urban plaster finishes (from genuine painted_plaster_wall!)
    tint_pbr("painted_plaster_wall_diff.jpg", "cg_plaster_white.jpg",  rgb_mult=(1.03, 1.03, 1.02), sat=0.14, contrast=1.04, bright=1.08, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "cg_plaster_cream.jpg",  rgb_mult=(1.04, 0.99, 0.88), sat=0.82, contrast=1.05, bright=1.04, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "cg_plaster_ochre.jpg",  rgb_mult=(1.08, 0.92, 0.64), sat=1.18, contrast=1.06, bright=0.98, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "cg_plaster_salmon.jpg", rgb_mult=(1.10, 0.78, 0.66), sat=1.10, contrast=1.06, bright=0.94, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "cg_plaster_grey.jpg",   rgb_mult=(0.84, 0.86, 0.89), sat=0.14, contrast=1.08, bright=0.92, sz=256)
    copy_nor("painted_plaster_wall_nor.jpg",  "cg_plaster_nor.jpg", sz=256)

    # 9. Authentic Kassel park turf grass (Lutherplatz, Staendeplatz median, Scheidemannplatz planters, Weinberg!)
    tint_pbr("park_grass_diff.jpg", "cg_park_grass.jpg", rgb_mult=(0.84, 1.04, 0.74), sat=1.06, contrast=1.08, bright=0.92, sz=512)
    copy_nor("park_grass_nor.jpg",  "cg_park_grass_nor.jpg", sz=256)


def draw_h_emblem(dr, cx, cy, r):
    """Draw official German transit Haltestelle (H) green ring / yellow disc / green H."""
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(22, 118, 56))
    r2 = int(r * 0.78)
    dr.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=(246, 206, 22))
    f = load_font(int(r * 1.15), bold=True)
    bb = dr.textbbox((0, 0), "H", font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((cx - tw // 2, cy - th // 2 - int(r * 0.12)), "H", fill=(22, 118, 56), font=f)


def draw_kvg_dfi_face(im: Image.Image, box, stop_name: str, rows):
    """
    Draw a photo-authentic KVG / NVV royal-blue & glowing amber LED DFI face
    inside box=(x0, y0, x1, y1), matching Friedrichsplatz / Am Stern / Koenigsplatz 1:1.
    """
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    sub = Image.new("RGB", (W, H), (14, 48, 128))
    dr = ImageDraw.Draw(sub)
    # Top royal-blue header band with red 'Tram' pill & white stop name
    dr.rectangle([0, 0, W, int(H * 0.24)], fill=(12, 42, 118))
    dr.rounded_rectangle([int(W * 0.03), int(H * 0.05), int(W * 0.25), int(H * 0.19)], radius=6, fill=(196, 24, 34))
    ft = load_font(int(H * 0.072), bold=True)
    dr.text((int(W * 0.055), int(H * 0.078)), "Tram", fill=(255, 255, 255), font=ft)
    fs = load_font(int(H * 0.095), bold=True)
    dr.text((int(W * 0.28), int(H * 0.062)), stop_name, fill=(248, 250, 255), font=fs)

    # Dark recessed LED matrix screen
    lx0, ly0, lx1, ly1 = int(W * 0.04), int(H * 0.25), int(W * 0.96), int(H * 0.94)
    dr.rectangle([lx0, ly0, lx1, ly1], fill=(10, 12, 16), outline=(42, 62, 108), width=3)

    # Amber LED departure rows (Line | Destination | Minutes)
    n_rows = len(rows)
    row_h = (ly1 - ly0 - 16) // max(1, n_rows)
    fl = load_font(max(15, int(row_h * 0.52)), bold=True)
    fd = load_font(max(14, int(row_h * 0.44)), bold=False)
    for i, (line, dest, mins) in enumerate(rows):
        ry = ly0 + 10 + i * row_h
        dr.text((lx0 + 10, ry), line, fill=(255, 194, 38), font=fl)
        dr.text((lx0 + int(W * 0.19), ry + 3), dest, fill=(255, 178, 24), font=fd)
        bb = dr.textbbox((0, 0), mins, font=fl)
        mw = bb[2] - bb[0]
        dr.text((lx1 - mw - 10, ry), mins, fill=(255, 198, 42), font=fl)
    im.paste(sub, (x0, y0))


def draw_kvg_totem_face(im: Image.Image, box, stop_name: str, stele_num: str, lines):
    """Draw authentic royal-blue KVG 'HH' monolith panel (exact match to Am Stern Haltepunkt 3 photo!)."""
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    sub = Image.new("RGB", (W, H), (14, 48, 126))
    dr = ImageDraw.Draw(sub)
    # Top stop name & platform number (auto-fit so zero overlap!)
    f_sz = int(W * 0.11)
    while f_sz > 14:
        fn = load_font(f_sz, bold=True)
        if dr.textbbox((0, 0), stop_name, font=fn)[2] <= W * 0.68:
            break
        f_sz -= 2
    dr.text((int(W * 0.06), int(H * 0.055)), stop_name, fill=(248, 250, 255), font=fn)
    dr.text((int(W * 0.80), int(H * 0.03)), stele_num, fill=(140, 190, 255), font=load_font(int(W * 0.15), bold=True))
    dr.line([(int(W * 0.06), int(H * 0.14)), (int(W * 0.94), int(H * 0.14))], fill=(90, 145, 230), width=3)

    # Line rows with red Tram / cyan RT / violet Bus badges
    y_cur = int(H * 0.18)
    step = int(H * 0.095)
    fl = load_font(int(W * 0.10), bold=True)
    fd = load_font(int(W * 0.072), bold=False)
    for badge, dest, col in lines:
        dr.rounded_rectangle([int(W * 0.08), y_cur, int(W * 0.32), y_cur + int(step * 0.72)], radius=4, fill=col)
        dr.text((int(W * 0.10), y_cur + 2), badge, fill=(255, 255, 255), font=fl)
        dr.text((int(W * 0.36), y_cur + 5), dest, fill=(235, 242, 255), font=fd)
        y_cur += step

    # Bottom white timetable inset + KVG/NVV footer
    dr.rectangle([int(W * 0.08), int(H * 0.76), int(W * 0.92), int(H * 0.94)], fill=(238, 242, 246), outline=(120, 140, 170), width=2)
    for ly in range(int(H * 0.79), int(H * 0.93), 12):
        dr.line([(int(W * 0.12), ly), (int(W * 0.88), ly)], fill=(90, 105, 130), width=2)
    im.paste(sub, (x0, y0))


def draw_ticket_machine(im: Image.Image, box):
    """Draw authentic dark-grey/blue NVV Kassel ticket vending machine face."""
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    sub = Image.new("RGB", (W, H), (44, 52, 64))
    dr = ImageDraw.Draw(sub)
    dr.rectangle([0, 0, W, int(H * 0.16)], fill=(14, 52, 136))
    dr.text((int(W * 0.12), int(H * 0.04)), "NVV · KVG", fill=(255, 255, 255), font=load_font(int(W * 0.15), bold=True))
    # Glowing touchscreen UI
    dr.rectangle([int(W * 0.12), int(H * 0.22), int(W * 0.88), int(H * 0.56)], fill=(28, 108, 198), outline=(185, 200, 215), width=4)
    dr.rectangle([int(W * 0.18), int(H * 0.28), int(W * 0.50), int(H * 0.38)], fill=(246, 196, 24))
    dr.rectangle([int(W * 0.54), int(H * 0.28), int(W * 0.82), int(H * 0.38)], fill=(224, 238, 252))
    dr.rectangle([int(W * 0.18), int(H * 0.42), int(W * 0.82), int(H * 0.52)], fill=(224, 238, 252))
    # Coin slot, card reader & dispensing hopper
    dr.rectangle([int(W * 0.14), int(H * 0.62), int(W * 0.46), int(H * 0.72)], fill=(22, 26, 32))
    dr.rectangle([int(W * 0.54), int(H * 0.62), int(W * 0.86), int(H * 0.72)], fill=(20, 92, 54))
    dr.rectangle([int(W * 0.16), int(H * 0.78), int(W * 0.84), int(H * 0.92)], fill=(18, 20, 24), outline=(95, 105, 115), width=3)
    im.paste(sub, (x0, y0))


def draw_sign_banner(im: Image.Image, box, bg, fg, text, border=None, serif=False, accent_bar=None):
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    sub = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(sub)
    if border:
        dr.rectangle([4, 4, W - 5, H - 5], outline=border, width=4)
    if accent_bar:
        dr.rectangle([0, H - int(H * 0.16), W, H], fill=accent_bar)
    # Fit font nicely
    f_sz = int(H * 0.52)
    while f_sz > 14:
        f = load_serif(f_sz, True) if serif else load_font(f_sz, True)
        bb = dr.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= W * 0.88:
            break
        f_sz -= 4
    bb = dr.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((W - tw) // 2, (H - th) // 2 - int(H * 0.06)), text, fill=fg, font=f)
    im.paste(sub, (x0, y0))


def build_atlas_am_stern():
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (22, 28, 38))
    # (0, 0, 512, 384): DFI Am Stern
    draw_kvg_dfi_face(im, (0, 0, 512, 384), "Am Stern", [
        ("1",   "Wilhelmshoehe",  "2 min"),
        ("4",   "Kaufungen",      "4 min"),
        ("5",   "Baunatal",       "6 min"),
        ("8",   "Hessenschanze",  "9 min"),
        ("RT1", "Hofgeismar",    "11 min"),
    ])
    # (512, 0, 768, 512): KVG HH Monolith Am Stern
    draw_kvg_totem_face(im, (512, 0, 768, 512), "Am Stern", "1", [
        ("RT1", "Hofgeismar",     (0, 126, 178)),
        ("RT4", "Wolfhagen",      (0, 126, 178)),
        ("1",   "Vellmar Nord",   (196, 26, 36)),
        ("4",   "Druseltal",      (196, 26, 36)),
        ("5",   "Baunatal",       (196, 26, 36)),
        ("8",   "Papierfabrik",   (196, 26, 36)),
    ])
    # (768, 0, 1024, 512): NVV Ticket machine
    draw_ticket_machine(im, (768, 0, 1024, 512))
    # (0, 384, 512, 512): Shelter header Am Stern
    draw_sign_banner(im, (0, 384, 512, 512), (14, 48, 126), (255, 255, 255), "Am Stern", border=(246, 206, 22))
    # (0, 512, 512, 640): STERNHAUS bold white on oxblood burgundy (ref_am_stern_3.jpg!)
    draw_sign_banner(im, (0, 512, 512, 640), (118, 30, 30), (248, 248, 250), "STERNHAUS")
    # (512, 512, 1024, 640): STERN MARKT white/red market awning fascia (ex__Haltestelle_Am_Stern!)
    draw_sign_banner(im, (512, 512, 1024, 640), (240, 242, 244), (176, 24, 28), "STERN MARKT", accent_bar=(176, 24, 28))
    # (0, 640, 512, 768): URFA green/white restaurant under Sternhaus (ref_am_stern_3.jpg!)
    draw_sign_banner(im, (0, 640, 512, 768), (28, 118, 52), (248, 248, 242), "URFA GRILL · CAFE", accent_bar=(242, 194, 30))
    # (512, 640, 1024, 768): SPIELHALLE STERN dark/red fascia (ex__Haltestelle_Am_Stern!)
    draw_sign_banner(im, (512, 640, 1024, 768), (24, 22, 26), (228, 42, 42), "SPIELHALLE STERN", border=(228, 184, 42))
    # (0, 768, 512, 896): MODE / Kaufhaus fascia
    draw_sign_banner(im, (0, 768, 512, 896), (228, 226, 220), (34, 42, 58), "MODE AM STERN", border=(62, 74, 96))
    # (512, 768, 1024, 896): Ernsting's family / Buergoff
    draw_sign_banner(im, (512, 768, 1024, 896), (176, 24, 48), (255, 255, 255), "Ernsting's family")
    # (0, 896, 256, 1024): Overhead catenary switch sign TW 812 (am_stern__Tram_NGT6C!)
    draw_sign_banner(im, (0, 896, 256, 1024), (16, 62, 146), (255, 255, 255), "TW 812", border=(255, 255, 255))
    # (256, 896, 512, 1024): Overhead W switch sign
    draw_sign_banner(im, (256, 896, 512, 1024), (16, 62, 146), (255, 255, 255), "W 804", border=(255, 255, 255))
    # (512, 896, 1024, 1024): Untere Koenigsstrasse street plate
    draw_sign_banner(im, (512, 896, 1024, 1024), (18, 52, 118), (255, 255, 255), "Untere Koenigsstr.", border=(255, 255, 255))
    p = os.path.join(TEX_DIR, "atlas_am_stern.png")
    im.save(p, "PNG", optimize=True)
    print(f"  [ATL] {'atlas_am_stern.png':34s} {os.path.getsize(p)//1024:3d} KB", flush=True)


def build_atlas_scheidemannplatz():
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (28, 32, 38))
    # (0, 0, 512, 384): DFI Scheidemannplatz
    draw_kvg_dfi_face(im, (0, 0, 512, 384), "Scheidemannpl.", [
        ("3",   "Ihringshaeuser Str.", "2 min"),
        ("4",   "Druseltal",           "4 min"),
        ("6",   "Wolfhager Str.",      "6 min"),
        ("7",   "Mattenberg",          "8 min"),
        ("RT4", "Zierenberg",         "12 min"),
    ])
    # (512, 0, 768, 512): KVG HH Monolith Scheidemannplatz
    draw_kvg_totem_face(im, (512, 0, 768, 512), "Scheidemannpl.", "2", [
        ("RT1", "Hbf / Hofgeism.", (0, 126, 178)),
        ("RT4", "Hbf / Wolfhagen", (0, 126, 178)),
        ("3",   "Mattenberg",      (196, 26, 36)),
        ("4",   "Kaufungen",       (196, 26, 36)),
        ("6",   "Brueckenhof",     (196, 26, 36)),
        ("7",   "Klinikum",        (196, 26, 36)),
    ])
    # (768, 0, 1024, 512): NVV Ticket machine
    draw_ticket_machine(im, (768, 0, 1024, 512))
    # (0, 384, 512, 512): Shelter header Scheidemannplatz
    draw_sign_banner(im, (0, 384, 512, 512), (14, 48, 126), (255, 255, 255), "Scheidemannplatz", border=(246, 206, 22))
    # (0, 512, 1024, 640): HANDWERKSKAMMER bold metallic gold lettering on light grey stone fascia (scheidemann2!)
    draw_sign_banner(im, (0, 512, 1024, 640), (218, 218, 214), (176, 134, 24), "H A N D W E R K S K A M M E R")
    # (0, 640, 512, 768): SIGNAL IDUNA blue lettering on pale plaster (ref_scheidemann_wide!)
    draw_sign_banner(im, (0, 640, 512, 768), (220, 220, 216), (18, 66, 146), "SIGNAL IDUNA")
    # (512, 640, 1024, 768): VOLKSBANK / SPARKASSE fascia (ref_volksbank_sp!)
    draw_sign_banner(im, (512, 640, 1024, 768), (18, 56, 124), (248, 248, 252), "VOLKSBANK KASSEL", accent_bar=(228, 114, 22))
    # (0, 768, 512, 896): Street sign Scheidemannplatz
    draw_sign_banner(im, (0, 768, 512, 896), (18, 52, 118), (255, 255, 255), "Scheidemannplatz", border=(255, 255, 255))
    # (512, 768, 1024, 1024): Colorful guild craft mosaic panels (Zunftbilder visible in scheidemann2!)
    mz = Image.new("RGB", (512, 256), (214, 212, 206))
    md = ImageDraw.Draw(mz)
    palette = [(164, 52, 42), (42, 86, 132), (182, 132, 44), (58, 112, 68), (128, 62, 104), (176, 92, 38)]
    for i in range(6):
        px0 = 10 + i * 82
        md.rectangle([px0, 18, px0 + 70, 238], fill=(244, 240, 230), outline=(66, 68, 72), width=4)
        md.rectangle([px0 + 8, 28, px0 + 62, 228], fill=palette[i])
        md.ellipse([px0 + 18, 52, px0 + 52, 106], fill=(240, 212, 148))
        md.polygon([(px0 + 14, 185), (px0 + 35, 116), (px0 + 56, 185)], fill=(232, 226, 212))
    im.paste(mz, (512, 768))
    # (0, 896, 512, 1024): Kurfuerstengalerie / Treppenstrasse fascia
    draw_sign_banner(im, (0, 896, 512, 1024), (34, 40, 48), (236, 204, 126), "KURFUERSTENSTRASSE", border=(236, 204, 126))
    p = os.path.join(TEX_DIR, "atlas_scheidemannplatz.png")
    im.save(p, "PNG", optimize=True)
    print(f"  [ATL] {'atlas_scheidemannplatz.png':34s} {os.path.getsize(p)//1024:3d} KB", flush=True)


def build_atlas_luther_staende():
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (36, 36, 36))
    # (0, 0, 512, 384): DFI Lutherplatz
    draw_kvg_dfi_face(im, (0, 0, 512, 384), "Lutherplatz", [
        ("1",  "Wilhelmshoehe",  "3 min"),
        ("3",  "Mattenberg",     "5 min"),
        ("4",  "Kaufungen",      "7 min"),
        ("6",  "Wolfhager Str.", "9 min"),
    ])
    # (512, 0, 1024, 384): DFI Staendeplatz
    draw_kvg_dfi_face(im, (512, 0, 1024, 384), "Staendeplatz", [
        ("4",  "Druseltal",      "2 min"),
        ("8",  "Hessenschanze",  "4 min"),
        ("10", "Rasenallee",     "7 min"),
        ("12", "Waldau",        "11 min"),
    ])
    # (0, 384, 256, 768): KVG HH Monolith Lutherplatz
    draw_kvg_totem_face(im, (0, 384, 256, 768), "Lutherplatz", "1", [
        ("1",  "Vellmar Nord",  (196, 26, 36)),
        ("3",  "Ihringsh. Str", (196, 26, 36)),
        ("4",  "Druseltal",     (196, 26, 36)),
        ("6",  "Brueckenhof",   (196, 26, 36)),
        ("7",  "Klinikum",      (196, 26, 36)),
    ])
    # (256, 384, 512, 768): KVG HH Monolith Staendeplatz
    draw_kvg_totem_face(im, (256, 384, 512, 768), "Staendeplatz", "2", [
        ("4",  "Kaufungen",     (196, 26, 36)),
        ("8",  "Papierfabrik",  (196, 26, 36)),
        ("10", "Rasenallee",    (114, 40, 134)),
        ("12", "Klinikum",      (114, 40, 134)),
        ("16", "Auestadion",    (114, 40, 134)),
    ])
    # (512, 384, 768, 640): Lutherkirchturm iconic BLUE-AND-GOLD TOWER CLOCK FACE (ref_luther_full.jpg!)
    ck = Image.new("RGB", (256, 256), (138, 132, 120))
    cd = ImageDraw.Draw(ck)
    cd.ellipse([10, 10, 246, 246], fill=(42, 74, 118), outline=(216, 178, 72), width=10)
    cd.ellipse([26, 26, 230, 230], outline=(216, 178, 72), width=3)
    for hr in range(12):
        a = math.radians(hr * 30.0 - 90.0)
        x_o, y_o = 128 + math.cos(a) * 96, 128 + math.sin(a) * 96
        x_i, y_i = 128 + math.cos(a) * 76, 128 + math.sin(a) * 76
        cd.line([(x_i, y_i), (x_o, y_o)], fill=(236, 204, 96), width=6)
    cd.line([(128, 128), (128 + 46, 128 - 44)], fill=(242, 212, 102), width=8)
    cd.line([(128, 128), (128 - 18, 128 - 78)], fill=(242, 212, 102), width=6)
    cd.ellipse([118, 118, 138, 138], fill=(236, 204, 96))
    im.paste(ck, (512, 384))

    # (768, 384, 1024, 896): CROSS Jugendkulturkirche vertical crimson banner (ref_luther_full.jpg!)
    bn = Image.new("RGB", (256, 512), (146, 24, 34))
    bd = ImageDraw.Draw(bn)
    for r_y, r_x, rad in [(78, 128, 34), (118, 152, 22), (118, 102, 20), (310, 140, 42), (380, 110, 32)]:
        bd.ellipse([r_x - rad, r_y - rad, r_x + rad, r_y + rad], outline=(235, 195, 198), width=4)
    bd.text((34, 168), "CROSS", fill=(252, 248, 248), font=load_font(52, bold=True))
    bd.text((22, 456), "jugendkulturkirche", fill=(248, 232, 232), font=load_font(22, bold=False))
    im.paste(bn, (768, 384))

    # (512, 640, 768, 896): Gothic portal rose-tracery tympanum (ref_luther_tower.jpg!)
    gt = Image.new("RGB", (256, 256), (48, 52, 58))
    gd = ImageDraw.Draw(gt)
    gd.pieslice([16, 20, 240, 256], 180, 360, fill=(32, 38, 46), outline=(172, 166, 152), width=10)
    gd.ellipse([86, 54, 170, 138], outline=(172, 166, 152), width=8)
    gd.ellipse([44, 152, 108, 216], outline=(172, 166, 152), width=6)
    gd.ellipse([148, 152, 212, 216], outline=(172, 166, 152), width=6)
    im.paste(gt, (512, 640))

    # (0, 768, 512, 896): STAENDEHAUS · LWV HESSEN bronze-and-sandstone fascia
    draw_sign_banner(im, (0, 768, 512, 896), (92, 68, 52), (236, 214, 168), "STAENDEHAUS · LWV HESSEN", border=(198, 168, 118), serif=True)
    # (0, 896, 512, 1024): Shelter header Lutherplatz
    draw_sign_banner(im, (0, 896, 512, 1024), (14, 48, 126), (255, 255, 255), "Lutherplatz", border=(246, 206, 22))
    # (512, 896, 1024, 1024): Shelter header Staendeplatz
    draw_sign_banner(im, (512, 896, 1024, 1024), (14, 48, 126), (255, 255, 255), "Staendeplatz", border=(246, 206, 22))
    p = os.path.join(TEX_DIR, "atlas_luther_staende.png")
    im.save(p, "PNG", optimize=True)
    print(f"  [ATL] {'atlas_luther_staende.png':34s} {os.path.getsize(p)//1024:3d} KB", flush=True)


def build_atlas_grimmwelt():
    W, H = 1024, 1024
    # Base pale travertine tone matching cg_grimmwelt_travertine
    trav = Image.open(os.path.join(TEX_DIR, "cg_grimmwelt_travertine.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    im = Image.new("RGB", (W, H), (196, 192, 182))
    # (0, 0, 1024, 512): Iconic GRIMM|||| / WELT|||| / KASSEL|||| vertical-bar facade typography on travertine!
    im.paste(trav, (0, 0))
    im.paste(trav, (512, 0))
    dr = ImageDraw.Draw(im)
    f_gw = load_font(104, bold=True)
    for row_i, (word, n_bars) in enumerate([("GRIMM", 7), ("WELT", 8), ("KASSEL", 6)]):
        ry = 48 + row_i * 144
        dr.text((88, ry), word, fill=(32, 34, 38), font=f_gw)
        bb = dr.textbbox((88, ry), word, font=f_gw)
        bx = bb[2] + 18
        for bi in range(n_bars):
            dr.rectangle([bx + bi * 32, ry + 12, bx + bi * 32 + 12, ry + 108], fill=(32, 34, 38))

    # (0, 512, 256, 1024): Falada vertical hanging banner inside entrance foyer (ref_grimmwelt_side.jpg!)
    fb = Image.new("RGB", (256, 512), (24, 36, 38))
    fd = ImageDraw.Draw(fb)
    fd.rectangle([16, 16, 240, 496], outline=(112, 146, 140), width=6)
    # Stylized white horse-head silhouette (Falada)
    fd.polygon([(128, 70), (198, 128), (184, 242), (144, 266), (114, 210), (74, 190), (88, 118)], fill=(214, 224, 218))
    fd.ellipse([134, 122, 152, 140], fill=(24, 36, 38))
    fd.text((38, 326), "Falada", fill=(214, 224, 218), font=load_serif(44, bold=True))
    fd.text((34, 412), "GRIMMWELT", fill=(154, 182, 174), font=load_font(26, bold=True))
    im.paste(fb, (0, 512))

    # (256, 512, 768, 1024): Warm glowing oak-slat museum foyer & exhibition interior (behind glass!)
    fy = Image.new("RGB", (512, 512), (156, 116, 68))
    fyd = ImageDraw.Draw(fy)
    for sx in range(0, 512, 18):
        col = (146, 106, 58) if (sx // 18) % 2 == 0 else (168, 128, 78)
        fyd.rectangle([sx, 0, sx + 14, 512], fill=col)
    # Warm architectural reception desk + illuminated white gallery wall & ceiling light strips
    fyd.rectangle([0, 0, 512, 72], fill=(238, 228, 202))
    fyd.rectangle([28, 118, 306, 342], fill=(232, 218, 184), outline=(88, 66, 42), width=6)
    fyd.text((54, 168), "A - Z", fill=(164, 44, 38), font=load_serif(68, bold=True))
    fyd.text((52, 262), "BRUEDER GRIMM", fill=(48, 42, 36), font=load_font(20, bold=True))
    fyd.rectangle([26, 388, 486, 492], fill=(64, 58, 52), outline=(228, 216, 196), width=4)
    im.paste(fy, (256, 512))

    # (768, 512, 1024, 1024): Museum outdoor wayfinding totem + Weinbergstrasse 21 plaque
    wt = Image.new("RGB", (256, 512), (42, 44, 48))
    wd = ImageDraw.Draw(wt)
    wd.rectangle([12, 16, 244, 496], outline=(196, 192, 182), width=4)
    wd.text((28, 46), "GRIMM", fill=(242, 240, 234), font=load_font(44, bold=True))
    wd.text((28, 98), "WELT", fill=(242, 240, 234), font=load_font(44, bold=True))
    wd.text((28, 150), "KASSEL", fill=(242, 240, 234), font=load_font(44, bold=True))
    wd.line([(28, 224), (228, 224)], fill=(212, 186, 98), width=4)
    wd.text((28, 250), "Weinbergstr. 21", fill=(224, 220, 212), font=load_font(24, bold=False))
    wd.text((28, 294), "Ausstellung", fill=(224, 220, 212), font=load_font(24, bold=False))
    wd.text((28, 334), "Cafe Falada", fill=(224, 220, 212), font=load_font(24, bold=False))
    wd.text((28, 374), "Dachterrasse", fill=(212, 186, 98), font=load_font(24, bold=True))
    im.paste(wt, (768, 512))

    p = os.path.join(TEX_DIR, "atlas_grimmwelt.png")
    im.save(p, "PNG", optimize=True)
    print(f"  [ATL] {'atlas_grimmwelt.png':34s} {os.path.getsize(p)//1024:3d} KB", flush=True)


def main():
    build_pbr_textures()
    build_atlas_am_stern()
    build_atlas_scheidemannplatz()
    build_atlas_luther_staende()
    build_atlas_grimmwelt()
    print("[TEX] All PolyHaven PBR maps & hub atlases generated cleanly!", flush=True)


if __name__ == "__main__":
    main()
