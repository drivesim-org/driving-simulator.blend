# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для VW T4 (70X, 1995 Facelift Langer Vorderwagen) Multivan 2.5 TDI (ACV, 102 л.с., DriveSim.org).
Включает:
- приборную панель VW T4 2.5 TDI (0..220 км/ч, зелёно-синяя подсветка + красные стрелки);
- магнитолу VW Gamma IV/V + панель климата/отопителя Multivan (перед/зад);
- фирменную обивочную ткань VW T4 Multivan (сине-серая диагональная клетка);
- немецкий евро-номер Вольфсбурга WOB T4 196 с наклейкой TÜV 00 + тиснение + планку DriveSim.org;
- прозрачную деколь DriveSim.org + вывеску Driving School + рельеф рифлёных фар, фонарей и интеркулера TMIC;
- табличку 2.5 TDI (ACV) и текстуру тормозного диска.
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


def gen_t4_gauge_cluster():
    """Приборная панель VW T4 1995/96 Multivan 2.5 TDI (0..220 км/ч, зелёно-голубая VDO-подсветка + красные стрелки)."""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 16, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=42, fill=(18, 20, 24), outline=(48, 52, 60), width=4)

    # Аутентичная зелёно-бирюзовая / синяя подсветка VDO VW T4 2.5 TDI + красные стрелки
    col_glow  = (88, 228, 168)
    col_blue  = (90, 172, 255)
    col_dim   = (58, 152, 124)
    col_red   = (238, 38, 28)

    # Левый большой циферблат — ТАХОМЕТР (0..50 x100, дизель 2.5 TDI ACV)
    cx_t, cy_t, r_t = 465, 415, 288
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(11, 14, 16), outline=(74, 78, 86), width=8)
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 44 else col_glow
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
    dr.text((cx_t - 180, cy_t + 85), "1/min\nx 100", fill=col_dim, font=_font(22, bold=True))
    # Цифровой ЖК-экран часов слева
    dr.rounded_rectangle([cx_t - 98, cy_t + 146, cx_t + 98, cy_t + 216], radius=6, fill=(18, 66, 52), outline=(58, 165, 130), width=2)
    dr.text((cx_t - 68, cy_t + 157), "11:25", fill=(185, 255, 220), font=_font(44, bold=True))

    # Правый большой циферблат — СПИДОМЕТР (0..220 км/ч VW T4 2.5 TDI!)
    cx_s, cy_s, r_s = 1583, 415, 288
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(11, 14, 16), outline=(74, 78, 86), width=8)
    for v in range(0, 225, 5):
        frac = v / 220.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 22
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_glow, width=4 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(34, bold=True)
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_glow, font=f)
    dr.text((cx_s - 180, cy_s + 95), "km/h", fill=col_dim, font=_font(24, bold=True))
    dr.rounded_rectangle([cx_s - 108, cy_s + 146, cx_s + 108, cy_s + 216], radius=6, fill=(18, 66, 52), outline=(58, 165, 130), width=2)
    dr.text((cx_s + 18, cy_s + 150), "312.4", fill=(185, 255, 220), font=_font(24, bold=True))
    dr.text((cx_s - 80, cy_s + 178), "146280", fill=(205, 255, 232), font=_font(30, bold=True))

    # Верхние малые приборы (Температура и Топливо 80 л)
    for (cx, cy, r, labels, title) in [
        (915, 185, 102, [(0.0, "50"), (0.5, "90"), (1.0, "130")], "°C"),
        (1133, 185, 102, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(11, 14, 16), outline=(74, 78, 86), width=5)
        for k in range(9):
            ang = math.radians(200 + (k / 8.0) * 140)
            col = col_red if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else col_glow
            dr.line([cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang),
                     cx + (r - 10) * math.cos(ang), cy + (r - 10) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 44) * math.cos(ang), cy + (r - 44) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_glow, font=f)
        dr.text((cx - 26, cy + 44), title, fill=col_dim, font=_font(16, bold=True))

    # Центральная зона контрольных ламп + табличка VW T4 2.5 TDI
    fx1, fy1, fx2, fy2 = 885, 345, 1163, 635
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=10, fill=(14, 16, 20), outline=(44, 50, 58), width=3)
    dr.rounded_rectangle([fx1 + 14, fy1 + 110, fx2 - 14, fy2 - 20], radius=8, fill=(18, 38, 72), outline=(54, 112, 210), width=2)
    dr.text((fx1 + 32, fy1 + 128), "VW T4", fill=(188, 232, 255), font=_font(38, bold=True))
    dr.text((fx1 + 28, fy1 + 178), "2.5 TDI", fill=(255, 76, 52), font=_font(36, bold=True))
    dr.text((fx1 + 28, fy1 + 226), "ACV · 102 PS", fill=(145, 240, 195), font=_font(24, bold=True))
    # Контрольные лампы (поворотники, дальний, спираль свечей накала!)
    dr.polygon([(fx1 + 36, fy1 + 52), (fx1 + 60, fy1 + 36), (fx1 + 60, fy1 + 68)], fill=(42, 224, 72))
    dr.polygon([(fx2 - 36, fy1 + 52), (fx2 - 60, fy1 + 36), (fx2 - 60, fy1 + 68)], fill=(42, 224, 72))
    dr.ellipse([994, fy1 + 38, 1026, fy1 + 70], fill=col_blue)
    dr.ellipse([1044, fy1 + 38, 1076, fy1 + 70], fill=(246, 164, 24))

    # Огненно-красные стрелки
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 222, 135 + (8.2 / 50.0) * 270),
        (cx_s, cy_s, 222, 135.0),
        (915, 185, 72, 200 + 0.50 * 140),
        (1133, 185, 72, 200 + 0.78 * 140),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 28 * math.cos(ang), cy - 28 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=(248, 30, 22), width=10 if length > 100 else 6)
        rc = 28 if length > 100 else 15
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(22, 24, 28), outline=(88, 92, 102), width=3)

    img.save(os.path.join(TEX_DIR, "t4_gauge_cluster.png"))


