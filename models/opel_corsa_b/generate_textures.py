# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Opel Corsa B (1997 Facelift) · 1.5 TD (Isuzu X15DT, 67 л.с.):
- Янтарно-жёлтая (#FFAA22) приборка Corsa B (0..200 km/h, тахометр 0..60, подпись CORSA B · 1.5 TD);
- Знаменитый верхний янтарный дисплей Opel TID ('14:40 · 18.5°C' + дата '10.05.97');
- Штатная магнитола Opel CAR 300 и панель 3 классических крутилок печки/обдува;
- Фирменная яркая узорчатая ткань сидений Opel 90-х (геометрический конфетти-орнамент Corsa B!);
- Немецкий евро-номер 'GG CB 197' (Грос-Герау / Рюссельсхайм, TÜV '99', герб Гессена) + рамка DriveSim.org;
- Клапанная крышка 'OPEL · 1.5 TURBO DIESEL' (Isuzu X15DT) + деколь DriveSim.org и короб Driving School;
- Рифление стекла фар Corsa B и призматика задних фонарей + тормозной диск.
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


def gen_corsa_gauge_cluster():
    """
    Янтарно-жёлтая (#FFAA22) приборная панель Opel Corsa B (1997 Facelift) 1.5 TD:
    - слева малая шкала температуры ОЖ (90..110°C);
    - в центре слева крупный тахометр (0..60 x100, красная зона с 4800 об/мин);
    - в центре справа крупный спидометр (0..200 km/h, CORSA B · 1.5 TD, одометр);
    - справа малая шкала уровня дизельного топлива.
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(18, 19, 22), outline=(54, 58, 66), width=4)

    col_amber     = (255, 170, 34)   # #FFAA22 фирменный янтарь Opel!
    col_amber_dim = (196, 128, 28)
    col_red       = (238, 42, 28)
    col_needle    = (255, 196, 68)

    # 1. Малая левая шкала — температура ОЖ
    cx_w, cy_w, r_w = 225, 455, 155
    dr.ellipse([cx_w - r_w, cy_w - r_w, cx_w + r_w, cy_w + r_w], fill=(12, 13, 16), outline=(84, 88, 98), width=6)
    for k in range(13):
        ang = math.radians(170 + (k / 12.0) * 200)
        col = col_red if k >= 10 else col_amber
        dr.line([cx_w + (r_w - 28) * math.cos(ang), cy_w + (r_w - 28) * math.sin(ang),
                 cx_w + (r_w - 12) * math.cos(ang), cy_w + (r_w - 12) * math.sin(ang)], fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.15, "90"), (0.50, "95"), (0.88, "110")]:
        ang = math.radians(170 + frac * 200)
        tx, ty = cx_w + (r_w - 58) * math.cos(ang), cy_w + (r_w - 58) * math.sin(ang)
        f = _font(25, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber, font=f)
    dr.text((cx_w - 22, cy_w + 64), "°C", fill=col_amber_dim, font=_font(26, bold=True))

    # 2. Крупный тахометр 1.5 TD (0..60 x100)
    cx_t, cy_t, r_t = 720, 395, 294
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(11, 12, 15), outline=(90, 94, 104), width=8)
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
            rt = r_t - 82
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(44, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 44, cy_t - 112), "x 100\n1/min", fill=col_amber_dim, font=_font(24, bold=True))
    dr.text((cx_t - 115, cy_t + 155), "CORSA B · 1.5 TD", fill=col_amber, font=_font(26, bold=True))

    # 3. Крупный спидометр Corsa B (0..200 km/h)
    cx_s, cy_s, r_s = 1330, 395, 294
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(11, 12, 15), outline=(90, 94, 104), width=8)
    for v in range(0, 205, 5):
        frac = v / 200.0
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
    # Янтарный одометр Corsa B 1997
    dr.rounded_rectangle([cx_s - 106, cy_s + 135, cx_s + 106, cy_s + 215], radius=8,
                         fill=(48, 28, 6), outline=(170, 108, 22), width=3)
    dr.text((cx_s - 84, cy_s + 142), "118450", fill=(255, 185, 55), font=_font(38, bold=True))
    dr.text((cx_s + 16, cy_s + 184), "246.8", fill=(235, 160, 42), font=_font(24, bold=True))

    # 4. Малая правая шкала — топливо (DIESEL, 46 л)
    cx_f, cy_f, r_f = 1823, 455, 155
    dr.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=(12, 13, 16), outline=(84, 88, 98), width=6)
    for k in range(13):
        ang = math.radians(170 + (k / 12.0) * 200)
        col = col_red if k <= 2 else col_amber
        dr.line([cx_f + (r_f - 28) * math.cos(ang), cy_f + (r_f - 28) * math.sin(ang),
                 cx_f + (r_f - 12) * math.cos(ang), cy_f + (r_f - 12) * math.sin(ang)], fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.12, "R"), (0.50, "1/2"), (0.88, "1/1")]:
        ang = math.radians(170 + frac * 200)
        tx, ty = cx_f + (r_f - 58) * math.cos(ang), cy_f + (r_f - 58) * math.sin(ang)
        f = _font(25, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber, font=f)
    dr.text((cx_f - 48, cy_f + 64), "DIESEL", fill=col_amber_dim, font=_font(24, bold=True))

    # Контрольные лампы вверху по центру (поворотники + спираль накала дизеля!)
    dr.polygon([(975, 118), (1004, 100), (1004, 136)], fill=(45, 225, 70))
    dr.polygon([(1073, 118), (1044, 100), (1044, 136)], fill=(45, 225, 70))
    dr.ellipse([1012, 152, 1036, 176], fill=(255, 175, 32))

    # Янтарные стрелки Corsa B
    for (cx, cy, length, ang_deg) in [
        (cx_w, cy_w, 114, 170 + 0.48 * 200),
        (cx_t, cy_t, 230, 140 + (8.5 / 60.0) * 260),
        (cx_s, cy_s, 230, 140.0),
        (cx_f, cy_f, 114, 170 + 0.75 * 200),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 30 * math.cos(ang), cy - 30 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=col_needle, width=10 if length > 150 else 7)
        rc = 26 if length > 150 else 17
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(105, 110, 120), width=3)

    img.save(os.path.join(TEX_DIR, "corsa_gauge_cluster.png"))


def gen_corsa_tid_radio_hvac():
    """
    1) Верхний янтарный дисплей Opel TID (в козырьке сверху по центру торпедо!): '14:40 · 18.5°C' + дата;
    2) Штатная магнитола Opel CAR 300 (Blaupunkt) с янтарной подсветкой;
    3) Панель 3 классических крутилок печки/обдува Corsa B.
    """
    # 1. Верхний янтарный дисплей Opel TID ('14:40 · 18.5°C')
    Wt, Ht = 1024, 240
    timg = Image.new("RGB", (Wt, Ht), (18, 16, 14))
    dt = ImageDraw.Draw(timg)
    dt.rounded_rectangle([10, 10, Wt - 10, Ht - 10], radius=18, fill=(26, 20, 12), outline=(66, 54, 34), width=4)
    dt.rounded_rectangle([26, 22, Wt - 112, Ht - 22], radius=12, fill=(58, 32, 6), outline=(200, 126, 22), width=3)
    dt.text((52, 38), "14:40   ·   18.5°C", fill=(255, 188, 48), font=_font(72, bold=True))
    dt.text((52, 134), "10.05.97   OPEL  TID", fill=(255, 168, 32), font=_font(52, bold=True))
    # Две фирменные круглые кнопки настройки времени/даты справа от дисплея TID
    for by in [78, 164]:
        dt.ellipse([Wt - 84, by - 24, Wt - 34, by + 24], fill=(38, 40, 46), outline=(112, 116, 126), width=3)
        dt.ellipse([Wt - 64, by - 5, Wt - 54, by + 5], fill=(215, 148, 34))
    timg.save(os.path.join(TEX_DIR, "corsa_tid_display.png"))

    # 2. Штатная кассетная 1-DIN магнитола Opel CAR 300 (Blaupunkt)
    Wr, Hr = 1024, 320
    rimg = Image.new("RGB", (Wr, Hr), (22, 24, 28))
    dr = ImageDraw.Draw(rimg)
    dr.rounded_rectangle([8, 8, Wr - 8, Hr - 8], radius=10, fill=(26, 28, 33), outline=(64, 68, 76), width=3)
    # Кассетный слот в центре сверху
    dr.rounded_rectangle([260, 26, 740, 86], radius=6, fill=(10, 11, 14), outline=(74, 78, 86), width=3)
    dr.text((385, 42), "OPEL  CAR  300", fill=(224, 228, 235), font=_font(30, bold=True))
    # Левая крутилка громкости/включения
    dr.ellipse([36, 74, 166, 204], fill=(36, 39, 46), outline=(132, 138, 148), width=4)
    dr.ellipse([56, 94, 146, 184], fill=(20, 22, 26), outline=(88, 92, 100), width=2)
    dr.text((76, 126), "VOL", fill=(255, 170, 34), font=_font(24, bold=True))
    # Функциональные кнопки (FM, AM, AS, TP, RDS, EJECT)
    for i, lbl in enumerate(["FM", "AM", "AS", "TP", "RDS", "▲"]):
        bx = 205 + i * 128
        dr.rounded_rectangle([bx, 114, bx + 114, 174], radius=6, fill=(38, 41, 48), outline=(78, 82, 92), width=2)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (114 - (bb[2] - bb[0])) / 2, 128), lbl, fill=(255, 172, 36), font=f)
    # 6 кнопок пресетов радиостанций (1..6) с янтарной подсветкой Opel
    for i in range(6):
        bx = 205 + i * 128
        dr.rounded_rectangle([bx, 204, bx + 114, 276], radius=6, fill=(36, 39, 46), outline=(76, 80, 90), width=2)
        dr.text((bx + 46, 222), str(i + 1), fill=(255, 170, 34), font=_font(32, bold=True))
    dr.text((780, 42), "BLAUPUNKT", fill=(168, 174, 184), font=_font(24, bold=True))
    rimg.save(os.path.join(TEX_DIR, "corsa_car300_radio.png"))

    # 3. Подложка под 3 классические круглые крутилки печки/обдува Opel Corsa B
    Wh, Hh = 1024, 340
    himg = Image.new("RGB", (Wh, Hh), (30, 32, 36))
    dh = ImageDraw.Draw(himg)
    dh.rounded_rectangle([8, 8, Wh - 8, Hh - 8], radius=16, fill=(34, 36, 42), outline=(74, 78, 86), width=4)
    # Левая крутилка — температура (синяя/красная дуга)
    cx1, cy1, r1 = 185, 172, 124
    dh.arc([cx1 - r1, cy1 - r1, cx1 + r1, cy1 + r1], start=135, end=270, fill=(28, 128, 245), width=18)
    dh.arc([cx1 - r1, cy1 - r1, cx1 + r1, cy1 + r1], start=270, end=45, fill=(235, 42, 32), width=18)
    dh.ellipse([cx1 - 88, cy1 - 88, cx1 + 88, cy1 + 88], fill=(20, 22, 26))
    # Центральная — скорость вентилятора (0, 1, 2, 3, 4)
    cx2, cy2, r2 = 512, 172, 124
    dh.ellipse([cx2 - 88, cy2 - 88, cx2 + 88, cy2 + 88], fill=(20, 22, 26))
    for k, lbl in enumerate(["0", "1", "2", "3", "4"]):
        ang = math.radians(200 + k * 35)
        tx, ty = cx2 + (r2 - 6) * math.cos(ang), cy2 + (r2 - 6) * math.sin(ang)
        f = _font(38, bold=True)
        bb = dh.textbbox((0, 0), lbl, font=f)
        dh.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(255, 176, 40), font=f)
    # Правая — направление обдува
    cx3, cy3, r3 = 839, 172, 124
    dh.ellipse([cx3 - 88, cy3 - 88, cx3 + 88, cy3 + 88], fill=(20, 22, 26))
    for k, lbl in enumerate(["○", "→", "↓", "↕", "♨"]):
        ang = math.radians(180 + k * 45)
        tx, ty = cx3 + (r3 - 4) * math.cos(ang), cy3 + (r3 - 4) * math.sin(ang)
        f = _font(32, bold=True)
        bb = dh.textbbox((0, 0), lbl, font=f)
        dh.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(255, 176, 40), font=f)
    himg.save(os.path.join(TEX_DIR, "corsa_hvac_panel.png"))


def gen_corsa_90s_fabric_and_optics():
    """
    Фирменная яркая узорчатая ткань сидений Opel Corsa B 90-х!
    Тёмно-графитовое плетение + характерные цветные диагональные геометрические
    штрихи и конфетти (бирюзовый, кобальтовый синий, янтарно-жёлтый и коралловый) —
    настоящая классика салонов Opel Corsa B 1993–2000!
    Плюс бамп рифлёных фар Corsa B и призматика задних фонарей.
    """
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(1997)

    # Базовое тёмно-серое фактурное плетение
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.90) * np.cos((xx - yy) * 0.90)
    noise = rng.normal(0, 4.0, (W, W))
    base = np.clip(58.0 + 18.0 * weave + noise, 0, 255)
    fab = np.stack([base * 0.94, base * 0.98, base * 1.06], axis=-1)

    # Яркий фирменный 90-х орнамент Opel Corsa B (повторяющиеся диагональные полоски + цветные конфетти)
    img_fab = Image.fromarray(np.clip(fab, 0, 255).astype(np.uint8), "RGB")
    df = ImageDraw.Draw(img_fab)
    palette = [
        (36, 178, 172),   # бирюза Opel 90-х
        (46, 112, 214),   # кобальт
        (232, 168, 38),   # охра / янтарь
        (206, 56, 68),    # малиново-красный акцент
        (132, 144, 164),  # светло-серый меланж
    ]
    # Диагональные тонкие жаккардовые полосы
    for step in range(-W, 2 * W, 48):
        df.line([(step, 0), (step + W // 2, W)], fill=(78, 86, 102), width=3)
        df.line([(step + 16, 0), (step + 16 + W // 2, W)], fill=(44, 52, 66), width=2)
    # Геометрические цветные штрихи / ромбики (фирменный узор Corsa B Swing / Joy / Edition!)
    for _ in range(380):
        px = int(rng.integers(0, W))
        py = int(rng.integers(0, W))
        col = palette[int(rng.integers(0, len(palette)))]
        kind = int(rng.integers(0, 3))
        if kind == 0:
            # Короткий диагональный мазок
            l = int(rng.integers(8, 18))
            df.line([(px, py), (px + l, py - l // 2)], fill=col, width=3)
        elif kind == 1:
            # Маленький ромб / квадратик
            r = int(rng.integers(3, 7))
            df.polygon([(px, py - r), (px + r, py), (px, py + r), (px - r, py)], fill=col)
        else:
            # Штрих-волна
            df.rectangle([px, py, px + 9, py + 3], fill=col)
    img_fab.save(os.path.join(TEX_DIR, "corsa_fabric_tex.png"))

    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "corsa_leather_bump.png")
    )

    # Классическое рифление стекла фар Opel Corsa B (вертикальные линзовые рёбра + центральная зона рассеивания, фото 03!)
    flutes_v = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 42.0)
    flutes_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 14.0)
    hl_bump = np.clip((0.76 * flutes_v + 0.24 * flutes_h) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hl_bump, "L").save(os.path.join(TEX_DIR, "fluted_headlight_bump.png"))

    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 32.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 40.0) * np.sin(yy / W * 2.0 * math.pi * 40.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_license_plate():
    """Немецкий евро-номер Грос-Герау / Рюссельсхайм (GG • CB 197, TÜV 99, герб Гессена) + рамка DriveSim.org."""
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
    draw_embossed_text(745, y_txt, "CB 197")

    # 12-секторная наклейка TÜV 99 (розовая/сиреневая — официальный цвет TÜV 1999 в Германии!)
    tx, ty, tr = 626, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(224, 142, 158), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(235, 156, 172), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "99", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Герб федеральной земли Гессен (Грос-Герау / Рюссельсхайм — родина Opel!)
    gx, gy, gr = 626, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(22, 68, 158), outline=(25, 25, 28))
    for dy_l, col_l in [(-12, (215, 34, 28)), (-5, (245, 245, 248)), (2, (215, 34, 28)), (9, (245, 245, 248))]:
        dr.rectangle([gx - 10, gy + dy_l, gx + 10, gy + dy_l + 6], fill=col_l)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "corsa_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "corsa_license_plate_de_bump.png"))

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
    """Прозрачная деколь 'DriveSim.org' и крышный короб 'Driving School'."""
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


def gen_valve_cover_and_rotor():
    """
    Характерная клапанная крышка 'OPEL · 1.5 TURBO DIESEL' (Isuzu X15DT)
    с оребрением и контрастной графикой + текстура переднего тормозного диска.
    """
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (36, 38, 42))
    rng = np.random.default_rng(15)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    # Алюминиевая литая рамка и декоративные продольные рёбра клапанной крышки Isuzu X15DT
    dr.rounded_rectangle([24, 24, W - 24, H - 24], radius=26, fill=(44, 47, 52), outline=(176, 182, 190), width=10)
    for ry in [58, 92, 418, 452]:
        dr.rectangle([58, ry, W - 58, ry + 12], fill=(164, 170, 178))

    # Центральная табличка: OPEL · 1.5 TURBO DIESEL
    dr.rounded_rectangle([64, 130, W - 64, 386], radius=16, fill=(28, 30, 34), outline=(140, 146, 156), width=5)
    # Окружность-подложка под 3D-молнию слева (X ~ 180)
    dr.ellipse([106, 184, 254, 332], fill=(20, 22, 26), outline=(196, 202, 210), width=8)
    dr.text((290, 152), "OPEL · 1.5", fill=(236, 240, 246), font=_font(96, style="black"))
    dr.text((290, 270), "TURBO", fill=(224, 42, 34), font=_font(78, style="black"))
    dr.text((598, 270), "DIESEL", fill=(218, 222, 230), font=_font(78, style="black"))

    img.save(os.path.join(TEX_DIR, "corsa_15td_valve_cover.png"))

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
    gen_corsa_gauge_cluster()
    gen_corsa_tid_radio_hvac()
    gen_corsa_90s_fabric_and_optics()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_valve_cover_and_rotor()
    print(f"[textures] Generated all Opel Corsa B (1997 Facelift) 1.5 TD textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
