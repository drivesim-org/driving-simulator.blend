# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур высокого разрешения (PIL + NumPy) для лёгкого
2-местного учебного самолёта-высокоплана (`generic_aircraft`, DriveSim Air, D-EDSM):
- классическая авиационная приборная панель с «шестёркой» приборов (Six-Pack:
  Airspeed IAS kt, Attitude AI, Altimeter ALT ft, Turn Coordinator, Heading DG,
  Vertical Speed VSI), тахометр RPM, блок NAV/COM 118.400 + XPDR 7000, датчики
  масла/топлива/EGT, панель АЗС и табличка ограничений DriveSim Air · D-EDSM;
- чёткие бортовые деколи с альфа-каналом: бортовой номер `D-EDSM`, надпись
  `DriveSim Air · DriveSim.org · Flight School`, эмблема на киль и под крыло;
- шильда 4-цилиндрового оппозитного авиадвигателя `DRIVESIM AERO · O-320 FLAT-4 BOXER 160 HP`;
- карта микрорельефа авиационной обшивки (расшивка дюралюминиевых панелей + заклёпки);
- ткань авиационных кресел, табличка чеклиста, оптика и соты маслорадиатора.
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from specs import TEX_DIR


def _font(size, bold=False, style="default"):
    if style == "black":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "condensed":
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansDisplay-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBlack.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif style == "mono":
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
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


def _text_center(dr, cx, cy, txt, font, fill):
    bb = dr.textbbox((0, 0), txt, font=font)
    dr.text((cx - (bb[2] - bb[0]) * 0.5, cy - (bb[3] - bb[1]) * 0.5 - 2), txt, fill=fill, font=font)


