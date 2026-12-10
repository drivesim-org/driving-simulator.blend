# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Mercedes-Benz E-Class W210 (1999 Facelift / Mopf) · E 270 CDI (OM 612, 170 л.с.):
1. Обновлённая приборка W210 Mopf 1999 (часы/ОЖ/топливо слева, огромный спидометр 0..260
   с центральным янтарным матричным БК 'E 270 CDI · 170 PS' по центру, тахометр 0..6000 справа);
2. Цифровой 2-зонный климат-контроль Mercedes-Benz THERMOTRONIC (21.5°C | AUTO | 21.5°C);
3. Мультимедиа/навигация Mercedes-Benz COMAND 2.0 с картой Штутгарта (STUTTGART · B14 -> A81);
4. Глянцевый каповый орех Mercedes Wurzelnuss;
5. Немецкий евро-номер Штутгарта 'S E2 199' (TÜV 01 + герб Баден-Вюртемберга) + карта тиснения;
6. Деколь DriveSim.org (RGBA), рамка номера DriveSim.org, световой короб 'Driving School';
7. Серебристо-чёрная крышка двигателя 'MERCEDES-BENZ · 270 CDI' со звездой;
8. Оптическая призма задних фонарей Mopf, тормозной диск, кожа и перфорация Quarz!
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
    elif style == "serif":
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_mb_star_2d(dr, cx, cy, r_outer, ring_col=(218, 224, 232), fill_col=(228, 234, 242), width=10):
    """Рисует аутентичную 3-лучевую звезду Mercedes-Benz в кольце на 2D-текстурах."""
    dr.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], outline=ring_col, width=width)
    r_in = r_outer * 0.90
    r_hub = r_outer * 0.16
    for i in range(3):
        ang = math.radians(-90 + i * 120)
        a_l = ang - math.radians(52)
        a_r = ang + math.radians(52)
        tip = (cx + r_in * math.cos(ang), cy + r_in * math.sin(ang))
        p_l = (cx + r_hub * math.cos(a_l), cy + r_hub * math.sin(a_l))
        p_r = (cx + r_hub * math.cos(a_r), cy + r_hub * math.sin(a_r))
        dr.polygon([tip, p_l, (cx, cy)], fill=fill_col)
        dr.polygon([tip, (cx, cy), p_r], fill=(int(fill_col[0] * 0.72), int(fill_col[1] * 0.72), int(fill_col[2] * 0.74)))


