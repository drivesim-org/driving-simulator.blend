# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для BMW 5 Series E39 Touring (2000 Facelift) · 530d (R6 M57D30, 193 л.с., RWD, Alpinweiß III).
Генерирует:
- Классическую 4-шкальную приборную панель BMW E39 с янтарно-оранжевой (#FF6A00) подсветкой
  (спидометр слева 0..240, тахометр справа с экономайзером l/100km, топливо, температура, БК '530d E39');
- Штатную магнитолу BMW Business RDS / MID с янтарной индикацией;
- 2-зонный климат-контроль BMW IHKA с янтарными цифрами '21.0°C  21.0°C';
- Благородный корень тёмного ореха Nussbaumholz и карту шагрени кожи Montana;
- Немецкий номер Мюнхена 'M • E3 900' с баварским гербом, наклейкой TÜV 00 и картой тиснения;
- Рамку номера DriveSim.org, прозрачную деколь DriveSim.org и световой короб Driving School;
- Крышку двигателя 'BMW 530d · Common Rail', призматику фонарей и тормозной диск.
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


def gen_e39_gauge_cluster():
    """
    Классическая 4-шкальная приборная панель BMW E39 530d (2000 Facelift) с фирменной
    оранжево-янтарной (#FF6A00) подсветкой:
    - Крайний левый малый циферблат: Топливо DIESEL (0..1/2..70L)
    - Левый большой циферблат: Спидометр (0..240 km/h)
    - Правый большой циферблат: Тахометр (0..55 x100, красная зона с 4700) + экономайзер l/100km внизу!
    - Крайний правый малый циферблат: Температура ОЖ (синяя/красная зоны)
    - Нижняя широкая строка БК High OBC: '530d E39   6.8 l/100km   +16.5°C'
    """
    W, H = 2048, 720
    img = Image.new("RGB", (W, H), (10, 11, 13))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(14, 15, 18), outline=(44, 46, 52), width=4)

    # Фирменный янтарный BMW (#FF6A00 -> чуть ярче для AgX в рендере)
    col_amber     = (255, 118, 12)
    col_amber_dim = (196, 78, 8)
    col_amber_hi  = (255, 148, 38)
    col_red       = (242, 34, 18)
    col_blue      = (45, 132, 245)

    # 1. КРАЙНИЙ ЛЕВЫЙ МАЛЫЙ ЦИФЕРБЛАТ — ТОПЛИВО (DIESEL, 70 L)
    cx_f, cy_f, r_f = 235, 365, 152
    dr.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=(9, 10, 12), outline=(66, 68, 74), width=5)
    for k in range(13):
        ang = math.radians(150 + (k / 12.0) * 140)
        is_maj = (k % 3 == 0)
        col = col_red if k <= 1 else col_amber
        dr.line([cx_f + (r_f - (24 if is_maj else 14)) * math.cos(ang),
                 cy_f + (r_f - (24 if is_maj else 14)) * math.sin(ang),
                 cx_f + (r_f - 6) * math.cos(ang),
                 cy_f + (r_f - 6) * math.sin(ang)], fill=col, width=4 if is_maj else 2)
    for frac, lbl in [(0.0, "R"), (0.5, "1/2"), (1.0, "70")]:
        ang = math.radians(150 + frac * 140)
        tx, ty = cx_f + (r_f - 52) * math.cos(ang), cy_f + (r_f - 52) * math.sin(ang)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber_hi, font=f)
    dr.text((cx_f - 48, cy_f + 42), "DIESEL", fill=col_amber_dim, font=_font(22, bold=True))

    # 2. ЛЕВЫЙ БОЛЬШОЙ ЦИФЕРБЛАТ — СПИДОМЕТР (0..240 km/h — у BMW спидометр СЛЕВА!)
    cx_s, cy_s, r_s = 715, 338, 265
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(9, 10, 12), outline=(74, 76, 82), width=7)
    for v in range(0, 245, 5):
        frac = v / 240.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 18
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_amber, width=4 if is_maj else 2)
        if is_maj:
            f = _font(33, bold=True)
            rt = r_s - 76
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=col_amber_hi, font=f)
    dr.text((cx_s - 36, cy_s + 95), "km/h", fill=col_amber_dim, font=_font(26, bold=True))

    # 3. ПРАВЫЙ БОЛЬШОЙ ЦИФЕРБЛАТ — ТАХОМЕТР (0..55 x100) + ЭКОНОМАЙЗЕР l/100km ВНИЗУ!
    cx_t, cy_t, r_t = 1333, 338, 265
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(9, 10, 12), outline=(74, 76, 82), width=7)
    for i in range(56):
        frac = i / 55.0
        ang = math.radians(135 + frac * 255)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 47 else col_amber
        r_out = r_t - 18
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_t - 78
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(38, bold=True)
            txt = str(i // 10)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_amber_hi if i < 47 else col_red, font=f)
    dr.text((cx_t - 62, cy_t - 105), "1/min x1000", fill=col_amber_dim, font=_font(20, bold=True))

    # Фирменный экономайзер BMW (мгновенный расход l/100km) в нижней дуге тахометра!
    ec_r = 148
    ec_cy = cy_t + 108
    dr.arc([cx_t - ec_r, ec_cy - ec_r, cx_t + ec_r, ec_cy + ec_r], start=215, end=325, fill=col_amber, width=4)
    for k, lbl in [(0.0, "0"), (0.33, "10"), (0.66, "20"), (1.0, "30")]:
        a_e = math.radians(215 + k * 110)
        dr.line([cx_t + (ec_r - 12) * math.cos(a_e), ec_cy + (ec_r - 12) * math.sin(a_e),
                 cx_t + ec_r * math.cos(a_e), ec_cy + ec_r * math.sin(a_e)], fill=col_amber_hi, width=3)
        tx, ty = cx_t + (ec_r - 32) * math.cos(a_e), ec_cy + (ec_r - 32) * math.sin(a_e)
        f_e = _font(21, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f_e)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber_hi, font=f_e)
    dr.text((cx_t - 44, cy_t + 72), "l/100km", fill=col_amber_dim, font=_font(20, bold=True))
    # Стрелка экономайзера (на ~6.5 l/100km)
    ae_n = math.radians(238)
    dr.line([cx_t, ec_cy - 30, cx_t + (ec_r - 10) * math.cos(ae_n), ec_cy + (ec_r - 10) * math.sin(ae_n)],
            fill=(255, 86, 12), width=6)

    # 4. КРАЙНИЙ ПРАВЫЙ МАЛЫЙ ЦИФЕРБЛАТ — ТЕМПЕРАТУРА ОЖ
    cx_w, cy_w, r_w = 1813, 365, 152
    dr.ellipse([cx_w - r_w, cy_w - r_w, cx_w + r_w, cy_w + r_w], fill=(9, 10, 12), outline=(66, 68, 74), width=5)
    # Синий холодный и красный горячий сектор на шкале BMW
    dr.arc([cx_w - r_w + 10, cy_w - r_w + 10, cx_w + r_w - 10, cy_w + r_w - 10], start=250, end=295, fill=col_blue, width=10)
    dr.arc([cx_w - r_w + 10, cy_w - r_w + 10, cx_w + r_w - 10, cy_w + r_w - 10], start=10, end=45, fill=col_red, width=10)
    for k in range(11):
        ang = math.radians(250 + (k / 10.0) * 155)
        col = col_blue if k <= 2 else (col_red if k >= 8 else col_amber)
        dr.line([cx_w + (r_w - 22) * math.cos(ang), cy_w + (r_w - 22) * math.sin(ang),
                 cx_w + (r_w - 6) * math.cos(ang), cy_w + (r_w - 6) * math.sin(ang)], fill=col, width=4 if k % 5 == 0 else 2)
    dr.text((cx_w - 28, cy_w + 42), "°C", fill=col_amber_dim, font=_font(26, bold=True))

    # 5. ЦЕНТРАЛЬНЫЕ КОНТРОЛЬНЫЕ ЗНАЧКИ + ШИРОКАЯ НИЖНЯЯ СТРОКА HIGH OBC ('530d E39')
    # Зелёные стрелки поворотников сверху по центру + индикатор DSC
    dr.polygon([(940, 125), (978, 104), (978, 146)], fill=(38, 220, 68))
    dr.polygon([(1108, 125), (1070, 104), (1070, 146)], fill=(38, 220, 68))
    dr.ellipse([1008, 110, 1040, 142], fill=(255, 165, 20))  # жёлтый значок DSC / DDE

    # Пиктограмма автомобиля с проверкой дверей (Check Control)
    dr.rounded_rectangle([975, 210, 1073, 390], radius=18, fill=(18, 12, 8), outline=(120, 48, 8), width=3)
    dr.rounded_rectangle([995, 240, 1053, 360], radius=10, fill=(32, 16, 8), outline=col_amber_dim, width=2)

    # Нижняя длинная янтарная строка бортового компьютера High OBC BMW E39!
    dr.rounded_rectangle([545, 595, 1503, 682], radius=10, fill=(28, 10, 4), outline=(110, 46, 10), width=3)
    dr.text((572, 608), "530d E39   6.8 l/100km   +16.5°C   142850 km",
            fill=(255, 124, 16), font=_font(36, bold=True))

    # Фирменные светящиеся янтарно-красные стрелки BMW!
    for (cx, cy, length, ang_deg) in [
        (cx_f, cy_f, 118, 150 + 0.78 * 140),           # 3/4 бака
        (cx_s, cy_s, 215, 135.0),                      # 0 km/h
        (cx_t, cy_t, 215, 135 + (7.6 / 55.0) * 255),   # 760 об/мин холостой ход M57D30!
        (cx_w, cy_w, 118, 250 + 0.50 * 155),           # 90°C строго вертикально по центру!
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 26 * math.cos(ang), cy - 26 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=(255, 68, 14), width=10 if length > 150 else 6)
        rc = 26 if length > 150 else 16
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(18, 19, 22), outline=(92, 96, 106), width=3)

    img.save(os.path.join(TEX_DIR, "e39_gauge_cluster.png"))


