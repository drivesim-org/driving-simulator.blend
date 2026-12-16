#!/usr/bin/env python3
"""
Generate crisp 2048x1024 signage & clock atlas for Wave 31 (Volkmarsen, Kugelsburg, Immenhausen, Borken):
  - w31_sign_atlas.png (2048x1024 PNG -- zero Cyrillic, crisp high-contrast German signage + church clocks!)
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave31_v300/textures"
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

    # 1. RATHAUS VOLKMARSEN (4..820, 4..252)
    dr.rectangle([4, 4, 820, 252], fill=(122, 26, 24), outline=(238, 206, 118), width=8)
    dr.text((412, 88), "RATHAUS  VOLKMARSEN", fill=(255, 248, 232), font=load_font(54, True), anchor="mm")
    dr.text((412, 182), "KUGELSBURGSTADT  *  MARKTPLATZ", fill=(246, 218, 128), font=load_font(32, True), anchor="mm")

    # 2. RT4 BAHNHOF VOLKMARSEN (844..1680, 4..252)
    dr.rectangle([844, 4, 1680, 252], fill=(14, 54, 124), outline=(248, 250, 252), width=8)
    dr.text((1262, 86), "Volkmarsen", fill=(255, 255, 255), font=load_font(68, True), anchor="mm")
    dr.rectangle([872, 166, 1652, 228], fill=(14, 18, 26))
    dr.text((1262, 197), "RT4  Wolfhagen  <->  Kassel Hbf", fill=(252, 194, 32), font=load_font(34, True), anchor="mm")

    # 3. BLUE & GOLD VOLKMARSEN CLOCK (1704..2040, 4..340)
    draw_clock(dr, 1704, 4, 2040, 340, bg=(24, 72, 152), ring=(238, 204, 82), hand=(252, 226, 118))

    # 4. GLASMUSEUM IMMENHAUSEN (4..1016, 276..520)
    dr.rectangle([4, 276, 1016, 520], fill=(18, 86, 108), outline=(232, 242, 248), width=8)
    dr.text((510, 356), "GLASMUSEUM  IMMENHAUSEN", fill=(255, 255, 255), font=load_font(54, True), anchor="mm")
    dr.text((510, 446), "GLASHUETTE  SUESSMUTH  *  AM BAHNHOF", fill=(204, 238, 248), font=load_font(34, True), anchor="mm")

    # 5. RT1 BAHNHOF IMMENHAUSEN (1040..1680, 276..520)
    dr.rectangle([1040, 276, 1680, 520], fill=(14, 54, 124), outline=(248, 250, 252), width=8)
    dr.text((1360, 356), "Immenhausen", fill=(255, 255, 255), font=load_font(60, True), anchor="mm")
    dr.rectangle([1066, 434, 1654, 496], fill=(14, 18, 26))
    dr.text((1360, 465), "RT1  Hofgeismar <-> Kassel", fill=(252, 194, 32), font=load_font(32, True), anchor="mm")

    # 6. WHITE & GOLD BORKEN CLOCK (1704..2040, 364..700)
    draw_clock(dr, 1704, 364, 2040, 700, bg=(242, 238, 228), ring=(52, 54, 60), hand=(212, 164, 32))

    # 7. RATHAUS IMMENHAUSEN (4..820, 544..768)
    dr.rectangle([4, 544, 820, 768], fill=(34, 56, 86), outline=(238, 206, 98), width=8)
    dr.text((412, 622), "RATHAUS  IMMENHAUSEN", fill=(255, 250, 238), font=load_font(52, True), anchor="mm")
    dr.text((412, 708), "GLASMACHERSTADT  *  ST. GEORG", fill=(244, 214, 108), font=load_font(32, True), anchor="mm")

    # 8. KUGELSBURG 1200 CASTLE SIGN (844..1680, 544..768)
    dr.rectangle([844, 544, 1680, 768], fill=(96, 72, 48), outline=(238, 212, 146), width=8)
    dr.text((1262, 622), "KUGELSBURG  1200", fill=(255, 248, 232), font=load_font(62, True), anchor="mm")
    dr.text((1262, 708), "BURGRUINE  *  VOLKMARSEN", fill=(246, 218, 128), font=load_font(36, True), anchor="mm")

    # 9. HESSISCHES BRAUNKOHLE BERGBAUMUSEUM BORKEN (4..1016, 792..1016)
    dr.rectangle([4, 792, 1016, 1016], fill=(42, 46, 52), outline=(238, 186, 36), width=8)
    dr.text((510, 868), "BERGBAUMUSEUM  BORKEN", fill=(255, 250, 238), font=load_font(58, True), anchor="mm")
    dr.text((510, 956), "HESSISCHES BRAUNKOHLE BERGBAUMUSEUM", fill=(246, 198, 44), font=load_font(32, True), anchor="mm")

    # 10. RATHAUS BORKEN (HESSEN) (1040..2040, 792..1016)
    dr.rectangle([1040, 792, 2040, 1016], fill=(126, 28, 26), outline=(240, 212, 132), width=8)
    dr.text((1540, 868), "RATHAUS  BORKEN (HESSEN)", fill=(255, 248, 232), font=load_font(56, True), anchor="mm")
    dr.text((1540, 956), "HISTORISCHER MARKTPLATZ  *  STADTKIRCHE", fill=(246, 218, 128), font=load_font(34, True), anchor="mm")

    out = os.path.join(TEX_DIR, "w31_sign_atlas.png")
    img.save(out, "PNG", optimize=True)
    print(f"[TEX] Saved {out} ({os.path.getsize(out)/1024:.1f} KB)")


if __name__ == "__main__":
    gen_sign_atlas()
