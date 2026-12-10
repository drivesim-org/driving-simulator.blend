# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для BMW 7 Series E38 (1998 Facelift) · 740i (V8 M62B44, 4.4L, 286 л.с.):
1. bmw_roundel.png — фирменная круглая эмблема BMW (сине-белый баварский пропеллер + B M W);
2. gauge_cluster_e38.png — янтарно-оранжевая (#FF6A00) 4-шкальная приборка BMW E38 (0..250 km/h,
   тахометр 7000 rpm с экономайзером l/100km, топливо, температура ОЖ, строка БК '740i V8 · E38');
3. bordmonitor_4x3.png — штатный бортовой монитор BMW 4:3 Navigation / TV + кассетник и кнопки радио;
4. ihka_climate_e38.png — 2-зонный климат-контроль BMW IHKA с янтарными дисплеями 21.5°C | 21.5°C;
5. wood_vavona.png — полированный каповый корень ореха Vavona / Nussbaum;
6. license_plate_de.png + bump — мюнхенский еврономер M E3 898 (Бавария, TÜV 00) + планка DriveSim.org;
7. drivesim_decal.png + driving_school_sign.png + taillight_prism_bump.png;
8. v8_engine_badge.png — крышка впуска V8 с надписью 'BMW V8 · 4.4' и рёбрами;
9. brake_rotor_tex.png, beige_leather_bump.png, beige_velour_tex.png.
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


def gen_bmw_roundel():
    """Ультра-чёткая эмблема BMW (чёрное кольцо с серебристыми буквами B M W и сине-белый пропеллер)."""
    W = 1024
    img = Image.new("RGB", (W, W), (16, 17, 20))
    dr = ImageDraw.Draw(img)
    c = W // 2

    # Внешнее хромированное кольцо + чёрное эмалевое кольцо + внутреннее тонкое хромированное кольцо
    dr.ellipse([8, 8, W - 8, W - 8], fill=(220, 224, 232))
    dr.ellipse([36, 36, W - 36, W - 36], fill=(14, 15, 18))
    dr.ellipse([186, 186, W - 186, W - 186], fill=(224, 228, 236))

    # Внутренний круг: 4 сектора (верх-лево и низ-право — фирменный синий BMW; верх-право и низ-лево — белый)
    r_in = c - 204
    bbox = [c - r_in, c - r_in, c + r_in, c + r_in]
    bmw_blue = (12, 108, 198)
    bmw_white = (244, 246, 250)
    dr.pieslice(bbox, start=180, end=270, fill=bmw_blue)   # верх-лево (PIL: 0° вправо, по часовой)
    dr.pieslice(bbox, start=270, end=360, fill=bmw_white)  # верх-право
    dr.pieslice(bbox, start=0,   end=90,  fill=bmw_blue)   # низ-право
    dr.pieslice(bbox, start=90,  end=180, fill=bmw_white)  # низ-лево
    # Хромированный крест между секторами
    dr.line([(c - r_in, c), (c + r_in, c)], fill=(215, 220, 228), width=14)
    dr.line([(c, c - r_in), (c, c + r_in)], fill=(215, 220, 228), width=14)
    dr.ellipse(bbox, outline=(215, 220, 228), width=14)

    # Серебристые буквы B M W по верхней дуге чёрного кольца
    f_bmw = _font(118, bold=True)
    for ch, ang_deg in [("B", -46), ("M", 0), ("W", 46)]:
        tile = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
        dt = ImageDraw.Draw(tile)
        bb = dt.textbbox((0, 0), ch, font=f_bmw)
        dt.text((110 - (bb[2] - bb[0]) / 2 - bb[0], 110 - (bb[3] - bb[1]) / 2 - bb[1]),
                ch, fill=(235, 240, 248, 255), font=f_bmw)
        rot = tile.rotate(-ang_deg, resample=Image.BICUBIC, expand=False)
        rad = 398
        ar = math.radians(ang_deg - 90)
        px = int(c + rad * math.cos(ar) - 110)
        py = int(c + rad * math.sin(ar) - 110)
        img.paste(rot, (px, py), rot)

    img.save(os.path.join(TEX_DIR, "bmw_roundel.png"))


