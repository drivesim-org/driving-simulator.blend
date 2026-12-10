# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Opel Zafira A (1999 Original Shape, до-2001) · 2.0 DTI 16V (X20DTL / Y20DTH, Flex7, DriveSim.org).

Включает:
- Янтарно-жёлтую (#FFAA22) приборную панель Opel Zafira A (0..220 km/h, ZAFIRA A · 2.0 DTI);
- Верхний янтарный информационный дисплей Opel MID/TID ('14:30 · 20.0°C · ZAFIRA FLEX7');
- Штатную магнитолу Opel CDR 500 (янтарная подсветка!) и блок 3 крутилок климата;
- Немецкий евро-номер GG ZA 199 (Грос-Герау / Рюссельсхайм, TÜV 01, герб Гессена) + рамку DriveSim.org;
- Конформную виниловую деколь 'DriveSim.org' и крышную вывеску 'Driving School';
- Крышку поперечного турбодизеля 'OPEL ECOTEC · DTI 16V' с эмблемой Blitz;
- Обивочную ткань Opel Zafira A 1999, шагрень кожи, призматику фонарей и карту тормозного диска.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from specs import TEX_DIR


def _font(size, bold=False, style="default"):
    if style == "plate":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "black":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_zafira_gauge_cluster():
    """Аутентичная приборная панель Opel Zafira A (1999) 2.0 DTI 16V: янтарно-жёлтая подсветка (#FFAA22)!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 13, 12))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(18, 17, 15), outline=(48, 44, 38), width=4)

    # Фирменная янтарно-жёлтая подсветка Opel конца 90-х (#FFAA22)
    col_amber      = (255, 170, 34)
    col_amber_hi   = (255, 206, 98)
    col_amber_dim  = (184, 118, 22)
    col_red        = (240, 42, 26)
    col_needle     = (255, 72, 20)

    # Левый большой циферблат — ТАХОМЕТР (0..60 x100, дизельная красная зона 48..60!)
    cx_t, cy_t, r_t = 610, 405, 280
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(12, 11, 10), outline=(74, 68, 58), width=7)
    for i in range(61):
        frac = i / 60.0
        ang = math.radians(138 + frac * 264)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 48 else col_amber
        r_out = r_t - 20
        r_in = r_out - (28 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_t - 82
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(42, bold=True)
            txt = str(i // 10)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 72, cy_t + 108), "x1000/min", fill=col_amber_dim, font=_font(24, bold=True))
    dr.text((cx_t - 54, cy_t + 148), "DTI 16V", fill=col_amber, font=_font(26, bold=True))

    # Правый большой циферблат — СПИДОМЕТР (0..220 km/h Opel Zafira A 2.0 DTI!)
    cx_s, cy_s, r_s = 1438, 405, 280
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(12, 11, 10), outline=(74, 68, 58), width=7)
    for v in range(0, 225, 5):
        frac = v / 220.0
        ang = math.radians(138 + frac * 264)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 20
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_amber, width=4 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(34, bold=True)
            rt = r_s - 80
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_amber_hi, font=f)
    dr.text((cx_s - 38, cy_s + 92), "km/h", fill=col_amber_dim, font=_font(24, bold=True))
    # Янтарный ЖК-экран одометра внутри спидометра Opel
    dr.rounded_rectangle([cx_s - 108, cy_s + 134, cx_s + 108, cy_s + 206], radius=6, fill=(48, 28, 6), outline=(190, 120, 20), width=2)
    dr.text((cx_s - 84, cy_s + 140), "118420 km", fill=(255, 202, 72), font=_font(28, bold=True))
    dr.text((cx_s - 48, cy_s + 174), "246.8", fill=(255, 178, 42), font=_font(24, bold=True))

    # Крайние малые циферблаты (как на Opel Astra G / Zafira A: слева Топливо 58L, справа Температура °C!)
    for (cx, cy, r, labels, title, is_temp) in [
        (205, 470, 138, [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL", False),
        (1843, 470, 138, [(0.0, "70"), (0.5, "90"), (1.0, "110")], "°C", True),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(12, 11, 10), outline=(74, 68, 58), width=5)
        for k in range(11):
            ang = math.radians(190 + (k / 10.0) * 160)
            col = col_red if (is_temp and k >= 8) or ((not is_temp) and k <= 1) else col_amber
            dr.line([cx + (r - 24) * math.cos(ang), cy + (r - 24) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col, width=4)
        for frac, lbl in labels:
            ang = math.radians(190 + frac * 160)
            tx, ty = cx + (r - 52) * math.cos(ang), cy + (r - 52) * math.sin(ang)
            f = _font(22, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber_hi, font=f)
        f_t = _font(20, bold=True)
        bb_t = dr.textbbox((0, 0), title, font=f_t)
        dr.text((cx - (bb_t[2] - bb_t[0]) / 2, cy + 50), title, fill=col_amber_dim, font=f_t)

    # Центральный блок индикаторов + надпись ZAFIRA A · 2.0 DTI
    fx1, fy1, fx2, fy2 = 916, 175, 1132, 620
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=12, fill=(14, 13, 12), outline=(52, 46, 38), width=3)
    # Зелёные стрелки поворотников + дальний свет + свечи накала
    dr.polygon([(fx1 + 26, fy1 + 52), (fx1 + 56, fy1 + 34), (fx1 + 56, fy1 + 70)], fill=(52, 232, 82))
    dr.polygon([(fx2 - 26, fy1 + 52), (fx2 - 56, fy1 + 34), (fx2 - 56, fy1 + 70)], fill=(52, 232, 82))
    dr.ellipse([1008, fy1 + 36, 1040, fy1 + 68], fill=(42, 118, 250))
    # Янтарная табличка ZAFIRA A · 2.0 DTI
    dr.rounded_rectangle([fx1 + 12, fy1 + 160, fx2 - 12, fy1 + 305], radius=8, fill=(46, 26, 5), outline=(196, 124, 22), width=2)
    dr.text((fx1 + 28, fy1 + 176), "ZAFIRA A", fill=col_amber_hi, font=_font(30, bold=True))
    dr.text((fx1 + 34, fy1 + 220), "2.0 DTI", fill=col_amber, font=_font(32, bold=True))
    dr.text((fx1 + 42, fy1 + 264), "ECOTEC", fill=col_amber_dim, font=_font(24, bold=True))
    # Контрольные лампы внизу (ABS, Airbag, Check, Glow)
    for k, (lx, lcol) in enumerate([(fx1 + 36, col_amber), (fx1 + 82, col_red), (fx1 + 128, col_amber), (fx1 + 174, (65, 225, 90))]):
        dr.ellipse([lx - 11, fy2 - 64, lx + 11, fy2 - 42], fill=lcol)

    # Стрелки приборов Opel Zafira A
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 215, 138 + (8.4 / 60.0) * 264),
        (cx_s, cy_s, 215, 138.0),
        (205, 470, 96, 190 + 0.72 * 160),
        (1843, 470, 96, 190 + 0.48 * 160),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 28 * math.cos(ang), cy - 28 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=col_needle, width=10 if length > 120 else 7)
        rc = 26 if length > 120 else 16
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(24, 22, 20), outline=(92, 86, 78), width=3)

    img.save(os.path.join(TEX_DIR, "zafira_gauge_cluster.png"))


def gen_zafira_mid_radio_and_ac():
    """
    1) Верхний янтарный инфо-дисплей Opel MID/TID ('14:30 · 20.0°C · ZAFIRA FLEX7');
    2) Штатная 1-DIN магнитола Opel CDR 500 (Delco/VDO, янтарная подсветка #FFAA22);
    3) Блок ручного климата Opel Zafira A с 3 крутилками и янтарной подсветкой!
    """
    col_amber     = (255, 170, 34)
    col_amber_hi  = (255, 212, 108)
    col_amber_dim = (182, 114, 20)

    # 1. Верхний янтарный инфо-дисплей Opel MID / TID
    Wm, Hm = 1024, 280
    mimg = Image.new("RGB", (Wm, Hm), (20, 18, 16))
    dm = ImageDraw.Draw(mimg)
    dm.rounded_rectangle([8, 8, Wm - 8, Hm - 8], radius=18, fill=(24, 22, 20), outline=(60, 56, 52), width=4)
    # Внутренний светящийся янтарный LCD Opel MID/TID
    dm.rounded_rectangle([32, 26, Wm - 32, Hm - 26], radius=12, fill=(46, 26, 4), outline=(196, 124, 20), width=4)
    # Верхняя строка: часы + температура за бортом
    dm.text((64, 46), "14:30", fill=col_amber_hi, font=_font(72, bold=True))
    dm.text((348, 56), "·", fill=col_amber, font=_font(64, bold=True))
    dm.text((406, 46), "20.0°C", fill=col_amber_hi, font=_font(72, bold=True))
    dm.text((735, 58), "RDS  TP", fill=col_amber, font=_font(38, bold=True))
    # Разделительная линия
    dm.line([(54, 146), (Wm - 54, 146)], fill=col_amber_dim, width=3)
    # Нижняя строка: ZAFIRA FLEX7 + расход дизеля
    dm.text((64, 164), "ZAFIRA FLEX7", fill=col_amber_hi, font=_font(58, bold=True))
    dm.text((648, 174), "5.9 l/100km", fill=col_amber, font=_font(44, bold=True))
    mimg.save(os.path.join(TEX_DIR, "zafira_mid_tid_display.png"))

    # 2. Штатная 1-DIN CD-магнитола Opel CDR 500 (Delco Electronics / VDO)
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (22, 23, 25))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=(26, 27, 29), outline=(62, 64, 68), width=3)
    # Левая крутилка питания/громкости
    dr.ellipse([36, 78, 154, 196], fill=(38, 40, 44), outline=(128, 120, 108), width=4)
    dr.ellipse([54, 96, 136, 178], fill=(22, 23, 25), outline=(78, 76, 72), width=2)
    # Щель CD-привода наверху
    dr.rounded_rectangle([196, 34, 830, 68], radius=8, fill=(10, 11, 13), outline=(72, 74, 78), width=2)
    dr.text((210, 82), "OPEL  CDR 500", fill=(212, 214, 218), font=_font(34, bold=True))
    dr.text((610, 86), "COMPACT DISC  RDS", fill=col_amber, font=_font(24, bold=True))
    # Небольшое янтарное окно статуса / кнопок (основной экран выведен на верхний MID/TID!)
    dr.rounded_rectangle([205, 132, 818, 206], radius=8, fill=(46, 26, 6), outline=(196, 126, 22), width=3)
    dr.text((232, 146), "CDR 500   FM1  98.4 MHz", fill=col_amber_hi, font=_font(40, bold=True))
    # Правая клавиша поиска / выброса CD
    dr.rounded_rectangle([848, 84, 984, 206], radius=8, fill=(36, 38, 42), outline=(78, 76, 72), width=2)
    dr.text((870, 104), "CD ^", fill=col_amber, font=_font(26, bold=True))
    dr.text((868, 152), "<<  >>", fill=col_amber_hi, font=_font(28, bold=True))
    # 6 янтарных кнопок станций 1..6
    for i in range(6):
        bx = 205 + i * 104
        dr.rounded_rectangle([bx, 236, bx + 92, 304], radius=6, fill=(36, 38, 42), outline=(74, 72, 68), width=2)
        dr.text((bx + 36, 252), str(i + 1), fill=col_amber, font=_font(28, bold=True))
    img.save(os.path.join(TEX_DIR, "zafira_cdr500_radio.png"))

    # 3. Блок климата Opel Zafira A: 3 крутилки (Temp / Fan / Mode) + янтарная подсветка + кнопки A/C и Recirc!
    Wa, Ha = 1024, 340
    aimg = Image.new("RGB", (Wa, Ha), (22, 23, 25))
    da = ImageDraw.Draw(aimg)
    da.rounded_rectangle([8, 8, Wa - 8, Ha - 8], radius=14, fill=(26, 27, 29), outline=(58, 60, 64), width=3)
    dials = [(210, 160, "TEMP"), (512, 160, "FAN"), (814, 160, "MODE")]
    for cx, cy, kind in dials:
        r_ring = 104
        if kind == "TEMP":
            for k in range(28):
                a0 = math.radians(145 + k * 8.5)
                a1 = math.radians(145 + (k + 1) * 8.5)
                frac = k / 27.0
                c_arc = (int(42 + 210 * frac), int(120 * (1.0 - abs(frac - 0.5) * 1.4)), int(242 * (1.0 - frac)))
                da.line([cx + r_ring * math.cos(a0), cy + r_ring * math.sin(a0),
                         cx + r_ring * math.cos(a1), cy + r_ring * math.sin(a1)], fill=c_arc, width=12)
        elif kind == "FAN":
            for idx_f, lbl in enumerate(["0", "1", "2", "3", "4"]):
                ang = math.radians(160 + idx_f * 55)
                tx, ty = cx + (r_ring + 8) * math.cos(ang), cy + (r_ring + 8) * math.sin(ang)
                da.text((tx - 10, ty - 14), lbl, fill=col_amber_hi, font=_font(28, bold=True))
        else:
            for idx_m, lbl in enumerate(["FACE", "MIX", "FOOT", "DEF"]):
                ang = math.radians(155 + idx_m * 75)
                tx, ty = cx + (r_ring + 14) * math.cos(ang), cy + (r_ring + 14) * math.sin(ang)
                da.text((tx - 24, ty - 10), lbl, fill=col_amber_hi, font=_font(18, bold=True))
        da.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(36, 38, 42), outline=(96, 94, 90), width=4)
        da.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=(24, 25, 27), outline=(68, 70, 74), width=2)
        da.rounded_rectangle([cx - 12, cy - 64, cx + 12, cy + 64], radius=6, fill=(44, 46, 50), outline=(96, 98, 102), width=2)
        da.rectangle([cx - 5, cy - 60, cx + 5, cy - 28], fill=col_amber)
    for bx, lbl, col_t in [(315, "A/C", col_amber_hi), (455, "RECIRC", col_amber), (605, "REAR DEF", col_amber)]:
        da.rounded_rectangle([bx, 272, bx + 118, 322], radius=6, fill=(34, 36, 40), outline=(78, 74, 68), width=2)
        f = _font(20, bold=True)
        bb = da.textbbox((0, 0), lbl, font=f)
        da.text((bx + (118 - (bb[2] - bb[0])) / 2, 285), lbl, fill=col_t, font=f)
    aimg.save(os.path.join(TEX_DIR, "zafira_manual_ac.png"))


def gen_fabric_and_optics_bumps():
    """Фактурная ткань салона Opel Zafira A 1999 + шагрень кожи + микро-призматика задних фонарей."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)

    # Классическая тёмно-серая ткань Opel конца 90-х с диагонально-геометрическим плетением (Flex7 Comfort!)
    rng = np.random.default_rng(1999)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.68) * np.cos((xx - yy) * 0.68)
    diag  = 0.5 + 0.5 * np.sin(xx * 0.24 + yy * 0.16)
    noise = rng.normal(0, 5.2, (W, W))
    lum = np.clip(68.0 + 20.0 * weave + 14.0 * diag + noise, 0, 255)
    fab = np.stack([lum * 0.96, lum * 0.99, lum * 1.07], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "zafira_fabric_tex.png"))

    # Карта шагрени кожи руля / рукоятки КПП / боковин
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "zafira_leather_bump.png")
    )

    # Лёгкая микротекстура бокового края прозрачного хрустального стекла фар Opel Zafira A (1999)
    flutes_v = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 24.0)
    hl_map = np.clip((120.0 + 36.0 * flutes_v), 0, 255).astype(np.uint8)
    Image.fromarray(hl_map, "L").save(os.path.join(TEX_DIR, "headlight_crystal_bump.png"))

    # Оптическая призматическая карта рельефа вертикальных задних фонарей Opel Zafira A (1999, фото c06!)
    py, px = np.mgrid[0:W, 0:W].astype(np.float32)
    ribs_tl = 0.5 + 0.5 * np.sin(py / W * 2.0 * math.pi * 42.0)
    prisms = 0.5 + 0.5 * np.sin(px / W * 2.0 * math.pi * 48.0) * np.sin(py / W * 2.0 * math.pi * 48.0)
    hmap = np.clip((0.55 * ribs_tl + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_license_plate():
    """Фотореалистичный немецкий евро-номер Грос-Герау / Рюссельсхайм (GG • ZA 199, TÜV 01, Гессен) + рамка DriveSim.org."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (236, 238, 241))
    bump = Image.new("L", (W, H), 110)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.45) * np.sin((xx - yy) * 0.45)) * 4.5
    arr = np.clip(np.array(img, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)

    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, fill=None, outline=(195, 198, 202), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=(16, 16, 18), width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=245, width=18)

    # Синяя евро-полоса с 12 звёздами и буквой D
    dr.rounded_rectangle([20, 20, 158, H - 20], radius=10, fill=(14, 52, 146))
    cx, cy, rr = 89, 102, 42
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        sx, sy = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
        pts_st = []
        for k in range(10):
            r_k = 8.0 if k % 2 == 0 else 3.4
            ak = math.radians(k * 36 - 90)
            pts_st.append((sx + r_k * math.cos(ak), sy + r_k * math.sin(ak)))
        dr.polygon(pts_st, fill=(248, 208, 32))
    f_d = _font(104, style="plate")
    bb_d = dr.textbbox((0, 0), "D", font=f_d)
    dx_d = 89 - (bb_d[2] - bb_d[0]) / 2 - bb_d[0]
    dr.text((dx_d, 178), "D", fill=(248, 250, 252), font=f_d)
    db.text((dx_d, 178), "D", fill=225, font=f_d)

    f_main = _font(208, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "GG", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(215, y_txt, "GG")
    draw_embossed_text(745, y_txt, "ZA 199")

    # 12-секторная наклейка TÜV 01 (Opel Zafira A 1999 -> техосмотр 01, зелёная плакетка 2001!)
    tx, ty, tr = 625, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(64, 186, 98), outline=(32, 34, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(40, 40, 40), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(82, 204, 114), outline=(32, 34, 38), width=2)
    dr.text((tx - 13, ty - 12), "01", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Герб земли Гессен (Грос-Герау / Рюссельсхайм — родина Opel!)
    gx, gy, gr = 625, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(24, 72, 168), outline=(25, 25, 28))
    # Полосатый красно-белый лев Гессена
    for stripe_y, sc in [(-11, (220, 32, 28)), (-5, (246, 246, 248)), (1, (220, 32, 28)), (7, (246, 246, 248)), (13, (220, 32, 28))]:
        dr.rectangle([gx - 10, gy + stripe_y, gx + 10, gy + stripe_y + 5], fill=sc)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "zafira_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "zafira_license_plate_de_bump.png"))

    # Нижняя рекламная полоса рамки номера ("DriveSim.org")
    W_h, H_h = 1024, 96
    ih = Image.new("RGB", (W_h, H_h), (24, 26, 30))
    dh = ImageDraw.Draw(ih)
    fh = _font(54, style="black")
    t1, t2 = "DriveSim", ".org"
    b1 = dh.textbbox((0, 0), t1, font=fh)
    b2 = dh.textbbox((0, 0), t2, font=fh)
    tot_w = (b1[2] - b1[0]) + (b2[2] - b2[0])
    x0 = (W_h - tot_w) / 2.0
    y0 = (H_h - (b1[3] - b1[1])) / 2.0 - b1[1] - 2
    dh.text((x0, y0), t1, fill=(240, 244, 250), font=fh)
    dh.text((x0 + (b1[2] - b1[0]), y0), t2, fill=(235, 62, 48), font=fh)
    ih.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_drivesim_and_roof_sign():
    """Прозрачная виниловая деколь 'DriveSim.org' и крышная вывеска 'Driving School'."""
    W, H = 2048, 480
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_big = _font(264, style="black")
    t1, t2 = "DriveSim", ".org"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    h_txt = max(b1[3] - b1[1], b2[3] - b2[1])
    x0 = (W - (w1 + w2)) / 2.0 - b1[0]
    y0 = (H - h_txt) / 2.0 - b1[1] - 32
    col_blue = (12, 52, 128, 255)
    col_red  = (214, 32, 26, 255)
    dr.text((x0, y0), t1, fill=col_blue, font=f_big)
    dr.text((x0 + w1 + 2, y0), t2, fill=col_red, font=f_big)
    y_bar = int(y0 + b2[3] + 22)
    x_bar0 = int((W - (w1 + w2)) / 2.0)
    x_split = int(x_bar0 + w1)
    x_bar1 = int(x_bar0 + w1 + w2)
    dr.rounded_rectangle([x_bar0, y_bar, x_split - 8, y_bar + 20], radius=8, fill=col_blue)
    dr.rounded_rectangle([x_split + 4, y_bar, x_bar1, y_bar + 20], radius=8, fill=col_red)
    img.save(os.path.join(TEX_DIR, "drivesim_decal.png"))

    Ws, Hs = 2048, 360
    simg = Image.new("RGB", (Ws, Hs), (248, 249, 252))
    ds = ImageDraw.Draw(simg)
    ds.rounded_rectangle([14, 14, Ws - 14, Hs - 14], radius=24, fill=(250, 251, 253), outline=(14, 52, 126), width=14)
    f_ds = _font(236, style="black")
    txt_ds = "Driving School"
    bb = ds.textbbox((0, 0), txt_ds, font=f_ds)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    ds.text(((Ws - tw) / 2.0 - bb[0], (Hs - th) / 2.0 - bb[1]), txt_ds, fill=(11, 45, 112), font=f_ds)
    simg.save(os.path.join(TEX_DIR, "driving_school_sign.png"))


def gen_ecotec_cover_and_rotor():
    """Крышка поперечного турбодизеля 'OPEL ECOTEC · DTI 16V' с эмблемой Blitz + текстура тормозного диска."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 31))
    rng = np.random.default_rng(1999)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    # Декоративные продольные рёбра крышки ECOTEC
    for y_rib in [150, 210, 810, 870]:
        dr.rounded_rectangle([70, y_rib, W - 70, y_rib + 22], radius=8, fill=(44, 46, 52), outline=(68, 72, 78), width=2)

    # Фирменная серебристая центральная плашка 'OPEL ECOTEC · DTI 16V'
    dr.rounded_rectangle([76, 305, W - 76, 720], radius=28, fill=(38, 40, 44), outline=(182, 188, 196), width=8)

    # Круглый тёмный медальон-подложка под настоящую 3D-эмблему Opel Blitz слева на крышке!
    cx, cy, r = 225, 512, 92
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(22, 24, 28), outline=(145, 152, 160), width=8)

    # Надписи 'OPEL ECOTEC' и 'DTI 16V' (крупно и контрастно!)
    f_op = _font(86, style="black")
    f_dt = _font(126, style="black")
    dr.text((365, 365), "OPEL ECOTEC", fill=(228, 232, 238), font=f_op)
    dr.line([(365, 480), (915, 480)], fill=(214, 42, 32), width=8)
    dr.text((370, 515), "DTI 16V", fill=(236, 240, 246), font=f_dt)
    img.save(os.path.join(TEX_DIR, "zafira_ecotec_dti_cover.png"))

    # Тормозной диск с радиальной шлифовкой
    Wr = 512
    y, x = np.mgrid[0:Wr, 0:Wr].astype(np.float32) - Wr / 2.0
    rr = np.sqrt(x * x + y * y) / (Wr / 2.0)
    grooves = 0.5 + 0.5 * np.sin(rr * 240.0) * 0.4 + 0.25 * np.sin(rr * 95.0)
    base = np.clip(np.where(rr < 0.54, 78.0, 155.0 + 38.0 * grooves), 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_zafira_gauge_cluster()
    gen_zafira_mid_radio_and_ac()
    gen_fabric_and_optics_bumps()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_ecotec_cover_and_rotor()
    print(f"[textures] Generated all Opel Zafira A (1999) 2.0 DTI 16V textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
