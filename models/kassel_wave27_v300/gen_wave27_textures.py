#!/usr/bin/env python3
"""
Generate high-contrast PBR textures & crisp 2048x1024 signage/clock atlas for Wave 27:
  - w27_stifts_sandstone.jpg (512x512 baseline JPEG -- weathered Romanesque buff/pinkish Buntsandstein ashlar)
  - w27_kloenne_patina.jpg   (512x512 baseline JPEG -- riveted weathered bronze-iron steel plates for 1910 Bebra Wasserturm)
  - w27_sign_atlas.png       (2048x1024 PNG -- crisp German town/DB signage & ornate blue/gold Stadtkirche clock dial)
Zero Cyrillic, strictly baseline JPEG / PNG!
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave27_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def load_font(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_stifts_sandstone():
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (168, 134, 108))
    dr = ImageDraw.Draw(img)
    rng = random.Random(2701)
    y = 0
    row = 0
    while y < H:
        rh = rng.randint(24, 38)
        x = -(row % 2) * 28
        while x < W:
            rw = rng.randint(46, 86)
            pick = rng.random()
            if pick < 0.45:
                c = (rng.randint(158, 186), rng.randint(120, 146), rng.randint(96, 120))
            elif pick < 0.78:
                c = (rng.randint(146, 174), rng.randint(132, 156), rng.randint(112, 134))
            else:
                c = (rng.randint(162, 188), rng.randint(104, 126), rng.randint(86, 106))
            x0, y0 = max(0, x + 2), max(0, y + 2)
            x1, y1 = min(W - 1, x + rw - 2), min(H - 1, y + rh - 2)
            if x0 < x1 and y0 < y1:
                dr.rectangle([x0, y0, x1, y1], fill=c, outline=(124, 108, 94))
            x += rw
        y += rh
        row += 1
    for _ in range(3200):
        px, py = rng.randint(0, W - 1), rng.randint(0, H - 1)
        d = rng.randint(-18, 16)
        r, g, b = img.getpixel((px, py))
        img.putpixel((px, py), (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d))))
    out = os.path.join(TEX_DIR, "w27_stifts_sandstone.jpg")
    img.save(out, "JPEG", quality=86, progressive=False, optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


def gen_kloenne_patina():
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (88, 66, 52))
    dr = ImageDraw.Draw(img)
    rng = random.Random(2702)
    # Riveted steel boiler plates with vertical rust/bronze streaks (matches ref_bebra_wasserturm.jpg!)
    for row in range(8):
        y0, y1 = row * 64, (row + 1) * 64 - 1
        for col in range(4):
            x0, x1 = col * 128, (col + 1) * 128 - 1
            base = (rng.randint(76, 104), rng.randint(56, 78), rng.randint(44, 62))
            dr.rectangle([x0, y0, x1, y1], fill=base, outline=(46, 36, 28), width=2)
            # Rivet dots along horizontal & vertical plate seams
            for rx in range(x0 + 8, x1 - 4, 16):
                dr.ellipse([rx - 2, y0 + 3, rx + 2, y0 + 7], fill=(54, 42, 34))
            for ry in range(y0 + 12, y1 - 4, 16):
                dr.ellipse([x0 + 3, ry - 2, x0 + 7, ry + 2], fill=(54, 42, 34))
    for _ in range(90):
        sx = rng.randint(0, W - 1)
        sy = rng.randint(0, H - 100)
        sh = rng.randint(40, 140)
        sc = (rng.randint(112, 148), rng.randint(72, 98), rng.randint(42, 60))
        dr.line([(sx, sy), (sx, min(H - 1, sy + sh))], fill=sc, width=rng.randint(2, 5))
    out = os.path.join(TEX_DIR, "w27_kloenne_patina.jpg")
    img.save(out, "JPEG", quality=86, progressive=False, optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


def draw_clock_dial(dr, x0, y0, x1, y1):
    dr.rectangle([x0, y0, x1, y1], fill=(16, 46, 86), outline=(232, 198, 76), width=8)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rad = min(x1 - x0, y1 - y0) // 2 - 14
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(16, 46, 86), outline=(244, 240, 224), width=6)
    dr.ellipse([cx - rad + 26, cy - rad + 26, cx + rad - 26, cy + rad - 26], outline=(232, 198, 76), width=3)
    for h in range(12):
        ang = math.radians(h * 30.0 - 90.0)
        tx0 = cx + int((rad - 24) * math.cos(ang))
        ty0 = cy + int((rad - 24) * math.sin(ang))
        tx1 = cx + int((rad - 5) * math.cos(ang))
        ty1 = cy + int((rad - 5) * math.sin(ang))
        dr.line([(tx0, ty0), (tx1, ty1)], fill=(252, 248, 232), width=7 if h % 3 == 0 else 4)
    for ang_deg, length, w in ((-145.0, rad * 0.54, 10), (-35.0, rad * 0.78, 6)):
        ang = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + int(length * math.cos(ang)), cy + int(length * math.sin(ang)))], fill=(246, 212, 86), width=w)
    dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(246, 212, 86))


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (26, 30, 36))
    dr = ImageDraw.Draw(img)

    # 1. BAD HERSFELDER FESTSPIELE * STIFTSRUINE 1038 (4..960, 4..252)
    dr.rectangle([4, 4, 960, 252], fill=(142, 22, 26), outline=(238, 206, 118), width=8)
    dr.text((482, 88), "BAD HERSFELDER FESTSPIELE", fill=(255, 248, 234), font=load_font(54, True), anchor="mm")
    dr.text((482, 182), "STIFTSRUINE  1038  *  KATHARINENTURM", fill=(246, 218, 130), font=load_font(34, True), anchor="mm")

    # 2. RATHAUS BAD HERSFELD 1612 (984..1680, 4..252)
    dr.rectangle([984, 4, 1680, 252], fill=(38, 44, 54), outline=(232, 198, 92), width=8)
    dr.text((1332, 90), "RATHAUS", fill=(255, 248, 234), font=load_font(62, True), anchor="mm")
    dr.text((1332, 178), "BAD HERSFELD  1612", fill=(242, 208, 96), font=load_font(42, True), anchor="mm")

    # 3. STADTKIRCHE BLUE/GOLD CLOCK DIAL (1704..2040, 4..340)
    draw_clock_dial(dr, 1704, 4, 2040, 340)

    # 4. RATHAUS ROTENBURG A. D. FULDA 1597 (4..1016, 276..520)
    dr.rectangle([4, 276, 1016, 520], fill=(128, 26, 24), outline=(240, 210, 128), width=8)
    dr.text((510, 354), "RATHAUS  ROTENBURG A. D. FULDA", fill=(255, 248, 232), font=load_font(48, True), anchor="mm")
    dr.text((510, 444), "ERBAUT  1597  *  MARKTPLATZ  *  SCHLOSS", fill=(246, 214, 118), font=load_font(34, True), anchor="mm")

    # 5. SCHLOSS ROTENBURG BANNER (1040..1680, 276..520)
    dr.rectangle([1040, 276, 1680, 520], fill=(24, 62, 102), outline=(238, 208, 108), width=8)
    dr.text((1360, 358), "SCHLOSS ROTENBURG", fill=(255, 250, 238), font=load_font(46, True), anchor="mm")
    dr.text((1360, 446), "LANDGRAFENSCHLOSS  1570", fill=(244, 214, 108), font=load_font(32, True), anchor="mm")

    # 6. BEBRA HAUPTBAHNHOF (INSELBAHNHOF 1869) (4..1016, 544..768)
    dr.rectangle([4, 544, 1016, 768], fill=(14, 50, 118), outline=(248, 250, 252), width=8)
    dr.text((510, 620), "BEBRA  *  HAUPTBAHNHOF", fill=(255, 255, 255), font=load_font(60, True), anchor="mm")
    dr.rectangle([34, 684, 986, 744], fill=(14, 18, 26))
    dr.text((510, 714), "INSELBAHNHOF  1869  *  EISENBAHNSTADT BEBRA", fill=(252, 194, 34), font=load_font(32, True), anchor="mm")

    # 7. BEBRA PLATFORM / ENAMEL STATION SIGN (1040..2040, 544..768)
    dr.rectangle([1040, 544, 2040, 768], fill=(246, 244, 236), outline=(22, 26, 32), width=10)
    dr.rectangle([1058, 562, 2022, 750], outline=(22, 26, 32), width=4)
    dr.text((1540, 656), "B E B R A", fill=(18, 22, 28), font=load_font(112, True), anchor="mm")

    # 8. RATHAUS BEBRA (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(24, 58, 96), outline=(238, 206, 98), width=8)
    dr.text((510, 868), "RATHAUS  BEBRA", fill=(255, 250, 238), font=load_font(66, True), anchor="mm")
    dr.text((510, 956), "RATHAUSMARKT  *  AUFERSTEHUNGSKIRCHE", fill=(244, 214, 106), font=load_font(34, True), anchor="mm")

    # 9. WASSERTURM BEBRA 1910 MUSEUM (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(116, 56, 34), outline=(238, 212, 146), width=8)
    dr.text((1540, 868), "WASSERTURM  BEBRA  1910", fill=(255, 248, 232), font=load_font(56, True), anchor="mm")
    dr.text((1540, 956), "KLOENNE-KUGELBEHAELTER  *  BAHNHOFSMUSEUM", fill=(246, 218, 128), font=load_font(32, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w27_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_stifts_sandstone()
    gen_kloenne_patina()
    gen_sign_atlas()