def gen_t4_radio_and_heater():
    """Штатная магнитола VW Gamma + панель управления отоплением/кондиционером VW T4 Multivan."""
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (22, 24, 28))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=(28, 30, 35), outline=(60, 64, 72), width=3)
    dr.ellipse([36, 98, 146, 208], fill=(38, 41, 48), outline=(120, 126, 136), width=4)
    dr.ellipse([878, 98, 988, 208], fill=(38, 41, 48), outline=(120, 126, 136), width=4)
    dr.rounded_rectangle([196, 48, 828, 178], radius=8, fill=(18, 72, 54), outline=(56, 168, 125), width=3)
    dr.text((226, 68), "VW GAMMA  FM  104.6", fill=(180, 255, 222), font=_font(44, bold=True))
    dr.text((226, 128), "RDS · TP · MULTIVAN T4", fill=(135, 232, 192), font=_font(24, bold=True))
    for i in range(6):
        bx = 196 + i * 106
        dr.rounded_rectangle([bx, 212, bx + 94, 286], radius=6, fill=(38, 41, 48), outline=(74, 78, 86), width=2)
        dr.text((bx + 36, 232), str(i + 1), fill=(95, 235, 168), font=_font(28, bold=True))
    img.save(os.path.join(TEX_DIR, "t4_gamma_radio.png"))

    # Панель климата/отопителя VW T4 (3 фирменные поворотные ручки + регулятор задней печки салона!)
    Wh, Hh = 1024, 360
    ih = Image.new("RGB", (Wh, Hh), (24, 26, 30))
    dh = ImageDraw.Draw(ih)
    dh.rounded_rectangle([8, 8, Wh - 8, Hh - 8], radius=14, fill=(28, 30, 35), outline=(58, 62, 70), width=3)
    dh.text((340, 22), "VW T4  CLIMATE  FRONT / REAR", fill=(185, 235, 208), font=_font(24, bold=True))
    for cx, title, col_ring in [(200, "TEMP", (220, 68, 48)), (512, "FAN 0-4", (95, 225, 165)), (824, "REAR CABIN", (82, 168, 255))]:
        dh.ellipse([cx - 98, 82, cx + 98, 278], fill=(20, 22, 26), outline=col_ring, width=6)
        dh.ellipse([cx - 64, 116, cx + 64, 244], fill=(38, 42, 48), outline=(92, 96, 106), width=3)
        dh.rectangle([cx - 10, 116, cx + 10, 244], fill=(215, 220, 228))
        f = _font(22, bold=True)
        bb = dh.textbbox((0, 0), title, font=f)
        dh.text((cx - (bb[2] - bb[0]) / 2, 294), title, fill=(195, 212, 220), font=f)
    ih.save(os.path.join(TEX_DIR, "t4_heater_panel.png"))


