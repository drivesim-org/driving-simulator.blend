# -*- coding: utf-8 -*-
"""
Procedural PIL + NumPy texture generator for the German Polizei VW Passat B5 GP (3BG)
patrol car (`em_police_passat_3bg`).

Generates crisp, high-resolution PNG textures:
- Side & bumper Reflex Silver / Signal Blue / Neon-Yellow livery maps (+ glTF MetallicRoughness & Emissive)
- Razor-sharp RGBA `POLIZEI` decals for hood, front doors, and trunk lid
- Illuminated Hella RTK 6 white center-box `POLIZEI` front & rear panels
- Authentic Wiesbaden/Hessen German police license plates (`WI-31428`) + bump map + `POLIZEI HESSEN • HE 110` frame strip
- Interior Hella RTK 6 / BOS-Funk dashboard control console faceplate
"""

import math
import os
import sys

# Allow importing system Pillow when executed inside headless Blender's bundled Python 3.13
_USER_SITE = os.path.expanduser("~/.local/lib/python3.13/site-packages")
if os.path.isdir(_USER_SITE) and _USER_SITE not in sys.path:
    sys.path.append(_USER_SITE)

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


# Authentic ~2000s German Polizei Silber-Blau palette (sRGB 8-bit)
COL_SILVER = (196, 201, 206)        # Reflex Silver Metallic (#C4C9CE)
COL_BLUE = (27, 78, 155)            # Signal Blue (#1B4E9B)
COL_BLUE_DARK = (16, 48, 102)       # Subtle accent edge shadow blue
COL_NEON_YELLOW = (232, 255, 18)    # Reflective fluorescent yellow (RAL 1026 Leuchtgelb)
COL_WHITE = (248, 250, 252)

# World-space projection bounds shared between texture generator and Blender UV mapper
SIDE_Y_MIN, SIDE_Y_MAX = -2.38, 2.36
SIDE_Z_MIN, SIDE_Z_MAX = 0.16, 0.96


def _load_font(size, style="black"):
    """Load a crisp bold/condensed sans-serif font suitable for German DIN/Polizei lettering."""
    if style == "plate":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "bold":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _side_blue_top_z(y):
    """
    Evaluate the upper edge Z of the Signal-Blue side belly-band along vehicle Y.
    Follows the Passat B5 GP shoulder line cleanly ~9 cm below the beltline,
    tapering gracefully forward toward the headlight bottom / front bumper seam.
    """
    pts_y = [-2.38, -2.15, -1.60, -0.95, -0.15, 0.86, 1.35, 1.85, 2.08, 2.36]
    pts_z = [ 0.56,  0.80,  0.835, 0.832, 0.818, 0.795, 0.760, 0.695, 0.560, 0.560]
    return float(np.interp(y, pts_y, pts_z))


def _side_blue_bot_z(y):
    """Lower edge Z of the main Signal-Blue belly-band (just above lower silver rocker/sill)."""
    pts_y = [-2.38, -1.60, 0.86, 1.65, 2.36]
    pts_z = [ 0.34,  0.34, 0.34, 0.34, 0.34]
    return float(np.interp(y, pts_y, pts_z))


