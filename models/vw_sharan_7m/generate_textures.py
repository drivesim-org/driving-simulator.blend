# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для VW Sharan I (7M, 1995–1999 Original Shape) · 1.9 TDI (AFN, 110 л.с., DriveSim.org / Driving School).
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


def gen_sharan_gauge_cluster():
    """Аутентичная приборная панель VW Sharan I (7M, 1997) 1.9 TDI: зелёная подсветка VW 90-х + оранжевые стрелки!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (12, 14, 13))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=46, fill=(16, 19, 17), outline=(42, 48, 44), width=4)

    # Классическая изумрудно-зелёная подсветка VW 1995–1999 (Sharan 7M pre-facelift!)
    col_green_glow = (78, 232, 118)
    col_green_dim  = (42, 158, 74)
    col_red        = (238, 44, 30)

    # Левый большой циферблат — ТАХОМЕТР (0..50 x100)
    cx_t, cy_t, r_t = 465, 415, 290
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 14, 12), outline=(66, 74, 68), width=8)
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 45 else col_green_glow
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
    dr.text((cx_t - 180, cy_t + 85), "1/min\nx 100", fill=col_green_dim, font=_font(22, bold=True))
    # Зелёный ЖК-экран часов
    dr.rounded_rectangle([cx_t - 96, cy_t + 146, cx_t + 96, cy_t + 216], radius=6, fill=(18, 56, 26), outline=(52, 148, 72), width=2)
    dr.text((cx_t - 68, cy_t + 157), "11:45", fill=(162, 248, 178), font=_font(44, bold=True))

    # Правый большой циферблат — СПИДОМЕТР (0..220 км/ч VW Sharan 7M 1.9 TDI)
    cx_s, cy_s, r_s = 1583, 415, 290
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 14, 12), outline=(66, 74, 68), width=8)
    for v in range(0, 225, 5):
        frac = v / 220.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 22
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_green_glow, width=4 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(34, bold=True)
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_green_glow, font=f)
    dr.text((cx_s - 180, cy_s + 95), "km/h", fill=col_green_dim, font=_font(24, bold=True))
    dr.rounded_rectangle([cx_s - 104, cy_s + 146, cx_s + 104, cy_s + 216], radius=6, fill=(18, 56, 26), outline=(52, 148, 72), width=2)
    dr.text((cx_s + 22, cy_s + 150), "318.4", fill=(162, 248, 178), font=_font(24, bold=True))
    dr.text((cx_s - 76, cy_s + 178), "142890", fill=(185, 255, 198), font=_font(30, bold=True))

    # Верхние малые циферблаты (Температура и Топливо — зелёная подсветка 1997!)
    for (cx, cy, r, labels, title) in [
        (915, 185, 102, [(0.0, "50"), (0.5, "90"), (1.0, "130")], "°C"),
        (1133, 185, 102, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 14, 12), outline=(66, 74, 68), width=5)
        for k in range(9):
            ang = math.radians(200 + (k / 8.0) * 140)
            col = col_red if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else col_green_glow
            dr.line([cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_green_glow, font=f)
        dr.text((cx - 28, cy + 44), title, fill=col_green_dim, font=_font(16, bold=True))

    # Центральный блок контрольных ламп + зелёный ЖК-дисплей MFA 'VW SHARAN 7M / 1.9 TDI'
    fx1, fy1, fx2, fy2 = 885, 340, 1163, 625
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(14, 16, 15), outline=(42, 48, 44), width=3)
    dr.rounded_rectangle([fx1 + 14, fy1 + 108, fx2 - 14, fy2 - 18], radius=8, fill=(16, 48, 22), outline=(46, 138, 62), width=2)
    dr.text((fx1 + 22, fy1 + 122), "VW SHARAN 7M", fill=(168, 250, 182), font=_font(26, bold=True))
    dr.text((fx1 + 44, fy1 + 166), "1.9 TDI AFN", fill=(138, 238, 158), font=_font(26, bold=True))
    dr.text((fx1 + 48, fy1 + 214), "5.8 l/100km", fill=(168, 250, 182), font=_font(24, bold=True))
    # Контрольные значки (поворотники зелёные, дальний синий, свечи накала янтарный)
    dr.polygon([(fx1 + 36, fy1 + 50), (fx1 + 60, fy1 + 34), (fx1 + 60, fy1 + 66)], fill=(45, 225, 75))
    dr.polygon([(fx2 - 36, fy1 + 50), (fx2 - 60, fy1 + 34), (fx2 - 60, fy1 + 66)], fill=(45, 225, 75))
    dr.ellipse([1008, fy1 + 36, 1040, fy1 + 68], fill=(35, 110, 245))

    # Ярко-оранжевые/красные стрелки Sharan I
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 225, 135 + (8.6 / 50.0) * 270),
        (cx_s, cy_s, 225, 135.0),
        (915, 185, 72, 200 + 0.50 * 140),
        (1133, 185, 72, 200 + 0.72 * 140),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 30 * math.cos(ang), cy - 30 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=(252, 62, 22), width=10 if length > 100 else 6)
        rc = 28 if length > 100 else 15
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 24), outline=(88, 92, 92), width=3)

    img.save(os.path.join(TEX_DIR, "sharan7m_gauge_cluster.png"))


def gen_sharan_radio_and_ac():
    """Штатная 1-DIN магнитола VW Beta/Gamma IV (зелёная подсветка!) + блок ручного кондиционера с 3 крутилками."""
    # 1. VW Beta/Gamma IV (зелёная подсветка 1995–1999!)
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (22, 24, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=(26, 28, 30), outline=(58, 62, 66), width=3)
    # Левая крутилка громкости + кассетный слот + зелёный дисплей
    dr.ellipse([36, 70, 154, 188], fill=(36, 38, 42), outline=(115, 120, 126), width=4)
    dr.ellipse([54, 88, 136, 170], fill=(22, 24, 26), outline=(74, 78, 82), width=2)
    # Кассетный отсек вверху
    dr.rounded_rectangle([205, 36, 760, 82], radius=8, fill=(12, 13, 15), outline=(66, 70, 74), width=2)
    dr.text((380, 44), "VW  BETA / GAMMA", fill=(175, 185, 178), font=_font(26, bold=True))
    # Зелёный ЖК-дисплей
    dr.rounded_rectangle([205, 102, 818, 206], radius=8, fill=(16, 56, 26), outline=(48, 146, 72), width=3)
    dr.text((232, 118), "GAMMA  FM1  102.4", fill=(165, 250, 180), font=_font(44, bold=True))
    dr.text((232, 168), "TP   RDS   SHARAN 7M", fill=(115, 224, 142), font=_font(24, bold=True))
    # Правая клавиша поиска
    dr.rounded_rectangle([848, 96, 984, 212], radius=8, fill=(36, 38, 42), outline=(74, 78, 82), width=2)
    dr.text((870, 136), "<<  >>", fill=(88, 232, 120), font=_font(30, bold=True))
    # 6 зелёных кнопок станций
    for i in range(6):
        bx = 205 + i * 104
        dr.rounded_rectangle([bx, 238, bx + 92, 302], radius=6, fill=(36, 38, 42), outline=(70, 74, 78), width=2)
        dr.text((bx + 36, 254), str(i + 1), fill=(86, 232, 120), font=_font(26, bold=True))
    img.save(os.path.join(TEX_DIR, "sharan7m_beta_gamma_radio.png"))

    # 2. Классический блок ручного кондиционера VW Sharan I (7M): 3 поворотных регулятора + кнопки A/C и Recirc!
    Wa, Ha = 1024, 340
    aimg = Image.new("RGB", (Wa, Ha), (22, 24, 26))
    da = ImageDraw.Draw(aimg)
    da.rounded_rectangle([8, 8, Wa - 8, Ha - 8], radius=14, fill=(26, 28, 30), outline=(56, 60, 64), width=3)
    dials = [
        (210, 165, "TEMP"),
        (512, 165, "FAN"),
        (814, 165, "MODE"),
    ]
    for cx, cy, kind in dials:
        # Кольцо шкалы вокруг крутилки
        r_ring = 104
        if kind == "TEMP":
            for k in range(28):
                a0 = math.radians(145 + k * 8.5)
                a1 = math.radians(145 + (k + 1) * 8.5)
                frac = k / 27.0
                c_arc = (int(40 + 205 * frac), int(125 * (1.0 - abs(frac - 0.5) * 1.4)), int(240 * (1.0 - frac)))
                da.line([cx + r_ring * math.cos(a0), cy + r_ring * math.sin(a0),
                         cx + r_ring * math.cos(a1), cy + r_ring * math.sin(a1)], fill=c_arc, width=12)
        elif kind == "FAN":
            for idx_f, lbl in enumerate(["0", "1", "2", "3", "4"]):
                ang = math.radians(160 + idx_f * 55)
                tx, ty = cx + (r_ring + 8) * math.cos(ang), cy + (r_ring + 8) * math.sin(ang)
                da.text((tx - 10, ty - 14), lbl, fill=(92, 232, 126), font=_font(28, bold=True))
        else:
            for idx_m, lbl in enumerate(["FACE", "MIX", "FOOT", "DEF"]):
                ang = math.radians(155 + idx_m * 75)
                tx, ty = cx + (r_ring + 14) * math.cos(ang), cy + (r_ring + 14) * math.sin(ang)
                da.text((tx - 24, ty - 10), lbl, fill=(92, 232, 126), font=_font(18, bold=True))
        # Сам корпус крутилки с центральной перемычкой
        da.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(36, 38, 42), outline=(92, 96, 102), width=4)
        da.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=(24, 26, 28), outline=(66, 70, 74), width=2)
        da.rounded_rectangle([cx - 12, cy - 64, cx + 12, cy + 64], radius=6, fill=(44, 46, 50), outline=(95, 98, 104), width=2)
        da.rectangle([cx - 5, cy - 60, cx + 5, cy - 28], fill=(95, 240, 128))
    # Две кнопки A/C и RECIRC в нижней части панели
    for bx, lbl, col_t in [(340, "A/C", (78, 236, 118)), (564, "RECIRC", (245, 190, 48))]:
        da.rounded_rectangle([bx, 272, bx + 120, 322], radius=6, fill=(34, 38, 42), outline=(74, 78, 82), width=2)
        f = _font(22, bold=True)
        bb = da.textbbox((0, 0), lbl, font=f)
        da.text((bx + (120 - (bb[2] - bb[0])) / 2, 284), lbl, fill=col_t, font=f)
    aimg.save(os.path.join(TEX_DIR, "sharan7m_manual_ac.png"))


def gen_fabric_and_optics_bumps():
    """Фактурная ткань 7-местного салона Sharan 7M + шагрень кожи + рифлёное стекло фар H1/H7."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)

    # Фактурная ткань сидений Sharan I 1997 (графитово-серая ткань с классическим мелким узором MPV 90-х)
    rng = np.random.default_rng(1997)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.72) * np.cos((xx - yy) * 0.72)
    speck = 0.5 + 0.5 * np.sin(xx * 0.18 + np.sin(yy * 0.14))
    noise = rng.normal(0, 5.5, (W, W))
    lum = np.clip(74.0 + 22.0 * weave + 12.0 * speck + noise, 0, 255)
    fab = np.stack([lum * 0.96, lum * 1.00, lum * 1.06], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "sharan7m_fabric_tex.png"))

    # Карта шагрени кожи руля / боковин
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "sharan7m_leather_bump.png")
    )

    # Вертикальное рифление классических стеклянных фар VW Sharan I (1995–1999 Original Shape, фото 01!)
    flutes_v = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 44.0)
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 10.0)
    hl_map = np.clip((0.78 * flutes_v + 0.22 * ribs_h) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hl_map, "L").save(os.path.join(TEX_DIR, "headlight_fluted_bump.png"))

    # Оптическая призматическая карта рельефа задней световой бленды и фонарей Sharan I (фото 09!)
    py, px = np.mgrid[0:W, 0:W].astype(np.float32)
    ribs_tl = 0.5 + 0.5 * np.sin(py / W * 2.0 * math.pi * 38.0)
    prisms = 0.5 + 0.5 * np.sin(px / W * 2.0 * math.pi * 44.0) * np.sin(py / W * 2.0 * math.pi * 44.0)
    hmap = np.clip((0.58 * ribs_tl + 0.42 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_license_plate():
    """Фотореалистичный немецкий евро-номер Вольфсбурга (WOB • SH 197, TÜV 99) + планка DriveSim.org."""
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
    draw_embossed_text(786, y_txt, "SH 197")

    # 12-секторная наклейка TÜV 99 (VW Sharan 1997 -> техосмотр 99!)
    tx, ty, tr = 696, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 126, 42), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(245, 142, 56), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "99", fill=(18, 18, 20), font=_font(21, bold=True))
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

    img.save(os.path.join(TEX_DIR, "sharan7m_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "sharan7m_license_plate_de_bump.png"))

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
    """Прозрачная виниловая деколь 'DriveSim.org' и крышная вывеска 'Driving School'."""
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


def gen_tdi_cover_and_rotor():
    """Крышка поперечного двигателя 1.9 TDI (AFN, 110 л.с. — TD серебро + красная I!) + тормозной диск."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 32))
    rng = np.random.default_rng(1997)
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
    dr.text((465, 420), "TD", fill=(220, 225, 232), font=f2)
    dr.text((795, 420), "I", fill=(218, 26, 22), font=f2)
    img.save(os.path.join(TEX_DIR, "sharan7m_tdi_cover.png"))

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
    gen_sharan_gauge_cluster()
    gen_sharan_radio_and_ac()
    gen_fabric_and_optics_bumps()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_tdi_cover_and_rotor()
    print(f"[textures] Generated all VW Sharan I (7M, 1997) textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
