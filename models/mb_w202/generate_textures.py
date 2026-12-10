# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Mercedes-Benz C-Class W202 (1997 Facelift / Mopf) · C 220 CDI (OM 611, 125 л.с., RWD):
1. mb_rosette.png — сине-хромированная эмалевая розетка 'MERCEDES BENZ' с лавровым венком на капоте;
2. gauge_cluster_w202.png — классическая 3-шкальная приборка Mercedes W202 (крупный центральный
   спидометр 0..240 km/h с нижним ЖК-одометром 'C 220 CDI · 118 420 km', левый блок топливо/температура/часы,
   правый дизельный тахометр 0..6000 rpm с красной зоной 4500..6000);
3. audio10_rds.png — фирменная магнитола 'Mercedes-Benz Audio 10 RDS';
4. climate_w202.png + temp_wheel_scale.png + w202_switches.png — 2-зонный климат W202 (21°C) + верхние кнопки;
5. wood_zebrano.png — культовое полосатое полированное дерево Zebrano / Wurzelnuss;
6. license_plate_de.png + bump — штутгартский еврономер S C2 097 (Баден-Вюртемберг, TÜV 00) + рамка DriveSim.org;
7. drivesim_decal.png + driving_school_sign.png;
8. headlight_fluted_bump.png + taillight_mopf_rib_bump.png — рифлёное стекло фар и ребристые фонари W202 Mopf;
9. om611_cover_cdi.png — чёрная крышка двигателя 'MERCEDES-BENZ · CDI 16V' с рёбрами;
10. brake_rotor_tex.png, leather_grain_bump.png, w202_fabric_tex.png.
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
        ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_mb_rosette():
    """Синяя эмалевая круглая розетка у основания стоящей звезды на капоте (лавровый венок + MERCEDES BENZ)."""
    W = 512
    img = Image.new("RGB", (W, W), (218, 224, 232))
    dr = ImageDraw.Draw(img)
    c = W // 2
    dr.ellipse([10, 10, W - 10, W - 10], fill=(224, 228, 236), outline=(140, 148, 158), width=6)
    dr.ellipse([36, 36, W - 36, W - 36], fill=(12, 46, 128), outline=(218, 224, 234), width=10)
    dr.ellipse([126, 126, W - 126, W - 126], fill=(210, 216, 224), outline=(140, 150, 165), width=6)
    # Стилизованный лавровый венок по нижней дуге и точки по верхней дуге
    for k in range(28):
        ang = math.radians(15 + k * (150.0 / 27.0))
        r = 174
        px, py = c + r * math.cos(ang), c + r * math.sin(ang)
        dr.ellipse([px - 7, py - 4, px + 7, py + 4], fill=(220, 226, 236))
    for k in range(18):
        ang = math.radians(-160 + k * (140.0 / 17.0))
        r = 176
        px, py = c + r * math.cos(ang), c + r * math.sin(ang)
        dr.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(230, 235, 244))
    img.save(os.path.join(TEX_DIR, "mb_rosette.png"))


