#!/usr/bin/env python3
"""
Generate crisp baseline JPEG/PNG PBR textures and signage atlas for Wave 19:
  - w19_romanesque_sand.jpg (warm ochre-reddish Hessian Romanesque sandstone ashlar for Kloster Breitenau)
  - w19_basalt_castle.jpg   (dark-grey & lichen-weathered volcanic basalt masonry for Obernburg & St. Margarethen)
  - w19_sign_atlas.png      (2048x1024 signage atlas: Kloster Breitenau 1113, DB Bahnhof Guxhagen RT5,
                             Rathaus Fuldabrueck, Ev. Kirche Doernhagen, Obernburg 1121, Rathaus Gudensberg,
                             gold church clock dial)
Strictly baseline JPEG (0 SOF2) & PNG, 0 WebP, ZERO Cyrillic!
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300/textures"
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


def gen_romanesque_sand():
    rng = random.Random(1901)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (168, 134, 98))
    d = ImageDraw.Draw(img)
    rows = 14
    rh = H // rows
    for r in range(rows):
        y0, y1 = r * rh, (r + 1) * rh
        off = (r % 2) * 38 + rng.randint(-5, 5)
        x = -off
        while x < W:
            bw = rng.randint(58, 94)
            rc = rng.randint(152, 188)
            gc = int(rc * rng.uniform(0.76, 0.84))
            bc = int(rc * rng.uniform(0.54, 0.64))
            d.rectangle([x + 2, y0 + 2, x + bw - 2, y1 - 2], fill=(rc, gc, bc))
            xlo, xhi = max(0, x + 3), min(W - 1, x + bw - 3)
            if xlo < xhi:
                for _ in range(12):
                    px = rng.randint(xlo, xhi)
                    py = rng.randint(y0 + 3, min(H - 1, y1 - 3))
                    dv = rng.randint(-14, 14)
                    d.point((px, py), fill=(max(0, min(255, rc + dv)), max(0, min(255, gc + dv)), max(0, min(255, bc + dv))))
            x += bw
    p = os.path.join(TEX_DIR, "w19_romanesque_sand.jpg")
    img.save(p, "JPEG", quality=86, progressive=False, optimize=True)
    return p


def gen_basalt_castle():
    rng = random.Random(1902)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (108, 106, 100))
    d = ImageDraw.Draw(img)
    rows = 16
    rh = H // rows
    for r in range(rows):
        y0, y1 = r * rh, (r + 1) * rh
        off = (r % 2) * 30 + rng.randint(-8, 8)
        x = -off
        while x < W:
            bw = rng.randint(36, 74)
            base = rng.randint(86, 134)
            warm = rng.randint(-4, 14)
            moss = rng.randint(0, 10) if rng.random() < 0.35 else 0
            col = (base + warm, base + warm // 2 + moss, base - 4)
            d.rectangle([x + 2, y0 + 2, x + bw - 2, y1 - 2], fill=col)
            x += bw
    p = os.path.join(TEX_DIR, "w19_basalt_castle.jpg")
    img.save(p, "JPEG", quality=86, progressive=False, optimize=True)
    return p


def draw_centered(d, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((x0 + (x1 - x0 - tw) / 2 - bb[0], y0 + (y1 - y0 - th) / 2 - bb[1]), text, font=font, fill=fill)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (30, 34, 40))
    d = ImageDraw.Draw(img)

    # 1. breitenau_plaque (4, 4, 1016, 236)
    d.rectangle([4, 4, 1016, 236], fill=(244, 236, 220), outline=(112, 48, 30), width=10)
    draw_centered(d, (20, 18, 1000, 132), "KLOSTER BREITENAU", load_font(74), (92, 34, 22))
    draw_centered(d, (20, 136, 1000, 218), "BENEDIKTINERABTEI  *  ANNO 1113  *  GUXHAGEN", load_font(32), (56, 48, 42))

    # 2. db_guxhagen (1040, 4, 1680, 236) -- Crisp German DB blue/white station platform sign!
    d.rectangle([1040, 4, 1680, 236], fill=(16, 48, 114), outline=(245, 248, 252), width=10)
    draw_centered(d, (1056, 22, 1664, 146), "Guxhagen", load_font(84), (255, 255, 255))
    draw_centered(d, (1056, 150, 1664, 218), "DB Regio  *  RT5 Kassel <-> Melsungen", load_font(28), (244, 206, 44))

    # 3. gold_clock (1704, 4, 2040, 340)
    cx, cy, R = 1872, 172, 154
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(38, 42, 48), outline=(234, 196, 62), width=10)
    for hr in range(12):
        ang = math.radians(hr * 30.0 - 90.0)
        p0 = (cx + int(math.cos(ang) * (R - 30)), cy + int(math.sin(ang) * (R - 30)))
        p1 = (cx + int(math.cos(ang) * (R - 12)), cy + int(math.sin(ang) * (R - 12)))
        d.line([p0, p1], fill=(242, 212, 82), width=8 if hr % 3 == 0 else 5)
    d.line([cx, cy, cx + 60, cy - 80], fill=(248, 220, 105), width=10)
    d.line([cx, cy, cx - 56, cy - 34], fill=(248, 220, 105), width=12)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(248, 220, 105))

    # 4. rathaus_fuldabrueck (4, 260, 1016, 492)
    d.rectangle([4, 260, 1016, 492], fill=(24, 62, 118), outline=(240, 200, 42), width=10)
    draw_centered(d, (20, 276, 1000, 392), "RATHAUS FULDABRUECK", load_font(66), (255, 255, 255))
    draw_centered(d, (20, 396, 1000, 474), "GEMEINDEVERWALTUNG  *  DOERNHAGEN", load_font(34), (242, 206, 56))

    # 5. kirche_doernhagen (1040, 260, 1680, 492)
    d.rectangle([1040, 260, 1680, 492], fill=(244, 238, 224), outline=(72, 46, 26), width=10)
    draw_centered(d, (1056, 280, 1664, 386), "EV. KIRCHE DOERNHAGEN", load_font(42), (48, 30, 18))
    draw_centered(d, (1056, 392, 1664, 472), "FULDABRUECK  *  18. JH.", load_font(32), (138, 42, 26))

    # 6. rathaus_gudensberg (4, 520, 1016, 760)
    d.rectangle([4, 520, 1016, 760], fill=(148, 34, 28), outline=(246, 228, 178), width=10)
    draw_centered(d, (20, 536, 1000, 654), "RATHAUS GUDENSBERG", load_font(68), (252, 246, 230))
    draw_centered(d, (20, 660, 1000, 742), "CHATTENSTADT  *  ALTER MARKT", load_font(36), (246, 212, 78))

    # 7. obernburg_plaque (1040, 520, 2040, 760)
    d.rectangle([1040, 520, 2040, 760], fill=(238, 234, 222), outline=(58, 56, 52), width=10)
    draw_centered(d, (1056, 538, 2024, 654), "BURGRUINE OBERNBURG", load_font(64), (42, 38, 34))
    draw_centered(d, (1056, 660, 2024, 742), "SCHLOSSBERG 306 m  *  ANNO 1121", load_font(36), (124, 44, 28))

    # 8. margarethen_plaque (4, 784, 1016, 1016)
    d.rectangle([4, 784, 1016, 1016], fill=(242, 236, 222), outline=(66, 58, 48), width=10)
    draw_centered(d, (20, 800, 1000, 910), "STADTKIRCHE ST. MARGARETHEN", load_font(50), (44, 34, 24))
    draw_centered(d, (20, 916, 1000, 998), "GUDENSBERG  *  GOTISCHE HALLENKIRCHE", load_font(32), (126, 44, 28))

    # 9. bus_nvv (1040, 784, 2040, 1016) -- NVV North Hesse yellow/blue regional bus stop sign
    d.rectangle([1040, 784, 2040, 1016], fill=(16, 62, 134), outline=(244, 204, 28), width=10)
    d.ellipse([1066, 816, 1170, 920], fill=(244, 204, 28), outline=(14, 112, 48), width=8)
    draw_centered(d, (1066, 816, 1170, 920), "H", load_font(70), (14, 112, 48))
    draw_centered(d, (1186, 812, 2020, 916), "NVV Regionalbus", load_font(62), (255, 255, 255))
    draw_centered(d, (1186, 924, 2020, 998), "Kassel  *  Baunatal  *  Gudensberg  *  Guxhagen", load_font(30), (244, 204, 28))

    p = os.path.join(TEX_DIR, "w19_sign_atlas.png")
    img.save(p, "PNG", optimize=True)
    return p


if __name__ == "__main__":
    files = [gen_romanesque_sand(), gen_basalt_castle(), gen_sign_atlas()]
    tot = sum(os.path.getsize(f) for f in files)
    for f in files:
        print(f"  [TEX-W19] {os.path.basename(f):26s} ({os.path.getsize(f)/1024:.1f} KB)")
    print(f"Total Wave 19 new textures: {tot/1024:.1f} KB")
