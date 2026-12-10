# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Audi A3 (8L, 1999) · 1.9 TDI (AHF 110 л.с., DriveSim.org / Driving School):
- Классическая красно-белая приборная панель Audi A3 8L (0..240 км/ч, красный FIS, красные стрелки);
- Штатная магнитола Audi Concert (центральный регулятор + красная подсветка);
- Двухэкранный красный климат-контроль Audi Climatronic;
- Ингольштадтский немецкий номер IN • A3 199 с гербом Баварии и наклейкой TÜV 01;
- Крышка ДВС Audi 4 кольца + 1.9 TDI (красная I);
- Рифление фар pre-2000 Audi A3 8L, призма задних фонарей, ткань салона и брендинг DriveSim.org.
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


def gen_audi_gauge_cluster():
    """Классическая приборная панель Audi A3 (8L, 1999) 1.9 TDI: красная/белая подсветка + красный FIS!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (10, 10, 12))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=46, fill=(14, 15, 18), outline=(44, 46, 52), width=4)

    # Фирменная палитра Audi A3 8L: тёпло-белые/красные шкалы + рубиново-красное свечение стрелок и FIS!
    col_white_dial = (242, 236, 234)
    col_audi_red   = (248, 42, 32)
    col_red_dim    = (210, 52, 42)
    col_fis_bg     = (32, 6, 6)
    col_fis_text   = (255, 56, 36)

    # Левый большой циферблат — ТАХОМЕТР (0..50 x100, красная зона с 4500 об/мин)
    cx_t, cy_t, r_t = 465, 415, 290
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(9, 9, 11), outline=(78, 80, 88), width=8)
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_audi_red if i >= 45 else (col_white_dial if is_maj else col_red_dim)
        r_out = r_t - 22
        r_in = r_out - (28 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj and i > 0:
            rt = r_t - 86
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(44, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt,
                    fill=col_audi_red if i >= 45 else col_white_dial, font=f)
    dr.text((cx_t - 182, cy_t + 82), "1/min\nx 100", fill=col_red_dim, font=_font(22, bold=True))
    # Красный ЖК-экран часов под тахометром (стиль Audi 1999)
    dr.rounded_rectangle([cx_t - 96, cy_t + 146, cx_t + 96, cy_t + 216], radius=6,
                         fill=col_fis_bg, outline=(115, 22, 18), width=2)
    dr.text((cx_t - 68, cy_t + 157), "14:53", fill=col_fis_text, font=_font(44, bold=True))

    # Правый большой циферблат — СПИДОМЕТР Audi A3 8L (0..240 км/ч!)
    cx_s, cy_s, r_s = 1583, 415, 290
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(9, 9, 11), outline=(78, 80, 88), width=8)
    for v in range(0, 245, 5):
        frac = v / 240.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        col_tk = col_audi_red if v in (30, 50) else (col_white_dial if is_maj else col_red_dim)
        r_out = r_s - 22
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_tk, width=4 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(32, bold=True)
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_white_dial, font=f)
    dr.text((cx_s - 34, cy_s + 96), "km/h", fill=col_red_dim, font=_font(24, bold=True))
    # Красный цифровой одометр Audi
    dr.rounded_rectangle([cx_s - 104, cy_s + 146, cx_s + 104, cy_s + 216], radius=6,
                         fill=col_fis_bg, outline=(115, 22, 18), width=2)
    dr.text((cx_s + 22, cy_s + 150), "241.5", fill=col_fis_text, font=_font(24, bold=True))
    dr.text((cx_s - 78, cy_s + 178), "118420", fill=(255, 78, 56), font=_font(30, bold=True))

    # Верхние малые циферблаты (Температура и Топливо — красно-белая подсветка Audi A3 8L!)
    for (cx, cy, r, labels, title) in [
        (915, 185, 102, [(0.0, "60"), (0.5, "90"), (1.0, "120")], "°C"),
        (1133, 185, 102, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(9, 9, 11), outline=(78, 80, 88), width=5)
        for k in range(9):
            ang = math.radians(200 + (k / 8.0) * 140)
            col = col_audi_red if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else col_white_dial
            dr.line([cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_white_dial, font=f)
        dr.text((cx - 28, cy + 44), title, fill=col_red_dim, font=_font(16, bold=True))

    # Центральный красный дисплей Audi FIS (Driver Information System!)
    fx1, fy1, fx2, fy2 = 888, 330, 1160, 648
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(14, 15, 18), outline=(52, 54, 60), width=3)
    # Зона контрольных ламп над FIS (зелёные поворотники, синий дальний, янтарные свечи накала)
    dr.polygon([(fx1 + 36, fy1 + 42), (fx1 + 60, fy1 + 26), (fx1 + 60, fy1 + 58)], fill=(42, 220, 68))
    dr.polygon([(fx2 - 36, fy1 + 42), (fx2 - 60, fy1 + 26), (fx2 - 60, fy1 + 58)], fill=(42, 220, 68))
    dr.ellipse([1008, fy1 + 28, 1040, fy1 + 60], fill=(38, 110, 248))
    # Сам красный экран Audi FIS
    dr.rounded_rectangle([fx1 + 14, fy1 + 82, fx2 - 14, fy2 - 16], radius=8,
                         fill=col_fis_bg, outline=(135, 22, 18), width=2)
    # Верхняя жёлто-оранжевая зона FIS ("OK") + красная основная матрица Audi A3 8L / 1.9 TDI
    dr.rounded_rectangle([fx1 + 20, fy1 + 88, fx2 - 20, fy1 + 136], radius=5, fill=(56, 26, 4))
    dr.text((fx1 + 40, fy1 + 96), "AUDI A3 8L", fill=(255, 168, 24), font=_font(28, bold=True))
    dr.line([(fx1 + 20, fy1 + 142), (fx2 - 20, fy1 + 142)], fill=(155, 24, 18), width=2)
    dr.text((fx1 + 54, fy1 + 154), "1.9 TDI", fill=col_fis_text, font=_font(36, bold=True))
    dr.text((fx1 + 34, fy1 + 204), "4.8 l/100km", fill=col_fis_text, font=_font(28, bold=True))
    dr.text((fx1 + 62, fy1 + 244), "+16.5°C", fill=(255, 74, 52), font=_font(28, bold=True))

    # Пылающие красные стрелки Audi с чёрными ступицами
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 228, 135 + (8.6 / 50.0) * 270),
        (cx_s, cy_s, 228, 135.0),
        (915, 185, 72, 200 + 0.50 * 140),
        (1133, 185, 72, 200 + 0.78 * 140),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 32 * math.cos(ang), cy - 32 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=(255, 32, 20), width=11 if length > 100 else 6)
        rc = 28 if length > 100 else 15
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(18, 19, 22), outline=(92, 95, 104), width=3)

    img.save(os.path.join(TEX_DIR, "audi_gauge_cluster.png"))


def gen_audi_concert_radio():
    """Штатная 1-DIN магнитола Audi Concert (1999): фирменная центральная крутилка и красная подсветка!"""
    W, H = 1024, 420
    img = Image.new("RGB", (W, H), (18, 19, 22))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=(22, 24, 28), outline=(56, 58, 64), width=3)

    # Верхняя щель кассеты/CD + логотип Audi Concert
    dr.rounded_rectangle([140, 26, 620, 62], radius=8, fill=(9, 10, 12), outline=(64, 66, 72), width=2)
    dr.text((665, 28), "Audi  concert", fill=(215, 218, 224), font=_font(36, bold=True))

    # Красный ЖК-экран Audi Concert слева/сверху (1-в-1 с Audi A3 8L!)
    dr.rounded_rectangle([46, 92, 560, 228], radius=8, fill=(42, 8, 8), outline=(140, 24, 20), width=3)
    dr.text((70, 112), "CONCERT  98.5", fill=(255, 62, 42), font=_font(50, bold=True))
    dr.text((74, 174), "FM1   TP   RDS   INGOLSTADT", fill=(235, 58, 44), font=_font(24, bold=True))

    # Фирменная крупная центральная крутилка громкости Audi Concert!
    cx_k, cy_k, rk = 665, 165, 66
    dr.ellipse([cx_k - rk, cy_k - rk, cx_k + rk, cy_k + rk], fill=(32, 34, 40), outline=(145, 42, 36), width=4)
    dr.ellipse([cx_k - 48, cy_k - 48, cx_k + 48, cy_k + 48], fill=(20, 22, 26), outline=(82, 85, 92), width=2)
    dr.text((cx_k - 24, cy_k - 14), "VOL", fill=(245, 56, 42), font=_font(22, bold=True))

    # Правый блок кнопок настройки/диапазонов (красная подсветка Audi!)
    for ir, lbls in enumerate([("FM", "AM"), ("MODE", "RDS"), ("TAPE", "CD")]):
        for ic, lbl in enumerate(lbls):
            bx = 772 + ic * 112
            by = 92 + ir * 56
            dr.rounded_rectangle([bx, by, bx + 100, by + 44], radius=6, fill=(32, 34, 40), outline=(72, 74, 80), width=2)
            f = _font(22, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((bx + (100 - (bb[2] - bb[0])) / 2, by + 9), lbl, fill=(248, 54, 42), font=f)

    # Нижний ряд: 6 красных кнопок станций + стрелки поиска треков
    for i in range(6):
        bx = 46 + i * 114
        dr.rounded_rectangle([bx, 286, bx + 100, 366], radius=7, fill=(32, 34, 40), outline=(72, 74, 80), width=2)
        dr.text((bx + 40, 308), str(i + 1), fill=(250, 56, 42), font=_font(30, bold=True))
    for i, sym in enumerate(["<<", ">>"]):
        bx = 752 + i * 118
        dr.rounded_rectangle([bx, 286, bx + 104, 366], radius=7, fill=(32, 34, 40), outline=(72, 74, 80), width=2)
        dr.text((bx + 28, 308), sym, fill=(250, 56, 42), font=_font(30, bold=True))

    img.save(os.path.join(TEX_DIR, "audi_concert_radio.png"))


def gen_audi_climatronic():
    """Блок климат-контроля Audi A3 8L Climatronic: двойной красный LED-дисплей + красные кнопки!"""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (18, 19, 22))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=16, fill=(22, 24, 28), outline=(54, 56, 62), width=3)

    # Два фирменных красных LED-дисплея Audi Climatronic (температура слева, скорость/режим справа!)
    dr.rounded_rectangle([140, 32, 480, 152], radius=8, fill=(44, 6, 6), outline=(145, 24, 18), width=3)
    dr.text((168, 52), "21.0°C", fill=(255, 58, 36), font=_font(68, bold=True))

    dr.rounded_rectangle([544, 32, 884, 152], radius=8, fill=(44, 6, 6), outline=(145, 24, 18), width=3)
    dr.text((572, 46), "AUTO", fill=(255, 58, 36), font=_font(40, bold=True))
    dr.text((560, 98), "OUT 16.5°C", fill=(235, 62, 44), font=_font(26, bold=True))
    for b in range(6):
        dr.rectangle([752 + b * 20, 128 - b * 12, 765 + b * 20, 140], fill=(255, 58, 36))

    # Боковые кнопки "+" и "-" температуры
    for bx, lbl in [(26, "+"), (908, "+")]:
        dr.rounded_rectangle([bx, 32, bx + 90, 86], radius=7, fill=(32, 34, 40), outline=(72, 74, 80), width=2)
        dr.text((bx + 32, 38), lbl, fill=(255, 52, 36), font=_font(38, bold=True))
    for bx, lbl in [(26, "-"), (908, "-")]:
        dr.rounded_rectangle([bx, 98, bx + 90, 152], radius=7, fill=(32, 34, 40), outline=(72, 74, 80), width=2)
        dr.text((bx + 36, 102), lbl, fill=(72, 150, 255) if bx < 500 else (255, 52, 36), font=_font(38, bold=True))

    dr.text((345, 174), "AUDI  CLIMATRONIC", fill=(205, 208, 214), font=_font(28, bold=True))

    btn_labels = ["DEF", "RECIRC", "FAN -", "FAN +", "UP", "MID", "FOOT", "ECON"]
    bw = 114
    for idx, lbl in enumerate(btn_labels):
        bx = 26 + idx * (bw + 8)
        dr.rounded_rectangle([bx, 236, bx + bw, 350], radius=8, fill=(32, 34, 40), outline=(72, 74, 80), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (bw - (bb[2] - bb[0])) / 2, 280), lbl, fill=(248, 54, 42), font=f)

    img.save(os.path.join(TEX_DIR, "audi_climatronic.png"))


def gen_audi_trim_and_fabric():
    """Тёмная шлифованная отделка Audi + ткань сидений Audi A3 8L Ambition/Ambiente + фактура кожи."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)

    # Тёмно-графитовый сатинированный алюминий / отделка консоли Audi A3 8L
    rng = np.random.default_rng(8199)
    brush = rng.normal(0, 4.5, (W, 1)) + np.sin(xx * 0.12) * 3.0
    base = np.clip(58.0 + brush + rng.normal(0, 2.0, (W, W)), 0, 255)
    arr = np.stack([base * 0.98, base * 0.99, base * 1.03], axis=-1).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(TEX_DIR, "audi_trim_tex.png"))

    # Фирменный жаккардовый твид Audi A3 8L (тёмный антрацит с тонкой диагональной нитью)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.90) * np.cos((xx - yy) * 0.45)
    noise = rng.normal(0, 4.5, (W, W))
    lum = np.clip(64.0 + 20.0 * weave + noise, 0, 255)
    fab = np.stack([lum * 1.00, lum * 0.99, lum * 1.02], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "audi_fabric_tex.png"))

    # Шагрень кожи руля и боковин сидений
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "audi_leather_bump.png")
    )


