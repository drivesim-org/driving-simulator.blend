# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Opel Vectra B (1999 Facelift) Caravan · 2.0 DTI 16V (X20DTH, 100 л.с., DriveSim.org / Driving School).
Включает:
- Приборную панель Opel Vectra B с янтарно-жёлтой (#FFAA22) подсветкой (4 шкалы: Temp, Tach 0..60, Speedo 0..220 km/h, Fuel);
- Встроенный справа в козырёк приборки янтарный дисплей Opel MID/TID ('15:10 · 19.5°C · VECTRA B DTI');
- Штатную магнитолу Opel CCR 600 / CDR 500 с янтарной подсветкой;
- Цифровой климат-контроль Opel ECC ('21.0°C' · AUTO · ECO — визитная карточка Vectra B Facelift!);
- Немецкий евро-номер 'GG VB 199' (Грос-Герау / Рюссельсхайм, TÜV '01', герб Гессена) + рамка DriveSim.org;
- Чёрно-серебристую крышку двигателя 'OPEL ECOTEC · 2.0 DTI 16V';
- Виниловую деколь DriveSim.org, световой короб Driving School, ткань салона, кожу и оптику.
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


def gen_vectra_gauge_cluster():
    """
    Оригинальная 4-шкальная приборная панель Opel Vectra B (1999 Facelift) 2.0 DTI 16V
    с фирменной янтарно-жёлтой (#FFAA22) подсветкой:
    - слева: температура ОЖ (70..100°C) + уровень дизеля (R..1/2..1/1);
    - в центре слева: крупный тахометр 0..60 x100 1/min (красная зона с 47.5);
    - в центре справа: крупный спидометр 0..220 km/h с янтарным цифровым ЖК-одометром!
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=46, fill=(18, 19, 23), outline=(54, 58, 66), width=4)

    col_amber     = (255, 170, 34)   # #FFAA22 фирменный янтарь Opel Vectra B!
    col_amber_dim = (198, 128, 28)
    col_red       = (238, 42, 28)
    col_needle    = (255, 196, 70)

    # 1. Малый левый указатель — ТЕМПЕРАТУРА ОЖ (X=225, Y=460)
    cx_w, cy_w, r_w = 225, 468, 156
    dr.ellipse([cx_w - r_w, cy_w - r_w, cx_w + r_w, cy_w + r_w], fill=(12, 13, 16), outline=(88, 92, 102), width=6)
    for k in range(13):
        ang = math.radians(170 + (k / 12.0) * 200)
        col = col_red if k >= 10 else col_amber
        dr.line([cx_w + (r_w - 28) * math.cos(ang), cy_w + (r_w - 28) * math.sin(ang),
                 cx_w + (r_w - 12) * math.cos(ang), cy_w + (r_w - 12) * math.sin(ang)], fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.15, "80"), (0.50, "90"), (0.88, "100")]:
        ang = math.radians(170 + frac * 200)
        tx, ty = cx_w + (r_w - 58) * math.cos(ang), cy_w + (r_w - 58) * math.sin(ang)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber, font=f)
    dr.text((cx_w - 22, cy_w + 68), "°C", fill=col_amber_dim, font=_font(26, bold=True))

    # 2. Крупный левый-центральный — ТАХОМЕТР (0..60 x100, X=720, Y=395)
    cx_t, cy_t, r_t = 720, 395, 294
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(11, 12, 15), outline=(92, 96, 106), width=8)
    for i in range(61):
        frac = i / 60.0
        ang = math.radians(140 + frac * 260)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 48 else col_amber
        r_out = r_t - 20
        r_in = r_out - (30 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_t - 84
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(44, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 44, cy_t - 115), "x 100\n1/min", fill=col_amber_dim, font=_font(24, bold=True))
    dr.text((cx_t - 62, cy_t + 160), "2.0 DTI", fill=col_amber, font=_font(30, bold=True))

    # 3. Крупный правый-центральный — СПИДОМЕТР (0..220 km/h, X=1330, Y=395)
    cx_s, cy_s, r_s = 1330, 395, 294
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(11, 12, 15), outline=(92, 96, 106), width=8)
    for v in range(0, 225, 5):
        frac = v / 220.0
        ang = math.radians(140 + frac * 260)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 20
        r_in = r_out - (28 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_amber, width=4 if is_maj else 2)
        if is_maj:
            f = _font(36, bold=True)
            rt = r_s - 80
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_amber, font=f)
    dr.text((cx_s - 38, cy_s - 102), "km/h", fill=col_amber_dim, font=_font(26, bold=True))
    # Янтарный ЖК-одометр Vectra B внизу спидометра
    dr.rounded_rectangle([cx_s - 110, cy_s + 135, cx_s + 110, cy_s + 215], radius=8,
                         fill=(52, 30, 6), outline=(178, 112, 22), width=3)
    dr.text((cx_s - 88, cy_s + 142), "148920", fill=(255, 186, 52), font=_font(38, bold=True))
    dr.text((cx_s + 18, cy_s + 184), "412.6", fill=(235, 160, 42), font=_font(24, bold=True))

    # 4. Малый правый указатель — ТОПЛИВО (60 L DIESEL, X=1823, Y=468)
    cx_f, cy_f, r_f = 1823, 468, 156
    dr.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=(12, 13, 16), outline=(88, 92, 102), width=6)
    for k in range(13):
        ang = math.radians(170 + (k / 12.0) * 200)
        col = col_red if k <= 2 else col_amber
        dr.line([cx_f + (r_f - 28) * math.cos(ang), cy_f + (r_f - 28) * math.sin(ang),
                 cx_f + (r_f - 12) * math.cos(ang), cy_f + (r_f - 12) * math.sin(ang)], fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.12, "R"), (0.50, "30"), (0.88, "60")]:
        ang = math.radians(170 + frac * 200)
        tx, ty = cx_f + (r_f - 58) * math.cos(ang), cy_f + (r_f - 58) * math.sin(ang)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber, font=f)
    dr.text((cx_f - 48, cy_f + 68), "DIESEL", fill=col_amber_dim, font=_font(24, bold=True))

    # Контрольные лампы
    dr.polygon([(975, 118), (1004, 100), (1004, 136)], fill=(45, 225, 70))
    dr.polygon([(1073, 118), (1044, 100), (1044, 136)], fill=(45, 225, 70))
    dr.ellipse([1012, 152, 1036, 176], fill=(255, 175, 32))

    # Светящиеся янтарные стрелки Vectra B
    for (cx, cy, length, ang_deg) in [
        (cx_w, cy_w, 116, 170 + 0.50 * 200),
        (cx_t, cy_t, 230, 140 + (8.2 / 60.0) * 260),
        (cx_s, cy_s, 230, 140.0),
        (cx_f, cy_f, 116, 170 + 0.74 * 200),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 32 * math.cos(ang), cy - 32 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=col_needle, width=10 if length > 150 else 7)
        rc = 28 if length > 150 else 18
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(105, 110, 120), width=3)

    img.save(os.path.join(TEX_DIR, "vectra_gauge_cluster.png"))


def gen_vectra_mid_radio_ecc():
    """
    Уникальная электроника салона Opel Vectra B (1999 Facelift):
    1) Янтарный дисплей Opel MID/TID справа в козырьке приборки ('15:10 · 19.5°C · VECTRA B DTI');
    2) Штатная магнитола Opel CCR 600 / CDR 500;
    3) Цифровой электронный климат-контроль Opel ECC ('21.0°C' · AUTO · ECO)!
    """
    # 1. Янтарный бортовой дисплей Opel MID/TID (установлен справа от приборов в общем козырьке Vectra B!)
    Wm, Hm = 768, 512
    mimg = Image.new("RGB", (Wm, Hm), (16, 15, 14))
    dm = ImageDraw.Draw(mimg)
    dm.rounded_rectangle([12, 12, Wm - 12, Hm - 12], radius=24, fill=(26, 20, 12), outline=(72, 56, 34), width=5)
    # Яркий янтарный матричный экран Opel MID (#FFAA22)
    dm.rounded_rectangle([32, 34, Wm - 32, Hm - 34], radius=14, fill=(58, 32, 6), outline=(210, 132, 24), width=4)
    # Верхняя строка: часы и наружная температура
    dm.text((62, 66), "15:10", fill=(255, 190, 52), font=_font(92, bold=True))
    dm.text((405, 74), "19.5°C", fill=(255, 178, 38), font=_font(76, bold=True))
    dm.line([52, 190, Wm - 52, 190], fill=(185, 118, 22), width=4)
    # Средняя строка: модель и борткомпьютер
    dm.text((62, 218), "VECTRA B DTI", fill=(255, 170, 34), font=_font(80, bold=True))
    dm.line([52, 328, Wm - 52, 328], fill=(165, 104, 20), width=3)
    # Нижняя строка: расход дизеля и дата
    dm.text((62, 356), "5.8 l/100km   ·   CD 01", fill=(242, 162, 34), font=_font(50, bold=True))
    mimg.save(os.path.join(TEX_DIR, "vectra_mid_display.png"))

    # 2. Штатная 1-DIN магнитола Opel CCR 600 / CDR 500
    Wr, Hr = 1024, 320
    rimg = Image.new("RGB", (Wr, Hr), (22, 24, 28))
    dr = ImageDraw.Draw(rimg)
    dr.rounded_rectangle([8, 8, Wr - 8, Hr - 8], radius=10, fill=(26, 28, 33), outline=(64, 68, 76), width=3)
    dr.rounded_rectangle([220, 26, 860, 58], radius=6, fill=(10, 11, 14), outline=(72, 76, 84), width=2)
    dr.text((545, 68), "OPEL  CCR 600 / CDR 500", fill=(215, 220, 226), font=_font(24, bold=True))
    dr.ellipse([38, 76, 168, 206], fill=(34, 37, 44), outline=(128, 134, 144), width=4)
    dr.ellipse([58, 96, 148, 186], fill=(20, 22, 26), outline=(85, 90, 98), width=2)
    dr.text((76, 128), "VOL", fill=(255, 170, 34), font=_font(24, bold=True))
    for i, lbl in enumerate(["FM", "AM", "CD", "TP", "AS", "RDS"]):
        bx = 210 + i * 124
        dr.rounded_rectangle([bx, 112, bx + 112, 174], radius=6, fill=(36, 39, 46), outline=(78, 82, 92), width=2)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (112 - (bb[2] - bb[0])) / 2, 128), lbl, fill=(255, 172, 36), font=f)
    for i in range(6):
        bx = 210 + i * 124
        dr.rounded_rectangle([bx, 204, bx + 112, 276], radius=6, fill=(34, 37, 44), outline=(76, 80, 90), width=2)
        dr.text((bx + 44, 222), str(i + 1), fill=(255, 170, 34), font=_font(32, bold=True))
    dr.rounded_rectangle([900, 26, 986, 86], radius=6, fill=(40, 44, 52), outline=(82, 86, 94), width=2)
    dr.text((926, 42), "▲", fill=(255, 170, 34), font=_font(28, bold=True))
    rimg.save(os.path.join(TEX_DIR, "vectra_radio_ccr600.png"))

    # 3. ЦИФРОВОЙ КЛИМАТ-КОНТРОЛЬ OPEL VECTRA B ECC ('21.0°C' · AUTO · ECO)!
    We, He = 1024, 384
    eimg = Image.new("RGB", (We, He), (24, 26, 30))
    de = ImageDraw.Draw(eimg)
    de.rounded_rectangle([10, 10, We - 10, He - 10], radius=16, fill=(28, 30, 35), outline=(74, 78, 86), width=4)

    # Левое цифровое янтарное окошко температуры: 21.0°C
    de.rounded_rectangle([42, 36, 380, 152], radius=10, fill=(56, 30, 6), outline=(195, 122, 24), width=3)
    de.text((78, 52), "21.0°C", fill=(255, 184, 42), font=_font(72, bold=True))
    # Центральное цифровое окошко скорости вентилятора + AUTO
    de.rounded_rectangle([404, 36, 650, 152], radius=10, fill=(52, 28, 6), outline=(185, 116, 22), width=3)
    de.text((430, 46), "AUTO", fill=(255, 170, 34), font=_font(34, bold=True))
    de.text((436, 92), "FAN  4", fill=(255, 188, 52), font=_font(44, bold=True))
    # Правое цифровое окошко направления обдува / ECC
    de.rounded_rectangle([674, 36, 982, 152], radius=10, fill=(52, 28, 6), outline=(185, 116, 22), width=3)
    de.text((712, 48), "OPEL ECC", fill=(255, 170, 34), font=_font(34, bold=True))
    de.text((726, 96), "→  ↓  ♨", fill=(255, 188, 52), font=_font(40, bold=True))

    # Нижние 2 ряда фирменных кнопок Opel Vectra B ECC (+ / -, AUTO, ECO, MAX, RECIRC, OFF)
    row1 = ["TEMP -", "TEMP +", "AUTO", "ECO", "FAN -", "FAN +"]
    row2 = ["DEFROST", "REAR", "RECIRC", "FACE", "FEET", "OFF"]
    for ir, r_btns in enumerate([row1, row2]):
        y0 = 180 + ir * 92
        for ib, lbl in enumerate(r_btns):
            x0 = 42 + ib * 158
            is_hi = lbl in ("AUTO", "ECO")
            fill_b = (42, 46, 54) if not is_hi else (58, 44, 22)
            de.rounded_rectangle([x0, y0, x0 + 144, y0 + 74], radius=8,
                                 fill=fill_b, outline=(96, 100, 110), width=3)
            f = _font(24, bold=True)
            bb = de.textbbox((0, 0), lbl, font=f)
            de.text((x0 + (144 - (bb[2] - bb[0])) / 2, y0 + 22), lbl,
                    fill=(255, 178, 38), font=f)
            if is_hi:
                de.rounded_rectangle([x0 + 46, y0 + 8, x0 + 98, y0 + 14], radius=3, fill=(255, 185, 42))

    eimg.save(os.path.join(TEX_DIR, "vectra_ecc_climate.png"))


def gen_fabric_and_leather():
    """Фактурная велюрово-жаккардовая ткань сидений Opel Vectra B (1999 Facelift) + шагрень кожи."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(1999)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.72) * np.cos((xx - yy) * 0.72)
    stripe = (np.sin(xx * 0.18 + yy * 0.08) > 0.72).astype(np.float32) * 16.0
    noise = rng.normal(0, 4.2, (W, W))
    lum = np.clip(70.0 + 18.0 * weave + stripe + noise, 0, 255)
    fab = np.stack([lum * 0.96, lum * 0.99, lum * 1.05], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "vectra_fabric_tex.png"))

    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "vectra_leather_bump.png")
    )