def gen_gauge_cluster_e38():
    """
    Аутентичная 4-шкальная янтарно-оранжевая (#FF6A00) приборка BMW 7 Series E38 (740i V8):
    - Слева малый: уровень топлива (0 .. 1/2 .. 1/1, 85L);
    - Центр-лево большой: СПИДОМЕТР 0..250 km/h;
    - Центр-право большой: ТАХОМЕТР 0..7 x1000 rpm (красная зона 6000..7000) + ЭКОНОМАЙЗЕР (l/100km) снизу!
    - Справа малый: температура ОЖ (синяя зона .. 90°C .. красная зона);
    - Внизу широкая янтарная строка High-OBC / Check Control: '740i V8 · E38   +19.5°C   124850 km'!
    """
    W, H = 2048, 704
    img = Image.new("RGB", (W, H), (11, 12, 14))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(14, 15, 18), outline=(42, 44, 50), width=4)

    amber = (255, 106, 0)       # Фирменный янтарь BMW #FF6A00
    amber_hi = (255, 142, 42)
    amber_dim = (195, 78, 0)
    red_zone = (240, 32, 18)

    # --- 1. СПИДОМЕТР (центр-лево, 0..250 km/h) ---
    cx_s, cy_s, r_s = 710, 315, 248
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 11, 13), outline=(72, 75, 82), width=6)
    for v in range(0, 255, 5):
        frac = v / 250.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0) or (v == 250)
        is_mid = (v % 10 == 0)
        r_out = r_s - 18
        r_in = r_out - (26 if is_maj else (16 if is_mid else 9))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=amber_hi if is_maj else amber, width=4 if is_maj else 2)
        if v in [0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220, 240]:
            rt = r_s - 72
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(32, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=amber_hi, font=f)
    dr.text((cx_s - 38, cy_s + 78), "km/h", fill=amber, font=_font(26, bold=True))

    # --- 2. ТАХОМЕТР (центр-право, 0..7 x1000 rpm + фирменный экономайзер BMW внизу!) ---
    cx_t, cy_t, r_t = 1338, 315, 248
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 11, 13), outline=(72, 75, 82), width=6)
    for i in range(71):
        frac = i / 70.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        is_red = (i >= 60)
        col = red_zone if is_red else (amber_hi if is_maj else amber)
        r_out = r_t - 18
        r_in = r_out - (26 if is_maj else (16 if is_mid else 9))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else 2)
        if is_maj:
            rt = r_t - 72
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(38, bold=True)
            txt = str(i // 10)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col, font=f)
    dr.text((cx_t - 46, cy_t - 86), "1/min", fill=amber_dim, font=_font(20, bold=True))
    dr.text((cx_t - 38, cy_t - 62), "x1000", fill=amber_dim, font=_font(18, bold=True))

    # Экономайзер BMW (дуга мгновенного расхода 0..10..20..30 l/100km в нижней части тахометра!)
    ec_r = 128
    for k, lbl in [(0, "0"), (1, "10"), (2, "20"), (3, "30")]:
        a_ec = math.radians(140 - k * 33)  # дуга снизу слева направо
        x1, y1 = cx_t + (ec_r - 14) * math.cos(a_ec), cy_t + 78 + (ec_r - 14) * math.sin(a_ec)
        x2, y2 = cx_t + ec_r * math.cos(a_ec), cy_t + 78 + ec_r * math.sin(a_ec)
        dr.line([x1, y1, x2, y2], fill=amber_hi, width=3)
        f_ec = _font(18, bold=True)
        dr.text((cx_t + (ec_r - 36) * math.cos(a_ec) - 10, cy_t + 78 + (ec_r - 36) * math.sin(a_ec) - 10),
                lbl, fill=amber, font=f_ec)
    dr.text((cx_t - 44, cy_t + 148), "l/100km", fill=amber_dim, font=_font(18, bold=True))
    # Стрелка экономайзера (на 8 л/100км)
    a_ecn = math.radians(118)
    dr.line([cx_t, cy_t + 78, cx_t + 92 * math.cos(a_ecn), cy_t + 78 + 92 * math.sin(a_ecn)], fill=(255, 72, 14), width=5)

    # --- 3. ЛЕВЫЙ МАЛЫЙ ЦИФЕРБЛАТ — ТОПЛИВО (85L) ---
    cx_f, cy_f, r_f = 265, 365, 165
    dr.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=(10, 11, 13), outline=(65, 68, 76), width=5)
    for k in range(9):
        frac = k / 8.0
        ang = math.radians(215 + frac * 110)
        col = red_zone if k == 0 else amber_hi
        dr.line([cx_f + (r_f - 32) * math.cos(ang), cy_f + (r_f - 32) * math.sin(ang),
                 cx_f + (r_f - 14) * math.cos(ang), cy_f + (r_f - 14) * math.sin(ang)], fill=col, width=4 if k % 4 == 0 else 2)
    for frac, lbl in [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")]:
        ang = math.radians(215 + frac * 110)
        f = _font(24, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((cx_f + (r_f - 64) * math.cos(ang) - (bb[2] - bb[0]) / 2,
                 cy_f + (r_f - 64) * math.sin(ang) - (bb[3] - bb[1]) / 2), lbl, fill=amber_hi, font=f)
    dr.text((cx_f - 26, cy_f + 46), "85 L", fill=amber, font=_font(22, bold=True))

    # --- 4. ПРАВЫЙ МАЛЫЙ ЦИФЕРБЛАТ — ТЕМПЕРАТУРА ОЖ ---
    cx_c, cy_c, r_c = 1783, 365, 165
    dr.ellipse([cx_c - r_c, cy_c - r_c, cx_c + r_c, cy_c + r_c], fill=(10, 11, 13), outline=(65, 68, 76), width=5)
    for k in range(9):
        frac = k / 8.0
        ang = math.radians(215 + frac * 110)
        col = (40, 135, 250) if k <= 1 else (red_zone if k >= 7 else amber_hi)
        dr.line([cx_c + (r_c - 32) * math.cos(ang), cy_c + (r_c - 32) * math.sin(ang),
                 cx_c + (r_c - 14) * math.cos(ang), cy_c + (r_c - 14) * math.sin(ang)], fill=col, width=4 if k % 4 == 0 else 2)
    dr.text((cx_c - 22, cy_c + 46), "°C", fill=amber, font=_font(24, bold=True))

    # --- 5. СТРЕЛКИ BMW (ярко-оранжево-красные с чёрными колпачками) ---
    for (cx, cy, length, ang_deg) in [
        (cx_s, cy_s, 198, 135 + 0.0),                        # 0 km/h
        (cx_t, cy_t, 198, 135 + (7.5 / 70.0) * 270),         # ~750 об/мин холостой ход V8!
        (cx_f, cy_f, 118, 215 + 0.78 * 110),                 # ~3/4 бака
        (cx_c, cy_c, 118, 215 + 0.50 * 110),                 # ровно на 12 часах (90°C)
    ]:
        ang = math.radians(ang_deg)
        x2, y2 = cx + length * math.cos(ang), cy + length * math.sin(ang)
        x0, y0 = cx - 28 * math.cos(ang), cy - 28 * math.sin(ang)
        dr.line([x0, y0, x2, y2], fill=(255, 62, 12), width=10 if length > 150 else 7)
        rc = 24 if length > 150 else 16
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(20, 22, 26), outline=(88, 92, 102), width=3)

    # --- 6. ШИРОКАЯ НИЖНЯЯ СТРОКА HIGH-OBC / CHECK CONTROL BMW E38 (#FF6A00!) ---
    dr.rounded_rectangle([395, 565, 1653, 668], radius=10, fill=(22, 10, 4), outline=(58, 42, 28), width=3)
    dr.text((430, 588), "740i V8 · E38     +19.5°C     124850 km   P/N", fill=amber_hi, font=_font(44, bold=True))
    # Верхние зелёные полоски Service Interval (SI) между шкалами
    for si in range(5):
        dr.rectangle([945 + si * 28, 526, 965 + si * 28, 548], fill=(35, 210, 65))
    dr.rectangle([1092, 526, 1112, 548], fill=amber)
    dr.rectangle([1120, 526, 1140, 548], fill=red_zone)

    img.save(os.path.join(TEX_DIR, "gauge_cluster_e38.png"))


def gen_bordmonitor_4x3():
    """Штатный бортовой монитор BMW 4:3 Navigation / Bordmonitor (1-в-1 с фото 06_BMW_750iL_Individual!)."""
    W, H = 1280, 576
    img = Image.new("RGB", (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([6, 6, W - 6, H - 6], radius=12, fill=(24, 26, 30), outline=(55, 58, 66), width=3)

    amber = (255, 115, 18)

    # Левая половина: 4:3 цветной ЖК-экран BMW Navigation MK2/MK3 (карта Мюнхена!)
    sx1, sy1, sx2, sy2 = 36, 40, 616, 476
    dr.rounded_rectangle([sx1 - 8, sy1 - 8, sx2 + 8, sy2 + 8], radius=6, fill=(10, 12, 15), outline=(66, 70, 78), width=3)
    dr.rectangle([sx1, sy1, sx2, sy2], fill=(226, 224, 206))
    # Схема карты Мюнхена (река Изар + автобан A9 + Mittlerer Ring B2R + красный маршрут)
    dr.polygon([(sx1, sy1), (sx1 + 185, sy1), (sx1 + 145, sy2), (sx1, sy2)], fill=(192, 218, 178))
    dr.line([(sx1 + 390, sy1), (sx1 + 455, sy2)], fill=(70, 145, 232), width=18)   # река Изар
    dr.line([(sx1, sy1 + 215), (sx2, sy1 + 130)], fill=(250, 212, 65), width=14)
    dr.line([(sx1 + 130, sy1), (sx1 + 345, sy2)], fill=(245, 165, 55), width=16)
    dr.line([(sx1 + 290, sy2 - 48), (sx1 + 290, sy1 + 160), (sx1 + 440, sy1 + 136)], fill=(224, 34, 34), width=10)
    dr.polygon([(sx1 + 290, sy1 + 235), (sx1 + 270, sy1 + 282), (sx1 + 310, sy1 + 282)], fill=(14, 58, 172))
    # Верхняя и нижняя статусные полосы BMW Navigation (фирменный сине-бирюзовый интерфейс E38!)
    dr.rectangle([sx1, sy1, sx2, sy1 + 44], fill=(16, 48, 118))
    dr.text((sx1 + 16, sy1 + 8), "BMW NAVI · MÜNCHEN  A9", fill=(240, 245, 255), font=_font(26, bold=True))
    dr.rectangle([sx1, sy2 - 44, sx2, sy2], fill=(16, 48, 118))
    dr.text((sx1 + 16, sy2 - 36), "BAYERN 3  97.3 MHz   RDS   14:40", fill=(255, 210, 120), font=_font(23, bold=True))

    # Вертикальный столбец кнопок справа от экрана (Телефон, Часы, MENU, левая крутилка громкости!)
    for idx, lbl in enumerate(["TEL", "CLK", "MENU"]):
        by = 62 + idx * 92
        dr.rounded_rectangle([640, by, 728, by + 70], radius=6, fill=(32, 34, 40), outline=(68, 72, 80), width=2)
        dr.text((652, by + 22), lbl, fill=amber, font=_font(22, bold=True))
    dr.ellipse([636, 442, 732, 538], fill=(32, 35, 42), outline=(120, 126, 138), width=4)

    # Правая половина: кассетная щель DOLBY B-C NR + 2 ряда радиокнопок (1..6, MODE, AM, FM, RDS, TP) + правая крутилка!
    dr.rounded_rectangle([768, 46, 1236, 134], radius=8, fill=(14, 15, 18), outline=(68, 72, 80), width=2)
    dr.rectangle([820, 72, 1180, 108], fill=(8, 9, 11))
    dr.text((915, 78), "DOLBY B-C NR", fill=(205, 210, 218), font=_font(22, bold=True))

    row1 = ["1", "2", "3", "4", "5", "6"]
    row2 = ["MODE", "TAPE", "AM", "FM", "RDS", "TP"]
    bw = 74
    for i, lbl in enumerate(row1):
        bx = 768 + i * (bw + 5)
        dr.rounded_rectangle([bx, 182, bx + bw, 250], radius=5, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
        dr.text((bx + 26, 202), lbl, fill=amber, font=_font(26, bold=True))
    for i, lbl in enumerate(row2):
        bx = 768 + i * (bw + 5)
        dr.rounded_rectangle([bx, 264, bx + bw, 332], radius=5, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
        f_r2 = _font(19 if len(lbl) > 2 else 22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f_r2)
        dr.text((bx + (bw - (bb[2] - bb[0])) / 2, 286), lbl, fill=amber, font=f_r2)

    # Нижние кнопки SELECT / TONE и правая крутилка выбора Bordmonitor
    dr.rounded_rectangle([768, 444, 916, 514], radius=6, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
    dr.text((796, 468), "<   >", fill=amber, font=_font(26, bold=True))
    dr.rounded_rectangle([932, 444, 1118, 514], radius=6, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
    dr.text((954, 468), "SELECT TONE", fill=amber, font=_font(21, bold=True))
    dr.ellipse([1144, 434, 1240, 530], fill=(32, 35, 42), outline=(120, 126, 138), width=4)

    img.save(os.path.join(TEX_DIR, "bordmonitor_4x3.png"))


def gen_ihka_climate_e38():
    """2-зонный климат-контроль BMW E38 IHKA с янтарными цифровыми дисплеями '21.5°C' | '21.5°C' (1-в-1 с фото 06!)."""
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=(24, 26, 30), outline=(56, 60, 68), width=3)

    amber = (255, 106, 0)
    amber_hi = (255, 138, 36)
    green_led = (65, 225, 72)

    # Два фирменных янтарных ЖК-экрана температуры водителя и пассажира в центре
    for (x0, x1) in [(296, 504), (520, 728)]:
        dr.rounded_rectangle([x0, 28, x1, 142], radius=6, fill=(26, 10, 4), outline=(64, 46, 32), width=3)
        dr.text((x0 + 20, 52), "21.5°C", fill=amber_hi, font=_font(52, bold=True))

    # Левые и правые кнопки распределения воздуха + качельки температуры (синяя/красная стрелки) и вентилятора
    for side_x, is_l in [(24, True), (888, False)]:
        for idx, (lbl, led) in enumerate([("REST" if is_l else "MAX", False), ("UP", True), ("MID", True), ("AUTO", True)]):
            by = 28 + idx * 72
            dr.rounded_rectangle([side_x, by, side_x + 112, by + 58], radius=6, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
            dr.text((side_x + 28, by + 18), lbl, fill=amber, font=_font(20, bold=True))
            if led:
                dr.rectangle([side_x + 10, by + 20, side_x + 20, by + 36], fill=green_led)

    # Двухцветные качельки температуры (левая и правая) + FAN -/+
    for tx in [156, 756]:
        dr.rounded_rectangle([tx, 28, tx + 116, 98], radius=6, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
        dr.polygon([(tx + 24, 72), (tx + 46, 72), (tx + 35, 50)], fill=(45, 140, 245))
        dr.polygon([(tx + 70, 50), (tx + 92, 50), (tx + 81, 72)], fill=(235, 45, 32))
        dr.rounded_rectangle([tx, 112, tx + 116, 174], radius=6, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
        dr.text((tx + 18, 130), "- FAN +", fill=amber, font=_font(22, bold=True))

    # Нижний ряд кнопок под экранами: обогрев лобового, заднего стекла, A/C снежинка, AUC рециркуляция
    bot_btns = ["DEF", "REAR", "A/C", "AUC"]
    for i, lbl in enumerate(bot_btns):
        bx = 296 + i * 112
        dr.rounded_rectangle([bx, 186, bx + 98, 256], radius=6, fill=(32, 35, 42), outline=(68, 72, 80), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (98 - (bb[2] - bb[0])) / 2, 208), lbl, fill=amber_hi, font=f)
    # Нижняя полоска подогрева сидений + шторки + PDC
    for i, lbl in enumerate(["SEAT L", "PDC", "ASC", "SHADE", "SEAT R"]):
        bx = 166 + i * 140
        dr.rounded_rectangle([bx, 276, bx + 124, 322], radius=5, fill=(28, 30, 36), outline=(64, 68, 74), width=2)
        dr.text((bx + 22, 288), lbl, fill=amber, font=_font(20, bold=True))

    img.save(os.path.join(TEX_DIR, "ihka_climate_e38.png"))


def gen_wood_vavona():
    """Полированный каповый корень ореха BMW Vavona / Nussbaum (глубокий янтарно-шоколадный глянец)."""
    W, H = 1024, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = x / W * 6.0
    yn = y / H * 3.0
    swirl = (
        np.sin(xn * 3.1 + np.sin(yn * 4.2) * 1.4) * 0.45
        + np.sin(xn * 7.3 - yn * 5.8 + np.cos(xn * 2.5 + yn * 3.1) * 2.0) * 0.30
        + np.cos(xn * 15.0 + yn * 11.0 + np.sin(xn * 6.0) * 1.8) * 0.15
        + np.sin(yn * 26.0 + np.sin(xn * 9.0) * 2.4) * 0.10
    )
    rng = np.random.default_rng(38)
    burl = np.zeros_like(swirl)
    for _ in range(44):
        bx = rng.uniform(0, W)
        by = rng.uniform(0, H)
        br = rng.uniform(16, 58)
        d = np.sqrt(((x - bx) / 1.35) ** 2 + (y - by) ** 2)
        burl += np.exp(-((d / br) ** 2)) * np.cos(d * 0.27) * 0.70

    t = np.clip(0.48 + 0.34 * swirl + 0.28 * burl, 0.0, 1.0)
    r = np.clip((32 + 132 * (t ** 1.15)), 0, 255).astype(np.uint8)
    g = np.clip((11 + 60 * (t ** 1.40)), 0, 255).astype(np.uint8)
    b = np.clip((4 + 19 * (t ** 1.65)), 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.55))
    img.save(os.path.join(TEX_DIR, "wood_vavona.png"))


def gen_license_plate():
    """Фотореалистичный мюнхенский евро-номер BMW (M • E3 898, Бавария, TÜV '00') + карта рельефа."""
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

    # Синяя европолоса слева (D)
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

    # Главный текст: M   E3 898 (Мюнхен — родина BMW!)
    f_main = _font(210, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "M", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(220, y_txt, "M")
    draw_embossed_text(615, y_txt, "E3 898")

    # Верхняя наклейка TÜV / HU '00' (строго в чистом просвете между M и E3!)
    tx, ty, tr = 515, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(232, 152, 62), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(238, 162, 72), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "00", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Нижняя гербовая печать (Freistaat Bayern / Landeshauptstadt München — бело-голубые баварские ромбы!)
    gx, gy, gr = 515, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 242, 248), outline=(32, 34, 38), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 6), (gx, gy + 24), (gx - 18, gy + 6)]
    dr.polygon(shield, fill=(242, 245, 250), outline=(25, 25, 28))
    # Баварские голубые ромбы внутри герба
    for dx_r, dy_r in [(-8, -10), (8, -10), (0, 0), (-8, 10), (8, 10)]:
        dr.polygon([(gx + dx_r, gy + dy_r - 6), (gx + dx_r + 6, gy + dy_r),
                    (gx + dx_r, gy + dy_r + 6), (gx + dx_r - 6, gy + dy_r)], fill=(18, 118, 210))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "license_plate_de_bump.png"))

    # Нижняя рекламная планка рамки номера ('DriveSim.org')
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
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 36.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 42.0) * np.sin(py / Wp * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.60 * ribs_h + 0.40 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_v8_engine_cover_badge():
    """Текстура верхней акустической крышки двигателя BMW M62B44 ('BMW V8 · 4.4' + продольные серебристые рёбра)."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (24, 26, 30))
    rng = np.random.default_rng(62)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    arr = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Характерные продольные декоративные рёбра композитной крышки BMW M62 V8!
    for rx in [120, 175, 230, 794, 849, 904]:
        dr.rounded_rectangle([rx - 14, 70, rx + 14, H - 70], radius=8, fill=(52, 56, 62), outline=(148, 154, 164), width=3)

    # Центральная рельефная полоса с надписью 'BMW' и 'V8 · 4.4'
    dr.rounded_rectangle([290, 80, 734, H - 80], radius=24, fill=(28, 30, 35), outline=(92, 98, 108), width=5)

    # Мини-эмблема BMW сверху
    cx, cy, r = 512, 260, 96
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(215, 220, 228))
    dr.ellipse([cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12], fill=(18, 20, 24))
    ri = r - 30
    dr.pieslice([cx - ri, cy - ri, cx + ri, cy + ri], 180, 270, fill=(14, 112, 204))
    dr.pieslice([cx - ri, cy - ri, cx + ri, cy + ri], 270, 360, fill=(242, 245, 250))
    dr.pieslice([cx - ri, cy - ri, cx + ri, cy + ri], 0,   90,  fill=(14, 112, 204))
    dr.pieslice([cx - ri, cy - ri, cx + ri, cy + ri], 90,  180, fill=(242, 245, 250))

    f_bmw = _font(118, bold=True)
    bb1 = dr.textbbox((0, 0), "BMW", font=f_bmw)
    dr.text((512 - (bb1[2] - bb1[0]) / 2, 410), "BMW", fill=(230, 234, 242), font=f_bmw)

    f_v8 = _font(112, bold=True)
    bb2 = dr.textbbox((0, 0), "V8 · 4.4", font=f_v8)
    dr.text((512 - (bb2[2] - bb2[0]) / 2, 565), "V8 · 4.4", fill=(212, 218, 228), font=f_v8)

    f_sub = _font(44, bold=True)
    bb3 = dr.textbbox((0, 0), "M62B44 · 32V", font=f_sub)
    dr.text((512 - (bb3[2] - bb3[0]) / 2, 740), "M62B44 · 32V", fill=(158, 164, 174), font=f_sub)

    img.save(os.path.join(TEX_DIR, "v8_engine_badge.png"))


def gen_brake_rotor():
    W = 512
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) - W / 2.0
    r = np.sqrt(x * x + y * y) / (W / 2.0)
    grooves = 0.5 + 0.5 * np.sin(r * 240.0) * 0.4 + 0.25 * np.sin(r * 95.0)
    base = np.where(r < 0.52, 78.0, 155.0 + 38.0 * grooves)
    base = np.clip(base, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB")
    img.save(os.path.join(TEX_DIR, "brake_rotor_tex.png"))


def gen_leather_and_velour():
    W = 512
    rng = np.random.default_rng(138)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "beige_leather_bump.png")
    )
    a = rng.normal(0, 7, (W, W, 1)).astype(np.float32)
    base = np.array([220, 206, 180], dtype=np.float32)
    tex = np.clip(base + a, 0, 255).astype(np.uint8)
    Image.fromarray(tex, "RGB").filter(ImageFilter.GaussianBlur(radius=0.5)).save(
        os.path.join(TEX_DIR, "beige_velour_tex.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_bmw_roundel()
    gen_gauge_cluster_e38()
    gen_bordmonitor_4x3()
    gen_ihka_climate_e38()
    gen_wood_vavona()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_v8_engine_cover_badge()
    gen_brake_rotor()
    gen_leather_and_velour()
    print(f"[textures] Generated all BMW E38 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
