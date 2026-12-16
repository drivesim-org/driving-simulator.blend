#!/usr/bin/env python3
"""
Generate crisp 2048x1024 baseline PNG signage & clock atlas (w81_sign_atlas.png)
plus Geismar precast Betonglaswand waffle-grid stained-glass panel (w81_geismar_waffle.png)
for Wave 81: Burgwald-Birkenbringhausen, Frankenberg-Geismar, Sontra-Ulfen, Soehrewald-Eiterhagen.
ZERO Cyrillic, strictly PNG.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave81_v300/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def get_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), text, font=font, fill=fill)


def draw_plaque(draw, box, bg, border, title, sub, fg_title, fg_sub):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=bg, outline=border, width=8)
    draw.rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], outline=border, width=3)
    h = y1 - y0
    f1 = get_font(38 if len(title) > 28 else (48 if (x1 - x0) > 800 else 36), bold=True)
    f2 = get_font(30 if (x1 - x0) > 800 else 23, bold=False)
    draw_centered(draw, (x0 + 20, y0 + 22, x1 - 20, y0 + int(h * 0.58)), title, f1, fg_title)
    draw_centered(draw, (x0 + 20, y0 + int(h * 0.56), x1 - 20, y1 - 22), sub, f2, fg_sub)


def draw_bundesstrasse(draw, box, badge, title, sub):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=(246, 204, 34), outline=(22, 22, 22), width=10)
    draw.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(22, 22, 22), width=4)
    bw = 210 if len(badge) <= 5 else 255
    draw.rectangle([x0 + 36, y0 + 42, x0 + 36 + bw, y0 + 132], fill=(246, 204, 34), outline=(20, 20, 20), width=7)
    draw_centered(draw, (x0 + 36, y0 + 42, x0 + 36 + bw, y0 + 132), badge, get_font(48, True), (18, 18, 18))
    draw_centered(draw, (x0 + 50 + bw, y0 + 36, x1 - 28, y0 + 138), title, get_font(50, True), (18, 18, 18))
    draw_centered(draw, (x0 + 28, y0 + 146, x1 - 28, y1 - 24), sub, get_font(32, True), (24, 24, 24))


def draw_clock(draw, box, bg, ring, hand, numerals_color):
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=bg)
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    r = min(x1 - x0, y1 - y0) * 0.44
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=ring, width=10)
    draw.ellipse([cx - r * 0.88, cy - r * 0.88, cx + r * 0.88, cy + r * 0.88], outline=ring, width=3)
    for k in range(12):
        ang = math.radians(k * 30 - 90)
        r0 = r * (0.72 if k % 3 == 0 else 0.78)
        r1 = r * 0.87
        w = 7 if k % 3 == 0 else 4
        draw.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                   cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)], fill=numerals_color, width=w)
    for deg, lr, w in [(-150, 0.54, 11), (-30, 0.74, 7)]:
        ang = math.radians(deg)
        draw.line([cx, cy, cx + r * lr * math.cos(ang), cy + r * lr * math.sin(ang)], fill=hand, width=w)
    draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=ring)


def build_geismar_waffle():
    # Crisp 512x512 precast concrete Betonglaswand waffle-grid stained-glass window wall (ref_geismar_c1.jpg!)
    S = 512
    img = Image.new("RGB", (S, S), (168, 165, 156))
    draw = ImageDraw.Draw(img)
    cols, rows = 8, 8
    cw, ch = S // cols, S // rows
    glass_palette = [
        (74, 96, 118), (88, 108, 126), (112, 124, 134),
        (96, 112, 108), (118, 114, 98), (78, 92, 112),
    ]
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            x1, y1 = x0 + cw, y0 + ch
            # Outer concrete rib shadow & recessed stained glass cell
            draw.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], fill=(92, 90, 84))
            gc = glass_palette[(r * 5 + c * 3) % len(glass_palette)]
            draw.rectangle([x0 + 13, y0 + 13, x1 - 11, y1 - 11], fill=gc, outline=(46, 52, 58), width=2)
            # Subtle inner highlight on concrete top/left bevel
            draw.line([x0, y0, x1, y0], fill=(196, 192, 184), width=3)
            draw.line([x0, y0, x0, y1], fill=(190, 186, 178), width=3)
    outp = os.path.join(OUT_DIR, "w81_geismar_waffle.png")
    img.save(outp, format="PNG", optimize=True)
    print(f"[W81-TEX] Saved {outp} ({os.path.getsize(outp)/1024:.1f} KB)")


def main():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (28, 32, 36))
    draw = ImageDraw.Draw(img)

    # Row 1: birken_kir, geismar_kir, clock_black
    draw_plaque(draw, (4, 4, 1016, 240), (54, 34, 30), (226, 192, 96),
                "EV.-LUTH. KIRCHE BIRKENBRINGHAUSEN", "WEHRTURM 1460 * BURGWALD", (252, 246, 232), (228, 200, 120))
    draw_plaque(draw, (1040, 4, 1680, 240), (68, 36, 30), (224, 190, 96),
                "MARTINSKIRCHE GEISMAR", "FRANKENBERG * EDER", (252, 246, 232), (226, 198, 118))
    draw_clock(draw, (1704, 4, 2040, 340), (20, 24, 28), (226, 192, 92), (236, 206, 108), (226, 192, 92))

    # Row 2: ulfen_kir, eiter_kir, clock_white
    draw_plaque(draw, (4, 264, 1016, 500), (244, 240, 230), (146, 40, 34),
                "ST.-JOHANNES-KIRCHE ULFEN", "SONTRA * ERSTNENNUNG 775", (42, 30, 24), (142, 38, 32))
    draw_plaque(draw, (1040, 264, 1680, 500), (40, 48, 42), (222, 188, 96),
                "EV. KIRCHE EITERHAGEN", "UMBAU 1745 * SOEHREWALD", (252, 248, 234), (226, 198, 118))
    draw_clock(draw, (1704, 364, 2040, 700), (242, 242, 236), (34, 38, 44), (24, 28, 34), (28, 32, 38))

    # Row 3: b252_birken, b253_geismar (compact)
    draw_bundesstrasse(draw, (4, 524, 1016, 760), "B 252", "Birkenbringhausen", "Frankenberg <-- Burgwald --> Marburg")
    draw_plaque(draw, (1040, 524, 1680, 760), (246, 204, 34), (22, 22, 22),
                "B 253 * GEISMAR", "FRANKENBERG - KELLERWALD", (18, 18, 18), (28, 28, 28))

    # Row 4: b27_ulfen, l3228_eiterhagen
    draw_bundesstrasse(draw, (4, 784, 1016, 1016), "B 27", "Sontra - Ulfen", "Eschwege <-- B 400 --> Bad Hersfeld")
    draw_plaque(draw, (1040, 784, 2040, 1016), (244, 242, 234), (36, 98, 52),
                "SOEHREWALD - EITERHAGEN", "L 3228 * NATURPARK SOEHRE * KASSEL", (28, 34, 28), (32, 92, 48))

    out_path = os.path.join(OUT_DIR, "w81_sign_atlas.png")
    img.save(out_path, format="PNG", optimize=True)
    print(f"[W81-TEX] Saved {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")
    build_geismar_waffle()


if __name__ == "__main__":
    main()