def gen_six_pack_panel():
    """
    Классическая приборная доска учебного самолёта (2048 x 860):
    - Левая зона (X: 60..1020): «Шестёрка» (Six-Pack: IAS, AI, ALT, TURN, DG, VSI) + часы/вольтметр;
    - Центральная зона (X: 1030..1530): стек авионики NAV/COM 118.400, NAV2, XPDR 7000, аудиопанель;
    - Правая зона (X: 1540..1995): тахометр RPM, датчики Engine Cluster (OIL/FUEL/EGT/AMPS),
      табличка ограничений D-EDSM и панель АЗС (Circuit Breakers)!
    """
    W, H = 2048, 860
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)

    # Корпус приборной доски с матовой окантовкой
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=24, fill=(28, 31, 36), outline=(64, 70, 80), width=5)
    # Выделенная тёмная зона Six-Pack
    dr.rounded_rectangle([42, 38, 1008, 720], radius=20, fill=(18, 20, 24), outline=(56, 62, 72), width=4)

    c_wht = (238, 242, 248)
    c_dim = (158, 166, 178)
    c_red = (232, 40, 36)
    c_grn = (42, 198, 84)
    c_yel = (248, 196, 28)
    c_sky = (46, 134, 214)
    c_gnd = (132, 78, 36)
    c_org = (252, 118, 22)

    # Координаты центров Six-Pack (2 ряда × 3 прибора, радиус R = 136)
    R = 136
    cols_x = [205, 525, 845]
    rows_y = [206, 540]

    def dial_base(cx, cy, r=R):
        dr.ellipse([cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10], fill=(38, 42, 48), outline=(74, 80, 90), width=4)
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 11, 14), outline=(58, 62, 70), width=4)
        # 4 угловых винта крепления прибора
        for sx in (-1, 1):
            for sy in (-1, 1):
                vx, vy = cx + sx * (r - 12), cy + sy * (r - 12)
                dr.ellipse([vx - 8, vy - 8, vx + 8, vy + 8], fill=(48, 52, 58), outline=(92, 98, 108), width=2)

    # 1) AIRSPEED INDICATOR (IAS kt) — верхний левый
    cx, cy = cols_x[0], rows_y[0]
    dial_base(cx, cy)
    # Цветные дуги скоростей (белая закрылки 40-85, зелёная 50-128, жёлтая 128-158)
    dr.arc([cx - R + 18, cy - R + 18, cx + R - 18, cy + R - 18], start=-55, end=120, fill=c_grn, width=10)
    dr.arc([cx - R + 28, cy - R + 28, cx + R - 28, cy + R - 28], start=-65, end=42, fill=c_wht, width=7)
    dr.arc([cx - R + 18, cy - R + 18, cx + R - 18, cy + R - 18], start=120, end=192, fill=c_yel, width=10)
    for spd in range(40, 170, 10):
        ang = math.radians(-68 + (spd - 40) * 2.30)
        is_maj = (spd % 20 == 0)
        r0 = R - (34 if is_maj else 22)
        col = c_red if spd == 160 else c_wht
        dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + (R - 8) * math.cos(ang), cy + (R - 8) * math.sin(ang)], fill=col, width=5 if is_maj else 3)
        if is_maj:
            _text_center(dr, cx + (R - 56) * math.cos(ang), cy + (R - 56) * math.sin(ang), str(spd), _font(24, True), c_wht)
    _text_center(dr, cx, cy - 34, "AIRSPEED", _font(20, True), c_dim)
    _text_center(dr, cx, cy + 44, "KNOTS", _font(20, True), c_dim)
    # Стрелка на 65 kt (демонстрационная посадочно-взлётная шкала)
    ang_n = math.radians(-68 + (65 - 40) * 2.30)
    dr.line([cx - 24 * math.cos(ang_n), cy - 24 * math.sin(ang_n),
             cx + (R - 22) * math.cos(ang_n), cy + (R - 22) * math.sin(ang_n)], fill=c_wht, width=8)
    dr.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(42, 45, 50), outline=c_wht, width=3)

    # 2) ATTITUDE INDICATOR (Авиагоризонт AI) — верхний центральный
    cx, cy = cols_x[1], rows_y[0]
    dial_base(cx, cy)
    ri = R - 16
    # Небо сверху, земля снизу
    dr.pieslice([cx - ri, cy - ri, cx + ri, cy + ri], start=180, end=360, fill=c_sky)
    dr.pieslice([cx - ri, cy - ri, cx + ri, cy + ri], start=0, end=180, fill=c_gnd)
    dr.line([cx - ri, cy, cx + ri, cy], fill=c_wht, width=5)
    # Риски тангажа
    for dy, w_l in [(-44, 40), (-22, 24), (22, 24), (44, 40)]:
        dr.line([cx - w_l, cy + dy, cx + w_l, cy + dy], fill=c_wht, width=3)
    # Шкала крена сверху
    for deg in (-60, -45, -30, -20, -10, 0, 10, 20, 30, 45, 60):
        a = math.radians(-90 + deg)
        r0 = ri - (18 if deg % 30 == 0 else 10)
        dr.line([cx + r0 * math.cos(a), cy + r0 * math.sin(a),
                 cx + ri * math.cos(a), cy + ri * math.sin(a)], fill=c_wht, width=4 if deg == 0 else 3)
    # Оранжевый силуэт самолётика в центре
    dr.line([cx - 64, cy + 4, cx - 18, cy + 4], fill=c_org, width=9)
    dr.line([cx + 18, cy + 4, cx + 64, cy + 4], fill=c_org, width=9)
    dr.arc([cx - 18, cy - 12, cx + 18, cy + 20], start=0, end=180, fill=c_org, width=8)
    dr.ellipse([cx - 8, cy - 4, cx + 8, cy + 12], fill=c_org)
    dr.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], outline=(76, 82, 92), width=6)

    # 3) ALTIMETER (Высотомер ALT ft) — верхний правый
    cx, cy = cols_x[2], rows_y[0]
    dial_base(cx, cy)
    for k in range(50):
        ang = math.radians(-90 + k * 7.2)
        is_maj = (k % 5 == 0)
        r0 = R - (32 if is_maj else 20)
        dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + (R - 8) * math.cos(ang), cy + (R - 8) * math.sin(ang)], fill=c_wht, width=5 if is_maj else 2)
        if is_maj:
            num = k // 5
            _text_center(dr, cx + (R - 52) * math.cos(ang), cy + (R - 52) * math.sin(ang), str(num), _font(28, True), c_wht)
    # Окошко барометрического давления QNH 1013
    dr.rounded_rectangle([cx + 32, cy - 18, cx + 104, cy + 18], radius=5, fill=(20, 22, 26), outline=c_wht, width=2)
    _text_center(dr, cx + 68, cy, "1013", _font(22, True, "mono"), c_wht)
    _text_center(dr, cx, cy - 42, "ALT", _font(22, True), c_dim)
    _text_center(dr, cx, cy + 46, "100 FT", _font(18, True), c_dim)
    # 2 стрелки (2500 ft: короткая на 2.5, длинная на 5)
    a_short = math.radians(-90 + 2.5 * 36)
    a_long  = math.radians(-90 + 5.0 * 36)
    dr.line([cx, cy, cx + 66 * math.cos(a_short), cy + 66 * math.sin(a_short)], fill=c_wht, width=11)
    dr.line([cx - 22 * math.cos(a_long), cy - 22 * math.sin(a_long),
             cx + (R - 24) * math.cos(a_long), cy + (R - 24) * math.sin(a_long)], fill=c_wht, width=7)
    dr.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(40, 44, 50), outline=c_wht, width=3)

    # 4) TURN COORDINATOR (Указатель поворота и скольжения) — нижний левый
    cx, cy = cols_x[0], rows_y[1]
    dial_base(cx, cy)
    # Индексные метки L / R
    for sy in (-1, 1):
        dr.line([cx - R + 14, cy + sy * 28, cx - R + 38, cy + sy * 28], fill=c_wht, width=6)
        dr.line([cx + R - 38, cy + sy * 28, cx + R - 14, cy + sy * 28], fill=c_wht, width=6)
    _text_center(dr, cx - R + 28, cy + 56, "L", _font(26, True), c_wht)
    _text_center(dr, cx + R - 28, cy + 56, "R", _font(26, True), c_wht)
    # Силуэт самолёта сзади (ровно горизонтально)
    dr.line([cx - 82, cy - 10, cx + 82, cy - 10], fill=c_wht, width=10)
    dr.line([cx, cy - 10, cx, cy - 42], fill=c_wht, width=8)
    dr.line([cx - 26, cy - 30, cx + 26, cy - 30], fill=c_wht, width=6)
    dr.ellipse([cx - 14, cy - 24, cx + 14, cy + 4], fill=c_wht)
    # Стеклянная трубка шарика скольжения (inclinometer)
    dr.rounded_rectangle([cx - 66, cy + 36, cx + 66, cy + 68], radius=16, fill=(224, 232, 224), outline=(90, 96, 102), width=3)
    dr.line([cx - 18, cy + 36, cx - 18, cy + 68], fill=(20, 20, 20), width=4)
    dr.line([cx + 18, cy + 36, cx + 18, cy + 68], fill=(20, 20, 20), width=4)
    dr.ellipse([cx - 14, cy + 39, cx + 14, cy + 65], fill=(14, 16, 20))
    _text_center(dr, cx, cy - 78, "TURN COORD", _font(19, True), c_dim)
    _text_center(dr, cx, cy + 92, "2 MIN", _font(19, True), c_dim)

    # 5) HEADING INDICATOR / DG (Гирокомпас) — нижний центральный
    cx, cy = cols_x[1], rows_y[1]
    dial_base(cx, cy)
    lbl_map = {0: "N", 3: "3", 6: "6", 9: "E", 12: "12", 15: "15", 18: "S", 21: "21", 24: "24", 27: "W", 30: "30", 33: "33"}
    for deg in range(0, 360, 10):
        ang = math.radians(-90 + deg)
        is_maj = (deg % 30 == 0)
        r0 = R - (30 if is_maj else 18)
        dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + (R - 8) * math.cos(ang), cy + (R - 8) * math.sin(ang)], fill=c_wht, width=4 if is_maj else 2)
        if is_maj:
            txt = lbl_map[deg // 10]
            col = c_org if txt in ("N", "E", "S", "W") else c_wht
            _text_center(dr, cx + (R - 50) * math.cos(ang), cy + (R - 50) * math.sin(ang), txt, _font(25, True), col)
    # Оранжевый курсовой задатчик (Heading Bug) на севере
    dr.polygon([(cx, cy - R + 14), (cx - 14, cy - R + 32), (cx + 14, cy - R + 32)], fill=c_org)
    # Белый силуэт самолётика сверху в центре
    dr.line([cx, cy - 48, cx, cy + 44], fill=c_org, width=7)
    dr.line([cx - 46, cy - 4, cx + 46, cy - 4], fill=c_org, width=8)
    dr.line([cx - 20, cy + 32, cx + 20, cy + 32], fill=c_org, width=6)

    # 6) VERTICAL SPEED INDICATOR (Вариометр VSI) — нижний правый
    cx, cy = cols_x[2], rows_y[1]
    dial_base(cx, cy)
    # 0 слева (180°), +5..+20 вверх по часовой, -5..-20 вниз против часовой
    for val in (-20, -15, -10, -5, 0, 5, 10, 15, 20):
        ang = math.radians(180 + val * 7.8)
        r0 = R - 32
        dr.line([cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + (R - 8) * math.cos(ang), cy + (R - 8) * math.sin(ang)], fill=c_wht, width=5)
        _text_center(dr, cx + (R - 54) * math.cos(ang), cy + (R - 54) * math.sin(ang), str(abs(val)), _font(24, True), c_wht)
    _text_center(dr, cx, cy - 36, "VERTICAL", _font(19, True), c_dim)
    _text_center(dr, cx, cy + 34, "SPEED", _font(19, True), c_dim)
    _text_center(dr, cx, cy + 56, "100 FT/MIN", _font(16, True), c_dim)
    # Стрелка на 0
    dr.line([cx + 22, cy, cx - R + 24, cy], fill=c_wht, width=8)
    dr.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(40, 44, 50), outline=c_wht, width=3)

    # --- ЦЕНТРАЛЬНЫЙ СТЕК АВИОНИКИ NAV/COM 118.400 + XPDR 7000 ---
    ax0, ax1 = 1036, 1536
    # 1. Audio Panel
    dr.rounded_rectangle([ax0, 44, ax1, 148], radius=12, fill=(16, 18, 22), outline=(74, 82, 92), width=3)
    dr.text((ax0 + 22, 58), "DRIVESIM AVIONICS · AUDIO", fill=c_dim, font=_font(20, True))
    for k, lbl in enumerate(["COM1", "COM2", "NAV1", "MKR", "SPKR"]):
        bx = ax0 + 24 + k * 92
        col_l = c_grn if k in (0, 2) else (78, 86, 98)
        dr.rounded_rectangle([bx, 94, bx + 78, 134], radius=6, fill=(28, 32, 38), outline=col_l, width=3)
        _text_center(dr, bx + 39, 114, lbl, _font(18, True), col_l)

    # 2. NAV/COM 1 (118.400 / 121.500 | 113.80 / 109.50)
    dr.rounded_rectangle([ax0, 166, ax1, 356], radius=12, fill=(14, 16, 20), outline=(78, 86, 96), width=3)
    dr.text((ax0 + 20, 180), "COM1 ACTIVE", fill=c_dim, font=_font(18, True))
    dr.text((ax0 + 272, 180), "STBY", fill=c_dim, font=_font(18, True))
    dr.rounded_rectangle([ax0 + 18, 206, ax0 + 246, 268], radius=8, fill=(24, 10, 10), outline=(88, 36, 36), width=2)
    dr.rounded_rectangle([ax0 + 266, 206, ax1 - 18, 268], radius=8, fill=(24, 10, 10), outline=(88, 36, 36), width=2)
    _text_center(dr, ax0 + 132, 237, "118.400", _font(42, True, "mono"), (255, 76, 46))
    _text_center(dr, ax0 + 374, 237, "121.500", _font(38, True, "mono"), (210, 72, 48))
    dr.text((ax0 + 20, 276), "NAV1", fill=c_dim, font=_font(18, True))
    dr.rounded_rectangle([ax0 + 18, 300, ax0 + 246, 344], radius=8, fill=(12, 22, 16), outline=(44, 88, 56), width=2)
    dr.rounded_rectangle([ax0 + 266, 300, ax1 - 18, 344], radius=8, fill=(12, 22, 16), outline=(44, 88, 56), width=2)
    _text_center(dr, ax0 + 132, 322, "113.80", _font(34, True, "mono"), (72, 242, 118))
    _text_center(dr, ax0 + 374, 322, "109.50", _font(32, True, "mono"), (64, 192, 98))

    # 3. GPS / MAP mini display (VFR Trainer)
    dr.rounded_rectangle([ax0, 374, ax1, 558], radius=12, fill=(12, 20, 28), outline=(78, 88, 100), width=3)
    dr.text((ax0 + 22, 388), "NAV VFR · EDDS -> EDFM", fill=(116, 198, 255), font=_font(22, True, "mono"))
    dr.line([ax0 + 22, 422, ax1 - 22, 422], fill=(42, 76, 108), width=2)
    # Маршрутная линия на мини-экране
    dr.line([ax0 + 50, 526, ax0 + 240, 466, ax1 - 54, 444], fill=(238, 68, 220), width=6)
    dr.ellipse([ax0 + 42, 518, ax0 + 58, 534], fill=c_yel)
    dr.ellipse([ax1 - 62, 436, ax1 - 46, 452], fill=c_grn)
    dr.text((ax0 + 24, 524), "DTK 328°  GS 102 kt  ETE 24m", fill=(214, 236, 252), font=_font(22, True, "mono"))

    # 4. Transponder XPDR 7000 ALT
    dr.rounded_rectangle([ax0, 576, ax1, 718], radius=12, fill=(16, 18, 22), outline=(74, 82, 92), width=3)
    dr.text((ax0 + 22, 590), "TRANSPONDER MODE S · ALT", fill=c_dim, font=_font(20, True))
    dr.rounded_rectangle([ax0 + 22, 624, ax0 + 276, 698], radius=8, fill=(28, 18, 6), outline=(120, 82, 24), width=2)
    _text_center(dr, ax0 + 149, 661, "7000", _font(52, True, "mono"), c_yel)
    _text_center(dr, ax0 + 388, 661, "FL 025\nALT ON", _font(26, True, "mono"), c_grn)

    # --- ПРАВАЯ ЗОНА: ТАХОМЕТР RPM + ПРИБОРЫ ДВИГАТЕЛЯ + ТАБЛИЧКА D-EDSM ---
    # Тахометр двигателя (RPM x100)
    rcx, rcy, r_rpm = 1770, 212, 136
    dial_base(rcx, rcy, r=r_rpm)
    dr.arc([rcx - r_rpm + 20, rcy - r_rpm + 20, rcx + r_rpm - 20, rcy + r_rpm - 20], start=-16, end=26, fill=c_grn, width=11)
    for k in range(0, 36, 5):
        ang = math.radians(150 + (k / 35.0) * 240)
        col = c_red if k >= 27 else c_wht
        dr.line([rcx + (r_rpm - 32) * math.cos(ang), rcy + (r_rpm - 32) * math.sin(ang),
                 rcx + (r_rpm - 8) * math.cos(ang), rcy + (r_rpm - 8) * math.sin(ang)], fill=col, width=5)
        _text_center(dr, rcx + (r_rpm - 54) * math.cos(ang), rcy + (r_rpm - 54) * math.sin(ang), str(k), _font(24, True), col)
    # Красная черта 2700 RPM
    ang_red = math.radians(150 + (27.0 / 35.0) * 240)
    dr.line([rcx + (r_rpm - 38) * math.cos(ang_red), rcy + (r_rpm - 38) * math.sin(ang_red),
             rcx + (r_rpm - 6) * math.cos(ang_red), rcy + (r_rpm - 6) * math.sin(ang_red)], fill=c_red, width=8)
    _text_center(dr, rcx, rcy - 36, "RPM x100", _font(20, True), c_dim)
    dr.rounded_rectangle([rcx - 54, rcy + 40, rcx + 54, rcy + 74], radius=6, fill=(22, 24, 28), outline=c_dim, width=2)
    _text_center(dr, rcx, rcy + 57, "01482.6", _font(20, True, "mono"), c_wht)
    ang_rn = math.radians(150 + (10.5 / 35.0) * 240)
    dr.line([rcx - 20 * math.cos(ang_rn), rcy - 20 * math.sin(ang_rn),
             rcx + (r_rpm - 24) * math.cos(ang_rn), rcy + (r_rpm - 24) * math.sin(ang_rn)], fill=c_org, width=8)
    dr.ellipse([rcx - 14, rcy - 14, rcx + 14, rcy + 14], fill=(40, 44, 50), outline=c_wht, width=3)

    # Блок 4 мини-приборов двигателя (OIL PRESS, OIL TEMP, FUEL L/R, VOLTS/AMPS)
    minis = [
        (1646, 446, "OIL PSI",  0.62, c_grn),
        (1892, 446, "OIL °C",   0.52, c_grn),
        (1646, 616, "FUEL L/R", 0.78, c_yel),
        (1892, 616, "VOLT/AMP", 0.68, c_grn),
    ]
    for mx, my, mlbl, frac, acol in minis:
        rm = 72
        dr.ellipse([mx - rm - 5, my - rm - 5, mx + rm + 5, my + rm + 5], fill=(40, 44, 50), outline=(74, 80, 90), width=3)
        dr.ellipse([mx - rm, my - rm, mx + rm, my + rm], fill=(10, 12, 14), outline=(58, 62, 70), width=3)
        dr.arc([mx - rm + 12, my - rm + 12, mx + rm - 12, my + rm - 12], start=195, end=345, fill=acol, width=8)
        _text_center(dr, mx, my + 24, mlbl, _font(17, True), c_dim)
        an = math.radians(185 + frac * 170)
        dr.line([mx, my + 8, mx + (rm - 14) * math.cos(an), my + 8 + (rm - 14) * math.sin(an)], fill=c_org, width=5)

    # Нижняя полоса: табличка бортового номера D-EDSM + тумблеры Magnetos/Lights/Circuit Breakers
    dr.rounded_rectangle([42, 742, 420, 822], radius=10, fill=(14, 38, 102), outline=c_wht, width=3)
    _text_center(dr, 231, 782, "D-EDSM · DRIVESIM AIR", _font(28, True), c_wht)

    switches = ["MAGNETOS", "MASTER", "AVIONICS", "BEACON", "NAV", "STROBE", "LAND", "TAXI", "PITOT", "FUEL P"]
    for i, sw in enumerate(switches):
        sx = 468 + i * 148
        dr.rounded_rectangle([sx, 748, sx + 128, 818], radius=8, fill=(20, 22, 26), outline=(76, 82, 92), width=2)
        _text_center(dr, sx + 64, 766, sw, _font(16, True), c_dim)
        col_dot = c_grn if i in (1, 2, 3, 4) else (90, 96, 106)
        dr.ellipse([sx + 54, 786, sx + 74, 806], fill=col_dot, outline=c_wht, width=2)

    img.save(os.path.join(TEX_DIR, "six_pack_panel.png"))


