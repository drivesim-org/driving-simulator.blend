#!/usr/bin/env python3
"""
Generate compact, crisp, strictly baseline JPEG (SOF0) and PNG PBR textures
and a 2048x1024 signage atlas for Wave 10:
  DEZ Einkaufszentrum + Schloss Schoenfeld & Botanischer Garten + Platz der Deutschen Einheit & Salzmann-Fabrik.
Zero Cyrillic, zero progressive JPEG, zero WebP.
"""
import os
import random
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_dez_schoenfeld_v300/textures"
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


def gen_wood_cladding(name, seed=31):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (64, 52, 46))
    dr = ImageDraw.Draw(img)
    for y in range(0, H, 16):
        d = rng.randint(-8, 8)
        c = (74 + d, 60 + d, 53 + d)
        dr.rectangle([0, y + 1, W, y + 15], fill=c)
        for _ in range(12):
            gx = rng.randint(0, W - 40)
            gw = rng.randint(25, 110)
            gd = rng.randint(-10, 10)
            gy = y + rng.randint(2, 13)
            dr.rectangle([gx, gy, gx + gw, gy + 1],
                         fill=(max(0, c[0]+gd), max(0, c[1]+gd), max(0, c[2]+gd)))
        dr.line([(0, y), (W, y)], fill=(44, 36, 32), width=1)
    for x in range(0, W, 128):
        dr.line([(x, 0), (x, H)], fill=(42, 34, 30), width=2)
    return save_jpg(img, name)


def gen_metal_panels(name, base_rgb=(196, 200, 204), seed=32):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), base_rgb)
    dr = ImageDraw.Draw(img)
    for y in range(0, H, 32):
        d = rng.randint(-6, 6)
        c = tuple(max(0, min(255, base_rgb[i] + d)) for i in range(3))
        dr.rectangle([0, y + 1, W, y + 31], fill=c)
        dr.line([(0, y), (W, y)], fill=(140, 145, 150), width=2)
    for x in range(0, W, 128):
        dr.line([(x, 0), (x, H)], fill=(152, 156, 162), width=2)
    return save_jpg(img, name)