def gen_multivan_fabric_and_bumps():
    """Фирменная ткань сидений VW T4 Multivan (1995/96) + шагрень кожи + рифление фар и интеркулера TMIC."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(1995)

    # Ткань VW T4 Multivan: антрацитово-серый фон с тонким сине-зелёным геометрическим узором Multivan!
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.72) * np.cos((xx - yy) * 0.72)
    stripe_x = (np.sin(xx * 0.14) > 0.86).astype(np.float32)
    stripe_d = (np.sin((xx * 0.18 + yy * 0.18)) > 0.90).astype(np.float32)
    noise = rng.normal(0, 4.5, (W, W))
    r = np.clip(78.0 + 18.0 * weave + 14.0 * stripe_x + noise, 0, 255)
    g = np.clip(84.0 + 20.0 * weave + 22.0 * stripe_x + 28.0 * stripe_d + noise, 0, 255)
    b = np.clip(96.0 + 24.0 * weave + 38.0 * stripe_x + 42.0 * stripe_d + noise, 0, 255)
    fab = np.stack([r, g, b], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "t4_multivan_fabric.png"))

    # Карта шагрени кожи/винила
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "t4_leather_bump.png")
    )

    # Вертикальное рифление стёкол фар VW T4 1995 (реальные стеклянные рефлекторные фары H4!)
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 46.0)
    flute_map = np.clip((0.68 * flutes + 0.32 * (0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 14.0))) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(flute_map, "L").save(os.path.join(TEX_DIR, "headlight_flute_bump.png"))

    # Мелкие пластины охлаждения верхнего интеркулера TMIC (2.5 TDI ACV)
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 38.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 92.0)
    ic_map = np.clip((0.60 * rows + 0.40 * fins) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(ic_map, "L").save(os.path.join(TEX_DIR, "intercooler_fins_bump.png"))


def gen_license_plate():
    """Фотореалистичный немецкий евро-номер Вольфсбурга (WOB • T4 196, TÜV 00) + тиснение + планка DriveSim.org."""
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

    f_main = _font(202, style="plate")

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "WOB", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(192, y_txt, "WOB")
    draw_embossed_text(786, y_txt, "T4 196")

    # 12-секторная наклейка TÜV 00 (зелёно-жёлтая плакетка техосмотра 2000 года!)
    tx, ty, tr = 696, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(116, 198, 72), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(134, 212, 86), outline=(35, 35, 38), width=2)
    dr.text((tx - 13, ty - 12), "00", fill=(18, 18, 20), font=_font(21, bold=True))
    db.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=175)

    # Герб Нижней Саксонии (Вольфсбург / Ганновер)
    gx, gy, gr = 696, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    dr.ellipse([gx - gr + 7, gy - gr + 7, gx + gr - 7, gy + gr - 7], outline=(48, 52, 58), width=2)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(195, 28, 24), outline=(25, 25, 28))
    dr.polygon([(gx - 10, gy + 6), (gx - 3, gy - 10), (gx + 9, gy - 10), (gx + 12, gy - 2), (gx + 2, gy + 12)], fill=(246, 246, 248))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "t4_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "t4_license_plate_de_bump.png"))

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
    """Прозрачная деколь 'DriveSim.org', крышный короб 'Driving School' и призматический рельеф фонарей."""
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


def gen_tdi_cover_and_rotor():
    """Верхний кожух/табличка 5-цил. 2.5 TDI (ACV, 102 PS) + текстура тормозного диска."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (26, 28, 32))
    rng = np.random.default_rng(25)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    cx, cy, r = 245, 512, 122
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(215, 220, 228), width=18)
    dr.line([(cx - 74, cy - 86), (cx - 16, cy + 82), (cx, cy + 30), (cx + 16, cy + 82), (cx + 74, cy - 86)], fill=(215, 220, 228), width=18)
    dr.line([(cx - 50, cy - 96), (cx, cy + 24), (cx + 50, cy - 96)], fill=(215, 220, 228), width=18)

    f1 = _font(74, bold=True)
    f2 = _font(192, style="black")
    f3 = _font(48, bold=True)
    dr.text((435, 260), "2.5  5-CYL", fill=(210, 215, 224), font=f1)
    dr.text((425, 385), "TD", fill=(224, 228, 236), font=f2)
    dr.text((735, 385), "I", fill=(220, 26, 22), font=f2)
    dr.text((435, 635), "ACV · 102 PS · TMIC", fill=(165, 175, 188), font=f3)
    img.save(os.path.join(TEX_DIR, "t4_25tdi_cover.png"))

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
    gen_t4_gauge_cluster()
    gen_t4_radio_and_heater()
    gen_multivan_fabric_and_bumps()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_tdi_cover_and_rotor()
    print(f"[textures] Generated all VW T4 1995 Multivan 2.5 TDI textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
