# -*- coding: utf-8 -*-
"""
Генератор высокодетализированных процедурных текстур (PIL + NumPy)
для Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2 MegaSpace / L-Cab · V6 OM 501 LA · 16-МКПП Telligent).
Включает:
- классическую приборную панель грузовика Actros MP1 (0..125 км/ч со встроенным тахографом,
  тахометр 0..30 x100 с зелёной экономичной зоной, 2 манометра пневмотормозов 0..10 бар,
  центральный дисплей Telligent · ACTROS 1843);
- блок тахографа + радио Mercedes Truckline + панель климата/отопления и стояночного отопителя;
- обивочную ткань пневмокресел и матраса спальной полки (Liege) Actros MP1;
- немецкий евро-номер Штутгарта (S • MB 184, TÜV 00, герб Баден-Вюртемберга) + тиснение + рамку DriveSim.org;
- прозрачные деколи DriveSim.org и DriveSim Logistics + световой короб Driving School;
- крышки головок цилиндров MERCEDES-BENZ V6 (OM 501 LA);
- карту рельефа рифлёного алюминия (checker plate), рифлёных фар, фонарей, интеркулера и тормозного диска Ø430 мм.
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


def gen_actros_gauge_cluster():
    """Приборная панель Actros MP1 (1996): спидометр 0..125 km/h, тахометр с зелёной зоной, 2 манометра 10 bar, дисплей Telligent."""
    W, H = 2048, 768
    img = Image.new("RGB", (W, H), (14, 15, 18))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([14, 14, W - 14, H - 14], radius=38, fill=(20, 22, 26), outline=(56, 60, 68), width=5)

    col_wht   = (232, 236, 240)
    col_amb   = (252, 168, 36)
    col_grn   = (46, 206, 86)
    col_red   = (236, 38, 28)
    col_dim   = (145, 152, 162)

    # 1) ЛЕВЫЙ БОЛЬШОЙ ЦИФЕРБЛАТ — СПИДОМЕТР + ТАХОГРАФ (0..125 km/h)
    cx_s, cy_s, r_s = 390, 410, 262
    dr.ellipse([cx_s - r_s, cy_s - r_s, cx_s + r_s, cy_s + r_s], fill=(10, 12, 14), outline=(80, 84, 92), width=8)
    for v in range(0, 126, 5):
        frac = v / 125.0
        ang = math.radians(135 + frac * 270)
        is_maj = (v % 20 == 0 or v == 125)
        is_mid = (v % 10 == 0)
        col = col_red if v >= 90 else col_wht
        r_out = r_s - 18
        r_in = r_out - (26 if is_maj else (16 if is_mid else 10))
        dr.line([cx_s + r_in * math.cos(ang), cy_s + r_in * math.sin(ang),
                 cx_s + r_out * math.cos(ang), cy_s + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else 2)
        if v % 20 == 0:
            rt = r_s - 76
            tx, ty = cx_s + rt * math.cos(ang), cy_s + rt * math.sin(ang)
            f = _font(36, bold=True)
            txt = str(v)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col, font=f)
    dr.text((cx_s - 44, cy_s - 102), "km/h", fill=col_dim, font=_font(26, bold=True))
    dr.text((cx_s - 66, cy_s + 84), "VDO Kienzle", fill=col_dim, font=_font(20, bold=True))
    # Окошко одометра тахографа
    dr.rounded_rectangle([cx_s - 108, cy_s + 130, cx_s + 108, cy_s + 190], radius=6, fill=(28, 30, 34), outline=(92, 96, 106), width=2)
    dr.text((cx_s - 84, cy_s + 140), "418620", fill=(238, 240, 244), font=_font(36, bold=True))

    # 2) ПРАВЫЙ БОЛЬШОЙ ЦИФЕРБЛАТ — ТАХОМЕТР ДИЗЕЛЯ V6 (0..30 x100 rpm + ЗЕЛЁНАЯ ЭКОНОМИЧНАЯ ЗОНА!)
    cx_t, cy_t, r_t = 1658, 410, 262
    dr.ellipse([cx_t - r_t, cy_t - r_t, cx_t + r_t, cy_t + r_t], fill=(10, 12, 14), outline=(80, 84, 92), width=8)
    # Зелёная экономичная дуга 10..16 x100 rpm и красная зона 23..30
    dr.arc([cx_t - r_t + 20, cy_t - r_t + 20, cx_t + r_t - 20, cy_t + r_t - 20],
           start=135 + (10 / 30.0) * 270, end=135 + (16 / 30.0) * 270, fill=col_grn, width=18)
    dr.arc([cx_t - r_t + 20, cy_t - r_t + 20, cx_t + r_t - 20, cy_t + r_t - 20],
           start=135 + (23 / 30.0) * 270, end=135 + 270, fill=col_red, width=18)
    for i in range(31):
        frac = i / 30.0
        ang = math.radians(135 + frac * 270)
        is_maj = (i % 5 == 0)
        col = col_red if i >= 23 else (col_grn if 10 <= i <= 16 else col_wht)
        r_out = r_t - 18
        r_in = r_out - (28 if is_maj else 14)
        dr.line([cx_t + r_in * math.cos(ang), cy_t + r_in * math.sin(ang),
                 cx_t + r_out * math.cos(ang), cy_t + r_out * math.sin(ang)],
                fill=col, width=5 if is_maj else 3)
        if is_maj:
            rt = r_t - 78
            tx, ty = cx_t + rt * math.cos(ang), cy_t + rt * math.sin(ang)
            f = _font(38, bold=True)
            txt = str(i)
            bb = dr.textbbox((0, 0), txt, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 3), txt, fill=col, font=f)
    dr.text((cx_t - 68, cy_t + 86), "1/min x100", fill=col_dim, font=_font(24, bold=True))
    dr.text((cx_t - 58, cy_t + 128), "OM 501 LA", fill=col_grn, font=_font(22, bold=True))

    # 3) ДВА МАНОМЕТРА ПНЕВМОТОРМОЗОВ (0..10 BAR — КОНТУР 1 И КОНТУР 2) + ТЕМПЕРАТУРА + ТОПЛИВО
    small_gauges = [
        (790, 210, 96, [(0.0, "0"), (0.5, "5"), (1.0, "10")], "BAR 1", 0.85, (48, 206, 92)),
        (1258, 210, 96, [(0.0, "0"), (0.5, "5"), (1.0, "10")], "BAR 2", 0.88, (48, 206, 92)),
        (790, 565, 88, [(0.0, "40"), (0.5, "85"), (1.0, "120")], "°C", 0.48, col_wht),
        (1258, 565, 88, [(0.0, "0"), (0.5, "1/2"), (1.0, "1/1")], "DIESEL", 0.80, col_wht),
    ]
    for (cx, cy, r, labels, title, needle_f, accent) in small_gauges:
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 12, 14), outline=(76, 80, 90), width=5)
        for k in range(11):
            ang = math.radians(150 + (k / 10.0) * 240)
            is_warn = (title.startswith("BAR") and k <= 4) or (title == "°C" and k >= 9) or (title == "DIESEL" and k <= 1)
            col = col_red if is_warn else accent
            dr.line([cx + (r - 20) * math.cos(ang), cy + (r - 20) * math.sin(ang),
                     cx + (r - 8) * math.cos(ang), cy + (r - 8) * math.sin(ang)], fill=col, width=3)
        for frac, lbl in labels:
            ang = math.radians(150 + frac * 240)
            tx, ty = cx + (r - 40) * math.cos(ang), cy + (r - 40) * math.sin(ang)
            f = _font(20, bold=True)
            bb = dr.textbbox((0, 0), lbl, font=f)
            dr.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), lbl, fill=col_wht, font=f)
        dr.text((cx - 32, cy + 36), title, fill=col_dim, font=_font(18, bold=True))
        # Стрелка
        ang_n = math.radians(150 + needle_f * 240)
        dr.line([cx - 14 * math.cos(ang_n), cy - 14 * math.sin(ang_n),
                 cx + (r - 22) * math.cos(ang_n), cy + (r - 22) * math.sin(ang_n)], fill=(252, 118, 22), width=6)
        dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(28, 30, 34), outline=(90, 94, 102), width=2)

    # 4) ЦЕНТРАЛЬНЫЙ МАТРИЧНЫЙ ДИСПЛЕЙ FIS "Telligent · ACTROS 1843"
    fx1, fy1, fx2, fy2 = 916, 130, 1132, 648
    dr.rounded_rectangle([fx1, fy1, fx2, fy2], radius=12, fill=(14, 16, 18), outline=(58, 62, 70), width=3)
    # Контрольные индикаторы сверху
    dr.polygon([(fx1 + 24, fy1 + 42), (fx1 + 52, fy1 + 26), (fx1 + 52, fy1 + 58)], fill=col_grn)
    dr.polygon([(fx2 - 24, fy1 + 42), (fx2 - 52, fy1 + 26), (fx2 - 52, fy1 + 58)], fill=col_grn)
    dr.ellipse([fx1 + 88, fy1 + 26, fx1 + 124, fy1 + 62], fill=(42, 148, 255))
    # Янтарный дисплей Telligent
    dr.rounded_rectangle([fx1 + 14, fy1 + 92, fx2 - 14, fy2 - 102], radius=10, fill=(44, 24, 6), outline=(198, 116, 20), width=3)
    dr.text((fx1 + 32, fy1 + 114), "Telligent", fill=col_amb, font=_font(36, bold=True))
    dr.line([fx1 + 24, fy1 + 166, fx2 - 24, fy1 + 166], fill=(168, 96, 18), width=2)
    dr.text((fx1 + 28, fy1 + 184), "ACTROS", fill=(255, 206, 98), font=_font(36, bold=True))
    dr.text((fx1 + 54, fy1 + 234), "1843", fill=(255, 224, 132), font=_font(42, bold=True))
    dr.line([fx1 + 24, fy1 + 294, fx2 - 24, fy1 + 294], fill=(168, 96, 18), width=2)
    dr.text((fx1 + 36, fy1 + 314), "GEAR:  N", fill=(255, 198, 68), font=_font(30, bold=True))
    dr.text((fx1 + 30, fy1 + 358), "AIR: 8.6 bar", fill=(255, 178, 52), font=_font(24, bold=True))
    dr.text((fx1 + 34, fy1 + 394), "12:40  18°C", fill=(230, 152, 42), font=_font(22, bold=True))
    # Нижние иконки ABS / Пневмоподвеска / Парк
    dr.rounded_rectangle([fx1 + 22, fy2 - 80, fx1 + 98, fy2 - 26], radius=6, fill=(140, 26, 22))
    dr.text((fx1 + 38, fy2 - 68), "(P)", fill=(255, 232, 224), font=_font(26, bold=True))
    dr.rounded_rectangle([fx2 - 98, fy2 - 80, fx2 - 22, fy2 - 26], radius=6, fill=(24, 96, 46))
    dr.text((fx2 - 84, fy2 - 68), "ABS", fill=(215, 255, 226), font=_font(24, bold=True))

    # Главные оранжево-красные стрелки спидометра и тахометра
    for (cx, cy, length, ang_deg) in [
        (cx_s, cy_s, 206, 135.0),
        (cx_t, cy_t, 206, 135 + (6.5 / 30.0) * 270),
    ]:
        ang = math.radians(ang_deg)
        dr.line([cx - 28 * math.cos(ang), cy - 28 * math.sin(ang),
                 cx + length * math.cos(ang), cy + length * math.sin(ang)], fill=(252, 92, 18), width=11)
        dr.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(22, 24, 28), outline=(96, 100, 110), width=3)

    img.save(os.path.join(TEX_DIR, "actros_gauge_cluster.png"))


def gen_radio_tacho_and_climate():
    """Блок тахографа + радио Mercedes-Benz Truckline и панель климата/стояночного отопителя."""
    W, H = 1024, 340
    img = Image.new("RGB", (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=(26, 28, 33), outline=(60, 64, 72), width=3)
    dr.ellipse([34, 96, 144, 206], fill=(38, 41, 48), outline=(126, 132, 142), width=4)
    dr.rounded_rectangle([188, 42, 836, 174], radius=8, fill=(58, 32, 8), outline=(212, 128, 28), width=3)
    dr.text((216, 62), "MB TRUCKLINE  FM 98.4", fill=(255, 204, 86), font=_font(42, bold=True))
    dr.text((216, 122), "RDS · TRAFFIC · ACTROS MP1", fill=(228, 166, 62), font=_font(24, bold=True))
    for i in range(6):
        bx = 188 + i * 108
        dr.rounded_rectangle([bx, 206, bx + 96, 284], radius=6, fill=(38, 41, 48), outline=(78, 82, 92), width=2)
        dr.text((bx + 36, 226), str(i + 1), fill=(246, 178, 56), font=_font(28, bold=True))
    dr.ellipse([880, 96, 990, 206], fill=(38, 41, 48), outline=(126, 132, 142), width=4)
    img.save(os.path.join(TEX_DIR, "actros_radio_tacho.png"))

    Wh, Hh = 1024, 360
    ih = Image.new("RGB", (Wh, Hh), (22, 24, 28))
    dh = ImageDraw.Draw(ih)
    dh.rounded_rectangle([8, 8, Wh - 8, Hh - 8], radius=14, fill=(28, 30, 35), outline=(60, 64, 72), width=3)
    dh.text((255, 22), "ACTROS  CLIMATE  ·  REST HEAT", fill=(242, 190, 88), font=_font(26, bold=True))
    for cx, title, col_ring in [(200, "TEMP °C", (226, 68, 44)), (512, "BLOWER", (244, 176, 48)), (824, "AIRFLOW", (86, 168, 246))]:
        dh.ellipse([cx - 96, 82, cx + 96, 274], fill=(18, 20, 24), outline=col_ring, width=6)
        dh.ellipse([cx - 62, 116, cx + 62, 240], fill=(38, 42, 48), outline=(92, 96, 106), width=3)
        dh.rectangle([cx - 10, 116, cx + 10, 240], fill=(224, 228, 234))
        f = _font(22, bold=True)
        bb = dh.textbbox((0, 0), title, font=f)
        dh.text((cx - (bb[2] - bb[0]) / 2, 292), title, fill=(210, 216, 224), font=f)
    ih.save(os.path.join(TEX_DIR, "actros_climate_panel.png"))


def gen_fabrics_and_bumps():
    """Ткань кресел/спальника Actros MP1, шагрень кожи, рифлёный алюминий Catwalk, рифление фар и интеркулера."""
    W = 512
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rng = np.random.default_rng(1996)

    # Ткань пневмокресел Actros MP1 (антрацитово-синяя диагональная саржа с мелким геометрическим паттерном)
    weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.78) * np.cos((xx - yy) * 0.78)
    dot_p = ((np.sin(xx * 0.22) * np.sin(yy * 0.22)) > 0.65).astype(np.float32)
    noise = rng.normal(0, 4.5, (W, W))
    r = np.clip(64.0 + 18.0 * weave + 26.0 * dot_p + noise, 0, 255)
    g = np.clip(76.0 + 20.0 * weave + 34.0 * dot_p + noise, 0, 255)
    b = np.clip(98.0 + 24.0 * weave + 52.0 * dot_p + noise, 0, 255)
    Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "actros_seat_fabric.png"))

    # Ткань матраса спальной полки (глубокий сине-серый жаккард с аккуратной простёжкой)
    quilt = (np.abs(np.sin((xx + yy) * 0.045)) < 0.07) | (np.abs(np.sin((xx - yy) * 0.045)) < 0.07)
    q = quilt.astype(np.float32)
    rb = np.clip(58.0 + 14.0 * weave - 22.0 * q + noise, 0, 255)
    gb = np.clip(74.0 + 16.0 * weave - 24.0 * q + noise, 0, 255)
    bb = np.clip(104.0 + 20.0 * weave - 28.0 * q + noise, 0, 255)
    Image.fromarray(np.stack([rb, gb, bb], axis=-1).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "actros_bunk_fabric.png"))

    # Шагрень кожи/винила
    n1 = rng.normal(128, 22, (W, W)).astype(np.float32)
    Image.fromarray(np.clip(n1, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.1)).save(
        os.path.join(TEX_DIR, "actros_leather_bump.png")
    )

    # Карта рифлёного алюминия (квинтет / checker plate для рабочей площадки Catwalk и ступенек!)
    cell = 64.0
    u = (xx % cell) / cell - 0.5
    v = (yy % cell) / cell - 0.5
    alt = (((xx // cell).astype(int) + (yy // cell).astype(int)) % 2 == 0)
    uu = np.where(alt, u, v)
    vv = np.where(alt, v, u)
    diamond = ((np.abs(uu) / 0.36) ** 2 + (np.abs(vv) / 0.12) ** 2 < 1.0).astype(np.float32)
    ch_map = np.clip(90.0 + 150.0 * diamond, 0, 255).astype(np.uint8)
    Image.fromarray(ch_map, "L").filter(ImageFilter.GaussianBlur(radius=1.2)).save(
        os.path.join(TEX_DIR, "checker_plate_bump.png")
    )

    # Вертикальное рифление галогеновых фар Actros MP1
    flutes = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 44.0)
    flute_map = np.clip((0.70 * flutes + 0.30 * (0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 12.0))) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(flute_map, "L").save(os.path.join(TEX_DIR, "headlight_flute_bump.png"))

    # Призматический рельеф задних фонарей Hella и передних поворотников
    ribs_h = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 34.0)
    prisms = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 40.0) * np.sin(yy / W * 2.0 * math.pi * 40.0)
    hmap = np.clip((0.55 * ribs_h + 0.45 * prisms) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(hmap, "L").save(os.path.join(TEX_DIR, "taillight_prism_bump.png"))

    # Мелкие пластины охлаждения радиатора/интеркулера OM 501 LA
    rows = 0.5 + 0.5 * np.sin(yy / W * 2.0 * math.pi * 42.0)
    fins = 0.5 + 0.5 * np.sin(xx / W * 2.0 * math.pi * 96.0)
    ic_map = np.clip((0.60 * rows + 0.40 * fins) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(ic_map, "L").save(os.path.join(TEX_DIR, "intercooler_fins_bump.png"))


def gen_license_plate():
    """Немецкий евро-номер Штутгарта (S • MB 184, TÜV 00, герб Баден-Вюртемберга) + тиснение + рамка DriveSim.org."""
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

    def draw_embossed_text(x_pos, y_pos, text):
        dr.text((x_pos, y_pos + 3), text, fill=(160, 162, 166), font=f_main)
        dr.text((x_pos, y_pos), text, fill=(15, 16, 18), font=f_main)
        db.text((x_pos, y_pos), text, fill=250, font=f_main)

    bb_ref = dr.textbbox((0, 0), "MB 184", font=f_main)
    y_txt = (H - (bb_ref[3] - bb_ref[1])) / 2.0 - bb_ref[1]
    draw_embossed_text(255, y_txt, "S")
    draw_embossed_text(615, y_txt, "MB 184")

    # 12-секторная наклейка TÜV 00
    tx, ty, tr = 500, 100, 36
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

    # Герб Баден-Вюртемберга (Штутгарт: золотой щит с тремя чёрными львами!)
    gx, gy, gr = 500, 224, 40
    dr.ellipse([gx - gr - 3, gy - gr - 3, gx + gr + 3, gy + gr + 3], fill=(245, 246, 248), outline=(135, 138, 142), width=2)
    dr.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=(238, 240, 244), outline=(32, 34, 38), width=4)
    shield = [(gx - 18, gy - 18), (gx + 18, gy - 18), (gx + 18, gy + 4), (gx, gy + 24), (gx - 18, gy + 4)]
    dr.polygon(shield, fill=(242, 198, 28), outline=(25, 25, 28))
    for ly in (-10, -1, 8):
        dr.rectangle([gx - 11, gy + ly, gx + 11, gy + ly + 4], fill=(20, 20, 22))
    db.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=185)

    img.save(os.path.join(TEX_DIR, "actros_license_plate_de.png"))
    bump.filter(ImageFilter.GaussianBlur(radius=1.8)).save(os.path.join(TEX_DIR, "actros_license_plate_de_bump.png"))

    # Рамка номера DriveSim.org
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
    """Прозрачные деколи 'DriveSim.org' и 'DriveSim Logistics' + световой короб 'Driving School'."""
    col_blue = (12, 52, 128, 255)
    col_red  = (214, 32, 26, 255)

    # 1. Деколь "DriveSim.org" (на двери кабины и заднюю стенку)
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
    dr.text((x0, y0), t1, fill=col_blue, font=f_big)
    dr.text((x0 + w1 + 2, y0), t2, fill=col_red, font=f_big)
    y_bar = int(y0 + b2[3] + 22)
    x_bar0 = int((W - (w1 + w2)) / 2.0)
    x_split = int(x_bar0 + w1)
    x_bar1 = int(x_bar0 + w1 + w2)
    dr.rounded_rectangle([x_bar0, y_bar, x_split - 8, y_bar + 20], radius=8, fill=col_blue)
    dr.rounded_rectangle([x_split + 4, y_bar, x_bar1, y_bar + 20], radius=8, fill=col_red)
    img.save(os.path.join(TEX_DIR, "drivesim_decal.png"))

    # 2. Деколь "DriveSim Logistics" (на переднюю белую панель под лобовым стеклом)
    Wl, Hl = 2048, 360
    imgl = Image.new("RGBA", (Wl, Hl), (0, 0, 0, 0))
    drl = ImageDraw.Draw(imgl)
    fl = _font(176, style="black")
    l1, l2 = "DriveSim ", "Logistics"
    bl1 = drl.textbbox((0, 0), l1, font=fl)
    bl2 = drl.textbbox((0, 0), l2, font=fl)
    lw1, lw2 = bl1[2] - bl1[0], bl2[2] - bl2[0]
    lh = max(bl1[3] - bl1[1], bl2[3] - bl2[1])
    lx0 = (Wl - (lw1 + lw2)) / 2.0 - bl1[0]
    ly0 = (Hl - lh) / 2.0 - bl1[1] - 20
    drl.text((lx0, ly0), l1, fill=col_blue, font=fl)
    drl.text((lx0 + lw1, ly0), l2, fill=col_red, font=fl)
    ly_bar = int(ly0 + bl2[3] + 18)
    lx_b0 = int((Wl - (lw1 + lw2)) / 2.0)
    drl.rounded_rectangle([lx_b0, ly_bar, lx_b0 + lw1 - 12, ly_bar + 14], radius=6, fill=col_blue)
    drl.rounded_rectangle([lx_b0 + lw1 + 4, ly_bar, lx_b0 + lw1 + lw2, ly_bar + 14], radius=6, fill=col_red)
    imgl.save(os.path.join(TEX_DIR, "drivesim_logistics_decal.png"))

    # 3. Световой короб на крышу "Driving School"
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


def gen_om501_valve_cover_and_rotor():
    """Крышка головки цилиндра MERCEDES-BENZ V6 (OM 501 LA) + текстура тормозного диска Ø430 мм."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (36, 39, 44))
    rng = np.random.default_rng(501)
    noise = rng.integers(-6, 7, size=(H, W, 3), dtype=np.int16)
    img = Image.fromarray(np.clip(np.array(img, dtype=np.int16) + noise, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([24, 24, W - 24, H - 24], radius=34, fill=(44, 48, 54), outline=(142, 148, 158), width=8)
    for ry in (86, 426):
        dr.line([64, ry, W - 64, ry], fill=(102, 108, 118), width=6)
    f1 = _font(74, style="black")
    f2 = _font(48, bold=True)
    t1 = "MERCEDES-BENZ V6"
    bb1 = dr.textbbox((0, 0), t1, font=f1)
    dr.text(((W - (bb1[2] - bb1[0])) / 2.0, 158), t1, fill=(224, 228, 236), font=f1)
    t2 = "OM 501 LA · 11.9L · 428 PS"
    bb2 = dr.textbbox((0, 0), t2, font=f2)
    dr.text(((W - (bb2[2] - bb2[0])) / 2.0, 286), t2, fill=(176, 184, 196), font=f2)
    img.save(os.path.join(TEX_DIR, "om501_valve_cover.png"))

    Wr = 512
    y, x = np.mgrid[0:Wr, 0:Wr].astype(np.float32) - Wr / 2.0
    rr = np.sqrt(x * x + y * y) / (Wr / 2.0)
    grooves = 0.5 + 0.5 * np.sin(rr * 240.0) * 0.4 + 0.25 * np.sin(rr * 95.0)
    base = np.clip(np.where(rr < 0.50, 72.0, 158.0 + 38.0 * grooves), 0, 255).astype(np.uint8)
    Image.fromarray(np.stack([base, base, np.clip(base.astype(int) + 4, 0, 255).astype(np.uint8)], axis=-1), "RGB").save(
        os.path.join(TEX_DIR, "brake_rotor_tex.png")
    )


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_actros_gauge_cluster()
    gen_radio_tacho_and_climate()
    gen_fabrics_and_bumps()
    gen_license_plate()
    gen_drivesim_and_roof_sign()
    gen_om501_valve_cover_and_rotor()
    print(f"[textures] Generated all Mercedes-Benz Actros MP1 (1996) textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all_textures()