def gen_side_livery_maps(tex_dir):
    """
    Generate unified side-body livery textures mapped by world (Y, Z) onto fenders,
    all four doors, and rear quarters:
    - Base Color PNG: Reflex Silver upper/lower + Signal Blue belly-band +
      continuous Neon-Yellow upper reflective pinstripe + German Polizei segmented
      reflective yellow/blue lower safety blocks ('Gaps').
    - MetallicRoughness PNG (glTF 2.0 layout: R=1, G=Roughness, B=Metallic).
    - Emissive PNG (black everywhere except subtle retroreflective luminance on Neon-Yellow).
    """
    W, H = 4096, 1024
    # Build pixel grids in world (Y, Z). Note: PIL y=0 is TOP of image (V=1 -> Z_MAX).
    ys = np.linspace(SIDE_Y_MIN, SIDE_Y_MAX, W, dtype=np.float32)
    zs = np.linspace(SIDE_Z_MAX, SIDE_Z_MIN, H, dtype=np.float32)
    Z = zs[:, None]  # (H, 1)

    z_top = np.array([_side_blue_top_z(float(y)) for y in ys], dtype=np.float32)[None, :]  # (1, W)
    z_bot = np.array([_side_blue_bot_z(float(y)) for y in ys], dtype=np.float32)[None, :]

    # Initialize as Reflex Silver Metallic
    rgb = np.empty((H, W, 3), dtype=np.uint8)
    rgb[:, :, 0] = COL_SILVER[0]
    rgb[:, :, 1] = COL_SILVER[1]
    rgb[:, :, 2] = COL_SILVER[2]

    # glTF MetallicRoughness: G = Roughness, B = Metallic
    rough = np.full((H, W), int(round(0.20 * 255)), dtype=np.uint8)
    metal = np.full((H, W), int(round(0.78 * 255)), dtype=np.uint8)
    emis = np.zeros((H, W, 3), dtype=np.uint8)

    # Signal-Blue main belly-band
    mask_blue = (Z >= z_bot) & (Z <= z_top)
    rgb[mask_blue] = COL_BLUE
    rough[mask_blue] = int(round(0.16 * 255))
    metal[mask_blue] = int(round(0.16 * 255))

    # Crisp continuous reflective Neon-Yellow upper accent stripe right along top of blue band
    # Plus thin dark-blue pin-border below it for razor-sharp contrast against silver
    mask_yellow_top = (Z > z_top) & (Z <= z_top + 0.022)
    rgb[mask_yellow_top] = COL_NEON_YELLOW
    rough[mask_yellow_top] = int(round(0.22 * 255))
    metal[mask_yellow_top] = int(round(0.05 * 255))
    emis[mask_yellow_top] = COL_NEON_YELLOW

    # Authentic German Polizei lower segmented reflective contour blocks ("Gaps"):
    # Alternating Neon-Yellow (14 cm) and Signal-Blue (10 cm) blocks along Z = 0.292..0.334
    Y2 = ys[None, :]
    phase = np.mod(Y2 + 4.0, 0.24)
    in_gap_band = (Z >= 0.292) & (Z <= 0.334)
    # Keep clean silver border directly around wheel arch openings
    # Front axle Y=1.3515, Rear axle Y=-1.3515
    mask_gap_yellow = in_gap_band & (phase < 0.145)
    mask_gap_blue = in_gap_band & (phase >= 0.145)

    rgb[mask_gap_blue] = COL_BLUE
    rough[mask_gap_blue] = int(round(0.16 * 255))
    metal[mask_gap_blue] = int(round(0.16 * 255))

    rgb[mask_gap_yellow] = COL_NEON_YELLOW
    rough[mask_gap_yellow] = int(round(0.22 * 255))
    metal[mask_gap_yellow] = int(round(0.05 * 255))
    emis[mask_gap_yellow] = COL_NEON_YELLOW

    # Thin silver hairline gap between main blue band and lower reflective blocks (Z = 0.334..0.340)
    # (Already silver since z_bot = 0.34 and in_gap_band ends at 0.334!)

    # Second thin Neon-Yellow pinstripe on the lower edge of the blue rub-strip zone (Z = 0.408..0.420)
    mask_mid_yellow = np.broadcast_to((Z >= 0.408) & (Z <= 0.420), (H, W))
    rgb[mask_mid_yellow] = COL_NEON_YELLOW
    rough[mask_mid_yellow] = int(round(0.22 * 255))
    metal[mask_mid_yellow] = int(round(0.05 * 255))
    emis[mask_mid_yellow] = COL_NEON_YELLOW

    Image.fromarray(rgb, "RGB").save(os.path.join(tex_dir, "polizei_side_base.png"))

    mr = np.stack([np.full((H, W), 255, dtype=np.uint8), rough, metal], axis=-1)
    Image.fromarray(mr, "RGB").save(os.path.join(tex_dir, "polizei_side_mr.png"))
    Image.fromarray(emis, "RGB").save(os.path.join(tex_dir, "polizei_side_emis.png"))


