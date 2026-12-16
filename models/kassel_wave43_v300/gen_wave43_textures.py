#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & clock atlas for Wave 43
(Kassel-Bugasee / Fuldaaue BUGA 1981, Kassel-Nordshausen 1257 Klosterkirche,
Hofgeismar-Huemme 1848 Carlsbahn RT1 Terminus & Ev. Kirche Huemme):
  - w43_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, crisp park/NVV/DB RT1/B 83 signs & red/gold clock!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave43_v300/textures"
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


def gen_sign_atlas():
    W, H = 2048, 1024
    img = Image.new("RGB", (W, H), (26, 30, 36))
    dr = ImageDraw.Draw(img)

    # 1. FULDAAUE * BUGASEE KASSEL * BUGA 1981 (4..820, 4..252)
    dr.rectangle([4, 4, 820, 252], fill=(22, 82, 62), outline=(242, 224, 152), width=8)
    dr.text((412, 84), "FULDAAUE  *  BUGASEE KASSEL", fill=(255, 252, 240), font=load_font(44, True), anchor="mm")
    dr.rectangle([28, 152, 792, 222], fill=(16, 54, 88))
    dr.text((410, 187), "STRANDBAD  *  SEGLERHEIM  *  BUGA 1981", fill=(250, 224, 118), font=load_font(30, True), anchor="mm")

    # 2. SEGLERHEIM / BOOTSHAUS FULDAAUE (844..1680, 4..252)
    dr.rectangle([844, 4, 1680, 252], fill=(20, 60, 104), outline=(244, 240, 228), width=8)
    dr.text((1262, 86), "SEGLERHEIM FULDAAUE", fill=(255, 252, 244), font=load_font(54, True), anchor="mm")
    dr.text((1262, 180), "BOOTSHAUS  *  GASTSTAETTE  *  SEEBLICK", fill=(246, 218, 128), font=load_font(31, True), anchor="mm")

    # 3. BRIGHT RED & GOLD SQUARE CLOCK (Ev. Kirche Huemme octagonal Fachwerk belfry, 1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(196, 30, 26), ring=(246, 212, 84), hand=(255, 232, 128))

    # 4. DB / NVV REGIOTRAM RT1 TERMINUS HOFGEISMAR-HUEMME (4..1016, 276..520)
    dr.rectangle([4, 276, 1016, 520], fill=(14, 52, 126), outline=(244, 246, 250), width=8)
    dr.rectangle([28, 304, 184, 408], fill=(22, 134, 62))
    dr.text((106, 356), "RT1", fill=(255, 255, 255), font=load_font(58, True), anchor="mm")
    dr.text((596, 356), "Hofgeismar-Huemme", fill=(255, 255, 255), font=load_font(54, True), anchor="mm")
    dr.rectangle([28, 434, 988, 496], fill=(14, 18, 26))
    dr.text((508, 465), "RegioTram RT1 Terminus  <->  Hofgeismar  *  Kassel Hbf", fill=(252, 198, 36), font=load_font(29, True), anchor="mm")

    # 5. YELLOW B 83 HOFGEISMAR / BAD KARLSHAFEN SIGN (1040..1680, 276..520)
    dr.rectangle([1040, 276, 1680, 520], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([1066, 304, 1184, 386], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((1125, 345), "83", fill=(20, 20, 20), font=load_font(52, True), anchor="mm")
    dr.text((1430, 345), "Hofgeismar <-", fill=(20, 20, 20), font=load_font(46, True), anchor="mm")
    dr.text((1360, 452), "Bad Karlshafen * Kassel ->", fill=(20, 20, 20), font=load_font(34, True), anchor="mm")

    # 6. BLACK & GOLD CLOCK (1848 Bahnhof Huemme / Village Clock, 1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(20, 22, 26), ring=(238, 202, 78), hand=(252, 226, 118))

    # 7. 1257 KLOSTERKIRCHE NORDSHAUSEN (4..820, 544..768)
    dr.rectangle([4, 544, 820, 768], fill=(82, 42, 30), outline=(242, 216, 136), width=8)
    dr.text((412, 620), "1257 KLOSTERKIRCHE", fill=(255, 248, 232), font=load_font(48, True), anchor="mm")
    dr.text((412, 706), "KASSEL-NORDSHAUSEN  *  AM KLOSTERHOF", fill=(246, 218, 128), font=load_font(28, True), anchor="mm")

    # 8. NVV BUS NORDSHAUSEN LINDE (844..1680, 544..768)
    dr.rectangle([844, 544, 1680, 768], fill=(16, 62, 134), outline=(246, 206, 34), width=8)
    dr.ellipse([872, 574, 976, 678], fill=(248, 206, 26), outline=(20, 112, 56), width=8)
    dr.text((924, 626), "H", fill=(20, 112, 56), font=load_font(62, True), anchor="mm")
    dr.text((1325, 626), "Nordshausen Linde", fill=(255, 255, 255), font=load_font(48, True), anchor="mm")
    dr.rectangle([870, 694, 1654, 746], fill=(14, 18, 26))
    dr.text((1262, 720), "NVV Bus 21 / 52  *  Korbacher Strasse", fill=(252, 194, 32), font=load_font(30, True), anchor="mm")

    # 9. BAHNHOF HUEMME * CARLSBAHN 1848 (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(54, 44, 34), outline=(242, 218, 146), width=8)
    dr.text((510, 868), "BAHNHOF HUEMME  *  1848", fill=(255, 248, 234), font=load_font(52, True), anchor="mm")
    dr.text((510, 956), "HISTORISCHE CARLSBAHN  *  GLEIS 1 / 2", fill=(248, 218, 124), font=load_font(32, True), anchor="mm")

    # 10. EV. KIRCHE HUEMME * HAUPTSTRASSE 67 (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(92, 34, 28), outline=(244, 218, 138), width=8)
    dr.text((1540, 868), "EV. KIRCHE HUEMME", fill=(255, 248, 236), font=load_font(52, True), anchor="mm")
    dr.text((1540, 956), "HAUPTSTRASSE 67  *  HOFGEISMAR-HUEMME", fill=(248, 218, 124), font=load_font(30, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w43_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
