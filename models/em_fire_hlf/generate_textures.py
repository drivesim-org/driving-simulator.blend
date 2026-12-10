# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для немецкого пожарного автомобиля HLF 20/16 (FEUERWEHR 112).

Запускается системным python3 (где установлен Pillow / NumPy) перед сборкой в Blender.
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


def _draw_centered(dr, text, cx, cy, font, fill):
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((cx - tw / 2.0 - bb[0], cy - th / 2.0 - bb[1]), text, fill=fill, font=font)


def gen_feuerwehr_decals():
    """Генерирует фирменные деколи FEUERWEHR 112, HLF 20/16 и световой знак балки."""
    wht = (248, 249, 251, 255)
    red_ral = (184, 29, 24, 255)   # RAL 3000 #B81D18
    yel_hi = (248, 212, 24, 255)

    # 1. Передняя надпись на носу под лобовым стеклом: "FEUERWEHR  112" (белая на прозрачном)
    W, H = 2048, 360
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_fw = _font(174, style="black")
    f_112 = _font(196, style="black")
    # Левый блок FEUERWEHR + правый блок-плашка 112
    dr.rounded_rectangle([40, 296, W - 40, 322], radius=8, fill=wht)
    _draw_centered(dr, "FEUERWEHR", 740, 152, f_fw, wht)
    dr.rounded_rectangle([1465, 42, 1985, 266], radius=24, fill=wht)
    _draw_centered(dr, "112", 1725, 154, f_112, red_ral)
    img.save(os.path.join(TEX_DIR, "hlf_decal_front.png"))

    # 2. Деколь на передних дверях кабины (Door_FL / Door_FR): "FEUERWEHR" + крупный блок "112"
    Wd, Hd = 1600, 680
    imgd = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    drd = ImageDraw.Draw(imgd)
    f_dfw = _font(184, style="black")
    f_d112 = _font(276, style="black")
    f_dsub = _font(74, style="black")
    _draw_centered(drd, "FEUERWEHR", Wd / 2.0, 140, f_dfw, wht)
    drd.rounded_rectangle([80, 262, Wd - 80, 286], radius=8, fill=wht)
    # Белая плашка 112 по центру снизу + подпись NOTRUF
    drd.rounded_rectangle([140, 325, 860, 625], radius=28, fill=wht)
    _draw_centered(drd, "112", 500, 475, f_d112, red_ral)
    _draw_centered(drd, "NOTRUF", 1210, 415, f_dsub, wht)
    _draw_centered(drd, "HLF 20/16", 1210, 525, f_dsub, yel_hi)
    imgd.save(os.path.join(TEX_DIR, "hlf_decal_door_front.png"))

    # 3. Деколь на задних дверях расчёта (Door_RL / Door_RR): "HLF 20/16" + "NOTRUF 112"
    Wc, Hc = 1400, 620
    imgc = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    drc = ImageDraw.Draw(imgc)
    f_ch = _font(176, style="black")
    f_cn = _font(112, style="black")
    _draw_centered(drc, "HLF 20/16", Wc / 2.0, 170, f_ch, wht)
    drc.rounded_rectangle([110, 295, Wc - 110, 318], radius=8, fill=wht)
    drc.rounded_rectangle([190, 360, Wc - 190, 560], radius=24, fill=wht)
    _draw_centered(drc, "NOTRUF 112", Wc / 2.0, 460, f_cn, red_ral)
    imgc.save(os.path.join(TEX_DIR, "hlf_decal_door_crew.png"))

    # 4. Задняя верхняя надпись над насосным отсеком: "FEUERWEHR  112"
    Wr, Hr = 2048, 340
    imgr = Image.new("RGBA", (Wr, Hr), (0, 0, 0, 0))
    drr = ImageDraw.Draw(imgr)
    f_rfw = _font(172, style="black")
    f_r112 = _font(184, style="black")
    _draw_centered(drr, "FEUERWEHR", 720, 165, f_rfw, wht)
    drr.rounded_rectangle([1445, 50, 1985, 282], radius=24, fill=wht)
    _draw_centered(drr, "112", 1715, 166, f_r112, red_ral)
    imgr.save(os.path.join(TEX_DIR, "hlf_decal_rear_header.png"))

    # 5. Центральная световая табличка крышной балки: "FEUERWEHR" (насыщенный красный на белом!)
    Wl, Hl = 1600, 320
    imgl = Image.new("RGB", (Wl, Hl), (242, 245, 248))
    drl = ImageDraw.Draw(imgl)
    drl.rounded_rectangle([14, 14, Wl - 14, Hl - 14], radius=20, fill=(244, 246, 250), outline=(158, 16, 14), width=16)
    _draw_centered(drl, "FEUERWEHR", Wl / 2.0, Hl / 2.0, _font(224, style="black"), (158, 16, 14))
    imgl.save(os.path.join(TEX_DIR, "hlf_lightbar_sign.png"))


