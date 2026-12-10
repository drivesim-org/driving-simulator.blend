# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC (X25XE, 170 л.с., RWD):
1. omega_gauge_cluster.png — янтарно-жёлтая (#FFAA22) 4-шкальная приборка Omega B2 (фото 01!):
   Температура ОЖ (°C), тахометр 0..7 x1000 rpm, спидометр 0..260 km/h ('OMEGA 2.5 V6'), топливо (75 L);
2. omega_cid_display.png — крупный центральный бортовой дисплей Opel CID/GID
   ('15:20 · 21.0°C · OMEGA B2 V6' + навигационная карта Рюссельсхайма);
3. omega_ecc_climate.png — 2-зонный цифровой климат-контроль Opel ECC ('21.5°C' | AUTO | ECO | '21.5°C', фото 01!);
4. omega_ncdc_2013.png — штатная 2-DIN система Opel NCDC 2013 / CCR 2006 с 4-позиционной крестовиной,
   цифровым блоком 1..9, CD-слотом и кнопкой аварийки (1-в-1 с фото 01!);
5. wood_omega_walnut.png — глянцевое тёмно-янтарное дерево Omega B2 Executive (фото 01!);
6. license_plate_de.png + bump — немецкий евро-номер 'GG OB 199' (Грос-Герау / Рюссельсхайм, TÜV '01',
   герб Гессена) + рамка 'DriveSim.org · Opel Omega B2 2.5 V6';
7. drivesim_decal.png + driving_school_sign.png + taillight_prism_bump.png;
8. ecotec_v6_badge.png — шильдик впуска 'OPEL ECOTEC · V6 2.5 24V' (X25XE Dual-Ram);
9. brake_rotor_tex.png, omega_leather_bump.png, omega_velour_tex.png.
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
            "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_omega_gauge_cluster():
    """
    Аутентичная 4-шкальная янтарно-жёлтая (#FFAA22) приборка Opel Omega B2 (1999 Facelift, фото 01!):
    - Слева малый: температура ОЖ (°C);
    - Центр-лево большой: ТАХОМЕТР 0..7 x1000 1/min (красная зона 6500..7000);
    - Центр-право большой: СПИДОМЕТР 0..260 km/h + одометр + надпись 'OMEGA 2.5 V6';
    - Справа малый: уровень топлива (75 L)!
    """
    W, H = 2048, 720
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=48, fill=(22, 24, 28), outline=(60, 64, 72), width=4)

    amber = (255, 170, 34)       # Фирменный янтарно-жёлтый Opel #FFAA22!
    amber_hi = (255, 198, 74)
    amber_dim = (196, 132, 32)
    red_zone = (238, 38, 24)
    dial_bg = (30, 34, 40)       # Слегка графитово-серый тон шкал Omega B2 (как на фото 01!)

    # --- 1. ЛЕВЫЙ МАЛЫЙ — ТЕМПЕРАТУРА ОЖ (°C) ---
    cx_w, cy_w, r_w = 228, 452, 158
    dr.ellipse([cx_w - r_w, cy_w - r_w, cx_w + r_w, cy_w + r_w], fill=dial_bg, outline=(96, 102, 112), width=6)
    for k in range(13):
        ang = math.radians(175 + (k / 12.0) * 190)
        col = red_zone if k >= 10 else amber_hi
        dr.line([cx_w + (r_w - 28) * math.cos(ang), cy_w + (r_w - 28) * math.sin(ang),
                 cx_w + (r_w - 12) * math.cos(ang), cy_w + (r_w - 12) * math.sin(ang)],
                fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.15, "80"), (0.50, "90"), (0.85, "100")]:
        ang = math.radians(175 + frac * 190)
        tx, ty = cx_w + (r_w - 58) * math.cos(ang), cy_w + (r_w - 58) * math.sin(ang)
        f = _font(25, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=amber_hi, font=f)
    dr.text((cx_w - 20, cy_w + 54), "°C", fill=amber, font=_font(26, bold=True))

    # --- 2. КРУПНЫЙ ЦЕНТР-ЛЕВО — ТАХОМЕТР (0..7 x1000 1/min, фото 01!) ---
    cx_t, cy_t, r_t = 716, 376, 286
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=dial_bg, outline=(104, 110, 120), width=8)
    for i in range(71):
        frac = i / 70.0
        ang = math.radians(138 + frac * 264)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = red_zone if i >= 64 else (amber_hi if is_maj else amber)
        r_out = r_t - 18
        r_in = r_out - (30 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_t - 82
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(44, bold=True)
            txt = str(i // 10)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 62, cy_t + 96), "1/min x 1000", fill=amber_dim, font=_font(22, bold=True))
    dr.text((cx_t - 88, cy_t + 148), "OMEGA 2.5 V6", fill=amber_hi, font=_font(28, bold=True))

    # --- 3. КРУПНЫЙ ЦЕНТР-ПРАВО — СПИДОМЕТР (0..260 km/h, фото 01!) ---
    cx_s, cy_s, r_s = 1332, 376, 286
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=dial_bg, outline=(104, 110, 120), width=8)
    for v in range(0, 265, 5):
        frac = v / 260.0
        ang = math.radians(138 + frac * 264)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 18
        r_in = r_out - (28 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=amber_hi if is_maj else amber, width=4 if is_maj else 2)
        if is_maj:
            rt = r_s - 78
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(32, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=amber_hi, font=f)
    dr.text((cx_s - 36, cy_s + 158), "km/h", fill=amber, font=_font(26, bold=True))
    # Одометр в центре-верху и суточный пробег снизу (1-в-1 с фото 01!)
    dr.rounded_rectangle([cx_s - 94, cy_s - 102, cx_s + 94, cy_s - 50], radius=6,
                         fill=(48, 28, 6), outline=(176, 114, 24), width=3)
    dr.text((cx_s - 76, cy_s - 95), "128450", fill=amber_hi, font=_font(34, bold=True))
    dr.rounded_rectangle([cx_s - 70, cy_s + 88, cx_s + 70, cy_s + 132], radius=6,
                         fill=(48, 28, 6), outline=(164, 108, 22), width=2)
    dr.text((cx_s - 48, cy_s + 94), "342.8", fill=amber, font=_font(28, bold=True))

    # --- 4. ПРАВЫЙ МАЛЫЙ — УРОВЕНЬ ТОПЛИВА (75 L) ---
    cx_f, cy_f, r_f = 1820, 452, 158
    dr.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=dial_bg, outline=(96, 102, 112), width=6)
    for k in range(13):
        ang = math.radians(175 + (k / 12.0) * 190)
        col = red_zone if k <= 2 else amber_hi
        dr.line([cx_f + (r_f - 28) * math.cos(ang), cy_f + (r_f - 28) * math.sin(ang),
                 cx_f + (r_f - 12) * math.cos(ang), cy_f + (r_f - 12) * math.sin(ang)],
                fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.12, "R"), (0.50, "1/2"), (0.88, "1/1")]:
        ang = math.radians(175 + frac * 190)
        tx, ty = cx_f + (r_f - 58) * math.cos(ang), cy_f + (r_f - 58) * math.sin(ang)
        f = _font(24, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=amber_hi, font=f)
    dr.text((cx_f - 30, cy_f + 54), "75 L", fill=amber, font=_font(25, bold=True))

    # Контрольные индикаторы между шкалами
    dr.polygon([(974, 112), (1004, 94), (1004, 130)], fill=(45, 225, 70))
    dr.polygon([(1074, 112), (1044, 94), (1044, 130)], fill=(45, 225, 70))
    dr.ellipse([1012, 146, 1036, 170], fill=(255, 178, 36))

    # Фирменные светящиеся янтарно-белые стрелки Opel Omega B2!
    for (cx, cy, length, ang_deg) in [
        (cx_w, cy_w, 114, 175 + 0.50 * 190),                   # 90°C
        (cx_t, cy_t, 222, 138 + (7.5 / 70.0) * 264),           # ~750 rpm холостой V6!
        (cx_s, cy_s, 222, 138.0),                              # 0 km/h
        (cx_f, cy_f, 114, 175 + 0.78 * 190),                   # ~3/4 бака
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 32 * math.cos(ang), cy - 32 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=(255, 206, 86), width=10 if length > 150 else 7)
        rc = 26 if length > 150 else 18
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(20, 22, 26), outline=(108, 112, 122), width=3)

    img.save(os.path.join(TEX_DIR, "omega_gauge_cluster.png"))