def gen_industrial_brick(name, seed=33):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (164, 154, 140))  # pale mortar
    dr = ImageDraw.Draw(img)
    rows, cols = 28, 12
    rh, cw = H / rows, W / cols
    for r in range(rows):
        y0, y1 = int(r * rh) + 2, int((r + 1) * rh) - 1
        xoff = int((r % 2) * cw * 0.5)
        for c in range(-1, cols + 1):
            x0, x1 = int(c * cw + xoff) + 2, int((c + 1) * cw + xoff) - 1
            if x1 <= 0 or x0 >= W:
                continue
            d = rng.randint(-20, 18)
            col = (
                max(0, min(255, 148 + d)),
                max(0, min(255, 62 + d // 2)),
                max(0, min(255, 48 + d // 3)),
            )
            dr.rectangle([max(0, x0), y0, min(W - 1, x1), y1], fill=col)
    return save_jpg(img, name)


def gen_stucco(name, base_rgb, jitter=8, seed=34):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), base_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(3500):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        w, h = rng.randint(4, 18), rng.randint(3, 12)
        d = rng.randint(-jitter, jitter)
        dr.rectangle([x, y, x + w, y + h], fill=tuple(max(0, min(255, base_rgb[i] + d)) for i in range(3)))
    return save_jpg(img, name)


def gen_rose_beds(name, seed=35):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (62, 108, 48))
    dr = ImageDraw.Draw(img)
    for _ in range(2800):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        r = rng.randint(3, 9)
        d = rng.randint(-18, 22)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(max(0, 56+d), max(0, 112+d), max(0, 44+d)))
    blooms = [(216, 120, 152), (144, 118, 214), (236, 214, 78), (236, 92, 106), (242, 238, 230)]
    for _ in range(420):
        x, y = rng.randint(4, W - 5), rng.randint(4, H - 5)
        r = rng.randint(3, 6)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=rng.choice(blooms))
    return save_jpg(img, name)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (36, 38, 42))
    dr = ImageDraw.Draw(img)

    # 1. dez_logo_disc (iconic blue d|e|z circle + yellow speed stripes on espresso wood!): [0..820, 0..360]
    dr.rectangle([4, 4, 816, 356], fill=(68, 56, 48), outline=(44, 36, 30), width=6)
    dr.rectangle([28, 134, 792, 162], fill=(236, 206, 42))
    dr.rectangle([28, 198, 792, 226], fill=(236, 206, 42))
    cx, cy, rad = 468, 180, 146
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(32, 134, 218), outline=(232, 240, 248), width=8)
    draw_centered(dr, (cx - rad, cy - rad, cx + rad, cy + rad), "d|e|z", load_font(90, True), (246, 248, 252))

    # 2. dez_banner: [836..2044, 0..220]
    dr.rectangle([840, 4, 2040, 216], fill=(28, 108, 188), outline=(238, 208, 44), width=10)
    draw_centered(dr, (856, 18, 2024, 132), "DEZ  EINKAUFSZENTRUM", load_font(76, True), (250, 250, 252))
    draw_centered(dr, (856, 132, 2024, 202), "KASSEL  -  90 SHOPS  -  PARKHAUS", load_font(40, True), (246, 216, 62))

    # 3. salzmann_sign: [836..2044, 236..440]
    dr.rectangle([840, 240, 2040, 436], fill=(118, 46, 36), outline=(212, 196, 174), width=8)
    draw_centered(dr, (856, 254, 2024, 362), "SALZMANN-FABRIK", load_font(86, True), (246, 238, 222))
    draw_centered(dr, (856, 360, 2024, 422), "SANDERSHAEUSER STR. 34  -  KASSEL 1900", load_font(34, False), (226, 206, 178))

    # 4. b7_einheit_sign (authentic yellow German B7/B83 directional gantry from ref_platz_deutschen_einheit.jpg!): [0..820, 376..740]
    dr.rectangle([4, 380, 816, 736], fill=(244, 198, 24), outline=(24, 24, 26), width=12)
    dr.rectangle([20, 396, 800, 720], outline=(24, 24, 26), width=5)
    draw_centered(dr, (44, 412, 374, 466), "Eisenach - Eschwege", load_font(28, True), (24, 24, 26))
    dr.rectangle([48, 480, 370, 528], fill=(246, 246, 246), outline=(24, 24, 26), width=3)
    draw_centered(dr, (48, 480, 370, 528), "Bettenhausen", load_font(30, True), (24, 24, 26))
    draw_centered(dr, (438, 412, 772, 466), "Bebra - Melsungen", load_font(28, True), (24, 24, 26))
    dr.rectangle([442, 480, 768, 528], fill=(246, 246, 246), outline=(24, 24, 26), width=3)
    draw_centered(dr, (442, 480, 768, 528), "Messehallen / B 83", load_font(28, True), (24, 24, 26))
    # Bold black German highway lane arrows
    for ax in (290, 510):
        dr.line([(ax, 694), (ax, 576)], fill=(24, 24, 26), width=16)
        dr.polygon([(ax, 548), (ax - 28, 594), (ax + 28, 594)], fill=(24, 24, 26))

    # 5. schloss_plaque: [836..2044, 456..680]
    dr.rectangle([840, 460, 2040, 676], fill=(240, 236, 224), outline=(34, 108, 68), width=10)
    draw_centered(dr, (860, 476, 2020, 574), "SCHLOSS SCHOENFELD", load_font(76, True), (32, 74, 52))
    draw_centered(dr, (860, 574, 2020, 654), "BOTANISCHER GARTEN  -  BOSESTRASSE 15", load_font(38, True), (82, 74, 62))

    # 6. kvg_dez: [0..670, 756..1020]
    dr.rectangle([4, 760, 666, 1016], fill=(24, 68, 128), outline=(238, 200, 36), width=8)
    dr.ellipse([30, 796, 142, 908], fill=(242, 204, 28), outline=(20, 120, 52), width=10)
    draw_centered(dr, (30, 796, 142, 908), "H", load_font(72, True), (20, 120, 52))
    draw_centered(dr, (158, 794, 652, 876), "DEZ-Einkaufs-", load_font(52, True), (248, 248, 252))
    draw_centered(dr, (158, 868, 652, 938), "zentrum", load_font(52, True), (244, 208, 54))
    draw_centered(dr, (30, 946, 652, 1002), "KVG  TRAM  5  -  6  -  7", load_font(34, True), (218, 232, 248))

    # 7. kvg_schoenfeld: [686..1360, 756..1020]
    dr.rectangle([690, 760, 1356, 1016], fill=(24, 68, 128), outline=(238, 200, 36), width=8)
    dr.ellipse([716, 796, 828, 908], fill=(242, 204, 28), outline=(20, 120, 52), width=10)
    draw_centered(dr, (716, 796, 828, 908), "H", load_font(72, True), (20, 120, 52))
    draw_centered(dr, (844, 804, 1340, 922), "Park Schoenfeld", load_font(54, True), (248, 248, 252))
    draw_centered(dr, (716, 946, 1340, 1002), "KVG  TRAM  5  -  6  -  7", load_font(34, True), (244, 208, 54))

    # 8. kvg_einheit: [1376..2044, 756..1020]
    dr.rectangle([1380, 760, 2040, 1016], fill=(24, 68, 128), outline=(238, 200, 36), width=8)
    dr.ellipse([1406, 796, 1518, 908], fill=(242, 204, 28), outline=(20, 120, 52), width=10)
    draw_centered(dr, (1406, 796, 1518, 908), "H", load_font(72, True), (20, 120, 52))
    draw_centered(dr, (1532, 792, 2028, 868), "Platz der", load_font(48, True), (248, 248, 252))
    draw_centered(dr, (1532, 864, 2028, 936), "Dt. Einheit", load_font(48, True), (244, 208, 54))
    draw_centered(dr, (1406, 946, 2028, 1002), "KVG  TRAM  4  -  8  -  B 7 / B 83", load_font(30, True), (218, 232, 248))

    return save_png(img, "w10_sign_atlas.png")


if __name__ == "__main__":
    sizes = [
        ("w10_dez_wood_dark.jpg",   gen_wood_cladding("w10_dez_wood_dark.jpg", 31)),
        ("w10_dez_metal_light.jpg", gen_metal_panels("w10_dez_metal_light.jpg", (202, 206, 210), 32)),
        ("w10_concrete_deck.jpg",   gen_metal_panels("w10_concrete_deck.jpg", (174, 174, 170), 36)),
        ("w10_schloss_cream.jpg",   gen_stucco("w10_schloss_cream.jpg", (236, 232, 218), 6, 34)),
        ("w10_salzmann_brick.jpg",  gen_industrial_brick("w10_salzmann_brick.jpg", 33)),
        ("w10_rose_beds.jpg",       gen_rose_beds("w10_rose_beds.jpg", 35)),
        ("w10_sign_atlas.png",      gen_sign_atlas()),
    ]
    tot = sum(s for _, s in sizes)
    for n, s in sizes:
        print(f"  [TEX-W10] {n:28s}: {s/1024:6.1f} KB")
    print(f"[TEX-W10] Total Wave 10 textures: {tot/1024:.1f} KB ({len(sizes)} files)")
