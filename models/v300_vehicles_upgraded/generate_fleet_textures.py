#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Extended PBR texture generator for DriveSim v3.0.0 Fleet Craftsmanship Upgrade:
  - Real PolyHaven scanned bark albedo + tangent normal + derived roughness maps
  - High-definition sawn timber end-grain (sapwood/heartwood rings, radial cracks, bark collar)
  - Authentic KVG Kassel Citaro O530 & NVV Regional Setra S315NF LED dot-matrix displays
  - Interior next-stop passenger TFT/LED displays, Nothahn emergency decals, wheelchair placards
  - German Euro license plates KS KV 530 (Citaro) & KS NV 315 (Setra)
  - Recessed crystal Hella/Setra headlamp optics & AC louver grille maps
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
PH_BARK_ALB = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300/textures_zob_v7/zob_v7_bark_chestnut.jpg"
PH_BARK_NOR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300/textures_zob_v7/zob_v7_bark_chestnut_nor.jpg"

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def _font(size, bold=True, mono=False):
    p = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def save_png(im, name):
    im.save(os.path.join(TEX_DIR, name), "PNG", optimize=True)


def fbm_noise(h, w, scales=(4, 12, 32), weights=(0.5, 0.3, 0.2), seed=99):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for sc, wt in zip(scales, weights):
        gh = max(2, h // sc)
        gw = max(2, w // sc)
        grid = rng.random((gh, gw), dtype=np.float32)
        up = np.asarray(Image.fromarray((grid * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC), dtype=np.float32) / 255.0
        acc += up * wt
        wsum += wt
    return np.clip(acc / max(wsum, 1e-6), 0.0, 1.0)


def gen_polyhaven_timber_textures():
    """Adapt real PolyHaven scanned bark albedo + normal map and build HD timber end-grain."""
    if os.path.exists(PH_BARK_ALB) and os.path.exists(PH_BARK_NOR):
        alb = Image.open(PH_BARK_ALB).convert("RGB").resize((1024, 1024), Image.LANCZOS)
        # Slightly deepen contrast and rich European spruce/chestnut forestry timber tone
        alb = ImageEnhance.Contrast(alb).enhance(1.18)
        alb = ImageEnhance.Color(alb).enhance(1.12)
        save_png(alb, "polyhaven_bark_albedo.png")

        nor = Image.open(PH_BARK_NOR).convert("RGB").resize((1024, 1024), Image.LANCZOS)
        save_png(nor, "polyhaven_bark_nor.png")

        # Derive physically realistic roughness map (0.76 on smooth ridge tops -> 0.96 inside deep fissures)
        gray = np.asarray(alb.convert("L"), dtype=np.float32) / 255.0
        rough = np.clip(0.97 - gray * 0.22, 0.72, 0.98) * 255.0
        save_png(Image.fromarray(rough.astype(np.uint8), "L"), "polyhaven_bark_rough.png")
    else:
        raise FileNotFoundError(f"Missing PolyHaven bark texture: {PH_BARK_ALB}")

    # Ultra-HD 1024x1024 Sawn Timber End-Grain (sapwood/heartwood annual rings, saw kerf, cracks, bark collar)
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx, cy = S * 0.5, S * 0.5
    ang = np.arctan2(yy - cy, xx - cx)
    n_big = fbm_noise(S, S, scales=(16, 48, 96), weights=(0.5, 0.35, 0.15), seed=711)
    n_fine = fbm_noise(S, S, scales=(2, 6, 16), weights=(0.5, 0.35, 0.15), seed=712)
    r = np.hypot(xx - cx, yy - cy) / (S * 0.48)
    # Organic asymmetric growth wobble (non-circular real log!)
    r_wob = np.maximum(
        r + (n_big - 0.5) * 0.065 + 0.018 * np.sin(ang * 3.0 + 0.6) + 0.010 * np.cos(ang * 5.0 - 1.1),
        0.001,
    )

    # Crisp latewood/earlywood concentric annual rings (sharper dark rings!)
    ring_phase = (r_wob * 24.0 + (n_fine - 0.5) * 0.28) % 1.0
    latewood = np.clip((ring_phase - 0.72) / 0.24, 0.0, 1.0)
    # Subtle chainsaw parallel kerf striations across cut face
    saw_kerf = (0.5 + 0.5 * np.sin((xx * 0.42 + yy * 0.14) + n_fine * 2.5)) * 0.08
    # Darker warm heartwood center, creamy bright fresh-cut sapwood outer zone
    heart = np.exp(-(r_wob / 0.52) ** 2.2) * 0.22
    pith = np.exp(-(r_wob / 0.045) ** 2.0) * 0.45
    # Rough dark outer bark collar ring at r > 0.88
    bark_rim = np.clip((r_wob - 0.875 + (n_fine - 0.5) * 0.045) / 0.025, 0.0, 1.0)

    # 4 natural radial drying cracks from pith outward
    crack = np.zeros((S, S), dtype=np.float32)
    for ca, clen, cw in [(0.38, 0.72, 0.014), (2.25, 0.62, 0.012), (-1.65, 0.55, 0.011), (-0.85, 0.38, 0.009)]:
        da = np.abs(np.arctan2(np.sin(ang - ca), np.cos(ang - ca)))
        w_eff = cw * np.clip(1.0 - r_wob / clen, 0.0, 1.0)
        crack = np.maximum(crack, np.clip(1.0 - da / np.maximum(w_eff, 1e-4), 0.0, 1.0) * (r_wob < clen))

    w_r = (224.0 - heart * 62.0 - latewood * 48.0 - pith * 120.0 - saw_kerf * 36.0 + (n_fine - 0.5) * 18.0) * (1.0 - crack * 0.74)
    w_g = (188.0 - heart * 58.0 - latewood * 50.0 - pith * 112.0 - saw_kerf * 34.0 + (n_fine - 0.5) * 16.0) * (1.0 - crack * 0.74)
    w_b = (128.0 - heart * 48.0 - latewood * 44.0 - pith * 86.0 - saw_kerf * 28.0 + (n_fine - 0.5) * 14.0) * (1.0 - crack * 0.74)

    rgb = np.stack([w_r, w_g, w_b], axis=-1)
    bark_col = np.array([58.0, 42.0, 30.0])[None, None, :] + (n_fine[:, :, None] - 0.5) * 32.0
    rgb = rgb * (1.0 - bark_rim[:, :, None]) + bark_col * bark_rim[:, :, None]
    end_im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    save_png(end_im, "timber_endgrain_hd.png")

    bump = np.clip(150.0 - latewood * 35.0 - crack * 120.0 + saw_kerf * 65.0 + bark_rim * 55.0 + (n_fine - 0.5) * 28.0, 0, 255)
    save_png(Image.fromarray(bump.astype(np.uint8), "L"), "timber_endgrain_bump.png")


def gen_led_matrix(W, H, line_num, dest_top, dest_bot, out_name, amber_rgb=(255, 168, 20)):
    """Generate authentic German bus amber LED dot-matrix destination sign with discrete LED grid."""
    base = Image.new("RGB", (W, H), (10, 11, 13))
    d = ImageDraw.Draw(base)
    if line_num and dest_top:
        f_num = _font(int(H * (0.58 if len(line_num) <= 2 else 0.48)), bold=True)
        d.text((int(W * 0.025), int(H * (0.16 if len(line_num) <= 2 else 0.22))), line_num, fill=amber_rgb, font=f_num)
        x_txt = int(W * 0.23) if len(line_num) <= 2 else int(W * 0.26)
        max_w = W - x_txt - int(W * 0.03)
        sz_top = int(H * 0.34)
        while sz_top > 14 and (d.textbbox((0, 0), dest_top, font=_font(sz_top, bold=True))[2] > max_w):
            sz_top -= 2
        f_top = _font(sz_top, bold=True)
        d.text((x_txt, int(H * 0.13)), dest_top, fill=amber_rgb, font=f_top)
        if dest_bot:
            sz_bot = int(H * 0.24)
            while sz_bot > 12 and (d.textbbox((0, 0), dest_bot, font=_font(sz_bot, bold=True))[2] > max_w):
                sz_bot -= 2
            f_bot = _font(sz_bot, bold=True)
            d.text((x_txt, int(H * 0.56)), dest_bot, fill=(242, 146, 18), font=f_bot)
    else:
        # Rear compact line number only
        f_num = _font(int(H * 0.68), bold=True)
        bb = d.textbbox((0, 0), line_num, font=f_num)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text(((W - tw) // 2, (H - th) // 2 - int(H * 0.06)), line_num, fill=amber_rgb, font=f_num)

    # Apply realistic circular LED diode pitch mask + subtle warm bloom
    arr = np.asarray(base, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pitch = max(4.0, H / 26.0)
    dx = ((xx % pitch) - pitch * 0.5) / (pitch * 0.5)
    dy = ((yy % pitch) - pitch * 0.5) / (pitch * 0.5)
    dot = np.clip(1.25 - np.hypot(dx, dy) * 1.15, 0.14, 1.0)
    # Dark unlit LED matrix background dots
    bg_dots = np.stack([dot * 16.0, dot * 15.0, dot * 14.0], axis=-1)
    lit = arr * (0.28 + 0.92 * dot[:, :, None])
    out = np.maximum(lit, bg_dots)
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    save_png(im, out_name)


def gen_nextstop_tft(line_num, next_stop, agency, bg_rgb, accent_rgb, out_name):
    """Interior passenger next-stop LED/TFT display."""
    W, H = 512, 160
    im = Image.new("RGB", (W, H), bg_rgb)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, W - 7, H - 7], radius=10, fill=(14, 18, 26), outline=accent_rgb, width=4)
    d.rectangle([10, 10, W - 11, 52], fill=accent_rgb)
    d.text((22, 16), f"Linie {line_num}   |   {agency}", fill=(250, 252, 255), font=_font(22, bold=True))
    d.text((22, 66), "Naechster Halt:", fill=(168, 188, 210), font=_font(18, bold=False))
    d.text((22, 96), next_stop, fill=(255, 206, 54), font=_font(34, bold=True))
    save_png(im, out_name)


def gen_bus_plate(city, letters, digits, prefix):
    W, H = 512, 112
    img = Image.new("RGB", (W, H), (242, 243, 240))
    d = ImageDraw.Draw(img)
    bump = Image.new("L", (W, H), 120)
    db = ImageDraw.Draw(bump)
    d.rounded_rectangle([2, 2, W - 3, H - 3], radius=8, outline=(18, 20, 24), width=5)
    db.rounded_rectangle([2, 2, W - 3, H - 3], radius=8, outline=220, width=5)
    d.rectangle([6, 6, 56, H - 7], fill=(16, 54, 148))
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        d.ellipse([31 + 15 * math.cos(a) - 2, 34 + 15 * math.sin(a) - 2, 31 + 15 * math.cos(a) + 2, 34 + 15 * math.sin(a) + 2], fill=(246, 208, 32))
    d.text((19, 66), "D", fill=(248, 248, 248), font=_font(28, bold=True))
    f_pl = _font(64, bold=True)
    d.text((70, 18), city, fill=(14, 16, 18), font=f_pl)
    db.text((70, 18), city, fill=245, font=f_pl)
    d.ellipse([174, 22, 198, 46], fill=(230, 168, 24), outline=(40, 40, 44), width=2)
    d.ellipse([173, 56, 199, 82], fill=(205, 34, 34), outline=(220, 220, 220), width=2)
    d.ellipse([179, 62, 193, 76], fill=(26, 86, 175))
    reg = f"{letters} {digits}"
    d.text((216, 18), reg, fill=(14, 16, 18), font=f_pl)
    db.text((216, 18), reg, fill=245, font=f_pl)
    save_png(img, f"plate_{prefix}_albedo.png")
    save_png(bump.filter(ImageFilter.GaussianBlur(radius=0.8)), f"plate_{prefix}_bump.png")


def gen_bus_signage_and_optics():
    # Emergency door-release Nothahn decal (256x128)
    nh = Image.new("RGB", (256, 128), (206, 24, 20))
    dn = ImageDraw.Draw(nh)
    dn.rounded_rectangle([6, 6, 250, 122], radius=10, fill=(214, 28, 22), outline=(245, 245, 245), width=4)
    dn.text((26, 22), "NOTHAHN", fill=(252, 252, 252), font=_font(36, bold=True))
    dn.text((26, 74), "TUEROEFFNUNG", fill=(250, 228, 120), font=_font(22, bold=True))
    save_png(nh, "bus_nothahn_decal.png")

    # Wheelchair / stroller blue transit placard (256x256)
    wc = Image.new("RGB", (256, 256), (18, 86, 168))
    dw = ImageDraw.Draw(wc)
    dw.rounded_rectangle([8, 8, 248, 248], radius=18, fill=(16, 90, 178), outline=(245, 248, 252), width=8)
    # Stylized white wheelchair symbol
    dw.ellipse([108, 42, 144, 78], fill=(248, 250, 252))
    dw.line([(122, 82), (122, 142), (176, 142), (196, 194)], fill=(248, 250, 252), width=14)
    dw.arc([64, 118, 166, 220], start=20, end=270, fill=(248, 250, 252), width=14)
    save_png(wc, "bus_wheelchair_sign.png")

    # Roof AC intake louver grille bump & albedo (512x256)
    W, H = 512, 256
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    slats = np.clip(np.sin(yy * (2.0 * math.pi / 16.0)) * 2.5, -1.0, 1.0) * 0.5 + 0.5
    ribs = (np.abs((xx % 64) - 32) > 29).astype(np.float32)
    v = np.clip(36.0 + slats * 48.0 + ribs * 32.0, 20, 140)
    save_png(Image.fromarray(np.stack([v, v * 1.02, v * 1.05], axis=-1).astype(np.uint8), "RGB"), "bus_ac_louver_albedo.png")
    save_png(Image.fromarray(np.clip(80.0 + slats * 140.0 + ribs * 30.0, 0, 255).astype(np.uint8), "L"), "bus_ac_louver_bump.png")

    # 1998 Hella Citaro O530 double-projector optical housing face (512x256)
    ch = Image.new("RGB", (512, 256), (26, 28, 32))
    dc = ImageDraw.Draw(ch)
    dc.rounded_rectangle([8, 8, 504, 248], radius=16, fill=(32, 35, 40), outline=(92, 98, 108), width=6)
    for cx in (148, 364):
        for k in range(20, 0, -1):
            f = k / 20.0
            val = int(115 + 135 * (1.0 - f * 0.72))
            dc.ellipse([cx - 94 * f, 128 - 94 * f, cx + 94 * f, 128 + 94 * f], fill=(val, val, min(255, int(val * 1.03))))
        dc.ellipse([cx - 32, 96, cx + 32, 160], fill=(235, 242, 252), outline=(145, 160, 180), width=4)
        dc.ellipse([cx - 14, 114, cx + 14, 142], fill=(255, 254, 245))
    save_png(ch, "citaro_headlight_optics.png")


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_polyhaven_timber_textures()
    gen_led_matrix(1024, 192, "10", "Rasenallee", "Koenigsplatz - KVG Kassel", "citaro_matrix_front.png")
    gen_led_matrix(512, 128, "10", "Rasenallee", "KVG Kassel", "citaro_matrix_side.png")
    gen_led_matrix(256, 160, "10", "", "", "citaro_matrix_rear.png")
    gen_nextstop_tft("10", "Koenigsplatz", "KVG Kassel", (16, 46, 98), (22, 112, 196), "citaro_nextstop_tft.png")

    gen_led_matrix(1024, 192, "500", "Kassel Hauptbahnhof", "NVV Regionalbus Nordhessen", "setra_matrix_front.png")
    gen_led_matrix(512, 128, "500", "Kassel Hbf", "NVV Regional", "setra_matrix_side.png")
    gen_led_matrix(256, 160, "500", "", "", "setra_matrix_rear.png")
    gen_nextstop_tft("500", "Kassel Hbf", "NVV Nordhessen", (12, 68, 72), (16, 142, 138), "setra_nextstop_tft.png")

    gen_bus_plate("KS", "KV", "530", "ks_kv_530")
    gen_bus_plate("KS", "NV", "315", "ks_nv_315")
    gen_bus_signage_and_optics()
    print("[FLEET TEXTURES] Generated all PolyHaven bark, timber end-grain, KVG Citaro, and NVV Setra PBR textures.")


if __name__ == "__main__":
    main()
