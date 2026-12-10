# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур высокого разрешения (PIL + NumPy) для классического
европейского дорожного мотоцикла 650cc (`generic_motorcycle`, DriveSim Moto DS-650):
- 2 круглых классических циферблата: спидометр `0..220 km/h` и тахометр `0..11000 rpm` (`DS-650`);
- центральный блок контрольных ламп с яркой зелёной `N` (NEUTRAL), дальним светом, маслом и поворотниками;
- фирменная боковая деколь топливного бака `DriveSim.org · DS-650` с синей полосой;
- деколь хвоста и боковин `DS-650 · 650 TWIN`;
- аутентичный немецкий квадратный мото-номер `DS` / `M 650` (синяя полоса EU `D`, 12 звёзд, TÜV и герб) + bump-карта тиснения;
- учебная табличка `Driving School` для хвоста/багажника;
- табличка крышки ГБЦ `DRIVESIM MOTO · DOHC 8V`, круглая крышка картера `DS-650`, этикетка АКБ `12V 12Ah AGM`;
- текстурированная чёрная мото-кожа сиденья со строчкой, соты радиатора, призмы фонаря и рифление фары.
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


def gen_moto_gauges():
    """Генерирует спидометр (0..220 km/h), тахометр (0..11000 rpm) и панель контрольных ламп (зелёная N!)."""
    # --- 1. СПИДОМЕТР 0..220 km/h ---
    S = 1024
    cx, cy = S // 2, S // 2
    img = Image.new("RGB", (S, S), (12, 14, 18))
    dr = ImageDraw.Draw(img)
    dr.ellipse([18, 18, S - 18, S - 18], fill=(16, 19, 24), outline=(140, 148, 160), width=14)
    dr.ellipse([44, 44, S - 44, S - 44], fill=(14, 17, 22), outline=(56, 62, 72), width=6)

    # Дуга голубовато-белой подсветки по внешнему краю
    for step_km in range(0, 225, 5):
        frac = step_km / 220.0
        ang = math.radians(135.0 + frac * 270.0)
        is_maj = (step_km % 20 == 0)
        is_mid = (step_km % 10 == 0)
        r_out = 434
        r_in = 372 if is_maj else (392 if is_mid else 408)
        col = (242, 246, 252) if is_maj else ((192, 202, 214) if is_mid else (128, 138, 152))
        w = 10 if is_maj else (6 if is_mid else 4)
        dr.line([cx + r_in * math.cos(ang), cy + r_in * math.sin(ang),
                 cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)], fill=col, width=w)
        if is_maj:
            r_txt = 314
            tx, ty = cx + r_txt * math.cos(ang), cy + r_txt * math.sin(ang)
            f = _font(54, style="black")
            txt = str(step_km)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2.0 - bb[0], ty - (bb[3] - bb[1]) / 2.0 - bb[1]),
                    txt, fill=(242, 246, 252), font=f)

    # Внутренняя шкала mph (голубоватая, классический европейско-международный стиль)
    for mph in range(0, 140, 20):
        frac = (mph * 1.60934) / 220.0
        if frac > 1.0:
            continue
        ang = math.radians(135.0 + frac * 270.0)
        tx, ty = cx + 232 * math.cos(ang), cy + 232 * math.sin(ang)
        f = _font(28, bold=True)
        txt = str(mph)
        bb = dr.textbbox((0, 0), txt, font=f)
        dr.text((tx - (bb[2] - bb[0]) / 2.0 - bb[0], ty - (bb[3] - bb[1]) / 2.0 - bb[1]),
                txt, fill=(72, 148, 232), font=f)

    # Окошко одометра и суточного пробега
    dr.rounded_rectangle([cx - 120, cy - 150, cx + 120, cy - 92], radius=8, fill=(8, 10, 12), outline=(88, 96, 108), width=4)
    dr.text((cx - 98, cy - 142), "014820", fill=(236, 240, 244), font=_font(44, bold=True))
    dr.rounded_rectangle([cx - 96, cy + 124, cx + 96, cy + 178], radius=8, fill=(8, 10, 12), outline=(88, 96, 108), width=4)
    dr.text((cx - 72, cy + 131), "142.6", fill=(242, 206, 82), font=_font(40, bold=True))

    f_lbl = _font(42, bold=True)
    bb_km = dr.textbbox((0, 0), "km/h", font=f_lbl)
    dr.text((cx - (bb_km[2] - bb_km[0]) / 2.0, cy + 64), "km/h", fill=(208, 216, 226), font=f_lbl)
    f_sub = _font(28, style="black")
    bb_ds = dr.textbbox((0, 0), "DRIVESIM MOTO", font=f_sub)
    dr.text((cx - (bb_ds[2] - bb_ds[0]) / 2.0, cy + 206), "DRIVESIM MOTO", fill=(68, 148, 238), font=f_sub)

    # Оранжево-красная стрелка на 0 km/h (на упоре)
    ang_n = math.radians(136.0)
    dr.line([cx - 56 * math.cos(ang_n), cy - 56 * math.sin(ang_n),
             cx + 388 * math.cos(ang_n), cy + 388 * math.sin(ang_n)], fill=(252, 68, 24), width=18)
    dr.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(32, 36, 42), outline=(176, 184, 196), width=8)
    dr.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(168, 176, 188))
    img.save(os.path.join(TEX_DIR, "moto_speedometer.png"))

    # --- 2. ТАХОМЕТР 0..11000 rpm (КРАСНАЯ ЗОНА 9..11k, DS-650) ---
    imt = Image.new("RGB", (S, S), (12, 14, 18))
    dt = ImageDraw.Draw(imt)
    dt.ellipse([18, 18, S - 18, S - 18], fill=(16, 19, 24), outline=(140, 148, 160), width=14)
    dt.ellipse([44, 44, S - 44, S - 44], fill=(14, 17, 22), outline=(56, 62, 72), width=6)

    # Красная зона 9..11 x1000 rpm
    for deg_i in range(0, 160):
        frac = (9.0 + 2.0 * (deg_i / 159.0)) / 11.0
        ang = math.radians(135.0 + frac * 270.0)
        dt.line([cx + 394 * math.cos(ang), cy + 394 * math.sin(ang),
                 cx + 436 * math.cos(ang), cy + 436 * math.sin(ang)], fill=(230, 32, 26), width=10)

    for step in range(0, 23):
        val = step * 0.5  # 0.0 .. 11.0
        frac = val / 11.0
        ang = math.radians(135.0 + frac * 270.0)
        is_maj = (step % 2 == 0)
        in_red = (val >= 9.0)
        r_out = 434
        r_in = 368 if is_maj else 396
        col = (242, 42, 34) if in_red else ((242, 246, 252) if is_maj else (172, 180, 194))
        dt.line([cx + r_in * math.cos(ang), cy + r_in * math.sin(ang),
                 cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)], fill=col, width=11 if is_maj else 6)
        if is_maj:
            r_txt = 310
            tx, ty = cx + r_txt * math.cos(ang), cy + r_txt * math.sin(ang)
            f = _font(62, style="black")
            txt = str(int(val))
            bb = dt.textbbox((0, 0), txt, font=f)
            dt.text((tx - (bb[2] - bb[0]) / 2.0 - bb[0], ty - (bb[3] - bb[1]) / 2.0 - bb[1]),
                    txt, fill=(242, 46, 36) if in_red else (244, 248, 252), font=f)

    f_rpm = _font(36, bold=True)
    bb_r = dt.textbbox((0, 0), "x1000 r/min", font=f_rpm)
    dt.text((cx - (bb_r[2] - bb_r[0]) / 2.0, cy + 72), "x1000 r/min", fill=(196, 204, 216), font=f_rpm)

    # Фирменная надпись DS-650 + индикатор температуры ОЖ внизу тахометра
    f_m = _font(54, style="black")
    bb_m = dt.textbbox((0, 0), "DS-650", font=f_m)
    dt.text((cx - (bb_m[2] - bb_m[0]) / 2.0, cy + 148), "DS-650", fill=(68, 152, 244), font=f_m)
    f_t = _font(30, bold=True)
    bb_t = dt.textbbox((0, 0), "TWIN DOHC", font=f_t)
    dt.text((cx - (bb_t[2] - bb_t[0]) / 2.0, cy - 148), "TWIN DOHC", fill=(166, 176, 190), font=f_t)

    # Стрелка на оборотах холостого хода (~1350 rpm)
    ang_t = math.radians(135.0 + (1.35 / 11.0) * 270.0)
    dt.line([cx - 56 * math.cos(ang_t), cy - 56 * math.sin(ang_t),
             cx + 388 * math.cos(ang_t), cy + 388 * math.sin(ang_t)], fill=(252, 68, 24), width=18)
    dt.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(32, 36, 42), outline=(176, 184, 196), width=8)
    dt.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(168, 176, 188))
    imt.save(os.path.join(TEX_DIR, "moto_tachometer.png"))

    # --- 3. ПАНЕЛЬ КОНТРОЛЬНЫХ ЛАМП (ЗЕЛЁНАЯ N NEUTRAL В ЦЕНТРЕ!) ---
    Wi, Hi = 1024, 340
    imi = Image.new("RGB", (Wi, Hi), (16, 18, 22))
    di = ImageDraw.Draw(imi)
    di.rounded_rectangle([10, 10, Wi - 10, Hi - 10], radius=34, fill=(20, 23, 28), outline=(108, 114, 126), width=8)

    lamps = [
        (132, "◄",    (38, 196, 78),  False),
        (312, "OIL",  (228, 36, 32),  False),
        (512, "N",    (36, 246, 92),  True),   # ЯРКАЯ ЗЕЛЁНАЯ ЛАМПА NEUTRAL!
        (712, "HIGH", (42, 132, 248), False),
        (892, "►",    (38, 196, 78),  False),
    ]
    for lx, txt, col, active in lamps:
        box = [lx - 78, 52, lx + 78, Hi - 52]
        if active:
            di.rounded_rectangle([lx - 86, 40, lx + 86, Hi - 40], radius=24, fill=(14, 96, 34), outline=(72, 255, 124), width=10)
            f = _font(154, style="black")
            bb = di.textbbox((0, 0), txt, font=f)
            di.text((lx - (bb[2] - bb[0]) / 2.0 - bb[0], Hi / 2.0 - (bb[3] - bb[1]) / 2.0 - bb[1] - 4),
                    txt, fill=(180, 255, 196), font=f)
        else:
            di.rounded_rectangle(box, radius=18, fill=(12, 14, 18), outline=col, width=6)
            f = _font(54 if len(txt) > 1 else 90, style="black")
            bb = di.textbbox((0, 0), txt, font=f)
            di.text((lx - (bb[2] - bb[0]) / 2.0 - bb[0], Hi / 2.0 - (bb[3] - bb[1]) / 2.0 - bb[1] - 2),
                    txt, fill=col, font=f)
    imi.save(os.path.join(TEX_DIR, "moto_indicator_bar.png"))


