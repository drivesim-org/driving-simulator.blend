#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Texture generator for Baunatal Red-Zone Z5 (ZOB v11 & Stadtmitte Core).
Generates strictly baseline JPEG and PNG textures (0 WebP, 0 SOF2 progressive JPEG,
0 Cyrillic anywhere):
  1. z5_parkhaus_asphalt_deck.jpg   - weathered open-air asphalt rooftop parking deck
  2. z5_parkhaus_concrete_panel.jpg - bright white precast concrete parapet panels with vertical joints
  3. z5_parkhaus_ramp_signs.png     - 1.8m clearance circle sign + blue 2 Std. Parkscheibe sign
  4. z5_kundenzentrum_transom.png   - Kundenzentrum HLB glass header + teal/blue arrows
  5. z5_formhecke_leaf.jpg          - dense architectural trimmed boxwood/hornbeam hedge foliage
  6. z5_standing_seam_bluegrey.jpg  - light blue-grey standing-seam metal pitched roof (Visviva/Ladenpassage)
  7. z5_garage_door_steel.jpg       - ribbed galvanized steel garage door (GarageDoorSteelDE)
  8. z5_paver_medium_grey.jpg       - authentic weathered medium-grey interlocking concrete pavers
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _font(sz, bold=True):
    cands = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for p in cands:
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _save_jpg(im, name, q=84):
    out = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(out, "JPEG", quality=q, optimize=False, progressive=False)
    print(f"  [Z5 TEX] {name:34s} {im.size[0]}x{im.size[1]} ({os.path.getsize(out)//1024} KB)")
    return out


def _save_png(im, name):
    out = os.path.join(TEX_DIR, name)
    im.save(out, "PNG", optimize=True)
    print(f"  [Z5 TEX] {name:34s} {im.size[0]}x{im.size[1]} ({os.path.getsize(out)//1024} KB)")
    return out


