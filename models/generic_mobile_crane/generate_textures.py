# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур высокого разрешения (PIL + NumPy)
для 3-осного вездеходного телескопического автокрана 6×6 (50 т, `generic_mobile_crane`)
в нейтральном фирменном окрасе DriveSim Heavy:
- чистый белый + кобальтово-синий + графитово-серый + красно-белая штриховка (БЕЗ жёлтого!);
- немецкий госномер DS • CR 500 + карта тиснения + рамка DriveSim.org · Heavy;
- красно-белая диагональная предупредительная штриховка (бамперы, аутригеры, противовес, крюкоблок);
- фирменные деколи "DriveSim.org · DriveSim Heavy 50t" на стрелу, башню и шасси;
- табличка на крышу нижней кабины "Driving School";
- приборка нижней кабины 6×6 (индикация 3 осей, блокировок дифференциалов, аутригеров);
- дисплей ограничителя грузоподъёмности LIC/LMI верхней кабины ("50t · RADIUS 6.5m");
- крышка ГБЦ дизеля "DRIVESIM HEAVY 10.5L I6 TURBO DIESEL", ткань кресел, рифлёный металл, стальной трос, оптика.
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


def gen_license_plate():
    """Немецкий номерной знак DS • CR 500 (белый световозвращающий, чёрные тисненые символы) + рамка."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (242, 244, 246))
    bump = Image.new("L", (W, H), 110)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.45) * np.sin((xx - yy) * 0.45)) * 3.5
    arr = np.clip(np.array(img, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)

    col_blk = (16, 18, 22)
    col_hi = (115, 120, 128)

    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, fill=None, outline=(196, 200, 204), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=col_blk, width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=245, width=18)

    # Синяя европолоса D с 12 звёздами
    dr.rounded_rectangle([20, 20, 158, H - 20], radius=10, fill=(14, 52, 152))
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

    def draw_embossed(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=col_hi, font=f_main)
        dr.text((x_pos, y_pos), text, fill=col_blk, font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "CR 500", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed(205, y_txt, "DS")
    draw_embossed(615, y_txt, "CR 500")

    # Наклейка TÜV (синяя 27) и печать округа
    tx, ty, tr = 528, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(42, 118, 208), outline=(28, 30, 34), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(20, 22, 26))
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(240, 244, 248), outline=(28, 30, 34), width=2)
    dr.text((tx - 13, ty - 12), "27", fill=(18, 18, 22), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    gx, gy, gr = 528, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(18, 56, 144), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(22, 74, 178), outline=(14, 30, 70))
    dr.line([gx - 10, gy - 4, gx + 10, gy - 4], fill=(242, 244, 248), width=5)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "crane_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "crane_license_plate_de_bump.png"))

    # Рамка номера DriveSim.org · Heavy
    W_h, H_h = 1024, 96
    ih = Image.new("RGB", (W_h, H_h), (22, 24, 28))
    dh = ImageDraw.Draw(ih)
    fh = _font(50, style="black")
    t1, t2 = "DriveSim.org", "  ·  Heavy 50t"
    b1 = dh.textbbox((0, 0), t1, font=fh)
    b2 = dh.textbbox((0, 0), t2, font=fh)
    tot_w = (b1[2] - b1[0]) + (b2[2] - b2[0])
    x0 = (W_h - tot_w) / 2.0
    y0 = (H_h - (b1[3] - b1[1])) / 2.0 - b1[1] - 2
    dh.text((x0, y0), t1, fill=(242, 245, 250), font=fh)
    dh.text((x0 + (b1[2] - b1[0]), y0), t2, fill=(78, 152, 252), font=fh)
    ih.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_hazard_red_white():
    """Бесшовная диагональная красно-белая предупредительная штриховка (DIN 30710 / EN ISO)."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    # 45-градусные полосы, кратные периоду W -> 100% бесшовные!
    phase = ((xx + yy) % 128.0) / 128.0
    is_red = phase < 0.5
    # Лёгкая световозвращающая микропризма
    prism = (np.sin(xx * 0.6) * np.sin(yy * 0.6)) * 5.0
    r = np.where(is_red, 212.0, 244.0) + prism
    g = np.where(is_red, 20.0,  246.0) + prism
    b = np.where(is_red, 22.0,  248.0) + prism
    arr = np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(TEX_DIR, "hazard_red_white.png"))

    # Шевронная планка (расходящаяся от центра, для заднего бампера и противовесов)
    Wc, Hc = 1024, 256
    yy2, xx2 = np.mgrid[0:Hc, 0:Wc].astype(np.float32)
    dx = np.abs(xx2 - Wc * 0.5)
    phase2 = ((dx + yy2) % 128.0) / 128.0
    is_red2 = phase2 < 0.5
    r2 = np.where(is_red2, 214.0, 245.0)
    g2 = np.where(is_red2, 18.0,  247.0)
    b2 = np.where(is_red2, 20.0,  249.0)
    arr2 = np.clip(np.stack([r2, g2, b2], axis=-1), 0, 255).astype(np.uint8)
    Image.fromarray(arr2, "RGB").save(os.path.join(TEX_DIR, "hazard_chevron_red_white.png"))


