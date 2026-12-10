# -*- coding: utf-8 -*-
"""
Генератор процедурных текстур (PIL + NumPy) для VW Lupo (6X, 1998) · 1.4 TDI PD (AMF 75 л.с.):
- Легендарная приборная панель VW Lupo (6X) с СИНЕ-КРАСНОЙ подсветкой шкал (0..50 x100 TDI, 0..220 км/ч,
  синие ЖК-дисплеи, красные контрольные пиктограммы, LUPO 6X / 1.4 TDI — 1-в-1 с фото 01!);
- Магнитола VW Gamma V (синий экран + красные кнопки) + цифровой климат-контроль Climatronic;
- Немецкий евро-номер Вольфсбурга WOB LU 198 (TÜV 00!) + рамка DriveSim.org;
- Крышка 3-цилиндрового турбодизеля 1.4 TDI (красная I!) + виниловые деколи DriveSim.org и Driving School!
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


def gen_lupo6x_gauge_cluster():
    """Культовая приборная панель VW Lupo (6X, 1998) 1.4 TDI: 2 глубоких колодца, СИНЯЯ подсветка + КРАСНЫЕ стрелки (фото 01)!"""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (10, 12, 16))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([16, 16, W - 16, H - 16], radius=42, fill=(14, 16, 20), outline=(52, 58, 68), width=4)

    col_blue  = (62, 146, 255)
    col_bdim  = (42, 104, 210)
    col_red   = (244, 40, 34)
    col_amber = (255, 162, 24)
    col_ring  = (198, 204, 214)

    # Левый крупный колодец — ТАХОМЕТР 3-цил. 1.4 TDI (0..50 x100) с синей подсветкой и красной зоной (фото 01!)
    cx_t, cy_t, r_t = 475, 405, 294
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(8, 10, 16), outline=col_ring, width=12)
    for i in range(51):
        frac = i / 50.0
        ang = math.radians(180 + frac * 195)
        is_maj = (i % 10 == 0)
        is_mid = (i % 5 == 0)
        col = col_red if i >= 45 else col_blue
        r_out = r_t - 22
        r_in = r_out - (30 if is_maj else (18 if is_mid else 11))
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=6 if is_maj else (3 if is_mid else 2))
        if is_maj:
            rt = r_t - 82
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(44, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 4), txt, fill=col, font=f)
    dr.text((cx_t + 88, cy_t + 16), "1/min x 100", fill=col_bdim, font=_font(22, bold=True))
    # Контрольные красные/янтарные лампы в центре тахометра (как на фото 01!)
    dr.rounded_rectangle([cx_t - 58, cy_t - 108, cx_t - 12, cy_t - 76], radius=4, outline=col_red, width=4)
    dr.rounded_rectangle([cx_t + 12, cy_t - 104, cx_t + 62, cy_t - 78], radius=4, outline=col_amber, width=4)
    # Синий ЖК-экран часов и расхода внизу колодца (21:54 — фото 01!)
    dr.rounded_rectangle([cx_t - 96, cy_t + 132, cx_t + 96, cy_t + 216], radius=8, fill=(24, 92, 215), outline=(85, 165, 255), width=3)
    dr.text((cx_t - 68, cy_t + 136), "4.3 L/100", fill=(10, 26, 68), font=_font(24, bold=True))
    dr.text((cx_t - 62, cy_t + 166), "21:54", fill=(10, 24, 62), font=_font(42, bold=True))

    # Правый крупный колодец — СПИДОМЕТР VW Lupo (0..220 км/ч) с хромированным кольцом!
    cx_s, cy_s, r_s = 1573, 405, 294
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(8, 10, 16), outline=col_ring, width=12)
    for v in range(0, 225, 5):
        frac = v / 220.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0)
        is_mid = (v % 10 == 0)
        r_out = r_s - 22
        r_in = r_out - (28 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col_blue, width=5 if is_maj else 2)
        if is_maj and v > 0:
            f = _font(35, bold=True)
            rt = r_s - 82
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col_blue, font=f)
    dr.text((cx_s - 175, cy_s + 92), "km/h", fill=col_bdim, font=_font(24, bold=True))
    dr.rounded_rectangle([cx_s - 102, cy_s + 140, cx_s + 102, cy_s + 216], radius=8, fill=(24, 92, 215), outline=(85, 165, 255), width=3)
    dr.text((cx_s + 16, cy_s + 145), "215.4", fill=(10, 26, 68), font=_font(24, bold=True))
    dr.text((cx_s - 76, cy_s + 176), "089420", fill=(10, 24, 62), font=_font(32, bold=True))

    # Центральные малые шкалы Температуры и Топлива (синие шкалы + красные стрелки!)
    for (cx, cy, r, labels, title) in [
        (920, 210, 98, [(0.0, "70"), (0.5, "90"), (1.0, "110")], "°C"),
        (1128, 210, 98, [(0.0, "R"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL"),
    ]:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(8, 10, 16), outline=col_ring, width=6)
        for k in range(9):
            ang = math.radians(200 + (k / 8.0) * 140)
            col = col_red if (title == "°C" and k >= 7) or (title == "DIESEL" and k <= 1) else col_blue
            dr.line([cx + (r - 20) * math.cos(ang), cy + (r - 20) * math.sin(ang),
                     cx + (r - 9) * math.cos(ang), cy + (r - 9) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(200 + frac * 140)
            tx, ty = cx + (r - 42) * math.cos(ang), cy + (r - 42) * math.sin(ang)
            f = _font(21, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_blue, font=f)
        dr.text((cx - 26, cy + 40), title, fill=col_bdim, font=_font(16, bold=True))

    # Центральный блок индикации VW LUPO 6X / 1.4 TDI
    fx1, fy1, fx2, fy2 = 900, 385, 1148, 615
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=12, fill=(14, 16, 22), outline=(56, 62, 74), width=3)
    dr.polygon([(fx1 + 42, fy1 + 48), (fx1 + 66, fy1 + 32), (fx1 + 66, fy1 + 64)], fill=(45, 225, 70))
    dr.polygon([(fx2 - 42, fy1 + 48), (fx2 - 66, fy1 + 32), (fx2 - 66, fy1 + 64)], fill=(45, 225, 70))
    dr.ellipse([1008, fy1 + 34, 1040, fy1 + 66], fill=(45, 130, 255))
    dr.rounded_rectangle([fx1 + 18, fy1 + 92, fx2 - 18, fy2 - 18], radius=8, fill=(40, 8, 10), outline=(140, 25, 28), width=2)
    dr.text((fx1 + 42, fy1 + 114), "LUPO 6X", fill=(255, 68, 56), font=_font(30, bold=True))
    dr.text((fx1 + 48, fy1 + 158), "1.4 TDI", fill=(255, 110, 95), font=_font(30, bold=True))

    # Светящиеся КРАСНЫЕ стрелки VW Lupo
    for (cx, cy, length, ang_deg) in [
        (cx_t, cy_t, 228, 180 + (8.5 / 50.0) * 195),
        (cx_s, cy_s, 228, 135.0),
        (920, 210, 68, 200 + 0.50 * 140),
        (1128, 210, 68, 200 + 0.78 * 140),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 28 * math.cos(ang), cy - 28 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)],
                fill=col_red, width=10 if length > 100 else 6)
        rc = 28 if length > 100 else 14
        dr.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=(125, 130, 140), outline=(210, 216, 224), width=3)

    img.save(os.path.join(TEX_DIR, "golf4_gauge_cluster.png"))


def gen_lupo_gamma_and_climatronic():
    """Штатная VW Gamma V + CD-плеер (синий экран + красные кнопки!) + цифровой Climatronic VW Lupo!"""
    W, H = 1024, 576
    img = Image.new("RGB", (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, 265], radius=12, fill=(24, 26, 30), outline=(56, 60, 68), width=3)
    dr.rounded_rectangle([90, 86, W - 90, 122], radius=8, fill=(8, 10, 12), outline=(62, 66, 74), width=2)
    dr.text((345, 160), "VW  CD  PLAYER", fill=(235, 58, 48), font=_font(30, bold=True))

    dr.rounded_rectangle([8, 286, W - 8, H - 8], radius=12, fill=(24, 26, 30), outline=(56, 60, 68), width=3)
    dr.ellipse([38, 344, 148, 454], fill=(34, 37, 42), outline=(112, 118, 128), width=4)
    dr.rounded_rectangle([195, 318, 635, 376], radius=6, fill=(10, 12, 14), outline=(66, 70, 78), width=2)
    dr.text((295, 333), "GAMMA  V  RDS", fill=(185, 192, 205), font=_font(24, bold=True))
    dr.rounded_rectangle([195, 396, 825, 474], radius=8, fill=(14, 42, 128), outline=(52, 124, 248), width=3)
    dr.text((218, 412), "GAMMA  FM1 101.4 TP", fill=(175, 222, 255), font=_font(40, bold=True))
    for i in range(6):
        bx = 195 + i * 106
        dr.rounded_rectangle([bx, 494, bx + 94, 548], radius=5, fill=(34, 37, 42), outline=(72, 76, 84), width=2)
        dr.text((bx + 36, 508), str(i + 1), fill=(242, 54, 42), font=_font(26, bold=True))
    img.save(os.path.join(TEX_DIR, "golf4_gamma_radio.png"))

    Wc, Hc = 1024, 384
    ic = Image.new("RGB", (Wc, Hc), (20, 22, 26))
    dc = ImageDraw.Draw(ic)
    dc.rounded_rectangle([8, 8, Wc - 8, Hc - 8], radius=16, fill=(24, 26, 30), outline=(56, 60, 68), width=3)
    dc.rounded_rectangle([190, 48, Wc - 190, 232], radius=12, fill=(14, 42, 132), outline=(58, 132, 250), width=4)
    dc.text((225, 68), "AUTO", fill=(165, 218, 255), font=_font(38, bold=True))
    dc.text((385, 92), "21.5°C", fill=(210, 238, 255), font=_font(96, bold=True))
    dc.text((695, 68), "ECON", fill=(130, 185, 240), font=_font(32, bold=True))
    for i, lbl in enumerate(["-", "+", "LO", "HI", "AUTO", "ECON"]):
        bx = 72 + i * 148
        dc.rounded_rectangle([bx, 264, bx + 126, 344], radius=10, fill=(34, 37, 42), outline=(74, 78, 86), width=3)
        f = _font(28, bold=True)
        bb = dc.textbbox((0, 0), lbl, font=f)
        dc.text((bx + (126 - (bb[2] - bb[0])) / 2, 286), lbl, fill=(242, 54, 44), font=f)
    ic.save(os.path.join(TEX_DIR, "golf4_climatronic.png"))


def gen_fabric_and_optics():
    """Текстура салона VW Lupo + хрустальная призма задних фонарей."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    grid = (np.sin(xx * 0.55) * np.sin(yy * 0.55)) * 0.5 + 0.5
    base = 46.0 + 26.0 * (grid ** 1.4)
    arr = np.stack([base * 0.98, base * 1.00, base * 1.02], axis=-1)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "golf4_net_optik.png"))

    rng = np.random.default_rng(1998)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.95) * np.cos((xx - yy) * 0.95)
    noise = rng.normal(0, 4.5, (W, W))
    lum = np.clip(78.0 + 20.0 * weave + noise, 0, 255)
    fab = np.stack([lum * 0.96, lum * 0.99, lum * 1.04], axis=-1).astype(np.uint8)
    Image.fromarray(fab, "RGB").save(os.path.join(TEX_DIR, "golf4_fabric_tex.png"))

    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "golf4_leather_bump.png")
    )

    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 44.0)
    Image.fromarray(np.clip(flutes * 255.0, 0, 255).astype(np.uint8), "L").save(
        os.path.join(TEX_DIR, "fluted_headlight_bump.png")
    )

    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 42.0) * np.sin(yy / W * 2.0 * math.pi * 42.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))


