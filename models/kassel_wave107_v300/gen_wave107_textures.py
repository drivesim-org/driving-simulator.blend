#!/usr/bin/env python3
"""
Generate Wave 107 2048x1024 baseline PNG Signage, Clock & Baroque Inscription Atlas:
  - EV. KIRCHE ALLMUTHSHAUSEN (Homberg (Efze) * Romanik 12. Jh. * 1781)
  - FACHWERKKAPELLE MALKOMES (Schenklengsfeld * Anno 1734) + authentic white Baroque inscription panel!
  - KLOSTER BLANKENHEIM (Augustinerkloster * Gegr. 1190 / 1229)
  - DORFKIRCHE LISCHEID (Gilserberg * Landbaumeister Selig * 1855)
  - Crisp black-and-white tower clock dial (for Lischeid 1855 Dachreiter!)
  - 4 crisp yellow German Ortsschilder / verge signs (Allmuthshausen, Malkomes L 3171, Blankenheim K 74, Lischeid B 3)
Strictly baseline PNG, 0 Cyrillic!
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave107_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def get_font(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def get_serif(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) // 2 - bb[0]
    ty = y0 + (y1 - y0 - th) // 2 - bb[1]
    draw.text((tx, ty), text, font=font, fill=fill)


def draw_plaque(draw, box, title, sub, bg=(34, 30, 26), border=(214, 176, 86), fg=(248, 244, 232), sub_fg=(222, 198, 134)):
    x0, y0, x1, y1 = box
    w = x1 - x0
    draw.rectangle(box, fill=bg, outline=border, width=8)
    draw.rectangle((x0 + 14, y0 + 14, x1 - 14, y1 - 14), outline=border, width=3)
    tsize = 44 if w >= 900 else (26 if len(title) > 21 else 32)
    ssize = 26 if w >= 900 else 19
    draw_centered(draw, (x0 + 24, y0 + 26, x1 - 24, y0 + int((y1 - y0) * 0.56)), title, get_font(tsize, True), fg)
    draw_centered(draw, (x0 + 24, y0 + int((y1 - y0) * 0.54), x1 - 24, y1 - 24), sub, get_font(ssize, False), sub_fg)


def draw_yellow_sign(draw, box, town, sub, route=""):
    x0, y0, x1, y1 = box
    w = x1 - x0
    draw.rectangle(box, fill=(244, 198, 26), outline=(22, 22, 22), width=10)
    draw.rectangle((x0 + 18, y0 + 18, x1 - 18, y1 - 18), outline=(22, 22, 22), width=4)
    tsize = 68 if w >= 900 else 50
    ssize = 30 if w >= 900 else 22
    draw_centered(draw, (x0 + 28, y0 + 24, x1 - 28, y0 + int((y1 - y0) * 0.60)), town, get_font(tsize, True), (18, 18, 18))
    draw_centered(draw, (x0 + 28, y0 + int((y1 - y0) * 0.60), x1 - 28, y1 - 26), sub, get_font(ssize, True), (32, 32, 32))
    if route:
        bw = 112 if w >= 900 else 92
        rbox = (x1 - bw - 30, y0 + 30, x1 - 30, y0 + 86)
        draw.rectangle(rbox, fill=(244, 198, 26), outline=(20, 20, 20), width=4)
        draw_centered(draw, rbox, route, get_font(26, True), (18, 18, 18))


def draw_clock_black(draw, box):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r = min(x1 - x0, y1 - y0) // 2 - 12
    draw.rectangle(box, fill=(44, 48, 54))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(24, 26, 30), outline=(232, 232, 228), width=10)
    draw.ellipse((cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14), outline=(218, 186, 98), width=3)
    for k in range(12):
        ang = math.radians(k * 30.0 - 90.0)
        p0 = (cx + int(math.cos(ang) * (r - 40)), cy + int(math.sin(ang) * (r - 40)))
        p1 = (cx + int(math.cos(ang) * (r - 18)), cy + int(math.sin(ang) * (r - 18)))
        draw.line([p0, p1], fill=(242, 240, 232), width=8 if k % 3 == 0 else 4)
    # 10:10 crisp white hands (matches ref_lischeid_0.jpg!)
    for deg, frac, wid in [(-148.0, 0.54, 12), (-30.0, 0.76, 8)]:
        ang = math.radians(deg)
        draw.line([(cx, cy), (cx + int(math.cos(ang) * r * frac), cy + int(math.sin(ang) * r * frac))], fill=(246, 246, 240), width=wid)
    draw.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(224, 190, 96))


def draw_malkomes_inscription(draw, box):
    """Authentic 1734 white Baroque calligraphy inscription panel (ref_malkomes_hr1.jpg!)."""
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(246, 242, 234), outline=(128, 34, 30), width=6)
    lines = [
        ("Anno 1734", 26, True),
        ("Kommt alle!", 24, True),
        ("ruft der Glocke Ton", 20, False),
        ("Lobpreiset Gott", 22, True),
        ("auf seinem Thron!", 20, False),
        ("Renoviert 2012", 16, False),
    ]
    h = y1 - y0
    step = (h - 36) // len(lines)
    for i, (txt, sz, bld) in enumerate(lines):
        ly0 = y0 + 18 + i * step
        draw_centered(draw, (x0 + 16, ly0, x1 - 16, ly0 + step), txt, get_serif(sz, bld), (42, 34, 30))


def main():
    im = Image.new("RGB", (2048, 1024), (28, 28, 28))
    draw = ImageDraw.Draw(im)

    draw_plaque(draw, (4, 4, 1016, 240),
                "EV. KIRCHE ALLMUTHSHAUSEN",
                "HOMBERG (EFZE) * ROMANIK 12. JH. * ERW. 1781")
    draw_plaque(draw, (1040, 4, 1680, 240),
                "FACHWERKKAPELLE MALKOMES",
                "SCHENKLENGSFELD * ANNO 1734",
                bg=(98, 22, 20), border=(240, 212, 134))
    draw_clock_black(draw, (1704, 4, 2040, 340))

    draw_plaque(draw, (4, 264, 1016, 500),
                "KLOSTER BLANKENHEIM",
                "AUGUSTINERKLOSTER * GEGR. 1190 / 1229 * BEBRA",
                bg=(42, 28, 22), border=(226, 184, 88))
    draw_plaque(draw, (1040, 264, 1680, 500),
                "DORFKIRCHE LISCHEID",
                "GILSERBERG * SELIG * 1855",
                bg=(34, 30, 28), border=(222, 188, 104))
    draw_malkomes_inscription(draw, (1704, 364, 2040, 700))

    draw_yellow_sign(draw, (4, 524, 1016, 760),
                     "Allmuthshausen", "Stadt Homberg (Efze) * Knuell")
    draw_yellow_sign(draw, (1040, 524, 1680, 760),
                     "Malkomes", "Schenklengsfeld * Solztal", "L 3171")
    draw_yellow_sign(draw, (4, 784, 1016, 1016),
                     "Blankenheim", "Stadt Bebra * Kloster 1229", "K 74")
    draw_yellow_sign(draw, (1040, 784, 2040, 1016),
                     "Lischeid", "Gilserberg * Dorfkirche 1855", "B 3")

    out_p = os.path.join(TEX_DIR, "w107_sign_atlas.png")
    im.save(out_p, "PNG", optimize=True)
    print(f"[ATLAS] Saved {out_p} ({os.path.getsize(out_p)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