def gen_license_plate():
    """Немецкий евро-номер Грос-Герау / Рюссельсхайм (GG • VB 199, TÜV '01', герб Гессена) + рамка DriveSim.org."""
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

    f_main = _font(206, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "GG", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(215, y_txt, "GG")
    draw_embossed_text(740, y_txt, "VB 199")

    # 12-секторная наклейка TÜV 01 (выпуск 1999 -> техосмотр 2001!)
    tx, ty, tr = 620, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(42, 168, 84), outline=(35, 35, 38), width=3)
    for m_i in range(12):
        ang = math.radians(m_i * 30 - 90)
        x1, y1 = tx + (tr - 11) * math.cos(ang), ty + (tr - 11) * math.sin(ang)
        x2, y2 = tx + (tr - 2) * math.cos(ang), ty + (tr - 2) * math.sin(ang)
        dr.line([(x1, y1), (x2, y2)], fill=(25, 25, 28), width=2)
    dr.ellipse([tx - 20, ty - 20, tx + 20, ty + 20], fill=(242, 244, 246), outline=(45, 45, 48), width=2)
    dr.text((tx - 15, ty - 14), "01", fill=(18, 18, 22), font=_font(24, bold=True))

    # Герб земли Гессен (Hessen — Groß-Gerau / Rüsselsheim!)
    lx, ly, lr = 620, 222, 42
    dr.ellipse([lx - lr - 3, ly - lr - 3, lx + lr + 3, ly + lr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(242, 244, 248), outline=(28, 42, 92), width=4)
    dr.polygon([(lx - 18, ly - 18), (lx + 18, ly - 18), (lx + 18, ly + 8), (lx, ly + 26), (lx - 18, ly + 8)],
               fill=(24, 72, 168), outline=(22, 22, 24))
    for iy_s in range(-12, 14, 7):
        dr.line([(lx - 11, ly + iy_s), (lx + 11, ly + iy_s)], fill=(224, 34, 34), width=3)
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=190)
    db.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=195)

    img.save(os.path.join(TEX_DIR, "vectra_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.5)).save(os.path.join(TEX_DIR, "vectra_license_plate_de_bump.png"))

    # Нижняя рекламная полоса рамки номера 'DriveSim.org · Opel Vectra B 2.0 DTI 16V'
    Wh, Hh = 1560, 76
    himg = Image.new("RGB", (Wh, Hh), (16, 17, 20))
    dh = ImageDraw.Draw(himg)
    dh.line([(0, 2), (Wh, 2)], fill=(46, 48, 54), width=2)
    f_h = _font(36, bold=True)
    txt = "DriveSim.org   ·   Opel Vectra B Caravan 2.0 DTI 16V"
    bb = dh.textbbox((0, 0), txt, font=f_h)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dh.text(((Wh - tw) / 2 - bb[0], (Hh - th) / 2 - bb[1]), txt, fill=(235, 240, 246), font=f_h)
    himg.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_drivesim_decal_and_roof_sign():
    """Фирменная виниловая деколь DriveSim.org + двухсторонний короб Driving School."""
    Wd, Hd = 2048, 440
    img = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_logo = _font(236, style="black")
    p1, p2 = "DriveSim", ".org"
    b1 = dr.textbbox((0, 0), p1, font=f_logo)
    b2 = dr.textbbox((0, 0), p2, font=f_logo)
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    h_tot = max(b1[3] - b1[1], b2[3] - b2[1])
    x0 = (Wd - (w1 + w2)) * 0.5 - b1[0]
    y0 = (Hd - h_tot) * 0.44 - b1[1]
    navy = (16, 40, 88, 255)
    blue = (24, 116, 212, 255)
    dr.text((x0 + 4, y0 + 5), p1, fill=(10, 14, 24, 95), font=f_logo)
    dr.text((x0 + w1 + 4, y0 + 5), p2, fill=(10, 14, 24, 95), font=f_logo)
    dr.text((x0, y0), p1, fill=navy, font=f_logo)
    dr.text((x0 + w1, y0), p2, fill=blue, font=f_logo)
    bar_y = int(y0 + h_tot + 38)
    dr.rounded_rectangle([int(x0), bar_y, int(x0 + w1 * 0.72), bar_y + 18], radius=9, fill=navy)
    dr.rounded_rectangle([int(x0 + w1 * 0.74), bar_y, int(x0 + w1 + w2), bar_y + 18], radius=9, fill=blue)
    img.save(os.path.join(TEX_DIR, "drivesim_decal.png"))

    Ws, Hs = 2048, 384
    simg = Image.new("RGB", (Ws, Hs), (244, 247, 252))
    ds = ImageDraw.Draw(simg)
    ds.rounded_rectangle([8, 8, Ws - 8, Hs - 8], radius=22, fill=(246, 248, 252), outline=(18, 48, 108), width=16)
    ds.rounded_rectangle([24, 24, 290, Hs - 24], radius=12, fill=(16, 56, 142))
    f_l = _font(230, style="black")
    bbl = ds.textbbox((0, 0), "L", font=f_l)
    ds.text((157 - (bbl[2] - bbl[0]) / 2 - bbl[0], (Hs - (bbl[3] - bbl[1])) / 2 - bbl[1] - 4),
            "L", fill=(250, 252, 255), font=f_l)
    f_ds = _font(172, style="black")
    txt = "Driving School"
    bbt = ds.textbbox((0, 0), txt, font=f_ds)
    tx_c = 290 + (Ws - 320 - (bbt[2] - bbt[0])) * 0.5 - bbt[0]
    ty_c = (Hs - (bbt[3] - bbt[1])) * 0.42 - bbt[1]
    ds.text((tx_c, ty_c), txt, fill=(14, 34, 78), font=f_ds)
    f_sub = _font(44, bold=True)
    sub = "DriveSim.org  ·  OPEL VECTRA B CARAVAN  ·  2.0 DTI 16V"
    bbs = ds.textbbox((0, 0), sub, font=f_sub)
    ds.text((290 + (Ws - 320 - (bbs[2] - bbs[0])) * 0.5 - bbs[0], Hs - 76), sub, fill=(24, 112, 208), font=f_sub)
    simg.save(os.path.join(TEX_DIR, "driving_school_sign.png"))


def gen_ecotec_engine_cover_texture():
    """
    Чёрно-серебристая рельефная крышка двигателя 'OPEL ECOTEC · 2.0 DTI 16V' (X20DTH, 100 л.с.)
    с посадочной зоной под настоящую 3D-эмблему Opel Blitz!
    """
    W, H = 1024, 768
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([18, 18, W - 18, H - 18], radius=40, fill=(26, 28, 33), outline=(74, 78, 86), width=8)
    for rx in [145, 365, 585, 805]:
        dr.rounded_rectangle([rx, 46, rx + 76, 305], radius=16, fill=(38, 41, 48), outline=(66, 70, 78), width=4)
    # Контрастная серебристая центральная планка ECOTEC Opel Vectra B!
    dr.rounded_rectangle([54, 332, W - 54, 578], radius=24, fill=(192, 196, 204), outline=(105, 110, 118), width=6)
    dr.rounded_rectangle([72, 350, W - 72, 560], radius=18, fill=(208, 212, 218), outline=(140, 145, 154), width=3)

    # Серебристая зона слева для установки настоящей объёмной 3D-эмблемы Opel Blitz (backing=True!)
    # Чёткая надпись OPEL ECOTEC · 2.0 DTI 16V справа от 3D-молнии!
    dr.text((285, 366), "OPEL ECOTEC", fill=(20, 22, 26), font=_font(82, style="black"))
    dr.text((285, 470), "2.0 DTI 16V", fill=(198, 24, 24), font=_font(66, style="black"))
    dr.text((715, 486), "X20DTH", fill=(62, 66, 74), font=_font(36, bold=True))

    # Нижняя ребристая окантовка крышки
    for ix in range(86, W - 120, 92):
        dr.rounded_rectangle([ix, 614, ix + 56, 708], radius=10, fill=(34, 37, 44), outline=(62, 66, 74), width=3)

    img.save(os.path.join(TEX_DIR, "ecotec_cover_x20dth.png"))


def gen_brake_and_optics():
    """Радиальные бороздки тормозного диска и горизонтально-призматический бамп задних фонарей Caravan."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32) - W * 0.5
    rr = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)
    grooves = 158.0 + 30.0 * np.sin(rr * 0.96) + 12.0 * np.cos(rr * 2.35 + ang * 2.0)
    rot = np.clip(grooves, 85, 225).astype(np.uint8)
    Image.fromarray(np.stack([rot, rot, rot], axis=-1), "RGB").save(os.path.join(TEX_DIR, "brake_rotor_tex.png"))

    Wp = 256
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    # Характерное горизонтальное рифление задних фонарей Opel Vectra B Caravan (фото 01, 04!)
    prism = 128.0 + 82.0 * np.sin(py * 0.88) + 26.0 * np.sin(px * 0.45)
    Image.fromarray(np.clip(prism, 0, 255).astype(np.uint8), "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_vectra_gauge_cluster()
    gen_vectra_mid_radio_ecc()
    gen_fabric_and_leather()
    gen_license_plate()
    gen_drivesim_decal_and_roof_sign()
    gen_ecotec_engine_cover_texture()
    gen_brake_and_optics()
    print(f"[TEX] Generated all procedural textures for Opel Vectra B 1999 in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