def gen_bumper_livery_maps(tex_dir):
    """
    Generate front & rear bumper UV livery maps (projected by perimeter angle U and world Z):
    Seamlessly continues the Signal-Blue belly-band, Neon-Yellow reflective corner stripes,
    and Reflex Silver lower apron around both bumpers.
    """
    W, H = 2048, 512
    # Z range matches SIDE_Z_MIN..SIDE_Z_MAX for identical vertical alignment with fenders/quarters
    zs = np.linspace(SIDE_Z_MAX, SIDE_Z_MIN, H, dtype=np.float32)[:, None]
    us = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]  # 0=left corner, 0.5=center, 1=right corner

    for tag in ("front", "rear"):
        rgb = np.empty((H, W, 3), dtype=np.uint8)
        rgb[:, :, 0] = COL_SILVER[0]
        rgb[:, :, 1] = COL_SILVER[1]
        rgb[:, :, 2] = COL_SILVER[2]

        rough = np.full((H, W), int(round(0.20 * 255)), dtype=np.uint8)
        metal = np.full((H, W), int(round(0.78 * 255)), dtype=np.uint8)
        emis = np.zeros((H, W, 3), dtype=np.uint8)

        # Signal-Blue main bumper band (Z = 0.340..0.560 -> matches fender/quarter seamlessly!)
        mask_blue = np.broadcast_to((zs >= 0.340) & (zs <= 0.565), (H, W))
        rgb[mask_blue] = COL_BLUE
        rough[mask_blue] = int(round(0.16 * 255))
        metal[mask_blue] = int(round(0.16 * 255))

        # Reflective Neon-Yellow lower safety stripe matching side blocks
        if tag == "rear":
            # Rear bumper: bold German Polizei reflective yellow-blue warning chevron/blocks
            # across the outer flanks + continuous yellow pinstripe at Z = 0.312..0.334
            phase = np.mod(us * 18.0, 1.0)
            in_low = (zs >= 0.305) & (zs <= 0.334)
            m_yl = in_low & (phase < 0.60)
            m_bl = in_low & (phase >= 0.60)
            rgb[m_bl] = COL_BLUE
            rough[m_bl] = int(round(0.16 * 255))
            metal[m_bl] = int(round(0.16 * 255))
            rgb[m_yl] = COL_NEON_YELLOW
            rough[m_yl] = int(round(0.22 * 255))
            metal[m_yl] = int(round(0.05 * 255))
            emis[m_yl] = COL_NEON_YELLOW

            # Crisp neon-yellow upper lip stripe right under trunk seam (Z = 0.532..0.550)
            m_top = np.broadcast_to((zs >= 0.532) & (zs <= 0.550), (H, W))
            rgb[m_top] = COL_NEON_YELLOW
            rough[m_top] = int(round(0.22 * 255))
            metal[m_top] = int(round(0.05 * 255))
            emis[m_top] = COL_NEON_YELLOW
        else:
            # Front bumper: crisp neon-yellow accent along side corners & lower rub-strip seam
            in_low = (zs >= 0.305) & (zs <= 0.332) & ((us < 0.30) | (us > 0.70))
            rgb[in_low] = COL_NEON_YELLOW
            rough[in_low] = int(round(0.22 * 255))
            metal[in_low] = int(round(0.05 * 255))
            emis[in_low] = COL_NEON_YELLOW

            # Thin neon-yellow upper fender-to-headlight corner accent
            m_corner_y = (zs >= 0.408) & (zs <= 0.422) & ((us < 0.34) | (us > 0.66))
            rgb[m_corner_y] = COL_NEON_YELLOW
            rough[m_corner_y] = int(round(0.22 * 255))
            metal[m_corner_y] = int(round(0.05 * 255))
            emis[m_corner_y] = COL_NEON_YELLOW

        Image.fromarray(rgb, "RGB").save(os.path.join(tex_dir, f"polizei_{tag}_bumper_base.png"))
        mr = np.stack([np.full((H, W), 255, dtype=np.uint8), rough, metal], axis=-1)
        Image.fromarray(mr, "RGB").save(os.path.join(tex_dir, f"polizei_{tag}_bumper_mr.png"))
        Image.fromarray(emis, "RGB").save(os.path.join(tex_dir, f"polizei_{tag}_bumper_emis.png"))


