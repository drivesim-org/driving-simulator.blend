# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Mercedes-Benz S-Class W140 (1996–1998 Facelift) · S 500 (V8 M119, 5.0L, 320 л.с.):
1. mb_wreath_emblem.png — классический синий лавровый венок Mercedes-Benz для постамента звезды на капоте;
2. gauge_cluster_w140.png — фирменная 3-шкальная приборка W140 (крупный центральный спидометр 0..260 km/h,
   слева топливо / давление масла 0..3 bar / температура ОЖ 40..120°C, справа тахометр 0..7000 rpm +
   аналоговые часы Mercedes, нижняя строка 'S 500 V8 · W140   +19.5°C   124850 km   P');
3. kla_climate_w140.png — цифровая панель 2-зонного климат-контроля Mercedes KLA (21.5°C | 21.5°C)
   с характерными прямоугольными кнопками Mercedes (EC, REST, AUTO, угольный фильтр);
4. mb_exquisit_rds.png — штатная аудиосистема Mercedes-Benz Exquisit RDS (Becker) с янтарным дисплеем;
5. wood_wurzelnuss.png — глубокий полированный тёмный корень ореха Mercedes Wurzelnuss;
6. license_plate_de.png + bump — штутгартский еврономер S • W1 498 (Баден-Вюртемберг, TÜV 00) + DriveSim.org;
7. drivesim_decal.png + driving_school_sign.png + headlight_fluted_bump.png + taillight_w140_ribs_bump.png;
8. m119_engine_badge.png — центральная табличка впуска 'MERCEDES-BENZ · V8 5.0 32V';
9. brake_rotor_tex.png, champignon_leather_bump.png, champignon_perforated.png.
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


def gen_mb_wreath_emblem():
    """Классическая синяя эмалевая розетка с серебряным лавровым венком Mercedes-Benz для постамента звезды."""
    W = 512
    img = Image.new("RGB", (W, W), (10, 38, 108))
    dr = ImageDraw.Draw(img)
    c = W // 2
    dr.ellipse([8, 8, W - 8, W - 8], fill=(220, 225, 232))
    dr.ellipse([24, 24, W - 24, W - 24], fill=(12, 42, 118))
    dr.ellipse([116, 116, W - 116, W - 116], fill=(224, 228, 236))
    dr.ellipse([132, 132, W - 132, W - 132], fill=(205, 212, 222))
    # Серебряные листья лаврового венка по нижней дуге и точки по бокам
    for k in range(28):
        ang = math.radians(15 + k * (330.0 / 27.0))
        rx, ry = c + 178 * math.cos(ang), c + 178 * math.sin(ang)
        dr.ellipse([rx - 10, ry - 6, rx + 10, ry + 6], fill=(225, 232, 242))
    img.save(os.path.join(TEX_DIR, "mb_wreath_emblem.png"))