def gen_livery_decals():
    """Генерирует чёткие авиационные деколи (RGBA) для DriveSim Air · D-EDSM."""
    cobalt = (14, 59, 140, 255)
    red    = (204, 28, 36, 255)
    dark   = (18, 28, 52, 255)

    # 1. Бортовой регистрационный код D-EDSM (крупный чёткий авиационный шрифт!)
    W, H = 1600, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_reg = _font(260, style="black")
    _text_center(dr, W * 0.5, H * 0.48, "D-EDSM", f_reg, dark)
    img.save(os.path.join(TEX_DIR, "decal_reg_dedsm.png"))

    # 2. Регистрация под левым крылом (крупная D-EDSM)
    W, H = 2048, 520
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    _text_center(dr, W * 0.5, H * 0.50, "D-EDSM", _font(360, style="black"), dark)
    img.save(os.path.join(TEX_DIR, "decal_wing_reg.png"))

    # 3. Фирменная надпись на фюзеляже "DriveSim Air · DriveSim.org · Flight School"
    W, H = 2048, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # Стилизованный нейтральный знак крыльев DriveSim слева
    dr.polygon([(56, 150), (260, 150), (218, 198), (94, 198)], fill=cobalt)
    dr.polygon([(94, 214), (242, 214), (204, 254), (126, 254)], fill=red)
    dr.text((290, 86), "DriveSim Air", fill=cobalt, font=_font(154, style="black"))
    dr.text((296, 258), "DRIVESIM.ORG  ·  FLIGHT SCHOOL", fill=red, font=_font(64, bold=True))
    img.save(os.path.join(TEX_DIR, "decal_drivesim_air.png"))

    # 4. Эмблема на вертикальный киль (нейтральный символ крыльев DS + код D-EDSM)
    W, H = 1024, 1024
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # Круглая авиационная эмблема DriveSim Air
    dr.ellipse([180, 120, 844, 784], fill=(14, 59, 140, 238), outline=(255, 255, 255, 255), width=18)
    dr.ellipse([220, 160, 804, 744], outline=red, width=10)
    # Крылатый знак DS внутри круга
    dr.polygon([(270, 410), (754, 410), (690, 466), (334, 466)], fill=(255, 255, 255, 255))
    dr.polygon([(340, 488), (684, 488), (634, 534), (390, 534)], fill=red)
    _text_center(dr, 512, 326, "DS", _font(170, style="black"), (255, 255, 255, 255))
    _text_center(dr, 512, 622, "AIR", _font(96, bold=True), (255, 255, 255, 255))
    # Регистрация под эмблемой
    dr.rounded_rectangle([206, 822, 818, 962], radius=22, fill=(255, 255, 255, 240), outline=cobalt, width=10)
    _text_center(dr, 512, 892, "D-EDSM", _font(112, style="black"), dark)
    img.save(os.path.join(TEX_DIR, "decal_tail_emblem.png"))