def gen_e39_business_rds_and_ihka():
    """
    1) Магнитола BMW Business RDS + MID (Multi Information Display) с янтарной подсветкой;
    2) 2-зонный климат-контроль BMW IHKA (21.0°C  21.0°C) с янтарным экраном и красно-синими кнопками!
    """
    # --- 1. BMW Business RDS + MID ---
    W, H = 1024, 520
    img = Image.new("RGB", (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(img)
    col_amb = (255, 118, 14)
    col_amb_hi = (255, 148, 36)

    # Верхняя секция — кассетно-CD привод под откидной планкой BMW Business
    dr.rounded_rectangle([10, 10, W - 10, 215], radius=14, fill=(24, 26, 30), outline=(56, 60, 68), width=3)
    dr.rounded_rectangle([180, 56, 844, 88], radius=8, fill=(8, 9, 11), outline=(65, 68, 76), width=2)
    dr.text((318, 120), "BMW  Business  RDS", fill=(212, 216, 224), font=_font(38, bold=True))

    # Нижняя секция — MID-дисплей (янтарные пиксели!) + крутилка громкости + 6 кнопок
    dr.rounded_rectangle([10, 232, W - 10, H - 10], radius=14, fill=(22, 24, 28), outline=(56, 60, 68), width=3)
    # Левая крутилка громкости
    dr.ellipse([36, 280, 148, 392], fill=(32, 35, 42), outline=(118, 122, 132), width=4)
    dr.ellipse([54, 298, 130, 374], fill=(20, 22, 26), outline=(72, 76, 84), width=2)
    # Янтарный широкий MID-экран
    dr.rounded_rectangle([175, 256, 975, 378], radius=8, fill=(32, 12, 4), outline=(105, 45, 10), width=3)
    dr.text((205, 274), "FM1   BAYERN 3    97.3 MHz", fill=col_amb_hi, font=_font(42, bold=True))
    dr.text((205, 330), "RDS   TP    1   2   3   4   5   6     BC", fill=col_amb, font=_font(26, bold=True))
    # Нижний ряд клавиш с янтарными символами
    mid_btns = ["1", "2", "3", "4", "5", "6", "AUDIO", "BC"]
    for i, lbl in enumerate(mid_btns):
        bx = 175 + i * 101
        dr.rounded_rectangle([bx, 405, bx + 92, 485], radius=6, fill=(32, 34, 40), outline=(66, 70, 78), width=2)
        f = _font(22 if len(lbl) > 2 else 28, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (92 - (bb[2] - bb[0])) / 2, 430), lbl, fill=col_amb, font=f)
    img.save(os.path.join(TEX_DIR, "e39_business_rds.png"))

    # --- 2. 2-зонный климат-контроль BMW E39 IHKA (как на фото 06!) ---
    Wc, Hc = 1024, 340
    ic = Image.new("RGB", (Wc, Hc), (18, 20, 24))
    dc = ImageDraw.Draw(ic)
    dc.rounded_rectangle([8, 8, Wc - 8, Hc - 8], radius=16, fill=(22, 24, 28), outline=(56, 60, 68), width=3)
    # Центральный янтарный дисплей двухзонной температуры 21.0°C  21.0°C!
    dc.rounded_rectangle([245, 26, 779, 168], radius=8, fill=(30, 11, 4), outline=(105, 44, 10), width=3)
    dc.text((266, 48), "21.0°C", fill=col_amb_hi, font=_font(64, bold=True))
    dc.text((536, 48), "21.0°C", fill=col_amb_hi, font=_font(64, bold=True))
    dc.text((462, 128), "AUTO", fill=col_amb, font=_font(26, bold=True))
    for b in range(6):
        dc.rectangle([422 + b * 28, 120 - b * 4, 442 + b * 28, 126], fill=col_amb)

    # Левые и правые красно-синие клавиши регулировки температуры (фирменная деталь IHKA!)
    for bx in [138, 804]:
        dc.rounded_rectangle([bx, 28, bx + 82, 92], radius=6, fill=(34, 36, 42), outline=(72, 76, 84), width=2)
        dc.polygon([(bx + 41, 42), (bx + 22, 76), (bx + 60, 76)], fill=(235, 42, 28))   # красная вверх
        dc.rounded_rectangle([bx, 104, bx + 82, 168], radius=6, fill=(34, 36, 42), outline=(72, 76, 84), width=2)
        dc.polygon([(bx + 41, 152), (bx + 22, 118), (bx + 60, 118)], fill=(45, 138, 248))  # синяя вниз

    # Боковые кнопки AUTO / MAX / DEFROST и нижний ряд обдува
    for bx, lbl in [(26, "AUTO"), (910, "RECIRC")]:
        dc.rounded_rectangle([bx, 28, bx + 92, 168], radius=6, fill=(32, 35, 40), outline=(70, 74, 82), width=2)
        f = _font(20, bold=True)
        bb = dc.textbbox((0, 0), lbl, font=f)
        dc.text((bx + (92 - (bb[2] - bb[0])) / 2, 86), lbl, fill=col_amb, font=f)

    bot_btns = ["DEF", "UP", "MID", "FAN -", "FAN +", "FOOT", "REST", "A/C"]
    bw = 114
    for idx, lbl in enumerate(bot_btns):
        bx = 26 + idx * (bw + 8)
        dc.rounded_rectangle([bx, 206, bx + bw, 310], radius=8, fill=(30, 33, 39), outline=(70, 74, 82), width=2)
        f = _font(24, bold=True)
        bb = dc.textbbox((0, 0), lbl, font=f)
        dc.text((bx + (bw - (bb[2] - bb[0])) / 2, 244), lbl, fill=col_amb, font=f)
    ic.save(os.path.join(TEX_DIR, "e39_ihka_climate.png"))


def gen_walnut_wood_and_leather():
    """Благородная лакированная текстура корня тёмного ореха BMW Nussbaumholz + шагрень кожи Montana."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(530)

    # Корень тёмного ореха (Nussbaumholz): богатые завихрения тёплого тёмно-коричневого / янтарного дерева
    u = xx / W * 2.0 * math.pi
    v = yy / W * 2.0 * math.pi
    swirl = (
        np.sin(u * 2.0 + 1.4 * np.sin(v * 3.0) + 0.8 * np.cos(u * 3.0 - v * 2.0)) * 0.5
        + np.sin(v * 5.0 + 1.8 * np.sin(u * 2.0 + v)) * 0.35
        + np.cos((u * 4.0 + v * 2.0) + 0.9 * np.sin(v * 4.0)) * 0.15
    )
    rings = 0.5 + 0.5 * np.sin(swirl * 5.5)
    fine = 0.5 + 0.5 * np.sin(yy * 0.45 + swirl * 3.0)
    k = np.clip(0.65 * rings + 0.35 * fine, 0.0, 1.0)
    r = np.clip(38.0 + 88.0 * (k ** 1.15), 0, 255)
    g = np.clip(16.0 + 44.0 * (k ** 1.25), 0, 255)
    b = np.clip(6.0 + 16.0 * (k ** 1.35), 0, 255)
    wood = np.stack([r, g, b], axis=-1).astype(np.uint8)
    Image.fromarray(wood, "RGB").filter(ImageFilter.GaussianBlur(radius=0.6)).save(
        os.path.join(TEX_DIR, "e39_walnut_wood.png")
    )

    # Карта шагрени кожи Montana (сиденья, руль, подлокотники E39)
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.0)).save(
        os.path.join(TEX_DIR, "e39_leather_bump.png")
    )


def gen_license_plate_munich():
    """
    Фотореалистичный немецкий евро-номер Мюнхена (родного города BMW): 'M • E3 900'
    с наклейкой TÜV '00', баварским сине-белым ромбовидным гербом и картой тиснения!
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

    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, fill=None, outline=(195, 198, 202), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=(16, 16, 18), width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=245, width=18)

    # Левая синяя полоса Евросоюза с 12 золотыми звёздами и буквой D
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

    f_main = _font(216, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "M", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(225, y_txt, "M")
    draw_embossed_text(645, y_txt, "E3 900")

    # 12-секторная наклейка TÜV 00 (строго по требованию — TÜV '00'!)
    tx, ty, tr = 528, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(232, 145, 58), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(238, 158, 72), outline=(35, 35, 38), width=2)
    dr.text((tx - 14, ty - 12), "00", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Герб Баварии (Мюнхен — сине-белые ромбы!)
    gx, gy, gr = 528, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 242, 248), outline=(32, 34, 38), width=4)
    shield = [(gx - 19, gy - 19), (gx + 19, gy - 19), (gx + 19, gy + 5), (gx, gy + 24), (gx - 19, gy + 5)]
    dr.polygon(shield, fill=(246, 248, 252), outline=(25, 25, 28))
    # Синие баварские ромбы внутри щита
    for rx, ry in [(gx - 9, gy - 9), (gx + 9, gy - 9), (gx, gy + 1), (gx - 9, gy + 10), (gx + 9, gy + 10)]:
        dr.polygon([(rx, ry - 7), (rx + 7, ry), (rx, ry + 7), (rx - 7, ry)], fill=(18, 110, 210))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "e39_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "e39_license_plate_de_bump.png"))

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
    """Прозрачная деколь 'DriveSim.org', световой короб 'Driving School' и призматическая карта фонарей."""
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
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 46.0) * np.sin(py / Wp * 2.0 * math.pi * 46.0)
    hmap = np.clip((0.60 * ribs_h + 0.40 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_m57_cover_and_rotor():
    """Ребристая декоративная крышка двигателя 'BMW 530d · Common Rail' + тормозной диск."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 32))
    rng = np.random.default_rng(57)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    # 6 продольных рельефных серебристых рёбер по правой стороне (как на настоящей крышке M57!)
    for i in range(6):
        rx = 590 + i * 56
        dr.rounded_rectangle([rx, 80, rx + 22, H - 80], radius=8, fill=(145, 150, 158), outline=(72, 76, 82), width=2)

    # Тёмно-серебристая центральная плашка с крупной вертикальной/поперечной надписью BMW 530d · Common Rail
    dr.rounded_rectangle([70, 80, 520, H - 80], radius=24, fill=(36, 39, 45), outline=(140, 146, 156), width=4)

    # Фирменный сине-белый круглый логотип BMW в верхней части плашки
    cx, cy, r = 295, 260, 108
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 20, 24), outline=(218, 224, 232), width=12)
    r_in = 72
    dr.pieslice([cx - r_in, cy - r_in, cx + r_in, cy + r_in], start=180, end=270, fill=(22, 112, 205))
    dr.pieslice([cx - r_in, cy - r_in, cx + r_in, cy + r_in], start=0,   end=90,  fill=(22, 112, 205))
    dr.pieslice([cx - r_in, cy - r_in, cx + r_in, cy + r_in], start=270, end=360, fill=(242, 244, 248))
    dr.pieslice([cx - r_in, cy - r_in, cx + r_in, cy + r_in], start=90,  end=180, fill=(242, 244, 248))
    dr.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=(205, 210, 218), width=5)

    # Крупная чёткая маркировка BMW 530d · Common Rail
    f_bmw = _font(88, style="black")
    f_mod = _font(112, style="black")
    f_sub = _font(44, bold=True)
    for txt, fnt, yy_t, col in [
        ("BMW", f_bmw, 415, (230, 234, 240)),
        ("530d", f_mod, 535, (242, 245, 250)),
        ("Common Rail", f_sub, 695, (195, 202, 212)),
        ("M57D30 · R6", f_sub, 775, (150, 158, 168)),
    ]:
        bb = dr.textbbox((0, 0), txt, font=fnt)
        tw = bb[2] - bb[0]
        dr.text((295 - tw / 2.0, yy_t), txt, fill=col, font=fnt)
    img.save(os.path.join(TEX_DIR, "e39_m57_cover.png"))

    # Тормозной диск с радиальной выработкой
    Wr = 512
    y, x = np.mgrid[0:Wr, 0:Wr].astype(np.float32) - Wr / 2.0
    rr = np.sqrt(x * x + y * y) / (Wr / 2.0)
    grooves = 0.5 + 0.5 * np.sin(rr * 240.0) * 0.4 + 0.25 * np.sin(rr * 95.0)
    base = np.clip(np.where(rr < 0.50, 76.0, 158.0 + 38.0 * grooves), 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_e39_gauge_cluster()
    gen_e39_business_rds_and_ihka()
    gen_walnut_wood_and_leather()
    gen_license_plate_munich()
    gen_drivesim_and_roof_sign()
    gen_m57_cover_and_rotor()
    print(f"[textures] Generated all BMW E39 Touring 2000 530d textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
