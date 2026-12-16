#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & clock atlas for Wave 36
(Habichtswald-Ehlen, Calden Village Core, Espenau-Hohenkirchen & Espenau-Moenchehof RT1):
  - w36_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, high-contrast German civic, highway & DB/RT1 signage + clocks!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300/textures"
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

    # 1. RATHAUS HABICHTSWALD * EHLEN (4..820, 4..252)
    dr.rectangle([4, 4, 820, 252], fill=(28, 62, 104), outline=(238, 212, 128), width=8)
    dr.text((412, 86), "RATHAUS HABICHTSWALD", fill=(255, 250, 238), font=load_font(50, True), anchor="mm")
    dr.text((412, 178), "ORTSTEIL EHLEN  *  BREITENBACHER STR. 1", fill=(246, 218, 128), font=load_font(30, True), anchor="mm")

    # 2. YELLOW GERMAN B 251 HIGHWAY SIGN (844..1680, 4..252)
    dr.rectangle([844, 4, 1680, 252], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([872, 34, 1030, 118], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((951, 76), "251", fill=(20, 20, 20), font=load_font(56, True), anchor="mm")
    dr.text((1350, 76), "Kassel * A 44 ->", fill=(20, 20, 20), font=load_font(52, True), anchor="mm")
    dr.text((1262, 182), "<- Wolfhagen  *  Zierenberg  *  Ehlen", fill=(20, 20, 20), font=load_font(36, True), anchor="mm")

    # 3. WHITE & BLACK CLOCK (Johanneskirche Calden, ref_calden_kirche.jpg, 1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(244, 242, 236), ring=(42, 42, 46), hand=(24, 24, 28))

    # 4. RATHAUS CALDEN * HOLLAENDISCHE STRASSE (4..820, 276..520)
    dr.rectangle([4, 276, 820, 520], fill=(126, 28, 26), outline=(240, 212, 132), width=8)
    dr.text((412, 354), "RATHAUS  CALDEN", fill=(255, 248, 232), font=load_font(56, True), anchor="mm")
    dr.text((412, 444), "HOLLAENDISCHE STR.  *  SCHLOSS WILHELMSTHAL", fill=(246, 218, 128), font=load_font(26, True), anchor="mm")

    # 5. YELLOW GERMAN B 7 HIGHWAY SIGN (844..1680, 276..520)
    dr.rectangle([844, 276, 1680, 520], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([872, 306, 992, 390], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((932, 348), "7", fill=(20, 20, 20), font=load_font(58, True), anchor="mm")
    dr.text((1340, 348), "Flughafen KSF <-", fill=(20, 20, 20), font=load_font(50, True), anchor="mm")
    dr.text((1262, 454), "Calden  *  Espenau  *  Kassel ->", fill=(20, 20, 20), font=load_font(38, True), anchor="mm")

    # 6. BLACK & GOLD CLOCK (Ehlen / Hohenkirchen, 1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(22, 24, 28), ring=(238, 204, 82), hand=(252, 226, 118))

    # 7. DB / RT1 BAHNHOF ESPENAU-MOENCHEHOF (4..1016, 544..768)
    dr.rectangle([4, 544, 1016, 768], fill=(14, 52, 122), outline=(248, 250, 252), width=8)
    dr.text((510, 620), "Espenau-Moenchehof", fill=(255, 255, 255), font=load_font(62, True), anchor="mm")
    dr.rectangle([36, 690, 984, 748], fill=(14, 18, 26))
    dr.text((510, 719), "RT1  Hofgeismar / Huemme  <->  Kassel Hbf", fill=(252, 194, 32), font=load_font(32, True), anchor="mm")

    # 8. DB PLATFORM SIGN GLEIS 1 / 3 (1040..1680, 544..768)
    dr.rectangle([1040, 544, 1680, 768], fill=(14, 52, 122), outline=(248, 250, 252), width=8)
    dr.text((1205, 656), "Gleis 1 / 3", fill=(255, 255, 255), font=load_font(52, True), anchor="mm")
    dr.text((1515, 616), "Richtung", fill=(214, 228, 248), font=load_font(34, True), anchor="mm")
    dr.text((1515, 690), "Kassel / Huemme", fill=(255, 255, 255), font=load_font(32, True), anchor="mm")

    # 9. RATHAUS ESPENAU (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(28, 72, 62), outline=(240, 214, 132), width=8)
    dr.text((510, 868), "RATHAUS  ESPENAU", fill=(255, 250, 238), font=load_font(60, True), anchor="mm")
    dr.text((510, 956), "GEMEINDE ESPENAU  *  HOHENKIRCHEN / MOENCHEHOF", fill=(246, 218, 128), font=load_font(28, True), anchor="mm")

    # 10. EV. KIRCHE HOHENKIRCHEN (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(78, 56, 36), outline=(242, 218, 146), width=8)
    dr.text((1540, 868), "EV. KIRCHE HOHENKIRCHEN", fill=(255, 248, 234), font=load_font(54, True), anchor="mm")
    dr.text((1540, 956), "ESPENAU  *  HISTORISCHE WEHRKIRCHE", fill=(246, 218, 128), font=load_font(34, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w36_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