def gen_gauge_cluster_w140():
    """
    ФИРМЕННАЯ 3-ШКАЛЬНАЯ ПРИБОРНАЯ ПАНЕЛЬ MERCEDES-BENZ S-CLASS W140 (S 500 V8):
    - Левый круг: комбинированный 3-секторный циферблат (топливо 1/1..R, давление масла 0..3 bar, температура ОЖ 40..120°C);
    - Центр (САМЫЙ КРУПНЫЙ!): СПИДОМЕТР Mercedes 0..260 km/h с фирменным шрифтом и красной отсечкой 50 km/h;
    - Правый круг: ТАХОМЕТР 0..7 x1000 rpm (красная зона 6000..7000) + классические АНАЛОГОВЫЕ ЧАСЫ Mercedes сбоку!
    - Нижняя цифровая строка: 'S 500 V8 · W140    +19.5°C    124850 km    P'!
    """
    W, H = 2048, 704
    img = Image.new("RGB", (W, H), (14, 15, 17))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=48, fill=(18, 19, 22), outline=(48, 50, 56), width=5)

    w_hi = (242, 240, 232)      # Тёплый белый Mercedes-Benz
    w_dim = (176, 174, 166)
    mb_orange = (255, 108, 22)  # Классические оранжево-красные стрелки W140!
    red_z = (232, 34, 24)
    amber_lcd = (255, 168, 58)

    # --- 1. ЦЕНТРАЛЬНЫЙ КРУПНЫЙ СПИДОМЕТР W140 (0..260 km/h) ---
    cx_s, cy_s, r_s = 1024, 326, 268
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 11, 13), outline=(74, 78, 84), width=6)
    for v in range(0, 265, 5):
        frac = v / 260.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 18
        r_in = r_out - (28 if is_maj else (17 if is_mid else 9))
        col_t = red_z if v in (50, 55) else (w_hi if is_maj else w_dim)
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_t, width=5 if is_maj else 2)
        if v % 20 == 0:
            rt = r_s - 76
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(36, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=w_hi, font=f)
    dr.text((cx_s - 38, cy_s - 94), "km/h", fill=w_dim, font=_font(26, bold=True))
    # Цифровой одометр в нижней части спидометра (фишка W140 1996–1998!)
    dr.rounded_rectangle([cx_s - 125, cy_s + 98, cx_s + 125, cy_s + 148], radius=6, fill=(24, 18, 10), outline=(66, 62, 54), width=2)
    dr.text((cx_s - 106, cy_s + 108), "124850 km", fill=amber_lcd, font=_font(32, bold=True))

    # --- 2. ЛЕВЫЙ ТРОЙНОЙ КОМБИНИРОВАННЫЙ ПРИБОР W140 (Топливо / Масло 0..3 / Температура ОЖ 40..120°C) ---
    cx_l, cy_l, r_l = 420, 336, 224
    dr.ellipse([cx_l - r_l, cy_l - r_l, cx_l + r_l, cy_l + r_l], fill=(10, 11, 13), outline=(74, 78, 84), width=6)
    # 2a. Верхний сектор: Уровень топлива (R .. 1/2 .. 1/1, бак 100L)
    for k in range(9):
        ang = math.radians(225 + (k / 8.0) * 90)
        col = red_z if k == 0 else w_hi
        dr.line([cx_l + (r_l - 34) * math.cos(ang), cy_l + (r_l - 34) * math.sin(ang),
                 cx_l + (r_l - 14) * math.cos(ang), cy_l + (r_l - 14) * math.sin(ang)], fill=col, width=4 if k % 4 == 0 else 2)
    dr.text((cx_l - 110, cy_l - 138), "R", fill=red_z, font=_font(24, bold=True))
    dr.text((cx_l - 18,  cy_l - 168), "1/2", fill=w_hi, font=_font(24, bold=True))
    dr.text((cx_l + 82,  cy_l - 138), "1/1", fill=w_hi, font=_font(24, bold=True))
    dr.text((cx_l - 34,  cy_l - 94), "FUEL", fill=w_dim, font=_font(20, bold=True))
    # 2b. Нижний-левый сектор: Температура ОЖ (40..80..120 °C)
    for k in range(7):
        ang = math.radians(195 - (k / 6.0) * 65)
        col = red_z if k == 6 else w_hi
        dr.line([cx_l + (r_l - 34) * math.cos(ang), cy_l + (r_l - 34) * math.sin(ang),
                 cx_l + (r_l - 14) * math.cos(ang), cy_l + (r_l - 14) * math.sin(ang)], fill=col, width=3)
    dr.text((cx_l - 154, cy_l + 14), "120", fill=red_z, font=_font(20, bold=True))
    dr.text((cx_l - 134, cy_l + 78), "80°C", fill=w_hi, font=_font(20, bold=True))
    dr.text((cx_l - 78,  cy_l + 132), "40", fill=w_dim, font=_font(20, bold=True))
    # 2c. Нижний-правый сектор: Давление масла (0..3 bar — фирменный прибор Mercedes!)
    for k in range(7):
        ang = math.radians(55 - (k / 6.0) * 70)
        col = red_z if k == 0 else w_hi
        dr.line([cx_l + (r_l - 34) * math.cos(ang), cy_l + (r_l - 34) * math.sin(ang),
                 cx_l + (r_l - 14) * math.cos(ang), cy_l + (r_l - 14) * math.sin(ang)], fill=col, width=3)
    dr.text((cx_l + 96,  cy_l + 12), "3", fill=w_hi, font=_font(22, bold=True))
    dr.text((cx_l + 68,  cy_l + 76), "bar", fill=w_dim, font=_font(20, bold=True))
    dr.text((cx_l + 32,  cy_l + 132), "0", fill=red_z, font=_font(22, bold=True))
    # Три стрелки в левом комбинированном приборе
    for (ox, oy, ln, ang_d) in [
        (cx_l,      cy_l - 42, 118, 294),  # Топливо ~3/4
        (cx_l - 52, cy_l + 42, 92,  160),  # Температура ОЖ ~85°C
        (cx_l + 52, cy_l + 42, 92,   12),  # Давление масла 2.6 bar
    ]:
        ar = math.radians(ang_d)
        dr.line([ox, oy, ox + ln * math.cos(ar), oy + ln * math.sin(ar)], fill=mb_orange, width=7)
        dr.ellipse([ox - 12, oy - 12, ox + 12, oy + 12], fill=(22, 24, 28), outline=(90, 92, 98), width=2)

    # --- 3. ПРАВЫЙ КРУГ W140: ТАХОМЕТР 0..7 x1000 rpm + АНАЛОГОВЫЕ ЧАСЫ MERCEDES! ---
    cx_r, cy_r, r_r = 1628, 336, 224
    dr.ellipse([cx_r - r_r, cy_r - r_r, cx_r + r_r, cy_r + r_r], fill=(10, 11, 13), outline=(74, 78, 84), width=6)
    for i in range(71):
        frac = i / 70.0
        ang = math.radians(145 + frac * 250)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        is_red = (i >= 60)
        col = red_z if is_red else (w_hi if is_maj else w_dim)
        r_out = r_r - 18
        r_in = r_out - (26 if is_maj else (15 if is_mid else 8))
        dr.line([cx_r + r_in * math.cos(ang), cy_r + r_in * math.sin(ang),
                 cx_r + r_out * math.cos(ang), cy_r + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else 2)
        if is_maj:
            rt = r_r - 68
            tx, ty = cx_r + rt * math.cos(ang), cy_r + rt * math.sin(ang)
            f = _font(36, bold=True)
            txt = str(i // 10)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=col, font=f)
    dr.text((cx_r - 44, cy_r - 78), "1/min", fill=w_dim, font=_font(20, bold=True))
    dr.text((cx_r - 36, cy_r - 52), "x1000", fill=w_dim, font=_font(18, bold=True))

    # Классические круглые аналоговые часы Mercedes (встроены в нижнюю часть правого циферблата W140!)
    cx_ck, cy_ck, r_ck = cx_r, cy_r + 114, 72
    dr.ellipse([cx_ck - r_ck, cy_ck - r_ck, cx_ck + r_ck, cy_ck + r_ck], fill=(14, 15, 18), outline=(92, 96, 104), width=3)
    for h in range(12):
        ah = math.radians(h * 30 - 90)
        dr.line([cx_ck + (r_ck - 15) * math.cos(ah), cy_ck + (r_ck - 15) * math.sin(ah),
                 cx_ck + (r_ck - 6) * math.cos(ah), cy_ck + (r_ck - 6) * math.sin(ah)],
                fill=w_hi, width=3 if h % 3 == 0 else 2)
    # Стрелки часов 10:10
    dr.line([cx_ck, cy_ck, cx_ck - 32, cy_ck - 20], fill=w_hi, width=5)
    dr.line([cx_ck, cy_ck, cx_ck + 44, cy_ck - 24], fill=w_hi, width=4)
    dr.ellipse([cx_ck - 6, cy_ck - 6, cx_ck + 6, cy_ck + 6], fill=mb_orange)

    # Стрелки спидометра (0 km/h) и тахометра (~700 об/мин холостой ход V8 M119!)
    for (cx, cy, ln, ang_d) in [
        (cx_s, cy_s, 210, 135.0),
        (cx_r, cy_r, 174, 145.0 + (7.0 / 70.0) * 250.0),
    ]:
        ar = math.radians(ang_d)
        dr.line([cx - 28 * math.cos(ar), cy - 28 * math.sin(ar),
                 cx + ln * math.cos(ar), cy + ln * math.sin(ar)], fill=mb_orange, width=10)
        dr.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(20, 22, 26), outline=(92, 96, 104), width=3)

    # --- 4. НИЖНЯЯ ЦИФРОВАЯ СТРОКА W140 ('S 500 V8 · W140   +19.5°C   P') ---
    dr.rounded_rectangle([380, 586, 1668, 672], radius=10, fill=(22, 16, 8), outline=(64, 58, 48), width=3)
    dr.text((430, 606), "S 500 V8 · W140     +19.5°C     722.6  [ P ]", fill=amber_lcd, font=_font(42, bold=True))

    img.save(os.path.join(TEX_DIR, "gauge_cluster_w140.png"))


def gen_kla_climate_w140():
    """
    Фирменная цифровая панель 2-зонного климат-контроля Mercedes-Benz W140 KLA (1996–1998):
    - Широкий центральный янтарно-серый ЖК-экран '21.5°C | AUTO | 21.5°C';
    - Характерные прямоугольные кнопки Mercedes: синие/красные качельки температуры,
      AUTO, DEF, EC, REST (остаточное тепло), рециркуляция и угольный фильтр!
    """
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=(24, 26, 30), outline=(64, 68, 76), width=3)

    lcd_bg = (30, 24, 14)
    amber = (255, 166, 52)
    amber_hi = (255, 198, 96)
    red_led = (240, 42, 30)

    # Центральный широкий ЖК-дисплей KLA
    dr.rounded_rectangle([244, 26, 780, 178], radius=8, fill=lcd_bg, outline=(78, 72, 60), width=3)
    dr.text((266, 58), "21.5°C", fill=amber_hi, font=_font(64, bold=True))
    dr.text((572, 58), "21.5°C", fill=amber_hi, font=_font(64, bold=True))
    dr.text((470, 42), "AUTO", fill=amber, font=_font(26, bold=True))
    # Полоски скорости вентилятора по центру
    for kb in range(6):
        dr.rectangle([474 + kb * 13, 128 - kb * 7, 483 + kb * 13, 152], fill=amber if kb < 4 else (75, 58, 30))

    # Левые и правые двухцветные кнопки регулировки температуры (синий низ / красный верх)
    for tx in [26, 882]:
        dr.rounded_rectangle([tx, 26, tx + 116, 98], radius=6, fill=(32, 34, 40), outline=(72, 76, 84), width=2)
        dr.polygon([(tx + 36, 78), (tx + 80, 78), (tx + 58, 44)], fill=(232, 46, 34))
        dr.rounded_rectangle([tx, 108, tx + 116, 178], radius=6, fill=(32, 34, 40), outline=(72, 76, 84), width=2)
        dr.polygon([(tx + 36, 128), (tx + 80, 128), (tx + 58, 162)], fill=(42, 132, 240))

    # Два внутренних столбца кнопок AUTO / 0 (слева и справа от экрана)
    for sx, lbl1, lbl2 in [(152, "AUTO", "DEF"), (790, "AUTO", "0")]:
        dr.rounded_rectangle([sx, 26, sx + 82, 98], radius=5, fill=(32, 34, 40), outline=(70, 74, 82), width=2)
        dr.text((sx + 10, 52), lbl1, fill=(235, 236, 240), font=_font(21, bold=True))
        dr.rectangle([sx + 28, 34, sx + 54, 42], fill=red_led)
        dr.rounded_rectangle([sx, 108, sx + 82, 178], radius=5, fill=(32, 34, 40), outline=(70, 74, 82), width=2)
        dr.text((sx + 18, 132), lbl2, fill=(235, 236, 240), font=_font(22, bold=True))

    # Нижний ряд характерных прямоугольных кнопок Mercedes-Benz KLA!
    btns = ["MODE", "FAN -", "FAN +", "EC", "REST", "RECIRC", "CHARC", "REAR"]
    bw = 114
    for i, lbl in enumerate(btns):
        bx = 26 + i * 122
        dr.rounded_rectangle([bx, 206, bx + bw, 286], radius=6, fill=(32, 34, 40), outline=(74, 78, 86), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (bw - (bb[2] - bb[0])) / 2, 236), lbl, fill=(232, 234, 238), font=f)
        if lbl in ("REST", "CHARC"):
            dr.rectangle([bx + 42, 214, bx + 72, 222], fill=red_led)

    # Верхний/нижний ряд вспомогательных кнопок W140 (PTS Parktronic, ASR, задняя шторка, складывание подголовников!)
    aux = ["SEAT L", "PTS", "ASR", "HEADREST", "SHADE", "SEAT R"]
    for i, lbl in enumerate(aux):
        bx = 42 + i * 158
        dr.rounded_rectangle([bx, 306, bx + 144, 360], radius=5, fill=(28, 30, 36), outline=(66, 70, 78), width=2)
        f = _font(20, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (144 - (bb[2] - bb[0])) / 2, 322), lbl, fill=amber, font=f)

    img.save(os.path.join(TEX_DIR, "kla_climate_w140.png"))