def gen_gauge_cluster_w210():
    """
    Обновлённая приборная панель Mercedes-Benz E-Class W210 Mopf 1999 (Avantgarde/Elegance):
    - 3 глубоких круглых шкалы в трапециевидном корпусе:
      - СЛЕВА: температура ОЖ (40..120°C) + уровень топлива (0..1/1) + ЖК-часы;
      - ПО ЦЕНТРУ: большой спидометр 0..260 км/ч с центральным янтарно-матричным БК Mopf 1999 ('E 270 CDI · 170 PS');
      - СПРАВА: тахометр дизеля 0..60 x100 об/мин (красная зона 45..60) + ЖК-индикатор одометра/температуры.
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (16, 17, 20))
    dr = ImageDraw.Draw(img)

    # Тёмно-антрацитовая матовая маска приборки с мягкими хромированными кольцами
    dr.rounded_rectangle([18, 18, W - 18, H - 18], radius=56, fill=(20, 22, 26), outline=(54, 58, 66), width=5)

    # --- 1. ЛЕВЫЙ КОЛОДЕЦ: Уровень топлива (верх), Температура ОЖ (низ) + Часы ---
    cx_l, cy_l, r_l = 370, 410, 232
    dr.ellipse([cx_l - r_l, cy_l - r_l, cx_l + r_l, cy_l + r_l], fill=(13, 14, 18), outline=(206, 212, 222), width=10)
    dr.ellipse([cx_l - r_l + 14, cy_l - r_l + 14, cx_l + r_l - 14, cy_l + r_l - 14], outline=(110, 116, 126), width=2)

    # Верхняя дуга: Топливо (0 -> 1/2 -> 1/1)
    for i in range(9):
        frac = i / 8.0
        ang = math.radians(215 + frac * 110)
        col = (230, 130, 25) if i <= 1 else (238, 242, 248)
        x1, y1 = cx_l + (r_l - 42) * math.cos(ang), cy_l + (r_l - 42) * math.sin(ang)
        x2, y2 = cx_l + (r_l - 18) * math.cos(ang), cy_l + (r_l - 18) * math.sin(ang)
        dr.line([x1, y1, x2, y2], fill=col, width=4 if i % 4 == 0 else 2)
    for frac, lbl in [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")]:
        ang = math.radians(215 + frac * 110)
        tx, ty = cx_l + (r_l - 76) * math.cos(ang), cy_l + (r_l - 76) * math.sin(ang)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(235, 240, 248), font=f)
    dr.text((cx_l - 46, cy_l - 108), "DIESEL", fill=(195, 202, 214), font=_font(22, bold=True))

    # Нижняя дуга: Температура ОЖ (40 -> 80 -> 120 °C)
    for i in range(9):
        frac = i / 8.0
        ang = math.radians(145 - frac * 110)
        col = (232, 38, 32) if i >= 7 else (238, 242, 248)
        x1, y1 = cx_l + (r_l - 42) * math.cos(ang), cy_l + (r_l - 42) * math.sin(ang)
        x2, y2 = cx_l + (r_l - 18) * math.cos(ang), cy_l + (r_l - 18) * math.sin(ang)
        dr.line([x1, y1, x2, y2], fill=col, width=4 if i % 4 == 0 else 2)
    for frac, lbl in [(0.0, "40"), (0.5, "80"), (1.0, "120")]:
        ang = math.radians(145 - frac * 110)
        tx, ty = cx_l + (r_l - 76) * math.cos(ang), cy_l + (r_l - 76) * math.sin(ang)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(235, 240, 248), font=f)
    dr.text((cx_l - 18, cy_l + 68), "°C", fill=(195, 202, 214), font=_font(24, bold=True))

    # Нижнее окошко цифровых часов W210 Mopf (янтарная подсветка Mercedes!)
    dr.rounded_rectangle([cx_l - 88, cy_l + 135, cx_l + 88, cy_l + 198], radius=8, fill=(58, 34, 8), outline=(115, 76, 28), width=2)
    dr.text((cx_l - 58, cy_l + 146), "14:28", fill=(255, 186, 62), font=_font(38, bold=True))

    # Стрелки топлива (~3/4) и температуры (85°C)
    for (cy_n, ang_deg) in [(cy_l - 38, 215 + 0.78 * 110), (cy_l + 38, 145 - 0.56 * 110)]:
        ang = math.radians(ang_deg)
        dr.line([cx_l - 18 * math.cos(ang), cy_n - 18 * math.sin(ang),
                 cx_l + 148 * math.cos(ang), cy_n + 148 * math.sin(ang)], fill=(248, 102, 28), width=8)
        dr.ellipse([cx_l - 16, cy_n - 16, cx_l + 16, cy_n + 16], fill=(26, 28, 34), outline=(120, 126, 136), width=3)

    # --- 2. ЦЕНТРАЛЬНЫЙ ГЛАВНЫЙ КОЛОДЕЦ: СПИДОМЕТР 0..260 + МАТРИЧНЫЙ БК MOPF 1999! ---
    cx_s, cy_s, r_s = 1024, 396, 336
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(12, 13, 16), outline=(218, 224, 232), width=12)
    dr.ellipse([cx_s - r_s + 16, cy_s - r_s + 16, cx_s + r_s - 16, cy_s + r_s - 16], outline=(130, 136, 146), width=2)

    for v in range(0, 265, 5):
        frac = v / 260.0
        ang = math.radians(142 + frac * 256)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 24
        r_in = r_out - (30 if is_maj else (19 if is_mid else 11))
        col = (242, 245, 250)
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_s - 84
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(36 if v % 40 == 0 else 28, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=col, font=f)

    dr.text((cx_s - 42, cy_s - 186), "km/h", fill=(215, 220, 230), font=_font(28, bold=True))

    # Центральный ЯНТАРНЫЙ МАТРИЧНЫЙ ДИСПЛЕЙ БК W210 MOPF 1999!
    mx1, my1, mx2, my2 = cx_s - 178, cy_s + 66, cx_s + 178, cy_s + 242
    dr.rounded_rectangle([mx1, my1, mx2, my2], radius=12, fill=(52, 28, 6), outline=(145, 92, 30), width=4)
    dr.line([mx1 + 14, my1 + 62, mx2 - 14, my1 + 62], fill=(225, 145, 38), width=2)
    dr.text((mx1 + 26, my1 + 16), "E 270 CDI · 170 PS", fill=(255, 188, 56), font=_font(31, bold=True))
    dr.text((mx1 + 36, my1 + 74), "6.4 l/100km", fill=(255, 196, 74), font=_font(36, bold=True))
    dr.text((mx1 + 48, my1 + 124), "124850 km  ·  +18.5°C", fill=(242, 168, 48), font=_font(24, bold=True))

    # Стрелка спидометра (на 0 км/ч)
    ang_0 = math.radians(142)
    dr.line([cx_s - 38 * math.cos(ang_0), cy_s - 38 * math.sin(ang_0),
             cx_s + 245 * math.cos(ang_0), cy_s + 245 * math.sin(ang_0)], fill=(248, 102, 28), width=12)
    dr.ellipse([cx_s - 32, cy_s - 32, cx_s + 32, cy_s + 32], fill=(24, 26, 30), outline=(175, 180, 190), width=4)

    # --- 3. ПРАВЫЙ КОЛОДЕЦ: ТАХОМЕТР ДИЗЕЛЯ (0..60 x100 об/мин, красная зона 45..60) ---
    cx_r, cy_r, r_r = 1678, 410, 232
    dr.ellipse([cx_r - r_r, cy_r - r_r, cx_r + r_r, cy_r + r_r], fill=(13, 14, 18), outline=(206, 212, 222), width=10)
    dr.ellipse([cx_r - r_r + 14, cy_r - r_r + 14, cx_r + r_r - 14, cy_r + r_r - 14], outline=(110, 116, 126), width=2)

    for i in range(61):
        frac = i / 60.0
        ang = math.radians(135 + frac * 255)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        is_red = (i >= 45)
        col = (232, 34, 30) if is_red else (238, 242, 248)
        r_out = r_r - 20
        r_in = r_out - (28 if is_maj else (17 if is_mid else 10))
        dr.line([cx_r + r_in * math.cos(ang), cy_r + r_in * math.sin(ang),
                 cx_r + r_out * math.cos(ang), cy_r + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_r - 72
            tx, ty = cx_r + rt * math.cos(ang), cy_r + rt * math.sin(ang)
            f = _font(36, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=col, font=f)

    # Красная дуга дизеля 45..60
    for a_deg in np.linspace(135 + 0.75 * 255, 135 + 255, 36):
        ang = math.radians(a_deg)
        dr.line([cx_r + (r_r - 44) * math.cos(ang), cy_r + (r_r - 44) * math.sin(ang),
                 cx_r + (r_r - 20) * math.cos(ang), cy_r + (r_r - 20) * math.sin(ang)],
                fill=(228, 30, 26), width=4)

    dr.text((cx_r - 48, cy_r - 92), "1/min\nx 100", fill=(195, 202, 214), font=_font(22, bold=True))
    # Окошко 6-МКПП / температуры
    dr.rounded_rectangle([cx_r - 88, cy_r + 135, cx_r + 88, cy_r + 198], radius=8, fill=(58, 34, 8), outline=(115, 76, 28), width=2)
    dr.text((cx_r - 58, cy_r + 146), "6-GANG", fill=(255, 186, 62), font=_font(30, bold=True))

    # Стрелка тахометра (~780 об/мин, ровный холостой ход 5-цил. OM 612!)
    ang_rpm = math.radians(135 + (7.8 / 60.0) * 255)
    dr.line([cx_r - 28 * math.cos(ang_rpm), cy_r - 28 * math.sin(ang_rpm),
             cx_r + 178 * math.cos(ang_rpm), cy_r + 178 * math.sin(ang_rpm)], fill=(248, 102, 28), width=10)
    dr.ellipse([cx_r - 24, cy_r - 24, cx_r + 24, cy_r + 24], fill=(24, 26, 30), outline=(165, 170, 180), width=3)

    img.save(os.path.join(TEX_DIR, "gauge_cluster_w210_mopf.png"))


def gen_thermotronic():
    """Цифровой 2-зонный климат-контроль Mercedes-Benz THERMOTRONIC (W210 Mopf 1999)."""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=(24, 26, 31), outline=(62, 66, 74), width=3)

    # Центральный широкий ЖК-дисплей THERMOTRONIC (тёплый янтарно-серый контрастный LCD Mercedes!)
    dr.rounded_rectangle([182, 24, 842, 162], radius=8, fill=(64, 42, 14), outline=(128, 92, 42), width=3)
    dr.text((208, 42), "21.5°C", fill=(255, 198, 78), font=_font(56, bold=True))
    dr.text((452, 42), "AUTO", fill=(255, 206, 98), font=_font(36, bold=True))
    dr.text((420, 96), "THERMOTRONIC", fill=(242, 172, 58), font=_font(22, bold=True))
    dr.text((642, 42), "21.5°C", fill=(255, 198, 78), font=_font(56, bold=True))
    # Полоски вентилятора по центру внизу экрана
    for b in range(6):
        dr.rectangle([442 + b * 24, 146 - b * 4, 456 + b * 24, 152], fill=(255, 198, 78))

    # Боковые кнопки температуры (синяя / красная слева и справа)
    for x_b in [24, 864]:
        dr.rounded_rectangle([x_b, 26, x_b + 136, 92], radius=8, fill=(36, 38, 44), outline=(78, 82, 90), width=2)
        dr.polygon([(x_b + 68, 40), (x_b + 46, 74), (x_b + 90, 74)], fill=(232, 56, 42))
        dr.rounded_rectangle([x_b, 102, x_b + 136, 168], radius=8, fill=(36, 38, 44), outline=(78, 82, 90), width=2)
        dr.polygon([(x_b + 68, 154), (x_b + 46, 120), (x_b + 90, 120)], fill=(48, 142, 245))

    # Два ряда фирменных кнопок Mercedes (AUTO, EC, REST, MAX, обдув, рециркуляция)
    btns = ["AUTO", "MAX", "AIR", "FAN -", "FAN +", "EC", "REST", "AUTO"]
    bw = 114
    for idx, lbl in enumerate(btns):
        bx = 24 + idx * (bw + 8)
        dr.rounded_rectangle([bx, 206, bx + bw, 354], radius=8, fill=(32, 35, 41), outline=(74, 78, 86), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (bw - (bb[2] - bb[0])) / 2, 264), lbl, fill=(238, 242, 248), font=f)
        if lbl in ("AUTO", "EC"):
            dr.rectangle([bx + 36, 224, bx + bw - 36, 234], fill=(245, 72, 42))

    img.save(os.path.join(TEX_DIR, "thermotronic_panel.png"))


def gen_comand20():
    """Штатная 2-DIN навигация/мультимедиа Mercedes-Benz COMAND 2.0 (W210 Mopf 1999)."""
    W, H = 1024, 576
    img = Image.new("RGB", (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=(24, 26, 30), outline=(66, 70, 78), width=3)

    # Щель CD-привода навигации + подпись Mercedes-Benz COMAND 2.0
    dr.rectangle([250, 24, 774, 38], fill=(8, 9, 11))
    dr.text((280, 48), "Mercedes-Benz  COMAND 2.0", fill=(208, 214, 224), font=_font(28, bold=True))

    # Цветной 5" экран навигации COMAND 2.0 (карта Штутгарта!)
    sx1, sy1, sx2, sy2 = 228, 92, 796, 444
    dr.rounded_rectangle([sx1 - 6, sy1 - 6, sx2 + 6, sy2 + 6], radius=6, fill=(10, 12, 16), outline=(82, 86, 94), width=2)
    dr.rectangle([sx1, sy1, sx2, sy2], fill=(226, 224, 206))
    # Парки и реки Штутгарта (Neckar)
    dr.polygon([(sx1, sy1), (sx1 + 170, sy1), (sx1 + 125, sy2), (sx1, sy2)], fill=(192, 218, 174))
    dr.line([(sx1 + 430, sy1), (sx1 + 380, sy2)], fill=(72, 138, 232), width=18)
    # Магистрали B14 / A81
    dr.line([(sx1, sy1 + 185), (sx2, sy1 + 120)], fill=(248, 210, 68), width=14)
    dr.line([(sx1 + 145, sy1), (sx1 + 335, sy2)], fill=(242, 162, 52), width=15)
    # Активный маршрут к заводу Mercedes-Benz в Зиндельфингене / Штутгарте
    dr.line([(sx1 + 275, sy2 - 36), (sx1 + 275, sy1 + 152), (sx1 + 440, sy1 + 136)], fill=(224, 34, 28), width=9)
    dr.polygon([(sx1 + 275, sy1 + 225), (sx1 + 255, sy1 + 272), (sx1 + 295, sy1 + 272)], fill=(18, 48, 152))
    # Верхняя и нижняя статусные полосы COMAND 2.0 (янтарно-графитовый стиль Mercedes!)
    dr.rectangle([sx1, sy1, sx2, sy1 + 44], fill=(24, 28, 36))
    dr.text((sx1 + 16, sy1 + 8), "STUTTGART   B14 -> A81", fill=(255, 198, 76), font=_font(24, bold=True))
    dr.rectangle([sx1, sy2 - 42, sx2, sy2], fill=(24, 28, 36))
    dr.text((sx1 + 16, sy2 - 34), "SWR3 92.2 MHz   NAVI   14:28", fill=(235, 240, 248), font=_font(22, bold=True))

    # Левые и правые столбцы кнопок COMAND
    left_btns = ["RADIO", "CD", "NAVI", "MAP", "SYS"]
    right_btns = ["TEL", "SVC", "MUTE", "INFO", "RET"]
    for i, lbl in enumerate(left_btns):
        y = 102 + i * 64
        dr.rounded_rectangle([28, y, 188, y + 50], radius=6, fill=(36, 39, 46), outline=(74, 78, 86), width=2)
        dr.text((54, y + 12), lbl, fill=(242, 186, 68), font=_font(22, bold=True))
    for i, lbl in enumerate(right_btns):
        y = 102 + i * 64
        dr.rounded_rectangle([836, y, 996, y + 50], radius=6, fill=(36, 39, 46), outline=(74, 78, 86), width=2)
        dr.text((870, y + 12), lbl, fill=(242, 186, 68), font=_font(22, bold=True))

    # Две фирменные крутилки COMAND 2.0 по нижним углам + цифровая клавиатура телефона!
    for cx in [108, 916]:
        dr.ellipse([cx - 52, 456, cx + 52, 560], fill=(32, 35, 42), outline=(156, 162, 172), width=4)
        dr.ellipse([cx - 36, 472, cx + 36, 544], fill=(22, 24, 28), outline=(86, 90, 98), width=2)
    for i in range(6):
        bx = 236 + i * 92
        dr.rounded_rectangle([bx, 474, bx + 80, 536], radius=6, fill=(36, 39, 46), outline=(74, 78, 86), width=2)
        dr.text((bx + 30, 490), str(i + 1), fill=(240, 244, 250), font=_font(26, bold=True))

    img.save(os.path.join(TEX_DIR, "comand20_panel.png"))


def gen_wood_wurzelnuss():
    """Текстура глянцевого капового ореха Mercedes-Benz Wurzelnuss (богатые глубокие вихри и глазки капа)."""
    W, H = 1024, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = x / W * 6.5
    yn = y / H * 3.2
    swirl = (
        np.sin(xn * 2.9 + np.sin(yn * 4.5) * 1.5) * 0.45
        + np.sin(xn * 7.8 - yn * 5.2 + np.cos(xn * 2.8 + yn * 3.4) * 2.1) * 0.30
        + np.cos(xn * 16.0 + yn * 12.0 + np.sin(xn * 6.2) * 1.9) * 0.15
        + np.sin(yn * 24.0 + np.sin(xn * 8.5) * 2.2) * 0.10
    )
    rng = np.random.default_rng(210)
    burl = np.zeros_like(swirl)
    for _ in range(44):
        bx = rng.uniform(0, W)
        by = rng.uniform(0, H)
        br = rng.uniform(16, 58)
        d = np.sqrt(((x - bx) / 1.35) ** 2 + (y - by) ** 2)
        burl += np.exp(-((d / br) ** 2)) * np.cos(d * 0.28) * 0.68

    t = np.clip(0.48 + 0.36 * swirl + 0.28 * burl, 0.0, 1.0)
    # Благородный тёмный красновато-коричневый орех Mercedes Wurzelnuss
    r = np.clip((32 + 132 * (t ** 1.15)), 0, 255).astype(np.uint8)
    g = np.clip((12 + 64 * (t ** 1.40)), 0, 255).astype(np.uint8)
    b = np.clip((4 + 20 * (t ** 1.65)), 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(os.path.join(TEX_DIR, "wood_wurzelnuss.png"))


def gen_license_plate():
    """
    Фотореалистичный немецкий евро-номер Штутгарта: 'S E2 199' (родина Mercedes-Benz!)
    + жёлтая наклейка TÜV '01' + герб Баден-Вюртемберга / Штутгарта + карта рельефа тиснения!
    """
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (235, 237, 240))
    bump = Image.new("L", (W, H), 110)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.45) * np.sin((xx - yy) * 0.45)) * 4.5
    arr = np.clip(np.array(img, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)

    # Внешний штампованный алюминиевый кант + чёрная обводка DIN
    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, fill=None, outline=(195, 198, 202), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=(16, 16, 18), width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=245, width=18)

    # Синяя европолоса слева (RAL 5005)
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

    # Текст номера: S   E2 199 (Штутгарт!)
    f_main = _font(208, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "S", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(285, y_txt, "S")
    draw_embossed_text(630, y_txt, "E2 199")

    # Верхняя наклейка TÜV '01' (Штутгарт, 1999 + 2 года -> 01!)
    tx, ty, tr = 520, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(242, 198, 36), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(246, 206, 52), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "01", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Нижняя гербовая печать Баден-Вюртемберга (золотой щит с 3 чёрными львами — Штутгарт!)
    gx, gy, gr = 520, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(242, 200, 32), outline=(25, 25, 28))
    # Три чёрных льва Баден-Вюртемберга
    for ly in [gy - 11, gy - 2, gy + 7]:
        dr.rectangle([gx - 11, ly, gx + 11, ly + 4], fill=(20, 20, 24))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "license_plate_de_bump.png"))

    # Нижняя рекламная полоса чёрной рамки номера ("DriveSim.org")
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
    """Деколь DriveSim.org (RGBA), световой короб 'Driving School' и призмы задних фонарей."""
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

    Wp = 512
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 38.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 42.0) * np.sin(py / Wp * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.62 * ribs_h + 0.38 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_engine_cover_cdi():
    """Характерная серебристо-чёрная крышка OM 612 'MERCEDES-BENZ · 270 CDI' со звездой!"""
    W, H = 1024, 1536
    img = Image.new("RGB", (W, H), (28, 30, 34))
    rng = np.random.default_rng(612)
    noise = rng.integers(-5, 6, size=(H, W, 3), dtype=np.int16)
    arr = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Центральная серебристая алюминиевая полоса Mercedes-Benz CDI + боковые продольные рёбра
    dr.rounded_rectangle([96, 72, W - 96, H - 72], radius=48, fill=(168, 174, 182), outline=(92, 96, 104), width=8)
    dr.rounded_rectangle([140, 120, W - 140, H - 120], radius=32, fill=(32, 34, 38), outline=(196, 202, 210), width=6)

    # 5 продольных канавок (отсылка к 5 цилиндрам R5 OM 612!)
    for ix in range(5):
        x_rib = 230 + ix * 140
        dr.rectangle([x_rib - 8, 150, x_rib + 8, 410], fill=(158, 164, 172))
        dr.rectangle([x_rib - 8, 1140, x_rib + 8, 1380], fill=(158, 164, 172))

    # Звезда Mercedes по центру крышки
    _draw_mb_star_2d(dr, W // 2, 620, 148, ring_col=(228, 234, 242), fill_col=(236, 240, 246), width=16)

    # Надпись MERCEDES-BENZ и 270 CDI
    f_mb = _font(64, bold=True, style="serif")
    t_mb = "MERCEDES-BENZ"
    bb = dr.textbbox((0, 0), t_mb, font=f_mb)
    dr.text(((W - (bb[2] - bb[0])) / 2.0, 825), t_mb, fill=(224, 230, 238), font=f_mb)

    f_cdi = _font(118, bold=True)
    t_cdi = "270 CDI"
    bb2 = dr.textbbox((0, 0), t_cdi, font=f_cdi)
    dr.text(((W - (bb2[2] - bb2[0])) / 2.0, 925), t_cdi, fill=(238, 242, 248), font=f_cdi)

    f_sub = _font(36, bold=True)
    t_sub = "COMMON RAIL · 20V · R5"
    bb3 = dr.textbbox((0, 0), t_sub, font=f_sub)
    dr.text(((W - (bb3[2] - bb3[0])) / 2.0, 1068), t_sub, fill=(182, 188, 198), font=f_sub)

    img.save(os.path.join(TEX_DIR, "cdi_engine_badge.png"))


def gen_brake_rotor():
    """Радиальная текстура тормозного диска."""
    W = 512
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) - W / 2.0
    r = np.sqrt(x * x + y * y) / (W / 2.0)
    grooves = 0.5 + 0.5 * np.sin(r * 240.0) * 0.4 + 0.25 * np.sin(r * 95.0)
    base = np.where(r < 0.54, 78.0, 155.0 + 38.0 * grooves)
    base = np.clip(base, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB")
    img.save(os.path.join(TEX_DIR, "brake_rotor_tex.png"))


def gen_leather_textures():
    """Фактура кожи Quarz и перфорированной кожи Mercedes W210."""
    W = 512
    rng = np.random.default_rng(211)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    img_l = Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1))
    img_l.save(os.path.join(TEX_DIR, "leather_grain_bump.png"))

    # Перфорированная кожа Quarz Beige (для центральных вставок кресел Avantgarde/Elegance)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    holes = (np.sin(xx * math.pi / 8.0) ** 2) * (np.sin(yy * math.pi / 8.0) ** 2)
    dot_mask = np.where(holes > 0.86, -34.0, 0.0)
    a = rng.normal(0, 6, (W, W, 1)).astype(np.float32)
    base = np.array([216, 204, 184], dtype=np.float32)
    tex = np.clip(base + a + dot_mask[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(tex, "RGB").filter(ImageFilter.GaussianBlur(radius=0.4)).save(os.path.join(TEX_DIR, "leather_perf_tex.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_gauge_cluster_w210()
    gen_thermotronic()
    gen_comand20()
    gen_wood_wurzelnuss()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_engine_cover_cdi()
    gen_brake_rotor()
    gen_leather_textures()
    print(f"[textures] Generated all W210 Mopf textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
