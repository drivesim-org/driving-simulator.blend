# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Opel Astra G Caravan (1998) · 2.0 DTI 16V (X20DTL, 100 л.с., DriveSim.org / Driving School).
Включает:
- Приборную панель Opel Astra G с янтарно-жёлтой (#FFAA22) подсветкой (0..220 км/ч, тахометр 0..60);
- Верхний янтарный информационный дисплей Opel TID/MID ('14:25 · 19.5°C · OPEL ASTRA G');
- Штатную магнитолу Opel CAR 400 / CDR 500 и панель 3 крутилок климата Opel;
- Немецкий евро-номер 'GG AG 198' (Грос-Герау / Рюссельсхайм — родина Opel!, TÜV '00', герб Гессена);
- Чёрно-серебристую крышку двигателя 'OPEL ECOTEC · DTI 16V' с логотипом Opel Blitz (фото 02!);
- Виниловую деколь DriveSim.org, световой короб Driving School, ткань салона и оптику фонарей.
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


def gen_opel_gauge_cluster():
    """
    Приборная панель Opel Astra G (1998) 2.0 DTI 16V — компоновка по фото 04 с янтарно-жёлтой (#FFAA22) подсветкой:
    - слева малый указатель температуры ОЖ (70..100°C);
    - в центре слева крупный тахометр (0..60 x100, красная зона с 47.5);
    - в центре справа крупный спидометр (0..220 км/ч) с янтарным цифровым одометром;
    - справа малый указатель уровня топлива (0..1/2..1/1).
    """
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=48, fill=(18, 19, 22), outline=(52, 55, 62), width=4)

    col_amber     = (255, 170, 34)   # #FFAA22 фирменный янтарь Opel!
    col_amber_dim = (195, 126, 28)
    col_red       = (238, 42, 28)
    col_needle    = (255, 198, 72)

    # 1. Малый левый указатель — ТЕМПЕРАТУРА ОЖ (X=225, Y=460)
    cx_w, cy_w, r_w = 225, 470, 158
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

    # 2. Крупный левый-центральный — ТАХОМЕТР (0..60 x100, X=720, Y=390)
    cx_t, cy_t, r_t = 720, 395, 295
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
    dr.text((cx_t - 42, cy_t - 115), "x 100\n1/min", fill=col_amber_dim, font=_font(24, bold=True))
    dr.text((cx_t - 62, cy_t + 160), "2.0 DTI", fill=col_amber, font=_font(30, bold=True))

    # 3. Крупный правый-центральный — СПИДОМЕТР (0..220 км/ч, X=1330, Y=395)
    cx_s, cy_s, r_s = 1330, 395, 295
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
    # Янтарный ЖК-одометр Opel внизу спидометра
    dr.rounded_rectangle([cx_s - 108, cy_s + 135, cx_s + 108, cy_s + 215], radius=8,
                         fill=(48, 28, 6), outline=(170, 108, 22), width=3)
    dr.text((cx_s - 86, cy_s + 142), "142860", fill=(255, 185, 55), font=_font(38, bold=True))
    dr.text((cx_s + 18, cy_s + 184), "318.4", fill=(235, 160, 42), font=_font(24, bold=True))

    # 4. Малый правый указатель — ТОПЛИВО (0..1/2..1/1, X=1823, Y=470)
    cx_f, cy_f, r_f = 1823, 470, 158
    dr.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=(12, 13, 16), outline=(88, 92, 102), width=6)
    for k in range(13):
        ang = math.radians(170 + (k / 12.0) * 200)
        col = col_red if k <= 2 else col_amber
        dr.line([cx_f + (r_f - 28) * math.cos(ang), cy_f + (r_f - 28) * math.sin(ang),
                 cx_f + (r_f - 12) * math.cos(ang), cy_f + (r_f - 12) * math.sin(ang)], fill=col, width=4 if k % 3 == 0 else 2)
    for frac, lbl in [(0.12, "R"), (0.50, "1/2"), (0.88, "1/1")]:
        ang = math.radians(170 + frac * 200)
        tx, ty = cx_f + (r_f - 58) * math.cos(ang), cy_f + (r_f - 58) * math.sin(ang)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_amber, font=f)
    dr.text((cx_f - 48, cy_f + 68), "DIESEL", fill=col_amber_dim, font=_font(24, bold=True))

    # Контрольные лампы вверху между тахометром и спидометром
    dr.polygon([(975, 118), (1004, 100), (1004, 136)], fill=(45, 225, 70))
    dr.polygon([(1073, 118), (1044, 100), (1044, 136)], fill=(45, 225, 70))
    dr.ellipse([1012, 152, 1036, 176], fill=(255, 175, 32))

    # Светящиеся янтарно-белые стрелки Opel Astra G
    for (cx, cy, length, ang_deg) in [
        (cx_w, cy_w, 118, 170 + 0.50 * 200),
        (cx_t, cy_t, 232, 140 + (8.5 / 60.0) * 260),
        (cx_s, cy_s, 232, 140.0),
        (cx_f, cy_f, 118, 170 + 0.72 * 200),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 32 * math.cos(ang), cy - 32 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=col_needle, width=10 if length > 150 else 7)
        rc = 28 if length > 150 else 18
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(105, 110, 120), width=3)

    img.save(os.path.join(TEX_DIR, "opel_gauge_cluster.png"))