def gen_mb_exquisit_rds():
    """Штатная 1-DIN кассетная магнитола Mercedes-Benz Exquisit RDS (Becker BE1690) для W140!"""
    W, H = 1024, 320
    img = Image.new("RGB", (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=10, fill=(24, 26, 30), outline=(64, 68, 76), width=3)

    amber = (255, 168, 52)
    amber_hi = (255, 206, 108)

    # Левая крутилка громкости/включения + правая качелька настройки
    dr.ellipse([34, 108, 134, 208], fill=(38, 40, 46), outline=(88, 92, 100), width=4)
    dr.ellipse([54, 128, 114, 188], fill=(28, 30, 36), outline=(68, 72, 80), width=2)
    dr.text((34, 34), "Mercedes-Benz", fill=(215, 218, 224), font=_font(24, bold=True))
    dr.text((34, 64), "EXQUISIT RDS", fill=(168, 174, 184), font=_font(20, bold=True))

    # Прорезь кассетника сверху-справа + дисплей RDS
    dr.rounded_rectangle([254, 30, 740, 82], radius=6, fill=(10, 11, 14), outline=(62, 66, 74), width=2)
    dr.text((430, 44), "DOLBY B · C", fill=(140, 144, 152), font=_font(20, bold=True))

    # Центральный ЖК-дисплей Exquisit RDS
    dr.rounded_rectangle([254, 102, 740, 204], radius=6, fill=(26, 20, 10), outline=(74, 68, 56), width=3)
    dr.text((274, 118), "SWR3  92.2 MHz  RDS", fill=amber_hi, font=_font(36, bold=True))
    dr.text((274, 164), "ST   TP   CD-CH   TRK 01", fill=amber, font=_font(24, bold=True))

    # Правый блок навигации/кнопок
    for idx, lbl in enumerate(["FM", "AM", "CD", "TP"]):
        bx = 768 + (idx % 2) * 116
        by = 46 + (idx // 2) * 86
        dr.rounded_rectangle([bx, by, bx + 102, by + 68], radius=6, fill=(34, 36, 42), outline=(72, 76, 84), width=2)
        dr.text((bx + 26, by + 20), lbl, fill=(232, 234, 240), font=_font(24, bold=True))

    # Нижний ряд из 6 пресетов (1..6) и клавиш поиска << >>
    for i, lbl in enumerate(["<<", "1", "2", "3", "4", "5", "6", ">>"]):
        bx = 160 + i * 102
        dr.rounded_rectangle([bx, 226, bx + 90, 286], radius=5, fill=(32, 34, 40), outline=(70, 74, 82), width=2)
        f = _font(24, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (90 - (bb[2] - bb[0])) / 2, 244), lbl, fill=(230, 232, 238), font=f)

    img.save(os.path.join(TEX_DIR, "mb_exquisit_rds.png"))


def gen_wood_wurzelnuss():
    """Полированный тёмный каповый корень ореха Mercedes-Benz Wurzelnuss (богатый глубокий шоколадно-янтарный рисунок)."""
    W, H = 1024, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = x / W * 6.5
    yn = y / H * 3.4
    swirl = (
        np.sin(xn * 3.4 + np.sin(yn * 4.6) * 1.6) * 0.44
        + np.sin(xn * 7.8 - yn * 6.2 + np.cos(xn * 2.8 + yn * 3.3) * 2.1) * 0.30
        + np.cos(xn * 15.5 + yn * 11.5 + np.sin(xn * 6.2) * 1.9) * 0.16
        + np.sin(yn * 26.0 + np.sin(xn * 9.5) * 2.4) * 0.10
    )
    rng = np.random.default_rng(140)
    burl = np.zeros_like(swirl)
    for _ in range(52):
        bx = rng.uniform(0, W)
        by = rng.uniform(0, H)
        br = rng.uniform(14, 52)
        d = np.sqrt(((x - bx) / 1.32) ** 2 + (y - by) ** 2)
        burl += np.exp(-((d / br) ** 2)) * np.cos(d * 0.29) * 0.72

    t = np.clip(0.45 + 0.34 * swirl + 0.29 * burl, 0.0, 1.0)
    # Благородный тёмный корень ореха Wurzelnuss (чуть глубже и контрастнее, чем светлый Vavona!)
    r = np.clip((22 + 122 * (t ** 1.20)), 0, 255).astype(np.uint8)
    g = np.clip((8 + 52 * (t ** 1.48)), 0, 255).astype(np.uint8)
    b = np.clip((3 + 16 * (t ** 1.72)), 0, 255).astype(np.uint8)
    img = Image.fromarray(np.stack([r, g, b], axis=-1), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(os.path.join(TEX_DIR, "wood_wurzelnuss.png"))


def gen_license_plate():
    """Фотореалистичный штутгартский евро-номер Mercedes-Benz (S • W1 498, Штутгарт, TÜV '00') + карта рельефа."""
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

    # Главный текст: S   W1 498 (Штутгарт — родина Mercedes-Benz, W140 1998!)
    f_main = _font(210, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "S", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(245, y_txt, "S")
    draw_embossed_text(595, y_txt, "W1 498")

    # Верхняя наклейка TÜV / HU '00' (строго в просвете между S и W1!)
    tx, ty, tr = 485, 100, 36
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

    # Нижняя гербовая печать (Baden-Württemberg / Landeshauptstadt Stuttgart — жёлтый щит с чёрным конём/львами!)
    gx, gy, gr = 485, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 242, 248), outline=(32, 34, 38), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 6), (gx, gy + 24), (gx - 18, gy + 6)]
    dr.polygon(shield, fill=(244, 204, 34), outline=(22, 22, 24))
    # Три чёрные горизонтальные полосы-льва Баден-Вюртемберга
    for dy_l in [-10, 0, 10]:
        dr.rectangle([gx - 11, gy + dy_l - 2, gx + 11, gy + dy_l + 2], fill=(20, 20, 24))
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


