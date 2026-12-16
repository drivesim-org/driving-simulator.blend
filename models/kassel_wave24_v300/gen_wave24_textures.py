#!/usr/bin/env python3
"""
Generate high-contrast PBR textures & crisp 2048x1024 signage/clock atlas for Wave 24:
  - w24_basalt_rubble.jpg  (512x512 baseline JPEG -- North Hessian volcanic basalt & grey-brown church rubble masonry)
  - w24_sign_atlas.png     (2048x1024 PNG -- crisp German town/transit signage + ornate black/gold church clock dials)
Zero Cyrillic, strictly baseline JPEG / PNG!
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300/textures"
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


def gen_basalt_rubble():
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (92, 86, 78))
    dr = ImageDraw.Draw(img)
    rng = random.Random(2401)
    # Mortar background with slight speckle
    for _ in range(2800):
        px, py = rng.randint(0, W - 1), rng.randint(0, H - 1)
        v = rng.randint(120, 152)
        dr.point((px, py), fill=(v, v - 5, v - 12))
    # Irregular coursed basalt / sandstone rubble stones (matches Hohenburg & Hess. Lichtenau/Zierenberg churches!)
    y = 0
    row = 0
    while y < H:
        rh = rng.randint(18, 30)
        x = -(row % 2) * 16
        while x < W:
            rw = rng.randint(24, 52)
            # Mix dark volcanic basalt grey-blue with warm brownish-red sandstone blocks
            pick = rng.random()
            if pick < 0.45:
                base = (rng.randint(68, 96), rng.randint(70, 94), rng.randint(68, 90))
            elif pick < 0.80:
                base = (rng.randint(108, 138), rng.randint(84, 106), rng.randint(68, 86))
            else:
                base = (rng.randint(126, 156), rng.randint(108, 134), rng.randint(92, 118))
            x0, y0 = max(0, x + 2), max(0, y + 2)
            x1, y1 = min(W - 1, x + rw - 2), min(H - 1, y + rh - 2)
            if x0 < x1 and y0 < y1:
                dr.rectangle([x0, y0, x1, y1], fill=base, outline=(145, 138, 126))
                # Subtle top highlight / bottom shadow
                dr.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], fill=(min(255, base[0] + 18), min(255, base[1] + 18), min(255, base[2] + 16)))
                dr.line([(x0 + 1, y1 - 1), (x1 - 1, y1 - 1)], fill=(max(0, base[0] - 20), max(0, base[1] - 20), max(0, base[2] - 20)))
            x += rw
        y += rh
        row += 1
    out = os.path.join(TEX_DIR, "w24_basalt_rubble.jpg")
    img.save(out, "JPEG", quality=86, progressive=False, optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


def draw_clock_dial(dr, x0, y0, x1, y1, bg=(22, 26, 36), ring=(222, 184, 62), text_col=(244, 214, 100)):
    dr.rectangle([x0, y0, x1, y1], fill=bg, outline=ring, width=8)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rad = min(x1 - x0, y1 - y0) // 2 - 14
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=ring, width=6)
    dr.ellipse([cx - rad + 22, cy - rad + 22, cx + rad - 22, cy + rad - 22], outline=ring, width=2)
    for h in range(12):
        ang = math.radians(h * 30.0 - 90.0)
        tx0 = cx + int((rad - 24) * math.cos(ang))
        ty0 = cy + int((rad - 24) * math.sin(ang))
        tx1 = cx + int((rad - 6) * math.cos(ang))
        ty1 = cy + int((rad - 6) * math.sin(ang))
        dr.line([(tx0, ty0), (tx1, ty1)], fill=text_col, width=7 if h % 3 == 0 else 4)
    # Ornate hands at 10:10
    for ang_deg, length, w in ((-150.0, rad * 0.54, 9), (-30.0, rad * 0.78, 6)):
        ang = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + int(length * math.cos(ang)), cy + int(length * math.sin(ang)))], fill=text_col, width=w)
    dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=ring)


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (28, 32, 38))
    dr = ImageDraw.Draw(img)

    # 1. KRONE 1480 -- Homberg (Efze) oldest German inn (4..680, 4..252)
    dr.rectangle([4, 4, 680, 252], fill=(122, 24, 24), outline=(228, 190, 74), width=8)
    dr.rectangle([18, 18, 666, 238], outline=(228, 190, 74), width=3)
    dr.text((342, 86), "KRONE  1480", fill=(252, 232, 160), font=load_font(68, True), anchor="mm")
    dr.text((342, 182), "REFORMATIONSSTADT HOMBERG (EFZE)", fill=(244, 238, 224), font=load_font(28, True), anchor="mm")

    # 2. RATHAUS HOMBERG (EFZE) (700..1680, 4..252)
    dr.rectangle([700, 4, 1680, 252], fill=(138, 30, 28), outline=(240, 214, 148), width=8)
    dr.text((1190, 88), "RATHAUS  HOMBERG (EFZE)", fill=(255, 248, 232), font=load_font(54, True), anchor="mm")
    dr.text((1190, 184), "MARKTPLATZ  *  HOHENBURG  *  ST. MARIEN", fill=(246, 218, 134), font=load_font(34, True), anchor="mm")

    # 3. ORNATE BLACK & GOLD CHURCH CLOCK DIAL (1704..2040, 4..340)
    draw_clock_dial(dr, 1704, 4, 2040, 340, bg=(18, 22, 30), ring=(228, 188, 64), text_col=(248, 220, 108))

    # 4. KVG TRAM 4 EASTERN TERMINUS "HESSISCH LICHTENAU BUERGERHAUS" (4..1016, 276..520)
    dr.rectangle([4, 276, 1016, 520], fill=(14, 52, 118), outline=(244, 246, 250), width=7)
    dr.rectangle([28, 304, 136, 412], fill=(238, 192, 18), outline=(20, 24, 30), width=4)
    dr.text((82, 358), "4", fill=(14, 22, 36), font=load_font(76, True), anchor="mm")
    dr.text((575, 348), "Hessisch Lichtenau", fill=(255, 255, 255), font=load_font(66, True), anchor="mm")
    dr.rectangle([28, 434, 990, 498], fill=(14, 18, 26))
    dr.text((510, 466), "Tram 4 -> Helsa * Kaufungen * Kassel    3 min", fill=(252, 192, 34), font=load_font(34, True), anchor="mm")

    # 5. RATHAUS HESSISCH LICHTENAU -- FRAU-HOLLE-STADT (1040..1680, 276..520)
    dr.rectangle([1040, 276, 1680, 520], fill=(22, 68, 112), outline=(238, 206, 98), width=7)
    dr.text((1360, 354), "RATHAUS", fill=(255, 250, 236), font=load_font(64, True), anchor="mm")
    dr.text((1360, 430), "HESSISCH LICHTENAU", fill=(248, 214, 96), font=load_font(44, True), anchor="mm")
    dr.text((1360, 486), "FRAU-HOLLE-STADT", fill=(228, 238, 248), font=load_font(28, True), anchor="mm")

    # 6. 1450 RATHAUS ZIERENBERG PLAQUE (4..1016, 544..768)
    dr.rectangle([4, 544, 1016, 768], fill=(42, 46, 54), outline=(228, 192, 84), width=8)
    dr.text((510, 622), "RATHAUS  ZIERENBERG", fill=(252, 246, 228), font=load_font(66, True), anchor="mm")
    dr.text((510, 708), "ERBAUT  1450  *  HISTORISCHER MARKTPLATZ", fill=(238, 198, 86), font=load_font(34, True), anchor="mm")

    # 7. REGIOTRAM RT4 STATION "ZIERENBERG" (1040..2040, 544..768)
    dr.rectangle([1040, 544, 2040, 768], fill=(16, 58, 128), outline=(248, 250, 252), width=8)
    dr.text((1540, 620), "Zierenberg", fill=(255, 255, 255), font=load_font(76, True), anchor="mm")
    dr.rectangle([1072, 686, 2008, 744], fill=(16, 22, 32))
    dr.text((1540, 715), "RT4  Wolfhagen  <->  Ahnatal  <->  Kassel Hbf", fill=(252, 194, 32), font=load_font(34, True), anchor="mm")

    # 8. YELLOW GERMAN B 7 / B 251 HIGHWAY SIGN (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(244, 198, 22), outline=(20, 20, 20), width=8)
    dr.rectangle([28, 816, 168, 910], fill=(244, 198, 22), outline=(20, 20, 20), width=6)
    dr.text((98, 863), "7", fill=(18, 18, 18), font=load_font(62, True), anchor="mm")
    dr.text((580, 858), "Helsa * Kassel  <-", fill=(18, 18, 18), font=load_font(54, True), anchor="mm")
    dr.line([(28, 926), (990, 926)], fill=(20, 20, 20), width=4)
    dr.text((510, 970), "Waldkappel * Eschwege  ->", fill=(18, 18, 18), font=load_font(46, True), anchor="mm")

    # 9. HOHENBURG CASTLE & HOCHZEITSHAUS BANNER (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(116, 86, 52), outline=(238, 208, 134), width=8)
    dr.text((1540, 868), "HOHENBURG  *  SCHLOSSBERG", fill=(255, 248, 228), font=load_font(56, True), anchor="mm")
    dr.text((1540, 954), "HOCHZEITSHAUS  1566  *  HOMBERG (EFZE)", fill=(244, 214, 128), font=load_font(38, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w24_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_basalt_rubble()
    gen_sign_atlas()