def gen_omega_cid_ecc_ncdc():
    """
    Уникальная электроника обновлённой центральной консоли Opel Omega B2 (1999 Facelift, фото 01!):
    1. omega_cid_display.png — крупный цветной/янтарный бортовой дисплей Opel CID/GID
       ('15:20 · 21.0°C · OMEGA B2 V6' + навигационная карта Рюссельсхайма, как на фото 01!);
    2. omega_ecc_climate.png — 2-зонный цифровой климат-контроль ECC ('21.5°C' | AUTO | ECO | '21.5°C');
    3. omega_ncdc_2013.png — 2-DIN головное устройство Opel NCDC 2013 / CCR 2006 (1-в-1 с фото 01!).
    """
    amber = (255, 170, 34)
    amber_hi = (255, 198, 72)

    # 1. Центральный бортовой дисплей Opel CID/GID (верхний экран справа от приборки, фото 01!)
    Wc, Hc = 1024, 640
    cimg = Image.new("RGB", (Wc, Hc), (16, 18, 22))
    dc = ImageDraw.Draw(cimg)
    dc.rounded_rectangle([12, 12, Wc - 12, Hc - 12], radius=22, fill=(22, 24, 28), outline=(74, 78, 88), width=6)

    # Внутренний экран CID: верхняя янтарная статусная строка + нижняя цветная карта навигации Opel NCDC!
    sx1, sy1, sx2, sy2 = 34, 34, Wc - 34, Hc - 34
    dc.rounded_rectangle([sx1, sy1, sx2, sy2], radius=12, fill=(44, 26, 6), outline=(210, 138, 26), width=4)

    # Верхняя яркая янтарная строка CID/GID (требование промпта: '15:20 · 21.0°C · OMEGA B2 V6'!)
    dc.rectangle([sx1 + 4, sy1 + 4, sx2 - 4, sy1 + 124], fill=(42, 24, 5))
    dc.text((sx1 + 26, sy1 + 26), "15:20  ·  21.0°C", fill=amber_hi, font=_font(56, bold=True))
    dc.text((sx1 + 528, sy1 + 32), "OMEGA B2 V6", fill=amber, font=_font(52, bold=True))
    dc.line([sx1 + 8, sy1 + 126, sx2 - 8, sy1 + 126], fill=(220, 146, 28), width=4)

    # Нижняя цветная навигационная карта CID (как на фото 01: зелёные парки, река Майн, автобаны A60/A67, красный маршрут!)
    mx1, my1, mx2, my2 = sx1 + 6, sy1 + 130, sx2 - 6, sy2 - 82
    dc.rectangle([mx1, my1, mx2, my2], fill=(226, 228, 210))
    dc.polygon([(mx1, my1), (mx1 + 290, my1), (mx1 + 230, my2), (mx1, my2)], fill=(166, 212, 142))
    dc.polygon([(mx2 - 260, my1), (mx2, my1), (mx2, my1 + 220), (mx2 - 180, my1 + 180)], fill=(172, 216, 148))
    dc.line([(mx1, my1 + 110), (mx2, my1 + 68)], fill=(64, 152, 236), width=26)   # река Майн
    dc.line([(mx1 + 80, my2), (mx1 + 440, my1)], fill=(250, 206, 56), width=16)   # A60
    dc.line([(mx1 + 320, my1), (mx2 - 120, my2)], fill=(242, 152, 46), width=18)  # A67
    dc.line([(mx1 + 460, my2 - 20), (mx1 + 460, my1 + 140), (mx2 - 240, my1 + 120)], fill=(222, 32, 32), width=12)
    dc.polygon([(mx1 + 460, my1 + 178), (mx1 + 436, my1 + 230), (mx1 + 484, my1 + 230)], fill=(18, 62, 184))
    dc.text((mx1 + 20, my1 + 14), "RÜSSELSHEIM · A60", fill=(26, 44, 88), font=_font(30, bold=True))

    # Нижняя янтарная строка аудио/БК
    dc.rectangle([sx1 + 4, sy2 - 80, sx2 - 4, sy2 - 4], fill=(38, 22, 5))
    dc.line([sx1 + 8, sy2 - 80, sx2 - 8, sy2 - 80], fill=(195, 128, 24), width=3)
    dc.text((sx1 + 28, sy2 - 64), "OPEL CID  ·  HR3  89.3 MHz   ·   9.8 l/100km", fill=amber_hi, font=_font(36, bold=True))
    cimg.save(os.path.join(TEX_DIR, "omega_cid_display.png"))

    # 2. 2-зонный цифровой климат-контроль Opel Omega B2 ECC (верхняя секция центральной консоли, фото 01!)
    We, He = 1280, 340
    eimg = Image.new("RGB", (We, He), (24, 26, 30))
    de = ImageDraw.Draw(eimg)
    de.rounded_rectangle([8, 8, We - 8, He - 8], radius=12, fill=(28, 30, 35), outline=(66, 70, 78), width=3)

    # Верхняя сплошная тёмная ЖК-полоса 2-зонного ECC (1-в-1 с фото 01: левая темп 21.5°C, пиктограммы обдува/вентилятора/авто, правая темп 21.5°C!)
    de.rounded_rectangle([26, 22, We - 26, 132], radius=8, fill=(24, 16, 8), outline=(72, 64, 52), width=3)
    de.text((54, 42), "21.5°C", fill=amber_hi, font=_font(62, bold=True))
    de.text((312, 52), "AUTO", fill=amber, font=_font(38, bold=True))
    # Шкала скорости вентилятора (янтарные столбики, как на фото 01!)
    for ib in range(6):
        bh = 16 + ib * 8
        bx = 472 + ib * 28
        de.rectangle([bx, 108 - bh, bx + 18, 108], fill=amber_hi if ib < 4 else (92, 62, 18))
    # Силуэт салона и ECO / ECC
    de.text((680, 48), "ECC · ECO", fill=amber_hi, font=_font(42, bold=True))
    de.text((We - 268, 42), "21.5°C", fill=amber_hi, font=_font(62, bold=True))

    # Нижняя панель управления ECC: левая и правая круглые ручки температуры + ряд фирменных круглых кнопок (фото 01!)
    for cx_k in [96, We - 96]:
        de.ellipse([cx_k - 56, 174, cx_k + 56, 286], fill=(34, 37, 44), outline=(126, 132, 142), width=4)
        de.ellipse([cx_k - 36, 194, cx_k + 36, 266], fill=(22, 24, 28), outline=(86, 90, 98), width=2)
    ecc_btns = ["AUTO", "DEF", "REAR", "FAN-", "FAN+", "DIR", "ECO", "REC"]
    for idx, lbl in enumerate(ecc_btns):
        bx = 198 + idx * 110
        de.ellipse([bx, 196, bx + 84, 280], fill=(38, 42, 48), outline=(92, 98, 108), width=3)
        f = _font(20, bold=True)
        bb = de.textbbox((0, 0), lbl, font=f)
        de.text((bx + (84 - (bb[2] - bb[0])) / 2, 226), lbl, fill=amber_hi, font=f)
        if lbl in ("AUTO", "ECO"):
            de.ellipse([bx + 36, 180, bx + 48, 192], fill=amber_hi)
    eimg.save(os.path.join(TEX_DIR, "omega_ecc_climate.png"))

    # 3. 2-DIN головное устройство Opel NCDC 2013 / CCR 2006 (точно по фото 01!)
    Wr, Hr = 1280, 620
    rimg = Image.new("RGB", (Wr, Hr), (28, 30, 35))
    dr = ImageDraw.Draw(rimg)
    dr.rounded_rectangle([8, 8, Wr - 8, Hr - 8], radius=12, fill=(36, 39, 45), outline=(74, 78, 88), width=4)

    # Левая вертикальная колонка: кнопка аварийки (красный треугольник!) + обогрев сиденья / TC (фото 01!)
    dr.rounded_rectangle([24, 26, 152, 594], radius=8, fill=(28, 30, 36), outline=(64, 68, 76), width=2)
    dr.rounded_rectangle([42, 62, 134, 154], radius=8, fill=(44, 48, 56), outline=(86, 90, 98), width=2)
    dr.text((62, 92), "TC", fill=amber_hi, font=_font(34, bold=True))
    # Ярко-красная кнопка аварийной сигнализации (слева на консоли, как на фото 01!)
    dr.rounded_rectangle([42, 232, 134, 326], radius=8, fill=(208, 28, 24), outline=(245, 92, 82), width=3)
    dr.polygon([(88, 250), (60, 306), (116, 306)], outline=(255, 245, 245), width=5)
    dr.rounded_rectangle([42, 412, 134, 504], radius=8, fill=(44, 48, 56), outline=(86, 90, 98), width=2)
    dr.text((52, 444), "SEAT", fill=amber, font=_font(24, bold=True))

    # Правая вертикальная колонка (задняя шторка / обогрев пассажира)
    dr.rounded_rectangle([Wr - 152, 26, Wr - 24, 594], radius=8, fill=(28, 30, 36), outline=(64, 68, 76), width=2)
    for by, lbl in [(62, "SHADE"), (232, "ESP"), (412, "SEAT")]:
        dr.rounded_rectangle([Wr - 134, by, Wr - 42, by + 92], radius=8, fill=(44, 48, 56), outline=(86, 90, 98), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((Wr - 88 - (bb[2] - bb[0]) / 2, by + 32), lbl, fill=amber, font=f)

    # Центральный 2-DIN блок OPEL NCDC 2013 / CCR 2006
    dr.rounded_rectangle([176, 26, Wr - 176, 594], radius=10, fill=(42, 45, 52), outline=(86, 92, 102), width=3)
    # Верхняя прорезь CD + надпись SIEMENS NCDC 2013
    dr.rounded_rectangle([240, 86, 980, 114], radius=6, fill=(12, 13, 16), outline=(78, 82, 90), width=2)
    dr.text((665, 44), "OPEL  NCDC 2013", fill=(224, 228, 236), font=_font(28, bold=True))
    dr.text((246, 46), "CCR 2006 · 4xCD", fill=amber, font=_font(24, bold=True))

    # Левый и правый поворотные энкодеры (громкость и навигация, как на фото 01!)
    for cx_r, lbl in [(296, "VOL"), (984, "OK")]:
        dr.ellipse([cx_r - 58, 206, cx_r + 58, 322], fill=(28, 31, 37), outline=(140, 146, 158), width=5)
        dr.ellipse([cx_r - 36, 228, cx_r + 36, 300], fill=(20, 22, 26), outline=(88, 92, 100), width=2)
        dr.text((cx_r - 22, 250), lbl, fill=amber_hi, font=_font(22, bold=True))

    # Центральная круглая 4-позиционная крестовина навигации (фото 01!)
    cx_n, cy_n, rn = 588, 296, 84
    dr.ellipse([cx_n - rn, cy_n - rn, cx_n + rn, cy_n + rn], fill=(32, 35, 42), outline=(112, 118, 128), width=4)
    dr.text((cx_n - 12, cy_n - 66), "▲", fill=amber_hi, font=_font(26, bold=True))
    dr.text((cx_n - 12, cy_n + 38), "▼", fill=amber_hi, font=_font(26, bold=True))
    dr.text((cx_n - 64, cy_n - 14), "◄", fill=amber_hi, font=_font(26, bold=True))
    dr.text((cx_n + 40, cy_n - 14), "►", fill=amber_hi, font=_font(26, bold=True))
    dr.ellipse([cx_n - 26, cy_n - 26, cx_n + 26, cy_n + 26], fill=(46, 50, 58), outline=(92, 98, 108), width=2)

    # Блок 3x3 кнопок телефона/станций справа от крестовины (1..9, фото 01!)
    for r_i in range(3):
        for c_i in range(3):
            num = r_i * 3 + c_i + 1
            bx = 714 + c_i * 64
            by = 204 + r_i * 58
            dr.rounded_rectangle([bx, by, bx + 52, by + 46], radius=6, fill=(32, 35, 42), outline=(84, 90, 100), width=2)
            dr.text((bx + 18, by + 10), str(num), fill=amber_hi, font=_font(24, bold=True))

    # Кнопки режимов слева от крестовины (NAVI, RADIO, CD, BC, INFO)
    for idx, lbl in enumerate(["NAVI", "RADIO", "CD", "BC"]):
        by = 176 + idx * 54
        dr.rounded_rectangle([386, by, 482, by + 42], radius=6, fill=(32, 35, 42), outline=(84, 90, 100), width=2)
        f = _font(19, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((386 + (96 - (bb[2] - bb[0])) / 2, by + 10), lbl, fill=amber, font=f)

    # Нижняя кассета 4-дискового CD-чейнджера (фото 01!)
    dr.rounded_rectangle([240, 466, 980, 558], radius=8, fill=(22, 24, 28), outline=(74, 78, 86), width=3)
    dr.rectangle([280, 498, 940, 526], fill=(12, 13, 16))
    dr.text((512, 472), "4-CD CHANGER", fill=(176, 182, 192), font=_font(20, bold=True))
    rimg.save(os.path.join(TEX_DIR, "omega_ncdc_2013.png"))


def gen_wood_omega_walnut():
    """Глянцевое тёмно-янтарное каповое дерево Opel Omega B2 Executive (1-в-1 с фото 01!)."""
    W, H = 1024, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = x / W * 5.8
    yn = y / H * 3.2
    swirl = (
        np.sin(xn * 3.0 + np.sin(yn * 4.0) * 1.5) * 0.44
        + np.sin(xn * 7.2 - yn * 5.4 + np.cos(xn * 2.6 + yn * 3.2) * 2.1) * 0.30
        + np.cos(xn * 14.5 + yn * 10.5 + np.sin(xn * 5.5) * 1.7) * 0.16
        + np.sin(yn * 24.0 + np.sin(xn * 8.5) * 2.2) * 0.10
    )
    rng = np.random.default_rng(1999)
    burl = np.zeros_like(swirl)
    for _ in range(42):
        bx = rng.uniform(0, W)
        by = rng.uniform(0, H)
        br = rng.uniform(18, 60)
        d = np.sqrt(((x - bx) / 1.3) ** 2 + (y - by) ** 2)
        burl += np.exp(-((d / br) ** 2)) * np.cos(d * 0.25) * 0.68

    t = np.clip(0.46 + 0.34 * swirl + 0.28 * burl, 0.0, 1.0)
    # Насыщенный тёплый янтарно-каштановый орех Omega B2 (фото 01!)
    r = np.clip((30 + 148 * (t ** 1.12)), 0, 255).astype(np.uint8)
    g = np.clip((10 + 58 * (t ** 1.38)), 0, 255).astype(np.uint8)
    b = np.clip((3 + 16 * (t ** 1.65)), 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.55))
    img.save(os.path.join(TEX_DIR, "wood_omega_walnut.png"))


def gen_license_plate():
    """Немецкий евро-номер Грос-Герау / Рюссельсхайм (GG • OB 199, TÜV '01', герб Гессена) + рамка DriveSim.org."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (236, 238, 242))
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

    # Синяя евро-полоса слева (D + 12 золотых звёзд)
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

    f_main = _font(206, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "GG", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(215, y_txt, "GG")
    draw_embossed_text(740, y_txt, "OB 199")

    # Верхняя 12-секторная наклейка TÜV '01' (выпуск 1999 -> техосмотр 2001!)
    tx, ty, tr = 620, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(42, 168, 84), outline=(35, 35, 38), width=3)
    for m_i in range(12):
        ang = math.radians(m_i * 30 - 90)
        dr.line([(tx + (tr - 11) * math.cos(ang), ty + (tr - 11) * math.sin(ang)),
                 (tx + (tr - 2) * math.cos(ang), ty + (tr - 2) * math.sin(ang))], fill=(25, 25, 28), width=2)
    dr.ellipse([tx - 19, ty - 19, tx + 19, ty + 19], fill=(242, 244, 246), outline=(45, 45, 48), width=2)
    dr.text((tx - 14, ty - 13), "01", fill=(18, 18, 22), font=_font(23, bold=True))

    # Нижняя гербовая печать земли Гессен (Hessen — Groß-Gerau / Rüsselsheim!)
    lx, ly, lr = 620, 224, 42
    dr.ellipse([lx - lr - 3, ly - lr - 3, lx + lr + 3, ly + lr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(242, 244, 248), outline=(28, 42, 92), width=4)
    dr.polygon([(lx - 18, ly - 18), (lx + 18, ly - 18), (lx + 18, ly + 8), (lx, ly + 26), (lx - 18, ly + 8)],
               fill=(24, 72, 168), outline=(22, 22, 24))
    for iy_s in range(-12, 14, 7):
        dr.line([(lx - 11, ly + iy_s), (lx + 11, ly + iy_s)], fill=(224, 34, 34), width=3)
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=185)
    db.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=195)

    img.save(os.path.join(TEX_DIR, "license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.6)).save(os.path.join(TEX_DIR, "license_plate_de_bump.png"))

    # Нижняя планка рамки номера ('DriveSim.org')
    W_h, H_h = 1024, 96
    ih = Image.new("RGB", (W_h, H_h), (22, 24, 28))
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
    """Деколь DriveSim.org (RGBA), световой короб 'Driving School' и призматический bump оптики."""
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
    col_red = (214, 32, 26, 255)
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
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 44.0) * np.sin(py / Wp * 2.0 * math.pi * 44.0)
    hmap = np.clip((0.62 * ribs_h + 0.38 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_ecotec_v6_badge():
    """Верхний шильдик впускного коллектора Dual-Ram V6: 'OPEL ECOTEC · V6 2.5 24V' (X25XE) под 3D-молнию!"""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 33))
    rng = np.random.default_rng(25)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    arr = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Внешняя серебристо-алюминиевая рамка таблички Dual-Ram V6
    dr.rounded_rectangle([24, 24, W - 24, H - 24], radius=38, fill=(32, 35, 42), outline=(182, 188, 198), width=10)
    dr.rounded_rectangle([54, 54, W - 54, H - 54], radius=26, fill=(24, 26, 32), outline=(92, 98, 110), width=4)

    # Посадочный медальон сверху под реальную 3D-эмблему Opel Blitz!
    cx, cy, r = 512, 215, 108
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 20, 24), outline=(168, 174, 184), width=6)

    # Чёткий крупный шильдик OPEL ECOTEC · V6 2.5 24V
    f1 = _font(114, style="black")
    bb1 = dr.textbbox((0, 0), "OPEL ECOTEC", font=f1)
    dr.text((512 - (bb1[2] - bb1[0]) / 2, 375), "OPEL ECOTEC", fill=(236, 240, 248), font=f1)

    # Красная фирменная разделительная полоса Opel V6
    dr.rounded_rectangle([128, 526, W - 128, 546], radius=8, fill=(214, 30, 26))

    f2 = _font(124, style="black")
    bb2 = dr.textbbox((0, 0), "V6 2.5 24V", font=f2)
    dr.text((512 - (bb2[2] - bb2[0]) / 2, 588), "V6 2.5 24V", fill=(224, 228, 236), font=f2)

    f3 = _font(54, bold=True)
    bb3 = dr.textbbox((0, 0), "X25XE · DUAL-RAM · 170 PS", font=f3)
    dr.text((512 - (bb3[2] - bb3[0]) / 2, 772), "X25XE · DUAL-RAM · 170 PS", fill=(182, 188, 198), font=f3)

    img.save(os.path.join(TEX_DIR, "ecotec_v6_badge.png"))


def gen_brake_rotor_and_interior_fabrics():
    """Тормозной диск (радиальная шлифовка), фактурная шагрень кожи и бизнес-велюр Omega B2."""
    W = 512
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) - W / 2.0
    r = np.sqrt(x * x + y * y) / (W / 2.0)
    grooves = 0.5 + 0.5 * np.sin(r * 240.0) * 0.4 + 0.25 * np.sin(r * 95.0)
    base = np.where(r < 0.52, 78.0, 156.0 + 38.0 * grooves)
    base = np.clip(base, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )

    rng = np.random.default_rng(474)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "omega_leather_bump.png")
    )

    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.72) * np.cos((xx - yy) * 0.72)
    stripe = (np.sin(xx * 0.20 + yy * 0.06) > 0.76).astype(np.float32) * 10.0
    noise = rng.normal(0, 3.0, (W, W))
    lum = np.clip(30.0 + 10.0 * weave + stripe + noise, 0, 255)
    vel = np.stack([lum * 0.96, lum * 0.99, lum * 1.05], axis=-1).astype(np.uint8)
    Image.fromarray(vel, "RGB").filter(ImageFilter.GaussianBlur(radius=0.4)).save(
        os.path.join(TEX_DIR, "omega_velour_tex.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_omega_gauge_cluster()
    gen_omega_cid_ecc_ncdc()
    gen_wood_omega_walnut()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_ecotec_v6_badge()
    gen_brake_rotor_and_interior_fabrics()
    print(f"[textures] Generated all Opel Omega B2 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
