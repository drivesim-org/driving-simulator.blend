# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур высокого разрешения (PIL + NumPy)
для трактора 4WD с двухосным самосвальным прицепом (`generic_tractor_trailer`)
в нейтральном окрасе DriveSim Agri:
- зелёный немецкий сельхозномер DS • AG 400 (grünes Kennzeichen) + карта тиснения + рамка DriveSim.org;
- приборная панель трактора AG-110 (тахометр 0..30 x100 с зонами ВОМ 540/1000, счётчик моточасов 01428.6 h,
  спидометр 0..45 km/h, индикаторы 4WD/Diff-Lock, датчики топлива и температуры);
- боковая консоль гидравлики / КПП / ВОМ (схема переключения и пиктограммы навески);
- контрастные деколи "DriveSim.org · DriveSim Agri" и "AG-110 4WD" для красного капота и бортов прицепа;
- табличка на крышу "Driving School", знак тихоходного ТС (треугольник SMV), круглый знак "40";
- текстуры крышки ГБЦ "DRIVESIM AGRI 4.5L TD", ткани подвесного сиденья, рифлёной стали и оптики.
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


def gen_green_agri_license_plate():
    """Немецкий зелёный сельхозномер DS • AG 400 (зелёные тисненые символы на белом фоне!) + рамка DriveSim.org."""
    W, H = 1560, 330
    img = Image.new("RGB", (W, H), (240, 242, 244))
    bump = Image.new("L", (W, H), 110)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    retro = (np.sin((xx + yy) * 0.45) * np.sin((xx - yy) * 0.45)) * 4.0
    arr = np.clip(np.array(img, dtype=np.float32) + retro[..., None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")

    dr = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bump)

    # Аутентичный немецкий зелёный цвет сельхозномеров (RAL 6005 / Verkehrgrün)
    col_grn = (0, 96, 46)
    col_grn_hi = (128, 174, 146)

    dr.rounded_rectangle([4, 4, W - 4, H - 4], radius=24, fill=None, outline=(196, 200, 202), width=6)
    dr.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=col_grn, width=14)
    db.rounded_rectangle([12, 12, W - 12, H - 12], radius=20, fill=None, outline=245, width=18)

    # Синяя европолоса D с 12 звёздами
    dr.rounded_rectangle([20, 20, 158, H - 20], radius=10, fill=(14, 52, 148))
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

    def draw_embossed_green(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=col_grn_hi, font=f_main)
        dr.text((x_pos, y_pos), text, fill=col_grn, font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "AG 400", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_green(200, y_txt, "DS")
    draw_embossed_green(615, y_txt, "AG 400")

    # Наклейка TÜV (зелёная/жёлтая) и гербовая печать округа
    tx, ty, tr = 528, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(238, 198, 42), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(248, 214, 62), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "27", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    gx, gy, gr = 528, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=col_grn, width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(24, 128, 62), outline=(16, 48, 24))
    dr.line([gx - 10, gy - 4, gx + 10, gy - 4], fill=(248, 212, 54), width=5)
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "agri_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "agri_license_plate_de_bump.png"))

    # Рамка номера DriveSim.org
    W_h, H_h = 1024, 96
    ih = Image.new("RGB", (W_h, H_h), (24, 26, 30))
    dh = ImageDraw.Draw(ih)
    fh = _font(52, style="black")
    t1, t2 = "DriveSim", ".org · Agri"
    b1 = dh.textbbox((0, 0), t1, font=fh)
    b2 = dh.textbbox((0, 0), t2, font=fh)
    tot_w = (b1[2] - b1[0]) + (b2[2] - b2[0])
    x0 = (W_h - tot_w) / 2.0
    y0 = (H_h - (b1[3] - b1[1])) / 2.0 - b1[1] - 2
    dh.text((x0, y0), t1, fill=(240, 244, 250), font=fh)
    dh.text((x0 + (b1[2] - b1[0]), y0), t2, fill=(235, 62, 48), font=fh)
    ih.save(os.path.join(TEX_DIR, "plate_holder_drivesim.png"))


