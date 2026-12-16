#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генерация улучшенных базовых текстур щитков приборов VW Passat B5.5 (3BG).
Только идентификаторы и команды на английском; комментарии на русском.
Запускать: python3 gen_dash_textures.py
"""
import math, os, sys
import numpy as np
_SITE = "/home/user/.local/lib/python3.13/site-packages"
if _SITE not in sys.path:
    sys.path.append(_SITE)
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FACE_W = 0.272
FACE_H = 0.100
SS_W, SS_H = 3072, 1128  # 3x плотность для особо чётких шкал
TEX_W, TEX_H = 1536, 564


def _font(size, bold=True):
    p = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(p, int(round(size))) if os.path.exists(p) else ImageFont.load_default()


def _text_c(dr, cx, cy, txt, font, fill, sw=0, sf=None):
    bb = dr.textbbox((0, 0), txt, font=font, stroke_width=sw)
    w = bb[2] - bb[0]; h = bb[3] - bb[1]
    dr.text((cx - w * 0.5 - bb[0], cy - h * 0.5 - bb[1]), txt, font=font, fill=fill, stroke_width=sw, stroke_fill=sf)


def ss_uv(u, v):
    return (u + FACE_W * 0.5) / FACE_W * SS_W, (FACE_H * 0.5 - v) / FACE_H * SS_H


def ss_r(r):
    return (r / FACE_W) * SS_W, (r / FACE_H) * SS_H


def ellipse(dr, u, v, r, **kw):
    cx, cy = ss_uv(u, v); rx, ry = ss_r(r)
    dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)


def arc(dr, u, v, r, a0, a1, **kw):
    cx, cy = ss_uv(u, v); rx, ry = ss_r(r)
    dr.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=a0 - 90.0, end=a1 - 90.0, **kw)


def tick(dr, u, v, r_in, r_out, ang_cw, w, fill):
    a = math.radians(ang_cw)
    x0, y0 = ss_uv(u + r_in * math.sin(a), v + r_in * math.cos(a))
    x1, y1 = ss_uv(u + r_out * math.sin(a), v + r_out * math.cos(a))
    dr.line([(x0, y0), (x1, y1)], fill=fill, width=int(w))


def glow_rim(img, u, v, r, color=(14, 68, 190), peak=0.65):
    arr = np.asarray(img, dtype=np.float32)
    cx, cy = ss_uv(u, v); rx, ry = ss_r(r)
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    g = (np.exp(-((d - 0.88) / 0.15) ** 2) * 0.72 + np.exp(-(d / 0.85) ** 2) * 0.34) * (d < 1.03) * peak
    for c in range(3):
        arr[..., c] = np.clip(arr[..., c] + g * color[c], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def carbon_tile(size=1024):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    period = 64.0
    u = (xx % period) / period * 4.0
    v = (yy % period) / period * 4.0
    warp = ((np.floor(u) + np.floor(v)) % 4.0 < 2.0).astype(np.float32)
    fu = (u % 1.0) * 2.0 - 1.0; fv = (v % 1.0) * 2.0 - 1.0
    mu = 0.5 + 0.5 * np.sin(u * math.pi * 7.0); mv = 0.5 + 0.5 * np.sin(v * math.pi * 7.0)
    aw = np.clip(1.0 - 0.64 * fu ** 2, 0.18, 1.0) * np.clip(1.0 - 0.16 * fv ** 2, 0.7, 1.0)
    ae = np.clip(1.0 - 0.64 * fv ** 2, 0.18, 1.0) * np.clip(1.0 - 0.16 * fu ** 2, 0.7, 1.0)
    lum = warp * (0.12 + 0.18 * aw + 0.02 * mu) + (1.0 - warp) * (0.04 + 0.075 * ae + 0.012 * mv)
    seam = np.clip(np.exp(-((1.0 - np.abs(fu)) / 0.10) ** 2) + np.exp(-((1.0 - np.abs(fv)) / 0.10) ** 2), 0, 1)
    lum *= (1.0 - 0.58 * seam)
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(lum * 0.90 * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(lum * 0.95 * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(lum * 1.07 * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")


def _save_jpg(img, name, q=90):
    p = os.path.join(OUT_DIR, name)
    img.convert("RGB").save(p, format="JPEG", quality=q, progressive=False, optimize=True)
    return p


def _save_png(img, name):
    p = os.path.join(OUT_DIR, name)
    img.save(p, format="PNG", optimize=True)
    return p


# ---------------------------------------------------------------------------
# 1) STOCK VW PASSAT B5.5 (3BG) HIGHLINE: кобальтово-синие шкалы, красный MFA
# ---------------------------------------------------------------------------
def gen_stock_dial():
    img = Image.new("RGB", (SS_W, SS_H), (4, 6, 10))
    names = [(-0.060, -0.007, 0.0365), (0.060, -0.007, 0.0365), (-0.0154, 0.0175, 0.0145), (0.0154, 0.0175, 0.0145)]
    for cu, cv, cr in names:
        img = glow_rim(img, cu, cv, cr, color=(14, 74, 205), peak=0.72)
    dr = ImageDraw.Draw(img)

    # Лёгкий фон из мелких делений и крошечного логотипа VW между малыми приборами
    ellipse(dr, 0.0, 0.0048, 0.0046, outline=(64, 128, 236), width=3)
    ellipse(dr, 0.0, 0.0048, 0.0034, outline=(34, 88, 190), width=2)
    px, py = ss_uv(0.0, 0.0048)
    _text_c(dr, px, py - 1, "VW", _font(26, True), (170, 214, 255))

    a_start, a_span = 225.0, 270.0

    # --- ЛЕВЫЙ ТАХОМЕТР 0..6000 rpm ---
    cx_t, cy_t, r_t = -0.0600, -0.0070, 0.0298
    ellipse(dr, cx_t, cy_t, r_t + 0.0024, fill=(10, 14, 22), outline=(22, 52, 110), width=5)
    ellipse(dr, cx_t, cy_t, r_t, fill=(2, 5, 14), outline=(44, 134, 252), width=8)
    ellipse(dr, cx_t, cy_t, r_t - 0.0020, outline=(20, 78, 188), width=3)
    # Красная зона 4.5..6.0 rpm
    red0 = a_start + (4.5 / 6.0) * a_span
    arc(dr, cx_t, cy_t, r_t - 0.0022, red0, a_start + a_span, fill=(240, 30, 28), width=20)
    # мелкие и крупные деления каждые 250 об/мин
    for i in range(25):
        f = i / 24.0
        ang = a_start + f * a_span
        maj = (i % 4 == 2 or i in (0, 24))
        mid = (i % 2 == 0)
        red = (f >= 4.49 / 6.0)
        col = (255, 76, 70) if red else ((116, 198, 255) if maj else (46, 140, 250))
        r_out = r_t - 0.0030
        r_in = r_out - (0.0045 if maj else (0.0032 if mid else 0.0022))
        tick(dr, cx_t, cy_t, r_in, r_out, ang, 9 if maj else (6 if mid else 4), col)
    # Цифры 0..6
    f_num = _font(62, True)
    for val in range(0, 7):
        ang = math.radians(a_start + (val / 6.0) * a_span)
        ru = cx_t + 0.0194 * math.sin(ang)
        rv = cy_t + 0.0194 * math.cos(ang)
        px, py = ss_uv(ru, rv)
        col = (255, 92, 82) if val >= 5 else (182, 230, 255)
        _text_c(dr, px, py, str(val), f_num, col, sw=4, sf=(8, 34, 105) if val < 5 else (84, 8, 8))
    px, py = ss_uv(cx_t, cy_t - 0.0156)
    _text_c(dr, px, py, "1/min x 1000", _font(30, True), (128, 202, 255))

    # --- ПРАВЫЙ СПИДОМЕТР 0..260 км/ч (нелинейная шкала VW B5.5) ---
    cx_s, cy_s, r_s = 0.0600, -0.0070, 0.0298
    ellipse(dr, cx_s, cy_s, r_s + 0.0024, fill=(10, 14, 22), outline=(22, 52, 110), width=5)
    ellipse(dr, cx_s, cy_s, r_s, fill=(2, 5, 14), outline=(44, 134, 252), width=8)
    ellipse(dr, cx_s, cy_s, r_s - 0.0020, outline=(20, 78, 188), width=3)

    def sp2f(v):
        return 0.50 * (v / 100.0) if v <= 100.0 else 0.50 + 0.50 * ((v - 100.0) / 160.0)

    majors = {0, 20, 40, 60, 80, 100, 140, 180, 220, 260}
    # дополнительные подписи 120,160,200,240
    for v in range(0, 265, 10):
        if v > 100 and v % 20 != 0:
            continue
        ang = a_start + sp2f(v) * a_span
        maj = v in majors
        r_out = r_s - 0.0030
        r_in = r_out - (0.0045 if maj else 0.0024)
        tick(dr, cx_s, cy_s, r_in, r_out, ang, 9 if maj else 5,
             (112, 198, 255) if maj else (46, 140, 250))
    f_big = _font(52, True); f_med = _font(42, True)
    for v in sorted(majors):
        ang = math.radians(a_start + sp2f(v) * a_span)
        big = v in (0, 20, 40, 60, 80, 100, 140, 180, 220, 260)
        ru = cx_s + (0.0190 if big else 0.0188) * math.sin(ang)
        rv = cy_s + (0.0190 if big else 0.0188) * math.cos(ang)
        px, py = ss_uv(ru, rv)
        _text_c(dr, px, py, str(v), f_big if big else f_med, (182, 230, 255), sw=4, sf=(8, 34, 105))
    # маленькие серые подписи 120, 160, 200, 240 (как на оригинале VW)
    for v in (120, 160, 200, 240):
        ang = math.radians(a_start + sp2f(v) * a_span)
        ru = cx_s + 0.0190 * math.sin(ang); rv = cy_s + 0.0190 * math.cos(ang)
        px, py = ss_uv(ru, rv)
        _text_c(dr, px, py, str(v), _font(30, True), (108, 168, 228))
    px, py = ss_uv(cx_s, cy_s - 0.0156)
    _text_c(dr, px, py, "km/h", _font(34, True), (128, 202, 255))

    # --- МАЛЫЕ ПРИБОРЫ: ТЕМПЕРАТУРА ОЖ (слева) и ТОПЛИВО (справа) ---
    cx_tc, cy_tc, r_md = -0.0154, 0.0175, 0.0104
    ellipse(dr, cx_tc, cy_tc, r_md + 0.0014, fill=(10, 14, 22), outline=(22, 52, 110), width=3)
    ellipse(dr, cx_tc, cy_tc, r_md, fill=(2, 5, 14), outline=(44, 134, 252), width=6)
    arc(dr, cx_tc, cy_tc, r_md - 0.0014, 225.0 + 0.78 * 270.0, 225.0 + 270.0, fill=(240, 32, 28), width=13)
    arc(dr, cx_tc, cy_tc, r_md - 0.0014, 225.0, 225.0 + 0.22 * 270.0, fill=(45, 148, 255), width=13)
    for k in range(9):
        ang = 225.0 + (k / 8.0) * 270.0
        tick(dr, cx_tc, cy_tc, r_md - 0.0037, r_md - 0.0015, ang, 5,
             (255, 78, 72) if k >= 7 else (108, 196, 255))
    px, py = ss_uv(cx_tc, cy_tc + 0.0040)
    _text_c(dr, px, py, "°C", _font(34, True), (152, 214, 255))
    px, py = ss_uv(cx_tc, cy_tc - 0.0162)
    _text_c(dr, px, py, "50  90  130", _font(19, True), (88, 150, 222))

    cx_fu, cy_fu = 0.0154, 0.0175
    ellipse(dr, cx_fu, cy_fu, r_md + 0.0014, fill=(10, 14, 22), outline=(22, 52, 110), width=3)
    ellipse(dr, cx_fu, cy_fu, r_md, fill=(2, 5, 14), outline=(44, 134, 252), width=6)
    arc(dr, cx_fu, cy_fu, r_md - 0.0014, 225.0, 225.0 + 0.22 * 270.0, fill=(240, 32, 28), width=13)
    for k in range(9):
        ang = 225.0 + (k / 8.0) * 270.0
        tick(dr, cx_fu, cy_fu, r_md - 0.0037, r_md - 0.0015, ang, 5,
             (255, 78, 72) if k <= 1 else (108, 196, 255))
    px, py = ss_uv(cx_fu, cy_fu + 0.0038)
    _text_c(dr, px, py, "1/1", _font(28, True), (152, 214, 255))
    # Иконка заправки под мини-прибором
    fx, fy = ss_uv(cx_fu, cy_fu - 0.0174)
    dr.rectangle([fx - 15, fy - 19, fx + 4, fy + 3], outline=(112, 194, 255), width=4)
    dr.rectangle([fx + 3, fy - 11, fx + 15, fy - 3], outline=(112, 194, 255), width=4)
    dr.line([(fx - 10, fy - 9), (fx, fy - 9)], fill=(112, 194, 255), width=3)
    dr.arc([fx + 8, fy - 24, fx + 23, fy - 8], start=200, end=360, fill=(112, 194, 255), width=4)

    # Тёмное поле центрального MFD (отдельный 3D экран Cluster_MFD_Screen поверх)
    xa, ya = ss_uv(-0.0228, 0.0022); xb, yb = ss_uv(0.0228, -0.0402)
    dr.rounded_rectangle([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)],
                         radius=18, fill=(12, 4, 4), outline=(58, 102, 184), width=6)

    # Тонкий декоративный винтаж VW Passat внизу
    px, py = ss_uv(0.0, -0.0438)
    _text_c(dr, px, py, "PASSAT", _font(28, True), (86, 148, 226))
    # Микро-риски внутри кольца (белые/синие) для реалистичной подсветки
    out = img.resize((TEX_W, TEX_H), Image.Resampling.LANCZOS)
    return _save_jpg(out, "passat_dash_stock_dial.jpg", q=92)


def gen_stock_mfd():
    W, H = 1024, 930
    img = Image.new("RGB", (W, H), (10, 3, 3))
    dr = ImageDraw.Draw(img)
    # Точечная матрица
    for y in range(4, H, 10):
        for x in range(4, W, 10):
            dr.rectangle([x, y, x + 3, y + 3], fill=(34, 7, 7))
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=22, outline=(170, 36, 24), width=6)
    dr.line([(34, int(H * 0.16)), (W - 34, int(H * 0.16))], fill=(222, 44, 30), width=5)
    _text_c(dr, 180, int(H * 0.095), "12:45", _font(68, True), (255, 82, 54))
    _text_c(dr, W * 0.5, int(H * 0.095), "MFA", _font(62, True), (244, 72, 46))
    _text_c(dr, W - 184, int(H * 0.095), "P", _font(66, True), (255, 98, 62))
    _text_c(dr, W * 0.5, int(H * 0.26), "VERBRAUCH", _font(42, True), (236, 64, 44))
    _text_c(dr, W * 0.5, int(H * 0.375), "5.4 l/100km", _font(92, True), (255, 96, 60))
    _text_c(dr, W * 0.5, int(H * 0.54), "REICHWEITE", _font(40, True), (230, 62, 42))
    _text_c(dr, W * 0.5, int(H * 0.64), "860 km", _font(72, True), (252, 84, 54))
    dr.line([(34, int(H * 0.76)), (W - 34, int(H * 0.76))], fill=(222, 44, 30), width=5)
    _text_c(dr, 250, int(H * 0.87), "+18.5°C", _font(60, True), (255, 86, 56))
    _text_c(dr, W - 260, int(H * 0.87), "OK", _font(66, True), (255, 96, 62))
    return _save_jpg(img, "passat_dash_stock_mfd.jpg", q=90)


# ---------------------------------------------------------------------------
# 2) SPORT / R36: карбон + белые спортивные шкалы, синие стрелки
# ---------------------------------------------------------------------------
def gen_sport_dial():
    img = carbon_tile(SS_W).crop((0, 0, SS_W, SS_H)).resize((SS_W, SS_H))
    arr = np.asarray(img, dtype=np.float32) * 1.5
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    a_start, a_span = 225.0, 270.0
    for cu, cv, cr in [(-0.060, -0.007, 0.036), (0.060, -0.007, 0.036)]:
        ellipse(dr, cu, cv, cr, fill=(7, 9, 13), outline=(64, 72, 86), width=5)
    bx, by = ss_uv(0.0, 0.0052)
    _text_c(dr, bx, by, "R36", _font(58, True), (240, 244, 254))
    # Тахометр 0..8000
    cx_t, cy_t, r_t = -0.0600, -0.0070, 0.0298
    ellipse(dr, cx_t, cy_t, r_t, fill=(6, 8, 11), outline=(228, 232, 242), width=8)
    ellipse(dr, cx_t, cy_t, r_t - 0.0019, outline=(124, 132, 148), width=3)
    red0 = a_start + (6.8 / 8.0) * a_span
    arc(dr, cx_t, cy_t, r_t - 0.0028, red0, a_start + a_span, fill=(240, 30, 32), width=20)
    for i in range(0, 33):
        f = i / 32.0; ang = a_start + f * a_span
        maj = (i % 4 == 0); mid = (i % 2 == 0); red = (f >= 6.79 / 8.0)
        col = (255, 58, 58) if red else (244, 248, 255)
        r_out = r_t - 0.0030
        r_in = r_out - (0.0045 if maj else (0.0030 if mid else 0.0020))
        tick(dr, cx_t, cy_t, r_in, r_out, ang, 8 if maj else (5 if mid else 3), col)
    for val in range(0, 9):
        ang = math.radians(a_start + (val / 8.0) * a_span)
        ru = cx_t + 0.0192 * math.sin(ang); rv = cy_t + 0.0192 * math.cos(ang)
        px, py = ss_uv(ru, rv)
        _text_c(dr, px, py, str(val), _font(58, True), (255, 76, 70) if val >= 7 else (248, 250, 255))
    px, py = ss_uv(cx_t, cy_t - 0.0156)
    _text_c(dr, px, py, "1/min x 1000", _font(28, True), (210, 216, 228))
    # Спидометр 0..300
    cx_s, cy_s, r_s = 0.0600, -0.0070, 0.0298
    ellipse(dr, cx_s, cy_s, r_s, fill=(6, 8, 11), outline=(228, 232, 242), width=8)
    ellipse(dr, cx_s, cy_s, r_s - 0.0019, outline=(124, 132, 148), width=3)
    for v in range(0, 305, 10):
        ang = a_start + (v / 300.0) * a_span
        maj = (v % 20 == 0)
        r_out = r_s - 0.0030
        r_in = r_out - (0.0045 if maj else 0.0022)
        tick(dr, cx_s, cy_s, r_in, r_out, ang, 8 if maj else 3, (246, 248, 255))
    for v in range(0, 301, 20):
        ang = math.radians(a_start + (v / 300.0) * a_span)
        ru = cx_s + 0.0188 * math.sin(ang); rv = cy_s + 0.0188 * math.cos(ang)
        px, py = ss_uv(ru, rv)
        _text_c(dr, px, py, str(v), _font(42, True), (248, 250, 255))
    px, py = ss_uv(cx_s, cy_s - 0.0156)
    _text_c(dr, px, py, "km/h", _font(32, True), (210, 216, 228))
    # Малые приборы
    for cu, cv, lbl, red_left in [(-0.0154, 0.0175, "°C", False), (0.0154, 0.0175, "FUEL", True)]:
        ellipse(dr, cu, cv, 0.0104, fill=(6, 8, 11), outline=(224, 228, 238), width=6)
        if red_left:
            arc(dr, cu, cv, 0.0092, 225.0, 225.0 + 0.22 * 270.0, fill=(240, 34, 34), width=12)
        else:
            arc(dr, cu, cv, 0.0092, 225.0 + 0.78 * 270.0, 225.0 + 270.0, fill=(240, 34, 34), width=12)
        for k in range(9):
            ang = 225.0 + (k / 8.0) * 270.0
            tick(dr, cu, cv, 0.0072, 0.0091, ang, 5, (242, 246, 252))
        px, py = ss_uv(cu, cv + 0.0038)
        _text_c(dr, px, py, lbl, _font(30, True), (224, 230, 240))
    xa, ya = ss_uv(-0.0225, 0.0020); xb, yb = ss_uv(0.0225, -0.0398)
    dr.rounded_rectangle([min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)],
                         radius=16, fill=(6, 8, 11), outline=(170, 178, 192), width=6)
    out = img.resize((TEX_W, TEX_H), Image.Resampling.LANCZOS)
    return _save_jpg(out, "passat_dash_sport_dial.jpg", q=90)


def gen_sport_mfd():
    W, H = 1024, 930
    img = Image.new("RGB", (W, H), (5, 10, 20))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=22, outline=(64, 156, 255), width=6)
    dr.rectangle([28, 28, W - 28, 180], fill=(22, 42, 72))
    _text_c(dr, 300, 104, "R-LINE", _font(72, True), (240, 246, 255))
    _text_c(dr, 740, 104, "4MOTION", _font(54, True), (150, 214, 255))
    _text_c(dr, W * 0.5, int(H * 0.33), "SPORT MFA", _font(46, True), (160, 220, 255))
    _text_c(dr, W * 0.5, int(H * 0.47), "118 km/h", _font(92, True), (255, 255, 255))
    _text_c(dr, W * 0.5, int(H * 0.62), "G 4   |   4.3 l/100km", _font(46, True), (130, 200, 255))
    dr.line([(40, int(H * 0.75)), (W - 40, int(H * 0.75))], fill=(66, 150, 245), width=4)
    _text_c(dr, 300, int(H * 0.87), "128450 km", _font(48, True), (185, 222, 255))
    _text_c(dr, W - 240, int(H * 0.87), "+18.5°C", _font(48, True), (185, 222, 255))
    return _save_jpg(img, "passat_dash_sport_mfd.jpg", q=90)


# ---------------------------------------------------------------------------
# 3) DIGITAL COCKPIT: высококонтрастный OLED 1024x272 (3.7778:1)
# ---------------------------------------------------------------------------
def gen_digital_screen():
    """Высококонтрастный OLED экран Virtual Cockpit 1024x272.
    Координаты совпадают с live-canvas в tuningkit.cpp (uvToPx):
      px = (u + 0.102) / 0.204 * 1024
      py = (0.0145 - v) / 0.054 * 272
    Центры стрелок: RPM (-0.0630, +0.0018), Speed (+0.0632, +0.0018),
    Temp (-0.0949, -0.0355), Fuel (+0.0899, -0.0355).
    """
    W, H = 1024, 272

    def uv_to_px(u, v):
        return (u + 0.102) / 0.204 * W, (0.0145 - v) / 0.054 * H

    img = Image.new("RGB", (W, H), (4, 7, 13))
    arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * 0.5) / (W * 0.56)) ** 2 + ((yy - H * 0.5) / (H * 0.78)) ** 2)
    g = np.clip(1.0 - d, 0.0, 1.0) ** 1.8
    arr[..., 0] = np.clip(arr[..., 0] + g * 9, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] + g * 26, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] + g * 56, 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([5, 5, W - 5, H - 5], radius=14, outline=(32, 88, 172), width=2)
    dr.line([(12, 28), (W - 12, 28)], fill=(28, 72, 140), width=1)
    dr.line([(12, H - 28), (W - 12, H - 28)], fill=(28, 72, 140), width=1)

    lx, ly = uv_to_px(-0.0630, 0.0018)
    rx, ry = uv_to_px(0.0632, 0.0018)
    rad = 0.0186 / 0.054 * H
    arc_w = 9
    # Дуги тахометра и спидометра (140..400° как в live canvas)
    for cx, cy, progress, red_end in ((lx, ly, 0.40, 85.0), (rx, ry, 0.42, None)):
        dr.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=140, end=400,
               fill=(20, 38, 68), width=arc_w)
        end_prog = 140.0 + 260.0 * progress
        dr.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=140, end=end_prog,
               fill=(46, 162, 255), width=arc_w)
        if red_end is not None:
            dr.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=red_end, end=400,
                   fill=(255, 48, 46), width=arc_w)
        # деления
        for i in range(9):
            a = math.radians(140 + (i / 8.0) * 260)
            r0, r1 = rad - 17, rad - 3
            dr.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)),
                     (cx + r1 * math.cos(a), cy + r1 * math.sin(a))],
                    fill=(196, 228, 255), width=2)
            if i % 2 == 0:
                _text_c(dr, cx + (rad - 27) * math.cos(a), cy + (rad - 27) * math.sin(a),
                        str(i), _font(15, True), (190, 222, 252))
    # внутренние цифры/подписи
    _text_c(dr, lx, ly + 18, "3200", _font(32, True), (240, 248, 255))
    _text_c(dr, lx, ly + 44, "1/min x 1000", _font(12, True), (124, 180, 235))
    _text_c(dr, rx, ry + 18, "118", _font(34, True), (246, 252, 255))
    _text_c(dr, rx, ry + 44, "km/h", _font(13, True), (132, 192, 248))

    # центральная карточка Active Info Display
    dr.rounded_rectangle([W * 0.36, 44, W * 0.64, H - 44], radius=10,
                         fill=(8, 18, 32), outline=(42, 126, 218), width=2)
    dr.polygon([(W * 0.395, H - 68), (W * 0.605, H - 78), (W * 0.605, H - 62), (W * 0.395, H - 54)],
               fill=(16, 34, 56))
    p0 = (W * 0.5, H - 56); p1 = (W * 0.5, H * 0.52); p2 = (W * 0.555, H * 0.38); p3 = (W * 0.53, H * 0.22)
    dr.line([p0, p1, p2, p3], fill=(40, 182, 255), width=5, joint="curve")
    dr.ellipse([p3[0] - 6, p3[1] - 6, p3[0] + 6, p3[1] + 6], fill=(255, 252, 246), outline=(40, 182, 255), width=2)
    dr.ellipse([W * 0.405, 56, W * 0.405 + 40, 96], fill=(246, 250, 254), outline=(220, 30, 30), width=4)
    _text_c(dr, W * 0.405 + 20, 76, "50", _font(22, True), (16, 20, 26))
    _text_c(dr, W * 0.5, 56, "ACTIVE INFO", _font(13, True), (120, 196, 255))

    # верхняя строка
    _text_c(dr, 86, 15, "21:45", _font(16, True), (208, 230, 255))
    _text_c(dr, W * 0.5, 15, "D5", _font(19, True), (86, 210, 255))
    _text_c(dr, W - 90, 15, "+18.5°C", _font(16, True), (208, 230, 255))
    # нижняя строка: ODO / range / мини-приборы
    _text_c(dr, 360, 258, "128,450 km", _font(14, True), (190, 216, 242))
    _text_c(dr, 532, 258, "860 km", _font(14, True), (134, 210, 255))
    _text_c(dr, 700, 258, "GEAR D5", _font(14, True), (150, 214, 255))

    # мини-индикаторы температуры (слева) и топлива (справа) вокруг малых стрелок
    tx, ty = uv_to_px(-0.0949, -0.0355)
    fx, fy = uv_to_px(0.0899, -0.0355)
    for cx, cy, col0, col1 in ((tx, ty, 140, 400), (fx, fy, 140, 400)):
        dr.arc([cx - 11, cy - 11, cx + 11, cy + 11], start=col0, end=col1, fill=(60, 108, 174), width=3)
    dr.arc([tx - 11, ty - 11, tx + 11, ty + 11], start=366, end=400, fill=(255, 62, 52), width=3)
    dr.arc([fx - 11, fy - 11, fx + 11, fy + 11], start=140, end=168, fill=(255, 62, 52), width=3)
    # мягкое внутреннее свечение подложки под стрелками
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for cx, cy in ((lx, ly), (rx, ry)):
        gd.ellipse([cx - rad * 0.9, cy - rad * 0.9, cx + rad * 0.9, cy + rad * 0.9], fill=(6, 20, 40))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    img = Image.fromarray(np.clip(np.asarray(img, dtype=np.int16) + np.asarray(glow, dtype=np.int16), 0, 255).astype(np.uint8), "RGB")
    return _save_jpg(img, "passat_dash_digital_screen.jpg", q=92)


def main():
    print("Generating passat_b5_tuning dashboard textures ->", OUT_DIR)
    gen_stock_dial(); gen_stock_mfd()
    gen_sport_dial(); gen_sport_mfd()
    gen_digital_screen()
    # Сопутствующие PBR-текстуры для карбона/металла/зерна
    _save_jpg(carbon_tile(512), "carbon_twill.jpg", q=88)
    # Зерно (normal raw): берём старую совместимую текстуру, если есть; иначе генерируем
    old = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/passat_parts_qa/textures/grain_normal.png"
    import shutil
    for nm in ("grain_normal.png", "brushed_alu.png"):
        src = os.path.join(os.path.dirname(old), nm)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(OUT_DIR, nm))
    print("Done.")


if __name__ == "__main__":
    main()