def gen_opel_tid_radio_hvac():
    """
    1) Верхний янтарный дисплей Opel TID/MID: '14:25 · 19.5°C · OPEL ASTRA G' (фото 04!);
    2) Штатная 1-DIN магнитола Opel CAR 400 / CDR 500;
    3) Панель 3 классических крутилок климата Opel (сине-красная шкала, 1-2-3-4, обдув).
    """
    # 1. Верхний янтарный дисплей Opel TID/MID
    Wt, Ht = 1024, 256
    timg = Image.new("RGB", (Wt, Ht), (18, 16, 14))
    dt = ImageDraw.Draw(timg)
    dt.rounded_rectangle([10, 10, Wt - 10, Ht - 10], radius=16, fill=(28, 22, 12), outline=(65, 52, 32), width=4)
    # Светящийся янтарный матричный экран Opel (#FFAA22)
    dt.rounded_rectangle([28, 24, Wt - 110, Ht - 24], radius=10, fill=(56, 30, 6), outline=(195, 122, 22), width=3)
    dt.text((54, 42), "14:25   ·   19.5°C", fill=(255, 186, 46), font=_font(64, bold=True))
    dt.text((54, 134), "OPEL  ASTRA  G", fill=(255, 170, 34), font=_font(68, bold=True))
    # Две характерные круглые кнопки настройки часов/даты справа от экрана (как на фото 04!)
    for by in [82, 174]:
        dt.ellipse([Wt - 84, by - 26, Wt - 32, by + 26], fill=(38, 40, 46), outline=(110, 114, 124), width=3)
        dt.ellipse([Wt - 64, by - 6, Wt - 52, by + 6], fill=(210, 145, 32))
    timg.save(os.path.join(TEX_DIR, "opel_tid_display.png"))

    # 2. Штатная 1-DIN магнитола Opel CAR 400 / CDR 500 (фото 04!)
    Wr, Hr = 1024, 320
    rimg = Image.new("RGB", (Wr, Hr), (24, 26, 30))
    dr = ImageDraw.Draw(rimg)
    dr.rounded_rectangle([8, 8, Wr - 8, Hr - 8], radius=10, fill=(28, 30, 35), outline=(64, 68, 76), width=3)
    # Щель загрузки CD вверху (CDR 500) + подпись
    dr.rounded_rectangle([220, 26, 860, 56], radius=6, fill=(10, 11, 14), outline=(72, 76, 84), width=2)
    dr.text((640, 66), "VDO  CDR 500  /  CAR 400", fill=(210, 215, 222), font=_font(22, bold=True))
    # Левая крутилка громкости Opel
    dr.ellipse([38, 76, 168, 206], fill=(36, 39, 46), outline=(128, 134, 144), width=4)
    dr.ellipse([58, 96, 148, 186], fill=(22, 24, 28), outline=(85, 90, 98), width=2)
    dr.text((76, 128), "VOL", fill=(255, 170, 34), font=_font(24, bold=True))
    # Верхний ряд функциональных кнопок (UM, AS, <, >, TP, RDS — как на фото 04!)
    for i, lbl in enumerate(["UM", "AS", "<<", ">>", "TP", "RDS"]):
        bx = 210 + i * 124
        dr.rounded_rectangle([bx, 112, bx + 112, 174], radius=6, fill=(38, 41, 48), outline=(78, 82, 92), width=2)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (112 - (bb[2] - bb[0])) / 2, 128), lbl, fill=(255, 172, 36), font=f)
    # Нижний ряд 6 кнопок станций (1..6) с янтарной подсветкой Opel!
    for i in range(6):
        bx = 210 + i * 124
        dr.rounded_rectangle([bx, 204, bx + 112, 276], radius=6, fill=(36, 39, 46), outline=(76, 80, 90), width=2)
        dr.text((bx + 44, 222), str(i + 1), fill=(255, 170, 34), font=_font(32, bold=True))
    # Кнопка Eject справа вверху
    dr.rounded_rectangle([900, 26, 986, 86], radius=6, fill=(40, 44, 52), outline=(82, 86, 94), width=2)
    dr.text((926, 42), "▲", fill=(255, 170, 34), font=_font(28, bold=True))
    rimg.save(os.path.join(TEX_DIR, "opel_car400_radio.png"))

    # 3. Лицевая подложка под 3 круглые крутилки климата Opel (фото 04!)
    Wh, Hh = 1024, 340
    himg = Image.new("RGB", (Wh, Hh), (146, 150, 156))
    dh = ImageDraw.Draw(himg)
    dh.rounded_rectangle([8, 8, Wh - 8, Hh - 8], radius=14, fill=(138, 142, 148), outline=(76, 80, 88), width=4)
    # 3 круговых шкалы вокруг крутилок (X=185, 512, 839, Y=160)
    # Левая — температура (синяя холодная дуга слева, красная горячая справа!)
    cx1, cy1, r1 = 185, 165, 126
    dh.arc([cx1 - r1, cy1 - r1, cx1 + r1, cy1 + r1], start=135, end=270, fill=(24, 118, 240), width=18)
    dh.arc([cx1 - r1, cy1 - r1, cx1 + r1, cy1 + r1], start=270, end=45, fill=(228, 36, 28), width=18)
    dh.ellipse([cx1 - 92, cy1 - 92, cx1 + 92, cy1 + 92], fill=(24, 26, 30))
    # Центральная — вентилятор (0, 1, 2, 3, 4)
    cx2, cy2, r2 = 512, 165, 126
    dh.ellipse([cx2 - 92, cy2 - 92, cx2 + 92, cy2 + 92], fill=(24, 26, 30))
    for k, lbl in enumerate(["0", "1", "2", "3", "4"]):
        ang = math.radians(200 + k * 35)
        tx, ty = cx2 + (r2 - 6) * math.cos(ang), cy2 + (r2 - 6) * math.sin(ang)
        f = _font(38, bold=True)
        bb = dh.textbbox((0, 0), lbl, font=f)
        dh.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(28, 30, 34), font=f)
    # Правая — направление обдува (лицо, ноги, стекло)
    cx3, cy3, r3 = 839, 165, 126
    dh.ellipse([cx3 - 92, cy3 - 92, cx3 + 92, cy3 + 92], fill=(24, 26, 30))
    for k, lbl in enumerate(["○", "→", "↓", "↕", "♨"]):
        ang = math.radians(180 + k * 45)
        tx, ty = cx3 + (r3 - 4) * math.cos(ang), cy3 + (r3 - 4) * math.sin(ang)
        f = _font(32, bold=True)
        bb = dh.textbbox((0, 0), lbl, font=f)
        dh.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=(28, 30, 34), font=f)
    himg.save(os.path.join(TEX_DIR, "opel_hvac_panel.png"))


