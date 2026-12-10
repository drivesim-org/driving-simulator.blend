# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Audi A4 B5 (8D, 1999 Facelift) Avant 1.9 TDI (AFN/AJM):
- Аутентичная рестайлинговая приборка Audi A4 B5 (бело-красная шкала 0..260 км/ч,
  дизельный тахометр 5000 об/мин, красный центральный FIS 'AUDI A4 B5 / 1.9 TDI', красные стрелки);
- Двухэкранный климат-контроль Audi Climatronic с красной подсветкой;
- Штатная магнитола Audi Concert с красным ЖК-экраном и красными кнопками;
- Текстура матового шлифованного алюминия для декора салона Audi Sport;
- Фотореалистичный немецкий госномер Ингольштадта (IN • A4 199, Бавария, TÜV 01) + карта тиснения;
- Брендинг DriveSim.org (рамка номера + виниловая деколь) и световой короб Driving School;
- Крышка двигателя 1.9 TDI с 4 кольцами Audi и красной I (110–115 л.с. AFN/AJM)!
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
            "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_gauge_cluster_audi():
    """Приборная панель Audi A4 B5 (1999 Facelift) 1.9 TDI: белые шкалы, красные стрелки и красный FIS!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (12, 13, 16))
    dr = ImageDraw.Draw(img)

    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(16, 17, 21), outline=(55, 58, 66), width=4)

    # Левый циферблат — ТАХОМЕТР Audi B5 Diesel (0..50 x100 об/мин, красная зона 45..50)
    cx_t, cy_t, r_t = 475, 412, 288
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 11, 14), outline=(195, 200, 210), width=8)
    dr.ellipse([cx_t - r_t + 12, cy_t - r_t + 12, cx_t + r_t - 12, cy_t + r_t - 12], outline=(95, 100, 110), width=2)

    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)
        is_major = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        is_red = (i >= 45)
        col = (240, 32, 32) if is_red else (245, 248, 255)
        r_out = r_t - 22
        r_in = r_out - (28 if is_major else (18 if is_mid else 11))
        w_line = 5 if is_major else (3 if is_mid else 2)
        dr.line([
            cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
            cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)
        ], fill=col, width=w_line)
        if is_major and i > 0:
            rt = r_t - 86
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(38, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=(248, 248, 255), font=f)

    for a_deg in np.linspace(135 + 0.90 * 270, 135 + 270, 42):
        ang = math.radians(a_deg)
        dr.line([
            cx_t + (r_t - 44) * math.cos(ang), cy_t + (r_t - 44) * math.sin(ang),
            cx_t + (r_t - 22) * math.cos(ang), cy_t + (r_t - 22) * math.sin(ang)
        ], fill=(235, 25, 25), width=4)

    dr.text((cx_t - 180, cy_t + 82), "1/min\nx 100", fill=(230, 235, 242), font=_font(22))
    # Фирменный красный цифровой экран часов Audi B5 Facelift внизу тахометра
    dr.rounded_rectangle([cx_t - 96, cy_t + 145, cx_t + 96, cy_t + 215], radius=6, fill=(42, 8, 8), outline=(90, 28, 28), width=2)
    dr.text((cx_t - 68, cy_t + 157), "14:53", fill=(255, 52, 38), font=_font(44, bold=True))

    # Правый циферблат — СПИДОМЕТР Audi B5 (0..260 км/ч)
    cx_s, cy_s, r_s = 1573, 412, 288
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 11, 14), outline=(195, 200, 210), width=8)
    dr.ellipse([cx_s - r_s + 12, cy_s - r_s + 12, cx_s + r_s - 12, cy_s + r_s - 12], outline=(95, 100, 110), width=2)

    def speed_to_frac(v):
        if v <= 100:
            return 0.50 * (v / 100.0)
        return 0.50 + 0.50 * ((v - 100.0) / 160.0)

    major_speeds = [0, 20, 30, 40, 50, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200, 220, 240, 260]
    for v in range(0, 265, 5):
        if v > 100 and v % 10 != 0:
            continue
        frac = speed_to_frac(v)
        ang = math.radians(135 + frac * 270)
        is_maj = v in major_speeds
        r_out = r_s - 22
        r_in = r_out - (26 if is_maj else 14)
        # Красные контрольные метки 30 и 50 км/ч (как на реальных Audi!)
        col = (240, 38, 32) if v in (30, 50) else (246, 248, 255)
        dr.line([
            cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
            cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)
        ], fill=col, width=4 if is_maj else 2)
        if is_maj and v > 0:
            is_big = v in [20, 40, 60, 80, 100, 140, 180, 220, 260]
            f = _font(32 if is_big else 21, bold=is_big)
            rt = r_s - (84 if is_big else 72)
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=(246, 248, 255), font=f)

    dr.text((cx_s - 182, cy_s + 92), "km/h", fill=(230, 235, 242), font=_font(24))
    # Красный ЖК-экран одометра Audi B5
    dr.rounded_rectangle([cx_s - 106, cy_s + 145, cx_s + 106, cy_s + 215], radius=6, fill=(42, 8, 8), outline=(90, 28, 28), width=2)
    dr.text((cx_s + 24, cy_s + 150), "142.8", fill=(255, 72, 54), font=_font(24, bold=True))
    dr.text((cx_s - 76, cy_s + 178), "148920", fill=(255, 54, 38), font=_font(30, bold=True))

    # Верхние малые приборы: Температура ОЖ и Уровень топлива
    for (cx, cy, r, labels, title) in [
        (915, 175, 102, [(0.0, "60"), (0.5, "90"), (1.0, "120")], "°C"),
        (1133, 175, 102, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 11, 14), outline=(195, 200, 210), width=6)
        for k in range(9):
            frac = k / 8.0
            ang = math.radians(200 + frac * 140)
            col = (240, 36, 32) if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else (244, 246, 252)
            dr.line([
                cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang),
                cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)
            ], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(244, 246, 252), font=f)
        dr.text((cx - 26, cy + 44), title, fill=(200, 206, 216), font=_font(16, bold=True))

    # Центральный КУЛЬТОВЫЙ КРАСНЫЙ FIS дисплей Audi A4 B5!
    fx1, fy1, fx2, fy2 = 888, 315, 1160, 656
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(32, 6, 6), outline=(72, 76, 84), width=4)
    dr.line([fx1 + 12, fy1 + 102, fx2 - 12, fy1 + 102], fill=(235, 32, 24), width=3)
    dr.line([fx1 + 12, fy2 - 82, fx2 - 12, fy2 - 82], fill=(235, 32, 24), width=3)
    dr.text((fx1 + 26, fy1 + 22), "AUDI A4 B5", fill=(255, 58, 38), font=_font(34, bold=True))
    dr.text((fx1 + 66, fy1 + 64), "1.9 TDI", fill=(255, 195, 45), font=_font(28, bold=True))
    dr.text((fx1 + 24, fy1 + 124), "5.3 l/100km", fill=(255, 52, 34), font=_font(33, bold=True))
    dr.text((fx1 + 52, fy1 + 180), "890 km", fill=(255, 62, 42), font=_font(30, bold=True))
    dr.text((fx1 + 52, fy2 - 64), "+18.5 °C", fill=(255, 54, 36), font=_font(34, bold=True))

    # Ярко-красные светящиеся стрелки Audi!
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 224, 135 + (8.6 / 50.0) * 270),
        (cx_s, cy_s, 224, 135 + 0.0),
        (915, 175, 72, 200 + 0.50 * 140),
        (1133, 175, 72, 200 + 0.78 * 140),
    ]:
        ang = math.radians(ang_deg)
        x2, y2 = cx + length * math.cos(ang), cy + length * math.sin(ang)
        x0, y0 = cx - 32 * math.cos(ang), cy - 32 * math.sin(ang)
        dr.line([x0, y0, x2, y2], fill=(255, 24, 18), width=10 if length > 100 else 6)
        rc = 28 if length > 100 else 15
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(105, 110, 118), width=3)

    img.save(os.path.join(TEX_DIR, "gauge_cluster_audi.png"))


def gen_audi_climatronic():
    """Фирменный двухэкранный блок Audi Climatronic (1999 Facelift A4 B5 — КРАСНАЯ подсветка!)."""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (20, 21, 25))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=16, fill=(24, 26, 30), outline=(58, 60, 68), width=3)

    # Левый и правый КРАСНЫЕ ЖК-экраны температуры и режима Audi Climatronic!
    dr.rounded_rectangle([140, 26, 488, 152], radius=8, fill=(44, 6, 8), outline=(115, 26, 26), width=3)
    dr.text((168, 46), "21.5°C", fill=(255, 52, 36), font=_font(72, bold=True))
    dr.rounded_rectangle([536, 26, 884, 152], radius=8, fill=(44, 6, 8), outline=(115, 26, 26), width=3)
    dr.text((556, 42), "AUTO", fill=(255, 58, 40), font=_font(40, bold=True))
    dr.text((556, 94), "21.5°C", fill=(255, 58, 40), font=_font(38, bold=True))
    for b in range(6):
        dr.rectangle([742 + b * 20, 126 - b * 12, 756 + b * 20, 138], fill=(255, 52, 36))

    # Левые и правые +/- кнопки температуры (красные значки Audi!)
    for (bx, sym) in [(26, "+"), (26, "-"), (906, "+"), (906, "-")]:
        by = 28 if sym == "+" else 94
        dr.rounded_rectangle([bx, by, bx + 92, by + 56], radius=6, fill=(32, 34, 40), outline=(72, 76, 84), width=2)
        col_s = (255, 48, 38) if sym == "+" else (80, 145, 255)
        dr.text((bx + 34, by + 6), sym, fill=col_s, font=_font(40, bold=True))

    # Центральный датчик температуры салона
    for row in range(4):
        dr.rectangle([498, 42 + row * 24, 526, 52 + row * 24], fill=(10, 11, 14))

    # Нижний ряд красных подсвечиваемых кнопок Audi Climatronic
    btn_labels = ["DEF", "UP", "MID", "FOOT", "AUTO", "ECON", "RECIRC", "OFF"]
    bw = 114
    for idx, lbl in enumerate(btn_labels):
        bx = 24 + idx * (bw + 8)
        dr.rounded_rectangle([bx, 206, bx + bw, 350], radius=8, fill=(30, 32, 38), outline=(72, 76, 84), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (bw - (bb[2] - bb[0])) / 2, 266), lbl, fill=(255, 52, 38), font=f)
        if lbl in ("AUTO", "MID"):
            dr.rectangle([bx + 34, 224, bx + bw - 34, 232], fill=(255, 40, 28))

    img.save(os.path.join(TEX_DIR, "audi_climatronic_panel.png"))


def gen_audi_concert():
    """Штатная магнитола Audi Concert (1999 Facelift A4 B5) с центральным регулятором и красной подсветкой!"""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (18, 19, 23))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=(24, 26, 30), outline=(58, 62, 70), width=3)

    # Верхняя щель кассеты / CD и шильдик Audi concert
    dr.text((34, 24), "Audi concert", fill=(215, 220, 228), font=_font(30, bold=True))
    dr.rounded_rectangle([310, 24, 714, 62], radius=6, fill=(10, 11, 14), outline=(60, 64, 72), width=2)
    dr.text((760, 26), "BOSE SOUND", fill=(185, 190, 200), font=_font(24, bold=True))

    # Красный ЖК-экран Audi Concert
    dr.rounded_rectangle([320, 82, 704, 176], radius=6, fill=(46, 6, 8), outline=(115, 26, 26), width=3)
    dr.text((344, 96), "FM1  102.4 MHz", fill=(255, 58, 40), font=_font(36, bold=True))
    dr.text((366, 140), "ANTENNE BAYERN", fill=(255, 76, 54), font=_font(24, bold=True))

    # Фирменный крупный центральный регулятор громкости Audi Concert!
    cx, cy = 512, 276
    dr.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(32, 34, 40), outline=(120, 126, 136), width=4)
    dr.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(20, 22, 26), outline=(80, 84, 92), width=2)
    dr.rectangle([cx - 4, cy - 58, cx + 4, cy - 38], fill=(255, 54, 38))

    # Левые и правые группы кнопок станций и режимов (красная подсветка!)
    left_btns = [("FM", 28, 92), ("AM", 158, 92), ("1", 28, 186), ("2", 158, 186), ("3", 28, 276), ("TP", 158, 276)]
    right_btns = [("CD", 748, 92), ("RDS", 878, 92), ("4", 748, 186), ("5", 878, 186), ("6", 748, 276), ("AS", 878, 276)]
    for lbl, bx, by in left_btns + right_btns:
        dr.rounded_rectangle([bx, by, bx + 114, by + 68], radius=6, fill=(30, 32, 38), outline=(70, 74, 82), width=2)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (114 - (bb[2] - bb[0])) / 2, by + 18), lbl, fill=(255, 52, 38), font=f)

    img.save(os.path.join(TEX_DIR, "audi_concert_panel.png"))


def gen_brushed_aluminum():
    """Текстура матового продольно-шлифованного алюминия для декора салона Audi A4 B5 Sport."""
    W, H = 1024, 256
    rng = np.random.default_rng(1999)
    streaks = rng.normal(0, 14, (H, 16)).astype(np.float32)
    streaks = np.repeat(streaks, W // 16, axis=1)
    fine = rng.normal(0, 5, (H, W)).astype(np.float32)
    grad = np.linspace(-10, 10, H, dtype=np.float32)[:, None]
    val = np.clip(198 + streaks * 0.65 + fine * 0.5 + grad, 140, 238).astype(np.uint8)
    arr = np.stack([val, np.clip(val.astype(int) + 2, 0, 255).astype(np.uint8),
                    np.clip(val.astype(int) + 5, 0, 255).astype(np.uint8)], axis=-1)
    img = Image.fromarray(arr, "RGB").filter(ImageFilter.GaussianBlur(radius=0.4))
    img.save(os.path.join(TEX_DIR, "brushed_aluminum.png"))


def gen_license_plate_ingolstadt():
    """Фотореалистичный немецкий евро-номер Ингольштадта (IN • A4 199, Бавария, TÜV 01) + карта рельефа!"""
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

    # Синяя европолоса D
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
    draw_embossed_text(230, y_txt, "IN")
    draw_embossed_text(648, y_txt, "A4 199")

    # Верхняя наклейка TÜV 01 (оранжевая наклейка 2001 г. для машины 1999 г. — в чистом просвете между IN и A4!)
    tx, ty, tr = 542, 98, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 146, 38), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(244, 162, 52), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "01", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Нижняя гербовая печать Баварии / Ингольштадта (бело-голубые баварские ромбы!)
    gx, gy, gr = 542, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(240, 244, 250), outline=(25, 25, 28))
    # Бело-голубые ромбы Баварии внутри щита
    for rx, ry in [(-8, -10), (8, -10), (0, -1), (-8, 8), (8, 8)]:
        dr.polygon([(gx + rx, gy + ry - 6), (gx + rx + 6, gy + ry), (gx + rx, gy + ry + 6), (gx + rx - 6, gy + ry)],
                   fill=(24, 118, 212))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "license_plate_de_bump.png"))

    # Нижняя рекламная полоса рамки номера "DriveSim.org"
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
    """Виниловая деколь DriveSim.org (RGBA), световой короб Driving School и оптика фонарей."""
    W, H = 2048, 480
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_big = _font(264, style="black")
    t1, t2 = "DriveSim", ".org"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    w1 = b1[2] - b1[0]
    w2 = b2[2] - b2[0]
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

    # Световой короб крыши 'Driving School'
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

    # Призматическая карта оптики задних фонарей Audi B5
    Wp = 512
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 42.0) * np.sin(py / Wp * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_engine_cover_audi_tdi():
    """Текстура декоративной крышки двигателя Audi A4 B5 1.9 TDI (4 кольца Audi + 1.9 TDI с красной I!)."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (24, 26, 30))
    rng = np.random.default_rng(19)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    arr = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Четыре переплетённых серебристых кольца Audi сверху крышки!
    cy_r, r_ring, dx_r = 320, 88, 126
    for idx in range(4):
        cx = 512 + (idx - 1.5) * dx_r
        dr.ellipse([cx - r_ring, cy_r - r_ring, cx + r_ring, cy_r + r_ring], outline=(228, 232, 240), width=18)

    # Надпись 1.9 TDI (1.9 TD серебро, I красная — AFN/AJM 110-115 PS!)
    f1 = _font(82, bold=True)
    f2 = _font(176, bold=True)
    dr.text((425, 488), "1.9", fill=(220, 224, 232), font=f1)
    dr.text((295, 588), "TD", fill=(225, 230, 238), font=f2)
    dr.text((572, 588), "I", fill=(220, 24, 24), font=f2)
    img.save(os.path.join(TEX_DIR, "tdi_engine_badge.png"))