def gen_parkhaus_asphalt_deck():
    """Weathered dark-medium grey open-air asphalt rooftop parking deck (matches sat 95m)."""
    W, H = 512, 512
    rng = np.random.default_rng(51101)
    base = np.full((H, W, 3), [104.0, 106.0, 110.0], dtype=np.float32)

    low = rng.normal(0.0, 9.5, (H // 16, W // 16)).astype(np.float32)
    low = np.asarray(
        Image.fromarray(np.clip(low + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) - 128.0
    med = rng.normal(0.0, 6.5, (H // 4, W // 4)).astype(np.float32)
    med = np.asarray(
        Image.fromarray(np.clip(med + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) - 128.0
    fine = rng.normal(0.0, 8.0, (H, W)).astype(np.float32)
    tint = rng.normal(0.0, 2.0, (H, W, 3)).astype(np.float32)

    arr = np.clip(base + low[:, :, None] * 0.72 + med[:, :, None] * 0.58 + fine[:, :, None] + tint, 52, 162).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(im)
    # Subtle expansion joints across deck
    for sx in (0, 256):
        dr.line((sx, 0, sx, H), fill=(72, 74, 78), width=2)
    return _save_jpg(im, "z5_parkhaus_asphalt_deck.jpg", q=84)


def gen_parkhaus_concrete_panel():
    """Bright white-grey smooth precast concrete parapet panels with vertical joints (step_632_shot_1..3)."""
    W, H = 512, 512
    rng = np.random.default_rng(51102)
    base = np.full((H, W, 3), [214.0, 216.0, 217.0], dtype=np.float32)

    low = rng.normal(0.0, 6.0, (H // 16, W // 16)).astype(np.float32)
    low = np.asarray(
        Image.fromarray(np.clip(low + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) - 128.0
    fine = rng.normal(0.0, 3.2, (H, W)).astype(np.float32)
    # Slight rain-streak darkening near top coping edge
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    streak = -10.0 * np.exp(-ys * 9.0) * (0.5 + 0.5 * np.sin(np.linspace(0, 24 * math.pi, W)[None, :]))
    arr = np.clip(base + low[:, :, None] * 0.65 + fine[:, :, None] + streak[:, :, None], 145, 240).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(im)
    # Vertical precast panel expansion joints every 256 px
    for jx in (0, 256):
        dr.line((jx, 0, jx, H), fill=(116, 120, 124), width=3)
        dr.line((jx + 3, 0, jx + 3, H), fill=(232, 234, 236), width=2)
    # Tie-rod holes
    for hx in (64, 192, 320, 448):
        for hy in (128, 384):
            dr.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), fill=(158, 162, 166))
    return _save_jpg(im, "z5_parkhaus_concrete_panel.jpg", q=86)


def gen_parkhaus_ramp_signs():
    """Atlas for south-central City-Parkhaus ramp signs (step_632_shot_2):
      - Left half  [0..512, 0..512]: StVO 265 red-ring '1.8m' height clearance circle sign
      - Right half [512..1024, 0..512]: White German parking sign with blue Parkscheibe + '2 Std. / Mo - Fr 08:00 - 18:00 im gesamten Parkhaus'
    """
    W, H = 1024, 512
    im = Image.new("RGBA", (W, H), (242, 244, 246, 255))
    dr = ImageDraw.Draw(im)

    # Left half: StVO 265 1.8m circular height clearance sign on crisp white circular disc
    cx, cy, r = 256, 256, 232
    dr.rectangle((0, 0, 512, 512), fill=(242, 244, 246, 255))
    dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(208, 26, 28, 255))
    r_in = 176
    dr.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), fill=(248, 249, 250, 255))
    # Top and bottom black triangular height arrows
    dr.polygon([(cx - 34, cy - 166), (cx + 34, cy - 166), (cx, cy - 114)], fill=(20, 22, 26, 255))
    dr.polygon([(cx - 34, cy + 166), (cx + 34, cy + 166), (cx, cy + 114)], fill=(20, 22, 26, 255))
    dr.text((cx - 122, cy - 58), "1.8m", fill=(18, 20, 24, 255), font=_font(98, bold=True))

    # Right half: White rectangular parking disc regulation plaque (step_632_shot_2 exact!)
    rx0, ry0, rx1, ry1 = 528, 16, 1008, 496
    dr.rectangle((rx0, ry0, rx1, ry1), fill=(246, 247, 248, 255), outline=(42, 46, 52, 255), width=8)
    # Blue Parkscheibe icon (top-left of plaque)
    px0, py0, px1, py1 = 556, 44, 712, 236
    dr.rectangle((px0, py0, px1, py1), fill=(18, 76, 174, 255))
    # White circular dial inside Parkscheibe
    dr.pieslice((px0 + 18, py0 + 20, px1 - 18, py0 + 140), 210, 330, fill=(248, 250, 252, 255))
    dr.polygon([(px0 + 78, py0 + 74), (px0 + 66, py0 + 36), (px0 + 90, py0 + 36)], fill=(18, 76, 174, 255))
    dr.rectangle((px0 + 44, py0 + 148, px1 - 44, py1 - 14), outline=(248, 250, 252, 255), width=6)
    dr.text((px0 + 58, py0 + 150), "P", fill=(248, 250, 252, 255), font=_font(58, bold=True))
    # "2 Std." next to Parkscheibe
    dr.text((734, 96), "2 Std.", fill=(24, 28, 34, 255), font=_font(76, bold=True))
    # Regulation hours text below
    dr.text((642, 258), "Mo - Fr", fill=(22, 26, 32, 255), font=_font(54, bold=True))
    dr.text((572, 320), "08:00 - 18:00", fill=(22, 26, 32, 255), font=_font(52, bold=True))
    dr.text((590, 382), "im gesamten", fill=(22, 26, 32, 255), font=_font(48, bold=True))
    dr.text((636, 434), "Parkhaus", fill=(22, 26, 32, 255), font=_font(48, bold=True))

    return _save_png(im.convert("RGB"), "z5_parkhaus_ramp_signs.png")


def gen_kundenzentrum_transom():
    """Authentic RGBA alpha-cut vinyl decal atlas for 'Kundenzentrum HLB' lettering, NVV harpoon
    arrows & A4 notices (1:1 02_booth_closeup_sw.png, 03_booth_closeup_se.png & step_530_shot_3):
      - [0..1024,  0..176]:  100% transparent glass alpha w/ cut-vinyl 'Kundenzen' (0..512) +
                             'trum' & slanted HLB logo w/ solid red upward arrow/triangle (512..1024)
      - [0..512,  176..368]: Transparent alpha w/ 2 crisp white/pale-cyan A4 info notice sheets
      - [0..512,  368..512]: Official 2-arrow NVV harpoon logo (green top <- + blue bottom -> w/ NVV)
      - [512..1024,176..512]: 4 authentic single-barbed NVV harpoon arrows:
          * [180..256]: Emerald-teal single-barbed left harpoon arrow (top barb only, flat bottom)
          * [260..344]: Bright mint-cyan single-barbed left harpoon arrow (top barb only, flat bottom)
          * [348..420]: Deep royal-blue thin single-barbed right harpoon arrow (flat top, bottom barb)
          * [424..508]: Bright azure-blue single-barbed right harpoon arrow (flat top, bottom barb)
    """
    W, H = 1024, 512
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # 1. Top band [0..176]: Pure alpha-cut white vinyl 'Kundenzen' (0..512) | 'trum  HLB' (512..1024)
    #    Drawn at 2x supersampling & sheared for authentic condensed lettering + italic HLB logo!
    hdr = Image.new("RGBA", (W * 2, 176 * 2), (0, 0, 0, 0))
    hdr_dr = ImageDraw.Draw(hdr)
    f_kz = _font(154, bold=True)
    # Slightly condensed white cut-vinyl 'Kundenzentrum' with subtle dark edge drop for crispness
    txt_tmp = Image.new("RGBA", (1800, 260), (0, 0, 0, 0))
    tdr = ImageDraw.Draw(txt_tmp)
    tdr.text((20, 44), "Kundenzen", fill=(248, 251, 255, 255), font=f_kz, stroke_width=2, stroke_fill=(248, 251, 255, 255))
    kz_left = txt_tmp.crop((0, 0, 1060, 260)).resize((956, 268), Image.Resampling.LANCZOS)
    hdr.alpha_composite(kz_left, (42, 46))

    txt_tmp2 = Image.new("RGBA", (900, 260), (0, 0, 0, 0))
    tdr2 = ImageDraw.Draw(txt_tmp2)
    tdr2.text((16, 44), "trum", fill=(248, 251, 255, 255), font=f_kz, stroke_width=2, stroke_fill=(248, 251, 255, 255))
    kz_right = txt_tmp2.crop((0, 0, 520, 260)).resize((448, 268), Image.Resampling.LANCZOS)
    hdr.alpha_composite(kz_right, (1048, 46))

    # Authentic slanted HLB (Hessische Landesbahn) logo:
    # Italic bold dark-charcoal 'H' and 'B' with crisp white outline, flanking central 'L' whose vertical
    # stem is a bold red upward arrow / roof triangle rising above the letters!
    hlb = Image.new("RGBA", (540, 320), (0, 0, 0, 0))
    hlb_dr = ImageDraw.Draw(hlb)
    f_hlb = _font(156, bold=True)
    # White outer contour + dark charcoal letter bodies for H, L, B
    for ox, oy in ((-7, 0), (7, 0), (0, -7), (0, 7), (-5, -5), (5, -5), (-5, 5), (5, 5)):
        hlb_dr.text((52 + ox, 106 + oy), "H", fill=(246, 248, 250, 255), font=f_hlb)
        hlb_dr.text((196 + ox, 106 + oy), "L", fill=(246, 248, 250, 255), font=f_hlb)
        hlb_dr.text((302 + ox, 106 + oy), "B", fill=(246, 248, 250, 255), font=f_hlb)
    # White contour behind solid red HLB upward arrow / triangle over L
    red_arrow_outer = [
        (246, 20), (356, 118), (300, 118), (300, 224), (322, 224), (322, 262),
        (196, 262), (196, 118), (140, 118),
    ]
    hlb_dr.polygon(red_arrow_outer, fill=(246, 248, 250, 255))
    hlb_dr.text((52, 106), "H", fill=(24, 28, 32, 255), font=f_hlb)
    hlb_dr.text((302, 106), "B", fill=(24, 28, 32, 255), font=f_hlb)
    # Solid HLB signal-red upward triangle/arrow integrated into central 'L'
    hlb_dr.polygon([
        (246, 32), (338, 112), (274, 112), (274, 226), (314, 226), (314, 252),
        (208, 252), (208, 112), (156, 112),
    ], fill=(216, 32, 36, 255))
    # Shear italic ~12 deg forward slant
    hlb_it = hlb.transform((560, 320), Image.Transform.AFFINE, (1.0, 0.21, -38.0, 0.0, 1.0, 0.0), Image.Resampling.BICUBIC)
    hdr.alpha_composite(hlb_it, (1482, 16))
    im.alpha_composite(hdr.resize((W, 176), Image.Resampling.LANCZOS), (0, 0))

    # 2. Mid-left [0..512, 180..364]: 2 small A4 info notice posters side-by-side (Row 3 Col 1!)
    for nx0 in (36, 210):
        ny0, nx1, ny1 = 186, nx0 + 146, 360
        dr.rectangle((nx0, ny0, nx1, ny1), fill=(214, 226, 224, 255), outline=(136, 152, 152, 255), width=3)
        dr.rectangle((nx0 + 10, ny0 + 10, nx1 - 10, ny0 + 72), fill=(62, 86, 82, 255))
        dr.rectangle((nx0 + 10, ny0 + 82, nx1 - 34, ny0 + 92), fill=(42, 68, 70, 255))
        for ly in range(ny0 + 102, ny1 - 22, 13):
            dr.rectangle((nx0 + 10, ly, nx1 - 16, ly + 5), fill=(94, 110, 112, 255))
        dr.rectangle((nx0 + 10, ny1 - 18, nx1 - 10, ny1 - 7), fill=(34, 108, 100, 255))

    # 3. Bottom-left [0..512, 372..508]: Compact 2-arrow official NVV harpoon logo (for South Clerestory!)
    #    Top emerald-green left-pointing single-barbed harpoon arrow + bottom royal-blue right-pointing harpoon arrow
    dr.polygon([(56, 428), (124, 382), (124, 404), (376, 404), (376, 428)], fill=(36, 166, 126, 255))
    dr.polygon([(118, 444), (442, 444), (374, 494), (374, 470), (118, 470)], fill=(22, 114, 204, 255))

    # 4. Bottom-right [512..1024, 176..512]: 4 Authentic Single-Barbed NVV Harpoon Arrows (Comment #30!)
    #    - Band A [y = 184..252]: Emerald-teal single-barbed LEFT harpoon (flat bottom, top barb only!)
    dr.polygon([
        (566, 240),   # left sharp tip on flat bottom line
        (632, 192),   # top-only 42-deg barb apex
        (632, 215),   # inner step down to horizontal shaft
        (986, 215),   # top-right of shaft
        (986, 240),   # bottom-right of shaft (flat bottom!)
    ], fill=(32, 156, 132, 255))

    #    - Band B [y = 262..342]: Bright mint-cyan single-barbed LEFT harpoon (flat bottom, top barb only!)
    dr.polygon([
        (606, 332),   # left sharp tip on flat bottom line
        (676, 270),   # top-only barb apex
        (676, 298),   # inner step down to thicker horizontal shaft
        (884, 298),   # top-right of shaft
        (884, 332),   # bottom-right of shaft (flat bottom!)
    ], fill=(154, 236, 228, 255))

    #    - Band C [y = 352..416]: Deep royal-blue thin single-barbed RIGHT harpoon (flat top, bottom barb only!)
    dr.polygon([
        (548, 368),   # top-left of shaft (flat top!)
        (968, 368),   # right sharp tip on flat top line
        (908, 408),   # bottom-only barb apex
        (908, 386),   # inner step up to horizontal shaft
        (548, 386),   # bottom-left of shaft
    ], fill=(24, 78, 182, 255))

    #    - Band D [y = 426..504]: Bright azure-blue single-barbed RIGHT harpoon (flat top, bottom barb only!)
    dr.polygon([
        (556, 440),   # top-left of shaft (flat top!)
        (958, 440),   # right sharp tip on flat top line
        (890, 496),   # bottom-only barb apex
        (890, 470),   # inner step up to horizontal shaft
        (556, 470),   # bottom-left of shaft
    ], fill=(24, 134, 216, 255))

    return _save_png(im, "z5_kundenzentrum_transom.png")


def gen_galv_spangle_panel():
    """Hot-dip galvanized zinc spangle cassette texture for Kundenzentrum projecting entrance canopy (#27)."""
    W, H = 256, 256
    rng = np.random.default_rng(51129)
    # Voronoi-like crystalline zinc spangle cells + brushed galvanized sheen
    nc = 110
    cx = rng.uniform(0, W, nc).astype(np.float32)
    cy = rng.uniform(0, H, nc).astype(np.float32)
    cval = rng.normal(164.0, 14.5, nc).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    best_d = np.full((H, W), 1e9, dtype=np.float32)
    spangle = np.full((H, W), 164.0, dtype=np.float32)
    for k in range(nc):
        dx = np.abs(xx - cx[k])
        dx = np.minimum(dx, W - dx)
        dy = np.abs(yy - cy[k])
        dy = np.minimum(dy, H - dy)
        d2 = dx * dx + dy * dy
        m = d2 < best_d
        best_d = np.where(m, d2, best_d)
        spangle = np.where(m, cval[k], spangle)
    fine = rng.normal(0.0, 4.5, (H, W)).astype(np.float32)
    val = spangle + fine
    rgb = np.stack([
        np.clip(val * 0.96, 108, 214),
        np.clip(val * 0.99, 112, 218),
        np.clip(val * 1.03, 116, 224),
    ], axis=-1).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB").filter(ImageFilter.GaussianBlur(radius=0.45))
    return _save_jpg(im, "z5_galv_spangle_panel.jpg", q=85)


def gen_herringbone_grey_paver():
    """Authentic German 20x10 cm weathered warm brownish-taupe / earthy-grey herringbone concrete pavers
    (Fischgraet-Verbundsteinpflaster, mean sRGB ~ (122, 114, 104), 1.6m x 1.6m tile = 512x512 px) + normal map."""
    W, H = 512, 512
    rng = np.random.default_rng(51112)
    U = 32
    N = W // U
    brick_id = -np.ones((N, N), dtype=np.int32)
    bid = 0
    pattern_4x4 = [
        (0, 0, True),
        (1, 1, True),
        (2, 2, True),
        (3, 3, True),
        (1, 0, False),
        (2, 1, False),
        (3, 2, False),
        (0, 3, False),
    ]
    for br in range(0, N, 4):
        for bc in range(0, N, 4):
            for dr_b, dc_b, is_h in pattern_4x4:
                r0 = (br + dr_b) % N
                c0 = (bc + dc_b) % N
                r1 = r0 if is_h else (r0 + 1) % N
                c1 = (c0 + 1) % N if is_h else c0
                brick_id[r0, c0] = bid
                brick_id[r1, c1] = bid
                bid += 1

    id_px = np.repeat(np.repeat(brick_id, U, axis=0), U, axis=1)
    shades = rng.normal(127.0, 6.8, size=(bid + 2,)).astype(np.float32)
    tints_r = rng.normal(8.0, 2.0, size=(bid + 2,)).astype(np.float32)
    tints_g = rng.normal(0.2, 1.4, size=(bid + 2,)).astype(np.float32)
    tints_b = rng.normal(-9.8, 2.0, size=(bid + 2,)).astype(np.float32)

    same_l = id_px == np.roll(id_px, 2, axis=1)
    same_r = id_px == np.roll(id_px, -2, axis=1)
    same_u = id_px == np.roll(id_px, 2, axis=0)
    same_d = id_px == np.roll(id_px, -2, axis=0)
    is_joint = ~(same_l & same_r & same_u & same_d)

    same_l4 = id_px == np.roll(id_px, 4, axis=1)
    same_r4 = id_px == np.roll(id_px, -4, axis=1)
    same_u4 = id_px == np.roll(id_px, 4, axis=0)
    same_d4 = id_px == np.roll(id_px, -4, axis=0)
    is_chamfer = (~is_joint) & (~(same_l4 & same_r4 & same_u4 & same_d4))

    # Subtle macro footpath weathering patina (periodic bicubic)
    low = rng.normal(0.0, 5.0, (H // 16, W // 16)).astype(np.float32)
    low = np.asarray(
        Image.fromarray(np.clip(low + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) - 128.0
    grain = rng.normal(0.0, 4.6, (H, W)).astype(np.float32)
    val = shades[id_px] + low * 0.65 + grain
    val = np.where(is_chamfer, val - 8.5, val)

    r_ch = np.where(is_joint, 66.0 + grain * 0.4, val + tints_r[id_px])
    g_ch = np.where(is_joint, 61.0 + grain * 0.4, val + tints_g[id_px])
    b_ch = np.where(is_joint, 54.0 + grain * 0.4, val + tints_b[id_px])

    rgb = np.stack([
        np.clip(r_ch, 38, 168),
        np.clip(g_ch, 36, 160),
        np.clip(b_ch, 32, 150),
    ], axis=-1).astype(np.uint8)
    diff_p = _save_jpg(Image.fromarray(rgb, "RGB"), "z5_herringbone_grey_paver.jpg", q=86)

    h_map = np.where(is_joint, 0.15, np.where(is_chamfer, 0.62, 1.0)).astype(np.float32)
    h_map += rng.normal(0.0, 0.035, (H, W)).astype(np.float32)
    dx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 2.4
    dy = (np.roll(h_map, 1, axis=0) - np.roll(h_map, -1, axis=0)) * 2.4
    nz = np.ones_like(h_map)
    nlen = np.sqrt(dx * dx + dy * dy + nz * nz)
    nor = np.stack([
        np.clip((-dx / nlen * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((dy / nlen * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz / nlen * 0.5 + 0.5) * 255.0, 128, 255),
    ], axis=-1).astype(np.uint8)
    _save_jpg(Image.fromarray(nor, "RGB"), "z5_herringbone_grey_paver_nor.jpg", q=86)
    return diff_p


def gen_nf_dark_red_klinker():
    """Clean deep red-brown German NF Klinker brick PBR texture (2.0m x 2.0m tile = 512x512 px,
    8 stretcher bricks x 24 courses, ZERO repeating black charred polka-dot speckles!)."""
    W, H = 512, 512
    rng = np.random.default_rng(51125)
    n_cols = 8
    n_rows = 24
    bw = W // n_cols  # 64 px = 25 cm (24cm brick + 1cm mortar)
    ys = np.arange(H, dtype=np.float32)
    xs = np.arange(W, dtype=np.float32)
    row_f = ys * (n_rows / float(H))
    row_idx = np.floor(row_f).astype(np.int32)
    in_h_joint = (row_f - row_idx) < (2.4 / (H / float(n_rows)))

    # Running stretcher bond (half-brick offset on odd courses)
    x_shift = np.where((row_idx[:, None] % 2) == 1, (xs[None, :] + bw * 0.5) % W, xs[None, :])
    col_idx = (x_shift // bw).astype(np.int32)
    x_in_brick = x_shift - col_idx * bw
    in_v_joint = (x_in_brick < 2.6) | (x_in_brick > (bw - 1.2))
    is_joint = in_h_joint[:, None] | in_v_joint

    # Clean natural Hessian red-brown Klinker per-brick shades (tight realistic range, zero black dots!)
    b_r = rng.normal(124.0, 5.5, size=(n_rows, n_cols)).astype(np.float32)
    b_g = rng.normal(63.0, 3.6, size=(n_rows, n_cols)).astype(np.float32)
    b_b = rng.normal(48.0, 3.2, size=(n_rows, n_cols)).astype(np.float32)
    # Correlate G & B slightly with R so warmer/darker bricks stay in same natural clay hue family
    delta = (b_r - 124.0) * 0.42
    b_g += delta
    b_b += delta * 0.78

    low = rng.normal(0.0, 3.8, (H // 16, W // 16)).astype(np.float32)
    low = np.asarray(
        Image.fromarray(np.clip(low + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) - 128.0
    grain = rng.normal(0.0, 3.4, (H, W)).astype(np.float32)

    rr = b_r[row_idx[:, None], col_idx] + low * 0.7 + grain
    gg = b_g[row_idx[:, None], col_idx] + low * 0.5 + grain * 0.8
    bb = b_b[row_idx[:, None], col_idx] + low * 0.4 + grain * 0.7

    # Weathered dark grey-brown recessed mortar joints
    rr = np.where(is_joint, 78.0 + grain * 0.5, rr)
    gg = np.where(is_joint, 71.0 + grain * 0.5, gg)
    bb = np.where(is_joint, 65.0 + grain * 0.5, bb)

    rgb = np.stack([
        np.clip(rr, 48, 164),
        np.clip(gg, 34, 112),
        np.clip(bb, 28, 98),
    ], axis=-1).astype(np.uint8)
    diff_p = _save_jpg(Image.fromarray(rgb, "RGB"), "z5_nf_dark_red_klinker.jpg", q=86)

    # Matching tangent-space normal map
    h_map = np.where(is_joint, 0.20, 1.0).astype(np.float32)
    h_map += rng.normal(0.0, 0.03, (H, W)).astype(np.float32)
    dx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 2.2
    dy = (np.roll(h_map, 1, axis=0) - np.roll(h_map, -1, axis=0)) * 2.2
    nz = np.ones_like(h_map)
    nlen = np.sqrt(dx * dx + dy * dy + nz * nz)
    nor = np.stack([
        np.clip((-dx / nlen * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((dy / nlen * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz / nlen * 0.5 + 0.5) * 255.0, 128, 255),
    ], axis=-1).astype(np.uint8)
    _save_jpg(Image.fromarray(nor, "RGB"), "z5_nf_dark_red_klinker_nor.jpg", q=86)
    return diff_p


def gen_bue_signal_atlas():
    """Atlas for KVG tram crossing monitoring signals Bue 16/17 & triangular '4' sign (08 & 10 refs):
      - Left  [0..256,   0..512]: White 'Bue / 16/17' rectangular mast plate
      - Mid   [256..640, 0..512]: Bright signal-yellow bordered shield w/ medium-dark grey face,
                                  dark upper lamp housing & large glowing amber-yellow lower aspect
      - Right [640..1024,0..512]: White-bordered black triangle w/ white '4' topper sign
    """
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (28, 30, 34))
    dr = ImageDraw.Draw(im)

    # 1. Left [0..256]: White 'Bue / 16/17' mast plate (mapped UV 0.01..0.24 x 0.03..0.97)
    dr.rectangle((10, 15, 246, 497), fill=(242, 244, 246), outline=(36, 38, 42), width=10)
    dr.text((64, 98), "Bu", fill=(20, 22, 26), font=_font(92, bold=True))
    dr.ellipse((142, 82, 156, 96), fill=(20, 22, 26))
    dr.ellipse((166, 82, 180, 96), fill=(20, 22, 26))
    dr.text((28, 286), "16/17", fill=(20, 22, 26), font=_font(66, bold=True))

    # 2. Mid [256..640]: Bue 16/17 tram signal head (mapped UV 0.265..0.610 x 0.03..0.97 -> px 271..625 x 15..497)
    # Bold bright signal-yellow outer border frame (width ~ 18 px, sRGB=(242, 192, 24)) enclosing medium-dark grey face (68, 72, 78)
    sx0, sy0, sx1, sy1 = 270, 14, 626, 498
    bw = 18
    dr.rounded_rectangle((sx0, sy0, sx1, sy1), radius=18, fill=(242, 192, 24), outline=(184, 142, 14), width=2)
    dr.rounded_rectangle((sx0 + bw, sy0 + bw, sx1 - bw, sy1 - bw), radius=10, fill=(68, 72, 78), outline=(44, 47, 52), width=3)

    # Upper dark hooded lamp housing (dark recessed upper aspect chamber, 1:1 compare_05 left!)
    ux0, uy0, ux1, uy1 = 362, 54, 534, 224
    dr.rounded_rectangle((ux0, uy0, ux1, uy1), radius=16, fill=(24, 26, 30), outline=(42, 45, 50), width=4)
    # Curved dark top visor shadow & recessed unlit upper lens
    dr.pieslice((ux0 + 6, uy0 + 4, ux1 - 6, uy0 + 96), 180, 360, fill=(14, 15, 18))
    dr.ellipse((386, 78, 510, 202), fill=(20, 22, 26), outline=(12, 13, 16), width=6)
    dr.polygon([(448, 118), (468, 138), (448, 158), (428, 138)], fill=(54, 58, 64))

    # Lower large glowing circular amber-yellow aspect (1:1 compare_05 left!)
    cx_l, cy_l = 448, 352
    dr.ellipse((cx_l - 102, cy_l - 102, cx_l + 102, cy_l + 102), fill=(32, 34, 38), outline=(20, 22, 26), width=6)
    dr.ellipse((cx_l - 88, cy_l - 88, cx_l + 88, cy_l + 88), fill=(238, 174, 16))
    dr.ellipse((cx_l - 76, cy_l - 76, cx_l + 76, cy_l + 76), fill=(250, 198, 28))
    dr.ellipse((cx_l - 52, cy_l - 54, cx_l + 52, cy_l + 46), fill=(255, 226, 88))
    dr.ellipse((cx_l - 24, cy_l - 30, cx_l + 18, cy_l + 8), fill=(255, 244, 156))

    # 3. Right [640..1024]: White-bordered black triangle w/ white '4' (08_south_platform_arch_dfi.png!)
    dr.rectangle((644, 0, 1024, 512), fill=(32, 34, 38))
    dr.polygon([(834, 42), (1006, 464), (662, 464)], fill=(244, 246, 248))
    dr.polygon([(834, 92), (974, 440), (694, 440)], fill=(20, 22, 26))
    dr.text((796, 236), "4", fill=(246, 248, 250), font=_font(148, bold=True))

    return _save_png(im, "z5_bue_signal_atlas.png")


def gen_formhecke_leaf():
    """Dense architectural clipped boxwood/hornbeam hedge foliage texture (Formhecke, step_284 & step_335)."""
    W, H = 512, 512
    rng = np.random.default_rng(51105)
    im = Image.new("RGB", (W, H), (26, 52, 20))
    dr = ImageDraw.Draw(im)

    # Thousands of overlapping crisp small dark/mid/sunlit hornbeam/boxwood leaves
    palette = [
        (18, 42, 14),
        (24, 54, 18),
        (32, 68, 22),
        (42, 82, 26),
        (54, 96, 32),
        (68, 112, 38),
        (20, 46, 16),
    ]
    for _ in range(9500):
        cx = int(rng.integers(0, W))
        cy = int(rng.integers(0, H))
        rx = int(rng.integers(4, 11))
        ry = int(rng.integers(3, 8))
        col = palette[int(rng.integers(0, len(palette)))]
        # Tile seamlessly across edges
        for ox in (-W, 0, W):
            for oy in (-H, 0, H):
                x0, y0 = cx + ox - rx, cy + oy - ry
                x1, y1 = cx + ox + rx, cy + oy + ry
                if x1 >= 0 and x0 < W and y1 >= 0 and y0 < H:
                    dr.ellipse((x0, y0, x1, y1), fill=col)

    im = im.filter(ImageFilter.GaussianBlur(radius=0.35))
    return _save_jpg(im, "z5_formhecke_leaf.jpg", q=84)


def gen_standing_seam_bluegrey():
    """Light blue-grey standing-seam zinc/metal pitched roof (Visviva Sports / Ladenpassage, sat 95m)."""
    W, H = 512, 512
    rng = np.random.default_rng(51106)
    base = np.full((H, W, 3), [138.0, 152.0, 168.0], dtype=np.float32)
    noise = rng.normal(0.0, 4.0, (H, W, 1)).astype(np.float32)
    arr = np.clip(base + noise, 105, 196).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(im)
    # Crisp vertical standing seams every 32 px
    for sx in range(0, W, 32):
        dr.line((sx, 0, sx, H), fill=(86, 98, 112), width=3)
        dr.line((sx + 3, 0, sx + 3, H), fill=(176, 188, 202), width=2)
    return _save_jpg(im, "z5_standing_seam_bluegrey.jpg", q=85)


def gen_garage_door_steel():
    """Ribbed galvanized/painted steel garage door texture (GarageDoorSteelDE, strictly non-emissive)."""
    W, H = 512, 512
    rng = np.random.default_rng(51107)
    base = np.full((H, W, 3), [172.0, 175.0, 178.0], dtype=np.float32)
    noise = rng.normal(0.0, 3.0, (H, W, 1)).astype(np.float32)
    arr = np.clip(base + noise, 130, 210).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(im)
    for ry in range(0, H, 20):
        dr.line((0, ry, W, ry), fill=(118, 122, 126), width=3)
        dr.line((0, ry + 3, W, ry + 3), fill=(202, 205, 208), width=2)
    # Outer frame border
    dr.rectangle((0, 0, W - 1, H - 1), outline=(92, 96, 102), width=10)
    # Recessed black T-handle
    dr.rectangle((236, 368, 276, 384), fill=(36, 38, 42))
    return _save_jpg(im, "z5_garage_door_steel.jpg", q=84)


def gen_paver_medium_grey():
    """Weathered medium-grey concrete paving blocks for center divider island (matches 15_bus_plaza_kiosk_wide)."""
    W, H = 512, 512
    rng = np.random.default_rng(51108)
    base = np.full((H, W, 3), [122.0, 123.0, 122.0], dtype=np.float32)
    noise = rng.normal(0.0, 6.5, (H, W, 1)).astype(np.float32)
    arr = np.clip(base + noise, 76, 165).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(im)
    bw, bh = 64, 32
    for row in range(H // bh):
        y0 = row * bh
        off = (bw // 2) if (row % 2 == 1) else 0
        for col in range(-1, W // bw + 1):
            x0 = col * bw + off
            v = int(rng.integers(-10, 11))
            c = (118 + v, 119 + v, 118 + v)
            dr.rectangle((x0 + 2, y0 + 2, x0 + bw - 2, y0 + bh - 2), fill=c, outline=(82, 84, 84), width=2)
    return _save_jpg(im, "z5_paver_medium_grey.jpg", q=84)


def gen_kundenzentrum_interior_vitrine():
    """Baseline 512x512 JPEG atlas for Kundenzentrum 3D interior & West City-Map Showcase Pillar (01_booth_nov2024_west.png):
      - Left half [0..256, 0..512] (UV u=0.004..0.496, v=0.004..0.996):
          Bright backlit Stadtplan Baunatal / ZOB Stadtmitte showcase map & timetable sheet
      - Top-right [256..512, 0..256] (UV u=0.504..0.996, v=0.504..0.996):
          NVV / KVG Tram 5 & Regionalbus wall route network map poster inside Kundenzentrum
      - Mid-right [256..512, 256..384] (UV u=0.504..0.996, v=0.254..0.496):
          Brushed horizontal stainless/aluminum slat fascia of curved service counter desk
      - Bot-right [256..512, 384..512] (UV u=0.504..0.996, v=0.004..0.246):
          Royal-blue entrance door sign 'Oeffnungszeiten' with white timetable notice
    """
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (245, 247, 249))
    dr = ImageDraw.Draw(im)

    # 1. Left half [0..256, 0..512]: Illuminated white Stadtplan / ZOB Info Vitrine panel
    dr.rectangle((0, 0, 255, 511), fill=(247, 249, 251))
    dr.rectangle((6, 6, 249, 505), outline=(210, 216, 222), width=3)
    dr.rectangle((12, 12, 243, 62), fill=(20, 82, 162))
    dr.text((22, 16), "BAUNATAL", fill=(252, 254, 255), font=_font(24, bold=True))
    dr.text((22, 43), "STADTPLAN - ZOB", fill=(214, 234, 252), font=_font(13, bold=True))
    # Subtle pale-tinted city parks, blocks, and transit lines on bright backlit map
    for px0, py0, px1, py1 in [(18, 76, 108, 186), (146, 84, 236, 204), (20, 294, 122, 386)]:
        dr.rectangle((px0, py0, px1, py1), fill=(224, 238, 218))
    for bx0, by0, bx1, by1 in [(116, 82, 140, 174), (28, 198, 128, 278), (138, 216, 232, 296), (134, 308, 234, 384)]:
        dr.rectangle((bx0, by0, bx1, by1), fill=(238, 236, 230), outline=(216, 214, 208), width=1)
    dr.line([(16, 248), (238, 238)], fill=(28, 112, 196), width=5)
    dr.line([(54, 74), (130, 244), (204, 386)], fill=(218, 64, 52), width=4)
    dr.line([(26, 366), (130, 244), (226, 108)], fill=(36, 158, 118), width=4)
    dr.ellipse((118, 232, 142, 256), fill=(250, 214, 36), outline=(20, 82, 162), width=3)
    # Bottom timetable grid on vitrine sheet
    dr.rectangle((14, 398, 241, 496), fill=(240, 244, 248), outline=(196, 206, 218), width=2)
    dr.rectangle((14, 398, 241, 418), fill=(32, 146, 124))
    dr.text((22, 401), "ABFAHRT / DEPARTURES", fill=(250, 252, 255), font=_font(13, bold=True))
    for ty in range(426, 488, 14):
        dr.rectangle((22, ty, 64, ty + 7), fill=(24, 92, 172))
        dr.rectangle((74, ty, 188, ty + 7), fill=(154, 164, 176))
        dr.rectangle((198, ty, 232, ty + 7), fill=(116, 128, 142))

    # 2. Top-right [256..512, 0..256]: NVV Wall Route Network Map Poster inside Kundenzentrum
    dr.rectangle((256, 0, 511, 255), fill=(242, 245, 247))
    dr.rectangle((262, 6, 505, 249), outline=(156, 164, 172), width=3)
    dr.rectangle((266, 10, 501, 46), fill=(18, 76, 158))
    dr.polygon([(276, 28), (292, 16), (292, 23), (324, 23), (324, 28)], fill=(42, 188, 146))
    dr.polygon([(284, 32), (332, 32), (316, 42), (316, 36), (284, 36)], fill=(54, 156, 242))
    dr.text((340, 16), "NVV LINIENNETZ", fill=(250, 252, 255), font=_font(16, bold=True))
    # Schematic transit network spider diagram
    dr.ellipse((352, 98, 418, 164), outline=(188, 198, 210), width=2)
    dr.line([(276, 196), (344, 142), (385, 131), (456, 84), (492, 66)], fill=(216, 38, 42), width=6)
    dr.line([(276, 118), (346, 128), (385, 131), (448, 152), (494, 188)], fill=(22, 112, 204), width=6)
    dr.line([(312, 58), (364, 108), (385, 131), (408, 186), (434, 236)], fill=(34, 162, 116), width=5)
    dr.line([(306, 234), (362, 166), (385, 131), (424, 96), (458, 56)], fill=(234, 146, 28), width=5)
    for sx, sy in [(344, 142), (385, 131), (456, 84), (346, 128), (448, 152), (364, 108), (408, 186)]:
        dr.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), fill=(252, 252, 255), outline=(28, 36, 48), width=2)
    dr.rectangle((272, 214, 495, 242), fill=(228, 234, 240))
    dr.text((280, 220), "Tram 5  Kassel - Baunatal ZOB", fill=(26, 44, 72), font=_font(13, bold=True))

    # 3. Mid-right [256..512, 256..384]: Brushed horizontal aluminum/silver slat fascia of counter desk
    dr.rectangle((256, 256, 511, 383), fill=(158, 166, 174))
    for ry in range(260, 382, 14):
        dr.rectangle((256, ry, 511, ry + 8), fill=(196, 202, 208))
        dr.line((256, ry + 9, 511, ry + 9), fill=(82, 92, 106), width=2)
        dr.line((256, ry, 511, ry), fill=(224, 228, 232), width=1)
    for vx in (304, 384, 464):
        dr.line((vx, 256, vx, 383), fill=(104, 112, 124), width=3)

    # 4. Bot-right [256..512, 384..512]: Royal-blue entrance door sign w/ white notice sheet
    dr.rectangle((256, 384, 511, 511), fill=(18, 74, 168))
    dr.rectangle((262, 390, 505, 505), outline=(232, 238, 248), width=3)
    dr.text((294, 396), "Oeffnungszeiten", fill=(252, 252, 255), font=_font(20, bold=True))
    dr.rectangle((296, 424, 472, 484), fill=(246, 248, 250), outline=(176, 188, 204), width=2)
    for ly in range(434, 476, 10):
        dr.rectangle((310, ly, 456 if ly % 20 == 0 else 432, ly + 4), fill=(88, 102, 120))
    dr.text((314, 487), "09.00 - 12.30 Uhr", fill=(248, 250, 255), font=_font(14, bold=True))

    return _save_jpg(im, "z5_kundenzentrum_interior_vitrine.jpg", q=86)


def ensure_z5_textures():
    print("=== GENERATING Z5 (ZOB v11) BASELINE TEXTURES ===")
    return {
        "parkhaus_deck": gen_parkhaus_asphalt_deck(),
        "parkhaus_panel": gen_parkhaus_concrete_panel(),
        "parkhaus_ramp_signs": gen_parkhaus_ramp_signs(),
        "kundenzentrum_transom": gen_kundenzentrum_transom(),
        "kundenzentrum_interior_vitrine": gen_kundenzentrum_interior_vitrine(),
        "formhecke": gen_formhecke_leaf(),
        "standing_seam": gen_standing_seam_bluegrey(),
        "garage_door": gen_garage_door_steel(),
        "paver_med": gen_paver_medium_grey(),
        "herringbone_grey": gen_herringbone_grey_paver(),
        "nf_dark_red_klinker": gen_nf_dark_red_klinker(),
        "bue_signal": gen_bue_signal_atlas(),
        "galv_spangle": gen_galv_spangle_panel(),
    }


if __name__ == "__main__":
    ensure_z5_textures()
