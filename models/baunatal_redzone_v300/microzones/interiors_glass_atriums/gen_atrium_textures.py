#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_atrium_textures.py -- Procedural texture generator for
bz_baunatal_glass_interiors.glb (Cineplex lobby, Rathaus foyer, AquaPark pool atrium).

Outputs (all ASCII names, baseline SOF0 JPEG or PNG):
  - atrium_atlas.png       : graphics atlas (posters, menus, civic signs, palm mural, pool marks)
  - atrium_atlas_uv.json   : UV rects (u0,v0,u1,v1) for every cell
  - atrium_wood.jpg        : warm honey oak slats (tileable)
  - atrium_stone.jpg       : warm travertine / limestone pavers (tileable)
  - atrium_deck.jpg        : warm tan non-slip pool deck tiles (tileable)
  - atrium_pooltiles.jpg   : turquoise glass mosaic tiles (tileable)
  - atrium_poolwater.jpg   : bright turquoise water with white lane lines
  - atrium_acoustic.jpg    : warm perforated acoustic ceiling panel
  - atrium_glass.png       : RGBA semi-transparent curtain-wall glass with reflections

Strictly ASCII / English identifiers and text (zero Cyrillic).
"""

import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size, bold=True):
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_SANS, size)
    except Exception:
        return ImageFont.load_default()


def centered_text(draw, box, text, fnt, fill, stroke=None, stroke_w=0):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=fnt, stroke_width=stroke_w)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) * 0.5 - bb[0]
    ty = y0 + (y1 - y0 - th) * 0.5 - bb[1]
    draw.text((tx, ty), text, font=fnt, fill=fill, stroke_width=stroke_w, stroke_fill=stroke)


def vgrad(size, top, bottom):
    w, h = size
    im = Image.new("RGB", size)
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return im


def draw_poster(im, box, idx):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    palettes = [
        ((10, 18, 48), (236, 92, 34), (255, 214, 120), "STERNENJAGD"),
        ((20, 14, 18), (180, 24, 28), (255, 220, 190), "NACHTZUG"),
        ((16, 46, 116), (78, 156, 236), (255, 240, 200), "NORDLICHT"),
        ((220, 120, 20), (255, 226, 120), (44, 20, 10), "DIE KURVE"),
        ((8, 40, 28), (40, 180, 90), (240, 255, 210), "PIXELHELDEN"),
        ((188, 56, 108), (255, 196, 160), (255, 255, 240), "SOMMERLICHT"),
        ((16, 26, 58), (72, 148, 224), (255, 236, 180), "POLARIS"),
        ((74, 16, 90), (232, 96, 190), (255, 236, 150), "TANZ DER STERNE"),
        ((26, 34, 42), (214, 188, 44), (245, 245, 235), "DER LETZTE ZUG"),
        ((120, 26, 14), (248, 132, 48), (255, 240, 210), "FEUERLAUF"),
        ((14, 58, 78), (64, 196, 204), (250, 250, 236), "INSEL DER TRAEUME"),
        ((42, 22, 18), (190, 112, 66), (255, 230, 190), "BAUNATAL STORY"),
    ]
    c0, c1, c2, title = palettes[idx % len(palettes)]
    bg = vgrad((w, h), c0, c1)
    im.paste(bg, (x0, y0))
    d = ImageDraw.Draw(im)
    rng = random.Random(1700 + idx * 31)
    # abstract graphic motif
    if idx % 3 == 0:
        # big sun + horizon stripes
        cx, cy, r = x0 + w * 0.5, y0 + h * 0.42, w * 0.30
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c2)
        for k in range(5):
            yy = cy + r * (0.25 + k * 0.28)
            d.rectangle([x0 + 6, yy, x1 - 6, yy + max(2, h * 0.025)], fill=c0)
        for k in range(3):
            sx = x0 + 12 + k * (w - 24) / 3.0
            d.polygon([(sx, y1 - 42), (sx + 16, y1 - 96), (sx + 32, y1 - 42)], fill=(16, 16, 22) if idx % 2 == 0 else c2)
    elif idx % 3 == 1:
        # diagonal action beams + figure silhouette
        for k in range(6):
            a = x0 - 30 + k * 34
            d.polygon([(a, y1 - 40), (a + 90, y0 + 10), (a + 112, y0 + 10), (a + 22, y1 - 40)], fill=tuple(int(0.55 * c0[i] + 0.45 * c2[i]) for i in range(3)))
        cx = x0 + w * 0.5
        d.ellipse([cx - 14, y0 + 46, cx + 14, y0 + 74], fill=(16, 14, 16))
        d.polygon([(cx - 22, y0 + 78), (cx + 22, y0 + 78), (cx + 30, y1 - 54), (cx - 30, y1 - 54)], fill=(16, 14, 16))
    else:
        # mountain / wave landscape
        pts = [(x0, y1 - 44)]
        for k in range(7):
            px = x0 + k * w / 6.0
            py = y0 + h * (0.38 + 0.16 * math.sin(k * 0.9 + idx))
            pts.append((px, py))
        pts.append((x1, y1 - 44))
        d.polygon(pts, fill=tuple(int(0.5 * c0[i] + 0.5 * c1[i]) for i in range(3)))
        for k in range(6):
            for j in range(3):
                gx = x0 + rng.randint(8, w - 8)
                gy = y0 + rng.randint(20, int(h * 0.6))
                rr = rng.randint(1, 3)
                d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=c2)
        d.ellipse([x0 + w * 0.64, y0 + 22, x0 + w * 0.64 + 30, y0 + 52], fill=c2)
    # bottom title bar
    d.rectangle([x0, y1 - 44, x1, y1], fill=(12, 12, 16))
    d.rectangle([x0, y1 - 44, x1, y1 - 40], fill=c2)
    tf = font(13 if len(title) <= 10 else 11)
    words = title.split()
    if len(words) > 1 and len(title) > 10:
        centered_text(d, (x0 + 2, y1 - 41, x1 - 2, y1 - 21), words[0], tf, c2)
        centered_text(d, (x0 + 2, y1 - 22, x1 - 2, y1 - 2), " ".join(words[1:]), tf, c2)
    else:
        centered_text(d, (x0 + 2, y1 - 42, x1 - 2, y1 - 2), title, tf, c2)
    # top age badge
    d.rectangle([x0 + 5, y0 + 5, x0 + 27, y0 + 19], fill=(240, 240, 235))
    centered_text(d, (x0 + 5, y0 + 5, x0 + 27, y0 + 19), "FSK12" if idx % 4 else "FSK0", font(6), (20, 20, 20))


def draw_menu(im, box, title, lines, bg=(14, 16, 22), accent=(255, 180, 52)):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x1, y1], fill=bg)
    d.rectangle([x0, y0, x1, y0 + 26], fill=accent)
    centered_text(d, (x0 + 4, y0 + 1, x1 - 4, y0 + 25), title, font(17), (20, 16, 12))
    d.rectangle([x0 + 4, y0 + 30, x1 - 4, y1 - 4], fill=(26, 30, 40))
    for i, (nm, pr) in enumerate(lines):
        yy = y0 + 34 + i * 24
        d.text((x0 + 10, yy), nm, font=font(13, False), fill=(238, 232, 214))
        w = d.textbbox((0, 0), pr, font=font(13))[2]
        d.text((x1 - 10 - w, yy), pr, font=font(13), fill=(255, 206, 90))
        d.line([(x0 + 8, yy + 19), (x1 - 8, yy + 19)], fill=(62, 70, 86), width=1)


def draw_sign(im, box, text, bg, fg, border=None, fsize=None):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x1, y1], fill=bg)
    if border:
        d.rectangle([x0 + 2, y0 + 2, x1 - 3, y1 - 3], outline=border, width=2)
    fs = fsize if fsize else int(h * 0.56)
    while fs > 7:
        if d.textbbox((0, 0), text, font=font(fs))[2] <= (w - 18):
            break
        fs -= 1
    centered_text(d, (x0 + 4, y0 + 2, x1 - 4, y1 - 2), text, font(fs), fg)


def draw_palm_mural(im, box):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    bg = vgrad((w, h), (96, 208, 232), (236, 246, 226))
    im.paste(bg, (x0, y0))
    d = ImageDraw.Draw(im)
    # sun
    d.ellipse([x0 + w * 0.72, y0 + 22, x0 + w * 0.72 + 54, y0 + 76], fill=(255, 240, 164))
    d.ellipse([x0 + w * 0.72 + 8, y0 + 30, x0 + w * 0.72 + 46, y0 + 68], fill=(255, 250, 214))
    # sea band
    for yy in range(y0 + int(h * 0.55), y0 + int(h * 0.78)):
        t = (yy - (y0 + h * 0.55)) / max(1.0, h * 0.23)
        c = (int(28 + 40 * t), int(168 - 36 * t), int(206 - 30 * t))
        d.line([(x0, yy), (x1, yy)], fill=c, width=1)
    # white wave crests
    for k in range(9):
        wx = x0 + 12 + k * 54
        wy = y0 + int(h * (0.58 + 0.035 * (k % 3)))
        d.arc([wx, wy, wx + 36, wy + 12], 180, 360, fill=(236, 252, 255), width=2)
    # sandy beach
    d.rectangle([x0, y0 + int(h * 0.78), x1, y1], fill=(240, 216, 164))
    d.line([(x0, y0 + int(h * 0.78)), (x1, y0 + int(h * 0.78))], fill=(252, 238, 202), width=3)
    # palm trees silhouettes (2)
    def palm(cx, base_y, top_y, lean):
        # curved trunk
        pts = []
        for k in range(13):
            t = k / 12.0
            px = cx + lean * t * t
            py = base_y + (top_y - base_y) * t
            pts.append((px, py, 6.5 - 3.2 * t))
        for (px, py, rr) in pts:
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(124, 82, 42))
        # fronds
        for a_deg in range(-165, 166, 30):
            a = math.radians(a_deg)
            ln = 44 - 10 * abs(a_deg) / 180.0
            ex = pts[-1][0] + math.cos(a) * ln
            ey = pts[-1][1] + math.sin(a) * ln * 0.55 + 10
            midx = (pts[-1][0] + ex) * 0.5
            midy = (pts[-1][1] + ey) * 0.5 - 9
            d.polygon([(pts[-1][0], pts[-1][1]), (midx - 6 * math.sin(a), midy), (ex, ey), (midx + 6 * math.sin(a), midy + 4)], fill=(30, 124, 76))
        d.ellipse([pts[-1][0] - 5, pts[-1][1] - 4, pts[-1][0] + 5, pts[-1][1] + 5], fill=(84, 60, 30))

    palm(x0 + w * 0.16, y0 + h * 0.94, y0 + h * 0.24, 26)
    palm(x0 + w * 0.36, y0 + h * 0.90, y0 + h * 0.32, -18)
    # hanging swim ring
    d.ellipse([x0 + w * 0.56, y0 + 44, x0 + w * 0.56 + 34, y0 + 78], outline=(250, 96, 60), width=7)
    # small parasol
    d.polygon([(x0 + w * 0.60, y0 + h * 0.78), (x0 + w * 0.60 + 48, y0 + h * 0.78), (x0 + w * 0.60 + 24, y0 + h * 0.66)], fill=(252, 120, 56))
    d.line([(x0 + w * 0.60 + 24, y0 + h * 0.78), (x0 + w * 0.60 + 24, y0 + h * 0.90)], fill=(240, 236, 224), width=3)


def draw_office_bg(im, box, variant=0):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d = ImageDraw.Draw(im)
    if variant == 0:
        # Variant 0: warm oak civic office with vertical blinds, desk and glowing monitor
        bg = vgrad((w, h), (252, 234, 194), (214, 180, 122))
        im.paste(bg, (x0, y0))
        for k in range(8):
            xx = x0 + int(k * w / 8.0)
            d.rectangle([xx, y0, xx + 3, y1], fill=(186, 144, 88))
            if k % 2 == 0:
                d.rectangle([xx + 10, y0 + 14, xx + int(w / 8.0) - 6, y0 + 104], fill=(255, 248, 222))
        d.rectangle([x0 + 12, y0 + int(h * 0.66), x1 - 12, y0 + int(h * 0.71)], fill=(142, 104, 62))
        d.rectangle([x0 + 20, y0 + int(h * 0.74), x0 + 86, y0 + int(h * 0.95)], fill=(128, 94, 58))
        d.rectangle([x0 + 102, y0 + int(h * 0.55), x0 + 126, y0 + int(h * 0.67)], fill=(52, 70, 84))
        d.rectangle([x0 + 105, y0 + int(h * 0.57), x0 + 123, y0 + int(h * 0.64)], fill=(148, 226, 244))
        for j in range(3):
            yy = y0 + 44 + j * 26
            d.rectangle([x1 - 62, yy, x1 - 14, yy + 18], fill=(96, 72, 46))
            d.rectangle([x1 - 58, yy + 4, x1 - 18, yy + 14], fill=(236, 212, 160))
    elif variant == 1:
        # Variant 1: cool grey-blue modern Buero with horizontal venetian blinds, copier & tall file cabinet
        bg = vgrad((w, h), (228, 238, 246), (176, 196, 214))
        im.paste(bg, (x0, y0))
        for k in range(9):
            yy = y0 + 10 + k * 13
            d.rectangle([x0 + 8, yy, x1 - 8, yy + 7], fill=(206, 220, 232) if k % 2 == 0 else (144, 166, 186))
        # teal accent wall panel on right
        d.rectangle([x1 - 76, y0 + 28, x1 - 12, y1 - 10], fill=(96, 148, 152))
        d.rectangle([x1 - 68, y0 + 44, x1 - 20, y0 + 120], fill=(244, 246, 240))
        # filing cabinets
        for j in range(4):
            yy = y0 + 22 + j * 42
            d.rectangle([x0 + 14, yy, x0 + 70, yy + 36], fill=(118, 128, 138))
            d.rectangle([x0 + 34, yy + 14, x0 + 50, yy + 19], fill=(226, 232, 236))
        # copier/printer silhouette
        d.rectangle([x0 + 100, y0 + 128, x0 + 166, y0 + 186], fill=(70, 78, 86))
        d.rectangle([x0 + 108, y0 + 118, x0 + 158, y0 + 130], fill=(232, 238, 242))
        d.rectangle([x0 + 116, y0 + 144, x0 + 150, y0 + 158], fill=(112, 198, 216))
    elif variant == 2:
        # Variant 2: meeting room with warm amber wall, conference table, chairs & whiteboard with chart
        bg = vgrad((w, h), (250, 238, 214), (212, 186, 142))
        im.paste(bg, (x0, y0))
        # whiteboard with bar chart lines
        d.rectangle([x0 + 18, y0 + 26, x0 + 152, y0 + 112], fill=(248, 250, 248), outline=(144, 130, 108), width=3)
        for k, bh in enumerate((28, 44, 36, 58)):
            d.rectangle([x0 + 32 + k * 26, y0 + 104 - bh, x0 + 48 + k * 26, y0 + 104], fill=(72, 132, 188))
        d.line([(x0 + 26, y0 + 112), (x0 + 144, y0 + 62)], fill=(214, 96, 42), width=3)
        # window blinds late afternoon
        d.rectangle([x1 - 68, y0 + 20, x1 - 14, y0 + 120], fill=(255, 242, 198))
        for k in range(6):
            yy = y0 + 26 + k * 15
            d.rectangle([x1 - 66, yy, x1 - 16, yy + 6], fill=(224, 198, 148))
        # conference table + chair silhouettes
        d.rectangle([x0 + 24, y0 + 158, x1 - 22, y0 + 184], fill=(118, 82, 48))
        d.rectangle([x0 + 36, y0 + 184, x0 + 48, y0 + 226], fill=(82, 60, 40))
        d.rectangle([x1 - 48, y0 + 184, x1 - 36, y0 + 226], fill=(82, 60, 40))
        for cx in (x0 + 64, x0 + 122, x0 + 180):
            d.rectangle([cx, y0 + 128, cx + 28, y0 + 156], fill=(52, 68, 84))
            d.rectangle([cx + 6, y0 + 112, cx + 22, y0 + 128], fill=(64, 84, 102))
        # pendant lamp glow
        d.ellipse([x0 + 104, y0 + 8, x0 + 132, y0 + 24], fill=(255, 244, 196))
    else:
        # Variant 3: civic archive with wood shelving grid, warm sconces, corkboard & glass partition
        bg = vgrad((w, h), (240, 226, 198), (196, 170, 128))
        im.paste(bg, (x0, y0))
        # bookshelf grid on left
        for r in range(3):
            for c in range(3):
                sx = x0 + 14 + c * 44
                sy = y0 + 26 + r * 54
                d.rectangle([sx, sy, sx + 38, sy + 46], fill=(110, 80, 46))
                cols = ((212, 178, 118), (150, 96, 64), (78, 116, 140), (224, 210, 176))
                for b in range(3):
                    d.rectangle([sx + 4 + b * 11, sy + 8, sx + 12 + b * 11, sy + 42], fill=cols[(r + c + b) % 4])
        # corkboard with pinned notes
        d.rectangle([x0 + 154, y0 + 26, x1 - 12, y0 + 104], fill=(196, 154, 96), outline=(124, 90, 52), width=2)
        for k in range(3):
            nx = x0 + 164 + k * 26
            d.rectangle([nx, y0 + 38 + (k % 2) * 12, nx + 18, y0 + 58 + (k % 2) * 12], fill=(250, 244, 214))
            d.ellipse([nx + 7, y0 + 36 + (k % 2) * 12, nx + 11, y0 + 40 + (k % 2) * 12], fill=(206, 48, 42))
        # desk + green banker lamp
        d.rectangle([x0 + 14, y0 + 164, x1 - 14, y0 + 190], fill=(124, 86, 50))
        d.rectangle([x0 + 24, y0 + 190, x0 + 40, y0 + 236], fill=(88, 62, 42))
        d.rectangle([x1 - 44, y0 + 190, x1 - 28, y0 + 236], fill=(88, 62, 42))
        d.rectangle([x0 + 150, y0 + 122, x0 + 196, y0 + 138], fill=(32, 118, 76))
        d.rectangle([x0 + 168, y0 + 138, x0 + 178, y0 + 164], fill=(190, 158, 92))
        d.ellipse([x0 + 150, y0 + 152, x0 + 196, y0 + 168], fill=(255, 232, 150))
        # glass partition reflection stripes
        d.line([(x1 - 60, y0 + 120), (x1 - 36, y0 + 236)], fill=(226, 238, 244), width=5)
        d.line([(x1 - 44, y0 + 120), (x1 - 20, y0 + 236)], fill=(204, 222, 232), width=3)


def draw_neon_cineplex(im, box):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x1, y1], fill=(12, 16, 34))
    d.rectangle([x0 + 4, y0 + 4, x1 - 5, y1 - 5], outline=(64, 148, 255), width=3)
    # vertical letters C I N E P L E X
    letters = "CINEPLEX"
    fs = 18
    step = (h - 20) / float(len(letters))
    for i, ch in enumerate(letters):
        yy0 = y0 + 8 + i * step
        d.rectangle([x0 + 30, yy0, x1 - 30, yy0 + step - 4], fill=(224, 36, 44) if i in (0, 7) else (26, 74, 180))
        centered_text(d, (x0 + 30, yy0 - 1, x1 - 30, yy0 + step - 4), ch, font(fs), (255, 246, 230))


def make_atlas():
    W, H = 1024, 1536
    im = Image.new("RGB", (W, H), (14, 16, 22))
    uv = {}
    # Row A (y 0..192): 8 Cineplex posters
    for i in range(8):
        bx = (i * 128, 0, (i + 1) * 128, 192)
        draw_poster(im, bx, i)
        uv["poster_%d" % i] = bx
    # Row B left (x 0..512, y 192..384): 4 more Cineplex posters (8..11)
    for k in range(4):
        bx = (k * 128, 192, (k + 1) * 128, 384)
        draw_poster(im, bx, 8 + k)
        uv["poster_%d" % (8 + k)] = bx
    # Row B right (x 512..1024, y 192..384): 4 concession menu boards
    draw_menu(im, (512, 192, 768, 288), "POPCORN", [("Gross", "5,90"), ("Mittel", "4,50"), ("Klein", "3,40")])
    draw_menu(im, (768, 192, 1024, 288), "NACHOS & DRINKS", [("Nachos Kaese", "4,90"), ("Cola 0,5L", "3,60"), ("Apfelschorle", "3,20")])
    draw_menu(im, (512, 288, 768, 384), "TICKETS", [("Erwachsene", "11,50"), ("Kinder", "8,00"), ("Studenten", "9,50")])
    draw_menu(im, (768, 288, 1024, 384), "COMBO DEAL", [("Popcorn + Cola", "8,50"), ("2 Tickets + Menue", "19,90"), ("Familienpaket", "28,00")])
    for k, bx in enumerate([(512, 192, 768, 288), (768, 192, 1024, 288), (512, 288, 768, 384), (768, 288, 1024, 384)]):
        uv["menu_%d" % k] = bx
    # Row C (y 384..480): Rathaus wide signs (never overlap posters)
    draw_sign(im, (0, 384, 512, 480), "BUERGERSERVICE", (34, 30, 26), (255, 232, 176), border=(196, 162, 96), fsize=52)
    uv["sign_buergerservice"] = (0, 384, 512, 480)
    draw_sign(im, (512, 384, 1024, 480), "RATHAUS BAUNATAL", (30, 28, 26), (252, 240, 212), border=(186, 156, 98), fsize=50)
    uv["sign_rathaus"] = (512, 384, 1024, 480)
    # Row D (y 480..544): Cineplex marquees & promo strips
    draw_sign(im, (0, 480, 256, 544), "TICKETS  -  POPCORN", (196, 28, 34), (255, 244, 222), border=(255, 196, 120), fsize=26)
    uv["marquee_red"] = (0, 480, 256, 544)
    draw_sign(im, (256, 480, 512, 544), "KINO 1-8   HEUTE 14:30", (16, 46, 128), (236, 244, 255), border=(112, 176, 250), fsize=22)
    uv["marquee_blue"] = (256, 480, 512, 544)
    draw_sign(im, (512, 480, 768, 544), "FRISCHES POPCORN", (238, 178, 44), (42, 22, 8), border=(120, 64, 18), fsize=26)
    uv["popcorn_sign"] = (512, 480, 768, 544)
    draw_sign(im, (768, 480, 1024, 544), "CINEPLEX BAUNATAL", (22, 34, 78), (255, 224, 144), border=(224, 56, 44), fsize=25)
    uv["kino_hours"] = (768, 480, 1024, 544)
    # Row E (y 544..608): Rathaus small service-desk signs
    small = [
        ("sign_info", (0, 544, 256, 608), "INFO", (38, 34, 28), (255, 236, 188)),
        ("sign_standesamt", (256, 544, 512, 608), "STANDESAMT", (38, 34, 28), (255, 236, 188)),
        ("sign_stadtkasse", (512, 544, 768, 608), "STADTKASSE", (38, 34, 28), (255, 236, 188)),
        ("sign_buergeramt", (768, 544, 1024, 608), "BUERGERAMT", (38, 34, 28), (255, 236, 188)),
    ]
    for key, bx, txt, bg, fg in small:
        draw_sign(im, bx, txt, bg, fg, border=(176, 140, 80), fsize=36)
        uv[key] = bx
    # Row F (y 608..864): AquaPark mural + header + subtitle + depth/pool plates
    draw_palm_mural(im, (0, 608, 512, 864))
    uv["mural_palms"] = (0, 608, 512, 864)
    draw_sign(im, (512, 608, 1024, 704), "AQUAPARK BAUNATAL", (10, 104, 136), (246, 255, 253), border=(118, 228, 232), fsize=54)
    uv["aqua_title"] = (512, 608, 1024, 704)
    draw_sign(im, (512, 704, 1024, 768), "SCHWIMMEN - SAUNA - RUTSCHEN", (14, 76, 104), (196, 250, 246), fsize=31)
    uv["aqua_sub"] = (512, 704, 1024, 768)
    draw_sign(im, (512, 768, 640, 832), "1.80m", (16, 108, 140), (242, 255, 250), border=(150, 232, 236), fsize=34)
    uv["depth_180"] = (512, 768, 640, 832)
    draw_sign(im, (640, 768, 768, 832), "1.30m", (16, 108, 140), (242, 255, 250), border=(150, 232, 236), fsize=34)
    uv["depth_130"] = (640, 768, 768, 832)
    draw_sign(im, (768, 768, 896, 832), "0.90m", (16, 108, 140), (242, 255, 250), border=(150, 232, 236), fsize=34)
    uv["depth_090"] = (768, 768, 896, 832)
    draw_sign(im, (896, 768, 1024, 832), "BECKEN 25m", (14, 76, 104), (246, 246, 214), border=(232, 196, 86), fsize=23)
    uv["pool_25m"] = (896, 768, 1024, 832)
    # Row G (y 864..1120): 4 distinct Rathaus office bay backgrounds
    for k in range(4):
        ox = k * 256
        draw_office_bg(im, (ox, 864, ox + 256, 1120), k)
        uv["office_bg_%d" % k] = (ox, 864, ox + 256, 1120)
    # Row H (y 1120..1376): towels, Cineplex neon, lane badges, wave emblem
    d = ImageDraw.Draw(im)
    for key, bx, c1, c2 in [
        ("towel_teal", (0, 1120, 128, 1376), (16, 140, 150), (232, 248, 244)),
        ("towel_orange", (128, 1120, 256, 1376), (232, 112, 38), (252, 238, 206)),
    ]:
        x0, y0, x1, y1 = bx
        for k in range(16):
            yy0 = y0 + k * 16
            d.rectangle([x0, yy0, x1, yy0 + 15], fill=c1 if k % 2 == 0 else c2)
        uv[key] = bx
    draw_neon_cineplex(im, (256, 1120, 384, 1376))
    uv["neon_cineplex"] = (256, 1120, 384, 1376)
    lane_boxes = [
        (384, 1120, 448, 1184),
        (448, 1120, 512, 1184),
        (512, 1120, 576, 1184),
        (576, 1120, 640, 1184),
    ]
    for i, bx in enumerate(lane_boxes):
        draw_sign(im, bx, str(i + 1), (8, 116, 148), (248, 255, 252), border=(250, 210, 82), fsize=46)
        uv["lane_%d" % (i + 1)] = bx
    # wave emblem 128x128 at (384,1184)-(512,1312)
    x0, y0, x1, y1 = 384, 1184, 512, 1312
    d.rectangle([x0, y0, x1, y1], fill=(12, 98, 126))
    for k in range(4):
        for j in range(3):
            cx = x0 + 20 + k * 30
            cy = y0 + 26 + j * 28
            d.arc([cx - 16, cy - 10, cx + 16, cy + 14], 190, 350, fill=(188, 246, 246), width=4)
    d.ellipse([x0 + 48, y0 + 14, x0 + 80, y0 + 46], fill=(250, 214, 86))
    uv["wave_emblem"] = (x0, y0, x1, y1)

    os.makedirs(TEX_DIR, exist_ok=True)
    out_png = os.path.join(TEX_DIR, "atrium_atlas.png")
    im.save(out_png, format="PNG", optimize=True, compress_level=9)

    # Write normalized UV rects (v flipped for Blender UV convention, v up)
    uv_json = {}
    for k, (x0, y0, x1, y1) in uv.items():
        uv_json[k] = [
            round(x0 / float(W), 6),
            round(1.0 - y1 / float(H), 6),
            round(x1 / float(W), 6),
            round(1.0 - y0 / float(H), 6),
        ]
    with open(os.path.join(TEX_DIR, "atrium_atlas_uv.json"), "w", encoding="utf-8") as f:
        json.dump(uv_json, f, indent=1, ensure_ascii=True)
    print("[tex] atlas %dx%d %.1f KB, cells=%d" % (W, H, os.path.getsize(out_png) / 1024.0, len(uv_json)))


def save_jpg(im, name, quality=82):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    raw = open(p, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 in {name}"
    print(f"[tex] {name}: {im.size} {len(raw) / 1024:.1f} KB")


def tileable_noise(n, seed=1):
    rng = np.random.default_rng(seed)
    return rng.random((n, n, 1), dtype=np.float32)


def make_wood():
    n = 512
    im = Image.new("RGB", (n, n))
    px = im.load()
    rng = random.Random(42)
    # horizontal warm oak slats, 16 slats (32 px each) with 2px dark gaps
    slat_grads = [(rng.uniform(0.28, 0.42), rng.uniform(0.12, 0.22)) for _ in range(16)]
    for y in range(n):
        si = y // 32
        ly = y % 32
        gap = ly in (0, 31)
        for x in range(n):
            if gap:
                px[x, y] = (58, 36, 18)
                continue
            # wood grain: slow wavy streak
            g = 0.5 + 0.5 * math.sin(x * 0.045 + math.sin(y * 0.17 + si * 2.1) * 1.7) * 0.35 + math.sin(x * 0.21 + si) * 0.12
            base = 0.78 + 0.2 * g + 0.08 * math.sin((x + si * 97) * 0.013)
            r = int(min(255, 196 * base + 18))
            gg = int(min(255, 136 * base + 8))
            b = int(min(255, 74 * base + 4))
            px[x, y] = (r, gg, b)
    save_jpg(im, "atrium_wood.jpg", quality=82)


def make_stone():
    n = 512
    im = Image.new("RGB", (n, n))
    px = im.load()
    # 2x2 large limestone/travertine tiles (256 px each) with subtle warm veining
    for y in range(n):
        for x in range(n):
            tx, ty = x % 256, y % 256
            jx = min(tx, 255 - tx)
            jy = min(ty, 255 - ty)
            if jx < 2 or jy < 2:
                px[x, y] = (126, 108, 86)
                continue
            vein = 0.5 + 0.5 * math.sin((x * 0.028 + y * 0.013) + 1.6 * math.sin(y * 0.021 + (x // 256) * 390.0))
            cloud = 0.5 + 0.5 * math.sin(x * 0.011 + (y // 256) * 4.1 + 0.6 * math.sin(y * 0.04))
            base = 0.86 + 0.16 * vein + 0.08 * cloud
            r = int(min(255, 214 * base))
            g = int(min(255, 190 * base))
            b = int(min(255, 148 * base))
            px[x, y] = (r, g, b)
    save_jpg(im, "atrium_stone.jpg", quality=82)


def make_deck():
    n = 512
    step = 32
    im = Image.new("RGB", (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            tx, ty = x % step, y % step
            if tx == 0 or ty == 0:
                px[x, y] = (148, 124, 94)
            else:
                v = 0.90 + 0.12 * math.sin(x * 0.31) * math.sin(y * 0.27) + 0.05 * math.sin((x + y) * 0.08)
                tile_v = 1.0 if ((x // step + y // step) % 2 == 0) else 0.95
                r = int(min(255, 206 * v * tile_v))
                g = int(min(255, 178 * v * tile_v))
                b = int(min(255, 132 * v * tile_v))
                px[x, y] = (r, g, b)
    save_jpg(im, "atrium_deck.jpg", quality=82)


def make_pooltiles():
    n = 512
    step = 32
    im = Image.new("RGB", (n, n))
    px = im.load()
    rng = random.Random(77)
    tints = []
    for ty in range(16):
        row = []
        for tx in range(16):
            row.append((rng.uniform(0.78, 1.08), rng.choice([-1, 0, 0, 1])))
        tints.append(row)
    for y in range(n):
        for x in range(n):
            tx, ty = x % step, y % step
            if tx < 2 or ty < 2:
                px[x, y] = (232, 246, 244)
            else:
                tv, hue = tints[y // step][x // step]
                sh = 0.90 + 0.14 * math.sin(tx * 0.2) * math.sin(ty * 0.2)
                r = int(min(255, (26 + 20 * hue) * tv * sh))
                g = int(min(255, (168 + 24 * hue) * tv * sh))
                b = int(min(255, (188 + 10 * hue) * tv * sh))
                px[x, y] = (r, g, b)
    save_jpg(im, "atrium_pooltiles.jpg", quality=82)


def make_poolwater():
    w, h = 512, 256
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        v = y / float(h - 1)
        for x in range(w):
            u = x / float(w)
            c1 = 0.5 + 0.25 * math.sin(x * 0.09 + y * 0.14) + 0.25 * math.sin(x * 0.043 - y * 0.08 + 1.2)
            c2 = 0.5 + 0.5 * math.sin(x * 0.055 + 0.8 * math.sin(y * 0.06) + y * 0.02)
            caust = min(1.0, max(0.0, 0.58 * c1 + 0.32 * c2 + 0.18))
            # bright turquoise water gradient, slightly lighter near far edge (v small)
            base_r = 12 + 40 * caust + 18 * (1.0 - v)
            base_g = 150 + 78 * caust + 22 * (1.0 - v)
            base_b = 170 + 66 * caust + 20 * (1.0 - v)
            px[x, y] = (int(min(255, base_r)), int(min(255, base_g)), int(min(255, base_b)))
    d = ImageDraw.Draw(im)
    # lane lines along u at v=0.25, 0.50, 0.75
    for vv in (0.25, 0.50, 0.75):
        yy = int(vv * h)
        d.line([(0, yy), (w, yy)], fill=(240, 254, 252), width=5)
        for xx in range(8, w, 64):
            d.line([(xx, yy - 6), (xx, yy + 6)], fill=(252, 214, 74), width=3)
    # edge shadows
    d.rectangle([0, 0, w, 7], fill=(10, 104, 128))
    d.rectangle([0, h - 8, w, h], fill=(10, 104, 128))
    save_jpg(im, "atrium_poolwater.jpg", quality=86)


def make_acoustic():
    n = 512
    im = Image.new("RGB", (n, n))
    px = im.load()
    for y in range(n):
        for x in range(n):
            tx, ty = x % 64, y % 64
            if tx < 2 or ty < 2:
                px[x, y] = (150, 112, 68)
                continue
            # perforated acoustic panel dots
            dx = (tx - 32) % 16 - 8
            dy = (ty - 32) % 16 - 8
            dot = (dx * dx + dy * dy) < 7
            g = 0.92 + 0.08 * math.sin(x * 0.05) * math.sin(y * 0.04)
            if dot:
                px[x, y] = (108, 78, 44)
            else:
                px[x, y] = (int(218 * g), int(170 * g), int(106 * g))
    save_jpg(im, "atrium_acoustic.jpg", quality=80)


def make_glass():
    w, h = 256, 256
    arr = np.zeros((h, w, 4), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / (w - 1)
    v = yy / (h - 1)
    # base subtle blue-cyan glass tint with vertical gradient
    r = 176 + 40 * (1 - v)
    g = 212 + 22 * (1 - v)
    b = 228 + 14 * (1 - v)
    # gently stronger tint near top and bottom frames
    alpha = 52 + 16 * np.abs(v - 0.5) * 2.0
    # diagonal reflection bands (streaks)
    for center, width, amp in ((0.22, 0.045, 58.0), (0.30, 0.018, 36.0), (0.72, 0.055, 46.0), (0.82, 0.022, 28.0)):
        band = np.exp(-0.5 * ((u * 0.75 + v * 0.25 + 0.02 - center) / width) ** 2)
        alpha += amp * band
        r += 50 * band
        g += 42 * band
        b += 34 * band
    # fine horizontal pane sheen
    alpha += 6 * np.sin(v * math.pi * 6.0) ** 2
    arr[:, :, 0] = np.clip(r, 0, 255)
    arr[:, :, 1] = np.clip(g, 0, 255)
    arr[:, :, 2] = np.clip(b, 0, 255)
    arr[:, :, 3] = np.clip(alpha, 28, 140)
    im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    out = os.path.join(TEX_DIR, "atrium_glass.png")
    im.save(out, format="PNG", optimize=True, compress_level=9)
    print(f"[tex] atrium_glass.png: {w}x{h} {os.path.getsize(out) / 1024:.1f} KB")


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    make_atlas()
    make_wood()
    make_stone()
    make_deck()
    make_pooltiles()
    make_poolwater()
    make_acoustic()
    make_glass()
    print("[tex] all textures written to", TEX_DIR)


if __name__ == "__main__":
    main()
