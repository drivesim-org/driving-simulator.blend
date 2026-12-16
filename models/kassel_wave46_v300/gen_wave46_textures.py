#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & banner atlas for Wave 46
(1215 Krukenburg, Helmarshausen Ev. Kirche, 1415 Burg Ludwigstein,
1369 Schloss Berlepsch, 754m Hoher Meissner / Sender Hoher Meissner):
  - w46_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, crisp German castle/summit plaques & clock!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300/textures"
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

    # 1. KRUKENBURG 1215 (4..980, 4..240)
    dr.rectangle([4, 4, 980, 240], fill=(82, 42, 28), outline=(242, 214, 134), width=8)
    dr.text((492, 82), "KRUKENBURG  *  1215", fill=(255, 248, 232), font=load_font(58, True), anchor="mm")
    dr.text((492, 174), "ST. JOHANNES ROTUNDE  *  HELMARSHAUSEN", fill=(248, 218, 128), font=load_font(31, True), anchor="mm")

    # 2. EV. KIRCHE HELMARSHAUSEN (1004..1680, 4..240)
    dr.rectangle([1004, 4, 1680, 240], fill=(52, 46, 42), outline=(238, 214, 136), width=8)
    dr.text((1342, 82), "HELMARSHAUSEN", fill=(255, 248, 234), font=load_font(54, True), anchor="mm")
    dr.text((1342, 174), "EV. KIRCHE  *  POSTSTRASSE", fill=(248, 218, 126), font=load_font(32, True), anchor="mm")

    # 3. BLACK & GOLD TOWER CLOCK (1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(20, 22, 26), ring=(238, 202, 78), hand=(252, 226, 118))

    # 4. BURG LUDWIGSTEIN 1415 (4..980, 264..500)
    dr.rectangle([4, 264, 980, 500], fill=(116, 30, 26), outline=(246, 220, 140), width=8)
    dr.text((492, 344), "JUGENDBURG LUDWIGSTEIN", fill=(255, 248, 234), font=load_font(50, True), anchor="mm")
    dr.text((492, 434), "ERBAUT 1415  *  WERRATAL / B 27", fill=(250, 222, 130), font=load_font(34, True), anchor="mm")

    # 5. SCHLOSS BERLEPSCH 1369 (1004..1680, 264..500)
    dr.rectangle([1004, 264, 1680, 500], fill=(32, 48, 78), outline=(244, 216, 128), width=8)
    dr.text((1342, 344), "SCHLOSS BERLEPSCH", fill=(255, 250, 236), font=load_font(48, True), anchor="mm")
    dr.text((1342, 434), "1369  *  WITZENHAUSEN", fill=(248, 220, 128), font=load_font(34, True), anchor="mm")

    # 6. HESSIAN RED-WHITE CREST FLAG / BANNER (1704..2040, 364..700)
    dr.rectangle([1704, 364, 2040, 532], fill=(208, 30, 28))
    dr.rectangle([1704, 532, 2040, 700], fill=(246, 246, 244))
    dr.rectangle([1704, 364, 2040, 700], outline=(238, 202, 78), width=8)

    # 7. HOHER MEISSNER 754 m * SENDER HR (4..1220, 524..760)
    dr.rectangle([4, 524, 1220, 760], fill=(18, 66, 48), outline=(244, 224, 146), width=8)
    dr.text((612, 604), "HOHER MEISSNER  *  754 m", fill=(255, 252, 242), font=load_font(62, True), anchor="mm")
    dr.rectangle([28, 672, 1196, 736], fill=(16, 48, 92))
    dr.text((612, 704), "HESSISCHER RUNDFUNK  *  SENDER HOHER MEISSNER", fill=(252, 222, 118), font=load_font(33, True), anchor="mm")

    # 8. BERGGASTHOF HOHER MEISSNER (1244..1680, 524..760)
    dr.rectangle([1244, 524, 1680, 760], fill=(78, 46, 26), outline=(242, 220, 146), width=8)
    dr.text((1462, 604), "BERGGASTHOF", fill=(255, 250, 238), font=load_font(44, True), anchor="mm")
    dr.text((1462, 694), "FRAU-HOLLE-LAND", fill=(248, 218, 126), font=load_font(30, True), anchor="mm")

    # 9. YELLOW B 27 WITZENHAUSEN / ESCHWEGE SIGN (4..980, 784..1016)
    dr.rectangle([4, 784, 980, 1016], fill=(248, 204, 24), outline=(20, 20, 20), width=10)
    dr.rectangle([32, 812, 162, 896], fill=(248, 204, 24), outline=(20, 20, 20), width=6)
    dr.text((97, 854), "27", fill=(20, 20, 20), font=load_font(54, True), anchor="mm")
    dr.text((565, 854), "Witzenhausen <-", fill=(20, 20, 20), font=load_font(52, True), anchor="mm")
    dr.text((492, 956), "Burg Ludwigstein  *  Eschwege ->", fill=(20, 20, 20), font=load_font(36, True), anchor="mm")

    # 10. HISTORIC BENEDIKTINERABTEI HELMARSHAUSEN (1004..2040, 784..1016)
    dr.rectangle([1004, 784, 2040, 1016], fill=(96, 36, 28), outline=(244, 218, 138), width=8)
    dr.text((1522, 862), "HELMARSHAUSEN  *  DIEMELTAL", fill=(255, 248, 234), font=load_font(48, True), anchor="mm")
    dr.text((1522, 952), "HISTORISCHE ABTEISTADT  *  BAD KARLSHAFEN", fill=(248, 218, 126), font=load_font(30, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w46_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
