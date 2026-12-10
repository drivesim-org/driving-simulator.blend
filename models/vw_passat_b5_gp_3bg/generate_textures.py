# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для VW Passat B5 GP (3BG, 10/2000) 1.9 TDI Highline.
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


def gen_gauge_cluster():
    """Приборная панель VW Passat 3BG 1.9 TDI Highline (тахометр 5000, спидометр 260, FIS)."""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)

    # Фактурная чёрная подложка приборки
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=48, fill=(18, 20, 24), outline=(45, 48, 55), width=4)

    # Левый циферблат — ТАХОМЕТР (0..50 x100 об/мин, красная зона 45..50)
    cx_t, cy_t, r_t = 470, 415, 290
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(12, 13, 16), outline=(210, 215, 222), width=10)
    dr.ellipse([cx_t - r_t + 14, cy_t - r_t + 14, cx_t + r_t - 14, cy_t + r_t - 14], outline=(160, 165, 175), width=2)

    # Шкала тахометра от 225° (0) по часовой до -45° (50) => 270° диапазон
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)  # PIL: 0 = вправо, +по часовой (вниз)
        is_major = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        is_red = (i >= 45)
        col = (230, 35, 35) if is_red else (235, 240, 248)
        r_out = r_t - 24
        r_in = r_out - (28 if is_major else (18 if is_mid else 11))
        w_line = 5 if is_major else (3 if is_mid else 2)
        x1, y1 = cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang)
        x2, y2 = cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)
        dr.line([x1, y1, x2, y2], fill=col, width=w_line)
        if is_major and i > 0:
            rt = r_t - 88
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(38, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=(240, 245, 255), font=f)

    # Красная дуга отсечки дизеля 45..50
    for a_deg in np.linspace(135 + 0.90 * 270, 135 + 270, 40):
        ang = math.radians(a_deg)
        x1, y1 = cx_t + (r_t - 44) * math.cos(ang), cy_t + (r_t - 44) * math.sin(ang)
        x2, y2 = cx_t + (r_t - 24) * math.cos(ang), cy_t + (r_t - 24) * math.sin(ang)
        dr.line([x1, y1, x2, y2], fill=(225, 30, 30), width=4)

    f_small = _font(22)
    dr.text((cx_t - 185, cy_t + 85), "1/min\nx 100", fill=(215, 222, 235), font=f_small)
    # ЖК-экран часов внизу тахометра
    dr.rounded_rectangle([cx_t - 95, cy_t + 145, cx_t + 95, cy_t + 215], radius=6, fill=(38, 62, 138), outline=(70, 95, 160), width=2)
    dr.text((cx_t - 68, cy_t + 157), "14:53", fill=(185, 215, 255), font=_font(44, bold=True))

    # Правый циферблат — СПИДОМЕТР (0..260 км/ч, нелинейный как на реальном 3BG!)
    cx_s, cy_s, r_s = 1578, 415, 290
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(12, 13, 16), outline=(210, 215, 222), width=10)
    dr.ellipse([cx_s - r_s + 14, cy_s - r_s + 14, cx_s + r_s - 14, cy_s + r_s - 14], outline=(160, 165, 175), width=2)

    # Реальная нелинейная шкала VW: 0..100 занимает 50% (до 12 часов), 100..260 занимает вторые 50%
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
        r_out = r_s - 24
        r_in = r_out - (26 if is_maj else 14)
        col = (240, 245, 255)
        x1, y1 = cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang)
        x2, y2 = cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)
        dr.line([x1, y1, x2, y2], fill=col, width=4 if is_maj else 2)
        if is_maj and v > 0:
            is_big = v in [20, 40, 60, 80, 100, 140, 180, 220, 260]
            f = _font(32 if is_big else 22, bold=is_big)
            rt = r_s - (84 if is_big else 72)
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col, font=f)

    dr.text((cx_s - 185, cy_s + 95), "km/h", fill=(215, 222, 235), font=_font(24))
    # ЖК-экран одометра
    dr.rounded_rectangle([cx_s - 105, cy_s + 145, cx_s + 105, cy_s + 215], radius=6, fill=(38, 62, 138), outline=(70, 95, 160), width=2)
    dr.text((cx_s + 28, cy_s + 150), "142.8", fill=(185, 215, 255), font=_font(24, bold=True))
    dr.text((cx_s - 72, cy_s + 178), "128450", fill=(200, 225, 255), font=_font(30, bold=True))

    # Верхние малые циферблаты: Температура ОЖ (слева) и Уровень топлива (справа)
    for (cx, cy, r, labels, title) in [
        (915, 175, 102, [(0.0, "50"), (0.5, "90"), (1.0, "130")], "°C"),
        (1133, 175, 102, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(12, 13, 16), outline=(210, 215, 222), width=6)
        for k in range(9):
            frac = k / 8.0
            ang = math.radians(200 + frac * 140)
            col = (230, 40, 40) if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else (235, 240, 248)
            x1, y1 = cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang)
            x2, y2 = cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)
            dr.line([x1, y1, x2, y2], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(235, 240, 248), font=f)
        dr.text((cx - 22, cy + 44), title, fill=(180, 190, 205), font=_font(16, bold=True))

    # Центральный красный дисплей бортового компьютера FIS / MFA
    fx1, fy1, fx2, fy2 = 900, 325, 1148, 650
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(28, 8, 8), outline=(65, 70, 78), width=4)
    dr.line([fx1 + 12, fy1 + 92, fx2 - 12, fy1 + 92], fill=(220, 35, 25), width=3)
    dr.line([fx1 + 12, fy2 - 80, fx2 - 12, fy2 - 80], fill=(220, 35, 25), width=3)
    dr.text((fx1 + 26, fy1 + 26), "OK  1.9 TDI", fill=(255, 55, 35), font=_font(30, bold=True))
    dr.text((fx1 + 24, fy1 + 115), "5.4 l/100km", fill=(255, 55, 35), font=_font(32, bold=True))
    dr.text((fx1 + 36, fy1 + 168), "860 km", fill=(255, 65, 45), font=_font(28, bold=True))
    dr.text((fx1 + 48, fy2 - 62), "+18.5 °C", fill=(255, 55, 35), font=_font(32, bold=True))

    # Стрелки (красные светящиеся, как у VW B5.5)
    # Тахометр ~850 об/мин (холостой ход)
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 225, 135 + (8.5 / 50.0) * 270),
        (cx_s, cy_s, 225, 135 + 0.0),
        (915, 175, 72, 200 + 0.50 * 140),   # 90 °C ровно!
        (1133, 175, 72, 200 + 0.78 * 140),  # ~3/4 бака
    ]:
        ang = math.radians(ang_deg)
        x2, y2 = cx + length * math.cos(ang), cy + length * math.sin(ang)
        x0, y0 = cx - 32 * math.cos(ang), cy - 32 * math.sin(ang)
        dr.line([x0, y0, x2, y2], fill=(245, 30, 22), width=10 if length > 100 else 6)
        rc = 28 if length > 100 else 15
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(26, 28, 32), outline=(90, 95, 105), width=3)

    img.save(os.path.join(TEX_DIR, "gauge_cluster_tdi.png"))