def gen_branding_and_plate():
    """Деколи бака DriveSim.org, хвоста DS-650, табличка Driving School и немецкий мото-номер DS M 650."""
    # 1. Боковая деколь топливного бака: синяя полоса DriveSim + чёткая надпись DriveSim.org
    W, H = 1600, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # Основная синяя гоночно-учебная полоса DriveSim + тонкая нижняя акцентирующая линия
    dr.rounded_rectangle([24, 58, W - 24, 276], radius=22, fill=(14, 68, 152, 252))
    dr.rounded_rectangle([24, 298, W - 24, 336], radius=10, fill=(28, 114, 214, 248))
    dr.rounded_rectangle([24, 34, W - 24, 46], radius=5, fill=(28, 114, 214, 235))
    f_main = _font(148, style="black")
    t_main = "DriveSim.org"
    bb = dr.textbbox((0, 0), t_main, font=f_main)
    dr.text(((W - (bb[2] - bb[0])) / 2.0 - bb[0], 166 - (bb[3] - bb[1]) / 2.0 - bb[1]),
            t_main, fill=(248, 250, 254, 255), font=f_main)
    f_sub = _font(52, bold=True)
    t_sub = "MOTO  ·  DS-650  ·  650cc TWIN"
    bbs = dr.textbbox((0, 0), t_sub, font=f_sub)
    dr.text(((W - (bbs[2] - bbs[0])) / 2.0 - bbs[0], 350), t_sub, fill=(14, 62, 138, 255), font=f_sub)
    img.save(os.path.join(TEX_DIR, "moto_tank_decal.png"))

    # 2. Деколь хвоста / боковины: DS-650
    Wt, Ht = 1200, 320
    imt = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    dt = ImageDraw.Draw(imt)
    dt.polygon([(30, 56), (Wt - 80, 56), (Wt - 26, 224), (84, 224)], fill=(14, 68, 152, 250))
    dt.polygon([(84, 238), (Wt - 26, 238), (Wt - 16, 266), (94, 266)], fill=(42, 128, 226, 245))
    fm = _font(128, style="black")
    tm = "DS-650"
    bm = dt.textbbox((0, 0), tm, font=fm)
    dt.text(((Wt - (bm[2] - bm[0])) / 2.0 - bm[0], 140 - (bm[3] - bm[1]) / 2.0 - bm[1]),
            tm, fill=(248, 250, 254, 255), font=fm)
    imt.save(os.path.join(TEX_DIR, "moto_tail_decal.png"))

    # 3. Учебная табличка "Driving School" на хвост/багажник
    Ws, Hs = 1400, 300
    simg = Image.new("RGB", (Ws, Hs), (248, 250, 253))
    ds = ImageDraw.Draw(simg)
    ds.rounded_rectangle([12, 12, Ws - 12, Hs - 12], radius=22, fill=(250, 251, 254), outline=(14, 56, 134), width=14)
    f_ds = _font(176, style="black")
    txt_ds = "Driving School"
    bb_ds = ds.textbbox((0, 0), txt_ds, font=f_ds)
    ds.text(((Ws - (bb_ds[2] - bb_ds[0])) / 2.0 - bb_ds[0], (Hs - (bb_ds[3] - bb_ds[1])) / 2.0 - bb_ds[1]),
            txt_ds, fill=(12, 48, 120), font=f_ds)
    simg.save(os.path.join(TEX_DIR, "moto_driving_school_sign.png"))

    # 4. АУТЕНТИЧНЫЙ НЕМЕЦКИЙ КВАДРАТНЫЙ МОТО-НОМЕР (180x200 мм): "DS" / "M 650"
    Wp, Hp = 900, 1000
    imp = Image.new("RGB", (Wp, Hp), (236, 238, 242))
    bump = Image.new("L", (Wp, Hp), 112)

    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.42) * np.sin((xx - yy) * 0.42)) * 4.0
    imp = Image.fromarray(np.clip(np.array(imp, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8), "RGB")

    dp = ImageDraw.Draw(imp)
    db = ImageDraw.Draw(bump)

    # Наружный штампованный кант и чёрная рамка
    dp.rounded_rectangle([8, 8, Wp - 8, Hp - 8], radius=34, fill=None, outline=(190, 194, 200), width=8)
    dp.rounded_rectangle([20, 20, Wp - 20, Hp - 20], radius=28, fill=None, outline=(16, 17, 19), width=20)
    db.rounded_rectangle([20, 20, Wp - 20, Hp - 20], radius=28, fill=None, outline=248, width=24)

    # Левая синяя европолоса (верхняя левая четверть стандартного немецкого Kraftradkennzeichen!)
    dp.rounded_rectangle([32, 32, 224, 520], radius=14, fill=(14, 52, 148))
    cx_e, cy_e, r_e = 128, 168, 54
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        sx, sy = cx_e + r_e * math.cos(ang), cy_e + r_e * math.sin(ang)
        pts_st = []
        for k in range(10):
            rk = 10.0 if k % 2 == 0 else 4.2
            ak = math.radians(k * 36 - 90)
            pts_st.append((sx + rk * math.cos(ak), sy + rk * math.sin(ak)))
        dp.polygon(pts_st, fill=(248, 208, 30))
    f_d = _font(148, style="plate")
    bb_d = dp.textbbox((0, 0), "D", font=f_d)
    dx_d = 128 - (bb_d[2] - bb_d[0]) / 2.0 - bb_d[0]
    dp.text((dx_d, 292), "D", fill=(248, 250, 254), font=f_d)
    db.text((dx_d, 292), "D", fill=228, font=f_d)

    # Верхняя строка: DS
    f_top = _font(320, style="plate")
    f_bot = _font(310, style="plate")

    def embossed(x_pos, y_pos, txt, fnt):
        dp.text((x_pos, y_pos + 4), txt, fill=(154, 158, 164), font=fnt)
        dp.text((x_pos, y_pos), txt, fill=(14, 15, 18), font=fnt)
        db.text((x_pos, y_pos), txt, fill=252, font=fnt)

    bb_top = dp.textbbox((0, 0), "DS", font=f_top)
    embossed(278, 224 - (bb_top[3] - bb_top[1]) / 2.0 - bb_top[1], "DS", f_top)

    # Печати справа от DS (верхняя TÜV 28, нижняя Zulassung)
    tx, ty, tr = 746, 156, 62
    dp.ellipse([tx - tr - 4, ty - tr - 4, tx + tr + 4, ty + tr + 4], fill=(246, 248, 250), outline=(136, 140, 148), width=3)
    dp.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(232, 168, 36), outline=(28, 30, 34), width=5)
    dp.pieslice([tx - tr + 4, ty - tr + 4, tx + tr - 4, ty + tr - 4], start=240, end=300, fill=(24, 24, 28))
    for k in range(12):
        ak = math.radians(k * 30)
        dp.line([(tx + 30 * math.cos(ak), ty + 30 * math.sin(ak)),
                 (tx + (tr - 5) * math.cos(ak), ty + (tr - 5) * math.sin(ak))], fill=(40, 40, 44), width=3)
    dp.ellipse([tx - 28, ty - 28, tx + 28, ty + 28], fill=(244, 190, 62), outline=(30, 30, 34), width=3)
    dp.text((tx - 21, ty - 20), "28", fill=(18, 18, 20), font=_font(34, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=180)

    gx, gy, gr = 746, 356, 68
    dp.ellipse([gx - gr - 4, gy - gr - 4, gx + gr + 4, gy + gr + 4], fill=(246, 248, 250), outline=(136, 140, 148), width=3)
    dp.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 246), outline=(30, 32, 36), width=6)
    dp.ellipse([gx - gr + 12, gy - gr + 12, gx + gr - 12, gy + gr - 12], outline=(48, 52, 58), width=3)
    shield = [(gx - 30, gy - 30), (gx + 30, gy - 30), (gx + 30, gy + 8), (gx, gy + 40), (gx - 30, gy + 8)]
    dp.polygon(shield, fill=(16, 74, 168), outline=(22, 24, 28))
    dp.polygon([(gx - 18, gy - 8), (gx + 18, gy - 8), (gx, gy + 24)], fill=(246, 248, 252))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    # Нижняя строка во всю ширину: M 650
    bb_bot = dp.textbbox((0, 0), "M 650", font=f_bot)
    x_bot = (Wp - (bb_bot[2] - bb_bot[0])) / 2.0 - bb_bot[0]
    y_bot = 746 - (bb_bot[3] - bb_bot[1]) / 2.0 - bb_bot[1]
    embossed(x_bot, y_bot, "M 650", f_bot)

    imp.save(os.path.join(TEX_DIR, "moto_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=2.0)).save(os.path.join(TEX_DIR, "moto_plate_de_bump.png"))

    # 5. Крышка ГБЦ: DRIVESIM MOTO · DOHC 8V · 650
    We, He = 1024, 384
    ime = Image.new("RGB", (We, He), (44, 48, 54))
    dre = ImageDraw.Draw(ime)
    dre.rounded_rectangle([18, 18, We - 18, He - 18], radius=26, fill=(52, 56, 62), outline=(186, 192, 202), width=8)
    for ry in (70, 314):
        dre.line([56, ry, We - 56, ry], fill=(138, 146, 158), width=7)
    fe1 = _font(74, style="black")
    fe2 = _font(44, bold=True)
    te1 = "DOHC 8V · DS-650"
    te2 = "DRIVESIM MOTO · 650cc TWIN"
    b1 = dre.textbbox((0, 0), te1, font=fe1)
    b2 = dre.textbbox((0, 0), te2, font=fe2)
    dre.text(((We - (b1[2] - b1[0])) / 2.0, 108), te1, fill=(236, 242, 250), font=fe1)
    dre.text(((We - (b2[2] - b2[0])) / 2.0, 218), te2, fill=(84, 162, 248), font=fe2)
    ime.save(os.path.join(TEX_DIR, "moto_valve_cover.png"))

    # 6. Круглая эмблема на боковые крышки картера (генератор / сцепление)
    Sc = 512
    imc = Image.new("RGB", (Sc, Sc), (36, 39, 44))
    dc = ImageDraw.Draw(imc)
    dc.ellipse([16, 16, Sc - 16, Sc - 16], fill=(42, 46, 52), outline=(196, 202, 212), width=14)
    dc.ellipse([48, 48, Sc - 48, Sc - 48], fill=(32, 35, 40), outline=(92, 102, 118), width=6)
    fc1 = _font(86, style="black")
    fc2 = _font(40, bold=True)
    bc1 = dc.textbbox((0, 0), "DS-650", font=fc1)
    bc2 = dc.textbbox((0, 0), "6-SPEED", font=fc2)
    dc.text(((Sc - (bc1[2] - bc1[0])) / 2.0 - bc1[0], 178), "DS-650", fill=(236, 240, 248), font=fc1)
    dc.text(((Sc - (bc2[2] - bc2[0])) / 2.0 - bc2[0], 290), "6-SPEED", fill=(78, 158, 244), font=fc2)
    imc.save(os.path.join(TEX_DIR, "moto_engine_badge.png"))

    # 7. Этикетка АКБ 12V 12Ah AGM в подседельном отсеке
    Wb, Hb = 768, 384
    imb = Image.new("RGB", (Wb, Hb), (24, 26, 30))
    dbat = ImageDraw.Draw(imb)
    dbat.rectangle([16, 16, Wb - 16, Hb - 16], fill=(28, 32, 38), outline=(212, 218, 228), width=6)
    dbat.rectangle([22, 22, Wb - 22, 116], fill=(16, 74, 162))
    dbat.text((46, 40), "DRIVESIM MOTO · AGM", fill=(248, 250, 254), font=_font(54, style="black"))
    dbat.text((46, 148), "YTX12-BS  ·  12V  12Ah  200CCA", fill=(244, 202, 42), font=_font(40, bold=True))
    dbat.text((46, 224), "SEALED LEAD-ACID  ·  DO NOT OPEN", fill=(214, 220, 230), font=_font(30, bold=True))
    dbat.rounded_rectangle([46, 286, 230, 344], radius=8, fill=(210, 32, 28))
    dbat.text((66, 296), "+ POS (RED)", fill=(252, 252, 252), font=_font(28, bold=True))
    dbat.rounded_rectangle([260, 286, 456, 344], radius=8, fill=(44, 48, 56), outline=(180, 186, 196), width=3)
    dbat.text((278, 296), "- NEG (BLK)", fill=(236, 240, 246), font=_font(28, bold=True))
    imb.save(os.path.join(TEX_DIR, "moto_battery_label.png"))


def gen_surface_bumps():
    """Кожа сиденья со строчкой, протектор шин, соты радиатора и оптика."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(650)

    # 1. Текстурированная чёрная мото-кожа сиденья с тонкой контрастной строчкой
    pebble = (
        0.5
        + 0.25 * np.sin(xx * 0.52 + 1.2 * np.sin(yy * 0.14))
        + 0.25 * np.cos(yy * 0.52 + 1.2 * np.cos(xx * 0.14))
        + rng.normal(0, 0.08, (W, W))
    )
    pebble = np.clip(pebble, 0.0, 1.0)
    seat_rgb = np.zeros((W, W, 3), dtype=np.uint8)
    seat_rgb[..., 0] = np.clip(22 + 16 * pebble, 12, 46).astype(np.uint8)
    seat_rgb[..., 1] = np.clip(23 + 16 * pebble, 13, 48).astype(np.uint8)
    seat_rgb[..., 2] = np.clip(26 + 18 * pebble, 15, 52).astype(np.uint8)
    # Аккуратная тонкая декоративная строчка вдоль краёв сиденья (не растягивается!)
    for sx in (76, W - 76):
        dash = ((yy // 10).astype(int) % 2 == 0)
        mask = (np.abs(xx - sx) < 1.1) & dash
        seat_rgb[mask] = (118, 152, 198)
    Image.fromarray(seat_rgb, "RGB").save(os.path.join(TEX_DIR, "moto_seat_leather.png"))
    Image.fromarray(np.clip(pebble * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "moto_seat_bump.png")
    )

    # 2. Рифление стекла круглой фары (классические вертикально-линзовые грани)
    flute = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 24.0)
    Image.fromarray(np.clip(flute * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )

    # 3. Призмы рубинового заднего фонаря и поворотников
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 34.0) * np.sin(yy / W * 2.0 * math.pi * 34.0)
    Image.fromarray(np.clip(prisms * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # 4. Соты радиатора охлаждения
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 40.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 88.0)
    Image.fromarray(np.clip((0.58 * rows + 0.42 * fins) * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "radiator_fins_bump.png")
    )

    # 5. Bump-карта дорожного мото-протектора (ёлочка + водоотводные канавки!)
    Wt, Ht = 1024, 512
    yt, xt = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    u = xt / Wt  # вдоль окружности шины (0..1)
    v = yt / Ht - 0.5  # поперёк профиля (-0.5..+0.5)
    tread = np.ones((Ht, Wt), dtype=np.float32)
    # Центральная канавка
    tread = np.where(np.abs(v) < 0.016, 0.15, tread)
    # Косые дренажные канавки ёлочкой (22 повтора по окружности)
    phase = (u * 22.0 + np.abs(v) * 2.6) % 1.0
    groove1 = (np.abs(phase - 0.35) < 0.065) & (np.abs(v) > 0.03) & (np.abs(v) < 0.41)
    phase2 = (u * 22.0 + 0.5 + np.abs(v) * 2.0) % 1.0
    groove2 = (np.abs(phase2 - 0.35) < 0.05) & (np.abs(v) > 0.14) & (np.abs(v) < 0.38)
    tread = np.where(groove1 | groove2, 0.12, tread)
    img_tr = Image.fromarray(np.clip(tread * 255.0, 0, 255).astype(np.uint8), "L")
    img_tr.filter(ImageFilter.GaussianBlur(radius=1.2)).save(os.path.join(TEX_DIR, "moto_tire_tread_bump.png"))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_moto_gauges()
    gen_branding_and_plate()
    gen_surface_bumps()
    print(f"[textures] Generated all DriveSim Moto DS-650 textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