def gen_license_plate():
    """Фотореалистичный немецкий евро-номер Ингольштадта (IN • A3 199), герб Баварии + TÜV 01 + рамка DriveSim.org."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (235, 237, 240))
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

    # Синяя европолоса "D"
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

    bb_ref = dr.textbbox((0, 0), "IN", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(226, y_txt, "IN")
    draw_embossed_text(742, y_txt, "A3 199")

    # 12-секторная наклейка TÜV 01 (выпуск 1999 -> техосмотр 2001!)
    tx, ty, tr = 626, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 198, 42), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(242, 206, 56), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "01", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Печать Баварии (Ингольштадт — сине-белые ромбы Freistaat Bayern!)
    gx, gy, gr = 626, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(242, 245, 250), outline=(24, 62, 148), width=4)
    # Баварский щит с сине-белыми ромбами
    shield = [(gx - 20, gy - 20), (gx + 20, gy - 20), (gx + 20, gy + 5), (gx, gy + 26), (gx - 20, gy + 5)]
    dr.polygon(shield, fill=(245, 248, 252), outline=(24, 44, 96))
    for r_y in range(-16, 18, 11):
        for r_x in range(-16, 16, 12):
            if ((r_x // 12) + (r_y // 11)) % 2 == 0:
                pts_d = [(gx + r_x, gy + r_y - 5), (gx + r_x + 6, gy + r_y),
                         (gx + r_x, gy + r_y + 5), (gx + r_x - 6, gy + r_y)]
                dr.polygon(pts_d, fill=(24, 118, 212))
    dr.ellipse([gx - gr + 6, gy - gr + 6, gx + gr - 6, gy + gr - 6], outline=(32, 72, 152), width=2)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "audi_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "audi_license_plate_de_bump.png"))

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


def gen_drivesim_and_optics():
    """Прозрачная деколь 'DriveSim.org', крышный короб 'Driving School', оптика фар и фонарей."""
    # 1. Прозрачная виниловая деколь DriveSim.org (RGBA)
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

    # 2. Крышная вывеска автошколы — 'Driving School'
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

    # 3. Оптическая призматическая карта задних фонарей Audi A3 8L (горизонтальные рёбра + микропризмы!)
    Wp = 512
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 38.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 44.0) * np.sin(py / Wp * 2.0 * math.pi * 44.0)
    hmap = np.clip((0.62 * ribs_h + 0.38 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))

    # 4. Вертикальное рифление стёкол дорестайлинговых фар Audi A3 8L (pre-2000!)
    flutes_v = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 46.0)
    h_flute = np.clip((0.82 * flutes_v + 0.18 * ribs_h) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(h_flute, "L").save(os.path.join(TEX_DIR, "headlight_flute_bump.png"))


def gen_audi_tdi_cover_and_rotor():
    """Крышка поперечного двигателя Audi A3 8L 1.9 TDI (4 кольца Audi + 1.9 TDI с красной 'I'!) + тормозной диск."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (24, 26, 30))
    rng = np.random.default_rng(1999)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    # Тонкие декоративные рёбра акустического кожуха Audi 1.9 TDI
    for y_rib in [150, 200, 824, 874]:
        dr.line([(90, y_rib), (W - 90, y_rib)], fill=(44, 47, 54), width=8)

    # Фирменные 4 переплетённых серебряных кольца Audi (слева на крышке!)
    r_ring = 70
    pitch = 104
    cy_r = 512
    x_start = 152
    for i in range(4):
        cx_r = x_start + i * pitch
        dr.ellipse([cx_r - r_ring, cy_r - r_ring, cx_r + r_ring, cy_r + r_ring],
                   outline=(220, 225, 234), width=16)

    # Надпись 1.9 TDI (1.9 и TD — серебро, I — красная для 110 л.с. AHF!)
    f1 = _font(84, bold=True)
    f2 = _font(196, style="black")
    dr.text((642, 315), "1.9", fill=(214, 219, 228), font=f1)
    dr.text((575, 422), "TD", fill=(224, 229, 236), font=f2)
    dr.text((854, 422), "I", fill=(222, 24, 22), font=f2)
    img.save(os.path.join(TEX_DIR, "audi_tdi_cover.png"))

    # Тормозной диск с радиальной выработкой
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
    gen_audi_gauge_cluster()
    gen_audi_concert_radio()
    gen_audi_climatronic()
    gen_audi_trim_and_fabric()
    gen_license_plate()
    gen_drivesim_and_optics()
    gen_audi_tdi_cover_and_rotor()
    print(f"[textures] Generated all Audi A3 (8L, 1999) textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