def _draw_spaced_text(draw, text, font, cx, cy, fill, tracking=14, outline_col=None, outline_w=0):
    """Draw horizontally centered uppercase lettering with authentic DIN/Polizei letter spacing."""
    widths = []
    heights = []
    offsets_y = []
    for ch in text:
        bb = draw.textbbox((0, 0), ch, font=font)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
        offsets_y.append(bb[1])
    total_w = sum(widths) + tracking * (len(text) - 1)
    max_h = max(heights)
    avg_y0 = sum(offsets_y) / len(offsets_y)
    x = cx - total_w / 2.0
    y = cy - max_h / 2.0 - avg_y0

    for ch, w in zip(text, widths):
        bb = draw.textbbox((0, 0), ch, font=font)
        x_draw = x - bb[0]
        if outline_col is not None and outline_w > 0:
            for dx in range(-outline_w, outline_w + 1, max(1, outline_w // 2)):
                for dy in range(-outline_w, outline_w + 1, max(1, outline_w // 2)):
                    if dx * dx + dy * dy <= outline_w * outline_w:
                        draw.text((x_draw + dx, y + dy), ch, fill=outline_col, font=font)
        draw.text((x_draw, y), ch, fill=fill, font=font)
        x += w + tracking


def _draw_polizei_star(draw, cx, cy, r_outer, col_fill, col_inner):
    """Draw a crisp 12-point German Polizei star emblem."""
    pts = []
    n_pts = 12
    for i in range(n_pts * 2):
        ang = math.radians(i * (360.0 / (n_pts * 2)) - 90.0)
        r = r_outer if (i % 2 == 0) else (r_outer * 0.56)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=col_fill, outline=(10, 32, 74, 210))
    r_in = r_outer * 0.42
    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=col_inner, outline=col_fill, width=4)
    # Stylized heraldic shield inside the star
    sh = [
        (cx - r_in * 0.50, cy - r_in * 0.50),
        (cx + r_in * 0.50, cy - r_in * 0.50),
        (cx + r_in * 0.50, cy + r_in * 0.12),
        (cx,               cy + r_in * 0.62),
        (cx - r_in * 0.50, cy + r_in * 0.12),
    ]
    draw.polygon(sh, fill=col_fill)


def gen_polizei_decals(tex_dir):
    """
    Generate ultra-crisp RGBA vinyl decals for:
    - Hood (`polizei_decal_hood.png`): bold white POLIZEI + reflective neon-yellow accent bar
    - Front Doors (`polizei_decal_door.png`): bold white POLIZEI + 12-point Polizei star + accent bar
    - Trunk Lid (`polizei_decal_trunk.png`): bold white POLIZEI + subtle neon-yellow underline
    """
    # 1. Hood decal (2048 x 480 RGBA)
    W, H = 2048, 480
    img_h = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr_h = ImageDraw.Draw(img_h)
    f_hood = _load_font(290, style="black")
    _draw_spaced_text(
        dr_h, "POLIZEI", f_hood, W / 2.0, H * 0.44,
        fill=(250, 252, 255, 255), tracking=32,
        outline_col=(10, 32, 74, 210), outline_w=5
    )
    # Crisp reflective neon-yellow accent bar underneath POLIZEI
    dr_h.rounded_rectangle([140, 396, W - 140, 434], radius=10, fill=(234, 255, 22, 255))
    img_h.save(os.path.join(tex_dir, "polizei_decal_hood.png"))

    # 2. Front Door decal (2048 x 480 RGBA)
    img_d = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr_d = ImageDraw.Draw(img_d)
    # Polizei 12-point star emblem on left + bold POLIZEI lettering
    _draw_polizei_star(dr_d, 225, H * 0.45, 132, (248, 250, 255, 255), (27, 78, 155, 255))
    f_door = _load_font(266, style="black")
    _draw_spaced_text(
        dr_d, "POLIZEI", f_door, 1185, H * 0.45,
        fill=(250, 252, 255, 255), tracking=24,
        outline_col=(10, 32, 74, 210), outline_w=4
    )
    # Clean reflective neon-yellow accent bar underneath
    dr_d.rounded_rectangle([100, 396, W - 100, 432], radius=10, fill=(234, 255, 22, 255))
    img_d.save(os.path.join(tex_dir, "polizei_decal_door.png"))

    # 3. Trunk Lid decal (2048 x 420 RGBA)
    Wt, Ht = 2048, 420
    img_t = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    dr_t = ImageDraw.Draw(img_t)
    f_trunk = _load_font(268, style="black")
    _draw_spaced_text(
        dr_t, "POLIZEI", f_trunk, Wt / 2.0, Ht * 0.44,
        fill=(250, 252, 255, 255), tracking=30,
        outline_col=(10, 32, 74, 210), outline_w=5
    )
    dr_t.rounded_rectangle([160, 346, Wt - 160, 380], radius=10, fill=(234, 255, 22, 255))
    img_t.save(os.path.join(tex_dir, "polizei_decal_trunk.png"))


def gen_rtk6_center_panels(tex_dir):
    """
    Generate illuminated Hella RTK 6 white opal-diffuser center box panels
    with crisp front and rear `POLIZEI` lettering.
    """
    W, H = 2048, 420
    for side_tag in ("front", "rear"):
        img = Image.new("RGB", (W, H), (242, 245, 250))
        dr = ImageDraw.Draw(img)

        # Subtle backlit opal diffuser gradient (brighter in center, slight housing vignette at edges)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = (xx - W * 0.5) / (W * 0.5)
        dy = (yy - H * 0.5) / (H * 0.5)
        vig = np.clip(1.0 - 0.12 * (dx ** 2) - 0.14 * (dy ** 2), 0.78, 1.0)
        base = np.array([248.0, 250.0, 254.0], dtype=np.float32)
        arr = np.clip(base[None, None, :] * vig[:, :, None], 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, "RGB")
        dr = ImageDraw.Draw(img)

        # Thin dark frame bevel inside panel perimeter
        dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=18, outline=(36, 42, 52), width=12)
        dr.rounded_rectangle([32, 32, W - 32, H - 32], radius=12, outline=(27, 78, 155), width=6)

        # Crisp official bold jet-black POLIZEI lettering (high contrast under AgX & studio lights)
        f_rtk = _load_font(276, style="black")
        _draw_spaced_text(dr, "POLIZEI", f_rtk, W / 2.0, H * 0.50, fill=(4, 6, 10), tracking=26)

        img.save(os.path.join(tex_dir, f"polizei_rtk6_{side_tag}.png"))


def gen_police_license_plate(tex_dir):
    """
    Generate authentic German Hessen Police license plate (`WI • 31428`) with:
    - Retroreflective micro-prismatic DIN background & embossed bump map
    - Official EU blue stripe with 12 gold stars and white 'D'
    - Crisp embossed FE-Schrift-style 'WI' + TÜV/HU sticker + Hessen coat-of-arms seal + '31428'
    - Matching Kennzeichenhalter lower frame strip (`POLIZEI HESSEN  •  HE 110`)
    """
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (235, 237, 240))
    bump = Image.new("L", (W, H), 110)

    # Retroreflective micro-prism foil texture
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.45) * np.sin((xx - yy) * 0.45)) * 4.5
    arr = np.clip(np.array(img, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)

    # Embossed aluminum rim & black DIN border
    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, fill=None, outline=(195, 198, 202), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=(16, 16, 18), width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=245, width=18)

    # Left EU blue band (RAL 5005)
    dr.rounded_rectangle([20, 20, 158, H - 20], radius=10, fill=(14, 52, 146))
    cx, cy, rr = 89, 102, 42
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        sx, sy = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
        pts_st = []
        for k in range(10):
            r_k = 8.0 if k % 2 == 0 else 3.4
            ak = math.radians(k * 36 - 90)
            pts_st.append((sx + r_k * math.cos(ak), sy + r_k * math.sin(ak)))
        dr.polygon(pts_st, fill=(248, 208, 32))
    f_d = _load_font(104, style="plate")
    bb_d = dr.textbbox((0, 0), "D", font=f_d)
    dx_d = 89 - (bb_d[2] - bb_d[0]) / 2.0 - bb_d[0]
    dr.text((dx_d, 178), "D", fill=(248, 250, 252), font=f_d)
    db.text((dx_d, 178), "D", fill=225, font=f_d)

    # Embossed Wiesbaden / Hessen police plate text: "WI" [seals] "31428"
    f_main = _load_font(208, style="plate")

    def draw_embossed(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(158, 160, 165), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(14, 15, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_wi = dr.textbbox((0, 0), "WI", font=f_main)
    y_txt = (H - (bb_wi[3] - bb_wi[1])) / 2.0 - bb_wi[1]
    draw_embossed(276, y_txt, "WI")
    draw_embossed(778, y_txt, "31428")

    # Upper HU/TÜV inspection sticker (centered cleanly between WI and 31428 at x=664)
    tx, ty, tr = 664, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 198, 42), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(242, 206, 56), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "04", fill=(18, 18, 20), font=_load_font(21, style="bold"))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Lower Landessiegel Hessen (blue shield with red-and-white striped Hessian lion)
    gx, gy, gr = 664, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(20, 68, 152), outline=(22, 24, 28))
    # Red-and-white bars of the Hessian lion
    for k_bar, col_b in enumerate([(220, 32, 28), (245, 247, 250), (220, 32, 28), (245, 247, 250)]):
        by = gy - 12 + k_bar * 7
        dr.rectangle([gx - 11, by, gx + 11, by + 5], fill=col_b)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(tex_dir, "polizei_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(tex_dir, "polizei_plate_de_bump.png"))

    # Lower Kennzeichenhalter strip: "POLIZEI HESSEN  •  HE 110"
    Wh, Hh = 1024, 96
    ih = Image.new("RGB", (Wh, Hh), (22, 24, 28))
    dh = ImageDraw.Draw(ih)
    fh = _load_font(46, style="black")
    txt_left = "POLIZEI HESSEN"
    txt_mid = "   •   "
    txt_right = "HE 110"
    b1 = dh.textbbox((0, 0), txt_left, font=fh)
    b2 = dh.textbbox((0, 0), txt_mid, font=fh)
    b3 = dh.textbbox((0, 0), txt_right, font=fh)
    tot_w = (b1[2] - b1[0]) + (b2[2] - b2[0]) + (b3[2] - b3[0])
    x0 = (Wh - tot_w) / 2.0
    y0 = (Hh - (b1[3] - b1[1])) / 2.0 - b1[1] - 2
    dh.text((x0, y0), txt_left, fill=(242, 246, 252), font=fh)
    x1 = x0 + (b1[2] - b1[0])
    dh.text((x1, y0), txt_mid, fill=(85, 145, 245), font=fh)
    x2 = x1 + (b2[2] - b2[0])
    dh.text((x2, y0), txt_right, fill=(234, 255, 22), font=fh)
    ih.save(os.path.join(tex_dir, "polizei_plate_holder.png"))


def gen_police_control_panel(tex_dir):
    """
    Generate realistic German Hella RTK 6 / BE 200 lightbar & BOS-Funk 4m radio
    dashboard control panel faceplate texture (1024 x 512 RGB).
    """
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)

    # Outer matte anodized bezel
    dr.rounded_rectangle([10, 10, W - 10, H - 10], radius=18, fill=(28, 30, 36), outline=(72, 76, 84), width=4)
    # Header bar
    dr.rectangle([28, 26, W - 28, 74], fill=(18, 22, 30))
    dr.text((46, 36), "HELLA RTK 6  /  BOS-FUNK FuG 8b-1", fill=(210, 218, 232), font=_load_font(28, style="bold"))
    dr.text((W - 210, 36), "POLIZEI", fill=(80, 155, 255), font=_load_font(28, style="black"))

    # Top row: Backlit LCD status displays (BOS channel + RTK6 mode)
    dr.rounded_rectangle([32, 92, 488, 212], radius=10, fill=(14, 48, 28), outline=(52, 95, 68), width=3)
    dr.text((52, 106), "4m BOS  CH 412 G/U", fill=(115, 255, 145), font=_load_font(34, style="bold"))
    dr.text((52, 156), "SQ ON   TX READY   HE-110", fill=(85, 215, 115), font=_load_font(24, style="bold"))

    dr.rounded_rectangle([516, 92, W - 32, 212], radius=10, fill=(14, 34, 88), outline=(52, 105, 225), width=3)
    dr.text((536, 106), "BLAULICHT AKTIV", fill=(145, 205, 255), font=_load_font(34, style="bold"))
    dr.text((536, 156), "FRONTBLITZER + RTK6", fill=(115, 185, 255), font=_load_font(24, style="bold"))

    # Middle row: 5 illuminated silicone police function buttons
    buttons = [
        ("BLAULICHT", (24, 115, 255), (240, 248, 255)),
        ("HORN",      (225, 145, 18), (20, 20, 24)),
        ("FRONTBL.",  (24, 115, 255), (240, 248, 255)),
        ("STOP POL.", (225, 36, 32),  (250, 248, 248)),
        ("STADT/L.",  (48, 54, 64),   (225, 230, 238)),
    ]
    bw, bh = 180, 108
    for idx, (label, bg, fg) in enumerate(buttons):
        bx = 32 + idx * (bw + 15)
        by = 238
        dr.rounded_rectangle([bx, by, bx + bw, by + bh], radius=12, fill=bg, outline=(195, 205, 220), width=3)
        f_b = _load_font(25, style="black")
        bb = dr.textbbox((0, 0), label, font=f_b)
        dr.text((bx + (bw - (bb[2] - bb[0])) / 2.0, by + (bh - (bb[3] - bb[1])) / 2.0 - bb[1]),
                label, fill=fg, font=f_b)

    # Bottom row: Status LEDs + rotary volume/squelch knobs + keypad icons
    for idx, (lbl, led_col) in enumerate([("PWR", (60, 240, 90)), ("TX", (255, 65, 45)), ("BL", (55, 155, 255)), ("TON", (255, 195, 35))]):
        lx = 58 + idx * 115
        ly = 408
        dr.ellipse([lx - 14, ly - 14, lx + 14, ly + 14], fill=led_col, outline=(180, 188, 198), width=2)
        dr.text((lx + 22, ly - 12), lbl, fill=(205, 212, 222), font=_load_font(22, style="bold"))

    # Two rotary dials on bottom right
    for cx_d, lbl_d in [(720, "VOL"), (890, "KANAL")]:
        cy_d = 415
        dr.ellipse([cx_d - 44, cy_d - 44, cx_d + 44, cy_d + 44], fill=(42, 46, 52), outline=(148, 154, 164), width=4)
        dr.ellipse([cx_d - 28, cy_d - 28, cx_d + 28, cy_d + 28], fill=(24, 26, 30), outline=(88, 92, 100), width=2)
        dr.line([(cx_d, cy_d - 28), (cx_d, cy_d - 8)], fill=(235, 240, 248), width=4)
        dr.text((cx_d - 32, cy_d + 48), lbl_d, fill=(195, 200, 210), font=_load_font(18, style="bold"))

    img.save(os.path.join(tex_dir, "polizei_control_panel.png"))


def generate_all_police_textures(tex_dir):
    """Generate every PIL texture required by `em_police_passat_3bg`."""
    os.makedirs(tex_dir, exist_ok=True)
    gen_side_livery_maps(tex_dir)
    gen_bumper_livery_maps(tex_dir)
    gen_polizei_decals(tex_dir)
    gen_rtk6_center_panels(tex_dir)
    gen_police_license_plate(tex_dir)
    gen_police_control_panel(tex_dir)
    print(f"[textures] Generated all German Polizei Passat textures in {tex_dir}")


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    generate_all_police_textures(os.path.join(base_dir, "textures"))