def gen_warning_chevrons():
    """Высококонтрастные красно-белые предупреждающие шевроны DIN 30710 для кормы и ступеньки."""
    red_c = np.array([196, 24, 20], dtype=np.uint8)
    wht_c = np.array([245, 247, 250], dtype=np.uint8)

    # Вертикальные угловые стойки кормы (512 x 2048): диагональные полосы 45° вверх-внутрь!
    W, H = 512, 2048
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    stripe_w = 180.0
    # Левый пилон (X < 0): вверх-направо (к центру X=0) -> (xx + yy)
    pat_l = (((xx + yy) // stripe_w).astype(int) % 2 == 0)
    arr_l = np.where(pat_l[..., None], red_c, wht_c)
    retro = (np.sin(xx * 0.55) * np.sin(yy * 0.55) * 6.0)[..., None]
    arr_l = np.clip(arr_l.astype(np.float32) + retro, 0, 255).astype(np.uint8)
    Image.fromarray(arr_l, "RGB").save(os.path.join(TEX_DIR, "hlf_warning_chevrons_l.png"))

    # Правый пилон (X > 0): зеркально -> (W - xx + yy)
    pat_r = ((((W - xx) + yy) // stripe_w).astype(int) % 2 == 0)
    arr_r = np.where(pat_r[..., None], red_c, wht_c)
    arr_r = np.clip(arr_r.astype(np.float32) + retro, 0, 255).astype(np.uint8)
    Image.fromarray(arr_r, "RGB").save(os.path.join(TEX_DIR, "hlf_warning_chevrons_r.png"))

    # Горизонтальная А-образная полоса шевронов вверх-внутрь (^) для задней ступеньки (2048 x 256)
    Wb, Hb = 2048, 256
    yb, xb = np.mgrid[0:Hb, 0:Wb].astype(np.float32)
    dx_c = np.abs(xb - Wb * 0.5)
    pat_b = (((dx_c - yb) // 110.0).astype(int) % 2 == 0)
    arr_b = np.where(pat_b[..., None], red_c, wht_c)
    arr_b = np.clip(arr_b.astype(np.float32) + (np.sin(xb * 0.5) * np.sin(yb * 0.5) * 5.0)[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(arr_b, "RGB").save(os.path.join(TEX_DIR, "hlf_warning_chevrons_bar.png"))


def gen_fire_pump_panel():
    """Детализированная панель управления пожарным насосом FPN 10-2000 с манометрами и индикаторами бака."""
    W, H = 2048, 896
    img = Image.new("RGB", (W, H), (44, 48, 54))
    # Лёгкая текстура шлифованной нержавеющей стали
    rng = np.random.default_rng(112)
    yy, xx = np.mgrid[0:H, 0:W]
    brush = rng.normal(0, 4.5, (H, 1)) + rng.normal(0, 2.0, (H, W))
    base_arr = np.clip(np.array(img, dtype=np.float32) + brush[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(base_arr, "RGB")
    dr = ImageDraw.Draw(img)

    # Внешняя рамка и заголовок панели насоса
    dr.rounded_rectangle([18, 18, W - 18, H - 18], radius=24, fill=(32, 36, 42), outline=(170, 176, 186), width=8)
    dr.rounded_rectangle([38, 36, W - 38, 134], radius=12, fill=(176, 26, 22))
    _draw_centered(dr, "FEUERLÖSCHKREISELPUMPE   FPN 10-2000   ·   HLF 20/16", W / 2.0, 85, _font(48, style="black"), (248, 250, 252))

    # Функция рисования круглого манометра насоса с чёткой шкалой
    def draw_gauge(cx, cy, r, title, unit, vals, needle_frac, danger_start=0.78):
        dr.ellipse([cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10], fill=(155, 162, 172), outline=(22, 24, 28), width=5)
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(242, 244, 246), outline=(36, 40, 46), width=6)
        # Красная зона высокого давления
        dr.arc([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14],
               start=135 + danger_start * 270, end=405, fill=(216, 28, 24), width=16)
        n_ticks = 24
        for k in range(n_ticks + 1):
            frac = k / n_ticks
            ang = math.radians(135 + frac * 270)
            is_maj = (k % 4 == 0)
            r0 = r - (34 if is_maj else 20)
            r1 = r - 10
            col = (210, 26, 22) if frac >= danger_start else (20, 24, 28)
            dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                     cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)],
                    fill=col, width=5 if is_maj else 2)
        for frac, lbl in vals:
            ang = math.radians(135 + frac * 270)
            tx = cx + (r - 62) * math.cos(ang)
            ty = cy + (r - 62) * math.sin(ang)
            _draw_centered(dr, lbl, tx, ty, _font(28, bold=True), (18, 20, 24))
        _draw_centered(dr, unit, cx, cy - 52, _font(26, bold=True), (55, 62, 72))
        _draw_centered(dr, title, cx, cy + r + 34, _font(28, style="black"), (232, 236, 242))
        # Стрелка
        ang_n = math.radians(135 + needle_frac * 270)
        dr.line([cx - 24 * math.cos(ang_n), cy - 24 * math.sin(ang_n),
                 cx + (r - 28) * math.cos(ang_n), cy + (r - 28) * math.sin(ang_n)],
                fill=(210, 24, 20), width=9)
        dr.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(24, 26, 30), outline=(140, 145, 152), width=3)

    # Левый манометр: Входное давление / вакуум (-1..+16 bar)
    draw_gauge(310, 420, 185, "EINGANGSDRUCK", "bar",
               [(0.0, "-1"), (0.25, "0"), (0.5, "4"), (0.75, "10"), (1.0, "16")], 0.34, danger_start=0.82)

    # Правый манометр: Выходное давление насоса (0..25 bar)
    draw_gauge(770, 420, 185, "AUSGANGSDRUCK", "bar",
               [(0.0, "0"), (0.25, "6"), (0.5, "12"), (0.75, "18"), (1.0, "25")], 0.42, danger_start=0.72)

    # Центральный цифровой дисплей управления насосом (LCD)
    dr.rounded_rectangle([1040, 196, 1540, 505], radius=16, fill=(14, 34, 52), outline=(120, 170, 210), width=5)
    dr.text((1072, 224), "PUMPENDRUCK:   8.2 bar", fill=(96, 236, 255), font=_font(34, bold=True))
    dr.text((1072, 280), "DREHZAHL:     1850 1/min", fill=(120, 248, 160), font=_font(32, bold=True))
    dr.text((1072, 336), "DURCHFLUSS:   2000 l/min", fill=(255, 224, 108), font=_font(32, bold=True))
    dr.text((1072, 392), "TANK: 2000 L  |  SCHAUM: 200 L", fill=(224, 236, 248), font=_font(26, bold=True))
    dr.rounded_rectangle([1072, 442, 1280, 486], radius=8, fill=(24, 146, 62))
    _draw_centered(dr, "PUMPE BEREIT", 1176, 464, _font(24, bold=True), (245, 255, 248))
    dr.rounded_rectangle([1308, 442, 1506, 486], radius=8, fill=(28, 92, 196))
    _draw_centered(dr, "TANK AUF", 1407, 464, _font(24, bold=True), (245, 250, 255))

    # Нижний ряд цветных кнопок управления насосом
    btns = [
        (1040, "PUMPE EIN", (26, 148, 56)),
        (1214, "ENTLÜFT.", (28, 96, 196)),
        (1388, "NOT-AUS", (212, 28, 24)),
    ]
    for bx, blbl, bcol in btns:
        dr.rounded_rectangle([bx, 540, bx + 152, 650], radius=12, fill=bcol, outline=(228, 232, 238), width=4)
        _draw_centered(dr, blbl, bx + 76, 595, _font(24, style="black"), (250, 252, 255))

    # Справа: две вертикальные светодиодные шкалы уровня воды (2000 L) и пенообразователя (200 L)
    def draw_tank_bar(x0, title, fill_segs, col_on):
        dr.rounded_rectangle([x0, 196, x0 + 160, 646], radius=14, fill=(18, 20, 24), outline=(120, 126, 136), width=4)
        for s in range(10):
            sy = 602 - s * 40
            c = col_on if s < fill_segs else (46, 50, 56)
            dr.rounded_rectangle([x0 + 22, sy, x0 + 138, sy + 28], radius=5, fill=c)
        _draw_centered(dr, title, x0 + 80, 682, _font(26, style="black"), (236, 240, 246))

    draw_tank_bar(1605, "WASSER", 9, (28, 152, 255))
    draw_tank_bar(1815, "SCHAUM", 8, (246, 202, 26))

    # Нижняя табличка-схема выходов Storz
    dr.rounded_rectangle([64, 728, W - 64, 844], radius=12, fill=(22, 25, 30), outline=(96, 102, 112), width=3)
    labels_bot = [
        (260, "B-ABGANG L", (236, 56, 46)),
        (640, "C-ABGANG L", (246, 188, 36)),
        (1024, "A-SAUGEINGANG (110)", (52, 156, 248)),
        (1408, "C-ABGANG R", (246, 188, 36)),
        (1788, "B-ABGANG R", (236, 56, 46)),
    ]
    for lx, ltxt, lcol in labels_bot:
        dr.rounded_rectangle([lx - 165, 748, lx + 165, 824], radius=8, fill=lcol)
        _draw_centered(dr, ltxt, lx, 786, _font(24, style="black"), (16, 18, 22) if lcol[1] > 170 else (250, 252, 255))

    img.save(os.path.join(TEX_DIR, "hlf_pump_panel.png"))


def gen_cockpit_instruments():
    """Приборная панель HLF 20/16 на базе Actros MP1 + панель BOS-Funk / Sondersignal + климат."""
    # 1. Приборка HLF 20/16
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=38, fill=(20, 22, 26), outline=(56, 60, 68), width=5)

    col_wht = (232, 236, 240)
    col_amb = (252, 168, 36)
    col_grn = (46, 206, 86)
    col_red = (236, 38, 28)
    col_dim = (145, 152, 162)

    # Спидометр
    cx_s, cy_s, r_s = 390, 410, 262
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 12, 14), outline=(80, 84, 92), width=8)
    for v in range(0, 126, 5):
        ang = math.radians(135 + (v / 125.0) * 270)
        is_maj = (v % 20 == 0 or v == 125)
        col = col_red if v >= 100 else col_wht
        r_out = r_s - 18
        r_in = r_out - (26 if is_maj else 12)
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)], fill=col, width=5 if is_maj else 2)
        if v % 20 == 0:
            _draw_centered(dr, str(v), cx_s + (r_s - 76) * math.cos(ang), cy_s + (r_s - 76) * math.sin(ang), _font(36, bold=True), col)
    dr.text((cx_s - 44, cy_s - 102), "km/h", fill=col_dim, font=_font(26, bold=True))
    dr.rounded_rectangle([cx_s - 108, cy_s + 130, cx_s + 108, cy_s + 190], radius=6, fill=(28, 30, 34), outline=(92, 96, 106), width=2)
    dr.text((cx_s - 84, cy_s + 140), "064112", fill=(238, 240, 244), font=_font(36, bold=True))

    # Тахометр
    cx_t, cy_t, r_t = 1658, 410, 262
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 12, 14), outline=(80, 84, 92), width=8)
    dr.arc([cx_t - r_t + 20, cy_t - r_t + 20, cx_t + r_t - 20, cy_t + r_t - 20],
           start=135 + (10 / 30.0) * 270, end=135 + (16 / 30.0) * 270, fill=col_grn, width=18)
    dr.arc([cx_t - r_t + 20, cy_t - r_t + 20, cx_t + r_t - 20, cy_t + r_t - 20],
           start=135 + (23 / 30.0) * 270, end=405, fill=col_red, width=18)
    for i in range(31):
        ang = math.radians(135 + (i / 30.0) * 270)
        is_maj = (i % 5 == 0)
        col = col_red if i >= 23 else (col_grn if 10 <= i <= 16 else col_wht)
        r_out = r_t - 18
        r_in = r_out - (28 if is_maj else 14)
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)], fill=col, width=5 if is_maj else 3)
        if is_maj:
            _draw_centered(dr, str(i), cx_t + (r_t - 78) * math.cos(ang), cy_t + (r_t - 78) * math.sin(ang), _font(38, bold=True), col)
    dr.text((cx_t - 68, cy_t + 86), "1/min x100", fill=col_dim, font=_font(24, bold=True))

    # 4 малых прибора
    for (cx, cy, r, title, nf) in [
        (790, 210, 96, "BAR 1", 0.88), (1258, 210, 96, "BAR 2", 0.90),
        (790, 565, 88, "°C", 0.48), (1258, 565, 88, "DIESEL", 0.92),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 14), outline=(76, 80, 90), width=5)
        for k in range(11):
            ang = math.radians(150 + (k / 10.0) * 240)
            dr.line([cx + (r - 20) * math.cos(ang), cy + (r - 20) * math.sin(ang),
                     cx + (r - 8) * math.cos(ang), cy + (r - 8) * math.sin(ang)], fill=col_wht, width=3)
        _draw_centered(dr, title, cx, cy + 44, _font(18, bold=True), col_dim)
        ang_n = math.radians(150 + nf * 240)
        dr.line([cx - 14 * math.cos(ang_n), cy - 14 * math.sin(ang_n),
                 cx + (r - 22) * math.cos(ang_n), cy + (r - 22) * math.sin(ang_n)], fill=(252, 118, 22), width=6)

    # Центральный экран FIS HLF 20/16
    fx1, fy1, fx2, fy2 = 916, 130, 1132, 648
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=12, fill=(14, 16, 18), outline=(58, 62, 70), width=3)
    dr.ellipse([fx1 + 88, fy1 + 26, fx1 + 124, fy1 + 62], fill=(32, 148, 255))
    dr.rounded_rectangle([fx1 + 14, fy1 + 92, fx2 - 14, fy2 - 102], radius=10, fill=(48, 20, 6), outline=(218, 108, 20), width=3)
    _draw_centered(dr, "FEUERWEHR", (fx1 + fx2) / 2.0, fy1 + 136, _font(28, style="black"), (255, 198, 72))
    _draw_centered(dr, "HLF 20/16", (fx1 + fx2) / 2.0, fy1 + 206, _font(36, style="black"), (255, 224, 132))
    _draw_centered(dr, "NOTRUF 112", (fx1 + fx2) / 2.0, fy1 + 272, _font(26, bold=True), (255, 124, 68))
    _draw_centered(dr, "AIR: 9.0 bar", (fx1 + fx2) / 2.0, fy1 + 340, _font(24, bold=True), col_amb)
    _draw_centered(dr, "PUMP: READY", (fx1 + fx2) / 2.0, fy1 + 388, _font(22, bold=True), (96, 232, 128))
    dr.rounded_rectangle([fx1 + 22, fy2 - 80, fx1 + 98, fy2 - 26], radius=6, fill=(18, 86, 212))
    _draw_centered(dr, "SOS", fx1 + 60, fy2 - 53, _font(24, bold=True), (245, 250, 255))
    dr.rounded_rectangle([fx2 - 98, fy2 - 80, fx2 - 22, fy2 - 26], radius=6, fill=(24, 96, 46))
    _draw_centered(dr, "ABS", fx2 - 60, fy2 - 53, _font(24, bold=True), (215, 255, 226))

    for (cx, cy, length, ang_deg) in [(cx_s, cy_s, 206, 135.0), (cx_t, cy_t, 206, 135 + (7.5 / 30.0) * 270)]:
        ang = math.radians(ang_deg)
        dr.line([cx - 28 * math.cos(ang), cy - 28 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)], fill=(252, 92, 18), width=11)
        dr.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(22, 24, 28), outline=(96, 100, 110), width=3)

    img.save(os.path.join(TEX_DIR, "hlf_gauge_cluster.png"))

    # 2. Пульт BOS-Funk & Sondersignal (сирена + маяки + рация)
    Wr, Hr = 1024, 340
    ir = Image.new("RGB", (Wr, Hr), (20, 22, 26))
    drr = ImageDraw.Draw(ir)
    drr.rounded_rectangle([8, 8, Wr - 8, Hr - 8], radius=12, fill=(26, 28, 33), outline=(66, 72, 82), width=3)
    drr.rounded_rectangle([32, 32, 992, 148], radius=8, fill=(16, 44, 88), outline=(66, 152, 245), width=3)
    drr.text((58, 48), "BOS-FUNK  TMO · FLORIAN 1/44-1", fill=(160, 226, 255), font=_font(38, style="black"))
    drr.text((58, 100), "SONDERSIGNAL  ·  STADT / LAND  ·  112", fill=(255, 212, 88), font=_font(24, bold=True))
    s_btns = [
        ("BLAULICHT", (24, 102, 232)), ("MARTIN-HORN", (214, 32, 24)),
        ("FRONTBLITZ", (28, 128, 226)), ("UMFELD", (236, 178, 22)),
    ]
    for i, (lbl, col) in enumerate(s_btns):
        bx = 36 + i * 244
        drr.rounded_rectangle([bx, 182, bx + 220, 298], radius=10, fill=col, outline=(228, 232, 240), width=3)
        _draw_centered(drr, lbl, bx + 110, 240, _font(24, style="black"), (18, 20, 24) if col[1] > 160 else (248, 250, 255))
    ir.save(os.path.join(TEX_DIR, "hlf_radio_siren.png"))

    # 3. Климат-контроль
    Wh, Hh = 1024, 360
    ih = Image.new("RGB", (Wh, Hh), (22, 24, 28))
    dh = ImageDraw.Draw(ih)
    dh.rounded_rectangle([8, 8, Wh - 8, Hh - 8], radius=14, fill=(28, 30, 35), outline=(60, 64, 72), width=3)
    _draw_centered(dh, "CAB CLIMATE · CREW HEATER", Wh / 2.0, 38, _font(26, bold=True), (242, 190, 88))
    for cx, title, col_ring in [(200, "TEMP °C", (226, 68, 44)), (512, "BLOWER", (244, 176, 48)), (824, "AIRFLOW", (86, 168, 246))]:
        dh.ellipse([cx - 92, 82, cx + 92, 266], fill=(18, 20, 24), outline=col_ring, width=6)
        dh.ellipse([cx - 58, 116, cx + 58, 232], fill=(38, 42, 48), outline=(92, 96, 106), width=3)
        dh.rectangle([cx - 9, 116, cx + 9, 232], fill=(224, 228, 234))
        _draw_centered(dh, title, cx, 304, _font(22, bold=True), (210, 216, 224))
    ih.save(os.path.join(TEX_DIR, "hlf_climate_panel.png"))


