#!/usr/bin/env python3
"""
Generate crisp 2048x1024 baseline PNG signage & clock atlas (w70_sign_atlas.png)
for Wave 70: Nieste (St. Anna & Rathaus), Witzenhausen-Hundelshausen (Ev. Kirche & B 451),
Willingshausen-Wasenberg (1862 Schwaelmer Dom), and Gudensberg-Obervorschuetz (1400 Wehrkirche).
ZERO Cyrillic, strictly PNG.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave70_v300/textures"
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
    f1 = get_font(54 if (x1 - x0) > 800 else 38, bold=True)
    f2 = get_font(34 if (x1 - x0) > 800 else 25, bold=False)
    draw_centered(draw, (x0 + 20, y0 + 22, x1 - 20, y0 + int(h * 0.58)), title, f1, fg_title)
    draw_centered(draw, (x0 + 20, y0 + int(h * 0.56), x1 - 20, y1 - 22), sub, f2, fg_sub)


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
    # 10:10 classic hands
    for deg, lr, w in [(-150, 0.54, 11), (-30, 0.74, 7)]:
        ang = math.radians(deg)
        draw.line([cx, cy, cx + r * lr * math.cos(ang), cy + r * lr * math.sin(ang)], fill=hand, width=w)
    draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=ring)


def main():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (28, 32, 36))
    draw = ImageDraw.Draw(img)

    # Row 1: nieste_anna (4..1016, 4..240), nieste_rathaus (1040..1680, 4..240), clock_black (1704..2040, 4..340)
    draw_plaque(draw, (4, 4, 1016, 240), (34, 48, 42), (218, 186, 98),
                "EV. KIRCHE ST. ANNA", "NIESTE * KAUFUNGER WALD * 1841", (250, 246, 232), (224, 198, 118))
    draw_plaque(draw, (1040, 4, 1680, 240), (242, 244, 248), (34, 76, 146),
                "RATHAUS NIESTE", "GEMEINDEVERWALTUNG", (22, 54, 116), (52, 74, 106))
    draw_clock(draw, (1704, 4, 2040, 340), (22, 26, 30), (226, 192, 92), (236, 206, 108), (226, 192, 92))

    # Row 2: b451_hundels (4..1016, 264..500), hundels_kirche (1040..1680, 264..500), clock_stone (1704..2040, 364..700)
    x0, y0, x1, y1 = 4, 264, 1016, 500
    draw.rectangle([x0, y0, x1, y1], fill=(246, 204, 34), outline=(22, 22, 22), width=10)
    draw.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(22, 22, 22), width=4)
    # Yellow Bundesstrasse badge B 451
    draw.rectangle([x0 + 38, y0 + 44, x0 + 224, y0 + 132], fill=(246, 204, 34), outline=(20, 20, 20), width=7)
    draw_centered(draw, (x0 + 38, y0 + 44, x0 + 224, y0 + 132), "B 451", get_font(50, True), (18, 18, 18))
    draw_centered(draw, (x0 + 240, y0 + 36, x1 - 30, y0 + 140), "Hundelshausen", get_font(62, True), (18, 18, 18))
    draw_centered(draw, (x0 + 30, y0 + 148, x1 - 30, y1 - 24), "Witzenhausen <-- Gelstertal --> Hess. Lichtenau", get_font(34, True), (24, 24, 24))

    draw_plaque(draw, (1040, 264, 1680, 500), (54, 36, 32), (218, 182, 96),
                "EV. KIRCHE", "HUNDELSHAUSEN * 1866", (252, 246, 232), (224, 196, 120))
    draw_clock(draw, (1704, 364, 2040, 700), (38, 34, 32), (214, 180, 88), (228, 198, 104), (214, 180, 88))

    # Row 3: wasenberg_dom (4..1016, 524..760), obervor_wehr (1040..1680, 524..760)
    draw_plaque(draw, (4, 524, 1016, 760), (74, 28, 28), (228, 192, 98),
                "SCHWAELMER DOM * 1862", "EV. KIRCHE WASENBERG * G. G. UNGEWITTER", (254, 248, 234), (232, 202, 120))
    draw_plaque(draw, (1040, 524, 1680, 760), (36, 42, 48), (214, 182, 96),
                "WEHRKIRCHE 1400", "OBERVORSCHUETZ * GUDENSBERG", (250, 246, 236), (222, 196, 118))

    # Row 4: schwalm_sign (4..1016, 784..1016)
    draw_plaque(draw, (4, 784, 1016, 1016), (244, 242, 234), (168, 34, 38),
                "WILLINGSHAUSEN - WASENBERG", "ROTKAEPPCHENLAND * HISTORISCHE SCHWALM", (34, 32, 30), (156, 30, 34))

    out_path = os.path.join(OUT_DIR, "w70_sign_atlas.png")
    img.save(out_path, format="PNG", optimize=True)
    print(f"[W70-TEX] Saved {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