def gen_boxer_plaque_and_checklist():
    """Шильда авиадвигателя Flat-4 Boxer 160 hp и чеклист кабины."""
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (18, 22, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=18, fill=(24, 30, 38), outline=(188, 196, 208), width=6)
    dr.rectangle([28, 28, W - 28, 108], fill=(14, 59, 140))
    _text_center(dr, W * 0.5, 68, "DRIVESIM AERO · O-320", _font(54, style="black"), (246, 248, 252))
    _text_center(dr, W * 0.5, 174, "FLAT-4 BOXER · 160 HP @ 2700 RPM", _font(42, bold=True), (236, 240, 244))
    _text_center(dr, W * 0.5, 256, "AIR-COOLED · DUAL MAGNETO · 5.2L · S/N DS-04160", _font(30, True, "mono"), (224, 180, 62))
    img.save(os.path.join(TEX_DIR, "boxer_engine_plaque.png"))

    W, H = 640, 840
    img = Image.new("RGB", (W, H), (238, 240, 244))
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, W, 110], fill=(14, 59, 140))
    _text_center(dr, W * 0.5, 55, "D-EDSM · V-SPEEDS", _font(44, style="black"), (255, 255, 255))
    lines = [
        ("Vr   ROTATE", "55 kt"),
        ("Vx   BEST ANGLE", "62 kt"),
        ("Vy   BEST RATE", "74 kt"),
        ("Vfe  FLAPS 30°", "85 kt"),
        ("Va   MANEUVER", "99 kt"),
        ("Vno  MAX STRUCT", "128 kt"),
        ("Vne  NEVER EXCEED", "158 kt"),
        ("MAX  TO WEIGHT", "750 kg"),
    ]
    for idx, (k, v) in enumerate(lines):
        y = 145 + idx * 82
        if idx % 2 == 0:
            dr.rectangle([20, y - 10, W - 20, y + 60], fill=(224, 230, 238))
        dr.text((38, y), k, fill=(22, 28, 38), font=_font(32, bold=True))
        dr.text((442, y), v, fill=(180, 24, 28) if idx == 6 else (14, 59, 140), font=_font(34, style="black"))
    img.save(os.path.join(TEX_DIR, "cockpit_checklist.png"))


