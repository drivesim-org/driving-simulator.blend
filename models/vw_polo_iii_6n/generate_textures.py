# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур (PIL + NumPy) для VW Polo III (6N, 1998) 1.9 SDI (AGD 64 л.с.):
- Классическая приборка Polo 6N (1998) с фирменной ЗЕЛЁНОЙ подсветкой шкал (0..200 км/ч, дизель 5000 об/мин);
- Штатная магнитола VW Beta IV (зелёный ЖК-дисплей) + панель 3 поворотных ручек печки Polo 6N;
- Немецкий евро-номер Вольфсбурга WOB P6 198 (TÜV 00) + рамка DriveSim.org;
- Крышка двигателя 1.9 SDI, виниловые деколи DriveSim.org, вывеска Driving School и рифлёное стекло фар 6N!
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


def gen_polo6n_gauge_cluster():
    """Классическая приборная панель VW Polo III (6N, 1998) 1.9 SDI: ЗЕЛЁНАЯ подсветка VW 90-х + оранжевые стрелки!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=42, fill=(18, 20, 23), outline=(44, 48, 54), width=4)

    col_green = (74, 224, 108)
    col_gdim  = (42, 148, 72)
    col_red   = (232, 42, 32)
    col_needle = (248, 88, 28)

    # Левый большой циферблат — ТАХОМЕТР дизеля 1.9 SDI (0..50 x100)
    cx_t, cy_t, r_t = 475, 415, 285
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(12, 14, 16), outline=(68, 74, 80), width=7)
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 45 else col_green
        r_out = r_t - 20
        r_in = r_out - (28 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj and i > 0:
            rt = r_t - 84
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(42, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 175, cy_t + 82), "1/min\nx 100", fill=col_gdim, font=_font(22, bold=True))
    # Зелёный ЖК-экран часов
    dr.rounded_rectangle([cx_t - 94, cy_t + 144, cx_t + 94, cy_t + 212], radius=6, fill=(18, 62, 34), outline=(45, 130, 70), width=2)
    dr.text((cx_t - 66, cy_t + 155), "13:20", fill=(155, 250, 175), font=_font(44, bold=True))

    # Правый большой циферблат — СПИДОМЕТР Polo 6N (0..200 км/ч)
    cx_s, cy_s, r_s = 1573, 415, 285
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(12, 14, 16), outline=(68, 74, 80), width=7)
    for v in range(0, 205, 5):
        frac = v / 200.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 20
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_green, width=4 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(36, bold=True)
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_green, font=f)
    dr.text((cx_s - 175, cy_s + 92), "km/h", fill=col_gdim, font=_font(24, bold=True))
    dr.rounded_rectangle([cx_s - 102, cy_s + 144, cx_s + 102, cy_s + 212], radius=6, fill=(18, 62, 34), outline=(45, 130, 70), width=2)
    dr.text((cx_s + 18, cy_s + 148), "184.2", fill=(155, 250, 175), font=_font(24, bold=True))
    dr.text((cx_s - 76, cy_s + 176), "142680", fill=(175, 255, 195), font=_font(30, bold=True))

    # Центральные малые шкалы Температуры и Топлива (классика Polo 6N!)
    for (cx, cy, r, labels, title) in [
        (920, 210, 98, [(0.0, "70"), (0.5, "90"), (1.0, "110")], "°C"),
        (1128, 210, 98, [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(12, 14, 16), outline=(68, 74, 80), width=5)
        for k in range(9):
            ang = math.radians(200 + (k / 8.0) * 140)
            col = col_red if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else col_green
            dr.line([cx + (r - 20) * math.cos(ang), cy + (r - 20) * math.sin(ang),
                     cx + (r - 9) * math.cos(ang), cy + (r - 9) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 42) * math.cos(ang), cy + (r - 42) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_green, font=f)
        dr.text((cx - 26, cy + 40), title, fill=col_gdim, font=_font(16, bold=True))

    # Центральный блок контрольных ламп Polo 6N (поворотники, АКБ, масло, свечи накала)
    fx1, fy1, fx2, fy2 = 900, 390, 1148, 610
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(14, 16, 18), outline=(44, 48, 54), width=3)
    dr.polygon([(fx1 + 42, fy1 + 52), (fx1 + 66, fy1 + 36), (fx1 + 66, fy1 + 68)], fill=(45, 225, 70))
    dr.polygon([(fx2 - 42, fy1 + 52), (fx2 - 66, fy1 + 36), (fx2 - 66, fy1 + 68)], fill=(45, 225, 70))
    dr.ellipse([1008, fy1 + 38, 1040, fy1 + 70], fill=(35, 110, 245))
    dr.text((fx1 + 46, fy1 + 128), "POLO 6N", fill=col_green, font=_font(30, bold=True))
    dr.text((fx1 + 56, fy1 + 168), "1.9 SDI", fill=(180, 245, 190), font=_font(28, bold=True))

    # Стрелки Polo 6N
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 220, 135 + (8.5 / 50.0) * 270),
        (cx_s, cy_s, 220, 135.0),
        (920, 210, 68, 200 + 0.50 * 140),
        (1128, 210, 68, 200 + 0.72 * 140),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 28 * math.cos(ang), cy - 28 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=col_needle, width=10 if length > 100 else 6)
        rc = 26 if length > 100 else 14
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(88, 92, 102), width=3)

    img.save(os.path.join(TEX_DIR, "golf4_gauge_cluster.png"))


def gen_polo6n_beta_and_heater():
    """Штатная 1-DIN магнитола VW Beta IV (зелёная подсветка 6N!) + ниша для мелочей + 3 поворотные ручки печки!"""
    # 1. Магнитола VW Beta IV + верхний карман 1-DIN
    W, H = 1024, 576
    img = Image.new("RGB", (W, H), (22, 24, 27))
    dr = ImageDraw.Draw(img)
    # Верхний карман / блок кнопок обогрева и аварийки
    dr.rounded_rectangle([8, 8, W - 8, 265], radius=12, fill=(26, 28, 32), outline=(56, 60, 66), width=3)
    dr.rounded_rectangle([60, 48, W - 60, 220], radius=10, fill=(14, 15, 18), outline=(48, 52, 58), width=3)
    dr.text((355, 114), "VOLKSWAGEN POLO", fill=(165, 172, 182), font=_font(30, bold=True))

    # Нижний 1-DIN: VW Beta IV (зелёный экран + кассетная дека!)
    dr.rounded_rectangle([8, 286, W - 8, H - 8], radius=12, fill=(26, 28, 32), outline=(56, 60, 66), width=3)
    dr.ellipse([38, 344, 148, 454], fill=(36, 39, 44), outline=(112, 118, 128), width=4)
    dr.rounded_rectangle([195, 318, 635, 376], radius=6, fill=(10, 12, 14), outline=(66, 70, 78), width=2)
    dr.text((310, 333), "BETA  CASSETTE", fill=(155, 162, 172), font=_font(24, bold=True))
    dr.rounded_rectangle([195, 396, 825, 474], radius=8, fill=(18, 66, 36), outline=(45, 138, 76), width=3)
    dr.text((225, 412), "BETA   FM1  98.8  TP", fill=(155, 250, 175), font=_font(42, bold=True))
    for i in range(6):
        bx = 195 + i * 106
        dr.rounded_rectangle([bx, 494, bx + 94, 548], radius=5, fill=(36, 39, 44), outline=(68, 72, 80), width=2)
        dr.text((bx + 36, 508), str(i + 1), fill=(90, 230, 125), font=_font(26, bold=True))
    img.save(os.path.join(TEX_DIR, "golf4_gamma_radio.png"))

    # 2. Классический блок 3 поворотных ручек отопителя VW Polo 6N (Температура / Вентилятор / Направление!)
    Wc, Hc = 1024, 384
    ic = Image.new("RGB", (Wc, Hc), (22, 24, 27))
    dc = ImageDraw.Draw(ic)
    dc.rounded_rectangle([8, 8, Wc - 8, Hc - 8], radius=16, fill=(26, 28, 32), outline=(56, 60, 68), width=3)
    for cx_k, lbl, is_temp in [(205, "TEMP", True), (512, "0 1 2 3 4", False), (819, "MODE", False)]:
        cy_k, rk = 196, 108
        # Цветная шкала вокруг ручки
        if is_temp:
            dc.arc([cx_k - rk - 28, cy_k - rk - 28, cx_k + rk + 28, cy_k + rk + 28], start=135, end=270, fill=(45, 130, 240), width=16)
            dc.arc([cx_k - rk - 28, cy_k - rk - 28, cx_k + rk + 28, cy_k + rk + 28], start=270, end=45, fill=(230, 48, 35), width=16)
        else:
            dc.arc([cx_k - rk - 26, cy_k - rk - 26, cx_k + rk + 26, cy_k + rk + 26], start=135, end=45, fill=(72, 215, 105), width=10)
        dc.ellipse([cx_k - rk, cy_k - rk, cx_k + rk, cy_k + rk], fill=(38, 41, 46), outline=(92, 98, 108), width=5)
        dc.rounded_rectangle([cx_k - 14, cy_k - rk + 14, cx_k + 14, cy_k + rk - 14], radius=10, fill=(28, 30, 34), outline=(115, 120, 130), width=3)
        dc.rectangle([cx_k - 6, cy_k - rk + 20, cx_k + 6, cy_k - rk + 54], fill=(95, 240, 125))
        f = _font(24, bold=True)
        bb = dc.textbbox((0, 0), lbl, font=f)
        dc.text((cx_k - (bb[2] - bb[0]) / 2, 336), lbl, fill=(185, 192, 202), font=f)
    ic.save(os.path.join(TEX_DIR, "golf4_climatronic.png"))


def gen_fabric_and_optics():
    """Текстура салона Polo 6N + вертикальное рифление классической стеклянной фары H4 6N + призма задних фонарей."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    grid = (np.sin(xx * 0.55) * np.sin(yy * 0.55)) * 0.5 + 0.5
    base = 46.0 + 26.0 * (grid ** 1.4)
    arr = np.stack([base * 0.98, base * 1.00, base * 1.02], axis=-1)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "golf4_net_optik.png"))

    rng = np.random.default_rng(1998)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.90) * np.cos((xx - yy) * 0.90)
    noise = rng.normal(0, 5.0, (W, W))
    lum = np.clip(74.0 + 22.0 * weave + noise, 0, 255)
    fab = np.stack([lum * 0.97, lum * 0.99, lum * 1.03], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "golf4_fabric_tex.png"))

    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "golf4_leather_bump.png")
    )

    # Вертикальные стеклянные рёбра-флюты фары Polo 6N (H4)
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 44.0)
    h_fl = np.clip(flutes * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(h_fl, "L").save(os.path.join(TEX_DIR, "fluted_headlight_bump.png"))

    # Оптическая призматическая карта рельефа задних фонарей
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 42.0) * np.sin(yy / W * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_license_plate():
    """Немецкий евро-номер Вольфсбурга WOB • P6 198 (TÜV 00) + планка DriveSim.org."""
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

    f_main = _font(202, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "WOB", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(192, y_txt, "WOB")
    draw_embossed_text(786, y_txt, "P6 198")

    # 12-секторная наклейка TÜV 00 (1998 -> 2000!)
    tx, ty, tr = 696, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(230, 145, 48), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(238, 162, 62), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "00", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    gx, gy, gr = 696, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(195, 28, 24), outline=(25, 25, 28))
    dr.polygon([(gx - 10, gy + 6), (gx - 3, gy - 10), (gx + 9, gy - 10), (gx + 12, gy - 2), (gx + 2, gy + 12)], fill=(246, 246, 248))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "golf4_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "golf4_license_plate_de_bump.png"))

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
    """Прозрачная деколь 'DriveSim.org' и крышная вывеска 'Driving School'."""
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


def gen_sdi_cover_and_rotor():
    """Крышка двигателя VW Polo 6N 1.9 SDI (AGD 64 л.с.) + тормозной диск."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 32))
    rng = np.random.default_rng(64)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    cx, cy, r = 275, 512, 130
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(215, 220, 228), width=18)
    dr.line([(cx - 80, cy - 92), (cx - 18, cy + 88), (cx, cy + 32), (cx + 18, cy + 88), (cx + 80, cy - 92)], fill=(215, 220, 228), width=18)
    dr.line([(cx - 54, cy - 102), (cx, cy + 26), (cx + 54, cy - 102)], fill=(215, 220, 228), width=18)

    f1 = _font(82, bold=True)
    f2 = _font(210, style="black")
    dr.text((535, 310), "1.9", fill=(210, 215, 224), font=f1)
    dr.text((465, 420), "SDI", fill=(220, 225, 232), font=f2)
    img.save(os.path.join(TEX_DIR, "golf4_tdi_cover.png"))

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
    gen_polo6n_gauge_cluster()
    gen_polo6n_beta_and_heater()
    gen_fabric_and_optics()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_sdi_cover_and_rotor()
    print(f"[textures] Generated all VW Polo III (6N, 1998) textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
