#!/usr/bin/env python3
"""
Generate crisp baseline JPEG/PNG PBR textures and signage atlas for Wave 15:
  - w15_quay_stone.jpg   (dressed dark Fulda river quay ashlar stone)
  - w15_ochre_church.jpg (warm Hessian Baroque St.-Johannis-Kirche ochre plaster)
  - w15_sign_atlas.png   (2048x1024 crisp signage atlas: HAFEN KASSEL, MS FULDA,
                          KVG Weserstr/Druseltal/Emmauskirche/Wolfsanger,
                          BAECKEREI/APOTHEKE, Fulda-Radweg R1, gold skeleton clock)
Strictly baseline JPEG (progressive=False, 0 SOF2) & PNG, 0 WebP, ZERO Cyrillic!
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300/textures"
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


def gen_quay_stone():
    rng = random.Random(1501)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (118, 114, 106))
    d = ImageDraw.Draw(img)
    rows = 12
    rh = H // rows
    for r in range(rows):
        y0, y1 = r * rh, (r + 1) * rh
        off = (r % 2) * 44 + rng.randint(-6, 6)
        x = -off
        while x < W:
            bw = rng.randint(68, 106)
            base = rng.randint(102, 138)
            warm = rng.randint(-6, 10)
            col = (base + warm, base + warm // 2, base - 4)
            d.rectangle([x + 2, y0 + 2, x + bw - 2, y1 - 2], fill=col)
            # Subtle water-stain horizontal moss darkening near mortar
            d.line([x + 2, y1 - 2, x + bw - 2, y1 - 2], fill=(72, 74, 66), width=2)
            for _ in range(14):
                px = rng.randint(max(0, x + 3), min(W - 1, x + bw - 3))
                py = rng.randint(y0 + 3, min(H - 1, y1 - 3))
                dv = rng.randint(-14, 14)
                d.point((px, py), fill=(max(0, min(255, col[0] + dv)), max(0, min(255, col[1] + dv)), max(0, min(255, col[2] + dv))))
            x += bw
    p = os.path.join(TEX_DIR, "w15_quay_stone.jpg")
    img.save(p, "JPEG", quality=86, progressive=False, optimize=True)
    return p


def gen_ochre_church():
    rng = random.Random(1502)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (222, 190, 128))
    d = ImageDraw.Draw(img)
    for _ in range(9000):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        dv = rng.randint(-12, 12)
        d.point((x, y), fill=(max(0, min(255, 222 + dv)), max(0, min(255, 190 + dv)), max(0, min(255, 128 + dv))))
    p = os.path.join(TEX_DIR, "w15_ochre_church.jpg")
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

    # 1. hafen_banner (4, 4, 1340, 236) -- Deep navy maritime banner "H A F E N   K A S S E L"
    d.rectangle([4, 4, 1340, 236], fill=(18, 52, 102), outline=(240, 196, 30), width=10)
    draw_centered(d, (20, 16, 1324, 152), "H A F E N   K A S S E L", load_font(90), (250, 250, 245))
    draw_centered(d, (20, 150, 1324, 224), "FULDA-BINNENHAFEN  *  UMSCHLAG & SPEICHER", load_font(34), (242, 204, 46))

    # 2. gold_clock (1368, 4, 1708, 344) -- Classic pale-slate/cream tower clock face with golden numerals & hands
    cx, cy, R = 1538, 174, 156
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(42, 46, 52), outline=(232, 194, 62), width=10)
    for hr in range(12):
        ang = math.radians(hr * 30.0 - 90.0)
        p0 = (cx + int(math.cos(ang) * (R - 32)), cy + int(math.sin(ang) * (R - 32)))
        p1 = (cx + int(math.cos(ang) * (R - 12)), cy + int(math.sin(ang) * (R - 12)))
        d.line([p0, p1], fill=(242, 210, 82), width=8 if hr % 3 == 0 else 5)
    d.line([cx, cy, cx + 62, cy - 82], fill=(248, 220, 105), width=10)
    d.line([cx, cy, cx - 58, cy - 36], fill=(248, 220, 105), width=12)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(248, 220, 105))

    # 3. barge_name (1732, 4, 2040, 236) -- Maritime ship hull nameplate "MS FULDA * KASSEL"
    d.rectangle([1732, 4, 2040, 236], fill=(24, 28, 34), outline=(235, 235, 235), width=6)
    draw_centered(d, (1740, 28, 2032, 128), "MS FULDA", load_font(42), (248, 248, 245))
    draw_centered(d, (1740, 128, 2032, 212), "KASSEL", load_font(38), (244, 198, 34))

    # 4. wolfsanger_plaque (4, 260, 976, 480) -- Historic church & village sign
    d.rectangle([4, 260, 976, 480], fill=(244, 238, 224), outline=(72, 46, 26), width=10)
    draw_centered(d, (20, 276, 960, 382), "ST.-JOHANNIS-KIRCHE", load_font(66), (48, 30, 18))
    draw_centered(d, (20, 386, 960, 464), "KASSEL-WOLFSANGER  *  ANNO 1742", load_font(36), (138, 42, 26))

    # 5. fulda_radweg (1000, 260, 1344, 480) -- Green/white German Fulda-Radweg R1 cycling sign
    d.rectangle([1000, 260, 1344, 480], fill=(248, 250, 248), outline=(24, 128, 56), width=10)
    d.rectangle([1012, 272, 1332, 346], fill=(24, 128, 56))
    draw_centered(d, (1016, 274, 1328, 344), "FULDA-RADWEG R1", load_font(25), (255, 255, 255))
    draw_centered(d, (1016, 356, 1328, 412), "Wolfsanger  0.4 km", load_font(24), (22, 60, 32))
    draw_centered(d, (1016, 412, 1328, 466), "Hafen Kassel  2.5 km", load_font(22), (22, 60, 32))

    # 6. druseltal_shops (1368, 368, 2040, 588) -- Warm neighborhood shops fascia
    d.rectangle([1368, 368, 2040, 588], fill=(162, 36, 32), outline=(246, 238, 218), width=8)
    draw_centered(d, (1380, 384, 2028, 496), "BAECKEREI  *  APOTHEKE", load_font(40), (252, 246, 230))
    draw_centered(d, (1380, 498, 2028, 574), "DRUSELTAL  *  BRASSELSBERG", load_font(34), (248, 214, 72))

    # 7. kvg_druseltal (4, 512, 676, 760) -- Authentic KVG Tram 3 Terminus Druseltal sign!
    d.rectangle([4, 512, 676, 760], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.ellipse([26, 540, 126, 640], fill=(245, 204, 28), outline=(14, 110, 48), width=8)
    draw_centered(d, (26, 540, 126, 640), "H", load_font(68), (14, 110, 48))
    draw_centered(d, (140, 536, 660, 644), "Druseltal", load_font(68), (255, 255, 255))
    d.rectangle([20, 660, 660, 742], fill=(22, 26, 32))
    draw_centered(d, (28, 666, 652, 738), "Tram 3  ->  Mattenberg   3 min", load_font(34), (252, 188, 34))

    # 8. kvg_weser (700, 512, 1344, 760) -- KVG Tram 3/6/7 Weserstrasse / Katzensprung
    d.rectangle([700, 512, 1344, 760], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.ellipse([722, 540, 822, 640], fill=(245, 204, 28), outline=(14, 110, 48), width=8)
    draw_centered(d, (722, 540, 822, 640), "H", load_font(68), (14, 110, 48))
    draw_centered(d, (832, 536, 1330, 644), "Weserstrasse", load_font(56), (255, 255, 255))
    d.rectangle([716, 660, 1328, 742], fill=(22, 26, 32))
    draw_centered(d, (724, 666, 1320, 738), "Tram 3 / 6 / 7  *  Hafen Kassel", load_font(32), (252, 188, 34))

    # 9. kvg_wolfsanger (4, 784, 676, 1016) -- KVG Bus/Tram 7 Kirche Wolfsanger
    d.rectangle([4, 784, 676, 1016], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.ellipse([26, 808, 122, 904], fill=(245, 204, 28), outline=(14, 110, 48), width=8)
    draw_centered(d, (26, 808, 122, 904), "H", load_font(64), (14, 110, 48))
    draw_centered(d, (132, 804, 660, 910), "Kirche Wolfsanger", load_font(48), (255, 255, 255))
    draw_centered(d, (20, 922, 660, 998), "KVG Bus 12 / 28  *  Fuldatalstrasse", load_font(30), (245, 204, 28))

    # 10. kvg_emmauskirche (700, 784, 1344, 1016) -- KVG Bus Emmauskirche Brasselsberg
    d.rectangle([700, 784, 1344, 1016], fill=(12, 64, 138), outline=(245, 204, 28), width=10)
    d.ellipse([722, 808, 818, 904], fill=(245, 204, 28), outline=(14, 110, 48), width=8)
    draw_centered(d, (722, 808, 818, 904), "H", load_font(64), (14, 110, 48))
    draw_centered(d, (828, 804, 1330, 910), "Emmauskirche", load_font(54), (255, 255, 255))
    draw_centered(d, (716, 922, 1328, 998), "Ev. Gemeinde Kassel-Brasselsberg", load_font(30), (245, 204, 28))

    # 11. hafen_crane_id (1368, 620, 2040, 1016) -- Yellow/blue crane & port safety panel
    d.rectangle([1368, 620, 2040, 1016], fill=(238, 190, 24), outline=(16, 56, 118), width=14)
    draw_centered(d, (1390, 660, 2018, 820), "KASSEL PORT", load_font(76), (16, 56, 118))
    draw_centered(d, (1390, 828, 2018, 960), "KRAN 1  *  TRAGKRAFT 16 t", load_font(35), (24, 26, 30))

    p = os.path.join(TEX_DIR, "w15_sign_atlas.png")
    img.save(p, "PNG", optimize=True)
    return p


if __name__ == "__main__":
    files = [gen_quay_stone(), gen_ochre_church(), gen_sign_atlas()]
    tot = sum(os.path.getsize(f) for f in files)
    for f in files:
        print(f"  [TEX-W15] {os.path.basename(f):24s} ({os.path.getsize(f)/1024:.1f} KB)")
    print(f"Total Wave 15 new textures: {tot/1024:.1f} KB")
