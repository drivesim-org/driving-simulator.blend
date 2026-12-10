# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для VW Golf IV (1J5) Variant 1999 1.9 TDI (AHF 110 л.с., DriveSim.org / Driving School).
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


def gen_golf4_gauge_cluster():
    """Культовая приборная панель VW Golf IV (1999) 1.9 TDI: синяя подсветка шкал + красные стрелки!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (12, 13, 16))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=46, fill=(16, 18, 22), outline=(42, 46, 54), width=4)

    # Синее фирменное свечение цифр Golf IV (1999)
    col_blue_glow = (78, 148, 255)
    col_blue_dim  = (45, 96, 210)
    col_red       = (235, 34, 28)

    # Левый большой циферблат — ТАХОМЕТР (0..50 x100)
    cx_t, cy_t, r_t = 465, 415, 290
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 12, 18), outline=(72, 76, 86), width=8)
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 45 else col_blue_glow
        r_out = r_t - 22
        r_in = r_out - (28 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else (3 if is_mid else 2))
        if is_maj and i > 0:
            rt = r_t - 86
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(42, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t - 180, cy_t + 85), "1/min\nx 100", fill=col_blue_dim, font=_font(22, bold=True))
    # Синий ЖК-экран часов + MFA
    dr.rounded_rectangle([cx_t - 96, cy_t + 146, cx_t + 96, cy_t + 216], radius=6, fill=(20, 48, 155), outline=(55, 95, 210), width=2)
    dr.text((cx_t - 68, cy_t + 157), "14:53", fill=(180, 220, 255), font=_font(44, bold=True))

    # Правый большой циферблат — СПИДОМЕТР (0..220 км/ч Golf IV 1.9 TDI 1999)
    cx_s, cy_s, r_s = 1583, 415, 290
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 12, 18), outline=(72, 76, 86), width=8)
    for v in range(0, 225, 5):
        frac = v / 220.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 22
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_blue_glow, width=4 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(34, bold=True)
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_blue_glow, font=f)
    dr.text((cx_s - 180, cy_s + 95), "km/h", fill=col_blue_dim, font=_font(24, bold=True))
    dr.rounded_rectangle([cx_s - 104, cy_s + 146, cx_s + 104, cy_s + 216], radius=6, fill=(20, 48, 155), outline=(55, 95, 210), width=2)
    dr.text((cx_s + 22, cy_s + 150), "241.5", fill=(180, 220, 255), font=_font(24, bold=True))
    dr.text((cx_s - 76, cy_s + 178), "118420", fill=(200, 232, 255), font=_font(30, bold=True))

    # Верхние малые циферблаты (Температура и Топливо — синяя подсветка Golf IV!)
    for (cx, cy, r, labels, title) in [
        (915, 185, 102, [(0.0, "50"), (0.5, "90"), (1.0, "130")], "°C"),
        (1133, 185, 102, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 18), outline=(72, 76, 86), width=5)
        for k in range(9):
            ang = math.radians(200 + (k / 8.0) * 140)
            col = col_red if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else col_blue_glow
            dr.line([cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_blue_glow, font=f)
        dr.text((cx - 26, cy + 44), title, fill=col_blue_dim, font=_font(16, bold=True))

    # Центральная зона контрольных ламп + небольшой красный MFA-индикатор
    fx1, fy1, fx2, fy2 = 905, 345, 1143, 625
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(14, 15, 18), outline=(42, 46, 54), width=3)
    dr.rounded_rectangle([fx1 + 16, fy1 + 120, fx2 - 16, fy2 - 22], radius=8, fill=(28, 8, 8), outline=(65, 22, 20), width=2)
    dr.text((fx1 + 32, fy1 + 140), "1.9 TDI", fill=(255, 60, 40), font=_font(30, bold=True))
    dr.text((fx1 + 26, fy1 + 188), "4.9 l/100", fill=(255, 65, 45), font=_font(28, bold=True))
    dr.text((fx1 + 44, fy1 + 228), "+16.5°C", fill=(255, 65, 45), font=_font(26, bold=True))
    # Контрольные зелёные/синие/янтарные значки вверху (поворотники, дальний, свечи)
    dr.polygon([(fx1 + 42, fy1 + 52), (fx1 + 66, fy1 + 36), (fx1 + 66, fy1 + 68)], fill=(40, 210, 65))
    dr.polygon([(fx2 - 42, fy1 + 52), (fx2 - 66, fy1 + 36), (fx2 - 66, fy1 + 68)], fill=(40, 210, 65))
    dr.ellipse([1008, fy1 + 38, 1040, fy1 + 70], fill=(35, 105, 245))

    # Огненно-красные стрелки Golf IV
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 225, 135 + (8.8 / 50.0) * 270),
        (cx_s, cy_s, 225, 135.0),
        (915, 185, 72, 200 + 0.50 * 140),
        (1133, 185, 72, 200 + 0.75 * 140),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 30 * math.cos(ang), cy - 30 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=(248, 28, 20), width=10 if length > 100 else 6)
        rc = 28 if length > 100 else 15
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(88, 92, 102), width=3)

    img.save(os.path.join(TEX_DIR, "golf4_gauge_cluster.png"))


def gen_golf4_gamma_and_cd():
    """Штатная аудиосистема VW Golf IV 1999: верхний 1-DIN VW CD-Player + нижний 1-DIN VW Gamma V."""
    W, H = 1024, 576
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)

    # Верхняя секция — VW Single CD Player (Y: 8..278)
    dr.rounded_rectangle([8, 8, W - 8, 276], radius=12, fill=(28, 30, 35), outline=(58, 62, 70), width=3)
    dr.rounded_rectangle([180, 62, 844, 92], radius=8, fill=(10, 11, 14), outline=(65, 68, 76), width=2)
    dr.text((400, 118), "VOLKSWAGEN CD", fill=(195, 202, 214), font=_font(26, bold=True))
    for i, lbl in enumerate(["EJECT", "RDM", "SCAN", "TRACK-", "TRACK+"]):
        bx = 120 + i * 158
        dr.rounded_rectangle([bx, 182, bx + 140, 244], radius=6, fill=(38, 41, 48), outline=(72, 76, 84), width=2)
        f = _font(22, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((bx + (140 - (bb[2] - bb[0])) / 2, 200), lbl, fill=(235, 55, 45), font=f)

    # Нижняя секция — VW Gamma V (Y: 292..568) с синим дисплеем и красными кнопками!
    dr.rounded_rectangle([8, 292, W - 8, H - 8], radius=12, fill=(26, 28, 33), outline=(58, 62, 70), width=3)
    # Левая крутилка громкости
    dr.ellipse([38, 344, 152, 458], fill=(36, 39, 46), outline=(120, 126, 136), width=4)
    dr.ellipse([54, 360, 136, 442], fill=(24, 26, 30), outline=(78, 82, 90), width=2)
    # Правая крутилка настройки
    dr.ellipse([872, 344, 986, 458], fill=(36, 39, 46), outline=(120, 126, 136), width=4)
    dr.ellipse([888, 360, 970, 442], fill=(24, 26, 30), outline=(78, 82, 90), width=2)
    # Синий ЖК-дисплей VW Gamma
    dr.rounded_rectangle([205, 326, 819, 442], radius=8, fill=(20, 52, 162), outline=(48, 88, 205), width=3)
    dr.text((232, 346), "GAMMA  FM1  102.4", fill=(175, 222, 255), font=_font(44, bold=True))
    dr.text((232, 400), "TP   RDS   WOLFSBURG", fill=(135, 192, 252), font=_font(24, bold=True))
    # 6 красных кнопок станций
    for i in range(6):
        bx = 205 + i * 104
        dr.rounded_rectangle([bx, 472, bx + 92, 536], radius=6, fill=(38, 41, 48), outline=(72, 76, 84), width=2)
        dr.text((bx + 36, 490), str(i + 1), fill=(235, 55, 45), font=_font(26, bold=True))

    img.save(os.path.join(TEX_DIR, "golf4_gamma_radio.png"))


def gen_golf4_climatronic():
    """Блок VW Climatronic Golf IV 1999 с синей подсветкой и красными кнопками."""
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=16, fill=(26, 28, 33), outline=(55, 58, 65), width=3)
    dr.rounded_rectangle([185, 28, 839, 148], radius=8, fill=(20, 54, 162), outline=(45, 85, 195), width=3)
    dr.text((215, 46), "21.0°C", fill=(170, 220, 255), font=_font(64, bold=True))
    dr.text((510, 44), "AUTO", fill=(175, 222, 255), font=_font(36, bold=True))
    dr.text((510, 92), "OUT 16.5°C", fill=(135, 190, 250), font=_font(28, bold=True))
    for b in range(5):
        dr.rectangle([715 + b * 20, 120 - b * 12, 728 + b * 20, 134], fill=(165, 215, 255))
    dr.text((240, 172), "VW  CLIMAtronic", fill=(215, 220, 228), font=_font(28, bold=True))
    for bx, lbl in [(26, "MAX"), (859, "AUTO")]:
        dr.rounded_rectangle([bx, 28, bx + 139, 118], radius=8, fill=(35, 38, 44), outline=(72, 76, 84), width=2)
        dr.text((bx + 32, 56), lbl, fill=(235, 65, 48), font=_font(28, bold=True))
    btn_labels = [
        ("RECIRC", (230, 60, 45)), ("FAN -", (235, 70, 50)), ("FAN +", (235, 70, 50)),
        ("UP", (235, 70, 50)), ("FOOT", (235, 70, 50)),
        ("COLD", (45, 135, 245)), ("HOT", (240, 45, 35)), ("ECON", (235, 70, 50)),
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
    img.save(os.path.join(TEX_DIR, "golf4_climatronic.png"))


def gen_net_optik_and_fabric():
    """Фирменная отделка Golf IV: тёмная алюминиевая сетка Net Optik + фактурная ткань сидений."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    # Net Optik (тонкая перекрёстная техно-сетка Golf IV Highline/GTI)
    grid = (np.sin(xx * 0.55) * np.sin(yy * 0.55)) * 0.5 + 0.5
    base = 52.0 + 36.0 * (grid ** 1.4)
    arr = np.stack([base * 0.96, base * 0.99, base * 1.04], axis=-1)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "golf4_net_optik.png"))

    # Фактурная ткань сидений Golf IV (антрацит + серый спортивный твид с микро-диагональю)
    rng = np.random.default_rng(1999)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.85) * np.cos((xx - yy) * 0.85)
    noise = rng.normal(0, 5.0, (W, W))
    lum = np.clip(76.0 + 22.0 * weave + noise, 0, 255)
    fab = np.stack([lum * 0.98, lum * 1.00, lum * 1.05], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "golf4_fabric_tex.png"))

    # Карта шагрени кожи руля / боковин
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "golf4_leather_bump.png")
    )