def gen_drivesim_and_optics_bumps():
    """Деколь DriveSim.org (RGBA), короб 'Driving School', рифление фар и горизонтальные рёбра фонарей W140."""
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

    # Классическое вертикальное оптическое рифление стеклянных фар Mercedes W140!
    Wp = 512
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    flutes_v = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 44.0)
    bands_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 10.0)
    hmap_hl = np.clip((0.78 * flutes_v + 0.22 * bands_h) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap_hl, "L").save(os.path.join(TEX_DIR, "headlight_fluted_bump.png"))

    # Легендарные глубокие горизонтальные грязеотводящие рёбра задних фонарей Mercedes-Benz W140!
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 24.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 48.0) * np.sin(py / Wp * 2.0 * math.pi * 48.0)
    hmap_tl = np.clip((0.76 * ribs_h + 0.24 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap_tl, "L").save(os.path.join(TEX_DIR, "taillight_w140_ribs_bump.png"))


def gen_m119_engine_badge():
    """Центральная пластина двойного воздушного фильтра V8 M119: 'MERCEDES-BENZ · V8 5.0 32V'."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (28, 30, 34))
    rng = np.random.default_rng(119)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    arr = np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Характерные продольные рёбра двойного воздушного корпуса M119 V8
    for rx in [96, 148, 200, 824, 876, 928]:
        dr.rounded_rectangle([rx - 14, 70, rx + 14, H - 70], radius=8, fill=(52, 56, 62), outline=(146, 152, 162), width=3)

    dr.rounded_rectangle([244, 74, 780, H - 74], radius=24, fill=(24, 26, 30), outline=(130, 136, 148), width=6)

    # Чистое тёмное посадочное кольцо-медальон под объёмную 3D-звезду Mercedes сверху (без 2D-дубля!)
    cx, cy, r = 512, 265, 118
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 20, 24), outline=(110, 116, 126), width=6)

    f_mb = _font(62, bold=True)
    t_mb = "MERCEDES-BENZ"
    bb1 = dr.textbbox((0, 0), t_mb, font=f_mb)
    dr.text((512 - (bb1[2] - bb1[0]) / 2, 468), t_mb, fill=(236, 240, 246), font=f_mb)

    f_v8 = _font(96, bold=True)
    t_v8 = "V8 5.0 32V"
    bb2 = dr.textbbox((0, 0), t_v8, font=f_v8)
    dr.text((512 - (bb2[2] - bb2[0]) / 2, 590), t_v8, fill=(216, 222, 232), font=f_v8)

    f_sub = _font(44, bold=True)
    t_sub = "M119.980 · S 500 · DOHC"
    bb3 = dr.textbbox((0, 0), t_sub, font=f_sub)
    dr.text((512 - (bb3[2] - bb3[0]) / 2, 760), t_sub, fill=(158, 164, 176), font=f_sub)

    img.save(os.path.join(TEX_DIR, "m119_engine_badge.png"))


def gen_brake_rotor_and_leather():
    W = 512
    y, x = np.mgrid[0:W, 0:W].astype(np.float32) - W / 2.0
    r = np.sqrt(x * x + y * y) / (W / 2.0)
    grooves = 0.5 + 0.5 * np.sin(r * 240.0) * 0.4 + 0.25 * np.sin(r * 95.0)
    base = np.where(r < 0.52, 78.0, 155.0 + 38.0 * grooves)
    base = np.clip(base, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )

    rng = np.random.default_rng(140)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "champignon_leather_bump.png")
    )
    # Перфорированная кожа центральных вставок сидений Mercedes-Benz S-Class W140
    base_col = np.array([210, 194, 168], dtype=np.float32)
    noise_l = rng.normal(0, 6, (W, W, 1)).astype(np.float32)
    tex = np.clip(base_col + noise_l, 0, 255).astype(np.uint8)
    pimg = Image.fromarray(tex, "RGB")
    dp = ImageDraw.Draw(pimg)
    for py in range(8, W, 16):
        for px in range(8, W, 16):
            dp.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(138, 124, 104))
    pimg.save(os.path.join(TEX_DIR, "champignon_perforated.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_mb_wreath_emblem()
    gen_gauge_cluster_w140()
    gen_kla_climate_w140()
    gen_mb_exquisit_rds()
    gen_wood_wurzelnuss()
    gen_license_plate()
    gen_drivesim_and_optics_bumps()
    gen_m119_engine_badge()
    gen_brake_rotor_and_leather()
    print(f"[textures] Generated all Mercedes-Benz W140 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
