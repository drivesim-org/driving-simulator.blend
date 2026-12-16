#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & clock atlas for Wave 33
(Baunatal-Hertingshausen, Niedenstein & 1931 Hessenturm, Liebenau Diemel Castle):
  - w33_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, crisp high-contrast German signage + church clocks!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave33_v300/textures"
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

    # 1. BUERGERHAUS HERTINGSHAUSEN (4..820, 4..252)
    dr.rectangle([4, 4, 820, 252], fill=(28, 62, 104), outline=(238, 212, 128), width=8)
    dr.text((412, 86), "BUERGERHAUS", fill=(255, 250, 238), font=load_font(56, True), anchor="mm")
    dr.text((412, 178), "BAUNATAL-HERTINGSHAUSEN", fill=(246, 218, 128), font=load_font(38, True), anchor="mm")

    # 2. NVV BUS STOP HERTINGSHAUSEN KIRCHE (844..1680, 4..252)
    dr.rectangle([844, 4, 1680, 252], fill=(246, 206, 28), outline=(18, 102, 54), width=10)
    dr.ellipse([874, 34, 1022, 182], fill=(246, 206, 28), outline=(18, 102, 54), width=10)
    dr.text((948, 108), "H", fill=(18, 102, 54), font=load_font(94, True), anchor="mm")
    dr.text((1346, 86), "Hertingshausen Kirche", fill=(18, 26, 34), font=load_font(48, True), anchor="mm")
    dr.rectangle([1048, 152, 1652, 224], fill=(18, 56, 118))
    dr.text((1350, 188), "NVV  Bus 51 / 61  Baunatal <-> Kassel", fill=(255, 255, 255), font=load_font(28, True), anchor="mm")

    # 3. BLACK & GOLD CLOCK (Elisabethkirche Hertingshausen, 1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(22, 24, 28), ring=(238, 204, 82), hand=(252, 226, 118))

    # 4. HESSENTURM 1931 * NIEDENSTEINER KOPF 475m (4..1016, 276..520)
    dr.rectangle([4, 276, 1016, 520], fill=(74, 52, 34), outline=(242, 224, 168), width=8)
    dr.text((510, 354), "HESSENTURM  1931", fill=(255, 250, 236), font=load_font(62, True), anchor="mm")
    dr.text((510, 444), "NIEDENSTEINER KOPF  *  475 m NN", fill=(246, 218, 128), font=load_font(38, True), anchor="mm")

    # 5. RATHAUS NIEDENSTEIN * CHATTENGAU (1040..1680, 276..520)
    dr.rectangle([1040, 276, 1680, 520], fill=(126, 28, 26), outline=(240, 212, 132), width=8)
    dr.text((1360, 354), "RATHAUS", fill=(255, 248, 232), font=load_font(58, True), anchor="mm")
    dr.text((1360, 444), "NIEDENSTEIN * CHATTENGAU", fill=(246, 218, 128), font=load_font(32, True), anchor="mm")

    # 6. BLUE & GOLD CLOCK (Niedenstein & Liebenau churches, 1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(24, 72, 152), ring=(238, 204, 82), hand=(252, 226, 118))

    # 7. RATSKELLER NIEDENSTEIN (4..820, 544..768)
    dr.rectangle([4, 544, 820, 768], fill=(96, 66, 38), outline=(238, 208, 118), width=8)
    dr.text((412, 622), "RATSKELLER  NIEDENSTEIN", fill=(255, 248, 232), font=load_font(48, True), anchor="mm")
    dr.text((412, 708), "HISTORISCHES FACHWERK * HAUPTSTRASSE", fill=(246, 218, 128), font=load_font(28, True), anchor="mm")

    # 8. ELISABETHKIRCHE HERTINGSHAUSEN (844..1680, 544..768)
    dr.rectangle([844, 544, 1680, 768], fill=(56, 46, 40), outline=(236, 212, 146), width=8)
    dr.text((1262, 622), "EV. ELISABETHKIRCHE", fill=(255, 248, 232), font=load_font(54, True), anchor="mm")
    dr.text((1262, 708), "BAUNATAL-HERTINGSHAUSEN", fill=(242, 216, 132), font=load_font(36, True), anchor="mm")

    # 9. AUF DER BURG * SCHLOSS LIEBENAU (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(134, 48, 30), outline=(242, 218, 142), width=8)
    dr.text((510, 868), "BURG & SCHLOSS LIEBENAU", fill=(255, 248, 234), font=load_font(58, True), anchor="mm")
    dr.text((510, 956), "AUF DER BURG 1  *  DIEMELTAL", fill=(248, 222, 134), font=load_font(36, True), anchor="mm")

    # 10. RATHAUS LIEBENAU * DIEMELTAL (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(28, 56, 92), outline=(240, 212, 132), width=8)
    dr.text((1540, 868), "RATHAUS  LIEBENAU", fill=(255, 248, 232), font=load_font(60, True), anchor="mm")
    dr.text((1540, 956), "STADT LIEBENAU  *  KIRCHPLATZ / B 83", fill=(246, 218, 128), font=load_font(36, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w33_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