def gen_license_plate():
    """Фотореалистичный немецкий евро-номер Вольфсбурга (WOB • G4 199) + карта тиснения + планка DriveSim.org."""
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
    draw_embossed_text(786, y_txt, "G4 199")

    # 12-секторная наклейка TÜV 01 (выпуск 1999 -> техосмотр 2001!)
    tx, ty, tr = 696, 100, 36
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

    # Герб Нижней Саксонии (Вольфсбург)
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
    """Прозрачная деколь 'DriveSim.org', крышный короб 'Driving School' и оптика задних фонарей."""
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

    # 2. Крышная вывеска автошколы во всю ширину — просто 'Driving School'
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

    # 3. Оптическая призматическая карта рельефа задних фонарей Golf IV Variant
    Wp = 512
    py, px = np.mgrid[0:Wp, 0:Wp].astype(np.float32)
    ribs_h = 0.5 + 0.5 * np.sin(py / Wp * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(px / Wp * 2.0 * math.pi * 42.0) * np.sin(py / Wp * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_tdi_cover_and_rotor():
    """Крышка поперечного двигателя 1.9 TDI (AHF 110 л.с. — TD серебро + красная I!) + тормозной диск."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 32))
    rng = np.random.default_rng(19)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    # Крупный логотип VW слева на крышке поперечного 1.9 TDI
    cx, cy, r = 275, 512, 130
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(215, 220, 228), width=18)
    dr.line([(cx - 80, cy - 92), (cx - 18, cy + 88), (cx, cy + 32), (cx + 18, cy + 88), (cx + 80, cy - 92)], fill=(215, 220, 228), width=18)
    dr.line([(cx - 54, cy - 102), (cx, cy + 26), (cx + 54, cy - 102)], fill=(215, 220, 228), width=18)

    # Надпись 1.9 TDI (TD серебро, I красная — 110 л.с. AHF 1999 года!)
    f1 = _font(82, bold=True)
    f2 = _font(210, style="black")
    dr.text((535, 310), "1.9", fill=(210, 215, 224), font=f1)
    dr.text((465, 420), "TD", fill=(220, 225, 232), font=f2)
    dr.text((795, 420), "I", fill=(218, 26, 22), font=f2)
    img.save(os.path.join(TEX_DIR, "golf4_tdi_cover.png"))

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
    gen_golf4_gauge_cluster()
    gen_golf4_gamma_and_cd()
    gen_golf4_climatronic()
    gen_net_optik_and_fabric()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_tdi_cover_and_rotor()
    print(f"[textures] Generated all VW Golf IV Variant 1999 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