def gen_license_plate():
    """Немецкий евро-номер пожарной службы Штутгарта: S • FW 112 + рамка FEUERWEHR 112."""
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

    # Синяя европолоса с 12 звёздами и D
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

    f_main = _font(210, style="plate")

    def draw_embossed(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "FW 112", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed(255, y_txt, "S")
    draw_embossed(615, y_txt, "FW 112")

    # Наклейка TÜV и герб Штутгарта / Баден-Вюртемберга
    tx, ty, tr = 500, 100, 36
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(246, 188, 38), outline=(35, 35, 38), width=3)
    dr.ellipse([tx - 16, ty - 16, tx + 16, ty + 16], fill=(250, 208, 72), outline=(35, 35, 38), width=2)
    _draw_centered(dr, "26", tx, ty, _font(20, bold=True), (18, 18, 20))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    gx, gy, gr = 500, 224, 40
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(242, 198, 28), outline=(25, 25, 28))
    for ly in (-10, -1, 8):
        dr.rectangle([gx - 11, gy + ly, gx + 11, gy + ly + 4], fill=(20, 20, 22))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "hlf_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "hlf_license_plate_de_bump.png"))

    W_h, H_h = 1024, 96
    ih = Image.new("RGB", (W_h, H_h), (24, 26, 30))
    dh = ImageDraw.Draw(ih)
    _draw_centered(dh, "FEUERWEHR  ·  NOTRUF 112", W_h / 2.0, H_h / 2.0, _font(48, style="black"), (245, 247, 250))
    ih.save(os.path.join(TEX_DIR, "plate_holder_feuerwehr.png"))


