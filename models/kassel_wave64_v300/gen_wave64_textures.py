#!/usr/bin/env python3
"""
Generate high-resolution crisp PNG signage atlas for Wave 64 (2048x1024, 0 Cyrillic!):
  - carlsdorf_1686    : Blue/gold "HUGENOTTENDORF CARLSDORF * 1686 | HUGENOTTENKIRCHE"
  - datterode_kirche  : Bronze/gold "EV. KIRCHE DATTERODE | RINGGAU"
  - b7_b400_datterode : Yellow German federal highway sign "B 7 / B 400 | Datterode -> Eschwege / Eisenach"
  - schrecksbach_kir  : Bronze/gold "EV. KIRCHE SCHRECKSBACH | SCHWALM"
  - b254_schrecksbach : Yellow German federal highway sign "B 254 | Schrecksbach -> Schwalmstadt / Alsfeld"
  - neukirchen_kirche : Bronze/gold "EV. KIRCHE NEUKIRCHEN | HAUNETAL"
  - burg_hauneck_1350 : Stone/gold "BURGRUINE HAUNECK * 1350 | STOPPELSBERG 525 m"
  - zuse_neukirchen   : Slate/gold "KONRAD-ZUSE-PLATZ | HAUNETAL-NEUKIRCHEN"
  - clock_black / clock_white: Crisp ornate clock dials!
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave64_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def get_font(size, bold=True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) // 2, y0 + (y1 - y0 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def draw_clock(dr, x0, y0, size, dark=True):
    cx, cy = x0 + size // 2, y0 + size // 2
    r = size // 2 - 8
    bg = (22, 26, 32) if dark else (244, 242, 234)
    fg = (232, 192, 68) if dark else (24, 26, 30)
    rim = (212, 170, 56) if dark else (44, 48, 54)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=rim, width=10)
    dr.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], outline=rim, width=3)
    for k in range(12):
        a = math.radians(k * 30 - 90)
        r0 = r - (34 if k % 3 == 0 else 24)
        r1 = r - 10
        w = 7 if k % 3 == 0 else 4
        dr.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                 (cx + math.cos(a) * r1, cy + math.sin(a) * r1)], fill=fg, width=w)
    for ang_deg, frac, w in [(-150, 0.52, 9), (-30, 0.74, 6)]:
        a = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + math.cos(a) * r * frac, cy + math.sin(a) * r * frac)], fill=fg, width=w)
    dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=fg)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (36, 40, 46))
    dr = ImageDraw.Draw(img)

    # 1. carlsdorf_1686: (4, 4, 1016, 240)
    dr.rectangle([4, 4, 1016, 240], fill=(22, 54, 102), outline=(232, 196, 98), width=8)
    draw_centered(dr, (20, 26, 1000, 134), "HUGENOTTENDORF CARLSDORF * 1686", get_font(44, True), (254, 242, 194))
    draw_centered(dr, (20, 138, 1000, 222), "EV. HUGENOTTENKIRCHE  *  HOFGEISMAR", get_font(34, True), (238, 242, 250))

    # 2. datterode_kirche: (1040, 4, 1680, 240)
    dr.rectangle([1040, 4, 1680, 240], fill=(58, 42, 30), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 28, 1666, 128), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 128, 1666, 214), "DATTERODE * RINGGAU", get_font(38, True), (242, 238, 226))

    # 3. clock_black: (1704, 4, 2040, 340)
    draw_clock(dr, 1704, 4, 336, dark=True)

    # 4. b7_b400_datterode: (4, 264, 1016, 500) -- Yellow German Federal Highway Sign!
    dr.rectangle([4, 264, 1016, 500], fill=(246, 204, 24), outline=(18, 20, 24), width=10)
    draw_centered(dr, (24, 284, 996, 396), "B 7  /  B 400   Datterode", get_font(62, True), (18, 20, 24))
    draw_centered(dr, (24, 404, 996, 480), "Eschwege   <--   Ringgau   -->   Eisenach", get_font(36, True), (18, 20, 24))

    # 5. schrecksbach_kir: (1040, 264, 1680, 500)
    dr.rectangle([1040, 264, 1680, 500], fill=(58, 42, 32), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 288, 1666, 390), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 394, 1666, 480), "SCHRECKSBACH * SCHWALM", get_font(34, True), (242, 238, 226))

    # 6. clock_white: (1704, 364, 2040, 700)
    draw_clock(dr, 1704, 364, 336, dark=False)

    # 7. b254_schrecksbach: (4, 524, 1016, 760)
    dr.rectangle([4, 524, 1016, 760], fill=(246, 204, 24), outline=(18, 20, 24), width=10)
    draw_centered(dr, (24, 544, 996, 656), "B 254   Schrecksbach", get_font(66, True), (18, 20, 24))
    draw_centered(dr, (24, 664, 996, 740), "Schwalmstadt   <--   Rotkaeppchenland   -->   Alsfeld", get_font(32, True), (18, 20, 24))

    # 8. neukirchen_kirche: (1040, 524, 1680, 760)
    dr.rectangle([1040, 524, 1680, 760], fill=(56, 42, 32), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 548, 1666, 650), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 654, 1666, 740), "NEUKIRCHEN * HAUNETAL", get_font(34, True), (242, 238, 226))

    # 9. burg_hauneck_1350: (4, 784, 1016, 1016)
    dr.rectangle([4, 784, 1016, 1016], fill=(54, 44, 36), outline=(228, 192, 96), width=8)
    draw_centered(dr, (20, 804, 1000, 912), "BURGRUINE HAUNECK * 1350", get_font(54, True), (254, 236, 178))
    draw_centered(dr, (20, 916, 1000, 998), "STOPPELSBERG 525 m  *  HAUNETAL", get_font(36, True), (238, 234, 224))

    # 10. zuse_neukirchen: (1040, 784, 2040, 1016)
    dr.rectangle([1040, 784, 2040, 1016], fill=(34, 48, 68), outline=(228, 196, 102), width=8)
    draw_centered(dr, (1060, 806, 2020, 912), "KONRAD-ZUSE-PLATZ", get_font(58, True), (252, 240, 192))
    draw_centered(dr, (1060, 916, 2020, 996), "HAUNETAL-NEUKIRCHEN  *  COMPUTER-PIONIER", get_font(32, True), (236, 240, 246))

    out = os.path.join(TEX_DIR, "w64_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