def gen_climatronic():
    """Блок климат-контроля VW Climatronic 3BG (как на ref_dash_09.jpg)."""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=16, fill=(26, 28, 33), outline=(55, 58, 65), width=3)

    # ЖК-экран Climatronic (синяя фирменная подсветка VW B5.5!)
    dr.rounded_rectangle([185, 28, 839, 148], radius=8, fill=(22, 54, 155), outline=(45, 85, 195), width=3)
    dr.text((215, 46), "21.5°C", fill=(165, 215, 255), font=_font(64, bold=True))
    dr.text((510, 44), "AUTO", fill=(175, 220, 255), font=_font(36, bold=True))
    dr.text((510, 92), "OUT 18.5°C", fill=(135, 190, 250), font=_font(28, bold=True))
    # Полоски скорости вентилятора
    for b in range(5):
        dr.rectangle([715 + b * 20, 120 - b * 12, 728 + b * 20, 134], fill=(165, 215, 255))

    # Логотип VW CLIMAtronic
    dr.ellipse([195, 165, 237, 207], outline=(220, 225, 232), width=3)
    dr.text((202, 174), "VW", fill=(220, 225, 232), font=_font(18, bold=True))
    dr.text((250, 172), "CLIMAtronic", fill=(215, 220, 228), font=_font(28, bold=True))

    # Боковые кнопки: Обогрев лобового (слева) и AUTO (справа)
    dr.rounded_rectangle([26, 28, 165, 118], radius=8, fill=(35, 38, 44), outline=(72, 76, 84), width=2)
    dr.text((58, 56), "MAX", fill=(235, 70, 50), font=_font(28, bold=True))
    dr.rounded_rectangle([859, 28, 998, 118], radius=8, fill=(35, 38, 44), outline=(72, 76, 84), width=2)
    dr.text((882, 56), "AUTO", fill=(235, 70, 50), font=_font(28, bold=True))

    # Решёточки датчиков температуры
    for rx in [26, 859]:
        for row in range(4):
            dr.rectangle([rx + 12, 136 + row * 16, rx + 126, 144 + row * 16], fill=(12, 13, 16))

    # Нижний ряд из 7 кнопок
    btn_labels = [
        ("RECIRC", (230, 60, 45)),
        ("FAN -", (235, 70, 50)),
        ("FAN +", (235, 70, 50)),
        ("UP", (235, 70, 50)),
        ("FOOT", (235, 70, 50)),
        ("COLD", (45, 135, 245)),
        ("HOT", (240, 45, 35)),
        ("ECON", (235, 70, 50)),
    ]
    bw = 116
    for idx, (lbl, col) in enumerate(btn_labels):
        bx = 24 + idx * (bw + 6)
        dr.rounded_rectangle([bx, 245, bx + bw, 352], radius=8, fill=(34, 37, 43), outline=(72, 76, 84), width=2)
        if lbl in ("COLD", "HOT"):
            dr.rectangle([bx + 38, 282, bx + 78, 316], fill=col)
        else:
            f = _font(22, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((bx + (bw - (bb[2] - bb[0])) / 2, 286), lbl, fill=col, font=f)

    img.save(os.path.join(TEX_DIR, "climatronic_panel.png"))


def gen_mfd_nav():
    """Штатная 2-DIN навигация VW Radio Navigation System MFD (максимальная Highline)."""
    W, H = 1024, 576
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=(28, 30, 35), outline=(60, 64, 70), width=3)

    # Верхняя щель CD-диска навигации и надпись
    dr.rectangle([260, 26, 764, 42], fill=(10, 11, 13))
    dr.text((295, 52), "VW Radio Navigation System MFD", fill=(195, 200, 210), font=_font(24, bold=True))

    # Цветной 5" экран навигации в центре
    sx1, sy1, sx2, sy2 = 240, 96, 784, 446
    dr.rounded_rectangle([sx1 - 6, sy1 - 6, sx2 + 6, sy2 + 6], radius=6, fill=(12, 14, 18), outline=(70, 74, 82), width=2)
    dr.rectangle([sx1, sy1, sx2, sy2], fill=(225, 222, 202))
    # Карта Вольфсбурга (схематичная автодорожная графика эпохи 2001)
    dr.polygon([(sx1, sy1), (sx1 + 190, sy1), (sx1 + 140, sy2), (sx1, sy2)], fill=(195, 218, 178))
    dr.line([(sx1, sy1 + 190), (sx2, sy1 + 110)], fill=(250, 215, 70), width=14)
    dr.line([(sx1 + 140, sy1), (sx1 + 360, sy2)], fill=(245, 165, 55), width=16)
    dr.line([(sx1 + 80, sy2), (sx1 + 420, sy1)], fill=(65, 130, 230), width=10)
    # Маршрут красной линией + стрелка автомобиля
    dr.line([(sx1 + 272, sy2 - 40), (sx1 + 272, sy1 + 150), (sx1 + 420, sy1 + 122)], fill=(225, 35, 35), width=9)
    dr.polygon([(sx1 + 272, sy1 + 230), (sx1 + 252, sy1 + 275), (sx1 + 292, sy1 + 275)], fill=(20, 45, 180))
    # Верхняя и нижняя статусные полоски MFD
    dr.rectangle([sx1, sy1, sx2, sy1 + 42], fill=(20, 46, 128))
    dr.text((sx1 + 16, sy1 + 8), "WOLFSBURG   A39 -> B188", fill=(235, 242, 255), font=_font(24, bold=True))
    dr.rectangle([sx1, sy2 - 42, sx2, sy2], fill=(20, 46, 128))
    dr.text((sx1 + 16, sy2 - 34), "FM 102.4   TMC   14:53", fill=(235, 242, 255), font=_font(22, bold=True))

    # Левые и правые столбцы софт-кнопок + крутилки
    left_btns = ["RADIO", "CD", "NAVI", "INFO", "TIM"]
    right_btns = ["AUDIO", "AS", "TP", "ESC", "FLAG"]
    for i, lbl in enumerate(left_btns):
        y = 102 + i * 64
        dr.rounded_rectangle([32, y, 198, y + 50], radius=6, fill=(38, 41, 48), outline=(72, 76, 84), width=2)
        dr.text((64, y + 12), lbl, fill=(230, 55, 45), font=_font(22, bold=True))
    for i, lbl in enumerate(right_btns):
        y = 102 + i * 64
        dr.rounded_rectangle([826, y, 992, y + 50], radius=6, fill=(38, 41, 48), outline=(72, 76, 84), width=2)
        dr.text((860, y + 12), lbl, fill=(230, 55, 45), font=_font(22, bold=True))

    # Две нижние крутилки громкости и выбора
    for cx in [115, 909]:
        dr.ellipse([cx - 52, 454, cx + 52, 558], fill=(35, 38, 44), outline=(140, 146, 156), width=4)
        dr.ellipse([cx - 38, 468, cx + 38, 544], fill=(24, 26, 30), outline=(80, 84, 92), width=2)

    # Нижние 6 кнопок станций
    for i in range(6):
        bx = 240 + i * 92
        dr.rounded_rectangle([bx, 475, bx + 82, 536], radius=6, fill=(38, 41, 48), outline=(72, 76, 84), width=2)
        dr.text((bx + 32, 492), str(i + 1), fill=(230, 55, 45), font=_font(26, bold=True))

    img.save(os.path.join(TEX_DIR, "mfd_nav_panel.png"))