def gen_fabric_and_leather():
    """Фактурная антрацитово-графитовая ткань сидений Opel Astra G (1998) + шагрень кожи."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(1998)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.80) * np.cos((xx - yy) * 0.80)
    dots = (np.sin(xx * 0.28) * np.sin(yy * 0.28) > 0.65).astype(np.float32) * 18.0
    noise = rng.normal(0, 4.5, (W, W))
    lum = np.clip(72.0 + 20.0 * weave + dots + noise, 0, 255)
    fab = np.stack([lum * 0.96, lum * 0.99, lum * 1.04], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "opel_fabric_tex.png"))

    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "opel_leather_bump.png")
    )


def gen_license_plate():
    """Немецкий евро-номер Грос-Герау / Рюссельсхайм (GG • AG 198, TÜV 00, герб Гессена) + рамка DriveSim.org."""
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
    draw_embossed_text(745, y_txt, "AG 198")

    # 12-секторная наклейка TÜV 00 (выпуск 1998 -> техосмотр 2000!)
    tx, ty, tr = 626, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(235, 138, 42), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(242, 152, 54), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "00", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Герб федеральной земли Гессен (Грос-Герау / Рюссельсхайм — родина Opel!)
    gx, gy, gr = 626, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(22, 68, 158), outline=(25, 25, 28))
    # Полосатый красно-белый лев Гессена (упрощённая геральдика)
    for dy_l, col_l in [(-12, (215, 34, 28)), (-5, (245, 245, 248)), (2, (215, 34, 28)), (9, (245, 245, 248))]:
        dr.rectangle([gx - 10, gy + dy_l, gx + 10, gy + dy_l + 6], fill=col_l)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "opel_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "opel_license_plate_de_bump.png"))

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
    """Прозрачная деколь 'DriveSim.org', крышный короб 'Driving School' и призматика задних фонарей."""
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
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 42.0) * np.sin(py / Wp * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_ecotec_cover_and_rotor():
    """
    Характерная чёрно-серебристая крышка двигателя Opel ECOTEC · DTI 16V (X20DTL, в духе фото 02!)
    с логотипом Opel Blitz и надписью 'OPEL ECOTEC · DTI 16V' + текстура тормозного диска.
    """
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (28, 30, 34))
    rng = np.random.default_rng(20)
    noise = rng.integers(-5, 6, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    # Характерная серебристая верхняя алюминиевая/окрашенная вставка Opel ECOTEC (как на фото 02!)
    dr.rounded_rectangle([240, 110, 930, 480], radius=34, fill=(184, 188, 194), outline=(92, 96, 104), width=8)
    # 4 ребра вверху крышки (над впускными каналами)
    for ir in range(4):
        rx = 290 + ir * 145
        dr.rounded_rectangle([rx, 140, rx + 95, 290], radius=12, fill=(156, 160, 168), outline=(105, 110, 118), width=4)
    dr.text((290, 345), "OPEL", fill=(32, 35, 42), font=_font(92, style="black"))
    dr.text((610, 345), "16V", fill=(205, 32, 26), font=_font(92, style="black"))

    # Нижняя чёрная зона с крупной серебристой молнией Opel Blitz + ECOTEC + DTI 16V!
    cx, cy, r = 185, 690, 96
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(228, 232, 238), width=16)
    # Фирменная Z-молния Opel Blitz, выходящая за пределы кольца!
    blitz = [
        (cx - 122, cy + 16), (cx + 10, cy + 16), (cx - 18, cy + 44),
        (cx + 122, cy - 16), (cx - 10, cy - 16), (cx + 18, cy - 44),
    ]
    dr.polygon(blitz, fill=(228, 232, 238))

    dr.text((345, 595), "ECOTEC", fill=(230, 234, 240), font=_font(128, style="black"))
    dr.text((350, 755), "2.0  DTI  16V", fill=(215, 220, 228), font=_font(74, bold=True))
    # Акцентная тонкая серебристая полоса
    dr.rectangle([80, 885, W - 80, 902], fill=(165, 170, 178))

    img.save(os.path.join(TEX_DIR, "opel_ecotec_dti_cover.png"))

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
    gen_opel_gauge_cluster()
    gen_opel_tid_radio_hvac()
    gen_fabric_and_leather()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_ecotec_cover_and_rotor()
    print(f"[textures] Generated all Opel Astra G Caravan 1998 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
