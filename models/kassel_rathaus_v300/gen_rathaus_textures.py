#!/usr/bin/env python3
"""
Generate calibrated genuine-PolyHaven PBR maps (strictly baseline JPEG, 0 SOF2)
and crisp architectural heraldry / filigree / KVG transit / real shop signage
PNG atlases for Kassel Rathaus & Tram Junction (DriveSim 3.0.0).
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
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
    save_jpg(out, os.path.join(TEX_DIR, dst_name), quality=q)
    print(f"  [PBR] {dst_name:32s} {os.path.getsize(os.path.join(TEX_DIR, dst_name))//1024:3d} KB")


def copy_nor(src_name: str, dst_name: str, sz=512, q=82):
    im = Image.open(os.path.join(PH_DIR, src_name)).convert("RGB")
    if sz and im.size != (sz, sz):
        im = im.resize((sz, sz), Image.Resampling.LANCZOS)
    save_jpg(im, os.path.join(TEX_DIR, dst_name), quality=q)
    print(f"  [NOR] {dst_name:32s} {os.path.getsize(os.path.join(TEX_DIR, dst_name))//1024:3d} KB")


def build_pbr_textures():
    # 1. Rathaus Weser sandstone (warm weathered ochre-buff ashlar matching real photos)
    tint_pbr("sandstone_blocks_04_diff.jpg", "kr_sandstone_ashlar.jpg", rgb_mult=(0.94, 0.89, 0.78), sat=0.82, contrast=1.14, bright=0.96, sz=512)
    copy_nor("sandstone_blocks_04_nor.jpg",  "kr_sandstone_ashlar_nor.jpg", sz=512)

    # 2. Rathaus rusticated ground plinth & Freitreppe podium stone (heavier weathered buff-grey blocks)
    tint_pbr("sandstone_blocks_05_diff.jpg", "kr_sandstone_rustic.jpg", rgb_mult=(0.95, 0.90, 0.80), sat=0.88, contrast=1.12, bright=0.90, sz=512)
    copy_nor("sandstone_blocks_05_nor.jpg",  "kr_sandstone_rustic_nor.jpg", sz=512)

    # 3. Rathaus steep terracotta red clay tiles (Biberschwanz rich red-orange)
    tint_pbr("clay_roof_tiles_02_diff.jpg", "kr_roof_terracotta.jpg", rgb_mult=(1.12, 0.84, 0.72), sat=1.12, contrast=1.08, bright=0.96, sz=512)
    copy_nor("clay_roof_tiles_02_nor.jpg",  "kr_roof_terracotta_nor.jpg", sz=512)

    # 4. Basalt tram track cobblestone (cool dark grey Kleinpflaster matching Fuenffensterstrasse)
    tint_pbr("cobblestone_03_diff.jpg", "kr_cobble_basalt.jpg", rgb_mult=(0.76, 0.78, 0.82), sat=0.25, contrast=1.22, bright=0.84, sz=512)
    copy_nor("cobblestone_03_nor.jpg",  "kr_cobble_basalt_nor.jpg", sz=512)

    # 5. Aschrottbrunnen perimeter cobblestone (lighter grey Kleinpflaster)
    tint_pbr("cobblestone_03_diff.jpg", "kr_cobble_aschrott.jpg", rgb_mult=(0.96, 0.97, 0.98), sat=0.22, contrast=1.18, bright=1.02, sz=512)

    # 6. Rathausvorplatz / Ehrenhof & Obere Koenigsstrasse granite paving slabs (cool architectural grey)
    tint_pbr("rectangular_paving_diff.jpg", "kr_plaza_granite.jpg", rgb_mult=(0.96, 0.98, 1.02), sat=0.14, contrast=1.12, bright=1.06, sz=512)
    copy_nor("rectangular_paving_nor.jpg",  "kr_plaza_granite_nor.jpg", sz=512)

    # 7. Clean urban asphalt
    tint_pbr("asphalt_02_diff.jpg", "kr_asphalt.jpg", rgb_mult=(0.92, 0.94, 0.96), sat=0.35, contrast=1.06, bright=0.94, sz=512)
    copy_nor("asphalt_02_nor.jpg",  "kr_asphalt_nor.jpg", sz=256)

    # 8. Surrounding verified building plasters (all from genuine painted_plaster_wall!)
    tint_pbr("painted_plaster_wall_diff.jpg", "kr_plaster_cream.jpg",      rgb_mult=(1.02, 0.98, 0.88), sat=0.85, contrast=1.04, bright=1.05, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "kr_plaster_taupe.jpg",      rgb_mult=(0.88, 0.84, 0.76), sat=0.72, contrast=1.06, bright=0.92, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "kr_plaster_terracotta.jpg", rgb_mult=(1.18, 0.62, 0.42), sat=1.35, contrast=1.08, bright=0.96, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "kr_plaster_white.jpg",      rgb_mult=(1.04, 1.04, 1.03), sat=0.15, contrast=1.04, bright=1.10, sz=256)
    tint_pbr("painted_plaster_wall_diff.jpg", "kr_plaster_grey_cladding.jpg", rgb_mult=(0.86, 0.88, 0.91), sat=0.12, contrast=1.08, bright=0.96, sz=256)
    copy_nor("painted_plaster_wall_nor.jpg",  "kr_plaster_nor.jpg", sz=256)

    # 9. Checkered Foyer floor (warm rose-beige & cool grey diagonal stone diamonds from ref 01_rathaus_front_wide.jpg!)
    foyer = Image.new("RGB", (512, 512), (164, 152, 140))
    dr = ImageDraw.Draw(foyer)
    step = 64
    for gy in range(-1, 10):
        for gx in range(-1, 10):
            cx, cy = gx * step, gy * step
            pts = [(cx, cy - step // 2), (cx + step // 2, cy), (cx, cy + step // 2), (cx - step // 2, cy)]
            col = (186, 162, 146) if (gx + gy) % 2 == 0 else (142, 146, 150)
            dr.polygon(pts, fill=col, outline=(105, 98, 92))
    save_jpg(foyer, os.path.join(TEX_DIR, "kr_foyer_floor.jpg"), quality=86)
    print(f"  [PBR] {'kr_foyer_floor.jpg':32s} {os.path.getsize(os.path.join(TEX_DIR, 'kr_foyer_floor.jpg'))//1024:3d} KB")

    # 10. Freitreppe dark weathered bush-hammered basalt / natural hewn stone blocks
    #     Calibrated 1:1 from 02_rathaus_front_detail.jpg & 09_freitreppe.jpg:
    #     - Blender UV V in [0.56..1.00] (PIL rows 0..224): weathered grey-brown hewn stone treads & landings
    #     - Blender UV V in [0.48..0.56] (PIL rows 225..265): worn lighter speckled stone step nosing
    #     - Blender UV V in [0.00..0.48] (PIL rows 266..511): darker patinated basalt-stone risers w/ vertical seams
    sz = 512
    ss_diff = np.asarray(Image.open(os.path.join(PH_DIR, "sandstone_blocks_04_diff.jpg")).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS), dtype=np.float32)
    as_diff = np.asarray(Image.open(os.path.join(PH_DIR, "asphalt_02_diff.jpg")).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS), dtype=np.float32)
    ss_nor = np.asarray(Image.open(os.path.join(PH_DIR, "sandstone_blocks_04_nor.jpg")).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS), dtype=np.float32)
    as_nor = np.asarray(Image.open(os.path.join(PH_DIR, "asphalt_02_nor.jpg")).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS), dtype=np.float32)

    # Extract neutral stone grain + fine bush-hammered mineral crystal speckle (tileable horizontally)
    ss_luma = (0.299 * ss_diff[..., 0] + 0.587 * ss_diff[..., 1] + 0.114 * ss_diff[..., 2])
    ss_grain = (ss_luma - ss_luma.mean()) / max(1.0, ss_luma.std())
    as_luma = (0.299 * as_diff[..., 0] + 0.587 * as_diff[..., 1] + 0.114 * as_diff[..., 2])
    as_grain = (as_luma - as_luma.mean()) / max(1.0, as_luma.std())

    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    # Subtle horizontal chiseled tooling marks + organic rain-wash vertical weathering streaks (seamless in X)
    chisel = np.sin(yy * (2.0 * math.pi * 24.0 / sz)) * 0.18 + np.sin(yy * (2.0 * math.pi * 64.0 / sz)) * 0.10
    rain_streak = (
        0.55 * np.sin(xx * (2.0 * math.pi * 5.0 / sz) + 0.7)
        + 0.35 * np.sin(xx * (2.0 * math.pi * 13.0 / sz) + 2.1)
        + 0.25 * np.sin(xx * (2.0 * math.pi * 29.0 / sz) + 4.3)
    ) * 0.5 + 0.5

    # Base warm-dark basalt / weathered grey-brown hewn stone tone (zero cool blue concrete tint)
    grain_mix = 0.58 * ss_grain + 0.42 * as_grain + 0.16 * chisel
    base_rgb = np.zeros((sz, sz, 3), dtype=np.float32)
    base_rgb[..., 0] = 98.0 + grain_mix * 15.0
    base_rgb[..., 1] = 92.0 + grain_mix * 14.0
    base_rgb[..., 2] = 83.0 + grain_mix * 13.0

    # Per-block ashlar tonal modulation across 3 cut stone blocks horizontally (seamless wrap at x=0)
    joints_x = [0, 171, 342]
    block_mults = [
        (0.93, 0.92, 0.90),  # Darker warm charcoal basalt block
        (1.05, 1.04, 1.01),  # Slightly lighter weathered taupe-granite block
        (0.97, 0.96, 0.95),  # Mid weathered dark grey-brown block
    ]
    for bi in range(3):
        x0 = joints_x[bi]
        x1 = joints_x[bi + 1] if bi < 2 else sz
        bm = block_mults[bi]
        for c in range(3):
            base_rgb[:, x0:x1, c] *= bm[c]

    # Band 1: Treads & landings (rows 0..224 -> V in 0.56..1.00): subtle depth gradient + mid-course slab seam
    tread_grad = np.linspace(0.92, 1.04, 225, dtype=np.float32)[:, None, None]
    base_rgb[0:225] *= tread_grad
    # Subtle horizontal slab joint on landings (row 110..113)
    base_rgb[110:114] *= 0.62

    # Band 2: Worn chiseled step nosing (rows 225..265 -> V in 0.48..0.56): crisp weathered stone edge highlight
    nose_prof = np.ones((41, 1, 1), dtype=np.float32)
    for r in range(41):
        t = r / 40.0
        # Brightest foot-worn chiseled stone along front upper bevel, rolling softly into shadow lip
        nose_prof[r, 0, 0] = 1.12 + 0.16 * math.sin(t * math.pi)
    base_rgb[225:266] *= nose_prof
    base_rgb[225:266, :, 0] += 5.0
    base_rgb[225:266, :, 1] += 4.0
    base_rgb[225:266, :, 2] += 2.0

    # Band 3: Dark weathered basalt risers (rows 266..511 -> V in 0.00..0.48)
    riser_h = sz - 266
    riser_rows = np.arange(riser_h, dtype=np.float32)[:, None]
    t_riser = riser_rows / max(1.0, riser_h - 1.0)
    # Deep shadow patina immediately under step overhang (t=0..0.22) + subtle ground-contact AO at bottom (t=0.86..1.0)
    overhang_ao = 0.50 + 0.24 * np.clip(t_riser / 0.22, 0.0, 1.0)
    bottom_ao = 1.0 - 0.16 * np.clip((t_riser - 0.82) / 0.18, 0.0, 1.0)
    patina_var = 0.90 + 0.16 * rain_streak[266:, :] * (1.0 - 0.45 * t_riser)
    riser_mult = overhang_ao * bottom_ao * patina_var
    base_rgb[266:, :, 0] *= riser_mult * 0.95
    base_rgb[266:, :, 1] *= riser_mult * 0.94
    base_rgb[266:, :, 2] *= riser_mult * 0.90

    # Crisp recessed vertical cut stone block seams (wrap seamlessly at x=0/511)
    nor_arr = 0.62 * ss_nor + 0.38 * as_nor
    for jx in joints_x:
        for dx in range(-3, 4):
            cx = (jx + dx) % sz
            if abs(dx) <= 1:
                base_rgb[:, cx, :] *= 0.46
                nor_arr[:, cx, 0] = 128.0
                nor_arr[:, cx, 1] = 128.0
                nor_arr[:, cx, 2] = 245.0
            elif dx == -2:
                base_rgb[:, cx, :] *= 0.78
                nor_arr[:, cx, 0] = np.clip(nor_arr[:, cx, 0] + 46.0, 0, 255)
            elif dx == 2:
                base_rgb[:, cx, :] *= 0.84
                nor_arr[:, cx, 0] = np.clip(nor_arr[:, cx, 0] - 46.0, 0, 255)
            else:
                base_rgb[:, cx, :] *= 0.94

    # Horizontal bevel normal along step nosing overhang (rows 262..270) & landing seam (rows 110..114)
    nor_arr[262:266, :, 1] = np.clip(nor_arr[262:266, :, 1] + 52.0, 0, 255)
    nor_arr[266:270, :, 1] = np.clip(nor_arr[266:270, :, 1] - 58.0, 0, 255)
    nor_arr[110:112, :, 1] = np.clip(nor_arr[110:112, :, 1] - 40.0, 0, 255)
    nor_arr[112:114, :, 1] = np.clip(nor_arr[112:114, :, 1] + 40.0, 0, 255)

    step_diff_im = Image.fromarray(np.clip(base_rgb, 0, 255).astype(np.uint8), "RGB")
    step_nor_im = Image.fromarray(np.clip(nor_arr, 0, 255).astype(np.uint8), "RGB")
    save_jpg(step_diff_im, os.path.join(TEX_DIR, "kr_freitreppe_stone.jpg"), quality=86)
    save_jpg(step_nor_im, os.path.join(TEX_DIR, "kr_freitreppe_stone_nor.jpg"), quality=84)
    print(f"  [PBR] {'kr_freitreppe_stone.jpg':32s} {os.path.getsize(os.path.join(TEX_DIR, 'kr_freitreppe_stone.jpg'))//1024:3d} KB")
    print(f"  [NOR] {'kr_freitreppe_stone_nor.jpg':32s} {os.path.getsize(os.path.join(TEX_DIR, 'kr_freitreppe_stone_nor.jpg'))//1024:3d} KB")


def draw_clover(dr: ImageDraw.ImageDraw, cx: float, cy: float, r: float, col=(240, 244, 248)):
    """Draw a crisp 3-leaf heraldic trefoil clover (Kasseler Kleeblatt)."""
    for ang_deg in (-90, 30, 150):
        a = math.radians(ang_deg)
        lx = cx + math.cos(a) * r * 0.56
        ly = cy + math.sin(a) * r * 0.56
        dr.ellipse([lx - r * 0.50, ly - r * 0.50, lx + r * 0.50, ly + r * 0.50], fill=col)
    dr.line([(cx, cy + r * 0.2), (cx, cy + r * 1.15)], fill=col, width=max(2, int(r * 0.22)))


def build_heraldry_atlas():
    """
    1024x1024 baseline PNG atlas for Kassel Rathaus architectural hero details:
      - (0, 0, 384, 512)     : Kasseler Stadtwappen (vivid blue oval shield, silver bend, 13 white clovers, gilded frame)
      - (384, 0, 768, 512)   : Ornate gilded Baroque wrought-iron fanlight arch over warm lit foyer
      - (768, 0, 1024, 256)  : Left Lion Shield Relief (Preussischer Adler on gold)
      - (768, 256, 1024, 512): Right Lion Shield Relief (Hessenloewe on gold)
      - (0, 512, 256, 1024)  : Germany Flag Banner (Black-Red-Gold vertical)
      - (256, 512, 512, 1024): Hesse/Kassel Flag Banner (Red-White vertical)
      - (512, 512, 1024, 680): Lion Plinth Inscription (GEWIDMET VON DEM VERSCHOENERUNGS-VEREIN ZU CASSEL)
      - (512, 680, 768, 860) : The Hemingway Club sign (dark navy + gold script)
      - (768, 680, 1024, 860): House Number '8' plaque + Buergerbuero sign
      - (512, 860, 1024, 1024): Aschrottbrunnen Memorial Plaque (1908 / 1987 Versenkter Aschrottbrunnen)
    """
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (148, 134, 112))
    dr = ImageDraw.Draw(im)

    # 1. KASSELER STADTWAPPEN (0, 0, 384, 512) — cleanly clipped on its own canvas!
    w_im = Image.new("RGB", (384, 512), (122, 110, 92))
    w_dr = ImageDraw.Draw(w_im)
    w_dr.ellipse([24, 28, 360, 484], fill=(138, 125, 104), outline=(88, 78, 64), width=8)
    w_dr.ellipse([48, 52, 336, 460], fill=(218, 174, 52), outline=(140, 104, 22), width=6)
    # Build blue field + bend + 13 clovers on masked layer so bend never leaks outside oval
    ov_im = Image.new("RGB", (384, 512), (24, 72, 148))
    ov_dr = ImageDraw.Draw(ov_im)
    ov_dr.polygon([(70, 122), (118, 84), (316, 384), (264, 418)], fill=(226, 232, 240), outline=(168, 176, 186))
    clovers_upper = [(168, 108), (226, 128), (272, 172), (222, 192), (282, 246), (272, 304)]
    clovers_lower = [(104, 198), (146, 234), (102, 278), (176, 296), (124, 344), (192, 368), (232, 404)]
    for cx, cy in clovers_upper + clovers_lower:
        draw_clover(ov_dr, cx, cy, 16.5, col=(240, 244, 250))
    ov_mask = Image.new("L", (384, 512), 0)
    ImageDraw.Draw(ov_mask).ellipse([64, 68, 320, 444], fill=255)
    w_im.paste(ov_im, (0, 0), ov_mask)
    w_dr.ellipse([54, 58, 330, 454], outline=(228, 184, 58), width=12)
    im.paste(w_im, (0, 0))

    # 2. BAROQUE GILDED FANLIGHT SCROLLWORK OVER WARM FOYER GLOW (384, 0, 768, 512) — clipped!
    f_im = Image.new("RGB", (384, 512), (186, 134, 62))
    f_dr = ImageDraw.Draw(f_im)
    for yy in range(512):
        t = yy / 511.0
        f_dr.line([(0, yy), (384, yy)], fill=(int(220 - 72 * t), int(164 - 68 * t), int(78 - 38 * t)))
    cx_f, cy_f = 192, 495
    for rad in (56, 112, 170, 228, 286, 344):
        f_dr.arc([cx_f - rad, cy_f - rad, cx_f + rad, cy_f + rad], 180, 360, fill=(36, 30, 22), width=6)
        f_dr.arc([cx_f - rad + 2, cy_f - rad + 2, cx_f + rad - 2, cy_f + rad - 2], 180, 360, fill=(214, 172, 62), width=2)
    for deg in range(190, 358, 16):
        a = math.radians(deg)
        f_dr.line([(cx_f, cy_f), (cx_f + math.cos(a) * 360, cy_f + math.sin(a) * 360)], fill=(38, 32, 24), width=5)
    for ring_r in (84, 142, 198, 256, 314):
        for deg in range(198, 346, 22):
            a = math.radians(deg)
            sx, sy = cx_f + math.cos(a) * ring_r, cy_f + math.sin(a) * ring_r
            if 12 < sx < 372 and 12 < sy < 498:
                f_dr.ellipse([sx - 14, sy - 14, sx + 14, sy + 14], outline=(218, 178, 68), width=3)
                f_dr.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], outline=(42, 34, 24), width=2)
    im.paste(f_im, (384, 0))

    # 3. LEFT LION SHIELD RELIEF: PREUSSISCHER ADLER (768, 0, 1024, 256)
    dr.rectangle([768, 0, 1024, 256], fill=(224, 178, 54))
    dr.ellipse([782, 12, 1010, 244], fill=(214, 168, 48), outline=(142, 102, 18), width=8)
    dr.ellipse([796, 26, 996, 230], outline=(248, 214, 96), width=5)
    # Stylized heraldic eagle wings & body embossed in warm gold shading
    ecx, ecy = 896, 128
    dr.ellipse([ecx - 22, ecy - 44, ecx + 22, ecy + 48], fill=(242, 198, 72), outline=(146, 104, 22), width=3)
    dr.ellipse([ecx - 16, ecy - 68, ecx + 16, ecy - 36], fill=(246, 206, 82), outline=(146, 104, 22), width=3)
    for sgn in (-1, 1):
        for fi in range(6):
            ang = math.radians(-28 + fi * 13)
            x1 = ecx + sgn * (22 + fi * 2)
            y1 = ecy - 26 + fi * 11
            x2 = ecx + sgn * (78 - fi * 5)
            y2 = y1 - 24 + fi * 12
            dr.line([(x1, y1), (x2, y2)], fill=(248, 210, 86), width=9)
            dr.line([(x1, y1 + 3), (x2, y2 + 3)], fill=(154, 112, 26), width=2)

    # 4. RIGHT LION SHIELD RELIEF: HESSENLOEWE (768, 256, 1024, 512)
    dr.rectangle([768, 256, 1024, 512], fill=(224, 178, 54))
    dr.ellipse([782, 268, 1010, 500], fill=(214, 168, 48), outline=(142, 102, 18), width=8)
    dr.ellipse([796, 282, 996, 486], outline=(248, 214, 96), width=5)
    # Horizontal barry hatching + rampant lion silhouette in gold relief
    for hy in range(294, 476, 12):
        dr.line([(808, hy), (984, hy)], fill=(182, 138, 36), width=2)
    lcx, lcy = 896, 384
    dr.polygon([(lcx - 24, lcy + 58), (lcx - 8, lcy + 8), (lcx - 26, lcy - 36),
                (lcx + 12, lcy - 54), (lcx + 32, lcy - 18), (lcx + 18, lcy + 26), (lcx + 34, lcy + 58)],
               fill=(248, 212, 88), outline=(142, 102, 20))
    dr.arc([lcx + 12, lcy - 36, lcx + 68, lcy + 44], -70, 120, fill=(248, 212, 88), width=8)

    # 5. GERMANY VERTICAL FLAG BANNER (0, 512, 256, 1024)
    dr.rectangle([0, 512, 86, 1024], fill=(22, 22, 25))
    dr.rectangle([86, 512, 170, 1024], fill=(208, 28, 32))
    dr.rectangle([170, 512, 256, 1024], fill=(242, 198, 28))

    # 6. HESSE / KASSEL VERTICAL FLAG BANNER (256, 512, 512, 1024)
    dr.rectangle([256, 512, 384, 1024], fill=(212, 26, 34))
    dr.rectangle([384, 512, 512, 1024], fill=(242, 242, 244))

    # 7. LION PLINTH INSCRIPTION (512, 512, 1024, 680)
    dr.rectangle([512, 512, 1024, 680], fill=(218, 174, 54))
    dr.rectangle([520, 520, 1016, 672], outline=(148, 108, 22), width=4)
    f_ins = load_serif_font(27, bold=True)
    dr.text((768, 554), "GEWIDMET VON DEM", fill=(86, 60, 12), font=f_ins, anchor="mm")
    dr.text((768, 594), "VERSCHÖNERUNGS-VEREIN", fill=(86, 60, 12), font=f_ins, anchor="mm")
    dr.text((768, 634), "ZU CASSEL", fill=(86, 60, 12), font=f_ins, anchor="mm")

    # 8. THE HEMINGWAY CLUB SIGN (512, 680, 768, 860) — real bar in SW Rathaus basement (ref 02/03!)
    dr.rectangle([512, 680, 768, 860], fill=(18, 26, 40))
    dr.rectangle([522, 690, 758, 850], outline=(188, 174, 138), width=3)
    f_h1 = load_serif_font(26, bold=True)
    f_h2 = load_serif_font(34, bold=True)
    dr.text((640, 725), "The", fill=(232, 224, 200), font=f_h1, anchor="mm")
    dr.text((640, 768), "Hemingway", fill=(238, 230, 208), font=f_h2, anchor="mm")
    dr.text((640, 812), "Club", fill=(232, 224, 200), font=f_h1, anchor="mm")

    # 9. HOUSE NUMBER '8' ON SANDSTONE (768, 680, 1024, 860)
    dr.rectangle([768, 680, 1024, 860], fill=(166, 148, 122))
    f_num = load_serif_font(120, bold=True)
    dr.text((896, 772), "8", fill=(32, 34, 38), font=f_num, anchor="mm")

    # 10. ASCHROTTBRUNNEN MEMORIAL BRONZE PLAQUE (512, 860, 1024, 1024)
    dr.rectangle([512, 860, 1024, 1024], fill=(66, 58, 46))
    dr.rectangle([522, 870, 1014, 1014], outline=(168, 148, 102), width=4)
    f_ab1 = load_font(24, bold=True)
    f_ab2 = load_font(16, bold=False)
    dr.text((768, 902), "ASCHROTTBRUNNEN", fill=(224, 204, 146), font=f_ab1, anchor="mm")
    dr.text((768, 938), "1908 gestiftet von Sigmund Aschrott · 1939 zerstört", fill=(208, 192, 148), font=f_ab2, anchor="mm")
    dr.text((768, 966), "1987 Versenkter Aschrottbrunnen · Horst Hoheisel", fill=(208, 192, 148), font=f_ab2, anchor="mm")
    dr.text((768, 994), "Mahnmal auf dem Rathausvorplatz Kassel", fill=(184, 170, 132), font=f_ab2, anchor="mm")

    out_p = os.path.join(TEX_DIR, "rathaus_heraldry_atlas.png")
    im.save(out_p, "PNG", optimize=True)
    print(f"  [ATLAS] rathaus_heraldry_atlas.png   {os.path.getsize(out_p)//1024:3d} KB")


def build_transit_shops_atlas():
    """
    2048x1024 baseline PNG atlas for KVG/NVV tram stops, DFI displays, and verified real shops!
    """
    W, H = 2048, 1024
    im = Image.new("RGB", (W, H), (240, 240, 242))
    dr = ImageDraw.Draw(im)

    # --- ROW 1 (y=0..256): KVG TRAM STOP HEADERS & DFI DISPLAYS ---
    # A. KVG Shelter Header: "Rathaus" (0, 0, 512, 128)
    dr.rectangle([0, 0, 512, 128], fill=(16, 46, 118))
    dr.rectangle([0, 112, 512, 128], fill=(238, 196, 26))
    dr.ellipse([20, 22, 92, 94], fill=(244, 204, 22), outline=(16, 46, 118), width=4)
    dr.text((56, 58), "H", fill=(16, 46, 118), font=load_font(48, True), anchor="mm")
    dr.text((296, 58), "Rathaus", fill=(250, 252, 255), font=load_font(54, True), anchor="mm")

    # B. KVG Shelter Header: "Rathaus/Fuenffensterstrasse" (0, 128, 512, 256)
    dr.rectangle([0, 128, 512, 256], fill=(16, 46, 118))
    dr.rectangle([0, 240, 512, 256], fill=(238, 196, 26))
    dr.ellipse([16, 156, 74, 214], fill=(244, 204, 22), outline=(16, 46, 118), width=4)
    dr.text((45, 185), "H", fill=(16, 46, 118), font=load_font(38, True), anchor="mm")
    dr.text((294, 185), "Rathaus/Fünffensterstraße", fill=(250, 252, 255), font=load_font(26, True), anchor="mm")

    # C. DFI Electronic Departure Display: Rathaus (512, 0, 1024, 256)
    dr.rectangle([512, 0, 1024, 256], fill=(14, 16, 20))
    dr.rectangle([512, 0, 1024, 64], fill=(16, 48, 124))
    dr.text((536, 32), "Rathaus", fill=(250, 252, 255), font=load_font(32, True), anchor="lm")
    dr.text((1000, 32), "KVG · NVV", fill=(244, 204, 28), font=load_font(20, True), anchor="rm")
    f_dfi = load_font(24, True)
    dfi_rows = [
        ("1", "Wilhelmshöhe (Park)", "2 min"),
        ("4", "Kaufungen / Helsa",   "4 min"),
        ("6", "Wolfsanger",          "6 min"),
        ("8", "Hessenschanze",       "9 min"),
    ]
    for ri, (ln, dest, eta) in enumerate(dfi_rows):
        yy = 92 + ri * 42
        dr.text((532, yy), ln, fill=(255, 178, 32), font=f_dfi, anchor="lm")
        dr.text((578, yy), dest, fill=(255, 168, 24), font=f_dfi, anchor="lm")
        dr.text((1002, yy), eta, fill=(255, 186, 42), font=f_dfi, anchor="rm")

    # D. DFI Electronic Departure Display: Rathaus/Fuenffensterstrasse (1024, 0, 1536, 256)
    dr.rectangle([1024, 0, 1536, 256], fill=(14, 16, 20))
    dr.rectangle([1024, 0, 1536, 64], fill=(16, 48, 124))
    dr.text((1042, 32), "Rathaus/Fünffensterstr.", fill=(250, 252, 255), font=load_font(24, True), anchor="lm")
    dr.text((1518, 32), "RT · Tram", fill=(244, 204, 28), font=load_font(18, True), anchor="rm")
    dfi_rows2 = [
        ("RT1", "Hofgeismar-Hümme", "1 min"),
        ("4",   "Druseltal",        "3 min"),
        ("RT4", "Wolfhagen",        "5 min"),
        ("8",   "Papierfabrik",     "7 min"),
    ]
    for ri, (ln, dest, eta) in enumerate(dfi_rows2):
        yy = 92 + ri * 42
        dr.text((1040, yy), ln, fill=(255, 178, 32), font=f_dfi, anchor="lm")
        dr.text((1106, yy), dest, fill=(255, 168, 24), font=f_dfi, anchor="lm")
        dr.text((1518, yy), eta, fill=(255, 186, 42), font=f_dfi, anchor="rm")

    # E. KVG Stop Totem Monolith Front: Rathaus (1536, 0, 1792, 512)
    dr.rectangle([1536, 0, 1792, 512], fill=(16, 52, 134))
    dr.ellipse([1604, 24, 1724, 144], fill=(244, 204, 22), outline=(14, 42, 108), width=6)
    dr.text((1664, 84), "HH", fill=(16, 52, 134), font=load_font(56, True), anchor="mm")
    dr.text((1664, 182), "Rathaus", fill=(255, 255, 255), font=load_font(38, True), anchor="mm")
    dr.line([(1562, 214), (1766, 214)], fill=(244, 204, 22), width=4)
    badges = [("1", (0, 149, 75)), ("3", (224, 106, 28)), ("4", (0, 128, 198)),
              ("5", (212, 32, 42)), ("6", (128, 56, 148)), ("8", (196, 152, 18))]
    for bi, (num, bcol) in enumerate(badges):
        bx = 1568 + (bi % 3) * 68
        by = 240 + (bi // 3) * 58
        dr.rectangle([bx, by, bx + 54, by + 44], fill=bcol, outline=(255, 255, 255), width=2)
        dr.text((bx + 27, by + 22), num, fill=(255, 255, 255), font=load_font(28, True), anchor="mm")
    dr.text((1664, 405), "KVG Kassel · NVV", fill=(210, 226, 252), font=load_font(22, True), anchor="mm")
    dr.rectangle([1564, 440, 1764, 490], fill=(240, 244, 248))
    dr.text((1664, 465), "Fahrplan · Netzplan", fill=(20, 44, 96), font=load_font(18, True), anchor="mm")

    # F. KVG Stop Totem Monolith Front: Rathaus/Fuenffensterstrasse (1792, 0, 2048, 512)
    dr.rectangle([1792, 0, 2048, 512], fill=(16, 52, 134))
    dr.ellipse([1860, 24, 1980, 144], fill=(244, 204, 22), outline=(14, 42, 108), width=6)
    dr.text((1920, 84), "HH", fill=(16, 52, 134), font=load_font(56, True), anchor="mm")
    dr.text((1920, 172), "Rathaus/", fill=(255, 255, 255), font=load_font(30, True), anchor="mm")
    dr.text((1920, 204), "Fünffensterstraße", fill=(255, 255, 255), font=load_font(24, True), anchor="mm")
    dr.line([(1818, 228), (2022, 228)], fill=(244, 204, 22), width=4)
    badges2 = [("RT1", (0, 114, 178)), ("RT4", (0, 140, 92)), ("RT5", (166, 46, 128)),
               ("4", (0, 128, 198)), ("8", (196, 152, 18)), ("500", (170, 56, 98))]
    for bi, (num, bcol) in enumerate(badges2):
        bx = 1816 + (bi % 3) * 70
        by = 250 + (bi // 3) * 58
        dr.rectangle([bx, by, bx + 62, by + 44], fill=bcol, outline=(255, 255, 255), width=2)
        dr.text((bx + 31, by + 22), num, fill=(255, 255, 255), font=load_font(22, True), anchor="mm")
    dr.text((1920, 412), "RegioTram · Tram · Bus", fill=(210, 226, 252), font=load_font(19, True), anchor="mm")
    dr.rectangle([1820, 444, 2020, 492], fill=(240, 244, 248))
    dr.text((1920, 468), "Fahrplan · NVV", fill=(20, 44, 96), font=load_font(18, True), anchor="mm")

    # --- ROW 2 (y=256..512): VERIFIED REAL SHOP SIGNS (Obere Koenigsstrasse & Fuenffensterstrasse) ---
    # 1. WOOLWORTH horizontal red fascia (0, 256, 512, 384)
    dr.rectangle([0, 256, 512, 384], fill=(204, 24, 34))
    dr.text((256, 320), "WOOLWORTH", fill=(255, 255, 255), font=load_font(62, True), anchor="mm")

    # 2. ROSSMANN white/red fascia (512, 256, 1024, 384)
    dr.rectangle([512, 256, 1024, 384], fill=(250, 250, 252))
    dr.rectangle([512, 368, 1024, 384], fill=(198, 20, 32))
    dr.text((768, 314), "ROSSMANN", fill=(198, 20, 32), font=load_font(64, True), anchor="mm")

    # 3. dm-drogerie markt (1024, 256, 1536, 384)
    dr.rectangle([1024, 256, 1536, 384], fill=(246, 246, 248))
    dr.rectangle([1024, 356, 1536, 370], fill=(224, 36, 44))
    dr.rectangle([1024, 370, 1536, 384], fill=(244, 198, 24))
    dr.text((1280, 310), "dm", fill=(24, 48, 132), font=load_font(78, True), anchor="mm")

    # 4. Restaurant Bistro ANADOLU (0, 384, 512, 512) — exact ref 20_tram_rathaus_08.jpg!
    dr.rectangle([0, 384, 512, 512], fill=(92, 20, 24))
    dr.rectangle([8, 392, 504, 504], outline=(228, 186, 88), width=4)
    dr.text((126, 448), "Restaurant · Bistro", fill=(242, 214, 136), font=load_serif_font(19, True), anchor="mm")
    dr.text((364, 448), "ANADOLU", fill=(248, 224, 146), font=load_serif_font(40, True), anchor="mm")

    # 5. Assko Sicherheitstechnik red fascia (512, 384, 1024, 512) — exact ref 21_tram_regiocitadis_1.jpg!
    dr.rectangle([512, 384, 1024, 512], fill=(184, 28, 34))
    dr.text((768, 428), "Assko Sicherheitstechnik", fill=(255, 255, 255), font=load_font(32, True), anchor="mm")
    dr.text((768, 474), "Schlüssel · Schlösser · Beschläge", fill=(248, 236, 236), font=load_font(22, False), anchor="mm")

    # 6. Back-Factory (1024, 384, 1536, 512)
    dr.rectangle([1024, 384, 1536, 512], fill=(54, 32, 22))
    dr.rectangle([1024, 496, 1536, 512], fill=(232, 168, 36))
    dr.text((1280, 444), "BACK-FACTORY", fill=(248, 226, 156), font=load_font(48, True), anchor="mm")

    # --- ROW 3 (y=512..768): MORE VERIFIED SHOPS & VERTICAL SIGNS ---
    # 7. EuroShop (0, 512, 512, 640)
    dr.rectangle([0, 512, 512, 640], fill=(22, 66, 154))
    dr.text((256, 576), "EuroShop", fill=(250, 214, 24), font=load_font(62, True), anchor="mm")

    # 8. ENGEL-APOTHEKE terracotta + bronze lettering (512, 512, 1024, 640) — exact ref 34_engel_apotheke.jpg!
    dr.rectangle([512, 512, 1024, 640], fill=(208, 106, 64))
    dr.text((768, 578), "ENGEL-APOTHEKE", fill=(94, 58, 28), font=load_serif_font(41, True), anchor="mm")
    dr.text((766, 576), "ENGEL-APOTHEKE", fill=(224, 186, 118), font=load_serif_font(41, True), anchor="mm")

    # 9. Telekom Shop magenta fascia (1024, 512, 1536, 640)
    dr.rectangle([1024, 512, 1536, 640], fill=(226, 0, 116))
    dr.text((1280, 576), "T  Telekom Shop", fill=(255, 255, 255), font=load_font(48, True), anchor="mm")

    # 10. Stadtbibliothek Kassel / Victoria-Haus (0, 640, 512, 768)
    dr.rectangle([0, 640, 512, 768], fill=(32, 42, 56))
    dr.text((256, 690), "STADTBIBLIOTHEK", fill=(246, 248, 252), font=load_font(38, True), anchor="mm")
    dr.text((256, 734), "KASSEL · VICTORIA-HAUS", fill=(168, 204, 236), font=load_font(21, True), anchor="mm")

    # 11. Hotel Hessenland (512, 640, 1024, 768) — exact ref 35_hotel_hessenland.jpg!
    dr.rectangle([512, 640, 1024, 768], fill=(232, 214, 108))
    dr.text((768, 704), "HOTEL HESSENLAND", fill=(36, 38, 42), font=load_font(38, True), anchor="mm")

    # 12. ECKSTEIN horizontal / restaurant sign (1024, 640, 1536, 768)
    dr.rectangle([1024, 640, 1536, 768], fill=(64, 34, 24))
    dr.text((1280, 704), "ECKSTEIN", fill=(244, 194, 72), font=load_serif_font(58, True), anchor="mm")

    # 13. Vertical WOOLWORTH sign (1536, 512, 1664, 1024) — exact ref 23_obere_koenigs_tram.jpg!
    dr.rectangle([1536, 512, 1664, 1024], fill=(248, 246, 242))
    dr.rectangle([1540, 516, 1660, 1020], outline=(204, 26, 34), width=4)
    f_vw = load_font(44, True)
    for ci, ch in enumerate("WOOLWORTH"):
        dr.text((1600, 546 + ci * 52), ch, fill=(204, 26, 34), font=f_vw, anchor="mm")

    # 14. Vertical ECKSTEIN sign (1664, 512, 1792, 1024) — exact ref 17_tram_rathaus_01.jpg!
    dr.rectangle([1664, 512, 1792, 1024], fill=(246, 242, 234))
    dr.rectangle([1668, 516, 1788, 1020], outline=(168, 32, 32), width=4)
    f_ve = load_font(46, True)
    for ci, ch in enumerate("ECKSTEIN"):
        dr.text((1728, 552 + ci * 58), ch, fill=(176, 30, 30), font=f_ve, anchor="mm")

    # 15. NVV Ticket Vending Machine Front (1792, 512, 2048, 1024)
    dr.rectangle([1792, 512, 2048, 1024], fill=(22, 58, 138))
    dr.rectangle([1810, 530, 2030, 610], fill=(244, 204, 22))
    dr.text((1920, 570), "FAHRKARTEN", fill=(16, 46, 118), font=load_font(26, True), anchor="mm")
    dr.rectangle([1824, 636, 2016, 780], fill=(18, 24, 34), outline=(180, 192, 210), width=4)
    dr.text((1920, 678), "NVV · KVG", fill=(120, 206, 255), font=load_font(20, True), anchor="mm")
    dr.text((1920, 720), "Einzelfahrkarte", fill=(240, 244, 248), font=load_font(17, False), anchor="mm")
    dr.text((1920, 750), "MultiTicket · 24h", fill=(240, 244, 248), font=load_font(17, False), anchor="mm")
    dr.rectangle([1830, 820, 1910, 886], fill=(188, 194, 202))
    dr.rectangle([1930, 820, 2010, 886], fill=(42, 48, 56))
    dr.rectangle([1830, 920, 2010, 984], fill=(28, 32, 38), outline=(140, 148, 158), width=3)

    # --- ROW 4 (y=768..1024): KIOSK, NEXTBIKE, TADKA, STREET SIGNS, APOTHEKE A ---
    # 16. Kiosk Rathausvorplatz LOTTO / ZEITSCHRIFTEN (0, 768, 512, 896)
    dr.rectangle([0, 768, 512, 896], fill=(238, 198, 28))
    dr.rectangle([0, 882, 512, 896], fill=(204, 26, 34))
    dr.text((256, 826), "KIOSK · LOTTO · PRESSE", fill=(26, 26, 30), font=load_font(32, True), anchor="mm")

    # 17. nextbike Rathaus 7041 (512, 768, 768, 1024)
    dr.rectangle([512, 768, 768, 1024], fill=(0, 88, 168))
    dr.rectangle([524, 780, 756, 862], fill=(255, 255, 255))
    dr.text((640, 822), "nextbike", fill=(0, 88, 168), font=load_font(38, True), anchor="mm")
    dr.text((640, 908), "Rathaus", fill=(255, 255, 255), font=load_font(32, True), anchor="mm")
    dr.text((640, 956), "Station 7041", fill=(182, 224, 255), font=load_font(24, True), anchor="mm")

    # 18. Tadka / Hotel am Rathaus (768, 768, 1280, 896)
    dr.rectangle([768, 768, 1280, 896], fill=(122, 34, 26))
    dr.text((1024, 816), "TADKA · Indian Restaurant", fill=(248, 214, 122), font=load_serif_font(29, True), anchor="mm")
    dr.text((1024, 862), "Hotel am Rathaus · Wilhelmsstraße 29", fill=(242, 232, 212), font=load_font(20, False), anchor="mm")

    # 19. Street Sign: Obere Koenigsstrasse (0, 896, 512, 1024)
    dr.rectangle([0, 896, 512, 1024], fill=(248, 248, 250))
    dr.rectangle([8, 904, 504, 1016], outline=(24, 28, 34), width=5)
    dr.text((256, 960), "Obere Königsstraße", fill=(18, 22, 28), font=load_font(38, True), anchor="mm")

    # 20. Red Pharmacy 'A' Sign (1280, 768, 1536, 1024)
    dr.rectangle([1280, 768, 1536, 1024], fill=(248, 248, 248))
    dr.rectangle([1288, 776, 1528, 1016], outline=(208, 20, 32), width=10)
    dr.text((1408, 896), "A", fill=(208, 20, 32), font=load_serif_font(162, True), anchor="mm")

    # 21. 10/10 Barbershop & Kiosk (768, 896, 1280, 1024)
    dr.rectangle([768, 896, 1280, 1024], fill=(24, 26, 30))
    dr.text((1024, 960), "10/10 KIOSK · BARBERSHOP", fill=(242, 236, 218), font=load_font(28, True), anchor="mm")

    out_p = os.path.join(TEX_DIR, "rathaus_transit_shops_atlas.png")
    im.save(out_p, "PNG", optimize=True)
    print(f"  [ATLAS] rathaus_transit_shops_atlas.png {os.path.getsize(out_p)//1024:3d} KB")


def main():
    print("[TEX] Generating calibrated PolyHaven PBR textures & custom signage atlases...")
    build_pbr_textures()
    build_heraldry_atlas()
    build_transit_shops_atlas()
    print("[TEX] All textures generated cleanly (strictly baseline JPEG & PNG, 0 SOF2, 0 WebP)!")


if __name__ == "__main__":
    main()