def gen_drivesim_heavy_decals():
    """Фирменная графика DriveSim Heavy: стрела, поворотная башня, кабина и табличка Driving School."""
    # 1. Длинный чёткий баннер на боковины телескопической стрелы: "DriveSim.org · DriveSim Heavy 50t"
    W, H = 2800, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # Кобальтово-синяя графичная полоса с белым кантом (высокий контраст на белой стреле!)
    dr.polygon([(20, 40), (W - 95, 40), (W - 20, H - 40), (20, H - 40)], fill=(12, 48, 142, 246))
    dr.line([(20, 40), (W - 95, 40)], fill=(38, 44, 54, 255), width=10)
    dr.line([(20, H - 40), (W - 20, H - 40)], fill=(215, 24, 28, 255), width=14)
    # Акцентный графитовый блок справа под "50t"
    dr.polygon([(W - 540, 40), (W - 85, 40), (W - 20, H - 40), (W - 475, H - 40)], fill=(34, 38, 46, 252))

    f_big = _font(124, style="black")
    f_50t = _font(168, style="black")
    t1 = "DriveSim.org · DriveSim Heavy"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    y1 = (H - (b1[3] - b1[1])) / 2.0 - b1[1] - 4
    dr.text((78, y1), t1, fill=(248, 250, 254, 255), font=f_big)

    t2 = "50t"
    b2 = dr.textbbox((0, 0), t2, font=f_50t)
    x2 = W - 295 - (b2[2] - b2[0]) / 2.0 - b2[0]
    y2 = (H - (b2[3] - b2[1])) / 2.0 - b2[1] - 4
    dr.text((x2, y2), t2, fill=(248, 250, 254, 255), font=f_50t)
    img.save(os.path.join(TEX_DIR, "boom_decal_drivesim_heavy.png"))

    # 2. Боковая табличка на башню / двери шасси: "DriveSim Heavy · AT-50 6x6"
    Wt, Ht = 1600, 360
    imgt = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    drt = ImageDraw.Draw(imgt)
    drt.rounded_rectangle([14, 18, Wt - 14, Ht - 18], radius=22, fill=(246, 248, 252, 245), outline=(14, 52, 148, 255), width=12)
    drt.rectangle([26, Ht - 64, Wt - 26, Ht - 34], fill=(14, 52, 148, 255))
    drt.rectangle([Wt - 320, Ht - 64, Wt - 26, Ht - 34], fill=(214, 24, 28, 255))
    ft1 = _font(112, style="black")
    ft2 = _font(72, style="black")
    drt.text((62, 48), "DriveSim Heavy", fill=(14, 52, 148, 255), font=ft1)
    drt.text((64, 186), "AT-50  ·  6×6 ALL-TERRAIN  ·  50t", fill=(36, 40, 48, 255), font=ft2)
    imgt.save(os.path.join(TEX_DIR, "turret_decal_50t.png"))

    # 3. Передний логотип на нос кабины водителя: "DriveSim Heavy"
    Wf, Hf = 1400, 220
    imgf = Image.new("RGBA", (Wf, Hf), (0, 0, 0, 0))
    drf = ImageDraw.Draw(imgf)
    drf.rounded_rectangle([10, 12, Wf - 10, Hf - 12], radius=16, fill=(18, 22, 28, 235), outline=(14, 58, 162, 255), width=8)
    ff = _font(114, style="black")
    tf1, tf2 = "DriveSim ", "Heavy"
    bf1 = drf.textbbox((0, 0), tf1, font=ff)
    bf2 = drf.textbbox((0, 0), tf2, font=ff)
    w_tot = (bf1[2] - bf1[0]) + (bf2[2] - bf2[0])
    xf = (Wf - w_tot) / 2.0 - bf1[0]
    yf = (Hf - (bf1[3] - bf1[1])) / 2.0 - bf1[1] - 4
    drf.text((xf, yf), tf1, fill=(246, 248, 252, 255), font=ff)
    drf.text((xf + (bf1[2] - bf1[0]), yf), tf2, fill=(84, 158, 255, 255), font=ff)
    imgf.save(os.path.join(TEX_DIR, "cab_front_decal.png"))

    # 4. Компактная табличка на крышу нижней кабины "Driving School"
    Ws, Hs = 2048, 360
    simg = Image.new("RGB", (Ws, Hs), (248, 249, 252))
    ds = ImageDraw.Draw(simg)
    ds.rounded_rectangle([14, 14, Ws - 14, Hs - 14], radius=24, fill=(250, 251, 253), outline=(14, 52, 142), width=16)
    f_ds = _font(236, style="black")
    txt_ds = "Driving School"
    bb = ds.textbbox((0, 0), txt_ds, font=f_ds)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    ds.text(((Ws - tw) / 2.0 - bb[0], (Hs - th) / 2.0 - bb[1]), txt_ds, fill=(12, 48, 138), font=f_ds)
    simg.save(os.path.join(TEX_DIR, "driving_school_sign.png"))

    # 5. Табличка-заглушка клапанной крышки дизеля "DRIVESIM HEAVY 10.5L I6 TURBO DIESEL"
    We, He = 1280, 380
    imge = Image.new("RGB", (We, He), (28, 32, 38))
    rng = np.random.default_rng(105)
    noise = rng.integers(-5, 6, size=(He, We, 3), dtype=np.int16)
    imge = Image.fromarray(np.clip(np.array(imge, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dre = ImageDraw.Draw(imge)
    dre.rounded_rectangle([18, 18, We - 18, He - 18], radius=24, fill=(36, 40, 48), outline=(140, 152, 168), width=8)
    dre.rectangle([38, 46, We - 38, 60], fill=(22, 86, 208))
    dre.rectangle([38, He - 60, We - 38, He - 46], fill=(22, 86, 208))
    fe1 = _font(80, style="black")
    fe2 = _font(44, bold=True)
    te1 = "DRIVESIM HEAVY  10.5L I6"
    bb1 = dre.textbbox((0, 0), te1, font=fe1)
    dre.text(((We - (bb1[2] - bb1[0])) / 2.0, 98), te1, fill=(236, 240, 248), font=fe1)
    te2 = "6-CYL INTERCOOLED TURBO DIESEL  ·  360 PS  ·  PTO HYDRAULICS"
    bb2 = dre.textbbox((0, 0), te2, font=fe2)
    dre.text(((We - (bb2[2] - bb2[0])) / 2.0, 224), te2, fill=(104, 174, 255), font=fe2)
    imge.save(os.path.join(TEX_DIR, "diesel_valve_cover_105l.png"))


def gen_carrier_gauge_cluster():
    """Приборная панель нижней кабины водителя 6×6: спидометр, тахометр, индикаторы 3 осей и 4 аутригеров."""
    W, H = 2048, 720
    img = Image.new("RGB", (W, H), (14, 16, 20))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=32, fill=(22, 25, 30), outline=(66, 74, 86), width=6)

    col_wht = (236, 240, 246)
    col_blu = (58, 146, 252)
    col_grn = (44, 212, 108)
    col_amb = (248, 168, 36)
    col_red = (238, 44, 42)
    col_dim = (146, 156, 168)

    # Левый прибор: Спидометр 0..85 km/h
    cx_l, cy_l, r_l = 350, 385, 255
    dr.ellipse([cx_l - r_l, cy_l - r_l, cx_l + r_l, cy_l + r_l], fill=(10, 12, 16), outline=(88, 96, 108), width=9)
    for v in range(0, 90, 5):
        frac = v / 85.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 10 == 0 or v == 85)
        col = col_red if v >= 80 else col_wht
        dr.line([cx_l + (r_l - (42 if is_maj else 24)) * math.cos(ang),
                 cy_l + (r_l - (42 if is_maj else 24)) * math.sin(ang),
                 cx_l + (r_l - 14) * math.cos(ang), cy_l + (r_l - 14) * math.sin(ang)],
                fill=col, width=5 if is_maj else 3)
        if is_maj and v <= 80:
            tx = cx_l + (r_l - 78) * math.cos(ang)
            ty = cy_l + (r_l - 78) * math.sin(ang)
            f = _font(36, bold=True)
            bb = dr.textbbox((0, 0), str(v), font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), str(v), fill=col, font=f)
    dr.text((cx_l - 44, cy_l + 78), "km/h", fill=col_dim, font=_font(30, bold=True))
    dr.text((cx_l - 88, cy_l + 124), "MAX 80 AT-50", fill=col_blu, font=_font(24, bold=True))
    ang_s = math.radians(135 + 0.02 * 270)
    dr.line([cx_l - 24 * math.cos(ang_s), cy_l - 24 * math.sin(ang_s),
             cx_l + (r_l - 44) * math.cos(ang_s), cy_l + (r_l - 44) * math.sin(ang_s)], fill=col_red, width=9)
    dr.ellipse([cx_l - 22, cy_l - 22, cx_l + 22, cy_l + 22], fill=(32, 36, 42), outline=(120, 128, 138), width=3)

    # Правый прибор: Тахометр 0..25 x100 rpm
    cx_r, cy_r, r_r = 1698, 385, 255
    dr.ellipse([cx_r - r_r, cy_r - r_r, cx_r + r_r, cy_r + r_r], fill=(10, 12, 16), outline=(88, 96, 108), width=9)
    dr.arc([cx_r - r_r + 22, cy_r - r_r + 22, cx_r + r_r - 22, cy_r + r_r - 22],
           start=135 + (11 / 25.0) * 270, end=135 + (17 / 25.0) * 270, fill=col_grn, width=20)
    dr.arc([cx_r - r_r + 22, cy_r - r_r + 22, cx_r + r_r - 22, cy_r + r_r - 22],
           start=135 + (21 / 25.0) * 270, end=135 + 270, fill=col_red, width=20)
    for i in range(26):
        frac = i / 25.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 5 == 0)
        col = col_red if i >= 21 else (col_grn if 11 <= i <= 17 else col_wht)
        dr.line([cx_r + (r_r - (42 if is_maj else 24)) * math.cos(ang),
                 cy_r + (r_r - (42 if is_maj else 24)) * math.sin(ang),
                 cx_r + (r_r - 14) * math.cos(ang), cy_r + (r_r - 14) * math.sin(ang)],
                fill=col, width=5 if is_maj else 3)
        if is_maj:
            tx = cx_r + (r_r - 78) * math.cos(ang)
            ty = cy_r + (r_r - 78) * math.sin(ang)
            f = _font(38, bold=True)
            bb = dr.textbbox((0, 0), str(i), font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), str(i), fill=col, font=f)
    dr.text((cx_r - 82, cy_r + 78), "1/min x100", fill=col_dim, font=_font(28, bold=True))
    dr.text((cx_r - 76, cy_r + 124), "10.5L I6 TD", fill=col_blu, font=_font(24, bold=True))
    ang_t = math.radians(135 + (7.5 / 25.0) * 270)
    dr.line([cx_r - 24 * math.cos(ang_t), cy_r - 24 * math.sin(ang_t),
             cx_r + (r_r - 44) * math.cos(ang_t), cy_r + (r_r - 44) * math.sin(ang_t)], fill=col_red, width=9)
    dr.ellipse([cx_r - 22, cy_r - 22, cx_r + 22, cy_r + 22], fill=(32, 36, 42), outline=(120, 128, 138), width=3)

    # Центральный многофункциональный дисплей 6×6 (3 оси, блокировки дифференциалов, аутригеры, воздух)
    dr.rounded_rectangle([655, 68, 1393, 652], radius=22, fill=(12, 22, 38), outline=col_blu, width=6)
    dr.rectangle([668, 82, 1380, 138], fill=(18, 52, 122))
    dr.text((702, 92), "DRIVESIM HEAVY  6×6 CARRIER", fill=col_wht, font=_font(34, bold=True))

    # Схема 3-осного шасси + 4 аутригеров на центральном экране
    sx0, sy0 = 735, 185
    # Рама
    dr.rectangle([sx0 + 68, sy0 + 25, sx0 + 172, sy0 + 360], fill=(38, 54, 78), outline=col_blu, width=4)
    # 3 оси + 6 колёс
    for ay, lbl, col_ax in [(sy0 + 75, "AX1 STEER", col_grn), (sy0 + 235, "AX2 DRIVE", col_blu), (sy0 + 320, "AX3 STEER", col_grn)]:
        dr.line([sx0 + 30, ay, sx0 + 210, ay], fill=col_ax, width=8)
        dr.rounded_rectangle([sx0 + 6, ay - 30, sx0 + 36, ay + 30], radius=6, fill=col_ax)
        dr.rounded_rectangle([sx0 + 204, ay - 30, sx0 + 234, ay + 30], radius=6, fill=col_ax)
        dr.ellipse([sx0 + 106, ay - 14, sx0 + 134, ay + 14], fill=col_amb, outline=col_wht, width=2)
    # 4 индикатора аутригеров
    for oy in (sy0 + 150, sy0 + 375):
        dr.rectangle([sx0 - 30, oy - 12, sx0 + 68, oy + 12], fill=col_red)
        dr.rectangle([sx0 + 172, oy - 12, sx0 + 270, oy + 12], fill=col_red)
        dr.ellipse([sx0 - 42, oy - 14, sx0 - 14, oy + 14], fill=col_grn)
        dr.ellipse([sx0 + 254, oy - 14, sx0 + 282, oy + 14], fill=col_grn)

    # Правая колонка статусов на центральном экране
    rx = 1035
    items = [
        ("DRIVE 6×6", "ACTIVE", col_grn),
        ("DIFF LOCK", "1-2-3 RDY", col_amb),
        ("OUTRIGGER", "4/4 OK", col_grn),
        ("AIR BRAKE", "8.6 BAR", col_blu),
        ("PTO HYDR.", "320 BAR", col_blu),
        ("LEVELING",  "ROAD 0°", col_wht),
    ]
    fk_st = _font(22, bold=True)
    fv_st = _font(23, bold=True)
    for idx, (k, v, c) in enumerate(items):
        yy_i = 172 + idx * 72
        dr.rounded_rectangle([rx, yy_i, 1368, yy_i + 58], radius=10, fill=(20, 32, 52), outline=(54, 78, 114), width=2)
        dr.text((rx + 14, yy_i + 15), k, fill=col_dim, font=fk_st)
        bv = dr.textbbox((0, 0), v, font=fv_st)
        dr.text((1354 - (bv[2] - bv[0]), yy_i + 14), v, fill=c, font=fv_st)

    img.save(os.path.join(TEX_DIR, "carrier_gauge_cluster.png"))


