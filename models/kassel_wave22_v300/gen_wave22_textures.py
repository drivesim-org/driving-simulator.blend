#!/usr/bin/env python3
"""
Generate crisp baseline JPEG/PNG PBR textures and signage atlas for Wave 22:
  - w22_buntsandstein.jpg (warm reddish-brown North Hessian Buntsandstein wall for Nikolaikirche Helsa)
  - w22_sign_atlas.png    (2048x1024 signage atlas: KVG Tram 3 Mattenberg, REWE/Apotheke/Baeckerei,
                           RT4 Kassel-Jungfernkopf, KVG Tram 4 Helsa, yellow B 7 Kaufungen/Eisenach,
                           Rathaus Helsa, Nikolaikirche blue/gold clock, Philippinenhof bus)
Strictly baseline JPEG (0 SOF2) & PNG, 0 WebP, ZERO Cyrillic!
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def load_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_buntsandstein():
    rng = random.Random(2201)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (142, 78, 62))
    d = ImageDraw.Draw(img)
    rows = 14
    rh = H // rows
    for r in range(rows):
        y0, y1 = r * rh, (r + 1) * rh
        off = (r % 2) * 42 + rng.randint(-6, 6)
        x = -off
        while x < W:
            bw = rng.randint(58, 96)
            rc = rng.randint(122, 162)
            gc = int(rc * rng.uniform(0.48, 0.58))
            bc = int(rc * rng.uniform(0.38, 0.48))
            d.rectangle([x + 2, y0 + 2, x + bw - 2, y1 - 2], fill=(rc, gc, bc))
            x += bw
    p = os.path.join(TEX_DIR, "w22_buntsandstein.jpg")
    img.save(p, "JPEG", quality=86, progressive=False, optimize=True)
    return p


def draw_centered(d, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((x0 + (x1 - x0 - tw) / 2 - bb[0], y0 + (y1 - y0 - th) / 2 - bb[1]), text, font=font, fill=fill)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (28, 32, 38))
    d = ImageDraw.Draw(img)

    # 1. kvg_mattenberg (4, 4, 676, 252) -- KVG Tram 3 Southern Terminus Mattenberg DFI!
    d.rectangle([4, 4, 676, 252], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.ellipse([24, 30, 120, 126], fill=(245, 204, 28), outline=(14, 110, 48), width=8)
    draw_centered(d, (24, 30, 120, 126), "H", load_font(64), (14, 110, 48))
    draw_centered(d, (132, 28, 660, 132), "Mattenberg", load_font(64), (255, 255, 255))
    d.rectangle([20, 152, 660, 234], fill=(20, 24, 30))
    draw_centered(d, (28, 158, 652, 228), "Tram 3  ->  Druseltal    2 min", load_font(33), (252, 188, 34))

    # 2. rewe_mattenberg (700, 4, 1680, 252) -- REWE * APOTHEKE * BAECKEREI shopping fascia
    d.rectangle([700, 4, 1680, 252], fill=(196, 22, 28), outline=(250, 248, 244), width=10)
    draw_centered(d, (716, 22, 1664, 146), "REWE   *   APOTHEKE", load_font(72), (255, 255, 255))
    draw_centered(d, (716, 150, 1664, 232), "BAECKEREI   *   EINKAUFSZENTRUM MATTENBERG", load_font(32), (250, 224, 82))

    # 3. nikolai_clock (1704, 4, 2040, 340) -- Authentic Helsa Nikolaikirche deep-blue/gold square clock (ref_nikolaikirche_helsa.jpg!)
    d.rectangle([1704, 4, 2040, 340], fill=(20, 42, 86), outline=(238, 198, 56), width=12)
    cx, cy, R = 1872, 172, 142
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(238, 198, 56), width=6)
    for hr in range(12):
        ang = math.radians(hr * 30.0 - 90.0)
        p0 = (cx + int(math.cos(ang) * (R - 28)), cy + int(math.sin(ang) * (R - 28)))
        p1 = (cx + int(math.cos(ang) * (R - 8)), cy + int(math.sin(ang) * (R - 8)))
        d.line([p0, p1], fill=(246, 214, 78), width=8 if hr % 3 == 0 else 5)
    d.line([cx, cy, cx + 56, cy - 76], fill=(250, 222, 92), width=10)
    d.line([cx, cy, cx - 50, cy - 32], fill=(250, 222, 92), width=12)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(250, 222, 92))

    # 4. rt4_jungfernkopf (4, 276, 1016, 520) -- RegioTram RT4 Kassel-Jungfernkopf blue/white DB station sign!
    d.rectangle([4, 276, 1016, 520], fill=(16, 50, 118), outline=(246, 248, 252), width=10)
    draw_centered(d, (20, 294, 1000, 412), "Kassel-Jungfernkopf", load_font(74), (255, 255, 255))
    d.rectangle([24, 426, 996, 502], fill=(22, 26, 32))
    draw_centered(d, (32, 430, 988, 498), "RT4  Wolfhagen  <->  Kassel Hbf   *   Gleis 1 / 2", load_font(33), (252, 192, 36))

    # 5. tram4_helsa (1040, 276, 1680, 520) -- KVG Tram 4 Helsa Bahnhof DFI!
    d.rectangle([1040, 276, 1680, 520], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.rectangle([1062, 302, 1142, 388], fill=(212, 32, 36))
    draw_centered(d, (1062, 302, 1142, 388), "4", load_font(64), (255, 255, 255))
    draw_centered(d, (1154, 298, 1664, 394), "Helsa Bahnhof", load_font(56), (255, 255, 255))
    d.rectangle([1056, 416, 1664, 500], fill=(20, 24, 30))
    draw_centered(d, (1064, 422, 1656, 494), "Hess. Lichtenau  <->  Kassel", load_font(33), (252, 188, 34))

    # 6. b7_helsa_sign (4, 544, 1016, 1016) -- Authentic Yellow German B 7 Highway Directional Board!
    d.rectangle([4, 544, 1016, 1016], fill=(246, 204, 26), outline=(20, 20, 20), width=14)
    d.rectangle([38, 578, 148, 658], fill=(246, 204, 26), outline=(20, 20, 20), width=8)
    draw_centered(d, (38, 578, 148, 658), "7", load_font(54), (16, 16, 16))
    draw_centered(d, (170, 576, 986, 668), "<-  Kaufungen   *   Kassel", load_font(52), (16, 16, 16))
    d.line([30, 772, 990, 772], fill=(20, 20, 20), width=8)
    draw_centered(d, (40, 804, 986, 900), "Hess. Lichtenau  ->  Eisenach", load_font(50), (16, 16, 16))
    draw_centered(d, (40, 906, 986, 986), "LOSSETAL  *  HELSA  (B 7)", load_font(38), (28, 28, 28))

    # 7. rathaus_helsa (1040, 544, 2040, 768) -- Historic Rathaus Helsa fascia
    d.rectangle([1040, 544, 2040, 768], fill=(138, 34, 26), outline=(246, 232, 184), width=10)
    draw_centered(d, (1056, 560, 2024, 672), "RATHAUS HELSA", load_font(74), (252, 246, 232))
    draw_centered(d, (1056, 676, 2024, 752), "BERLINER STRASSE  *  LOSSETAL", load_font(36), (246, 212, 74))

    # 8. philippinenhof_bus (1040, 792, 2040, 1016) -- KVG Alt Philippinenhof / Warteberg
    d.rectangle([1040, 792, 2040, 1016], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.ellipse([1066, 824, 1166, 924], fill=(245, 204, 28), outline=(14, 110, 48), width=8)
    draw_centered(d, (1066, 824, 1166, 924), "H", load_font(68), (14, 110, 48))
    draw_centered(d, (1182, 820, 2020, 924), "Alt Philippinenhof", load_font(64), (255, 255, 255))
    draw_centered(d, (1182, 928, 2020, 998), "KVG Bus 12 / 28  *  Warteberg  *  Philippuskirche", load_font(30), (245, 204, 28))

    p = os.path.join(TEX_DIR, "w22_sign_atlas.png")
    img.save(p, "PNG", optimize=True)
    return p


if __name__ == "__main__":
    files = [gen_buntsandstein(), gen_sign_atlas()]
    tot = sum(os.path.getsize(f) for f in files)
    for f in files:
        print(f"  [TEX-W22] {os.path.basename(f):24s} ({os.path.getsize(f)/1024:.1f} KB)")
    print(f"Total Wave 22 new textures: {tot/1024:.1f} KB")