def gen_gauge_cluster_w202():
    """
    Классическая 3-шкальная приборка Mercedes-Benz C-Class W202 (1997 Mopf · C 220 CDI):
    - Левый большой круг (cx=365): уровень топлива (сверху) + температура ОЖ 40..80..120°C (снизу) + ЖК-часы 12:35;
    - Центральный КРУПНЕЙШИЙ круг (cx=1024): спидометр 0..240 km/h с оранжевой стрелкой и нижним ЖК-одометром
      'C 220 CDI · 118 420 km' + '+18.5°C';
    - Правый большой круг (cx=1683): дизельный тахометр 0..6 x1000 /min (красная зона 4500..6000)!
    """
    W, H = 2048, 704
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=46, fill=(18, 19, 22), outline=(48, 52, 58), width=5)

    warm_white = (242, 236, 220)
    amber_mb = (255, 152, 34)
    needle_orange = (255, 92, 18)
    red_zone = (228, 34, 24)
    dim_txt = (176, 174, 168)

    # --- 1. ЦЕНТРАЛЬНЫЙ КРУПНЫЙ СПИДОМЕТР (0..240 km/h) ---
    cx_s, cy_s, r_s = 1024, 348, 304
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(12, 13, 15), outline=(74, 78, 86), width=8)
    for v in range(0, 245, 5):
        frac = v / 240.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 20
        r_in = r_out - (30 if is_maj else (18 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=warm_white if is_maj else dim_txt, width=5 if is_maj else 2)
        if is_maj:
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(40, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=warm_white, font=f)
    dr.text((cx_s - 42, cy_s - 98), "km/h", fill=dim_txt, font=_font(28, bold=True))

    # Фирменная янтарно-жёлтая ЖК-панель одометра в нижней части спидометра Mercedes W202!
    dr.rounded_rectangle([cx_s - 156, cy_s + 116, cx_s + 156, cy_s + 210], radius=8,
                         fill=(32, 22, 8), outline=(92, 88, 82), width=3)
    dr.text((cx_s - 122, cy_s + 124), "118 420 km", fill=amber_mb, font=_font(36, bold=True))
    dr.text((cx_s - 134, cy_s + 170), "C 220 CDI · 482.6", fill=(238, 174, 58), font=_font(24, bold=True))

    # Стрелка спидометра (на 0 km/h — стоячий автомобиль, или аккуратно у 0)
    a_sp = math.radians(138)
    dr.line([cx_s - 34 * math.cos(a_sp), cy_s - 34 * math.sin(a_sp),
             cx_s + (r_s - 36) * math.cos(a_sp), cy_s + (r_s - 36) * math.sin(a_sp)], fill=needle_orange, width=10)
    dr.ellipse([cx_s - 28, cy_s - 28, cx_s + 28, cy_s + 28], fill=(24, 25, 28), outline=(96, 100, 108), width=4)

    # --- 2. ЛЕВЫЙ КОМБИНИРОВАННЫЙ БЛОК (ТОПЛИВО + ТЕМПЕРАТУРА ОЖ + ТЕРМОМЕТР/ЧАСЫ W202) ---
    cx_l, cy_l, r_l = 392, 360, 232
    dr.ellipse([cx_l - r_l, cy_l - r_l, cx_l + r_l, cy_l + r_l], fill=(12, 13, 15), outline=(72, 76, 84), width=7)
    # Верхняя дуга: уровень топлива (R .. 1/2 .. 1/1)
    for k in range(9):
        frac = k / 8.0
        ang = math.radians(212 + frac * 116)
        col = red_zone if k == 0 else warm_white
        dr.line([cx_l + (r_l - 42) * math.cos(ang), cy_l + (r_l - 42) * math.sin(ang),
                 cx_l + (r_l - 18) * math.cos(ang), cy_l + (r_l - 18) * math.sin(ang)],
                fill=col, width=5 if k % 4 == 0 else 2)
    for frac, lbl in [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")]:
        ang = math.radians(212 + frac * 116)
        f = _font(28, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((cx_l + (r_l - 76) * math.cos(ang) - (bb[2] - bb[0]) / 2,
                 cy_l + (r_l - 76) * math.sin(ang) - (bb[3] - bb[1]) / 2), lbl, fill=warm_white, font=f)
    # Стрелка топлива (3/4 бака)
    a_fl = math.radians(296)
    dr.line([cx_l, cy_l - 38, cx_l + 125 * math.cos(a_fl), cy_l - 38 + 125 * math.sin(a_fl)], fill=needle_orange, width=7)
    dr.ellipse([cx_l - 15, cy_l - 53, cx_l + 15, cy_l - 23], fill=(28, 30, 34), outline=(92, 96, 104), width=3)

    # Нижняя шкала: температура ОЖ (40 .. 80 .. 120°C)
    for k in range(9):
        frac = k / 8.0
        ang = math.radians(150 - frac * 120)
        col = red_zone if k >= 7 else warm_white
        dr.line([cx_l + (r_l - 42) * math.cos(ang), cy_l + (r_l - 42) * math.sin(ang),
                 cx_l + (r_l - 18) * math.cos(ang), cy_l + (r_l - 18) * math.sin(ang)],
                fill=col, width=5 if k % 4 == 0 else 2)
    for frac, lbl in [(0.0, "40"), (0.5, "80"), (1.0, "120")]:
        ang = math.radians(150 - frac * 120)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text((cx_l + (r_l - 74) * math.cos(ang) - (bb[2] - bb[0]) / 2,
                 cy_l + (r_l - 74) * math.sin(ang) - (bb[3] - bb[1]) / 2), lbl, fill=warm_white, font=f)
    a_tm = math.radians(86)
    dr.line([cx_l, cy_l + 44, cx_l + 115 * math.cos(a_tm), cy_l + 44 + 115 * math.sin(a_tm)], fill=needle_orange, width=7)
    dr.ellipse([cx_l - 15, cy_l + 29, cx_l + 15, cy_l + 59], fill=(28, 30, 34), outline=(92, 96, 104), width=3)

    # Левое ЖК-окошко температуры и часов W202
    dr.rounded_rectangle([cx_l - 110, cy_l - 18, cx_l + 110, cy_l + 20], radius=6, fill=(32, 22, 8), outline=(82, 80, 74), width=2)
    dr.text((cx_l - 94, cy_l - 13), "+18.5°C  12:35", fill=amber_mb, font=_font(24, bold=True))

    # --- 3. ПРАВЫЙ ДИЗЕЛЬНЫЙ ТАХОМЕТР (0..6 x1000 /min, красная зона 4500..6000!) ---
    cx_t, cy_t, r_t = 1656, 360, 232
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(12, 13, 15), outline=(72, 76, 84), width=7)
    for i in range(61):
        frac = i / 60.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        is_red = (i >= 45)
        col = red_zone if is_red else (warm_white if is_maj else dim_txt)
        r_out = r_t - 18
        r_in = r_out - (28 if is_maj else (16 if is_mid else 9))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else 2)
        if is_maj:
            rt = r_t - 72
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(38, bold=True)
            txt = str(i // 10)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), txt, fill=col, font=f)
    dr.text((cx_t - 56, cy_t - 68), "x1000/min", fill=dim_txt, font=_font(22, bold=True))
    dr.text((cx_t - 42, cy_t + 88), "DIESEL", fill=amber_mb, font=_font(24, bold=True))
    # Стрелка тахометра на холостом ходу CDI (~780 rpm!)
    a_tc = math.radians(135 + (7.8 / 60.0) * 270)
    dr.line([cx_t - 26 * math.cos(a_tc), cy_t - 26 * math.sin(a_tc),
             cx_t + (r_t - 32) * math.cos(a_tc), cy_t + (r_t - 32) * math.sin(a_tc)], fill=needle_orange, width=9)
    dr.ellipse([cx_t - 24, cy_t - 24, cx_t + 24, cy_t + 24], fill=(24, 25, 28), outline=(96, 100, 108), width=4)

    # Пиктограммы контрольных ламп в нижней части панели (спираль свечей накала CDI, ABS, SRS, ближний свет!)
    for idx_i, (ix_p, col_i, lbl_i) in enumerate([
        (250, (255, 165, 20), "GLOW"),
        (360, (255, 170, 24), "ABS"),
        (470, (240, 42, 30),  "SRS"),
        (1580, (46, 215, 86), "LIGHTS"),
        (1710, (255, 170, 24), "ASR"),
    ]):
        dr.rounded_rectangle([ix_p - 44, H - 70, ix_p + 44, H - 28], radius=6, fill=(24, 24, 26), outline=(54, 56, 62), width=2)
        f_i = _font(19, bold=True)
        bb = dr.textbbox((0, 0), lbl_i, font=f_i)
        dr.text((ix_p - (bb[2] - bb[0]) / 2, H - 59), lbl_i, fill=col_i, font=f_i)

    img.save(os.path.join(TEX_DIR, "gauge_cluster_w202.png"))


def gen_audio10_rds():
    """Фирменная штатная магнитола Mercedes-Benz Audio 10 RDS (1-DIN Becker/Alpine)."""
    W, H = 1024, 300
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=14, fill=(26, 28, 32), outline=(66, 70, 78), width=4)

    # Левый поворотный регулятор громкости (окружность-подложка под 3D-крутилку)
    dr.ellipse([48, 82, 168, 202], fill=(18, 20, 24), outline=(88, 92, 100), width=4)
    dr.text((76, 214), "ON / VOL", fill=(185, 188, 194), font=_font(18, bold=True))

    # Надпись MERCEDES-BENZ Audio 10 RDS сверху слева
    dr.text((208, 24), "Mercedes-Benz", fill=(215, 220, 228), font=_font(24, bold=True))
    dr.text((748, 24), "Audio 10 RDS", fill=(235, 178, 72), font=_font(24, bold=True))

    # Слот CD / кассеты сверху по центру
    dr.rounded_rectangle([208, 62, 720, 88], radius=6, fill=(10, 11, 13), outline=(68, 72, 78), width=2)

    # Янтарный ЖК-экран Audio 10 RDS по центру!
    dr.rounded_rectangle([208, 104, 720, 202], radius=8, fill=(40, 26, 8), outline=(92, 84, 70), width=3)
    dr.text((228, 114), "FM 1   102.3 MHz   RDS", fill=(255, 172, 48), font=_font(30, bold=True))
    dr.text((228, 158), "SWR3 STUTTGART  TP  STEREO", fill=(242, 146, 30), font=_font(24, bold=True))

    # 6 кнопок пресетов радиостанций внизу
    for k in range(6):
        bx0 = 208 + k * 86
        dr.rounded_rectangle([bx0, 218, bx0 + 76, 268], radius=6, fill=(36, 38, 44), outline=(74, 78, 86), width=2)
        dr.text((bx0 + 30, 229), str(k + 1), fill=(224, 226, 232), font=_font(24, bold=True))

    # Правая панель кнопок диапазона (FM / AM / CD / SEEK / TONE)
    for row_i, (r_lbl, c_lbl) in enumerate([("FM", "CD"), ("AM", "TP"), ("<<", ">>"), ("TONE", "BAL")]):
        y0 = 76 + row_i * 50
        for ci, txt in enumerate([r_lbl, c_lbl]):
            x0 = 758 + ci * 116
            dr.rounded_rectangle([x0, y0, x0 + 104, y0 + 38], radius=6, fill=(36, 38, 44), outline=(76, 80, 88), width=2)
            f = _font(19, bold=True)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((x0 + 52 - (bb[2] - bb[0]) / 2, y0 + 8), txt, fill=(220, 222, 228), font=f)

    img.save(os.path.join(TEX_DIR, "audio10_rds.png"))


def gen_climate_w202():
    """Классическая 2-зонная панель климата Mercedes W202 с 2 колёсиками температуры (21°C), 2 крутилками и кнопками EC."""
    W, H = 1024, 380
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([10, 10, W - 10, H - 10], radius=18, fill=(24, 26, 30), outline=(66, 70, 78), width=4)

    # Левое и правое прорези под фирменные вертикальные колёсики температуры Mercedes (21°C)
    for cx in [145, W - 145]:
        dr.rounded_rectangle([cx - 38, 42, cx + 38, H - 42], radius=12, fill=(12, 13, 16), outline=(88, 92, 100), width=3)
        # Цветовая шкала вокруг колёсика (красная сверху 26°C, белая 21°C, синяя снизу 16°C!)
        dr.rectangle([cx + 46, 58, cx + 62, 150], fill=(215, 42, 32))
        dr.rectangle([cx + 46, 158, cx + 62, 222], fill=(235, 235, 238))
        dr.rectangle([cx + 46, 230, cx + 62, 320], fill=(32, 118, 228))
        dr.text((cx - 88, 174), "21°C", fill=(245, 212, 120), font=_font(24, bold=True))

    # Центральный блок: 2 круглых регулятора (скорость вентилятора 0..5 слева, распределение потоков справа)
    for cx, lbls in [
        (372, ["0", "1", "2", "3", "4", "5"]),
        (652, ["DEF", "UP", "BI", "LO", "ALL", "MAX"]),
    ]:
        dr.ellipse([cx - 86, 84, cx + 86, 256], fill=(16, 18, 22), outline=(84, 88, 96), width=4)
        for k, lb in enumerate(lbls):
            ang = math.radians(-145 + k * 58)
            tx, ty = cx + 106 * math.cos(ang), 170 + 106 * math.sin(ang)
            f = _font(20, bold=True)
            bb = dr.textbbox((0, 0), lb, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lb, fill=(224, 226, 232), font=f)

    # 3 фирменные кнопки по центру между крутилками (EC, Обогрев стекла, Рециркуляция)
    for iy, (blbl, led_col) in enumerate([("EC", (235, 48, 32)), ("REST", (245, 165, 32)), ("AIR", (42, 185, 92))]):
        y0 = 78 + iy * 76
        dr.rounded_rectangle([476, y0, 548, y0 + 58], radius=8, fill=(34, 36, 42), outline=(82, 86, 94), width=2)
        f = _font(20, bold=True)
        bb = dr.textbbox((0, 0), blbl, font=f)
        dr.text((512 - (bb[2] - bb[0]) / 2, y0 + 10), blbl, fill=(235, 236, 240), font=f)
        dr.ellipse([504, y0 + 40, 520, y0 + 50], fill=led_col)

    img.save(os.path.join(TEX_DIR, "climate_w202.png"))

    # Текстура обода колёсика температуры Mercedes (синий -> белый 21° -> красный)
    wt = Image.new("RGB", (256, 512), (24, 26, 30))
    dt = ImageDraw.Draw(wt)
    dt.rectangle([0, 0, 256, 180], fill=(195, 36, 28))
    dt.rectangle([0, 180, 256, 332], fill=(232, 232, 236))
    dt.rectangle([0, 332, 256, 512], fill=(28, 102, 212))
    dt.text((76, 236), "21°", fill=(18, 20, 24), font=_font(48, bold=True))
    wt.save(os.path.join(TEX_DIR, "temp_wheel_scale.png"))


def gen_w202_switches():
    """Верхний ряд кнопок над климатом W202 (подогрев L, ASR, красная Аварийка, откидывание подголовников, ЦЗ, подогрев R)."""
    W, H = 1024, 160
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    btns = [
        ("SEAT L", (42, 44, 50), (235, 162, 42)),
        ("ASR",    (42, 44, 50), (235, 235, 240)),
        ("HAZARD", (188, 24, 22), (255, 248, 248)),
        ("HEADR",  (42, 44, 50), (235, 235, 240)),
        ("LOCK",   (42, 44, 50), (235, 235, 240)),
        ("SEAT R", (42, 44, 50), (235, 162, 42)),
    ]
    bw = (W - 40) // len(btns)
    for i, (lbl, bgc, fgc) in enumerate(btns):
        x0 = 20 + i * bw + 6
        x1 = 20 + (i + 1) * bw - 6
        dr.rounded_rectangle([x0, 20, x1, H - 20], radius=10, fill=bgc, outline=(84, 88, 96), width=3)
        f = _font(26, bold=True)
        bb = dr.textbbox((0, 0), lbl, font=f)
        dr.text(((x0 + x1) / 2 - (bb[2] - bb[0]) / 2, H / 2 - (bb[3] - bb[1]) / 2 - 2), lbl, fill=fgc, font=f)
    img.save(os.path.join(TEX_DIR, "w202_switches.png"))


def gen_wood_zebrano():
    """Культовое полированное полосатое дерево Mercedes-Benz Zebrano / Wurzelnuss (тёплый янтарный орех с полосами!)."""
    W, H = 1024, 1024
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    xn, yn = x / W, y / H
    # Характерные благородные вертикально-волнистые волокна Zebrano + богатые переливы Wurzelnuss!
    warp = 0.032 * np.sin(yn * 10.0 * math.pi) + 0.016 * np.cos(xn * 18.0 * math.pi + yn * 6.0 * math.pi)
    stripes = np.sin((xn + warp) * 52.0 * math.pi)
    fine = 0.5 + 0.5 * np.sin((xn + warp * 1.4) * 140.0 * math.pi + np.sin(yn * 24.0))
    burl = 0.5 + 0.5 * np.sin(xn * 14.0 * math.pi + np.cos(yn * 12.0 * math.pi) * 2.2)
    grain = np.clip(0.55 * (0.5 + 0.5 * stripes) + 0.25 * fine + 0.20 * burl, 0.0, 1.0)

    # Тёплый насыщенный оттенок Mercedes Zebrano / Wurzelnuss (золотисто-медовый -> тёмный каштан)
    r = np.clip(46 + 128 * (grain ** 0.85), 0, 255)
    g = np.clip(18 + 64 * (grain ** 1.05), 0, 255)
    b = np.clip(6 + 22 * (grain ** 1.25), 0, 255)
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    Image.fromarray(rgb, "RGB").filter(ImageFilter.GaussianBlur(radius=0.7)).save(os.path.join(TEX_DIR, "wood_zebrano.png"))


def gen_license_plate_de():
    """Немецкий еврономер Штутгарта: S C2 097 (Баден-Вюртемберг, TÜV 00) + bump + рамка DriveSim.org."""
    W, H = 2080, 448
    img = Image.new("RGB", (W, H), (242, 244, 246))
    bump = Image.new("L", (W, H), 120)
    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)

    # Чёрная штампованная кайма
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=24, outline=(18, 18, 22), width=18)
    db.rounded_rectangle([14, 14, W - 14, H - 14], radius=24, outline=235, width=18)

    # Синяя европолоса "D" слева
    dr.rectangle([28, 28, 206, H - 28], fill=(16, 62, 168))
    cx_eu, cy_eu, r_eu = 117, 148, 52
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        sx, sy = cx_eu + r_eu * math.cos(a), cy_eu + r_eu * math.sin(a)
        dr.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill=(246, 212, 32))
    dr.text((76, 262), "D", fill=(246, 248, 252), font=_font(132, bold=True))

    f_plate = _font(328, style="plate")
    # S (Штутгарт — родина Mercedes-Benz!)
    dr.text((285, 42), "S", fill=(16, 16, 20), font=f_plate)
    db.text((285, 42), "S", fill=245, font=f_plate)

    # Наклейки TÜV '00' (верхняя оранжево-жёлтая) и герб земли Баден-Вюртемберг / Штутгарт (нижняя)
    # 1) TÜV 00
    dr.ellipse([534, 72, 650, 188], fill=(238, 182, 34), outline=(36, 36, 40), width=5)
    dr.ellipse([560, 98, 624, 162], fill=(242, 244, 246), outline=(28, 28, 32), width=3)
    dr.text((572, 114), "00", fill=(18, 18, 22), font=_font(32, bold=True))
    # 2) Герб Баден-Вюртемберга / Штутгарта
    dr.ellipse([534, 232, 650, 348], fill=(242, 212, 42), outline=(28, 28, 32), width=5)
    dr.rectangle([558, 260, 626, 318], fill=(22, 22, 26))
    dr.rectangle([568, 270, 616, 308], fill=(242, 206, 36))

    # C2 097 (W202 1997!)
    dr.text((720, 42), "C2 097", fill=(16, 16, 20), font=f_plate)
    db.text((720, 42), "C2 097", fill=245, font=f_plate)

    img.save(os.path.join(TEX_DIR, "license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=2.0)).save(os.path.join(TEX_DIR, "license_plate_bump.png"))

    # Нижняя планка рамки номера "DriveSim.org"
    ph = Image.new("RGB", (1600, 112), (24, 25, 28))
    dp = ImageDraw.Draw(ph)
    fp = _font(64, style="black")
    txt = "DriveSim.org"
    bb = dp.textbbox((0, 0), txt, font=fp)
    dp.text(((1600 - (bb[2] - bb[0])) / 2, (112 - (bb[3] - bb[1])) / 2 - 4), txt, fill=(242, 245, 250), font=fp)
    ph.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_drivesim_decal_and_roof_sign():
    """Прозрачная виниловая надпись 'DriveSim.org' + крышный световой короб 'Driving School'."""
    W, H = 2048, 512
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f_big = _font(264, style="black")
    t1, t2 = "DriveSim", ".org"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    tot_w = (b1[2] - b1[0]) + (b2[2] - b2[0])
    x0 = (W - tot_w) / 2
    y0 = (H - (b1[3] - b1[1])) / 2 - 30
    dr.text((x0, y0), t1, fill=(14, 52, 132, 255), font=f_big)
    dr.text((x0 + (b1[2] - b1[0]) + 4, y0), t2, fill=(214, 34, 30, 255), font=f_big)
    # Аккуратная фирменная полоса снизу
    dr.rounded_rectangle([x0, y0 + 275, x0 + tot_w, y0 + 298], radius=8, fill=(14, 52, 132, 255))
    img.save(os.path.join(TEX_DIR, "drivesim_decal.png"))

    # Крышный короб автошколы "Driving School"
    WS, HS = 2048, 440
    sign = Image.new("RGB", (WS, HS), (246, 248, 252))
    ds = ImageDraw.Draw(sign)
    ds.rounded_rectangle([18, 18, WS - 18, HS - 18], radius=28, outline=(14, 52, 132), width=22)
    f_s = _font(210, style="black")
    stxt = "Driving School"
    bs = ds.textbbox((0, 0), stxt, font=f_s)
    ds.text(((WS - (bs[2] - bs[0])) / 2, (HS - (bs[3] - bs[1])) / 2 - 16), stxt, fill=(14, 52, 132), font=f_s)
    sign.save(os.path.join(TEX_DIR, "driving_school_sign.png"))


def gen_optic_bumps():
    """
    1. headlight_fluted_bump.png — классическое вертикальное рифление стекла фар Mercedes W202;
    2. taillight_mopf_rib_bump.png — выразительные горизонтальные рёбра-канавки задних фонарей W202 Mopf (фото 03!).
    """
    W, H = 512, 512
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    # Вертикальные оптические полосы рифлёного стекла W202
    flutes = 0.5 + 0.5 * np.sin((x / W) * 44.0 * 2.0 * math.pi)
    micro = 0.5 + 0.5 * np.sin((y / H) * 28.0 * 2.0 * math.pi)
    h_hl = np.clip((0.75 * flutes + 0.25 * micro) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(h_hl, "L").save(os.path.join(TEX_DIR, "headlight_fluted_bump.png"))

    # Горизонтальные выразительные рёбра-волны фонарей W202 Mopf + вертикальная призма
    ribs = 0.5 + 0.5 * np.sin((y / H) * 16.0 * 2.0 * math.pi)
    prism = 0.5 + 0.5 * np.sin((x / W) * 48.0 * 2.0 * math.pi)
    h_tl = np.clip((0.78 * ribs + 0.22 * prism) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(h_tl, "L").save(os.path.join(TEX_DIR, "taillight_mopf_rib_bump.png"))


def gen_om611_cover_cdi():
    """Характерная чёрная крышка двигателя OM 611: 'MERCEDES-BENZ · CDI 16V' с серебристыми полосами."""
    W, H = 1024, 1536
    img = Image.new("RGB", (W, H), (26, 28, 32))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([24, 24, W - 24, H - 24], radius=48, fill=(30, 32, 37), outline=(66, 70, 78), width=8)
    # Характерные продольные рельефные каналы крышки OM 611 CDI
    for x_r in [120, 220, 804, 904]:
        dr.rounded_rectangle([x_r - 18, 96, x_r + 18, H - 96], radius=14, fill=(44, 47, 54), outline=(72, 76, 84), width=3)

    # Центральная серебристая полоса с надписями MERCEDES-BENZ и CDI 16V
    dr.rounded_rectangle([278, 120, 746, H - 120], radius=24, fill=(22, 24, 28), outline=(146, 152, 162), width=6)

    # Логотип-звезда в кольце (плоская подложка под 3D-звезду!)
    cx, cy, r_st = W // 2, 410, 126
    dr.ellipse([cx - r_st, cy - r_st, cx + r_st, cy + r_st], outline=(224, 228, 236), width=14)
    for k in range(3):
        a = math.radians(-90 + k * 120)
        dr.line([cx, cy, cx + (r_st - 10) * math.cos(a), cy + (r_st - 10) * math.sin(a)], fill=(224, 228, 236), width=16)

    f_mb = _font(54, bold=True)
    txt1 = "MERCEDES-BENZ"
    b1 = dr.textbbox((0, 0), txt1, font=f_mb)
    dr.text(((W - (b1[2] - b1[0])) / 2, 620), txt1, fill=(226, 230, 238), font=f_mb)

    f_cdi = _font(118, style="black")
    txt2 = "CDI 16V"
    b2 = dr.textbbox((0, 0), txt2, font=f_cdi)
    dr.text(((W - (b2[2] - b2[0])) / 2, 740), txt2, fill=(238, 242, 248), font=f_cdi)

    f_sub = _font(48, bold=True)
    txt3 = "C 220 · OM 611"
    b3 = dr.textbbox((0, 0), txt3, font=f_sub)
    dr.text(((W - (b3[2] - b3[0])) / 2, 920), txt3, fill=(186, 192, 202), font=f_sub)

    dr.rounded_rectangle([326, 1028, 698, 1044], radius=6, fill=(214, 34, 30))
    txt4 = "COMMON RAIL TURBODIESEL"
    f_cr = _font(28, bold=True)
    b4 = dr.textbbox((0, 0), txt4, font=f_cr)
    dr.text(((W - (b4[2] - b4[0])) / 2, 1074), txt4, fill=(176, 182, 192), font=f_cr)

    img.save(os.path.join(TEX_DIR, "om611_cover_cdi.png"))


def gen_surface_details():
    """Тормозной диск (радиальные риски), зерно кожи и классическая ткань W202 Classic/Elegance."""
    # 1. Тормозной диск
    W = 512
    y, x = np.mgrid[-W // 2:W // 2, -W // 2:W // 2].astype(np.float32)
    r = np.hypot(x, y)
    rings = 0.5 + 0.5 * np.sin(r * 1.45)
    val = np.clip(148 + 44 * rings, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([val, val, np.clip(val + 6, 0, 255)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )

    # 2. Зерно кожи
    rng = np.random.default_rng(202)
    n = rng.normal(128, 28, (512, 512)).clip(0, 255).astype(np.uint8)
    Image.fromarray(n, "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "leather_grain_bump.png")
    )

    # 3. Классическая фактурная ткань Mercedes W202 (тонкая диагональная рогожка Quarz)
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32)
    pat = 0.5 + 0.5 * np.sin((xx + yy) * 0.55) * np.cos((xx - yy) * 0.35)
    r_f = np.clip(142 + 24 * pat, 0, 255).astype(np.uint8)
    g_f = np.clip(136 + 22 * pat, 0, 255).astype(np.uint8)
    b_f = np.clip(126 + 20 * pat, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([r_f, g_f, b_f], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "w202_fabric_tex.png")
    )


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_mb_rosette()
    gen_gauge_cluster_w202()
    gen_audio10_rds()
    gen_climate_w202()
    gen_w202_switches()
    gen_wood_zebrano()
    gen_license_plate_de()
    gen_drivesim_decal_and_roof_sign()
    gen_optic_bumps()
    gen_om611_cover_cdi()
    gen_surface_details()
    files = sorted(os.listdir(TEX_DIR))
    print(f"[TEXTURES] Generated {len(files)} Mercedes-Benz W202 textures in {TEX_DIR}:")
    for fn in files:
        print(f"  - {fn} ({os.path.getsize(os.path.join(TEX_DIR, fn)) // 1024} KB)")


if __name__ == "__main__":
    main()