def gen_crane_lmi_display():
    """Светящийся дисплей ограничителя грузоподъёмности LIC/LMI верхней кабины: '50t · RADIUS 6.5m'."""
    W, H = 1280, 960
    img = Image.new("RGB", (W, H), (10, 16, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=24, fill=(14, 22, 36), outline=(52, 128, 240), width=8)

    # Верхний заголовок LIC/LMI
    dr.rounded_rectangle([32, 32, W - 32, 128], radius=12, fill=(16, 58, 148))
    dr.text((58, 52), "LIC / LMI  ·  50t · RADIUS 6.5m", fill=(248, 250, 254), font=_font(52, style="black"))
    dr.rounded_rectangle([W - 220, 48, W - 52, 112], radius=10, fill=(32, 186, 86))
    fsafe = _font(38, style="black")
    bsafe = dr.textbbox((0, 0), "SAFE", font=fsafe)
    dr.text((W - 136 - (bsafe[2] - bsafe[0]) / 2.0 - bsafe[0], 80 - (bsafe[3] - bsafe[1]) / 2.0 - bsafe[1]),
            "SAFE", fill=(10, 24, 14), font=fsafe)

    # Левая зона: графическая диаграмма стрелы под 48° и крюкоблока
    dr.rounded_rectangle([36, 152, 660, 740], radius=16, fill=(10, 18, 30), outline=(48, 72, 108), width=4)
    # Сетка вылета / высоты
    for gx in range(90, 640, 75):
        dr.line([gx, 180, gx, 700], fill=(24, 38, 58), width=2)
    for gy in range(210, 700, 75):
        dr.line([60, gy, 640, gy], fill=(24, 38, 58), width=2)
    # Земля и силуэт крана
    dr.line([55, 680, 640, 680], fill=(120, 134, 154), width=5)
    dr.rectangle([105, 625, 290, 678], fill=(70, 82, 98), outline=(160, 174, 192), width=3)
    dr.rectangle([120, 585, 245, 625], fill=(38, 108, 224))
    # Поднятая стрела 48°
    bx0, by0 = 148, 595
    bx1, by1 = 485, 240
    dr.line([bx0, by0, bx1, by1], fill=(238, 244, 252), width=20)
    dr.line([bx0, by0, bx1, by1], fill=(38, 118, 244), width=8)
    # Канат и крюк
    dr.line([bx1, by1, bx1, 465], fill=(214, 222, 232), width=5)
    dr.polygon([(bx1 - 16, 465), (bx1 + 16, 465), (bx1 + 12, 505), (bx1 - 12, 505)], fill=(224, 34, 34))
    # Размерная линия вылета 6.5m
    dr.line([185, 718, bx1, 718], fill=(74, 196, 255), width=4)
    dr.text((270, 676), "R = 6.5 m", fill=(104, 212, 255), font=_font(32, bold=True))
    dr.text((215, 535), "48.0°", fill=(64, 224, 118), font=_font(38, bold=True))
    dr.text((66, 172), "MAX CAP: 50.0 t   ·   BOOM: 14.2 m", fill=(214, 226, 244), font=_font(28, bold=True))

    # Правая зона: крупные числовые индикаторы LMI
    cards = [
        ("ACTUAL LOAD", "12.4 t", (64, 228, 122)),
        ("MAX AT 6.5m", "38.5 t", (244, 248, 254)),
        ("BOOM ANGLE", "48.0°", (96, 184, 255)),
        ("SLEW ANGLE", "+35.0°", (248, 184, 56)),
        ("WINCH FALLS", "4 × ROPE", (214, 224, 238)),
    ]
    for i, (lbl, val, col) in enumerate(cards):
        y0 = 152 + i * 118
        dr.rounded_rectangle([684, y0, W - 36, y0 + 104], radius=14, fill=(20, 32, 52), outline=(56, 84, 124), width=3)
        dr.text((712, y0 + 12), lbl, fill=(144, 162, 188), font=_font(26, bold=True))
        dr.text((712, y0 + 44), val, fill=col, font=_font(48, style="black"))

    # Нижняя шкала загрузки (Load Moment % bar)
    dr.rounded_rectangle([36, 766, W - 36, 922], radius=16, fill=(18, 28, 44), outline=(58, 86, 126), width=3)
    dr.text((62, 782), "LOAD MOMENT: 32%  |  OUTRIGGERS: 4/4 EXTENDED (5.4 m)", fill=(224, 232, 244), font=_font(27, bold=True))
    bar_x0, bar_x1, bar_y0, bar_y1 = 62, W - 62, 838, 896
    dr.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y1], radius=10, fill=(32, 42, 58))
    bar_w = bar_x1 - bar_x0
    dr.rounded_rectangle([bar_x0, bar_y0, bar_x0 + int(bar_w * 0.32), bar_y1], radius=10, fill=(44, 214, 108))
    # Красная зона >90%
    dr.rounded_rectangle([bar_x0 + int(bar_w * 0.90), bar_y0, bar_x1, bar_y1], radius=6, fill=(168, 28, 32))

    img.save(os.path.join(TEX_DIR, "crane_lmi_display.png"))