def gen_brake_rotor():
    """Радиальная текстура тормозного диска с концентрическими следами колодок."""
    W = 512
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) - W / 2.0
    r = np.sqrt(x * x + y * y) / (W / 2.0)
    grooves = 0.5 + 0.5 * np.sin(r * 240.0) * 0.4 + 0.25 * np.sin(r * 95.0)
    base = np.where(r < 0.54, 78.0, 155.0 + 38.0 * grooves)
    base = np.clip(base, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB")
    img.save(os.path.join(TEX_DIR, "brake_rotor_tex.png"))


def gen_anthracite_leather_and_cloth():
    """Зерно антрацитовой кожи и тёмной спортивной ткани Audi B5 Jacquard."""
    W = 512
    rng = np.random.default_rng(202)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    img_l = Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1))
    img_l.save(os.path.join(TEX_DIR, "anthracite_leather_bump.png"))

    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    weave = (np.sin(xx * 0.85) * np.sin(yy * 0.85)) * 7.5 + np.sin((xx + yy) * 0.35) * 4.0
    noise = rng.normal(0, 4.5, (W, W)).astype(np.float32)
    base = np.array([46, 48, 53], dtype=np.float32)
    tex = np.clip(base + (weave + noise)[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(tex, "RGB").save(os.path.join(TEX_DIR, "anthracite_sport_cloth.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_gauge_cluster_audi()
    gen_audi_climatronic()
    gen_audi_concert()
    gen_brushed_aluminum()
    gen_license_plate_ingolstadt()
    gen_drivesim_and_roof_sign()
    gen_engine_cover_audi_tdi()
    gen_brake_rotor()
    gen_anthracite_leather_and_cloth()
    print(f"[textures] Generated all Audi A4 B5 Avant textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
