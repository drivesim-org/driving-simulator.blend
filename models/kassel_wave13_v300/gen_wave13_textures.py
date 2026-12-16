#!/usr/bin/env python3
"""
Generate compact, crisp, strictly baseline JPEG (SOF0) and PNG PBR textures
and a 2048x1024 signage atlas for Wave 13:
  Baunatal-Kirchbauna + Kassel-Rothenditmold (Henschel-Werk) + Kassel-Nord (Hollaendische Str. B7 / Tram 1).
Zero Cyrillic, zero progressive JPEG, zero WebP.
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def save_jpg(img, name, quality=86):
    p = os.path.join(OUT_DIR, name)
    img.convert("RGB").save(p, "JPEG", quality=quality, progressive=False, optimize=True)
    return os.path.getsize(p)


def save_png(img, name):
    p = os.path.join(OUT_DIR, name)
    img.save(p, "PNG", optimize=True)
    return os.path.getsize(p)


def load_font(size, bold=True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for fp in cands:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) // 2 - bb[0]
    ty = y0 + (y1 - y0 - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=font, fill=fill)


def gen_quarry_stone(name, seed=41):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (118, 112, 102))  # lime mortar
    dr = ImageDraw.Draw(img)
    rows = 16
    rh = H / rows
    for r in range(rows):
        y0, y1 = int(r * rh) + 2, int((r + 1) * rh) - 2
        x = rng.randint(-28, 0)
        while x < W:
            bw = rng.randint(42, 86)
            x0, x1 = max(0, x + 2), min(W - 1, x + bw - 2)
            if x1 > x0 + 4:
                base = rng.choice([(136, 126, 110), (148, 134, 114), (116, 108, 98), (156, 138, 116), (124, 106, 92)])
                d = rng.randint(-12, 12)
                col = tuple(max(0, min(255, base[i] + d)) for i in range(3))
                dr.rectangle([x0, y0, x1, y1], fill=col)
            x += bw
    return save_jpg(img, name)


def gen_silver_slate(name, seed=42):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (144, 152, 160))
    dr = ImageDraw.Draw(img)
    step = 24
    for j in range(-1, H // step + 2):
        for i in range(-1, W // step + 2):
            cx = i * step + (step // 2 if j % 2 else 0)
            cy = j * step
            d = rng.randint(-12, 12)
            c = (158 + d, 166 + d, 174 + d)
            pts = [(cx, cy - step // 2), (cx + step // 2, cy), (cx, cy + step // 2), (cx - step // 2, cy)]
            dr.polygon(pts, fill=c, outline=(98, 104, 112))
    return save_jpg(img, name)


def gen_henschel_brick(name, seed=43):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (158, 148, 136))
    dr = ImageDraw.Draw(img)
    rows, cols = 28, 12
    rh, cw = H / rows, W / cols
    for r in range(rows):
        y0, y1 = int(r * rh) + 2, int((r + 1) * rh) - 1
        xoff = int((r % 2) * cw * 0.5)
        for c in range(-1, cols + 1):
            x0, x1 = max(0, int(c * cw + xoff) + 2), min(W - 1, int((c + 1) * cw + xoff) - 1)
            if x1 <= x0 + 2:
                continue
            d = rng.randint(-20, 18)
            col = (max(0, min(255, 138 + d)), max(0, min(255, 78 + d // 2)), max(0, min(255, 58 + d // 3)))
            dr.rectangle([x0, y0, x1, y1], fill=col)
    return save_jpg(img, name)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (34, 36, 40))
    dr = ImageDraw.Draw(img)

    # 1. henschel_banner: [0..1360, 0..240]
    dr.rectangle([4, 4, 1356, 236], fill=(38, 42, 48), outline=(196, 176, 144), width=10)
    dr.rectangle([18, 18, 1342, 222], outline=(168, 66, 48), width=4)
    draw_centered(dr, (28, 22, 1332, 152), "H E N S C H E L   K A S S E L", load_font(78, True), (246, 240, 226))
    draw_centered(dr, (28, 152, 1332, 214), "LOKOMOTIV- & MASCHINENBAU  -  WERK ROTHENDITMOLD", load_font(34, True), (218, 196, 148))

    # 2. church_clock: [1380..1720, 0..340]
    cx, cy, rad = 1550, 170, 156
    dr.rectangle([1380, 0, 1720, 340], fill=(120, 128, 136))
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(28, 32, 38), outline=(232, 232, 236), width=10)
    for k in range(12):
        a = math.radians(k * 30 - 90)
        x0, y0 = cx + int((rad - 34) * math.cos(a)), cy + int((rad - 34) * math.sin(a))
        x1, y1 = cx + int((rad - 12) * math.cos(a)), cy + int((rad - 12) * math.sin(a))
        dr.line([(x0, y0), (x1, y1)], fill=(238, 206, 98), width=7 if k % 3 == 0 else 4)
    dr.line([(cx, cy), (cx + 72, cy - 60)], fill=(242, 212, 102), width=10)
    dr.line([(cx, cy), (cx - 32, cy - 102)], fill=(242, 212, 102), width=7)

    # 3. kirchbauna_plaque: [0..980, 256..460] (cleanly left of b7_vellmar_sign @ x=1000!)
    dr.rectangle([4, 260, 976, 456], fill=(238, 232, 218), outline=(92, 68, 48), width=10)
    draw_centered(dr, (16, 272, 964, 376), "BAUNATAL - KIRCHBAUNA", load_font(62, True), (58, 42, 28))
    draw_centered(dr, (16, 374, 964, 440), "EV. WEHRKIRCHE 1773  -  ORTSKERN", load_font(34, True), (104, 72, 46))

    # 4. gasthaus_kirchbauna: [0..980, 476..736]
    dr.rectangle([4, 480, 976, 732], fill=(92, 42, 34), outline=(228, 198, 118), width=10)
    draw_centered(dr, (20, 500, 960, 616), "GASTHAUS ZUR LINDE", load_font(68, True), (248, 236, 198))
    draw_centered(dr, (20, 620, 960, 706), "ALTE SCHULE  -  KIRCHPLATZ", load_font(42, True), (232, 198, 108))

    # 5. b7_vellmar_sign (yellow B 7 Vellmar / Warburg highway directional gantry!): [1000..2044, 360..736]
    dr.rectangle([1004, 364, 2040, 732], fill=(244, 198, 24), outline=(24, 24, 26), width=12)
    dr.rectangle([1022, 382, 2022, 714], outline=(24, 24, 26), width=5)
    # B 7 shield
    dr.rectangle([1054, 404, 1218, 486], fill=(244, 198, 24), outline=(24, 24, 26), width=8)
    draw_centered(dr, (1054, 404, 1218, 486), "B 7", load_font(56, True), (24, 24, 26))
    draw_centered(dr, (1236, 404, 1998, 486), "Vellmar  -  Warburg", load_font(58, True), (24, 24, 26))
    dr.rectangle([1054, 504, 1998, 566], fill=(246, 246, 246), outline=(24, 24, 26), width=4)
    draw_centered(dr, (1054, 504, 1998, 566), "Kassel-Nord  -  Hegelsberg  -  Philippinenhof", load_font(36, True), (24, 24, 26))
    for ax in (1360, 1680):
        dr.line([(ax, 696), (ax, 600)], fill=(24, 24, 26), width=16)
        dr.polygon([(ax, 574), (ax - 28, 616), (ax + 28, 616)], fill=(24, 24, 26))

    # 6. edeka_plaza: [0..720, 756..1020]
    dr.rectangle([4, 760, 716, 1016], fill=(244, 204, 22), outline=(20, 76, 152), width=12)
    draw_centered(dr, (20, 782, 700, 904), "E D E K A   M A R K T", load_font(56, True), (20, 76, 152))
    draw_centered(dr, (20, 908, 700, 994), "BAECKEREI  -  APOTHEKE  -  CAFE", load_font(32, True), (32, 34, 38))

    # 7. kvg_rothenditmold: [736..1380, 756..1020]
    dr.rectangle([740, 760, 1376, 1016], fill=(24, 68, 128), outline=(238, 200, 36), width=8)
    dr.ellipse([766, 796, 878, 908], fill=(242, 204, 28), outline=(20, 120, 52), width=10)
    draw_centered(dr, (766, 796, 878, 908), "H", load_font(72, True), (20, 120, 52))
    draw_centered(dr, (892, 794, 1364, 872), "Engelhardstr.", load_font(52, True), (248, 248, 252))
    draw_centered(dr, (892, 868, 1364, 936), "Rothenditmold", load_font(46, True), (244, 208, 54))
    draw_centered(dr, (766, 946, 1364, 1002), "KVG  TRAM  4  -  8  -  HENSCHEL", load_font(30, True), (218, 232, 248))

    # 8. kvg_wiener: [1396..2044, 756..1020]
    dr.rectangle([1400, 760, 2040, 1016], fill=(24, 68, 128), outline=(238, 200, 36), width=8)
    dr.ellipse([1426, 796, 1538, 908], fill=(242, 204, 28), outline=(20, 120, 52), width=10)
    draw_centered(dr, (1426, 796, 1538, 908), "H", load_font(72, True), (20, 120, 52))
    draw_centered(dr, (1552, 794, 2028, 872), "Wiener Strasse", load_font(50, True), (248, 248, 252))
    draw_centered(dr, (1552, 868, 2028, 936), "Hegelsberg / B 7", load_font(44, True), (244, 208, 54))
    draw_centered(dr, (1426, 946, 2028, 1002), "KVG  TRAM  1  ->  VELLMAR", load_font(32, True), (218, 232, 248))

    return save_png(img, "w13_sign_atlas.png")


if __name__ == "__main__":
    sizes = [
        ("w13_wehrkirche_stone.jpg", gen_quarry_stone("w13_wehrkirche_stone.jpg", 41)),
        ("w13_slate_silver.jpg",     gen_silver_slate("w13_slate_silver.jpg", 42)),
        ("w13_henschel_brick.jpg",   gen_henschel_brick("w13_henschel_brick.jpg", 43)),
        ("w13_sign_atlas.png",       gen_sign_atlas()),
    ]
    tot = sum(s for _, s in sizes)
    for n, s in sizes:
        print(f"  [TEX-W13] {n:28s}: {s/1024:6.1f} KB")
    print(f"[TEX-W13] Total Wave 13 textures: {tot/1024:.1f} KB ({len(sizes)} files)")