def gen_wood_vavona():
    """Текстура глянцевого капового ореха Vavona (Highline)."""
    W, H = 1024, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = x / W * 6.0
    yn = y / H * 3.0
    # Многочастотные вихри капового дерева Vavona
    swirl = (
        np.sin(xn * 3.1 + np.sin(yn * 4.2) * 1.4) * 0.45
        + np.sin(xn * 7.3 - yn * 5.8 + np.cos(xn * 2.5 + yn * 3.1) * 2.0) * 0.30
        + np.cos(xn * 15.0 + yn * 11.0 + np.sin(xn * 6.0) * 1.8) * 0.15
        + np.sin(yn * 26.0 + np.sin(xn * 9.0) * 2.4) * 0.10
    )
    # Добавим характерные глазки капа (burl eyes)
    rng = np.random.default_rng(42)
    burl = np.zeros_like(swirl)
    for _ in range(38):
        bx = rng.uniform(0, W)
        by = rng.uniform(0, H)
        br = rng.uniform(18, 62)
        d = np.sqrt(((x - bx) / 1.4) ** 2 + (y - by) ** 2)
        burl += np.exp(-((d / br) ** 2)) * np.cos(d * 0.25) * 0.65

    t = np.clip(0.5 + 0.35 * swirl + 0.28 * burl, 0.0, 1.0)
    # Глубокий красновато-янтарный орех Vavona
    r = np.clip((38 + 145 * (t ** 1.1)), 0, 255).astype(np.uint8)
    g = np.clip((14 + 74 * (t ** 1.35)), 0, 255).astype(np.uint8)
    b = np.clip((5 + 24 * (t ** 1.6)), 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(os.path.join(TEX_DIR, "wood_vavona.png"))


def gen_license_plate():
    """Фотореалистичный немецкий евро-номер Вольфсбурга (WOB • BG 301) + карта рельефа тиснения (FE-Schrift стиль)."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (235, 237, 240))
    bump = Image.new("L", (W, H), 110)

    # Микро-призматическая световозвращающая текстура пластины (диагональная сетка рефлектора)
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
    # 12 пятиконечных золотых звёзд ЕС по кругу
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
    # Буква D (штампованная белая)
    f_d = _font(104, style="plate")
    bb_d = dr.textbbox((0, 0), "D", font=f_d)
    dx_d = 89 - (bb_d[2] - bb_d[0]) / 2 - bb_d[0]
    dr.text((dx_d, 178), "D", fill=(248, 250, 252), font=f_d)
    db.text((dx_d, 178), "D", fill=225, font=f_d)

    # Крупный плотный шрифт FE-Schrift / DIN 1451 с реальным тиснением и аккуратными интервалами вокруг печатей
    f_main = _font(202, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "WOB", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(192, y_txt, "WOB")
    draw_embossed_text(786, y_txt, "BG 301")

    # Реалистичная верхняя наклейка TÜV / HU (строго в чистом просвете между WOB и BG!)
    tx, ty, tr = 696, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 198, 42), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(242, 206, 56), outline=(35, 35, 38), width=2)
    f_sm = _font(21, bold=True)
    dr.text((tx - 13, ty - 12), "02", fill=(18, 18, 20), font=f_sm)
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Реалистичная нижняя гербовая печать (Landessiegel Niedersachsen / Wolfsburg — строго по центру просвета!)
    gx, gy, gr = 696, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    # Гербовый щит внутри печати
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(195, 28, 24), outline=(25, 25, 28))
    # Стилизованный белый конь Нижней Саксонии внутри щита
    dr.polygon([(gx - 10, gy + 6), (gx - 3, gy - 10), (gx + 9, gy - 10), (gx + 12, gy - 2), (gx + 2, gy + 12)], fill=(246, 246, 248))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "license_plate_de_bump.png"))

    # Отдельная текстура для нижней рекламной полосы чёрной рамки номера ("DriveSim.org")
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
    """
    1. Ультра-чёткая виниловая деколь с прозрачным фоном (RGBA) 'DriveSim.org'
       для заднего бампера, передних дверей и капота возле логотипа VW.
    2. Световой короб автошколы на крышу — просто и максимально читаемо 'Driving School'.
    3. Оптическая призматическая карта рельефа для задних фонарей 3BG.
    """
    # 1. Прозрачная деколь DriveSim.org (2048 x 480, RGBA — чистая графика поверх Candy White!)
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
    # Стильная двухцветная динамичная полоса строго ниже выносного элемента буквы 'g'!
    y_bar = int(y0 + b2[3] + 22)
    x_bar0 = int((W - (w1 + w2)) / 2.0)
    x_split = int(x_bar0 + w1)
    x_bar1 = int(x_bar0 + w1 + w2)
    dr.rounded_rectangle([x_bar0, y_bar, x_split - 8, y_bar + 20], radius=8, fill=col_blue)
    dr.rounded_rectangle([x_split + 4, y_bar, x_bar1, y_bar + 20], radius=8, fill=col_red)
    img.save(os.path.join(TEX_DIR, "drivesim_decal.png"))

    # 2. Рекламка на крышу во всю ширину — просто 'Driving School' (2048 x 360, RGB)
    Ws, Hs = 2048, 360
    simg = Image.new("RGB", (Ws, Hs), (248, 249, 252))
    ds = ImageDraw.Draw(simg)
    # Тонкая фирменная тёмно-синяя рамка по краю светового короба
    ds.rounded_rectangle([14, 14, Ws - 14, Hs - 14], radius=24, fill=(250, 251, 253), outline=(14, 52, 126), width=14)
    f_ds = _font(236, style="black")
    txt_ds = "Driving School"
    bb = ds.textbbox((0, 0), txt_ds, font=f_ds)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    ds.text(((Ws - tw) / 2.0 - bb[0], (Hs - th) / 2.0 - bb[1]), txt_ds, fill=(11, 45, 112), font=f_ds)
    simg.save(os.path.join(TEX_DIR, "driving_school_sign.png"))

    # 3. Оптическая призматическая карта рельефа задних фонарей 3BG (горизонтальные линзовые рёбра + призмы катафота)
    Wp = 512
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 42.0) * np.sin(py / Wp * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_engine_cover_badge():
    """Текстура декоративной крышки двигателя 1.9 TDI (с красными DI — 130 л.с.)."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 32))
    dr = ImageDraw.Draw(img)
    # Тонкая текстура чёрного пластика
    rng = np.random.default_rng(7)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    arr = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Логотип VW сверху
    cx, cy, r = 512, 330, 115
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(215, 220, 228), width=16)
    dr.line([(cx - 72, cy - 82), (cx - 16, cy + 78), (cx, cy + 28), (cx + 16, cy + 78), (cx + 72, cy - 82)], fill=(215, 220, 228), width=16)
    dr.line([(cx - 48, cy - 90), (cx, cy + 22), (cx + 48, cy - 90)], fill=(215, 220, 228), width=16)

    # Надпись 1.9 TDI (T серебро, DI красные — AVF/AWX 130 hp!)
    f1 = _font(72, bold=True)
    f2 = _font(170, bold=True)
    dr.text((430, 500), "1.9", fill=(210, 215, 222), font=f1)
    dr.text((310, 585), "T", fill=(215, 220, 228), font=f2)
    dr.text((425, 585), "DI", fill=(210, 24, 24), font=f2)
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


def gen_leather_and_alcantara():
    """Зерно светло-бежевой кожи и замши Alcantara (Sonnenbeige)."""
    W = 512
    rng = np.random.default_rng(101)
    # Карта высоты кожи (галька/шагрень)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    img_l = Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1))
    img_l.save(os.path.join(TEX_DIR, "beige_leather_bump.png"))

    # Alcantara микроворс (светлый Sonnenbeige)
    a = rng.normal(0, 7, (W, W, 1)).astype(np.float32)
    base = np.array([222, 206, 178], dtype=np.float32)
    tex = np.clip(base + a, 0, 255).astype(np.uint8)
    Image.fromarray(tex, "RGB").filter(ImageFilter.GaussianBlur(radius=0.5)).save(os.path.join(TEX_DIR, "beige_alcantara_tex.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_gauge_cluster()
    gen_climatronic()
    gen_mfd_nav()
    gen_wood_vavona()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_engine_cover_badge()
    gen_brake_rotor()
    gen_leather_and_alcantara()
    print(f"[textures] Generated all textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