def gen_tractor_gauge_cluster():
    """Приборная панель трактора DriveSim Agri AG-110: тахометр с зонами ВОМ 540/1000, моточасы, спидометр 0..45."""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (16, 18, 21))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=36, fill=(24, 26, 30), outline=(68, 72, 80), width=6)

    col_wht = (234, 238, 242)
    col_grn = (44, 206, 86)
    col_amb = (250, 178, 36)
    col_red = (236, 42, 32)
    col_dim = (148, 156, 166)

    # 1) ЦЕНТРАЛЬНЫЙ ОГРОМНЫЙ ТАХОМЕТР / ТРАКТОМЕТР (0..30 x100 rpm + ЗОНЫ ВОМ 540/1000 + МОТОЧАСЫ!)
    cx, cy, r = 1024, 412, 302
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 14), outline=(92, 98, 108), width=10)
    # Зелёная зона номинала ВОМ 540 (16..20 x100) и 1000 (21..23 x100), красная 25..30
    dr.arc([cx - r + 22, cy - r + 22, cx + r - 22, cy + r - 22],
           start=135 + (15 / 30.0) * 270, end=135 + (21 / 30.0) * 270, fill=col_grn, width=22)
    dr.arc([cx - r + 22, cy - r + 22, cx + r - 22, cy + r - 22],
           start=135 + (21 / 30.0) * 270, end=135 + (24.5 / 30.0) * 270, fill=col_amb, width=16)
    dr.arc([cx - r + 22, cy - r + 22, cx + r - 22, cy + r - 22],
           start=135 + (25 / 30.0) * 270, end=135 + 270, fill=col_red, width=22)

    for i in range(31):
        frac = i / 30.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 5 == 0)
        col = col_red if i >= 25 else (col_grn if 15 <= i <= 21 else col_wht)
        r_out = r - 20
        r_in = r_out - (32 if is_maj else 16)
        dr.line([cx + r_in * math.cos(ang), cy + r_in * math.sin(ang),
                 cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)],
                fill=col, width=6 if is_maj else 3)
        if is_maj:
            rt = r - 84
            tx, ty = cx + rt * math.cos(ang), cy + rt * math.sin(ang)
            f = _font(42, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col, font=f)

    # Подписи ВОМ и модели
    dr.text((cx - 115, cy - 122), "540 PTO", fill=col_grn, font=_font(26, bold=True))
    dr.text((cx + 22, cy - 122), "1000", fill=col_amb, font=_font(26, bold=True))
    dr.text((cx - 88, cy - 72), "1/min x100", fill=col_dim, font=_font(26, bold=True))
    dr.text((cx - 120, cy + 78), "DriveSim Agri AG-110", fill=(215, 222, 232), font=_font(24, bold=True))

    # ЖК-окошко счётчика моточасов (Betriebsstunden)
    dr.rounded_rectangle([cx - 134, cy + 132, cx + 134, cy + 206], radius=10, fill=(36, 44, 28), outline=(104, 112, 120), width=3)
    dr.text((cx - 116, cy + 144), "01428.6 h", fill=(198, 242, 112), font=_font(44, bold=True))

    # Стрелка тахометра на ~950 об/мин (холостой ход)
    ang_n = math.radians(135 + (9.5 / 30.0) * 270)
    dr.line([cx - 32 * math.cos(ang_n), cy - 32 * math.sin(ang_n),
             cx + (r - 48) * math.cos(ang_n), cy + (r - 48) * math.sin(ang_n)], fill=(252, 74, 24), width=11)
    dr.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(32, 34, 38), outline=(120, 126, 136), width=4)

    # 2) ЛЕВЫЙ БЛОК — СПИДОМЕТР 0..45 km/h + ДАТЧИК ТОПЛИВА
    cx_l, cy_l, r_l = 390, 412, 238
    dr.ellipse([cx_l - r_l, cy_l - r_l, cx_l + r_l, cy_l + r_l], fill=(10, 12, 14), outline=(84, 88, 98), width=8)
    for v in range(0, 46, 5):
        frac = v / 45.0
        ang = math.radians(140 + frac * 260)
        is_maj = (v % 10 == 0 or v == 45)
        col = col_amb if v >= 40 else col_wht
        dr.line([cx_l + (r_l - (46 if is_maj else 30)) * math.cos(ang),
                 cy_l + (r_l - (46 if is_maj else 30)) * math.sin(ang),
                 cx_l + (r_l - 16) * math.cos(ang), cy_l + (r_l - 16) * math.sin(ang)],
                fill=col, width=5 if is_maj else 3)
        if is_maj:
            tx = cx_l + (r_l - 78) * math.cos(ang)
            ty = cy_l + (r_l - 78) * math.sin(ang)
            f = _font(36, bold=True)
            bb = dr.textbbox((0, 0), str(v), font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), str(v), fill=col, font=f)
    dr.text((cx_l - 42, cy_l + 68), "km/h", fill=col_dim, font=_font(28, bold=True))
    dr.text((cx_l - 78, cy_l + 114), "4WD · 16+16", fill=col_amb, font=_font(24, bold=True))
    ang_s = math.radians(140 + 0.03 * 260)
    dr.line([cx_l - 22 * math.cos(ang_s), cy_l - 22 * math.sin(ang_s),
             cx_l + (r_l - 42) * math.cos(ang_s), cy_l + (r_l - 42) * math.sin(ang_s)], fill=(252, 74, 24), width=9)
    dr.ellipse([cx_l - 20, cy_l - 20, cx_l + 20, cy_l + 20], fill=(32, 34, 38), outline=(110, 114, 124), width=3)

    # 3) ПРАВЫЙ БЛОК — ТЕМПЕРАТУРА ОЖ + ТОПЛИВО + ПНЕВМОТОРМОЗА ПРИЦЕПА (BAR)
    sub_gauges = [
        (1658, 224, 134, [(0.0, "40"), (0.5, "85"), (1.0, "120")], "°C COOLANT", 0.52, col_wht),
        (1658, 558, 134, [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL", 0.78, col_grn),
    ]
    for gcx, gcy, gr, lbls, title, nf, acc in sub_gauges:
        dr.ellipse([gcx - gr, gcy - gr, gcx + gr, gcy + gr], fill=(10, 12, 14), outline=(80, 84, 94), width=6)
        for k in range(11):
            ang = math.radians(150 + (k / 10.0) * 240)
            col = col_red if (title.startswith("°C") and k >= 9) or (title == "DIESEL" and k <= 1) else acc
            dr.line([gcx + (gr - 26) * math.cos(ang), gcy + (gr - 26) * math.sin(ang),
                     gcx + (gr - 10) * math.cos(ang), gcy + (gr - 10) * math.sin(ang)], fill=col, width=4)
        for frac, txt in lbls:
            ang = math.radians(150 + frac * 240)
            tx, ty = gcx + (gr - 52) * math.cos(ang), gcy + (gr - 52) * math.sin(ang)
            f = _font(24, bold=True)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), txt, fill=col_wht, font=f)
        dr.text((gcx - 62, gcy + 46), title, fill=col_dim, font=_font(20, bold=True))
        ang_g = math.radians(150 + nf * 240)
        dr.line([gcx - 16 * math.cos(ang_g), gcy - 16 * math.sin(ang_g),
                 gcx + (gr - 30) * math.cos(ang_g), gcy + (gr - 30) * math.sin(ang_g)], fill=(252, 92, 24), width=7)
        dr.ellipse([gcx - 14, gcy - 14, gcx + 14, gcy + 14], fill=(32, 34, 38), outline=(100, 106, 114), width=2)

    # Верхние контрольные лампы (4WD, DIFF, PTO, BEACON, TRAILER BRAKE)
    lamps = [
        (760, 68, "4WD", (38, 178, 92)),
        (892, 68, "PTO", (245, 178, 22)),
        (1024, 68, "BEACON", (248, 132, 18)),
        (1156, 68, "DIFF", (242, 186, 26)),
        (1288, 68, "TRL", (46, 148, 246)),
    ]
    for lx, ly, ltxt, lcol in lamps:
        dr.rounded_rectangle([lx - 54, ly - 24, lx + 54, ly + 24], radius=8, fill=(28, 30, 34), outline=lcol, width=3)
        f = _font(24, bold=True)
        bb = dr.textbbox((0, 0), ltxt, font=f)
        dr.text((lx - (bb[2] - bb[0]) / 2, ly - (bb[3] - bb[1]) / 2 - 2), ltxt, fill=lcol, font=f)

    img.save(os.path.join(TEX_DIR, "tractor_gauge_cluster.png"))


