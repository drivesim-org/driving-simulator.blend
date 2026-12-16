#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & clock atlas for Wave 50
(Meissner-Abterode Ev. Kirche, 1145 Kloster Germerode, Ringgau-Netra 1555 Schloss Netra & Ev. Kirche,
Herleshausen Schloss Augustenau & Burgkirche on A 4):
  - w50_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, crisp German town/castle/B7/A4 signs & clocks!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave50_v300/textures"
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

    # 1. EV. KIRCHE ABTERODE * MEISSNER (4..820, 4..240)
    dr.rectangle([4, 4, 820, 240], fill=(76, 46, 30), outline=(242, 214, 134), width=8)
    dr.text((412, 82), "EV. KIRCHE ABTERODE", fill=(255, 248, 232), font=load_font(50, True), anchor="mm")
    dr.text((412, 174), "GEMEINDE MEISSNER  *  BEI DER KIRCHE", fill=(248, 218, 128), font=load_font(29, True), anchor="mm")

    # 2. KLOSTER GERMERODE 1145 (844..1680, 4..240)
    dr.rectangle([844, 4, 1680, 240], fill=(88, 38, 26), outline=(244, 218, 136), width=8)
    dr.text((1262, 82), "KLOSTER GERMERODE  *  1145", fill=(255, 248, 234), font=load_font(44, True), anchor="mm")
    dr.text((1262, 174), "ROMANISCHE KLOSTERKIRCHE  *  MEISSNER", fill=(248, 218, 126), font=load_font(29, True), anchor="mm")

    # 3. BLACK & GOLD TOWER CLOCK (Abterode, 1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(20, 22, 26), ring=(238, 202, 78), hand=(252, 226, 118))

    # 4. SCHLOSS NETRA 1555 (4..820, 264..500)
    dr.rectangle([4, 264, 820, 500], fill=(108, 32, 28), outline=(244, 220, 140), width=8)
    dr.text((412, 344), "SCHLOSS NETRA  *  1555", fill=(255, 248, 234), font=load_font(48, True), anchor="mm")
    dr.text((412, 434), "RINGGAU-NETRA  *  SCHLOSSSTRASSE 9", fill=(250, 222, 130), font=load_font(29, True), anchor="mm")

    # 5. EV. KIRCHE NETRA / RINGGAU (844..1680, 264..500)
    dr.rectangle([844, 264, 1680, 500], fill=(42, 54, 72), outline=(244, 218, 132), width=8)
    dr.text((1262, 344), "EV. KIRCHE NETRA", fill=(255, 250, 238), font=load_font(52, True), anchor="mm")
    dr.text((1262, 434), "KIRCHSTRASSE  *  GEMEINDE RINGGAU", fill=(248, 220, 128), font=load_font(30, True), anchor="mm")

    # 6. WHITE & BLACK CLOCK (Netra & Burgkirche Herleshausen, 1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(244, 244, 240), ring=(24, 26, 30), hand=(18, 20, 24))

    # 7. SCHLOSS AUGUSTENAU * HERLESHAUSEN (4..1016, 524..760)
    dr.rectangle([4, 524, 1016, 760], fill=(24, 54, 88), outline=(244, 220, 136), width=8)
    dr.text((510, 604), "SCHLOSS AUGUSTENAU", fill=(255, 252, 242), font=load_font(58, True), anchor="mm")
    dr.text((510, 696), "HERLESHAUSEN  *  BURGKIRCHE & SCHLOSSPARK", fill=(250, 222, 124), font=load_font(30, True), anchor="mm")

    # 8. AUTOBAHN A 4 HERLESHAUSEN / EISENACH BLUE SIGN (1040..1680, 524..760)
    dr.rectangle([1040, 524, 1680, 760], fill=(16, 74, 152), outline=(248, 248, 248), width=10)
    dr.rectangle([1072, 554, 1200, 636], fill=(16, 74, 152), outline=(248, 248, 248), width=6)
    dr.text((1136, 595), "A 4", fill=(255, 255, 255), font=load_font(48, True), anchor="mm")
    dr.text((1442, 595), "Herleshausen", fill=(255, 255, 255), font=load_font(46, True), anchor="mm")
    dr.text((1360, 698), "Kassel <-  *  Eisenach ->", fill=(255, 255, 255), font=load_font(34, True), anchor="mm")

    # 9. YELLOW B 7 RINGGAU-NETRA / WALDKAPPEL / EISENACH SIGN (4..980, 784..1016)
    dr.rectangle([4, 784, 980, 1016], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([32, 812, 148, 896], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((90, 854), "7", fill=(20, 20, 20), font=load_font(56, True), anchor="mm")
    dr.text((565, 854), "Waldkappel <-", fill=(20, 20, 20), font=load_font(52, True), anchor="mm")
    dr.text((492, 956), "Ringgau-Netra  *  Eisenach ->", fill=(20, 20, 20), font=load_font(36, True), anchor="mm")

    # 10. RATHAUS MEISSNER * ABTERODE (1004..2040, 784..1016)
    dr.rectangle([1004, 784, 2040, 1016], fill=(32, 74, 58), outline=(244, 220, 138), width=8)
    dr.text((1522, 862), "RATHAUS MEISSNER  *  ABTERODE", fill=(255, 250, 238), font=load_font(46, True), anchor="mm")
    dr.text((1522, 952), "FRAU-HOLLE-LAND  *  WERRA-MEISSNER-KREIS", fill=(248, 218, 126), font=load_font(30, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w50_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
