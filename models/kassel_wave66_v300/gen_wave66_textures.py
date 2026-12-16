#!/usr/bin/env python3
"""
Generate high-resolution crisp PNG signage atlas for Wave 66 (2048x1024, 0 Cyrillic!):
  - freienhagen_kir   : Bronze/gold "EV. STADTKIRCHE FREIENHAGEN | WALDECK"
  - wrexen_kirche     : Bronze/gold "EV. KIRCHE WREXEN | DIEMELSTADT"
  - b7_a44_wrexen     : Yellow/blue "B 7 / A 44 Wrexen | Diemelstadt -> Warburg / Kassel"
  - singlis_kirche    : Bronze/gold "EV. KIRCHE SINGLIS | BORKEN * SINGLISER SEE"
  - ermschwerd_kir    : Bronze/gold "EV. KIRCHE ERMSCHWERD | WITZENHAUSEN"
  - schloss_ermsch    : Cream/crimson "SCHLOSS ERMSCHWERD * 1592 | RITTERGUT WERRATAL"
  - clock_black / clock_white: Crisp ornate clock dials!
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave66_v300/textures"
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

    # 1. freienhagen_kir: (4, 4, 1016, 240)
    dr.rectangle([4, 4, 1016, 240], fill=(56, 42, 32), outline=(228, 192, 96), width=8)
    draw_centered(dr, (20, 26, 1000, 134), "EV. STADTKIRCHE FREIENHAGEN", get_font(52, True), (254, 236, 178))
    draw_centered(dr, (20, 138, 1000, 222), "STADT WALDECK  *  NORDHESSEN", get_font(34, True), (238, 234, 224))

    # 2. wrexen_kirche: (1040, 4, 1680, 240)
    dr.rectangle([1040, 4, 1680, 240], fill=(58, 42, 30), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 28, 1666, 128), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 128, 1666, 214), "WREXEN * DIEMELSTADT", get_font(36, True), (242, 238, 226))

    # 3. clock_black: (1704, 4, 2040, 340)
    draw_clock(dr, 1704, 4, 336, dark=True)

    # 4. b7_a44_wrexen: (4, 264, 1016, 500)
    dr.rectangle([4, 264, 1016, 500], fill=(246, 204, 24), outline=(18, 20, 24), width=10)
    dr.rectangle([32, 294, 168, 386], fill=(16, 72, 164), outline=(255, 255, 255), width=4)
    draw_centered(dr, (32, 294, 168, 386), "A 44", get_font(44, True), (255, 255, 255))
    draw_centered(dr, (186, 284, 994, 394), "B 7   Diemelstadt-Wrexen", get_font(56, True), (18, 20, 24))
    draw_centered(dr, (24, 404, 996, 480), "Warburg   <--   Diemeltal   -->   Kassel", get_font(36, True), (18, 20, 24))

    # 5. singlis_kirche: (1040, 264, 1680, 500)
    dr.rectangle([1040, 264, 1680, 500], fill=(56, 42, 32), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 288, 1666, 390), "EV. KIRCHE SINGLIS", get_font(48, True), (252, 234, 176))
    draw_centered(dr, (1054, 394, 1666, 480), "BORKEN * SINGLISER SEE", get_font(34, True), (242, 238, 226))

    # 6. clock_white: (1704, 364, 2040, 700)
    draw_clock(dr, 1704, 364, 336, dark=False)

    # 7. schloss_ermsch: (4, 524, 1016, 760)
    dr.rectangle([4, 524, 1016, 760], fill=(244, 238, 224), outline=(144, 38, 28), width=8)
    draw_centered(dr, (20, 544, 1000, 654), "SCHLOSS ERMSCHWERD * 1592", get_font(52, True), (46, 34, 26))
    draw_centered(dr, (20, 662, 1000, 742), "RITTERGUT  *  WITZENHAUSEN  *  WERRATAL", get_font(32, True), (144, 38, 28))

    # 8. ermschwerd_kir: (1040, 524, 1680, 760)
    dr.rectangle([1040, 524, 1680, 760], fill=(56, 42, 32), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 548, 1666, 650), "EV. KIRCHE", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 654, 1666, 740), "ERMSCHWERD * WERRA", get_font(36, True), (242, 238, 226))

    # 9. singliser_see_sign: (4, 784, 1016, 1016)
    dr.rectangle([4, 784, 1016, 1016], fill=(20, 76, 126), outline=(238, 242, 246), width=8)
    draw_centered(dr, (20, 804, 1000, 912), "SINGLISER SEE  *  BORKEN", get_font(58, True), (255, 255, 255))
    draw_centered(dr, (20, 916, 1000, 998), "NATURBADESEE  *  SCHWALM-EDER-KREIS", get_font(34, True), (222, 238, 252))

    out = os.path.join(TEX_DIR, "w66_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