def gen_surfaces_and_bumps():
    """Ткань кресел, рифлёный алюминий крыши, рельеф рольставен, оптика, интеркулер, тормозные диски, крышки V6."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(1120)

    # Ткань кресел пожарного расчёта (износостойкий тёмно-синий/графитовый текстиль с тонкой красной нитью)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.78) * np.cos((xx - yy) * 0.78)
    red_dot = ((np.sin(xx * 0.16) * np.sin(yy * 0.16)) > 0.84).astype(np.float32)
    noise = rng.normal(0, 4.0, (W, W))
    r = np.clip(44.0 + 14.0 * weave + 115.0 * red_dot + noise, 0, 255)
    g = np.clip(48.0 + 16.0 * weave + 10.0 * red_dot + noise, 0, 255)
    b = np.clip(62.0 + 18.0 * weave + 12.0 * red_dot + noise, 0, 255)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "hlf_seat_fabric.png"))

    # Шагрень винила/кожи
    n1 = rng.normal(128, 20, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "hlf_leather_bump.png")
    )

    # Рифлёный алюминий крыши и ступенек (квинтет / checker treadplate!)
    cell = 64.0
    u = (xx % cell) / cell - 0.5
    v = (yy % cell) / cell - 0.5
    alt = (((xx // cell).astype(int) + (yy // cell).astype(int)) % 2 == 0)
    uu = np.where(alt, u, v)
    vv = np.where(alt, v, u)
    diamond = ((np.abs(uu) / 0.36) ** 2 + (np.abs(vv) / 0.12) ** 2 < 1.0).astype(np.float32)
    ch_map = np.clip(90.0 + 150.0 * diamond, 0, 255).astype(np.uint8)
    Image.fromarray(ch_map, "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "checker_plate_bump.png")
    )

    # Текстура и бамп гофрированных серебристых алюминиевых рольставен (дополняют 3D-ламели!)
    slat_phase = (yy / 16.0) % 1.0
    slat_h = np.where(slat_phase < 0.15, 30.0, 185.0 + 55.0 * np.sin((slat_phase - 0.15) / 0.85 * math.pi))
    micro_brush = rng.normal(0, 4.5, (W, 1)) + rng.normal(0, 2.0, (W, W))
    sh_bump = np.clip(slat_h + micro_brush, 0, 255).astype(np.uint8)
    Image.fromarray(sh_bump, "L").save(os.path.join(TEX_DIR, "roller_shutter_bump.png"))
    albedo_val = np.clip(178.0 + (slat_h - 160.0) * 0.42 + micro_brush * 0.6, 80, 238).astype(np.uint8)
    Image.fromarray(np.stack([albedo_val, albedo_val, np.clip(albedo_val.astype(int) + 5, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "roller_shutter_albedo.png")
    )

    # Вертикальное рифление фар
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 44.0)
    flute_map = np.clip((0.70 * flutes + 0.30 * (0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 12.0))) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(flute_map, "L").save(os.path.join(TEX_DIR, "headlight_flute_bump.png"))

    # Призматический рельеф фонарей и синих проблесковых маяков
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 40.0) * np.sin(yy / W * 2.0 * math.pi * 40.0)
    Image.fromarray(np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # Оребрение радиатора / интеркулера
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 42.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 96.0)
    Image.fromarray(np.clip((0.60 * rows + 0.40 * fins) * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "intercooler_fins_bump.png")
    )

    # Тормозной диск Ø430 мм
    y0, x0 = np.mgrid[0:W, 0:W].astype(np.float32) - W / 2.0
    rr = np.sqrt(x0 * x0 + y0 * y0) / (W / 2.0)
    grooves = 0.5 + 0.5 * np.sin(rr * 240.0) * 0.4 + 0.25 * np.sin(rr * 95.0)
    base = np.clip(np.where(rr < 0.50, 72.0, 158.0 + 38.0 * grooves), 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )

    # Крышки головок цилиндров V6 OM 501 LA
    Wv, Hv = 1024, 512
    iv = Image.new("RGB", (Wv, Hv), (38, 41, 46))
    dv = ImageDraw.Draw(iv)
    dv.rounded_rectangle([24, 24, Wv - 24, Hv - 24], radius=34, fill=(46, 50, 56), outline=(142, 148, 158), width=8)
    _draw_centered(dv, "MERCEDES-BENZ V6", Wv / 2.0, 195, _font(72, style="black"), (224, 228, 236))
    _draw_centered(dv, "OM 501 LA · FIRE PUMP DRIVE", Wv / 2.0, 315, _font(44, bold=True), (176, 184, 196))
    iv.save(os.path.join(TEX_DIR, "om501_valve_cover.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_feuerwehr_decals()
    gen_warning_chevrons()
    gen_fire_pump_panel()
    gen_cockpit_instruments()
    gen_license_plate()
    gen_surfaces_and_bumps()
    print(f"[textures] Generated all German Fire Truck HLF 20/16 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