def gen_fabrics_and_bumps():
    """Ткань сидений, рифлёный алюминий палубы, свивка стального троса, оптика и соты радиатора."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)

    # 1. Износостойкая ткань кресел (графит с кобальтово-синей диагональной нитью)
    weave = 0.5 + 0.5 * np.sin(xx * 0.45) * np.sin(yy * 0.45)
    stripe = (np.sin(xx * 0.09 + yy * 0.09) > 0.84).astype(np.float32)
    r = np.clip(42 + 16 * weave + 6 * stripe, 0, 255).astype(np.uint8)
    g = np.clip(46 + 18 * weave + 24 * stripe, 0, 255).astype(np.uint8)
    b = np.clip(54 + 22 * weave + 78 * stripe, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([r, g, b], axis=-1), "RGB").save(os.path.join(TEX_DIR, "seat_fabric_heavy.png"))

    # 2. Рифлёный алюминий/сталь палубы и ступенек (checker plate)
    u = (xx % 32.0) / 32.0 - 0.5
    v = (yy % 32.0) / 32.0 - 0.5
    cell = ((xx // 32).astype(int) + (yy // 32).astype(int)) % 2
    d1 = np.exp(-((u * 3.0) ** 2 + (v * 9.0) ** 2))
    d2 = np.exp(-((v * 3.0) ** 2 + (u * 9.0) ** 2))
    cp = np.where(cell == 0, d1, d2)
    Image.fromarray(np.clip(cp * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "checker_plate_bump.png")
    )

    # 3. Бамп свивки стального грузового каната (лебёдка и полиспаст)
    strand = 0.5 + 0.5 * np.sin((xx * 0.25 + yy * 0.65))
    Image.fromarray(np.clip(strand * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "wire_rope_bump.png")
    )

    # 4. Рифление фар и призмы задних фонарей
    flute = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 28.0)
    Image.fromarray(np.clip(flute * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 38.0) * np.sin(yy / W * 2.0 * math.pi * 38.0)
    Image.fromarray(np.clip(prisms * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # 5. Соты радиатора
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 44.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 92.0)
    Image.fromarray(np.clip((0.60 * rows + 0.40 * fins) * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "radiator_fins_bump.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_license_plate()
    gen_hazard_red_white()
    gen_drivesim_heavy_decals()
    gen_carrier_gauge_cluster()
    gen_crane_lmi_display()
    gen_fabrics_and_bumps()
    print(f"[textures] Generated all DriveSim Heavy 50t crane textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
