#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate crisp baseline JPEG sign & architectural texture atlases (0 progressive SOF2,
0 WebP, 0 literal Cyrillic in source) for the 4 DriveSim 3.0.0 Ural & Western Siberia
landmarks and regional style kit. Authentic Russian GOST Cyrillic text is encoded via
ASCII Unicode escapes (\\u04xx) and rendered with DejaVuSans-Bold.
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ural_siberia_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(img, name, quality=86):
    out = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(out, "JPEG", quality=quality, progressive=False, optimize=False)
    print(f"[TEX] {name:32s} {img.size[0]}x{img.size[1]} ({os.path.getsize(out) / 1024:.1f} KB)")


def _font(sz, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) * 0.5, y0 + (y1 - y0 - th) * 0.5 - bb[1] * 0.4), text, font=font, fill=fill)


def draw_down_arrow(dr, cx, y0, y1, color=(252, 252, 252), shaft_w=14, head_w=34, head_h=24):
    ym = y1 - head_h
    dr.rectangle([cx - shaft_w // 2, y0, cx + shaft_w // 2, ym], fill=color)
    dr.polygon([(cx - head_w // 2, ym), (cx + head_w // 2, ym), (cx, y1)], fill=color)


def draw_left_arrow(dr, x0, x1, cy, color=(252, 252, 252)):
    xm = x0 + 26
    dr.polygon([(x0, cy), (xm, cy - 20), (xm, cy + 20)], fill=color)
    dr.rectangle([xm, cy - 8, x1, cy + 8], fill=color)


def draw_right_arrow(dr, x0, x1, cy, color=(252, 252, 252)):
    xm = x1 - 26
    dr.polygon([(x1, cy), (xm, cy - 20), (xm, cy + 20)], fill=color)
    dr.rectangle([x0, cy - 8, xm, cy + 8], fill=color)


def make_obelisk_atlas():
    """
    1024x1024 atlas for ru_ural_europe_asia_obelisk.glb:
      Top-left  (u=0..0.5, v=0.5..1.0): EVROPA dark burgundy granite plaque
      Top-right (u=0.5..1.0, v=0.5..1.0): AZIYA dark burgundy granite plaque
      Bot-left  (u=0..0.5, v=0..0.5): Blue GOST P242/E22 highway direction board
      Bot-right (u=0.5..1.0, v=0..0.5): Brown GOST 6.11 tourist monument board
    """
    im = Image.new("RGB", (1024, 1024), (24, 24, 28))
    dr = ImageDraw.Draw(im)
    rng = random.Random(242)

    # Granite speckle backdrop for top half (y=0..511)
    for y in range(0, 512, 2):
        for x in range(0, 1024, 2):
            v = rng.randint(-12, 12)
            col = (max(0, 46 + v), max(0, 26 + v // 2), max(0, 28 + v // 2))
            dr.rectangle([x, y, x + 1, y + 1], fill=col)

    # Top-left: EVROPA plaque
    dr.rectangle([16, 16, 496, 496], outline=(218, 184, 106), width=10)
    dr.rectangle([30, 30, 482, 482], outline=(168, 134, 72), width=3)
    draw_centered(dr, (30, 80, 482, 230), "\u0415\u0412\u0420\u041e\u041f\u0410", _font(84, True), (244, 212, 126))
    draw_centered(dr, (30, 235, 482, 315), "EUROPE", _font(44, True), (232, 214, 168))
    dr.line([(96, 336), (416, 336)], fill=(214, 180, 104), width=4)
    draw_centered(dr, (30, 355, 482, 415), "56\u00b049'55\" N  60\u00b021'13\" E", _font(26, False), (222, 208, 182))
    draw_centered(dr, (30, 415, 482, 468), "P242 • 17 KM", _font(28, True), (240, 206, 122))

    # Top-right: AZIYA plaque
    dr.rectangle([528, 16, 1008, 496], outline=(218, 184, 106), width=10)
    dr.rectangle([542, 30, 994, 482], outline=(168, 134, 72), width=3)
    draw_centered(dr, (542, 80, 994, 230), "\u0410\u0417\u0418\u042f", _font(90, True), (244, 212, 126))
    draw_centered(dr, (542, 235, 994, 315), "ASIA", _font(48, True), (232, 214, 168))
    dr.line([(608, 336), (928, 336)], fill=(214, 180, 104), width=4)
    draw_centered(dr, (542, 355, 994, 415), "\u0423\u0420\u0410\u041b • \u0421\u0418\u0411\u0418\u0420\u042c", _font(28, True), (222, 208, 182))
    draw_centered(dr, (542, 415, 994, 468), "URAL • SIBERIA", _font(26, False), (240, 206, 122))

    # Bottom-left (y=512..1023, x=0..511): Russian GOST Blue Highway Direction Board (P242 / E22)
    dr.rectangle([0, 512, 511, 1023], fill=(15, 84, 168))
    dr.rounded_rectangle([12, 524, 499, 1011], radius=20, outline=(248, 250, 252), width=10)
    # Route shields row
    dr.rounded_rectangle([36, 550, 170, 616], radius=10, fill=(14, 78, 158), outline=(250, 250, 250), width=5)
    draw_centered(dr, (36, 550, 170, 616), "\u0420242", _font(36, True), (255, 255, 255))
    dr.rounded_rectangle([190, 550, 314, 616], radius=10, fill=(18, 122, 64), outline=(250, 250, 250), width=5)
    draw_centered(dr, (190, 550, 314, 616), "E22", _font(36, True), (255, 255, 255))
    draw_centered(dr, (324, 550, 488, 616), "17 \u043a\u043c", _font(34, True), (252, 232, 118))

    # Direction 1: Yekaterinburg / Tyumen (East ->)
    dr.line([(28, 640), (484, 640)], fill=(235, 240, 248), width=4)
    dr.text((38, 658), "\u0415\u041a\u0410\u0422\u0415\u0420\u0418\u041d\u0411\u0423\u0420\u0413", font=_font(33, True), fill=(255, 255, 255))
    dr.text((38, 700), "YEKATERINBURG  17", font=_font(24, False), fill=(224, 236, 250))
    dr.text((38, 738), "\u0422\u042e\u041c\u0415\u041d\u042c 342 • \u041e\u041c\u0421\u041a 968", font=_font(23, True), fill=(238, 244, 252))
    draw_right_arrow(dr, 412, 476, 696)

    # Direction 2: Perm (West <-)
    dr.line([(28, 798), (484, 798)], fill=(235, 240, 248), width=4)
    draw_left_arrow(dr, 38, 102, 856)
    dr.text((120, 818), "\u041f\u0415\u0420\u041c\u042c  345", font=_font(35, True), fill=(255, 255, 255))
    dr.text((120, 864), "PERM • KAZAN", font=_font(25, False), fill=(224, 236, 250))
    dr.text((38, 932), "\u041f\u0410\u0420\u041a\u041e\u0412\u041a\u0410 / LAYBY  100 \u043c", font=_font(24, True), fill=(252, 234, 128))

    # Bottom-right (y=512..1023, x=512..1023): Brown GOST Tourist Heritage Board
    dr.rectangle([512, 512, 1023, 1023], fill=(104, 64, 34))
    dr.rounded_rectangle([524, 524, 1011, 1011], radius=20, outline=(248, 244, 236), width=10)
    draw_centered(dr, (536, 554, 1000, 624), "\u0413\u0420\u0410\u041d\u0418\u0426\u0410", _font(44, True), (255, 250, 236))
    draw_centered(dr, (536, 630, 1000, 712), "\u0415\u0412\u0420\u041e\u041f\u0410 \u2014 \u0410\u0417\u0418\u042f", _font(42, True), (252, 224, 128))
    dr.line([(570, 734), (966, 734)], fill=(244, 236, 218), width=4)
    draw_centered(dr, (536, 756, 1000, 822), "EUROPE \u2014 ASIA BORDER", _font(30, True), (252, 248, 240))
    draw_centered(dr, (536, 828, 1000, 886), "\u041d\u041e\u0412\u041e-\u041c\u041e\u0421\u041a\u041e\u0412\u0421\u041a\u0418\u0419 \u0422\u0420\u0410\u041a\u0422", _font(24, True), (238, 228, 210))
    draw_centered(dr, (536, 896, 1000, 960), "URAL WATERSHED • 17 KM", _font(25, False), (232, 220, 198))

    save_jpg(im, "obelisk_signs_atlas.jpg", 88)


def make_yekaterinburg_atlas():
    """
    1024x1024 atlas for ru_yekaterinburg_iset_plotinka.glb:
      Top-left  (u=0..0.5, v=0.5..1.0): Iset Tower bronze/champagne fluted curtain wall glass
      Top-right (u=0.5..1.0, v=0.5..1.0): Vysotsky blue-silver reflective skyscraper glass grid
      Bot-left  (u=0..0.5, v=0..0.5): Vysotsky podium & crown illuminated signage
      Bot-right (u=0.5..1.0, v=0..0.5): Plotinka 1723 bronze heritage & Iset Tower signage
    """
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)
    rng = random.Random(66)

    # Top-left: Iset Tower warm bronze-champagne glass + dark mullions
    dr.rectangle([0, 0, 511, 511], fill=(54, 48, 42))
    rows, cols = 16, 8
    cw, ch = 512 // cols, 512 // rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            lit = rng.random() < 0.24
            if lit:
                gl = (146 + rng.randint(-12, 14), 124 + rng.randint(-10, 12), 92 + rng.randint(-10, 10))
            else:
                gl = (66 + rng.randint(-10, 12), 68 + rng.randint(-10, 12), 70 + rng.randint(-10, 12))
            dr.rectangle([x0 + 3, y0 + 5, x0 + cw - 4, y0 + ch - 2], fill=gl)
            # Champagne aluminum spandrel band
            dr.rectangle([x0, y0, x0 + cw - 1, y0 + 5], fill=(92, 78, 60))
            # Vertical bronze fin
            dr.rectangle([x0, y0, x0 + 3, y0 + ch - 1], fill=(128, 108, 82))

    # Top-right: Vysotsky cool sky-blue reflective glass curtain wall
    dr.rectangle([512, 0, 1023, 511], fill=(42, 62, 82))
    for r in range(rows):
        for c in range(cols):
            x0, y0 = 512 + c * cw, r * ch
            grad = int(28 * (1.0 - r / rows))
            lit = rng.random() < 0.20
            if lit:
                gl = (138 + grad // 2, 168 + grad // 2, 192 + grad // 3)
            else:
                gl = (76 + grad + rng.randint(-8, 8), 116 + grad + rng.randint(-8, 8), 148 + grad + rng.randint(-8, 8))
            dr.rectangle([x0 + 2, y0 + 5, x0 + cw - 3, y0 + ch - 2], fill=gl)
            # Silver aluminum horizontal transoms & mullions
            dr.rectangle([x0, y0, x0 + cw - 1, y0 + 5], fill=(142, 154, 166))
            dr.rectangle([x0, y0, x0 + 2, y0 + ch - 1], fill=(154, 166, 178))

    # Bottom-left: Vysotsky signage panel
    dr.rectangle([0, 512, 511, 1023], fill=(32, 46, 62))
    dr.rectangle([12, 524, 499, 760], fill=(28, 42, 58), outline=(196, 208, 220), width=6)
    draw_centered(dr, (20, 540, 492, 675), "\u0412\u044b\u0441\u043e\u0446\u043a\u0438\u0439", _font(74, True), (246, 250, 255))
    draw_centered(dr, (20, 680, 492, 744), "VYSOTSKY • 188.3 m", _font(28, True), (192, 214, 236))

    # Lower half of bot-left: Iset Tower signage
    dr.rectangle([12, 778, 499, 1011], fill=(42, 34, 28), outline=(212, 178, 114), width=6)
    draw_centered(dr, (20, 800, 492, 916), "\u0411\u0410\u0428\u041d\u042f \u0418\u0421\u0415\u0422\u042c", _font(48, True), (244, 216, 150))
    draw_centered(dr, (20, 922, 492, 990), "ISET TOWER • 209 m • YEKATERINBURG", _font(18, True), (222, 206, 178))

    # Bottom-right: Plotinka 1723 historic Ural embankment bronze plaque + Sevastyanov window motif
    dr.rectangle([512, 512, 1023, 1023], fill=(44, 72, 64))
    dr.rectangle([528, 528, 1007, 760], fill=(56, 44, 32), outline=(216, 182, 108), width=8)
    draw_centered(dr, (536, 546, 1000, 622), "\u041f\u041b\u041e\u0422\u0418\u041d\u041a\u0410 • 1723", _font(38, True), (248, 222, 140))
    draw_centered(dr, (536, 626, 1000, 686), "\u0415\u041a\u0410\u0422\u0415\u0420\u0418\u041d\u0411\u0423\u0420\u0413 • \u0440. \u0418\u0421\u0415\u0422\u042c", _font(27, True), (236, 224, 198))
    draw_centered(dr, (536, 690, 1000, 744), "HISTORIC SQUARE • ISET RIVER DAM", _font(21, False), (220, 208, 184))

    # Historic Sevastyanov-inspired mint-teal & white neoclassical facade band (y=776..1011)
    dr.rectangle([520, 776, 1015, 1015], fill=(64, 152, 134))
    for k in range(5):
        wx = 540 + k * 94
        dr.rounded_rectangle([wx, 804, wx + 62, 962], radius=24, fill=(38, 54, 68), outline=(248, 246, 240), width=8)
        dr.line([(wx + 31, 808), (wx + 31, 958)], fill=(244, 242, 236), width=4)
        dr.line([(wx + 4, 882), (wx + 58, 882)], fill=(244, 242, 236), width=4)
    dr.rectangle([520, 976, 1015, 1015], fill=(242, 238, 230))

    save_jpg(im, "yekaterinburg_atlas.jpg", 88)


def make_omsk_atlas():
    """
    1024x1024 atlas for ru_omsk_uspensky_metrobridge.glb:
      Top-left  (u=0..0.5, v=0.5..1.0): Omsk Dormition Cathedral ornate brick/white frieze & arched diamond lattice window
      Top-right (u=0.5..1.0, v=0.5..1.0): Turquoise diamond-scale cupola tile with gold Orthodox stars
      Bot-left  (u=0..0.5, v=0..0.5): Metro Bridge enclosed white/silver ribbed metro tube fascia with arched/oval portholes
      Bot-right (u=0.5..1.0, v=0..0.5): Blue GOST 'r. IRTYSH' bridge sign & Uspensky Sobor plaque
    """
    im = Image.new("RGB", (1024, 1024), (235, 232, 224))
    dr = ImageDraw.Draw(im)

    # Top-left: Cathedral red-brick & white stucco Russian Revival frieze + diamond-mullion arched windows (isolated 512x512)
    q_tl = Image.new("RGB", (512, 512), (242, 238, 230))
    dtl = ImageDraw.Draw(q_tl)
    for by in (0, 68, 420, 476):
        dtl.rectangle([0, by, 511, by + 34], fill=(154, 64, 48))
        for bx in range(8, 504, 32):
            dtl.rectangle([bx, by + 8, bx + 18, by + 26], outline=(244, 240, 232), width=3)
    for wi in range(3):
        wx0 = 32 + wi * 160
        wx1 = wx0 + 124
        wy0, wy1 = 126, 404
        dtl.rounded_rectangle([wx0 - 14, wy0 - 14, wx1 + 14, wy1 + 10], radius=64, fill=(158, 66, 50))
        dtl.rounded_rectangle([wx0 - 6, wy0 - 6, wx1 + 6, wy1 + 4], radius=58, fill=(244, 240, 234))
        win_im = Image.new("RGB", (wx1 - wx0, wy1 - wy0), (58, 76, 94))
        wdr = ImageDraw.Draw(win_im)
        for d in range(-180, 320, 26):
            wdr.line([(0, d), (124, d + 124)], fill=(238, 236, 228), width=3)
            wdr.line([(124, d), (0, d + 124)], fill=(238, 236, 228), width=3)
        mask = Image.new("L", (wx1 - wx0, wy1 - wy0), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, wx1 - wx0 - 1, wy1 - wy0 - 1], radius=52, fill=255)
        q_tl.paste(win_im, (wx0, wy0), mask)
        dtl.rounded_rectangle([wx0, wy0, wx1, wy1], radius=52, outline=(244, 240, 234), width=6)
    im.paste(q_tl, (0, 0))

    # Top-right: Turquoise cathedral cupola tiles with golden stars (isolated 512x512, zero bleed)
    q_tr = Image.new("RGB", (512, 512), (22, 118, 126))
    dtr = ImageDraw.Draw(q_tr)
    for gy in range(-32, 544, 32):
        off = 16 if (gy // 32) % 2 else 0
        for gx in range(-32, 544, 32):
            x = gx + off
            pts = [(x, gy), (x + 16, gy + 16), (x, gy + 32), (x - 16, gy + 16)]
            dtr.polygon(pts, fill=(26, 134, 142), outline=(16, 92, 100))
    for sy in range(48, 480, 96):
        for sx in range(48, 480, 96):
            ox = sx + (48 if (sy // 96) % 2 else 0)
            if ox > 492:
                continue
            dtr.line([(ox - 10, sy), (ox + 10, sy)], fill=(240, 206, 104), width=3)
            dtr.line([(ox, sy - 10), (ox, sy + 10)], fill=(240, 206, 104), width=3)
            dtr.line([(ox - 7, sy - 7), (ox + 7, sy + 7)], fill=(240, 206, 104), width=2)
            dtr.line([(ox - 7, sy + 7), (ox + 7, sy - 7)], fill=(240, 206, 104), width=2)
    im.paste(q_tr, (512, 0))

    # Bottom-left: Omsk Metro Bridge rhythmic white-grey side fascia with dark oval/arched portholes (matching 05_ref!)
    dr.rectangle([0, 512, 511, 1023], fill=(214, 218, 222))
    dr.rectangle([0, 512, 511, 562], fill=(168, 174, 180))
    dr.rectangle([0, 964, 511, 1023], fill=(142, 148, 154))
    # Steel box girder ribs & oval metro windows
    for k in range(8):
        px = 12 + k * 62
        dr.rectangle([px - 4, 562, px, 964], fill=(166, 172, 178))
        dr.rounded_rectangle([px + 8, 636, px + 48, 868], radius=18, fill=(44, 58, 74), outline=(120, 128, 138), width=4)
        # Upper porthole circle above metro tube
        dr.ellipse([px + 18, 578, px + 38, 598], fill=(56, 70, 84), outline=(140, 146, 154), width=2)

    # Bottom-right: Omsk GOST River Sign (r. IRTYSH) + Uspensky Cathedral Heritage Plaque
    dr.rectangle([512, 512, 1023, 760], fill=(15, 84, 168))
    dr.rounded_rectangle([526, 526, 1009, 746], radius=18, outline=(250, 250, 252), width=9)
    draw_centered(dr, (540, 542, 996, 628), "\u0440. \u0418\u0420\u0422\u042b\u0428", _font(58, True), (255, 255, 255))
    draw_centered(dr, (540, 634, 996, 684), "IRTYSH RIVER • OMSK", _font(28, True), (222, 236, 252))
    draw_centered(dr, (540, 686, 996, 734), "\u041c\u0415\u0422\u0420\u041e\u041c\u041e\u0421\u0422 • \u0420254 / \u0420402", _font(24, True), (250, 230, 124))

    dr.rectangle([512, 768, 1023, 1023], fill=(104, 42, 34))
    dr.rounded_rectangle([526, 782, 1009, 1009], radius=18, outline=(238, 206, 124), width=8)
    draw_centered(dr, (540, 804, 996, 878), "\u0423\u0421\u041f\u0415\u041d\u0421\u041a\u0418\u0419 \u0421\u041e\u0411\u041e\u0420", _font(36, True), (252, 232, 152))
    draw_centered(dr, (540, 882, 996, 938), "DORMITION CATHEDRAL • 1898", _font(24, True), (246, 240, 224))
    draw_centered(dr, (540, 940, 996, 994), "\u041e\u041c\u0421\u041a • \u0421\u0418\u0411\u0418\u0420\u042c", _font(26, True), (234, 214, 174))

    save_jpg(im, "omsk_atlas.jpg", 88)


def make_style_kit_atlas():
    """
    1024x1024 Russian & Eastern-European GOST highway & street authenticity atlas:
      Top-left  (u=0..0.5, v=0.5..1.0): Blue Federal Highway Overhead Gantry (P254 / M7)
      Top-right (u=0.5..1.0, v=0.5..1.0): Green Motorway Overhead Gantry (M11 / M12)
      Bot-left  (u=0..0.25, v=0.25..0.5): GOST 5.19.1 Crosswalk Sign on fluorescent yellow-green frame!
      Bot-left2 (u=0.25..0.5, v=0.25..0.5): GOST 5.16 Bus Stop Sign + Siberian Timetable
      Bot-left3 (u=0..0.5, v=0..0.25): Red-white Russian rail crossing barrier stripes + 1.3.2 Cross
      Bot-right (u=0.5..1.0, v=0..0.5): Precast Khrushchyovka / P-44T glazed balcony & window bays
    """
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)

    # 1. Top-left (x=0..511, y=0..511): Blue Federal Highway Overhead Gantry (M7 / P254)
    dr.rectangle([0, 0, 511, 511], fill=(14, 82, 168))
    dr.rounded_rectangle([12, 14, 499, 497], radius=22, outline=(250, 252, 255), width=10)
    # Route shields
    dr.rounded_rectangle([32, 36, 132, 98], radius=10, fill=(14, 78, 158), outline=(255, 255, 255), width=5)
    draw_centered(dr, (32, 36, 132, 98), "\u041c7", _font(36, True), (255, 255, 255))
    dr.rounded_rectangle([148, 36, 280, 98], radius=10, fill=(14, 78, 158), outline=(255, 255, 255), width=5)
    draw_centered(dr, (148, 36, 280, 98), "\u0420254", _font(36, True), (255, 255, 255))
    dr.rounded_rectangle([298, 36, 404, 98], radius=10, fill=(18, 124, 62), outline=(255, 255, 255), width=5)
    draw_centered(dr, (298, 36, 404, 98), "E30", _font(36, True), (255, 255, 255))
    draw_centered(dr, (412, 36, 488, 98), "RU", _font(28, True), (252, 232, 124))
    # Destinations
    draw_centered(dr, (24, 126, 488, 194), "\u0415\u041a\u0410\u0422\u0415\u0420\u0418\u041d\u0411\u0423\u0420\u0413", _font(44, True), (255, 255, 255))
    draw_centered(dr, (24, 200, 488, 268), "\u0422\u042e\u041c\u0415\u041d\u042c  •  \u041e\u041c\u0421\u041a", _font(40, True), (255, 255, 255))
    draw_centered(dr, (24, 274, 488, 326), "YEKATERINBURG • TYUMEN • OMSK", _font(23, False), (222, 236, 252))
    dr.line([(30, 344), (482, 344)], fill=(238, 244, 252), width=4)
    # 3 downward lane arrows
    for cx in (110, 256, 402):
        draw_down_arrow(dr, cx, 366, 470, shaft_w=16, head_w=42, head_h=30)

    # 2. Top-right (x=512..1023, y=0..511): Green Motorway Overhead Gantry (M11 / M12)
    dr.rectangle([512, 0, 1023, 511], fill=(12, 106, 56))
    dr.rounded_rectangle([524, 14, 1011, 497], radius=22, outline=(250, 252, 255), width=10)
    dr.rounded_rectangle([544, 36, 660, 98], radius=10, fill=(10, 96, 50), outline=(255, 255, 255), width=5)
    draw_centered(dr, (544, 36, 660, 98), "\u041c11", _font(36, True), (255, 255, 255))
    dr.rounded_rectangle([676, 36, 796, 98], radius=10, fill=(10, 96, 50), outline=(255, 255, 255), width=5)
    draw_centered(dr, (676, 36, 796, 98), "\u041c12", _font(36, True), (255, 255, 255))
    dr.rounded_rectangle([814, 36, 988, 98], radius=10, fill=(238, 242, 246), outline=(10, 96, 50), width=4)
    draw_centered(dr, (814, 36, 988, 98), "\u0412\u041e\u0421\u0422\u041e\u041a", _font(28, True), (10, 96, 50))
    draw_centered(dr, (536, 126, 1000, 194), "\u041c\u041e\u0421\u041a\u0412\u0410  •  \u041a\u0410\u0417\u0410\u041d\u042c", _font(34, True), (255, 255, 255))
    draw_centered(dr, (536, 200, 1000, 268), "\u0423\u0424\u0410  •  \u0411\u0410\u0420\u0410\u0411\u0418\u041d\u0421\u041a", _font(34, True), (255, 255, 255))
    draw_centered(dr, (536, 274, 1000, 326), "MOSCOW • KAZAN • UFA • M12 EXPRESS", _font(21, False), (222, 246, 232))
    dr.line([(542, 344), (994, 344)], fill=(238, 250, 242), width=4)
    for cx in (622, 768, 914):
        draw_down_arrow(dr, cx, 366, 470, shaft_w=16, head_w=42, head_h=30)

    # 3. Mid-left-1 (x=0..255, y=512..767): Iconic Russian GOST 5.19.1 Crosswalk Sign on Fluorescent Yellow-Green Frame!
    dr.rectangle([0, 512, 255, 767], fill=(216, 242, 26))  # Signature Russian fluorescent yellow-green backing!
    dr.rounded_rectangle([6, 518, 249, 761], radius=14, outline=(30, 34, 24), width=4)
    dr.rounded_rectangle([28, 540, 227, 739], radius=12, fill=(14, 84, 174), outline=(252, 252, 252), width=6)
    # White triangle inside blue square
    dr.polygon([(128, 560), (48, 720), (208, 720)], fill=(252, 252, 252))
    # Zebra stripes at bottom of triangle
    for sx in (78, 102, 126, 150, 174):
        dr.polygon([(sx, 714), (sx + 13, 714), (sx + 10, 692), (sx + 2, 692)], fill=(20, 22, 26))
    # Black walking pedestrian silhouette
    dr.ellipse([119, 594, 139, 614], fill=(18, 20, 24))
    dr.line([(128, 614), (124, 654)], fill=(18, 20, 24), width=12)
    dr.line([(126, 622), (104, 646)], fill=(18, 20, 24), width=8)
    dr.line([(126, 624), (150, 642)], fill=(18, 20, 24), width=8)
    dr.line([(124, 652), (104, 690)], fill=(18, 20, 24), width=10)
    dr.line([(126, 652), (148, 688)], fill=(18, 20, 24), width=10)

    # 4. Mid-left-2 (x=256..511, y=512..767): GOST 5.16 Bus Stop Sign + Route Board
    dr.rectangle([256, 512, 511, 767], fill=(14, 84, 174))
    dr.rounded_rectangle([268, 524, 499, 755], radius=14, outline=(252, 252, 252), width=7)
    dr.rounded_rectangle([296, 546, 471, 666], radius=12, fill=(252, 252, 252))
    # Bus pictogram
    dr.rounded_rectangle([326, 566, 441, 636], radius=10, fill=(18, 24, 34))
    dr.rectangle([338, 576, 366, 604], fill=(248, 250, 252))
    dr.rectangle([372, 576, 400, 604], fill=(248, 250, 252))
    dr.rectangle([406, 576, 432, 604], fill=(248, 250, 252))
    dr.ellipse([338, 626, 362, 650], fill=(18, 24, 34), outline=(252, 252, 252), width=4)
    dr.ellipse([406, 626, 430, 650], fill=(18, 24, 34), outline=(252, 252, 252), width=4)
    draw_centered(dr, (274, 672, 494, 710), "\u0410\u0412\u0422\u041e\u0411\u0423\u0421 109 • 214", _font(17, True), (255, 255, 255))
    draw_centered(dr, (274, 712, 494, 744), "\u0421\u0418\u0411\u0418\u0420\u0421\u041a\u0418\u0419 \u0422\u0420\u0410\u041a\u0422", _font(16, False), (232, 240, 252))

    # 5. Bottom-left (x=0..511, y=768..1023): Red-White Rail Barrier Stripes + GOST 1.3.2 St. Andrew Cross (isolated)
    q_bl = Image.new("RGB", (512, 256), (248, 248, 248))
    dbl = ImageDraw.Draw(q_bl)
    for x in range(-128, 640, 64):
        dbl.polygon([(x, 0), (x + 32, 0), (x + 64, 127), (x + 32, 127)], fill=(208, 26, 26))
    dbl.rectangle([0, 128, 511, 255], fill=(246, 246, 246))
    dbl.line([(24, 142), (488, 242)], fill=(210, 24, 24), width=26)
    dbl.line([(24, 242), (488, 142)], fill=(210, 24, 24), width=26)
    dbl.line([(24, 142), (488, 242)], fill=(252, 252, 252), width=12)
    dbl.line([(24, 242), (488, 142)], fill=(252, 252, 252), width=12)
    im.paste(q_bl, (0, 768))

    # 6. Bottom-right (x=512..1023, y=512..1023): Glazed Russian apartment window & loggia atlas
    dr.rectangle([512, 512, 1023, 1023], fill=(212, 214, 212))
    rng = random.Random(44)
    # 4x4 grid of realistic Khrushchyovka / P-44T glazed PVC/wooden windows with subtle interior blinds/curtains
    for r in range(4):
        for c in range(4):
            x0 = 524 + c * 124
            y0 = 524 + r * 124
            dr.rectangle([x0, y0, x0 + 112, y0 + 112], fill=(242, 242, 240), outline=(146, 150, 154), width=4)
            # 3-pane Russian window
            for p in range(3):
                px0 = x0 + 6 + p * 34
                gl = (48 + rng.randint(0, 28), 66 + rng.randint(0, 28), 86 + rng.randint(0, 32))
                dr.rectangle([px0, y0 + 8, px0 + 28, y0 + 104], fill=gl)
                if rng.random() < 0.35:
                    # Subtle sheer curtain on top half
                    dr.rectangle([px0, y0 + 8, px0 + 28, y0 + 46], fill=(166, 172, 178))
            dr.rectangle([x0 + 4, y0 + 38, x0 + 108, y0 + 43], fill=(242, 242, 240))

    save_jpg(im, "style_kit_atlas.jpg", 88)


def main():
    make_obelisk_atlas()
    make_yekaterinburg_atlas()
    make_omsk_atlas()
    make_style_kit_atlas()
    print("[ATLAS DONE] All 4 baseline JPEG sign & architectural atlases ready.")


if __name__ == "__main__":
    main()
