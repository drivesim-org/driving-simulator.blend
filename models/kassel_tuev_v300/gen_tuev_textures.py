#!/usr/bin/env python3
"""
Generate 100% genuine Poly Haven PBR maps (strictly baseline JPEG, 0 SOF2)
and crisp high-resolution TUEV Hessen Kassel signage, facade & glazing PNG atlas
for `kassel_tuev_hessen_pruefstelle.glb` (DriveSim 3.0.0).
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_tuev_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

PH_CORRUG = "/home/user/Documents/driving-simulator.blend/models/eurasia_ural_siberia_v300/textures/polyhaven"
PH_METAL = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300/textures/polyhaven"
PH_KASSEL = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"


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


def save_jpg(im: Image.Image, path: str, quality: int = 84):
    # Strictly baseline JPEG (progressive=False -> 0 SOF2!)
    im.convert("RGB").save(path, "JPEG", quality=quality, progressive=False, optimize=True)


def tint_pbr(src_path: str, dst_name: str, rgb_mult=(1.0, 1.0, 1.0), sat=1.0,
             contrast=1.0, bright=1.0, sz=512, q=82, colorize_rgb=None, colorize_mix=0.0):
    im = Image.open(src_path).convert("RGB")
    if sz and im.size != (sz, sz):
        im = im.resize((sz, sz), Image.Resampling.LANCZOS)
    if sat != 1.0:
        im = ImageEnhance.Color(im).enhance(sat)
    if contrast != 1.0:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    if bright != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bright)
    arr = np.asarray(im, dtype=np.float32)
    if colorize_rgb is not None and colorize_mix > 0.0:
        lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]) / 255.0
        lum_norm = np.clip(0.55 + (lum - lum.mean()) * 1.45, 0.25, 1.25)
        col = np.array(colorize_rgb, dtype=np.float32)[None, None, :] * lum_norm[..., None]
        arr = arr * (1.0 - colorize_mix) + col * colorize_mix
    arr[..., 0] *= rgb_mult[0]
    arr[..., 1] *= rgb_mult[1]
    arr[..., 2] *= rgb_mult[2]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dst = os.path.join(TEX_DIR, dst_name)
    save_jpg(out, dst, quality=q)
    print(f"  [PBR] {dst_name:30s} {os.path.getsize(dst)//1024:3d} KB", flush=True)


def copy_nor(src_path: str, dst_name: str, sz=512, q=80):
    im = Image.open(src_path).convert("RGB")
    if sz and im.size != (sz, sz):
        im = im.resize((sz, sz), Image.Resampling.LANCZOS)
    dst = os.path.join(TEX_DIR, dst_name)
    save_jpg(im, dst, quality=q)
    print(f"  [NOR] {dst_name:30s} {os.path.getsize(dst)//1024:3d} KB", flush=True)


def build_pbr_textures():
    print("[TEX] Building genuine Poly Haven PBR maps (0 SOF2)...", flush=True)
    # 1. Corrugated silver-white sinusoidal cladding (Raiffeisenstr 20 Reception pavilion)
    tint_pbr(
        os.path.join(PH_CORRUG, "corrugated_iron_diff.jpg"),
        "th_corrug_silver.jpg",
        sat=0.04, contrast=1.35, bright=1.25, sz=512, q=82,
        colorize_rgb=(218, 223, 228), colorize_mix=0.88,
    )
    copy_nor(os.path.join(PH_CORRUG, "corrugated_iron_nor.jpg"), "th_corrug_nor.jpg", sz=512, q=80)

    # 2. Industrial medium-dark silver-grey Trapezblech (Pruefhalle walls + EMV Messhalle)
    tint_pbr(
        os.path.join(PH_CORRUG, "corrugated_iron_diff.jpg"),
        "th_corrug_grey.jpg",
        sat=0.06, contrast=1.30, bright=1.02, sz=512, q=82,
        colorize_rgb=(138, 144, 150), colorize_mix=0.90,
    )

    # 3. Corporate TUEV Hessen Blue (#005ca9) corrugated fascia (Pruefhalle roof fascia + Parkdeck)
    tint_pbr(
        os.path.join(PH_CORRUG, "corrugated_iron_diff.jpg"),
        "th_corrug_blue.jpg",
        sat=0.05, contrast=1.25, bright=1.05, sz=512, q=82,
        colorize_rgb=(12, 102, 184), colorize_mix=0.95,
    )

    # 4. Brushed silver-white Alucobond architectural facade panels (Knorrstr 36 office tower)
    im_m = Image.open(os.path.join(PH_METAL, "metal_plate_diff.jpg")).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im_m, dtype=np.float32)
    lum = (0.30 * arr[..., 0] + 0.59 * arr[..., 1] + 0.11 * arr[..., 2])
    grain = (lum - lum.mean()) * 0.28
    base = np.zeros_like(arr)
    base[..., 0] = 205.0 + grain
    base[..., 1] = 210.0 + grain
    base[..., 2] = 216.0 + grain
    # Crisp architectural horizontal + vertical panel seams matching Knorrstr 36 photo
    for y in (0, 1, 255, 256):
        base[y, :, :] *= 0.68
    for x in (0, 128, 256, 384):
        base[:, x:x+2, :] *= 0.78
    save_jpg(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB"),
             os.path.join(TEX_DIR, "th_alucobond.jpg"), quality=84)
    copy_nor(os.path.join(PH_METAL, "metal_plate_nor.jpg"), "th_metal_nor.jpg", sz=512, q=80)
    print(f"  [PBR] {'th_alucobond.jpg':30s} {os.path.getsize(os.path.join(TEX_DIR, 'th_alucobond.jpg'))//1024:3d} KB", flush=True)

    # 5. Obsidian-black point-fixed glass curtain rainscreen (Knorrstr 36 NNE/SSW gable — 1:1 from photo!)
    obs = np.zeros((512, 512, 3), dtype=np.float32)
    obs[..., 0] = 26.0 + grain * 0.25
    obs[..., 1] = 30.0 + grain * 0.25
    obs[..., 2] = 36.0 + grain * 0.28
    # 4 cols x 8 rows of sleek glass tiles with subtle edge chamfer & bright silver spider bolts at corners!
    cw, ch = 128, 64
    for r in range(8):
        for c in range(4):
            y0, y1 = r * ch, (r + 1) * ch
            x0, x1 = c * cw, (c + 1) * cw
            # Subtle vertical sky gradient sheen per glass tile
            gy = np.linspace(1.16, 0.88, ch)[:, None, None]
            obs[y0:y1, x0:x1, :] *= gy
            obs[y0:y0+2, x0:x1, :] *= 0.45
            obs[y0:y1, x0:x0+2, :] *= 0.45
    im_obs = Image.fromarray(np.clip(obs, 0, 255).astype(np.uint8), "RGB")
    dr_o = ImageDraw.Draw(im_obs)
    # Bright stainless spider-fixings (exact bright white-silver corner dots in tuev_kassel_verwaltung.jpg!)
    for r in range(8):
        for c in range(4):
            y0, y1 = r * ch, (r + 1) * ch
            x0, x1 = c * cw, (c + 1) * cw
            for bx, by in ((x0 + 6, y0 + 5), (x1 - 6, y0 + 5), (x0 + 6, y1 - 5), (x1 - 6, y1 - 5)):
                dr_o.ellipse((bx - 2, by - 2, bx + 2, by + 2), fill=(215, 222, 230))
    save_jpg(im_obs, os.path.join(TEX_DIR, "th_obsidian_glass.jpg"), quality=86)
    print(f"  [PBR] {'th_obsidian_glass.jpg':30s} {os.path.getsize(os.path.join(TEX_DIR, 'th_obsidian_glass.jpg'))//1024:3d} KB", flush=True)

    # 6. Exposed architectural concrete (plinths, curbs, wheel-stops, Parkdeck beams)
    tint_pbr(
        os.path.join(PH_KASSEL, "concrete_wall_008_diff.jpg"),
        "th_concrete.jpg",
        rgb_mult=(1.04, 1.04, 1.03), sat=0.25, contrast=1.08, bright=1.08, sz=512, q=82,
    )
    copy_nor(os.path.join(PH_KASSEL, "concrete_wall_008_nor.jpg"), "th_concrete_nor.jpg", sz=512, q=80)

    # 7. Dark anthracite interlocking paving stones (Reception walkway — from photo!)
    tint_pbr(
        os.path.join(PH_KASSEL, "rectangular_paving_diff.jpg"),
        "th_paving_dark.jpg",
        rgb_mult=(0.56, 0.58, 0.62), sat=0.18, contrast=1.20, bright=0.72, sz=512, q=82,
    )
    copy_nor(os.path.join(PH_KASSEL, "rectangular_paving_nor.jpg"), "th_paving_dark_nor.jpg", sz=512, q=80)

    # 8. Light grey courtyard paving stones (Bay apron — from photo!)
    tint_pbr(
        os.path.join(PH_KASSEL, "precast_stone_paving_diff.jpg"),
        "th_paving_light.jpg",
        rgb_mult=(0.98, 0.96, 0.93), sat=0.22, contrast=1.10, bright=1.02, sz=512, q=82,
    )
    copy_nor(os.path.join(PH_KASSEL, "precast_stone_paving_nor.jpg"), "th_paving_light_nor.jpg", sz=512, q=80)

    # 9. Parking lot asphalt (Fahrschul-Parkplatz)
    tint_pbr(
        os.path.join(PH_KASSEL, "asphalt_02_diff.jpg"),
        "th_asphalt.jpg",
        rgb_mult=(0.86, 0.88, 0.92), sat=0.20, contrast=1.10, bright=0.86, sz=512, q=82,
    )
    copy_nor(os.path.join(PH_KASSEL, "asphalt_02_nor.jpg"), "th_asphalt_nor.jpg", sz=256, q=78)

    # 10. Clean off-white plaster (annex / ground level walls)
    tint_pbr(
        os.path.join(PH_KASSEL, "painted_plaster_wall_diff.jpg"),
        "th_plaster.jpg",
        rgb_mult=(0.98, 0.98, 0.97), sat=0.18, contrast=1.06, bright=1.04, sz=512, q=80,
    )
    copy_nor(os.path.join(PH_KASSEL, "painted_plaster_wall_nor.jpg"), "th_plaster_nor.jpg", sz=256, q=78)


def draw_gradient_rect(im: Image.Image, box, c_top, c_bot):
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    grad = np.zeros((h, w, 3), dtype=np.uint8)
    t = np.linspace(0.0, 1.0, h)[:, None]
    for ch in range(3):
        grad[:, :, ch] = np.clip(c_top[ch] * (1.0 - t) + c_bot[ch] * t, 0, 255).astype(np.uint8)
    im.paste(Image.fromarray(grad, "RGB"), (x0, y0))


def draw_hessian_lion(dr: ImageDraw.ImageDraw, cx, cy, scale, fill=(235, 242, 250)):
    """Draw stylized heraldic rampant Hessian lion silhouette matching TUEV Hessen logo."""
    s = scale
    # Rampant body + crowned head + raised forepaws + tail + rear legs
    pts = [
        (-0.32, 0.95), (-0.18, 0.65), (-0.08, 0.25), (-0.28, 0.05),
        (-0.55, 0.12), (-0.65, -0.02), (-0.42, -0.18), (-0.15, -0.15),
        (-0.22, -0.45), (-0.52, -0.42), (-0.58, -0.58), (-0.22, -0.66),
        (-0.18, -0.86), (0.02, -0.95), (0.20, -0.84), (0.22, -0.64),
        (0.10, -0.46), (0.26, -0.22), (0.48, -0.35), (0.64, -0.62),
        (0.55, -0.78), (0.72, -0.72), (0.75, -0.45), (0.56, -0.12),
        (0.32, 0.12), (0.38, 0.55), (0.54, 0.88), (0.36, 0.96),
        (0.20, 0.62), (0.08, 0.38), (-0.08, 0.72), (-0.16, 0.96),
    ]
    poly = [(cx + px * s, cy + py * s) for px, py in pts]
    dr.polygon(poly, fill=fill)
    # Subtle horizontal stripes hinting at the striped Hessian lion
    for k in (-0.4, -0.15, 0.10, 0.35):
        y = cy + k * s
        dr.line([(cx - 0.18 * s, y), (cx + 0.24 * s, y)], fill=(0, 92, 169), width=max(1, int(s * 0.055)))


def fit_text(dr: ImageDraw.ImageDraw, text: str, max_w: float, max_sz: int, bold: bool = True):
    sz = max_sz
    while sz > 10:
        f = load_font(sz, bold=bold)
        bb = dr.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f, (bb[2] - bb[0]), (bb[3] - bb[1]), bb[0], bb[1]
        sz -= 2
    f = load_font(10, bold=bold)
    bb = dr.textbbox((0, 0), text, font=f)
    return f, (bb[2] - bb[0]), (bb[3] - bb[1]), bb[0], bb[1]


def draw_centered_text(dr: ImageDraw.ImageDraw, text: str, x0: float, x1: float, y: float, max_sz: int,
                       fill, bold: bool = True, pad: float = 12.0):
    f, tw, th, bx0, by0 = fit_text(dr, text, (x1 - x0) - 2.0 * pad, max_sz, bold=bold)
    tx = x0 + ((x1 - x0) - tw) * 0.5 - bx0
    dr.text((tx, y), text, font=f, fill=fill)
    return tw, th


def draw_tuev_hessen_logo(im: Image.Image, dr: ImageDraw.ImageDraw, x0, y0, x1, y1, border=True):
    """Draw exact TUEV HESSEN corporate blue box with bold 'TÜV', 'HESSEN', and Hessian lion — zero overlap at any aspect!"""
    w, h = x1 - x0, y1 - y0
    draw_gradient_rect(im, (x0, y0, x1, y1), (0, 128, 212), (0, 74, 148))
    dr.polygon(
        [(x0, y0), (x0 + w * 0.72, y0), (x0 + w * 0.45, y0 + h * 0.55), (x0, y0 + h * 0.38)],
        fill=(24, 148, 224),
    )
    if border:
        bw = max(3, int(min(w, h) * 0.028))
        dr.rectangle((x0, y0, x1 - 1, y1 - 1), outline=(228, 236, 244), width=bw)

    # Auto-fit 'TUV' strictly inside left 56% of box and 'HESSEN' strictly inside right 38%
    left_max_w = w * 0.52
    f_tuv, tw, th, bx0, by0 = fit_text(dr, "TUV", left_max_w, int(h * 0.54), bold=True)
    tx = x0 + w * 0.055 - bx0
    ty = y0 + (h - th) * 0.56 - by0
    sh = max(2, int(h * 0.012))
    dr.text((tx + sh, ty + sh), "TUV", font=f_tuv, fill=(0, 42, 92))
    dr.text((tx, ty), "TUV", font=f_tuv, fill=(238, 244, 250))

    # Top horizontal bar + umlaut dots proportional to rendered TUV bbox
    bb_t = dr.textbbox((tx, ty), "TUV", font=f_tuv)
    bar_h = max(3, int((bb_t[3] - bb_t[1]) * 0.11))
    dr.rectangle((bb_t[0] + int(tw * 0.02), bb_t[1], bb_t[2] - int(tw * 0.04), bb_t[1] + bar_h), fill=(238, 244, 250))
    dot_w = max(3, int(tw * 0.085))
    dot_h = max(3, int(bar_h * 1.15))
    ux = bb_t[0] + int(tw * 0.42)
    uy = bb_t[1] - int(dot_h * 1.45)
    dr.rectangle((ux - dot_w - 2, uy, ux - 2, uy + dot_h), fill=(238, 244, 250))
    dr.rectangle((ux + 4, uy, ux + dot_w + 4, uy + dot_h), fill=(238, 244, 250))

    # 'HESSEN' top-right + Hessian lion beneath, strictly inside [x0+0.61*w .. x1-0.04*w]
    rx0 = x0 + w * 0.61
    rx1 = x1 - w * 0.04
    f_hes, hw, hh, hbx, hby = fit_text(dr, "HESSEN", rx1 - rx0, int(h * 0.18), bold=True)
    hx = rx0 + ((rx1 - rx0) - hw) * 0.5 - hbx
    hy = y0 + h * 0.13 - hby
    dr.text((hx + 2, hy + 2), "HESSEN", font=f_hes, fill=(0, 42, 92))
    dr.text((hx, hy), "HESSEN", font=f_hes, fill=(242, 248, 255))
    lion_s = min((rx1 - rx0) * 0.42, h * 0.25)
    draw_hessian_lion(dr, (rx0 + rx1) * 0.5, y0 + h * 0.64, lion_s, fill=(238, 245, 252))


def draw_plakette(dr: ImageDraw.ImageDraw, cx, cy, r):
    """Draw stylized German HU Plakette (inspection sticker) emblem."""
    dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(235, 244, 252), outline=(0, 74, 148), width=3)
    dr.ellipse((cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82), fill=(0, 114, 198))
    dr.ellipse((cx - r * 0.36, cy - r * 0.36, cx + r * 0.36, cy + r * 0.36), fill=(240, 246, 252))
    # 12 month ticks + top black wedge
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        x1 = cx + math.cos(ang) * r * 0.48
        y1 = cy + math.sin(ang) * r * 0.48
        x2 = cx + math.cos(ang) * r * 0.76
        y2 = cy + math.sin(ang) * r * 0.76
        dr.line([(x1, y1), (x2, y2)], fill=(235, 245, 255), width=2)
    f_yr = load_font(max(10, int(r * 0.5)), bold=True)
    dr.text((cx - r * 0.24, cy - r * 0.24), "26", font=f_yr, fill=(0, 74, 148))


def draw_car_icon(dr: ImageDraw.ImageDraw, cx, cy, s, col=(240, 246, 252)):
    """Simple crisp front-view car pictogram (matches German TUEV lane sign)."""
    # Body
    dr.rounded_rectangle((cx - 0.9*s, cy - 0.1*s, cx + 0.9*s, cy + 0.45*s), radius=int(0.14*s), fill=col)
    # Roof/cabin
    dr.polygon([(cx - 0.65*s, cy - 0.1*s), (cx - 0.45*s, cy - 0.58*s),
                (cx + 0.45*s, cy - 0.58*s), (cx + 0.65*s, cy - 0.1*s)], fill=col)
    # Windshield cutout
    dr.polygon([(cx - 0.48*s, cy - 0.12*s), (cx - 0.34*s, cy - 0.46*s),
                (cx + 0.34*s, cy - 0.46*s), (cx + 0.48*s, cy - 0.12*s)], fill=(0, 96, 174))
    # Headlights
    dr.ellipse((cx - 0.76*s, cy + 0.04*s, cx - 0.46*s, cy + 0.28*s), fill=(0, 96, 174))
    dr.ellipse((cx + 0.46*s, cy + 0.04*s, cx + 0.76*s, cy + 0.28*s), fill=(0, 96, 174))
    # Wheels
    dr.rectangle((cx - 0.78*s, cy + 0.42*s, cx - 0.48*s, cy + 0.68*s), fill=col)
    dr.rectangle((cx + 0.48*s, cy + 0.42*s, cx + 0.78*s, cy + 0.68*s), fill=col)


def draw_moto_icon(dr: ImageDraw.ImageDraw, cx, cy, s, col=(240, 246, 252)):
    """Simple crisp side-view motorcycle pictogram (matches Bay 1 sign in photo!)."""
    dr.ellipse((cx - 0.92*s, cy + 0.05*s, cx - 0.32*s, cy + 0.65*s), outline=col, width=max(3, int(0.11*s)))
    dr.ellipse((cx + 0.32*s, cy + 0.05*s, cx + 0.92*s, cy + 0.65*s), outline=col, width=max(3, int(0.11*s)))
    dr.line([(cx - 0.62*s, cy + 0.35*s), (cx - 0.15*s, cy - 0.15*s), (cx + 0.35*s, cy - 0.15*s), (cx + 0.62*s, cy + 0.35*s)], fill=col, width=max(4, int(0.15*s)))
    dr.line([(cx + 0.22*s, cy - 0.15*s), (cx + 0.42*s, cy - 0.48*s), (cx + 0.60*s, cy - 0.45*s)], fill=col, width=max(3, int(0.12*s)))
    dr.line([(cx - 0.45*s, cy - 0.18*s), (cx + 0.12*s, cy - 0.18*s)], fill=col, width=max(4, int(0.16*s)))


def draw_truck_icon(dr: ImageDraw.ImageDraw, cx, cy, s, col=(240, 246, 252)):
    """Simple crisp front-view truck/van pictogram for Bay 3."""
    dr.rounded_rectangle((cx - 0.78*s, cy - 0.72*s, cx + 0.78*s, cy + 0.46*s), radius=int(0.12*s), fill=col)
    dr.rectangle((cx - 0.62*s, cy - 0.54*s, cx + 0.62*s, cy - 0.08*s), fill=(0, 96, 174))
    dr.rectangle((cx - 0.66*s, cy + 0.10*s, cx - 0.38*s, cy + 0.30*s), fill=(0, 96, 174))
    dr.rectangle((cx + 0.38*s, cy + 0.10*s, cx + 0.66*s, cy + 0.30*s), fill=(0, 96, 174))
    dr.rectangle((cx - 0.72*s, cy + 0.44*s, cx - 0.44*s, cy + 0.70*s), fill=col)
    dr.rectangle((cx + 0.44*s, cy + 0.44*s, cx + 0.72*s, cy + 0.70*s), fill=col)


def build_signage_atlas():
    """
    Create crisp 2048x2048 PNG signage & interior atlas (`th_signage_atlas.png`):
      [0..1024,    0..512]   : Roof / Wall Main Logo Box (`TUV HESSEN` + Lion)
      [1024..1536, 0..1024]  : Reception Entrance Totem (`Raiffeisenstr. 20`, 1:1 from photo!)
      [1536..2048, 0..1024]  : Tall Street Corner Pylon (`Service-Center Kassel · HU/AU · Fuehrerscheinpruefung`)
      [0..512,     512..1536]: Knorrstr 36 Niederlassung Totem (1:1 from Verwaltung photo!)
      [512..1024,  512..768] : Bay 1 Header (`1 | Car | Moto` + `Pruefbahn 1`)
      [512..1024,  768..1024]: Bay 2 Header (`2 | Car | Van`  + `Pruefbahn 2`)
      [512..1024, 1024..1280]: Bay 3 Header (`3 | LKW | HU/AU` + `Pruefbahn 3`)
      [512..1024, 1280..1536]: Exam Lot Sign (`Treffpunkt Praktische Pruefung / Fahrschulen`)
      [1024..1536,1024..1536]: Reception Interior Backdrop (`Kundenempfang · Anmeldung · Fahrerlaubnis`)
      [1536..1792,1024..2048]: Flag 1 (`TUV HESSEN · Zukunft Gewissheit geben` vertical white flag)
      [1792..2048,1024..2048]: Flag 2 (`TUV HESSEN` Plakette vertical corporate banner)
      [0..1024,   1536..1792]: Fascia Strip (`TUV HESSEN · Service-Center Kassel · Kundenempfang · Fahrerlaubnis`)
      [0..512,    1792..2048]: Exit / Wayfinding Sign (`Ausfahrt -> Raiffeisenstrasse` + `Kundenparkplatz`)
      [512..1024, 1792..2048]: Accessible Parking `P [Wheelchair]` + House Numbers `20` & `36`
      [1024..1536,1536..2048]: Pruefhalle Interior Lift & Pit Backdrop (seen through bay glazing!)
    """
    W, H = 2048, 2048
    im = Image.new("RGB", (W, H), (235, 240, 245))
    dr = ImageDraw.Draw(im)

    # 1. [0..1024, 0..512] Main Illuminated Roof / Wall Logo Box (`TUV HESSEN` + Lion)
    draw_tuev_hessen_logo(im, dr, 8, 8, 1016, 504, border=True)

    # 2. [1024..1536, 0..1024] Reception Entrance Totem (`Raiffeisenstr. 20` — 1:1 from photo!)
    x0, y0, x1, y1 = 1032, 8, 1528, 1016
    dr.rectangle((x0, y0, x1, y1), fill=(242, 244, 246), outline=(180, 186, 192), width=6)
    draw_tuev_hessen_logo(im, dr, x0 + 18, y0 + 20, x1 - 18, y0 + 275, border=False)
    # SERVICE - CENTER bar
    dr.rectangle((x0 + 18, y0 + 290, x1 - 18, y0 + 356), fill=(0, 108, 192))
    dr.text((x0 + 48, y0 + 304), "SERVICE - CENTER", font=load_font(40, True), fill=(246, 250, 255))
    # 3 Middle info boxes (Plakette | Telefon | ADAC)
    by0, by1 = y0 + 370, y0 + 506
    bw = (x1 - x0 - 36 - 20) // 3
    for idx in range(3):
        bx0 = x0 + 18 + idx * (bw + 10)
        dr.rectangle((bx0, by0, bx0 + bw, by1), fill=(0, 108, 192))
    draw_plakette(dr, x0 + 18 + bw // 2, (by0 + by1) // 2, 52)
    bx_m = x0 + 18 + bw + 10
    dr.text((bx_m + 22, by0 + 14), "TELEFON", font=load_font(22, True), fill=(245, 250, 255))
    dr.text((bx_m + 10, by0 + 56), "0561", font=load_font(26, True), fill=(245, 250, 255))
    dr.text((bx_m + 8, by0 + 90), "28610-289", font=load_font(22, True), fill=(245, 250, 255))
    bx_r = x0 + 18 + 2 * (bw + 10)
    dr.rectangle((bx_r + 14, by0 + 34, bx_r + bw - 14, by0 + 98), fill=(248, 206, 24))
    dr.text((bx_r + 24, by0 + 50), "ADAC", font=load_font(34, True), fill=(20, 24, 30))
    # Raiffeisenstr. 20 bar
    dr.rectangle((x0 + 18, y0 + 520, x1 - 18, y0 + 586), fill=(0, 108, 192))
    dr.text((x0 + 78, y0 + 534), "Raiffeisenstr. 20", font=load_font(38, True), fill=(246, 250, 255))
    # Opening hours block
    dr.rectangle((x0 + 18, y0 + 600, x1 - 18, y0 + 772), fill=(0, 108, 192))
    dr.text((x0 + 32, y0 + 616), "WIR HABEN FÜR SIE GEÖFFNET:", font=load_font(25, True), fill=(246, 250, 255))
    dr.text((x0 + 32, y0 + 662), "MO - FR:   8:00 - 17:00 UHR", font=load_font(27, True), fill=(246, 250, 255))
    dr.text((x0 + 32, y0 + 706), "SAMSTAG:   8:00 - 13:00 UHR", font=load_font(27, True), fill=(246, 250, 255))

    # 3. [1536..2048, 0..1024] Tall Street-Corner Entrance Pylon (`TÜV HESSEN · Service-Center Kassel · HU/AU · Führerscheinprüfung`)
    x0, y0, x1, y1 = 1544, 8, 2040, 1016
    dr.rectangle((x0, y0, x1, y1), fill=(240, 244, 248), outline=(168, 176, 184), width=6)
    draw_tuev_hessen_logo(im, dr, x0 + 18, y0 + 22, x1 - 18, y0 + 270, border=False)
    draw_gradient_rect(im, (x0 + 18, y0 + 286, x1 - 18, y0 + 778), (0, 96, 174), (0, 68, 134))
    dr.text((x0 + 46, y0 + 306), "Service-Center", font=load_font(44, True), fill=(246, 250, 255))
    dr.text((x0 + 132, y0 + 360), "Kassel", font=load_font(48, True), fill=(246, 250, 255))
    dr.line([(x0 + 44, y0 + 430), (x1 - 44, y0 + 430)], fill=(140, 198, 242), width=4)
    dr.text((x0 + 52, y0 + 452), "• HU / AU", font=load_font(40, True), fill=(246, 250, 255))
    dr.text((x0 + 52, y0 + 512), "• Gutachten", font=load_font(38, True), fill=(246, 250, 255))
    dr.text((x0 + 52, y0 + 572), "• Führerschein-", font=load_font(38, True), fill=(255, 224, 96))
    dr.text((x0 + 82, y0 + 622), "prüfung", font=load_font(38, True), fill=(255, 224, 96))
    dr.line([(x0 + 44, y0 + 686), (x1 - 44, y0 + 686)], fill=(140, 198, 242), width=3)
    dr.text((x0 + 54, y0 + 706), "Raiffeisenstr. 20", font=load_font(36, True), fill=(235, 245, 255))
    # White lower plinth with directional arrow
    dr.text((x0 + 68, y0 + 818), "EINFAHRT  →", font=load_font(46, True), fill=(0, 88, 164))
    dr.text((x0 + 54, y0 + 892), "Fahrschulen & Kunden", font=load_font(32, True), fill=(48, 56, 66))

    # 4. [0..512, 512..1536] Knorrstr 36 Niederlassung Pylon Totem (1:1 from Verwaltung photo!)
    x0, y0, x1, y1 = 8, 520, 504, 1528
    dr.rectangle((x0, y0, x1, y1), fill=(244, 246, 248), outline=(176, 182, 188), width=6)
    draw_tuev_hessen_logo(im, dr, x0 + 18, y0 + 20, x1 - 18, y0 + 250, border=False)
    draw_gradient_rect(im, (x0 + 18, y0 + 264, x1 - 18, y0 + 590), (0, 108, 192), (0, 82, 156))
    dr.text((x0 + 48, y0 + 284), "NIEDERLASSUNG", font=load_font(38, True), fill=(246, 250, 255))
    dr.text((x0 + 148, y0 + 332), "KASSEL", font=load_font(42, True), fill=(246, 250, 255))
    dr.line([(x0 + 38, y0 + 394), (x1 - 38, y0 + 394)], fill=(160, 210, 248), width=3)
    dr.text((x0 + 46, y0 + 412), "• FAHRERLAUBNIS", font=load_font(30, True), fill=(245, 250, 255))
    dr.text((x0 + 46, y0 + 458), "• AUTO SERVICE", font=load_font(30, True), fill=(245, 250, 255))
    dr.text((x0 + 46, y0 + 504), "• INDUSTRIE SERVICE", font=load_font(30, True), fill=(245, 250, 255))
    dr.text((x0 + 46, y0 + 548), "Knorrstraße 36", font=load_font(28, True), fill=(215, 236, 255))
    # Lower white section with DIE JOHANNITER (seen directly in Knorrstr 36 photo!)
    dr.text((x0 + 58, y0 + 648), "DIE", font=load_font(26, True), fill=(195, 26, 36))
    dr.text((x0 + 58, y0 + 682), "JOHANNITER", font=load_font(36, True), fill=(195, 26, 36))
    # Red circular emblem with white cross
    cx_j, cy_j = x1 - 86, y0 + 694
    dr.ellipse((cx_j - 34, cy_j - 34, cx_j + 34, cy_j + 34), fill=(200, 28, 38))
    dr.rectangle((cx_j - 8, cy_j - 22, cx_j + 8, cy_j + 22), fill=(250, 250, 252))
    dr.rectangle((cx_j - 22, cy_j - 8, cx_j + 22, cy_j + 8), fill=(250, 250, 252))
    dr.text((x0 + 186, y0 + 818), "36", font=load_font(96, True), fill=(0, 88, 164))

    # 5, 6, 7. Bay Headers (`Pruefbahn 1`, `Pruefbahn 2`, `Pruefbahn 3`) — 1:1 from Raiffeisenstr 20 photo!
    bay_defs = [
        (520, 520, 1016, 760, "1", "PRÜFBAHN 1", "car_moto"),
        (520, 776, 1016, 1016, "2", "PRÜFBAHN 2", "car_car"),
        (520, 1032, 1016, 1272, "3", "PRÜFBAHN 3", "truck_car"),
    ]
    for bx0, by0, bx1, by1, num, lbl, kind in bay_defs:
        dr.rectangle((bx0, by0, bx1, by1), fill=(0, 96, 174), outline=(228, 236, 244), width=5)
        # Vertical dividers matching exact blue sign above Bay 1 in photo
        d1 = bx0 + 148
        d2 = bx0 + 324
        dr.line([(d1, by0 + 18), (d1, by1 - 54)], fill=(210, 228, 244), width=4)
        dr.line([(d2, by0 + 18), (d2, by1 - 54)], fill=(210, 228, 244), width=4)
        dr.text((bx0 + 38, by0 + 18), num, font=load_font(128, True), fill=(245, 250, 255))
        cy_ic = by0 + 96
        if kind == "car_moto":
            draw_car_icon(dr, (d1 + d2) // 2, cy_ic, 56)
            draw_moto_icon(dr, (d2 + bx1) // 2, cy_ic, 52)
        elif kind == "car_car":
            draw_car_icon(dr, (d1 + d2) // 2, cy_ic, 56)
            dr.text((d2 + 24, by0 + 46), "HU", font=load_font(50, True), fill=(245, 250, 255))
            dr.text((d2 + 24, by0 + 106), "AU", font=load_font(50, True), fill=(245, 250, 255))
        else:
            draw_truck_icon(dr, (d1 + d2) // 2, cy_ic, 56)
            draw_car_icon(dr, (d2 + bx1) // 2, cy_ic, 50)
        # Bottom strip
        dr.rectangle((bx0 + 6, by1 - 52, bx1 - 6, by1 - 6), fill=(0, 68, 134))
        draw_centered_text(dr, f"{lbl}  ·  EINFAHRT", bx0 + 8, bx1 - 8, by1 - 44, 26, (242, 248, 255))

    # 8. [512..1024, 1280..1536] Exam Departure Meeting Lot Sign (`Treffpunkt Praktische Pruefung`)
    ex0, ey0, ex1, ey1 = 520, 1288, 1016, 1528
    dr.rectangle((ex0, ey0, ex1, ey1), fill=(246, 248, 252), outline=(0, 92, 169), width=10)
    dr.rectangle((ex0 + 10, ey0 + 10, ex1 - 10, ey0 + 74), fill=(0, 92, 169))
    draw_centered_text(dr, "TÜV HESSEN · FAHRERLAUBNIS", ex0 + 12, ex1 - 12, ey0 + 26, 26, (248, 250, 255))
    dr.text((ex0 + 28, ey0 + 90), "Treffpunkt", font=load_font(38, True), fill=(0, 82, 156))
    f_pp, _, _, _, _ = fit_text(dr, "Praktische Prüfung", (ex1 - ex0) - 56, 40, True)
    dr.text((ex0 + 28, ey0 + 138), "Praktische Prüfung", font=f_pp, fill=(18, 24, 32))
    dr.text((ex0 + 28, ey0 + 192), "Parkplätze für Fahrschulen", font=load_font(27, True), fill=(62, 70, 80))

    # 9. [1024..1536, 1024..1536] Reception Interior Backdrop (`Kundenempfang · Anmeldung`)
    ix0, iy0, ix1, iy1 = 1032, 1032, 1528, 1528
    draw_gradient_rect(im, (ix0, iy0, ix1, iy1), (226, 232, 238), (190, 198, 206))
    for lx in (ix0 + 50, ix0 + 210, ix0 + 370):
        dr.rectangle((lx, iy0 + 16, lx + 96, iy0 + 34), fill=(255, 250, 232))
    draw_gradient_rect(im, (ix0 + 30, iy0 + 62, ix1 - 30, iy0 + 250), (0, 96, 174), (0, 74, 144))
    draw_tuev_hessen_logo(im, dr, ix0 + 150, iy0 + 76, ix0 + 350, iy0 + 178, border=False)
    draw_centered_text(dr, "KUNDENEMPFANG · ANMELDUNG", ix0 + 36, ix1 - 36, iy0 + 198, 22, (242, 248, 255))
    # White & blue reception desk counter + monitors
    dr.rectangle((ix0 + 40, iy0 + 300, ix1 - 40, iy0 + 430), fill=(238, 242, 246), outline=(160, 170, 180), width=3)
    dr.rectangle((ix0 + 40, iy0 + 300, ix1 - 40, iy0 + 324), fill=(0, 92, 169))
    for mx in (ix0 + 110, ix0 + 295):
        dr.rectangle((mx, iy0 + 254, mx + 72, iy0 + 296), fill=(36, 44, 54))
        dr.rectangle((mx + 6, iy0 + 260, mx + 66, iy0 + 290), fill=(96, 164, 218))
    # Floor reflection band
    dr.rectangle((ix0, iy0 + 432, ix1, iy1), fill=(112, 118, 126))

    # 10. [1536..1792, 1024..2048] Vertical White Corporate Flag (`TUV HESSEN · Zukunft Gewissheit geben`)
    fx0, fy0, fx1, fy1 = 1544, 1032, 1784, 2040
    dr.rectangle((fx0, fy0, fx1, fy1), fill=(242, 245, 248), outline=(210, 216, 224), width=3)
    draw_tuev_hessen_logo(im, dr, fx0 + 24, fy0 + 96, fx1 - 24, fy0 + 260, border=False)
    dr.text((fx0 + 48, fy0 + 330), "Zukunft", font=load_font(34, True), fill=(0, 92, 169))
    dr.text((fx0 + 28, fy0 + 378), "Gewissheit", font=load_font(32, True), fill=(0, 92, 169))
    dr.text((fx0 + 62, fy0 + 422), "geben", font=load_font(32, True), fill=(0, 92, 169))
    # Subtle blue footer stripe
    dr.rectangle((fx0, fy1 - 68, fx1, fy1), fill=(0, 92, 169))

    # 11. [1792..2048, 1024..2048] Vertical Corporate Plakette Flag (2nd flag from Knorrstr 36 photo!)
    fx0, fy0, fx1, fy1 = 1800, 1032, 2040, 2040
    draw_gradient_rect(im, (fx0, fy0, fx1, fy1), (22, 134, 212), (0, 80, 154))
    draw_tuev_hessen_logo(im, dr, fx0 + 20, fy0 + 50, fx1 - 20, fy0 + 210, border=True)
    draw_plakette(dr, (fx0 + fx1) // 2, fy0 + 410, 86)
    # Festive geometric HU ribbon stripes below matching photo!
    cols = [(0, 148, 224), (242, 210, 36), (48, 178, 92), (226, 68, 52), (0, 92, 169)]
    for i in range(12):
        sy = fy0 + 540 + i * 38
        dr.rectangle((fx0 + 12, sy, fx1 - 12, sy + 28), fill=cols[i % len(cols)])
        dr.text((fx0 + 34, sy + 2), "TÜV  HU  AU", font=load_font(22, True), fill=(246, 250, 255))

    # 12. [0..1024, 1536..1792] Wide Fascia Sign (`TÜV HESSEN · Service-Center Kassel · Kundenempfang · Fahrerlaubnis`)
    sx0, sy0, sx1, sy1 = 8, 1544, 1016, 1784
    draw_gradient_rect(im, (sx0, sy0, sx1, sy1), (0, 108, 192), (0, 74, 148))
    dr.rectangle((sx0, sy0, sx1, sy1), outline=(230, 238, 246), width=5)
    draw_tuev_hessen_logo(im, dr, sx0 + 18, sy0 + 18, sx0 + 348, sy1 - 18, border=True)
    f_sc, _, _, _, _ = fit_text(dr, "Service-Center Kassel", (sx1 - 24) - (sx0 + 372), 50, True)
    dr.text((sx0 + 372, sy0 + 38), "Service-Center Kassel", font=f_sc, fill=(248, 252, 255))
    f_sub, _, _, _, _ = fit_text(dr, "Kundenempfang · HU / AU · Fahrerlaubnis", (sx1 - 24) - (sx0 + 372), 28, True)
    dr.text((sx0 + 372, sy0 + 114), "Kundenempfang · HU / AU · Fahrerlaubnis", font=f_sub, fill=(212, 234, 252))
    dr.text((sx0 + 372, sy0 + 168), "Raiffeisenstraße 20  ·  34121 Kassel", font=load_font(25, True), fill=(195, 224, 248))

    # 13. [0..512, 1792..2048] Exit & Wayfinding Sign (`Ausfahrt -> Raiffeisenstraße`)
    wx0, wy0, wx1, wy1 = 8, 1800, 504, 2040
    dr.rectangle((wx0, wy0, wx1, wy1), fill=(246, 248, 252), outline=(0, 92, 169), width=10)
    dr.rectangle((wx0 + 10, wy0 + 10, wx1 - 10, wy0 + 78), fill=(0, 92, 169))
    dr.text((wx0 + 32, wy0 + 22), "AUSFAHRT   →", font=load_font(44, True), fill=(248, 250, 255))
    dr.text((wx0 + 32, wy0 + 98), "Raiffeisenstraße", font=load_font(42, True), fill=(20, 28, 38))
    dr.text((wx0 + 32, wy0 + 158), "Knorrstraße / B 3", font=load_font(34, True), fill=(64, 72, 82))

    # 14. [512..1024, 1792..2048] Accessible P Sign + Street Numbers `20` & `36`
    # Left half: P [Wheelchair]
    px0, py0, px1, py1 = 520, 1800, 760, 2040
    dr.rectangle((px0, py0, px1, py1), fill=(0, 92, 169), outline=(245, 248, 252), width=8)
    dr.text((px0 + 82, py0 + 16), "P", font=load_font(104, True), fill=(248, 250, 255))
    # Wheelchair emblem below
    dr.rectangle((px0 + 44, py0 + 128, px1 - 44, py1 - 18), fill=(248, 250, 255))
    dr.ellipse((px0 + 96, py0 + 166, px0 + 138, py0 + 208), outline=(0, 92, 169), width=6)
    dr.ellipse((px0 + 114, py0 + 136, px0 + 132, py0 + 154), fill=(0, 92, 169))
    dr.line([(px0 + 120, py0 + 156), (px0 + 120, py0 + 182), (px0 + 152, py0 + 182), (px0 + 162, py0 + 206)], fill=(0, 92, 169), width=6)
    # Right half top: House Number 20, bottom: House Number 36
    nx0, ny0, nx1, ny1 = 776, 1800, 1016, 1916
    dr.rectangle((nx0, ny0, nx1, ny1), fill=(245, 247, 250), outline=(0, 82, 156), width=8)
    dr.text((nx0 + 62, ny0 + 16), "20", font=load_font(76, True), fill=(0, 68, 134))
    nx0, ny0, nx1, ny1 = 776, 1924, 1016, 2040
    dr.rectangle((nx0, ny0, nx1, ny1), fill=(245, 247, 250), outline=(0, 82, 156), width=8)
    dr.text((nx0 + 62, ny0 + 16), "36", font=load_font(76, True), fill=(0, 68, 134))

    # 15. [1024..1536, 1536..2048] Pruefhalle Interior Backdrop (lit inspection bay + hydraulic lift + yellow pit stripes!)
    hx0, hy0, hx1, hy1 = 1032, 1544, 1528, 2040
    draw_gradient_rect(im, (hx0, hy0, hx1, hy1), (62, 68, 76), (34, 38, 44))
    # Bright ceiling fluorescent banks
    for lx in (hx0 + 50, hx0 + 200, hx0 + 350):
        dr.rectangle((lx, hy0 + 22, lx + 110, hy0 + 44), fill=(235, 246, 255))
    # Light grey painted workshop rear wall + TUEV blue stripe
    dr.rectangle((hx0 + 40, hy0 + 90, hx1 - 40, hy0 + 330), fill=(122, 130, 138))
    dr.rectangle((hx0 + 40, hy0 + 230, hx1 - 40, hy0 + 266), fill=(0, 92, 169))
    # Hydraulic lift posts (blue)
    dr.rectangle((hx0 + 108, hy0 + 120, hx0 + 134, hy0 + 390), fill=(0, 108, 192))
    dr.rectangle((hx1 - 134, hy0 + 120, hx1 - 108, hy0 + 390), fill=(0, 108, 192))
    # Inspection floor + yellow-black safety pit curb
    dr.rectangle((hx0, hy0 + 360, hx1, hy1), fill=(76, 82, 88))
    for k in range(0, 260, 24):
        col_s = (232, 186, 24) if (k // 24) % 2 == 0 else (26, 28, 32)
        dr.rectangle((hx0 + 120 + k, hy0 + 398, hx0 + 144 + k, hy0 + 414), fill=col_s)

    atlas_path = os.path.join(TEX_DIR, "th_signage_atlas.png")
    im.save(atlas_path, "PNG", optimize=True)
    print(f"  [ATLAS] th_signage_atlas.png ({W}x{H}) -> {os.path.getsize(atlas_path)//1024} KB", flush=True)


def main():
    build_pbr_textures()
    build_signage_atlas()
    print("[TEX] All TUEV Hessen Kassel textures generated cleanly!", flush=True)


if __name__ == "__main__":
    main()
