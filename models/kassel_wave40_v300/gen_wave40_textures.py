#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & clock atlas for Wave 40
(Kassel-Bettenhausen Marienkirche / Tram 4 & 8, Kaufungen-Niederkaufungen Kirche & Tram 4 Bahnhof,
Lohfelden-Vollmarshausen 1839 Bromeis Church):
  - w40_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, KVG Tram 4/8 signs, B 7, red/black/gold church clocks!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave40_v300/textures"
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

    # 1. KVG TRAM 4 / 8 LEIPZIGER PLATZ BETTENHAUSEN (4..820, 4..252)
    dr.rectangle([4, 4, 820, 252], fill=(16, 62, 134), outline=(246, 206, 34), width=8)
    dr.rectangle([28, 32, 136, 136], fill=(224, 34, 34))
    dr.text((82, 84), "4", fill=(255, 255, 255), font=load_font(68, True), anchor="mm")
    dr.rectangle([152, 32, 260, 136], fill=(28, 140, 72))
    dr.text((206, 84), "8", fill=(255, 255, 255), font=load_font(68, True), anchor="mm")
    dr.text((536, 84), "Leipziger Platz", fill=(255, 255, 255), font=load_font(54, True), anchor="mm")
    dr.rectangle([28, 162, 792, 224], fill=(14, 18, 26))
    dr.text((410, 193), "Kassel-Bettenhausen  *  KVG Tram 4 / 8", fill=(252, 194, 32), font=load_font(32, True), anchor="mm")

    # 2. EV. MARIENKIRCHE BETTENHAUSEN (844..1680, 4..252)
    dr.rectangle([844, 4, 1680, 252], fill=(56, 48, 44), outline=(238, 212, 136), width=8)
    dr.text((1262, 86), "EV. MARIENKIRCHE", fill=(255, 248, 234), font=load_font(58, True), anchor="mm")
    dr.text((1262, 180), "KASSEL-BETTENHAUSEN  *  KIRCHGASSE", fill=(246, 218, 128), font=load_font(32, True), anchor="mm")

    # 3. BRIGHT RED & GOLD SQUARE CLOCK (Ev. Kirche Niederkaufungen & Marienkirche, 1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(196, 30, 26), ring=(246, 212, 84), hand=(255, 232, 128))

    # 4. KVG TRAM 4 NIEDERKAUFUNGEN BAHNHOF (4..1016, 276..520)
    dr.rectangle([4, 276, 1016, 520], fill=(16, 62, 134), outline=(246, 206, 34), width=8)
    dr.rectangle([28, 304, 140, 408], fill=(224, 34, 34))
    dr.text((84, 356), "4", fill=(255, 255, 255), font=load_font(68, True), anchor="mm")
    dr.text((575, 356), "Niederkaufungen Bahnhof", fill=(255, 255, 255), font=load_font(52, True), anchor="mm")
    dr.rectangle([28, 434, 988, 496], fill=(14, 18, 26))
    dr.text((508, 465), "Tram 4  Kassel Koenigsplatz <-> Hess. Lichtenau", fill=(252, 194, 32), font=load_font(32, True), anchor="mm")

    # 5. YELLOW B 7 KAUFUNGEN / KASSEL HIGHWAY SIGN (1040..1680, 276..520)
    dr.rectangle([1040, 276, 1680, 520], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([1066, 304, 1172, 386], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((1119, 345), "7", fill=(20, 20, 20), font=load_font(54, True), anchor="mm")
    dr.text((1425, 345), "Kassel <-", fill=(20, 20, 20), font=load_font(54, True), anchor="mm")
    dr.text((1360, 452), "Kaufungen * Helsa ->", fill=(20, 20, 20), font=load_font(38, True), anchor="mm")

    # 6. BLACK & GOLD CLOCK (1839 Ev. Kirche Vollmarshausen, ref_kirche_vollmarshausen.jpg, 1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(20, 22, 26), ring=(238, 202, 78), hand=(252, 226, 118))

    # 7. EV. KIRCHE NIEDERKAUFUNGEN (4..820, 544..768)
    dr.rectangle([4, 544, 820, 768], fill=(116, 46, 26), outline=(242, 216, 136), width=8)
    dr.text((412, 620), "EV. KIRCHE NIEDERKAUFUNGEN", fill=(255, 248, 232), font=load_font(38, True), anchor="mm")
    dr.text((412, 706), "HISTORISCHER KIRCHPLATZ  *  LOSSETAL", fill=(246, 218, 128), font=load_font(28, True), anchor="mm")

    # 8. EV. KIRCHE VOLLMARSHAUSEN 1839 (844..1680, 544..768)
    dr.rectangle([844, 544, 1680, 768], fill=(34, 56, 86), outline=(240, 214, 132), width=8)
    dr.text((1262, 620), "EV. KIRCHE VOLLMARSHAUSEN", fill=(255, 248, 232), font=load_font(42, True), anchor="mm")
    dr.text((1262, 706), "J. C. BROMEIS  *  ERBAUT 1839  *  LOHFELDEN", fill=(246, 218, 128), font=load_font(28, True), anchor="mm")

    # 9. LEIPZIGER STRASSE RETAIL / BAECKEREI / APOTHEKE (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(142, 30, 28), outline=(248, 236, 198), width=8)
    dr.text((510, 868), "BAECKEREI  *  CAFE  *  APOTHEKE", fill=(255, 250, 240), font=load_font(48, True), anchor="mm")
    dr.text((510, 956), "LEIPZIGER STRASSE  *  KASSEL-BETTENHAUSEN", fill=(252, 218, 122), font=load_font(30, True), anchor="mm")

    # 10. GEMEINDE LOHFELDEN - VOLLMARSHAUSEN (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(28, 72, 58), outline=(240, 214, 132), width=8)
    dr.text((1540, 868), "VOLLMARSHAUSEN  *  LOHFELDEN", fill=(255, 250, 238), font=load_font(46, True), anchor="mm")
    dr.text((1540, 956), "SOEHRE-TOR  *  KASSELER STRASSE / A 7", fill=(246, 218, 128), font=load_font(32, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w40_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