def gen_license_plate():
    """Немецкий евро-номер Вольфсбурга WOB • LU 198 (TÜV 00 — VW Lupo 1998!) + планка DriveSim.org."""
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
    draw_embossed_text(780, y_txt, "LU 198")

    # 12-секторная наклейка TÜV 00 (голубая, 1998 -> 2000!)
    tx, ty, tr = 696, 100, 36
    dr.ellipse([tx - tr - 3, ty - tr - 3, tx + tr + 3, ty + tr + 3], fill=(245, 246, 248), outline=(140, 142, 146), width=2)
    dr.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(72, 148, 212), outline=(35, 35, 38), width=3)
    dr.pieslice([tx - tr + 2, ty - tr + 2, tx + tr - 2, ty + tr - 2], start=240, end=300, fill=(24, 24, 26))
    for k in range(12):
        ak = math.radians(k * 30)
        dr.line([(tx + 18 * math.cos(ak), ty + 18 * math.sin(ak)),
                 (tx + (tr - 3) * math.cos(ak), ty + (tr - 3) * math.sin(ak))], fill=(45, 45, 45), width=2)
    dr.ellipse([tx - 17, ty - 17, tx + 17, ty + 17], fill=(96, 170, 228), outline=(35, 35, 38), width=2)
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


def gen_tdi_cover_and_rotor():
    """Крышка 3-цилиндрового турбодизеля VW Lupo 1.4 TDI (красная I!) + тормозной диск."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (24, 26, 30))
    rng = np.random.default_rng(75)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)

    cx, cy, r = 270, 512, 128
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(222, 226, 232), width=18)
    dr.line([(cx - 78, cy - 90), (cx - 18, cy + 86), (cx, cy + 32), (cx + 18, cy + 86), (cx + 78, cy - 90)], fill=(222, 226, 232), width=18)
    dr.line([(cx - 52, cy - 100), (cx, cy + 26), (cx + 52, cy - 100)], fill=(222, 226, 232), width=18)

    f1 = _font(82, bold=True)
    f2 = _font(215, style="black")
    f3 = _font(44, bold=True)
    dr.text((535, 290), "1.4", fill=(215, 220, 228), font=f1)
    dr.text((462, 396), "TD", fill=(225, 228, 234), font=f2)
    b_td = dr.textbbox((0, 0), "TD", font=f2)
    dr.text((462 + (b_td[2] - b_td[0]) + 8, 396), "I", fill=(226, 32, 26), font=f2)
    dr.text((472, 650), "PUMPE DÜSE", fill=(170, 178, 190), font=f3)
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
    gen_lupo6x_gauge_cluster()
    gen_lupo_gamma_and_climatronic()
    gen_fabric_and_optics()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_tdi_cover_and_rotor()
    print(f"[textures] Generated all VW Lupo (6X, 1998) textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
