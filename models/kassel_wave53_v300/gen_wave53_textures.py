#!/usr/bin/env python3
"""
Generate Wave 53 textures (strictly baseline JPEG / PNG, 0 SOF2, 0 WebP, 0 Cyrillic):
  1. w53_sign_atlas.png    (2048x1024 PNG -- MONTE KALI, K+S WERK WINTERSHALL, SCHLOSS PHILIPPSTHAL, OBERSUHL, A 4, B 62!)
  2. w53_salt_mountain.jpg (1024x1024 baseline JPEG -- gleaming snow-white crystalline salt ridges & vertical rain-erosion gullies!)
  3. w53_potash_grid.jpg   (512x512 baseline JPEG -- weathered silver-white paneled industrial cladding matching ref_wintershall.jpg!)
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave53_v300/textures"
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


def draw_clock(dr, x0, y0, x1, y1, bg, ring, hand):
    dr.rectangle([x0, y0, x1, y1], fill=bg, outline=ring, width=8)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    rad = min(x1 - x0, y1 - y0) // 2 - 14
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=ring, width=6)
    for h in range(12):
        ang = math.radians(h * 30.0 - 90.0)
        tx0, ty0 = cx + int((rad - 24) * math.cos(ang)), cy + int((rad - 24) * math.sin(ang))
        tx1, ty1 = cx + int((rad - 5) * math.cos(ang)), cy + int((rad - 5) * math.sin(ang))
        dr.line([(tx0, ty0), (tx1, ty1)], fill=hand, width=7 if h % 3 == 0 else 4)
    for ang_deg, length, w in ((-150.0, rad * 0.54, 10), (-30.0, rad * 0.78, 6)):
        ang = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + int(length * math.cos(ang)), cy + int(length * math.sin(ang)))], fill=hand, width=w)
    dr.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=ring)


def gen_salt_texture():
    """Seamless gleaming snow-white crystalline salt slope texture w/ realistic pale-grey vertical rain-erosion gullies!"""
    S = 512
    rng = random.Random(530)
    img = Image.new("RGB", (S, S), (242, 241, 238))
    px = img.load()
    # Multi-frequency vertical gully waves + fine salt sparkle
    col_waves = []
    for x in range(S):
        t = x / S * 2.0 * math.pi
        g = (
            0.35 * math.sin(7 * t + 0.4)
            + 0.25 * math.sin(19 * t + 1.7)
            + 0.20 * math.sin(37 * t + 2.9)
            + 0.20 * math.sin(71 * t + 0.9)
        )
        col_waves.append(g)
    for y in range(S):
        ty = y / S * 2.0 * math.pi
        row_mod = 0.08 * math.sin(5 * ty) + 0.05 * math.cos(13 * ty + 1.1)
        for x in range(S):
            g = col_waves[x] + row_mod + 0.12 * math.sin(11 * (x / S * 2.0 * math.pi) + 2.0 * ty)
            noise = rng.uniform(-4.5, 4.5)
            # Bright snow-white crystalline ridges (246..253), subtle silver-grey erosion gullies (205..226)
            base = 236.0 + 15.0 * g + noise
            r = int(max(194, min(254, base + 2.0)))
            gr = int(max(192, min(253, base + 0.5)))
            b = int(max(190, min(252, base - 2.5)))
            px[x, y] = (r, gr, b)
    out = os.path.join(TEX_DIR, "w53_salt_mountain.jpg")
    img.save(out, "JPEG", quality=86, progressive=False, optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


def gen_potash_grid():
    """Authentic weathered silver-white paneled potash refinery facade matching ref_wintershall.jpg!"""
    S = 512
    rng = random.Random(531)
    img = Image.new("RGB", (S, S), (206, 208, 204))
    dr = ImageDraw.Draw(img)
    # Corrugated cladding panels in 8x16 grid with subtle rust/salt patina streaks
    cw, ch = S // 8, S // 16
    for gy in range(16):
        for gx in range(8):
            v = 198 + rng.randint(-12, 16)
            warm = rng.randint(-6, 8)
            col = (min(242, v + warm), min(240, v + warm // 2), min(238, v - warm // 2))
            dr.rectangle([gx * cw + 1, gy * ch + 1, (gx + 1) * cw - 2, (gy + 1) * ch - 2], fill=col)
            # Horizontal translucent industrial strip window on every 4th row
            if gy % 4 == 2 and gx % 2 == 0:
                dr.rectangle([gx * cw + 4, gy * ch + 6, (gx + 1) * cw - 4, (gy + 1) * ch - 6], fill=(170, 178, 172))
    # Dark steel structural grid lines
    for gx in range(9):
        dr.line([(gx * cw, 0), (gx * cw, S)], fill=(72, 76, 80), width=3)
    for gy in range(17):
        dr.line([(0, gy * ch), (S, gy * ch)], fill=(86, 88, 90), width=2)
    # Subtle vertical ochre/rust weathering seams like ref_wintershall.jpg
    for rx in (cw * 2, cw * 5):
        dr.line([(rx + 2, 0), (rx + 2, S)], fill=(168, 124, 66), width=3)
    out = os.path.join(TEX_DIR, "w53_potash_grid.jpg")
    img.save(out, "JPEG", quality=86, progressive=False, optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (26, 30, 36))
    dr = ImageDraw.Draw(img)

    # 1. MONTE KALI * 530 m NN * KALIMANJARO (4..1016, 4..240)
    dr.rectangle([4, 4, 1016, 240], fill=(16, 62, 118), outline=(248, 248, 246), width=8)
    dr.text((510, 82), "MONTE KALI  *  530 m NN", fill=(255, 255, 255), font=load_font(56, True), anchor="mm")
    dr.rectangle([28, 150, 988, 214], fill=(208, 34, 28))
    dr.text((508, 182), "KALIMANJARO  *  HERINGEN (WERRA)", fill=(255, 252, 242), font=load_font(34, True), anchor="mm")

    # 2. K+S WERK WINTERSHALL (1040..1680, 4..240)
    dr.rectangle([1040, 4, 1680, 240], fill=(14, 72, 148), outline=(248, 248, 248), width=8)
    dr.text((1360, 82), "K+S  KALI", fill=(255, 255, 255), font=load_font(64, True), anchor="mm")
    dr.text((1360, 174), "WERK WINTERSHALL", fill=(246, 216, 86), font=load_font(40, True), anchor="mm")

    # 3. BLACK & GOLD CLOCK (1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(20, 22, 26), ring=(238, 202, 78), hand=(252, 226, 118))

    # 4. SCHLOSS PHILIPPSTHAL 1685 (4..1016, 264..500)
    dr.rectangle([4, 264, 1016, 500], fill=(82, 40, 26), outline=(244, 220, 138), width=8)
    dr.text((510, 344), "SCHLOSS PHILIPPSTHAL  *  1685", fill=(255, 250, 238), font=load_font(48, True), anchor="mm")
    dr.text((510, 434), "BAROCKSCHLOSS  *  KLOSTERKIRCHE 1191", fill=(250, 222, 128), font=load_font(31, True), anchor="mm")

    # 5. YELLOW B 62 PHILIPPSTHAL / BAD HERSFELD SIGN (1040..1680, 264..500)
    dr.rectangle([1040, 264, 1680, 500], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([1066, 290, 1184, 372], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((1125, 331), "62", fill=(20, 20, 20), font=load_font(52, True), anchor="mm")
    dr.text((1430, 331), "Bad Hersfeld <-", fill=(20, 20, 20), font=load_font(44, True), anchor="mm")
    dr.text((1360, 438), "Philippsthal * Vacha ->", fill=(20, 20, 20), font=load_font(36, True), anchor="mm")

    # 6. WHITE & BLACK CLOCK (1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(244, 244, 240), ring=(24, 26, 30), hand=(18, 20, 24))

    # 7. EV. KIRCHE OBERSUHL * WILDECK (4..1016, 524..760)
    dr.rectangle([4, 524, 1016, 760], fill=(112, 42, 34), outline=(244, 220, 138), width=8)
    dr.text((510, 604), "EV. KIRCHE OBERSUHL", fill=(255, 250, 240), font=load_font(56, True), anchor="mm")
    dr.text((510, 696), "LINDENSTRASSE 19  *  GEMEINDE WILDECK", fill=(250, 222, 128), font=load_font(31, True), anchor="mm")

    # 8. BLUE AUTOBAHN A 4 WILDECK-OBERSUHL SIGN (1040..1680, 524..760)
    dr.rectangle([1040, 524, 1680, 760], fill=(16, 74, 152), outline=(248, 248, 248), width=10)
    dr.rectangle([1072, 554, 1200, 636], fill=(16, 74, 152), outline=(248, 248, 248), width=6)
    dr.text((1136, 595), "A 4", fill=(255, 255, 255), font=load_font(48, True), anchor="mm")
    dr.text((1442, 595), "Wildeck-Obersuhl", fill=(255, 255, 255), font=load_font(40, True), anchor="mm")
    dr.text((1360, 698), "Bad Hersfeld <- * Eisenach ->", fill=(255, 255, 255), font=load_font(30, True), anchor="mm")

    # 9. RATHAUS WILDECK * OBERSUHL (4..1016, 784..1016)
    dr.rectangle([4, 784, 1016, 1016], fill=(32, 68, 56), outline=(244, 220, 138), width=8)
    dr.text((510, 862), "RATHAUS WILDECK  *  OBERSUHL", fill=(255, 250, 238), font=load_font(46, True), anchor="mm")
    dr.text((510, 952), "EISENACHER STRASSE  *  WERRATAL", fill=(248, 218, 126), font=load_font(32, True), anchor="mm")

    # 10. WERK WINTERSHALL * WERRA POTASH VALLEY (1040..2040, 784..1016)
    dr.rectangle([1040, 784, 2040, 1016], fill=(22, 46, 76), outline=(248, 224, 118), width=8)
    dr.text((1540, 862), "WERK WINTERSHALL  *  HERINGEN", fill=(255, 252, 242), font=load_font(44, True), anchor="mm")
    dr.text((1540, 952), "WERRA-KALIREVIER  *  MONTE KALI", fill=(248, 218, 124), font=load_font(32, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w53_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_salt_texture()
    gen_potash_grid()
    gen_sign_atlas()
