#!/usr/bin/env python3
"""
Generate high-resolution baseline PNG/JPEG textures for Wave 56:
  1. w56_waldeck_slate_wall.jpg (512x512 baseline JPEG, 0 SOF2 -- authentic Waldeck black-slate house wall cladding!)
  2. w56_sign_atlas.png (2048x1024 crisp PNG -- 0 Cyrillic!):
     - heckershausen_rt4   : Blue/white DB/NVV "Ahnatal-Heckershausen | RT4 Wolfhagen <-> Kassel Hbf"
     - heckershausen_kirche: Dark-bronze "EV. KIRCHE HECKERSHAUSEN | AHNATAL"
     - allendorf_rathaus   : Cream/oak "RATHAUS ALLENDORF * 1500 | BAD SOODEN-ALLENDORF"
     - allendorf_hochzeit  : Slate/gold "HOCHZEITSHAUS * 1667"
     - allendorf_st_crucis : Bronze/gold "ST. CRUCIS KIRCHE | ALLENDORF"
     - allendorf_steintor  : Stone/gold heraldic coat of arms crest for medieval Steintor archway!
     - adorf_johannis      : Bronze/gold "ST. JOHANNIS KIRCHE | DIEMELSEE-ADORF"
     - grube_christiane    : Slate/amber "BESUCHERBERGWERK GRUBE CHRISTIANE | SCHACHT MARTENBERG"
     - goddelsheim_kirche  : Bronze/gold "EV. KIRCHE GODDELSHEIM | LICHTENFELS"
     - clock_black / clock_white: Crisp ornate clock dials!
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300/textures"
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


def gen_waldeck_slate_wall():
    """Authentic Waldeck-Frankenberg overlapping dark blue-grey diamond/fish-scale slate wall cladding!"""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (44, 48, 54))
    dr = ImageDraw.Draw(img)
    rng = random.Random(5601)
    row_h = 32
    col_w = 42
    for row in range(H // row_h + 2):
        y0 = row * row_h
        x_off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, W // col_w + 2):
            x0 = col * col_w + x_off
            shade = rng.randint(-9, 10)
            c = (max(24, min(72, 47 + shade)), max(28, min(78, 52 + shade)), max(34, min(86, 59 + shade)))
            poly = [
                (x0, y0),
                (x0 + col_w - 2, y0),
                (x0 + col_w - 2, y0 + row_h - 6),
                (x0 + col_w // 2, y0 + row_h),
                (x0, y0 + row_h - 6),
            ]
            dr.polygon(poly, fill=c, outline=(25, 28, 32))
            dr.line([(x0 + 2, y0 + 2), (x0 + col_w - 4, y0 + 2)], fill=(64 + shade, 69 + shade, 77 + shade), width=1)
    out = os.path.join(TEX_DIR, "w56_waldeck_slate_wall.jpg")
    img.save(out, "JPEG", quality=88, progressive=False, optimize=False)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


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
    # 10:10 clock hands
    for ang_deg, frac, w in [(-150, 0.52, 9), (-30, 0.74, 6)]:
        a = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + math.cos(a) * r * frac, cy + math.sin(a) * r * frac)], fill=fg, width=w)
    dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=fg)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (36, 40, 46))
    dr = ImageDraw.Draw(img)

    # 1. heckershausen_rt4: (4, 4, 1016, 240)
    dr.rectangle([4, 4, 1016, 240], fill=(16, 54, 128), outline=(242, 244, 248), width=8)
    dr.rectangle([28, 34, 152, 134], fill=(238, 192, 18), outline=(255, 255, 255), width=4)
    draw_centered(dr, (28, 34, 152, 134), "RT4", get_font(54, True), (18, 22, 30))
    draw_centered(dr, (170, 26, 995, 136), "Ahnatal-Heckershausen", get_font(62, True), (255, 255, 255))
    dr.rectangle([24, 152, 996, 222], fill=(242, 245, 250))
    draw_centered(dr, (24, 152, 996, 222), "RegioTram RT4  |  Wolfhagen  <->  Kassel Hbf", get_font(34, True), (16, 48, 112))

    # 2. heckershausen_kirche: (1040, 4, 1680, 240)
    dr.rectangle([1040, 4, 1680, 240], fill=(66, 44, 30), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1056, 28, 1664, 128), "EV. KIRCHE", get_font(56, True), (248, 232, 176))
    draw_centered(dr, (1056, 124, 1664, 214), "HECKERSHAUSEN", get_font(46, True), (242, 238, 224))

    # 3. clock_black: (1704, 4, 2040, 340)
    draw_clock(dr, 1704, 4, 336, dark=True)

    # 4. allendorf_rathaus: (4, 264, 1016, 500)
    dr.rectangle([4, 264, 1016, 500], fill=(50, 36, 28), outline=(228, 192, 96), width=8)
    draw_centered(dr, (20, 284, 1000, 396), "RATHAUS ALLENDORF * 1500", get_font(54, True), (252, 236, 178))
    draw_centered(dr, (20, 404, 1000, 482), "BAD SOODEN-ALLENDORF  *  MARKTPLATZ", get_font(32, True), (236, 232, 220))

    # 5. allendorf_hochzeit: (1040, 264, 1680, 500)
    dr.rectangle([1040, 264, 1680, 500], fill=(54, 62, 66), outline=(220, 212, 196), width=7)
    draw_centered(dr, (1054, 286, 1666, 396), "HOCHZEITSHAUS", get_font(54, True), (252, 248, 236))
    draw_centered(dr, (1054, 404, 1666, 482), "1667/68  *  ALLENDORF", get_font(34, True), (228, 194, 112))

    # 6. clock_white: (1704, 364, 2040, 700)
    draw_clock(dr, 1704, 364, 336, dark=False)

    # 7. allendorf_st_crucis: (4, 524, 1016, 760)
    dr.rectangle([4, 524, 1016, 760], fill=(64, 42, 28), outline=(226, 188, 88), width=8)
    draw_centered(dr, (20, 546, 1000, 656), "ST. CRUCIS KIRCHE", get_font(62, True), (252, 234, 174))
    draw_centered(dr, (20, 664, 1000, 742), "ALTSTADT ALLENDORF  *  BAD SOODEN-ALLENDORF", get_font(30, True), (240, 236, 224))

    # 8. adorf_johannis: (1040, 524, 1680, 760)
    dr.rectangle([1040, 524, 1680, 760], fill=(56, 40, 30), outline=(222, 186, 92), width=7)
    draw_centered(dr, (1054, 548, 1666, 656), "ST. JOHANNIS", get_font(56, True), (252, 234, 176))
    draw_centered(dr, (1054, 664, 1666, 742), "DIEMELSEE-ADORF * WALDECK", get_font(30, True), (238, 234, 222))

    # 9. grube_christiane: (4, 784, 1016, 1016)
    dr.rectangle([4, 784, 1016, 1016], fill=(38, 42, 48), outline=(232, 176, 44), width=8)
    dr.rectangle([24, 804, 996, 896], fill=(164, 42, 28))
    draw_centered(dr, (24, 804, 996, 896), "BESUCHERBERGWERK GRUBE CHRISTIANE", get_font(40, True), (255, 250, 238))
    draw_centered(dr, (24, 906, 996, 998), "SCHACHT MARTENBERG  *  EISENERZBERGBAU ADORF", get_font(30, True), (242, 212, 124))

    # 10. goddelsheim_kirche: (1040, 784, 1680, 1016)
    dr.rectangle([1040, 784, 1680, 1016], fill=(54, 42, 34), outline=(224, 188, 92), width=7)
    draw_centered(dr, (1054, 806, 1666, 912), "EV. KIRCHE", get_font(54, True), (252, 234, 176))
    draw_centered(dr, (1054, 916, 1666, 996), "GODDELSHEIM * LICHTENFELS", get_font(32, True), (240, 236, 224))

    # 11. allendorf_steintor (heraldic sandstone shield): (1704, 724, 2040, 1016)
    dr.rectangle([1704, 724, 2040, 1016], fill=(184, 162, 126), outline=(112, 94, 68), width=6)
    # Carved stone heraldic shield + medieval gate emblem!
    shield = [(1780, 760), (1964, 760), (1964, 890), (1872, 982), (1780, 890)]
    dr.polygon(shield, fill=(214, 194, 154), outline=(92, 74, 52))
    dr.rectangle([1820, 825, 1924, 905], fill=(138, 114, 82), outline=(86, 68, 46), width=4)
    dr.pieslice([1846, 855, 1898, 925], 180, 360, fill=(64, 50, 36))
    draw_centered(dr, (1716, 976, 2028, 1010), "STEINTOR", get_font(26, True), (64, 48, 32))

    out = os.path.join(TEX_DIR, "w56_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_waldeck_slate_wall()
    gen_sign_atlas()
