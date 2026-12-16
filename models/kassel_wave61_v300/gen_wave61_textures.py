#!/usr/bin/env python3
"""
Generate high-resolution crisp PNG signage atlas for Wave 61 (2048x1024, 0 Cyrillic!):
  - kloster_hasungen  : Dark-stone/gold "KLOSTER HASUNGEN * 1074 | BURGHASUNGEN 480 m"
  - burghasungen_mus  : Bronze/cream "KLOSTERMUSEUM BURGHASUNGEN"
  - gieselwerder_kir  : Bronze/gold "EV. CHRISTUSKIRCHE | GIESELWERDER"
  - gieselwerder_rat  : Cream/oak "RATHAUS GIESELWERDER * MUEHLENPLATZ | WESERTAL"
  - allendorf_kirche  : Bronze/gold "EV. KIRCHE ALLENDORF (EDER)"
  - viessmann_logo    : Iconic white/orange-red "VIESSMANN" industrial headquarters roof logo (ref_viessmann.jpg!)
  - viessmann_flag    : Vertical bright orange-red "VIESSMANN" banner flag!
  - doernberg_kirche  : Bronze/gold "EV. KIRCHE DOERNBERG | HABICHTSWALD"
  - naturpark_habicht : Forest-green/cream "NATURPARKZENTRUM HABICHTSWALD | HOHER DOERNBERG 579 m"
  - clock_black / clock_white: Crisp ornate clock dials!
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave61_v300/textures"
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

    # 1. kloster_hasungen: (4, 4, 1016, 240)
    dr.rectangle([4, 4, 1016, 240], fill=(56, 46, 38), outline=(224, 190, 96), width=8)
    draw_centered(dr, (20, 26, 1000, 134), "KLOSTER HASUNGEN * 1074", get_font(56, True), (252, 236, 178))
    draw_centered(dr, (20, 140, 1000, 222), "BENEDIKTINERABTEI  *  BURGHASUNGEN 480 m", get_font(32, True), (238, 234, 224))

    # 2. gieselwerder_kir: (1040, 4, 1680, 240)
    dr.rectangle([1040, 4, 1680, 240], fill=(58, 42, 30), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 28, 1666, 128), "CHRISTUSKIRCHE", get_font(52, True), (252, 234, 176))
    draw_centered(dr, (1054, 128, 1666, 214), "GIESELWERDER * WESERTAL", get_font(34, True), (242, 238, 226))

    # 3. clock_black: (1704, 4, 2040, 340)
    draw_clock(dr, 1704, 4, 336, dark=True)

    # 4. gieselwerder_rat: (4, 264, 1016, 500)
    dr.rectangle([4, 264, 1016, 500], fill=(244, 240, 228), outline=(146, 44, 32), width=8)
    draw_centered(dr, (20, 284, 1000, 392), "RATHAUS GIESELWERDER", get_font(58, True), (46, 36, 28))
    draw_centered(dr, (20, 400, 1000, 480), "MUEHLENPLATZ  *  OBERWESER  *  WESERTAL", get_font(32, True), (146, 44, 32))

    # 5. allendorf_kirche: (1040, 264, 1680, 500)
    dr.rectangle([1040, 264, 1680, 500], fill=(58, 42, 32), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 288, 1666, 390), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 394, 1666, 480), "ALLENDORF (EDER)", get_font(40, True), (242, 238, 226))

    # 6. clock_white: (1704, 364, 2040, 700)
    draw_clock(dr, 1704, 364, 336, dark=False)

    # 7. viessmann_logo: (4, 524, 1016, 760) -- iconic white panel w/ bold VIESSMANN orange-red typography (ref_viessmann.jpg!)
    dr.rectangle([4, 524, 1016, 760], fill=(248, 249, 251), outline=(210, 214, 220), width=6)
    draw_centered(dr, (20, 540, 1000, 686), "VIESSMANN", get_font(118, True), (236, 62, 28))
    draw_centered(dr, (20, 688, 1000, 746), "ALLENDORF (EDER)  *  CLIMATE SOLUTIONS", get_font(32, True), (72, 82, 92))

    # 8. doernberg_kirche: (1040, 524, 1680, 760)
    dr.rectangle([1040, 524, 1680, 760], fill=(56, 42, 32), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 548, 1666, 650), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 654, 1666, 740), "DOERNBERG * HABICHTSWALD", get_font(32, True), (242, 238, 226))

    # 9. naturpark_habicht: (4, 784, 1016, 1016)
    dr.rectangle([4, 784, 1016, 1016], fill=(28, 84, 48), outline=(238, 232, 206), width=8)
    draw_centered(dr, (20, 804, 1000, 912), "NATURPARKZENTRUM HABICHTSWALD", get_font(44, True), (255, 252, 240))
    draw_centered(dr, (20, 916, 1000, 998), "HOHER DOERNBERG 579 m  *  ALPENPFAD", get_font(34, True), (232, 216, 128))

    # 10. burghasungen_mus: (1040, 784, 1680, 1016)
    dr.rectangle([1040, 784, 1680, 1016], fill=(66, 52, 38), outline=(224, 192, 112), width=7)
    draw_centered(dr, (1054, 808, 1666, 910), "KLOSTERMUSEUM", get_font(48, True), (252, 236, 180))
    draw_centered(dr, (1054, 914, 1666, 996), "BURGHASUNGEN", get_font(42, True), (242, 238, 226))

    # 11. viessmann_flag: (1704, 724, 2040, 1016) -- bright orange-red corporate flag banner!
    dr.rectangle([1704, 724, 2040, 1016], fill=(236, 62, 28), outline=(255, 255, 255), width=6)
    draw_centered(dr, (1716, 780, 2028, 956), "VIESSMANN", get_font(44, True), (255, 255, 255))

    out = os.path.join(TEX_DIR, "w61_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
