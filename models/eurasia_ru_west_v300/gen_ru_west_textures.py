#!/usr/bin/env python3
"""
Generate calibrated genuine-PolyHaven PBR maps (strictly baseline JPEG, 0 SOF2)
and crisp Russian GOST highway gantry / yellow-bordered 5.19.1 crosswalk /
Mosgortrans dark-glass shelter / Spasskaya clock face / Saint Basil's ornamental
dome / Kul Sharif turquoise mosaic atlases for DriveSim 3.0.0 (`world-ru-west`).

STRICT EN/DE SOURCE RULE: ZERO literal Cyrillic characters in this file.
All Russian labels drawn onto PNG/JPG sign textures use pure ASCII \\u04xx escapes.
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300"
PH_DIR = os.path.join(BASE_DIR, "textures", "polyhaven")
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# Verified Cyrillic sign strings via pure ASCII Unicode escapes (ZERO literal Cyrillic!)
RU_MOSCOW_CITY = "\u041c\u041e\u0421\u041a\u0412\u0410-\u0421\u0418\u0422\u0418"
RU_KUTUZOVSKY = "\u041a\u0423\u0422\u0423\u0417\u041e\u0412\u0421\u041a\u0418\u0419 \u041f\u0420\u041e\u0421\u041f."
RU_TTK = "\u0422\u0422\u041a"
RU_CENTER = "\u0426\u0415\u041d\u0422\u0420"
RU_SMOLENSK = "\u0421\u041c\u041e\u041b\u0415\u041d\u0421\u041a"
RU_M1 = "\u041c1"
RU_M7 = "\u041c7"
RU_M12 = "\u041c12"
RU_BELARUS = "\u0411\u0415\u041b\u0410\u0420\u0423\u0421\u042c"
RU_KREMLIN_EMB = "\u041a\u0420\u0415\u041c\u041b\u0401\u0412\u0421\u041a\u0410\u042f \u041d\u0410\u0411."
RU_RED_SQUARE = "\u041a\u0420\u0410\u0421\u041d\u0410\u042f \u041f\u041b."
RU_TVERSKAYA = "\u0422\u0412\u0415\u0420\u0421\u041a\u0410\u042f \u0423\u041b."
RU_MOSGORTRANS = "\u041c\u041e\u0421\u0413\u041e\u0420\u0422\u0420\u0410\u041d\u0421"
RU_BAGRATION = "\u041c\u041e\u0421\u0422 \u0411\u0410\u0413\u0420\u0410\u0422\u0418\u041e\u041d"
RU_VYSTAVOCHNAYA = "\u041c. \u0412\u042b\u0421\u0422\u0410\u0412\u041e\u0427\u041d\u0410\u042f"
RU_KAZAN = "\u041a\u0410\u0417\u0410\u041d\u042c"
RU_KAZAN_TT = "\u041a\u0410\u0417\u0410\u041d"
RU_KAZAN_KREMLIN = "\u041a\u0410\u0417\u0410\u041d\u0421\u041a\u0418\u0419 \u041a\u0420\u0415\u041c\u041b\u042c"
RU_MILLENNIUM = "\u041c\u041e\u0421\u0422 \u041c\u0418\u041b\u041b\u0415\u041d\u0418\u0423\u041c"
RU_NIZHNY = "\u041d\u0418\u0416\u041d\u0418\u0419 \u041d\u041e\u0412\u0413\u041e\u0420\u041e\u0414"
RU_MOSCOW = "\u041c\u041e\u0421\u041a\u0412\u0410"
RU_UFA = "\u0423\u0424\u0410"
RU_AVTOBUS = "\u0410\u0412\u0422\u041e\u0411\u0423\u0421"
RU_MIN = "\u043c\u0438\u043d"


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


def load_serif_font(size: int, bold: bool = True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return load_font(size, bold)


def save_jpg(im: Image.Image, path: str, quality: int = 84):
    im.convert("RGB").save(path, "JPEG", quality=quality, progressive=False, optimize=True)


def tint_pbr(src_name: str, dst_name: str, rgb_mult=(1.0, 1.0, 1.0), sat=1.0, contrast=1.0, bright=1.0, sz=512, q=84):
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
    out_p = os.path.join(TEX_DIR, dst_name)
    save_jpg(out, out_p, quality=q)
    print(f"  [PBR] {dst_name:34s} {os.path.getsize(out_p)//1024:3d} KB")


def copy_nor(src_name: str, dst_name: str, sz=512, q=80):
    im = Image.open(os.path.join(PH_DIR, src_name)).convert("RGB")
    if sz and im.size != (sz, sz):
        im = im.resize((sz, sz), Image.Resampling.LANCZOS)
    out_p = os.path.join(TEX_DIR, dst_name)
    save_jpg(im, out_p, quality=q)
    print(f"  [NOR] {dst_name:34s} {os.path.getsize(out_p)//1024:3d} KB")


def draw_down_arrow(dr: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, col=(248, 250, 252)):
    s = scale
    pts = [
        (cx - 8 * s, cy - 22 * s),
        (cx + 8 * s, cy - 22 * s),
        (cx + 8 * s, cy + 4 * s),
        (cx + 20 * s, cy + 4 * s),
        (cx, cy + 28 * s),
        (cx - 20 * s, cy + 4 * s),
        (cx - 8 * s, cy + 4 * s),
    ]
    dr.polygon(pts, fill=col)


def draw_up_arrow(dr: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, col=(248, 250, 252)):
    s = scale
    pts = [
        (cx - 8 * s, cy + 22 * s),
        (cx + 8 * s, cy + 22 * s),
        (cx + 8 * s, cy - 4 * s),
        (cx + 20 * s, cy - 4 * s),
        (cx, cy - 28 * s),
        (cx - 20 * s, cy - 4 * s),
        (cx - 8 * s, cy - 4 * s),
    ]
    dr.polygon(pts, fill=col)


def draw_route_shield(dr: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, text: str, bg=(18, 92, 168), border=(245, 248, 252)):
    dr.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=bg, outline=border, width=4)
    f = load_font(int((y1 - y0) * 0.56), bold=True)
    dr.text(((x0 + x1) // 2, (y0 + y1) // 2), text, fill=(252, 252, 252), font=f, anchor="mm")


def draw_gost_5191(dr: ImageDraw.ImageDraw, x0: int, y0: int, size: int):
    """Authentic Russian GOST R 52290 sign 5.19.1 pedestrian crosswalk with fluorescent yellow-green border."""
    # Fluorescent yellow-green outer safety backing board
    dr.rounded_rectangle([x0, y0, x0 + size, y0 + size], radius=16, fill=(224, 242, 24), outline=(36, 40, 20), width=4)
    m = int(size * 0.11)
    # Blue inner sign square with white border
    dr.rounded_rectangle([x0 + m, y0 + m, x0 + size - m, y0 + size - m], radius=10, fill=(14, 90, 178), outline=(248, 250, 252), width=5)
    # White inner triangle
    im = int(size * 0.17)
    tri = [
        (x0 + size // 2, y0 + im + 6),
        (x0 + size - im, y0 + size - im),
        (x0 + im, y0 + size - im),
    ]
    dr.polygon(tri, fill=(248, 250, 252))
    # Zebra bars at bottom of triangle
    by = y0 + size - im - int(size * 0.12)
    for k in range(5):
        zx = x0 + im + int(size * (0.12 + k * 0.105))
        dr.polygon([(zx, by + 18), (zx + 12, by + 18), (zx + 16, by), (zx + 6, by)], fill=(18, 20, 24))
    # Walking pedestrian silhouette
    px, py = x0 + size // 2, y0 + int(size * 0.44)
    r_head = max(5, int(size * 0.045))
    dr.ellipse([px - r_head + 4, py - int(size * 0.11) - r_head, px + r_head + 4, py - int(size * 0.11) + r_head], fill=(16, 18, 22))
    dr.line([(px + 2, py - int(size * 0.05)), (px - 2, py + int(size * 0.09))], fill=(16, 18, 22), width=max(5, int(size * 0.045)))
    dr.line([(px + 2, py - int(size * 0.03)), (px + int(size * 0.09), py + int(size * 0.04))], fill=(16, 18, 22), width=max(4, int(size * 0.03)))
    dr.line([(px + 2, py - int(size * 0.03)), (px - int(size * 0.08), py + int(size * 0.05))], fill=(16, 18, 22), width=max(4, int(size * 0.03)))
    dr.line([(px - 2, py + int(size * 0.09)), (px + int(size * 0.08), py + int(size * 0.22))], fill=(16, 18, 22), width=max(4, int(size * 0.035)))
    dr.line([(px - 2, py + int(size * 0.09)), (px - int(size * 0.09), py + int(size * 0.22))], fill=(16, 18, 22), width=max(4, int(size * 0.035)))


def build_pbr_textures():
    print("[TEX] Building calibrated PolyHaven PBR maps (baseline JPEG, 0 SOF2)...")
    # 1. Asphalt & road markings base
    tint_pbr("asphalt_02_diff.jpg", "ru_asphalt.jpg", rgb_mult=(0.86, 0.88, 0.92), sat=0.30, contrast=1.10, bright=0.90, sz=512)
    copy_nor("asphalt_02_nor.jpg", "ru_asphalt_nor.jpg", sz=256)

    # 2. Moscow Kremlin iconic warm red terracotta brick (from PolyHaven red_brick_03)
    tint_pbr("red_brick_03_diff.jpg", "ru_kremlin_brick.jpg", rgb_mult=(1.18, 0.72, 0.56), sat=1.22, contrast=1.14, bright=0.96, sz=512)
    copy_nor("red_brick_03_nor.jpg", "ru_kremlin_brick_nor.jpg", sz=512)

    # 3. Suyumbike Tower weathered darker red brick (from PolyHaven brick_wall_001)
    tint_pbr("brick_wall_001_diff.jpg", "ru_suyumbike_brick.jpg", rgb_mult=(1.14, 0.76, 0.60), sat=1.18, contrast=1.15, bright=0.88, sz=512)
    copy_nor("brick_wall_001_nor.jpg", "ru_suyumbike_brick_nor.jpg", sz=512)

    # 4. Kazan Kremlin & Kul Sharif snow-white Tatar limestone / marble plaster
    tint_pbr("painted_plaster_wall_diff.jpg", "ru_kazan_white_stone.jpg", rgb_mult=(1.03, 1.03, 1.01), sat=0.14, contrast=1.08, bright=1.16, sz=512)
    copy_nor("painted_plaster_wall_nor.jpg", "ru_kazan_white_stone_nor.jpg", sz=256)

    # 5. Pinkish-warm granite for Bolshoy Moskvoretsky Bridge & Moskva River embankments
    tint_pbr("granite_tile_02_diff.jpg", "ru_pink_granite.jpg", rgb_mult=(1.10, 0.96, 0.90), sat=0.55, contrast=1.12, bright=1.02, sz=512)
    copy_nor("granite_tile_02_nor.jpg", "ru_pink_granite_nor.jpg", sz=512)

    # 6. Dark granite Red Square / Vasilyevsky Spusk paving cobbles
    tint_pbr("cobblestone_03_diff.jpg", "ru_red_square_cobble.jpg", rgb_mult=(0.78, 0.80, 0.84), sat=0.22, contrast=1.24, bright=0.86, sz=512)
    copy_nor("cobblestone_03_nor.jpg", "ru_red_square_cobble_nor.jpg", sz=256)

    # 7. Kremlin Spasskaya emerald green glazed roof tiles (from clay_roof_tiles_02)
    tint_pbr("clay_roof_tiles_02_diff.jpg", "ru_kremlin_green_tile.jpg", rgb_mult=(0.32, 0.92, 0.56), sat=1.35, contrast=1.18, bright=0.86, sz=512)
    copy_nor("clay_roof_tiles_02_nor.jpg", "ru_kremlin_green_tile_nor.jpg", sz=256)

    # 8. Architectural white concrete (Bagration piers, Moscow-City podium, concrete dividers)
    tint_pbr("concrete_wall_008_diff.jpg", "ru_arch_concrete.jpg", rgb_mult=(0.98, 0.98, 0.96), sat=0.18, contrast=1.08, bright=1.04, sz=512)
    copy_nor("concrete_wall_008_nor.jpg", "ru_arch_concrete_nor.jpg", sz=256)

    # 9. Millennium Bridge champagne-gold concrete pylon (matched to ref_kazan_millennium_bridge.jpg!)
    tint_pbr("concrete_wall_008_diff.jpg", "ru_millennium_gold_conc.jpg", rgb_mult=(1.12, 1.00, 0.72), sat=0.95, contrast=1.08, bright=1.08, sz=512)

    # 10. Brushed steel / curtain-wall framing metal (from metal_plate)
    tint_pbr("metal_plate_diff.jpg", "ru_brushed_steel.jpg", rgb_mult=(0.92, 0.95, 1.00), sat=0.18, contrast=1.12, bright=1.04, sz=512)
    copy_nor("metal_plate_nor.jpg", "ru_brushed_steel_nor.jpg", sz=256)

    # 11. Limestone white decorative trim (Spasskaya Gothic-Renaissance lacework & Saint Basil trim)
    tint_pbr("sandstone_blocks_04_diff.jpg", "ru_white_limestone.jpg", rgb_mult=(1.04, 1.02, 0.98), sat=0.16, contrast=1.10, bright=1.14, sz=512)
    copy_nor("sandstone_blocks_04_nor.jpg", "ru_white_limestone_nor.jpg", sz=256)

    # 12. Modern skyscraper curtain-wall glazing textures (512x512 crisp facade grids over PolyHaven metal base!)
    _build_curtain_wall("ru_glass_federation.jpg", base_col=(24, 46, 74), mullion=(152, 174, 198), warm_lit=(196, 176, 134), cols=8, rows=16)
    _build_curtain_wall("ru_glass_mercury.jpg", base_col=(154, 78, 30), mullion=(224, 154, 76), warm_lit=(248, 196, 108), cols=8, rows=16)
    _build_curtain_wall("ru_glass_evolution.jpg", base_col=(22, 42, 62), mullion=(214, 224, 234), warm_lit=(222, 196, 138), cols=10, rows=18)
    _build_curtain_wall("ru_glass_imperia.jpg", base_col=(24, 62, 74), mullion=(186, 206, 214), warm_lit=(192, 214, 216), cols=8, rows=16)

    # 13. Kul Sharif vivid azure-turquoise diamond-scaled dome texture (matched to ref_kazan_kul_sharif.jpg!)
    _build_kul_sharif_dome_tex("ru_kul_sharif_turquoise.jpg")

    # 14. Saint Basil's vibrant swirled & faceted onion dome textures + dedicated tileable kokoshnik brick wall
    _build_basil_dome_tex("ru_basil_red_white.jpg", (196, 36, 32), (242, 236, 224), pattern="spiral")
    _build_basil_dome_tex("ru_basil_green_gold.jpg", (24, 128, 62), (232, 186, 48), pattern="diamond")
    _build_basil_dome_tex("ru_basil_blue_gold.jpg", (26, 78, 174), (240, 212, 72), pattern="chevron")
    _build_basil_dome_tex("ru_basil_green_red.jpg", (28, 134, 64), (196, 44, 34), pattern="stripe")
    _build_basil_wall_tile("ru_basil_wall_tile.jpg")


def _build_basil_wall_tile(dst_name: str):
    """Dedicated tileable 512x512 ornate red-brick + white kokoshnik arch facade texture for Saint Basil chapel drums."""
    W, H = 512, 512
    im = Image.open(os.path.join(PH_DIR, "red_brick_03_diff.jpg")).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    arr[..., 0] *= 1.18
    arr[..., 1] *= 0.70
    arr[..., 2] *= 0.54
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)
    for r in range(0, H, 128):
        # White carved limestone belt course + emerald green glazed frieze
        dr.rectangle([0, r, W, r + 14], fill=(238, 234, 224))
        dr.rectangle([0, r + 14, W, r + 22], fill=(32, 124, 68))
        for c in range(0, W, 128):
            # Ornate white pointed kokoshnik arch framing recessed dark window + twin white pilasters
            dr.rectangle([c + 4, r + 22, c + 16, r + 128], fill=(238, 234, 224))
            dr.rectangle([c + 112, r + 22, c + 124, r + 128], fill=(238, 234, 224))
            dr.arc([c + 14, r + 28, c + 114, r + 116], 180, 360, fill=(242, 238, 228), width=10)
            dr.rectangle([c + 34, r + 54, c + 94, r + 120], fill=(34, 28, 26), outline=(238, 234, 224), width=5)
    out_p = os.path.join(TEX_DIR, dst_name)
    save_jpg(im, out_p, quality=86)
    print(f"  [WAL] {dst_name:34s} {os.path.getsize(out_p)//1024:3d} KB")


def _build_curtain_wall(dst_name: str, base_col, mullion, warm_lit, cols=8, rows=16):
    W, H = 512, 512
    # Blend subtle metallic grain from PolyHaven metal_plate for micro-variation
    mp = Image.open(os.path.join(PH_DIR, "metal_plate_diff.jpg")).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    mp_arr = np.asarray(mp, dtype=np.float32) / 255.0
    im = Image.new("RGB", (W, H), base_col)
    dr = ImageDraw.Draw(im)
    cw, ch = W // cols, H // rows
    for r in range(rows):
        # Sky-gradient reflection modulation per row
        grad = 0.85 + 0.30 * (r / max(1, rows - 1))
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            hval = ((r * 37 + c * 73 + hash(dst_name)) & 255) / 255.0
            if hval > 0.78:
                col = tuple(int(clamp_f(base_col[k] * 0.55 + warm_lit[k] * 0.45, 0, 255)) for k in range(3))
            else:
                v = grad * (0.86 + 0.28 * hval)
                col = tuple(int(clamp_f(base_col[k] * v, 0, 255)) for k in range(3))
            dr.rectangle([x0 + 2, y0 + 3, x0 + cw - 2, y0 + ch - 2], fill=col)
            # Spandrel band at floor slab
            sp = tuple(int(clamp_f(mullion[k] * 0.72, 0, 255)) for k in range(3))
            dr.rectangle([x0, y0, x0 + cw, y0 + 5], fill=sp)
        # Bright horizontal floor strip
        dr.line([(0, r * ch + 1), (W, r * ch + 1)], fill=mullion, width=2)
    for c in range(cols):
        dr.line([(c * cw, 0), (c * cw, H)], fill=mullion, width=2)
    arr = np.asarray(im, dtype=np.float32) * (0.90 + 0.16 * mp_arr)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    out_p = os.path.join(TEX_DIR, dst_name)
    save_jpg(out, out_p, quality=85)
    print(f"  [CW]  {dst_name:34s} {os.path.getsize(out_p)//1024:3d} KB")


def _build_kul_sharif_dome_tex(dst_name: str):
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (14, 128, 206))
    dr = ImageDraw.Draw(im)
    step = 32
    for row in range(-1, H // step + 2):
        for col in range(-1, W // step + 2):
            cx = col * step + (step // 2 if row % 2 else 0)
            cy = row * step
            pts = [(cx, cy - step // 2), (cx + step // 2, cy), (cx, cy + step // 2), (cx - step // 2, cy)]
            shade = 0.88 + 0.18 * (((row * 7 + col * 13) % 5) / 4.0)
            fill = (int(12 * shade), int(142 * shade), int(218 * shade))
            dr.polygon(pts, fill=fill, outline=(8, 92, 160))
            # Subtle inner diamond highlight
            in_pts = [(cx, cy - step // 4), (cx + step // 4, cy), (cx, cy + step // 4), (cx - step // 4, cy)]
            dr.polygon(in_pts, outline=(68, 194, 244))
    out_p = os.path.join(TEX_DIR, dst_name)
    save_jpg(im, out_p, quality=86)
    print(f"  [DOM] {dst_name:34s} {os.path.getsize(out_p)//1024:3d} KB")


def _build_basil_dome_tex(dst_name: str, c1, c2, pattern="spiral"):
    W, H = 512, 512
    im = Image.new("RGB", (W, H), c1)
    dr = ImageDraw.Draw(im)
    if pattern == "spiral":
        for k in range(-12, 24):
            x0 = k * 48
            dr.polygon([(x0, 0), (x0 + 24, 0), (x0 + 24 + 256, H), (x0 + 256, H)], fill=c2)
            dr.line([(x0, 0), (x0 + 256, H)], fill=(236, 198, 84), width=3)
    elif pattern == "diamond":
        s = 40
        for r in range(-1, H // s + 2):
            for c in range(-1, W // s + 2):
                cx = c * s + (s // 2 if r % 2 else 0)
                cy = r * s
                pts = [(cx, cy - s // 2), (cx + s // 2, cy), (cx, cy + s // 2), (cx - s // 2, cy)]
                col = c2 if (r + c) % 2 == 0 else c1
                dr.polygon(pts, fill=col, outline=(242, 206, 92))
    elif pattern == "chevron":
        for r in range(0, H, 32):
            for c in range(0, W, 64):
                pts = [(c, r + 24), (c + 32, r), (c + 64, r + 24), (c + 64, r + 38), (c + 32, r + 14), (c, r + 38)]
                dr.polygon(pts, fill=c2)
    else:
        for c in range(0, W, 48):
            dr.rectangle([c, 0, c + 24, H], fill=c2)
            dr.line([(c, 0), (c, H)], fill=(238, 204, 88), width=3)
    out_p = os.path.join(TEX_DIR, dst_name)
    save_jpg(im, out_p, quality=86)
    print(f"  [DOM] {dst_name:34s} {os.path.getsize(out_p)//1024:3d} KB")


def clamp_f(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def build_moscow_city_atlas():
    """
    1024x1024 crisp atlas for Moscow-City & Kutuzovsky Prospekt Hub:
      - (0,   0, 1024, 256): GOST blue overhead highway gantry (Kutuzovsky Prospekt / Moscow-City / TTK / M1 Smolensk)
      - (0, 256, 1024, 512): GOST green motorway overhead gantry (M1 Belarus / Smolensk / TTK Express)
      - (0, 512,  256, 768): Authentic GOST 5.19.1 fluorescent yellow-bordered pedestrian crosswalk sign
      - (256,512, 512, 768): Russian GOST speed limit 80 + 60 + Moscow Metro 'M' roundel
      - (512,512,1024, 768): Dark-glass Moscow Mosgortrans transit shelter header + route/timetable backlit board
      - (0, 768, 1024,1024): Bagration Bridge illuminated blue-white gallery fascia & Moscow-City entrance header
    """
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (28, 34, 42))
    dr = ImageDraw.Draw(im)

    # 1. GOST BLUE OVERHEAD GANTRY (0, 0, 1024, 256)
    dr.rectangle([6, 6, 1018, 250], fill=(14, 92, 178), outline=(248, 250, 252), width=8)
    dr.line([(520, 14), (520, 242)], fill=(248, 250, 252), width=5)
    f_big = load_font(38, bold=True)
    f_med = load_font(28, bold=True)
    # Left lanes: M1 Smolensk + Kutuzovsky Prospekt
    draw_route_shield(dr, 32, 28, 118, 80, RU_M1, bg=(18, 134, 62))
    dr.text((134, 54), f"{RU_SMOLENSK} / {RU_BELARUS}", fill=(252, 252, 252), font=load_font(23, bold=True), anchor="lm")
    dr.text((264, 122), RU_KUTUZOVSKY, fill=(252, 252, 252), font=load_font(30, bold=True), anchor="mm")
    draw_down_arrow(dr, 160, 198, 1.0)
    draw_down_arrow(dr, 360, 198, 1.0)
    # Right lanes: Moscow-City + TTK
    draw_route_shield(dr, 548, 28, 650, 80, RU_TTK, bg=(210, 152, 18), border=(24, 24, 24))
    dr.text((670, 54), RU_CENTER, fill=(252, 252, 252), font=f_med, anchor="lm")
    dr.text((772, 122), RU_MOSCOW_CITY, fill=(252, 252, 252), font=f_big, anchor="mm")
    draw_down_arrow(dr, 680, 198, 1.0)
    draw_down_arrow(dr, 864, 198, 1.0)

    # 2. GOST GREEN MOTORWAY GANTRY (0, 256, 1024, 512)
    dr.rectangle([6, 262, 1018, 506], fill=(18, 128, 58), outline=(248, 250, 252), width=8)
    draw_route_shield(dr, 34, 286, 132, 342, RU_M1, bg=(18, 128, 58))
    draw_route_shield(dr, 148, 286, 256, 342, "E30", bg=(18, 128, 58))
    dr.text((284, 314), f"{RU_SMOLENSK} 395   {RU_BELARUS}", fill=(252, 252, 252), font=f_med, anchor="lm")
    dr.text((512, 386), f"{RU_MOSCOW_CITY}  |  {RU_BAGRATION}", fill=(252, 252, 252), font=f_big, anchor="mm")
    for ax in (220, 512, 804):
        draw_down_arrow(dr, ax, 456, 1.0)

    # 3. GOST 5.19.1 CROSSWALK SIGN WITH FLUORESCENT YELLOW BORDER (0, 512, 256, 768)
    draw_gost_5191(dr, 8, 520, 240)

    # 4. RUSSIAN SPEED LIMIT '80' + METRO 'M' SIGN (256, 512, 512, 768)
    dr.rectangle([256, 512, 512, 768], fill=(236, 238, 240))
    # Speed 80 circle (top half)
    dr.ellipse([276, 520, 492, 736], fill=(250, 250, 250), outline=(214, 24, 28), width=24)
    dr.text((384, 628), "80", fill=(18, 20, 24), font=load_font(96, bold=True), anchor="mm")

    # 5. MOSCOW MOSGORTRANS DARK-GLASS TRANSIT SHELTER DISPLAY (512, 512, 1024, 768)
    dr.rectangle([512, 512, 1024, 768], fill=(16, 22, 30))
    # Authentic Moscow Transport dark charcoal header with cyan/blue accent bar
    dr.rectangle([518, 518, 1018, 582], fill=(20, 28, 38))
    dr.rectangle([518, 578, 1018, 588], fill=(0, 168, 224))
    # Red Moscow Metro 'M' emblem + stop name
    dr.rounded_rectangle([534, 528, 580, 572], radius=8, fill=(216, 32, 36))
    dr.text((557, 550), "M", fill=(252, 252, 252), font=load_font(30, bold=True), anchor="mm")
    dr.text((596, 540), RU_MOSCOW_CITY, fill=(248, 250, 252), font=load_font(22, bold=True), anchor="lm")
    dr.text((596, 566), RU_VYSTAVOCHNAYA, fill=(140, 206, 236), font=load_font(16, bold=False), anchor="lm")
    # LED real-time arrivals board
    dr.rectangle([528, 600, 1008, 756], fill=(10, 14, 20), outline=(56, 72, 88), width=3)
    f_led = load_font(22, bold=True)
    rows = [
        ("m2", f"{RU_KUTUZOVSKY} -> {RU_CENTER}", f"2 {RU_MIN}", (248, 198, 42)),
        ("m7", f"{RU_MOSCOW_CITY} -> {RU_TTK}", f"5 {RU_MIN}", (248, 198, 42)),
        ("e29", f"{RU_BAGRATION} -> {RU_M1}", f"8 {RU_MIN}", (118, 226, 134)),
    ]
    for idx, (rt, dst, eta, col) in enumerate(rows):
        yy = 626 + idx * 44
        dr.rounded_rectangle([542, yy - 15, 602, yy + 15], radius=6, fill=(0, 138, 206))
        dr.text((572, yy), rt, fill=(252, 252, 252), font=f_led, anchor="mm")
        dr.text((612, yy), dst, fill=(236, 240, 246), font=load_font(14, bold=False), anchor="lm")
        dr.text((996, yy), eta, fill=col, font=load_font(20, bold=True), anchor="rm")

    # 6. BAGRATION BRIDGE GLASS & BLUE LED GALLERY STRIP (0, 768, 1024, 1024)
    dr.rectangle([0, 768, 1024, 1024], fill=(18, 36, 78))
    for x in range(0, 1024, 64):
        dr.rectangle([x + 4, 784, x + 60, 960], fill=(28, 78, 188), outline=(188, 204, 220), width=4)
        dr.rectangle([x + 8, 860, x + 56, 940], fill=(74, 142, 244))
    dr.rectangle([0, 964, 1024, 1024], fill=(208, 214, 222))
    dr.text((512, 994), f"{RU_BAGRATION}  //  {RU_MOSCOW_CITY}", fill=(24, 34, 48), font=load_font(28, bold=True), anchor="mm")

    out_p = os.path.join(TEX_DIR, "atlas_moscow_city.jpg")
    save_jpg(im, out_p, quality=88)
    print(f"  [ATL] {'atlas_moscow_city.jpg':34s} {os.path.getsize(out_p)//1024:3d} KB")


def build_moscow_kremlin_atlas():
    """
    1024x1024 crisp atlas for Moscow Kremlin & Bolshoy Moskvoretsky Embankment:
      - (0,   0,  512, 512): Authentic Spasskaya Tower giant black-and-gold clock face (Roman numerals I-XII, gold rim & hands)
      - (512, 0, 1024, 256): GOST blue Kremlin Embankment overhead sign (Kremlyovskaya Nab. / Red Square / Tverskaya)
      - (512,256, 768, 512): GOST 5.19.1 yellow-bordered crosswalk sign
      - (768,256,1024, 512): White granite circular bridge medallion (Bolshoy Moskvoretsky Bridge spandrel!)
      - (0, 512,  512,1024): Saint Basil's ornate red-brick & white kokoshnik arch wall facade panel
      - (512,512,1024,1024): Kremlin Spasskaya white limestone Gothic-Renaissance carved pinnacle & arcade panel
    """
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (164, 68, 52))
    dr = ImageDraw.Draw(im)

    # 1. SPASSKAYA TOWER CLOCK FACE (0, 0, 512, 512) — exact black dial + bright gold Roman numerals!
    dr.rectangle([0, 0, 512, 512], fill=(148, 54, 42))
    cx, cy = 256, 256
    dr.ellipse([18, 18, 494, 494], fill=(224, 184, 56), outline=(142, 104, 24), width=8)
    dr.ellipse([36, 36, 476, 476], fill=(16, 18, 22), outline=(238, 198, 68), width=6)
    dr.ellipse([112, 112, 400, 400], outline=(228, 188, 62), width=5)
    romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    f_rom = load_serif_font(33, bold=True)
    for i, rom in enumerate(romans):
        ang = math.radians(i * 30 - 90)
        rx = cx + math.cos(ang) * 168
        ry = cy + math.sin(ang) * 168
        dr.text((rx, ry), rom, fill=(242, 204, 72), font=f_rom, anchor="mm")
        # Minute/hour tick marks
        tx0, ty0 = cx + math.cos(ang) * 212, cy + math.sin(ang) * 212
        tx1, ty1 = cx + math.cos(ang) * 224, cy + math.sin(ang) * 224
        dr.line([(tx0, ty0), (tx1, ty1)], fill=(242, 204, 72), width=6)
    # Golden clock hands (~10:10 iconic pose!)
    for ang_deg, length, wid in [(-148, 118, 14), (-32, 164, 10)]:
        a = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + math.cos(a) * length, cy + math.sin(a) * length)], fill=(248, 214, 82), width=wid)
    dr.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(248, 214, 82), outline=(136, 98, 22), width=4)

    # 2. KREMLIN EMBANKMENT BLUE GOST ROAD SIGN (512, 0, 1024, 256)
    dr.rectangle([518, 6, 1018, 250], fill=(14, 92, 178), outline=(248, 250, 252), width=7)
    dr.text((768, 58), RU_KREMLIN_EMB, fill=(252, 252, 252), font=load_font(34, bold=True), anchor="mm")
    dr.line([(534, 96), (1002, 96)], fill=(248, 250, 252), width=4)
    dr.text((642, 142), RU_RED_SQUARE, fill=(252, 252, 252), font=load_font(22, bold=True), anchor="mm")
    dr.text((894, 142), RU_TVERSKAYA, fill=(252, 252, 252), font=load_font(22, bold=True), anchor="mm")
    draw_up_arrow(dr, 642, 202, 0.9)
    draw_up_arrow(dr, 894, 202, 0.9)

    # 3. GOST 5.19.1 CROSSWALK SIGN (512, 256, 768, 512)
    draw_gost_5191(dr, 520, 264, 240)

    # 4. BOLSHOY MOSKVORETSKY BRIDGE CIRCULAR GRANITE MEDALLION (768, 256, 1024, 512)
    dr.rectangle([768, 256, 1024, 512], fill=(198, 172, 158))
    dr.ellipse([786, 274, 1006, 494], fill=(238, 234, 226), outline=(126, 114, 104), width=10)
    dr.ellipse([812, 300, 980, 468], fill=(192, 174, 162), outline=(244, 240, 234), width=8)
    dr.ellipse([846, 334, 946, 434], fill=(228, 224, 218), outline=(138, 126, 116), width=5)

    # 5. SAINT BASIL ORNATE BRICK + WHITE KOKOSHNIK ARCH PANEL (0, 512, 512, 1024)
    dr.rectangle([0, 512, 512, 1024], fill=(176, 68, 48))
    for r in range(512, 1024, 128):
        dr.rectangle([0, r, 512, r + 14], fill=(236, 230, 218))
        for c in range(0, 512, 128):
            # Ornate white pointed kokoshnik arch framing dark recessed window + green ceramic trim
            dr.arc([c + 12, r + 24, c + 116, r + 120], 180, 360, fill=(240, 234, 224), width=10)
            dr.rectangle([c + 34, r + 52, c + 94, r + 118], fill=(42, 34, 30), outline=(238, 232, 220), width=5)
            dr.rectangle([c + 16, r + 18, c + 112, r + 28], fill=(38, 126, 72))

    # 6. SPASSKAYA WHITE STONE GOTHIC ARCHWORK PANEL (512, 512, 1024, 1024)
    dr.rectangle([512, 512, 1024, 1024], fill=(162, 62, 46))
    for c in range(512, 1024, 128):
        dr.rectangle([c, 512, c + 18, 1024], fill=(238, 234, 224))
        dr.rectangle([c + 110, 512, c + 128, 1024], fill=(238, 234, 224))
        dr.arc([c + 16, 540, c + 112, 680], 180, 360, fill=(242, 238, 230), width=12)
        dr.rectangle([c + 30, 610, c + 98, 960], fill=(34, 28, 26), outline=(238, 234, 224), width=6)
        dr.polygon([(c + 64, 516), (c + 118, 580), (c + 10, 580)], fill=(238, 234, 224))
        dr.polygon([(c + 64, 534), (c + 96, 574), (c + 32, 574)], fill=(42, 128, 76))

    out_p = os.path.join(TEX_DIR, "atlas_moscow_kremlin.jpg")
    save_jpg(im, out_p, quality=88)
    print(f"  [ATL] {'atlas_moscow_kremlin.jpg':34s} {os.path.getsize(out_p)//1024:3d} KB")


def build_kazan_atlas():
    """
    1024x1024 crisp atlas for Kazan Kremlin & Millennium Bridge:
      - (0,   0, 1024, 256): Bilingual Russian/Tatar GOST blue highway gantry (Kazan Kremlin / Millennium Bridge / M7-M12)
      - (0, 256, 1024, 512): GOST green M7/M12 expressway gantry (Moscow / Nizhny Novgorod / Ufa)
      - (0, 512,  256, 768): GOST 5.19.1 yellow-bordered pedestrian crosswalk sign
      - (256,512, 768, 768): Kul Sharif arched lancet window + white Tatar floral arabesque relief panel
      - (768,512,1024, 768): Kazan Kremlin Spasskaya Tower clock & Tatarstan flag emblem
      - (0, 768, 1024,1024): Kazan transit shelter header & route board
    """
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (22, 32, 46))
    dr = ImageDraw.Draw(im)

    # 1. BILINGUAL RUSSIAN/TATAR GOST BLUE GANTRY (0, 0, 1024, 256)
    dr.rectangle([6, 6, 1018, 250], fill=(14, 92, 178), outline=(248, 250, 252), width=8)
    dr.line([(520, 14), (520, 242)], fill=(248, 250, 252), width=5)
    f_big = load_font(34, bold=True)
    f_med = load_font(26, bold=True)
    # Left: Kazan Kremlin
    dr.text((264, 52), f"{RU_KAZAN} / {RU_KAZAN_TT}", fill=(252, 252, 252), font=f_med, anchor="mm")
    dr.text((264, 118), RU_KAZAN_KREMLIN, fill=(252, 252, 252), font=f_big, anchor="mm")
    draw_down_arrow(dr, 168, 198, 1.0)
    draw_down_arrow(dr, 360, 198, 1.0)
    # Right: Millennium Bridge + M7/M12
    draw_route_shield(dr, 548, 28, 636, 78, RU_M7, bg=(18, 128, 58))
    draw_route_shield(dr, 652, 28, 754, 78, RU_M12, bg=(18, 128, 58))
    dr.text((776, 53), RU_CENTER, fill=(252, 252, 252), font=f_med, anchor="lm")
    dr.text((772, 118), RU_MILLENNIUM, fill=(252, 252, 252), font=f_big, anchor="mm")
    draw_down_arrow(dr, 680, 198, 1.0)
    draw_down_arrow(dr, 864, 198, 1.0)

    # 2. M7 / M12 GREEN HIGHWAY GANTRY (0, 256, 1024, 512)
    dr.rectangle([6, 262, 1018, 506], fill=(18, 128, 58), outline=(248, 250, 252), width=8)
    draw_route_shield(dr, 34, 284, 124, 338, RU_M7, bg=(18, 128, 58))
    draw_route_shield(dr, 140, 284, 244, 338, RU_M12, bg=(18, 128, 58))
    dr.text((270, 311), f"{RU_NIZHNY} 390   {RU_MOSCOW} 810", fill=(252, 252, 252), font=f_med, anchor="lm")
    dr.text((512, 384), f"{RU_KAZAN}  |  {RU_UFA} 530", fill=(252, 252, 252), font=f_big, anchor="mm")
    for ax in (220, 512, 804):
        draw_down_arrow(dr, ax, 456, 1.0)

    # 3. GOST 5.19.1 CROSSWALK SIGN (0, 512, 256, 768)
    draw_gost_5191(dr, 8, 520, 240)

    # 4. KUL SHARIF LANCET WINDOW + WHITE STONE TATAR ORNAMENT (256, 512, 768, 768)
    dr.rectangle([256, 512, 768, 768], fill=(238, 240, 242))
    for cx in (342, 512, 682):
        # Tall bronze-framed pointed tulip lancet window
        dr.polygon([(cx, 530), (cx + 44, 594), (cx + 44, 752), (cx - 44, 752), (cx - 44, 594)], fill=(48, 34, 28), outline=(146, 98, 52))
        dr.line([(cx, 536), (cx, 752)], fill=(186, 134, 72), width=4)
        for yy in range(594, 752, 32):
            dr.line([(cx - 42, yy), (cx + 42, yy)], fill=(186, 134, 72), width=3)
        # Turquoise outer arch accent
        dr.line([(cx - 52, 596), (cx, 520), (cx + 52, 596)], fill=(16, 146, 218), width=7)

    # 5. TATARSTAN FLAG & KAZAN HERALDRY (768, 512, 1024, 768)
    dr.rectangle([768, 512, 1024, 626], fill=(16, 138, 66))   # green
    dr.rectangle([768, 626, 1024, 654], fill=(248, 248, 248)) # white
    dr.rectangle([768, 654, 1024, 768], fill=(208, 30, 36))   # red

    # 6. KAZAN TRANSIT SHELTER HEADER & ROUTE BOARD (0, 768, 1024, 1024)
    dr.rectangle([0, 768, 1024, 1024], fill=(24, 30, 38))
    dr.rectangle([10, 776, 1014, 848], fill=(184, 30, 36))  # Iconic Kazan red transit branding!
    dr.text((40, 812), f"{RU_AVTOBUS}  |  {RU_KAZAN_KREMLIN}  /  {RU_MILLENNIUM}", fill=(252, 252, 252), font=load_font(28, bold=True), anchor="lm")
    dr.rectangle([16, 862, 1008, 1012], fill=(12, 16, 22), outline=(72, 86, 98), width=3)
    k_rows = [
        ("28", f"{RU_MILLENNIUM} -> {RU_KAZAN_KREMLIN}", f"3 {RU_MIN}"),
        ("43", f"{RU_KAZAN} -> {RU_M7}", f"6 {RU_MIN}"),
        ("54", f"{RU_KAZAN_KREMLIN} -> {RU_CENTER}", f"9 {RU_MIN}"),
    ]
    for i, (rt, dst, eta) in enumerate(k_rows):
        yy = 890 + i * 44
        dr.rounded_rectangle([32, yy - 15, 96, yy + 15], radius=6, fill=(196, 36, 38))
        dr.text((64, yy), rt, fill=(252, 252, 252), font=load_font(22, bold=True), anchor="mm")
        dr.text((116, yy), dst, fill=(238, 242, 248), font=load_font(22, bold=False), anchor="lm")
        dr.text((986, yy), eta, fill=(248, 206, 52), font=load_font(22, bold=True), anchor="rm")

    out_p = os.path.join(TEX_DIR, "atlas_kazan.jpg")
    save_jpg(im, out_p, quality=88)
    print(f"  [ATL] {'atlas_kazan.jpg':34s} {os.path.getsize(out_p)//1024:3d} KB")


def main():
    build_pbr_textures()
    build_moscow_city_atlas()
    build_moscow_kremlin_atlas()
    build_kazan_atlas()
    print("[TEX] All European Russia PBR & GOST sign textures built cleanly!")


if __name__ == "__main__":
    main()