def gen_drivesim_agri_decals():
    """Нейтральные фирменные деколи DriveSim.org · DriveSim Agri + табличка Driving School + знаки SMV / 40."""
    # 1. Длинная контрастная деколь на красные борта прицепа и боковины капота: "DriveSim.org · DriveSim Agri"
    W, H = 2400, 420
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # Тёмно-графитовая полоса-подложка с белым и серебристым текстом (идеально читается на красном!)
    dr.rounded_rectangle([18, 28, W - 18, H - 28], radius=28, fill=(22, 24, 28, 232), outline=(235, 238, 242, 255), width=8)
    # Нижняя акцентная полоска серебристо-белая + золотисто-янтарная
    dr.rounded_rectangle([54, H - 72, W - 54, H - 52], radius=8, fill=(235, 238, 244, 255))
    dr.rounded_rectangle([W - 560, H - 72, W - 54, H - 52], radius=8, fill=(242, 174, 24, 255))
    f_big = _font(148, style="black")
    t1 = "DriveSim.org  ·  "
    t2 = "DriveSim Agri"
    b1 = dr.textbbox((0, 0), t1, font=f_big)
    b2 = dr.textbbox((0, 0), t2, font=f_big)
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    x0 = (W - (w1 + w2)) / 2.0 - b1[0]
    y0 = 78
    dr.text((x0, y0), t1, fill=(246, 248, 252, 255), font=f_big)
    dr.text((x0 + w1, y0), t2, fill=(248, 192, 48, 255), font=f_big)
    img.save(os.path.join(TEX_DIR, "drivesim_agri_banner.png"))

    # 2. Компактная боковая полоса капота: "DriveSim Agri · AG-110 4WD"
    Wh, Hh = 2048, 340
    imgh = Image.new("RGBA", (Wh, Hh), (0, 0, 0, 0))
    drh = ImageDraw.Draw(imgh)
    drh.polygon([(30, 42), (Wh - 120, 42), (Wh - 30, Hh - 42), (30, Hh - 42)], fill=(20, 22, 26, 238))
    drh.line([(30, 42), (Wh - 120, 42)], fill=(236, 240, 244, 255), width=8)
    drh.line([(30, Hh - 42), (Wh - 30, Hh - 42)], fill=(242, 180, 32, 255), width=10)
    fh1 = _font(118, style="black")
    fh2 = _font(132, style="black")
    drh.text((78, 86), "DriveSim Agri", fill=(245, 248, 252, 255), font=fh1)
    drh.text((1120, 78), "AG-110 4WD", fill=(248, 192, 42, 255), font=fh2)
    imgh.save(os.path.join(TEX_DIR, "hood_stripe_decal.png"))

    # 3. Табличка на крышу "Driving School" (фирменный стандарт репозитория!)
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

    # 4. Круглый знак ограничения скорости "40" (немецкий 40 km/h знак на прицепе и тракторе!)
    for spd in ("40", "25"):
        W4 = 512
        im4 = Image.new("RGBA", (W4, W4), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(im4)
        d4.ellipse([12, 12, W4 - 12, W4 - 12], fill=(246, 247, 249, 255), outline=(18, 20, 24, 255), width=26)
        f4 = _font(250, style="black")
        b4 = d4.textbbox((0, 0), spd, font=f4)
        d4.text(((W4 - (b4[2] - b4[0])) / 2.0 - b4[0], (W4 - (b4[3] - b4[1])) / 2.0 - b4[1] - 6),
                spd, fill=(16, 18, 22, 255), font=f4)
        im4.save(os.path.join(TEX_DIR, f"speed_sign_{spd}.png"))

    # 5. Крышка ГБЦ дизеля "DRIVESIM AGRI · 4.5L TURBO DIESEL"
    We, He = 1024, 420
    imge = Image.new("RGB", (We, He), (32, 35, 40))
    rng = np.random.default_rng(450)
    noise = rng.integers(-6, 7, size=(He, We, 3), dtype=np.int16)
    imge = Image.fromarray(np.clip(np.array(imge, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dre = ImageDraw.Draw(imge)
    dre.rounded_rectangle([20, 20, We - 20, He - 20], radius=28, fill=(40, 44, 50), outline=(160, 166, 176), width=8)
    for ry in (74, 346):
        dre.line([58, ry, We - 58, ry], fill=(116, 122, 132), width=6)
    fe1 = _font(72, style="black")
    fe2 = _font(44, bold=True)
    te1 = "DRIVESIM AGRI 4.5L"
    bb1 = dre.textbbox((0, 0), te1, font=fe1)
    dre.text(((We - (bb1[2] - bb1[0])) / 2.0, 128), te1, fill=(230, 234, 242), font=fe1)
    te2 = "4-CYL TURBO DIESEL · 110 PS · BOSCH"
    bb2 = dre.textbbox((0, 0), te2, font=fe2)
    dre.text(((We - (bb2[2] - bb2[0])) / 2.0, 236), te2, fill=(238, 176, 46), font=fe2)
    imge.save(os.path.join(TEX_DIR, "diesel_valve_cover.png"))


def gen_fabrics_and_bumps():
    """Ткань подвесного сиденья тракториста, рифлёный металл, оптика и решётка радиатора."""
    # 1. Ткань сиденья (износостойкий тёмно-серый тракторный жаккард с тонкой красной нитью)
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    weave = 0.5 + 0.5 * np.sin(xx * 0.45) * np.sin(yy * 0.45)
    stripe = (np.sin(xx * 0.08 + yy * 0.08) > 0.85).astype(np.float32)
    r = np.clip(46 + 18 * weave + 58 * stripe, 0, 255).astype(np.uint8)
    g = np.clip(48 + 18 * weave + 8 * stripe, 0, 255).astype(np.uint8)
    b = np.clip(52 + 20 * weave + 8 * stripe, 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([r, g, b], axis=-1), "RGB").save(os.path.join(TEX_DIR, "tractor_seat_fabric.png"))

    # 2. Рифлёный металл ступенек и пола кузова (checker plate)
    u = (xx % 32.0) / 32.0 - 0.5
    v = (yy % 32.0) / 32.0 - 0.5
    cell = ((xx // 32).astype(int) + (yy // 32).astype(int)) % 2
    d1 = np.exp(-((u * 3.0) ** 2 + (v * 9.0) ** 2))
    d2 = np.exp(-((v * 3.0) ** 2 + (u * 9.0) ** 2))
    cp = np.where(cell == 0, d1, d2)
    Image.fromarray(np.clip(cp * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "checker_plate_bump.png")
    )

    # 3. Рифление фар и призмы задних фонарей
    flute = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 28.0)
    Image.fromarray(np.clip(flute * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "headlight_flute_bump.png")
    )
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 38.0) * np.sin(yy / W * 2.0 * math.pi * 38.0)
    Image.fromarray(np.clip(prisms * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "taillight_prism_bump.png")
    )

    # 4. Соты радиатора
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 44.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 92.0)
    Image.fromarray(np.clip((0.60 * rows + 0.40 * fins) * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "radiator_fins_bump.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_green_agri_license_plate()
    gen_tractor_gauge_cluster()
    gen_drivesim_agri_decals()
    gen_fabrics_and_bumps()
    print(f"[textures] Generated all DriveSim Agri tractor + trailer textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