def gen_surface_maps():
    """Генерирует карту расшивки и заклёпок обшивки, ткань кресел, рифлёнку и соты."""
    # 1. Расшивка авиационных листов дюралюминия + тонкие линии заклёпок
    N = 1024
    arr = np.full((N, N), 132, dtype=np.uint8)
    # Панельные швы
    for pos in (0, 256, 512, 768):
        arr[pos:pos + 3, :] = 62
        arr[:, pos:pos + 3] = 62
        # Ряды заклёпок вдоль швов
        for r in range(12, N, 24):
            for off in (10, -10):
                p1 = (pos + off) % N
                arr[max(0, p1 - 2):min(N, p1 + 2), max(0, r - 2):min(N, r + 2)] = 168
                arr[max(0, r - 2):min(N, r + 2), max(0, p1 - 2):min(N, p1 + 2)] = 168
    Image.fromarray(arr, mode="L").save(os.path.join(TEX_DIR, "rivet_panel_bump.png"))

    # 2. Ткань авиационных кресел (тёмно-сине-серый диагональный текстиль с прострочкой)
    S = 512
    yy, xx = np.mgrid[0:S, 0:S]
    weave = (((xx + yy) // 4) % 2) * 10 + (((xx - yy) // 8) % 2) * 6
    base_r = np.clip(28 + weave, 0, 255).astype(np.uint8)
    base_g = np.clip(38 + weave, 0, 255).astype(np.uint8)
    base_b = np.clip(58 + weave, 0, 255).astype(np.uint8)
    rgb = np.stack([base_r, base_g, base_b], axis=-1)
    img_seat = Image.fromarray(rgb, mode="RGB")
    dr_s = ImageDraw.Draw(img_seat)
    for y_st in range(64, S, 64):
        dr_s.line([0, y_st, S, y_st], fill=(18, 24, 38), width=3)
    img_seat.save(os.path.join(TEX_DIR, "seat_aviation_fabric.png"))

    # 3. Антискользящее рифление подножек
    C = 256
    cy, cx = np.mgrid[0:C, 0:C]
    chk = (((cx // 16) + (cy // 16)) % 2) * 140 + 60
    Image.fromarray(chk.astype(np.uint8), mode="L").save(os.path.join(TEX_DIR, "checker_plate_bump.png"))

    # 4. Флутинг оптики посадочной фары и маяка
    F = 256
    fy, fx = np.mgrid[0:F, 0:F]
    flute = (128 + 100 * np.sin(fx * 2.0 * math.pi / 16.0)).astype(np.uint8)
    Image.fromarray(flute, mode="L").save(os.path.join(TEX_DIR, "headlight_flute_bump.png"))

    # 5. Соты маслорадиатора
    R = 256
    ry, rx = np.mgrid[0:R, 0:R]
    fins = (128 + 96 * np.sin(ry * 2.0 * math.pi / 6.0) * np.cos(rx * 2.0 * math.pi / 24.0)).astype(np.uint8)
    Image.fromarray(fins, mode="L").save(os.path.join(TEX_DIR, "radiator_fins_bump.png"))


def generate_all():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_six_pack_panel()
    gen_livery_decals()
    gen_boxer_plaque_and_checklist()
    gen_surface_maps()
    print(f"[TEXTURES] Generated aviation textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all()
